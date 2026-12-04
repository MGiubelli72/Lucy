"""Conversazioni di Lucy con gli operatori: una per operatore, sul fascicolo della sua ultima consegna.

La storia sta in memoria (si perde al riavvio: accettato nella tappa 1; PostgreSQL arriva nella tappa 2).
Ai browser non arrivano mai i risultati degli strumenti: sono per il modello.

Immagini: per una consegna vera l'URL è `/api/consegne/<id>/immagini/<file>`. Senza consegne il fascicolo è
`dati/operatori/<operatore>/nessuna-consegna` e al posto dell'id si usa `SENZA_CONSEGNA`: gli id veri sono
12 cifre esadecimali, quindi non può collidere; la risposta dipende dall'operatore del cookie.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator
from pathlib import Path
from urllib.parse import quote

from pydantic_ai.messages import ModelMessage
from pydantic_ai.models import Model
from starlette.concurrency import run_in_threadpool

from lucy.agente import Chiamata, ErroreModello, Fine, Immagine, Lucy, Testo
from lucy.fascicolo import Fascicolo
from lucy.pagina.arrivo import nome_sicuro
from lucy.pagina.coda import Coda, Consegna
from lucy.pagina.impostazioni import Impostazioni, Operatore
from lucy.pagina.lavori import cartella_consegna
from lucy.strumenti import Strumenti

SENZA_CONSEGNA = "nessuna-consegna"
ID_CONSEGNA = re.compile(r"[0-9a-f]{12}")
_ID_OPERATORE = re.compile(r"[A-Za-z0-9_-]+")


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
    def __init__(self, coda: Coda, imp: Impostazioni, modello: Model):
        self.coda, self.imp, self.modello = coda, imp, modello
        self._storie: dict[str, list[ModelMessage]] = {}
        self._lucchetti: dict[str, asyncio.Lock] = {}

    def _lock(self, operatore_id: str) -> asyncio.Lock:
        return self._lucchetti.setdefault(operatore_id, asyncio.Lock())

    def occupato(self, operatore_id: str) -> bool:
        return self._lock(operatore_id).locked()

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

    async def rispondi(self, op: Operatore, messaggio: str) -> AsyncIterator[dict]:
        lock = self._lock(op.id)
        if lock.locked():  # controllo e presa senza await in mezzo: atomici nel loop
            raise Occupato(op.id)
        await lock.acquire()
        try:
            fascicolo, id_url = await run_in_threadpool(self._fascicolo, op)
            lucy = Lucy(Strumenti(fascicolo, self.imp.ricette), self.modello, operatore=op.nome)
            async for e in lucy.rispondi(messaggio, self._storie.get(op.id)):
                if isinstance(e, Testo):
                    yield {"tipo": "testo", "delta": e.delta}
                elif isinstance(e, Chiamata):
                    yield {"tipo": "strumento", "nome": e.strumento}
                elif isinstance(e, Immagine):
                    yield {"tipo": "immagine", "url": f"/api/consegne/{id_url}/immagini/{quote(e.file)}",
                           "didascalia": e.didascalia}
                elif isinstance(e, Fine):
                    self._storie[op.id] = e.storia
                    yield {"tipo": "fine"}
                elif isinstance(e, ErroreModello):
                    yield {"tipo": "errore", "messaggio": e.messaggio}
                # i Risultato degli strumenti restano al modello
        finally:
            lock.release()
