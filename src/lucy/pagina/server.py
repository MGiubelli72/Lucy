"""Server della pagina operatore: accesso con password, coda, caricamento delle consegne, eventi in diretta (SSE) e file.

Le chiamate alla `Coda` e ai `Lavori` (scritture con fsync, lock) girano nel threadpool, mai nel loop.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import time
import unicodedata
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic_ai.models import Model
from sse_starlette import EventSourceResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException as StarletteHTTPException

from lucy.fascicolo import NomeNonValido
from lucy.pagina.arrivo import TroppoGrande, filtra_caricati, nome_consegna, nome_libero, nome_sicuro, salva_a_flusso
from lucy.pagina.chat import ID_CONSEGNA, SENZA_CONSEGNA, Conversazioni, Occupato, cartella_senza_consegne
from lucy.pagina.coda import Coda, Evento, TransizioneNonValida
from lucy.pagina.finto import modello_finto
from lucy.pagina.impostazioni import Impostazioni, Operatore
from lucy.pagina.lavori import Lavori, analizza_file, cartella_consegna, percorso_miniatura
from lucy.pagina.sessioni import Sessioni, Tentativi
from lucy.pagina.sicurezza import ProtezioneMiddleware
from lucy.pagina.utenti import NOME_VALIDO, Utente, Utenti, normalizza_nome

INTERFACCIA = Path(__file__).resolve().parents[3] / "interfaccia" / "dist"
NON_COMPILATA = "Interfaccia non compilata: cd interfaccia && npm run build"
COOKIE = "sessione"
PING_SECONDI = 15
MAX_FILE_CARICATI = 10_000
MOTIVO_NON_RIUSCITO = "caricamento non riuscito"
MOTIVO_NOME = "nome di file non ammesso"
RISERVA_DISCO = 1024 ** 3  # 1 GiB lasciato sempre libero sul disco dei dati

log = logging.getLogger(__name__)

_VIETATI_NEL_NOME = re.compile(r"[\x00-\x1f\x7f/\\:]")


class CorpoTroppoGrande(Exception):
    """Il corpo del caricamento supera il tetto complessivo."""


def spazio_libero(cartella: Path) -> int:
    """Byte liberi sul disco di `cartella` (sostituibile nei test)."""
    return shutil.disk_usage(cartella).free


def _conta_byte(receive, tetto: int):
    """Avvolge `receive`: oltre `tetto` byte ricevuti solleva `CorpoTroppoGrande` (vale anche se
    Content-Length manca o è falso)."""
    letti = 0

    async def ricevi():
        nonlocal letti
        messaggio = await receive()
        if messaggio["type"] == "http.request":
            letti += len(messaggio.get("body", b""))
            if letti > tetto:
                raise CorpoTroppoGrande(f"corpo oltre {tetto} byte")
        return messaggio

    return ricevi


class ErroreApi(Exception):
    def __init__(self, stato: int, errore: str, **altro):
        super().__init__(errore)
        self.stato, self.errore, self.altro = stato, errore, altro


def _nome_consegna_pulito(percorsi: list[str], adesso: datetime) -> str:
    """Nome mostrato della consegna (mai usato per le cartelle): se il nome dedotto dai percorsi è
    vuoto, «.», «..» o ha caratteri di controllo, separatori o «:», si usa quello con data e ora."""
    nome = unicodedata.normalize("NFC", nome_consegna(percorsi, adesso)).strip()
    if nome in ("", ".", "..") or _VIETATI_NEL_NOME.search(nome):
        return f"Consegna {adesso:%d/%m %H:%M}"
    return nome


def _dentro(percorso: Path, radice: Path) -> bool:
    return percorso.resolve().is_relative_to(radice.resolve())


def crea_app(imp: Impostazioni, *, modello: Model | None = None, funzione_analisi=analizza_file) -> FastAPI:
    if os.environ.get("LUCY_MODELLO_FINTO") == "1":
        modello = modello_finto(imp.nome_assistente)
    elif modello is None:
        from lucy.agente import ConfigModello, modello_openai

        modello = modello_openai(ConfigModello.da_ambiente())
    dati = Path(imp.dati)
    consegne_dir = dati / "consegne"
    arrivi_dir = dati / "arrivi"  # file appena ricevuti, prima di avere una consegna
    coda = Coda(dati)
    utenti = Utenti(imp.utenti)
    sessioni = Sessioni(dati / "sessioni.json", imp.sessione_secondi)
    tentativi = Tentativi()
    conversazioni = Conversazioni(coda, imp, modello)  # verifica la tabella delle correzioni: se è rotta non parte

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        shutil.rmtree(arrivi_dir, ignore_errors=True)  # resti di un caricamento interrotto
        lavori = Lavori(coda, dati, imp.ricette, funzione=funzione_analisi,
                        massimo_secondi=imp.file_massimo_secondi)
        app.state.lavori = lavori
        try:
            await run_in_threadpool(lavori.riprendi)
            yield
        finally:
            await run_in_threadpool(lavori.chiudi)

    app = FastAPI(title="Lucy — pagina operatore", lifespan=lifespan, docs_url=None, redoc_url=None,
                  openapi_url=None)
    app.state.impostazioni = imp
    app.state.coda = coda
    app.state.utenti = utenti
    app.state.sessioni = sessioni
    app.state.tentativi = tentativi
    app.state.modello = modello
    app.state.conversazioni = conversazioni
    app.state.durata_eventi = None  # solo per i test: chiude il flusso SSE dopo tanti secondi
    app.add_middleware(ProtezioneMiddleware)

    # --- errori sempre come {"errore": "..."} ---
    @app.exception_handler(ErroreApi)
    async def _errore_api(request: Request, e: ErroreApi):
        return JSONResponse({"errore": e.errore, **e.altro}, status_code=e.stato)

    @app.exception_handler(RequestValidationError)
    async def _richiesta_non_valida(request: Request, e: RequestValidationError):
        return JSONResponse({"errore": "richiesta non valida"}, status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, e: StarletteHTTPException):
        frasi = {404: "risorsa non trovata", 405: "metodo non ammesso"}
        errore = frasi.get(e.status_code) or (e.detail if isinstance(e.detail, str) else "errore")
        return JSONResponse({"errore": errore}, status_code=e.status_code, headers=e.headers)

    # --- aiuti ---
    def utente_di(request: Request) -> Utente:
        scaduta = ErroreApi(401, "sessione scaduta o assente: accedi di nuovo")
        sessione = sessioni.leggi(request.cookies.get(COOKIE))
        if sessione is None:
            raise scaduta
        utente_id, creata = sessione
        utente = utenti.utente(utente_id)
        if utente is None or not utente.attivo or creata < utente.password_cambiata:
            raise scaduta
        return utente

    def chi(request: Request) -> Operatore:
        return utente_di(request).operatore()

    def file_o_404(file_id: str):
        try:
            return coda.file(file_id)
        except KeyError:
            raise ErroreApi(404, "file non trovato") from None

    # --- configurazione e accesso ---
    @app.get("/api/configurazione")
    def configurazione():
        return {"nome_soluzione": imp.nome_soluzione, "nome_assistente": imp.nome_assistente,
                "limite_mb": imp.limite_mb, "limite_totale_mb": imp.limite_totale_mb,
                "conferma_secondi": imp.conferma_secondi}

    @app.post("/api/accesso")
    async def accesso(request: Request):
        try:
            corpo = await request.json()
        except ValueError:
            raise ErroreApi(400, "richiesta non valida") from None
        nome = corpo.get("nome") if isinstance(corpo, dict) else None
        password = corpo.get("password") if isinstance(corpo, dict) else None
        if not isinstance(nome, str) or not isinstance(password, str):
            raise ErroreApi(400, "richiesta non valida")
        chiave = normalizza_nome(nome)
        if not NOME_VALIDO.fullmatch(chiave):
            # non può esistere: stesso tempo di risposta (hash finto), ma niente memoria dei tentativi
            await run_in_threadpool(utenti.accedi, nome, password)
            raise ErroreApi(401, "nome utente o password errati")
        if (attesa := tentativi.prenota(chiave)) > 0:
            raise ErroreApi(429, f"troppi tentativi: riprova tra {attesa} {'secondo' if attesa == 1 else 'secondi'}")
        try:
            utente = await run_in_threadpool(utenti.accedi, nome, password)  # scrypt: lento, fuori dal loop
        except BaseException:
            tentativi.rilascia(chiave)
            raise
        if utente is None:
            tentativi.errore(chiave)
            raise ErroreApi(401, "nome utente o password errati")
        tentativi.riuscito(chiave)
        token = await run_in_threadpool(sessioni.crea, utente.id)
        r = JSONResponse({"operatore": utente.to_dict_pubblico()})
        r.set_cookie(COOKIE, token, max_age=imp.sessione_secondi, httponly=True, samesite="strict", path="/",
                     secure=request.url.scheme == "https")
        return r

    @app.get("/api/io")
    def io(request: Request):
        return {"operatore": utente_di(request).to_dict_pubblico(),
                "operatori": [{"id": u.id, "nome": u.nome, "sigla": u.sigla} for u in utenti.elenco()]}

    @app.delete("/api/io")
    def esci(request: Request):
        """Esci: chiude la sessione sul server e cancella il cookie (200 anche senza sessione)."""
        sessioni.chiudi(request.cookies.get(COOKIE))
        r = JSONResponse({"ok": True})
        r.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")
        return r

    # --- coda ---
    @app.get("/api/coda")
    def stato_coda(request: Request):
        chi(request)
        ultimo = coda.ultimo_evento()  # prima delle liste: un evento in mezzo arriva poi di nuovo (idempotente)
        return {"consegne": [k.to_dict() for k in coda.consegne()],
                "file": [f.to_dict() for f in coda.elenco()],
                "ultimo_evento": ultimo}

    # --- caricamento ---
    @app.post("/api/consegne", status_code=201)
    async def carica(request: Request):
        op = chi(request)
        limite = imp.limite_mb * 1024 * 1024
        tetto = imp.limite_totale_mb * 1024 * 1024  # il disco che un solo caricamento può occupare
        troppo = ErroreApi(413, f"il caricamento supera il limite complessivo di {imp.limite_totale_mb} MB: "
                                "dividilo in più volte")
        dichiarato = request.headers.get("content-length")
        if dichiarato is not None:
            try:
                dimensione = int(dichiarato)
            except ValueError:
                raise ErroreApi(400, "Content-Length non valido") from None
            if dimensione > tetto:
                raise troppo
        else:
            dimensione = tetto  # senza dimensione dichiarata si conta il caso peggiore
        if dimensione > spazio_libero(dati) - RISERVA_DISCO:
            raise ErroreApi(507, "spazio su disco insufficiente per questo caricamento: "
                                 "libera spazio o dividilo in più volte")
        request = Request(request.scope, receive=_conta_byte(request.receive, tetto))
        try:
            return await _carica(request, op, limite)
        except CorpoTroppoGrande:
            raise troppo from None

    async def _carica(request: Request, op: Operatore, limite: int):
        async with request.form(max_files=MAX_FILE_CARICATI, max_fields=MAX_FILE_CARICATI) as modulo:
            caricati = [f for f in modulo.getlist("file") if isinstance(f, UploadFile)]
            percorsi = [p for p in modulo.getlist("percorso") if isinstance(p, str)]
            if not caricati:
                raise ErroreApi(400, "nessun file ricevuto", rifiutati=[])
            nomi = [(percorsi[i] if i < len(percorsi) and percorsi[i] else (u.filename or ""))
                    for i, u in enumerate(caricati)]
            indici, scartati = filtra_caricati(nomi)
            rifiutati = [{"nome": n, "motivo": m} for n, m in scartati]
            # 1) ogni PDF si salva per intero in una cartella d'arrivo, prima di creare la consegna
            arrivo = arrivi_dir / uuid.uuid4().hex
            arrivo.mkdir(parents=True)
            salvati: list[tuple[int, str, Path]] = []  # (indice, nome sicuro, file d'arrivo)
            try:
                for i in indici:
                    try:
                        nome = nome_sicuro(nomi[i])
                        if _VIETATI_NEL_NOME.search(nome):  # anche «:» (flussi NTFS, Mac classico)
                            raise NomeNonValido(nome)
                    except NomeNonValido:
                        rifiutati.append({"nome": nomi[i], "motivo": MOTIVO_NOME})
                        continue
                    parziale = arrivo / f"{i}.pdf"
                    try:
                        await salva_a_flusso(caricati[i], parziale, limite)
                    except TroppoGrande:
                        rifiutati.append({"nome": nomi[i], "motivo": f"supera il limite di {imp.limite_mb} MB"})
                        continue
                    except Exception:
                        log.exception("caricamento di %r non riuscito", nomi[i])
                        parziale.unlink(missing_ok=True)
                        rifiutati.append({"nome": nomi[i], "motivo": MOTIVO_NON_RIUSCITO})
                        continue
                    salvati.append((i, nome, parziale))
                if not salvati:
                    raise ErroreApi(400, "nessun PDF accettato", rifiutati=rifiutati)
                # 2) consegna, poi per ogni file: spostamento in originali/, coda, motore
                k, accettati = await run_in_threadpool(
                    _registra, coda, request.app.state.lavori, consegne_dir, op,
                    _nome_consegna_pulito([nomi[i] for i, _, _ in salvati], datetime.now()),
                    salvati, nomi, rifiutati)
            finally:
                shutil.rmtree(arrivo, ignore_errors=True)
        return {"consegna": k.to_dict(), "accettati": accettati, "rifiutati": rifiutati}

    # --- eventi ---
    @app.get("/api/eventi")
    async def eventi(request: Request, dopo: int | None = None):
        chi(request)
        ultimo = dopo if dopo is not None else 0
        if (v := request.headers.get("last-event-id")) is not None:
            try:
                ultimo = int(v)
            except ValueError:
                raise ErroreApi(400, "Last-Event-ID non valido") from None
        durata = request.app.state.durata_eventi
        return EventSourceResponse(_flusso(coda, max(ultimo, 0), durata), ping=PING_SECONDI)

    # --- chat con Lucy ---
    @app.post("/api/chat")
    async def chat(request: Request):
        op = chi(request)
        try:
            corpo = await request.json()
        except ValueError:
            raise ErroreApi(400, "richiesta non valida") from None
        messaggio = corpo.get("messaggio") if isinstance(corpo, dict) else None
        if not isinstance(messaggio, str) or not messaggio.strip():
            raise ErroreApi(400, "scrivi un messaggio")
        if conversazioni.occupato(op.id):
            raise ErroreApi(409, "Lucy sta ancora rispondendo")
        # La risposta gira in un compito proprio: prende il lucchetto dell'operatore alla prima mossa e
        # lo rilascia da sé alla fine, anche se il browser se ne va. Lo sleep(0) lo fa partire prima di
        # rispondere, così una seconda richiesta lo trova già occupato.
        coda_eventi: asyncio.Queue = asyncio.Queue()

        async def pompa():
            try:
                async for e in conversazioni.rispondi(op, messaggio.strip()):
                    coda_eventi.put_nowait(e)
            except Occupato:
                coda_eventi.put_nowait({"tipo": "errore", "messaggio": "Lucy sta ancora rispondendo"})
            except Exception:
                log.exception("chat con %s non riuscita", op.id)
                coda_eventi.put_nowait({"tipo": "errore", "messaggio": "errore interno di Lucy"})
            finally:
                coda_eventi.put_nowait(None)

        compito = asyncio.create_task(pompa())
        await asyncio.sleep(0)

        async def flusso():
            try:
                while (e := await coda_eventi.get()) is not None:
                    yield {"event": "chat", "data": json.dumps(e, ensure_ascii=False)}
            finally:
                if not compito.done():
                    compito.cancel()  # browser andato via: si smette di lavorare per nessuno

        return EventSourceResponse(flusso(), ping=PING_SECONDI)

    @app.post("/api/chat/ferma")
    async def ferma_chat(request: Request):
        op = chi(request)
        if not conversazioni.ferma(op.id):
            raise ErroreApi(404, "nessuna risposta in corso")
        return {"fermato": True}

    @app.get("/api/consegne/{consegna_id}/immagini/{nome}")
    def immagine_chat(request: Request, consegna_id: str, nome: str):
        op = chi(request)
        if consegna_id == SENZA_CONSEGNA:
            cartella = cartella_senza_consegne(dati, op.id) / "immagini"
        elif ID_CONSEGNA.fullmatch(consegna_id):
            cartella = cartella_consegna(dati, consegna_id) / "immagini"
        else:
            raise ErroreApi(404, "immagine non trovata")
        try:
            ammesso = nome_sicuro(nome) == nome and nome not in (".", "..")
        except NomeNonValido:
            ammesso = False
        p = cartella / nome
        if not ammesso or _VIETATI_NEL_NOME.search(nome) or not p.is_file() or not _dentro(p, cartella):
            raise ErroreApi(404, "immagine non trovata")
        return FileResponse(p, media_type="image/png")

    # --- file ---
    @app.post("/api/file/{file_id}/riprova")
    def riprova(request: Request, file_id: str):
        chi(request)
        f = file_o_404(file_id)
        if not (f.stato == "da_gestire" and f.voce == "errore_tecnico"):
            raise ErroreApi(409, "si può riprovare solo un file in Errore tecnico")
        try:
            request.app.state.lavori.accoda(file_id)
        except TransizioneNonValida:
            raise ErroreApi(409, "si può riprovare solo un file in Errore tecnico") from None
        except Exception as e:
            log.exception("analisi di %s non avviata", file_id)
            _errore_tecnico(coda, file_id, f"analisi non avviata: {e}")
            raise ErroreApi(500, "analisi non avviata") from None
        return {"file": coda.file(file_id).to_dict()}

    @app.get("/api/file/{file_id}/miniatura")
    def miniatura(request: Request, file_id: str):
        chi(request)
        f = file_o_404(file_id)
        p = percorso_miniatura(dati, f)
        if not f.miniatura or not p.is_file() or not _dentro(p, consegne_dir):
            raise ErroreApi(404, "miniatura non disponibile")
        return FileResponse(p, media_type="image/png")

    @app.get("/api/file/{file_id}/scarica")
    def scarica(request: Request, file_id: str):
        chi(request)
        f = file_o_404(file_id)
        p = cartella_consegna(dati, f.consegna) / "originali" / f.nome
        if not p.is_file() or not _dentro(p, consegne_dir):
            raise ErroreApi(404, "file originale non trovato")
        if f.stato == "pronto":
            try:
                coda.passa(file_id, "in_produzione")
            except TransizioneNonValida:
                pass  # già passato da un'altra richiesta
        return FileResponse(p, media_type="application/pdf", filename=f.nome)

    # --- pagina ---
    if INTERFACCIA.is_dir():
        app.mount("/", StaticFiles(directory=INTERFACCIA, html=True), name="interfaccia")
    else:
        @app.get("/")
        def non_compilata():
            return PlainTextResponse(NON_COMPILATA)

    return app


def _registra(coda: Coda, lavori: Lavori, consegne_dir: Path, op: Operatore, nome: str,
              salvati: list[tuple[int, str, Path]], nomi: list[str], rifiutati: list[dict]):
    """Nel threadpool: crea la consegna e per ogni PDF già salvato lo sposta in `originali/`,
    lo aggiunge alla coda e lo manda al motore (in quest'ordine)."""
    k = coda.nuova_consegna(nome, op.id)
    cartella = cartella_consegna(consegne_dir.parent, k.id)  # sempre dall'id casuale, mai dal nome
    if not _dentro(cartella, consegne_dir) or cartella.resolve() == consegne_dir.resolve():
        raise RuntimeError(f"cartella della consegna fuori posto: {cartella}")
    originali = cartella / "originali"
    originali.mkdir(parents=True, exist_ok=True)
    accettati = []
    for i, nome_file, parziale in salvati:
        finale = nome_libero(originali, nome_file)
        destinazione = originali / finale
        if (_VIETATI_NEL_NOME.search(finale) or destinazione.resolve().parent != originali.resolve()):
            parziale.unlink(missing_ok=True)
            rifiutati.append({"nome": nomi[i], "motivo": MOTIVO_NOME})
            continue
        try:
            parziale.replace(destinazione)
        except OSError:
            log.exception("spostamento di %r non riuscito", nomi[i])
            parziale.unlink(missing_ok=True)
            rifiutati.append({"nome": nomi[i], "motivo": MOTIVO_NON_RIUSCITO})
            continue
        f = coda.aggiungi_file(k.id, finale, op.id)
        try:
            lavori.accoda(f.id)
        except Exception as e:
            log.exception("analisi di %s non avviata", f.id)
            _errore_tecnico(coda, f.id, f"analisi non avviata: {e}")
        accettati.append(coda.file(f.id).to_dict())
    return k, accettati


def _errore_tecnico(coda: Coda, file_id: str, motivo: str) -> None:
    """Porta in «Errore tecnico» un file rimasto in arrivo o in elaborazione senza lavoro."""
    try:
        if coda.file(file_id).stato == "in_arrivo":
            coda.passa(file_id, "in_elaborazione")
        if coda.file(file_id).stato == "in_elaborazione":
            coda.passa(file_id, "da_gestire", voce="errore_tecnico", motivo=motivo)
    except Exception:
        log.exception("errore tecnico di %s non registrato", file_id)


def _evento_sse(ev: Evento) -> dict:
    return {"id": str(ev.id), "event": "coda",
            "data": json.dumps({"tipo": ev.tipo, "dati": ev.dati}, ensure_ascii=False)}


async def _flusso(coda: Coda, ultimo: int, durata: float | None):
    """Prima gli eventi dopo `ultimo`, poi quelli nuovi; senza perdite né doppioni: ci si iscrive
    prima di rileggere e si scartano gli eventi in diretta già mandati."""
    loop = asyncio.get_running_loop()
    q: asyncio.Queue[Evento] = asyncio.Queue()

    def ricevi(ev: Evento) -> None:  # gira col lock della coda, in un altro thread: solo passaggio
        try:
            loop.call_soon_threadsafe(q.put_nowait, ev)
        except RuntimeError:  # loop già chiuso
            pass

    fine = None if durata is None else time.monotonic() + durata
    disiscrivi = await run_in_threadpool(coda.iscrivi, ricevi)
    try:
        if ultimo > await run_in_threadpool(coda.ultimo_evento):
            # il browser ha visto più eventi di quelli che il server conosce (dati azzerati o altra cartella)
            yield {"event": "riparti", "data": "{}"}
            return
        for ev in await run_in_threadpool(coda.eventi_dopo, ultimo):
            yield _evento_sse(ev)
            ultimo = ev.id
        while True:
            if fine is None:
                ev = await q.get()
            else:
                resto = fine - time.monotonic()
                if resto <= 0:
                    return
                try:
                    ev = await asyncio.wait_for(q.get(), resto)
                except TimeoutError:
                    return
            if ev.id <= ultimo:
                continue
            yield _evento_sse(ev)
            ultimo = ev.id
    finally:
        disiscrivi()
