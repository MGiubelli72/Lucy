"""Server MCP di Lucy: espone gli stessi strumenti dell'agente (comando lucy-mcp, trasporto stdio).

Serve per provare gli strumenti da Claude Code, Qwen Code o altri client MCP.
"""

from __future__ import annotations

import argparse
import functools
import json
import sys
from pathlib import Path

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from lucy.fascicolo import Fascicolo
from lucy.strumenti import NOMI_STRUMENTI, RICETTE_PREDEFINITE, Strumenti, StrumentoError

ISTRUZIONI = ("Strumenti di Lucy, assistente di prestampa, su un fascicolo di file PDF. "
              "Usa solo i nomi restituiti da elenca_file; le immagini solo se l'utente le chiede.")


def _strumento(strumenti: Strumenti, nome: str):
    metodo = getattr(strumenti, nome)

    @functools.wraps(metodo)
    def chiama(*args, **kwargs):
        try:
            r = metodo(*args, **kwargs)
        except StrumentoError as e:
            raise ToolError(str(e)) from e
        if isinstance(r, dict) and "immagine" in r:
            png = strumenti.fascicolo.cartella_immagini / r["immagine"]["file"]
            return [json.dumps(r, ensure_ascii=False), Image(path=png)]
        return r

    return chiama


def crea_server(strumenti: Strumenti) -> MCPServer:
    server = MCPServer("lucy", instructions=ISTRUZIONI)
    for nome in NOMI_STRUMENTI:
        visivo = nome.startswith("mostra_")
        server.add_tool(_strumento(strumenti, nome), name=nome,
                        structured_output=False if visivo else None)
    return server


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lucy-mcp", description="Server MCP con gli strumenti di Lucy (stdio).")
    p.add_argument("--fascicolo", required=True, type=Path, help="cartella del fascicolo")
    p.add_argument("--ricette", type=Path, default=RICETTE_PREDEFINITE, help="cartella dei profili (ricette)")
    a = p.parse_args(argv)
    if not a.ricette.is_dir():
        print(f"lucy-mcp: cartella delle ricette non trovata: {a.ricette}", file=sys.stderr)
        return 2
    crea_server(Strumenti(Fascicolo(a.fascicolo), a.ricette)).run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
