# Lucy

**LUCY** = Look, Understand, Correct, Yield: l'assistente grafico di prestampa, un collega virtuale con
cui gli operatori parlano in chat. Usa il motore di preflight come libreria.

Questa è la parte che non dipende dall'interfaccia (l'"harness"): gli strumenti sopra il motore, il
server MCP, l'agente con la persona, una chat da terminale e la batteria di prova per scegliere il
modello. La chat vera (React + FastAPI) arriva dopo.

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

## Struttura

- `src/lucy/strumenti.py`: gli strumenti, definiti una sola volta. Le docstring sono le descrizioni
  che legge il modello.
- `src/lucy/persona.md`: la persona di Lucy, con la versione sulla prima riga.
- `src/lucy/agente.py`: l'agente (Pydantic AI) e gli eventi in flusso.
- `src/lucy/prova/`: la batteria (casi, controlli, fascicoli sintetici, report).
- `docs/`: design, piani e bozze grafiche.
