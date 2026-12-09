# Pagina operatore, tappa 1 — prova A (la pagina che lavora davvero) — piano di realizzazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sul Mac, la pagina a tre colonne della B2 che funziona con il motore vero: l'operatore sceglie chi è, trascina file o cartelle, il motore li analizza senza misure e i file passano in diretta (anche per i colleghi) tra In elaborazione, Da gestire e Pronti; a sinistra la chat con Lucy, collegata al modello (vLLM sulla PGX via tunnel, o LM Studio).

**Architecture:** Dentro il repository di Lucy, un nuovo sottopacchetto `lucy.pagina` (server FastAPI) e una cartella `interfaccia/` (React + TypeScript con Vite), servita come file statici dallo stesso server. Niente PostgreSQL in questa tappa: la coda sta in `coda.json` più un registro eventi `eventi.jsonl` nella cartella dati; ogni consegna è un `Fascicolo` esistente. Il motore gira **in un processo separato** (un lavoro alla volta), con la ricetta `grande_formato_senza_misure`; la chat riusa `lucy.agente.Lucy` e `lucy.strumenti.Strumenti` senza modificarli. Gli aggiornamenti arrivano al browser con SSE; al ricollegamento il browser recupera gli eventi persi (`Last-Event-ID`).

**Tech Stack:** Python ≥3.12, FastAPI 0.165, sse-starlette 3.7 (già nella `uv.lock`, da dichiarare), uvicorn 0.54, Pydantic AI 2.71 (`FunctionModel` nei test); Node 26 / npm, Vite, React 19, TypeScript, Vitest + Testing Library + jsdom, Playwright (con il **Chrome già installato sul Mac**, `channel: "chrome"`: nessun browser scaricato), `@fontsource/inter` (OFL).

**Spec:** `docs/specs/2026-11-27-pagina-operatore-design.md` (approvato da Andrea): §2, §6, §7.0–7.4, §8, §10, §10-bis «registri», §11, §12, §14 tappa 1. Architettura di base: `docs/specs/2026-11-16-chat-lucy-design.md` §8. Riferimento visivo: `docs/bozze/2026-11-27-pagina-operatore/b2-sorgente.html` (leggibile) e `mockup-definitivo.html`.

**Cosa NON fa la prova A (va nella prova B, piano separato dopo questa):** domanda della consegna e voce «Aspetta indicazioni», lettore del nome del file, scheda d'ordine e `aggiorna_scheda`, secondo controllo con le misure, ordine per data di consegna, dettaglio con anteprima/guide/zoom/versioni, correzioni dai pulsanti, Prendo io, Va bene così, Chiedi file nuovo, menu Impostazioni, fascia licenza e pagina di blocco. **Conseguenza da sapere:** nella prova A un file `completato` va direttamente in Pronti; con la prova B passerà prima dalle indicazioni dell'operatore (§7.0).

## Global Constraints

- Tutto in italiano: interfaccia, messaggi del server, nomi nel codice dove già si usa l'italiano (come nel resto di Lucy).
- **Nomi mostrati in un solo punto di configurazione:** `nome_soluzione = "Graphic AI"`, `nome_assistente = "Lucy"` in `Impostazioni` (design §2.7); l'interfaccia li legge da `/api/configurazione`, mai scritti a mano nei componenti. Titolo della colonna: «Chat con Lucy» (composto con il nome dell'assistente).
- **Parole degli stati (elenco unico di Andrea, A21), identiche in pagina, chat e codice dei testi:** «In arrivo», «In elaborazione», «Da gestire», «Errore da risolvere», «Serve un'informazione», «Errore tecnico», «Pronto», «In produzione».
- **Il motore non si modifica.** Si usano solo `preflight.engine.run_job`, `preflight.recipe.load_recipe`, ricette in `ricette/`. Se serve altro: fermarsi e chiedere.
- **`lucy.agente`, `lucy.strumenti`, `lucy.fascicolo`, `persona.md` non cambiano** in questo piano (la batteria resta confrontabile).
- **Nessuna risorsa da internet nella pagina** (carattere Inter servito dal server, niente CDN); nessuna telemetria; nessuna chiamata a servizi esterni dal server.
- Aspetto (design §10): fondo `#F4F5F7`, schede bianche, testo `#1A1D21`, azione `#1D4ED8`, rosso `#FDE7E7`/`#8F1D1D`, giallo `#FFF4D6`/`#6B4A00`; Inter; pulsanti alti **almeno 44 px**; uso da tastiera; etichette per lettori di schermo; contrasto WCAG AA; cifre tabellari per le misure.
- Server in ascolto su **127.0.0.1** per impostazione predefinita, porta **8100**; controllo di `Host` e `Origin` (protezione da DNS rebinding e CSRF senza token, come il server del motore).
- Caricamento semplice (file interi), limite predefinito **500 MB per file** (`LUCY_LIMITE_MB`); il caricamento a pezzi con ripresa e i 20 GB sono della tappa 2.
- Niente password: l'operatore si sceglie da un elenco (cookie `operatore`); il responsabile di un file è chi lo carica (§7.1).
- **Nessun dato di clienti nei file di prova:** solo PDF generati con `lucy.prova.pdf_sintetici`.
- Licenze solo permissive: `scripts/verifica_licenze.py` del motore passa nell'ambiente di Lucy; le dipendenze npm sono controllate da `scripts/verifica_licenze_interfaccia.py` (Task 8).
- `npm install` scarica circa 200–300 MB (senza browser): **chiedere all'utente prima di farlo dalla linea dell'ufficio** (memoria «download in ufficio»).

## Review Focus

1. **Server riavviato mentre il motore lavora** (o spento durante un caricamento): al riavvio i file rimasti «In arrivo» con il PDF completo e quelli «In elaborazione» ripartono da soli; nessun file sparisce dalla coda. Test in Task 3 (`test_riprendi_dopo_riavvio`).
2. **Il processo del motore muore** (memoria, segnale, crash di PDFium): il file va in «Errore tecnico» con il motivo, il lavoro successivo parte comunque, «Riprova» lo rimette in coda. Test in Task 3 (`test_motore_che_muore`) e Task 4 (`test_riprova`).
3. **Collegamento SSE caduto** (Wi-Fi, PC in sospensione): al ricollegamento arrivano tutti gli eventi persi, nell'ordine, senza doppioni. Test in Task 4 (`test_eventi_recupero_last_event_id`).
4. **Nomi strani nel trascinamento:** stesso nome in due sottocartelle, nomi NFD dal Mac, `../x.pdf`, `.DS_Store`, `.PDF` maiuscolo, file non PDF, file vuoto. Test in Task 2 (`test_nome_sicuro_*`, `test_nome_libero`, `test_filtra_caricati`).
5. **File oltre il limite in mezzo ad altri:** il file troppo grande è rifiutato con il motivo, il file parziale viene cancellato, gli altri file dello stesso trascinamento entrano. Test in Task 2 (`test_salva_oltre_limite`) e Task 4 (`test_carica_misto`).

---

## Struttura dei file

```
~/Desktop/Lucy/
├── pyproject.toml                  # + sse-starlette, + comando lucy-pagina
├── scripts/
│   ├── misura_doppio_passaggio.py  # Task 0
│   └── verifica_licenze_interfaccia.py  # Task 8
├── src/lucy/pagina/
│   ├── __init__.py
│   ├── impostazioni.py   # Impostazioni, Operatore (punto unico dei nomi)
│   ├── coda.py           # FileCoda, Consegna, Evento, Coda, stato_da_caso
│   ├── arrivo.py         # nomi sicuri, nome della consegna, salvataggio a flusso
│   ├── lavori.py         # analizza_file (processo figlio), Lavori
│   ├── chat.py           # Conversazioni (Lucy per operatore)
│   ├── finto.py          # modello finto per le prove nel browser
│   ├── sicurezza.py      # controllo Host/Origin
│   ├── server.py         # crea_app(): API, SSE, file statici
│   └── avvio.py          # comando lucy-pagina
├── tests/pagina/         # test del server (pytest)
└── interfaccia/
    ├── package.json, package-lock.json, vite.config.ts, tsconfig.json, index.html
    ├── playwright.config.ts
    ├── e2e/pagina.spec.ts
    └── src/
        ├── main.tsx, App.tsx, stile.css, testi.ts
        ├── api.ts          # tipi e chiamate; lettore del flusso della chat
        ├── coda.ts         # useCoda(): stato iniziale + EventSource
        ├── colonne.ts      # dividi(): filtro, ordine, conteggi (funzione pura)
        ├── trascina.ts     # leggiTrascinamento(): file e cartelle
        └── componenti/     # Testata, SceltaOperatore, Chat, DaGestire, SchedaFile,
                            # ColonnaDestra, ZonaTrascinamento
```

Dati a runtime (`LUCY_DATI`, predefinito `./dati-pagina`, in `.gitignore`):
```
dati-pagina/
├── coda.json          # consegne e file (scrittura atomica)
├── eventi.jsonl       # un evento per riga, id crescente
└── consegne/<id>/     # un Fascicolo: originali/ corretti/ immagini/ casi/
```

---

### Task 0: Quanto costa il doppio passaggio del motore (§5, §14 «primo compito»)

**Files:**
- Create: `scripts/misura_doppio_passaggio.py`

**Interfaces:**
- Consumes: `lucy.prova.pdf_sintetici.pagina`, `preflight.engine.run_job`, `preflight.recipe.load_recipe`.
- Produces: solo numeri, scritti nel diario `stato-lavori`.

- [ ] **Step 1: Scrivere lo script** `python scripts/misura_doppio_passaggio.py [--cartella DIR]`: genera in una cartella temporanea tre PDF sintetici grandi (carta da parati 6000×1500 mm con immagine a 50 ppi; banner 3000×1000 mm a 100 ppi; roll-up 850×2000 mm a 150 ppi) con `pagina(...)`; per ognuno misura `run_job` con `grande_formato_senza_misure` (parametri `{}`) e poi con `grande_formato` (`formato_finito_mm` = misura del PDF), 3 ripetizioni, e stampa una tabella con mediana in secondi del primo, del secondo e il rapporto. Nessun test automatico: è una misura.
- [ ] **Step 2: Lanciarlo sul Mac e sulla PGX** (`ssh pgx-lucy 'cd ~/lucy/Lucy && ../.venv/bin/python scripts/misura_doppio_passaggio.py'`, dopo aver copiato lo script con rsync).
- [ ] **Step 3: Scrivere i numeri nel diario** `stato-lavori.md` (Mac e PGX). Se il secondo passaggio costa più del doppio del primo su qualche file, fermarsi e dirlo all'utente prima di andare avanti (l'approccio B del §5 dipende da questo).
- [ ] **Step 4: Commit**

```bash
git add scripts/misura_doppio_passaggio.py
git commit -m "feat(pagina): misura del doppio passaggio del motore"
```

---

### Task 1: Coda e stati dei file

**Files:**
- Create: `src/lucy/pagina/__init__.py`, `src/lucy/pagina/coda.py`
- Test: `tests/pagina/__init__.py`, `tests/pagina/test_coda.py`

**Interfaces:**
- Produces:
  - `Stato = Literal["in_arrivo", "in_elaborazione", "da_gestire", "pronto", "in_produzione"]`
  - `Voce = Literal["errore_da_risolvere", "serve_informazione", "errore_tecnico"]`
  - `@dataclass Consegna(id: str, nome: str, operatore: str, creata: str)` con `to_dict()`
  - `@dataclass FileCoda(id: str, consegna: str, nome: str, responsabile: str, stato: Stato, voce: Voce | None, motivo: str, problemi: list[str], arrivo: str, aggiornato: str, miniatura: bool)` con `to_dict()`
  - `@dataclass(frozen=True) Evento(id: int, tipo: str, dati: dict, ora: str)` con `to_dict()`; tipi: `"consegna"` (dati = consegna), `"file"` (dati = file intero)
  - `class TransizioneNonValida(Exception)`
  - `class Coda(cartella: Path)`: `nuova_consegna(nome: str, operatore: str) -> Consegna`; `aggiungi_file(consegna: str, nome: str, responsabile: str) -> FileCoda`; `passa(file_id: str, stato: Stato, *, voce: Voce | None = None, motivo: str = "", problemi: list[str] | None = None, miniatura: bool | None = None) -> FileCoda`; `file(file_id: str) -> FileCoda` (KeyError se manca); `consegna(consegna_id: str) -> Consegna`; `elenco() -> list[FileCoda]`; `consegne() -> list[Consegna]`; `ultimo_evento() -> int`; `eventi_dopo(evento_id: int) -> list[Evento]`; `iscrivi(cb: Callable[[Evento], None]) -> Callable[[], None]` (restituisce la funzione per disiscriversi)
  - `stato_da_caso(caso: dict) -> tuple[Stato, Voce | None, str, list[str]]`

- [ ] **Step 1: Scrivere i test che falliscono**

```python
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
    c = Coda(tmp_path); k = c.nuova_consegna("X", "op1"); f = c.aggiungi_file(k.id, "a.pdf", "op1")
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "pronto")            # da in_arrivo si va solo in elaborazione
    with pytest.raises(TransizioneNonValida):
        c.passa(f.id, "da_gestire")        # da_gestire senza voce non esiste

def test_riprova_solo_da_errore_tecnico(tmp_path): ...
    # da_gestire/errore_tecnico -> in_elaborazione ammesso; da_gestire/serve_informazione -> in_elaborazione no

def test_pronto_poi_in_produzione(tmp_path): ...

def test_ricarica_da_disco(tmp_path):
    c = Coda(tmp_path); k = c.nuova_consegna("X", "op1"); f = c.aggiungi_file(k.id, "a.pdf", "op1")
    d = Coda(tmp_path)
    assert d.file(f.id) == c.file(f.id) and d.ultimo_evento() == c.ultimo_evento() == 2
    assert [e.id for e in d.eventi_dopo(1)] == [2]

def test_iscritti_ricevono_eventi(tmp_path): ...   # cb chiamata una volta per evento; dopo la disiscrizione, mai

def test_stato_da_caso():
    assert stato_da_caso({"stato": "completato"})[:2] == ("pronto", None)
    assert stato_da_caso({"stato": "rifiutato", ...})[:2] == ("da_gestire", "errore_da_risolvere")
    assert stato_da_caso({"stato": "in_attesa_decisione", ...})[:2] == ("da_gestire", "serve_informazione")
    s, v, motivo, _ = stato_da_caso({"stato": "errore", "motivazione": "file non analizzabile: x"})
    assert (s, v) == ("da_gestire", "errore_tecnico") and "non analizzabile" in motivo
    assert stato_da_caso({"stato": "boh"})[1] == "errore_tecnico"
```

Per i casi `rifiutato`/`in_attesa_decisione` usare un caso vero ottenuto una volta con `run_job` su `pagina(..., abbondanza_mm=0)` (fixture), così `motivo` = titolo del primo problema di `lucy.riassunto.riassunto_caso` («BleedBox più piccolo dell'abbondanza richiesta») e `problemi` = i titoli (al massimo 5).

- [ ] **Step 2: Lanciare i test e vederli fallire**

Run: `uv run pytest tests/pagina/test_coda.py -v`
Expected: FAIL (`ModuleNotFoundError: lucy.pagina`)

- [ ] **Step 3: Implementare `coda.py`**

Transizioni ammesse (tutte le altre → `TransizioneNonValida`):
```
in_arrivo        → in_elaborazione
in_elaborazione  → da_gestire (voce obbligatoria) | pronto
da_gestire       → in_elaborazione   solo se voce == "errore_tecnico" (Riprova)
pronto           → in_produzione
```
Un `threading.Lock` protegge stato, scrittura e notifica (i lavori chiamano `passa` da un altro thread). `coda.json` si scrive in modo atomico (file temporaneo + `os.replace`, come `Fascicolo.salva_caso`); ogni evento si aggiunge a `eventi.jsonl` con `flush` + `os.fsync` **prima** di notificare gli iscritti. Id dei file e delle consegne: `uuid4().hex[:12]`; ore ISO in UTC al secondo. Uscire da `da_gestire` azzera voce, motivo e problemi.

- [ ] **Step 4: Lanciare i test e vederli passare**

Run: `uv run pytest tests/pagina/test_coda.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/lucy/pagina/__init__.py src/lucy/pagina/coda.py tests/pagina/
git commit -m "feat(pagina): coda dei file con stati, eventi e salvataggio su disco"
```

---

### Task 2: Arrivo dei file (nomi sicuri, consegna, salvataggio a flusso)

**Files:**
- Create: `src/lucy/pagina/arrivo.py`
- Test: `tests/pagina/test_arrivo.py`

**Interfaces:**
- Consumes: `lucy.fascicolo.NomeNonValido`.
- Produces:
  - `nome_sicuro(nome_dal_browser: str) -> str`: ultima parte dopo `/` o `\`, NFC, spazi esterni tolti; `NomeNonValido` se vuoto, `.`/`..`, con caratteri di controllo.
  - `nome_libero(cartella: Path, nome: str) -> str`: `nome` se libero, altrimenti `stem-2.pdf`, `stem-3.pdf`… (confronto dopo NFC e senza maiuscole, perché il disco del Mac le ignora).
  - `filtra_caricati(nomi: list[str]) -> tuple[list[int], list[tuple[str, str]]]`: indici dei file da accettare; rifiutati `(nome, motivo)`. File nascosti (`.DS_Store`, `._x.pdf`) ignorati senza motivo (né accettati né rifiutati); estensione diversa da `.pdf` (senza maiuscole) → `"non è un PDF"`.
  - `nome_consegna(percorsi: list[str], adesso: datetime) -> str`: se tutti i percorsi relativi iniziano con la stessa cartella → quel nome; altrimenti `"Consegna 04/12 10:42"` (ora locale, giorno/mese ore:minuti).
  - `class TroppoGrande(Exception)`
  - `async def salva_a_flusso(sorgente: UploadFile, destinazione: Path, limite_byte: int) -> int`: legge a blocchi di 1 MiB, scrive su `destinazione` (aperta con `"xb"`), restituisce i byte; oltre il limite cancella il file parziale e solleva `TroppoGrande`.

- [ ] **Step 1: Scrivere i test che falliscono**

```python
@pytest.mark.parametrize("dato,atteso", [("Telo.pdf", "Telo.pdf"), ("Rossi/sub/Telo.pdf", "Telo.pdf"),
    ("C:\\x\\Telo.pdf", "Telo.pdf"), ("Citta\u0300.pdf", "Città.pdf"), ("  a.pdf ", "a.pdf"), ("../a.pdf", "a.pdf")])
def test_nome_sicuro_normalizza(dato, atteso): assert nome_sicuro(dato) == atteso

@pytest.mark.parametrize("dato", ["", "..", "Rossi/", "a\x00.pdf", "a\n.pdf"])
def test_nome_sicuro_rifiuta(dato):
    with pytest.raises(NomeNonValido): nome_sicuro(dato)

def test_nome_libero(tmp_path):
    (tmp_path / "Telo.pdf").write_bytes(b"x")
    assert nome_libero(tmp_path, "telo.PDF") == "telo-2.PDF"   # maiuscole ignorate nel confronto
    assert nome_libero(tmp_path, "Altro.pdf") == "Altro.pdf"

def test_filtra_caricati():
    ok, no = filtra_caricati(["a.pdf", ".DS_Store", "b.PDF", "c.ai", "._a.pdf"])
    assert ok == [0, 2] and no == [("c.ai", "non è un PDF")]

def test_nome_consegna():
    t = datetime(2026, 12, 4, 10, 42)
    assert nome_consegna(["Rossi/a.pdf", "Rossi/sub/b.pdf"], t) == "Rossi"
    assert nome_consegna(["a.pdf", "b.pdf"], t) == "Consegna 04/12 10:42"
    assert nome_consegna(["Rossi/a.pdf", "Bianchi/b.pdf"], t) == "Consegna 04/12 10:42"

async def test_salva_a_flusso(tmp_path): ...          # 3 MiB → 3 MiB su disco, valore restituito giusto
async def test_salva_oltre_limite(tmp_path): ...      # limite 1 MiB, sorgente 2 MiB → TroppoGrande, nessun file rimasto
```
(I test asincroni con `anyio` di pytest, già disponibile tramite le dipendenze; un `UploadFile` di prova si costruisce con `UploadFile(io.BytesIO(...), filename="a.pdf")`.)

- [ ] **Step 2: Lanciare i test e vederli fallire** — `uv run pytest tests/pagina/test_arrivo.py -v` → FAIL
- [ ] **Step 3: Implementare `arrivo.py`**
- [ ] **Step 4: Lanciare i test e vederli passare** — PASS
- [ ] **Step 5: Commit** — `git commit -m "feat(pagina): arrivo dei file con nomi sicuri e limite di dimensione"`

---

### Task 3: Lavori del motore in un processo separato

**Files:**
- Create: `src/lucy/pagina/lavori.py`
- Test: `tests/pagina/test_lavori.py`

**Interfaces:**
- Consumes: `Coda`, `FileCoda`, `stato_da_caso` (Task 1); `lucy.fascicolo.Fascicolo`; `lucy.immagini.pagina` (la miniatura si salva con `img.save(percorso, "PNG")` e un nome fisso, non con `salva_png`, che inventa un nome).
- Produces:
  - `RICETTA_ARRIVO = "grande_formato_senza_misure.json"`
  - `analizza_file(pdf: str, ricette: str, miniatura: str) -> dict`: funzione di modulo (eseguita nel processo figlio, argomenti solo stringhe): `load_recipe(Path(ricette) / RICETTA_ARRIVO)`, `run_job(Path(pdf), ricetta, {}, channel="graphic-ai")`, poi la pagina 1 con `lucy.immagini.pagina(pdf, 1, max_px=320)` salvata in PNG in `miniatura`; se il disegno fallisce la miniatura manca (nessun errore). Restituisce `{"caso": caso.to_dict(), "miniatura": bool}`.
  - `class Lavori(coda: Coda, dati: Path, ricette: Path, funzione: Callable[[str, str, str], dict] = analizza_file)`: `accoda(file_id: str) -> None` (passa a `in_elaborazione` e invia al processo); `riprendi() -> int` (all'avvio: rimette in coda i file `in_arrivo` il cui PDF esiste e quelli `in_elaborazione`; restituisce quanti); `attendi(timeout: float) -> None` (per i test: aspetta che la coda dei lavori sia vuota); `chiudi() -> None`.
  - `cartella_consegna(dati: Path, consegna_id: str) -> Path` = `dati / "consegne" / consegna_id`
  - `percorso_miniatura(dati: Path, f: FileCoda) -> Path` = `cartella_consegna(...) / "immagini" / f"miniatura-{f.id}.png"`

- [ ] **Step 1: Scrivere i test che falliscono** (PDF veri piccoli con `pagina(...)`, ricette del motore dalla fixture `ricette` di `tests/conftest.py`)

```python
def test_file_buono_va_in_pronti(tmp_path, ricette):
    coda, lavori, f = prepara(tmp_path, ricette, "buono.pdf")     # helper: consegna + file + PDF sintetico
    lavori.accoda(f.id); lavori.attendi(60)
    g = coda.file(f.id)
    assert g.stato == "pronto" and g.miniatura
    assert Fascicolo(cartella_consegna(tmp_path, g.consegna)).caso("buono.pdf")["stato"] == "completato"

def test_senza_abbondanza_va_in_da_gestire(tmp_path, ricette): ...   # voce serve_informazione, motivo non vuoto

def test_pdf_rotto_errore_tecnico(tmp_path, ricette): ...            # b"%PDF-1.7 rotto" → errore_tecnico

def test_motore_che_muore(tmp_path, ricette):
    # funzione che fa os._exit(1) per il primo file e analizza_file per il secondo
    ...
    assert coda.file(a.id).voce == "errore_tecnico" and "motore" in coda.file(a.id).motivo
    assert coda.file(b.id).stato == "pronto"          # il processo è stato ricreato

def test_riprendi_dopo_riavvio(tmp_path, ricette):
    # coda con un file in_elaborazione e uno in_arrivo (PDF presente) e uno in_arrivo senza PDF
    # nuova Coda + nuovo Lavori sulla stessa cartella: riprendi() == 2; dopo attendi() entrambi pronti;
    # quello senza PDF va in errore_tecnico con motivo "caricamento non completato"
```
Le funzioni di prova passate a `Lavori(funzione=...)` devono stare a livello di modulo nel file di test (il processo figlio le importa: contesto `spawn`).

- [ ] **Step 2: Lanciare i test e vederli fallire** — `uv run pytest tests/pagina/test_lavori.py -v` → FAIL
- [ ] **Step 3: Implementare `lavori.py`**

`concurrent.futures.ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))`: un lavoro alla volta (il rendering resta in serie, §11). Alla fine di ogni lavoro (callback del future, in un thread): salva il caso con `Fascicolo(...).salva_caso(nome, caso)`, calcola `stato_da_caso` e chiama `coda.passa(...)`. Qualunque eccezione dal future (compresa `BrokenProcessPool`) → `da_gestire`/`errore_tecnico` con motivo `"il motore si è fermato: <tipo>: <messaggio>"`; se il pool è rotto se ne crea uno nuovo e si rimandano i lavori che erano in attesa. Un `in_arrivo` senza PDF al `riprendi` passa prima da `in_elaborazione` e poi a `errore_tecnico` con motivo `"caricamento non completato: ricarica il file"` (così rispetta le transizioni del Task 1).

- [ ] **Step 4: Lanciare i test e vederli passare** — PASS
- [ ] **Step 5: Commit** — `git commit -m "feat(pagina): analisi all'arrivo in un processo separato, con ripresa e motore che muore"`

---

### Task 4: Server — configurazione, operatore, coda, caricamento, eventi, file

**Files:**
- Create: `src/lucy/pagina/impostazioni.py`, `src/lucy/pagina/sicurezza.py`, `src/lucy/pagina/server.py`, `src/lucy/pagina/avvio.py`
- Modify: `pyproject.toml` (dipendenza `sse-starlette==3.7.*`; `[project.scripts] lucy-pagina = "lucy.pagina.avvio:main"`), `.gitignore` (`dati-pagina/`, `interfaccia/node_modules/`, `interfaccia/dist/`, `interfaccia/test-results/`)
- Test: `tests/pagina/test_server.py`, `tests/pagina/test_sicurezza.py`

**Interfaces:**
- Consumes: Task 1–3.
- Produces:
  - `@dataclass(frozen=True) Operatore(id: str, nome: str, sigla: str)`
  - `@dataclass Impostazioni(dati: Path, ricette: Path, host: str = "127.0.0.1", porta: int = 8100, limite_mb: int = 500, operatori: list[Operatore] = <Operatore 1/O1, Operatore 2/O2>, nome_soluzione: str = "Graphic AI", nome_assistente: str = "Lucy", host_ammessi: list[str] = [])`; `Impostazioni.da_ambiente()` legge `LUCY_DATI` (predefinito `./dati-pagina`), `LUCY_RICETTE` (predefinito `RICETTE_PREDEFINITE`), `LUCY_PORTA`, `LUCY_LIMITE_MB`, `LUCY_OPERATORI` (file JSON `[{"id","nome","sigla"}]`), `LUCY_HOST_AMMESSI` (separati da virgola).
  - `crea_app(imp: Impostazioni, *, modello: Model | None = None, funzione_analisi=analizza_file) -> FastAPI` (il modello serve al Task 5; se `None` si usa `modello_openai(ConfigModello.da_ambiente())`).
  - API (tutte JSON; errori `{"errore": "<frase in italiano>"}`):

| Metodo e percorso | Cosa fa | Errori |
|---|---|---|
| `GET /api/configurazione` | `{nome_soluzione, nome_assistente, operatori: [...], limite_mb}` | — |
| `POST /api/operatore` `{"id"}` | imposta il cookie `operatore` (HttpOnly, SameSite=Strict, Path=/) | 400 operatore sconosciuto |
| `GET /api/io` | `{"operatore": {...}}` | 401 senza cookie valido |
| `GET /api/coda` | `{"consegne": [...], "file": [...], "ultimo_evento": N}` | 401 |
| `POST /api/consegne` multipart: `file` (ripetuto) e `percorso` (ripetuto, percorso relativo del browser, stesso ordine) | crea la consegna, salva ogni PDF con `salva_a_flusso` in `originali/` con `nome_libero(nome_sicuro(...))`, `aggiungi_file`, `accoda` → 201 `{"consegna", "accettati": [file], "rifiutati": [{"nome","motivo"}]}` | 401; 400 se nessun file accettato (con i rifiutati); oltre il limite → nei rifiutati con motivo `"supera il limite di 500 MB"` |
| `GET /api/eventi` | SSE: prima gli eventi con id > `Last-Event-ID` (o `?dopo=`), poi quelli nuovi; `id:` = id evento, `event: coda`, `data:` = JSON `{tipo, dati}`; commento di attesa ogni 15 s | 401 |
| `POST /api/file/{id}/riprova` | `accoda` di nuovo | 404; 409 se non è un Errore tecnico |
| `GET /api/file/{id}/miniatura` | PNG | 404 |
| `GET /api/file/{id}/scarica` | il PDF originale (`Content-Disposition: attachment`, nome del file); se il file è Pronto passa a In produzione | 404 |
| `GET /` e risorse | `interfaccia/dist/` se esiste; altrimenti una pagina di testo: «Interfaccia non compilata: cd interfaccia && npm run build» | — |

  - `sicurezza.controlla(request) -> str | None` (messaggio d'errore o `None`), usato da un middleware: `Host` deve essere in `{f"{h}:{porta}" for h in ("127.0.0.1", "localhost", imp.host, *imp.host_ammessi)}`; per i metodi diversi da GET/HEAD, `Origin` se presente deve essere `http://` + un host ammesso, e i POST con corpo JSON devono avere `Content-Type: application/json`. Violazione → 403.
  - `avvio.main(argv=None) -> int`: `lucy-pagina [--porta N] [--dati DIR]`, stampa l'indirizzo e lancia `uvicorn.run(crea_app(...), host, porta)`.

- [ ] **Step 1: Scrivere i test che falliscono** (con `fastapi.testclient.TestClient`, `funzione_analisi` vera sui PDF sintetici e un modello `FunctionModel` qualunque)

```python
def test_senza_operatore_401(client): assert client.get("/api/coda").status_code == 401
def test_operatore_sconosciuto_400(client): ...
def test_carica_e_analizza(client, pdf_buono):
    entra(client, "op1")
    r = client.post("/api/consegne", files=[("file", ("buono.pdf", pdf_buono, "application/pdf"))],
                    data={"percorso": ["Rossi/buono.pdf"]})
    assert r.status_code == 201 and r.json()["consegna"]["nome"] == "Rossi"
    aspetta_stato(client, r.json()["accettati"][0]["id"], "pronto")   # helper: interroga /api/coda fino a 60 s
def test_carica_misto(client, pdf_buono): ...       # buono.pdf + note.txt + grande.pdf oltre limite (limite_mb=1 nella fixture)
                                                    # → 1 accettato, 2 rifiutati con i motivi; nessun grande.pdf su disco
def test_eventi_recupero_last_event_id(client, ...):
    # dopo un caricamento, GET /api/eventi con Last-Event-ID: 1 → i primi eventi letti hanno id 2, 3, ... in ordine
def test_riprova(client, ...): ...                  # PDF rotto → errore_tecnico → POST riprova 200; su un file pronto → 409
def test_scarica_passa_in_produzione(client, ...): ...
def test_responsabile_e_chi_carica(client, ...): ... # op2 carica → file.responsabile == "op2"
```
`tests/pagina/test_sicurezza.py`: Host estraneo (`evil.example:8100`) → 403; POST con `Origin: http://evil.example` → 403; POST JSON con `text/plain` → 403; GET normale da `127.0.0.1:8100` → 200.

Per leggere l'SSE nei test: `client.stream("GET", "/api/eventi", headers={"Last-Event-ID": "1"})` e lettura delle righe fino al numero di eventi atteso (con un tempo massimo).

- [ ] **Step 2: Lanciare i test e vederli fallire** — `uv run pytest tests/pagina/test_server.py tests/pagina/test_sicurezza.py -v` → FAIL
- [ ] **Step 3: Implementare `impostazioni.py`, `sicurezza.py`, `server.py`, `avvio.py`; aggiornare `pyproject.toml` e `uv lock`** (sse-starlette è già nella lock: nessun pacchetto nuovo da scaricare).

SSE: `sse_starlette.EventSourceResponse`; ogni connessione ha una `asyncio.Queue`; l'iscrizione alla coda (`coda.iscrivi`) inserisce gli eventi con `loop.call_soon_threadsafe(q.put_nowait, e)`. Per non perdere né duplicare eventi tra recupero e diretta: prima iscriversi, poi leggere `eventi_dopo(ultimo)`, poi scartare dalla coda diretta gli eventi con id ≤ ultimo già mandato. Disiscriversi alla chiusura della connessione. `Lavori` si crea nel `lifespan` dell'app (con `riprendi()`) e si chiude alla fine.

- [ ] **Step 4: Lanciare i test e vederli passare** — PASS; poi `uv run pytest` completo (i 117 di prima restano verdi).
- [ ] **Step 5: Commit** — `git commit -m "feat(pagina): server con operatori, caricamento, coda in diretta (SSE) e protezione Host/Origin"`

---

### Task 5: Chat con Lucy nel server

**Files:**
- Create: `src/lucy/pagina/chat.py`, `src/lucy/pagina/finto.py`
- Modify: `src/lucy/pagina/server.py` (due percorsi)
- Test: `tests/pagina/test_chat.py`

**Interfaces:**
- Consumes: `lucy.agente.Lucy`, eventi `Testo`, `Chiamata`, `Risultato`, `Immagine`, `Fine`, `ErroreModello`; `lucy.strumenti.Strumenti`; `Coda`, `cartella_consegna`; `Impostazioni`, `Operatore`.
- Produces:
  - `class Conversazioni(coda: Coda, imp: Impostazioni, modello: Model)`: `consegna_attiva(operatore_id: str) -> Consegna | None` (l'ultima creata dall'operatore); `async rispondi(op: Operatore, messaggio: str) -> AsyncIterator[dict]`; `occupato(operatore_id: str) -> bool`.
  - Eventi della chat (dict): `{"tipo": "testo", "delta"}`, `{"tipo": "strumento", "nome"}`, `{"tipo": "immagine", "url", "didascalia"}`, `{"tipo": "fine"}`, `{"tipo": "errore", "messaggio"}`. I risultati degli strumenti **non** vanno al browser (sono per il modello).
  - `POST /api/chat` `{"messaggio"}` → `text/event-stream` con gli eventi sopra (`event: chat`); 401; 400 messaggio vuoto; 409 `"Lucy sta ancora rispondendo"` se l'operatore ha già una risposta in corso.
  - `GET /api/consegne/{id}/immagini/{nome}` → PNG dalla cartella `immagini/` del fascicolo; il nome deve essere uguale a `arrivo.nome_sicuro(nome)` (niente cartelle né `..`) e il file deve esistere lì dentro, altrimenti 404.
  - `finto.modello_finto() -> FunctionModel`: risponde sempre `"Ciao, sono {nome_assistente} (modello finto per le prove)."` in streaming. `crea_app` lo usa se `LUCY_MODELLO_FINTO=1`.

- [ ] **Step 1: Scrivere i test che falliscono** (con `FunctionModel`, come in `tests/test_agente.py`)

```python
async def test_risposta_in_streaming(conversazioni, op1): # testo a pezzi + fine
async def test_storia_per_operatore(...):  # il secondo messaggio di op1 arriva al modello con la storia di op1; op2 parte da zero
async def test_fascicolo_e_ultima_consegna(...):  # il modello chiama elenca_file → vede i file dell'ultima consegna di op1
async def test_senza_consegne(...):        # nessuna consegna: elenca_file restituisce un fascicolo vuoto, nessun errore
async def test_immagine_ha_url(...):       # modello chiama mostra_pagina → evento immagine con url /api/consegne/<id>/immagini/<file>
async def test_modello_spento(...):        # ErroreModello → {"tipo": "errore", "messaggio": "modello non raggiungibile su ..."}
def test_chat_409_se_occupato(client): ...
def test_immagine_nome_non_ammesso(client): ...   # ../coda.json → 404
```

- [ ] **Step 2: Lanciare i test e vederli fallire** — FAIL
- [ ] **Step 3: Implementare `chat.py` e `finto.py`; aggiungere i percorsi in `server.py`**

Per ogni messaggio: `Lucy(Strumenti(Fascicolo(cartella), imp.ricette), modello, operatore=op.nome)` sul fascicolo della consegna attiva (oppure, se non ce n'è, su `dati/operatori/<id>/nessuna-consegna`), con la storia di quell'operatore tenuta **in memoria** (si perde al riavvio: accettato nella tappa 1, PostgreSQL arriva nella tappa 2). Un `asyncio.Lock` per operatore.

- [ ] **Step 4: Lanciare i test e vederli passare** — PASS
- [ ] **Step 5: Commit** — `git commit -m "feat(pagina): chat con Lucy sul fascicolo dell'ultima consegna, in streaming"`

---

### Task 6: Interfaccia — scheletro, aspetto della B2, coda in diretta

**Files:**
- Create: `interfaccia/` (package.json, vite.config.ts, tsconfig.json, index.html, src/main.tsx, App.tsx, stile.css, testi.ts, api.ts, coda.ts, colonne.ts, componenti/Testata.tsx, SceltaOperatore.tsx, DaGestire.tsx, SchedaFile.tsx, ColonnaDestra.tsx)
- Test: `interfaccia/src/colonne.test.ts`, `interfaccia/src/componenti/SchedaFile.test.tsx`

**Interfaces:**
- Consumes: le API del Task 4.
- Produces:
  - `api.ts`: tipi `Operatore`, `Consegna`, `FileCoda`, `Configurazione` (stessi campi dei `to_dict()` Python); funzioni `configurazione()`, `io()`, `scegliOperatore(id)`, `coda()`, `riprova(id)`.
  - `testi.ts`: `ETICHETTE_STATO: Record<Stato, string>` e `ETICHETTE_VOCE: Record<Voce, string>` con le parole esatte dei Global Constraints.
  - `colonne.ts`: `dividi(file: FileCoda[], filtro: "miei" | "tutti", operatore: string, oggi: Date): { daGestire: FileCoda[]; inElaborazione: FileCoda[]; prontiOggi: FileCoda[]; prontiOggiTotale: number; conteggi: { miei: number; tutti: number } }`. Da gestire ordinato per gravità (`errore_da_risolvere`, `errore_tecnico`, `serve_informazione`), poi arrivo; In elaborazione = `in_arrivo` + `in_elaborazione`; Pronti oggi = `pronto` e `in_produzione` aggiornati oggi, i 6 più recenti; i conteggi contano i file **da gestire** (§7.1).
  - `coda.ts`: `useCoda(): { file: FileCoda[]; consegne: Consegna[]; collegato: boolean }`: carica `/api/coda`, poi `new EventSource("/api/eventi?dopo=<ultimo_evento>")` (al ricollegamento automatico il browser manda `Last-Event-ID` da solo); ogni evento `file` sostituisce il file con lo stesso id.

- [ ] **Step 1: Creare il progetto** (dopo il sì dell'utente al download): `npm create vite@latest interfaccia -- --template react-ts`, poi `npm i @fontsource/inter` e `npm i -D vitest @testing-library/react @testing-library/jest-dom jsdom @playwright/test`. Proxy di Vite: `/api` → `http://127.0.0.1:8100`. Togliere dal modello di Vite logo e stili d'esempio.
- [ ] **Step 2: Scrivere i test che falliscono**

```ts
test("filtro miei e conteggi", () => {
  const r = dividi([f("a", "op1", "da_gestire", "serve_informazione"), f("b", "op2", "da_gestire", "errore_da_risolvere"),
                    f("c", "op1", "in_elaborazione")], "miei", "op1", OGGI);
  expect(r.daGestire.map(x => x.id)).toEqual(["a"]);
  expect(r.conteggi).toEqual({ miei: 1, tutti: 2 });
});
test("ordine per gravità poi arrivo", ...);
test("pronti oggi: solo oggi, massimo 6, totale giusto", ...);
test("scheda errore tecnico mostra Riprova e al massimo tre pulsanti", ...);   // SchedaFile
test("scheda mostra l'etichetta della voce e il motivo", ...);               // «Serve un'informazione», motivo
```
- [ ] **Step 3: Lanciare i test e vederli fallire** — `cd interfaccia && npx vitest run` → FAIL
- [ ] **Step 4: Implementare** le funzioni e i componenti. Impaginazione, misure e stile dalla B2 (`b2-sorgente.html`): testata con «G» e `nome_soluzione`, invito «Trascina file in qualunque punto», filtro `I miei N | Tutti N` (API nascosto, §7.1), chip dell'operatore con il menu per cambiarlo; colonna centrale «Da gestire · N» con le schede (miniatura da `/api/file/{id}/miniatura` se `miniatura`, nome, etichetta colorata della voce, motivo; Errore tecnico grigio con «Riprova»); colonna destra «In elaborazione · N» (barra **indeterminata**, §7.2) e «Pronti oggi · N» (✓, sigla del responsabile, ora; ogni pronto ha «Scarica»). Al primo accesso senza operatore: `SceltaOperatore` a tutta pagina. Su schermi stretti le colonne vanno a capo (chat, coda, flusso). Inter da `@fontsource/inter` (400, 500, 600). Indicatore discreto «Collegamento perso, riprovo…» quando `collegato` è falso.
- [ ] **Step 5: Lanciare i test e vederli passare** — `npx vitest run` → PASS; `npm run build` senza errori di TypeScript.
- [ ] **Step 6: Commit** (con `package-lock.json`) — `git commit -m "feat(interfaccia): pagina a tre colonne della B2 con coda in diretta"`

---

### Task 7: Interfaccia — trascinamento, caricamento e chat

**Files:**
- Create: `interfaccia/src/trascina.ts`, `interfaccia/src/componenti/ZonaTrascinamento.tsx`, `interfaccia/src/componenti/Chat.tsx`
- Modify: `interfaccia/src/api.ts` (`carica`, `inviaMessaggio`, `leggiFlusso`), `App.tsx`
- Test: `interfaccia/src/trascina.test.ts`, `interfaccia/src/api.test.ts`, `interfaccia/src/componenti/Chat.test.tsx`

**Interfaces:**
- Consumes: Task 4–6.
- Produces:
  - `leggiTrascinamento(dt: DataTransfer): Promise<{ file: File; percorso: string }[]>`: per ogni elemento `webkitGetAsEntry()`; le cartelle si percorrono in profondità chiamando `readEntries` **finché restituisce un elenco vuoto** (il browser li dà a blocchi di 100); `percorso` = percorso relativo con la cartella iniziale (`Rossi/sub/a.pdf`); file senza entry → `percorso` = nome.
  - `carica(elementi): Promise<{ consegna; accettati; rifiutati }>`: `FormData` con `file` e `percorso` ripetuti, stesso ordine.
  - `leggiFlusso(risposta: Response): AsyncGenerator<EventoChat>`: legge il corpo SSE di `/api/chat` (righe `event:`/`data:`, blocchi separati da riga vuota, anche spezzati tra due pezzi letti).
  - `inviaMessaggio(testo: string): AsyncGenerator<EventoChat>`.

- [ ] **Step 1: Scrivere i test che falliscono**

```ts
test("cartella con sottocartelle e più di 100 file", async () => { /* entry finte: readEntries a blocchi */ });
test("file sciolti senza cartella", ...);
test("leggiFlusso: evento spezzato tra due pezzi", ...);
test("leggiFlusso: più eventi in un pezzo, poi fine", ...);
test("Chat: il testo arriva a pezzi nello stesso messaggio di Lucy; strumento mostrato in grigio; errore mostrato", ...);
test("Chat: Invio manda, Maiusc+Invio va a capo; pulsante disattivato mentre Lucy risponde", ...);
```
- [ ] **Step 2: Lanciare i test e vederli fallire** — FAIL
- [ ] **Step 3: Implementare.** La zona di trascinamento copre **tutta la pagina** (§2.2) e si evidenzia durante il trascinamento; c'è anche un pulsante «Carica file» (input nascosto, `multiple`) nella chat (📎) per chi usa la tastiera. Dopo il caricamento: se ci sono rifiutati, un avviso nella chat con nome e motivo. La chat (colonna sinistra, titolo «Chat con » + `nome_assistente`): messaggi dell'operatore e di Lucy, testo di Lucy con **grassetto ed elenchi** (markdown minimo scritto a mano o libreria con licenza permissiva, senza HTML grezzo), strumenti come riga grigia «⚙ analizza», immagini cliccabili che si aprono a tutta pagina; sotto il nome della chat, in piccolo, la consegna su cui sta lavorando Lucy (ultima consegna dell'operatore). La conversazione si azzera ricaricando la pagina solo nella vista, non sul server (il server la tiene finché non si riavvia).
- [ ] **Step 4: Lanciare i test e vederli passare** — PASS; `npm run build` ok.
- [ ] **Step 5: Commit** — `git commit -m "feat(interfaccia): trascinamento di file e cartelle e chat con Lucy"`

---

### Task 8: Prova nel browser, licenze e prova a mano con il modello vero

**Files:**
- Create: `interfaccia/playwright.config.ts`, `interfaccia/e2e/pagina.spec.ts`, `scripts/verifica_licenze_interfaccia.py`, `src/lucy/pagina/file_prova.py` (genera i PDF per la prova nel browser)
- Modify: `README.md` (sezione «Pagina operatore»: avvio, variabili, tunnel verso la PGX)

**Interfaces:**
- Produces:
  - `python -m lucy.pagina.file_prova DIR`: scrive in `DIR` `buono.pdf` e `senza_abbondanza.pdf` (500×700 mm, `pdf_sintetici.pagina`) e `rotto.pdf` (`%PDF-1.7 rotto`).
  - `scripts/verifica_licenze_interfaccia.py`: legge `interfaccia/package-lock.json` e il `package.json` di ogni pacchetto in `node_modules` **delle sole dipendenze di produzione** (quelle che finiscono nel `dist`), ammette MIT, ISC, BSD-2/3-Clause, Apache-2.0, OFL-1.1, 0BSD; esce con 1 e l'elenco se ne trova altre.

- [ ] **Step 1: Scrivere la prova nel browser** (Playwright, `channel: "chrome"`, server avviato da `webServer` con `LUCY_MODELLO_FINTO=1 LUCY_DATI=<cartella temporanea> uv run lucy-pagina --porta 8101` dopo `npm run build`):
  - due contesti, Operatore 1 e Operatore 2, scelgono chi sono;
  - Operatore 1 carica `buono.pdf`, `senza_abbondanza.pdf` e `rotto.pdf` con «Carica file»: entro 60 s `buono.pdf` è tra i Pronti, `senza_abbondanza.pdf` è in Da gestire con «Serve un'informazione», `rotto.pdf` con «Errore tecnico» e «Riprova»;
  - Operatore 2, **senza ricaricare**: con «I miei» non vede i file di Operatore 1, con «Tutti» sì; il contatore «Tutti» vale 2;
  - trascinamento: un `drop` con un `DataTransfer` costruito nella pagina (un file) crea una nuova consegna;
  - chat: Operatore 1 scrive «ciao» e riceve la frase del modello finto;
  - ricollegamento: `context.setOffline(true)`, Operatore 2 carica un file, `setOffline(false)`: il file compare da Operatore 1 senza ricaricare.
- [ ] **Step 2: Lanciarla** — `cd interfaccia && npx playwright test` → PASS (se fallisce: correggere il codice, non la prova).
- [ ] **Step 3: Licenze** — `uv run python "../AI prefiight/scripts/verifica_licenze.py"` (ambiente di Lucy) e `uv run python scripts/verifica_licenze_interfaccia.py` → entrambi OK.
- [ ] **Step 4: Tutti i test** — `uv run pytest` e `cd interfaccia && npx vitest run` → tutti verdi.
- [ ] **Step 5: Prova a mano con il modello vero** (l'utente apre il tunnel: `! ssh -N -L 8000:127.0.0.1:8000 pgx-lucy`): `LUCY_MODELLO_URL=http://127.0.0.1:8000/v1 LUCY_MODELLO=lucy LUCY_MODELLO_CHIAVE=<chiave in ~/lucy/.chiave-vllm sulla PGX> uv run lucy-pagina`, poi su Chrome e Safari: trascinare la cartella `src/lucy/prova/fascicoli/rugiada/originali`, chiedere a Lucy «com'è andata con P04?». Annotare nel diario cosa funziona e cosa no, con le schermate in `docs/bozze/2026-12-04-prova-a/`. **La chiave non va nei file né in chat.**
- [ ] **Step 6: Commit** — `git commit -m "test(interfaccia): prova nel browser della pagina operatore e verifica delle licenze"`

---

## Dopo la prova A (fuori da questo piano)

1. Mostrare la pagina ad Andrea (anche dalla PGX, con il tunnel o installandola in `~/lucy`).
2. Piano della **prova B**: domanda della consegna e «Aspetta indicazioni», lettore del nome del file, scheda d'ordine con `aggiorna_scheda`, secondo controllo con le misure (numeri del Task 0), ordine per consegna, dettaglio con anteprima, guide, zoom e versioni, correzioni esistenti dai pulsanti, Prendo io, Va bene così, Chiedi file nuovo, menu Impostazioni (solo conservazione), fascia licenza e pagina di blocco attivabile a mano.
