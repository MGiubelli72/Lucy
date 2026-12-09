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
    # «.pdf» staccato: è un nome solo se combacia con un fatto, altrimenti è l'estensione
    assert controlla("ho guardato P05 .pdf", f, []) == []
    assert controlla("ho guardato P05.pdf", f, []) == [Rilievo("file", "P05.pdf")]


def test_estensione_pdf_non_e_un_file():
    f = fatti([{"file": [{"nome": "P04.pdf"}]}], [])
    assert controlla("Puoi caricare solo file .pdf", f, []) == []
    assert controlla("Carica un file .PDF, per favore.", f, []) == []


def test_estensione_isolata_non_entra_tra_i_fatti():
    f = fatti([{"nota": "si accettano solo file .pdf"}], ["mandami i .pdf"])
    assert ".pdf" not in f.file
    assert controlla("Ecco P99.pdf", f, []) == [Rilievo("file", "P99.pdf")]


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


def test_correzioni_miste_non_classificato_non_viste():
    # un problema classificato non rende «viste» le correzioni degli altri
    misti = [{"problemi": [{"numero": 1, "correzioni": ["testo_nero_k100"]},
                           {"numero": 2, "correzioni": "non classificato"}]}]
    f = fatti(misti, [])
    assert not f.correzioni_viste
    assert [r.tipo for r in controlla("Per il problema 2 non esiste una correzione automatica.", f, [])] == [
        "correzione"]
    # anche in un altro risultato, «non classificato» basta a non considerarle viste
    assert not fatti([{"problemi": [{"correzioni": ["x"]}]}, {"problemi": [{"correzioni": "non classificato"}]}],
                     []).correzioni_viste


def test_elenca_correzioni_rende_viste_le_correzioni():
    elenco = {"correzioni": [{"nome": "testo_nero_k100", "descrizione": "d", "parametri": {}}]}
    misti = {"problemi": [{"numero": 2, "correzioni": "non classificato"}]}
    f = fatti([misti, elenco], [])
    assert f.correzioni_viste
    assert controlla("Per il problema 2 non esiste una correzione automatica.", f, []) == []


def test_strumento_descritto():
    risposta = "*(Chiamo l'elenco dei file...)*"
    f = fatti([], [])
    assert [r.tipo for r in controlla(risposta, f, [])] == ["strumento_descritto"]
    assert controlla(risposta, f, ["elenca_file"]) == []


def test_frasi_su_correzioni():
    assert frasi_su_correzioni("Ciao. Non c'è una correzione automatica. Ok") == [
        "Non c'è una correzione automatica"]


PERSONA = "Abbondanza di 3 mm. Nero: C0 M0 Y0 K100. Piena al 100% no."


def test_numero_della_persona_solo_con_la_sua_unita():
    f = fatti([], [], persona=PERSONA)
    assert controlla("L'abbondanza è di 3 mm per lato.", f, []) == []
    assert controlla("L'abbondanza è di 3mm.", f, []) == []
    assert controlla("Il nero è C0 M0 Y0 K100.", f, []) == []
    assert controlla("Ci sono 3 file.", f, []) == [Rilievo("numero", "3")]
    assert controlla("Sono 100 pagine.", f, []) == [Rilievo("numero", "100")]
    f0 = fatti([{"a": 1}], [], persona=PERSONA)  # senza risultati la lista vuota ammette già lo 0
    assert controlla("Ci sono 0 problemi.", f0, []) == [Rilievo("numero", "0")]
    assert controlla("Il magenta è M0.", f0, []) == []
    assert controlla("Ho 3.", f, []) == [Rilievo("numero", "3")]


def test_unita_senza_maiuscole():
    f = fatti([], [], persona="Abbondanza di 3 mm.")
    assert controlla("Servono 3 MM.", f, []) == []


def test_extra_resta_senza_unita():
    f = fatti([], [], extra="Fascicolo aperto: Ordine 4521.", persona="Abbondanza di 3 mm.")
    assert controlla("Ordine 4521, ci sono 4521 file.", f, []) == []


def test_nomi_file_scritti_col_markdown():
    f = fatti([{"file": [{"nome": "nome_lungo_ROSSO_HR.pdf"}]}], [])
    for testo in (r"Il file nome\_lungo\_ROSSO\_HR.pdf è a posto.",
                  "Il file **nome_lungo_ROSSO_HR.pdf** è a posto.",
                  "Il file `nome_lungo_ROSSO_HR.pdf` è a posto.",
                  r"Il file **nome\_lungo\_ROSSO\_HR.pdf** è a posto."):
        assert controlla(testo, f, []) == [], testo
    assert controlla(r"Il file nome\_lungo\_VERDE\_HR.pdf è a posto.", f, []) == [
        Rilievo("file", "nome_lungo_VERDE_HR.pdf")]


def test_nomi_file_del_fascicolo_con_markdown_nei_fatti():
    f = fatti([], [r"guarda nome\_lungo\_ROSSO\_HR.pdf"])
    assert controlla("Il file `nome_lungo_ROSSO_HR.pdf` è a posto.", f, []) == []
