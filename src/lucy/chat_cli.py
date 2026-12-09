"""Chat da terminale con Lucy (comando lucy-chat). Serve per le prove, prima della chat vera."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Callable
from pathlib import Path

from pydantic_ai.messages import ModelMessage
from pydantic_ai.models import Model

from lucy.agente import (PERSONA_VERSIONE, Chiamata, ConfigModello, DaVerificare, ErroreModello, Fine, Immagine, Lucy,
                         Risultato, Testo, modello_openai)
from lucy.fascicolo import Fascicolo
from lucy.strumenti import RICETTE_PREDEFINITE, Strumenti

ESCI = "/esci"


def _grigio(testo: str) -> str:
    return f"\033[90m{testo}\033[0m" if sys.stdout.isatty() else testo


def _argomenti(d: dict) -> str:
    return ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in d.items())


async def _conversa(lucy: Lucy, leggi: Callable[[str], str], fascicolo: Fascicolo) -> int:
    storia: list[ModelMessage] | None = None
    primo = True
    while True:
        try:
            messaggio = leggi("\ntu> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if messaggio == ESCI:
            return 0
        if not messaggio:
            continue
        print("lucy> ", end="", flush=True)
        errore = False
        async for e in lucy.rispondi(messaggio, storia):
            if isinstance(e, Testo):
                print(e.delta, end="", flush=True)
            elif isinstance(e, DaVerificare):
                print(_grigio(f"\n⚠ da verificare: {'; '.join(e.motivi)}"), flush=True)
            elif isinstance(e, Chiamata):
                print(_grigio(f"\n⚙ {e.strumento}({_argomenti(e.argomenti)})"), flush=True)
            elif isinstance(e, Risultato) and not e.ok:
                testo = e.contenuto.get("errore", e.contenuto) if isinstance(e.contenuto, dict) else e.contenuto
                print(_grigio(f"  ↳ errore: {testo}"), flush=True)
            elif isinstance(e, Immagine):
                p = (fascicolo.cartella_immagini / e.file).resolve()
                print(f"\n🖼  {e.didascalia}\n   {p.as_uri()}", flush=True)
            elif isinstance(e, Fine):
                storia = e.storia
                print()
            elif isinstance(e, ErroreModello):
                errore = True
                print(f"\n{e.messaggio}", file=sys.stderr, flush=True)
        if errore and primo:
            return 2
        primo = False


def main(argv: list[str] | None = None, *, leggi: Callable[[str], str] = input, modello: Model | None = None) -> int:
    p = argparse.ArgumentParser(prog="lucy-chat", description="Chat da terminale con Lucy.")
    p.add_argument("--fascicolo", required=True, type=Path, help="cartella del fascicolo")
    p.add_argument("--ricette", type=Path, default=RICETTE_PREDEFINITE, help="cartella dei profili (ricette)")
    p.add_argument("--operatore", default="operatore", help="nome dell'operatore")
    a = p.parse_args(argv)
    if not a.ricette.is_dir():
        print(f"lucy-chat: cartella delle ricette non trovata: {a.ricette}", file=sys.stderr)
        return 2
    config = ConfigModello.da_ambiente()
    fascicolo = Fascicolo(a.fascicolo)
    lucy = Lucy(Strumenti(fascicolo, a.ricette), modello or modello_openai(config), a.operatore)
    print(f"Lucy (persona v{PERSONA_VERSIONE}) · fascicolo {fascicolo.nome} · modello {config.nome} su {config.url}")
    print(f"Scrivi {ESCI} per uscire.")
    return asyncio.run(_conversa(lucy, leggi, fascicolo))


if __name__ == "__main__":
    sys.exit(main())
