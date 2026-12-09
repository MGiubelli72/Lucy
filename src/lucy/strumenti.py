"""Gli strumenti di Lucy: unica definizione, letta sia dall'agente (Pydantic AI) sia dal server MCP.

Ogni metodo pubblico elencato in NOMI_STRUMENTI è uno strumento: la firma tipizzata dà lo schema
dei parametri, la docstring è la descrizione che legge il modello (sezione Args: per i parametri).
Gli strumenti accettano solo nomi di file del fascicolo, mai percorsi.
"""

from __future__ import annotations

import functools
import logging
import os
import threading
from pathlib import Path

import pikepdf
import preflight

from preflight.azioni.base import AzioneError
from preflight.azioni.esecutore import applica
from preflight.azioni.registry import get as azione, tutte as tutte_le_azioni
from preflight.engine import run_job
from preflight.pdf.backend import AnalysisError
from preflight.recipe import Recipe, load_recipe, parametri_richiesti

from lucy import immagini
from lucy.correzioni import TabellaCorrezioni, verifica
from lucy.fascicolo import Fascicolo, NomeNonValido
from lucy.immagini import ImmagineError
from lucy.riassunto import riassunto_caso, voci_problemi

NOMI_STRUMENTI: tuple[str, ...] = (
    "elenca_file",
    "esito",
    "elenca_profili",
    "analizza",
    "elenca_correzioni",
    "applica_correzione",
    "mostra_dettaglio",
    "mostra_pagina",
    "mostra_prima_dopo",
)

# ricette del motore installato (dipendenza a percorso, editable); LUCY_RICETTE la sostituisce
RICETTE_PREDEFINITE = Path(os.environ.get("LUCY_RICETTE") or Path(preflight.__file__).parents[2] / "ricette")


log = logging.getLogger("lucy.strumenti")

# Un solo strumento alla volta in tutto il processo: il motore disegna con pypdfium2, che non è
# thread-safe, e Pydantic AI / MCP eseguono in thread paralleli le chiamate che il modello fa insieme
# (provato: crash del processo con due mostra_pagina nella stessa risposta).
MOTORE = threading.RLock()


class StrumentoError(Exception):
    """Errore di uno strumento; il messaggio, in italiano, è destinato al modello."""


def _strumento(metodo):
    """Uno strumento: eseguito in serie (MOTORE) e senza eccezioni diverse da StrumentoError, così la
    conversazione continua qualunque cosa succeda nel motore. Firma e docstring restano quelle del metodo."""

    @functools.wraps(metodo)
    def chiama(self, *args, **kwargs):
        with MOTORE:
            try:
                return metodo(self, *args, **kwargs)
            except StrumentoError:
                raise
            except Exception as e:  # noqa: BLE001
                log.exception("errore inatteso in %s", metodo.__name__)
                raise StrumentoError(f"errore interno durante {metodo.__name__}: {type(e).__name__}: {e}. "
                                     "Dillo all'operatore; non inventare un esito.") from e

    return chiama


def tabella_verificata() -> TabellaCorrezioni:
    """La tabella delle correzioni, caricata e verificata contro le azioni del motore
    (TabellaNonValida, con messaggio in italiano, se non è coerente)."""
    tabella = TabellaCorrezioni.carica()
    verifica(tabella, {a.name for a in tutte_le_azioni()})
    return tabella


class Strumenti:
    def __init__(self, fascicolo: Fascicolo, ricette: Path, tabella: TabellaCorrezioni | None = None):
        """`tabella`: già caricata e verificata (la pagina lo fa una volta all'avvio); se manca,
        la si carica e verifica qui (chat da terminale, MCP, batteria)."""
        self.fascicolo = fascicolo
        self.ricette = Path(ricette)
        self.tabella = tabella if tabella is not None else tabella_verificata()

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

    @_strumento
    def elenca_file(self) -> dict:
        """Elenca i file PDF del fascicolo aperto: gli originali del cliente e quelli già corretti.

        Per ogni file dice il nome e se è già stato controllato; se sì, anche con quale profilo,
        lo stato e l'esito dell'ultimo controllo. I nomi da usare, esattamente come sono scritti,
        negli altri strumenti sono i valori di "nome".
        """
        file = []
        for nome in self.fascicolo.file():
            try:
                caso = self.fascicolo.caso(nome)
                r = riassunto_caso(caso) if caso is not None else None
            except Exception:  # noqa: BLE001 — un caso salvato illeggibile non deve nascondere gli altri file
                log.warning("caso salvato non leggibile per %s", nome, exc_info=True)
                file.append({"nome": nome, "controllato": False, "nota": "il controllo salvato non è leggibile"})
                continue
            if r is None:
                file.append({"nome": nome, "controllato": False})
                continue
            file.append({"nome": nome, "controllato": True, "profilo": r["profilo"],
                         "stato": r["stato"], "esito": r["esito"]})
        return {"fascicolo": self.fascicolo.nome, "file": file}

    @_strumento
    def esito(self, file: str) -> dict:
        """Legge l'esito dell'ultimo controllo già fatto su un file del fascicolo, senza rifarlo.

        Usalo PRIMA di analizza quando l'operatore chiede com'è andato un file (o elenca_file lo dà
        come già controllato). Non richiede profilo né formato. I problemi sono numerati come in
        analizza, quindi mostra_dettaglio funziona subito dopo. Se il file non è mai stato
        controllato risponde con un errore: allora serve analizza.

        Ogni problema ha il campo "correzioni": una lista di nomi = le correzioni automatiche che lo
        risolvono; "nessuna correzione automatica" = non ce ne sono; "non classificato" = non si sa:
        guarda elenca_correzioni prima di dire che una correzione non c'è.

        Args:
            file: nome del file nel fascicolo, come restituito da elenca_file (es. "P04.pdf").
        """
        self._percorso(file)  # il file deve esistere nel fascicolo
        try:
            caso = self.fascicolo.caso(file)
            r = riassunto_caso(caso, tabella=self.tabella) if caso is not None else None
        except Exception as e:  # noqa: BLE001
            raise StrumentoError(f"il controllo salvato per {file!r} non è leggibile ({type(e).__name__}): "
                                 "rifallo con analizza, chiedendo all'operatore profilo e, se serve, formato "
                                 "finito.") from e
        if r is None:
            raise StrumentoError(f"il file {file!r} non è ancora stato controllato: usa analizza, con il "
                                 "profilo e, se il profilo lo richiede, il formato finito chiesto all'operatore.")
        return r

    @_strumento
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

    @_strumento
    def analizza(self, file: str, profilo: str, larghezza_mm: float | None = None,
                 altezza_mm: float | None = None) -> dict:
        """Controlla un file del fascicolo con un profilo e restituisce il riassunto dei problemi
        trovati, numerati da 1.

        Se il profilo richiede il formato finito e l'operatore non te l'ha detto, chiediglielo:
        non indovinarlo e non ricavarlo dal file. L'analisi di un file grande può richiedere minuti.

        Ogni problema ha il campo "correzioni": una lista di nomi = le correzioni automatiche che lo
        risolvono; "nessuna correzione automatica" = non ce ne sono; "non classificato" = non si sa:
        guarda elenca_correzioni prima di dire che una correzione non c'è.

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
        return riassunto_caso(caso, tabella=self.tabella)

    @_strumento
    def elenca_correzioni(self) -> dict:
        """Elenca le correzioni automatiche disponibili, con descrizione e parametri.

        Una correzione si applica solo dopo il sì esplicito dell'operatore.
        """
        return {"correzioni": [
            {"nome": a.name, "descrizione": a.description, "parametri": a.params_schema}
            for a in tutte_le_azioni()
        ]}

    @_strumento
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
        except (pikepdf.PdfError, AnalysisError) as e:
            raise StrumentoError(f"il file {file!r} non è leggibile come PDF ({e}): nessuna correzione applicata. "
                                 "Dillo all'operatore.") from e
        r["origine"], r["destinazione"] = file, destinazione.name
        return r

    # --- strumenti visivi ------------------------------------------------------------------

    def _immagine(self, img, prefisso: str, didascalia: str) -> dict:
        nome = immagini.salva_png(img, self.fascicolo.cartella_immagini, prefisso)
        return {"file": nome, "didascalia": didascalia, "larghezza_px": img.width, "altezza_px": img.height}

    @_strumento
    def mostra_dettaglio(self, file: str, problema: int) -> dict:
        """Usalo SOLO se l'operatore ha chiesto esplicitamente di vedere qualcosa.

        Mostra all'operatore un ingrandimento della zona di un problema trovato dall'ultima analisi
        del file. Non usarlo per spiegare o proporre: per quello bastano le parole.

        Args:
            file: nome del file nel fascicolo, già analizzato con analizza.
            problema: numero del problema nel riassunto dell'analisi (n, da 1).
        """
        percorso = self._percorso(file)
        caso = self.fascicolo.caso(file)
        if caso is None:
            raise StrumentoError(f"il file {file!r} non è ancora stato controllato: analizza prima il file.")
        try:
            img = immagini.ritaglio(percorso, caso, problema)
        except ImmagineError as e:
            raise StrumentoError(str(e)) from e
        voce = voci_problemi(caso)[problema - 1]
        dove = f", pagina {voce.pagina}" if voce.pagina else ""
        didascalia = f"{file}{dove} — problema {problema}: {voce.titolo}. {voce.messaggio}".strip()
        return {"immagine": self._immagine(img, f"dettaglio-{problema}", didascalia),
                "problema": {"n": problema, "titolo": voce.titolo, "messaggio": voce.messaggio,
                             "pagina": voce.pagina}}

    @_strumento
    def mostra_pagina(self, file: str, pagina: int) -> dict:
        """Usalo SOLO se l'operatore ha chiesto esplicitamente di vedere qualcosa.

        Mostra all'operatore una pagina intera del file.

        Args:
            file: nome del file nel fascicolo, come restituito da elenca_file.
            pagina: numero della pagina, da 1.
        """
        percorso = self._percorso(file)
        try:
            img = immagini.pagina(percorso, pagina)
            totale = immagini.pagine_totali(percorso)
        except ImmagineError as e:
            raise StrumentoError(str(e)) from e
        return {"immagine": self._immagine(img, f"pagina-{pagina}", f"{file}, pagina {pagina} di {totale}"),
                "file": file, "pagina": pagina, "pagine_totali": totale}

    @_strumento
    def mostra_prima_dopo(self, originale: str, corretto: str, pagina: int = 1) -> dict:
        """Usalo SOLO se l'operatore ha chiesto esplicitamente di vedere qualcosa.

        Mostra all'operatore la stessa pagina di due file affiancati: a sinistra l'originale,
        a destra la versione corretta.

        Args:
            originale: nome del file prima della correzione.
            corretto: nome del file corretto, come restituito da applica_correzione.
            pagina: numero della pagina da confrontare, da 1.
        """
        prima, dopo = self._percorso(originale), self._percorso(corretto)
        try:
            img = immagini.prima_dopo(prima, dopo, pagina)
        except ImmagineError as e:
            raise StrumentoError(str(e)) from e
        didascalia = f"pagina {pagina}: a sinistra {originale}, a destra {corretto}"
        return {"immagine": self._immagine(img, f"prima-dopo-{pagina}", didascalia),
                "originale": originale, "corretto": corretto, "pagina": pagina}
