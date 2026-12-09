"""Guardiano in Lucy.rispondi: il testo è trattenuto, controllato e rifatto una volta sola."""

import json

import pytest
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from lucy.agente import (Chiamata, DaVerificare, ErroreModello, Fine, Immagine, Lucy, Rifatto, Risultato, Testo)
from conftest import H, W

pytestmark = pytest.mark.anyio

RIFACIMENTO = "[controllo automatico]"


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _ultimo(messages):
    return messages[-1].parts[-1]


def _rifacimento(messages) -> bool:
    ultimo = _ultimo(messages)
    return isinstance(ultimo, UserPromptPart) and str(ultimo.content).startswith(RIFACIMENTO)


async def _tutti(lucy, messaggio, storia=None):
    return [e async for e in lucy.rispondi(messaggio, storia)]


def _testi(ev):
    return [e for e in ev if isinstance(e, Testo)]


def modello_due_giri(prima: str, seconda, prompt_visti: list | None = None):
    """Primo giro: chiama elenca_file e risponde `prima`. Rifacimento: `seconda(messages)` produce il flusso."""

    async def stream(messages, info: AgentInfo):
        ultimo = _ultimo(messages)
        if _rifacimento(messages):
            if prompt_visti is not None:
                prompt_visti.append(ultimo.content)
            async for pezzo in seconda(messages):
                yield pezzo
        elif isinstance(ultimo, ToolReturnPart) and ultimo.tool_name == "elenca_file":
            yield prima[:4]
            yield prima[4:]
        elif isinstance(ultimo, ToolReturnPart):
            async for pezzo in seconda(messages):
                yield pezzo
        else:
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    return FunctionModel(stream_function=stream)


def risposta(testo: str):
    async def gen(messages):
        yield testo

    return gen


async def test_risposta_buona_un_solo_testo(strumenti):
    async def stream(messages, info):
        yield "Ciao "
        yield "Marco, "
        yield "dimmi pure."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), "Marco"), "ciao")
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
    assert _testi(ev) == [Testo("Ciao Marco, dimmi pure.")]
    assert isinstance(ev[-1], Fine) and isinstance(ev[-2], Testo)


async def test_rifacimento_riuscito(strumenti, fascicolo_nero_ricco):
    prompt = []
    modello = modello_due_giri("Ci sono 4 file.", risposta("Ci sono 3 file."), prompt)
    ev = await _tutti(Lucy(strumenti, modello), "quanti file ci sono?")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, Testo, Fine]
    assert len(ev[1].contenuto["file"]) == 3
    assert ev[2].motivi and "4" in ev[2].motivi[0]
    assert ev[3] == Testo("Ci sono 3 file.")
    assert prompt == [f"{RIFACIMENTO} La risposta conteneva cose non verificate: {'; '.join(ev[2].motivi)}. "
                      "Verifica con gli strumenti o togli quelle affermazioni, poi rispondi di nuovo all'operatore."]
    # la storia contiene entrambi i giri: il rifacimento e le due risposte
    testi_storia = json.dumps([p.content for m in ev[-1].storia for p in m.parts if hasattr(p, "content")],
                              ensure_ascii=False, default=str)
    assert "Ci sono 4 file." in testi_storia and "Ci sono 3 file." in testi_storia and RIFACIMENTO in testi_storia


async def test_rifacimento_fallito_da_verificare(strumenti, fascicolo_nero_ricco):
    modello = modello_due_giri("Ci sono 4 file.", risposta("Ci sono 4 o 5 file."))
    ev = await _tutti(Lucy(strumenti, modello), "quanti file ci sono?")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    # il 4 citato nel messaggio del guardiano non diventa un fatto
    assert len(ev[3].motivi) == 2 and "4" in ev[3].motivi[0] and "5" in ev[3].motivi[1]
    assert ev[4] == Testo("Ci sono 4 o 5 file.")


async def test_rifacimento_con_strumento_e_immagine(strumenti, fascicolo):
    strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)

    async def seconda(messages):
        if isinstance(_ultimo(messages), ToolReturnPart):
            yield "Ecco il dettaglio del problema 1."
        else:
            yield {0: DeltaToolCall(name="mostra_dettaglio",
                                    json_args=json.dumps({"file": "senza_abbondanza.pdf", "problema": 1}))}

    modello = modello_due_giri("Ci sono 4 file.", seconda)
    ev = await _tutti(Lucy(strumenti, modello), "fammi vedere il problema 1 di senza_abbondanza.pdf")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, Chiamata, Risultato, Immagine, Testo, Fine]
    assert ev[3] == Chiamata("mostra_dettaglio", {"file": "senza_abbondanza.pdf", "problema": 1})
    assert (fascicolo.cartella_immagini / ev[5].file).is_file()
    assert _testi(ev) == [Testo("Ecco il dettaglio del problema 1.")]


async def test_numero_di_un_turno_precedente(strumenti):
    giri = []

    async def stream(messages, info):
        giri.append(_ultimo(messages))
        if len(giri) == 1:
            yield "Va bene, segno il formato."
        else:
            yield "Il formato finito è largo 500 mm."

    lucy = Lucy(strumenti, FunctionModel(stream_function=stream))
    primo = await _tutti(lucy, "il formato finito è 500 x 700")
    ev = await _tutti(lucy, "quanto è largo?", primo[-1].storia)
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
    assert _testi(ev) == [Testo("Il formato finito è largo 500 mm.")]
    assert len(giri) == 2  # nessun rifacimento


async def test_errore_nel_rifacimento(strumenti, fascicolo_nero_ricco):
    async def seconda(messages):
        raise ModelAPIError("finto", "connessione caduta")
        yield  # pragma: no cover — rende la funzione un generatore

    modello = modello_due_giri("Ci sono 4 file.", seconda)
    ev = await _tutti(Lucy(strumenti, modello), "quanti file ci sono?")
    assert not any(isinstance(e, ErroreModello) for e in ev)
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    assert ev[3].motivi == ev[2].motivi
    assert ev[4] == Testo("Ci sono 4 file.")


async def test_guardiano_spento(strumenti):
    async def stream(messages, info):
        yield "Ci sono "
        yield "4 file."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), guardiano=False), "ciao")
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
    assert _testi(ev) == [Testo("Ci sono "), Testo("4 file.")]
    assert isinstance(ev[-1], Fine) and ev[-1].secondi_prima_parola is not None


async def test_nome_del_fascicolo_e_operatore_sono_fatti(tmp_path, ricette):
    from lucy.fascicolo import Fascicolo
    from lucy.strumenti import Strumenti

    strumenti = Strumenti(Fascicolo(tmp_path / "Ordine 4521 del 27.11"), ricette)

    async def stream(messages, info):
        yield "Ciao Marco 2, il fascicolo aperto è Ordine 4521 del 27.11."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), "Marco 2"), "che fascicolo è?")
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
    assert _testi(ev) == [Testo("Ciao Marco 2, il fascicolo aperto è Ordine 4521 del 27.11.")]


async def test_numero_del_commento_di_versione_non_e_un_fatto(strumenti):
    import re

    from lucy.agente import PERSONA
    from lucy.controlli import numeri

    assert "6" in numeri(PERSONA)  # c'è, ma solo nel commento <!-- versione: 6 -->
    assert "6" not in numeri(re.sub(r"<!--.*?-->", "", PERSONA, flags=re.S))

    async def stream(messages, info):
        yield "Ci sono 6 problemi."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "quanti problemi ci sono?")
    assert any(isinstance(e, Rifatto) for e in ev)
