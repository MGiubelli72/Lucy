"""Coda dei file della pagina operatore: stati, transizioni, eventi e salvataggio su disco."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal

from lucy.riassunto import riassunto_caso

Stato = Literal["in_arrivo", "in_elaborazione", "da_gestire", "pronto", "in_produzione"]
Voce = Literal["errore_da_risolvere", "serve_informazione", "errore_tecnico"]

MAX_PROBLEMI = 5

log = logging.getLogger(__name__)

_TRANSIZIONI: dict[str, set[str]] = {
    "in_arrivo": {"in_elaborazione"},
    "in_elaborazione": {"da_gestire", "pronto"},
    "da_gestire": {"in_elaborazione"},  # solo con voce == "errore_tecnico" (Riprova)
    "pronto": {"in_produzione"},
    "in_produzione": set(),
}


class TransizioneNonValida(Exception):
    pass


class ErroreCoda(Exception):
    """Dati della coda su disco danneggiati in modo non recuperabile."""


def _ora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _nuovo_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class Consegna:
    id: str
    nome: str
    operatore: str
    creata: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FileCoda:
    id: str
    consegna: str
    nome: str
    responsabile: str
    stato: Stato
    voce: Voce | None
    motivo: str
    problemi: list[str] = field(default_factory=list)
    arrivo: str = ""
    aggiornato: str = ""
    miniatura: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Evento:
    id: int
    tipo: str  # "consegna" (dati = consegna) | "file" (dati = file intero)
    dati: dict
    ora: str

    def to_dict(self) -> dict:
        return asdict(self)


def stato_da_caso(caso: dict) -> tuple[Stato, Voce | None, str, list[str]]:
    """Traduce l'esito di un'analisi del motore in (stato, voce, motivo, problemi)."""
    esito = caso.get("stato")
    if esito == "completato":
        return "pronto", None, "", []
    if esito in ("rifiutato", "in_attesa_decisione"):
        titoli = [p["titolo"] for p in riassunto_caso(caso)["problemi"][:MAX_PROBLEMI]]
        voce: Voce = "errore_da_risolvere" if esito == "rifiutato" else "serve_informazione"
        motivo = titoli[0] if titoli else (caso.get("motivazione") or "")
        return "da_gestire", voce, motivo, titoli
    motivo = caso.get("motivazione") or f"esito non riconosciuto: {esito!r}"
    return "da_gestire", "errore_tecnico", motivo, []


class Coda:
    def __init__(self, cartella: Path):
        self._cartella = Path(cartella)
        self._cartella.mkdir(parents=True, exist_ok=True)
        self._coda = self._cartella / "coda.json"
        self._eventi_path = self._cartella / "eventi.jsonl"
        self._lock = threading.Lock()
        self._consegne: dict[str, Consegna] = {}
        self._file: dict[str, FileCoda] = {}
        self._eventi: list[Evento] = []
        self._iscritti: dict[int, Callable[[Evento], None]] = {}
        self._prossimo_iscritto = 0
        self._carica()

    # --- disco ---
    def _carica(self) -> None:
        try:
            if self._coda.is_file():
                d = json.loads(self._coda.read_text(encoding="utf-8"))
                self._consegne = {c["id"]: Consegna(**c) for c in d.get("consegne", [])}
                self._file = {f["id"]: FileCoda(**f) for f in d.get("file", [])}
        except (ValueError, KeyError, TypeError) as e:
            log.warning("coda.json illeggibile (%s): ricostruito dagli eventi", e)
            self._consegne, self._file = {}, {}
        if self._eventi_path.is_file():
            righe = self._eventi_path.read_bytes().splitlines(keepends=True)
            buone = 0  # byte da tenere
            for i, riga in enumerate(righe):
                try:
                    ev = Evento(**json.loads(riga.decode("utf-8")))
                    if ev.id != len(self._eventi) + 1:
                        raise ValueError(f"id {ev.id} non contiguo")
                except (ValueError, TypeError) as e:
                    if i == len(righe) - 1:
                        log.warning("ultima riga di eventi.jsonl non valida (%s): scartata", e)
                        with open(self._eventi_path, "r+b") as f:
                            f.truncate(buone)
                        break
                    raise ErroreCoda(f"eventi.jsonl danneggiato alla riga {i + 1}: {e}") from e
                self._eventi.append(ev)
                buone += len(riga)
        # gli eventi portano l'entita' intera: l'ultimo di ciascuna e' lo stato vero
        # (copre un arresto tra la scrittura dell'evento e quella di coda.json)
        for ev in self._eventi:
            if ev.tipo == "consegna":
                self._consegne[ev.dati["id"]] = Consegna(**ev.dati)
            elif ev.tipo == "file":
                self._file[ev.dati["id"]] = FileCoda(**ev.dati)

    def _scrivi_coda(self, consegne: dict, file: dict) -> None:
        dati = {
            "consegne": [c.to_dict() for c in consegne.values()],
            "file": [f.to_dict() for f in file.values()],
        }
        fd, tmp = tempfile.mkstemp(prefix=".coda-", suffix=".tmp", dir=self._cartella)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(dati, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self._coda)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def _aggiungi_evento(self, evento: Evento) -> None:
        with open(self._eventi_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(evento.to_dict(), ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _conferma(self, tipo: str, dati: dict, consegne: dict, file: dict) -> None:
        """Con il lock preso: scrive l'evento (fsync) e coda.json; solo dopo aggiorna la memoria e
        notifica. Se la scrittura fallisce la memoria resta com'era e nessuno viene notificato."""
        evento = Evento(len(self._eventi) + 1, tipo, dati, _ora())
        dimensione = self._eventi_path.stat().st_size if self._eventi_path.exists() else 0
        try:
            self._aggiungi_evento(evento)
            self._scrivi_coda(consegne, file)
        except BaseException:
            try:  # toglie l'evento scritto a meta' o senza coda.json
                if self._eventi_path.exists():
                    with open(self._eventi_path, "r+b") as f:
                        f.truncate(dimensione)
            except OSError:
                pass
            raise
        self._consegne, self._file = consegne, file
        self._eventi.append(evento)
        for cb in list(self._iscritti.values()):
            try:
                cb(evento)
            except Exception:
                log.exception("iscritto della coda fallito")

    # --- operazioni ---
    def nuova_consegna(self, nome: str, operatore: str) -> Consegna:
        with self._lock:
            k = Consegna(_nuovo_id(), nome, operatore, _ora())
            self._conferma("consegna", k.to_dict(), {**self._consegne, k.id: k}, self._file)
            return Consegna(**k.to_dict())

    def aggiungi_file(self, consegna: str, nome: str, responsabile: str) -> FileCoda:
        with self._lock:
            if consegna not in self._consegne:
                raise KeyError(consegna)
            ora = _ora()
            f = FileCoda(_nuovo_id(), consegna, nome, responsabile, "in_arrivo", None, "", [], ora, ora, False)
            self._conferma("file", f.to_dict(), self._consegne, {**self._file, f.id: f})
            return self._copia(f)

    def passa(self, file_id: str, stato: Stato, *, voce: Voce | None = None, motivo: str = "",
              problemi: list[str] | None = None, miniatura: bool | None = None) -> FileCoda:
        with self._lock:
            f = self._copia(self._file[file_id])
            if stato not in _TRANSIZIONI[f.stato]:
                raise TransizioneNonValida(f"da {f.stato} a {stato} non è ammesso")
            if f.stato == "da_gestire" and f.voce != "errore_tecnico":
                raise TransizioneNonValida(f"da da_gestire/{f.voce} si esce solo con una decisione, non con {stato}")
            if stato == "da_gestire" and voce is None:
                raise TransizioneNonValida("da_gestire richiede una voce")
            if stato != "da_gestire" and voce is not None:
                raise TransizioneNonValida("la voce è ammessa solo per da_gestire")
            f.stato = stato
            if stato == "da_gestire":
                f.voce, f.motivo, f.problemi = voce, motivo, list(problemi or [])
            else:
                f.voce, f.motivo, f.problemi = None, "", []
            if miniatura is not None:
                f.miniatura = miniatura
            f.aggiornato = _ora()
            self._conferma("file", f.to_dict(), self._consegne, {**self._file, f.id: f})
            return self._copia(f)

    @staticmethod
    def _copia(f: FileCoda) -> FileCoda:
        return FileCoda(**{**f.to_dict(), "problemi": list(f.problemi)})

    # --- letture ---
    def file(self, file_id: str) -> FileCoda:
        with self._lock:
            return self._copia(self._file[file_id])

    def consegna(self, consegna_id: str) -> Consegna:
        with self._lock:
            return Consegna(**self._consegne[consegna_id].to_dict())

    def elenco(self) -> list[FileCoda]:
        with self._lock:
            return [self._copia(f) for f in self._file.values()]

    def consegne(self) -> list[Consegna]:
        with self._lock:
            return [Consegna(**c.to_dict()) for c in self._consegne.values()]

    def ultimo_evento(self) -> int:
        with self._lock:
            return len(self._eventi)

    def eventi_dopo(self, evento_id: int) -> list[Evento]:
        with self._lock:
            return [e for e in self._eventi if e.id > evento_id]

    def iscrivi(self, cb: Callable[[Evento], None]) -> Callable[[], None]:
        """Registra `cb`; restituisce la funzione per disiscriversi.

        Contratto: `cb` gira dentro il lock della coda, dal thread che ha cambiato lo stato:
        deve essere veloce e non deve chiamare la Coda. Da asyncio usare
        `loop.call_soon_threadsafe`. Per non perdere eventi: prima iscriversi, poi rileggere
        con `eventi_dopo(ultimo_visto)` e scartare gli id già inviati.
        """
        with self._lock:
            n = self._prossimo_iscritto
            self._prossimo_iscritto += 1
            self._iscritti[n] = cb

        def disiscrivi() -> None:
            with self._lock:
                self._iscritti.pop(n, None)

        return disiscrivi
