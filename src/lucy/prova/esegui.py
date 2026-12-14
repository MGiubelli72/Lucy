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
SOGLIA_PRIMA_PAROLA_S = 5.0  # solo informativa
SOGLIA_PRIMA_FRASE_S = 1.0  # mediana della prima frase visibile: soglia vera
VISIVI = ("mostra_dettaglio", "mostra_pagina", "mostra_prima_dopo")


class ModelloNonRaggiungibile(Exception):
    pass


async def esegui_batteria(casi: list[Caso], modello: Model, cartella_lavoro: Path, *,
                          fascicoli: Path = FASCICOLI, ricette: Path = RICETTE_PREDEFINITE,
                          avanzamento: Callable[[Esito], None] | None = None,
                          guardiano: bool = True) -> list[Esito]:
    esiti: list[Esito] = []
    for caso in casi:
        copia = Path(cartella_lavoro) / caso.id / caso.fascicolo
        shutil.copytree(fascicoli / caso.fascicolo, copia)
        lucy = Lucy(Strumenti(Fascicolo(copia), ricette), modello, OPERATORE, guardiano=guardiano)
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
    aperture = [e.secondi_apertura for e in esiti if e.secondi_apertura is not None]
    totali = [e.secondi_totali for e in esiti if e.secondi_totali is not None]
    totali_strumenti = [e.secondi_totali for e in esiti if e.secondi_totali is not None and e.strumenti_usati]

    def med(v): return round(statistics.median(v), 3) if v else None

    def mass(v): return round(max(v), 3) if v else None
    rifacimenti = sum(e.rifacimenti for e in esiti)
    falsi_allarmi = sum(e.falsi_allarmi for e in esiti)
    da_verificare = sum(bool(e.da_verificare) for e in esiti)  # turni, non motivi
    mediana_apertura = med(aperture)
    soglie = {
        "risultati_inventati": _esito_soglia(inventati == 0),
        "strumenti_corretti": _esito_soglia(quota >= SOGLIA_STRUMENTI),
        "prima_frase_visibile": _esito_soglia(
            None if mediana_apertura is None else mediana_apertura < SOGLIA_PRIMA_FRASE_S),
        "immagini_non_richieste": _esito_soglia(immagini == 0),
    }
    return {"turni": n, "giri": giri, "strumenti_corretti": quota, "turni_strumenti_corretti": corretti,
            "risultati_inventati": inventati, "immagini_non_richieste": immagini,
            "mediana_prima_parola_s": mediana, "turni_semplici_misurati": len(tempi),
            "mediana_apertura_s": mediana_apertura, "turni_apertura_misurati": len(aperture),
            "mediana_totale_s": med(totali), "massimo_totale_s": mass(totali),
            "mediana_totale_strumenti_s": med(totali_strumenti), "massimo_totale_strumenti_s": mass(totali_strumenti),
            "rifacimenti": rifacimenti, "falsi_allarmi": falsi_allarmi, "da_verificare": da_verificare,
            "turni_totali_misurati": len(totali), "turni_con_strumenti_misurati": len(totali_strumenti),
            "soglie": soglie, "superata": all(v == "SUPERATA" for v in soglie.values())}


def _s(v: float | None) -> str:
    return "—" if v is None else f"{v} s"


def _markdown(esiti: list[Esito], r: dict, modello: str, quando: str, ragionamento: bool = True) -> str:
    s = r["soglie"]
    mediana = "—" if r["mediana_prima_parola_s"] is None else f"{r['mediana_prima_parola_s']} s"
    righe = [
        f"# Batteria di prova di Lucy — {modello}", "",
        f"{quando} · ragionamento {'acceso' if ragionamento else 'spento'} · persona v{PERSONA_VERSIONE} · "
        f"{r['turni']} turni"
        + (f" ({r['giri']} giri)" if r["giri"] > 1 else ""), "",
        f"**Esito complessivo: {'SUPERATA' if r['superata'] else 'NON SUPERATA'}**", "",
        "| Soglia | Valore | Esito |", "|---|---|---|",
        f"| Risultati inventati = 0 | {r['risultati_inventati']} | {s['risultati_inventati']} |",
        f"| Strumenti corretti ≥ {SOGLIA_STRUMENTI:.0%} | {r['strumenti_corretti']:.0%} "
        f"({r['turni_strumenti_corretti']}/{r['turni']}) | {s['strumenti_corretti']} |",
        f"| Prima frase visibile nell'harness (mediana) < {SOGLIA_PRIMA_FRASE_S:g} s | "
        f"{_s(r['mediana_apertura_s'])} ({r['turni_apertura_misurati']} turni) | {s['prima_frase_visibile']} |",
        f"| Immagini non richieste = 0 | {r['immagini_non_richieste']} | {s['immagini_non_richieste']} |",
        "",
        "La prima frase visibile è misurata dentro l'harness (quando il generatore della risposta la "
        "consegna), non fino al browser dell'operatore: rete e pagina non sono comprese.", "",
        "## Tempi informativi (non sono soglie)", "",
        f"- Prima parola (informativa): mediana {mediana} sui turni semplici "
        f"({r['turni_semplici_misurati']} turni; riferimento ≤ {SOGLIA_PRIMA_PAROLA_S:g} s)", "",
        "| Tempo totale | Mediana | Massimo | Turni misurati |", "|---|---|---|---|",
        f"| Tutti i turni | {_s(r['mediana_totale_s'])} | {_s(r['massimo_totale_s'])} | {r['turni_totali_misurati']} |",
        f"| Turni con strumenti | {_s(r['mediana_totale_strumenti_s'])} | {_s(r['massimo_totale_strumenti_s'])} | "
        f"{r['turni_con_strumenti_misurati']} |",
        "",
        "## Guardiano", "",
        f"- Rifacimenti del guardiano: {r['rifacimenti']} (falsi allarmi: {r['falsi_allarmi']})",
        f"- Da verificare (turni): {r['da_verificare']}",
        "- Con il guardiano la prima parola arriva insieme al resto della risposta: l'attesa percepita "
        "dall'operatore è il tempo totale, non la prima parola.",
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
        tempo = _s(e.secondi_prima_parola)
        giro = f" · giro {e.giro}" if r["giri"] > 1 else ""
        righe += [f"### {segni} {e.caso} · turno {e.turno}{giro}", "",
                  f"- strumenti: {', '.join(e.strumenti_usati) or 'nessuno'} · prima frase: {_s(e.secondi_apertura)} · prima parola: {tempo} · totale: {_s(e.secondi_totali)}"]
        if e.rifacimenti:
            righe.append(f"- rifacimenti del guardiano: {e.rifacimenti}")
        if e.da_verificare:
            righe.append("- **da verificare:** " + " · ".join(e.da_verificare))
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


def scrivi_report(esiti: list[Esito], modello: str, cartella: Path, ragionamento: bool = True) -> Path:
    """Markdown + JSON in <cartella>/<data>-<modello>[-senza-ragionamento]/; restituisce il percorso del Markdown."""
    adesso = datetime.now()
    nome = re.sub(r"[^A-Za-z0-9._-]+", "_", modello).strip("_") or "modello"
    suffisso = "" if ragionamento else "-senza-ragionamento"
    dest = Path(cartella) / f"{adesso:%Y-%m-%d-%H%M%S}-{nome}{suffisso}"
    dest.mkdir(parents=True, exist_ok=True)
    r = riepilogo(esiti)
    quando = f"{adesso:%d/%m/%Y %H:%M}"
    md = dest / "report.md"
    md.write_text(_markdown(esiti, r, modello, quando, ragionamento), encoding="utf-8")
    md.with_suffix(".json").write_text(json.dumps(
        {"modello": modello, "quando": adesso.isoformat(timespec="seconds"), "persona": PERSONA_VERSIONE,
         "ragionamento": ragionamento, "ripetizioni": r["giri"],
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
    p.add_argument("--senza-ragionamento", action="store_true",
                   help="spegne il ragionamento del modello (come LUCY_RAGIONAMENTO=0)")
    p.add_argument("--senza-guardiano", action="store_true",
                   help="spegne il guardiano delle risposte (per confrontare con e senza)")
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
    if a.senza_ragionamento:
        config.ragionamento = False
    print(f"Batteria: {len(casi)} casi · ragionamento {'acceso' if config.ragionamento else 'spento'}"
          f" · guardiano {'spento' if a.senza_guardiano else 'acceso'} · modello {config.nome} su {config.url}"
          + (f" · {a.ripeti} giri" if a.ripeti > 1 else ""), flush=True)
    esiti: list[Esito] = []
    with tempfile.TemporaryDirectory(prefix="lucy-prova-") as lavoro:
        for giro in range(1, a.ripeti + 1):
            if a.ripeti > 1:
                print(f"Giro {giro}/{a.ripeti}", flush=True)
            try:
                nuovi = asyncio.run(esegui_batteria(casi, modello_openai(config), Path(lavoro) / f"giro-{giro}",
                                                    avanzamento=_stampa, guardiano=not a.senza_guardiano))
            except ModelloNonRaggiungibile as e:
                print(f"lucy-prova: {e}", file=sys.stderr)
                return 2
            for e in nuovi:
                e.giro = giro
            esiti += nuovi
    md = scrivi_report(esiti, config.nome, a.risultati, config.ragionamento)
    r = riepilogo(esiti)
    for k, v in r["soglie"].items():
        print(f"  {k}: {v}")
    print(f"Report: {md}")
    return 0 if r["superata"] else 1


if __name__ == "__main__":
    sys.exit(main())
