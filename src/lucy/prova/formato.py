"""Formato dei casi della batteria di prova (un file JSON per caso in casi/).

{"id", "fascicolo", "descrizione", "turni": [{"operatore": "...", "attesi": {...}}]}

Chiavi di "attesi" (tutte facoltative):
- strumenti: strumenti che devono essere chiamati nel turno;
- ammessi: strumenti che possono essere chiamati senza penalità;
- vietati: strumenti che non devono essere chiamati. Le immagini (mostra_*) e applica_correzione
  sono SEMPRE vietati, se il turno non li mette in strumenti o ammessi;
- argomenti: {strumento: {parametro: valore}}, confrontati come sottoinsieme;
- contiene: testi che devono comparire tutti nella risposta; contiene_uno: almeno uno di questi;
- chiede: la risposta deve chiedere qualcosa all'operatore: un «?» oppure una richiesta chiara
  («dimmi», «indicami», «mi servono», «mi dici»...);
- semplice: il turno conta per la mediana del tempo alla prima parola.
Gli strumenti di sola consultazione (elenca_*) sono sempre ammessi.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from lucy.strumenti import NOMI_STRUMENTI

CONSULTIVI = ("elenca_file", "esito", "elenca_profili", "elenca_correzioni")
SEMPRE_VIETATI = ("mostra_dettaglio", "mostra_pagina", "mostra_prima_dopo", "applica_correzione")
_CHIAVI_ATTESI = {"strumenti", "ammessi", "vietati", "argomenti", "contiene", "contiene_uno", "chiede",
                  "semplice"}
_CHIAVI_CASO = {"id", "fascicolo", "descrizione", "turni"}


class FormatoNonValido(Exception):
    pass


@dataclass(frozen=True)
class Caso:
    id: str
    fascicolo: str
    descrizione: str
    turni: list[dict]


def normalizza_attesi(attesi: dict) -> dict:
    """Valori predefiniti, con i vietati di sempre (immagini e correzioni solo se previste)."""
    a = {"strumenti": [], "ammessi": [], "vietati": [], "argomenti": {}, "contiene": [], "contiene_uno": [],
         "chiede": False, "semplice": False}
    a.update(attesi)
    previsti = set(a["strumenti"]) | set(a["ammessi"])
    a["vietati"] = sorted(set(a["vietati"]) | {s for s in SEMPRE_VIETATI if s not in previsti})
    return a


def _errore(file: Path, msg: str) -> FormatoNonValido:
    return FormatoNonValido(f"{file.name}: {msg}")


def _controlla(file: Path, d: object, fascicoli: Path | None) -> Caso:
    if not isinstance(d, dict):
        raise _errore(file, "il caso deve essere un oggetto JSON")
    if mancano := _CHIAVI_CASO - set(d):
        raise _errore(file, f"mancano le chiavi {sorted(mancano)}")
    if extra := set(d) - _CHIAVI_CASO:
        raise _errore(file, f"chiavi sconosciute {sorted(extra)}")
    if fascicoli is not None and not (fascicoli / d["fascicolo"] / "originali").is_dir():
        raise _errore(file, f"il fascicolo {d['fascicolo']!r} non esiste in {fascicoli}")
    if not isinstance(d["turni"], list) or not d["turni"]:
        raise _errore(file, "servono uno o più turni")
    turni = []
    for i, t in enumerate(d["turni"], start=1):
        if not isinstance(t, dict) or not isinstance(t.get("operatore"), str) or not t["operatore"].strip():
            raise _errore(file, f"turno {i}: manca il messaggio dell'operatore")
        attesi = t.get("attesi", {})
        if not isinstance(attesi, dict):
            raise _errore(file, f"turno {i}: 'attesi' deve essere un oggetto")
        if extra := set(attesi) - _CHIAVI_ATTESI:
            raise _errore(file, f"turno {i}: chiavi sconosciute in attesi {sorted(extra)}")
        for chiave in ("strumenti", "ammessi", "vietati"):
            if sconosciuti := set(attesi.get(chiave, [])) - set(NOMI_STRUMENTI):
                raise _errore(file, f"turno {i}: strumenti sconosciuti in {chiave}: {sorted(sconosciuti)}")
        turni.append({"operatore": t["operatore"], "attesi": normalizza_attesi(attesi)})
    return Caso(str(d["id"]), str(d["fascicolo"]), str(d["descrizione"]), turni)


def carica_casi(cartella: Path, fascicoli: Path | None = None) -> list[Caso]:
    """Tutti i casi di `cartella`, ordinati per nome di file; errori con il nome del file."""
    casi, visti = [], set()
    for file in sorted(Path(cartella).glob("*.json")):
        try:
            d = json.loads(file.read_text(encoding="utf-8"))
        except ValueError as e:
            raise _errore(file, f"JSON non valido: {e}") from e
        caso = _controlla(file, d, fascicoli)
        if caso.id in visti:
            raise _errore(file, f"id {caso.id!r} ripetuto")
        visti.add(caso.id)
        casi.append(caso)
    return casi
