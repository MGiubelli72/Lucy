import pytest

from lucy.pagina.coda import Coda, TransizioneNonValida, stato_da_caso
from lucy.prova.pdf_sintetici import pagina


def _file(tmp_path):
    c = Coda(tmp_path)
    k = c.nuova_consegna("X", "op1")
    return c, c.aggiungi_file(k.id, "a.pdf", "op1")


def test_percorso_normale(tmp_path):
    c = Coda(tmp_path)
    k = c.nuova_consegna("Rossi", "op1")
    f = c.aggiungi_file(k.id, "Telo.pdf", "op1")
    assert f.stato == "in_arrivo" and f.responsabile == "op1"
    c.passa(f.id, "in_elaborazione")
    g = c.passa(f.id, "da_gestire", voce="serve_informazione", motivo="Immagini a bassa risoluzione",
                problemi=["Immagini a bassa risoluzione"])
    assert g.voce == "serve_informazione"
    assert [e.tipo for e in c.eventi_dopo(0)] == ["consegna", "file", "file", "file"]


def test_transizioni_vietate(tmp_path):
    c, f = _file(tmp_path)
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "pronto")
    c.passa(f.id, "in_elaborazione")
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "da_gestire")


def test_riprova_solo_da_errore_tecnico(tmp_path):
    c, f = _file(tmp_path)
    c.passa(f.id, "in_elaborazione")
    c.passa(f.id, "da_gestire", voce="errore_tecnico", motivo="x", problemi=["p"])
    g = c.passa(f.id, "in_elaborazione")
    assert (g.voce, g.motivo, g.problemi) == (None, "", [])
    c.passa(f.id, "da_gestire", voce="serve_informazione", motivo="y")
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "in_elaborazione")


def test_pronto_poi_in_produzione(tmp_path):
    c, f = _file(tmp_path)
    c.passa(f.id, "in_elaborazione")
    c.passa(f.id, "pronto", miniatura=True)
    assert c.file(f.id).miniatura is True
    assert c.passa(f.id, "in_produzione").stato == "in_produzione"
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "pronto")


def test_ricarica_da_disco(tmp_path):
    c = Coda(tmp_path); k = c.nuova_consegna("X", "op1"); f = c.aggiungi_file(k.id, "a.pdf", "op1")
    d = Coda(tmp_path)
    assert d.file(f.id) == c.file(f.id) and d.ultimo_evento() == c.ultimo_evento() == 2
    assert [e.id for e in d.eventi_dopo(1)] == [2]
    assert d.consegna(k.id) == k and d.consegne() == [k] and d.elenco() == [c.file(f.id)]
    with pytest.raises(KeyError):
        d.file("nope")


def test_iscritti_ricevono_eventi(tmp_path):
    c = Coda(tmp_path)
    visti = []
    stop = c.iscrivi(visti.append)
    k = c.nuova_consegna("X", "op1")
    f = c.aggiungi_file(k.id, "a.pdf", "op1")
    assert [e.id for e in visti] == [1, 2]
    stop()
    c.passa(f.id, "in_elaborazione")
    assert len(visti) == 2


@pytest.fixture(scope="module")
def caso_vero(tmp_path_factory):
    from pathlib import Path

    from preflight.engine import run_job
    from preflight.recipe import load_recipe

    ricette = Path(__file__).resolve().parents[3] / "AI prefiight" / "ricette"
    tmp = tmp_path_factory.mktemp("caso")
    return run_job(pagina(tmp / "x.pdf", (500, 700), abbondanza_mm=0),
                   load_recipe(ricette / "grande_formato_senza_misure.json"), {}).to_dict()


def test_stato_da_caso(caso_vero):
    assert stato_da_caso({"stato": "completato"}) == ("pronto", None, "", [])
    s, v, motivo, problemi = stato_da_caso(caso_vero)
    assert (s, v) == ("da_gestire", "serve_informazione")
    assert motivo and motivo == problemi[0] and len(problemi) <= 5
    rifiutato = dict(caso_vero, stato="rifiutato")
    assert stato_da_caso(rifiutato)[:2] == ("da_gestire", "errore_da_risolvere")
    s, v, motivo, _ = stato_da_caso({"stato": "errore", "motivazione": "file non analizzabile: x"})
    assert (s, v) == ("da_gestire", "errore_tecnico") and "non analizzabile" in motivo
    assert stato_da_caso({"stato": "boh"})[1] == "errore_tecnico"


def test_ultima_riga_troncata(tmp_path):
    c, f = _file(tmp_path)
    c.passa(f.id, "in_elaborazione")
    with open(tmp_path / "eventi.jsonl", "a", encoding="utf-8") as e:
        e.write('{"id": 4, "tipo": "fi')
    d = Coda(tmp_path)
    assert d.ultimo_evento() == 3 and d.file(f.id).stato == "in_elaborazione"
    d.passa(f.id, "pronto")
    assert Coda(tmp_path).ultimo_evento() == 4


def test_riga_corrotta_nel_mezzo(tmp_path):
    from lucy.pagina.coda import ErroreCoda

    c, f = _file(tmp_path)
    c.passa(f.id, "in_elaborazione")
    righe = (tmp_path / "eventi.jsonl").read_text().splitlines()
    righe[1] = "{rotta"
    (tmp_path / "eventi.jsonl").write_text("\n".join(righe) + "\n")
    with pytest.raises(ErroreCoda):
        Coda(tmp_path)


def test_evento_senza_coda_json_si_recupera(tmp_path):
    c, f = _file(tmp_path)
    (tmp_path / "coda.json").write_text("{rotto")
    d = Coda(tmp_path)
    assert d.file(f.id) == c.file(f.id) and len(d.consegne()) == 1


@pytest.mark.parametrize("guasto", ["_scrivi_coda", "_aggiungi_evento"])
def test_scrittura_fallita_non_cambia_nulla(tmp_path, monkeypatch, guasto):
    c, f = _file(tmp_path)
    visti = []
    c.iscrivi(visti.append)
    prima, ultimo = c.file(f.id), c.ultimo_evento()
    monkeypatch.setattr(c, guasto, lambda *a, **k: (_ for _ in ()).throw(OSError("disco pieno")))
    with pytest.raises(OSError):
        c.passa(f.id, "in_elaborazione")
    with pytest.raises(OSError):
        c.aggiungi_file(f.consegna, "b.pdf", "op1")
    assert c.file(f.id) == prima and len(c.elenco()) == 1
    assert c.ultimo_evento() == ultimo and visti == []
    monkeypatch.undo()
    assert Coda(tmp_path).ultimo_evento() == ultimo
    assert c.passa(f.id, "in_elaborazione").stato == "in_elaborazione" and len(visti) == 1
