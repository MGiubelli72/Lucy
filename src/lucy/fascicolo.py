"""Fascicolo: la cartella di una consegna, con nomi di file sicuri e i casi delle analisi.

Struttura: originali/ (i file del cliente, mai modificati), corretti/ (i file corretti da Lucy),
immagini/ (ritagli, pagine e prima/dopo mostrati all'operatore), casi/ (ultima analisi di ogni file).
Gli strumenti accettano solo nomi di file, mai percorsi: ogni nome passa da `percorso()`.
"""

from __future__ import annotations

import json
import os
import tempfile
import unicodedata
from pathlib import Path

CARTELLE = ("originali", "corretti", "immagini", "casi")
_FILE_CERCATI = ("originali", "corretti")


def _nfc(nome: str) -> str:
    """Forma Unicode unica: lo stesso "Città.pdf" può arrivare composto (NFC) o scomposto (NFD, Mac/SMB)."""
    return unicodedata.normalize("NFC", nome)


class NomeNonValido(Exception):
    """Nome di file non ammesso o assente; il messaggio è pensato per essere letto dal modello."""


class Fascicolo:
    def __init__(self, radice: Path):
        self.radice = Path(radice)
        for c in CARTELLE:
            (self.radice / c).mkdir(parents=True, exist_ok=True)

    @property
    def nome(self) -> str:
        return self.radice.name

    @property
    def cartella_immagini(self) -> Path:
        return self.radice / "immagini"

    def file(self) -> list[str]:
        """Nomi dei PDF in originali/ e corretti/, ordinati."""
        nomi = set()
        for c in _FILE_CERCATI:
            nomi.update(_nfc(p.name) for p in (self.radice / c).iterdir()
                        if p.is_file() and p.suffix.lower() == ".pdf" and not p.name.startswith("."))
        return sorted(nomi, key=str.lower)

    def _controlla_nome(self, nome: str) -> None:
        if not nome or nome in (".", "..") or "/" in nome or "\\" in nome or "\x00" in nome:
            raise NomeNonValido(
                f"nome di file non ammesso: {nome!r}. Usa solo il nome di un file del fascicolo, "
                "senza cartelle (i file sono quelli restituiti da elenca_file).")

    def _dentro(self, p: Path) -> bool:
        return p.resolve().is_relative_to(self.radice.resolve())

    def percorso(self, nome: str) -> Path:
        """Percorso del file `nome`: prima in originali/, poi in corretti/."""
        self._controlla_nome(nome)
        cercato = _nfc(nome)
        for c in _FILE_CERCATI:
            # confronto esatto (dopo NFC) sui nomi presenti: sul Mac il disco ignora le maiuscole, sul PGX no
            trovato = next((x for x in (self.radice / c).iterdir() if _nfc(x.name) == cercato), None)
            if trovato is not None:
                p = trovato
                if not self._dentro(p) or not p.is_file():
                    raise NomeNonValido(f"il file {nome!r} non è utilizzabile: punta fuori dal fascicolo.")
                return p
        presenti = self.file()
        chiave = cercato.casefold()
        simili = [n for n in presenti if _nfc(n).casefold() in (chiave, chiave + ".pdf")]
        if len(simili) == 1:
            raise NomeNonValido(f"il file {nome!r} non c'è nel fascicolo: forse intendevi {simili[0]!r}? "
                                "Chiedilo all'operatore se non è chiaro.")
        elenco = ", ".join(presenti) if presenti else "nessun file"
        raise NomeNonValido(f"il file {nome!r} non c'è nel fascicolo {self.nome!r}. File presenti: {elenco}.")

    def nuovo_corretto(self, nome: str, correzione: str) -> Path:
        """Percorso libero in corretti/ per la versione corretta di `nome` (non sovrascrive mai)."""
        self._controlla_nome(nome)
        self._controlla_nome(correzione)
        base = f"{Path(nome).stem}_{correzione}"
        cartella = self.radice / "corretti"
        p, i = cartella / f"{base}.pdf", 2
        while p.exists() or p.is_symlink():
            p, i = cartella / f"{base}-{i}.pdf", i + 1
        return p

    def _file_caso(self, nome_file: str) -> Path:
        self._controlla_nome(nome_file)
        return self.radice / "casi" / f"{_nfc(nome_file)}.json"

    def salva_caso(self, nome_file: str, caso: dict) -> None:
        """Salva l'ultima analisi di `nome_file` (sostituisce la precedente)."""
        p = self._file_caso(nome_file)
        # file temporaneo con nome univoco: due salvataggi insieme non si pestano i piedi
        fd, tmp = tempfile.mkstemp(prefix=".caso-", suffix=".tmp", dir=p.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(caso, f, ensure_ascii=False, indent=1)
            os.replace(tmp, p)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def caso(self, nome_file: str) -> dict | None:
        p = self._file_caso(nome_file)
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
