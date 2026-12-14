import gc
import os
import threading
import time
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


def muore_al_via(pdf: str, ricette: str, miniatura: str) -> dict:
    """Per a.pdf: segnala la partenza con il file `partito`, aspetta il file `via` e muore."""
    p = Path(pdf)
    if p.name == "a.pdf":
        (p.parent / "partito").touch()
        while not (p.parent / "via").exists():
            time.sleep(0.01)
        os._exit(1)
    return analizza_file(pdf, ricette, miniatura)


def muore_se_rotto(pdf: str, ricette: str, miniatura: str) -> dict:
    if Path(pdf).name.startswith("muore"):
        os._exit(1)
    return analizza_file(pdf, ricette, miniatura)


def lento_su_a(pdf: str, ricette: str, miniatura: str) -> dict:
    """a.pdf non finisce mai (30 s); gli altri finiscono subito con un esito «completato» finto,
    senza motore: anche su una macchina lenta stanno molto sotto il tempo massimo."""
    if Path(pdf).name == "a.pdf":
        time.sleep(30)
    return {"caso": {"stato": "completato"}, "miniatura": False}


def dorme_un_poco(pdf: str, ricette: str, miniatura: str) -> dict:
    time.sleep(0.2)
    return {"caso": {"stato": "completato"}, "miniatura": False}


def _aspetta_file(p: Path, timeout: float = 30) -> None:
    fine = time.monotonic() + timeout
    while not p.exists():
        assert time.monotonic() < fine, f"{p.name} non comparso"
        time.sleep(0.01)


def _scrivi(dati: Path, consegna: str, nome: str, **kw) -> Path:
    return pagina(cartella_consegna(dati, consegna) / "originali" / nome, (W, H), **kw)


def prepara(tmp_path, ricette, *nomi, funzione=analizza_file, massimo_secondi=600.0, **kw):
    coda = Coda(tmp_path)
    k = coda.nuova_consegna("Prova", "op1")
    file = []
    for nome in nomi:
        _scrivi(tmp_path, k.id, nome, **kw)
        file.append(coda.aggiungi_file(k.id, nome, "op1"))
    return coda, Lavori(coda, tmp_path, ricette, funzione=funzione,
                        massimo_secondi=massimo_secondi), *file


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


def test_accoda_mentre_il_motore_muore(tmp_path, ricette):
    # il motore muore mentre un altro thread ha il lock di Lavori e chiama accoda:
    # niente stallo fra il lock di Lavori e quello interno del pool
    coda, lavori, a, b = prepara(tmp_path, ricette, "a.pdf", "b.pdf", funzione=muore_al_via)
    originali = cartella_consegna(tmp_path, a.consegna) / "originali"
    try:
        lavori.accoda(a.id)
        _aspetta_file(originali / "partito")

        def con_il_lock():
            with lavori._cond:
                (originali / "via").touch()
                time.sleep(0.5)  # il pool si accorge della morte mentre il lock è preso
                lavori.accoda(b.id)

        t = threading.Thread(target=con_il_lock, daemon=True)
        t.start()
        t.join(20)
        assert not t.is_alive(), "accoda bloccata: stallo fra i lock"
        lavori.attendi(60)
    finally:
        lavori.chiudi()
    assert coda.file(a.id).voce == "errore_tecnico"
    assert coda.file(b.id).stato == "pronto"


def test_crolli_successivi(tmp_path, ricette):
    nomi = [f"muore{i}.pdf" for i in range(1, 7)] + ["buono.pdf"]
    coda, lavori, *file = prepara(tmp_path, ricette, *nomi, funzione=muore_se_rotto)
    try:
        for f in file:  # uno alla volta: i pool rotti vengono liberati e i loro indirizzi riusati
            lavori.accoda(f.id)
            lavori.attendi(60)
            gc.collect()
        for f in file[:3]:  # tre insieme (dopo Riprova): ogni crollo colpisce solo il lavoro in corso
            lavori.accoda(f.id)
        lavori.attendi(60)
        # nessun ricordo dei pool rotti dopo che i loro lavori sono chiusi: un pool nuovo allo
        # stesso indirizzo di uno vecchio non deve ereditarne il colpevole
        assert not lavori._colpevoli
    finally:
        lavori.chiudi()
    for f in file[:-1]:
        g = coda.file(f.id)
        assert g.stato == "da_gestire" and g.voce == "errore_tecnico" and "motore" in g.motivo
    assert coda.file(file[-1].id).stato == "pronto"


class RiprovaSubito(Lavori):
    """Preme Riprova appena il primo errore tecnico è registrato, quando il lavoro fallito è
    ancora fra gli aperti (prima che la sua callback finisca)."""
    premuto = False

    def _errore(self, file_id, motivo):
        super()._errore(file_id, motivo)
        if not self.premuto:
            self.premuto = True
            self.accoda(file_id)


def test_riprova_subito_dopo_l_errore(tmp_path, ricette):
    coda = Coda(tmp_path)
    k = coda.nuova_consegna("Prova", "op1")
    _scrivi(tmp_path, k.id, "muore.pdf")
    f = coda.aggiungi_file(k.id, "muore.pdf", "op1")
    lavori = RiprovaSubito(coda, tmp_path, ricette, funzione=muore_se_rotto)
    try:
        lavori.accoda(f.id)
        lavori.attendi(60)
    finally:
        lavori.chiudi()
    g = coda.file(f.id)
    # la Riprova non è stata scartata come doppione: il file è stato rianalizzato (e rimuore)
    assert g.stato == "da_gestire" and g.voce == "errore_tecnico"


def test_analisi_troppo_lunga_errore_tecnico(tmp_path, ricette):
    coda, lavori, a, b = prepara(tmp_path, ricette, "a.pdf", "b.pdf", funzione=lento_su_a,
                                 massimo_secondi=1)
    try:
        inizio = time.monotonic()
        lavori.accoda(a.id)
        lavori.accoda(b.id)  # aspetta dietro a.pdf
        lavori.attendi(25)  # ben prima dei 30 s di a.pdf: il processo è stato fermato
        assert time.monotonic() - inizio < 25
    finally:
        lavori.chiudi()
    fa = coda.file(a.id)
    assert fa.stato == "da_gestire" and fa.voce == "errore_tecnico"
    assert fa.motivo == "analisi troppo lunga (oltre 1 s)"
    assert coda.file(b.id).stato == "pronto"  # il file dopo è stato analizzato in un pool nuovo
    assert not lavori._colpevoli


def test_analisi_normale_non_toccata(tmp_path, ricette):
    coda, lavori, a, b = prepara(tmp_path, ricette, "a.pdf", "b.pdf", funzione=dorme_un_poco,
                                 massimo_secondi=5)
    try:
        lavori.accoda(a.id)
        lavori.accoda(b.id)
        lavori.attendi(60)
    finally:
        lavori.chiudi()
    assert coda.file(a.id).stato == "pronto" and coda.file(b.id).stato == "pronto"
