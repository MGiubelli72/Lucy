"""Gli strumenti di Lucy: unica definizione, letta sia dall'agente (Pydantic AI) sia dal server MCP.

Ogni metodo pubblico elencato in NOMI_STRUMENTI è uno strumento: la firma tipizzata dà lo schema
dei parametri, la docstring è la descrizione che legge il modello (sezione Args: per i parametri).
Gli strumenti accettano solo nomi di file del fascicolo, mai percorsi.
"""

from __future__ import annotations

from pathlib import Path

from preflight.azioni.base import AzioneError
from preflight.azioni.esecutore import applica
from preflight.azioni.registry import get as azione, tutte as tutte_le_azioni
from preflight.engine import run_job
from preflight.recipe import Recipe, load_recipe, parametri_richiesti

from lucy.fascicolo import Fascicolo, NomeNonValido
from lucy.riassunto import riassunto_caso

NOMI_STRUMENTI: tuple[str, ...] = (
    "elenca_file",
    "elenca_profili",
    "analizza",
    "elenca_correzioni",
    "applica_correzione",
)


class StrumentoError(Exception):
    """Errore di uno strumento; il messaggio, in italiano, è destinato al modello."""


class Strumenti:
    def __init__(self, fascicolo: Fascicolo, ricette: Path):
        self.fascicolo = fascicolo
        self.ricette = Path(ricette)

    # --- interni -------------------------------------------------------------------------

    def _profili(self) -> dict[str, Recipe]:
        """Ricette rilette a ogni chiamata; quelle non valide sono ignorate."""
        out: dict[str, Recipe] = {}
        for f in sorted(self.ricette.glob("*.json")):
            try:
                r = load_recipe(f)
            except Exception:  # noqa: BLE001 — una ricetta rotta non deve fermare Lucy
                continue
            out.setdefault(r.name, r)
        return out

    def _percorso(self, nome: str) -> Path:
        try:
            return self.fascicolo.percorso(nome)
        except NomeNonValido as e:
            raise StrumentoError(str(e)) from e

    # --- strumenti -----------------------------------------------------------------------

    def elenca_file(self) -> dict:
        """Elenca i file PDF del fascicolo aperto: gli originali del cliente e quelli già corretti.

        Usa questi nomi, esattamente come sono scritti, negli altri strumenti.
        """
        return {"fascicolo": self.fascicolo.nome, "file": self.fascicolo.file()}

    def elenca_profili(self) -> dict:
        """Elenca i profili di controllo disponibili (per esempio grande_formato), con una
        descrizione e i dati che servono per usarli (per esempio formato_finito_mm).

        Usalo quando l'operatore nomina un tipo di lavoro e non sei sicuro del profilo giusto:
        non inventare mai un profilo che non è in questo elenco.
        """
        return {"profili": [
            {"nome": n, "descrizione": r.raw.get("descrizione", ""), "serve": parametri_richiesti(r)}
            for n, r in self._profili().items()
        ]}

    def analizza(self, file: str, profilo: str, larghezza_mm: float | None = None,
                 altezza_mm: float | None = None) -> dict:
        """Controlla un file del fascicolo con un profilo e restituisce il riassunto dei problemi
        trovati, numerati da 1.

        Se il profilo richiede il formato finito e l'operatore non te l'ha detto, chiediglielo:
        non indovinarlo e non ricavarlo dal file. L'analisi di un file grande può richiedere minuti.

        Args:
            file: nome del file nel fascicolo, come restituito da elenca_file (es. "P04.pdf").
            profilo: nome del profilo di controllo, come restituito da elenca_profili (es. "grande_formato").
            larghezza_mm: larghezza del formato finito in millimetri, detta dall'operatore.
            altezza_mm: altezza del formato finito in millimetri, detta dall'operatore.
        """
        profili = self._profili()
        ricetta = profili.get(profilo)
        if ricetta is None:
            raise StrumentoError(f"il profilo {profilo!r} non esiste. Profili disponibili: "
                                 f"{', '.join(profili) or 'nessuno'}.")
        percorso = self._percorso(file)
        parametri: dict = {}
        if "formato_finito_mm" in parametri_richiesti(ricetta) or larghezza_mm is not None \
                or altezza_mm is not None:
            if larghezza_mm is None or altezza_mm is None:
                raise StrumentoError("serve il formato finito (larghezza e altezza in mm): "
                                     "chiedilo all'operatore, non indovinarlo")
            parametri["formato_finito_mm"] = {"larghezza": larghezza_mm, "altezza": altezza_mm}
        caso = run_job(percorso, ricetta, parametri, channel="lucy").to_dict()
        self.fascicolo.salva_caso(file, caso)
        return riassunto_caso(caso)

    def elenca_correzioni(self) -> dict:
        """Elenca le correzioni automatiche disponibili, con descrizione e parametri.

        Una correzione si applica solo dopo il sì esplicito dell'operatore.
        """
        return {"correzioni": [
            {"nome": a.name, "descrizione": a.description, "parametri": a.params_schema}
            for a in tutte_le_azioni()
        ]}

    def applica_correzione(self, file: str, correzione: str, parametri: dict | None = None) -> dict:
        """Applica una correzione a un file e salva il risultato come nuovo file nel fascicolo;
        l'originale non viene mai modificato. Restituisce cosa è cambiato e la verifica.

        Usalo SOLO dopo che l'operatore ha detto sì a quella correzione su quel file.

        Args:
            file: nome del file da correggere, come restituito da elenca_file.
            correzione: nome della correzione, come restituito da elenca_correzioni (es. "testo_nero_k100").
            parametri: parametri della correzione, se servono; altrimenti si usano i valori predefiniti.
        """
        cls = azione(correzione)
        if cls is None:
            nomi = ", ".join(a.name for a in tutte_le_azioni())
            raise StrumentoError(f"la correzione {correzione!r} non esiste. Correzioni disponibili: {nomi}.")
        origine = self._percorso(file)
        destinazione = self.fascicolo.nuovo_corretto(file, correzione)
        try:
            r = applica(origine, destinazione, cls(), parametri or {}).to_dict()
        except AzioneError as e:
            raise StrumentoError(str(e)) from e
        r["origine"], r["destinazione"] = file, destinazione.name
        return r
