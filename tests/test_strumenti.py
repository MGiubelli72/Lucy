import inspect
import json

import pytest
from conftest import H, W

from lucy.strumenti import NOMI_STRUMENTI, Strumenti, StrumentoError


def test_elenca_file(strumenti):
    r = strumenti.elenca_file()
    assert r["fascicolo"] == "Prova"
    assert r["file"] == [{"nome": "buono.pdf", "controllato": False},
                         {"nome": "senza_abbondanza.pdf", "controllato": False}]


def test_elenca_file_con_stato(strumenti):
    riassunto = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    voci = {f["nome"]: f for f in strumenti.elenca_file()["file"]}
    assert voci["buono.pdf"] == {"nome": "buono.pdf", "controllato": False}
    assert voci["senza_abbondanza.pdf"] == {
        "nome": "senza_abbondanza.pdf", "controllato": True, "profilo": "grande_formato",
        "stato": riassunto["stato"], "esito": riassunto["esito"]}


def test_esito_legge_caso_salvato(strumenti):
    analizzato = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    assert strumenti.esito("senza_abbondanza.pdf") == analizzato
    assert strumenti.esito("senza_abbondanza.pdf")["problemi"]  # numerati: mostra_dettaglio funziona dopo


def test_esito_file_mai_controllato(strumenti):
    with pytest.raises(StrumentoError, match="analizza"):
        strumenti.esito("buono.pdf")


def test_esito_nome_non_valido(strumenti):
    with pytest.raises(StrumentoError, match="non ammesso"):
        strumenti.esito("../x.pdf")


def test_elenca_profili_grande_formato(strumenti):
    p = {x["nome"]: x for x in strumenti.elenca_profili()["profili"]}
    assert "formato_finito_mm" in p["grande_formato"]["serve"]
    assert p["grande_formato"]["descrizione"]


def test_profilo_non_valido_ignorato(fascicolo, ricette, tmp_path):
    cartella = tmp_path / "ricette"
    cartella.mkdir()
    (cartella / "grande_formato.json").write_text((ricette / "grande_formato.json").read_text())
    (cartella / "rotta.json").write_text("{non json")
    nomi = [x["nome"] for x in Strumenti(fascicolo, cartella).elenca_profili()["profili"]]
    assert nomi == ["grande_formato"]


def test_analizza_salva_caso(strumenti, fascicolo):
    r = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    assert r["file"] == "senza_abbondanza.pdf" and r["stato"] == "in_attesa_decisione"
    assert fascicolo.caso("senza_abbondanza.pdf") is not None


def test_analizza_senza_formato(strumenti, fascicolo):
    with pytest.raises(StrumentoError, match="chiedilo all'operatore"):
        strumenti.analizza("buono.pdf", "grande_formato")
    with pytest.raises(StrumentoError, match="chiedilo all'operatore"):
        strumenti.analizza("buono.pdf", "grande_formato", larghezza_mm=W)
    assert fascicolo.caso("buono.pdf") is None


def test_profilo_sconosciuto(strumenti):
    with pytest.raises(StrumentoError, match="grande_formato"):
        strumenti.analizza("buono.pdf", "editoria", W, H)


def test_nome_non_valido_diventa_strumento_error(strumenti):
    with pytest.raises(StrumentoError, match="non ammesso"):
        strumenti.analizza("../x.pdf", "grande_formato", W, H)


def test_elenca_correzioni(strumenti):
    c = {x["nome"]: x for x in strumenti.elenca_correzioni()["correzioni"]}
    assert {"testo_nero_k100", "rinomina_tinte_taglio"} <= set(c)
    assert c["rinomina_tinte_taglio"]["descrizione"] and "properties" in c["rinomina_tinte_taglio"]["parametri"]


def test_applica_k100(strumenti, fascicolo_nero_ricco):
    r = strumenti.applica_correzione("nero_ricco.pdf", "testo_nero_k100")
    assert r["modifiche"] > 0 and r["destinazione"] == "nero_ricco_testo_nero_k100.pdf"
    assert r["origine"] == "nero_ricco.pdf"
    assert str(fascicolo_nero_ricco.radice) not in json.dumps(r)
    assert "nero_ricco_testo_nero_k100.pdf" in [f["nome"] for f in strumenti.elenca_file()["file"]]


def test_correzione_inesistente(strumenti):
    with pytest.raises(StrumentoError, match="rinomina_tinte_taglio"):
        strumenti.applica_correzione("buono.pdf", "elimina_sfondo")


def test_parametri_correzione_non_validi(strumenti):
    with pytest.raises(StrumentoError, match="parametri non validi"):
        strumenti.applica_correzione("buono.pdf", "rinomina_tinte_taglio", {"nome": ""})


def test_docstring_presenti():
    for nome in NOMI_STRUMENTI:
        metodo = getattr(Strumenti, nome)
        doc = inspect.getdoc(metodo)
        assert doc, nome
        parametri = [p for p in inspect.signature(metodo).parameters if p != "self"]
        if parametri:
            assert "Args:" in doc, nome
            for p in parametri:
                assert f"{p}:" in doc, (nome, p)


def test_caso_illeggibile_non_rompe_elenca_file(strumenti, fascicolo):
    strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    (fascicolo.radice / "casi" / "buono.pdf.json").write_text("{non json", encoding="utf-8")
    voci = {f["nome"]: f for f in strumenti.elenca_file()["file"]}
    assert voci["buono.pdf"]["controllato"] is False and "leggibile" in voci["buono.pdf"]["nota"]
    assert voci["senza_abbondanza.pdf"]["controllato"] is True
    with pytest.raises(StrumentoError, match="non è leggibile"):
        strumenti.esito("buono.pdf")


@pytest.mark.parametrize("nome", ["analizza", "esito"])
def test_descrizione_spiega_il_campo_correzioni(nome):
    from lucy.strumenti import Strumenti

    doc = getattr(Strumenti, nome).__doc__
    assert "correzioni" in doc and "nessuna correzione automatica" in doc
    assert "non classificato" in doc and "elenca_correzioni" in doc
