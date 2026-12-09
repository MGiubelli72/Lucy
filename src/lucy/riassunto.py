"""Dal caso del motore a un riassunto compatto da dare al modello."""

from __future__ import annotations

from preflight.report.voci import Voce, controlli_superati, esito, voci

from lucy.correzioni import NON_CLASSIFICATO, TabellaCorrezioni


def voci_problemi(caso: dict) -> list[Voce]:
    """Le voci che sono problemi (non avvisi del motore), nell'ordine del report.
    La posizione (da 1) è il numero `n` del riassunto, usato da mostra_dettaglio."""
    return [v for v in voci(caso) if v.codice]


def riassunto_caso(caso: dict, max_problemi: int = 20, tabella: TabellaCorrezioni | None = None) -> dict:
    tutte = voci(caso)
    problemi = [v for v in tutte if v.codice]
    titolo, dettaglio = esito(caso, tutte)
    return {
        "file": (caso.get("file") or {}).get("nome", ""),
        "profilo": (caso.get("ricetta") or {}).get("nome", ""),
        "stato": caso.get("stato", "errore"),
        "esito": titolo,
        "dettaglio_esito": dettaglio,
        "problemi": [
            {"n": i, "gravita": v.gravita, "titolo": v.titolo, "messaggio": v.messaggio, "pagina": v.pagina,
             "correzioni": tabella.per_problema(v.codice) if tabella else NON_CLASSIFICATO}
            for i, v in enumerate(problemi[:max_problemi], start=1)
        ],
        "problemi_omessi": max(0, len(problemi) - max_problemi),
        "controlli_superati": [riassunto for _, riassunto in controlli_superati(caso)],
        "avvisi_motore": [v.messaggio for v in tutte if not v.codice],
    }
