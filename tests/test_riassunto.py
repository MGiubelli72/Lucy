import json

from conftest import H, RICETTE, W

from preflight.engine import run_job
from preflight.recipe import load_recipe

from lucy.correzioni import TabellaCorrezioni
from lucy.riassunto import riassunto_caso


def _analizza(fascicolo, nome):
    return run_job(fascicolo.percorso(nome), load_recipe(RICETTE / "grande_formato.json"),
                   {"formato_finito_mm": {"larghezza": W, "altezza": H}}).to_dict()


def test_riassunto_senza_abbondanza(fascicolo):
    r = riassunto_caso(_analizza(fascicolo, "senza_abbondanza.pdf"))
    assert r["file"] == "senza_abbondanza.pdf"
    assert r["stato"] == "in_attesa_decisione" and r["profilo"] == "grande_formato"
    assert any(p["n"] == 1 and p["pagina"] == 1 for p in r["problemi"])
    assert "abbondanza" in json.dumps(r).lower()
    assert r["problemi_omessi"] == 0
    assert "/" not in json.dumps(r["file"])


def test_riassunto_buono(fascicolo):
    r = riassunto_caso(_analizza(fascicolo, "buono.pdf"))
    assert r["stato"] == "completato" and r["problemi"] == []
    assert r["controlli_superati"] and all(isinstance(c, str) for c in r["controlli_superati"])


def test_riassunto_tronca():
    problemi = [{"tipo": "risoluzione.bassa", "messaggio": f"immagine {i}", "pagina": 1,
                 "decisione": {"decisione": "chiedi"}} for i in range(25)]
    caso = {"stato": "in_attesa_decisione", "file": {"nome": "a.pdf"}, "ricetta": {"nome": "grande_formato"},
            "passi": [{"modulo": "risoluzione_immagini", "stato": "problemi", "problemi": problemi}]}
    r = riassunto_caso(caso, max_problemi=20)
    assert len(r["problemi"]) == 20 and r["problemi_omessi"] == 5
    assert [p["n"] for p in r["problemi"]] == list(range(1, 21))


def test_avvisi_motore_separati():
    caso = {"stato": "completato", "file": {"nome": "a.pdf"}, "ricetta": {"nome": "x"},
            "passi": [], "avvisi": ["PDF riparato"]}
    r = riassunto_caso(caso)
    assert r["avvisi_motore"] == ["PDF riparato"] and r["problemi"] == []


def test_riassunto_ha_correzioni_per_problema(fascicolo):
    caso = _analizza(fascicolo, "senza_abbondanza.pdf")
    r = riassunto_caso(caso)
    assert r["problemi"] and all(p["correzioni"] == "non classificato" for p in r["problemi"])


def test_riassunto_correzioni_dalla_tabella(fascicolo, tmp_path):
    caso = _analizza(fascicolo, "senza_abbondanza.pdf")
    t = tmp_path / "t.json"
    t.write_text(json.dumps({"approvata": True, "problemi": {"abbondanza.bleedbox_insufficiente": [],
                                                              "abbondanza.contenuto_mancante": [],
                                                              "abbondanza.formato_non_definito": []}}))
    r = riassunto_caso(caso, tabella=TabellaCorrezioni.carica(t))
    assert r["problemi"] and all(p["correzioni"] == "nessuna correzione automatica" for p in r["problemi"])
