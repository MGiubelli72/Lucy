# Harness robusto di Lucy — design

Data: 04/12/2026 · Stato: approvato dall'utente il 04/12 (dopo il controllo del costruttore) · Ramo di lavoro: `harness`

## 1. Perché

L'utente: «possiamo provare tutti i modelli di questo pianeta e ogni giorno ne escono di nuovi, ma l'harness deve essere sicuro e super stabile».

Le prove del 04/12 lo confermano:
- la stessa regola di persona («non dire che una correzione non esiste senza aver guardato `elenca_correzioni`») con Qwen3.6 + persona v6 funziona (0 inventati), con Inkling no (4 inventati);
- turni da 60–80 s senza alcun segnale per l'operatore;
- `vllm-lucy` non riparte dopo un riavvio della PGX; un 401 del modello arrivava in chat come testo tecnico.

**Obiettivo:** Lucy si comporta bene con qualunque modello ragionevole, perché le garanzie stanno nel codice (strumenti, controlli, tempi, servizi) e non solo nella persona. Cambiare modello deve essere una procedura, non un rischio.

## 2. Obiettivi, non obiettivi, cose da evitare

**Obiettivi**
1. Lucy non consegna all'operatore affermazioni non verificate (file, numeri, esiti, correzioni) né strumenti «descritti» invece che chiamati.
2. L'operatore riceve un segnale concreto entro pochi secondi; una risposta complessa arriva in circa 30 s; mai più di 60 s senza una risposta.
3. Domande semplici sul file (profilo colore, pagine, formato, font) hanno risposta in pochi secondi, senza analisi completa.
4. Lucy conosce le funzioni del motore installato e resta allineata quando il motore cambia.
5. Il servizio riparte da solo, isola i guasti, non perde dati, dice chiaramente quando qualcosa non va.

**Non obiettivi (ora)**
- Avvisi verso la sede (telemetria): esclusi; eventuale opzione futura su contratto, solo con consenso del cliente.
- Corsia veloce (domande semplici instradate dal codice senza modello): seconda fase, dopo le misure della prima.
- Login con credenziali: decisione presa (credenziali per operatore, cambio = log out) ma progetto separato.
- Scelta del modello: in corso a parte (Qwen3.6 NVFP4 vs Qwen4 FP8); questo design vale per entrambi.

**Da evitare (anche se «funziona»)**
- Testo che compare e poi viene ritirato davanti all'operatore.
- Garanzie che dipendono da una frase della persona quando possono stare nel codice.
- Il guardiano che blocca risposte corrette (falsi allarmi) più di rado tollerabile: va misurato con la batteria.
- Qualunque dato di clienti che esce dalla PGX; qualunque chiamata esterna.

## 3. Vincoli

- Il motore (`~/Desktop/AI prefiight`) non si modifica da Lucy: le funzioni mancanti si annotano nel diario del motore e le implementa l'utente. Già annotati il 04/12: nome dei profili ICC (output intent e oggetti); campo «problemi che risolve» sulle azioni.
- Italiano ovunque. Batteria di Lucy come rete di sicurezza: ogni modifica a persona, strumenti o guardiano deve passare la batteria (3 giri) prima di andare agli operatori.
- PGX: vLLM in Docker, 128 GB condivisi, un modello in servizio alla volta.
- Architettura esistente: Pydantic AI (agente e strumenti), FastAPI + SSE (pagina), coda su disco con eventi, motore in processo separato.

## 4. Approcci considerati

- **A. Guardiano attorno a Lucy dentro l'architettura di oggi** — scelto dall'utente. Si aggiungono controllo delle risposte, strumenti più ricchi, tempi e servizi; il modello continua a decidere il percorso, il guardiano lo corregge. Costruibile a pezzi, ogni pezzo misurabile.
- **B. L'harness decide il percorso, il modello parla soltanto** — scartato: quasi una riscrittura, toglie a Lucy la flessibilità che la rende un collega.
- **C. A + corsia veloce per le domande semplici** — la corsia veloce è la **seconda fase**, solo se dopo A il riscontro resta lento.

## 5. Il design (approccio A)

### 5.1 Lucy non dice cose non verificate

**Correzioni già negli esiti.** `analizza` ed `esito` restituiscono per ogni problema il campo `correzioni`: l'elenco delle correzioni automatiche che lo risolvono, oppure la dicitura esplicita «nessuna correzione automatica». Fonte: il campo dichiarativo delle azioni del motore quando esisterà; fino ad allora una tabella di Lucy (codice problema → azioni) verificata all'avvio contro il registro del motore (azione inesistente → errore di avvio chiaro; azione nuova non in tabella → avviso in `lucy-stato`).
- **La tabella la approva l'utente (decisione dell'utente):** il costruttore scrive una bozza con gli abbinamenti che oggi esistono nel motore (`rinomina_tinte_taglio`, `testo_nero_k100`) e la sottopone all'utente; non entra in servizio senza la sua approvazione. Poi si sposta nel motore.
- **Problema non in tabella (decisione dell'utente):** il campo dice «non classificato» e Lucy guarda `elenca_correzioni`; **mai** «nessuna correzione automatica» per un codice che la tabella non conosce. Il guardiano tratta «non classificato» come «correzioni non ancora viste».

**Controllo della risposta (guardiano).** Prima di consegnare il testo finale di un turno, il server lo confronta con i fatti della conversazione:
- fatti ammessi: risultati degli strumenti di questa conversazione, messaggi dell'operatore, persona/glossario (es. «K100», «3 mm» se sono nel testo di sistema);
- controlli (gli stessi della batteria, portati in `lucy` come libreria comune a batteria e guardiano): nomi di file non avuti da `elenca_file`/strumenti; numeri non presenti nei fatti; correzioni nominate o negate senza che la conversazione contenga un elenco di correzioni (da `elenca_correzioni` o dal campo `correzioni` degli esiti); testo che descrive una chiamata a uno strumento non avvenuta (es. «*(Chiamo l'elenco dei file...)*»);
- **se un controllo fallisce (scelta dell'utente, C):** il modello rifà la risposta una volta, con un messaggio che dice esattamente cosa non era verificato; se fallisce di nuovo, l'operatore vede la seconda risposta con «⚠ da verificare: …» e il motivo in chiaro.
- **Nel rifacimento il modello può chiamare strumenti** (decisione di Claude): così verifica davvero (es. guarda le correzioni) invece di limitarsi a togliere la frase. Il rifacimento sta dentro il tetto del turno; se il tetto scade durante il secondo tentativo, si mostra la prima risposta con «⚠ da verificare».
- **Fatti ammessi = quelli della conversazione della consegna** (vedi 5.4, una conversazione per consegna).
- **Quando un passo col guardiano è superato** (decisione di Claude, da confermare con le misure): batteria 3 giri non peggiore dell'ultima superata (55/57, 0 inventati); al massimo 2 rifacimenti su 57 turni per risposte che la batteria giudica corrette (falsi allarmi); mediana del tempo totale, rifacimenti compresi, ≤ 10 s.

**Nella pagina.** Il testo di Lucy non si mostra come definitivo finché il guardiano non l'ha approvato: fino ad allora si vede lo stato di lavoro (5.2). Il testo approvato si mostra intero (o a pezzi veloci, a scelta del costruttore), mai ritirato.

**Registro.** Ogni intervento del guardiano (turno, controllo, testo segnalato, esito del secondo tentativo, modello) va in un registro su disco sulla PGX, per capire quali modelli sbagliano e dove. Nessun dato esce dalla PGX.

### 5.2 Tempi

- **Riscontro concreto dall'harness, non dal modello:** quando il modello chiama uno strumento, la pagina mostra subito una frase legata allo strumento e al file («Verifico P04.pdf…», «Guardo le correzioni disponibili…», «Leggo le informazioni del file…»); tra un passo e l'altro resta «Lucy sta pensando… N s» (già fatto, Task 10).
- **Tetti:** obiettivo 30 s per una risposta completa; **tetto rigido 60 s per turno**: allo scadere Lucy si ferma e risponde con quello che ha già verificato e cosa no (messaggio costruito dall'harness con i risultati degli strumenti già avuti, non un errore tecnico). **Tetto al ragionamento** per passaggio (valore da tarare con la batteria; meccanismo da verificare su vLLM per Qwen3.6 e Qwen4, per esempio limite di token di ragionamento o `reasoning_effort`).
- **Primo passo più veloce (da misurare, non da dare per buono):** il passaggio che sceglie lo strumento con poco ragionamento, la risposta finale con ragionamento pieno. Si adotta solo se la batteria non peggiora (il 04/12 il ragionamento spento del tutto ha dato 44/57 contro 55/57).
- **Analisi chiesta in chat più lunga del tetto (decisione dell'utente):** le analisi della chat **passano davanti** ai file in arrivo nella coda; allo scadere dei 60 s Lucy risponde «ci sto lavorando, ti scrivo appena ho finito» e, a fine analisi, **il risultato arriva in chat da solo** (primo messaggio di Lucy non chiesto: evento nuovo della chat, che arriva anche se l'operatore ha la pagina chiusa e la riapre). Il tetto di 60 s vale per il turno, non per l'analisi (che ha il suo tempo massimo della coda).
- **Coda:** tempo massimo per l'analisi di un file (valore da configurazione); allo scadere il processo figlio si termina, il file va in «Errore tecnico», il pool si ricrea (meccanismo del colpevole già esistente).

### 5.3 Motore e Lucy sincronizzati

- **Funzioni lette all'avvio:** Lucy legge dal motore installato versione, moduli, ricette e azioni; elenchi e descrizioni degli strumenti si costruiscono da lì (una correzione nuova del motore compare a Lucy senza codice nuovo). Gli strumenti restano quelli di oggi (`applica_correzione` generico, non uno strumento per azione: decisione di Claude, per non cambiare i nomi e i casi della batteria). Una funzione attesa che manca → errore chiaro all'avvio o messaggio chiaro in chat, mai un fallimento a metà.
- **Versione minima del motore** dichiarata da Lucy e verificata all'avvio (coerente con i canali stabile/prova proposti a Fabio).
- **Batteria comune:** a ogni cambio del motore si rifà anche la batteria di Lucy.
- **Strumento `descrivi(file)`:** usa il modulo `descrivi_file` del motore (pagine e box in mm, versione PDF/PDF-X, intenti d'uscita, spazi colore, font incorporati o no, immagini con ppi, tinte piatte, trasparenze, livelli, tracciati di taglio) per le domande rapide; il risultato si salva nel fascicolo come gli esiti. Il nome dei profili ICC arriverà quando il motore lo esporrà. Tempo su file grandi: da misurare.

### 5.4 Stabilità del servizio

- **Riavvio automatico:** vLLM con politica di riavvio Docker; pagina (server Lucy) come servizio di sistema; dopo un riavvio della PGX tutto torna su senza interventi.
- **Stato visibile:** indicatore discreto nella pagina (modello / motore raggiungibili). Modello che non risponde, chiave rifiutata o tempo scaduto → in chat un messaggio chiaro («il modello non risponde, riprovo tra poco»), mai un 401 o un traceback. La coda e le analisi funzionano anche senza modello.
- **Isolamento:** tutto il lavoro col motore chiesto dalla chat (analisi, correzioni, immagini `mostra_*`) passa dalla coda dei lavori in processo separato invece di girare nel processo del server (decisione di Claude: anche correzioni e immagini usano PDFium). È un **tipo di lavoro a parte** (decisione di Claude): non compare nell'elenco della coda della pagina, non cambia lo stato del file mostrato (resta quello d'arrivo), il suo esito va nel fascicolo; se il processo muore l'errore arriva solo in chat. Una conversazione in errore non tocca le altre.
- **Una conversazione per consegna (decisione dell'utente):** oggi la storia è per operatore e continua cambiando consegna (il modello si porta dietro file di un altro fascicolo). Diventa una conversazione per consegna: aprire un'altra consegna apre la sua chat, tornandoci si ritrova lo storico. **Si salva su disco** (oggi solo in memoria) e si ritrova dopo un riavvio, anche nella pagina. **Conservazione 90 giorni** (design della chat del 16/11), poi pulizia automatica.
- **Cambio di modello come procedura:** fermare, avviare, batteria, tornare indietro se la batteria non passa (generalizzazione dello script `vllm-nightly-e-batteria.sh` del 04/12). Stessa logica per le versioni del motore.
- **Diagnosi:** comando `lucy-stato` (modello, motore e versione, coda, spazio su disco, ultimi errori, ultimi interventi del guardiano) per chi assiste il cliente. **Chi viene avvisato (scelta dell'utente):** solo operatore e responsabile del cliente, dalla pagina e da `lucy-stato`; niente esce dalla PGX.

## 6. Ordine proposto (decide il piano)

1. Correzioni negli esiti + guardiano (5.1) — il difetto più frequente in tutti i modelli.
2. Tempi: riscontro concreto, tetti, coda con tempo massimo (5.2).
3. Stabilità: riavvii, stato visibile, messaggi chiari, analisi della chat nella coda, conversazioni su disco, `lucy-stato` (5.4).
4. Sincronia col motore e `descrivi` (5.3).
5. Misure: primo passo con poco ragionamento; poi decisione sulla corsia veloce (seconda fase).

Ogni passo chiude con la batteria su vLLM (3 giri) confrontata con l'ultima superata (persona v6, NVFP4: 55/57, 0 inventati, 7,1 s di mediana).

## 7. Lasciato al costruttore

- Il meccanismo esatto del guardiano in Pydantic AI (validatore della risposta con nuovo tentativo, o controllo dopo la corsa con un secondo giro esplicito), compreso come conviva con lo streaming.
- Come mostrare il testo approvato (intero o a pezzi veloci) senza ritirarlo mai.
- Il formato del registro del guardiano e delle conversazioni su disco (in linea con `coda.json`/`eventi.jsonl`).
- Il meccanismo del tetto al ragionamento su vLLM per ciascun modello.
- Servizio di sistema per la pagina (systemd utente o di sistema) sulla PGX.
