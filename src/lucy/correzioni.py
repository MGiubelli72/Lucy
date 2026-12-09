"""Tabella problema -> correzioni automatiche, approvata dall'utente.

Il motore ha le azioni ma non dice quale problema risolve ciascuna: l'abbinamento sta in
`correzioni_per_problema.json`. Finché la tabella non è approvata, ogni problema è «non classificato»
e Lucy non può né affermare né negare correzioni automatiche senza aver guardato `elenca_correzioni`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

NON_CLASSIFICATO = "non classificato"
NESSUNA = "nessuna correzione automatica"
PERCORSO_PREDEFINITO = Path(__file__).with_name("correzioni_per_problema.json")


class TabellaNonValida(Exception):
    """La tabella delle correzioni non è coerente col motore; il messaggio è in italiano."""


@dataclass(frozen=True)
class TabellaCorrezioni:
    approvata: bool
    problemi: dict[str, list[str]]

    @classmethod
    def carica(cls, percorso: Path | None = None) -> TabellaCorrezioni:
        percorso = Path(percorso or PERCORSO_PREDEFINITO)
        try:
            dati = json.loads(percorso.read_text(encoding="utf-8"))
            problemi = dati.get("problemi", {})
            if not isinstance(problemi, dict) or not all(
                    isinstance(a, list) and all(isinstance(x, str) for x in a) for a in problemi.values()):
                raise ValueError("«problemi» deve associare a ogni codice una lista di nomi di azioni")
            return cls(approvata=dati.get("approvata") is True,
                       problemi={codice: list(azioni) for codice, azioni in problemi.items()})
        except (OSError, ValueError, AttributeError) as e:
            raise TabellaNonValida(f"la tabella delle correzioni ({percorso.name}) non è leggibile: {e}") from e

    def per_problema(self, codice: str) -> list[str] | str:
        """Le azioni che correggono il problema, «nessuna correzione automatica» o «non classificato»
        (codice assente o tabella non approvata)."""
        if not self.approvata or codice not in self.problemi:
            return NON_CLASSIFICATO
        return list(self.problemi[codice]) or NESSUNA


def verifica(tabella: TabellaCorrezioni, nomi_azioni: set[str]) -> list[str]:
    """Controlla che la tabella citi solo azioni del motore; restituisce le azioni del motore che
    la tabella non cita (ordinate)."""
    citate = {a for azioni in tabella.problemi.values() for a in azioni}
    sconosciute = sorted(citate - nomi_azioni)
    if sconosciute:
        raise TabellaNonValida("la tabella delle correzioni cita azioni che il motore non ha: "
                               + ", ".join(sconosciute))
    return sorted(nomi_azioni - citate)
