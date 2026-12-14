"""Saluti: se il messaggio è solo un saluto risponde l'harness, con lo stesso saluto e il nome."""

import pytest
from pydantic_ai.messages import ModelRequest, ModelResponse
from pydantic_ai.models.function import FunctionModel

from lucy.agente import Apertura, Fine, Lucy, Testo
from lucy.saluti import risposta_al_saluto


@pytest.mark.parametrize("messaggio, atteso", [
    ("ciao", "Ciao Marco!"),
    ("Ciao!", "Ciao Marco!"),
    ("buongiorno", "Buongiorno Marco!"),
    ("Buon giorno", "Buongiorno Marco!"),
    ("buona notte!!", "Buonanotte Marco!"),
    ("Buonasera Lucy", "Buonasera Marco!"),
    ("buon pomeriggio", "Buon pomeriggio Marco!"),
    ("salve", "Salve Marco!"),
    ("ciao Lucy, buongiorno!", "Ciao Marco!"),  # più saluti: vale il primo
    ("ciao a tutti 👋", "Ciao Marco!"),
    ("  BUONGIORNO  ", "Buongiorno Marco!"),
])
def test_saluti_riconosciuti(messaggio, atteso):
    assert risposta_al_saluto(messaggio, "Marco") == atteso


@pytest.mark.parametrize("messaggio", [
    "ciao, controlla P07",
    "buongiorno, che file ci sono?",
    "ciao come stai?",
    "controlla il file",
    "",
    "...",
    "Lucy",
    "buono",
])
def test_non_sono_solo_saluti(messaggio):
    assert risposta_al_saluto(messaggio, "Marco") is None


def _modello_vietato():
    async def stream(messages, info):
        raise AssertionError("per un saluto il modello non va chiamato")
        yield ""  # pragma: no cover

    return FunctionModel(stream_function=stream)


@pytest.mark.anyio
async def test_rispondi_al_saluto_senza_modello_ne_apertura(strumenti):
    lucy = Lucy(strumenti, _modello_vietato(), operatore="Marco")
    ev = [e async for e in lucy.rispondi("Buon giorno!")]
    assert [type(e) for e in ev] == [Testo, Fine]
    assert not any(isinstance(e, Apertura) for e in ev)
    assert ev[0] == Testo("Buongiorno Marco!")
    fine: Fine = ev[1]
    assert fine.secondi_apertura is not None and fine.secondi_apertura < 0.5
    assert fine.secondi_prima_parola is not None
    domanda, risposta = fine.storia
    assert isinstance(domanda, ModelRequest) and domanda.parts[0].content == "Buon giorno!"
    assert isinstance(risposta, ModelResponse) and risposta.parts[0].content == "Buongiorno Marco!"
