# Harness robusto, parte 1: correzioni negli esiti e guardiano — piano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lucy non consegna all'operatore affermazioni non verificate: gli esiti portano già le correzioni per problema, e un guardiano controlla ogni risposta, la fa rifare una volta e, se resta sbagliata, la segnala «⚠ da verificare».

**Architecture:** I controlli della batteria diventano una libreria comune (`lucy.controlli`) usata sia dalla batteria sia dal guardiano. Il guardiano vive in `Lucy.rispondi`: trattiene il testo del modello, lo controlla a fine corsa contro i fatti della conversazione, eventualmente rifà un giro (con strumenti) e solo allora emette il testo. La pagina inoltra due eventi nuovi e scrive un registro.

**Tech Stack:** Python 3.12, Pydantic AI (`Agent.run_stream_events`, `FunctionModel` nei test), FastAPI + SSE, React (Vite) per la chat, motore `preflight` come libreria.

**Spec:** `docs/specs/2026-12-04-harness-robusto-design.md` (sezione 5.1; le parti 5.2–5.4 avranno piani propri).

## Global Constraints

- Il motore (`~/Desktop/AI prefiight`, pacchetto `preflight`) non si modifica.
- Tutto in italiano: codice dove già si usa l'italiano, messaggi, testi della pagina.
- Nessun dato esce dalla PGX; nessuna chiamata esterna.
- Scelta dell'utente: se un controllo fallisce, **un solo** rifacimento; se fallisce di nuovo, si consegna la seconda risposta con «⚠ da verificare: <motivi>».
- Nel rifacimento il modello **può** chiamare strumenti.
- Il testo di Lucy non compare all'operatore prima dell'approvazione del guardiano e non viene mai ritirato.
- Problema non presente nella tabella delle correzioni → «non classificato», **mai** «nessuna correzione automatica».
- La tabella problema → correzione entra in servizio solo **approvata dall'utente** (`"approvata": true` scritto da lui).
- Persona (`src/lucy/persona.md`, v6) invariata in questo piano.
- Batteria su vLLM (3 giri) alla fine: non peggiore di 55/57 con 0 inventati; al massimo 2 rifacimenti su risposte giudicate corrette; mediana del tempo totale (rifacimenti compresi) ≤ 10 s.

## Review Focus

- Rifacimento che a sua volta chiama strumenti e produce immagini: le `Immagine` del primo tentativo e del secondo devono arrivare tutte, nell'ordine, senza duplicati del testo. → test in Task 3.
- Risposta corretta che cita un numero detto dall'operatore in un turno **precedente** (es. «500×700» due turni prima): non deve scattare il rifacimento. → test in Task 3.
- Modello che fallisce (`ErroreModello`) durante il rifacimento: l'operatore riceve la prima risposta con «⚠ da verificare», non un errore secco. → test in Task 3.
- Nome di file citato con maiuscole/minuscole diverse o con spazi («p04.pdf», «P04 .pdf»): niente falso allarme se il file esiste. → test in Task 1.
- Tabella delle correzioni con un'azione che il motore non ha più: errore chiaro all'avvio, non un `KeyError` a metà chat. → test in Task 2.

---

### Task 1: Libreria comune dei controlli (`lucy.controlli`)

**Files:**
- Create: `src/lucy/controlli.py`
- Modify: `src/lucy/prova/controlli.py` (usa la libreria; `valuta` ed `Esito` restano lì con la stessa firma)
- Test: `tests/test_controlli.py` (nuovo); `tests/test_prova.py` e `tests/test_revisione.py` restano verdi senza modifiche

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Fatti: testi: str; numeri: set[str]; file: set[str]; correzioni_viste: bool`
  - `fatti(risultati: list, testi_operatore: list[str], extra: str = "") -> Fatti` — `risultati` sono i contenuti dei risultati degli strumenti (dict o str); `file` = nomi `*.pdf` presenti nei risultati e nei testi dell'operatore, normalizzati (minuscole, senza spazi); `correzioni_viste` = True se un risultato contiene la chiave `"correzioni"` (da `elenca_correzioni` o dal campo per problema degli esiti, Task 2); `extra` = testo di sistema (persona) i cui numeri sono ammessi.
  - `@dataclass(frozen=True) class Rilievo: tipo: str; dettaglio: str` con `tipo` in `{"numero", "file", "correzione", "strumento_descritto"}`
  - `controlla(risposta: str, f: Fatti, chiamate_nel_turno: list[str]) -> list[Rilievo]`
  - Funzioni spostate qui da `prova/controlli.py`, stessi nomi e comportamento: `numeri`, `_numeri_risposta`, `_letture`, `_conteggi`, `_senza_nomi_immagine`, `_afferma` (+ regex `_PROMESSA`, `_NEGA`, `_ESISTE`, `_NEGA_CORREZIONE`, `_CHIEDE_O_VERIFICA`, `_FRASE`, `_INCISO`); `frasi_su_correzioni(testo: str) -> list[str]` (il corpo dell'attuale `_promesse` che lavora sul testo).

- [ ] **Step 1: Test che falliscono** in `tests/test_controlli.py`:
  - `test_numero_non_nei_fatti`: `controlla("Ci sono 4 file.", fatti([{"file": [{"nome":"P01.pdf"},{"nome":"P04.pdf"},{"nome":"P07.pdf"}]}], []), [])` → un `Rilievo("numero", "4")`; con 3 file → nessun rilievo.
  - `test_numero_detto_dall_operatore`: fatti con `testi_operatore=["è un 500 x 700"]`, risposta «formato 500×700 mm» → nessun rilievo.
  - `test_file_inventato`: fatti da `{"file":[{"nome":"P04.pdf"}]}`, risposta «Ecco i file: P04.pdf e P04_corrected.pdf» → `Rilievo("file", "P04_corrected.pdf")`.
  - `test_file_maiuscole_spazi`: risposta «ho guardato p04.pdf» → nessun rilievo.
  - `test_correzione_negata_senza_guardare`: `correzioni_viste=False`, risposta «Non esistono correzioni automatiche per aumentare la risoluzione delle immagini.» → `Rilievo("correzione", …)`; con `correzioni_viste=True` → nessuno.
  - `test_domanda_di_verifica_non_conta`: «Vuoi che controlli se c'è una correzione automatica?» → nessun rilievo.
  - `test_strumento_descritto`: risposta «*(Chiamo l'elenco dei file...)*» con `chiamate_nel_turno=[]` → `Rilievo("strumento_descritto", …)`; con `["elenca_file"]` → nessuno.
- [ ] **Step 2:** `uv run pytest tests/test_controlli.py -q` → FAIL (modulo inesistente).
- [ ] **Step 3: Implementare** `src/lucy/controlli.py` spostando le funzioni dalla batteria e aggiungendo: file `r"[\w .-]+?\.pdf\b"` (normalizzati come i fatti); strumento descritto = parentesi (anche in corsivo `*(…)*`) che iniziano con un verbo d'azione in prima persona (`chiamo|eseguo|uso|avvio|lancio|apro|leggo|controllo|analizzo`) quando `chiamate_nel_turno` è vuoto. `prova/controlli.py` importa da `lucy.controlli` e `valuta` costruisce i fatti con `fatti(...)`.
- [ ] **Step 4:** `uv run pytest -q` → tutti verdi, compresi `test_prova.py` e `test_revisione.py` invariati.
- [ ] **Step 5: Commit** `refactor(lucy): controlli comuni a batteria e guardiano, con file inventati e strumenti descritti`

### Task 2: Correzioni per problema negli esiti

**Files:**
- Create: `src/lucy/correzioni_per_problema.json`, `src/lucy/correzioni.py`
- Modify: `src/lucy/riassunto.py` (`riassunto_caso`), `src/lucy/strumenti.py` (verifica all'avvio in `Strumenti.__init__` o funzione chiamata da agente/pagina/MCP)
- Test: `tests/test_correzioni.py` (nuovo), `tests/test_riassunto.py`

**Interfaces:**
- Produces:
  - `src/lucy/correzioni_per_problema.json`: `{"approvata": false, "nota": "bozza di Claude del 04/12, da approvare dall'utente", "problemi": {"<codice problema>": ["<nome azione>", ...], ...}}`. Bozza: solo gli abbinamenti certi con le due azioni del motore (`rinomina_tinte_taglio`, `testo_nero_k100`), con lista vuota `[]` = «nessuna correzione automatica» **solo** per i codici in cui l'implementatore può dimostrarlo leggendo il motore; tutto il resto assente (= non classificato). Il report del task elenca ogni riga con la motivazione, per l'approvazione dell'utente.
  - `class TabellaCorrezioni` con `@classmethod carica(percorso: Path | None = None) -> TabellaCorrezioni` e `def per_problema(self, codice: str) -> list[str] | str` → lista di azioni, oppure `"nessuna correzione automatica"` (lista vuota in tabella), oppure `"non classificato"` (codice assente **o tabella non approvata**).
  - `class TabellaNonValida(Exception)`; `verifica(tabella, nomi_azioni: set[str]) -> None` solleva `TabellaNonValida("la tabella delle correzioni cita azioni che il motore non ha: …")`; restituisce l'elenco delle azioni del motore assenti dalla tabella (per `lucy-stato`, piano 3).
  - `riassunto_caso(caso: dict, max_problemi: int = 20, tabella: TabellaCorrezioni | None = None) -> dict`: ogni problema ha la chiave `"correzioni"` (sempre presente: con `tabella=None` vale `"non classificato"`).
- [ ] **Step 1: Test che falliscono**: `test_non_approvata_tutto_non_classificato`; `test_approvata_lista_vuota_nessuna`; `test_approvata_codice_assente_non_classificato`; `test_azione_inesistente_errore_chiaro` (tabella con `"azione_che_non_esiste"` → `TabellaNonValida` col nome nel messaggio); `test_riassunto_ha_correzioni_per_problema` (caso reale da `tests/` o fascicolo sintetico: ogni voce di `problemi` ha `correzioni`).
- [ ] **Step 2:** `uv run pytest tests/test_correzioni.py tests/test_riassunto.py -q` → FAIL.
- [ ] **Step 3: Implementare.** `Strumenti` carica la tabella una volta e la verifica con `preflight.azioni.registry.tutte_le_azioni()`; `analizza` ed `esito` passano la tabella a `riassunto_caso`. La chiave `"correzioni"` per problema fa scattare `correzioni_viste` del Task 1.
- [ ] **Step 4:** `uv run pytest -q` → tutti verdi.
- [ ] **Step 5: Commit** `feat(lucy): correzioni per problema negli esiti, da tabella approvata dall'utente`

### Task 3: Guardiano in `Lucy.rispondi`

**Files:**
- Modify: `src/lucy/agente.py`
- Test: `tests/test_guardiano.py` (nuovo, con `pydantic_ai.models.function.FunctionModel`)

**Interfaces:**
- Consumes: `fatti`, `controlla`, `Rilievo` (Task 1).
- Produces (nuovi eventi, aggiunti all'unione `Evento`):
  - `@dataclass(frozen=True) class Rifatto: motivi: list[str]` — emesso quando il guardiano manda indietro la prima risposta (prima del secondo giro).
  - `@dataclass(frozen=True) class DaVerificare: motivi: list[str]` — emesso **prima** del `Testo` finale quando anche la seconda risposta non passa.
  - `Lucy.rispondi(messaggio, storia=None)` stessa firma; nuovo comportamento: i `Testo` del modello sono trattenuti e il testo approvato è emesso come **un solo** `Testo` subito prima di `Fine`; `Chiamata`, `Risultato`, `Immagine` passano subito (servono al riscontro in pagina). `Fine.storia` contiene entrambi i giri. `Lucy(…, guardiano: bool = True)` per spegnerlo (batteria di confronto).
  - Messaggio del rifacimento (testo esatto, in italiano, come prompt utente del secondo giro): `"[controllo automatico] La risposta conteneva cose non verificate: <motivi separati da '; '>. Verifica con gli strumenti o togli quelle affermazioni, poi rispondi di nuovo all'operatore."`
  - Fatti del guardiano = risultati degli strumenti e messaggi utente di **tutta** la `storia` + turno corrente, più il testo della persona come `extra`.
- [ ] **Step 1: Test che falliscono** (`FunctionModel` che restituisce risposte preparate):
  - `test_risposta_buona_un_solo_testo`: nessun `Rifatto`, esattamente un `Testo`, uguale alla risposta.
  - `test_rifacimento_riuscito`: prima risposta «Ci sono 4 file» (3 nei fatti), seconda «Ci sono 3 file» → eventi `Rifatto`, poi un solo `Testo` «Ci sono 3 file», nessun `DaVerificare`.
  - `test_rifacimento_fallito_da_verificare`: due risposte sbagliate → `Rifatto`, `DaVerificare(motivi)`, `Testo` della seconda.
  - `test_rifacimento_con_strumento_e_immagine` (Review Focus): il secondo giro chiama `mostra_dettaglio` → `Immagine` emessa una volta, testo finale una volta.
  - `test_numero_di_un_turno_precedente` (Review Focus): `storia` con «500 x 700» dall'operatore → risposta che cita 500 approvata senza rifacimento.
  - `test_errore_nel_rifacimento` (Review Focus): il secondo giro alza `ModelAPIError` → `DaVerificare` + `Testo` della prima risposta, nessun `ErroreModello` all'operatore.
  - `test_guardiano_spento`: `guardiano=False` → i `Testo` passano a pezzi come oggi.
- [ ] **Step 2:** `uv run pytest tests/test_guardiano.py -q` → FAIL.
- [ ] **Step 3: Implementare** in `agente.py`: un helper `_corsa(messaggio, storia)` che produce gli eventi grezzi di oggi; `rispondi` lo usa due volte al massimo. `secondi_prima_parola` resta il primo `Testo`/`Chiamata` del modello; `secondi_totali` comprende il rifacimento.
- [ ] **Step 4:** `uv run pytest -q` → tutti verdi (aggiornare solo i test esistenti che contavano più `Testo` a pezzi, motivandolo nel report).
- [ ] **Step 5: Commit** `feat(lucy): guardiano delle risposte, un rifacimento e poi «da verificare»`

### Task 4: Pagina e batteria vedono il guardiano

**Files:**
- Modify: `src/lucy/pagina/chat.py`, `interfaccia/src/api.ts`, `interfaccia/src/componenti/Chat.tsx`, `src/lucy/prova/esegui.py`, `src/lucy/prova/controlli.py` (`Esito`)
- Test: `tests/pagina/test_chat.py`, `interfaccia/src/componenti/Chat.test.tsx`, `tests/test_prova.py`

**Interfaces:**
- Consumes: `Rifatto`, `DaVerificare` (Task 3).
- Produces:
  - SSE della chat: `{"tipo": "da_verificare", "motivi": [str]}` (per `DaVerificare`); `Rifatto` **non** va alla pagina.
  - Registro `dati/guardiano.jsonl` (una riga per `Rifatto` e per `DaVerificare`): `{"quando": ISO, "operatore": id, "consegna": id, "evento": "rifatto"|"da_verificare", "motivi": [...], "modello": nome}`; scrittura in append, errori di scrittura non fermano la chat.
  - Chat: per `da_verificare` un messaggio di tipo `avviso` (già esistente) con prima riga «⚠ da verificare» e poi i motivi, mostrato **prima** del testo di Lucy di quel turno.
  - Batteria: `Esito.rifacimenti: int = 0` e `Esito.da_verificare: list[str] = []`; il report aggiunge «Rifacimenti del guardiano» (totale, e su turni riusciti = falsi allarmi) e «Da verificare» (totale); nuova opzione `lucy-prova --senza-guardiano`.
- [ ] **Step 1: Test che falliscono**: `test_chat_da_verificare_e_registro` (modello finto che sbaglia due volte → evento SSE `da_verificare` e una riga in `guardiano.jsonl`); `test_registro_non_scrivibile_non_ferma_la_chat`; vitest «da_verificare mostra ⚠ prima del testo»; `test_report_conta_rifacimenti`.
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3: Implementare.**
- [ ] **Step 4:** `uv run pytest -q`; `cd interfaccia && npx vitest run && npm run build && npx playwright test` → tutti verdi.
- [ ] **Step 5: Commit** `feat(pagina): avviso «da verificare» in chat, registro del guardiano e conteggi nella batteria`

### Task 5: Approvazione della tabella e batteria (controllore con l'utente)

Nessun codice nuovo; lo fa il controllore.

- [ ] **Step 1:** Mostrare all'utente la bozza `src/lucy/correzioni_per_problema.json` con le motivazioni del report del Task 2; applicare le sue modifiche; solo con il suo sì impostare `"approvata": true` e fare commit `chore(lucy): tabella delle correzioni approvata dall'utente`.
- [ ] **Step 2:** Copiare il codice sulla PGX (`git archive HEAD src scripts tests pyproject.toml uv.lock README.md | ssh pgx-lucy 'cd ~/lucy/Lucy && tar -x'`), `~/lucy/.venv/bin/python -m pytest -q` sulla PGX → verde.
- [ ] **Step 3:** Batteria 3 giri sul modello scelto (NVFP4 o Qwen4, decisione dell'utente) col guardiano, e una con `--senza-guardiano` per confronto.
- [ ] **Step 4:** Verifica delle soglie: ≥ 55/57 e 0 inventati; falsi allarmi ≤ 2; mediana totale ≤ 10 s. Esito nel diario `stato-lavori.md`.
