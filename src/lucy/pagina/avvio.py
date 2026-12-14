"""Comando `lucy-pagina`: avvia il server della pagina operatore."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import uvicorn

from lucy.pagina.impostazioni import Impostazioni
from lucy.pagina.server import crea_app
from lucy.pagina.utenti import Utenti


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lucy-pagina", description="Pagina operatore di Lucy")
    p.add_argument("--porta", type=int, help="porta del server (predefinita 8100 o LUCY_PORTA)")
    p.add_argument("--dati", type=Path, help="cartella dei dati (predefinita ./dati-pagina o LUCY_DATI)")
    a = p.parse_args(argv)
    imp = Impostazioni.da_ambiente()
    if a.porta is not None:
        imp.porta = a.porta
    if a.dati is not None:
        imp.dati = a.dati
        if not os.environ.get("LUCY_UTENTI"):
            imp.utenti = a.dati / "utenti.json"
    if not Utenti(imp.utenti).elenco():
        print("Nessun utente: creane uno con lucy-utenti aggiungi", flush=True)
    print(f"Pagina operatore: http://{imp.host}:{imp.porta}", flush=True)
    uvicorn.run(crea_app(imp), host=imp.host, port=imp.porta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
