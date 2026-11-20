"""I PDF sintetici devono essere visti dal motore esattamente come previsto."""

import pytest
from conftest import H, RICETTE, W

from preflight.engine import run_job
from preflight.recipe import load_recipe

from lucy.prova.pdf_sintetici import pagina


def _caso(path):
    ricetta = load_recipe(RICETTE / "grande_formato.json")
    return run_job(path, ricetta, {"formato_finito_mm": {"larghezza": W, "altezza": H}}).to_dict()


def _tipi(caso):
    return {p["tipo"] for passo in caso["passi"] for p in passo.get("problemi") or []}


def test_buono_a_posto(tmp_path):
    caso = _caso(pagina(tmp_path / "buono.pdf", (W, H)))
    assert caso["stato"] == "completato", _tipi(caso)


def test_senza_abbondanza(tmp_path):
    caso = _caso(pagina(tmp_path / "x.pdf", (W, H), abbondanza_mm=0))
    assert caso["stato"] == "in_attesa_decisione"
    assert any(t.startswith("abbondanza.") for t in _tipi(caso))


def test_risoluzione_bassa(tmp_path):
    caso = _caso(pagina(tmp_path / "x.pdf", (W, H), immagine_ppi=96))
    assert "risoluzione.bassa" in _tipi(caso)


@pytest.mark.parametrize("nome", ["TAGLIO", "CutContour"])
def test_tinta_taglio(tmp_path, nome):
    caso = _caso(pagina(tmp_path / "x.pdf", (W, H), tinta_taglio=nome))
    passo = next(p for p in caso["passi"] if p["modulo"] == "tracciati_taglio")
    assert passo["risultati"]["tracciati"], passo
    assert nome in str(passo["risultati"])


def test_testo_nero_ricco(tmp_path):
    from preflight.azioni.esecutore import applica
    from preflight.azioni.registry import get

    src = pagina(tmp_path / "x.pdf", (W, H), testo_nero_ricco=True)
    r = applica(src, tmp_path / "out.pdf", get("testo_nero_k100")(), {})
    assert r.esito.modifiche > 0
