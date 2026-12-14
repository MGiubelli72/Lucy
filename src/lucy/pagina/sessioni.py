"""Sessioni di accesso sul server e pausa dopo gli errori di password.

Nel file delle sessioni non c'è mai il token: solo il suo sha256, con l'utente, l'istante di creazione e la
scadenza (secondi Unix). Il token vero sta solo nel cookie del browser. Le sessioni sopravvivono al riavvio.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path

ERRORI_SENZA_PAUSA = 5  # dal sesto tentativo di fila sbagliato, pausa crescente
PAUSA_MASSIMA = 300
MASSIMO_NOMI = 10_000  # tetto alle voci in memoria; il conteggio non si azzera mai per inattività


def _impronta(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class Sessioni:
    def __init__(self, percorso: Path, durata: int, adesso: Callable[[], float] = time.time):
        self.percorso = Path(percorso)
        self.durata = durata
        self._adesso = adesso
        self._lock = threading.Lock()
        self._sessioni: dict[str, dict] = self._carica()

    def _carica(self) -> dict[str, dict]:
        try:
            dati = json.loads(self.percorso.read_text(encoding="utf-8"))
            return {str(k): v for k, v in dati.get("sessioni", {}).items()}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, AttributeError):
            return {}  # file illeggibile: nessuno ha più una sessione, si accede di nuovo

    def _salva(self) -> None:
        self.percorso.parent.mkdir(parents=True, exist_ok=True)
        fd, temporaneo = tempfile.mkstemp(dir=self.percorso.parent, prefix=self.percorso.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"sessioni": self._sessioni}, f, indent=2)
            os.chmod(temporaneo, 0o600)
            os.replace(temporaneo, self.percorso)
        except BaseException:
            try:
                os.unlink(temporaneo)
            except FileNotFoundError:
                pass
            raise

    def crea(self, utente_id: str) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            ora = self._adesso()
            self._sessioni = {k: v for k, v in self._sessioni.items() if v["scade"] > ora}
            self._sessioni[_impronta(token)] = {"utente": utente_id, "creata": ora, "scade": ora + self.durata}
            self._salva()
        return token

    def leggi(self, token: str | None) -> tuple[str, float] | None:
        """`(utente_id, creata)` se la sessione esiste e non è scaduta."""
        if not token:
            return None
        with self._lock:
            s = self._sessioni.get(_impronta(token))
            if s is None or s["scade"] <= self._adesso():
                return None
            return s["utente"], s["creata"]

    def chiudi(self, token: str | None) -> None:
        if not token:
            return
        with self._lock:
            if self._sessioni.pop(_impronta(token), None) is not None:
                self._salva()


class Tentativi:
    """Errori di password di fila per nome utente, solo in memoria: dal quinto errore una pausa di
    2^(n−5) secondi, con tetto a 300. Per ogni nome c'è al massimo un tentativo in corso (`prenota`):
    una raffica di richieste insieme non può aggirare la pausa."""

    def __init__(self, adesso: Callable[[], float] = time.monotonic, massimo: int = MASSIMO_NOMI):
        self._adesso = adesso
        self._massimo = massimo
        self._lock = threading.Lock()
        self._errori: dict[str, tuple[int, float]] = {}  # nome -> (errori di fila, istante dell'ultimo)
        self._in_corso: set[str] = set()

    def _attesa(self, nome: str) -> int:
        n, ultimo = self._errori.get(nome, (0, 0.0))
        if n < ERRORI_SENZA_PAUSA:
            return 0
        return max(0, math.ceil(ultimo + self._pausa(n) - self._adesso()))

    def attesa(self, nome: str) -> int:
        """Secondi ancora da aspettare; 0 se si può provare."""
        with self._lock:
            return self._attesa(nome)

    def prenota(self, nome: str) -> int:
        """Controlla la pausa e, se si può provare, segna un tentativo in corso (controllo e prenotazione
        sono un'operazione sola). Restituisce 0 se il tentativo è prenotato; altrimenti i secondi da
        aspettare (almeno 1 se un altro tentativo dello stesso nome non è ancora finito). Chi ha
        prenotato deve chiudere con `errore`, `riuscito` o `rilascia`."""
        with self._lock:
            if (attesa := self._attesa(nome)) > 0:
                return attesa
            if nome in self._in_corso:
                return 1
            self._in_corso.add(nome)
            return 0

    def _fai_posto(self) -> None:
        """Con il tetto raggiunto toglie la voce più vecchia tra quelle senza pausa (meno di 5 errori);
        solo se non ce ne sono, la più vecchia in assoluto."""
        while len(self._errori) >= self._massimo:
            candidate = [k for k, (n, _) in self._errori.items() if n < ERRORI_SENZA_PAUSA] or list(self._errori)
            del self._errori[min(candidate, key=lambda k: self._errori[k][1])]

    @staticmethod
    def _pausa(n: int) -> int:
        return 0 if n < ERRORI_SENZA_PAUSA else min(2 ** (n - ERRORI_SENZA_PAUSA), PAUSA_MASSIMA)

    def errore(self, nome: str) -> None:
        with self._lock:
            n, _ = self._errori.get(nome, (0, 0.0))
            if nome not in self._errori:
                self._fai_posto()
            self._errori[nome] = (n + 1, self._adesso())
            self._in_corso.discard(nome)

    def riuscito(self, nome: str) -> None:
        with self._lock:
            self._errori.pop(nome, None)
            self._in_corso.discard(nome)

    def rilascia(self, nome: str) -> None:
        """Chiude un tentativo prenotato senza esito (errore interno): non conta come errore."""
        with self._lock:
            self._in_corso.discard(nome)
