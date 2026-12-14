import asyncio
import json
import threading
import time
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import DeltaToolCall, FunctionModel
from pydantic_ai.exceptions import ModelAPIError

from lucy.pagina.chat import Conversazioni
from lucy.pagina.coda import Coda
from lucy.pagina.impostazioni import Impostazioni, Operatore
from lucy.prova.pdf_sintetici import pagina
from lucy.strumenti import Strumenti
from .test_server import BASE, app, client, crea_utenti, entra  # noqa: F401 (fixture)

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def imp(tmp_path, ricette) -> Impostazioni:
    return Impostazioni(dati=tmp_path / "dati", ricette=ricette, utenti=crea_utenti(tmp_path / "utenti.json"))


@pytest.fixture
def op1():
    return Operatore("op1", "Operatore 1", "O1")


@pytest.fixture
def op2():
    return Operatore("op2", "Operatore 2", "O2")


@pytest.fixture
def coda(imp):
    return Coda(imp.dati)


def consegna_con_pdf(coda, imp, operatore, nome_file="buono.pdf"):
    k = coda.nuova_consegna("Prova", operatore.id)
    pagina(imp.dati / "consegne" / k.id / "originali" / nome_file, (500, 700))
    return k


def conversazioni(coda, imp, stream):
    return Conversazioni(coda, imp, FunctionModel(stream_function=stream))


async def tutti(conv, op, messaggio):
    return [e async for e in conv.rispondi(op, messaggio)]


def chiama_poi_rispondi(nome, argomenti, risposta="Fatto.", visti=None):
    async def stream(messages, info):
        ultimo = messages[-1].parts[-1]
        if isinstance(ultimo, ToolReturnPart):
            if visti is not None:
                visti.append(ultimo.content)
            yield risposta
        else:
            yield {0: DeltaToolCall(name=nome, json_args=json.dumps(argomenti))}

    return stream


async def test_risposta_in_streaming(coda, imp, op1):
    async def stream(messages, info):
        yield "Ciao "
        yield "Marco"

    ev = await tutti(conversazioni(coda, imp, stream), op1, "dimmi")
    # il guardiano trattiene il testo e lo manda, approvato, in un solo pezzo
    assert [e for e in ev if e["tipo"] == "testo"] == [{"tipo": "testo", "delta": "Ciao Marco"}]
    assert ev[-1] == {"tipo": "fine"}


async def test_storia_per_operatore(coda, imp, op1, op2):
    visti = []

    async def stream(messages, info):
        visti.append([p.content for m in messages for p in m.parts if isinstance(p, UserPromptPart)])
        yield "ok"

    conv = conversazioni(coda, imp, stream)
    await tutti(conv, op1, "primo")
    await tutti(conv, op1, "secondo")
    await tutti(conv, op2, "altro")
    assert visti == [["primo"], ["primo", "secondo"], ["altro"]]


async def test_fascicolo_e_ultima_consegna(coda, imp, op1, op2):
    consegna_con_pdf(coda, imp, op1, "vecchio.pdf")
    consegna_con_pdf(coda, imp, op2, "altrui.pdf")
    consegna_con_pdf(coda, imp, op1, "nuovo.pdf")
    visti = []
    conv = conversazioni(coda, imp, chiama_poi_rispondi("elenca_file", {}, visti=visti))
    assert conv.consegna_attiva(op1.id).operatore == op1.id
    ev = await tutti(conv, op1, "che file ho?")
    assert ev[-1] == {"tipo": "fine"} and any(e["tipo"] == "strumento" and e["nome"] == "elenca_file" for e in ev)
    testo = json.dumps(visti, ensure_ascii=False)
    assert "nuovo.pdf" in testo and "vecchio.pdf" not in testo and "altrui.pdf" not in testo
    assert all("contenuto" not in e and "file" not in e for e in ev)  # nessun risultato al browser


async def test_senza_consegne(coda, imp, op1):
    visti = []
    conv = conversazioni(coda, imp, chiama_poi_rispondi("elenca_file", {}, visti=visti))
    assert conv.consegna_attiva(op1.id) is None
    ev = await tutti(conv, op1, "che file ho?")
    assert ev[-1] == {"tipo": "fine"}
    assert "buono" not in json.dumps(visti)
    assert (imp.dati / "operatori" / op1.id / "nessuna-consegna").is_dir()


async def test_immagine_ha_url(coda, imp, op1):
    k = consegna_con_pdf(coda, imp, op1)
    conv = conversazioni(coda, imp, chiama_poi_rispondi("mostra_pagina", {"file": "buono.pdf", "pagina": 1}))
    ev = await tutti(conv, op1, "fammi vedere la pagina 1")
    img = next(e for e in ev if e["tipo"] == "immagine")
    assert img["url"].startswith(f"/api/consegne/{k.id}/immagini/") and "pagina 1" in img["didascalia"]


async def test_immagine_senza_consegne(coda, imp, op1):
    from lucy.pagina.chat import SENZA_CONSEGNA

    pagina(imp.dati / "operatori" / op1.id / SENZA_CONSEGNA / "originali" / "x.pdf", (500, 700))
    conv = conversazioni(coda, imp, chiama_poi_rispondi("mostra_pagina", {"file": "x.pdf", "pagina": 1}))
    ev = await tutti(conv, op1, "vedi")
    img = next(e for e in ev if e["tipo"] == "immagine")
    assert img["url"].startswith("/api/consegne/nessuna-consegna/immagini/")


async def test_modello_spento(coda, imp, op1):
    async def stream(messages, info):
        raise ModelAPIError("lm", "connessione rifiutata")
        yield ""

    ev = await tutti(conversazioni(coda, imp, stream), op1, "dimmi")
    assert ev[-1]["tipo"] == "errore" and ev[-1]["messaggio"].startswith("modello non raggiungibile su")
    assert not conversazioni(coda, imp, stream).occupato(op1.id)


def chiama_poi_dorme(secondi):
    """Una chiamata a elenca_file (che arriva subito al browser), poi il modello resta appeso: il testo
    è trattenuto dal guardiano fino a fine risposta, quindi la prima cosa visibile è lo strumento."""
    async def stream(messages, info):
        if isinstance(messages[-1].parts[-1], ToolReturnPart):
            await asyncio.sleep(secondi)
            yield "fine"
        else:
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    return stream


async def test_lock_rilasciato_se_il_flusso_si_chiude(coda, imp, op1):
    conv = conversazioni(coda, imp, chiama_poi_dorme(10))
    gen = conv.rispondi(op1, "dimmi")
    assert (await anext(gen))["tipo"] == "apertura"
    assert (await anext(gen)) == {"tipo": "strumento", "nome": "elenca_file", "frase": "Guardo i file del fascicolo…"}
    assert conv.occupato(op1.id)
    await gen.aclose()
    assert not conv.occupato(op1.id)


def modello_sbaglia_sempre(testo="Ci sono 47 file."):
    async def stream(messages, info):
        yield testo

    return stream


async def test_chat_da_verificare_e_registro(coda, imp, op1):
    k = coda.nuova_consegna("Prova", op1.id)
    ev = await tutti(conversazioni(coda, imp, modello_sbaglia_sempre()), op1, "quanti file ci sono?")
    tipi = [e["tipo"] for e in ev]
    assert tipi == ["apertura", "da_verificare", "testo", "fine"]  # Rifatto non arriva alla pagina
    assert ev[1]["motivi"] and "47" in ev[1]["motivi"][0]
    righe = (imp.dati / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()
    registro = [json.loads(r) for r in righe]
    assert [r["evento"] for r in registro] == ["rifatto", "da_verificare"]
    assert registro[1]["interrotto"] is None
    assert all(r["operatore"] == op1.id and r["consegna"] == k.id and r["modello"] == "function::stream"
               for r in registro)
    assert all(r["motivi"] and r["quando"] for r in registro)
    datetime.fromisoformat(registro[0]["quando"])


async def test_registro_senza_consegna_scrive_null(coda, imp, op1):
    await tutti(conversazioni(coda, imp, modello_sbaglia_sempre()), op1, "quanti file ci sono?")
    registro = [json.loads(r) for r in (imp.dati / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()]
    assert registro and all(r["consegna"] is None for r in registro)


async def test_registro_non_scrivibile_non_ferma_la_chat(coda, imp, op1):
    imp.dati.mkdir(parents=True, exist_ok=True)
    (imp.dati / "guardiano.jsonl").mkdir()  # aprirlo in append dà errore
    ev = await tutti(conversazioni(coda, imp, modello_sbaglia_sempre()), op1, "quanti file ci sono?")
    assert [e["tipo"] for e in ev] == ["apertura", "da_verificare", "testo", "fine"]


def test_chat_senza_operatore_401(app, client):
    assert client.post("/api/chat", json={"messaggio": "dimmi"}).status_code == 401


def test_chat_messaggio_vuoto_400(client):
    entra(client, "op1")
    for corpo in ({"messaggio": "  "}, {}, {"messaggio": 3}):
        assert client.post("/api/chat", json=corpo).status_code == 400


def leggi_chat(client, messaggio):
    eventi = []
    with client.stream("POST", "/api/chat", json={"messaggio": messaggio}) as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        ev = {}
        for riga in r.iter_lines():
            if riga == "":
                if ev:
                    eventi.append(ev)
                ev = {}
            elif not riga.startswith(":"):
                c, _, v = riga.partition(":")
                ev[c] = v.lstrip(" ")
    return eventi


def test_chat_http_in_streaming(client):
    entra(client, "op1")
    eventi = leggi_chat(client, "dimmi")
    assert all(e["event"] == "chat" for e in eventi)
    dati = [json.loads(e["data"]) for e in eventi]
    assert dati[-1] == {"tipo": "fine"} and any(d["tipo"] == "testo" for d in dati)
    # finita la risposta si può riscrivere
    assert json.loads(leggi_chat(client, "ancora")[-1]["data"]) == {"tipo": "fine"}


def test_chat_409_se_occupato(app, client):
    entra(client, "op1")
    lock = app.state.conversazioni._lock("op1")

    async def prendi():
        await lock.acquire()

    asyncio.run(prendi())  # lock asyncio non legato a un loop finché non è conteso
    r = client.post("/api/chat", json={"messaggio": "dimmi"})
    assert r.status_code == 409 and r.json() == {"errore": "Lucy sta ancora rispondendo"}


def test_immagine_servita_e_nome_non_ammesso(app, client, imp):
    entra(client, "op1")
    k = app.state.coda.nuova_consegna("Prova", "op1")
    img = imp.dati / "consegne" / k.id / "immagini"
    img.mkdir(parents=True)
    (img / "a.png").write_bytes(b"\x89PNG")
    r = client.get(f"/api/consegne/{k.id}/immagini/a.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    for nome in ("..%2Fcoda.json", "%2E%2E", "a.png%2F..%2Fa.png", "manca.png"):
        assert client.get(f"/api/consegne/{k.id}/immagini/{nome}").status_code == 404
    assert client.get("/api/consegne/../immagini/a.png").status_code == 404
    assert client.get("/api/consegne/ZZ/immagini/a.png").status_code == 404


def test_immagine_senza_consegna(client, imp):
    entra(client, "op1")
    img = imp.dati / "operatori" / "op1" / "nessuna-consegna" / "immagini"
    img.mkdir(parents=True)
    (img / "b.png").write_bytes(b"\x89PNG")
    assert client.get("/api/consegne/nessuna-consegna/immagini/b.png").status_code == 200
    entra(client, "op2")
    assert client.get("/api/consegne/nessuna-consegna/immagini/b.png").status_code == 404


def test_immagine_401(client):
    assert client.get("/api/consegne/nessuna-consegna/immagini/b.png").status_code == 401


def test_modello_finto(tmp_path, ricette, monkeypatch):
    from fastapi.testclient import TestClient
    from lucy.pagina.server import crea_app

    monkeypatch.setenv("LUCY_MODELLO_FINTO", "1")
    monkeypatch.setenv("LUCY_MODELLO_URL", "http://127.0.0.1:1/v1")
    a = crea_app(Impostazioni(dati=tmp_path / "d", ricette=ricette, utenti=crea_utenti(tmp_path / "utenti.json")))
    with TestClient(a, base_url=BASE) as c:
        entra(c, "op1")
        dati = [json.loads(e["data"]) for e in leggi_chat(c, "dimmi")]
    assert "".join(d.get("delta", "") for d in dati) == "Ciao, sono Lucy (modello finto per le prove)."


async def test_il_modello_vede_il_nome_della_consegna(coda, imp, op1):
    consegna_con_pdf(coda, imp, op1)  # nome «Prova»
    viste = []

    async def stream(messages, info):
        viste.append(info.instructions)
        yield "ok"

    await tutti(conversazioni(coda, imp, stream), op1, "dimmi")
    assert "Fascicolo aperto: Prova." in viste[0]


async def test_il_modello_senza_consegne_vede_un_nome_parlante(coda, imp, op1):
    viste = []

    async def stream(messages, info):
        viste.append(info.instructions)
        yield "ok"

    await tutti(conversazioni(coda, imp, stream), op1, "dimmi")
    assert "Fascicolo aperto: nessuna consegna ancora." in viste[0]


class _Http:
    """Una richiesta POST /api/chat guidata a mano sull'app ASGI, per poter staccare il browser a metà."""

    def __init__(self, app, messaggio="dimmi"):
        self.app, self.stato, self.pezzi = app, None, []
        self.stacca = asyncio.Event()
        self.corpo = json.dumps({"messaggio": messaggio}).encode()
        self.arrivato = asyncio.Event()

    async def _receive(self):
        if self.corpo is not None:
            c, self.corpo = self.corpo, None
            return {"type": "http.request", "body": c, "more_body": False}
        await self.stacca.wait()
        return {"type": "http.disconnect"}

    async def _send(self, m):
        if m["type"] == "http.response.start":
            self.stato = m["status"]
        elif m["type"] == "http.response.body":
            self.pezzi.append(m.get("body", b""))
            self.arrivato.set()

    async def avvia(self):
        token = self.app.state.sessioni.crea("op1")
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST",
                 "scheme": "http", "path": "/api/chat", "raw_path": b"/api/chat", "query_string": b"",
                 "root_path": "", "client": ("127.0.0.1", 1), "server": ("127.0.0.1", 8100),
                 "headers": [(b"host", b"127.0.0.1:8100"), (b"content-type", b"application/json"),
                             (b"content-length", str(len(self.corpo)).encode()), (b"cookie", f"sessione={token}".encode())]}
        self.compito = asyncio.create_task(self.app(scope, self._receive, self._send))

    async def attendi_testo(self):
        while b"elenca_file" not in b"".join(self.pezzi):
            self.arrivato.clear()
            await asyncio.wait_for(self.arrivato.wait(), 5)


async def test_http_seconda_richiesta_409_mentre_la_prima_scrive(app):
    app.state.conversazioni.modello = FunctionModel(stream_function=chiama_poi_dorme(30))
    prima = _Http(app)
    await prima.avvia()
    await prima.attendi_testo()
    seconda = _Http(app)
    await seconda.avvia()
    await asyncio.wait_for(seconda.compito, 5)
    assert seconda.stato == 409 and b"Lucy sta ancora rispondendo" in b"".join(seconda.pezzi)
    prima.stacca.set()
    await asyncio.wait_for(prima.compito, 5)


async def test_http_dopo_il_distacco_del_browser_si_puo_riscrivere(app):
    app.state.conversazioni.modello = FunctionModel(stream_function=chiama_poi_dorme(30))
    prima = _Http(app)
    await prima.avvia()
    await prima.attendi_testo()
    prima.stacca.set()  # il browser se ne va
    await asyncio.wait_for(prima.compito, 5)
    for _ in range(50):  # il compito annullato rilascia il lucchetto
        if not app.state.conversazioni.occupato("op1"):
            break
        await asyncio.sleep(0.05)
    assert not app.state.conversazioni.occupato("op1")
    async def veloce(messages, info):
        yield "ok"

    app.state.conversazioni.modello = FunctionModel(stream_function=veloce)
    seconda = _Http(app)
    await seconda.avvia()
    await asyncio.wait_for(seconda.compito, 5)
    assert seconda.stato == 200


# --- piano 2, task 3: frasi di stato, Ferma, tempi ---------------------------------------

def dati_chat(client, messaggio="dimmi"):
    return [json.loads(e["data"]) for e in leggi_chat(client, messaggio)]


def test_sse_apertura_per_prima(client):
    entra(client, "op1")
    dati = dati_chat(client)
    assert dati[0]["tipo"] == "apertura" and dati[0]["testo"] and dati[-1] == {"tipo": "fine"}


def test_sse_strumento_con_frase(app, client, imp):
    entra(client, "op1")
    k = app.state.coda.nuova_consegna("Prova", "op1")
    pagina(imp.dati / "consegne" / k.id / "originali" / "P04.pdf", (500, 700))
    app.state.conversazioni.modello = FunctionModel(
        stream_function=chiama_poi_rispondi("analizza", {"file": "P04.pdf"}, "Controllato."))
    strumenti = [d for d in dati_chat(client) if d["tipo"] == "strumento"]
    assert strumenti == [{"tipo": "strumento", "nome": "analizza", "frase": "Verifico P04.pdf…"}]


def test_aperture_diverse_per_lo_stesso_operatore(client):
    entra(client, "op1")
    prime = [dati_chat(client)[0]["testo"] for _ in range(2)]
    assert prime[0] != prime[1]


@pytest.fixture
def strumento_lento(monkeypatch):
    """elenca_file resta appeso in un thread finché il test non lo libera."""
    via = threading.Event()
    monkeypatch.setattr(Strumenti, "elenca_file", lambda self: via.wait(30) and {"file": []})
    yield via
    via.set()


def _aspetta(condizione, secondi=10):
    fine = time.monotonic() + secondi
    while not condizione():
        assert time.monotonic() < fine, "condizione non raggiunta"
        time.sleep(0.02)


def test_ferma_chiude_il_turno_e_libera_il_lucchetto(app, client, strumento_lento):
    entra(client, "op1")
    app.state.conversazioni.modello = FunctionModel(stream_function=chiama_poi_dorme(0))
    risultato = {}

    def flusso():
        risultato["dati"] = dati_chat(client)

    t = threading.Thread(target=flusso)
    t.start()
    _aspetta(lambda: app.state.conversazioni.occupato("op1"))
    time.sleep(0.5)  # il modello ha chiamato lo strumento, che è appeso
    r = client.post("/api/chat/ferma")
    assert r.status_code == 200 and r.json() == {"fermato": True}
    t.join(10)
    assert not t.is_alive()
    tipi = [d["tipo"] for d in risultato["dati"]]
    assert tipi[0] == "apertura" and tipi[-3:] == ["fermato", "testo", "fine"]
    assert risultato["dati"][-2]["delta"] == "Mi sono fermata."
    _aspetta(lambda: not app.state.conversazioni.occupato("op1"))
    strumento_lento.set()  # il risultato tardivo non produce altro
    app.state.conversazioni.modello = FunctionModel(stream_function=_risposta_ok)
    assert dati_chat(client)[-1] == {"tipo": "fine"}  # niente 409
    registro = [json.loads(r) for r in (imp_dati(app) / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["evento"] for r in registro] == ["fermato"] and registro[0]["motivi"] == []


async def _risposta_ok(messages, info):
    yield "ok"


def imp_dati(app):
    return app.state.impostazioni.dati


def test_ferma_senza_turno_404_e_il_turno_dopo_non_si_ferma(client):
    entra(client, "op1")
    r = client.post("/api/chat/ferma")
    assert r.status_code == 404 and r.json() == {"errore": "nessuna risposta in corso"}
    dati = dati_chat(client)
    assert "fermato" not in [d["tipo"] for d in dati] and dati[-1] == {"tipo": "fine"}
    assert client.post("/api/chat/ferma").status_code == 404  # finito il turno, di nuovo nessuna risposta


def test_ferma_senza_operatore_401(client):
    assert client.post("/api/chat/ferma").status_code == 401


def test_ferma_da_altra_scheda(app, client, strumento_lento):
    entra(client, "op1")
    app.state.conversazioni.modello = FunctionModel(stream_function=chiama_poi_dorme(0))
    risultato = {}
    t = threading.Thread(target=lambda: risultato.update(dati=dati_chat(client)))
    t.start()
    _aspetta(lambda: app.state.conversazioni.occupato("op1"))
    time.sleep(0.5)
    with TestClient(app, base_url=BASE) as altra:  # seconda scheda, stesso cookie
        altra.cookies.set("sessione", client.cookies.get("sessione"))
        assert altra.post("/api/chat/ferma").status_code == 200
    t.join(10)
    assert not t.is_alive() and risultato["dati"][-1] == {"tipo": "fine"}
    assert "fermato" in [d["tipo"] for d in risultato["dati"]]


async def test_bloccato_nel_registro(coda, imp, op1):
    imp.passo_massimo_secondi = 1

    async def muto(messages, info):
        await asyncio.sleep(30)
        yield "mai"

    ev = await tutti(conversazioni(coda, imp, muto), op1, "dimmi")
    assert [e["tipo"] for e in ev] == ["apertura", "bloccato", "testo", "fine"]
    registro = [json.loads(r) for r in (imp.dati / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["evento"] for r in registro] == ["bloccato"]
    assert registro[0]["motivi"] == ["nessuna risposta dal modello per 1 s"]


def test_configurazione_conferma_secondi(client, monkeypatch):
    assert client.get("/api/configurazione").json()["conferma_secondi"] == 30
    monkeypatch.delenv("LUCY_CONFERMA_SECONDI", raising=False)
    i = Impostazioni.da_ambiente()
    assert (i.conferma_secondi, i.passo_massimo_secondi, i.file_massimo_secondi) == (30, 180, 600)
    monkeypatch.setenv("LUCY_CONFERMA_SECONDI", "5")
    monkeypatch.setenv("LUCY_PASSO_MASSIMO_SECONDI", "7")
    monkeypatch.setenv("LUCY_FILE_MASSIMO_SECONDI", "9")
    i = Impostazioni.da_ambiente()
    assert (i.conferma_secondi, i.passo_massimo_secondi, i.file_massimo_secondi) == (5, 7, 9)
    monkeypatch.setenv("LUCY_CONFERMA_SECONDI", "0")
    with pytest.raises(ValueError, match="LUCY_CONFERMA_SECONDI"):
        Impostazioni.da_ambiente()


def sbaglia_poi_resta_muto(prima_di_tacere=lambda: None):
    """Primo giro: un numero inventato; nel rifacimento chiama `prima_di_tacere()` e poi non dice niente."""

    async def stream(messages, info):
        if any(isinstance(p, UserPromptPart) and str(p.content).startswith("[controllo automatico]")
               for m in messages for p in m.parts):
            prima_di_tacere()
            await asyncio.sleep(30)
        yield "Ci sono 47 file."

    return stream


async def test_rifacimento_bloccato_nel_registro(coda, imp, op1):
    imp.passo_massimo_secondi = 1
    ev = await tutti(conversazioni(coda, imp, sbaglia_poi_resta_muto()), op1, "quanti file ci sono?")
    assert [e["tipo"] for e in ev] == ["apertura", "da_verificare", "testo", "fine"]
    registro = [json.loads(r) for r in (imp.dati / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["evento"] for r in registro] == ["rifatto", "da_verificare"]
    assert registro[1]["interrotto"] == "bloccato"


async def test_rifacimento_fermato_nel_registro(coda, imp, op1):
    conv = Conversazioni(coda, imp, None)
    conv.modello = FunctionModel(stream_function=sbaglia_poi_resta_muto(lambda: conv.ferma(op1.id)))
    ev = await tutti(conv, op1, "quanti file ci sono?")
    assert [e["tipo"] for e in ev] == ["apertura", "da_verificare", "testo", "fine"]
    registro = [json.loads(r) for r in (imp.dati / "guardiano.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["evento"] for r in registro] == ["rifatto", "da_verificare"]
    assert registro[1]["interrotto"] == "fermato"
