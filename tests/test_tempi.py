"""Tempi del turno in Lucy.rispondi: apertura immediata, passo bloccato e Ferma."""

import asyncio
import json
import time

import pytest
from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from lucy.agente import (Apertura, Bloccato, Chiamata, DaVerificare, Fermato, Fine, Lucy, Rifatto, Risultato, Testo)
from lucy.prova.pdf_sintetici import pagina
from lucy.stato import BLOCCATA
from lucy.strumenti import Strumenti
from conftest import H, W

pytestmark = pytest.mark.anyio

RIFACIMENTO = "[controllo automatico]"


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _domanda_e_risposta(storia) -> tuple[str, str]:
    """Le ultime due voci della storia: la domanda dell'operatore e il testo dell'harness, senza strumenti."""
    domanda, risposta = storia[-2:]
    assert isinstance(domanda, ModelRequest) and [type(p) for p in domanda.parts] == [UserPromptPart]
    assert isinstance(risposta, ModelResponse) and [type(p) for p in risposta.parts] == [TextPart]
    return domanda.parts[0].content, risposta.parts[0].content


def _ultimo(messages):
    return messages[-1].parts[-1]


def _rifacimento(messages) -> bool:
    ultimo = _ultimo(messages)
    return isinstance(ultimo, UserPromptPart) and str(ultimo.content).startswith(RIFACIMENTO)


def modello_che_chiama(nome: str, argomenti: dict, dopo):
    """Primo passo: chiama lo strumento; dopo il risultato: `dopo()` produce il flusso."""

    async def stream(messages, info: AgentInfo):
        if isinstance(_ultimo(messages), ToolReturnPart):
            async for pezzo in dopo():
                yield pezzo
        else:
            yield {0: DeltaToolCall(name=nome, json_args=json.dumps(argomenti))}

    return FunctionModel(stream_function=stream)


async def _risponde(testo="Fatto."):
    yield testo


async def _resta_fermo():
    await asyncio.sleep(3600)
    yield "mai"


async def test_apertura_prima_di_tutto(strumenti):
    async def stream(messages, info):
        yield "Ciao."

    lucy = Lucy(strumenti, FunctionModel(stream_function=stream))
    primo = [e async for e in lucy.rispondi("dimmi")]
    assert primo[0] == Apertura("Ok, controllo.")
    assert primo[-1].secondi_apertura is not None and primo[-1].secondi_apertura <= primo[-1].secondi_totali
    secondo = [e async for e in lucy.rispondi("ancora", primo[-1].storia)]
    assert secondo[0] == Apertura("Lasciami verificare.")


async def test_apertura_prima_del_modello(strumenti):
    """L'apertura esce prima che il modello sia chiamato."""
    chiamato = []

    async def stream(messages, info):
        chiamato.append(True)
        yield "Ciao."

    gen = Lucy(strumenti, FunctionModel(stream_function=stream)).rispondi("dimmi")
    assert isinstance(await gen.__anext__(), Apertura) and not chiamato
    await gen.aclose()


async def test_passo_bloccato(strumenti):
    lucy = Lucy(strumenti, modello_che_chiama("elenca_file", {}, _resta_fermo), passo_massimo_s=0.2)
    t0 = time.monotonic()
    ev = [e async for e in lucy.rispondi("che file ci sono?")]
    assert time.monotonic() - t0 < 5
    assert [type(e) for e in ev] == [Apertura, Chiamata, Risultato, Bloccato, Testo, Fine]
    assert ev[3].secondi == 0.2
    assert ev[4] == Testo(BLOCCATA)
    assert _domanda_e_risposta(ev[-1].storia) == ("che file ci sono?", BLOCCATA)


async def test_passo_bloccato_senza_guardiano(strumenti):
    lucy = Lucy(strumenti, modello_che_chiama("elenca_file", {}, _resta_fermo), guardiano=False,
                passo_massimo_s=0.2)
    ev = [e async for e in lucy.rispondi("che file ci sono?")]
    assert [type(e) for e in ev] == [Apertura, Chiamata, Risultato, Bloccato, Testo, Fine]


def _lenti(secondi: float):
    class Lenti(Strumenti):
        def elenca_file(self) -> dict:
            """Elenca i file (lento)."""
            time.sleep(secondi)
            return super().elenca_file()

    return Lenti


async def test_strumento_lento_non_e_bloccato(fascicolo, ricette):
    modello = modello_che_chiama("elenca_file", {}, lambda: _risponde("Ecco i file."))
    lucy = Lucy(_lenti(2.0)(fascicolo, ricette), modello, passo_massimo_s=1.0)
    ev = [e async for e in lucy.rispondi("file?")]
    assert [type(e) for e in ev] == [Apertura, Chiamata, Risultato, Testo, Fine]
    assert ev[3] == Testo("Ecco i file.")


async def test_ferma(strumenti):
    ferma = asyncio.Event()
    storia_ingresso = [e async for e in Lucy(strumenti, FunctionModel(
        stream_function=lambda m, i: _risponde("Ciao."))).rispondi("dimmi")][-1].storia
    lucy = Lucy(strumenti, modello_che_chiama("elenca_file", {}, _risponde))
    ev = []
    async for e in lucy.rispondi("che file ci sono?", storia_ingresso, ferma=ferma):
        ev.append(e)
        if isinstance(e, Chiamata):
            ferma.set()
    assert [type(e) for e in ev] == [Apertura, Chiamata, Fermato, Testo, Fine]
    assert ev[2] == Fermato([])
    assert ev[3].delta.startswith("Mi sono fermata.")
    assert ev[-1].storia[:len(storia_ingresso)] == storia_ingresso
    assert _domanda_e_risposta(ev[-1].storia) == ("che file ci sono?", ev[3].delta)


async def test_ferma_con_file_controllati(strumenti, fascicolo):
    pagina(fascicolo.radice / "originali" / "P04.pdf", (W, H))
    ferma = asyncio.Event()
    argomenti = {"file": "P04.pdf", "profilo": "grande_formato", "larghezza_mm": W, "altezza_mm": H}
    lucy = Lucy(strumenti, modello_che_chiama("analizza", argomenti, _resta_fermo))
    ev = []
    async for e in lucy.rispondi("controlla P04.pdf", ferma=ferma):
        ev.append(e)
        if isinstance(e, Risultato):
            assert e.ok
            ferma.set()
    assert ev[-3] == Fermato(["P04.pdf"])
    assert ev[-2] == Testo("Mi sono fermata. Ho già controllato: P04.pdf.")
    assert isinstance(ev[-1], Fine)


def modello_rifacimento_che_si_ferma(seconda):
    """Primo giro: elenca_file e una risposta con un numero inventato; nel rifacimento `seconda()`."""

    async def stream(messages, info):
        if _rifacimento(messages):
            async for pezzo in seconda():
                yield pezzo
        elif isinstance(_ultimo(messages), ToolReturnPart):
            yield "Ci sono 4 file."
        else:
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    return FunctionModel(stream_function=stream)


async def test_bloccato_nel_rifacimento(fascicolo_nero_ricco, ricette):
    # strumento lento nel primo giro (2 s) e soglia di 1 s: il primo giro non è bloccato, il secondo sì
    lucy = Lucy(_lenti(2.0)(fascicolo_nero_ricco, ricette), modello_rifacimento_che_si_ferma(_resta_fermo),
                passo_massimo_s=1.0)
    ev = [e async for e in lucy.rispondi("quanti file ci sono?")]
    assert [type(e) for e in ev] == [Apertura, Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    assert ev[4].motivi == ev[3].motivi and ev[4].interrotto == "bloccato"
    assert ev[5] == Testo("Ci sono 4 file.")
    assert not any(isinstance(e, Bloccato) or e == Testo(BLOCCATA) for e in ev)


async def test_fermato_nel_rifacimento(strumenti, fascicolo_nero_ricco):
    ferma = asyncio.Event()
    lucy = Lucy(strumenti, modello_rifacimento_che_si_ferma(_resta_fermo))
    ev = []
    async for e in lucy.rispondi("quanti file ci sono?", ferma=ferma):
        ev.append(e)
        if isinstance(e, Rifatto):
            ferma.set()
    assert [type(e) for e in ev] == [Apertura, Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    assert ev[4].motivi == ev[3].motivi and ev[4].interrotto == "fermato"
    assert ev[5] == Testo("Ci sono 4 file.")
    assert not any(isinstance(e, Fermato) for e in ev)


async def test_ferma_durante_uno_strumento_lento(fascicolo, ricette):
    """Ferma arriva da fuori mentre uno strumento lavora in un thread: il turno si chiude subito."""
    ferma = asyncio.Event()
    lucy = Lucy(_lenti(3.0)(fascicolo, ricette), modello_che_chiama("elenca_file", {}, _risponde))
    asyncio.get_running_loop().call_later(0.3, ferma.set)
    t0 = time.monotonic()
    ev = [e async for e in lucy.rispondi("che file ci sono?", ferma=ferma)]
    assert time.monotonic() - t0 < 2
    assert [type(e) for e in ev] == [Apertura, Chiamata, Fermato, Testo, Fine]
    assert ev[3] == Testo("Mi sono fermata.")


@pytest.mark.parametrize("guardiano", [True, False])
async def test_ferma_dopo_fine_non_cambia_niente(strumenti, guardiano):
    """Ferma premuto quando la risposta è già completa: un solo Fine, nessun Fermato."""
    ferma = asyncio.Event()
    lucy = Lucy(strumenti, FunctionModel(stream_function=lambda m, i: _risponde("Ciao.")), guardiano=guardiano)
    ev = []
    async for e in lucy.rispondi("dimmi", ferma=ferma):
        ev.append(e)
        if isinstance(e, Fine):
            ferma.set()
    assert [type(e) for e in ev] == [Apertura, Testo, Fine]
    assert ev[1] == Testo("Ciao.") and ev[-1].storia


# --- passo bloccato: il testo in streaming non azzera il conto (I1) ---------------------------

async def _scrive_per_sempre(messages, info):
    while True:
        await asyncio.sleep(0.05)
        yield "bla "


@pytest.mark.parametrize("guardiano", [True, False])
async def test_generazione_infinita_e_bloccata(strumenti, guardiano):
    """Un modello che scrive per sempre senza chiamare strumenti va fermato come passo bloccato."""
    lucy = Lucy(strumenti, FunctionModel(stream_function=_scrive_per_sempre), guardiano=guardiano,
                passo_massimo_s=0.3)
    t0 = time.monotonic()
    ev = [e async for e in lucy.rispondi("scrivi")]
    assert time.monotonic() - t0 < 1.0
    assert [type(e) for e in ev][-3:] == [Bloccato, Testo, Fine]
    assert ev[-3] == Bloccato(0.3)
    if guardiano:  # l'operatore non ha visto niente: il testo dell'harness è da solo
        assert ev[-2] == Testo(BLOCCATA)
    else:
        # Senza guardiano il testo parziale è già arrivato: quello dell'harness va a capo, e la storia
        # registra ciò che l'operatore ha visto davvero.
        visto = "".join(e.delta for e in ev[:-3] if isinstance(e, Testo))
        assert visto.startswith("bla ")
        assert ev[-2] == Testo("\n\n" + BLOCCATA)
        ultima = ev[-1].storia[-1]
        assert isinstance(ultima, ModelResponse) and ultima.parts[0].content == visto + "\n\n" + BLOCCATA


async def test_strumenti_frequenti_non_bloccano(strumenti):
    """Uno strumento ogni 0,2 s con passo di 0,3 s, per più di 1 s: ogni strumento fa ripartire il conto."""
    chiamate = 7

    async def stream(messages, info):
        fatti = sum(isinstance(p, ToolReturnPart) for m in messages for p in m.parts)
        await asyncio.sleep(0.2)
        if fatti < chiamate:
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}
        else:
            yield "Fatto."

    lucy = Lucy(strumenti, FunctionModel(stream_function=stream), passo_massimo_s=0.3)
    t0 = time.monotonic()
    ev = [e async for e in lucy.rispondi("file?")]
    assert time.monotonic() - t0 > 1.0
    assert not any(isinstance(e, Bloccato) for e in ev)
    assert sum(isinstance(e, Chiamata) for e in ev) == chiamate
    assert ev[-2] == Testo("Fatto.") and isinstance(ev[-1], Fine)


# --- dopo Fermato/Bloccato la storia contiene la domanda (I2) ---------------------------------

def _testi_visti(visti: list):
    """Modello che risponde «Ok.» e si annota i testi (domande e risposte) della storia che riceve."""

    async def stream(messages, info):
        visti.append([p.content for m in messages for p in m.parts if isinstance(p, (UserPromptPart, TextPart))])
        yield "Ok."

    return FunctionModel(stream_function=stream)


@pytest.mark.parametrize("guardiano", [True, False])
async def test_dopo_bloccato_il_turno_dopo_ha_la_domanda(strumenti, guardiano):
    lucy = Lucy(strumenti, modello_che_chiama("elenca_file", {}, _resta_fermo), guardiano=guardiano,
                passo_massimo_s=0.2)
    storia = [e async for e in lucy.rispondi("che file ci sono?")][-1].storia
    visti: list = []
    dopo = [e async for e in Lucy(strumenti, _testi_visti(visti), guardiano=guardiano).rispondi("riprova", storia)]
    assert [type(e) for e in dopo] == [Apertura, Testo, Fine] and dopo[1] == Testo("Ok.")
    assert visti[0] == ["che file ci sono?", BLOCCATA, "riprova"]


@pytest.mark.parametrize("guardiano", [True, False])
async def test_dopo_fermato_il_turno_dopo_ha_la_domanda(strumenti, guardiano):
    ferma = asyncio.Event()
    lucy = Lucy(strumenti, modello_che_chiama("elenca_file", {}, _resta_fermo), guardiano=guardiano)
    ev = []
    async for e in lucy.rispondi("che file ci sono?", ferma=ferma):
        ev.append(e)
        if isinstance(e, Risultato):
            ferma.set()
    assert isinstance(ev[-3], Fermato)
    visti: list = []
    dopo = [e async for e in Lucy(strumenti, _testi_visti(visti), guardiano=guardiano)
            .rispondi("riprova", ev[-1].storia)]
    assert [type(e) for e in dopo] == [Apertura, Testo, Fine] and dopo[1] == Testo("Ok.")
    assert visti[0] == ["che file ci sono?", ev[-2].delta, "riprova"]


async def test_il_testo_dell_harness_non_diventa_un_fatto(strumenti, fascicolo):
    """Dopo «Mi sono fermata. Ho già controllato: P04.pdf.» il guardiano del turno dopo non accetta il numero
    del file come fatto: i testi dell'harness stanno in una ModelResponse, non tra le parole dell'operatore."""
    pagina(fascicolo.radice / "originali" / "P04.pdf", (W, H))
    ferma = asyncio.Event()
    argomenti = {"file": "P04.pdf", "profilo": "grande_formato", "larghezza_mm": W, "altezza_mm": H}
    ev = []
    async for e in Lucy(strumenti, modello_che_chiama("analizza", argomenti, _resta_fermo)) \
            .rispondi("controlla il file", ferma=ferma):
        ev.append(e)
        if isinstance(e, Risultato):
            ferma.set()
    storia = ev[-1].storia
    assert ev[-2] == Testo("Mi sono fermata. Ho già controllato: P04.pdf.")
    dopo = [e async for e in Lucy(strumenti, FunctionModel(stream_function=lambda m, i: _risponde("Sono 4 file.")))
            .rispondi("e allora?", storia)]
    assert any(isinstance(e, Rifatto) and any("4" in m for m in e.motivi) for e in dopo)
