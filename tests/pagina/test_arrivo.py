import io
from datetime import datetime

import pytest
from fastapi import UploadFile

from lucy.fascicolo import NomeNonValido
from lucy.pagina.arrivo import (TroppoGrande, filtra_caricati, nome_consegna, nome_libero,
                                nome_sicuro, salva_a_flusso)

MIB = 1024 * 1024


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.parametrize("dato,atteso", [("Telo.pdf", "Telo.pdf"), ("Rossi/sub/Telo.pdf", "Telo.pdf"),
    ("C:\\x\\Telo.pdf", "Telo.pdf"), ("Citta\u0300.pdf", "Città.pdf"), ("  a.pdf ", "a.pdf"), ("../a.pdf", "a.pdf")])
def test_nome_sicuro_normalizza(dato, atteso):
    assert nome_sicuro(dato) == atteso


@pytest.mark.parametrize("dato", ["", "..", "Rossi/", "a\x00.pdf", "a\n.pdf"])
def test_nome_sicuro_rifiuta(dato):
    with pytest.raises(NomeNonValido):
        nome_sicuro(dato)


def test_nome_libero(tmp_path):
    (tmp_path / "Telo.pdf").write_bytes(b"x")
    assert nome_libero(tmp_path, "telo.PDF") == "telo-2.PDF"
    assert nome_libero(tmp_path, "Altro.pdf") == "Altro.pdf"
    (tmp_path / "telo-2.PDF").write_bytes(b"x")
    assert nome_libero(tmp_path, "telo.PDF") == "telo-3.PDF"


def test_filtra_caricati():
    ok, no = filtra_caricati(["a.pdf", ".DS_Store", "b.PDF", "c.ai", "._a.pdf"])
    assert ok == [0, 2] and no == [("c.ai", "non è un PDF")]


def test_nome_consegna():
    t = datetime(2026, 12, 4, 10, 42)
    assert nome_consegna(["Rossi/a.pdf", "Rossi/sub/b.pdf"], t) == "Rossi"
    assert nome_consegna(["a.pdf", "b.pdf"], t) == "Consegna 04/12 10:42"
    assert nome_consegna(["Rossi/a.pdf", "Bianchi/b.pdf"], t) == "Consegna 04/12 10:42"


@pytest.mark.anyio
async def test_salva_a_flusso(tmp_path):
    dati = b"a" * (3 * MIB)
    dest = tmp_path / "a.pdf"
    n = await salva_a_flusso(UploadFile(io.BytesIO(dati), filename="a.pdf"), dest, 10 * MIB)
    assert n == 3 * MIB and dest.read_bytes() == dati


@pytest.mark.anyio
async def test_salva_oltre_limite(tmp_path):
    dest = tmp_path / "a.pdf"
    with pytest.raises(TroppoGrande):
        await salva_a_flusso(UploadFile(io.BytesIO(b"a" * (2 * MIB)), filename="a.pdf"), dest, MIB)
    assert list(tmp_path.iterdir()) == []
