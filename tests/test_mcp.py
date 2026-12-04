import json

import pytest
from conftest import H, W
from mcp import Client

from lucy.mcp_server import crea_server, main
from lucy.strumenti import NOMI_STRUMENTI

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _testo(risultato) -> str:
    return "".join(c.text for c in risultato.content if c.type == "text")


async def test_elenco_strumenti(strumenti):
    async with Client(crea_server(strumenti)) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
    assert list(tools) == list(NOMI_STRUMENTI)
    assert all(t.description for t in tools.values())
    assert "larghezza_mm" in tools["analizza"].input_schema["properties"]
    assert "self" not in tools["analizza"].input_schema["properties"]
    assert tools["mostra_pagina"].description.startswith("Usalo SOLO")


async def test_chiamata_elenca_file(strumenti):
    async with Client(crea_server(strumenti)) as c:
        r = await c.call_tool("elenca_file", {})
    assert not r.is_error
    assert [f["nome"] for f in json.loads(_testo(r))["file"]] == ["buono.pdf", "senza_abbondanza.pdf"]


async def test_analizza(strumenti):
    async with Client(crea_server(strumenti)) as c:
        r = await c.call_tool("analizza", {"file": "senza_abbondanza.pdf", "profilo": "grande_formato",
                                           "larghezza_mm": W, "altezza_mm": H})
    assert not r.is_error and json.loads(_testo(r))["stato"] == "in_attesa_decisione"


async def test_errore_diventa_messaggio(strumenti):
    async with Client(crea_server(strumenti)) as c:
        r = await c.call_tool("analizza", {"file": "../x.pdf", "profilo": "grande_formato",
                                           "larghezza_mm": W, "altezza_mm": H})
        assert r.is_error and "non ammesso" in _testo(r)
        r = await c.call_tool("analizza", {"file": "buono.pdf", "profilo": "grande_formato"})
        assert r.is_error and "chiedilo all'operatore" in _testo(r)
        r = await c.call_tool("elenca_file", {})  # il server è ancora vivo
        assert not r.is_error


async def test_mostra_pagina_restituisce_immagine(strumenti):
    async with Client(crea_server(strumenti)) as c:
        r = await c.call_tool("mostra_pagina", {"file": "buono.pdf", "pagina": 1})
    assert not r.is_error
    immagini = [x for x in r.content if x.type == "image"]
    assert len(immagini) == 1 and immagini[0].mime_type == "image/png"
    assert json.loads(_testo(r))["immagine"]["file"].endswith(".png")


def test_main_cartella_mancante(tmp_path, capsys):
    assert main(["--fascicolo", str(tmp_path / "x"), "--ricette", str(tmp_path / "nessuna")]) == 2
    assert "ricette" in capsys.readouterr().err
