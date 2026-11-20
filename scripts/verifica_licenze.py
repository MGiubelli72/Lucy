"""Verifica delle licenze nell'ambiente di Lucy, con le regole del motore.

Riusa scripts/verifica_licenze.py del motore (senza modificarlo) e aggiunge solo le licenze di
Lucy controllate a mano: valgono soltanto per licenze "sconosciute" allo script, mai per GPL/AGPL.
Uso: uv run python scripts/verifica_licenze.py   (uscita 0 se tutto è in regola)
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import preflight

MOTORE = Path(preflight.__file__).parents[2]

VERIFICATE_LUCY = {
    "email-validator": "The Unlicense (dominio pubblico), dichiarata nel classificatore; arriva da pydantic[email].",
    "regex": "Apache-2.0 AND CNRI-Python: entrambe permissive (CNRI-Python è la licenza storica di Python 1.6); "
             "arriva da tiktoken.",
    "tiktoken": "MIT: il testo completo è nel campo License (troppo lungo per lo script), file LICENSE incluso. "
                "Pydantic AI lo usa solo per embeddings e realtime OpenAI, non per la chat di Lucy.",
}


def main() -> int:
    spec = importlib.util.spec_from_file_location("verifica_licenze_motore", MOTORE / "scripts" / "verifica_licenze.py")
    if spec is None or spec.loader is None:
        print(f"script delle licenze del motore non trovato in {MOTORE / 'scripts'}", file=sys.stderr)
        return 2
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SKIP.add("lucy")  # il progetto stesso
    m.VERIFICATE.update(VERIFICATE_LUCY)
    return m.main()


if __name__ == "__main__":
    sys.exit(main())
