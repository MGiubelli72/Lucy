import json

import pytest
from conftest import H, RICETTE, W

from preflight.azioni.registry import tutte

from lucy.correzioni import TabellaCorrezioni, TabellaNonValida, verifica
from lucy.pagina.impostazioni import Operatore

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


def test_tabella_predefinita_approvata_e_valida():
    t = TabellaCorrezioni.carica()
    assert t.approvata is True
    verifica(t, NOMI)


def test_strumenti_carica_e_verifica_la_tabella(fascicolo, tmp_path, monkeypatch):
    from lucy import strumenti as modulo

    t = _tabella(tmp_path, True, {"filetti.sottile": ["azione_che_non_esiste"]})
    monkeypatch.setattr(modulo.TabellaCorrezioni, "carica", classmethod(lambda cls, percorso=None: t))
    with pytest.raises(TabellaNonValida, match="azione_che_non_esiste"):
        modulo.Strumenti(fascicolo, RICETTE)


def test_esito_e_analizza_hanno_correzioni(strumenti):
    r = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", larghezza_mm=W, altezza_mm=H)
    assert r["problemi"]
    valori = [p["correzioni"] for p in r["problemi"]]
    # tabella approvata: i problemi classificati con [] dicono «nessuna correzione automatica»
    assert "nessuna correzione automatica" in valori
    assert all(v == "nessuna correzione automatica" or v == "non classificato" or isinstance(v, list)
               for v in valori)
    assert all("correzioni" in p for p in strumenti.esito("senza_abbondanza.pdf")["problemi"])


def test_esito_e_analizza_allineati_con_tabella_approvata(fascicolo, tmp_path, monkeypatch):
    from lucy import strumenti as modulo

    t = _tabella(tmp_path, True, {"abbondanza.bleedbox_insufficiente": ["rinomina_tinte_taglio"],
                                  "abbondanza.contenuto_mancante": [],
                                  "abbondanza.formato_non_definito": []})
    monkeypatch.setattr(modulo.TabellaCorrezioni, "carica", classmethod(lambda cls, percorso=None: t))
    s = modulo.Strumenti(fascicolo, RICETTE)
    da_analizza = s.analizza("senza_abbondanza.pdf", "grande_formato", larghezza_mm=W, altezza_mm=H)["problemi"]
    da_esito = s.esito("senza_abbondanza.pdf")["problemi"]
    valori = [p["correzioni"] for p in da_analizza]
    assert valori == [p["correzioni"] for p in da_esito]
    assert any(v == "nessuna correzione automatica" or v == ["rinomina_tinte_taglio"] for v in valori)


@pytest.mark.parametrize("contenuto", ["{non json", '{"approvata": true, "problemi": [1, 2]}',
                                       '{"approvata": true, "problemi": {"a": "x"}}', "[]"])
def test_tabella_malformata_errore_chiaro(tmp_path, contenuto):
    p = tmp_path / "t.json"
    p.write_text(contenuto)
    with pytest.raises(TabellaNonValida, match="la tabella delle correzioni"):
        TabellaCorrezioni.carica(p)


def test_json_non_valido_messaggio_in_italiano(tmp_path):
    p = tmp_path / "t.json"
    p.write_text('{\n  "approvata": true,\n  "problemi": {,}\n}')
    with pytest.raises(TabellaNonValida) as e:
        TabellaCorrezioni.carica(p)
    assert "JSON non valido alla riga 3" in str(e.value)
    assert "Expecting" not in str(e.value) and "char" not in str(e.value)


def test_radice_non_oggetto(tmp_path):
    p = tmp_path / "t.json"
    p.write_text("[]")
    with pytest.raises(TabellaNonValida, match="radice"):
        TabellaCorrezioni.carica(p)


def test_file_mancante_messaggio_in_italiano(tmp_path):
    with pytest.raises(TabellaNonValida) as e:
        TabellaCorrezioni.carica(tmp_path / "manca.json")
    assert "Errno" not in str(e.value) and "No such file" not in str(e.value)


def test_strumenti_usa_la_tabella_data(fascicolo, tmp_path, monkeypatch):
    from lucy import strumenti as modulo

    t = _tabella(tmp_path, True, {"filetti.sottile": []})

    def rotta(cls, percorso=None):
        raise TabellaNonValida("non deve essere riletta")

    monkeypatch.setattr(modulo.TabellaCorrezioni, "carica", classmethod(rotta))
    assert modulo.Strumenti(fascicolo, RICETTE, tabella=t).tabella is t


def test_server_non_parte_con_tabella_rotta(tmp_path, monkeypatch):
    from lucy import correzioni
    from lucy.pagina.impostazioni import Impostazioni
    from lucy.pagina.server import crea_app

    p = tmp_path / "t.json"
    p.write_text(json.dumps({"approvata": True, "problemi": {"filetti.sottile": ["azione_che_non_esiste"]}}))
    monkeypatch.setattr(correzioni, "PERCORSO_PREDEFINITO", p)
    monkeypatch.setenv("LUCY_MODELLO_FINTO", "1")
    with pytest.raises(TabellaNonValida, match="azione_che_non_esiste"):
        crea_app(Impostazioni(dati=tmp_path / "d", ricette=RICETTE))


def test_la_pagina_passa_la_tabella_caricata_all_avvio(tmp_path, monkeypatch):
    from lucy import strumenti as modulo
    from lucy.pagina.chat import Conversazioni
    from lucy.pagina.coda import Coda
    from lucy.pagina.impostazioni import Impostazioni

    imp = Impostazioni(dati=tmp_path / "d", ricette=RICETTE)
    conv = Conversazioni(Coda(imp.dati), imp, None)
    assert isinstance(conv.tabella, TabellaCorrezioni)
    visti = []
    originale = modulo.Strumenti.__init__

    def init(self, fascicolo, ricette, tabella=None):
        visti.append(tabella)
        originale(self, fascicolo, ricette, tabella)

    monkeypatch.setattr(modulo.Strumenti, "__init__", init)
    import asyncio

    from pydantic_ai.models.function import FunctionModel

    async def stream(messages, info):
        yield "ok"

    conv.modello = FunctionModel(stream_function=stream)

    async def tutto():
        return [e async for e in conv.rispondi(Operatore("op1", "Operatore 1", "O1"), "dimmi")]

    asyncio.run(tutto())
    assert visti == [conv.tabella]
