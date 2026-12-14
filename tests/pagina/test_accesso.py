import json

import pytest
from fastapi.testclient import TestClient

from lucy.pagina.impostazioni import Impostazioni
from lucy.pagina.sessioni import Sessioni, Tentativi
from lucy.pagina.utenti import Utenti

from .test_server import app, client  # noqa: F401 (fixture)


@pytest.fixture
def imp(tmp_path, ricette) -> Impostazioni:
    utenti = tmp_path / "utenti.json"
    u = Utenti(utenti)
    u.aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")
    u.aggiungi("anna", "Anna", "AN", "amministratore", "segreta-2")
    return Impostazioni(dati=tmp_path / "dati", ricette=ricette, utenti=utenti)


def entra(client, nome, password):
    r = client.post("/api/accesso", json={"nome": nome, "password": password})
    assert r.status_code == 200, r.text


def test_accesso_giusto_e_io(client):
    r = client.post("/api/accesso", json={"nome": "Marco", "password": "segreta-1"})
    assert r.status_code == 200 and r.json()["operatore"] == {"id": "marco", "nome": "Marco", "sigla": "MG", "ruolo": "operatore"}
    assert "httponly" in r.headers["set-cookie"].lower() and "samesite=strict" in r.headers["set-cookie"].lower()
    io = client.get("/api/io").json()
    assert io["operatore"]["id"] == "marco" and {o["id"] for o in io["operatori"]} == {"marco", "anna"}
    assert "password" not in json.dumps(io)


def test_io_elenca_anche_i_disattivati(client, imp):
    entra(client, "marco", "segreta-1")
    Utenti(imp.utenti).imposta_attivo("anna", False)
    assert {o["id"] for o in client.get("/api/io").json()["operatori"]} == {"marco", "anna"}


def test_accesso_sbagliato_stesso_messaggio(client):
    a = client.post("/api/accesso", json={"nome": "marco", "password": "no"})
    b = client.post("/api/accesso", json={"nome": "nessuno", "password": "no"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"errore": "nome utente o password errati"}


def test_accesso_richiesta_non_valida(client):
    assert client.post("/api/accesso", json={"nome": "marco"}).status_code == 400
    assert client.post("/api/accesso", json={"nome": 1, "password": 2}).status_code == 400
    assert client.post("/api/accesso", json=[]).status_code == 400


def test_pausa_dopo_cinque_errori(client):
    for _ in range(5):
        assert client.post("/api/accesso", json={"nome": "marco", "password": "no"}).status_code == 401
    r = client.post("/api/accesso", json={"nome": "marco", "password": "segreta-1"})
    assert r.status_code == 429 and "riprova tra" in r.json()["errore"]
    assert client.post("/api/accesso", json={"nome": "anna", "password": "segreta-2"}).status_code == 200


def test_tentativi_pausa_crescente_con_tetto():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0])
    for _ in range(4):
        tt.errore("marco")
    assert tt.attesa("marco") == 0
    tt.errore("marco"); assert tt.attesa("marco") == 1            # 2^0
    t[0] += 1; assert tt.attesa("marco") == 0
    tt.errore("marco"); assert tt.attesa("marco") == 2            # 2^1
    t[0] += 1; assert tt.attesa("marco") == 1
    for _ in range(20):
        tt.errore("marco")
    assert tt.attesa("marco") == 300                              # tetto
    tt.riuscito("marco"); assert tt.attesa("marco") == 0
    assert tt.attesa("altro") == 0


@pytest.mark.parametrize("metodo,percorso", [
    ("GET", "/api/io"), ("GET", "/api/coda"), ("GET", "/api/eventi"), ("POST", "/api/chat"),
    ("POST", "/api/chat/ferma"), ("POST", "/api/consegne"), ("GET", "/api/file/x/scarica"),
    ("GET", "/api/file/x/miniatura"), ("POST", "/api/file/x/riprova"),
    ("GET", "/api/consegne/x/immagini/a.png")])
def test_ogni_api_senza_sessione_401(client, metodo, percorso):
    assert client.request(metodo, percorso, json={} if metodo == "POST" else None).status_code == 401


def test_configurazione_senza_operatori(client):
    assert "operatori" not in client.get("/api/configurazione").json()


def test_operatore_non_si_sceglie_piu(client):
    assert client.post("/api/operatore", json={"id": "marco"}).status_code in (404, 405)


def test_esci_chiude_la_sessione_sul_server(client):
    entra(client, "marco", "segreta-1"); token = client.cookies.get("sessione")
    assert client.delete("/api/io").status_code == 200
    client.cookies.set("sessione", token)            # il vecchio cookie non vale più
    assert client.get("/api/io").status_code == 401


def test_esci_senza_sessione_200(client):
    assert client.delete("/api/io").status_code == 200


def test_sessione_scade_dopo_12_ore(tmp_path):
    t = [1000.0]; s = Sessioni(tmp_path / "s.json", 43200, adesso=lambda: t[0])
    tok = s.crea("marco"); t[0] += 43199; assert s.leggi(tok)[0] == "marco"
    t[0] += 2; assert s.leggi(tok) is None


def test_sessioni_scadute_tolte_alla_creazione(tmp_path):
    t = [1000.0]; s = Sessioni(tmp_path / "s.json", 100, adesso=lambda: t[0])
    s.crea("marco"); t[0] += 101; s.crea("anna")
    assert len(json.loads((tmp_path / "s.json").read_text())["sessioni"]) == 1


def test_sessioni_sopravvivono_al_riavvio(tmp_path):
    tok = Sessioni(tmp_path / "s.json", 43200).crea("marco")
    assert Sessioni(tmp_path / "s.json", 43200).leggi(tok)[0] == "marco"
    assert tok not in (tmp_path / "s.json").read_text()
    assert (tmp_path / "s.json").stat().st_mode & 0o777 == 0o600


def test_leggi_e_chiudi_senza_token(tmp_path):
    s = Sessioni(tmp_path / "s.json", 100)
    assert s.leggi(None) is None and s.leggi("falso") is None
    s.chiudi(None); s.chiudi("falso")


def test_disattivato_perde_la_sessione(client, imp):
    entra(client, "marco", "segreta-1")
    Utenti(imp.utenti).imposta_attivo("marco", False)
    assert client.get("/api/coda").status_code == 401


def test_password_cambiata_chiude_le_sessioni_precedenti(client, imp):
    entra(client, "marco", "segreta-1")
    Utenti(imp.utenti).cambia_password("marco", "nuova-segreta")
    assert client.get("/api/coda").status_code == 401
    entra(client, "marco", "nuova-segreta"); assert client.get("/api/coda").status_code == 200


def test_cookie_secure_dietro_https(app):
    with TestClient(app, base_url="https://127.0.0.1:8100") as c:
        r = c.post("/api/accesso", json={"nome": "marco", "password": "segreta-1"},
                   headers={"Origin": "https://127.0.0.1:8100"})
        assert r.status_code == 200 and "secure" in r.headers["set-cookie"].lower()


def test_cookie_non_secure_in_http(client):
    r = client.post("/api/accesso", json={"nome": "marco", "password": "segreta-1"})
    assert "secure" not in r.headers["set-cookie"].lower() and "max-age=43200" in r.headers["set-cookie"].lower()


def test_prenota_un_solo_tentativo_in_volo_per_nome():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0])
    assert tt.prenota("marco") == 0
    assert tt.prenota("marco") >= 1             # il primo non è finito: gli altri aspettano
    assert tt.prenota("anna") == 0              # altri nomi non c'entrano
    tt.errore("marco"); assert tt.prenota("marco") == 0   # finito (un solo errore): si può riprovare


def test_prenota_conta_gli_errori_e_rilascia():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0])
    for _ in range(5):
        assert tt.prenota("marco") == 0; tt.errore("marco")
    assert tt.prenota("marco") == 1             # pausa di 1 s dopo il quinto errore
    t[0] += 1
    assert tt.prenota("marco") == 0; tt.riuscito("marco")
    assert tt.prenota("marco") == 0; tt.rilascia("marco")
    assert tt.prenota("marco") == 0             # rilasciato senza esito (errore interno): non resta bloccato


def test_raffica_in_parallelo_non_aggira_la_pausa(client):
    from concurrent.futures import ThreadPoolExecutor

    def prova(_):
        return client.post("/api/accesso", json={"nome": "marco", "password": "no"}).status_code

    with ThreadPoolExecutor(20) as ex:
        stati = list(ex.map(prova, range(20)))
    assert stati.count(401) <= 5 and set(stati) <= {401, 429}


def test_disattiva_chiude_le_sessioni_anche_dopo_riattiva(client, imp):
    entra(client, "marco", "segreta-1")
    u = Utenti(imp.utenti)
    u.imposta_attivo("marco", False)
    assert client.get("/api/io").status_code == 401
    u.imposta_attivo("marco", True)
    assert client.get("/api/io").status_code == 401  # il vecchio cookie non torna valido
    entra(client, "marco", "segreta-1")  # un nuovo accesso funziona
    assert client.get("/api/io").status_code == 200


@pytest.mark.parametrize("nome", ["x" * 10_000, "due parole", "", "   ", "a/b", "é" * 5, "m" * 33])
def test_nome_non_valido_401_standard_senza_memoria(client, nome):
    for _ in range(8):  # oltre le cinque prove: niente pausa, sempre 401
        r = client.post("/api/accesso", json={"nome": nome, "password": "no"})
        assert r.status_code == 401 and r.json() == {"errore": "nome utente o password errati"}
    assert client.app.state.tentativi._errori == {} and client.app.state.tentativi._in_corso == set()


def test_nome_valido_ma_inesistente_conta_i_tentativi(client):
    client.post("/api/accesso", json={"nome": "nessuno", "password": "no"})
    assert list(client.app.state.tentativi._errori) == ["nessuno"]


def test_nome_fermo_a_lungo_non_si_azzera():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0])
    for _ in range(4):
        tt.prenota("marco"); tt.errore("marco")
    t[0] = 10_000.0
    assert tt.prenota("marco") == 0
    tt.errore("marco")  # 5° errore: il conteggio non è ripartito da zero
    assert tt._errori["marco"][0] == 5
    assert tt.prenota("marco") == 1  # ora è in pausa (2^0 = 1 s)


def test_tentativi_rispetta_il_tetto():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0], massimo=3)
    for i in range(50):
        t[0] = float(i)
        tt.prenota(f"n{i}"); tt.errore(f"n{i}")
        assert len(tt._errori) <= 3
    assert set(tt._errori) == {"n47", "n48", "n49"}  # restano i più recenti


def test_tetto_toglie_prima_chi_non_e_in_pausa():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0], massimo=3)
    for _ in range(6):  # "pausa" è il più vecchio ed è in pausa
        tt.prenota("pausa"); tt.errore("pausa")
    t[0] = 1.0; tt.prenota("a"); tt.errore("a")
    t[0] = 2.0; tt.prenota("b"); tt.errore("b")
    t[0] = 3.0; tt.prenota("c"); tt.errore("c")  # tetto: esce "a" (più vecchia senza pausa)
    assert set(tt._errori) == {"pausa", "b", "c"}
    t[0] = 4.0; tt.prenota("d"); tt.errore("d")
    assert set(tt._errori) == {"pausa", "c", "d"}


def test_tetto_pieno_di_nomi_in_pausa_toglie_i_piu_vecchi():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0], massimo=2)
    for i, nome in enumerate(["x", "y"]):
        t[0] = float(i)
        for _ in range(5):
            tt.errore(nome)
    t[0] = 10.0; tt.prenota("z"); tt.errore("z")
    assert set(tt._errori) == {"y", "z"} and len(tt._errori) == 2


def test_nome_presente_non_viene_tolto_dal_tetto():
    t = [0.0]; tt = Tentativi(adesso=lambda: t[0], massimo=2)
    tt.errore("a"); t[0] = 1.0; tt.errore("b")
    t[0] = 2.0; tt.errore("a")  # già presente: nessuna rimozione
    assert tt._errori["a"][0] == 2 and set(tt._errori) == {"a", "b"}


def test_messaggio_429_singolare_e_plurale(client):
    for _ in range(5):
        client.post("/api/accesso", json={"nome": "marco", "password": "no"})
    r = client.post("/api/accesso", json={"nome": "marco", "password": "no"})
    assert r.status_code == 429 and r.json()["errore"] == "troppi tentativi: riprova tra 1 secondo"
    app = client.app
    app.state.tentativi._errori["marco"] = (7, app.state.tentativi._adesso())  # pausa di 4 s
    r = client.post("/api/accesso", json={"nome": "marco", "password": "no"})
    assert r.status_code == 429 and r.json()["errore"] == "troppi tentativi: riprova tra 4 secondi"
