import asyncio
import json
import time

import pytest
from pydantic_ai.messages import ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from lucy.agente import (PERSONA, PERSONA_VERSIONE, Apertura, Chiamata, ConfigModello, ErroreModello, Fine, Immagine,
                         Lucy, Risultato, Testo, modello_openai)
from lucy.strumenti import Strumenti

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _ultimo(messages):
    return messages[-1].parts[-1]


def modello_che_chiama(nome: str, argomenti: dict, risposta: str = "Fatto."):
    """Primo giro: chiama lo strumento; dopo il risultato: risponde con `risposta`."""
    visti = []

    async def stream(messages, info: AgentInfo):
        ultimo = _ultimo(messages)
        if isinstance(ultimo, ToolReturnPart):
            visti.append(ultimo.content)
            yield risposta
        else:
            yield {0: DeltaToolCall(name=nome, json_args=json.dumps(argomenti))}

    return FunctionModel(stream_function=stream), visti


async def _tutti(lucy, messaggio, storia=None):
    """Gli eventi dopo l'Apertura, che è sempre il primo (i suoi test sono in test_tempi)."""
    ev = [e async for e in lucy.rispondi(messaggio, storia)]
    assert isinstance(ev[0], Apertura)
    return ev[1:]


async def test_testo_in_flusso(strumenti):
    async def stream(messages, info):
        yield "Ciao "
        yield "Marco"

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), "Marco"), "dimmi")
    # il guardiano trattiene i pezzi e manda il testo approvato in un solo Testo (a pezzi: test_guardiano_spento)
    assert [e for e in ev if isinstance(e, Testo)] == [Testo("Ciao Marco")]
    assert isinstance(ev[-1], Fine) and ev[-1].storia
    assert ev[-1].secondi_prima_parola is not None and ev[-1].secondi_prima_parola >= 0


async def test_chiamata_e_risultato(strumenti):
    modello, _ = modello_che_chiama("elenca_file", {}, "Ci sono due file.")
    ev = await _tutti(Lucy(strumenti, modello), "che file ci sono?")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Testo, Fine]
    assert ev[0] == Chiamata("elenca_file", {})
    assert ev[1].ok and ev[1].strumento == "elenca_file" and ev[1].contenuto["file"]
    assert ev[2] == Testo("Ci sono due file.")


async def test_immagine_emessa(strumenti, fascicolo):
    modello, _ = modello_che_chiama("mostra_pagina", {"file": "buono.pdf", "pagina": 1})
    ev = await _tutti(Lucy(strumenti, modello), "fammi vedere la pagina 1 di buono.pdf")
    img = [e for e in ev if isinstance(e, Immagine)]
    assert len(img) == 1 and (fascicolo.cartella_immagini / img[0].file).is_file()
    assert "pagina 1" in img[0].didascalia


async def test_errore_strumento_non_rompe(strumenti):
    modello, visti = modello_che_chiama("analizza", {"file": "buono.pdf", "profilo": "grande_formato"},
                                        "Mi dici il formato finito?")
    ev = await _tutti(Lucy(strumenti, modello), "controlla buono.pdf")
    r = next(e for e in ev if isinstance(e, Risultato))
    assert not r.ok and "chiedilo all'operatore" in json.dumps(r.contenuto, ensure_ascii=False)
    assert "chiedilo all'operatore" in json.dumps(visti, ensure_ascii=False)
    assert isinstance(ev[-1], Fine) and Testo("Mi dici il formato finito?") in ev


async def test_storia_continua(strumenti):
    visti = []

    async def stream(messages, info):
        visti.append([p.content for m in messages for p in m.parts if isinstance(p, UserPromptPart)])
        yield "ok"

    lucy = Lucy(strumenti, FunctionModel(stream_function=stream))
    primo = await _tutti(lucy, "primo messaggio")
    await _tutti(lucy, "secondo messaggio", primo[-1].storia)
    assert visti[-1] == ["primo messaggio", "secondo messaggio"]


async def test_modello_non_raggiungibile(strumenti):
    url = "http://127.0.0.1:9/v1"
    ev = await _tutti(Lucy(strumenti, modello_openai(ConfigModello(url=url, nome="x"))), "dimmi")
    assert len(ev) == 1 and isinstance(ev[0], ErroreModello) and url in ev[0].messaggio


async def test_strumento_sincrono_in_thread(fascicolo, ricette):
    class Lenti(Strumenti):
        def elenca_file(self) -> dict:
            """Elenca i file (lento)."""
            time.sleep(0.5)
            return super().elenca_file()

    giri = 0

    async def contatore():
        nonlocal giri
        while True:
            await asyncio.sleep(0.02)
            giri += 1

    modello, _ = modello_che_chiama("elenca_file", {})
    task = asyncio.create_task(contatore())
    try:
        await _tutti(Lucy(Lenti(fascicolo, ricette), modello), "file?")
    finally:
        task.cancel()
    assert giri >= 10  # durante lo 0,5 s di sleep il loop ha continuato a girare


def test_persona_vincoli():
    assert PERSONA_VERSIONE == "6"
    testo = PERSONA.lower()
    for frase in ("le misure vengono solo dagli strumenti", "non lo so", "solo su richiesta",
                  "nessuna eccezione", "sì esplicito", "chiediglielo",
                  # v2: errori visti con qwen3.5-9b nel primo giro della batteria
                  "esistono solo le correzioni elencate", "non sceglierlo tu",
                  "il formato finito serve solo ad analizzare", "non ricavare niente dal nome",
                  "nemmeno quando descrivi", "non analizzare il file", "trimbox = box di",
                  # v3: secondo giro con qwen3.5-9b
                  "l'analisi non serve", "hai il mio via", "non analizzare finché non risponde",
                  # v4: qwen3.6-35b-a3b abliterated, 3 giri
                  "il profilo che nomini è sempre quello", "vale solo per la correzione che hai proposto",
                  "nessuno strumento fa", "non sono una richiesta di vedere",
                  # v5: esito di un file già controllato
                  "`esito`: il formato si chiede solo se serve", "letto con esito in questa",
                  # v6: batterie del 04/12 su vLLM (correzioni negate senza guardare, strumenti descritti)
                  "anche per dire che una correzione non c'è", "mai descrivendoli nel testo",
                  "solo dopo averli avuti da uno strumento",
                  # v6, revisione round 1
                  "(o dall'operatore)", "aumentare la risoluzione...): vanno fatte a mano, se elenca_correzioni"):
        assert frase in testo, frase
    assert len(PERSONA.splitlines()) <= 90


def test_config_da_ambiente(monkeypatch):
    monkeypatch.delenv("LUCY_MODELLO_URL", raising=False)
    monkeypatch.setenv("LUCY_MODELLO", "qwen")
    c = ConfigModello.da_ambiente()
    assert c.url == "http://127.0.0.1:1234/v1" and c.nome == "qwen" and c.chiave == "nessuna"


# --- ragionamento acceso/spento (Task 11) -------------------------------------------------

@pytest.mark.parametrize("valore,atteso", [("0", False), ("no", False), ("falso", False), ("false", False),
                                           ("NO", False), ("False", False), ("1", True), ("si", True),
                                           ("", True)])
def test_config_ragionamento_da_ambiente(monkeypatch, valore, atteso):
    monkeypatch.setenv("LUCY_RAGIONAMENTO", valore)
    assert ConfigModello.da_ambiente().ragionamento is atteso


def test_config_ragionamento_assente_acceso(monkeypatch):
    monkeypatch.delenv("LUCY_RAGIONAMENTO", raising=False)
    assert ConfigModello.da_ambiente().ragionamento is True


def test_modello_ragionamento_spento_manda_enable_thinking_false():
    m = modello_openai(ConfigModello("http://127.0.0.1:9/v1", "x", ragionamento=False))
    assert m.settings["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}


def test_modello_ragionamento_acceso_senza_impostazioni():
    m = modello_openai(ConfigModello("http://127.0.0.1:9/v1", "x"))
    assert not m.settings


async def test_fine_ha_secondi_totali(strumenti):
    async def stream(messages, info):
        yield "ciao"

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), "Marco"), "dimmi")
    fine = ev[-1]
    assert fine.secondi_totali is not None and fine.secondi_totali >= fine.secondi_prima_parola
