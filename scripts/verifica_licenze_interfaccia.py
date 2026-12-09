"""Verifica delle licenze delle dipendenze npm di PRODUZIONE dell'interfaccia (quelle che finiscono nel `dist`).

Legge `interfaccia/package-lock.json` (i pacchetti non marcati `dev`) e il `package.json` di ciascuno in
`interfaccia/node_modules`. Ammesse: MIT, ISC, BSD-2-Clause, BSD-3-Clause, Apache-2.0, OFL-1.1, 0BSD.
Uso: uv run python scripts/verifica_licenze_interfaccia.py   (uscita 0 se tutto è in regola, 1 altrimenti)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

INTERFACCIA = Path(__file__).resolve().parents[1] / "interfaccia"
AMMESSE = {"MIT", "ISC", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "OFL-1.1", "0BSD"}


def _licenza(pkg: dict) -> str:
    lic = pkg.get("license")
    if isinstance(lic, dict):
        lic = lic.get("type")
    if not lic and isinstance(pkg.get("licenses"), list):
        lic = " OR ".join(str(x.get("type", "")) for x in pkg["licenses"] if isinstance(x, dict))
    return str(lic or "SCONOSCIUTA")


def ammessa(espressione: str) -> bool:
    """Espressione SPDX semplice: `A OR B` basta che una sia ammessa, `A AND B` servono tutte."""
    e = espressione.strip().strip("()")
    if " OR " in e:
        return any(ammessa(x) for x in re.split(r"\s+OR\s+", e))
    if " AND " in e:
        return all(ammessa(x) for x in re.split(r"\s+AND\s+", e))
    return e.strip("() ") in AMMESSE


def produzione(cartella: Path = INTERFACCIA) -> list[tuple[str, str, str]]:
    """(nome, versione, licenza) di ogni pacchetto di produzione, dal package.json installato."""
    blocco = json.loads((cartella / "package-lock.json").read_text(encoding="utf-8"))
    risultato = []
    for percorso, voce in sorted(blocco.get("packages", {}).items()):
        if not percorso or voce.get("dev") or voce.get("devOptional"):
            continue
        manifesto = cartella / percorso / "package.json"
        if manifesto.is_file():
            pkg = json.loads(manifesto.read_text(encoding="utf-8"))
        else:  # non installato: ci si fida del lock
            pkg = voce
        nome = percorso.split("node_modules/")[-1]
        risultato.append((nome, str(pkg.get("version", voce.get("version", "?"))), _licenza(pkg)))
    return risultato


def main() -> int:
    if not (INTERFACCIA / "package-lock.json").is_file():
        print(f"package-lock.json non trovato in {INTERFACCIA}", file=sys.stderr)
        return 2
    pacchetti = produzione()
    cattive = [(n, v, lic) for n, v, lic in pacchetti if not ammessa(lic)]
    for n, v, lic in pacchetti:
        print(f"{'KO' if (n, v, lic) in cattive else 'ok'}  {n}@{v}: {lic}")
    if cattive:
        print(f"\n{len(cattive)} pacchetti con licenza non ammessa:", file=sys.stderr)
        for n, v, lic in cattive:
            print(f"  {n}@{v}: {lic}", file=sys.stderr)
        return 1
    print(f"\nOK: {len(pacchetti)} pacchetti di produzione, tutte licenze ammesse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
