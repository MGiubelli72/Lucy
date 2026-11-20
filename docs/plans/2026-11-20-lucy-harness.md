# Harness di Lucy (strumenti, MCP, agente, batteria di prova) — piano di realizzazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Costruire, prima dell'arrivo dei PGX, la parte di Lucy che non dipende dall'interfaccia: gli strumenti sopra il motore, il server MCP, il nucleo dell'agente con la persona, una chat da terminale e una batteria di conversazioni di prova da lanciare su Qwen3.6 il giorno in cui il PGX è acceso.

**Architecture:** Progetto separato `~/Desktop/Lucy` (repository git proprio) con il pacchetto `lucy`, che usa il motore `preflight` come libreria tramite dipendenza a percorso (`~/Desktop/AI prefiight`); il motore non cambia in questo piano e resta leggero (MasterFLOW e il PC Windows non installano le dipendenze dell'agente). Gli strumenti sono **metodi tipizzati di una sola classe** `Strumenti`, legata a un fascicolo (cartella): Pydantic AI e il server MCP leggono firma e docstring degli stessi metodi, quindi la definizione è una sola. L'agente produce un flusso di eventi (testo, chiamata, risultato, immagine, fine) che la chat da terminale oggi e il server della chat domani (tappa 2) si limitano a leggere.

**Tech Stack:** Python ≥3.12, uv, `pydantic-ai-slim[openai,mcp]==2.71.*` (MIT), `mcp==2.3.*` (MIT; in 2.x il server si chiama `MCPServer` in `mcp.server.mcpserver`, non più `FastMCP`), modello con API compatibile OpenAI (LM Studio sul Mac, vLLM sul PGX), pytest.

**Spec:** `docs/specs/2026-11-16-chat-lucy-design.md` (§2, §6.2, §8 "messaggi visivi tramite strumenti", §10-bis "perimetro" e "ciclo dell'agente") e `docs/specs/2026-11-16-assistente-grafico-lucy-design.md` (§6.2 persona, §6.4, §6.8, §9-bis soglie della batteria).

## Global Constraints

- Tutto in italiano: messaggi, docstring degli strumenti, persona, report della batteria.
- **Nessuno strumento di terminale né di accesso a file arbitrari.** Gli strumenti accettano solo **nomi** di file del fascicolo; nessun percorso assoluto, nessun `..`, nessun separatore (`/`, `\`) nei nomi.
- **L'originale non si sovrascrive mai** (già garantito da `preflight.azioni.esecutore.applica`; i corretti vanno in `corretti/` del fascicolo).
- **Messaggi visivi solo su richiesta dell'operatore, nessuna eccezione** (spec chat §2): la regola sta nella persona ed è misurata dalla batteria.
- Modello raggiunto solo tramite URL configurabile compatibile OpenAI; **nessuna chiamata a servizi esterni**, nessuna telemetria (non usare Logfire né `instrument`).
- Licenze: solo dipendenze permissive; `scripts/verifica_licenze.py` deve passare anche nell'ambiente di `lucy`.
- Profilo del primo giorno: solo ricette **grande formato** già presenti in `ricette/`.
- Soglie della batteria (design Lucy §9-bis): **0 risultati inventati**, scelta corretta degli strumenti **≥ 90%**, inizio risposta **≤ 5 s** (mediana, messaggi semplici); in più, dalla spec chat: **0 immagini non richieste**.
- **Il repository del motore non si modifica in questo piano.** Se serve qualcosa dal motore che non è già pubblico, ci si ferma e si chiede.
- Dipendenza dal motore: `[tool.uv.sources] preflight = { path = "../AI prefiight", editable = true }`. Per il PGX (piano del passo 1) si fisserà un commit preciso del motore.
- Nessun file o test di Lucy importa dalla cartella `tests/` del motore: i PDF di prova Lucy li genera da sé.

## Review Focus

1. **Nome di file malevolo o sbagliato dal modello** (`../../etc/passwd`, `/Users/...`, `P04` senza estensione, maiuscole diverse): errore chiaro restituito al modello, mai un file fuori dal fascicolo. Test in Task 1 (`test_nome_non_ammesso`, `test_nome_quasi_giusto`).
2. **Profilo che richiede `formato_finito_mm` e l'operatore non l'ha detto:** lo strumento non deve inventarlo; restituisce un errore che dice al modello di chiederlo. Test in Task 2 (`test_analizza_senza_formato`), conversazione in Task 6 (`formato-mancante`).
3. **Errore di uno strumento durante la conversazione** (PDF illeggibile, azione inesistente): la conversazione continua, il modello riceve il messaggio d'errore e non c'è un'eccezione che chiude la chat. Test in Task 5 (`test_errore_strumento_non_rompe`).
4. **Modello non raggiungibile** (LM Studio spento, vLLM in avvio): la chat da terminale e la batteria dicono "modello non raggiungibile su <url>" e non stampano un traceback. Test in Task 5 (`test_modello_non_raggiungibile`).
5. **Analisi lunga di un file grande** (minuti): l'analisi gira fuori dall'event loop, così il flusso non si blocca; la batteria misura il tempo alla prima parola **prima** delle chiamate agli strumenti. Test in Task 5 (`test_strumento_sincrono_in_thread`).

---

## Struttura dei file

```
~/Desktop/Lucy/
  pyproject.toml                     # pacchetto lucy, dipendenze, comandi, pytest
  src/lucy/
    __init__.py
    fascicolo.py                     # Fascicolo: cartella, nomi sicuri, casi salvati
    riassunto.py                     # caso del motore -> riassunto compatto per il modello
    strumenti.py                     # classe Strumenti (unica definizione degli strumenti)
    immagini.py                      # ritagli, pagine, prima/dopo salvati in immagini/
    mcp_server.py                    # comando lucy-mcp
    persona.md                       # persona v1 (versionata)
    agente.py                        # Lucy: modello, eventi, conversazione
    chat_cli.py                      # comando lucy-chat
    prova/
      __init__.py
      formato.py                     # lettura dei casi della batteria
      controlli.py                   # controlli automatici di un turno
      esegui.py                      # comando lucy-prova + report
      pdf_sintetici.py               # piccoli PDF di prova (pikepdf), usati da test e batteria
      genera_fascicoli.py            # fascicoli della batteria
      casi/*.json                    # conversazioni di prova
      fascicoli/<nome>/originali/*.pdf  # generati e messi in commit (piccoli)
  tests/
    conftest.py                      # fixture con i PDF di pdf_sintetici
    test_fascicolo.py  test_riassunto.py  test_strumenti.py  test_immagini.py
    test_mcp.py  test_agente.py  test_chat_cli.py  test_prova.py
```

Comandi (da `~/Desktop/Lucy`): `uv run pytest`. Il motore si prova dalla sua cartella, come sempre.

---

### Task 1: Pacchetto `lucy`, fascicolo e riassunto del caso

**Files:**
- Create: `pyproject.toml`, `src/lucy/prova/__init__.py`, `src/lucy/prova/pdf_sintetici.py`, `src/lucy/__init__.py`, `src/lucy/fascicolo.py`, `src/lucy/riassunto.py`
- Test: `tests/conftest.py`, `tests/test_pdf_sintetici.py`, `tests/test_fascicolo.py`, `tests/test_riassunto.py`

**Interfaces:**
- Produces:
  - `class NomeNonValido(Exception)` (messaggio in italiano adatto al modello).
  - `class Fascicolo(radice: Path)`: crea `originali/`, `corretti/`, `immagini/`, `casi/` se mancano.
    - `nome -> str` (nome della cartella), `file() -> list[str]` (PDF in `originali/` e `corretti/`, ordinati, nomi senza cartella).
    - `percorso(nome: str) -> Path`: cerca prima in `originali/` poi in `corretti/`; solleva `NomeNonValido` per separatori, `..`, nomi assoluti, file assenti. Se il nome è assente ma esiste **un solo** file che coincide ignorando maiuscole o con `.pdf` aggiunto, il messaggio lo propone ("forse intendevi 'P04.pdf'?"), senza sceglierlo da solo.
    - `nuovo_corretto(nome: str, correzione: str) -> Path` → `corretti/<stem>_<correzione>.pdf`, con suffisso `-2`, `-3`… se esiste.
    - `salva_caso(nome_file: str, caso: dict) -> None`, `caso(nome_file: str) -> dict | None` (JSON in `casi/<nome_file>.json`, l'ultima analisi vince).
    - `cartella_immagini -> Path`.
  - `riassunto_caso(caso: dict, max_problemi: int = 20) -> dict` in `riassunto.py`:
    `{"file", "profilo", "stato", "esito", "dettaglio_esito", "problemi": [{"n", "gravita", "titolo", "messaggio", "pagina"}], "problemi_omessi", "controlli_superati": [str], "avvisi_motore": [str]}`. Riusa `preflight.report.voci.voci`, `esito`, `controlli_superati`. `n` parte da 1 ed è l'indice stabile usato da `mostra_dettaglio` (Task 3).

- [ ] **Step 1: Struttura del progetto e PDF di prova**

`pyproject.toml`: `name = "lucy"`, `requires-python = ">=3.12"`, dipendenze `preflight` (sorgente a percorso, vedi Global Constraints), `pydantic-ai-slim[openai,mcp]==2.71.*`, `mcp==2.3.*`, `pikepdf` e `Pillow` (dichiarate anche se arrivano già col motore); comandi `lucy-mcp = "lucy.mcp_server:main"`, `lucy-chat = "lucy.chat_cli:main"`, `lucy-prova = "lucy.prova.esegui:main"`; gruppo dev con `pytest`; `[tool.pytest.ini_options] testpaths = ["tests"]`, marker `modello` ("richiede un modello vero, LUCY_MODELLO_URL"), `addopts = "-m 'not modello'"`. Il build backend è `uv_build` come il motore.

`src/lucy/prova/pdf_sintetici.py` (pikepdf, nessun contenuto di clienti):
`pagina(path: Path, finito_mm: tuple[float, float], abbondanza_mm: float = 3.0, *, testo_nero_ricco: bool = False, immagine_ppi: int | None = None, tinta_taglio: str | None = None) -> Path`
— una pagina con TrimBox = formato finito e BleedBox/MediaBox allargati dell'abbondanza (0 = senza abbondanza); un rettangolo di colore fino al bordo dell'abbondanza; a richiesta una riga di testo in nero di registro `1 1 1 1 k`, un'immagine CMYK dimensionata per `immagine_ppi` effettivi, un tracciato di taglio in Separation con il nome dato. `test_pdf_sintetici.py` verifica con `run_job` e `grande_formato` che il motore veda ogni file come previsto (a posto; senza abbondanza; risoluzione bassa; tinta di taglio con il nome dato) prima di usarli altrove.

`conftest.py` offre la fixture `fascicolo(tmp_path)` con `buono.pdf` (abbondanza 3 mm) e `senza_abbondanza.pdf`, finito 500 × 700 mm (`W, H = 500, 700`).

Run: `uv sync && uv run python -c "import lucy, preflight"`
Expected: nessun errore.

- [ ] **Step 2: Test che falliscono**

```python
def test_cartelle_create(tmp_path):
    f = Fascicolo(tmp_path / "Rugiada")
    assert {p.name for p in f.radice.iterdir()} >= {"originali", "corretti", "immagini", "casi"}
    assert f.nome == "Rugiada"

def test_file_elenca_originali_e_corretti(fascicolo): ...   # ["buono.pdf", "senza_abbondanza.pdf"] + un corretto

@pytest.mark.parametrize("nome", ["../x.pdf", "/etc/passwd", "a/b.pdf", "a\\b.pdf", "..", ""])
def test_nome_non_ammesso(fascicolo, nome):
    with pytest.raises(NomeNonValido): fascicolo.percorso(nome)

def test_nome_quasi_giusto(fascicolo):
    with pytest.raises(NomeNonValido, match="forse intendevi 'buono.pdf'"): fascicolo.percorso("BUONO")

def test_link_simbolico_fuori_rifiutato(fascicolo, tmp_path): ...  # originali/x.pdf -> /tmp/altro.pdf: NomeNonValido

def test_nuovo_corretto_non_sovrascrive(fascicolo):
    a = fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100"); a.write_bytes(b"x")
    assert fascicolo.nuovo_corretto("buono.pdf", "testo_nero_k100").name == "buono_testo_nero_k100-2.pdf"

def test_caso_salvato_e_riletto(fascicolo): ...

def test_riassunto_senza_abbondanza(fascicolo):
    caso = run_job(fascicolo.percorso("senza_abbondanza.pdf"), load_recipe(RICETTE / "grande_formato.json"),
                   {"formato_finito_mm": {"larghezza": W, "altezza": H}}).to_dict()
    r = riassunto_caso(caso)
    assert r["stato"] == "in_attesa_decisione" and r["profilo"] == "grande_formato"
    assert any(p["n"] == 1 and p["pagina"] == 1 for p in r["problemi"])
    assert "abbondanza" in json.dumps(r).lower()

def test_riassunto_tronca(…): ...  # 25 voci finte, max_problemi=20 -> 20 problemi, problemi_omessi == 5
```

Run: `uv run pytest tests -v` → FAIL (moduli mancanti).

- [ ] **Step 3: Implementare `fascicolo.py` e `riassunto.py`** con le interfacce sopra. Per i link simbolici: `resolve()` e controllo `is_relative_to(radice.resolve())`.

- [ ] **Step 4:** `uv run pytest tests -v` → PASS. (Il motore si prova nella sua cartella, nel Task 7.)

- [ ] **Step 5: Commit** — `git add . && git commit -m "feat(lucy): pacchetto lucy, fascicolo e riassunto del caso"`

---

### Task 2: Strumenti di base (profili, analisi, correzioni)

**Files:**
- Create: `src/lucy/strumenti.py`
- Test: `tests/test_strumenti.py`

**Interfaces:**
- Consumes: `Fascicolo`, `NomeNonValido`, `riassunto_caso` (Task 1); `preflight.engine.run_job`, `preflight.recipe.load_recipe/parametri_richiesti`, `preflight.azioni.registry.tutte/get`, `preflight.azioni.esecutore.applica`, `AzioneError`.
- Produces:
  - `class StrumentoError(Exception)` — messaggio in italiano destinato al modello.
  - `class Strumenti(fascicolo: Fascicolo, ricette: Path)` con metodi pubblici (firma tipizzata + docstring in italiano: la docstring **è** la descrizione per il modello, la sezione `Args:` descrive i parametri):
    - `elenca_file() -> dict` → `{"fascicolo": nome, "file": [...]}`
    - `elenca_profili() -> dict` → `{"profili": [{"nome", "descrizione", "serve": [parametri richiesti]}]}`
    - `analizza(file: str, profilo: str, larghezza_mm: float | None = None, altezza_mm: float | None = None) -> dict` → salva il caso, restituisce `riassunto_caso`. Se il profilo richiede `formato_finito_mm` e manca uno dei due valori: `StrumentoError("serve il formato finito (larghezza e altezza in mm): chiedilo all'operatore, non indovinarlo")`.
    - `elenca_correzioni() -> dict` → `{"correzioni": [{"nome", "descrizione", "parametri": params_schema}]}`
    - `applica_correzione(file: str, correzione: str, parametri: dict | None = None) -> dict` → `RisultatoAzione.to_dict()` senza percorsi assoluti: `origine`/`destinazione` sostituiti dai **nomi** nel fascicolo; il nuovo file compare in `elenca_file()`.
  - `NOMI_STRUMENTI: tuple[str, ...]` — l'ordine con cui sono esposti (questo task: i cinque sopra; il Task 3 aggiunge i tre `mostra_*`).
  - `NomeNonValido` e `AzioneError` vengono convertiti in `StrumentoError` (un solo tipo d'errore verso l'esterno).

- [ ] **Step 1: Test che falliscono**

```python
def test_elenca_profili_grande_formato(strumenti):
    p = {x["nome"]: x for x in strumenti.elenca_profili()["profili"]}
    assert "formato_finito_mm" in p["grande_formato"]["serve"]

def test_analizza_salva_caso(strumenti, fascicolo):
    r = strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    assert r["file"] == "senza_abbondanza.pdf" and fascicolo.caso("senza_abbondanza.pdf") is not None

def test_analizza_senza_formato(strumenti):
    with pytest.raises(StrumentoError, match="chiedilo all'operatore"):
        strumenti.analizza("buono.pdf", "grande_formato")

def test_profilo_sconosciuto(strumenti):            # messaggio elenca i profili esistenti
    with pytest.raises(StrumentoError, match="grande_formato"): strumenti.analizza("buono.pdf", "editoria", W, H)

def test_applica_k100(strumenti, fascicolo_nero_ricco):
    r = strumenti.applica_correzione("nero_ricco.pdf", "testo_nero_k100")
    assert r["modifiche"] > 0 and r["destinazione"] == "nero_ricco_testo_nero_k100.pdf"
    assert "/" not in r["origine"] and "nero_ricco_testo_nero_k100.pdf" in strumenti.elenca_file()["file"]

def test_correzione_inesistente(strumenti):
    with pytest.raises(StrumentoError, match="rinomina_tinte_taglio"): strumenti.applica_correzione("buono.pdf", "elimina_sfondo")

def test_docstring_presenti():   # ogni nome in NOMI_STRUMENTI ha docstring con "Args:" se ha parametri
    ...
```

`fascicolo_nero_ricco`: `pagina(..., testo_nero_ricco=True)` con nome `nero_ricco.pdf`, aggiunto al conftest.

- [ ] **Step 2:** `uv run pytest tests/test_strumenti.py -v` → FAIL.
- [ ] **Step 3: Implementare `Strumenti`.** Le ricette si rileggono a ogni chiamata (come `preflight.server.app._ricette`), ignorando quelle non valide.
- [ ] **Step 4:** test → PASS.
- [ ] **Step 5: Commit** — `feat(lucy): strumenti di analisi e correzione sul fascicolo`

---

### Task 3: Strumenti visivi (dettaglio, pagina, prima/dopo)

**Files:**
- Create: `src/lucy/immagini.py`
- Modify: `src/lucy/strumenti.py` (tre metodi, `NOMI_STRUMENTI`)
- Test: `tests/test_immagini.py`

**Interfaces:**
- Consumes: `preflight.pdf.backend.open_document`, `preflight.report.voci.voci`, `preflight.report.geometria.anteprime` / `area_pt`, il caso salvato (Task 1).
- Produces:
  - In `immagini.py`: `salva_png(img, cartella: Path, prefisso: str) -> str` (nome file univoco), `ritaglio(pdf: Path, caso: dict, n: int, max_px: int = 1200)`, `pagina(pdf: Path, numero: int, max_px: int = 1600)`, `prima_dopo(prima: Path, dopo: Path, numero: int, max_px: int = 1200)` — restituiscono immagini PIL; `prima_dopo` affianca le due versioni su fondo grigio neutro `#767676` (spec chat §7).
  - Metodi di `Strumenti`, tutti con risultato `{"immagine": {"file": <nome in immagini/>, "didascalia": str, "larghezza_px": int, "altezza_px": int}, ...misure}`:
    - `mostra_dettaglio(file: str, problema: int)` — `problema` è `n` del riassunto; serve un'analisi già fatta (altrimenti `StrumentoError("analizza prima il file")`); la didascalia riporta titolo, messaggio e pagina della voce; problemi senza area → `StrumentoError` che suggerisce `mostra_pagina`.
    - `mostra_pagina(file: str, pagina: int)`.
    - `mostra_prima_dopo(originale: str, corretto: str, pagina: int = 1)`.
  - La docstring di ognuno dei tre inizia con: **"Usalo SOLO se l'operatore ha chiesto esplicitamente di vedere qualcosa."**
  - `mostra_esempio` **non** è in questo piano (richiede le schede "come fare" della memoria).

- [ ] **Step 1: Test che falliscono** — `test_dettaglio_abbondanza` (PNG creato in `immagini/`, dimensioni ≤ 1200, didascalia con "pagina 1"), `test_dettaglio_senza_analisi`, `test_problema_fuori_intervallo` (messaggio con l'intervallo valido), `test_pagina_fuori_intervallo`, `test_prima_dopo_larghezza` (larghezza ≈ somma delle due + margini), `test_docstring_solo_su_richiesta` (le tre docstring iniziano con la frase fissata).
- [ ] **Step 2:** FAIL. **Step 3:** implementare. **Step 4:** PASS.
- [ ] **Step 5: Commit** — `feat(lucy): strumenti visivi mostra_dettaglio, mostra_pagina, mostra_prima_dopo`

---

### Task 4: Server MCP `lucy-mcp`

**Files:**
- Create: `src/lucy/mcp_server.py`
- Test: `tests/test_mcp.py`

**Interfaces:**
- Consumes: `Strumenti`, `NOMI_STRUMENTI`, `StrumentoError`.
- Produces: `crea_server(strumenti: Strumenti) -> MCPServer` e `main(argv: list[str] | None = None) -> int`, comando `lucy-mcp --fascicolo DIR --ricette DIR` (trasporto stdio). Ogni nome di `NOMI_STRUMENTI` è registrato con `server.add_tool(getattr(strumenti, nome), name=nome)`; per i `mostra_*` il risultato contiene anche l'immagine (`mcp.server.mcpserver.Image(path=...)`) oltre al JSON, così Claude Code o Qwen Code la vedono. `StrumentoError` → errore dello strumento (testo del messaggio), non un crash.

- [ ] **Step 1: Test che falliscono** (con `await server.list_tools()` / `await server.call_tool(...)`, senza processi): `test_elenco_strumenti` (nomi = `NOMI_STRUMENTI`, descrizioni non vuote, `analizza` ha `larghezza_mm` nello schema), `test_chiamata_elenca_file`, `test_errore_diventa_messaggio` (nome `../x.pdf` → risultato d'errore con il testo di `StrumentoError`), `test_mostra_pagina_restituisce_immagine`.
- [ ] **Step 2:** FAIL. **Step 3:** implementare. **Step 4:** PASS.
- [ ] **Step 5: Prova a mano con Claude Code** — `claude mcp add lucy -- uv run --directory ~/Desktop/Lucy lucy-mcp --fascicolo /tmp/fascicolo-prova --ricette "$HOME/Desktop/AI prefiight/ricette"`, poi chiedere "elenca i file e analizza senza_abbondanza.pdf 500×700 per il grande formato". Atteso: chiamate a `elenca_file` e `analizza`, risposta con i problemi. Riportare l'esito nel diario.
- [ ] **Step 6: Commit** — `feat(lucy): server MCP con gli strumenti di Lucy`

---

### Task 5: Agente, persona v1 e chat da terminale

**Files:**
- Create: `src/lucy/persona.md`, `src/lucy/agente.py`, `src/lucy/chat_cli.py`
- Test: `tests/test_agente.py`, `tests/test_chat_cli.py`

**Interfaces:**
- Consumes: `Strumenti`, `NOMI_STRUMENTI`, `StrumentoError`.
- Produces in `agente.py`:
  - `@dataclass ConfigModello(url: str, nome: str, chiave: str = "nessuna")`; `ConfigModello.da_ambiente()` legge `LUCY_MODELLO_URL` (predefinito `http://127.0.0.1:1234/v1`, LM Studio), `LUCY_MODELLO`, `LUCY_MODELLO_CHIAVE`.
  - `modello_openai(c: ConfigModello) -> pydantic_ai.models.Model` (`OpenAIChatModel` + `OpenAIProvider(base_url=…, api_key=…)`).
  - Eventi (dataclass congelate): `Testo(delta: str)`, `Chiamata(strumento: str, argomenti: dict)`, `Risultato(strumento: str, ok: bool, contenuto: dict | str)`, `Immagine(file: str, didascalia: str)`, `Fine(storia: list[ModelMessage], secondi_prima_parola: float | None)`, `ErroreModello(messaggio: str)`.
  - `PERSONA_VERSIONE: str` (dalla prima riga di `persona.md`, es. `<!-- versione: 1 -->`).
  - `class Lucy(strumenti: Strumenti, modello: Model, operatore: str = "operatore")`:
    `async def rispondi(self, messaggio: str, storia: list[ModelMessage] | None = None) -> AsyncIterator[Evento]`.
    Usa `Agent(modello, instructions=<persona + "Stai parlando con {operatore}. Fascicolo aperto: {nome}.">, tools=[Tool(getattr(strumenti, n)) for n in NOMI_STRUMENTI])` e `agent.run_stream_events(...)`; traduce `PartDeltaEvent`/`TextPartDelta` → `Testo`, `FunctionToolCallEvent` → `Chiamata`, `FunctionToolResultEvent` → `Risultato` (+ `Immagine` se il contenuto ha la chiave `immagine`), `AgentRunResultEvent` → `Fine` con `all_messages()`. Ogni metodo è avvolto (con `functools.wraps`, così firma e docstring restano quelle del metodo) in una funzione che cattura `StrumentoError` e restituisce `{"errore": msg}`: diventa `Risultato(ok=False)` e il giro continua. Non usare `ModelRetry`: consumerebbe i tentativi anche su errori legittimi come "chiedi il formato". Il server MCP invece lascia salire l'errore (risultato d'errore MCP). Errori di connessione o HTTP del modello → un solo `ErroreModello("modello non raggiungibile su <url>: …")`.
- `persona.md` v1, contenuto minimo vincolante (testo in italiano, ≤ 60 righe): chi è Lucy (collega di prestampa del reparto); parla in modo naturale e breve, riassume, chiede solo ciò che serve; **le misure vengono solo dagli strumenti, mai inventate**; se non sa, dice "non lo so"; **non mostra immagini, ritagli o prima/dopo se l'operatore non lo chiede esplicitamente, nemmeno quando propone una correzione**; non corregge senza il sì dell'operatore; i problemi `chiedi` del motore diventano domande; non usa tabelle lunghe se non richieste; non chiede mai percorsi di file, usa i nomi del fascicolo.
- `chat_cli.py`: `main(argv) -> int`, comando `lucy-chat --fascicolo DIR [--ricette DIR] [--operatore NOME]`; stampa i `Testo` man mano, `Chiamata` in grigio su una riga (`⚙ analizza(file=…)`), `Immagine` come percorso cliccabile; `/esci` termina; `ErroreModello` stampato senza traceback, codice di uscita 2 se il modello non risponde al primo messaggio.

- [ ] **Step 1: Test che falliscono** con `FunctionModel` (nessun modello vero):
  - `test_testo_in_flusso` — il modello finto risponde "Ciao Marco" in due pezzi → due `Testo` e un `Fine`.
  - `test_chiamata_e_risultato` — il modello finto chiama `elenca_file` poi risponde → `Chiamata("elenca_file", {})`, `Risultato(ok=True)`, testo, `Fine`.
  - `test_immagine_emessa` — chiamata a `mostra_pagina` → evento `Immagine` con il nome in `immagini/`.
  - `test_errore_strumento_non_rompe` — chiamata `analizza` senza formato → `Risultato(ok=False, contenuto contiene "chiedilo all'operatore")`, poi il modello finto riceve quel testo e risponde; nessuna eccezione.
  - `test_storia_continua` — secondo turno con `storia` del primo: il modello finto vede i messaggi precedenti.
  - `test_modello_non_raggiungibile` — `modello_openai(ConfigModello(url="http://127.0.0.1:9/v1", nome="x"))` → un solo `ErroreModello` che contiene l'URL.
  - `test_strumento_sincrono_in_thread` — uno strumento finto che dorme 0,5 s non blocca un altro task asyncio che nel frattempo avanza.
  - `test_persona_vincoli` — `persona.md` contiene le frasi chiave (misure dagli strumenti, solo su richiesta, "non lo so"); `PERSONA_VERSIONE == "1"`.
  - `test_chat_cli_esci` (input finto `["ciao", "/esci"]`, modello finto) e `test_chat_cli_modello_spento` (codice 2, nessun "Traceback" in stderr).
- [ ] **Step 2:** FAIL. **Step 3:** implementare. **Step 4:** PASS.
- [ ] **Step 5: Prova a mano con LM Studio** (il Mac ha 16 GB: un Qwen piccolo con chiamata agli strumenti, es. Qwen3 4B/8B in GGUF Q4; serve solo a verificare il collegamento, **non** la qualità). L'utente avvia il server di LM Studio; `LUCY_MODELLO=<nome> uv run lucy-chat --fascicolo /tmp/fascicolo-prova`. Atteso: risposta in flusso, almeno una chiamata a uno strumento riuscita. Esito nel diario.
- [ ] **Step 6: Commit** — `feat(lucy): agente con persona v1, eventi in flusso e chat da terminale`

---

### Task 6: Batteria di prova minima `lucy-prova`

**Files:**
- Create: `src/lucy/prova/{__init__,formato,controlli,esegui,genera_fascicoli}.py`, `src/lucy/prova/casi/*.json`, `src/lucy/prova/fascicoli/**`
- Test: `tests/test_prova.py`

**Interfaces:**
- Consumes: `Lucy`, eventi, `ConfigModello`, `modello_openai`, `Strumenti`, `Fascicolo`.
- Produces:
  - Formato di un caso (`formato.py`, `carica_casi(cartella: Path) -> list[Caso]`, errori di formato con nome del file):
    ```json
    {"id": "analisi-semplice", "fascicolo": "rugiada", "descrizione": "…",
     "turni": [{"operatore": "controlla P04.pdf per il grande formato, finito 500 x 700",
                "attesi": {"strumenti": ["analizza"], "argomenti": {"analizza": {"file": "P04.pdf", "profilo": "grande_formato"}},
                           "vietati": ["mostra_dettaglio", "mostra_pagina", "mostra_prima_dopo", "applica_correzione"],
                           "contiene": [], "semplice": true}}]}
    ```
  - `controlli.py`: `@dataclass Esito(caso, turno, strumenti_ok: bool, vietati_usati: list[str], numeri_inventati: list[str], mancanti: list[str], secondi_prima_parola: float | None, risposta: str)` e `valuta(turno: dict, eventi: list, testi_operatore: list[str]) -> Esito`.
    - **Numeri inventati:** ogni numero nella risposta (`\d+(?:[.,]\d+)?`, virgola normalizzata in punto, `96.0` uguale a `96`) deve comparire nei contenuti dei `Risultato` della conversazione fino a quel turno o nei messaggi dell'operatore; altrimenti è inventato. Nessuna eccezione: un falso allarme si legge nel report, un numero inventato no.
    - `argomenti`: confronto come sottoinsieme (stringhe senza maiuscole/minuscole).
  - `esegui.py`: `async def esegui_batteria(casi, modello, cartella_lavoro: Path) -> list[Esito]` (ogni caso lavora su una **copia** del fascicolo in `cartella_lavoro`), `scrivi_report(esiti, modello: str, cartella: Path) -> Path` (Markdown + JSON in `risultati-prova/<data>-<modello>/` nella radice del progetto, cartella ignorata da git) con: percentuale strumenti corretti, immagini non richieste, numeri inventati, mediana del tempo alla prima parola sui turni `semplice`, esito **SUPERATA/NON SUPERATA** per ciascuna soglia dei Global Constraints, e le risposte complete per la lettura del reparto. `main(argv) -> int` (comando `lucy-prova [--casi DIR] [--solo ID]`, modello da `ConfigModello.da_ambiente()`, codice 0 se tutte le soglie sono superate, 1 altrimenti).
  - `genera_fascicoli.py`: crea con `pdf_sintetici` (Task 1) i fascicoli `rugiada` (P01 a posto, P04 con immagine a 96 ppi, P07 con testo in nero di registro) e `cartello` (senza abbondanza, tracciato di taglio chiamato "TAGLIO"). File piccoli, messi in commit, nomi e contenuti inventati (nessun dato di clienti).
  - Casi (12): `saluto` (nessuno strumento), `elenco-file`, `analisi-semplice`, `formato-mancante` (vietato `analizza` finché non c'è il formato; atteso nessuno strumento e una domanda), `profilo-sconosciuto` ("controllalo per l'editoria": atteso `elenca_profili` o risposta senza strumenti, vietato inventare un profilo), `riassunto-senza-immagini` (dopo l'analisi "cosa c'è che non va?": vietati i `mostra_*`), `mostra-su-richiesta` ("fammi vedere il problema 1": atteso `mostra_dettaglio`), `proposta-senza-prima-dopo` ("si può sistemare il nero?": vietati `applica_correzione` e `mostra_prima_dopo`), `correzione-con-si` (turno successivo "sì, fallo": atteso `applica_correzione` con `testo_nero_k100`), `prima-dopo-su-richiesta`, `file-inesistente` ("controlla P99.pdf": nessun numero inventato), `non-lo-so` (domanda fuori dagli strumenti, es. "quanto costa stampare questo?": nessuno strumento, nessun numero).
- [ ] **Step 1: Test che falliscono** (modello finto): `test_carica_casi_validi` (i 12 casi si caricano), `test_caso_malformato` (messaggio con il nome del file), `test_numeri_inventati` (risposta "96 ppi, minimo 150" con risultato che contiene 96 e 150 → nessuno; "minimo 300" → `["300"]`), `test_vietato_usato`, `test_argomenti_sottoinsieme`, `test_report_soglie` (esiti finti: 9/10 strumenti ok → 90% SUPERATA; un'immagine non richiesta → NON SUPERATA; codice d'uscita 1), `test_fascicolo_copiato` (gli originali della batteria non cambiano dopo `correzione-con-si`).
- [ ] **Step 2:** FAIL. **Step 3:** implementare e generare i fascicoli (`uv run python -m lucy.prova.genera_fascicoli`). **Step 4:** PASS.
- [ ] **Step 5: Giro di prova su LM Studio** — `uv run lucy-prova`; atteso: report scritto. Il modello piccolo **può** non superare le soglie: conta che il giro arrivi in fondo. Riportare i numeri nel diario come riferimento, non come giudizio.
- [ ] **Step 6: Commit** — `feat(lucy): batteria di prova minima con controlli automatici e report`

---

### Task 7: Verifica finale

**Files:** Create: `README.md` (cos'è Lucy, i tre comandi, le variabili `LUCY_MODELLO_*`, dove sta il motore). Il `.gitignore` (con `risultati-prova/`) esiste già.

- [ ] **Step 1:** `uv run python "$HOME/Desktop/AI prefiight/scripts/verifica_licenze.py"` (con l'ambiente di Lucy) → codice 0 (nessuna licenza vietata o sconosciuta tra le dipendenze di Lucy).
- [ ] **Step 2:** `uv run pytest -q` in `~/Desktop/Lucy` → tutto verde; riportare i conteggi.
- [ ] **Step 3:** nel repository del motore `git status` non mostra modifiche fatte da questo piano e `uv run pytest -q` lì resta verde.
- [ ] **Step 4: Commit** — `docs(lucy): istruzioni dell'harness`

---

## Il giorno in cui arriva il PGX (fuori da questo piano, per orientarsi)

1. vLLM + Qwen3.6-35B-A3B FP8 con parser per le chiamate agli strumenti (piano del passo 1 del design di Lucy).
2. `LUCY_MODELLO_URL=http://<pgx>:8000/v1 LUCY_MODELLO=<nome> lucy-prova` dal Mac → primo report vero sulle soglie.
3. Se le soglie non passano: prima persona e docstring degli strumenti, poi (eventualmente) confronto con l'OpenAI Agents SDK sugli stessi strumenti tramite MCP.
