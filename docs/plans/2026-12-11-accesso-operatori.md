# Accesso degli operatori dalla rete — piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Obiettivo:** gli operatori aprono Lucy dai loro PC con `https://192.168.1.37:8444` ed entrano con nome utente e
password; la pagina riparte da sola all'accensione della PGX.

**Architettura:** utenti in un file JSON (hash `scrypt`), gestiti dal comando `lucy-utenti`; sessioni salvate sul
server (`<dati>/sessioni.json`, token salvati come hash), cookie `HttpOnly`/`SameSite=Strict`. Ogni API passa da
`chi(request)`, che ora legge la sessione. Il Caddy esistente sulla PGX inoltra la porta 8444 a 127.0.0.1:8100;
un servizio systemd avvia la pagina.

**Tecnologie:** Python 3.13 (libreria standard: `hashlib.scrypt`, `secrets`, `hmac`, `getpass`), FastAPI,
React + TypeScript (vitest, Playwright), Caddy 2 (già sulla PGX), systemd.

**Spec:** `docs/specs/2026-12-11-accesso-operatori-design.md`

## Vincoli globali

- Lingua: italiano in codice, messaggi, commenti e commit, come nel resto del progetto.
- Nessuna dipendenza nuova, né Python né npm.
- Password mai in chiaro: non nel file, non nei log, non come argomento di comando, non in chat, non nel repository.
- Sessione: **12 ore fisse** dall'accesso (`sessione_secondi = 43200`), senza uscita per inattività.
- Messaggio di accesso sbagliato, sempre uguale: **«nome utente o password errati»**.
- Dopo **5** errori di fila per lo stesso nome utente: pausa crescente, cioè 2^(n−5) s con tetto 300 s, solo in
  memoria. Risposta 429 «troppi tentativi: riprova tra N secondi».
- Senza sessione valida: 401. Restano libere solo la pagina statica, `GET /api/configurazione` (solo i nomi
  mostrati, **senza** l'elenco degli operatori) e `POST /api/accesso`.
- Lucy resta su 127.0.0.1:8100. Dalla rete si passa solo da Caddy su 8444.
- Nessun dato di clienti nei file di prova.
- Il motore (`~/Desktop/AI prefiight`) non si tocca.
- Prima di cominciare: il ramo `harness-2` è unito in `main`. Questo lavoro si fa su un ramo nuovo
  `accesso-operatori` da `main`.

## Punti da controllare in revisione

1. **Sessione scaduta a pagina aperta:** un operatore lascia la pagina aperta per più di 12 ore e poi scrive in
   chat. Atteso: torna all'accesso con un avviso, senza un errore generico in chat. → test in Task 4
   (`401 da una chiamata qualunque riporta all'accesso`).
2. **Utente disattivato o password cambiata mentre è dentro:** atteso che la sessione smetta di valere alla
   chiamata successiva, senza riavviare il server. → test in Task 2 (`disattivato_perde_la_sessione`,
   `password_cambiata_chiude_le_sessioni_precedenti`).
3. **Nome utente scritto con maiuscole o spazi** («Marco », «MARCO»): atteso che entri come `marco`. → test in
   Task 2 (`nome_normalizzato`).
4. **Riavvio del server con operatori dentro:** atteso che restino dentro. → test in Task 2
   (`sessioni_sopravvivono_al_riavvio`).
5. **Flusso SSE e scaricamento senza sessione**, per esempio da un link copiato in un altro browser: atteso 401,
   non il file. → test in Task 2 (`ogni_api_senza_sessione_401`).

---

### Task 1: Utenti, password e comando `lucy-utenti`

**File:**
- Crea: `src/lucy/pagina/utenti.py`
- Modifica: `pyproject.toml` (script `lucy-utenti = "lucy.pagina.utenti:main"`)
- Test: `tests/pagina/test_utenti.py`

**Interfacce:**
- Produce:
  - `hash_password(password: str) -> str`: formato `scrypt$16384$8$1$<sale b64>$<hash b64>`, sale di 16 byte
    da `secrets`, `dklen=32`.
  - `verifica_password(password: str, codificato: str) -> bool`: confronto con `hmac.compare_digest`; con un
    formato non valido restituisce False.
  - `normalizza_nome(nome: str) -> str`: `strip().lower()`.
  - `NOME_VALIDO = re.compile(r"[a-z0-9._-]{1,32}")`.
  - `@dataclass(frozen=True) class Utente`:
    - campi `id: str`, `nome: str`, `sigla: str`, `ruolo: str`, `attivo: bool`, `password: str`,
      `password_cambiata: float`;
    - `ruolo` vale `"operatore"` o `"amministratore"`;
    - `password_cambiata` è un timestamp Unix;
    - `operatore() -> Operatore`;
    - `to_dict_pubblico() -> dict`, con `id`, `nome`, `sigla`, `ruolo` e senza password.
  - `class Utenti(percorso: Path)`:
    - `utente(id: str) -> Utente | None`;
    - `attivi() -> list[Utente]`;
    - `accedi(nome: str, password: str) -> Utente | None`;
    - `aggiungi(id, nome, sigla, ruolo, password) -> Utente`;
    - `cambia_password(id, password) -> None`;
    - `imposta_attivo(id, attivo: bool) -> None`;
    - `elenco() -> list[Utente]`.

    Legge il file quando cambia il suo `mtime_ns`, così i cambi fatti dal comando valgono subito nel server.
    Scrive in modo atomico (file temporaneo, `os.replace`, `chmod 600`). Formato del file:
    `{"utenti": [ {...}, ... ]}`. File assente = nessun utente. `accedi` calcola comunque uno scrypt quando il
    nome non esiste, così il tempo di risposta non rivela se l'utente c'è. Restituisce None se l'utente è
    disattivato.
  - `percorso_utenti() -> Path`: `LUCY_UTENTI`, altrimenti `Path(LUCY_DATI or "dati-pagina") / "utenti.json"`.
  - `main(argv: list[str] | None = None) -> int`:
    - sottocomandi `aggiungi ID --nome N --sigla S [--amministratore]`, `password ID`, `disattiva ID`,
      `riattiva ID` ed `elenco`;
    - opzione globale `--file PATH`;
    - la password si chiede con `getpass` due volte, e le due volte devono coincidere;
    - con `--password-stdin` si legge una riga da stdin: serve solo per Playwright e i test;
    - password di almeno 8 caratteri;
    - uscita 0 se tutto va bene, 1 con un messaggio chiaro su stderr se no (id già presente, id non valido,
      utente inesistente).
- Usa: `Operatore` da `lucy.pagina.impostazioni`.

- [ ] **Step 1: Scrivere i test che falliscono**

```python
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
```

- [ ] **Step 2: Eseguire i test e verificare che falliscano**

Comando: `uv run pytest tests/pagina/test_utenti.py -v`
Atteso: FAIL (`ModuleNotFoundError: lucy.pagina.utenti`).

- [ ] **Step 3: Implementare `utenti.py` e lo script in `pyproject.toml`** secondo le interfacce sopra.

- [ ] **Step 4: Eseguire i test e verificare che passino**

Comando: `uv run pytest tests/pagina/test_utenti.py -v && uv run python scripts/verifica_licenze.py`
Atteso: tutti PASS, licenze ok.

- [ ] **Step 5: Commit** — `feat(accesso): utenti con password scrypt e comando lucy-utenti`

---

### Task 2: Sessioni e accesso nel server

**File:**
- Crea: `src/lucy/pagina/sessioni.py`
- Modifica:
  - `src/lucy/pagina/impostazioni.py`: togliere `operatori`, `operatore()`, `LUCY_OPERATORI` e
    `_leggi_operatori`; aggiungere `utenti: Path` (da `percorso_utenti()`) e `sessione_secondi: int = 43200`;
  - `src/lucy/pagina/server.py`: `chi`, rotte di accesso, `/api/io` e `/api/configurazione`;
  - `src/lucy/pagina/avvio.py`: avviso se non ci sono utenti.
- Test:
  - crea `tests/pagina/test_accesso.py`;
  - aggiorna `tests/pagina/test_server.py`, `tests/pagina/test_chat.py`, `tests/pagina/test_sicurezza.py` e
    `tests/test_correzioni.py` (al posto di `imp.operatori[i]` si costruisce `Operatore("op1", "Operatore 1", "O1")`).

**Interfacce:**
- Usa: `Utenti` e `Utente` (Task 1).
- Produce:
  - `class Sessioni(percorso: Path, durata: int, adesso: Callable[[], float] = time.time)`:
    - `crea(utente_id: str) -> str`: token `secrets.token_urlsafe(32)`. Nel file si salva solo
      `sha256(token)` con `utente`, `creata` e `scade`. Scrittura atomica, `chmod 600`;
    - `leggi(token: str | None) -> tuple[str, float] | None`: restituisce `(utente_id, creata)` se la sessione
      non è scaduta;
    - `chiudi(token: str | None) -> None`;
    - un `threading.Lock` protegge le operazioni; le sessioni scadute si tolgono in `crea`.
  - `class Tentativi(adesso=time.monotonic)`:
    - `attesa(nome: str) -> int`: secondi ancora da aspettare, 0 se si può provare;
    - `errore(nome)`;
    - `riuscito(nome)`;
    - regola dei Vincoli globali: dopo 5 errori, 2^(n−5) s con tetto 300 s.
  - `COOKIE = "sessione"` in `server.py`.
  - `POST /api/accesso` `{"nome", "password"}`:
    - 200 `{"operatore": {id, nome, sigla, ruolo}}` più il cookie. Il cookie ha `httponly=True`,
      `samesite="strict"`, `path="/"`, `max_age=sessione_secondi`, e `secure=True` quando
      `request.url.scheme == "https"`; uvicorn ricava lo schema da `X-Forwarded-Proto` mandato da Caddy su
      127.0.0.1;
    - 401 «nome utente o password errati»;
    - 429 «troppi tentativi: riprova tra N secondi».
  - `chi(request) -> Operatore`. Restituisce 401 «sessione scaduta o assente: accedi di nuovo» se:
    - la sessione manca o è scaduta;
    - l'utente non esiste o è disattivato;
    - `creata < utente.password_cambiata`.
  - `GET /api/io` → `{"operatore": {id, nome, sigla, ruolo}, "operatori": [{id, nome, sigla} di tutti gli utenti, anche disattivati]}`.
    I disattivati servono perché i file vecchi mostrano ancora la sigla di chi ne era responsabile.
  - `DELETE /api/io`: chiude la sessione sul server e cancella il cookie; risponde 200 anche senza sessione.
  - `GET /api/configurazione`: si tolgono `operatori`.
  - `POST /api/operatore`: si toglie.

- [ ] **Step 1: Scrivere i test che falliscono** (`tests/pagina/test_accesso.py`; fixture `imp` con
  `utenti=tmp_path/"utenti.json"` popolato con `Utenti(...).aggiungi("marco", "Marco", "MG", "operatore", "segreta-1")`
  e `("anna", "Anna", "AN", "amministratore", "segreta-2")`; helper `entra(client, nome, password)`)

```python
def test_accesso_giusto_e_io(client):
    r = client.post("/api/accesso", json={"nome": "Marco", "password": "segreta-1"})
    assert r.status_code == 200 and r.json()["operatore"] == {"id": "marco", "nome": "Marco", "sigla": "MG", "ruolo": "operatore"}
    assert "httponly" in r.headers["set-cookie"].lower() and "samesite=strict" in r.headers["set-cookie"].lower()
    io = client.get("/api/io").json()
    assert io["operatore"]["id"] == "marco" and {o["id"] for o in io["operatori"]} == {"marco", "anna"}
    assert "password" not in json.dumps(io)

def test_accesso_sbagliato_stesso_messaggio(client):
    a = client.post("/api/accesso", json={"nome": "marco", "password": "no"})
    b = client.post("/api/accesso", json={"nome": "nessuno", "password": "no"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"errore": "nome utente o password errati"}

def test_pausa_dopo_cinque_errori(client):
    for _ in range(5):
        assert client.post("/api/accesso", json={"nome": "marco", "password": "no"}).status_code == 401
    r = client.post("/api/accesso", json={"nome": "marco", "password": "segreta-1"})
    assert r.status_code == 429 and "riprova tra" in r.json()["errore"]
    assert client.post("/api/accesso", json={"nome": "anna", "password": "segreta-2"}).status_code == 200

@pytest.mark.parametrize("metodo,percorso", [
    ("GET", "/api/io"), ("GET", "/api/coda"), ("GET", "/api/eventi"), ("POST", "/api/chat"),
    ("POST", "/api/chat/ferma"), ("POST", "/api/consegne"), ("GET", "/api/file/x/scarica"),
    ("GET", "/api/file/x/miniatura"), ("POST", "/api/file/x/riprova"),
    ("GET", "/api/consegne/x/immagini/a.png")])
def test_ogni_api_senza_sessione_401(client, metodo, percorso):
    assert client.request(metodo, percorso, json={} if metodo == "POST" else None).status_code == 401

def test_configurazione_senza_operatori(client):
    assert "operatori" not in client.get("/api/configurazione").json()

def test_esci_chiude_la_sessione_sul_server(client):
    entra(client, "marco", "segreta-1"); token = client.cookies.get("sessione")
    assert client.delete("/api/io").status_code == 200
    client.cookies.set("sessione", token)            # il vecchio cookie non vale più
    assert client.get("/api/io").status_code == 401

def test_sessione_scade_dopo_12_ore(tmp_path):
    t = [1000.0]; s = Sessioni(tmp_path / "s.json", 43200, adesso=lambda: t[0])
    tok = s.crea("marco"); t[0] += 43199; assert s.leggi(tok)[0] == "marco"
    t[0] += 2; assert s.leggi(tok) is None

def test_sessioni_sopravvivono_al_riavvio(tmp_path):
    tok = Sessioni(tmp_path / "s.json", 43200).crea("marco")
    assert Sessioni(tmp_path / "s.json", 43200).leggi(tok)[0] == "marco"
    assert tok not in (tmp_path / "s.json").read_text()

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
        r = c.post("/api/accesso", json={"nome": "marco", "password": "segreta-1"}, headers={"Origin": "https://127.0.0.1:8100"})
        assert "secure" in r.headers["set-cookie"].lower()
```

- [ ] **Step 2: Eseguire i test e verificare che falliscano**

Comando: `uv run pytest tests/pagina/test_accesso.py -v`
Atteso: FAIL (manca `/api/accesso`).

- [ ] **Step 3: Implementare `sessioni.py` e le modifiche a `impostazioni.py`, `server.py` e `avvio.py`.**
  `avvio.py` scrive «Nessun utente: creane uno con lucy-utenti aggiungi» se `Utenti(imp.utenti).elenco()` è vuoto,
  e parte comunque. In `test_server.py` e `test_sicurezza.py`:
  - l'helper `entra` usa `/api/accesso`, con un utente creato nella fixture;
  - i test di `LUCY_OPERATORI` diventano test di `LUCY_UTENTI`, letto in `Impostazioni.da_ambiente`.

- [ ] **Step 4: Eseguire tutti i test e verificare che passino**

Comando: `uv run pytest -q`
Atteso: tutti PASS (circa 393 + i nuovi).

- [ ] **Step 5: Commit** — `feat(accesso): sessioni sul server, accesso con password e API protette`

---

### Task 3: `Host` e `Origin` dietro Caddy

**File:**
- Modifica: `src/lucy/pagina/sicurezza.py`
- Test: `tests/pagina/test_sicurezza.py`

**Interfacce:**
- `host_ammessi(imp) -> set[str]`:
  - una voce di `imp.host_ammessi` che contiene `:` resta così com'è (per esempio `192.168.1.37:8444`);
  - una voce senza porta prende `imp.porta`, come oggi;
  - `127.0.0.1`, `localhost` e `imp.host` restano con `imp.porta`.
- `controlla`: si accetta `Origin` con `http://` o `https://`, e la parte dopo lo schema deve stare in
  `host_ammessi`.

- [ ] **Step 1: Scrivere i test che falliscono** (fixture `host_ammessi=["pgx1.local", "192.168.1.37:8444"]`)

```python
def test_host_con_porta_esplicita(client):
    assert client.get("/api/configurazione", headers={"Host": "192.168.1.37:8444"}).status_code == 200
    assert client.get("/api/configurazione", headers={"Host": "192.168.1.37:8100"}).status_code == 403
    assert client.get("/api/configurazione", headers={"Host": "pgx1.local:8100"}).status_code == 200

def test_origin_https_ammessa_se_host_ammesso(client):
    h = {"Host": "192.168.1.37:8444"}
    corpo = {"nome": "marco", "password": "segreta-1"}
    assert client.post("/api/accesso", json=corpo, headers={**h, "Origin": "https://192.168.1.37:8444"}).status_code == 200
    assert client.post("/api/accesso", json=corpo, headers={**h, "Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/accesso", json=corpo, headers={**h, "Origin": "ftp://192.168.1.37:8444"}).status_code == 403
```

Il test `test_origin_estranea_403` esistente cambia: con `https://127.0.0.1:8100` ora si ottiene 200.

- [ ] **Step 2: Eseguire i test e verificare che falliscano** — `uv run pytest tests/pagina/test_sicurezza.py -v`:
  FAIL sui due test nuovi.

- [ ] **Step 3: Implementare in `sicurezza.py`.**

- [ ] **Step 4: Eseguire i test e verificare che passino** — `uv run pytest -q`: tutti PASS.

- [ ] **Step 5: Commit** — `feat(accesso): Host con porta esplicita e Origin https per l'accesso tramite Caddy`

---

### Task 4: Pagina di accesso nell'interfaccia

**File:**
- Crea: `interfaccia/src/componenti/Accesso.tsx`
- Crea: `interfaccia/src/componenti/Accesso.test.tsx`
- Elimina: `interfaccia/src/componenti/SceltaOperatore.tsx`
- Modifica: `interfaccia/src/api.ts`, `interfaccia/src/App.tsx`, `interfaccia/src/App.test.tsx`,
  `interfaccia/src/stile.css` (riusare le classi di `.scelta-operatore`, rinominate in `.accesso`)

**Interfacce:**
- Usa: `POST /api/accesso`, `GET /api/io` e `DELETE /api/io` (Task 2).
- Produce, in `api.ts`:
  - `Operatore` riceve `ruolo?: 'operatore' | 'amministratore'`;
  - `Configurazione` perde `operatori`;
  - `io(): Promise<{ operatore: Operatore; operatori: Operatore[] } | null>`;
  - `accedi(nome: string, password: string): Promise<Operatore>`, che lancia `ErroreApi`;
  - `suSessioneScaduta(fn: (() => void) | null): void`: `chiama` lo invoca a ogni 401, tranne per
    `/api/accesso` e `/api/io`, che gestiscono il 401 da sé. Anche `inviaMessaggio`, che usa `fetch`
    direttamente, lo invoca quando riceve un 401;
  - `scegliOperatore` si toglie.
- `Accesso({ config, onEntrato, avviso }: { config: Configurazione; onEntrato: (o: Operatore) => void; avviso?: string | null })`:
  - campi etichettati «Nome utente» (`autocomplete="username"`) e «Password» (`type="password"`,
    `autocomplete="current-password"`), pulsante «Entra»;
  - errore del server in `role="alert"`;
  - pulsante disattivato mentre la richiesta è in corso.
- `App`:
  - `operatori` viene da `io()` e si passa a `ColonnaDestra`;
  - quando scatta `suSessioneScaduta`, l'operatore diventa `null` con l'avviso «La sessione è scaduta:
    accedi di nuovo.»;
  - si tiene la rilettura al ritorno in primo piano.

- [ ] **Step 1: Scrivere i test che falliscono**
  - `Accesso.test.tsx`:
    - con la password sbagliata compare «nome utente o password errati», con `accedi` simulata che lancia
      `ErroreApi(401, ...)`;
    - con quella giusta viene chiamato `onEntrato` con l'operatore;
    - «Entra» è disattivato durante la richiesta.
  - `App.test.tsx`, il vecchio test di Esci riscritto:
    - entra Anna, scrive in chat, poi Esci;
    - compare la pagina di accesso;
    - entra Bruno da quella pagina: la chat di Anna non c'è più.
  - `App.test.tsx`, test nuovo «401 da una chiamata qualunque riporta all'accesso»:
    - `inviaMessaggio` simulata invoca il callback registrato con `suSessioneScaduta`;
    - si vede «La sessione è scaduta: accedi di nuovo.» e il campo «Nome utente».

- [ ] **Step 2: Eseguire i test e verificare che falliscano** — `cd interfaccia && npx vitest run`: FAIL su
  `Accesso.test.tsx` e sui test di App.

- [ ] **Step 3: Implementare** `Accesso.tsx`, `api.ts` e `App.tsx`, ed eliminare `SceltaOperatore.tsx`.

- [ ] **Step 4: Eseguire i test e verificare che passino** — `npx vitest run && npm run build &&
  cd .. && uv run python scripts/verifica_licenze_interfaccia.py`: tutto PASS, build ok.

- [ ] **Step 5: Commit** — `feat(accesso): pagina di accesso con nome utente e password`

---

### Task 5: Prove nel browser e README

**File:**
- Modifica: `interfaccia/playwright.config.ts`, `interfaccia/e2e/pagina.spec.ts`, `README.md`

**Interfacce:** `lucy-utenti --password-stdin` (Task 1) e la pagina di accesso (Task 4).

- [ ] **Step 1: Aggiornare la configurazione di Playwright.** Nel `webServer.command`, prima di
  `lucy-pagina`, creare due utenti in `LUCY_UTENTI="${CARTELLA_PROVA}/utenti.json"`:
  - `op1` «Operatore 1» O1, password `prova-uno-1`;
  - `op2` «Operatore 2» O2, password `prova-due-2`.

  Si usa `printf 'prova-uno-1\n' | uv run --project .. python -m lucy.pagina.utenti --file ... aggiungi op1
  --nome "Operatore 1" --sigla O1 --password-stdin`.
- [ ] **Step 2: Aggiornare `entra(page, nome)` in `pagina.spec.ts`:** compila «Nome utente» e «Password»,
  preme «Entra», poi controlla `Operatore: <nome>` come oggi. Aggiungere il test `accesso: password sbagliata,
  poi entra ed esce`:
  - con la password sbagliata compare l'alert;
  - con quella giusta compare la testata;
  - con Esci torna «Nome utente».
- [ ] **Step 3: Eseguire** — `cd interfaccia && npx playwright test`: tutti PASS.
- [ ] **Step 4: Aggiornare il README.**
  - Nella tabella delle variabili si toglie `LUCY_OPERATORI` e si aggiungono:
    - `LUCY_UTENTI` (file degli utenti, predefinito `<LUCY_DATI>/utenti.json`);
    - `LUCY_HOST_AMMESSI` con porta esplicita (esempio `192.168.1.37:8444`).
  - Sezione nuova «Utenti e accesso»: i comandi di `lucy-utenti` e la durata di 12 ore.
- [ ] **Step 5: Commit** — `test(accesso): prove nel browser con l'accesso; README`

---

### Task 6: Messa in servizio sulla PGX

Si fa in sessione con l'utente: servono sudo, cioè la password che scrive l'utente nel Terminale, e le password
vere degli operatori, che le persone scrivono da sé. Nessuna password in chat.

**File:**
- Crea: `pgx/lucy-pagina.service`, `pgx/Caddyfile-lucy.txt` (il blocco da aggiungere), `pgx/README.md`
  (procedura)
- Sulla PGX: `~/lucy/pagina.sh`, `~/comfyui/caddy/Caddyfile`, `/etc/systemd/system/lucy-pagina.service`

**Contenuto deciso:**
- `lucy-pagina.service`:
  - `User=pgx-utente`, `ExecStart=/home/pgx-utente/lucy/pagina.sh`;
  - `After=network-online.target docker.service`, `Wants=network-online.target`;
  - `Restart=on-failure`, `RestartSec=5`, `WantedBy=multi-user.target`.
- `pagina.sh` aggiunge `LUCY_UTENTI=~/lucy/utenti.json` e
  `LUCY_HOST_AMMESSI=192.168.1.37:8444,thinkstationpgx-dc6a.local:8444`.
- Blocco Caddy, dopo quello di ComfyUI. Header di Caddy e opzioni globali restano come sono:

```
https://{$COMFY_HOST}:8444, https://{$COMFY_NOME}:8444 {
	tls internal
	reverse_proxy 127.0.0.1:8100 {
		flush_interval -1
		transport http {
			read_timeout 15m
		}
	}
}
```

- [ ] **Step 1:** Copiare il codice sulla PGX, come da diario:
  `git archive HEAD src scripts tests pyproject.toml uv.lock README.md interfaccia pgx | ssh pgx-lucy 'cd ~/lucy/Lucy && tar -x'`.
  Poi, sulla PGX: `npm run build` dell'interfaccia (se `npm` manca, costruire sul Mac e copiare `dist/`) e
  `pytest -q`. Atteso: tutti PASS.
- [ ] **Step 2:** Creare gli utenti veri. L'utente esegue nel Terminale `ssh -t pgx-lucy` e poi
  `~/lucy/.venv/bin/python -m lucy.pagina.utenti --file ~/lucy/utenti.json aggiungi ...`: le password le
  scrive lui. Controllo: `elenco` mostra gli utenti; il file ha i permessi `-rw-------`.
- [ ] **Step 3:** Fare una copia del Caddyfile (`Caddyfile.bak-2026-12-xx`), aggiungere il blocco e
  `./avvia-caddy.sh`. Controllo: ComfyUI risponde ancora su 8443 con la password; `curl -k
  https://192.168.1.37:8444/api/configurazione` risponde 200.
- [ ] **Step 4:** Installare il servizio (sudo, password scritta dall'utente):
  - copiare l'unità, poi `systemctl daemon-reload` e `systemctl enable --now lucy-pagina`;
  - prima fermare la pagina avviata a mano.

  Controllo: `systemctl status lucy-pagina` dice active; `ss -ltn` mostra 8100 solo su 127.0.0.1.
- [ ] **Step 5: Verifica dal PC Windows** (`ssh marco@192.168.1.24`, poi Chrome dell'utente):
  - `https://192.168.1.37:8444` mostra l'accesso, con il certificato fidato;
  - con la password sbagliata si resta fuori; con quella giusta si entra;
  - chat e caricamento di un PDF sintetico funzionano;
  - con Esci si torna all'accesso;
  - `curl http://192.168.1.37:8100` dal PC fallisce.
- [ ] **Step 6:** Riavviare la PGX. Controllo: la pagina riparte da sola e l'operatore rimasto dentro è ancora
  dentro.
- [ ] **Step 7:** Commit dei file `pgx/` e aggiornamento del diario. Commit: `chore(pgx): servizio della
  pagina e blocco Caddy per l'accesso dalla rete`.
