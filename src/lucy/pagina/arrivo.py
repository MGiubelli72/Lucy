"""Arrivo dei file: nomi sicuri, nome della consegna, filtro dei PDF e salvataggio a flusso con limite."""
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile

from lucy.fascicolo import NomeNonValido

_BLOCCO = 1024 * 1024  # 1 MiB
_CONTROLLO = re.compile(r"[\x00-\x1f\x7f]")


def _nfc(testo: str) -> str:
    return unicodedata.normalize("NFC", testo)


class TroppoGrande(Exception):
    """Il file supera il limite di dimensione."""


def nome_sicuro(nome_dal_browser: str) -> str:
    """Ultima parte del percorso (dopo / o \\), in NFC, senza spazi esterni; mai cartelle o nomi strani."""
    nome = _nfc(re.split(r"[/\\]", nome_dal_browser)[-1]).strip()
    if not nome or nome in (".", "..") or _CONTROLLO.search(nome):
        raise NomeNonValido(f"nome di file non ammesso: {nome_dal_browser!r}")
    return nome


def nome_libero(cartella: Path, nome: str) -> str:
    """`nome` se libero nella cartella, altrimenti `stem-2.ext`, `stem-3.ext`... (maiuscole ignorate, dopo NFC)."""
    presenti = {_nfc(p.name).casefold() for p in Path(cartella).iterdir()}
    if _nfc(nome).casefold() not in presenti:
        return nome
    p = Path(nome)
    n = 2
    while True:
        candidato = f"{p.stem}-{n}{p.suffix}"
        if _nfc(candidato).casefold() not in presenti:
            return candidato
        n += 1


def filtra_caricati(nomi: list[str]) -> tuple[list[int], list[tuple[str, str]]]:
    """Indici dei PDF da accettare e rifiutati `(nome, motivo)`; i file nascosti sono ignorati in silenzio."""
    accettati: list[int] = []
    rifiutati: list[tuple[str, str]] = []
    for i, nome in enumerate(nomi):
        ultimo = re.split(r"[/\\]", nome)[-1]
        if ultimo.startswith("."):
            continue
        if ultimo.lower().endswith(".pdf"):
            accettati.append(i)
        else:
            rifiutati.append((nome, "non è un PDF"))
    return accettati, rifiutati


def nome_consegna(percorsi: list[str], adesso: datetime) -> str:
    """Nome della cartella comune se tutti i percorsi ne hanno una uguale, altrimenti «Consegna gg/mm hh:mm»."""
    parti = [re.split(r"[/\\]", p) for p in percorsi]
    if parti and all(len(x) > 1 and x[0] for x in parti) and len({x[0] for x in parti}) == 1:
        return parti[0][0]
    return f"Consegna {adesso:%d/%m %H:%M}"


async def salva_a_flusso(sorgente: UploadFile, destinazione: Path, limite_byte: int) -> int:
    """Copia a blocchi di 1 MiB su `destinazione` (nuova); oltre il limite cancella il parziale e solleva."""
    totale = 0
    try:
        with open(destinazione, "xb") as f:
            while blocco := await sorgente.read(_BLOCCO):
                totale += len(blocco)
                if totale > limite_byte:
                    raise TroppoGrande(f"il file supera il limite di {limite_byte} byte")
                f.write(blocco)
    except TroppoGrande:
        destinazione.unlink(missing_ok=True)
        raise
    return totale
