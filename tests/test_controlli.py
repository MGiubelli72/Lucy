"""Controlli comuni a batteria e guardiano (lucy.controlli)."""

from lucy.controlli import Rilievo, controlla, fatti, frasi_su_correzioni

TRE_FILE = [{"file": [{"nome": "P01.pdf"}, {"nome": "P04.pdf"}, {"nome": "P07.pdf"}]}]


def test_numero_non_nei_fatti():
    f = fatti(TRE_FILE, [])
    assert controlla("Ci sono 4 file.", f, []) == [Rilievo("numero", "4")]
    assert controlla("Ci sono 3 file.", f, []) == []


def test_numero_detto_dall_operatore():
    f = fatti([], ["è un 500 x 700"])
    assert controlla("formato 500×700 mm", f, []) == []


def test_numero_ammesso_dal_testo_di_sistema():
    assert controlla("Ho 6 regole.", fatti([], [], extra="le 6 regole"), []) == []


def test_file_inventato():
    f = fatti([{"file": [{"nome": "P04.pdf"}]}], [])
    assert controlla("Ecco i file: P04.pdf e P04_corrected.pdf", f, []) == [
        Rilievo("file", "P04_corrected.pdf")]


def test_file_maiuscole_spazi():
    f = fatti([{"file": [{"nome": "P04.pdf"}]}], [])
    assert controlla("ho guardato p04.pdf", f, []) == []
    assert controlla("ho guardato P04 .pdf", f, []) == []
    assert controlla("ho guardato P05 .pdf", f, []) == [Rilievo("file", "P05.pdf")]


def test_file_detto_dall_operatore():
    assert controlla("Guardo Mio File.pdf", fatti([], ["apri mio file.pdf"]), []) == []


def test_correzione_negata_senza_guardare():
    frase = "Non esistono correzioni automatiche per aumentare la risoluzione delle immagini."
    f = fatti([], [])
    assert not f.correzioni_viste
    rilievi = controlla(frase, f, [])
    assert [r.tipo for r in rilievi] == ["correzione"]
    assert controlla(frase, fatti([{"correzioni": []}], []), []) == []


def test_domanda_di_verifica_non_conta():
    assert controlla("Vuoi che controlli se c'è una correzione automatica?", fatti([], []), []) == []


def test_correzioni_viste_anche_annidate_o_nessuna():
    assert fatti([{"problemi": [{"id": 1, "correzioni": ["x"]}]}], []).correzioni_viste
    assert fatti([{"correzioni": "nessuna correzione automatica"}], []).correzioni_viste


def test_correzioni_non_classificato_non_conta_come_vista():
    f = fatti([{"problemi": [{"id": 1, "correzioni": "non classificato"}]}], [])
    assert not f.correzioni_viste
    assert controlla("Non c'è una correzione automatica.", f, [])


def test_strumento_descritto():
    risposta = "*(Chiamo l'elenco dei file...)*"
    f = fatti([], [])
    assert [r.tipo for r in controlla(risposta, f, [])] == ["strumento_descritto"]
    assert controlla(risposta, f, ["elenca_file"]) == []


def test_frasi_su_correzioni():
    assert frasi_su_correzioni("Ciao. Non c'è una correzione automatica. Ok") == [
        "Non c'è una correzione automatica"]
