# Allegato 3 — Documento completo: GRAPHIC AI — Istruzioni e base di partenza del progetto

Fonte: https://claude.ai/artifact/U4LwGYV5u9LswjHGR5K7SL (revisione 158, esportata il 01/12/2026)

Nov 24, 2026 · @Andrea Signorini

## Visione e obiettivi

GRAPHIC AI è un prodotto da installare presso i clienti: una postazione PGX con un operatore grafico virtuale che riceve, controlla, corregge e prepara i file di stampa grande formato, impara le esigenze di ogni cliente e migliora nel tempo grazie a un ciclo di validazione centrale. I file grafici non escono mai dalla rete del cliente.

Il punto di partenza è **LUCY**, il progetto già avviato internamente: motore di controllo, report e server esistenti diventano il nucleo del prodotto. Non abbiamo grafici interni: il primo cliente è uno dei partner, che riceve la postazione in anticipo, a marzo 2027 ("partner anticipato").

Non addestriamo un modello da zero. Costruiamo un **sistema**: modelli open-weight eseguiti in locale, un motore di controllo deterministico che misura e corregge, una memoria della conoscenza separata dal modello.

Gli obiettivi:

1. **Per i clienti:** ridurre tempi di presa in carico ed errori che arrivano in macchina, liberando gli operatori dai controlli ripetitivi.
2. **Per il prodotto:** partire con un volume di logiche e capacità grafiche già definite dal team, e farle crescere con i casi nuovi di ogni cliente.
3. **Per l'azienda:** codificare il know-how di prestampa in un patrimonio validato, versionato e vendibile.
4. **Per la fiducia:** garantire per costruzione che i file dei clienti restino nella loro rete.

## Modello del prodotto: PGX clienti e PGX master

Ogni cliente lavora su una propria PGX che parte con una release già ricca di logiche grafiche e cresce con le esigenze del cliente; una PGX master in sede raccoglie le novità da tutti, il team le valida, e quelle valide tornano a tutti i clienti con la release successiva.

> *[Diagramma interattivo non esportabile in Markdown: modello del prodotto · PGX clienti e PGX centrale — vedi il documento originale]*

Il ciclo trasforma i casi nuovi di ogni cliente in capacità per tutti, senza che un solo file lasci la rete del cliente.

**Tre livelli di novità presso il cliente**

| Livello | Esempio | Chi la crea | Come arriva agli altri clienti |
| --- | --- | --- | --- |
| Combinazione di mattoni esistenti | Nuova soglia, nuova regola, nuova sequenza di correzioni | Il cliente, con Lucy | Estensione candidata, validata in sede |
| Conoscenza | "Questo supporto vuole 5 mm di abbondanza" | Il cliente, approvata da un suo responsabile | Se generalizzabile, ripulita e validata |
| Mattone nuovo | Un controllo o una correzione mai previsti | Il team di sviluppo, in sede | Nuova versione del motore |

La postazione del cliente non scrive codice da eseguire sui PDF: un mattone nuovo arriva in sede come richiesta descritta a parole. Cosa può uscire e cosa resta è nella sezione Dati e privacy.

## Validazione delle nuove funzionalità

Una novità entra nella release solo dopo più livelli di verifica, e nessun file esce dalla rete del cliente. Collaudo da parte dei clienti (decisione di Andrea, 01/12/2026): una novità nata dalla richiesta di un cliente la collauda prima quel cliente sulla sua PGX, per verificare che il nuovo processo sia corretto; poi i clienti partner; solo dopo è validata ed entra in produzione per tutti. Si passa al livello successivo solo se i criteri sono rispettati.

| Livello | Dove | Cosa si verifica | Chi lavora |
| --- | --- | --- | --- |
| 1. Prove automatiche | In sede | Set di test fisso e file di prova sintetici: la novità funziona e non peggiora nulla | Nessuno: girano a ogni versione |
| 2. Partner anticipato | PGX del partner anticipato (da marzo 2027) | Uso reale su lavori veri: uno dei partner riceve la PGX a marzo 2027 e fa da primo cliente | I grafici del partner, nel lavoro normale; un grafico freelance a ore per i casi da verificare in sede |
| 3. Modalità ombra | PGX dei clienti | La novità gira in silenzio sui file reali e registra cosa avrebbe fatto, confrontandolo con ciò che ha fatto il grafico; tornano solo i numeri | Nessuno presso il cliente |
| 4. Clienti partner | Almeno 3 clienti partner | La novità compare nella sezione "Novità in prova" con istruzioni; il partner la prova in modalità "suggerisce" e risponde: funziona, imperfezione, non mi serve. Si misura anche quante proposte vengono accettate | Il cliente, nel lavoro normale |

Ogni novità ha uno stato che segue questi livelli: locale, candidata, in ombra, pilota, globale.

**La sezione "Novità in prova" sulla PGX dei partner**

Sulle PGX dei clienti partner le nuove funzionalità e logiche non entrano di nascosto nel flusso normale: compaiono in una sezione dedicata della pagina operatore, "Novità in prova", finché non sono validate.

- **Scheda di ogni novità.** Cosa fa e perché, su quali lavori si attiva, istruzioni per provarla, cosa controllare, esempi prima/dopo su file di prova della sede (non del cliente), versione e durata della prova.
- **Come si prova.** Il partner la accende su un lavoro, su un cliente o per un periodo; la novità propone e il grafico decide (modalità "suggerisce"); si spegne con un clic e non tocca mai il flusso normale senza conferma.
- **Tre risposte.** "Funziona" (voto di validazione); "Imperfezione" (segnalazione guidata: tipo di problema, gravità, descrizione libera, lavoro di riferimento); "Non mi serve" (utile per capire se la novità va in release base o resta un'opzione).
- **Cosa arriva in sede.** Solo elementi leggibili: esito, descrizione, numeri del controllo (misure, risoluzioni, profili), versione della novità. Mai il file. Se al team serve vederlo, lo guarda collegandosi alla PGX del partner con il suo permesso volta per volta, senza scaricarlo e lasciando traccia nel registro (eccezione al principio 1, decisione di Andrea, 01/12/2026).
- **Ritorno al partner.** Ogni segnalazione ha uno stato visibile nella sezione (ricevuta, in correzione, corretta nella versione X) e la versione corretta torna in prova.
- **Quando è validata.** Supera i criteri qui sotto con il voto dei partner e passa a "pilota", poi a "globale". Il registro delle prove e delle segnalazioni è anche la base per riconoscere l'impegno del partner nelle condizioni commerciali.

**Il collaudo dei clienti non sostituisce i controlli del team:** le prove automatiche in sede vengono prima; il collaudo del cliente che ha chiesto la novità e poi dei clienti partner conferma che il processo sia corretto sul lavoro reale (decisione di Andrea, 01/12/2026).

**Criteri per validare** (soglie da fissare per tipo di novità)

- Nessun peggioramento sul set di test.
- Accordo con le decisioni dei grafici sopra una soglia in modalità ombra (es. 90%).
- Un numero minimo di file osservati presso almeno 2–3 clienti diversi, per non generalizzare regole valide per uno solo.
- Tempo risparmiato o errori evitati, misurati.

**Chi valida**

- Oggi Jacopo Lomio, con il supporto di un grafico freelance a ore sui casi da verificare (non abbiamo grafici interni).
- In Fase 3, con le estensioni in arrivo da più clienti, si valuta un **operatore di prestampa esperto dedicato**: valida, costruisce set di test e file sintetici, cura la tassonomia dei difetti, fa da primo supporto ai clienti.
- Segnale per decidere: le estensioni candidate in coda superano quelle validabili in un ciclo di due settimane. Può avere senso anticipare l'ingresso all'inizio della Fase 3.

## Clienti partner

Almeno tre clienti accompagnano il progetto dalla Fase 1 fino al rilascio: aiutano ad analizzare la soluzione mentre evolve e a misurarne l'efficacia, e in cambio ricevono condizioni commerciali proporzionate all'impegno che hanno messo.

**Partner anticipato (decisione del 26/11/2026).** Non abbiamo grafici interni, quindi manca un reparto su cui provare il prodotto prima dei clienti. Uno dei tre partner riceve la PGX già a marzo 2027 e fa da primo cliente: uso reale, prime misure, caso di studio. In cambio ottiene condizioni migliori degli altri due. In sede un grafico freelance a ore verifica i casi dubbi. Va scelto e firmato entro febbraio 2027; se non si trova, il ripiego è anticipare il grafico di validazione previsto a inizio F3.

**Chi scegliere:** tre clienti diversi tra loro, così da coprire livelli e modalità del prodotto. Si parte da chi usa già soluzioni Enfocus e aderisce alla raccolta dati.

| Profilo | Livello e modalità che mette alla prova |
| --- | --- |
| Ufficio grafico piccolo, senza gestionale da integrare | Base, solo chat |
| Cliente con e-commerce o gestionale strutturato | Base o Team, API + chat |
| Ufficio con più grafici e volumi alti | Team, API + chat + dashboard |

**Cosa danno nel tempo**

| Fase | Contributo del cliente partner |
| --- | --- |
| Fase 1 | Interviste, prova delle bozze, adesione alla raccolta dati dalle installazioni Enfocus |
| Fase 2 | Prove periodiche delle funzioni nuove, modalità ombra sui loro file |
| Giugno–agosto 2027 | Installazione a giugno; a luglio e agosto uso in produzione, segnalazioni, correzioni e misura dei risultati per il caso di studio |

**Cosa ricevono**

- Condizioni commerciali calcolate sull'impegno registrato (ore dedicate, dati condivisi, prove svolte): per esempio canone ridotto o bloccato per il primo periodo, PGX inclusa durante il pilota.
- Report gratuito di analisi del loro flusso.
- Voce sulle priorità del prodotto e assistenza prioritaria.

**Accordo di partnership**

- Impegni reciproci, tempo richiesto (da quantificare, es. qualche ora al mese), uso dei dati e riservatezza, uscita anticipata, passaggio alle condizioni commerciali a fine pilota.
- Un registro del contributo di ciascun cliente, tenuto dal product owner: è la base oggettiva della proposta commerciale.

## Perimetro

Il prodotto copre il ciclo prepress dalla ricezione del file alla consegna al RIP; per ogni fase l'AI ragiona e propone, il motore misura ed esegue, l'operatore approva. Il primo profilo è il grande formato.

| Fase | Cosa fa l'AI | Chi esegue | Ruolo dell'operatore |
| --- | --- | --- | --- |
| Ricezione | Riceve ordini e file in automatico via API da e-commerce e gestionali del cliente, cartelle ed email, oppure in chat; estrae i dati d'ordine; apre il fascicolo | API e connettori, MasterFLOW, cartelle, Lucy | Conferma i casi incerti |
| Controllo (preflight) | Spiega i risultati del motore; verifica coerenza ordine-file; osserva le anteprime e riporta impressioni distinte dalle misure | Motore di preflight + modello di visione | Decide su non conformità e deroghe |
| Modifica e correzione | Propone l'azione correttiva e la motiva | Azioni di correzione (sempre su copia, con confronto prima/dopo) | Approva o rifiuta |
| Confezione | Abbondanze, tracciati di taglio, occhielli, giunte e pannellizzazione, livello di bianco | Azioni di correzione, template | Valida i casi speciali |
| Preparazione produzione | Suggerisce macchina, supporto, raggruppamento sullo stesso foglio | MasterFLOW, ImpositionSystem, RIP | Conferma il piano |
| Comunicazione cliente | Scrive le email di non conformità e di approvazione | Lucy | Rilegge e invia |

**Fuori perimetro nella prima fase:** profili diversi dal grande formato (editoria, packaging), creazione e calibrazione di profili colore ICC, comando diretto dei RIP, decisioni autonome senza approvazione umana.

**Requisito del modello (decisione di Andrea, 01/12/2026):** il modello AI analizza ogni file senza rifiutarsi e senza commenti o prediche sul contenuto (per esempio foto di guerra, nudi, interventi chirurgici, bambini, temi religiosi o politici): per un prodotto venduto un rifiuto è un disservizio. È un criterio vincolante nella scelta del modello, ancora in prova (Qwen3.6: 12 rifiuti su 114 nelle risposte rapide, 0 quando ragiona; Inkling 2 Mini da provare sulla PGX). Per ora senza eccezioni.

**Profili colore (decisione di Andrea, 01/12/2026):** la conversione RGB→CMYK usa i profili colore standard inclusi nella soluzione e quelli del cliente, che l'amministratore della soluzione carica nel menu Impostazioni; creare o calibrare profili resta fuori dal primo rilascio.

## Principi guida

Nove regole valgono per ogni scelta tecnica, organizzativa e commerciale; una proposta che ne viola una va discussa prima di essere sviluppata.

1. **I file grafici non escono mai dalla rete del cliente verso la sede o verso terzi.** Né interi, né anteprime, né estratti. Due eccezioni (decisioni di Andrea, 01/12/2026). Prima: file selezionati dalle installazioni Enfocus dei clienti, nella versione originale e in quella corretta, raccolti in sede per costruire i casi di prova, solo con consenso scritto specifico, conservazione protetta e cancellazione a scadenza. Seconda: il team può guardare a schermo un file sulla PGX di un cliente partner, collegandosi a distanza, solo con il suo permesso volta per volta, senza scaricarlo e lasciando traccia nel registro. Si muovono solo tra i sistemi che il cliente stesso collega (il suo e-commerce, il suo gestionale). È una garanzia di prodotto, verificabile.
2. **Il grafico non aspetta mai.** Il lavoro arriva e viene elaborato in automatico; l'operatore trova i lavori già analizzati e interviene con un clic o con la chat solo dove serve.
3. **L'AI parla, il motore verifica.** Ogni affermazione su un file viene da una misura del motore; il modello non riscrive mai un PDF e non tocca mai l'originale.
4. **Umano nel ciclo, autonomia a livelli.** Livello 0 informa, 1 suggerisce, 2 esegue con approvazione, 3 esegue da solo; si sale solo per classi di file con risultati misurati.
5. **Viaggiano elementi leggibili, non modelli.** Verso il centrale vanno regole, azioni, conoscenza e risultati di prova in un formato fisso e controllato; si possono usare più modelli insieme (per esempio uno veloce per la chat, uno per le immagini, uno di riserva), ma sono sempre gli stessi per tutti i clienti e li aggiorna solo la sede (decisione di Andrea, 01/12/2026).
6. **Ogni novità è validata dal team prima di arrivare a tutti.** Nessun elemento nato presso un cliente entra nella release senza revisione e prove. Collaudo: prima il cliente che ha chiesto la novità, sulla sua PGX; poi i clienti partner; poi la novità entra in produzione per tutti (decisione di Andrea, 01/12/2026).
7. **Il cliente non perde mai le sue personalizzazioni.** Release base ed estensioni locali stanno su livelli separati; ogni aggiornamento si può annullare.
8. **Ogni decisione è tracciata.** Input, versioni (Lucy, motore, modello, profilo), risposta, azione dell'operatore.
9. **Prima si misura, poi si automatizza.** Ogni capacità parte da una baseline e arriva ai clienti in passi piccoli.

## Hardware: Lenovo ThinkStation PGX

La PGX è la postazione standard del prodotto: una presso ogni cliente, più le macchine in sede. È adatta a inferenza locale e fine-tuning leggero, non al pre-addestramento; è una macchina Linux ARM64.

| Componente | Specifica |
| --- | --- |
| Chip | NVIDIA GB10 Grace Blackwell, CPU Arm a 20 core (10 Cortex-X925 + 10 Cortex-A725) |
| Memoria | 128 GB LPDDR5x unificata CPU/GPU, banda fino a 273 GB/s |
| Prestazioni AI | Fino a 1 PFLOP in FP4; modelli fino a circa 200 miliardi di parametri (circa 405 miliardi con due PGX collegate) |
| Storage | SSD 4 TB |
| Rete | 10 GbE RJ-45, 2 porte QSFP ConnectX-7 per collegare un secondo nodo |
| Sistema operativo | NVIDIA DGX OS (Ubuntu Linux), stack CUDA, AI Workbench, PyTorch e Jupyter preinstallati |
| Consumo | Alimentatore 240 W |

Fonti: [Lenovo PSREF](https://psref.lenovo.com/syspool/Sys/PDF/ThinkStation/ThinkStation_PGX/ThinkStation_PGX_Spec.html), [scheda tecnica](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/cc9e430ea0894e1dbfc12413f125da12/lenovo-thinkstation-pgx-gb10-128-gb-4-tb-data-sheet-1), [ServeTheHome](https://www.servethehome.com/lenovo-thinkstation-pgx-review-the-nvidia-gb10-128gb-ai-workstation-goes-corporate/), [thinkstation-specs](https://thinkstation-specs.com/?p=2526).

**Le macchine e il loro ruolo**

| Macchina | Ruolo |
| --- | --- |
| PGX 1 (sede) | Collaudo e dimostrazioni: simula una postazione cliente con file di prova (non c'è un reparto interno) |
| PGX 2 (sede) | Sviluppo e prova delle nuove versioni, configurazione identica a PGX 1 |
| PGX master | Raccolta, validazione e rilascio delle estensioni dai clienti: macchina da decidere (PGX 2, una terza PGX, o PGX 1+2 collegate) |
| PGX presso i clienti | Postazione di produzione del cliente: una o più PGX secondo il livello (Base, Team, Produzione) |
| PC Windows e Mac | Sviluppo e prove del motore |

Le due PGX in sede sono arrivate il 26/11/2026 e non sono ancora configurate; entrambe hanno il disco da 4 TB (confermato da Andrea il 26/11/2026).

**Implicazioni per il progetto**

- **Banda di memoria:** 273 GB/s favorisce modelli MoE con pochi parametri attivi, come quello scelto in LUCY. Le prestazioni reali con 5 operatori contemporanei vanno misurate.
- **ARM64 + Linux:** ogni libreria e container va verificato su ARM64; il motore di LUCY è oggi provato solo su Mac e Windows.
- **Una sola PGX per cliente:** il cliente non ha una macchina di prova, quindi aggiornamenti a ondate, ritorno alla versione precedente e personalizzazioni protette sono obbligatori.
- **Conflitto da risolvere:** collegare PGX 1 e 2 per un modello più grande in sede elimina la separazione tra sviluppo e produzione.
- **Costo per cliente:** la PGX incide sul prezzo del prodotto e va inserita nel modello commerciale.

## Punto di partenza: LUCY

LUCY, avviato internamente a fine ottobre 2026 da Marco Giubelli, ha già costruito le parti più costose e riutilizzabili: motore di controllo, report e server per MasterFLOW. Diventa il nucleo della postazione; le parti non ancora costruite (chat, memoria, ciclo con il centrale) si sviluppano su questa base, allineate al modello del prodotto.

> *[Diagramma interattivo non esportabile in Markdown: postazione cliente · nucleo comune e modi d'uso — vedi il documento originale]*

Il lavoro arriva e viene elaborato in automatico; il grafico lavora su una coda di lavori già analizzati e usa la chat Lucy per domande ed eccezioni (vedi Usabilità e integrazioni). Questo rivede la scelta di LUCY "solo conversazione, nessun cruscotto".

| Pezzo di LUCY | Stato al 16/11/2026 | Nel progetto |
| --- | --- | --- |
| Motore di controllo (7 controlli, 29 tipi di problema, 424 prove automatiche) | Fatto | Si tiene; confronto con PitStop su file reali |
| Ricette / profili (3 per grande formato) | Fatto, quasi tutto su "chiedi" | Si tiene; regole da affinare con gli specialisti |
| Report normale e annotato | Fatto | Si tiene |
| Server 3003 per MasterFLOW | Fatto | Si tiene |
| Azioni di correzione | 2 su 4 | Si tiene; ogni azione verificata su file reali |
| Container, sviluppo/produzione separati, segnalazioni, casi di prova | Progettati | Si tengono; base del ciclo con il centrale |
| Memoria su due livelli (locale e comune) | Progettata | Si tiene; la comune diventa parte della release |
| Chat Lucy | In sviluppo: motore della chat (strumenti, carattere, oltre 100 prove automatiche), batteria di prove sui modelli e prova sui rifiuti già fatti (segnalazione del team, 01/12/2026); il lavoro già fatto si toglie dalle attività del piano | Si sviluppa come canale per domande ed eccezioni, dentro la coda lavori |
| "Cervello" con aiuto in tempo reale tramite anteprime o file | Progettato | **Cambia:** nessun file o anteprima esce; il centrale valida e rilascia |

Il report di LUCY segnala tre cambi rispetto al documento approvato dalla direzione (PGX al posto del Mac Studio, prodotto da vendere, gestione dei file dei clienti): vanno comunicati.

## Usabilità e integrazioni

Il grafico non deve aspettare la risposta della chat a ogni richiesta: ordini e file arrivano in automatico dai sistemi del cliente, vengono analizzati in background, e quando il grafico apre il lavoro trova già esito e correzioni proposte. La chat serve per domande ed eccezioni, non come unico ingresso.

> *[Diagramma interattivo non esportabile in Markdown: usabilità · flusso automatico e coda lavori — vedi il documento originale]*

La maggior parte dei lavori dovrebbe finire tra i "pronti" o i "da approvare"; l'analisi dei volumi della Fase 0 dirà in che proporzione. Appena un lavoro è pronto, approvato o deciso, le uscite partono da sole.

**Modalità di installazione: ogni cliente sceglie la sua**

Lo stesso nucleo si installa in quattro modalità, attivate per configurazione e non come prodotti diversi: un solo codice da mantenere, e un cliente può passare da una modalità all'altra senza reinstallare.

| Modalità | Adatta a | Come lavora il grafico | Dove finiscono i "da decidere" |
| --- | --- | --- | --- |
| Solo chat | Uffici piccoli, senza gestionale da integrare | Carica i file in chat e dialoga con Lucy | In chat |
| Solo API | Clienti con gestionale o e-commerce strutturato | Non usa l'interfaccia: lavora nel proprio gestionale | Tornano al gestionale con esito e report; si decide lì |
| API + chat | Flusso automatico con eccezioni gestite dal grafico | Riceve una notifica e apre il lavoro in chat | In chat, sul lavoro |
| API + chat + dashboard | Uffici con più grafici e volumi alti | Coda condivisa, stato di lavori e integrazioni, chat sul lavoro | Nella coda, assegnati a una persona |

**La dashboard per uffici con più persone**

- **Stato di ogni lavoro:** In arrivo, In elaborazione, Da gestire (con le due voci Errore da risolvere e Serve un'informazione), Pronto, In produzione; elenco unico per documenti e pagina operatore (decisione di Andrea, 01/12/2026), con l'origine (e-commerce, gestionale, email, chat).
- **Chi fa cosa:** assegnazione e presa in carico, con blocco per evitare che due persone correggano lo stesso file.
- **Cosa succede dietro le quinte:** registro delle chiamate API e degli eventi, errori di integrazione, tempi di elaborazione.
- **Ruoli:** grafico; responsabile, che approva la conoscenza locale e ciò che esce verso la sede; amministratore delle integrazioni.
- **Conversazioni personali, fascicoli condivisi** da tutto l'ufficio, come già previsto in LUCY.

**La pagina operatore (decisa il 25/11/2026: variante B2)**

Il [mockup](https://claude.ai/artifact/4phe1Ruj7H6qBmSgmyXgcr#artboard-VarianteB2) è il riferimento per lo sviluppo; le varianti A, B e C restano nel canvas come confronto.

- **Tre colonne.** Chat con Lucy a sinistra (i file si trascinano in qualunque punto della pagina); al centro "Da gestire", le schede gialle e rosse con la proposta di correzione e i pulsanti, ordinate per urgenza di consegna; a destra il flusso, "In elaborazione" e "Pronti oggi".
- **Filtro "I miei / Tutti (ufficio) / API".** Ogni voce porta in piccolo il numero di lavori da gestire; il default è "I miei" e centro e destra si adattano alla scelta. "API" raccoglie tutto ciò che arriva in automatico da gestionale, e-commerce o altro, di qualunque grafico, compresi i lavori non assegnati. Ogni lavoro mostra la provenienza (API, con fonte e numero d'ordine, oppure caricato a mano) e il responsabile; sui lavori altrui o non assegnati c'è "Prendo io".
- **Dettaglio file ("Anteprima e versioni").** Anteprima grande con guide attivabili (abbondanza, taglio, zona sicura, occhielli, problemi) e zoom sul punto critico. Per i lavori arrivati via API, accanto c'è la scheda d'ordine (cliente, misura, supporto, quantità, finiture, orario di stampa, consegna) con le differenze tra ordine e file in rosso. L'elenco delle versioni (originale, modifiche di Lucy, proposte) permette di vederle, applicare una proposta o ripristinare una versione precedente: l'originale del cliente resta sempre salvato.

**Da decidere sulla pagina:** chi autorizza "Prendo io" sui lavori di un collega; se i contatori del filtro contano i lavori da gestire o il totale; l'assegnazione automatica dei lavori API (per cliente o per carico di lavoro). Deciso il 01/12/2026: il tempo di conservazione di file e versioni si imposta nel menu Impostazioni riservato all'amministratore della soluzione presso il cliente, con valore di partenza 90 giorni dalla consegna; nello stesso menu l'amministratore carica i profili colore del cliente oltre a quelli standard.

**Idee valutate e rinviate:** ordinamento per orario di stampa; stato "In attesa del cliente" con promemoria; selezione multipla e scorciatoie da tastiera; "Apri in Illustrator" con ricontrollo al salvataggio; "cosa ho fatto" sui file pronti; pulsante "Lucy ha sbagliato" (utile anche alla validazione delle estensioni); stato del file dopo il RIP; prova colore al cliente, da chiarire rispetto al principio sui file (solo anteprime a bassa risoluzione, solo al cliente dell'ordine).

**Integrazioni via API**

| Direzione | Cosa passa | Con quali sistemi |
| --- | --- | --- |
| Ingresso | Ordine con i suoi dati (cliente, formato, quantità, supporto, finiture) e file o link al file | E-commerce e web-to-print, gestionale (MIS/ERP) del cliente, email, cartelle di rete |
| Uscita | Stato del lavoro, esito, report, bozza da far approvare, ticket di produzione | Gestionale, e-commerce (approvazione del cliente finale), RIP, MasterFLOW |
| Notifiche | Eventi (lavoro pronto, serve una decisione, errore) tramite webhook | Sistemi del cliente, notifiche agli operatori |

Le integrazioni le sceglie e le attiva il cliente con i propri sistemi; verso la sede non passa nessun file (principio 1). Il server 3003 di LUCY resta dedicato a MasterFLOW; GRAPHIC AI usa il motore di controllo in modo diretto e le API del prodotto per gestionali ed e-commerce (F2.4) si costruiscono nuove.

**Regole di usabilità**

- **Nessuna attesa sincrona:** l'elaborazione parte all'arrivo dell'ordine, non quando il grafico chiede.
- **Un clic, non una frase:** le azioni frequenti sono pulsanti; le approvazioni si possono fare in blocco (es. tutte le conversioni in K100 della giornata).
- **Chat nel contesto del lavoro:** si apre sul lavoro selezionato, già informata su file, ordine ed esito.
- **Notifiche solo quando serve:** il grafico viene chiamato per i "da decidere", non per ogni file.
- **Tempi da misurare:** esito automatico entro pochi minuti dall'arrivo (target da fissare); risposta in chat che inizia entro circa 5 secondi, come già previsto in LUCY.
- **Provato con i grafici:** la coda lavori si disegna e si prova con chi la userà, prima di svilupparla.

## Continuità e bilanciamento del carico

Quando un cliente ha più PGX, le macchine sono identiche e intercambiabili: nessuna informazione importante vive su una sola di esse, così il carico si distribuisce da solo e, se una si ferma, le altre proseguono senza perdere lavoro.

> *[Diagramma interattivo non esportabile in Markdown: continuità · più PGX con stato condiviso — vedi il documento originale]*

Le parti evidenziate sono condivise: sono loro, non le singole PGX, a custodire lo stato del lavoro.

**I meccanismi**

1. **Coda lavori, non smistamento a caso:** ogni lavoro entra in una coda comune; i worker di ogni PGX prendono il successivo quando sono liberi. La macchina più scarica lavora di più, un file pesante non blocca gli altri.
2. **Presa in carico a scadenza:** se una PGX cade durante un lavoro, alla scadenza il lavoro torna in coda e lo riprende un'altra. Rifarlo è sicuro perché il motore lavora sempre su copia.
3. **Stato fuori dalle macchine:** file sul NAS del cliente quando c'è; altrimenti (livello Base, una sola PGX) sul disco della PGX o su un disco esterno USB-C collegato alla PGX; con più PGX serve il NAS (decisione di Andrea, 01/12/2026); database (lavori, fascicoli, conversazioni, memoria) replicato in tempo reale con passaggio automatico; la chat riprende su un'altra PGX.
4. **Arbitro:** con due sole PGX un terzo elemento leggero (una macchina virtuale del cliente o il NAS) decide chi è il principale, per evitare che entrambe lo diventino.
5. **Controllo di salute:** ogni PGX segnala di essere attiva; se una si ferma, avviso al responsabile, la dashboard mostra "capacità ridotta" e i lavori urgenti passano avanti.

**Aggiornamenti e sostituzioni**

- Si aggiorna una PGX alla volta: nessun fermo, e se qualcosa non va si torna indietro prima di toccare la seconda.
- Una PGX guasta si sostituisce installando la release su una macchina nuova; nell'offerta va inclusa l'assistenza hardware con intervento presso il cliente.

**Disastro (perdita di tutto)**

- Backup periodici di database e configurazioni sul NAS, più una copia cifrata fuori linea, sempre presso il cliente.
- Procedura di ripristino scritta e provata: PGX nuova, release, ripristino del backup.
- Con una sola PGX (livello Base) restano backup e ripristino, non la continuità: va detto chiaramente in vendita.

## Modello commerciale e dimensionamento

Si vende capacità e risultato, non hardware: il cliente sceglie un livello in base a volumi e persone dell'ufficio grafico, e il numero di PGX ne è la conseguenza. Livelli e numeri sono una proposta: si fissano dopo la prova di capacità della Fase 0 e con il proprietario.

| Livello | Hardware | Adatto a | Modalità tipiche | Cosa garantisce |
| --- | --- | --- | --- | --- |
| Base | 1 PGX | Ufficio di 1–3 grafici | Solo chat, oppure API + chat | Fino a N lavori al giorno; backup e ripristino |
| Team | 2 PGX indipendenti | Ufficio con più grafici, volumi medi | API + chat + dashboard | Capacità doppia; continuità se una PGX si ferma; aggiornamenti senza fermo |
| Produzione | 3 o più PGX | Volumi alti, più integrazioni | Tutte, con priorità sui lavori urgenti | Tempi di esito garantiti; assistenza dedicata; eventuale modello più grande su PGX collegate |

**Cosa si mette a listino**

- **Canone annuo per fascia di lavori al mese:** metrica di valore, misurabile, che cresce con il beneficio del cliente e lega il livello all'hardware necessario.
- **Hardware PGX:** vendita o inclusione nel canone, da decidere.
- **Servizi:** installazione, connettori verso e-commerce e gestionali, formazione.
- **Assistenza:** aggiornamenti, supporto, sostituzione hardware con intervento presso il cliente.

**Collegare più PGX con ConnectX-7**

Il collegamento diretto serve a far girare modelli più grandi su più macchine, non a servire più grafici: per la capacità si usano PGX indipendenti (sezione precedente). NVIDIA supporta cluster da 2 a 4 DGX Spark, stesso chip e sistema operativo della PGX ([documentazione NVIDIA](https://docs.nvidia.com/sync/0.148.0/cluster-assistant.html)); il supporto di Lenovo per la PGX va confermato. Il caso d'uso naturale è la PGX master in sede o un livello Produzione che richieda un modello più grande.

**Il messaggio di vendita**

- Il ritorno dell'investimento si calcola sul costo dell'ufficio grafico del cliente, con i numeri misurati presso il partner anticipato come caso di studio, con il suo consenso.
- Al titolare si parla di costi e capacità; all'ufficio grafico di "più lavoro senza assumere, meno controlli ripetitivi": chi usa lo strumento ne decide il successo.

## Protezione della soluzione e licenza

Ogni PGX sta fisicamente presso il cliente e il modello AI è open-weight: la protezione non può basarsi su un solo elemento. Tre livelli.

**Licenza (decisione di Andrea, 26/11/2026)**

- **Subscription annuale**, per livello (Base / Team / Produzione).
- La PGX si sincronizza regolarmente con la sede: viaggiano solo licenza, aggiornamenti ed elementi leggibili, mai i file.
- **Tolleranza offline:** giorni 1–10 senza sincronizzazione nessun avviso all'utilizzatore; giorni 11–20 avviso visibile nella pagina dei grafici. In sede il monitoraggio segnala subito la PGX che non si sincronizza, così l'assistenza può contattare il cliente prima che lo noti.
- **Dal giorno 21 (decisione di Andrea, 26/11/2026):** blocco totale delle elaborazioni finché la PGX non si sincronizza. L'assistenza può rilasciare un codice di sblocco temporaneo che aggiunge 7 giorni di funzionamento. Solo noi generiamo i codici, da "gest", il nostro portale di gestione licenze (anagrafiche clienti, licenze collegate, controlli): nell'anagrafica della licenza un comando "Sblocca 7 giorni" abilita lo sblocco; lato cliente, nella pagina bloccata, si clicca "Aggiorna licenza" e la PGX chiama via API il nostro portale, riceve lo sblocco firmato e riparte per 7 giorni; ogni sblocco resta registrato in gest (decisione di Andrea, 27/11/2026). Riserva se la rete del cliente resta giù: gest genera un codice valido solo per quella PGX, che l'assistenza detta per telefono e il grafico inserisce nella pagina. Solo noi possiamo sbloccare, senza limiti al numero di sblocchi per ora (decisioni di Andrea, 27/11/2026). File e risultati restano comunque sul NAS del cliente.
- **Dialogo PGX ↔ gest (decisione di Andrea, 27/11/2026):** le stesse chiamate API, sviluppate dal gruppo interno degli sviluppatori di gest, restituiscono a noi versione installata e utilizzo (numeri, mai file) e alla PGX il periodo di subscription: 30 giorni prima della scadenza l'interfaccia mostra un avviso, per ora visibile a tutti i grafici.

**Protezione tecnica**

- Nessun accesso amministrativo del cliente alla PGX: uso via browser e API, accesso di sistema solo nostro. **Dichiarato nel contratto di licenza** (decisione di Andrea, 26/11/2026), con accesso in sola lettura ai registri per il reparto informatico del cliente.
- Disco cifrato con chiavi legate alla singola PGX e alla licenza.
- Motore distribuito compilato, non come sorgente leggibile.
- Regole, profili e conoscenza della release base cifrati e firmati dalla sede; aggiornamenti accettati solo se firmati.

**Protezione legale**

- Marchio registrato appena scelto il nome.
- Contratto di licenza: divieto di decompilazione e copia; le estensioni locali restano del cliente, release base, motore e regole validate restano nostri.
- Accordi di riservatezza con dipendenti, freelance e partner; accessi al codice tracciati. Brevetti solo per eventuali soluzioni tecniche davvero originali, con un consulente.

**Nel piano attività:** F2.16 licenza e contatore offline (Fabio 2, Gabriele 4 giornate, settimane 20–27); F2.17 cifratura, compilazione e firma (Fabio 3, Gabriele 2, settimane 22–29); M.4 protezione legale (Andrea 2 giornate, settimane 2–29, riservatezza già da dicembre). Costi esterni di avvocato e deposito del marchio non inclusi.

**Il vantaggio più difficile da copiare:** la libreria di regole validate che cresce con ogni cliente, il patrimonio di logiche recuperate dalle installazioni Enfocus, le integrazioni con gestionali ed e-commerce, il costo del cambio per il cliente (le sue regole vivono nella sua PGX) e la velocità dei rilasci.

## Monitoraggio delle PGX in campo (decisione di Andrea, 27/11/2026)

Quando un cliente segnala "lo strumento è molto lento" o "i file non vanno avanti", l'assistenza deve poter capire cosa succede senza collegarsi alla sua rete. Sulla PGX master in sede serve una console di monitoraggio.

**Cosa mostra**

- Elenco di tutte le PGX in campo, con stato a colpo d'occhio: ultima sincronizzazione, versione, licenza, segnali di allarme.
- Dettaglio della PGX di un cliente: carico della macchina, file gestiti, file in errore e motivo, lavori in coda e tempi di attesa, quantità di richieste (chat, API), tempi medi per lavoro.
- Filtri per periodo (inizio e fine), operatore, tipo di lavoro, provenienza (API o caricato a mano), esito.

**Come arrivano i dati**

- Sempre e solo dalla PGX del cliente verso la master, in uscita: nessuna porta da aprire nel firewall del cliente, nessuna configurazione da parte sua. La PGX invia i numeri a intervalli regolari (ogni pochi minuti).
- Se serve più dettaglio, la master non chiama la PGX: lascia una richiesta (es. "manda il dettaglio dell'ultima ora") che la PGX raccoglie al successivo invio.
- Viaggiano solo numeri ed etichette, mai i file. Negli invii viaggiano solo codici (cliente, PGX, operatore, lavoro); la corrispondenza in chiaro sta nell'anagrafica sulla PGX master, dove i codici vengono definiti (decisione di Andrea, 27/11/2026). I nomi dei file restano sulla PGX del cliente. L'anagrafica contiene nomi di operatori: va prevista nell'informativa privacy verso i clienti.

**Sicurezza degli invii**

- Ogni invio è cifrato, firmato con la chiave della singola PGX ed etichettato (PGX, cliente, tipo di dato, versione del formato, data e ora).
- La master accetta solo invii firmati da PGX note e con licenza attiva, nel formato previsto: niente allegati, niente contenuto eseguibile. Ciò che non rispetta il formato va in quarantena e genera un allarme.
- La master è separata dagli altri sistemi della sede ed espone verso l'esterno solo il punto di ricezione degli invii.

**Continuità della PGX master**

- Due livelli di replica e backup: backup locale sul nostro NAS Synology e backup in cloud su Dropbox Business, licenze già in uso (decisione di Andrea, 27/11/2026). I backup vanno cifrati prima di uscire dalla master; da verificare dove il nostro piano Dropbox conserva i dati.
- Nella master ci sono solo elementi leggibili (regole, conoscenza, numeri, licenze), nessun file dei clienti: la copia in cloud resta coerente con i principi.
- Procedura di ripristino provata almeno una volta prima delle installazioni di giugno.

**Macchina master:** da definire con l'avanzare del progetto; ipotesi di Andrea (27/11/2026): acquistare tra febbraio e marzo 2027 altre due PGX, una per il partner anticipato e una come master. **Da decidere:** versione minima della console per il partner anticipato. Conservazione dei dati di monitoraggio: 12 mesi di dettaglio, poi solo totali mensili (decisione di Andrea, 27/11/2026).

## Il ruolo di Enfocus

Per il prodotto da installare presso i clienti la direzione è un motore proprio, senza licenze Enfocus, come già impostato in LUCY; resta aperto se e dove PitStop serva ancora, soprattutto per le correzioni più difficili. Si decide con il confronto su file reali.

| Ambito | Direzione attuale | Da verificare |
| --- | --- | --- |
| Controlli (preflight) | Motore proprio di LUCY, PitStop come riferimento di comportamento | Concordanza con PitStop su 100–200 file reali |
| Correzioni | Azioni proprie (2 su 4 pronte) | Qualità sui casi difficili; appiattimento trasparenza non fattibile con librerie libere |
| Orchestrazione dei flussi | Lucy (chat) e MasterFLOW tramite il server 3003, non Switch | Se i flussi automatici dei clienti richiedono integrazioni con Switch già installati |
| Installazioni Enfocus dei clienti | Restano in uso presso i clienti; fonte di esperienza e di dati (con consenso) | Come affiancarle al nuovo prodotto |

**Cosa resta prezioso in ogni caso**

- Profili e action list PitStop sono regole già codificate da trasferire nei profili del prodotto.
- Report e log di PitStop e Switch sono il materiale per la baseline e per i casi di prova.
- Le competenze dei due specialisti Enfocus servono per definire profili, logiche di correzione e casi di prova del prodotto.
- Per i clienti che usano già Enfocus, un'integrazione opzionale con Switch può essere un argomento commerciale, non un requisito.

## Team, ruoli e responsabilità

Il lavoro già fatto su LUCY diventa il nucleo del prodotto e va portato avanti da tutto il team: gli sviluppatori sul software, gli specialisti Enfocus sulle logiche grafiche che il prodotto deve conoscere al primo avvio, il product owner, che è anche proprietario della società, su processi, usabilità e mercato, con l'ultima parola ai gate.

| Ruolo | Persona | Responsabilità principali |
| --- | --- | --- |
| Tech lead / architetto | Fabio Castaldi | Architettura di postazione e centrale, modelli, sicurezza, formato delle estensioni, revisione del codice |
| Sviluppatore | Gabriele Garcina | Lucy (server e chat), API, test automatici, strumenti di rilascio e aggiornamento |
| Esperto di dominio: profili e correzioni | Marco Giubelli (specialista Enfocus, autore di LUCY) | Riferimento per LUCY e per il passaggio di consegne agli sviluppatori; logiche di controllo e confezione del primo profilo, trasferimento delle regole PitStop, confronto motore-PitStop |
| Esperto di dominio: qualità e validazione | Jacopo Lomio (specialista Enfocus) | Tassonomia dei difetti, casi di prova, validazione delle estensioni che arrivano dai clienti |
| Product owner / analista | Andrea Signorini (commerciale, proprietario della società) | Sponsor e decisore finale ai gate; processi e usabilità, baseline e KPI, priorità, modello commerciale e contratti, clienti pilota |

**Matrice RACI** (R = esegue, A = risponde del risultato, C = consultato, I = informato)

| Attività | Senior | Junior | Enfocus 1 | Enfocus 2 | Product owner |
| --- | --- | --- | --- | --- | --- |
| Architettura postazione e centrale | A/R | C | C | C | I |
| Motore, azioni di correzione | A | R | R | C | I |
| Lucy (chat, server) | A | R | C | C | C |
| Logiche grafiche del primo profilo | C | I | A/R | R | C |
| Casi di prova e set di test | C | R | C | A/R | I |
| Validazione estensioni dai clienti | C | C | R | A/R | I |
| Rilasci e aggiornamenti dei clienti | A/R | R | C | C | I |
| KPI, prezzo, contratti, clienti pilota | I | I | C | C | A/R |
| Formazione e adozione | I | I | R | R | A |

## Roadmap

Il progetto si rilascia il 30/06/2027 con il partner anticipato in uso da marzo e l'installazione presso gli altri 2 clienti partner a giugno; luglio e agosto 2027 servono per test e correzioni in produzione con loro, e dal 01/09/2027 si installa presso i nuovi clienti. Il marketing parte tra dicembre 2026 e gennaio 2027.

> *[Diagramma interattivo non esportabile in Markdown: roadmap · 4 fasi, 3 gate — vedi il documento originale]*

Ogni gate è una revisione di tutto il team in cui si decide se passare alla fase successiva; la Fase 1 segue l'ordine di costruzione già previsto in LUCY.

**Calendario**

| Fase | Dal | Al | Esito |
| --- | --- | --- | --- |
| F0 Verifica | 30/11/2026 | 18/12/2026 | Gate 1: motore, capacità della PGX, impegni confermati |
| Pausa natalizia | 21/12/2026 | 03/01/2027 |  |
| F1 Prototipo e partner anticipato | 04/01/2027 | 02/04/2027 | Gate 2: Lucy in uso presso il partner anticipato (da marzo), modello scelto, clienti partner firmati |
| F2 Release | 05/04/2027 | 30/06/2027 | **Installazione presso gli altri 2 clienti partner a giugno**; Gate 3: **rilascio del progetto** |
| Collaudo con i partner | 01/07/2027 | 31/08/2027 | Test in produzione, correzioni di bug, ultime aggiunte |
| F3 Clienti | 01/09/2027 | febbraio 2028 | **Prima installazione presso i nuovi clienti**, PGX master, ciclo di validazione |

**Marketing**

| Periodo | Attività |
| --- | --- |
| Dicembre 2026 – gennaio 2027 | Nome del prodotto, posizionamento, sito con lista d'attesa, reclutamento dei clienti partner |
| Febbraio – giugno 2027 | Contenuti, caso di studio con i numeri del partner anticipato (con il suo consenso); [FESPA Global Print Expo](https://www.fespa.com/en/events/fespa-global-print-expo-2027/), Monaco, 6–9 aprile, e Print4all, Milano, 25–28 maggio, per incontri e anteprime private |
| Luglio – ottobre 2027 | Materiali di vendita, lancio pubblico dopo le prime installazioni; Viscom Italia, Milano, ottobre 2027 (date da confermare) |

Alle fiere di aprile e maggio il prodotto non è ancora rilasciato: conviene usarle per incontrare clienti e mostrare in privato la versione in uso presso il partner anticipato (con il suo consenso) o una dimostrazione su file di prova, senza promettere numeri non ancora misurati. Il nome del prodotto va deciso prima di partire con il marketing.

**Portale e domini (decisione del 26/11/2026).** Il portale principale è **prepress.cloud**, dominio già di proprietà: landing, lista d'attesa, mailing e documentazione partono da lì già a dicembre. Il nome del prodotto vivrà sotto il portale (es. "Graphic AI by prepress.cloud"); per ora si tengono i domini prepress.cloud, graphicai.it e graphicai.eu, nessun dominio .ai (decisione di Andrea, 27/11/2026). Il messaggio deve chiarire subito che, nonostante "cloud", i file restano nella rete del cliente. La chat si chiama Lucy, anche verso i clienti, mentre la soluzione si chiama Graphic AI (decisione di Andrea, 01/12/2026); il marchio LUCY risulta registrato da altri in classe 9/42, da sottoporre al consulente in marchi. Nome del prodotto: candidato "Graphic AI" (27/11/2026). Domini acquistati: graphicai.it (decisione di Andrea, 27/11/2026) e graphicai.eu (registrato da Andrea il 01/12/2026); graphic.ai, registrato da altri, scartato perché non gestibile. graphicai.ai e aigraphic.ai liberi al 27/11/2026; .com tutti presi. Le sole parole "Graphic AI" sono descrittive e difficili da registrare come marchio: protezione tramite logo e appoggio al marchio prepress.cloud. Da decidere: conferma del nome, parere di un consulente in marchi (verifica del 27/11/2026 sulla WIPO Global Brand Database: nessun marchio identico "Graphic AI" o "GraphicAI"; un solo marchio con entrambe le parole, in Corea, classe 41, in esame; nomi vicini negli Stati Uniti "GRAPH" e "GRAPHAI"; TMview da ripetere).

**Prime tre settimane**

- [ ] Configurare PGX 1 e PGX 2 e provare il motore su Linux ARM64
- [ ] Confronto motore-PitStop su 100–200 file reali (specialisti Enfocus)
- [ ] Analisi dei volumi su una settimana di lavoro di un partner o dai dati delle installazioni Enfocus (product owner)
- [ ] Mostrare le bozze della chat agli operatori
- [ ] Presentare alla direzione il modello del prodotto e i cambi rispetto al documento approvato
- [ ] Consegnare al team di sviluppo i punti tecnici aperti

* [ ] Prova di capacità di una PGX: lavori all'ora, grafici contemporanei, file pesanti, per fissare i livelli commerciali

## Dati e privacy

I dati per costruire la release iniziale vengono dalle installazioni Enfocus dei clienti (con consenso scritto), dal partner anticipato e da file di prova costruiti dal team; quelli dei clienti restano presso i clienti, e verso la sede viaggia solo ciò che il filtro di uscita ammette.

**Per la release iniziale (installazioni Enfocus, partner anticipato, file di prova)**

- File ricevuti, report PitStop e versione andata in stampa (coppie prima/dopo), solo con consenso specifico del cliente.
- Non conformità e rifacimenti, con causa e costo.
- Schede tecniche di supporti, macchine e finiture; regole per cliente oggi solo nella testa degli operatori.
- Una tassonomia dei difetti unica e un set di test fisso, mai usato per addestrare.

**Dalle installazioni Enfocus presso i clienti**

Le soluzioni Enfocus installate da anni presso i clienti sono la fonte più ricca per la base dati di partenza: mostrano i difetti reali, su molti clienti e molti anni. Si usano solo con il consenso scritto del cliente, partendo dai dati che non contengono i file.

| Cosa | Valore per il progetto | Condizione |
| --- | --- | --- |
| Log di Switch e report PitStop: frequenza dei difetti, correzioni applicate, tempi, volumi | Distribuzione reale dei problemi; baseline e argomenti di vendita confrontabili tra clienti | Consenso del cliente; nessun contenuto dei file |
| Profili, action list e logiche dei flussi | Regole già codificate per la release iniziale | Verificare nei contratti di chi sono |
| Script nel flusso Switch del cliente che misura i file e restituisce solo numeri | Dati ricchi senza spostare file, coerente con il principio 1 | Consenso del cliente |
| File con la loro versione corretta (coppie prima/dopo) | Set di test e casi di prova | Consenso scritto specifico, file selezionati, conservazione protetta in sede, tempi di cancellazione |

- **Scambio di valore:** al cliente che aderisce si offre un report gratuito di analisi del suo flusso (difetti più frequenti, tempi, margini di miglioramento). È anche il modo naturale di individuare i clienti pilota.
- **Base legale:** accordo tipo sull'uso dei dati, coerente con GDPR, accordi di riservatezza e contratti di assistenza esistenti; l'accesso di assistenza ai sistemi del cliente non autorizza da solo questo uso.
- Questa raccolta per costruire la release iniziale è un'attività separata dal prodotto, che resta vincolato al principio 1.

**Attività: recupero della conoscenza dalle installazioni Enfocus (decisa il 26/11/2026)**

Fase F1, da chiudere entro marzo 2027 perché alimenta la release che arriva al partner anticipato. Stima circa 24 giornate piene nel piano (F1.12, F1.14, F1.15).

1. **Censimento e accordi** (Andrea): quali clienti hanno Enfocus, con quali versioni, chi aderisce; firma dell'accordo tipo.
2. **Inventario per cliente** (Jacopo, Marco): profili di preflight, action list, flussi Switch con le loro condizioni, script, regole per cliente nascoste nei flussi, log disponibili.
3. **Strumenti di estrazione** (Gabriele): programmi che leggono profili, flussi e log e ne ricavano dati strutturati, senza toccare i file grafici.
4. **Traduzione in regole del prodotto** (Marco, Jacopo): ricondurre tutto alla tassonomia dei difetti, togliere i doppioni, rendere ogni regola parametrica per supporto, macchina e cliente.
5. **Verifica** (Marco responsabile, con Jacopo): le regole recuperate si provano sul set di test prima di entrare nella release base.

**Uso dei dati.** Non si addestra un modello da zero: i dati diventano regole e conoscenza nella memoria di Lucy e casi di prova. Un eventuale addestramento leggero di rifinitura del modello va previsto in modo esplicito nell'accordo tipo, perché il consenso a costruire regole non lo copre.

**Presso i clienti: cosa resta e cosa può uscire**

| Resta sempre nella rete del cliente | Può uscire, dopo il filtro e con l'approvazione del cliente |
| --- | --- |
| File originali e corretti | Regole e profili nuovi, senza nomi di clienti finali |
| Anteprime, ritagli, estratti di qualunque tipo | Azioni di correzione composte con i mattoni del motore |
| Conversazioni e fascicoli | Schede di conoscenza ripulite |
| Nomi e dati dei clienti finali | Risultati numerici delle prove (esiti, misure, tempi) |
| Memoria locale e preferenze | Segnalazioni di errore, senza contenuti dei file |

**Regole**

- Formato di uscita fisso, con campi ammessi; il testo libero viene ripulito e mostrato al responsabile del cliente prima dell'invio.
- Contratto: chi possiede la conoscenza contribuita, possibilità per il cliente di non condividere nulla, coerenza con GDPR e accordi di riservatezza.
- Tempi di conservazione dei file presso il cliente modificabili dall'amministratore della soluzione nel menu Impostazioni; valore di partenza 90 giorni dalla consegna (decisione di Andrea, 01/12/2026).

## KPI e metriche di successo

Le baseline si misurano in Fase 0 sui flussi delle installazioni Enfocus dei clienti (solo numeri, con consenso) e poi presso i partner; i target sono proposte che il product owner valida con la direzione dopo la misura. La prima tabella misura il valore per chi usa la postazione, la seconda la salute del ciclo di prodotto.

| KPI | Come si misura | Target pilota (proposta) |
| --- | --- | --- |
| Tempo di presa in carico per job | Timestamp Switch: arrivo file → pronto per RIP | −30% sui casi d'uso attivi |
| Job senza intervento manuale | Quota di job che passano il flusso senza modifiche dell'operatore | +15 punti percentuali |
| Rifacimenti per errori prepress | Non conformità registrate in produzione, con causa | −25% |
| Accuratezza estrazione dati d'ordine | Campi corretti sul set di test | ≥ 95% |
| Rilevamento difetti | Precisione e richiamo sul set di test, per categoria | Precisione ≥ 90%, richiamo ≥ 85% |
| Tempo di risposta al cliente su non conformità | Arrivo file → email inviata | −50% |
| Adozione | Quota di suggerimenti accettati dagli operatori | ≥ 70% |

**KPI del prodotto e del ciclo centrale**

| KPI | Come si misura | Target iniziale (proposta) |
| --- | --- | --- |
| Estensioni candidate validate | Quota delle estensioni ricevute che entra in una release | Da fissare dopo i primi clienti pilota |
| Tempo da estensione a release | Giorni tra arrivo in sede e rilascio | ≤ un ciclo di rilascio |
| Aggiornamenti senza ritorno indietro | Quota di aggiornamenti dei clienti riusciti al primo colpo | ≥ 98% |
| Dati usciti fuori dal formato ammesso | Elementi bloccati o segnalati dal filtro | 0 usciti, tutti bloccati |

## Rischi e mitigazioni

I due rischi principali sono la qualità del motore proprio sulle correzioni difficili e un aggiornamento difettoso distribuito a tutti i clienti; entrambi si governano con prove su file reali e rilasci a ondate.

| Rischio | Mitigazione |
| --- | --- |
| Il motore proprio non eguaglia PitStop sulle correzioni difficili | Confronto su file reali prima di ogni nuova azione; libreria commerciale mirata dove serve |
| Un aggiornamento difettoso arriva a tutti i clienti | Distribuzione a ondate (PGX di collaudo in sede, clienti partner, tutti); ritorno automatico alla versione precedente |
| Dati dei clienti che escono per errore | Formato di uscita fisso, filtro, approvazione del cliente, audit di ciò che è partito |
| Estensioni dei clienti che si contraddicono o valgono solo per uno | Classificazione locale / candidata / globale; validazione del team |
| Una novità non si può validare senza il file che l'ha generata | File di prova sintetici; modalità ombra presso i clienti, che restituisce solo risultati numerici |
| Il modello sbaglia o "inventa" | Ogni affermazione dal motore; soglie di confidenza; approvazione umana; batteria di prova |
| Software non disponibile per ARM64 | Verifica alla configurazione delle PGX; container identici su tutte le macchine |
| Prestazioni insufficienti con più operatori | Misure con 5 utenti contemporanei; modelli MoE; scelta del formato del modello |
| Strumento lento o scomodo per il grafico (attese sulla chat) | Elaborazione automatica in background; coda lavori con azioni a un clic e approvazioni in blocco; chat solo per le eccezioni; prove con i grafici a ogni fase |
| Licenze di modelli e librerie | Solo licenze permissive per l'uso commerciale, verificate prima dell'adozione |
| Obblighi normativi (AI Act, GDPR) per un prodotto venduto | Verifica con consulente prima dei clienti pilota |
| Una PGX del cliente si ferma | Livello Team o superiore: l'altra PGX prosegue (coda, database replicato, file sul NAS). Livello Base: backup e sostituzione rapida, ritorno temporaneo al lavoro manuale |
| Promessa di risparmio non dimostrata | Caso di studio con i numeri misurati presso il partner anticipato rispetto alla baseline |
| Uso dei dati dei clienti Enfocus senza base contrattuale | Consenso scritto con accordo tipo; prima i dati senza file; verifica legale prima della raccolta |

## Punti tecnici aperti per il team di sviluppo

Questo documento fissa direzione e vincoli; le soluzioni tecniche sono del team di sviluppo, che parte da queste domande.

**Estensioni e ciclo con il centrale**

1. Formato di una "estensione": campi, origine, stato (locale / candidata / globale), versione, compatibilità con le versioni del motore.
2. Fino a dove può arrivare il cliente da solo: combinare mattoni esistenti sì; nuovi mattoni solo come richiesta descritta, sviluppata in sede.
3. Filtro di uscita: schema dei campi ammessi, pulizia del testo libero, schermata di approvazione per il cliente, registro di ciò che è partito.
4. Sincronizzazione: avviata sempre dal PGX del cliente verso la sede; cadenza; pacchetto manuale per i clienti senza connessione.
5. Validazione senza file: file di prova sintetici e modalità ombra (esecuzione silenziosa sui file dei clienti, confronto con le decisioni dei grafici, ritorno dei soli numeri); stati della novità locale, candidata, in ombra, pilota, globale.
6. Rilasci: livelli separati tra release base ed estensioni locali, distribuzione a ondate, ritorno indietro, finestra di aggiornamento scelta dal cliente.

**Postazione**

7. Motore su Linux ARM64: prove e tempi, compreso il caso lento su file vettoriali pesanti.
8. Modello: ancora in prova, batteria già fatta (Qwen3.6-35B-A3B, Inkling 2 Mini da provare sulla PGX), con il requisito vincolante "nessun rifiuto", confronto tra formati FP8 e NVFP4, carico con 5 operatori.
9. Libreria per agenti: Pydantic AI, già scelta (OpenAI Agents SDK scartata perché per impostazione invia dati a OpenAI) e modello per la ricerca per significato.
10. API di ingresso e di uscita, webhook, connettori verso e-commerce e gestionali (valutare lo standard JDF/JMF del settore stampa); coda lavori, chat e dashboard sullo stesso nucleo; quattro modalità attivabili per configurazione; multiutente con ruoli, assegnazione e blocco dei lavori; tempi di elaborazione in background.
11. Integrazioni: il server 3003 resta dedicato a MasterFLOW; le API del prodotto si costruiscono nuove (F2.4); eventuale connettore Switch opzionale.
12. Sicurezza della postazione: accessi, HTTPS, aggiornamenti del sistema operativo, nessun accesso del modello al terminale.

**Sede**

13. Quale macchina fa da centrale e se serve un modello più grande, senza rinunciare alla separazione tra sviluppo e produzione.
14. Strumenti per il team: elenco delle estensioni in arrivo, revisione, prove, generazione della release.

**Più PGX presso lo stesso cliente**

15. Coda lavori con presa in carico a scadenza e worker su ogni PGX; lavori ripetibili senza effetti doppi.
16. Database replicato con passaggio automatico e arbitro (testimone) per evitare due principali; file sul NAS del cliente.
17. Indirizzo unico con controllo di quale PGX è attiva; chat che riprende su un'altra macchina.
18. Aggiornamento una PGX alla volta; backup cifrati presso il cliente; procedura di ripristino provata.
19. Prova di capacità di una PGX (lavori all'ora, grafici contemporanei) e collo di bottiglia reale: motore o modello.

## Convenzioni di lavoro e prossime decisioni

Il team lavora a cicli di due settimane con una demo su lavori reali; ogni passo ha un suo piano e parte con un via esplicito, come già nel metodo di LUCY.

**Convenzioni**

- **Codice:** il repository Git di LUCY, revisione di ogni modifica, prove automatiche a ogni versione. Il codice esistente (Lucy e motore di controllo) resta nella lingua attuale, l'italiano; per il codice nuovo decide il tech lead; documentazione in italiano (decisione di Andrea, 01/12/2026).
- **Decisioni:** ogni scelta architetturale è una nota breve (contesto, decisione, alternative scartate) salvata nel Project.
- **Ambienti:** sviluppo su PGX 2, collaudo su PGX 1, poi partner anticipato e clienti partner.
- **Riunioni:** allineamento settimanale; demo e revisione KPI ogni due settimane.

**Istruzioni per Claude in questo Project** (da incollare nelle istruzioni del Project)

```markdown
Sei il supporto del progetto GRAPHIC AI. Rispondi in italiano.

Interlocutore principale: Andrea Signorini, commerciale, proprietario e product owner. Le decisioni di prodotto, date e priorità spettano a lui; le scelte tecniche al team di sviluppo. Spiega in modo chiaro e poco tecnico, proponi opzioni con pro, contro, impegno e costi, e segnala sempre le decisioni da prendere.

Cos'è il prodotto
- Un operatore grafico virtuale per i reparti grafici e produttivi della stampa digitale grande formato: ricezione, controllo, correzione, finitura e preparazione dei file alla produzione.
- Si installa presso il cliente su una o più Lenovo ThinkStation PGX (NVIDIA GB10, ARM64, 128 GB, 4 TB, DGX OS). Release base ricca di logiche + estensioni locali del cliente.
- Una PGX master in sede raccoglie le estensioni (sincronizzazione avviata dal cliente), il team le valida (stati: locale, candidata, in ombra, pilota, globale) e distribuisce le release a ondate, con possibilità di tornare indietro.
- Base di partenza: LUCY di Marco Giubelli (motore di preflight proprio in Python con pikepdf e pypdfium2, 7 controlli, 424 prove, report, server sulla porta 3003 per MasterFLOW; chat Lucy in sviluppo con Qwen3.6-35B-A3B FP8 su vLLM e memoria PostgreSQL + pgvector). Si riusa ciò che funziona.
- Enfocus PitStop/Switch: riferimento di comportamento, fonte di esperienza e di dati dalle installazioni dei clienti (solo con consenso scritto), non componenti del prodotto.
- Non abbiamo grafici interni: un partner anticipato riceve la PGX a marzo 2027 e fa da primo cliente; un grafico freelance a ore verifica i casi dubbi in sede.
- Portale principale: prepress.cloud. Nome candidato del prodotto: "Graphic AI" (da confermare).

Usabilità
- Il grafico non aspetta mai la chat: lavori in arrivo via API da e-commerce e gestionali, elaborazione in background, stati In arrivo / In elaborazione / Da gestire (Errore da risolvere, Serve un'informazione) / Pronto / In produzione.
- Quattro modalità: solo chat; solo API; API + chat; API + chat + dashboard multiutente.
- Pagina operatore di riferimento: variante B2 del mockup (https://claude.ai/artifact/4phe1Ruj7H6qBmSgmyXgcr#artboard-VarianteB2). Tre colonne (chat, da gestire, flusso), filtro "I miei / Tutti / API" con contatori, dettaglio file con anteprima e guide, scheda d'ordine per i lavori API, versioni con ripristino. Sulle PGX dei partner, sezione "Novità in prova".

Continuità e commerciale
- Più PGX dallo stesso cliente sono intercambiabili: coda lavori con presa a tempo, database replicato con arbitro, file sul NAS del cliente. ConnectX-7 serve per modelli più grandi, non per servire più utenti.
- Livelli Base / Team / Produzione in subscription annuale, prezzo per fascia di lavori. Licenza: 10 giorni offline senza avvisi, altri 10 con avviso nella pagina dei grafici, poi blocco con codice di sblocco da 7 giorni. Nessun accesso amministrativo del cliente (nel contratto). Almeno 3 clienti partner con condizioni commerciali legate all'impegno che mettono.

Team
Fabio Castaldi (sviluppatore senior, tech lead), Gabriele Garcina (sviluppatore junior), Marco Giubelli (specialista Enfocus, autore di LUCY, il più esperto di strumenti AI), Jacopo Lomio (specialista Enfocus, validazione e dati), Andrea Signorini (commerciale, proprietario, product owner).

Date chiave
Avvio 30/11/2026; marketing da dicembre 2026 / gennaio 2027; PGX al partner anticipato a marzo 2027; installazione presso gli altri partner a giugno 2027; rilascio 30/06/2027; collaudo e correzioni con i partner luglio–agosto 2027; prima installazione presso nuovi clienti 01/09/2027.

Principi (non negoziabili)
1. I file grafici dei clienti non escono mai dalla loro rete verso la sede o terzi.
2. Il grafico non aspetta mai.
3. L'AI parla, il motore verifica: nessuna modifica ai PDF generata direttamente dal modello.
4. Umano nel ciclo per le decisioni che contano.
5. Verso la sede viaggiano solo elementi leggibili (regole, azioni, conoscenza, risultati), non modelli né file.
6. Ogni novità è validata prima di diventare globale, dopo il collaudo del cliente che l'ha chiesta e dei clienti partner.
7. Le personalizzazioni del cliente sono protette dagli aggiornamenti.
8. Ogni decisione è tracciata.
9. Prima si misura, poi si automatizza.

Come lavorare
- Documenti di riferimento: il brief nel progetto, il documento completo (https://claude.ai/artifact/U4LwGYV5u9LswjHGR5K7SL), il foglio piano attività e costi (https://claude.ai/artifact/BwoHFxX7jhYMi3WRnytQS8) e il mockup. Quando una decisione cambia, aggiorna il brief e il documento.
- Nel foglio non sovrascrivere i valori impostati da Andrea (settimane di progetto, disponibilità, costi): segnala le incoerenze.
- Nelle stime dichiara le ipotesi (fattore AI, contingenza, perimetro del primo rilascio).
- Per ogni componente proposto verifica compatibilità ARM64 e licenza permissiva.
- Nei mockup e negli esempi usa nomi di clienti, persone e luoghi inventati.
- Distingui fatti verificati da ipotesi; verifica date di fiere, prezzi e prodotti prima di citarli.
```

**Decisioni aperte**

- [ ] Comunicare alla direzione i cambi rispetto al documento approvato (hardware, prodotto, privacy)
- [ ] Confermare l'impegno settimanale di ciascuno (vedi il piano attività e costi)
- [ ] Affidare al team di sviluppo i punti tecnici aperti e fissare le priorità
- [ ] Avviare il confronto motore-PitStop su file reali
- [ ] Definire il formato delle estensioni (primo punto tecnico)
- [ ] Decidere quale macchina fa da centrale
- [ ] Analisi dei volumi: quanti file sono puliti, standard o da decidere
- [ ] Modello commerciale: prezzo, PGX inclusa, contratto sulla conoscenza contribuita
- [ ] Scegliere i clienti pilota
- [ ] Nome definitivo del prodotto e dell'assistente

* [ ] Censire e-commerce e gestionali dei clienti tipo, per scegliere i primi connettori
* [ ] Disegnare con i grafici la coda lavori e provarla prima di svilupparla

- [ ] Decidere se le quattro modalità diventano edizioni commerciali del prodotto, con prezzi diversi

* [ ] Fissare livelli, capacità garantite e listino dopo la prova di capacità

- [ ] Inizio Fase 3: decidere sull'operatore di prestampa dedicato alla validazione

* [ ] Accordo tipo per l'uso dei dati dalle installazioni Enfocus dei clienti e scelta dei primi clienti da coinvolgere

- [ ] Scegliere i 3 clienti partner e definire l'accordo di partnership con le condizioni commerciali legate all'impegno
