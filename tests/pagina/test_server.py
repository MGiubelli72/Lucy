import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.function import FunctionModel

from lucy.pagina.impostazioni import Impostazioni, Operatore
from lucy.pagina.lavori import cartella_consegna
from lucy.pagina.server import crea_app
from lucy.prova.pdf_sintetici import pagina

W, H = 500, 700
BASE = "http://127.0.0.1:8100"


async def _risposta_finta(messaggi, info):  # il modello serve solo alla chat (Task 5)
    yield "ciao"


@pytest.fixture
def imp(tmp_path, ricette) -> Impostazioni:
    return Impostazioni(dati=tmp_path / "dati", ricette=ricette, limite_mb=1)


@pytest.fixture
def app(imp):
    a = crea_app(imp, modello=FunctionModel(stream_function=_risposta_finta))
    a.state.durata_eventi = 5.0  # nei test il flusso SSE si chiude da solo
    return a


@pytest.fixture
def client(app):
    with TestClient(app, base_url=BASE) as c:
        yield c


@pytest.fixture
def pdf_buono(tmp_path) -> bytes:
    return pagina(tmp_path / "sorgenti" / "buono.pdf", (W, H)).read_bytes()


def entra(client, operatore: str) -> None:
    r = client.post("/api/operatore", json={"id": operatore})
    assert r.status_code == 200, r.text


def carica(client, *voci: tuple[str, bytes]):
    files = [("file", (Path(p).name, dati, "application/pdf")) for p, dati in voci]
    return client.post("/api/consegne", files=files, data={"percorso": [p for p, _ in voci]})


def aspetta_stato(client, file_id: str, stato: str, timeout: float = 60) -> dict:
    fine = time.monotonic() + timeout
    while True:
        f = next(x for x in client.get("/api/coda").json()["file"] if x["id"] == file_id)
        if f["stato"] == stato:
            return f
        assert time.monotonic() < fine, f"{file_id} è ancora {f['stato']}, atteso {stato}"
        time.sleep(0.1)


def leggi_eventi(client, n: int, **kw) -> list[dict]:
    """Legge `n` eventi SSE (il flusso nei test dura al massimo `durata_eventi`)."""
    eventi, ev = [], {}
    with client.stream("GET", "/api/eventi", **kw) as r:
        assert r.status_code == 200
        for riga in r.iter_lines():
            if riga == "":
                if "id" in ev:
                    eventi.append(ev)
                    if len(eventi) == n:
                        break
                ev = {}
            elif not riga.startswith(":"):
                campo, _, valore = riga.partition(":")
                ev[campo] = valore.lstrip(" ")
    return eventi


# --- configurazione e operatore ----------------------------------------------------------

def test_configurazione(client):
    d = client.get("/api/configurazione").json()
    assert d["nome_soluzione"] == "Graphic AI" and d["nome_assistente"] == "Lucy"
    assert d["operatori"] == [{"id": "op1", "nome": "Operatore 1", "sigla": "O1"},
                              {"id": "op2", "nome": "Operatore 2", "sigla": "O2"}]
    assert d["limite_mb"] == 1 and d["limite_totale_mb"] == 2000


def test_senza_operatore_401(client):
    r = client.get("/api/coda")
    assert r.status_code == 401 and r.json()["errore"]
    assert client.get("/api/io").status_code == 401
    assert client.get("/api/eventi").status_code == 401


def test_operatore_sconosciuto_400(client):
    r = client.post("/api/operatore", json={"id": "nessuno"})
    assert r.status_code == 400 and "operatore" in r.json()["errore"]
    assert client.post("/api/operatore", json={"x": 1}).status_code == 400


def test_operatore_cookie(client):
    r = client.post("/api/operatore", json={"id": "op2"})
    cookie = r.headers["set-cookie"].lower()
    assert "operatore=op2" in cookie and "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
    assert client.get("/api/io").json() == {"operatore": {"id": "op2", "nome": "Operatore 2", "sigla": "O2"}}
    client.cookies.clear()
    client.cookies.set("operatore", "falso")
    assert client.get("/api/io").status_code == 401


def test_impostazioni_da_ambiente(monkeypatch, tmp_path):
    ops = tmp_path / "operatori.json"
    ops.write_text(json.dumps([{"id": "m", "nome": "Marco", "sigla": "MG"}]), encoding="utf-8")
    monkeypatch.setenv("LUCY_DATI", str(tmp_path / "d"))
    monkeypatch.setenv("LUCY_PORTA", "8200")
    monkeypatch.setenv("LUCY_LIMITE_MB", "20")
    monkeypatch.setenv("LUCY_LIMITE_TOTALE_MB", "4000")
    monkeypatch.setenv("LUCY_OPERATORI", str(ops))
    monkeypatch.setenv("LUCY_HOST_AMMESSI", "pgx1.local, 192.168.1.5")
    i = Impostazioni.da_ambiente()
    assert i.dati == tmp_path / "d" and i.porta == 8200 and i.limite_mb == 20
    assert i.limite_totale_mb == 4000
    assert i.operatori == [Operatore("m", "Marco", "MG")]
    assert i.host_ammessi == ["pgx1.local", "192.168.1.5"]


def test_impostazioni_predefinite(monkeypatch):
    for v in ("LUCY_DATI", "LUCY_PORTA", "LUCY_LIMITE_MB", "LUCY_LIMITE_TOTALE_MB", "LUCY_OPERATORI", "LUCY_HOST_AMMESSI"):
        monkeypatch.delenv(v, raising=False)
    i = Impostazioni.da_ambiente()
    assert i.dati == Path("dati-pagina") and i.host == "127.0.0.1" and i.porta == 8100 and i.limite_mb == 500
    assert i.limite_totale_mb == 2000
    assert [o.sigla for o in i.operatori] == ["O1", "O2"] and i.host_ammessi == []


# --- caricamento e coda ------------------------------------------------------------------

def test_carica_e_analizza(client, pdf_buono, imp):
    entra(client, "op1")
    r = carica(client, ("Rossi/buono.pdf", pdf_buono))
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["consegna"]["nome"] == "Rossi" and d["consegna"]["operatore"] == "op1"
    assert d["rifiutati"] == []
    f = d["accettati"][0]
    assert f["nome"] == "buono.pdf"
    assert (cartella_consegna(imp.dati, d["consegna"]["id"]) / "originali" / "buono.pdf").read_bytes() == pdf_buono
    g = aspetta_stato(client, f["id"], "pronto")
    assert g["miniatura"]
    coda = client.get("/api/coda").json()
    assert [k["id"] for k in coda["consegne"]] == [d["consegna"]["id"]]
    assert coda["ultimo_evento"] >= 4  # consegna, file, in elaborazione, pronto


def test_carica_misto(client, pdf_buono, imp):
    entra(client, "op1")
    grande = b"%PDF-1.7\n" + b"0" * (1024 * 1024 + 10)
    r = client.post("/api/consegne",
                    files=[("file", ("buono.pdf", pdf_buono, "application/pdf")),
                           ("file", ("note.txt", b"ciao", "text/plain")),
                           ("file", ("grande.pdf", grande, "application/pdf"))],
                    data={"percorso": ["buono.pdf", "note.txt", "grande.pdf"]})
    assert r.status_code == 201, r.text
    d = r.json()
    assert [f["nome"] for f in d["accettati"]] == ["buono.pdf"]
    assert d["rifiutati"] == [{"nome": "note.txt", "motivo": "non è un PDF"},
                              {"nome": "grande.pdf", "motivo": "supera il limite di 1 MB"}]
    assert d["consegna"]["nome"].startswith("Consegna ")
    assert not list(imp.dati.rglob("grande*.pdf"))
    assert [f["nome"] for f in client.get("/api/coda").json()["file"]] == ["buono.pdf"]


def test_nessun_file_accettato_400(client, imp):
    entra(client, "op1")
    r = client.post("/api/consegne", files=[("file", ("note.txt", b"ciao", "text/plain"))],
                    data={"percorso": ["note.txt"]})
    assert r.status_code == 400
    assert r.json()["errore"] and r.json()["rifiutati"] == [{"nome": "note.txt", "motivo": "non è un PDF"}]
    assert client.get("/api/coda").json()["consegne"] == []  # nessuna consegna vuota


def test_carica_senza_operatore_401(client, pdf_buono):
    assert carica(client, ("buono.pdf", pdf_buono)).status_code == 401


def test_stessi_nomi_nella_consegna(client, pdf_buono, imp):
    entra(client, "op1")
    d = carica(client, ("Rossi/a/buono.pdf", pdf_buono), ("Rossi/b/buono.pdf", pdf_buono)).json()
    assert [f["nome"] for f in d["accettati"]] == ["buono.pdf", "buono-2.pdf"]


@pytest.mark.parametrize("percorso", ["../x.pdf", "a\x00b/x.pdf", "..\\x.pdf", "c:d/x.pdf"])
def test_nome_consegna_pulito_e_cartella_dall_id(client, pdf_buono, imp, percorso):
    entra(client, "op1")
    r = carica(client, (percorso, pdf_buono))
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["consegna"]["nome"].startswith("Consegna ")
    assert d["accettati"][0]["nome"] == "x.pdf"
    assert (cartella_consegna(imp.dati, d["consegna"]["id"]) / "originali" / "x.pdf").is_file()
    assert [p.name for p in imp.dati.rglob("x.pdf")] == ["x.pdf"]
    assert not (imp.dati.parent / "x.pdf").exists()


def test_caricamento_interrotto_non_lascia_parziali(client, pdf_buono, imp, monkeypatch):
    import lucy.pagina.server as server

    vero = server.salva_a_flusso

    async def salva(sorgente, destinazione, limite):
        if sorgente.filename == "rotto.pdf":
            destinazione.write_bytes(b"%PDF-1.7 a meta")
            raise OSError("disco pieno")
        return await vero(sorgente, destinazione, limite)

    monkeypatch.setattr(server, "salva_a_flusso", salva)
    entra(client, "op1")
    d = carica(client, ("buono.pdf", pdf_buono), ("rotto.pdf", pdf_buono)).json()
    assert [f["nome"] for f in d["accettati"]] == ["buono.pdf"]
    assert d["rifiutati"] == [{"nome": "rotto.pdf", "motivo": "caricamento non riuscito"}]
    assert not list(imp.dati.rglob("rotto*"))
    assert [f["nome"] for f in client.get("/api/coda").json()["file"]] == ["buono.pdf"]


@pytest.mark.parametrize("passa_prima", [False, True])
def test_accoda_fallito_va_in_errore_tecnico(client, app, pdf_buono, passa_prima):
    lavori = app.state.lavori
    coda = app.state.coda

    def accoda_rotto(file_id):
        if passa_prima:
            coda.passa(file_id, "in_elaborazione")
        raise RuntimeError("motore non disponibile")

    lavori.accoda = accoda_rotto
    entra(client, "op1")
    d = carica(client, ("buono.pdf", pdf_buono)).json()
    f = client.get("/api/coda").json()["file"][0]
    assert f["id"] == d["accettati"][0]["id"]
    assert f["stato"] == "da_gestire" and f["voce"] == "errore_tecnico" and f["motivo"]


def test_responsabile_e_chi_carica(client, pdf_buono):
    entra(client, "op2")
    d = carica(client, ("buono.pdf", pdf_buono)).json()
    assert d["accettati"][0]["responsabile"] == "op2" and d["consegna"]["operatore"] == "op2"


# --- eventi ------------------------------------------------------------------------------

def test_eventi_recupero_last_event_id(client, pdf_buono):
    entra(client, "op1")
    d = carica(client, ("Rossi/buono.pdf", pdf_buono)).json()
    eventi = leggi_eventi(client, 2, headers={"Last-Event-ID": "1"})
    assert [e["id"] for e in eventi] == ["2", "3"]
    assert all(e["event"] == "coda" for e in eventi)
    dati = [json.loads(e["data"]) for e in eventi]
    assert dati[0]["tipo"] == "file" and dati[0]["dati"]["id"] == d["accettati"][0]["id"]
    assert dati[1]["dati"]["stato"] in ("in_elaborazione", "pronto")


def test_eventi_dopo_e_in_diretta(client, app, pdf_buono):
    entra(client, "op1")
    d = carica(client, ("buono.pdf", pdf_buono)).json()
    aspetta_stato(client, d["accettati"][0]["id"], "pronto")
    ultimo = client.get("/api/coda").json()["ultimo_evento"]
    # nessun evento perso o doppio: quelli dopo `ultimo` arrivano in diretta durante la lettura
    import threading

    def piu_tardi():
        time.sleep(0.5)
        app.state.coda.nuova_consegna("Tardi", "op1")

    threading.Thread(target=piu_tardi).start()
    eventi = leggi_eventi(client, 1, params={"dopo": ultimo})
    assert [int(e["id"]) for e in eventi] == [ultimo + 1]
    assert json.loads(eventi[0]["data"]) ["dati"]["nome"] == "Tardi"


# --- riprova, miniatura, scarica ---------------------------------------------------------

def test_riprova(client, pdf_buono):
    entra(client, "op1")
    d = carica(client, ("rotto.pdf", b"%PDF-1.7 rotto"), ("buono.pdf", pdf_buono)).json()
    rotto, buono = d["accettati"]
    g = aspetta_stato(client, rotto["id"], "da_gestire")
    assert g["voce"] == "errore_tecnico"
    r = client.post(f"/api/file/{rotto['id']}/riprova")
    assert r.status_code == 200, r.text
    aspetta_stato(client, rotto["id"], "da_gestire")
    aspetta_stato(client, buono["id"], "pronto")
    r = client.post(f"/api/file/{buono['id']}/riprova")
    assert r.status_code == 409 and r.json()["errore"]
    assert client.post("/api/file/nessuno/riprova").status_code == 404


def test_miniatura(client, pdf_buono):
    entra(client, "op1")
    f = carica(client, ("buono.pdf", pdf_buono)).json()["accettati"][0]
    aspetta_stato(client, f["id"], "pronto")
    r = client.get(f"/api/file/{f['id']}/miniatura")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"
    assert client.get("/api/file/nessuno/miniatura").status_code == 404


def test_scarica_passa_in_produzione(client, pdf_buono):
    entra(client, "op1")
    f = carica(client, ("Rossi/buono.pdf", pdf_buono)).json()["accettati"][0]
    aspetta_stato(client, f["id"], "pronto")
    r = client.get(f"/api/file/{f['id']}/scarica")
    assert r.status_code == 200 and r.content == pdf_buono
    assert r.headers["content-disposition"].startswith("attachment") and "buono.pdf" in r.headers["content-disposition"]
    g = aspetta_stato(client, f["id"], "in_produzione", timeout=1)
    assert g["stato"] == "in_produzione"
    assert client.get(f"/api/file/{f['id']}/scarica").status_code == 200  # si può riscaricare
    assert client.get("/api/file/nessuno/scarica").status_code == 404


# --- pagina ------------------------------------------------------------------------------

def test_interfaccia_non_compilata(imp, monkeypatch, tmp_path):
    import lucy.pagina.server as server

    monkeypatch.setattr(server, "INTERFACCIA", tmp_path / "manca")
    a = crea_app(imp, modello=FunctionModel(stream_function=_risposta_finta))
    with TestClient(a, base_url=BASE) as c:
        r = c.get("/")
    assert r.status_code == 200 and "Interfaccia non compilata: cd interfaccia && npm run build" in r.text


def test_interfaccia_compilata(imp, monkeypatch, tmp_path):
    import lucy.pagina.server as server

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<h1>pagina</h1>", encoding="utf-8")
    (dist / "assets" / "a.js").write_text("1", encoding="utf-8")
    monkeypatch.setattr(server, "INTERFACCIA", dist)
    a = crea_app(imp, modello=FunctionModel(stream_function=_risposta_finta))
    with TestClient(a, base_url=BASE) as c:
        assert "pagina" in c.get("/").text
        assert c.get("/assets/a.js").text == "1"
        assert c.get("/api/configurazione").status_code == 200


# --- avvio -------------------------------------------------------------------------------

def test_avvio(monkeypatch, tmp_path, capsys):
    import lucy.pagina.avvio as avvio

    visti = {}
    monkeypatch.setattr(avvio.uvicorn, "run", lambda app, host, port: visti.update(app=app, host=host, port=port))
    monkeypatch.delenv("LUCY_PORTA", raising=False)
    assert avvio.main(["--porta", "8123", "--dati", str(tmp_path / "d")]) == 0
    assert visti["host"] == "127.0.0.1" and visti["port"] == 8123
    assert visti["app"].state.impostazioni.dati == tmp_path / "d"
    assert "http://127.0.0.1:8123" in capsys.readouterr().out


# --- correzioni di sicurezza (giro 1) ----------------------------------------------------

@pytest.mark.parametrize("percorso", ["Rossi/a:b.pdf", "Rossi/c\x7fd.pdf"])
def test_nome_file_con_caratteri_vietati_rifiutato(client, pdf_buono, imp, percorso):
    entra(client, "op1")
    r = carica(client, (percorso, pdf_buono), ("Rossi/buono.pdf", pdf_buono))
    assert r.status_code == 201, r.text
    d = r.json()
    assert [f["nome"] for f in d["accettati"]] == ["buono.pdf"]
    assert d["rifiutati"] == [{"nome": percorso, "motivo": "nome di file non ammesso"}]
    originali = cartella_consegna(imp.dati, d["consegna"]["id"]) / "originali"
    assert [p.name for p in originali.iterdir()] == ["buono.pdf"]


def test_nome_che_uscirebbe_da_originali_rifiutato(client, pdf_buono, imp, monkeypatch):
    import lucy.pagina.server as server

    vero = server.nome_libero
    monkeypatch.setattr(server, "nome_libero",
                        lambda cartella, nome: "../fuori.pdf" if nome == "x.pdf" else vero(cartella, nome))
    entra(client, "op1")
    d = carica(client, ("x.pdf", pdf_buono), ("buono.pdf", pdf_buono)).json()
    assert [f["nome"] for f in d["accettati"]] == ["buono.pdf"]
    assert d["rifiutati"] == [{"nome": "x.pdf", "motivo": "nome di file non ammesso"}]
    assert not list(imp.dati.rglob("fuori.pdf"))


def _multipart(n: int, dimensione: int) -> tuple[bytes, str]:
    confine = "confine-di-prova"
    parti = []
    for i in range(n):
        parti.append(f'--{confine}\r\nContent-Disposition: form-data; name="percorso"\r\n\r\nf{i}.pdf\r\n'.encode())
        parti.append(f'--{confine}\r\nContent-Disposition: form-data; name="file"; filename="f{i}.pdf"\r\n'
                     f"Content-Type: application/pdf\r\n\r\n".encode() + b"%PDF" + b"0" * (dimensione - 4) + b"\r\n")
    parti.append(f"--{confine}--\r\n".encode())
    return b"".join(parti), f"multipart/form-data; boundary={confine}"


MB = 1024 * 1024


@pytest.fixture
def tetto_piccolo(app):
    app.state.impostazioni.limite_totale_mb = 2  # limite complessivo di 2 MB per caricamento
    return 2 * MB


def _nessuna_traccia(client, imp):
    assert client.get("/api/coda").json()["consegne"] == []
    assert not list((imp.dati / "arrivi").glob("*"))


def test_limite_totale_predefinito_413_senza_leggere_il_corpo(client, imp):
    assert imp.limite_totale_mb == 2000
    entra(client, "op1")
    letto = []

    def corpo():  # il server non deve chiederne nemmeno un pezzo
        letto.append(True)
        yield b"x"

    r = client.post("/api/consegne", content=corpo(),
                    headers={"Content-Type": "multipart/form-data; boundary=x", "Content-Length": str(2001 * MB)})
    assert r.status_code == 413
    assert r.json() == {"errore": "il caricamento supera il limite complessivo di 2000 MB: dividilo in più volte"}
    assert letto == []
    _nessuna_traccia(client, imp)


def test_corpo_dichiarato_troppo_grande_413(client, imp, tetto_piccolo):
    entra(client, "op1")
    corpo, tipo = _multipart(3, 900 * 1024)
    assert len(corpo) > tetto_piccolo
    r = client.post("/api/consegne", content=corpo, headers={"Content-Type": tipo})
    assert r.status_code == 413 and "2 MB" in r.json()["errore"]
    _nessuna_traccia(client, imp)


def test_corpo_senza_content_length_troppo_grande_413(client, imp, tetto_piccolo):
    entra(client, "op1")
    corpo, tipo = _multipart(3, 900 * 1024)

    def a_pezzi():  # trasferimento a blocchi: nessun Content-Length
        for i in range(0, len(corpo), 64 * 1024):
            yield corpo[i:i + 64 * 1024]

    r = client.post("/api/consegne", content=a_pezzi(), headers={"Content-Type": tipo})
    assert r.status_code == 413 and "2 MB" in r.json()["errore"]
    _nessuna_traccia(client, imp)


def test_content_length_falso_413(client, imp, tetto_piccolo):
    entra(client, "op1")
    corpo, tipo = _multipart(3, 900 * 1024)
    r = client.post("/api/consegne", content=corpo, headers={"Content-Type": tipo, "Content-Length": "1000"})
    assert r.status_code == 413 and "2 MB" in r.json()["errore"]
    _nessuna_traccia(client, imp)


def test_sotto_il_limite_totale_si_carica(client, tetto_piccolo):
    entra(client, "op1")
    corpo, tipo = _multipart(2, 900 * 1024)
    assert len(corpo) < tetto_piccolo
    r = client.post("/api/consegne", content=corpo, headers={"Content-Type": tipo})
    assert r.status_code == 201 and len(r.json()["accettati"]) == 2


def test_disco_pieno_507(client, imp, monkeypatch):
    import lucy.pagina.server as server

    monkeypatch.setattr(server, "spazio_libero", lambda cartella: server.RISERVA_DISCO + 100 * 1024)
    entra(client, "op1")
    corpo, tipo = _multipart(1, 200 * 1024)  # più dei 100 KiB liberi oltre la riserva
    r = client.post("/api/consegne", content=corpo, headers={"Content-Type": tipo})
    assert r.status_code == 507 and r.json()["errore"].startswith("spazio su disco insufficiente")

    def a_pezzi():  # senza Content-Length conta il caso peggiore: il limite complessivo
        yield _multipart(1, 10 * 1024)[0]

    r = client.post("/api/consegne", content=a_pezzi(), headers={"Content-Type": tipo})
    assert r.status_code == 507
    _nessuna_traccia(client, imp)
    # con spazio sufficiente lo stesso caricamento piccolo passa
    monkeypatch.setattr(server, "spazio_libero", lambda cartella: server.RISERVA_DISCO + 3000 * MB)
    r = client.post("/api/consegne", content=corpo, headers={"Content-Type": tipo})
    assert r.status_code == 201


# --- ondata di correzioni dopo la revisione finale --------------------------------------

def test_esci_cancella_il_cookie(client):
    entra(client, "op1")
    assert client.get("/api/io").status_code == 200
    r = client.delete("/api/io")
    assert r.status_code == 200
    assert "operatore=" in r.headers["set-cookie"].lower() and "max-age=0" in r.headers["set-cookie"].lower()
    assert client.get("/api/io").status_code == 401


def test_esci_controlla_host_e_origin(client):
    entra(client, "op1")
    r = client.delete("/api/io", headers={"Origin": "http://evil.example"})
    assert r.status_code == 403
    assert client.get("/api/io").status_code == 200  # il cookie è ancora valido
    r = client.delete("/api/io", headers={"Host": "evil.example"})
    assert r.status_code == 403


def test_riprova_con_invio_fallito_errore_tecnico_e_500(client, app, pdf_buono):
    entra(client, "op1")
    d = carica(client, ("rotto.pdf", b"%PDF-1.7 rotto")).json()
    rotto = d["accettati"][0]
    aspetta_stato(client, rotto["id"], "da_gestire")

    def accoda_rotto(file_id):
        app.state.coda.passa(file_id, "in_elaborazione")
        raise RuntimeError("motore non disponibile")

    app.state.lavori.accoda = accoda_rotto
    r = client.post(f"/api/file/{rotto['id']}/riprova")
    assert r.status_code == 500 and r.json() == {"errore": "analisi non avviata"}
    f = next(x for x in client.get("/api/coda").json()["file"] if x["id"] == rotto["id"])
    assert f["stato"] == "da_gestire" and f["voce"] == "errore_tecnico" and "analisi non avviata" in f["motivo"]


def test_eventi_last_event_id_troppo_alto_riparti(client, pdf_buono):
    entra(client, "op1")
    carica(client, ("buono.pdf", pdf_buono))
    ultimo = client.get("/api/coda").json()["ultimo_evento"]
    with client.stream("GET", "/api/eventi", headers={"Last-Event-ID": str(ultimo + 50)}) as r:
        assert r.status_code == 200
        corpo = "".join(r.iter_text())
    assert "event: riparti" in corpo and "event: coda" not in corpo
    # un id uguale all'ultimo non è un riavvio: nessun «riparti»
    eventi = leggi_eventi(client, 1, headers={"Last-Event-ID": str(ultimo - 1)})
    assert [int(e["id"]) for e in eventi] == [ultimo]
