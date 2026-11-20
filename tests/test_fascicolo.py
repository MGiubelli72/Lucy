import os

import pytest

from lucy.fascicolo import Fascicolo, NomeNonValido


def test_cartelle_create(tmp_path):
    f = Fascicolo(tmp_path / "Rugiada")
    assert {p.name for p in f.radice.iterdir()} >= {"originali", "corretti", "immagini", "casi"}
    assert f.nome == "Rugiada"
    assert f.cartella_immagini == f.radice / "immagini"


def test_file_elenca_originali_e_corretti(fascicolo):
    fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100").write_bytes(b"%PDF")
    (fascicolo.radice / "originali" / "note.txt").write_text("non un pdf")
    assert fascicolo.file() == ["buono.pdf", "buono_testo_nero_k100.pdf", "senza_abbondanza.pdf"]


def test_percorso_originale_e_corretto(fascicolo):
    assert fascicolo.percorso("buono.pdf") == fascicolo.radice / "originali" / "buono.pdf"
    c = fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100")
    c.write_bytes(b"%PDF")
    assert fascicolo.percorso(c.name) == c


@pytest.mark.parametrize("nome", ["../x.pdf", "/etc/passwd", "a/b.pdf", "a\\b.pdf", "..", "", "."])
def test_nome_non_ammesso(fascicolo, nome):
    with pytest.raises(NomeNonValido):
        fascicolo.percorso(nome)


def test_file_assente_elenca_i_file(fascicolo):
    with pytest.raises(NomeNonValido, match="non c'è") as e:
        fascicolo.percorso("P99.pdf")
    assert "buono.pdf" in str(e.value)


@pytest.mark.parametrize("nome", ["BUONO", "buono", "Buono.PDF"])
def test_nome_quasi_giusto(fascicolo, nome):
    with pytest.raises(NomeNonValido, match="forse intendevi 'buono.pdf'"):
        fascicolo.percorso(nome)


def test_link_simbolico_fuori_rifiutato(fascicolo, tmp_path):
    fuori = tmp_path / "altro.pdf"
    fuori.write_bytes(b"%PDF")
    os.symlink(fuori, fascicolo.radice / "originali" / "x.pdf")
    with pytest.raises(NomeNonValido):
        fascicolo.percorso("x.pdf")


def test_nuovo_corretto_non_sovrascrive(fascicolo):
    a = fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100")
    a.write_bytes(b"x")
    assert a.name == "buono_testo_nero_k100.pdf" and a.parent.name == "corretti"
    assert fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100").name == "buono_testo_nero_k100-2.pdf"


def test_caso_salvato_e_riletto(fascicolo):
    assert fascicolo.caso("buono.pdf") is None
    fascicolo.salva_caso("buono.pdf", {"stato": "completato", "n": 1})
    fascicolo.salva_caso("buono.pdf", {"stato": "in_attesa_decisione", "n": 2})
    assert fascicolo.caso("buono.pdf") == {"stato": "in_attesa_decisione", "n": 2}


def test_caso_con_nome_non_valido(fascicolo):
    with pytest.raises(NomeNonValido):
        fascicolo.salva_caso("../x.pdf", {})
