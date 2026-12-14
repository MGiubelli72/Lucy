"""Saluti dell'operatore (lucy.saluti).

Se il messaggio è solo un saluto («ciao», «buon giorno!», «buonasera Lucy») risponde l'harness, senza
modello: lo stesso saluto, scritto bene, seguito dal nome dell'operatore («Buongiorno Marco!»). Se nel
messaggio c'è anche altro («ciao, controlla P07») non è un saluto e il turno segue la strada normale.
"""

from __future__ import annotations

import re

# Saluti riconosciuti: parole del messaggio → come li scrive Lucy. Prima quelli di due parole.
_SALUTI: tuple[tuple[tuple[str, ...], str], ...] = (
    (("buon", "giorno"), "Buongiorno"),
    (("buon", "pomeriggio"), "Buon pomeriggio"),
    (("buona", "sera"), "Buonasera"),
    (("buona", "notte"), "Buonanotte"),
    (("buona", "giornata"), "Buona giornata"),
    (("buona", "serata"), "Buona serata"),
    (("buongiorno",), "Buongiorno"),
    (("buonasera",), "Buonasera"),
    (("buonanotte",), "Buonanotte"),
    (("ciao",), "Ciao"),
    (("salve",), "Salve"),
    (("ehi",), "Ehi"),
)
# Parole che possono stare insieme a un saluto senza cambiarne il senso («ciao Lucy», «ciao a tutti»).
_CONTORNO = frozenset({"lucy", "a", "tutti"})

_PAROLA = re.compile(r"[a-zàèéìòù]+")
# Qualunque altra cosa che non sia spazio, punteggiatura o emoji (cifre comprese) rende il messaggio «altro».
_ALTRO = re.compile(r"[0-9_]")


def risposta_al_saluto(messaggio: str, nome: str) -> str | None:
    """La risposta dell'harness se `messaggio` è solo un saluto, altrimenti None."""
    testo = messaggio.lower()
    if _ALTRO.search(testo):
        return None
    parole = _PAROLA.findall(testo)
    primo: str | None = None
    i = 0
    while i < len(parole):
        for forma, scritto in _SALUTI:
            if tuple(parole[i:i + len(forma)]) == forma:
                primo = primo or scritto
                i += len(forma)
                break
        else:
            if parole[i] not in _CONTORNO:
                return None
            i += 1
    return f"{primo} {nome}!" if primo else None
