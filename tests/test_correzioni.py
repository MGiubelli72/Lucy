import json

import pytest
from conftest import H, RICETTE, W

from preflight.azioni.registry import tutte

from lucy.correzioni import TabellaCorrezioni, TabellaNonValida, verifica

NOMI = {a.name for a in tutte()}


def _tabella(tmp_path, approvata, problemi):
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"approvata": approvata, "nota": "prova", "problemi": problemi}))
    return TabellaCorrezioni.carica(p)


def test_non_approvata_tutto_non_classificato(tmp_path):
    t = _tabella(tmp_path, False, {"filetti.sottile": [], "tinte.non_ammessa": ["rinomina_tinte_taglio"]})
    assert t.per_problema("filetti.sottile") == "non classificato"
    assert t.per_problema("tinte.non_ammessa") == "non classificato"


def test_approvata_lista_vuota_nessuna(tmp_path):
    t = _tabella(tmp_path, True, {"filetti.sottile": [], "tinte.non_ammessa": ["rinomina_tinte_taglio"]})
    assert t.per_problema("filetti.sottile") == "nessuna correzione automatica"
    assert t.per_problema("tinte.non_ammessa") == ["rinomina_tinte_taglio"]


def test_approvata_codice_assente_non_classificato(tmp_path):
    t = _tabella(tmp_path, True, {"filetti.sottile": []})
    assert t.per_problema("risoluzione.bassa") == "non classificato"


def test_azione_inesistente_errore_chiaro(tmp_path):
    t = _tabella(tmp_path, True, {"filetti.sottile": ["azione_che_non_esiste"]})
    with pytest.raises(TabellaNonValida, match="azione_che_non_esiste"):
        verifica(t, NOMI)


def test_verifica_restituisce_azioni_non_in_tabella(tmp_path):
    t = _tabella(tmp_path, True, {"x": ["rinomina_tinte_taglio"]})
    assert verifica(t, NOMI) == ["testo_nero_k100"]


def test_tabella_predefinita_non_approvata_e_valida():
    t = TabellaCorrezioni.carica()
    assert t.approvata is False
    verifica(t, NOMI)


def test_strumenti_carica_e_verifica_la_tabella(fascicolo, tmp_path, monkeypatch):
    from lucy import strumenti as modulo

    t = _tabella(tmp_path, True, {"filetti.sottile": ["azione_che_non_esiste"]})
    monkeypatch.setattr(modulo.TabellaCorrezioni, "carica", classmethod(lambda cls, percorso=None: t))
    with pytest.raises(TabellaNonValida, match="azione_che_non_esiste"):
        modulo.Strumenti(fascicolo, RICETTE)


def test_esito_e_analizza_hanno_correzioni(strumenti):
    r = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", larghezza_mm=W, altezza_mm=H)
    assert r["problemi"] and all(p["correzioni"] == "non classificato" for p in r["problemi"])
    assert all("correzioni" in p for p in strumenti.esito("senza_abbondanza.pdf")["problemi"])
