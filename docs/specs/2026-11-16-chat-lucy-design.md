# Chat di Lucy (frontend) — design

Data: 2026-11-16 · Stato: approvato dall'utente il 2026-11-16 · Contesto: [design complessivo di Lucy](2026-11-16-assistente-grafico-lucy-design.md) (approvato, §6.2 conversazione, §6.3 file, §6.6 segnalazioni), [azioni di correzione](2026-11-16-azioni-correzione-design.md), motore e server esistenti.

> **27/11/2026:** superato in parte dal [design della pagina operatore](2026-11-27-pagina-operatore-design.md) (proposta B2 di Andrea): decadono §2 «solo conversazione», §6.1 e §7 (aspetto, variante D). Restano valide architettura, caricamenti e decisioni del §10-ter.
>
> **03/12/2026:** la libreria per l'agente è **Pydantic AI** (già in uso; OpenAI Agents SDK scartata perché per impostazione manda dati a OpenAI). La conservazione dei 90 giorni (§10-ter) diventa il valore di partenza, dalla consegna, modificabile dall'amministratore nel menu Impostazioni. I file stanno sul NAS del cliente, o sul disco della PGX o su un disco USB-C. Le prove si fanno sulla PGX 1 e con il partner anticipato, non con un reparto interno. Vedi la nota in testa al [design complessivo](2026-11-16-assistente-grafico-lucy-design.md).

## 1. Perché

Per l'operatore **la chat è Lucy**: è l'unico punto di contatto con il collega virtuale. Deve dare la sensazione di parlare con un collega di prestampa, non di usare un pannello di controllo. Deve funzionare **su browser diversi** (Chrome, Edge, Firefox, Safari) dai PC del reparto e, in futuro, dei clienti, senza installare nulla.

## 2. Decisioni dell'utente

- **Solo conversazione.** Niente pannelli fissi o cruscotti. Anteprime, correzioni ed esempi visivi compaiono **dentro la conversazione e solo su richiesta dell'operatore** ("Lucy, fammi vedere il logo a bassa risoluzione", "fammi vedere prima e dopo l'abbondanza"). **Nessuna eccezione**: neanche quando Lucy chiede il permesso di correggere mostra il prima/dopo di sua iniziativa.
- **Conversazione continua per operatore, con un fascicolo per lavoro** (opzione C): una sola conversazione per operatore, divisa per giorni e con ricerca; ogni file o cartella controllato apre un **fascicolo** richiamabile.
- **Fascicoli del reparto, conversazioni personali:** tutti gli operatori vedono e riprendono i fascicoli; le conversazioni le vedono solo l'operatore e Lucy; la memoria (preferenze dei clienti, "come fare") è comune.
- **Approccio tecnico A:** applicazione web vera con interfaccia (React + TypeScript) e server di Lucy (Python) separati, test automatici sui tre motori dei browser.

## 3. Obiettivi

1. Chat in cui le risposte di Lucy compaiono mentre le scrive.
2. Trascinamento di **file e cartelle** in tutta la finestra (e pulsante 📎 per chi non trascina), anche file da GB, con caricamento a pezzi che riprende dopo un'interruzione.
3. Messaggi visivi su richiesta: dettaglio, pagina, prima/dopo, esempio (§6).
4. Fascicoli per lavoro, apribili da un collegamento nel messaggio o chiedendolo a Lucy.
5. Lucy "torna" da sola quando un lavoro in sottofondo finisce.
6. Segnalazioni parlando o con 👎 sul messaggio.
7. Accesso con nome utente.
8. Funziona e viene **verificata automaticamente** su Chromium (Chrome/Edge), Firefox e WebKit (Safari).

## 4. Non obiettivi (prima versione)

App per telefono; accesso da internet; collegamento agli account Windows del dominio; chat tra operatori; più lingue (solo italiano, ma testi dell'interfaccia raccolti in un solo posto per tradurli in futuro); modifica dei profili dalla chat; amministrazione completa (basta un'area minima per creare utenti).

## 5. Anti-obiettivi

- Lucy che riempie la chat di immagini, tabelle o codici non richiesti.
- Un'interfaccia che sembra ChatGPT con un logo diverso.
- Un caricamento da GB che si perde se cade la rete o si chiude la scheda per sbaglio senza avviso.
- Colori dell'interfaccia che falsano la percezione delle anteprime.
- Funzioni che vanno su Chrome e si rompono su Safari o Firefox senza che nessuno se ne accorga.

## 6. Esperienza

### 6.1 Schermo

```
┌───────────────────────────────────────────────────────────┐
│ Lucy                               🔍  📁 Fascicoli  Marco ▾│
├───────────────────────────────────────────────────────────┤
│                    ── martedì 17 novembre ──              │
│  Lucy: Ho controllato i 12 file della cartella Rugiada.   │
│        10 sono a posto. In P04 c'è un logo a 96 ppi …     │
│        📁 Rugiada P04                                       │
│                                                           │
│              Marco: fammi vedere il logo a bassa risol.   │
│                                                           │
│  Lucy: Eccolo, in basso a destra a pagina 1:              │
│        ┼─────────────────────┼                            │
│        │   [ritaglio logo]   │  96 ppi effettivi          │
│        ┼─────────────────────┼  minimo 150 ppi            │
│        Hai un originale migliore o lo segnalo al cliente? │
├───────────────────────────────────────────────────────────┤
│ 📎  Scrivi a Lucy… (o trascina file e cartelle qui)    ➤  │
└───────────────────────────────────────────────────────────┘
```

- Una colonna di conversazione, larghezza di lettura contenuta (righe sotto gli 80 caratteri), allineata a sinistra.
- In alto solo: ricerca nella conversazione, elenco dei fascicoli, utente.
- Trascinando file sopra la finestra, tutta la finestra diventa zona di rilascio, con il messaggio "Rilascia per darli a Lucy".
- Mentre un caricamento è in corso, una riga sopra il campo di scrittura mostra file e avanzamento; chiudere la scheda chiede conferma.

### 6.2 Messaggi

- **Testo** di Lucy e dell'operatore. Lucy può usare elenchi brevi e grassetto; niente tabelle lunghe se non richieste.
- **Risposte rapide** (scelta di Claude): quando Lucy fa una domanda chiusa ("devo convertirli io?") sotto il messaggio compaiono 2–3 pulsanti ("Sì, convertili" · "No" · "Fammi vedere prima"); premerli equivale a scrivere quella frase. Si può sempre rispondere a parole.
- **Collegamento al fascicolo** (📁 nome): apre il fascicolo.
- **Messaggi visivi, solo su richiesta:**
  - *Dettaglio*: ritaglio della zona del problema con le misure del motore accanto;
  - *Pagina*: pagina intera con il problema evidenziato (come il report annotato);
  - *Prima/dopo*: le due versioni con un cursore da trascinare, oppure affiancate;
  - *Esempio*: immagine da una scheda "come fare".
  Ogni immagine si apre a tutto schermo con zoom e spostamento; i file grandi si vedono a tasselli (immagini preparate dal motore a più risoluzioni).
- **Avanzamento di un lavoro**: Lucy lo dice a parole quando l'operatore chiede ("a che punto sei?") e quando finisce.
- **Allegati di Lucy**: report PDF, file corretti, scaricabili.

### 6.3 Fascicolo

Si apre sopra la conversazione (pannello che si chiude per tornare a parlare). Contiene: nome, file, esiti dei controlli, domande e risposte, correzioni fatte con i file prodotti, report, segnalazioni, chi ci ha lavorato. È il "caso" del motore arricchito con i riferimenti alla conversazione. Da qui si possono scaricare file e report; per agire si torna a parlare con Lucy ("rifallo con il profilo X").

### 6.4 Lucy torna da sola

A lavoro finito Lucy scrive in chat. Se la scheda non è in primo piano: notifica di sistema (se l'operatore l'ha permessa) e titolo della scheda "(1) Lucy".

### 6.5 Segnalazioni

Parlando ("Lucy, questo è sbagliato") oppure con 👎 che compare passando sul messaggio di Lucy e apre un campo per la nota. La segnalazione registra il contesto (§6.6 del design complessivo).

### 6.6 Accesso

Nome e password, sessione che dura la giornata di lavoro. Un responsabile crea gli utenti da un'area minima di amministrazione.

## 7. Aspetto (proposta di Claude, da mostrare in bozze prima di costruire)

Riferimento: il banco di prestampa, non le app di chat.

- **Grigio neutro per le immagini:** le anteprime stanno su un intorno grigio neutro senza dominanti (principio della ISO 3664 per giudicare i colori), mai su colori o toni caldi.
- **L'elemento memorabile:** le immagini di Lucy sono incorniciate con **crocini di taglio** e una riga di misure, come una bozza di stampa; tutto il resto è sobrio.
- **Due voci:** Lucy in un carattere con grazie da lettura (**Literata**), l'operatore e l'interfaccia in un senza grazie molto leggibile (**Atkinson Hyperlegible Next**), cifre tabellari per le misure. Licenze OFL, file dei caratteri serviti dal PGX (nessuna chiamata esterna).
- **Colori:** base neutra chiara senza dominante; testo quasi nero neutro; un solo colore d'azione ispirato al ciano di quadricromia; il magenta solo per evidenziare i problemi sulle immagini (come le annotazioni del report). Valori esatti da fissare con le bozze, con contrasto accessibile (WCAG AA).
- **Movimento:** solo come risposta a un'azione (apertura del fascicolo, ingrandimento); nessuna animazione decorativa; rispetto di "riduci movimento".
- **Qualità minima:** uso completo da tastiera con focus visibile, lettori di schermo, finestra stretta fino a un portatile da 13".

**Scelta dell'utente (2026-11-16):** variante **D** = impaginazione della B "Foglio di lavoro" (ora a margine, fumetto neutro per l'operatore, immagini grandi, fascicolo a tutto schermo) con i colori della C "Tavolo luminoso" (interfaccia scura neutra #262626, testo #E6E6E6, azione ciano chiaro #6CC4EE, immagini su grigio neutro #767676 con crocini chiari, magenta #FF7AC6 per i problemi). Riferimento: `docs/bozze/2026-11-16-chat-lucy/variante-d.html`. **Carattere dell'interfaccia: Atkinson Hyperlegible Next confermato** (decisione dell'utente), anche con lo zero barrato: distingue lo 0 dalla O nei nomi dei file.

## 8. Architettura

```
Browser (React + TypeScript)
   │  HTTPS: API JSON · flusso eventi (risposte, avanzamento) · caricamento a pezzi
   ▼
Server di Lucy (Python, FastAPI) ── orchestratore LLM (tool calling) ── vLLM (Qwen3.6, API OpenAI)
   │                                 │
   ├── motore (libreria: analisi, azioni, rendering anteprime e tasselli)
   └── PostgreSQL (utenti, conversazioni, fascicoli, memoria, segnalazioni) · file su disco
```

- **Interfaccia:** React + TypeScript, costruita con Vite; un'unica applicazione servita come file statici dal server di Lucy.
- **Server di Lucy:** Python/FastAPI, nuovo pacchetto accanto al motore (lo usa come libreria; il server 3003 di MasterFLOW resta separato).
- **Risposte in tempo reale:** flusso di eventi dal server (Server-Sent Events) per il testo che arriva e per gli avvisi di lavoro finito; i messaggi dell'operatore con normali richieste HTTP. Se la connessione cade, il browser si ricollega e recupera ciò che ha perso.
- **Caricamenti grandi:** a pezzi con ripresa (protocollo aperto tipo *tus* o equivalente), scritti a flusso su disco senza riempire la memoria; cartelle trascinate lette con le API del browser che percorrono le sottocartelle (supportate da Chromium, Firefox, Safari).
- **Immagini:** il motore prepara ritagli, pagine e prima/dopo; per lo zoom delle immagini grandi, tasselli a più risoluzioni.
- **Messaggi visivi tramite strumenti:** Lucy mostra un'immagine chiamando uno strumento (`mostra_dettaglio`, `mostra_pagina`, `mostra_prima_dopo`, `mostra_esempio`) che il server trasforma in un messaggio visivo. La regola "solo su richiesta" sta nella persona di Lucy ed è verificata dalla batteria di conversazioni di prova.
- **Sicurezza:** sessione con cookie sicuro, protezione CSRF, controllo dell'origine (come nel server attuale), limiti di dimensione configurabili, nessuna risorsa caricata da internet.

## 9. Test

- Unità e componenti per l'interfaccia; test del server come per il motore.
- **Playwright** su Chromium, Firefox e WebKit: accesso, invio di un messaggio, trascinamento di file e cartella, caricamento interrotto e ripreso, messaggio visivo con zoom, apertura del fascicolo, ricollegamento del flusso.
- Prove a mano su Safari reale (Mac) ed Edge (PC Windows del reparto).

## 10. Ordine di costruzione proposto

1. Bozze visive (2–3 varianti) da approvare.
2. Scheletro: server di Lucy, accesso, conversazione con risposte in tempo reale da vLLM (o da un modello finto nei test).
3. Trascinamento e caricamento a pezzi; fascicolo creato dall'analisi del motore.
4. Messaggi visivi e visore con zoom.
5. Risposte rapide, correzioni con le azioni esistenti, notifiche, segnalazioni.
6. Test sui tre browser e prova con il reparto.

## 10-bis. Scelte di Claude dopo la revisione (correggibili)

- **Perimetro di questo design:** chat + server di Lucy con uno **scheletro di strumenti** (avvia analisi, stato del lavoro, applica una correzione tra quelle esistenti, mostra_dettaglio / mostra_pagina / mostra_prima_dopo / mostra_esempio) e una **prima versione della persona**. Memoria completa, batteria di prova e affinamento della persona hanno design propri; qui ci sono solo i punti di aggancio.
- **Cosa vede un collega in un fascicolo altrui:** esiti, decisioni con autore e motivazione, correzioni, file e report (come il caso del motore); **nulla del testo della conversazione**. Lucy, parlando con Anna, usa il fascicolo e non la conversazione di Marco.
- **Contesto passato al modello** a ogni turno: messaggi di oggi, un breve riassunto dei giorni precedenti, il fascicolo citato, le voci di memoria pertinenti. Dettagli nel design della memoria.
- **Sviluppo prima dei PGX:** su Mac con un modello finto nei test e LM Studio (già installato, interfaccia compatibile OpenAI) per le prove a mano; PostgreSQL e contenitori Docker fin da subito, uguali a quelli che andranno sui PGX. Il server 3003 di MasterFLOW resta su SQLite e non si tocca.
- **Bozze visive:** il piano si ferma dopo le bozze; si costruisce solo dopo il sì dell'utente.
- **Ciclo dell'agente (confermato dall'utente):** libreria per agenti collaudata (OpenAI Agents SDK o Pydantic AI, licenza MIT) invece di un ciclo scritto da zero; **nessuno strumento di terminale o di modifica di file arbitrari** (il contenuto dei PDF dei clienti non è affidabile); motore e azioni esposti anche come **server MCP**, per provarli con harness collaudate (Codex, Qwen Code, Claude Code) e poter cambiare ciclo in futuro. Scelta tra le due librerie con una prova su Qwen.

## 10-ter. Decisioni dell'utente dopo la revisione

- **Fascicolo per consegna:** tutto ciò che l'operatore dà a Lucy in una volta (una cartella o più file) è un fascicolo; dentro, ogni file ha la sua scheda (il `Case` del motore). Esiti aggregati, correzioni e scaricamenti a livello di consegna e di singolo file. Nell'esempio: fascicolo "Rugiada", scheda "P04".
- **Conservazione 90 giorni** per originali, file corretti, tasselli e anteprime grandi; poi restano fascicolo, esiti, decisioni e anteprime piccole (come già previsto per i casi del motore). Valore configurabile.
- **Ciclo dell'agente:** libreria collaudata senza terminale, motore come server MCP (confermato).

Scelte di Claude per i punti rimasti aperti (correggibili):
- **Peso massimo:** limite configurabile, predefinito **20 GB per file** (le carte da parati raster arrivano a diversi GB); spazio disco controllato prima di accettare un caricamento, con messaggio chiaro se manca.
- **Disco dei PGX:** da leggere sull'etichetta all'arrivo (il 30KL esiste con 1, 2 o 4 TB); la conservazione si adatta.
- **Certificato HTTPS:** se il reparto ha già un'autorità di certificazione interna si usa quella; altrimenti Lucy ne crea una propria, da installare una volta sui PC del reparto. Si decide all'installazione dei PGX.

## 11. Lasciato a chi realizza

Librerie dell'interfaccia (gestione stato, componenti), libreria di zoom (licenza permissiva), formato degli eventi, schema delle tabelle, struttura delle cartelle del progetto, strumenti di build.
