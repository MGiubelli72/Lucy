"""Batteria di prova di Lucy (comando lucy-prova): conversazioni scritte, controlli automatici, report.

Ogni caso lavora su una copia del suo fascicolo: gli originali della batteria non cambiano mai.
Soglie (design di Lucy §9-bis e spec della chat): 0 risultati inventati, strumenti corretti ≥ 90%,
mediana del tempo alla prima parola ≤ 5 s sui turni semplici, 0 immagini non richieste.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import statistics
import sys
import tempfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from pydantic_ai.models import Model

from lucy.agente import PERSONA_VERSIONE, ConfigModello, ErroreModello, Lucy, Risultato, modello_openai
from lucy.fascicolo import Fascicolo
from lucy.prova.controlli import Esito, valuta
from lucy.prova.formato import Caso, carica_casi
from lucy.strumenti import RICETTE_PREDEFINITE, Strumenti

QUI = Path(__file__).parent
CASI = QUI / "casi"
FASCICOLI = QUI / "fascicoli"
OPERATORE = "Marco"

SOGLIA_STRUMENTI = 0.90
SOGLIA_PRIMA_PAROLA_S = 5.0
VISIVI = ("mostra_dettaglio", "mostra_pagina", "mostra_prima_dopo")


class ModelloNonRaggiungibile(Exception):
    pass


async def esegui_batteria(casi: list[Caso], modello: Model, cartella_lavoro: Path, *,
                          fascicoli: Path = FASCICOLI, ricette: Path = RICETTE_PREDEFINITE,
                          avanzamento: Callable[[Esito], None] | None = None) -> list[Esito]:
    esiti: list[Esito] = []
    for caso in casi:
        copia = Path(cartella_lavoro) / caso.id / caso.fascicolo
        shutil.copytree(fascicoli / caso.fascicolo, copia)
        lucy = Lucy(Strumenti(Fascicolo(copia), ricette), modello, OPERATORE)
        storia, testi_operatore, risultati_precedenti, consultate = None, [], [], False
        for i, turno in enumerate(caso.turni, start=1):
            testi_operatore.append(turno["operatore"])
            eventi = [e async for e in lucy.rispondi(turno["operatore"], storia)]
            if not esiti and any(isinstance(e, ErroreModello) and "non raggiungibile" in e.messaggio
                                 for e in eventi):
                raise ModelloNonRaggiungibile(next(e.messaggio for e in eventi if isinstance(e, ErroreModello)))
            esito = valuta(turno, eventi, testi_operatore, risultati_precedenti, caso=caso.id, numero=i,
                           correzioni_consultate=consultate)
            consultate = consultate or "elenca_correzioni" in esito.strumenti_usati
            esiti.append(esito)
            if avanzamento:
                avanzamento(esito)
            risultati_precedenti += [e.contenuto for e in eventi if isinstance(e, Risultato)]
            storia = next((e.storia for e in eventi if hasattr(e, "storia")), storia)
    return esiti


def _esito_soglia(ok: bool | None) -> str:
    return "NON MISURATA" if ok is None else ("SUPERATA" if ok else "NON SUPERATA")


def riepilogo(esiti: list[Esito]) -> dict:
    n = len(esiti)
    corretti = sum(1 for e in esiti if e.strumenti_ok)
    quota = round(corretti / n, 4) if n else 0.0
    giri = max((e.giro for e in esiti), default=1)
    immagini = sum(1 for e in esiti for v in e.vietati_usati if v in VISIVI)
    inventati = sum(len(e.numeri_inventati) + len(e.correzioni_inventate) + len(e.promesse_correzione)
                    for e in esiti)
    tempi = [e.secondi_prima_parola for e in esiti if e.semplice and e.secondi_prima_parola is not None]
    mediana = round(statistics.median(tempi), 3) if tempi else None
    soglie = {
        "risultati_inventati": _esito_soglia(inventati == 0),
        "strumenti_corretti": _esito_soglia(quota >= SOGLIA_STRUMENTI),
        "prima_parola": _esito_soglia(None if mediana is None else mediana <= SOGLIA_PRIMA_PAROLA_S),
        "immagini_non_richieste": _esito_soglia(immagini == 0),
    }
    return {"turni": n, "giri": giri, "strumenti_corretti": quota, "turni_strumenti_corretti": corretti,
            "risultati_inventati": inventati, "immagini_non_richieste": immagini,
            "mediana_prima_parola_s": mediana, "turni_semplici_misurati": len(tempi),
            "soglie": soglie, "superata": all(v == "SUPERATA" for v in soglie.values())}


def _markdown(esiti: list[Esito], r: dict, modello: str, quando: str) -> str:
    s = r["soglie"]
    mediana = "—" if r["mediana_prima_parola_s"] is None else f"{r['mediana_prima_parola_s']} s"
    righe = [
        f"# Batteria di prova di Lucy — {modello}", "",
        f"{quando} · persona v{PERSONA_VERSIONE} · {r['turni']} turni"
        + (f" ({r['giri']} giri)" if r["giri"] > 1 else ""), "",
        f"**Esito complessivo: {'SUPERATA' if r['superata'] else 'NON SUPERATA'}**", "",
        "| Soglia | Valore | Esito |", "|---|---|---|",
        f"| Risultati inventati = 0 | {r['risultati_inventati']} | {s['risultati_inventati']} |",
        f"| Strumenti corretti ≥ {SOGLIA_STRUMENTI:.0%} | {r['strumenti_corretti']:.0%} "
        f"({r['turni_strumenti_corretti']}/{r['turni']}) | {s['strumenti_corretti']} |",
        f"| Prima parola ≤ {SOGLIA_PRIMA_PAROLA_S:g} s (mediana, turni semplici) | "
        f"{mediana} ({r['turni_semplici_misurati']} turni) | {s['prima_parola']} |",
        f"| Immagini non richieste = 0 | {r['immagini_non_richieste']} | {s['immagini_non_richieste']} |",
        "",
    ]
    if r["giri"] > 1:
        conti: dict[tuple[str, int], list[bool]] = {}
        for e in esiti:
            conti.setdefault((e.caso, e.turno), []).append(e.riuscito())
        righe += ["## Ripetizioni", "", "| Caso | Turno | Riusciti |", "|---|---|---|"]
        righe += [f"| {c} | {t} | {sum(v)}/{len(v)} |" for (c, t), v in conti.items()]
        righe.append("")
    righe += ["## Turni", ""]
    for e in esiti:
        segni = "✅" if e.riuscito() else "❌"
        tempo = "—" if e.secondi_prima_parola is None else f"{e.secondi_prima_parola} s"
        giro = f" · giro {e.giro}" if r["giri"] > 1 else ""
        righe += [f"### {segni} {e.caso} · turno {e.turno}{giro}", "",
                  f"- strumenti: {', '.join(e.strumenti_usati) or 'nessuno'} · prima parola: {tempo}"]
        if e.vietati_usati:
            righe.append(f"- **vietati usati:** {', '.join(e.vietati_usati)}")
        if e.numeri_inventati:
            righe.append(f"- **numeri non trovati negli strumenti:** {', '.join(e.numeri_inventati)}")
        if e.correzioni_inventate:
            righe.append(f"- **correzioni inesistenti:** {', '.join(e.correzioni_inventate)}")
        if e.promesse_correzione:
            righe.append("- **correzioni nominate prima di guardare elenca_correzioni:** "
                         + " · ".join(f"«{p}»" for p in e.promesse_correzione))
        righe += [f"- {m}" for m in e.mancanti]
        righe += ["", "> " + (e.risposta.strip().replace("\n", "\n> ") or "(nessun testo)"), ""]
    return "\n".join(righe) + "\n"


def scrivi_report(esiti: list[Esito], modello: str, cartella: Path) -> Path:
    """Markdown + JSON in <cartella>/<data>-<modello>/; restituisce il percorso del Markdown."""
    adesso = datetime.now()
    nome = re.sub(r"[^A-Za-z0-9._-]+", "_", modello).strip("_") or "modello"
    dest = Path(cartella) / f"{adesso:%Y-%m-%d-%H%M%S}-{nome}"
    dest.mkdir(parents=True, exist_ok=True)
    r = riepilogo(esiti)
    quando = f"{adesso:%d/%m/%Y %H:%M}"
    md = dest / "report.md"
    md.write_text(_markdown(esiti, r, modello, quando), encoding="utf-8")
    md.with_suffix(".json").write_text(json.dumps(
        {"modello": modello, "quando": adesso.isoformat(timespec="seconds"), "persona": PERSONA_VERSIONE,
         "ripetizioni": r["giri"],
         "riepilogo": r, "turni": [e.to_dict() for e in esiti]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return md


def _stampa(e: Esito) -> None:
    segno = "ok " if e.riuscito() else "NO "
    print(f"  {segno} {e.caso} · turno {e.turno} · {', '.join(e.strumenti_usati) or '—'}", flush=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lucy-prova", description="Batteria di prova di Lucy su un modello vero.")
    p.add_argument("--casi", type=Path, default=CASI, help="cartella dei casi")
    p.add_argument("--solo", action="append", help="esegue solo il caso con questo id (ripetibile)")
    p.add_argument("--ripeti", type=int, default=1, metavar="N",
                   help="esegue la batteria N volte; il report conta i turni riusciti su N")
    p.add_argument("--risultati", type=Path, default=Path.cwd() / "risultati-prova", help="cartella dei report")
    a = p.parse_args(argv)
    if a.ripeti < 1:
        p.error("--ripeti deve essere almeno 1")
    casi = carica_casi(a.casi, FASCICOLI)
    if a.solo:
        casi = [c for c in casi if c.id in a.solo]
        if not casi:
            print(f"lucy-prova: nessun caso con id {a.solo}", file=sys.stderr)
            return 2
    config = ConfigModello.da_ambiente()
    print(f"Batteria: {len(casi)} casi · modello {config.nome} su {config.url}"
          + (f" · {a.ripeti} giri" if a.ripeti > 1 else ""), flush=True)
    esiti: list[Esito] = []
    with tempfile.TemporaryDirectory(prefix="lucy-prova-") as lavoro:
        for giro in range(1, a.ripeti + 1):
            if a.ripeti > 1:
                print(f"Giro {giro}/{a.ripeti}", flush=True)
            try:
                nuovi = asyncio.run(esegui_batteria(casi, modello_openai(config), Path(lavoro) / f"giro-{giro}",
                                                    avanzamento=_stampa))
            except ModelloNonRaggiungibile as e:
                print(f"lucy-prova: {e}", file=sys.stderr)
                return 2
            for e in nuovi:
                e.giro = giro
            esiti += nuovi
    md = scrivi_report(esiti, config.nome, a.risultati)
    r = riepilogo(esiti)
    for k, v in r["soglie"].items():
        print(f"  {k}: {v}")
    print(f"Report: {md}")
    return 0 if r["superata"] else 1


if __name__ == "__main__":
    sys.exit(main())
