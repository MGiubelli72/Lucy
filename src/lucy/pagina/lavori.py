"""Lavori del motore: l'analisi all'arrivo di ogni PDF, in un processo separato, un file alla volta.

Il motore gira in un `ProcessPoolExecutor` con un solo processo figlio (contesto `spawn`): il
rendering resta in serie e, se il motore muore (memoria, crash di una libreria), il server resta in
piedi. Alla fine di ogni lavoro una callback (in un thread dell'executor) salva il caso nel
fascicolo della consegna e sposta il file nella coda con `stato_da_caso`.

Le callback dei futuri non fanno nulla nel thread interno del pool (che in caso di crollo le chiama
con il lock interno del pool preso): passano la fine del lavoro a un thread dedicato, così il lock
di `Lavori` e quello del pool non si prendono mai in ordine inverso.

Se il processo figlio muore, `ProcessPoolExecutor` fa fallire con `BrokenProcessPool` tutti i
lavori ancora aperti in quel pool. Con un solo processo e una coda FIFO il lavoro in corso è il più
vecchio fra quelli aperti: solo quello va in «Errore tecnico»; gli altri si rimandano a un pool nuovo.
"""

from __future__ import annotations

import logging
import multiprocessing
import threading
from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from typing import Callable

from lucy.fascicolo import Fascicolo
from lucy.pagina.coda import Coda, FileCoda, stato_da_caso

RICETTA_ARRIVO = "grande_formato_senza_misure.json"
MAX_PX_MINIATURA = 320
MOTIVO_CARICAMENTO = "caricamento non completato: ricarica il file"

log = logging.getLogger(__name__)


def cartella_consegna(dati: Path, consegna_id: str) -> Path:
    return Path(dati) / "consegne" / consegna_id


def percorso_miniatura(dati: Path, f: FileCoda) -> Path:
    return cartella_consegna(dati, f.consegna) / "immagini" / f"miniatura-{f.id}.png"


def _percorso_pdf(dati: Path, f: FileCoda) -> Path:
    return cartella_consegna(dati, f.consegna) / "originali" / f.nome


def analizza_file(pdf: str, ricette: str, miniatura: str) -> dict:
    """Eseguita nel processo figlio (argomenti solo stringhe): analisi con la ricetta d'arrivo e
    miniatura della pagina 1. Se il disegno fallisce la miniatura manca, senza errore."""
    from preflight.engine import run_job
    from preflight.recipe import load_recipe

    from lucy.immagini import pagina

    ricetta = load_recipe(Path(ricette) / RICETTA_ARRIVO)
    caso = run_job(Path(pdf), ricetta, {}, channel="graphic-ai")
    try:
        img = pagina(Path(pdf), 1, max_px=MAX_PX_MINIATURA)
        Path(miniatura).parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGB").save(miniatura, "PNG")
        fatta = True
    except Exception as e:  # PDF illeggibile, pagina vuota, disco: la miniatura è facoltativa
        log.info("miniatura non disegnata per %s: %s", pdf, e)
        fatta = False
    return {"caso": caso.to_dict(), "miniatura": fatta}


def _motivo_eccezione(e: BaseException) -> str:
    return f"il motore si è fermato: {type(e).__name__}: {e}"


def _nuovo_pool() -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))


class Lavori:
    def __init__(self, coda: Coda, dati: Path, ricette: Path,
                 funzione: Callable[[str, str, str], dict] = analizza_file):
        self._coda = coda
        self._dati = Path(dati)
        self._ricette = Path(ricette)
        self._funzione = funzione
        self._cond = threading.Condition()
        self._pool = _nuovo_pool()
        # un solo thread per le fini dei lavori: in ordine, mai nel thread interno del pool
        self._fini = ThreadPoolExecutor(max_workers=1, thread_name_prefix="lucy-lavori")
        # lavori aperti, in ordine d'invio: future -> (file_id, pool in cui gira)
        self._aperti: dict[Future, tuple[str, ProcessPoolExecutor]] = {}
        # pool rotto -> lavoro che lo ha rotto; la voce sparisce quando il pool non ha più lavori aperti
        self._colpevoli: dict[ProcessPoolExecutor, Future] = {}
        self._chiuso = False

    # --- interfaccia ---
    def accoda(self, file_id: str) -> None:
        """Mette il file in elaborazione e lo manda al motore.

        Da «In arrivo» o da «Errore tecnico» (Riprova) passa a `in_elaborazione`; se è già
        `in_elaborazione` (ripresa dopo un riavvio) lo manda senza transizione. Negli altri stati
        `TransizioneNonValida` arriva al chiamante."""
        f = self._coda.file(file_id)
        if f.stato != "in_elaborazione":
            self._coda.passa(file_id, "in_elaborazione")
        self._invia(file_id)

    def riprendi(self) -> int:
        """All'avvio: rimanda al motore i file `in_elaborazione` e quelli `in_arrivo` col PDF;
        un `in_arrivo` senza PDF va in «Errore tecnico». Restituisce quanti file ha rimandato."""
        n = 0
        for f in self._coda.elenco():
            if f.stato == "in_elaborazione":
                self.accoda(f.id)
                n += 1
            elif f.stato == "in_arrivo":
                if _percorso_pdf(self._dati, f).is_file():
                    self.accoda(f.id)
                    n += 1
                else:
                    self._coda.passa(f.id, "in_elaborazione")
                    self._errore(f.id, MOTIVO_CARICAMENTO)
        return n

    def attendi(self, timeout: float) -> None:
        """Aspetta che non ci siano lavori in attesa o in corso (per i test)."""
        with self._cond:
            if not self._cond.wait_for(lambda: not self._aperti, timeout):
                raise TimeoutError(f"{len(self._aperti)} lavori ancora aperti dopo {timeout} s")

    def chiudi(self) -> None:
        """Annulla i lavori in attesa (restano `in_elaborazione`: li riprende `riprendi`) e aspetta
        la fine di quello in corso e delle loro callback."""
        with self._cond:
            self._chiuso = True
            pool = self._pool
        pool.shutdown(wait=True, cancel_futures=True)
        self._fini.shutdown(wait=True)

    # --- interno ---
    def _invia(self, file_id: str, sostituisce: Future | None = None) -> None:
        """Manda il file al motore; `sostituisce` è il lavoro fallito che questo rimpiazza (esce
        dagli aperti solo quando il nuovo è dentro, così `attendi` non vede un vuoto)."""
        f = self._coda.file(file_id)
        Fascicolo(cartella_consegna(self._dati, f.consegna))  # crea le cartelle se mancano
        argomenti = (str(_percorso_pdf(self._dati, f)), str(self._ricette),
                     str(percorso_miniatura(self._dati, f)))
        with self._cond:
            if self._chiuso:
                raise RuntimeError("i lavori sono chiusi")
            # già in coda nel motore: niente doppioni (un lavoro già finito non conta: la sua
            # callback può essere ancora in corso quando arriva la Riprova)
            if any(fid == file_id for fu, (fid, _) in self._aperti.items()
                   if fu is not sostituisce and not fu.done()):
                return
            try:
                futuro = self._pool.submit(self._funzione, *argomenti)
            except (BrokenProcessPool, RuntimeError):
                self._sostituisci_pool(self._pool)
                futuro = self._pool.submit(self._funzione, *argomenti)
            self._aperti[futuro] = (file_id, self._pool)
            if sostituisce is not None:
                self._aperti.pop(sostituisce, None)
        futuro.add_done_callback(self._passa_la_fine)

    def _passa_la_fine(self, futuro: Future) -> None:
        """Gira nel thread interno del pool (anche con il suo lock preso): non tocca `_cond`."""
        try:
            self._fini.submit(self._fine, futuro)
        except RuntimeError:  # thread delle fini già chiuso: lo si gestisce qui
            self._fine(futuro)

    def _sostituisci_pool(self, rotto: ProcessPoolExecutor) -> None:
        """Con il lock preso: se `rotto` è ancora il pool attuale ne crea uno nuovo (il pool rotto
        si ripulisce da solo)."""
        if self._pool is rotto and not self._chiuso:
            self._pool = _nuovo_pool()

    def _fine(self, futuro: Future) -> None:
        with self._cond:
            file_id, pool = self._aperti[futuro]
        try:
            if futuro.cancelled():
                return  # chiusura: il file resta in_elaborazione e lo riprende riprendi()
            e = futuro.exception()
            if isinstance(e, BrokenProcessPool):
                self._pool_rotto(futuro, file_id, pool, e)
            elif e is not None:
                self._errore(file_id, _motivo_eccezione(e))
            else:
                self._esito(file_id, futuro.result())
        except Exception as e:
            log.exception("fine del lavoro di %s non registrata", file_id)
            try:
                self._errore(file_id, f"il risultato dell'analisi non si è potuto salvare: {e}")
            except Exception:
                log.exception("anche l'errore tecnico di %s non si è potuto registrare", file_id)
        finally:
            with self._cond:
                self._aperti.pop(futuro, None)
                if pool in self._colpevoli and not any(p is pool for _, p in self._aperti.values()):
                    del self._colpevoli[pool]
                self._cond.notify_all()

    def _pool_rotto(self, futuro: Future, file_id: str, pool: ProcessPoolExecutor,
                    e: BrokenProcessPool) -> None:
        with self._cond:
            colpevole = self._colpevoli.get(pool)
            if colpevole is None:
                # un solo processo e coda FIFO: era in corso il più vecchio lavoro non riuscito
                colpevole = next(fu for fu, (_, p) in self._aperti.items()
                                 if p is pool and not (fu.done() and not fu.cancelled()
                                                       and fu.exception() is None))
                self._colpevoli[pool] = colpevole
            self._sostituisci_pool(pool)
            chiuso = self._chiuso
        if futuro is colpevole:
            self._errore(file_id, _motivo_eccezione(e))
        elif not chiuso:
            # resta in_elaborazione e torna al motore, nel pool nuovo
            self._invia(file_id, sostituisce=futuro)

    def _esito(self, file_id: str, risultato: dict) -> None:
        f = self._coda.file(file_id)
        caso = risultato["caso"]
        Fascicolo(cartella_consegna(self._dati, f.consegna)).salva_caso(f.nome, caso)
        stato, voce, motivo, problemi = stato_da_caso(caso)
        self._coda.passa(file_id, stato, voce=voce, motivo=motivo, problemi=problemi,
                         miniatura=bool(risultato.get("miniatura")))

    def _errore(self, file_id: str, motivo: str) -> None:
        self._coda.passa(file_id, "da_gestire", voce="errore_tecnico", motivo=motivo)
