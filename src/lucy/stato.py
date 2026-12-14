"""Testi dell'harness mostrati all'operatore (lucy.stato).

Questi testi li mostra il codice, non il modello: apertura del turno, conferma di lavoro in corso,
fermata, blocco e frasi che accompagnano ogni chiamata agli strumenti.
"""

from __future__ import annotations

APERTURE: tuple[str, ...] = ("Ok, controllo.", "Lasciami verificare.", "Vediamo subito.")
CONFERMA = "Ci sto ancora lavorando…"
FERMATA = "Mi sono fermata."
BLOCCATA = "Mi sono bloccata su questa risposta: riprova o chiedimelo in un altro modo."

_CI_LAVORO = "Ci lavoro…"


def apertura(n: int) -> str:
    """Frase di apertura del turno, a rotazione sul numero del turno."""
    return APERTURE[n % len(APERTURE)]


def _argomento(argomenti: dict, chiave: str) -> str | None:
    valore = argomenti.get(chiave)
    return valore if isinstance(valore, str) and valore else None


def frase_strumento(nome: str, argomenti: dict) -> str:
    """Frase che descrive una chiamata a uno strumento; «Ci lavoro…» se manca un argomento."""
    if nome == "elenca_file":
        return "Guardo i file del fascicolo…"
    if nome == "elenca_profili":
        return "Guardo i profili…"
    if nome == "elenca_correzioni":
        return "Guardo le correzioni disponibili…"
    if nome in ("esito", "analizza"):
        file = _argomento(argomenti, "file")
        return f"Verifico {file}…" if file else _CI_LAVORO
    if nome == "applica_correzione":
        correzione = _argomento(argomenti, "correzione")
        file = _argomento(argomenti, "file")
        if correzione and file:
            return f"Applico {correzione} a {file}…"
        return _CI_LAVORO
    if nome in ("mostra_dettaglio", "mostra_pagina"):
        file = _argomento(argomenti, "file")
        return f"Preparo l'immagine di {file}…" if file else _CI_LAVORO
    if nome == "mostra_prima_dopo":
        originale = _argomento(argomenti, "originale")
        return f"Preparo l'immagine di {originale}…" if originale else _CI_LAVORO
    return _CI_LAVORO


def messaggio_fermata(file_controllati: list[str]) -> str:
    """Messaggio di fermata; se ci sono file già analizzati li elenca (senza duplicati, in ordine)."""
    visti: list[str] = []
    for file in file_controllati:
        if file not in visti:
            visti.append(file)
    if not visti:
        return FERMATA
    return f"{FERMATA} Ho già controllato: {', '.join(visti)}."
