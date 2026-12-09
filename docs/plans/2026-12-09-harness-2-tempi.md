# Harness robusto, parte 2: tempi (apertura, riga di stato, Ferma, passo bloccato) — piano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** l'operatore vede subito che Lucy ha preso in carico la richiesta, segue il lavoro su una riga di stato che conferma ogni 30 s che procede, può fermare il turno; un passo del modello bloccato si ferma da solo; un file che non finisce l'analisi non blocca la coda. Nessun tetto sulla durata del turno.

**Architecture:** tutti i riscontri vengono dall'harness, non dal modello (il testo del modello è trattenuto dal guardiano). `Lucy.rispondi` emette un'apertura immediata e due nuovi esiti di chiusura (`Fermato`, `Bloccato`); misura il silenzio del modello (non la durata) e accetta un segnale di stop. La pagina traduce le chiamate in frasi («Verifico P04.pdf…»), aggiunge `POST /api/chat/ferma` e una riga di stato unica con il pulsante Ferma. La coda termina il processo figlio di un'analisi troppo lunga con il meccanismo del colpevole già esistente.

**Tech Stack:** Python 3.12, Pydantic AI (`FunctionModel` nei test), asyncio, FastAPI + SSE, React (Vite, vitest, Playwright), `ProcessPoolExecutor` della coda.

**Spec:** `docs/specs/2026-12-04-harness-robusto-design.md`, sezione 5.2 (rivista il 09/12/2026) e riga 62 (rifacimento).

## Global Constraints

- Il motore (`~/Desktop/AI prefiight`, pacchetto `preflight`) non si modifica.
- Tutto in italiano (codice dove già si usa, messaggi, testi della pagina); i testi fissi stanno in un solo posto per file (lato Python: `src/lucy/stato.py`).
- Nessuna chiamata esterna; nessun dato esce dalla PGX.
- Apertura, frasi di stato, «Mi sono fermata.» e «Mi sono bloccata…» sono dell'harness: non passano dal guardiano e non entrano tra i fatti del guardiano.
- Il testo di Lucy approvato dal guardiano non compare prima dell'approvazione e non viene mai ritirato; la riga di stato è uno stato, sparisce a risposta arrivata.
- **Nessun tetto sulla durata del turno.** Valori in configurazione (variabile d'ambiente → `Impostazioni`): conferma ogni **30 s** (`LUCY_CONFERMA_SECONDI`), passo bloccato dopo **180 s** di silenzio del modello (`LUCY_PASSO_MASSIMO_SECONDI`), analisi di un file al massimo **600 s** (`LUCY_FILE_MASSIMO_SECONDI`, valore iniziale proposto da Claude).
- Silenzio del modello = tempo senza nuovi eventi del modello **mentre nessuno strumento è in esecuzione**: uno strumento che lavora 10 minuti non è un passo bloccato.
- Testi esatti: apertura a rotazione `["Ok, controllo.", "Lasciami verificare.", "Vediamo subito."]`; conferma `"Ci sto ancora lavorando…"`; fermo `"Mi sono fermata."` (+ `" Ho già controllato: <file, separati da ', '>."` se ci sono analisi riuscite nel turno); blocco `"Mi sono bloccata su questa risposta: riprova o chiedimelo in un altro modo."`.
- Frasi degli strumenti: `elenca_file` → «Guardo i file del fascicolo…»; `esito`/`analizza` → «Verifico <file>…»; `elenca_profili` → «Guardo i profili…»; `elenca_correzioni` → «Guardo le correzioni disponibili…»; `applica_correzione` → «Applico <correzione> a <file>…»; `mostra_dettaglio`/`mostra_pagina`/`mostra_prima_dopo` → «Preparo l'immagine di <file>…» (per `mostra_prima_dopo` il file è `originale`); strumento sconosciuto o argomento mancante → «Ci lavoro…».
- Batteria finale su vLLM (3 giri): non peggiore dell'ultima superata (55/57, 0 inventati, falsi allarmi ≤ 2); mediana della prima frase visibile < 1 s; il tempo totale resta informativo.

## Review Focus

- Ferma premuto mentre uno strumento sta girando (es. `analizza` lunga in un thread): il turno si chiude subito per l'operatore e il lucchetto si libera; il risultato dello strumento, se arriva dopo, non produce altro testo. → test in Task 3.
- Passo bloccato o Ferma durante il **rifacimento** del guardiano: l'operatore riceve la prima risposta con «⚠ da verificare», non «Mi sono bloccata» (spec riga 62). → test in Task 2.
- Ferma premuto da un'altra scheda dello stesso operatore, o quando non c'è nessun turno in corso: nessun errore 500; risposta 404 «nessuna risposta in corso». → test in Task 3.
- Analisi in coda che supera il tempo massimo mentre altri file aspettano: quel file va in «Errore tecnico» con motivo «analisi troppo lunga (oltre 600 s)», i successivi vengono analizzati. → test in Task 5.
- Risposta che arriva in meno di un secondo: la riga di stato non lampeggia per un istante dopo la risposta e non resta appesa. → vitest in Task 4.

---

### Task 1: Testi dell'harness (`lucy.stato`)

**Files:**
- Create: `src/lucy/stato.py`
- Test: `tests/test_stato.py`

**Interfaces:**
- Produces:
  - `APERTURE: tuple[str, ...]`, `CONFERMA: str`, `FERMATA: str`, `BLOCCATA: str` (testi esatti dei Global Constraints)
  - `apertura(n: int) -> str` — `APERTURE[n % len(APERTURE)]`
  - `frase_strumento(nome: str, argomenti: dict) -> str` — mappa dei Global Constraints
  - `messaggio_fermata(file_controllati: list[str]) -> str` — `FERMATA` più la frase dei file se la lista non è vuota (ordine dato, senza duplicati)

- [ ] **Step 1: Test che falliscono:** `test_apertura_ruota` (0,1,2,3 → «Ok, controllo.», «Lasciami verificare.», «Vediamo subito.», «Ok, controllo.»); `test_frase_strumento` parametrizzato su ogni riga della mappa, compreso `mostra_prima_dopo` con `{"originale":"P04.pdf","corretto":"P04_x.pdf"}` → «Preparo l'immagine di P04.pdf…» e `analizza` senza `file` → «Ci lavoro…»; `test_messaggio_fermata` (`[]` → «Mi sono fermata.»; `["P01.pdf","P04.pdf","P01.pdf"]` → «Mi sono fermata. Ho già controllato: P01.pdf, P04.pdf.»).
- [ ] **Step 2:** `uv run pytest tests/test_stato.py -q` → FAIL (modulo inesistente).
- [ ] **Step 3: Implementare** `src/lucy/stato.py`.
- [ ] **Step 4:** `uv run pytest tests/test_stato.py -q` → PASS.
- [ ] **Step 5: Commit** `feat(lucy): testi dell'harness per apertura, stato, fermata e blocco`

### Task 2: Apertura, passo bloccato e stop in `Lucy.rispondi`

**Files:**
- Modify: `src/lucy/agente.py`
- Test: `tests/test_tempi.py` (nuovo, con `FunctionModel`), `tests/test_guardiano.py` e `tests/test_agente.py` solo dove contano gli eventi in testa

**Interfaces:**
- Consumes: `apertura`, `messaggio_fermata`, `BLOCCATA` (Task 1).
- Produces (eventi nuovi nell'unione `Evento`):
  - `@dataclass(frozen=True) class Apertura: testo: str` — **primo** evento di ogni turno, prima di qualunque chiamata al modello.
  - `@dataclass(frozen=True) class Fermato: file_controllati: list[str]` — seguito da `Testo(messaggio_fermata(...))` e `Fine`.
  - `@dataclass(frozen=True) class Bloccato: secondi: float` — seguito da `Testo(BLOCCATA)` e `Fine`.
  - `Lucy(…, passo_massimo_s: float = 180.0)`; `Lucy.rispondi(messaggio, storia=None, ferma: asyncio.Event | None = None)`; un contatore d'istanza sceglie l'apertura (`apertura(n)`, n che cresce a ogni turno).
  - `Fine.secondi_apertura: float | None` (dal messaggio all'`Apertura`).
  - `file_controllati` = i `file` delle `Chiamata` a `analizza`/`esito` del turno con `Risultato.ok` vero.
  - Dopo `Fermato`/`Bloccato`, `Fine.storia` = la storia ricevuta in ingresso (il turno interrotto non entra nella storia del modello; decisione di Claude: niente mezze conversazioni da riprendere).
- [ ] **Step 1: Test che falliscono** in `tests/test_tempi.py`:
  - `test_apertura_prima_di_tutto`: primo evento `Apertura("Ok, controllo.")`; secondo turno sulla stessa `Lucy` → «Lasciami verificare.».
  - `test_passo_bloccato`: modello finto che dopo una chiamata a `elenca_file` resta in attesa (`await asyncio.sleep(3600)`), `passo_massimo_s=0.2` → eventi `…, Chiamata, Risultato, Bloccato, Testo(BLOCCATA), Fine`, in meno di 2 s.
  - `test_strumento_lento_non_e_bloccato`: strumento finto che dorme 0.5 s con `passo_massimo_s=0.2` → nessun `Bloccato`, risposta normale.
  - `test_ferma`: `ferma.set()` dopo la prima `Chiamata` → `Fermato`, `Testo` che inizia con «Mi sono fermata.», `Fine` con la storia d'ingresso.
  - `test_ferma_con_file_controllati`: dopo un `analizza` riuscito su P04.pdf → `Testo("Mi sono fermata. Ho già controllato: P04.pdf.")`.
  - `test_bloccato_nel_rifacimento` (Review Focus): prima risposta che non passa il guardiano, secondo giro bloccato → `DaVerificare(motivi del primo giro)`, `Testo` della prima risposta, nessun `Bloccato` mostrato.
  - `test_fermato_nel_rifacimento` (Review Focus): idem con `ferma.set()` nel secondo giro → `DaVerificare` + prima risposta.
- [ ] **Step 2:** `uv run pytest tests/test_tempi.py -q` → FAIL.
- [ ] **Step 3: Implementare.** In `giro`/`_corsa`: attesa del prossimo evento del modello con `asyncio.wait` sul prossimo evento, su `ferma.wait()` e su un timeout di `passo_massimo_s` che **non corre** tra una `Chiamata` e il suo `Risultato`; alla scadenza o allo stop chiudere il flusso del modello con `aclose()` (pydantic_ai ferma il proprio compito). Il guardiano non vede mai i testi dell'harness. `Apertura` esce prima di avviare il modello.
- [ ] **Step 4:** `uv run pytest -q` → tutto verde (aggiornare solo i test che contavano il primo evento, motivandolo nel report).
- [ ] **Step 5: Commit** `feat(lucy): apertura immediata, passo bloccato e stop del turno`

### Task 3: La pagina: frasi di stato, Ferma, configurazione

**Files:**
- Modify: `src/lucy/pagina/impostazioni.py`, `src/lucy/pagina/chat.py`, `src/lucy/pagina/server.py`, `src/lucy/agente.py` solo se serve passare `passo_massimo_s`
- Test: `tests/pagina/test_chat.py`, `tests/pagina/test_server.py`

**Interfaces:**
- Consumes: `Apertura`, `Fermato`, `Bloccato`, `ferma`, `passo_massimo_s` (Task 2); `frase_strumento` (Task 1).
- Produces:
  - `Impostazioni.conferma_secondi: int = 30`, `passo_massimo_secondi: int = 180`, `file_massimo_secondi: int = 600` (da `LUCY_CONFERMA_SECONDI`, `LUCY_PASSO_MASSIMO_SECONDI`, `LUCY_FILE_MASSIMO_SECONDI`, validati con `_intero`).
  - `GET /api/configurazione` aggiunge `"conferma_secondi"`.
  - SSE della chat: `{"tipo": "apertura", "testo": str}`; `{"tipo": "strumento", "nome": str, "frase": str}` (campo `frase` nuovo); `{"tipo": "fermato"}`, `{"tipo": "bloccato"}` (seguiti dal `testo` e da `fine` come oggi).
  - `Conversazioni.ferma(operatore_id: str) -> bool` (True se c'era un turno in corso) e `POST /api/chat/ferma` → 200 `{"fermato": true}` oppure 404 «nessuna risposta in corso».
  - Registro `guardiano.jsonl`: riga con `"evento": "bloccato"` (motivi `[f"nessuna risposta dal modello per {secondi:.0f} s"]`) e `"evento": "fermato"` (motivi `[]`), stesso formato del piano 1.
- [ ] **Step 1: Test che falliscono:** `test_sse_apertura_per_prima`; `test_sse_strumento_con_frase` (`analizza` su P04.pdf → `frase == "Verifico P04.pdf…"`); `test_ferma_chiude_il_turno_e_libera_il_lucchetto` (modello finto appeso dentro uno strumento lento in thread, POST ferma → SSE `fermato`, testo «Mi sono fermata.», `fine`; subito dopo un nuovo `POST /api/chat` non dà 409); `test_ferma_senza_turno_404` e `test_ferma_da_altra_scheda` (stesso cookie, seconda richiesta HTTP → 200 e il primo flusso si chiude); `test_bloccato_nel_registro`; `test_configurazione_conferma_secondi` (default 30, `LUCY_CONFERMA_SECONDI=5` → 5, valore `0` → errore all'avvio).
- [ ] **Step 2:** test → FAIL.
- [ ] **Step 3: Implementare.** `Conversazioni` tiene un `asyncio.Event` per operatore durante il turno e lo passa a `Lucy.rispondi`; `Lucy` riceve `passo_massimo_s=imp.passo_massimo_secondi`.
- [ ] **Step 4:** `uv run pytest -q` → verde.
- [ ] **Step 5: Commit** `feat(pagina): frasi di stato, pulsante Ferma lato server e tempi in configurazione`

### Task 4: La chat: apertura, riga di stato unica, Ferma

**Files:**
- Modify: `interfaccia/src/api.ts`, `interfaccia/src/componenti/Chat.tsx`, `interfaccia/src/App.tsx` (o dove si legge la configurazione), foglio di stile della chat
- Test: `interfaccia/src/componenti/Chat.test.tsx`, test Playwright esistente della chat

**Interfaces:**
- Consumes: SSE e `conferma_secondi` (Task 3).
- Produces:
  - `EventoChat` con `apertura`, `fermato`, `bloccato` e `frase` sugli `strumento`; `ferma(): Promise<void>` in `api.ts` (`POST /api/chat/ferma`).
  - `Chat` riceve `confermaSecondi: number` e `ferma: () => Promise<void>`.
  - Il messaggio di Lucy del turno inizia con il testo di `apertura`; il `testo` successivo si aggiunge allo stesso messaggio separato da una riga vuota.
  - Le righe `⚙ nome` e «Lucy sta pensando…» spariscono; al loro posto **una** riga di stato sotto il messaggio in corso: frase dell'ultimo `strumento` (prima di ogni strumento: «Ci penso…»), sostituita da `"Ci sto ancora lavorando…"` quando passano `confermaSecondi` senza eventi; secondi dal messaggio dell'operatore; pulsante «Ferma». Sparisce con `fine`/`errore`.
- [ ] **Step 1: Test che falliscono** (vitest, flusso finto): «apertura e testo nello stesso messaggio»; «la riga di stato mostra la frase dello strumento»; «dopo confermaSecondi senza eventi: Ci sto ancora lavorando…» (timer finti); «Ferma chiama ferma() e alla fine la riga sparisce»; «risposta immediata: nessuna riga di stato rimasta» (Review Focus).
- [ ] **Step 2:** `cd interfaccia && npx vitest run` → FAIL.
- [ ] **Step 3: Implementare** (stile coerente con la chat attuale; la riga ha `role="status"`, il pulsante è raggiungibile da tastiera).
- [ ] **Step 4:** `npx vitest run && npm run build && npx playwright test` → verde (aggiornare il test Playwright se cercava «sta pensando»).
- [ ] **Step 5: Commit** `feat(interfaccia): apertura, riga di stato con conferme e pulsante Ferma`

### Task 5: Tempo massimo per file nella coda

**Files:**
- Modify: `src/lucy/pagina/lavori.py`, `src/lucy/pagina/server.py` (passa `imp.file_massimo_secondi` a `Lavori`)
- Test: `tests/pagina/test_lavori.py`

**Interfaces:**
- Consumes: `Impostazioni.file_massimo_secondi` (Task 3).
- Produces: `Lavori(…, massimo_secondi: float = 600.0)`; un lavoro che resta in esecuzione oltre `massimo_secondi` fa terminare il processo figlio; il file va in «Errore tecnico» con motivo `f"analisi troppo lunga (oltre {massimo_secondi:.0f} s)"`; i lavori in attesa ripartono su un pool nuovo (meccanismo del colpevole esistente).
- [ ] **Step 1: Test che falliscono:** `test_analisi_troppo_lunga_errore_tecnico` (funzione d'analisi finta che dorme 30 s, `massimo_secondi=1`, poi un secondo file veloce) → primo file «Errore tecnico» col motivo esatto entro pochi secondi, secondo file analizzato; `test_analisi_normale_non_toccata` (`massimo_secondi=5`, lavoro da 0.2 s → esito normale).
- [ ] **Step 2:** `uv run pytest tests/pagina/test_lavori.py -q` → FAIL.
- [ ] **Step 3: Implementare.** Un orologio sul lavoro in corso (il più vecchio aperto, coda FIFO con un processo) che allo scadere termina i processi del pool rotto; il colpevole riceve il motivo del tempo invece di quello del crollo. Nessuna modifica al motore.
- [ ] **Step 4:** `uv run pytest -q` → verde.
- [ ] **Step 5: Commit** `feat(pagina): tempo massimo per l'analisi di un file nella coda`

### Task 6: Batteria e prova sulla PGX (controllore con l'utente)

**Files:**
- Modify: `src/lucy/prova/esegui.py`, `src/lucy/prova/controlli.py` (`Esito.secondi_apertura`)
- Test: `tests/test_prova.py`

- [ ] **Step 1: Test che fallisce:** `test_report_mediana_apertura` (report con riga «Prima frase visibile (mediana)» e soglia «< 1 s»).
- [ ] **Step 2: Implementare** `Esito.secondi_apertura` (da `Fine.secondi_apertura`) e la riga nel report; la soglia «Prima parola ≤ 5 s» diventa informativa.
- [ ] **Step 3:** `uv run pytest -q` → verde; commit `feat(prova): prima frase visibile nella batteria`.
- [ ] **Step 4 (controllore):** copia sulla PGX (`git archive HEAD src scripts tests pyproject.toml uv.lock README.md | ssh pgx-lucy 'cd ~/lucy/Lucy && tar -x'`, più `interfaccia/dist`), test sulla PGX, riavvio della pagina (`pkill -f "[l]ucy\.pagina\.avvio"`), batteria con `~/lucy/batteria-guardiano.sh`.
- [ ] **Step 5 (controllore):** soglie: non peggiore di 55/57 e 0 inventati, falsi allarmi ≤ 2, mediana della prima frase < 1 s; prova a mano in pagina di Ferma e della riga di stato con l'utente; esito nel diario `stato-lavori.md`.
