"""Genera i PDF per la prova nel browser: `python -m lucy.pagina.file_prova DIR`.

Tutti sintetici (nessun dato di clienti): `buono.pdf` passa, `senza_abbondanza.pdf` fa
chiedere un'informazione, `rotto.pdf` non è un PDF leggibile (errore tecnico).
"""

from __future__ import annotations

import sys
from pathlib import Path

from lucy.prova.pdf_sintetici import pagina

FORMATO_MM = (500.0, 700.0)


def genera(cartella: Path) -> list[Path]:
    cartella.mkdir(parents=True, exist_ok=True)
    buono = pagina(cartella / "buono.pdf", FORMATO_MM)
    senza = pagina(cartella / "senza_abbondanza.pdf", FORMATO_MM, abbondanza_mm=0)
    rotto = cartella / "rotto.pdf"
    rotto.write_bytes(b"%PDF-1.7 rotto")
    return [buono, senza, rotto]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("uso: python -m lucy.pagina.file_prova CARTELLA", file=sys.stderr)
        return 2
    for p in genera(Path(args[0])):
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
