# Lucy

**LUCY** = Look, Understand, Correct, Yield: l'assistente grafico di prestampa, un collega virtuale con
cui gli operatori parlano in chat. Usa il motore di preflight come libreria.

Questa è la parte che non dipende dall'interfaccia (l'"harness"): gli strumenti sopra il motore, il
server MCP, l'agente con la persona, una chat da terminale e la batteria di prova per scegliere il
modello. La pagina operatore (React + FastAPI) è descritta più sotto.

## Dove sta il motore

Il motore è un repository separato in `~/Desktop/AI prefiight` (pacchetto `preflight`), collegato
con una dipendenza a percorso in `pyproject.toml`. Lucy non lo modifica. I profili di controllo
sono le ricette in `ricette/` del motore; con `LUCY_RICETTE` si usa un'altra cartella.

## Installazione e test

```sh
uv sync
uv run pytest                              # test senza modello
uv run python scripts/verifica_licenze.py  # licenze ammesse (regole del motore)
```

## Il modello

Lucy parla con qualsiasi modello che abbia un'API compatibile con OpenAI: LM Studio sul Mac o sul
PC, vLLM sul PGX. Nessuna chiamata a servizi esterni e nessuna telemetria.

| Variabile | Significato | Predefinito |
|---|---|---|
| `LUCY_MODELLO_URL` | indirizzo dell'API | `http://127.0.0.1:1234/v1` (LM Studio) |
| `LUCY_MODELLO` | nome del modello sul server | `lucy` |
| `LUCY_MODELLO_CHIAVE` | chiave dell'API, se serve | `nessuna` |
| `LUCY_RICETTE` | cartella dei profili | `ricette/` del motore |

## I tre comandi

Un **fascicolo** è la cartella di una consegna: `originali/` (i file del cliente, mai modificati),
`corretti/`, `immagini/` e `casi/` (l'ultima analisi di ogni file). Gli strumenti accettano solo i
nomi dei file, mai i percorsi.

```sh
# chat da terminale (scrivi /esci per uscire)
LUCY_MODELLO=qwen3.5-9b uv run lucy-chat --fascicolo /percorso/fascicolo --operatore Marco

# server MCP (stdio) con gli stessi strumenti, per Claude Code, Qwen Code e altri client
uv run lucy-mcp --fascicolo /percorso/fascicolo

# batteria di prova sul modello configurato: report in risultati-prova/
LUCY_MODELLO_URL=http://<pgx>:8000/v1 LUCY_MODELLO=<nome> uv run lucy-prova [--solo ID]
```

`lucy-prova` esce con 0 se il modello supera tutte le soglie: 0 risultati inventati, strumenti
corretti ≥ 90%, prima parola ≤ 5 s (mediana dei turni semplici), 0 immagini non richieste. Esce con 1
se una soglia non è superata e con 2 se il modello non è raggiungibile.

## Pagina operatore

Il server FastAPI (`src/lucy/pagina/`) serve anche l'interfaccia React (`interfaccia/`, costruita in
`interfaccia/dist`). Tutto resta in locale: carattere Inter servito dal server, nessuna CDN, nessuna telemetria.

```sh
# una volta sola: dipendenze e interfaccia
cd interfaccia && npm install && npm run build && cd ..

# avvio con il modello configurato (vedi "Il modello"): http://127.0.0.1:8100
uv run lucy-pagina [--porta 8100] [--dati ./dati-pagina]

# senza modello: risposte finte, per provare la pagina
LUCY_MODELLO_FINTO=1 uv run lucy-pagina
```

La pagina si prova con `npm run build` + `lucy-pagina`. `npm run dev` (Vite, porta 5173) non è adatto per
provarla davvero: il browser manda `Origin: http://localhost:5173`, che il server rifiuta con 403 sulle POST
(controllo di `Origin` contro le richieste da altri siti); funziona solo per guardare la grafica.

| Variabile | Significato | Predefinito |
|---|---|---|
| `LUCY_DATI` | cartella dei dati (consegne, file caricati) | `./dati-pagina` |
| `LUCY_PORTA` | porta del server (in ascolto solo su 127.0.0.1) | `8100` |
| `LUCY_LIMITE_MB` | limite per file caricato | `500` |
| `LUCY_LIMITE_TOTALE_MB` | limite del totale di una consegna | `2000` |
| `LUCY_UTENTI` | file degli utenti (vedi «Utenti e accesso») | `<LUCY_DATI>/utenti.json` |
| `LUCY_HOST_AMMESSI` | altri `Host` ammessi, separati da virgola, con porta esplicita (es. `192.168.1.37:8444`); senza porta vale quella di uvicorn | nessuno |
| `LUCY_MODELLO_FINTO` | `1` = modello finto, senza rete | spento |

Più le variabili del modello (`LUCY_MODELLO_URL`, `LUCY_MODELLO`, `LUCY_MODELLO_CHIAVE`, `LUCY_RICETTE`).

## Utenti e accesso

Per usare la pagina serve un utente con password. Gli utenti stanno nel file `LUCY_UTENTI` (password
salvate solo come hash scrypt, mai in chiaro) e si gestiscono con `lucy-utenti`:

```sh
uv run lucy-utenti aggiungi op1 --nome "Operatore 1" --sigla O1 [--amministratore]   # chiede la password
uv run lucy-utenti password op1        # cambia la password
uv run lucy-utenti disattiva op1       # blocca l'accesso
uv run lucy-utenti riattiva op1
uv run lucy-utenti elenco
```

Con `--file PERCORSO` (prima del sottocomando) si sceglie un altro file; con `--password-stdin` la password
si legge dallo standard input invece di chiederla (usato dalle prove). La password non va mai passata come
argomento. La sessione dura 12 ore fisse dall'accesso, poi si rientra con la password.

**Con il modello vero sulla PGX.** Si apre il tunnel verso vLLM e si punta la pagina sulla porta locale:

```sh
ssh -N -L 8000:127.0.0.1:8000 pgx-lucy      # lasciarlo aperto in un altro terminale
LUCY_MODELLO_URL=http://127.0.0.1:8000/v1 LUCY_MODELLO=lucy \
LUCY_MODELLO_CHIAVE="$(ssh pgx-lucy 'cat ~/lucy/.chiave-vllm')" uv run lucy-pagina
```

La chiave di vLLM sta solo sulla PGX, in `~/lucy/.chiave-vllm`: non va scritta nei file del progetto né in chat.

**Prova nel browser** (Playwright con Google Chrome, nessun browser da scaricare). Costruisce l'interfaccia,
avvia il server con il modello finto sulla porta 8101 e dati temporanei, genera i PDF sintetici
(`python -m lucy.pagina.file_prova DIR`: `buono.pdf`, `senza_abbondanza.pdf`, `rotto.pdf`):

```sh
cd interfaccia && npx playwright test
npx vitest run                                       # test dei componenti
uv run python scripts/verifica_licenze_interfaccia.py   # licenze npm di produzione (dalla cartella di Lucy)
```

## Struttura

- `src/lucy/strumenti.py`: gli strumenti, definiti una sola volta. Le docstring sono le descrizioni
  che legge il modello.
- `src/lucy/persona.md`: la persona di Lucy, con la versione sulla prima riga.
- `src/lucy/agente.py`: l'agente (Pydantic AI) e gli eventi in flusso.
- `src/lucy/prova/`: la batteria (casi, controlli, fascicoli sintetici, report).
- `docs/`: design, piani e bozze grafiche.
