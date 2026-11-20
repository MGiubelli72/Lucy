# Lucy

LUCY = Look, Understand, Correct, Yield: l'assistente grafico (collega virtuale di prestampa) che parla con gli operatori e usa il motore di preflight come libreria.

- **Lingua:** sempre in italiano, anche negli aggiornamenti intermedi.
- **Nessun piano né implementazione senza il sì esplicito dell'utente.**
- **Motore di preflight:** `~/Desktop/AI prefiight` (repository separato, pacchetto `preflight`). Lucy lo usa solo come libreria e non lo modifica; se serve qualcosa dal motore, fermarsi e chiedere.
- **Documenti:** design in `docs/specs/`, piani in `docs/plans/`, bozze grafiche in `docs/bozze/`. La storia precedente (motore, server 3003, report) è nel repository del motore.
- **Diario di Lucy:** memoria `stato-lavori.md` di questo progetto (`~/.claude/projects/-Users-master-Desktop-Lucy/memory/`), da aggiornare a ogni passo. La storia fino al 20/11 è nel diario del motore (`~/.claude/projects/-Users-master-Desktop-AI-prefiight/memory/diario-progetto.md`).
- **PGX:** due Lenovo ThinkStation PGX (GB10, 128 GB, DGX OS ARM64); modello per ora Qwen3.6-35B-A3B FP8 su vLLM. Il Mac di sviluppo ha 16 GB: con LM Studio si verifica solo il collegamento, non la qualità.
- **Privacy:** nessun dato di clienti nei file di prova, nessuna chiamata a servizi esterni, nessuna telemetria.
