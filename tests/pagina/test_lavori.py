import os
from pathlib import Path

import pytest

from lucy.fascicolo import Fascicolo
from lucy.pagina.coda import Coda, TransizioneNonValida
from lucy.pagina.lavori import Lavori, analizza_file, cartella_consegna, percorso_miniatura
from lucy.prova.pdf_sintetici import pagina

W, H = 500, 700


# funzioni passate a Lavori(funzione=...): a livello di modulo, il processo figlio (spawn) le importa
def muore_su_a(pdf: str, ricette: str, miniatura: str) -> dict:
    if Path(pdf).name == "a.pdf":
        os._exit(1)
    return analizza_file(pdf, ricette, miniatura)


def _scrivi(dati: Path, consegna: str, nome: str, **kw) -> Path:
    return pagina(cartella_consegna(dati, consegna) / "originali" / nome, (W, H), **kw)


def prepara(tmp_path, ricette, *nomi, funzione=analizza_file, **kw):
    coda = Coda(tmp_path)
    k = coda.nuova_consegna("Prova", "op1")
    file = []
    for nome in nomi:
        _scrivi(tmp_path, k.id, nome, **kw)
        file.append(coda.aggiungi_file(k.id, nome, "op1"))
    return coda, Lavori(coda, tmp_path, ricette, funzione=funzione), *file


def test_file_buono_va_in_pronti(tmp_path, ricette):
    coda, lavori, f = prepara(tmp_path, ricette, "buono.pdf")
    try:
        lavori.accoda(f.id)
        assert coda.file(f.id).stato == "in_elaborazione"
        lavori.attendi(60)
    finally:
        lavori.chiudi()
    g = coda.file(f.id)
    assert g.stato == "pronto" and g.miniatura
    assert percorso_miniatura(tmp_path, g).is_file()
    assert Fascicolo(cartella_consegna(tmp_path, g.consegna)).caso("buono.pdf")["stato"] == "completato"


def test_senza_abbondanza_va_in_da_gestire(tmp_path, ricette):
    coda, lavori, f = prepara(tmp_path, ricette, "senza_abbondanza.pdf", abbondanza_mm=0)
    try:
        lavori.accoda(f.id)
        lavori.attendi(60)
        g = coda.file(f.id)
        assert g.stato == "da_gestire" and g.voce == "serve_informazione" and g.motivo
        assert g.problemi and g.miniatura
        with pytest.raises(TransizioneNonValida):  # niente Riprova se non e' un errore tecnico
            lavori.accoda(f.id)
    finally:
        lavori.chiudi()


def test_pdf_rotto_errore_tecnico(tmp_path, ricette):
    coda = Coda(tmp_path)
    k = coda.nuova_consegna("Prova", "op1")
    p = cartella_consegna(tmp_path, k.id) / "originali" / "rotto.pdf"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"%PDF-1.7 rotto")
    f = coda.aggiungi_file(k.id, "rotto.pdf", "op1")
    lavori = Lavori(coda, tmp_path, ricette)
    try:
        lavori.accoda(f.id)
        lavori.attendi(60)
        g = coda.file(f.id)
        assert g.stato == "da_gestire" and g.voce == "errore_tecnico" and g.motivo
        assert not g.miniatura
        # Riprova dopo aver ricaricato un file buono: dall'errore tecnico si torna in elaborazione
        _scrivi(tmp_path, k.id, "rotto.pdf")
        lavori.accoda(f.id)
        lavori.attendi(60)
        assert coda.file(f.id).stato == "pronto"
    finally:
        lavori.chiudi()


def test_motore_che_muore(tmp_path, ricette):
    coda, lavori, a, b = prepara(tmp_path, ricette, "a.pdf", "b.pdf", funzione=muore_su_a)
    try:
        lavori.accoda(a.id)
        lavori.accoda(b.id)
        lavori.attendi(90)
    finally:
        lavori.chiudi()
    fa = coda.file(a.id)
    assert fa.stato == "da_gestire" and fa.voce == "errore_tecnico" and "motore" in fa.motivo
    assert coda.file(b.id).stato == "pronto"  # il processo è stato ricreato


def test_riprendi_dopo_riavvio(tmp_path, ricette):
    coda = Coda(tmp_path)
    k = coda.nuova_consegna("Prova", "op1")
    _scrivi(tmp_path, k.id, "a.pdf")
    _scrivi(tmp_path, k.id, "b.pdf")
    a = coda.aggiungi_file(k.id, "a.pdf", "op1")
    b = coda.aggiungi_file(k.id, "b.pdf", "op1")
    c = coda.aggiungi_file(k.id, "c.pdf", "op1")  # caricamento interrotto: il PDF non c'e'
    coda.passa(a.id, "in_elaborazione")  # il server si era fermato durante l'analisi

    coda2 = Coda(tmp_path)
    lavori = Lavori(coda2, tmp_path, ricette)
    try:
        assert lavori.riprendi() == 2
        lavori.attendi(90)
    finally:
        lavori.chiudi()
    assert coda2.file(a.id).stato == "pronto" and coda2.file(b.id).stato == "pronto"
    fc = coda2.file(c.id)
    assert fc.stato == "da_gestire" and fc.voce == "errore_tecnico"
    assert "caricamento non completato" in fc.motivo


def test_attendi_scade(tmp_path, ricette):
    coda, lavori, f = prepara(tmp_path, ricette, "buono.pdf")
    try:
        lavori.accoda(f.id)
        with pytest.raises(TimeoutError):
            lavori.attendi(0)
        lavori.attendi(60)
    finally:
        lavori.chiudi()
