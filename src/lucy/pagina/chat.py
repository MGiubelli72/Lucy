"""Conversazioni di Lucy con gli operatori: una per operatore, sul fascicolo della sua ultima consegna.

La storia sta in memoria (si perde al riavvio: accettato nella tappa 1; PostgreSQL arriva nella tappa 2).
Ai browser non arrivano mai i risultati degli strumenti: sono per il modello.

Immagini: per una consegna vera l'URL è `/api/consegne/<id>/immagini/<file>`. Senza consegne il fascicolo è
`dati/operatori/<operatore>/nessuna-consegna` e al posto dell'id si usa `SENZA_CONSEGNA`: gli id veri sono
12 cifre esadecimali, quindi non può collidere; la risposta dipende dall'operatore del cookie.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from pydantic_ai.messages import ModelMessage
from pydantic_ai.models import Model
from starlette.concurrency import run_in_threadpool

from lucy.agente import (Apertura, Bloccato, Chiamata, DaVerificare, ErroreModello, Fermato, Fine, Immagine, Lucy,
                         Rifatto, Testo)
from lucy.fascicolo import Fascicolo
from lucy.pagina.arrivo import nome_sicuro
from lucy.pagina.coda import Coda, Consegna
from lucy.pagina.impostazioni import Impostazioni, Operatore
from lucy.pagina.lavori import cartella_consegna
from lucy.stato import frase_strumento
from lucy.correzioni import TabellaCorrezioni
from lucy.strumenti import Strumenti, tabella_verificata

REGISTRO_GUARDIANO = "guardiano.jsonl"
SENZA_CONSEGNA = "nessuna-consegna"
ID_CONSEGNA = re.compile(r"[0-9a-f]{12}")
_ID_OPERATORE = re.compile(r"[A-Za-z0-9_-]+")
log = logging.getLogger(__name__)


class _FascicoloConNome(Fascicolo):
    """Fascicolo che si presenta col nome della consegna (quello che l'operatore conosce), non con quello
    della cartella (un id casuale)."""

    def __init__(self, radice: Path, nome: str):
        super().__init__(radice)
        self._nome_mostrato = nome

    @property
    def nome(self) -> str:
        return self._nome_mostrato


class Occupato(Exception):
    """L'operatore ha già una risposta di Lucy in corso."""


def cartella_senza_consegne(dati: Path, operatore_id: str) -> Path:
    """`dati/operatori/<id>/nessuna-consegna`, con l'id controllato e il percorso verificato."""
    if not _ID_OPERATORE.fullmatch(operatore_id) or nome_sicuro(operatore_id) != operatore_id:
        raise ValueError(f"id operatore non ammesso: {operatore_id!r}")
    radice = (Path(dati) / "operatori").resolve()
    cartella = radice / operatore_id / SENZA_CONSEGNA
    assert cartella.resolve().is_relative_to(radice), cartella
    return cartella


class Conversazioni:
    def __init__(self, coda: Coda, imp: Impostazioni, modello: Model, tabella: TabellaCorrezioni | None = None):
        """La tabella delle correzioni si carica e verifica qui, una volta: se non è valida la pagina non
        parte (TabellaNonValida), invece di fallire a ogni messaggio."""
        self.coda, self.imp, self.modello = coda, imp, modello
        self.tabella = tabella if tabella is not None else tabella_verificata()
        self._storie: dict[str, list[ModelMessage]] = {}
        self._lucchetti: dict[str, asyncio.Lock] = {}
        self._fermi: dict[str, asyncio.Event] = {}  # un Event nuovo per ogni turno, finché dura
        self._turni: dict[str, int] = {}  # turni già fatti per operatore: ruota la frase di apertura

    def _lock(self, operatore_id: str) -> asyncio.Lock:
        return self._lucchetti.setdefault(operatore_id, asyncio.Lock())

    def occupato(self, operatore_id: str) -> bool:
        return self._lock(operatore_id).locked()

    def ferma(self, operatore_id: str) -> bool:
        """Chiede di fermare il turno in corso dell'operatore: False se non ce n'è nessuno."""
        evento = self._fermi.get(operatore_id)
        if evento is None:
            return False
        evento.set()
        return True

    def consegna_attiva(self, operatore_id: str) -> Consegna | None:
        """L'ultima consegna creata dall'operatore (a parità di istante, la più recente nell'elenco)."""
        sue = [(k.creata, i, k) for i, k in enumerate(self.coda.consegne()) if k.operatore == operatore_id]
        return max(sue, key=lambda t: t[:2])[2] if sue else None

    def _fascicolo(self, op: Operatore) -> tuple[Fascicolo, str]:
        """Fascicolo e id da mettere negli URL delle immagini."""
        k = self.consegna_attiva(op.id)
        if k is None:
            return (_FascicoloConNome(cartella_senza_consegne(Path(self.imp.dati), op.id), "nessuna consegna ancora"),
                    SENZA_CONSEGNA)
        return _FascicoloConNome(cartella_consegna(Path(self.imp.dati), k.id), k.nome), k.id

    def _registra(self, evento: str, motivi: list[str], op: Operatore, consegna: Consegna | None,
                  **altro) -> None:
        """Una riga in `dati/guardiano.jsonl` (con i campi di `altro`). Un errore di scrittura non deve fermare
        la chat."""
        riga = {"quando": datetime.now().isoformat(timespec="seconds"), "operatore": op.id,
                "consegna": consegna.id if consegna else None, "evento": evento, "motivi": motivi,
                "modello": self.modello.model_name, **altro}
        try:
            percorso = Path(self.imp.dati) / REGISTRO_GUARDIANO
            percorso.parent.mkdir(parents=True, exist_ok=True)
            with percorso.open("a", encoding="utf-8") as f:
                f.write(json.dumps(riga, ensure_ascii=False) + "\n")
        except Exception as e:  # noqa: BLE001
            log.warning("registro del guardiano non scrivibile: %s", e)

    async def rispondi(self, op: Operatore, messaggio: str) -> AsyncIterator[dict]:
        lock = self._lock(op.id)
        if lock.locked():  # controllo e presa senza await in mezzo: atomici nel loop
            raise Occupato(op.id)
        await lock.acquire()
        try:
            ferma = self._fermi[op.id] = asyncio.Event()  # nuovo a ogni turno: un Ferma vecchio non lo tocca
            fascicolo, id_url = await run_in_threadpool(self._fascicolo, op)
            consegna = await run_in_threadpool(self.consegna_attiva, op.id)
            turno = self._turni.get(op.id, 0)
            self._turni[op.id] = turno + 1
            lucy = Lucy(Strumenti(fascicolo, self.imp.ricette, self.tabella), self.modello, operatore=op.nome,
                        passo_massimo_s=self.imp.passo_massimo_secondi, turno_iniziale=turno)
            async for e in lucy.rispondi(messaggio, self._storie.get(op.id), ferma):
                if isinstance(e, Apertura):
                    yield {"tipo": "apertura", "testo": e.testo}
                elif isinstance(e, Fermato):
                    self._registra("fermato", [], op, consegna)
                    yield {"tipo": "fermato"}
                elif isinstance(e, Bloccato):
                    self._registra("bloccato", [f"nessuna risposta dal modello per {e.secondi:.0f} s"], op,
                                   consegna)
                    yield {"tipo": "bloccato"}
                elif isinstance(e, Testo):
                    yield {"tipo": "testo", "delta": e.delta}
                elif isinstance(e, Rifatto):  # alla pagina non arriva: resta nel registro
                    self._registra("rifatto", e.motivi, op, consegna)
                elif isinstance(e, DaVerificare):
                    # interrotto: "fermato"/"bloccato" se il rifacimento è stato interrotto, altrimenti null
                    self._registra("da_verificare", e.motivi, op, consegna, interrotto=e.interrotto)
                    yield {"tipo": "da_verificare", "motivi": e.motivi}
                elif isinstance(e, Chiamata):
                    yield {"tipo": "strumento", "nome": e.strumento, "frase": frase_strumento(e.strumento, e.argomenti)}
                elif isinstance(e, Immagine):
                    yield {"tipo": "immagine", "url": f"/api/consegne/{id_url}/immagini/{quote(e.file)}",
                           "didascalia": e.didascalia}
                elif isinstance(e, Fine):
                    self._fermi.pop(op.id, None)  # risposta completa: un Ferma tardivo non c'entra più
                    self._storie[op.id] = e.storia
                    yield {"tipo": "fine"}
                elif isinstance(e, ErroreModello):
                    yield {"tipo": "errore", "messaggio": e.messaggio}
                # i Risultato degli strumenti restano al modello
        finally:
            self._fermi.pop(op.id, None)
            lock.release()
