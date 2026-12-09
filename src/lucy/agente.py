"""Lucy: l'agente (Pydantic AI) con la persona e gli strumenti, che produce un flusso di eventi.

La chat da terminale oggi e il server della chat domani si limitano a leggere gli eventi di
`Lucy.rispondi`: Testo, Chiamata, Risultato, Immagine, Fine, ErroreModello, Rifatto, DaVerificare.
Il guardiano trattiene il testo del modello, lo controlla con `lucy.controlli` a fine corsa e, se non
passa, rifà un giro una volta sola; solo dopo emette il testo approvato (o «da verificare»).
Niente telemetria: né Logfire né instrument; il banner di Pydantic AI è spento.
"""

from __future__ import annotations

import functools
import os
import re
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path

import pydantic_ai
from pydantic_ai import Agent, AgentRunResultEvent, Tool
from pydantic_ai.exceptions import AgentRunError, ModelAPIError
from pydantic_ai.messages import (FunctionToolCallEvent, FunctionToolResultEvent, ModelMessage, PartDeltaEvent,
                                  PartStartEvent, TextPart, TextPartDelta, ToolCallPart, ToolReturnPart,
                                  UserPromptPart)
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.openai import OpenAIProvider

from lucy.controlli import Rilievo, controlla, fatti
from lucy.strumenti import NOMI_STRUMENTI, Strumenti, StrumentoError

pydantic_ai.BANNER_ENABLED = False

PERSONA = (Path(__file__).parent / "persona.md").read_text(encoding="utf-8")
_v = re.match(r"<!--\s*versione:\s*(\S+)\s*-->", PERSONA)
PERSONA_VERSIONE: str = _v.group(1) if _v else "?"


# --- configurazione del modello ----------------------------------------------------------

@dataclass
class ConfigModello:
    url: str
    nome: str
    chiave: str = "nessuna"
    ragionamento: bool = True  # False: vLLM non fa ragionare il modello (enable_thinking spento)

    @classmethod
    def da_ambiente(cls) -> ConfigModello:
        return cls(url=os.environ.get("LUCY_MODELLO_URL") or "http://127.0.0.1:1234/v1",
                   nome=os.environ.get("LUCY_MODELLO") or "lucy",
                   chiave=os.environ.get("LUCY_MODELLO_CHIAVE") or "nessuna",
                   ragionamento=os.environ.get("LUCY_RAGIONAMENTO", "").strip().lower()
                   not in ("0", "no", "falso", "false"))


def modello_openai(c: ConfigModello) -> Model:
    """Modello con API compatibile OpenAI (LM Studio sul Mac, vLLM sul PGX)."""
    impostazioni = None if c.ragionamento else \
        OpenAIChatModelSettings(extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    return OpenAIChatModel(c.nome, provider=OpenAIProvider(base_url=c.url, api_key=c.chiave),
                           settings=impostazioni)


# --- eventi ------------------------------------------------------------------------------

@dataclass(frozen=True)
class Testo:
    __test__ = False  # il nome inizia con "Test": pytest non deve raccoglierla
    delta: str


@dataclass(frozen=True)
class Chiamata:
    strumento: str
    argomenti: dict


@dataclass(frozen=True)
class Risultato:
    strumento: str
    ok: bool
    contenuto: dict | str


@dataclass(frozen=True)
class Immagine:
    file: str  # nome in immagini/ del fascicolo
    didascalia: str


@dataclass(frozen=True)
class _NuovaParte:
    """Interno a `_corsa`: inizia una nuova parte di testo del modello (non arriva mai fuori da Lucy)."""


@dataclass(frozen=True)
class Fine:
    storia: list[ModelMessage] = field(repr=False)
    secondi_prima_parola: float | None  # dal messaggio alla prima uscita del modello (testo o chiamata)
    secondi_totali: float | None = None  # dal messaggio alla risposta completa


@dataclass(frozen=True)
class ErroreModello:
    messaggio: str


@dataclass(frozen=True)
class Rifatto:
    """Il guardiano ha mandato indietro la prima risposta (`testo`, mai mostrato): segue il secondo giro."""
    motivi: list[str]
    testo: str = ""


@dataclass(frozen=True)
class DaVerificare:
    """Anche la seconda risposta non passa il guardiano: il Testo che segue va verificato."""
    motivi: list[str]


Evento = Testo | Chiamata | Risultato | Immagine | Fine | ErroreModello | Rifatto | DaVerificare


# --- agente ------------------------------------------------------------------------------

def _strumento(strumenti: Strumenti, nome: str):
    """Il metodo, con la stessa firma e docstring; uno StrumentoError diventa {"errore": ...}
    e la conversazione continua (il modello legge il messaggio). Non si usa ModelRetry, che
    consumerebbe i tentativi anche su errori legittimi come "chiedi il formato"."""
    metodo = getattr(strumenti, nome)

    @functools.wraps(metodo)
    def chiama(*args, **kwargs):
        try:
            return metodo(*args, **kwargs)
        except StrumentoError as e:
            return {"errore": str(e)}
        except Exception as e:  # noqa: BLE001 — ultima difesa: la chat non deve chiudersi
            return {"errore": f"errore interno durante {nome}: {type(e).__name__}: {e}"}

    return chiama


def _argomenti(part: ToolCallPart) -> dict:
    try:
        return part.args_as_dict()
    except Exception:  # noqa: BLE001 — argomenti non JSON da un modello piccolo
        return {"argomenti_non_leggibili": str(part.args)}


# --- guardiano --------------------------------------------------------------------------

_RIFACIMENTO = "[controllo automatico]"
_COMMENTO = re.compile(r"<!--.*?-->", re.S)


def _motivo(r: Rilievo) -> str:
    return {"numero": f"il numero {r.dettaglio} non viene da nessuno strumento né dall'operatore",
            "file": f"il file {r.dettaglio} non risulta nel fascicolo",
            "correzione": f"«{r.dettaglio}» parla di correzioni senza averle guardate con elenca_correzioni",
            "strumento_descritto": f"«{r.dettaglio}» descrive uno strumento invece di chiamarlo",
            }.get(r.tipo, f"{r.tipo}: {r.dettaglio}")


def _messaggio_rifacimento(motivi: list[str]) -> str:
    return (f"{_RIFACIMENTO} L'operatore non ha visto la tua risposta precedente, che conteneva cose non "
            f"verificate: {'; '.join(motivi)}. Verifica con gli strumenti o togli quelle affermazioni, poi scrivi "
            "la risposta per l'operatore da capo, come se fosse la prima: niente scuse e nessun accenno a questo "
            "controllo.")


def _fatti_della_storia(storia: list[ModelMessage] | None) -> tuple[list, list[str]]:
    """Risultati degli strumenti e parole dell'operatore dei turni precedenti; i messaggi del guardiano
    (che citano proprio i dati non verificati) non sono parole dell'operatore."""
    risultati, testi = [], []
    for m in storia or []:
        for p in m.parts:
            if isinstance(p, ToolReturnPart):
                risultati.append(p.content if isinstance(p.content, (dict, str)) else str(p.content))
            elif isinstance(p, UserPromptPart):
                testo = p.content if isinstance(p.content, str) else str(p.content)
                if not testo.startswith(_RIFACIMENTO):
                    testi.append(testo)
    return risultati, testi


# --- agente ------------------------------------------------------------------------------

class Lucy:
    def __init__(self, strumenti: Strumenti, modello: Model, operatore: str = "operatore",
                 guardiano: bool = True):
        self.strumenti = strumenti
        self.modello = modello
        self.guardiano = guardiano
        variabile = f"Stai parlando con {operatore}. Fascicolo aperto: {strumenti.fascicolo.nome}."
        istruzioni = f"{PERSONA}\n\n{variabile}"
        # i numeri del nome del fascicolo e dell'operatore sono fatti noti; quelli della persona valgono solo
        # con la loro unità (controlli.fatti); i commenti HTML (es. la versione) non sono regole e restano fuori
        self._istruzioni_note = variabile
        self._persona_nota = _COMMENTO.sub("", PERSONA)
        self._agente = Agent(modello, instructions=istruzioni, retries=2,
                             tools=[Tool(_strumento(strumenti, n), name=n) for n in NOMI_STRUMENTI])

    def _url(self) -> str:
        return str(getattr(self.modello, "base_url", None) or "?")

    async def _corsa(self, messaggio: str, storia: list[ModelMessage] | None,
                     segna: Callable[[], None]) -> AsyncIterator[Evento]:
        """Un giro dell'agente: gli eventi grezzi, con i Testo a pezzi. `Fine` qui porta solo la storia:
        i tempi li mette `rispondi`. `segna()` è chiamata alla prima uscita del modello."""
        try:
            async with self._agente.run_stream_events(messaggio, message_history=storia) as eventi:
                async for e in eventi:
                    if isinstance(e, PartStartEvent) and isinstance(e.part, TextPart):
                        yield _NuovaParte()
                        if not e.part.content:
                            continue
                        if e.part.content.strip():  # le righe vuote iniziali non sono la prima parola
                            segna()
                        yield Testo(e.part.content)
                    elif isinstance(e, PartDeltaEvent) and isinstance(e.delta, TextPartDelta) \
                            and e.delta.content_delta:
                        if e.delta.content_delta.strip():
                            segna()
                        yield Testo(e.delta.content_delta)
                    elif isinstance(e, FunctionToolCallEvent):
                        segna()
                        yield Chiamata(e.part.tool_name, _argomenti(e.part))
                    elif isinstance(e, FunctionToolResultEvent):
                        contenuto = e.part.content
                        if not isinstance(contenuto, (dict, str)):
                            contenuto = str(contenuto)
                        riprovato = getattr(e.part, "outcome", None) in ("retried", "failed")
                        ok = not riprovato and not (isinstance(contenuto, dict) and "errore" in contenuto)
                        yield Risultato(e.part.tool_name, ok, contenuto)
                        if ok and isinstance(contenuto, dict) and isinstance(contenuto.get("immagine"), dict):
                            img = contenuto["immagine"]
                            yield Immagine(img.get("file", ""), img.get("didascalia", ""))
                    elif isinstance(e, AgentRunResultEvent):
                        yield Fine(e.result.all_messages(), None)
        except ModelAPIError as e:
            yield ErroreModello(f"modello non raggiungibile su {self._url()}: {e}")
        except AgentRunError as e:
            yield ErroreModello(f"il modello ha risposto in modo inatteso: {e}")

    async def rispondi(self, messaggio: str, storia: list[ModelMessage] | None = None) -> AsyncIterator[Evento]:
        """Gli eventi della risposta. Con il guardiano acceso il testo è trattenuto e, approvato, emesso
        come un solo Testo subito prima di Fine; Chiamata, Risultato e Immagine passano subito."""
        t0 = time.monotonic()
        prima: float | None = None

        def segna() -> None:
            nonlocal prima
            if prima is None:
                prima = round(time.monotonic() - t0, 3)

        def fine(storia_finale: list[ModelMessage]) -> Fine:
            return Fine(storia_finale, prima, round(time.monotonic() - t0, 3))

        if not self.guardiano:
            async for e in self._corsa(messaggio, storia, segna):
                if not isinstance(e, _NuovaParte):
                    yield fine(e.storia) if isinstance(e, Fine) else e
            return

        risultati, testi_operatore = _fatti_della_storia(storia)
        testi_operatore.append(messaggio)
        chiamate: list[str] = []

        async def giro(msg: str, st: list[ModelMessage] | None, esito: dict):
            """Inoltra Chiamata/Risultato/Immagine, trattiene il resto in `esito`. Le parti di testo
            distinte (per esempio prima e dopo una chiamata) sono unite con una riga vuota: il testo
            controllato è esattamente quello che vedrà l'operatore."""
            parti: list[list[str]] = []
            async for e in self._corsa(msg, st, segna):
                if isinstance(e, _NuovaParte):
                    parti.append([])
                elif isinstance(e, Testo):
                    if not parti:
                        parti.append([])
                    parti[-1].append(e.delta)
                elif isinstance(e, (Fine, ErroreModello)):
                    esito["fine" if isinstance(e, Fine) else "errore"] = e
                else:
                    if isinstance(e, Chiamata):
                        chiamate.append(e.strumento)
                    elif isinstance(e, Risultato):
                        risultati.append(e.contenuto)
                    yield e
            testi = ("".join(p).strip() for p in parti)
            esito["testo"] = "\n\n".join(t for t in testi if t)

        def motivi(testo: str) -> list[str]:
            f = fatti(risultati, testi_operatore, extra=self._istruzioni_note, persona=self._persona_nota)
            return [_motivo(r) for r in controlla(testo, f, chiamate)]

        primo: dict = {}
        async for e in giro(messaggio, storia, primo):
            yield e
        if "errore" in primo:
            yield primo["errore"]
            return
        motivi_primo = motivi(primo["testo"])
        if not motivi_primo:
            if primo["testo"]:
                yield Testo(primo["testo"])
            yield fine(primo["fine"].storia)
            return

        yield Rifatto(motivi_primo, primo["testo"])
        secondo: dict = {}
        async for e in giro(_messaggio_rifacimento(motivi_primo), primo["fine"].storia, secondo):
            yield e
        if "errore" in secondo or not secondo["testo"]:
            # il rifacimento non è riuscito o non ha detto niente: resta la prima risposta, da verificare
            yield DaVerificare(motivi_primo)
            yield Testo(primo["testo"])
            yield fine(primo["fine"].storia)
            return
        motivi_secondo = motivi(secondo["testo"])
        if motivi_secondo:
            yield DaVerificare(motivi_secondo)
        yield Testo(secondo["testo"])
        yield fine(secondo["fine"].storia)
