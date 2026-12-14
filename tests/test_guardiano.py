"""Guardiano in Lucy.rispondi: il testo è trattenuto, controllato e rifatto una volta sola."""

import json

import pytest
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from lucy.agente import (Apertura, Chiamata, DaVerificare, ErroreModello, Fine, Immagine, Lucy, Rifatto, Risultato,
                         Testo)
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
    """Gli eventi dopo l'Apertura, che è sempre il primo (i suoi test sono in test_tempi)."""
    ev = [e async for e in lucy.rispondi(messaggio, storia)]
    assert isinstance(ev[0], Apertura)
    return ev[1:]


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

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), "Marco"), "dimmi")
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
    assert prompt == [f"{RIFACIMENTO} L'operatore non ha visto la tua risposta precedente, che conteneva cose non "
                      f"verificate: {'; '.join(ev[2].motivi)}. Verifica con gli strumenti o togli quelle "
                      "affermazioni, poi scrivi la risposta per l'operatore da capo, come se fosse la prima: "
                      "niente scuse e nessun accenno a questo controllo."]
    # la storia contiene entrambi i giri: il rifacimento e le due risposte
    testi_storia = json.dumps([p.content for m in ev[-1].storia for p in m.parts if hasattr(p, "content")],
                              ensure_ascii=False, default=str)
    assert "Ci sono 4 file." in testi_storia and "Ci sono 3 file." in testi_storia and RIFACIMENTO in testi_storia


async def test_rifacimento_fallito_da_verificare(strumenti, fascicolo_nero_ricco):
    modello = modello_due_giri("Ci sono 4 file.", risposta("Ci sono 4 o 5 file."))
    ev = await _tutti(Lucy(strumenti, modello), "quanti file ci sono?")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    # anche nel secondo giro il 4 resta non verificato: i motivi del primo giro non sono fatti
    # (per il turno successivo vedi test_messaggio_del_guardiano_non_e_un_fatto_nel_turno_dopo)
    assert len(ev[3].motivi) == 2 and "4" in ev[3].motivi[0] and "5" in ev[3].motivi[1]
    assert ev[3].interrotto is None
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
    assert ev[3].motivi == ev[2].motivi and ev[3].interrotto is None
    assert ev[4] == Testo("Ci sono 4 file.")


async def test_guardiano_spento(strumenti):
    async def stream(messages, info):
        yield "Ci sono "
        yield "4 file."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream), guardiano=False), "dimmi")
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


async def test_testi_separati_da_una_chiamata_uniti_con_riga_vuota(strumenti):
    async def stream(messages, info):
        if isinstance(_ultimo(messages), ToolReturnPart):
            yield "Il fascicolo ha "
            yield "2 file."
        else:
            yield "Controllo subito."
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "quanti file?")
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
    assert _testi(ev) == [Testo("Controllo subito.\n\nIl fascicolo ha 2 file.")]


async def test_testo_mostrato_e_testo_controllato_coincidono(strumenti):
    # il guardiano controlla (e il Rifatto riporta) lo stesso testo unito che vedrebbe l'operatore
    async def stream(messages, info):
        if isinstance(_ultimo(messages), ToolReturnPart):
            yield "Ci sono 5 file."
        else:
            yield "Controllo subito."
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "quanti file?")
    rifatto = next(e for e in ev if isinstance(e, Rifatto))
    assert rifatto.testo == "Controllo subito.\n\nCi sono 5 file."


async def test_immagine_in_entrambi_i_giri(strumenti, fascicolo):
    strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    dettaglio = json.dumps({"file": "senza_abbondanza.pdf", "problema": 1})

    async def stream(messages, info):
        ultimo = _ultimo(messages)
        if isinstance(ultimo, ToolReturnPart):
            rifacendo = any(isinstance(p, UserPromptPart) and str(p.content).startswith(RIFACIMENTO)
                            for m in messages for p in m.parts)
            yield "Ecco il dettaglio del problema 1." if rifacendo else "Ecco il dettaglio: ci sono 47 problemi."
        else:
            yield {0: DeltaToolCall(name="mostra_dettaglio", json_args=dettaglio)}

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "fammi vedere il problema 1")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Immagine, Rifatto, Chiamata, Risultato, Immagine, Testo, Fine]
    immagini = [e for e in ev if isinstance(e, Immagine)]
    assert immagini[0].file != immagini[1].file  # una per giro, nessuna ripetuta
    assert all((fascicolo.cartella_immagini / i.file).is_file() for i in immagini)
    assert _testi(ev) == [Testo("Ecco il dettaglio del problema 1.")]


async def test_seconda_risposta_vuota_resta_la_prima_da_verificare(strumenti, fascicolo_nero_ricco):
    async def stream(messages, info):
        if any(isinstance(p, UserPromptPart) and str(p.content).startswith(RIFACIMENTO)
               for m in messages for p in m.parts):
            yield " \n "  # il rifacimento non dice niente
        elif isinstance(_ultimo(messages), ToolReturnPart):
            yield "Ci sono 4 file."
        else:
            yield {0: DeltaToolCall(name="elenca_file", json_args="{}")}

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "quanti file ci sono?")
    tipi = [type(e) for e in ev]
    assert tipi == [Chiamata, Risultato, Rifatto, DaVerificare, Testo, Fine]
    assert ev[3].motivi == ev[2].motivi and ev[3].interrotto is None
    assert ev[4] == Testo("Ci sono 4 file.")


async def test_rifatto_porta_il_testo_respinto(strumenti, fascicolo_nero_ricco):
    modello = modello_due_giri("Ci sono 4 file.", risposta("Ci sono 3 file."))
    ev = await _tutti(Lucy(strumenti, modello), "quanti file ci sono?")
    assert next(e for e in ev if isinstance(e, Rifatto)).testo == "Ci sono 4 file."


async def test_messaggio_del_guardiano_non_e_un_fatto_nel_turno_dopo(strumenti, fascicolo_nero_ricco):
    modello = modello_due_giri("Ci sono 4 file.", risposta("Ci sono 3 file."))
    lucy = Lucy(strumenti, modello)
    primo = await _tutti(lucy, "quanti file ci sono?")
    assert any(isinstance(e, Rifatto) and "4" in e.motivi[0] for e in primo)
    assert RIFACIMENTO in json.dumps([str(p) for m in primo[-1].storia for p in m.parts])

    async def stream(messages, info):
        yield "Te l'ho detto: sono 4."

    lucy2 = Lucy(strumenti, FunctionModel(stream_function=stream))
    ev = await _tutti(lucy2, "e quindi?", primo[-1].storia)
    rifatti = [e for e in ev if isinstance(e, Rifatto)]
    assert rifatti and "4" in rifatti[0].motivi[0]


async def test_numero_della_persona_con_unita_sbagliata_e_inventato(strumenti):
    async def stream(messages, info):
        yield "Ci sono 3 file."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "quanti file ci sono?")
    assert any(isinstance(e, Rifatto) for e in ev)


async def test_numero_della_persona_con_la_sua_unita_non_e_rifatto(strumenti):
    async def stream(messages, info):
        yield "L'abbondanza di solito è di 3 mm per lato."

    ev = await _tutti(Lucy(strumenti, FunctionModel(stream_function=stream)), "e l'abbondanza?")
    assert not any(isinstance(e, (Rifatto, DaVerificare)) for e in ev)
