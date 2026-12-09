"""Misura quanto costa il doppio passaggio del motore (§5 del design della pagina operatore).

Per tre PDF sintetici grandi misura `run_job` con la ricetta `grande_formato_senza_misure` (primo passaggio,
parametri vuoti) e poi con `grande_formato` (secondo passaggio, con il formato finito). Stampa la mediana in
secondi di ciascuno e il rapporto secondo/primo. È una misura, non un test.

    uv run python scripts/misura_doppio_passaggio.py [--cartella DIR] [--ripeti N]
"""

from __future__ import annotations

import argparse
import statistics
import tempfile
import time
from pathlib import Path

from preflight.engine import run_job
from preflight.recipe import load_recipe

from lucy.prova.pdf_sintetici import pagina
from lucy.strumenti import RICETTE_PREDEFINITE

# (nome, larghezza mm, altezza mm, ppi dell'immagine)
CASI = [
    ("carta da parati", 6000, 1500, 50),
    ("banner", 3000, 1000, 100),
    ("roll-up", 850, 2000, 150),
]


def _tempo(pdf: Path, ricetta, parametri: dict) -> float:
    t0 = time.perf_counter()
    run_job(pdf, ricetta, parametri, channel="lucy")
    return time.perf_counter() - t0


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cartella", type=Path, help="dove scrivere i PDF di prova (default: cartella temporanea)")
    p.add_argument("--ripeti", type=int, default=3, help="ripetizioni per ogni passaggio (default 3)")
    a = p.parse_args()

    primo = load_recipe(RICETTE_PREDEFINITE / "grande_formato_senza_misure.json")
    secondo = load_recipe(RICETTE_PREDEFINITE / "grande_formato.json")

    def misura(cartella: Path) -> None:
        righe = []
        for nome, w, h, ppi in CASI:
            pdf = pagina(cartella / f"{nome.replace(' ', '_')}.pdf", (w, h), immagine_ppi=ppi)
            mb = pdf.stat().st_size / 1e6
            t1 = statistics.median(_tempo(pdf, primo, {}) for _ in range(a.ripeti))
            t2 = statistics.median(
                _tempo(pdf, secondo, {"formato_finito_mm": {"larghezza": w, "altezza": h}}) for _ in range(a.ripeti))
            righe.append((f"{nome} {w}x{h} mm, {ppi} ppi", mb, t1, t2, t2 / t1 if t1 else float("nan")))
            print(f"  {nome}: fatto", flush=True)
        print(f"\n{'file':44} {'MB':>7} {'1° (s)':>8} {'2° (s)':>8} {'2°/1°':>7}")
        for etichetta, mb, t1, t2, r in righe:
            print(f"{etichetta:44} {mb:7.1f} {t1:8.2f} {t2:8.2f} {r:7.2f}")

    if a.cartella:
        a.cartella.mkdir(parents=True, exist_ok=True)
        misura(a.cartella)
    else:
        with tempfile.TemporaryDirectory() as d:
            misura(Path(d))


if __name__ == "__main__":
    main()
