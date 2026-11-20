"""Genera i fascicoli della batteria (file piccoli, inventati, messi in commit).

uv run python -m lucy.prova.genera_fascicoli
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from lucy.fascicolo import Fascicolo
from lucy.prova.pdf_sintetici import pagina

FASCICOLI = Path(__file__).parent / "fascicoli"
FINITO = (500, 700)


def genera(dest: Path = FASCICOLI) -> list[Path]:
    """Rugiada: P01 a posto, P04 con un'immagine a 96 ppi, P07 con testo in nero di registro.
    Cartello: senza abbondanza, con un tracciato di taglio nella tinta "TAGLIO"."""
    for nome in ("rugiada", "cartello"):
        shutil.rmtree(dest / nome, ignore_errors=True)
    rugiada = Fascicolo(dest / "rugiada").radice / "originali"
    cartello = Fascicolo(dest / "cartello").radice / "originali"
    file = [
        pagina(rugiada / "P01.pdf", FINITO),
        pagina(rugiada / "P04.pdf", FINITO, immagine_ppi=96),
        pagina(rugiada / "P07.pdf", FINITO, testo_nero_ricco=True),
        pagina(cartello / "cartello.pdf", FINITO, abbondanza_mm=0, tinta_taglio="TAGLIO"),
    ]
    # git non conserva le cartelle vuote: un segnaposto in ognuna
    for f in (dest / "rugiada", dest / "cartello"):
        for c in ("corretti", "immagini", "casi"):
            (f / c / ".gitkeep").touch()
    return file


def main() -> int:
    for f in genera():
        print(f"{f.relative_to(FASCICOLI)}  {f.stat().st_size} byte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
