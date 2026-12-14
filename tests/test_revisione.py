"""Test dei problemi trovati dalla revisione finale (ognuno fallisce prima della correzione)."""

import asyncio
import json
import threading
import time
import unicodedata

import pytest
from conftest import H, W
from mcp import Client
from pydantic_ai.messages import ToolReturnPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel

from lucy.agente import Fine, Lucy, Risultato, Testo
from lucy.mcp_server import crea_server
from lucy.prova.controlli import valuta
from lucy.prova.formato import normalizza_attesi
from lucy.strumenti import Strumenti, StrumentoError

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Contati(Strumenti):
    """Misura quante chiamate al motore sono in corso contemporaneamente."""

    def __init__(self, *a):
        super().__init__(*a)
        self.in_corso = 0
        self.massimo = 0
        self._m = threading.Lock()

    def _entra(self):
        with self._m:
            self.in_corso += 1
            self.massimo = max(self.massimo, self.in_corso)

    def _esce(self):
        with self._m:
            self.in_corso -= 1


def _spia(monkeypatch, strumenti):
    """Avvolge immagini.pagina (il rendering del motore) per contare le esecuzioni sovrapposte."""
    import lucy.immagini as imm

    originale = imm.pagina

    def pagina(*a, **k):
        strumenti._entra()
        try:
            time.sleep(0.1)
            return originale(*a, **k)
        finally:
            strumenti._esce()

    monkeypatch.setattr(imm, "pagina", pagina)


# 1 — chiamate parallele: il motore (pypdfium2) non è thread-safe ------------------------

async def test_chiamate_parallele_agente_in_serie(fascicolo, ricette, monkeypatch):
    s = Contati(fascicolo, ricette)
    _spia(monkeypatch, s)

    async def stream(messages, info: AgentInfo):
        if isinstance(messages[-1].parts[-1], ToolReturnPart):
            yield "Ecco le due pagine."
        else:
            yield {0: DeltaToolCall(name="mostra_pagina", json_args=json.dumps({"file": "buono.pdf", "pagina": 1})),
                   1: DeltaToolCall(name="mostra_pagina",
                                    json_args=json.dumps({"file": "senza_abbondanza.pdf", "pagina": 1}))}

    ev = [e async for e in Lucy(s, FunctionModel(stream_function=stream)).rispondi("mostrami le due pagine")]
    assert sum(isinstance(e, Risultato) and e.ok for e in ev) == 2
    assert s.massimo == 1


async def test_chiamate_parallele_mcp_in_serie(fascicolo, ricette, monkeypatch):
    s = Contati(fascicolo, ricette)
    _spia(monkeypatch, s)
    async with Client(crea_server(s)) as c:
        rr = await asyncio.gather(*[c.call_tool("mostra_pagina", {"file": "buono.pdf", "pagina": 1})
                                    for _ in range(4)])
    assert not any(r.is_error for r in rr)
    assert s.massimo == 1


# 2 — eccezioni diverse da StrumentoError -------------------------------------------------

def test_applica_correzione_pdf_illeggibile(strumenti, fascicolo):
    (fascicolo.radice / "originali" / "rotto.pdf").write_bytes(b"%PDF-1.7\nquesto non e' un pdf")
    with pytest.raises(StrumentoError, match="leggibile"):
        strumenti.applica_correzione("rotto.pdf", "testo_nero_k100")


def test_errore_inatteso_diventa_strumento_error(strumenti, monkeypatch):
    import lucy.strumenti as mod

    def esplode(*a, **k):
        raise RuntimeError("guasto del motore")

    monkeypatch.setattr(mod, "run_job", esplode)
    with pytest.raises(StrumentoError, match="guasto del motore"):
        strumenti.analizza("buono.pdf", "grande_formato", W, H)


async def test_errore_inatteso_non_chiude_la_chat(strumenti, fascicolo):
    (fascicolo.radice / "originali" / "rotto.pdf").write_bytes(b"%PDF-1.7\nrotto")

    async def stream(messages, info):
        if isinstance(messages[-1].parts[-1], ToolReturnPart):
            yield "Il file non si legge."
        else:
            yield {0: DeltaToolCall(name="applica_correzione",
                                    json_args=json.dumps({"file": "rotto.pdf", "correzione": "testo_nero_k100"}))}

    ev = [e async for e in Lucy(strumenti, FunctionModel(stream_function=stream)).rispondi("correggi rotto.pdf")]
    r = next(e for e in ev if isinstance(e, Risultato))
    assert not r.ok and isinstance(ev[-1], Fine) and Testo("Il file non si legge.") in ev


async def test_errore_inatteso_mcp_con_motivo(strumenti, fascicolo):
    (fascicolo.radice / "originali" / "rotto.pdf").write_bytes(b"%PDF-1.7\nrotto")
    async with Client(crea_server(strumenti)) as c:
        r = await c.call_tool("applica_correzione", {"file": "rotto.pdf", "correzione": "testo_nero_k100"})
    assert r.is_error and "leggibile" in "".join(x.text for x in r.content if x.type == "text")


# 3 — salvataggio del caso in parallelo ---------------------------------------------------

def test_salva_caso_in_parallelo(fascicolo):
    errori = []

    def salva(i):
        try:
            for _ in range(20):
                fascicolo.salva_caso("buono.pdf", {"i": i})
        except Exception as e:  # noqa: BLE001
            errori.append(e)

    tt = [threading.Thread(target=salva, args=(i,)) for i in range(4)]
    for t in tt:
        t.start()
    for t in tt:
        t.join()
    assert errori == [] and fascicolo.caso("buono.pdf")["i"] in range(4)
    assert not list((fascicolo.radice / "casi").glob("*.tmp"))


# 4 — nomi con accenti in forme Unicode diverse ---------------------------------------------

def test_nome_nfd_trovato_con_nfc(fascicolo):
    nfd = unicodedata.normalize("NFD", "Città.pdf")
    (fascicolo.radice / "originali" / nfd).write_bytes(b"%PDF")
    p = fascicolo.percorso(unicodedata.normalize("NFC", "Città.pdf"))
    assert p.is_file()


def test_nome_nfd_quasi_giusto(fascicolo):
    (fascicolo.radice / "originali" / unicodedata.normalize("NFD", "Città.pdf")).write_bytes(b"%PDF")
    from lucy.fascicolo import NomeNonValido
    with pytest.raises(NomeNonValido, match="forse intendevi"):
        fascicolo.percorso("CITTÀ")


# 5 — numeri: migliaia all'italiana e nomi delle immagini -----------------------------------

def _turno():
    return {"operatore": "x", "attesi": normalizza_attesi({})}


def test_migliaia_all_italiana():
    ev = [Risultato("analizza", True, {"formato": "3000 x 1500 mm"}), Testo("il formato è 3.000 x 1.500 mm"),
          Fine([], 1.0)]
    assert valuta(_turno(), ev, []).numeri_inventati == []


def test_nome_immagine_non_e_una_fonte():
    img = {"immagine": {"file": "pagina-1-3fa92b71.png", "didascalia": "pagina 1", "larghezza_px": 10,
                        "altezza_px": 10}}
    ev = [Risultato("mostra_pagina", True, img), Testo("ecco, il testo è al 71%"), Fine([], 1.0)]
    assert valuta(_turno(), ev, []).numeri_inventati == ["71"]


# 6 — la prima parola non è una riga vuota --------------------------------------------------

async def test_prima_parola_ignora_spazi(strumenti):
    async def stream(messages, info):
        yield "\n\n"
        await asyncio.sleep(0.3)
        yield "Ciao"

    ev = [e async for e in Lucy(strumenti, FunctionModel(stream_function=stream)).rispondi("dimmi")]
    assert ev[-1].secondi_prima_parola >= 0.25
