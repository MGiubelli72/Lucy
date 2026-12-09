import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.function import FunctionModel

from lucy.pagina.impostazioni import Impostazioni
from lucy.pagina.server import crea_app


async def _finta(messaggi, info):
    yield "ciao"


@pytest.fixture
def client(tmp_path, ricette):
    imp = Impostazioni(dati=tmp_path / "dati", ricette=ricette, host_ammessi=["pgx1.local"])
    with TestClient(crea_app(imp, modello=FunctionModel(stream_function=_finta)),
                    base_url="http://127.0.0.1:8100") as c:
        yield c


def test_get_normale_200(client):
    assert client.get("/api/configurazione").status_code == 200
    assert client.get("/api/configurazione", headers={"Host": "localhost:8100"}).status_code == 200
    assert client.get("/api/configurazione", headers={"Host": "pgx1.local:8100"}).status_code == 200


def test_host_estraneo_403(client):
    r = client.get("/api/configurazione", headers={"Host": "evil.example:8100"})
    assert r.status_code == 403 and r.json()["errore"]
    assert client.get("/", headers={"Host": "evil.example:8100"}).status_code == 403
    # porta diversa: non ammesso
    assert client.get("/api/configurazione", headers={"Host": "127.0.0.1:9999"}).status_code == 403


def test_origin_estranea_403(client):
    r = client.post("/api/operatore", json={"id": "op1"}, headers={"Origin": "http://evil.example"})
    assert r.status_code == 403 and r.json()["errore"]
    r = client.post("/api/operatore", json={"id": "op1"}, headers={"Origin": "http://127.0.0.1:8100"})
    assert r.status_code == 200
    r = client.post("/api/operatore", json={"id": "op1"}, headers={"Origin": "https://127.0.0.1:8100"})
    assert r.status_code == 403


def test_json_come_testo_403(client):
    r = client.post("/api/operatore", content=b'{"id": "op1"}', headers={"Content-Type": "text/plain"})
    assert r.status_code == 403 and r.json()["errore"]
    r = client.post("/api/operatore", content=b"id=op1",
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert r.status_code == 403


def test_post_senza_corpo_ammesso(client):
    client.post("/api/operatore", json={"id": "op1"})
    assert client.post("/api/file/nessuno/riprova").status_code == 404
