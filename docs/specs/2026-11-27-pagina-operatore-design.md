# Pagina operatore di Graphic AI — design

Data: 2026-11-27 · Aggiornato: 2026-12-03 (allineamento ai documenti di Andrea, esportazione v2 del 01/12) · Stato: **approvato da Andrea** (comunicato dall'utente il 04/12/2026) · Sostituisce in parte: [design della chat](2026-11-16-chat-lucy-design.md) (§2 «solo conversazione», §6.1, §7 aspetto e variante D). Resta valido: [design complessivo](2026-11-16-assistente-grafico-lucy-design.md), architettura e caricamenti della chat (§8, §10-ter).
Riferimento visivo: mockup di Andrea, variante **B2** (`docs/bozze/2026-11-27-pagina-operatore/mockup-andrea.html`; sorgente leggibile della B2 in `b2-sorgente.html`).

## 1. Perché

Andrea (titolare) ha disegnato l'ambiente di lavoro che vuole per gli operatori: una pagina unica in cui l'operatore parla con Lucy **e** vede a colpo d'occhio cosa c'è da gestire, cosa sta lavorando e cosa è pronto, per sé e per tutto l'ufficio. La chat da sola non basta: in prestampa si lavora su una coda di file con consegne diverse, e chi la gestisce deve vederla.

L'utente ha deciso di adottare questa proposta: le regole della chat del 16/11 erano una bozza e cambiano dove la contraddicono.

## 2. Decisioni dell'utente (27/11)

1. **Si usa la B2 di Andrea:** tre colonne (chat · Da gestire · In elaborazione/Pronti), filtro **I miei / Tutti / API**, dettaglio del file con anteprima e guide, scheda d'ordine e versioni.
2. **Tappe 1 e 2 solo con file caricati a mano.** Gli ordini via API (gestionale, e-commerce) vengono dopo, con l'attività F2.4 del piano di Andrea. *Attenzione ai termini:* in questo documento «tappa 1/2» è l'ordine di costruzione di Lucy (§14); il **primo rilascio del prodotto** (30/06/2027, piano di Andrea) comprende anche API e correzioni nuove.
3. **La scheda d'ordine la compila Lucy:** dal nome del file e dalla chat; chiede solo ciò che manca; l'operatore la vede e la corregge nel dettaglio.
4. **Il motore parte subito, la scheda in parallelo** (approccio B, §5).
5. **Le nuove correzioni del motore** (scala/adatta il formato, RGB→CMYK, estendi fondo, occhielli, applica a tutti i file simili; confezione: giunte, pannelli, livello di bianco) si implementano **direttamente nel progetto del motore**, dopo la tappa 1 e **dentro il primo rilascio del prodotto** (attività F2.21 di Andrea, settimane 17–27, cioè da fine marzo a giugno 2027; giornate da stimare con Fabio). La pagina usa le correzioni che esistono e accoglie le nuove senza modifiche (§7.3). RGB→CMYK usa i profili standard inclusi nella soluzione e quelli del cliente (§9-bis); creare o calibrare profili è fuori dal primo rilascio.
6. **Quando l'operatore trascina dei file, la prima cosa è chiedere cosa farne;** i file buoni vengono poi lavorati secondo le indicazioni (§7.0).
7. **Nomi (decisione di Andrea, 01/12, A02; sostituisce quella del 27/11):** la soluzione si chiama **Graphic AI**, l'assistente in chat si chiama **Lucy**, anche verso i clienti. Il marchio «LUCY» risulta registrato da altri: entrambi i nomi passano dal consulente in marchi, quindi nel codice il nome mostrato all'operatore sta in un solo punto di configurazione.
8. **Prima tappa in locale sul Mac:** imbastire l'interfaccia e collegarla al motore, per farla approvare ad Andrea; il PGX (arrivato) viene dopo (§14).

## 3. Cosa cambia rispetto al 16/11

| Prima (bozza) | Ora |
|---|---|
| Solo conversazione, niente cruscotti | Pagina operatore a tre colonne |
| Immagini solo su richiesta, nessuna eccezione | Miniature e prima/dopo sulle schede della coda e nel dettaglio; **dentro la chat** la regola resta (§8, scelta di Claude) |
| Variante D: scuro #262626, Literata + Atkinson | Aspetto del mockup: chiaro, Inter (§10) |
| Fascicolo aperto dalla chat | Il file si apre dalla coda (dettaglio); il fascicolo resta come raggruppamento della consegna |
| Lucy parla dei file e basta | Lucy compila anche la scheda d'ordine |

Restano: fascicolo per consegna con una scheda per file, fascicoli dell'ufficio e conversazioni personali, conservazione di 90 giorni dalla consegna, ora modificabile dall'amministratore (§9-bis), caricamento a pezzi con ripresa (20 GB per file), stack React + TypeScript + FastAPI + SSE + PostgreSQL, Pydantic AI senza terminale, motore come libreria, accesso con nome e password.

## 4. Obiettivi, non obiettivi, anti-obiettivi

**Obiettivi (tappe 1 e 2)**
1. Pagina operatore come nella B2, filtro I miei / Tutti.
2. Trascinamento di file e cartelle in qualunque punto della pagina; analisi del motore che parte subito.
3. Coda «Da gestire» con i file che richiedono un intervento, ordinata per consegna.
4. Scheda d'ordine compilata da Lucy, confermabile e modificabile dall'operatore, usata per il controllo delle misure.
5. Dettaglio del file: anteprima con guide e zoom, scheda d'ordine, versioni con ripristino.
6. Aggiornamenti in diretta: un file cambia colonna senza ricaricare la pagina, anche per i colleghi.

**Non obiettivi delle tappe 1 e 2** (fanno parte del primo rilascio del prodotto, ma vengono dopo)
- Ordini via API da gestionale ed e-commerce (F2.4; il filtro «API» c'è ma è nascosto finché non esistono, §7.1).
- Nuove correzioni del motore (F2.21, le scrive il progetto del motore).
- «Applica a tutti i file simili» (F2.21; dipende dalle correzioni nuove e da una definizione di «simile»; §13).
- Licenza vera, invio dei dati alla PGX master e «Novità in prova» funzionanti: nelle tappe 1 e 2 la pagina ha già i posti e i registri (§10-bis), il collegamento con la sede arriva con le attività del piano di Andrea.
- Regole per cliente salvate in memoria («Per Edil Nord usa sempre mesh 340»): la memoria ha il suo design; nel primo rilascio Lucy le applica solo al fascicolo corrente (§13).
- Pianificazione della stampa (macchina, ora di stampa), app per telefono, accesso da internet.

**Anti-obiettivi**
- Una coda che dice «tutto ok» quando il motore non ha ancora finito, o che perde un file.
- Una scheda d'ordine in cui non si capisce cosa ha dedotto Lucy e cosa ha confermato una persona.
- Lucy che modifica un file senza il sì dell'operatore, o una correzione che non si può annullare.
- Due operatori che lavorano lo stesso file senza saperlo.
- Anteprime su colori che falsano la percezione (intorno neutro).

## 5. Approcci considerati (ordine tra scheda e motore)

- **A. Prima la scheda, poi il motore** con le misure: un solo passaggio, ma il motore aspetta Lucy (secondi per file; con 30 file si sente).
- **B. Motore subito senza misure, scheda in parallelo, poi controllo con le misure** — **scelto dall'utente.** I problemi gravi compaiono subito; il confronto con l'ordine arriva appena la misura c'è. Costo: per i file con misura il motore lavora due volte (da misurare sui file grandi prima del piano). Quando arriveranno le API la scheda sarà già piena all'arrivo e B si comporta come A senza riscrivere nulla.
- **C. Solo motore, Lucy compila la scheda quando l'operatore apre il file:** scartata, la coda non potrebbe mai dire «file 80 cm, ordine 85».

## 6. Schermo

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ G Graphic AI  Trascina file in qualunque punto [ I miei 2 | Tutti 5 ]   GR ▾ │
├───────────────────┬────────────────────────────────────┬─────────────────────┤
│ Chat con Lucy     │ Da gestire · 2   i tuoi · per cons.│ In elaborazione · 3 │
│                   │ ┌────────────────────────────────┐ │ ▢ Vetrofania… ▓▓░ GR│
│ tu: controlla i 6 │ │●Errore  Telo_500x200.pdf  dom. │ │ ▢ Forex_120x80 ▓░ GR│
│ file Rossi, PVC…  │ │ [miniat.] · logo 38 ppi        │ │                     │
│ AI: fatto 4 su 6  │ │ [Chiedi file nuovo][Dettaglio] │ ├─────────────────────┤
│ …                 │ └────────────────────────────────┘ │ Pronti oggi · 27    │
│                   │ ┌────────────────────────────────┐ │ ✓ Pannello… GR 10:42│
│                   │ │●Informazione Rollup 85x200     │ │ ✓ Striscione…  10:40│
│                   │ │ File 80×200, ordine 85×200 …   │ │ …                   │
│ [Scrivi…  📎 Invia]│ └────────────────────────────────┘ │ Vedi tutti i pronti │
└───────────────────┴────────────────────────────────────┴─────────────────────┘
```

Su schermi stretti le colonne vanno a capo (chat sopra, poi coda, poi flusso), come nel mockup.

## 7. La coda

### 7.0 Arrivo dei file (decisione dell'utente)

```
trascini 6 file ──► Lucy, in chat, subito, una sola domanda per consegna:
                    «Ho ricevuto 6 file di Rossi Arredamenti. Dai nomi leggo
                     4 banner 300×100 e 2 roll-up 85×200. Cosa ne faccio?
                     Supporto, finiture, consegna?»
                    (intanto il motore li analizza senza misure)
operatore: «PVC 510, occhielli ogni 50, consegna venerdì»
                ──► le schede d'ordine si compilano con le indicazioni
                ──► controllo con le misure
                ──► i file a posto vengono lavorati così e vanno nei Pronti
                ──► gli altri vanno in «Da gestire», con il motivo
```

- **Una domanda per consegna**, non per file: Lucy propone ciò che ha letto dai nomi, l'operatore corregge o completa.
- **Le indicazioni dell'operatore valgono come conferma** delle schede della consegna; non si conferma scheda per scheda. Una scheda resta «proposta» solo per i campi che l'operatore non ha toccato e che Lucy ha dedotto da sola; il secondo controllo parte comunque con la misura proposta.
- **Se l'operatore non risponde** (scelta di Claude): la consegna compare in cima a «Da gestire» come **«Aspetta indicazioni»**, con l'elenco dei file e i problemi già trovati; non resta mai invisibile.
- **«Lavorati secondo le indicazioni»** nel primo rilascio: controllati con misure e supporto indicati, più le correzioni esistenti se l'operatore le chiede. Le correzioni nuove (occhielli, profilo del supporto…) si agganciano quando il motore le avrà.

### 7.1 Filtro e assegnazione

- **I miei:** i file di cui l'operatore è responsabile. **Tutti (ufficio):** tutti. **API:** nascosto finché non esistono ordini via API (scelta di Claude: un pulsante sempre vuoto confonde).
- **Responsabile** (scelta di Claude): chi carica il file. Un collega può premere **Prendo io** e diventa responsabile; il cambio è visibile a tutti in diretta e registrato nel caso. Un file non ha mai due responsabili.
- I contatori sul filtro contano i file **da gestire**.

### 7.2 Stati e colonne

| Stato del motore / del file | Dove sta | Etichetta |
|---|---|---|
| caricamento o analisi in corso | In elaborazione | barra vera per il caricamento, indeterminata per l'analisi (`run_job` non dà avanzamento) |
| consegna senza indicazioni dell'operatore | Da gestire, in cima | **Aspetta indicazioni** |
| `rifiutato` | Da gestire | **Errore da risolvere** (rosso) |
| `in_attesa_decisione`, oppure scheda con un dato mancante che serve al motore, oppure misura del file diversa dall'ordine | Da gestire | **Serve un'informazione** (giallo) |
| `errore` (il motore si è fermato) | Da gestire | **Errore tecnico** (grigio), con «Riprova» e la segnalazione automatica (scelta di Claude: nel mockup non c'è, ma un file non deve sparire) |
| `completato` con le indicazioni dell'operatore (anche se qualche campo resta «proposto», segnalato con un segno), oppure l'operatore ha deciso | Pronti | ✓ con responsabile e ora |

**Nomi degli stati (elenco unico di Andrea, 01/12, A21):** In arrivo (caricamento in corso) · In elaborazione (analisi) · Da gestire, con le voci Errore da risolvere e Serve un'informazione · Pronto · In produzione. Le stesse parole valgono nella pagina, nella chat e nei documenti. «Aspetta indicazioni» ed «Errore tecnico» sono voci in più di «Da gestire» proposte da Claude, da far approvare ad Andrea. **In produzione** (scelta di Claude): il file è passato da Pronto a In produzione quando l'operatore lo scarica per la stampa o lo manda a un'uscita automatica; nelle tappe 1 e 2 conta solo lo scaricamento.

Un file esce da «Da gestire» solo per una decisione registrata: correzione applicata e rianalisi pulita, **Va bene così** (accetta il problema con una nota; scelta di Claude, nel mockup manca ma senza di essa un avviso accettabile resterebbe in coda per sempre), **Chiedi file nuovo al cliente** (il file passa in attesa del cliente; ricompare quando arriva la nuova versione), oppure scarto.

**Ordine della coda:** per data di consegna (dalla scheda), poi gravità (errori prima delle informazioni), poi arrivo. Senza data di consegna il file va in fondo e Lucy la chiede.

### 7.3 Azioni sulle schede

Ogni scheda mostra al massimo tre pulsanti; il primo è l'azione consigliata.
- **Correzioni:** oggi il motore non collega un'azione ai problemi che risolve (`Azione` ha solo nome, descrizione, versione e schema dei parametri). Nel primo rilascio il collegamento sta in **una piccola tabella in Lucy** per le due correzioni esistenti (`testo_nero_k100`, `rinomina_tinte_taglio`). **Da proporre al lavoro sulle correzioni nel motore:** un campo «problemi che risolve» su ogni `Azione`; da allora la tabella sparisce e i pulsanti nuovi compaiono da soli. Il pulsante **è** il sì dell'operatore; il risultato è una nuova versione annullabile (§9.3).
- **Domande del motore** (`chiedi`, che oggi ha solo una motivazione, senza opzioni): nel primo rilascio i pulsanti sono quelli generici (correzione se esiste, Va bene così, Chiedi file nuovo al cliente); le domande specifiche esistono solo per la scheda d'ordine (misura, consegna…).
- **Sempre disponibili:** Dettaglio («Anteprima e versioni»), Prendo io (se non è tuo), Va bene così, Chiedi file nuovo al cliente.
- **Chiedi file nuovo al cliente** nel primo rilascio prepara il testo della richiesta (problemi in parole semplici) da copiare; l'invio di email è fuori ambito.

### 7.4 Colonna destra

**In elaborazione** (file, origine, avanzamento, responsabile) e **Pronti oggi** (ultimi 6 e il conteggio; «Vedi tutti i pronti» apre l'elenco filtrabile per giorno). Dai pronti si scaricano file corretto e report.

## 8. La chat

Resta la colonna di sinistra, sempre visibile, e la conversazione resta personale. Cambia il suo ruolo: le istruzioni a parole («6 file di Rossi, PVC 510, occhielli ogni 50 cm») finiscono nelle schede d'ordine (§9), e Lucy rimanda alla coda («per gli altri due trovi le proposte al centro»).

- **Lucy scrive di sua iniziativa** (turno avviato dal server) solo in due momenti per consegna: all'arrivo dei file (la domanda di §7.0) e a lavoro finito (un riassunto: «4 pronti, 2 da gestire: …»). Mai un messaggio per file.
- **Immagini in chat solo su richiesta** (scelta di Claude, correggibile): le immagini ora stanno nella coda e nel dettaglio, quindi in chat non servono di iniziativa; la persona e la batteria («0 immagini non richieste») restano come sono.
- Ogni file nominato da Lucy è un collegamento che apre il dettaglio.
- **Il dettaglio non nasconde la chat** (scelta di Claude, diversa dal mockup): sugli schermi larghi il dettaglio occupa coda e colonna destra, la chat resta a sinistra; così si può chiedere «perché il logo è rosso?» guardando il file. Lucy sa quale file è aperto.

## 9. Il dettaglio del file

### 9.1 Anteprima

Come nella B2: pagina su fondo neutro, guide accendibili (**Abbondanza, Taglio, Zona sicura, Occhielli, Problemi**), zoom Adatta / 2× / 4× più trascinamento, didascalia della versione. Le guide disegnano i box del PDF (TrimBox, BleedBox) e le zone del motore; i problemi sono riquadri con l'etichetta del motore. Guide non pertinenti appaiono disattivate. File a più pagine: selettore di pagina (nel mockup non c'è). Immagini grandi a tasselli.

Zona sicura e passo degli occhielli vengono dalla scheda d'ordine (finiture) o dal profilo; se mancano, la guida è disattivata.

### 9.2 Scheda d'ordine

Campi (dal mockup): **Cliente, Misura, Supporto, Quantità, Finiture, Consegna**, più **Note**. Per ogni campo:
- **valore**;
- **da dove viene:** nome del file · chat · operatore · (in futuro) ordine via API;
- **stato:** *proposto* (dedotto da Lucy) o *confermato* (da una persona);
- **confronto col file**, scritto dal motore (es. «File 80 × 200 cm: mancano 5 cm in larghezza»), evidenziato se non torna.

L'operatore modifica un campo direttamente nella scheda o lo dice in chat; ogni modifica è registrata con autore e ora. Un pulsante **Conferma scheda** conferma tutti i campi proposti.

**Come la compila Lucy:**
1. **Nome del file, senza LLM:** un lettore deterministico estrae misure (`500x200`, `85x200`, `D60`), cliente se il fascicolo lo indica e parole note (supporti). **Unità e scala:** si sceglie l'unità (mm o cm) e la scala (1:1 o 1:10, le tavole in scala del grande formato) per cui le **proporzioni** del nome e del TrimBox del PDF coincidono e il rapporto di misura è il più vicino a 1; una differenza di qualche percento resta e diventa il confronto «file 80, ordine 85». Se nessuna combinazione torna o due tornano ugualmente, il campo resta vuoto e Lucy lo chiede nella domanda della consegna.
2. **Indicazioni dell'operatore** (risposta alla domanda di §7.0 o qualunque messaggio successivo): Lucy usa un nuovo strumento `aggiorna_scheda(file, campi)` per riportare ciò che l'operatore ha detto (anche per più file insieme: «tutti e 6 PVC 510»). Non inventa: un campo che non ha fonte resta vuoto.
3. **Chiede solo ciò che serve:** misura e consegna sono i campi che sbloccano il controllo e l'ordine della coda; gli altri si chiedono solo se un controllo li richiede.

### 9.3 Versioni

Come nella B2: **v1 originale** (mai modificato), poi una versione per ogni correzione applicata (autore Lucy o operatore, ora, descrizione), con stato *Attuale / Originale / Modifica / Proposta*. Si può **vedere** qualunque versione e **ripristinarla**; la barra gialla avvisa quando non si guarda l'attuale. Una «proposta» è una versione già prodotta ma non applicata (anteprima della correzione prima del sì): nasce **solo su richiesta** (dal dettaglio o dalla chat), mai in anticipo per ogni correzione possibile, per non occupare motore e disco con file da GB. Le versioni seguono il tempo di conservazione impostato dall'amministratore (§9-bis).

**File nuovo dal cliente** (dopo «Chiedi file nuovo al cliente»): si trascina sulla sua scheda, oppure arriva con lo stesso nome nello stesso fascicolo e Lucy chiede se è la nuova versione. Diventa una nuova versione dello stesso file («v3 · nuovo file dal cliente»), protetta come l'originale, e ripassa dall'analisi.

## 9-bis. Menu Impostazioni (amministratore della soluzione)

Decisioni di Andrea del 01/12 (A03, A18; attività F2.22). Un menu riservato all'**amministratore della soluzione presso il cliente**, non agli operatori:
- **Conservazione di file e versioni:** valore di partenza **90 giorni dalla consegna**, modificabile. Allo scadere restano fascicolo, esiti, decisioni e anteprime piccole (come nel design della chat, §10-ter).
- **Profili colore:** quelli standard inclusi nella soluzione (quali includere lo propone Fabio, verificando che si possano distribuire) più quelli del cliente, che l'amministratore carica qui. Servono alla conversione RGB→CMYK quando arriverà (F2.21).
- **Dove stanno i file** (A04): solo lettura, mostra la destinazione scelta all'installazione (§11) e lo spazio libero.

Nelle tappe 1 e 2 c'è solo la conservazione; i profili arrivano con le correzioni nuove. Il ruolo di amministratore arriva con l'accesso con nome e password (tappa 2); nella tappa 1 il menu è aperto a tutti.

## 10. Aspetto

Dal mockup: fondo #F4F5F7, schede bianche, testo #1A1D21, azione #1D4ED8, stati rosso #FDE7E7/#8F1D1D e giallo #FFF4D6/#6B4A00, chip colorati per persona; carattere **Inter** (OFL) servito dal server di Graphic AI, nessuna risorsa da internet. Pulsanti alti almeno 44 px, uso da tastiera, etichette per lettori di schermo, contrasto WCAG AA.

Scelte di Claude: il fondo dell'anteprima è **grigio neutro** senza scacchiera colorata (la scacchiera del mockup è grigia, va bene, ma senza dominanti); cifre tabellari per le misure. In alto il nome della soluzione, **Graphic AI**; la colonna della chat si intitola «Chat con Lucy» (decisione di Andrea, 01/12, A02).

## 10-bis. Licenza, «Novità in prova» e registri

Dal mockup B2 e dai documenti di Andrea (26–27/11, 01/12). Nelle tappe 1 e 2 si preparano i posti e i registri; il collegamento con la sede arriva con le attività del piano di Andrea.

- **Avvisi di licenza**, in una fascia in alto visibile a tutti gli operatori: scadenza della subscription 30 giorni prima; licenza non sincronizzata dal giorno 11 al 20.
- **Pagina di blocco** dal giorno 21 senza sincronizzazione: le elaborazioni si fermano, la pagina mostra «Aggiorna licenza» e il campo per il codice di sblocco di 7 giorni (generato solo dalla sede). Il testo dice dove sono i file (NAS, disco della PGX o disco esterno, §11): restano accessibili anche durante il blocco. Nella tappa 1 la pagina esiste ma si attiva solo a mano, per mostrarla.
- **«Novità in prova»** (solo presso i clienti partner, e presso il cliente che ha chiesto la novità): una sezione della pagina con una scheda per novità (cosa fa, su quali lavori, istruzioni, cosa controllare, esempi su file di prova della sede, versione e durata). Si attiva su un lavoro, un cliente o un periodo, in modalità «suggerisce», e si risponde **Funziona / Imperfezione** (tipo, gravità, descrizione, lavoro di riferimento) **/ Non mi serve**; ogni segnalazione mostra il suo stato (ricevuta, in correzione, corretta nella versione X). Fuori dalle tappe 1 e 2: arriva con il ciclo di validazione.
- **Registri da subito:** per ogni file si registrano tempi (arrivo, inizio e fine analisi, attesa in «Da gestire», pronto), errori del motore e di Lucy, provenienza (caricato a mano / API, con fonte), esito e operatore. Restano sulla PGX del cliente; in sede andranno solo **numeri e codici** in un formato fisso e controllato (licenza, versione, numeri di utilizzo e monitoraggio), mai file, nomi di file o contenuti. Servono al monitoraggio delle PGX in campo e ai KPI.

## 11. Architettura

Come §8 del design della chat, con queste aggiunte:
- **Dove stanno i file** (decisione di Andrea, 01/12, A04): sul **NAS del cliente** quando c'è; altrimenti (livello Base, una sola PGX) sul **disco della PGX** o su un **disco esterno USB-C** collegato alla PGX; con più PGX serve il NAS. La destinazione è un solo percorso scelto all'installazione: il codice non distingue i tre casi. Chi fa il backup quando i file non stanno sul NAS lo dice il contratto. Nelle tappe 1 e 2 una cartella locale.
- **Stato del file** (nuova tabella): fascicolo, file, responsabile, stato della coda, data di consegna, versione attuale; ogni passaggio di stato è un evento.
- **Scheda d'ordine** (nuova tabella o documento JSON per file) con valore, fonte, stato e autore per campo.
- **Flusso eventi:** oltre alla chat, un canale SSE dell'ufficio con gli eventi della coda (nuovo file, avanzamento, cambio stato, cambio responsabile, scheda aggiornata); ogni pagina aggiorna la vista secondo il filtro. Ricollegamento con recupero degli eventi persi.
- **Lavori del motore:** una coda di lavori sul server (`run_job` in un processo separato; il rendering resta in serie come oggi). Approccio B: primo lavoro con `grande_formato_senza_misure`; quando la scheda ha la misura, secondo lavoro con `grande_formato` e `formato_finito_mm`. Se la misura cambia, si rilancia; un lavoro superato viene annullato o ignorato.
- **Strumenti di Lucy:** quelli esistenti (`analizza`, `elenca_correzioni`, `applica_correzione`, `mostra_*`…) più `aggiorna_scheda` e `apri_dettaglio` (porta in primo piano un file nella pagina dell'operatore). `analizza` resta per i casi chiesti in chat; l'analisi all'arrivo la avvia il server, non il modello.
- **Pronto per le API:** la scheda ha già il campo fonte; un futuro connettore la crea compilata e mette il file in coda con origine «API · Gestionale, ord. N».

## 12. Test

- Lettore del nome del file: casi con mm/cm, misure con `x`/`×`, diametri, numeri che non sono misure (date, versioni, codici).
- Macchina degli stati della coda: ogni passaggio, file che non si perdono, un solo responsabile.
- Approccio B: misura arrivata prima e dopo la fine del primo lavoro, misura cambiata a metà, motore in errore.
- Batteria di Lucy: nuovi casi sulla scheda (compila da chat, non inventa campi, chiede la misura mancante, aggiorna più file).
- Playwright su Chromium, Firefox, WebKit: trascinamento, coda in diretta su due utenti, Prendo io, dettaglio con guide e zoom, ripristino di una versione, chat accanto al dettaglio.

## 13. Scelte di Claude (correggibili)

- API nascosto finché non ci sono ordini via API.
- Responsabile = chi carica; Prendo io lo cambia.
- Stato «Errore tecnico» e azione «Va bene così», assenti nel mockup.
- Il dettaglio lascia visibile la chat.
- Immagini in chat ancora solo su richiesta.
- «Chiedi file nuovo al cliente» prepara il testo, non invia email.
- Regole per cliente («per Edil Nord sempre mesh 340»): nel primo rilascio valgono per il fascicolo corrente; «Salva regola» arriva con il design della memoria.
- Collegamento correzione → problema in una tabella di Lucy finché il motore non lo dichiara.
- Pulsanti generici per le domande del motore; domande specifiche solo per la scheda.
- «Aspetta indicazioni» per le consegne senza risposta.
- Lucy scrive di sua iniziativa solo all'arrivo e alla fine di una consegna.
- Barra indeterminata durante l'analisi.
- Proposte di correzione solo su richiesta.
- File nuovo dal cliente come nuova versione dello stesso file.
- Unità e scala (1:1, 1:10) dal confronto delle proporzioni con il PDF.
- Tappa 1 senza PostgreSQL, senza password, caricamento semplice.
- Voci «Aspetta indicazioni» ed «Errore tecnico» dentro «Da gestire»; «In produzione» quando il file viene scaricato o mandato in uscita.
- Menu Impostazioni aperto a tutti nella tappa 1; pagina di blocco attivabile solo a mano.
- Nome mostrato all'operatore («Lucy», «Graphic AI») in un solo punto di configurazione, in attesa del consulente in marchi.

## 14. Ordine di costruzione

### Tappa 1 — in locale sul Mac, da far approvare ad Andrea (decisione dell'utente)

Obiettivo: la pagina della B2 che funziona davvero con il motore, su file di prova senza dati di clienti. Scelte di Claude per restare leggeri e non buttare lavoro:
- **React + TypeScript (Vite) e FastAPI**, come nel design definitivo: il codice dell'interfaccia resta.
- **Motore come libreria** (come l'harness di oggi): il server 3003 non serve.
- **Niente PostgreSQL in questa tappa:** stato e schede su disco nel fascicolo (`fascicolo.py` già salva i casi in JSON, in modo atomico). PostgreSQL arriva con la tappa 2.
- **Niente password:** si sceglie l'operatore da un elenco (per provare I miei / Tutti con due finestre).
- **Caricamento semplice** (file interi, limite basso); a pezzi con ripresa nella tappa 2.
- **Chat collegata all'harness esistente con LM Studio sul PC Windows** via tunnel SSH (l'utente lo apre quando serve), come per la batteria: si verificano collegamento e flusso, la qualità si giudica sul PGX.
- Primo compito: misurare quanto costa il doppio passaggio del motore (§5) su file grandi di prova.

Contenuto: pagina a tre colonne, trascinamento, domanda della consegna, analisi senza misure, lettore del nome, scheda d'ordine, secondo controllo con le misure, colonne in diretta (SSE), dettaglio con anteprima, guide, zoom e versioni, correzioni esistenti, Prendo io, Va bene così. **Il piano si ferma qui** per l'approvazione di Andrea.

### Tappa 2 — sul PGX

Docker, PostgreSQL, accesso con nome e password e area minima per gli utenti, caricamento a pezzi con ripresa e 20 GB, vLLM con il modello scelto, test sui tre browser. Prove sulla **PGX 1** (collaudo e dimostrazioni; la PGX 2 è per lo sviluppo), poi con il **partner anticipato**, primo cliente vero (PGX a marzo 2027): non c'è un reparto interno che fa da primo tester. Piano separato, dopo l'approvazione della tappa 1.

## 15. Lasciato a chi realizza

Schema delle tabelle, formato degli eventi, librerie dell'interfaccia e dello zoom (licenze permissive), come disegnare le guide dai box del PDF, struttura delle cartelle, coda dei lavori (processo, libreria).
