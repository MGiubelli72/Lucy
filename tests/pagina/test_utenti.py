"""Utenti, password scrypt e comando lucy-utenti."""

from __future__ import annotations

import io
import json

from lucy.pagina.utenti import Utenti, hash_password, main, verifica_password


def test_hash_e_verifica():
    h = hash_password("segreta-1")
    assert h.startswith("scrypt$16384$8$1$") and "segreta-1" not in h
    assert verifica_password("segreta-1", h) and not verifica_password("segreta-2", h)
    assert hash_password("segreta-1") != h          # sale diverso
    assert not verifica_password("x", "rotto")


def test_aggiungi_accedi_e_file(tmp_path):
    u = Utenti(tmp_path / "utenti.json")
    u.aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")
    assert u.accedi("marco", "segreta-1").id == "marco"
    assert u.accedi("marco", "sbagliata") is None and u.accedi("nessuno", "segreta-1") is None
    assert oct((tmp_path / "utenti.json").stat().st_mode & 0o777) == "0o600"
    assert "segreta-1" not in (tmp_path / "utenti.json").read_text()


def test_nome_normalizzato(tmp_path):
    u = Utenti(tmp_path / "utenti.json"); u.aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")
    assert u.accedi("  MARCO ", "segreta-1").id == "marco"


def test_disattivato_non_entra_e_cambi_visti_da_altra_istanza(tmp_path):
    a, b = Utenti(tmp_path / "u.json"), Utenti(tmp_path / "u.json")
    a.aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")
    assert b.accedi("marco", "segreta-1")
    a.imposta_attivo("marco", False)
    assert b.accedi("marco", "segreta-1") is None and b.utente("marco").attivo is False


def test_comando_aggiungi_elenco_password(tmp_path, monkeypatch, capsys):
    f = tmp_path / "u.json"
    monkeypatch.setattr("sys.stdin", io.StringIO("segreta-1\n"))
    assert main(["--file", str(f), "aggiungi", "marco", "--nome", "Marco", "--sigla", "MG",
                 "--amministratore", "--password-stdin"]) == 0
    assert main(["--file", str(f), "elenco"]) == 0
    out = capsys.readouterr().out
    assert "marco" in out and "amministratore" in out and "segreta" not in out
    assert main(["--file", str(f), "aggiungi", "marco", "--nome", "X", "--sigla", "X", "--password-stdin"]) == 1
    assert main(["--file", str(f), "aggiungi", "Marco Rossi", "--nome", "X", "--sigla", "X", "--password-stdin"]) == 1


def test_password_corta_rifiutata(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("corta\n"))
    assert main(["--file", str(tmp_path / "u.json"), "aggiungi", "a", "--nome", "A", "--sigla", "A",
                 "--password-stdin"]) == 1


def test_comando_password_disattiva_riattiva(tmp_path, monkeypatch, capsys):
    f = tmp_path / "u.json"
    Utenti(f).aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")
    monkeypatch.setattr("sys.stdin", io.StringIO("nuova-pass-2\n"))
    assert main(["--file", str(f), "password", "marco", "--password-stdin"]) == 0
    assert Utenti(f).accedi("marco", "nuova-pass-2") and not Utenti(f).accedi("marco", "segreta-1")
    assert main(["--file", str(f), "disattiva", "marco"]) == 0
    assert Utenti(f).utente("marco").attivo is False
    assert main(["--file", str(f), "riattiva", "marco"]) == 0
    assert Utenti(f).utente("marco").attivo is True
    assert main(["--file", str(f), "disattiva", "nessuno"]) == 1
    assert "nessuno" in capsys.readouterr().err


def test_pubblico_senza_password_e_operatore(tmp_path):
    u = Utenti(tmp_path / "u.json").aggiungi("marco", "Marco", "MG", "amministratore", "segreta-1")
    pub = u.to_dict_pubblico()
    assert pub == {"id": "marco", "nome": "Marco", "sigla": "MG", "ruolo": "amministratore"}
    assert u.operatore().sigla == "MG"
    assert "password" not in json.dumps(pub)
