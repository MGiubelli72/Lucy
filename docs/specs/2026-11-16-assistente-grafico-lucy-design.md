# Assistente grafico "Lucy" — design complessivo

Data: 2026-11-16 · Stato: approvato dall'utente il 2026-11-16 · Contesto: [documento di progetto](../../2026-10-29-operatore-grafico-virtuale-design.md) (approvato dalla direzione il 2026-11-02), motore 1A/1A-bis, report operatore, server minimo (porta 3003).

Questo documento descrive il **quadro complessivo** dell'assistente grafico e la sua **prima versione** per il reparto interno. I pezzi grandi (chat, correzioni, memoria, cervello) avranno ciascuno un proprio design e un proprio piano.

"Lucy" è il nome di lavoro usato dall'utente negli esempi; il nome definitivo è da decidere.

> **03/12/2026, allineamento ai documenti di Andrea** (esportazione v2 del 01/12, aggiunte A01–A21). Dove questo documento dice cose diverse, valgono queste:
> - **Nomi:** la soluzione si chiama **Graphic AI**, l'assistente in chat **Lucy**, anche verso i clienti (A02; marchi da sottoporre al consulente).
> - **Niente «cervello» con anteprime o file:** verso la sede (PGX master) viaggiano solo regole, conoscenza, risultati di prova e numeri, mai file, anteprime o estratti (principio 1). Due eccezioni decise da Andrea: file delle installazioni Enfocus con consenso scritto specifico, per i casi di prova; il team che guarda a schermo un file sulla PGX di un partner, con il suo permesso volta per volta, senza scaricarlo. §1 e §6.9 vanno letti così.
> - **Niente reparto interno come primo tester:** non ci sono grafici interni. Il primo cliente è il **partner anticipato** (PGX a marzo 2027); **PGX 1** per collaudo e dimostrazioni, **PGX 2** per lo sviluppo (§4: la scelta A resta, cambia l'uso della PGX 1).
> - **Collegamenti verso l'esterno:** verso la sede escono, sempre in uscita dalla PGX del cliente e in un formato fisso e controllato, solo licenza, versione e numeri di utilizzo e monitoraggio (codici, mai nomi di file né contenuti). Sostituisce «solo rete locale» del §7.
> - **File e conservazione:** file sul NAS del cliente quando c'è, altrimenti sul disco della PGX o su un disco esterno USB-C (A04); conservazione impostata dall'amministratore, partenza 90 giorni dalla consegna (A03).
> - **Modello:** criterio vincolante «nessun rifiuto, nessuna predica sul contenuto»; si possono usare più modelli insieme, purché siano gli stessi per tutti i clienti e li aggiorni solo la sede.
> - **Codice:** il codice esistente resta in italiano; per il nuovo decide il tech lead (Fabio).

## 1. Perché

Il motore di preflight esiste e funziona (controlli, report, server). Manca la parte che lo rende un **collega**: l'utente non vuole un prodotto del tipo "trascino un file in una hotfolder e aspetto che esca da una cartella" (Enfocus Switch/PitStop Server), ma un **rapporto diretto con un collega virtuale di prestampa**, con cui si parla in chat in linguaggio naturale.

Esempio dell'utente (illustrativo, non un caso reale):

> Marco fa il login.
> — Buongiorno Marco, cosa facciamo oggi?
> — Ciao Lucy, ti allego una cartella da controllare con il profilo Editoria.
> — Ottimo, procedo con il controllo e ti dico cosa trovo…
> — Marco, ho trovato dei file con il testo non in K100, devo convertirli io?
> — Sì Lucy, salva il risultato nella mia cartella F:\Marco output.

**Novità rispetto al documento approvato** (decisioni dell'utente del 2026-11-16):

- il sistema diventerà un **prodotto da vendere**: ogni cliente avrà una postazione Lenovo ThinkStation PGX (30KL000CIE) con un modello più piccolo, la chat e il server di preflight;
- quando l'assistente del cliente non sa cosa fare (lavoro nuovo, file con un problema particolare) invia una richiesta al **"cervello" in sede** (Soltech), dove ci sono un modello più grande, la conoscenza comune e il team di sviluppo;
- dal cervello tornano **sia la risposta al singolo caso sia aggiornamenti per tutti i clienti**;
- non è pensato come concorrente di Enfocus: l'esperienza è diversa (collega, non automazione a cartelle);
- ~~il primo tester è il **reparto interno**, appena i due PGX sono configurati.~~ *(03/12: il primo cliente è il partner anticipato, vedi nota in testa.)*

Da comunicare alla direzione: cambia il vincolo "i file dei clienti non lasciano mai il laboratorio" (vedi §7) e l'hardware di produzione (PGX invece di Mac Studio M5 Ultra).

## 2. Obiettivi

**Del prodotto (quadro complessivo):**

1. Una chat in cui l'operatore parla con un collega virtuale che ha nome, tono costante e lo riconosce (accesso con nome utente).
2. Trascinamento di file e cartelle nella chat; analisi secondo un **profilo** (= ricetta del motore) scelto a parole ("con il profilo Editoria").
3. Lavoro **asincrono**: Lucy elabora una cartella in sottofondo, si continua a parlare, lei torna quando ha qualcosa da dire.
4. Oltre all'analisi, **correzioni**: Lucy propone, l'operatore conferma ("devo convertirli io?" → sì), oppure il profilo le autorizza in automatico.
5. Lucy legge e salva **dove lavorano gli operatori** (cartelle di rete), non solo nella sua macchina.
6. **Memoria** del "come fare" e del "cosa non funziona", oltre alla case history già prevista.
7. **Sviluppo continuo** mentre una versione è in produzione; rilasci controllati.
8. **Raccolta delle problematiche** rilevate in produzione e loro correzione.
9. In futuro: postazioni presso i clienti che chiedono aiuto al cervello in sede e ricevono aggiornamenti.
10. Scelta del modello LLM basata su prove misurate.

**Della prima versione (reparto interno):** obiettivi 1–8 e 10 su una sola postazione di produzione; il 9 è progettato ma non costruito.

## 3. Non obiettivi (prima versione)

- Cervello in sede, invio di richieste di aiuto, distribuzione degli aggiornamenti ai clienti (progettati qui, costruiti quando ci sarà un secondo sito).
- Collegamento dei due PGX per un unico modello grande.
- Programma da installare sul PC degli operatori.
- Accesso da internet.
- Fatturazione, licenze del prodotto, installazione presso clienti.
- Addestramento del modello decisionale (Valen, fase 3 del documento di progetto).

## 4. Anti-obiettivi

È un fallimento, anche se tecnicamente funziona, se:

- Lucy sembra un modulo con un campo di testo: risposte da report, elenchi di codici, gergo tecnico del motore (`trasparenze.sovrastampa_bianco`) invece di frasi da collega;
- Lucy **modifica un file senza permesso** o sovrascrive l'originale;
- Lucy **inventa** un risultato che il motore non ha prodotto (l'LLM parla, il motore verifica: ogni affermazione sui file viene da uno strumento);
- un esperimento di sviluppo ferma o rallenta il reparto;
- un problema segnalato dagli operatori si perde;
- i dati dei clienti finali di un'azienda finiscono nella conoscenza comune condivisa con altri clienti.

## 5. Approcci considerati (uso dei due PGX)

| | Approccio | Pro | Contro |
|---|---|---|---|
| **A** ✅ | **PGX 1 produzione, PGX 2 sviluppo**, configurazione identica | Il reparto prova *esattamente* il prodotto che si venderà (un PGX, modello entro 128 GB); gli esperimenti non toccano chi lavora | Niente modello oltre 128 GB per ora |
| B | I due PGX collegati (~256 GB) come un sistema unico, sviluppo e produzione in contenitori | Modello più grande e Lucy più brava da subito | Il reparto prova qualcosa di diverso dal prodotto; le prove pesanti disturbano la produzione |
| C | PGX collegati per la produzione, sviluppo su Mac/PC Windows | Massima potenza per il reparto | Sviluppo su architetture diverse (x86/Apple, senza GPU NVIDIA): sorprese in produzione |

**Scelto dall'utente: A.** Quando servirà il cervello, i due PGX potranno essere collegati (cavo QSFP112 a 200 Gb/s) o si aggiungerà una macchina.

## 6. Architettura

### 6.1 Componenti

```
 Browser degli operatori (PC Windows/Mac in rete locale)
        │  HTTPS, accesso con nome utente
        ▼
 ┌──────────────── PGX (produzione) ────────────────┐
 │  Lucy (app web + orchestratore della conversazione) │
 │     │ strumenti (tool calling)                      │
 │     ├─► Motore di preflight (server 3003 esistente) │
 │     ├─► Correzioni (nuovi moduli del motore)        │
 │     ├─► Memoria (personale, locale, comune)         │
 │     └─► Segnalazioni                                │
 │  Server del modello (API compatibile OpenAI)        │
 │  Cartelle di rete montate (SMB) · dati locali       │
 └────────────────────────────────────────────────────┘
        ┆ in futuro: richieste di aiuto / aggiornamenti
        ▼
 Cervello in sede (Soltech)
```

- **Lucy**: applicazione web servita dal PGX, aperta dal browser. Contiene la chat, la persona, gli utenti, la gestione dei lavori in sottofondo e l'orchestrazione dell'LLM (il modello chiama strumenti; i risultati degli strumenti tornano al modello che risponde all'operatore).
- **Motore**: quello esistente, usato tramite il server su porta 3003 o come libreria. Resta deterministico: è lui che verifica i file.
- **Server del modello**: un servizio che espone un'API compatibile OpenAI (vLLM, llama.cpp o simile sul PGX; da scegliere in base alle prove). Cambiare modello non richiede modifiche al codice di Lucy.
- Tutto in **contenitori Docker**, gli stessi su PGX 1 e PGX 2 (scelta tecnica di Claude).

### 6.2 La conversazione

- **Persona**: nome, tono e regole di comportamento in un testo di sistema versionato. Lucy parla in modo naturale, riassume, chiede solo ciò che serve, dice "non lo so" quando non lo sa.
- **Accesso con nome utente**: Lucy saluta per nome e usa la memoria personale (cartelle, abitudini, lavori in corso).
- **Profili**: ogni profilo è una ricetta del motore con nome e descrizione comprensibili ("Editoria", "Grande formato"…). Oggi esistono `grande_formato` e varianti; i profili mancanti (Editoria, Packaging…) si aggiungono come ricette. Ogni cliente potrà adattarli.
- **Lavori in sottofondo**: una cartella diventa un gruppo di lavori; Lucy riporta i risultati quando sono pronti e aggrega ("12 file a posto, 3 con il testo non in K100").
- **Decisioni**: le decisioni `chiedi` del motore diventano domande di Lucy; le risposte dell'operatore vengono registrate nel caso con autore e motivazione (come già previsto in 2.9 e 2.10 del documento di progetto).
- I report PDF esistenti (normale e annotato) restano: Lucy li produce e li allega quando servono.

### 6.3 Accesso ai file

Scelta di Claude, accettata dall'utente: Lucy si adatta al cliente.

- **Sempre**: trascinamento nella chat (caricamento sul PGX, risultati scaricabili).
- **Dove il cliente le ha**: cartelle di rete (SMB) configurate all'installazione e montate dal PGX; Lucy legge e salva lì, senza copie, anche per file da GB.
- **Mai** sovrascrivere l'originale: i risultati delle correzioni vanno in una cartella di uscita indicata dall'operatore o predefinita per lui.

### 6.4 Correzioni

- Ogni correzione è un **modulo del motore** (come i controlli): parametri con schema, descrizione leggibile dall'LLM, verifica del risultato (rianalisi dopo la correzione e confronto prima/dopo).
- Si eseguono solo con il sì dell'operatore o se il profilo le autorizza (`correggi` nella politica).
- **Struttura (proposta di Claude):** azioni singole = *selettore* (testo, tracciati, immagini, colore/tinta, pagina, area, livello) + *operazione* (cambia colore, sovrastampa, converti spazio colore, rinomina tinta, imposta box, aggiungi abbondanza, rimuovi, converti in tracciati); **liste di azioni** con nome in JSON, come le ricette; ogni problema dei controlli indica le correzioni possibili. Lucy **non scrive codice PDF**: usa solo azioni esistenti con parametri validati; può proporre una nuova lista composta da azioni esistenti, che il team approva e che diventa una scheda "come fare".
- **Prime correzioni per il grande formato** (scelta dell'utente, i problemi corretti più spesso a mano oggi): (1) **abbondanza mancante o da modificare**; (2) **rinomina dei tracciati di taglio** (tinta di taglio con il nome atteso, es. CutContour); (3) **testo convertito in tracciati** (solo con font incorporati; altrimenti Lucy lo dice); (4) **nero in K100**. Ordine e dettagli nel design dedicato. *"Elimina sfondo" tolto per ora (decisione dell'utente).*
- L'elenco completo e la priorità si decidono nel design dedicato, usando come riferimento funzionale le correzioni di PitStop (come per i controlli: si studia il comportamento, non si copia il codice).
- Le librerie restano a licenza permissiva (niente AGPL).

### 6.5 Memoria

Due livelli (proposta di Claude, accettata dall'utente):

- **Locale** (resta sempre presso il cliente): utenti e loro preferenze, clienti finali e loro richieste ("Rossi vuole sempre 5 mm di abbondanza"), case history dei lavori, conversazioni.
- **Comune** (in futuro distribuita a tutte le postazioni, validata dal team): conoscenza di mestiere senza nomi né dati commerciali.
  - **"Come fare"**: procedure ("per un catalogo con filetti sottili…", "come si prepara un file per la fustella").
  - **"Cosa non funziona"**: problemi noti e loro soluzione ("i PDF esportati da X hanno questo difetto"), limiti noti del motore.

Nella prima versione entrambi i livelli stanno sul PGX di produzione; la memoria comune si scrive e si valida dal team (da chat o da un'interfaccia semplice) ed è già separata, così potrà essere distribuita senza riorganizzare i dati. Lucy consulta la memoria prima di rispondere e, quando impara qualcosa in conversazione, **propone** una voce che un responsabile approva.

**Tipo di memoria — archivio misto (scelta dell'utente: opzione A):**

- **Principio:** la memoria sta **fuori dal modello**. Il modello cambierà più volte e la memoria non deve perdersi; niente riaddestramento del modello per "insegnargli" i fatti (lento, non ispezionabile, non cancellabile). Il riaddestramento resta per il modello decisionale della fase 3.
- **Fatti certi in tabelle**: utenti, clienti finali, preferenze, cartelle per utente. Lucy li legge senza interpretazione.
- **Schede di testo** per "come fare" e "cosa non funziona": titolo, testo, esempi, autore, data, stato (proposta / approvata / ritirata), livello (locale / comune). Leggibili e modificabili dal team.
- **Ricerca per significato** (embedding) sulle schede e sulla case history, così Lucy trova la scheda giusta anche con parole diverse; un piccolo modello di embedding gira accanto al modello principale.
- **Un solo database**: PostgreSQL con estensione vettoriale (pgvector), con salvataggi regolari; la separazione locale/comune è un campo dei dati, non due archivi diversi.
- Opzioni scartate: solo schede con ricerca per parole (le preferenze diventano testo da interpretare, sinonimi persi); grafo della conoscenza (sproporzionato per il volume previsto).

### 6.6 Raccolta delle problematiche in produzione

- L'operatore può segnalare **parlando** ("Lucy, questo è sbagliato", "non hai visto il font mancante") o con un pulsante sul messaggio.
- Ogni segnalazione salva automaticamente: conversazione, caso, versione di Lucy/motore/modello/profilo, file coinvolto (riferimento) e nota dell'operatore.
- Si aggiungono le segnalazioni automatiche: errori del motore, tempi scaduti, strumenti falliti, risposte dell'LLM non valide.
- Le segnalazioni finiscono in un elenco consultabile dal team di sviluppo, con stato (nuova, presa in carico, corretta in versione X, non è un problema).
- Ogni segnalazione corretta produce, quando possibile, un **caso di prova** (file + esito atteso) che entra nella suite del motore o nella batteria di conversazioni di prova, così il problema non torna.

### 6.7 Sviluppo, prova, produzione

- **PGX 2 (sviluppo/prova)**: si costruisce e si prova la nuova versione (suite del motore, batteria di conversazioni, file reali).
- **Rilascio**: una versione è un insieme di contenitori con numero di versione; passare a produzione significa installarla sul PGX 1 in un momento concordato, con la possibilità di **tornare alla versione precedente** in pochi minuti.
- I dati (memoria, casi, segnalazioni) stanno fuori dai contenitori e sopravvivono agli aggiornamenti; le modifiche al loro formato si applicano con migrazioni.
- Lo stesso meccanismo servirà in futuro per aggiornare le postazioni dei clienti.

### 6.8 Scelta del modello

- Requisiti: sta in 128 GB insieme al resto (motore, rendering, modello di embedding, database), licenza che permette l'**uso commerciale**, buon uso degli strumenti (tool calling), buon italiano, velocità accettabile in chat, **comprensione delle immagini** (decisione dell'utente: Lucy deve vedere le anteprime).
- **Lucy vede le anteprime**: oltre ai risultati del motore, guarda le anteprime delle pagine e dei dettagli e può notare ciò che un operatore nota a occhio (logo sgranato, taglio strano, testo vicino al bordo, colore sospetto). Queste osservazioni sono presentate come **impressioni**, distinte dalle misure del motore ("mi sembra…", con proposta di verifica), e non cambiano da sole l'esito del preflight.
- **Budget di memoria:** con 5 conversazioni, motore, database e embedding, al modello restano circa **60–80 GB** (pesi + contesto).
- **Velocità:** la memoria del GB10 è veloce per un desktop ma molto meno di una GPU da data center; contano soprattutto i **parametri attivi per parola**. I modelli MoE (molti parametri, pochi attivi) sono nettamente più rapidi dei modelli densi della stessa qualità. Formato preferito: **NVFP4** o FP8 su vLLM, già usati sul DGX Spark (stesso chip del PGX).
- **Rosa scelta da Claude (2026-11-16, da ricerca web su guide e forum; licenze e versioni da verificare sulle schede ufficiali prima delle prove):**
  1. **Qwen3.6-35B-A3B** — *candidato principale.* Apache 2.0; MoE con ~3B attivi, quindi molto veloce; immagini supportate; ricette vLLM già pubbliche per il DGX Spark anche con molti utenti insieme; chiamata agli strumenti con parser dedicato. Rischio: qualità di ragionamento inferiore ai modelli più grandi.
  2. **Nemotron 3.5 Super VL 120B-A12B (NVFP4)** — *sfidante di qualità.* NVIDIA, licenza OpenMDW-1.1 (uso commerciale, da confermare); visione, documenti e uso di strumenti pensati per agenti; gira su un singolo DGX Spark. Rischi: ~12B attivi (più lento), memoria per il contesto più stretta con 5 utenti.
  3. **Gemma 4 31B** — *confronto sull'italiano e sulla visione.* Apache 2.0; denso, quindi più lento sul GB10.
  - Scartati per ora: gpt-oss-120b (solo testo), modelli che richiedono quantizzazioni aggressive per stare in 128 GB.
- **Decisione dell'utente (2026-11-16):** per ora **Qwen3.6-35B-A3B su vLLM**. Quantizzazione: **FP8** (checkpoint ufficiale Qwen; decisione dell'utente), **NVFP4** provato in parallelo nella batteria per la velocità; contesto (KV cache) in FP8. Gli altri candidati restano come alternative se Qwen non supera le soglie.
- **Embedding:** un modello piccolo multilingue con licenza permissiva (es. Qwen3-Embedding piccolo o bge-m3), scelta finale nel design della memoria.
- **Criterio:** decide la batteria di prova (§9-bis). Se vince Qwen3.6 per velocità ma Nemotron per qualità, si valuta Nemotron per i casi difficili e Qwen per la conversazione.
- Si confrontano 2–3 candidati open weight con una **batteria di conversazioni di prova** (già prevista in 2.11 del documento di progetto): scelta corretta degli strumenti, nessun risultato inventato, domande al momento giusto, qualità dell'italiano, tempi di risposta. Decidono i numeri.
- Se un modello solo non basta, si valuta un modello piccolo e veloce per la conversazione più uno grande per i casi difficili.

### 6.9 Futuro: cervello in sede e postazioni dei clienti

Progettato ora, costruito dopo.

- La postazione del cliente invia al cervello una **richiesta di aiuto** quando non sa decidere.
- ~~**Cosa parte** (scelta di Claude, presa come accettata dall'utente, da confermare): dati dell'analisi e anteprime a bassa risoluzione; il **file intero solo con il consenso** dell'operatore del cliente.~~ *(03/12: superato dal principio 1 di Andrea: partono solo elementi leggibili e numeri, vedi nota in testa.)*
- Il team, aiutato dal modello grande, risponde al caso; se il caso insegna qualcosa di generale, diventa un aggiornamento di conoscenza comune o del software per tutti.
- Due ritmi di aggiornamento: **conoscenza** (frequente, senza toccare il programma) e **software** (versioni provate in sede).
- La memoria locale dei clienti non esce mai.

## 7. Vincoli

- Hardware: due Lenovo ThinkStation PGX (NVIDIA GB10, 128 GB di memoria unificata ciascuno, DGX OS = Ubuntu su ARM64). Il motore va verificato su Linux ARM64 (finora Mac e Windows x86).
- Licenze permissive per le librerie; modello con licenza commerciale.
- I file dei clienti finali restano presso il cliente salvo consenso (vale già per il reparto interno: tutto resta sul PGX in sede).
- Lingua: interfaccia e conversazione in italiano.
- ~~Rete: solo rete locale nella prima versione.~~ *(03/12: verso la sede solo licenza, versione e numeri, vedi nota in testa.)*
- **Carico massimo per postazione** (decisione dell'utente): fino a **5 operatori contemporanei** e **100 file al giorno**. Il server del modello deve servire 5 conversazioni insieme (elaborazione a lotti, es. vLLM) e la memoria per il contesto di 5 conversazioni va riservata dentro i 128 GB; i lavori del motore restano in coda con parallelismo limitato per non togliere memoria al modello.
- Il motore esistente non si riscrive: Lucy lo usa.

## 8. Prima versione: cosa contiene

1. Configurazione dei due PGX (accesso, contenitori, server del modello), motore verificato su ARM64.
2. Lucy: chat web, persona, accesso con nome utente, trascinamento di file e cartelle, profili, lavori in sottofondo, domande e decisioni registrate nei casi.
3. Accesso alle cartelle di rete del reparto.
4. Prime correzioni (almeno il testo in K100).
5. Memoria locale e comune ("come fare", "cosa non funziona") con voci proposte da Lucy e approvate.
6. Segnalazioni dalla chat e automatiche, elenco per il team.
7. Percorso di rilascio sviluppo → produzione con ritorno alla versione precedente.
8. Batteria di conversazioni di prova e scelta del modello.

## 9. Ordine dei lavori proposto

Ogni punto ha il suo design (se serve) e il suo piano, e parte solo con il via dell'utente.

1. **Configurazione dei PGX** e prova del motore su ARM64.
2. **Scelta del modello**: batteria di prova minima e confronto dei candidati (serve presto, condiziona tutto il resto).
3. **Lucy di base**: chat, persona, utenti, trascinamento, profili, lavori in sottofondo; segnalazioni dalla chat da subito, perché il reparto inizia a provare qui.
4. **Rilasci** sviluppo → produzione.
5. **Correzioni** (design dedicato).
6. **Memoria** (design dedicato).
7. **Cartelle di rete**.
8. In seguito: cervello, postazioni dei clienti.

## 9-bis. Scelte di Claude dopo la revisione (correggibili)

- **Accesso ai PGX:** come per il PC Windows di test, via SSH dal Mac; i comandi che richiedono la presenza fisica o credenziali (primo avvio, rete, utenti) li esegue l'utente su indicazione. Il passo 1 del piano parte quando le macchine sono accese e in rete; nel frattempo si può preparare la batteria di prova su Mac.
- **Batteria di prova:** le prime conversazioni le scrive Claude a partire dai casi reali già analizzati (Golinelli, Portatessera, PVC, carta da parati, ecc.) con gli esiti attesi; il reparto aggiunge e corregge conversazioni realistiche quando inizia a provare. Soglie iniziali: **nessun risultato inventato**, scelta corretta degli strumenti ≥ 90% delle prove, inizio della risposta entro ~5 s per i messaggi semplici, italiano giudicato naturale dal reparto su un campione. Se nessun modello con visione rispetta le soglie: architettura a due modelli (uno per la conversazione e gli strumenti, uno per guardare le anteprime).

## 9-ter. Decisioni dell'utente dopo la revisione (2026-11-16, «tutto corretto»)

- **Profilo del primo giorno:** solo **grande formato** (ricette esistenti); gli altri profili arrivano dopo.
- **MasterFLOW** continua a usare il server di preflight attuale (porta 3003) dove gira oggi; il motore di Lucy sul PGX è un'installazione separata, così i rilasci di Lucy non toccano MasterFLOW.
- **Cartelle di rete:** all'inizio basta caricare e scaricare dalla chat; le cartelle condivise arrivano al passo 7, con un **unico utente di servizio** nella prima versione (permessi per singolo operatore valutati in seguito).
- **ImpositionSystem** si esegue **dopo Lucy** (decisione dell'utente).

## 10. Lasciato a chi realizza

Linguaggio e framework dell'app web (preferenza: Python, come il motore, per riusarlo direttamente), formato del testo di persona, server del modello, schema dei dati della memoria e delle segnalazioni, autenticazione nella rete locale, struttura dei contenitori, formato della batteria di prova.
