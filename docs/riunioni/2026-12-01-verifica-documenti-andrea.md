# GRAPHIC AI · confronto tra i documenti di Andrea e il lavoro su Lucy

01/12/2026 · Per Andrea

Abbiamo letto l'esportazione del progetto GRAPHIC AI: istruzioni, brief v25, documento completo, piano attività e mockup. L'abbiamo confrontata con i documenti di lavoro di Lucy.

**In breve:** sulle cose importanti siamo d'accordo. Ci sono alcuni punti in cui i tuoi documenti dicono cose diverse da quelli di Lucy, e qualche piccolo errore da sistemare. Qui sotto trovi:
- le decisioni che servono da te (parte 1);
- le correzioni ai tuoi documenti (parte 2);
- cosa va aggiornato nei documenti di Lucy (parte 3).

---

## 1. Decisioni da prendere

**1.1 Come si chiama l'assistente in chat?**
- Nei tuoi documenti e nel mockup si chiama «Lucy» («Chat con Lucy», «Lucy suggerisce»).
- Dai documenti di Lucy risultava, dal 27/11, la scelta di chiamare **GRAPHIC AI** sia il prodotto sia l'assistente, e di tenere «Lucy» solo come nome interno.
- Attenzione: il tuo brief dice che il marchio «LUCY» è già registrato da altri. Mostrarlo ai clienti potrebbe creare problemi.
- **Proposta:** GRAPHIC AI anche in chat, finché il consulente in marchi non si esprime.

**1.2 Per quanto tempo conserviamo file e versioni?**
- Dai documenti di Lucy risultavano 90 giorni. Nel tuo documento c'è la proposta «consegna + 30 giorni».
- **Proposta:** un valore che ogni cliente può cambiare. Ci serve solo sapere quale mettere di partenza.

**1.3 Dove stanno i file del cliente?**
- Dai documenti di Lucy risultavano sul disco della PGX. Nei tuoi documenti stanno sul NAS dell'ufficio del cliente, e anche la pagina di blocco della licenza lo dice.
- Va bene, ma va deciso cosa fare con il cliente Base che non ha un NAS.
- **Proposta:** NAS quando c'è, altrimenti il disco della PGX.

**1.4 In che lingua si scrive il codice?**
- La convenzione del documento dice «codice in inglese». Il codice che esiste già (Lucy e motore di controllo) è scritto in italiano.
- Tradurlo tutto costa tempo e non cambia niente per i clienti.
- **Proposta:** il codice esistente resta com'è. Per il codice nuovo decide Fabio.

**1.5 Chi fa cosa nei prossimi mesi?**
- Nel piano attività la chat e il server li sviluppa Gabriele da gennaio, la scelta del modello AI la fa Fabio, e Marco fa solo il passaggio di consegne a dicembre.
- Una parte di questo lavoro però **è già fatta**:
  - il cervello dell'assistente (strumenti, carattere, oltre 100 prove automatiche);
  - una batteria di prove sui modelli AI;
  - una prova sui rifiuti (vedi 1.6);
  - il progetto della pagina operatore.
- Nel documento completo la chat risulta ancora «bozze grafiche».
- **Proposta:** un incontro con Fabio per aggiornare il piano e non fare due volte lo stesso lavoro.

**1.6 Un criterio in più per scegliere il modello AI**
- Nei tuoi documenti il modello sembra già scelto (Qwen3.6). In realtà è ancora in prova.
- Nei documenti di Lucy c'è un criterio in più, che nei tuoi non compare: **il modello non deve mai rifiutarsi di analizzare un file e non deve fare prediche sul contenuto**. Esempi: foto di guerra, nudi, interventi chirurgici, bambini, temi religiosi o politici. Per un prodotto venduto, un «non posso analizzare questa immagine» è un disservizio.
- Risultato finora: Qwen3.6 nella versione normale ha rifiutato 12 volte su 114 quando risponde in fretta, 0 volte quando ragiona. Un altro modello (Inkling 2 Mini) lo proveremo sulla PGX.
- **Da decidere:** se questo criterio entra tra le regole del prodotto (proposta: sì).

**1.7 Che cosa vuol dire «un solo modello»?**
- Il principio 5 dice che «il modello resta unico». Dai documenti di Lucy risulta invece l'idea di usare più modelli sulla stessa PGX: uno veloce per la chat, uno per guardare le immagini, uno di riserva se il primo si rifiuta.
- **Proposta:** scrivere «lo stesso modello per tutti i clienti, aggiornato solo dalla sede». Così non si esclude l'uso di più modelli insieme.

---

## 2. Correzioni ai documenti

**2.1 Data di arrivo delle PGX.** Il documento dice «arrivate il 16/11/2026». In realtà sono arrivate più tardi, tra il 25 e il 27/11.

**2.2 Attività superate nel piano.**
- **F1.4 «Immagini su richiesta»:** era una regola della prima bozza della chat, caduta quando abbiamo scelto la B2. Ora le immagini stanno nella coda e nel dettaglio del file.
- **F0.6 e «prime tre settimane»:** prevedono di mostrare le bozze della chat ai grafici. Le bozze sono superate dalla B2, e a dicembre non abbiamo grafici a cui mostrarle.
- **F1.9 «Disegno della coda lavori con i grafici»:** la coda è già disegnata (B2). Si può trasformare in «prova della B2 con i grafici del partner anticipato».

**2.3 Correzioni del mockup che non hanno giornate nel piano.**
- Il mockup mostra questi pulsanti: Scala, Converti RGB→CMYK, Estendi fondo, Applica a tutti i file simili, occhielli.
- Nel piano c'è solo F1.6 (abbondanza e testo in tracciati).
- Anche la «Confezione» descritta nel perimetro (occhielli, giunte, pannelli, livello di bianco) non ha giornate.
- O si aggiungono le giornate, o si decide cosa resta fuori dal primo rilascio.

**2.4 Conversione RGB→CMYK «con il profilo del supporto».** Il perimetro dice che i profili colore (ICC) sono fuori dalla prima fase.
- **Proposta:** usare i profili che il cliente ha già sì, crearli o calibrarli no.

**2.5 L'esempio del roll-up nel mockup.** Un file di 80×200 cm ingrandito del 106% diventa circa 85×212 cm, non 85×200. La proposta giusta è un'altra: allungare i lati, oppure ingrandire e lasciare che l'eccedenza finisca nella base del roll-up.

**2.6 «I clienti non fanno da collaudatori».**
- Il documento dice che la validazione «non chiede lavoro ai clienti».
- Però il partner anticipato e la sezione «Novità in prova» sono proprio clienti che provano, votano e segnalano.
- **Proposta:** «i clienti normali non fanno mai da collaudatori; i clienti partner sì, per accordo e con condizioni migliori».

**2.7 Il team che guarda un file sulla PGX del partner.** Anche solo guardarlo a schermo significa che il contenuto esce dall'ufficio del cliente. Il principio 1 invece dice «né interi, né anteprime, né estratti».
- **Proposta:** scriverlo come eccezione esplicita, con il permesso del cliente caso per caso.

**2.8 Tre modi diversi di chiamare lo stato dei lavori.**
- Nelle istruzioni: «Pronto / Da approvare / Da decidere».
- Nella dashboard: «arrivato … in produzione».
- Nel mockup: «Errore da risolvere / Serve un'informazione / Pronti».
- **Proposta:** usare ovunque i nomi del mockup B2, gli stessi che vedrà il grafico.

**2.9 Il server 3003.**
- Nel documento il server 3003 è «parte del prodotto» e «primo esempio delle API».
- Oggi il server 3003 serve solo a MasterFLOW e resta così. GRAPHIC AI usa il motore di controllo in modo diretto.
- Le API del prodotto per gestionali ed e-commerce (F2.4) vanno costruite nuove.

**2.10 Libreria per l'assistente.** Tra i punti aperti c'è «OpenAI Agents SDK o Pydantic AI». È già scelta **Pydantic AI**, perché l'altra manda per impostazione dei dati a OpenAI, contro il principio sui dati dei clienti.

**2.11 Piccole incoerenze.**
- Settimane di progetto: 36 contro 60 (lo segnala già il foglio).
- Recupero conoscenza Enfocus: nel documento è indicato in «F0–F1», nel piano solo in F1. Anche il responsabile della verifica non coincide (Jacopo nel documento, Marco nel piano).
- PGX al partner anticipato: «01/03» nelle date chiave, ma l'installazione nel piano parte dall'8/3.
- Il documento chiama la stessa macchina a volte «PGX centrale», a volte «PGX master».
- Il mockup scrive «dpi» dove il motore di controllo dice «ppi».

---

## 3. Cosa va aggiornato nei documenti di Lucy

Nei documenti di Lucy c'erano idee che i tuoi documenti hanno superato. Le correggiamo:

- **Il «cervello» in sede:** dai documenti di Lucy risultava l'invio di anteprime e, con consenso, file interi. Cade: in sede viaggiano solo regole, conoscenza e numeri, come dice il principio 1.
- **Il reparto interno come primo tester:** cade. Il primo cliente è il partner anticipato. La PGX 1 serve per collaudo e dimostrazioni, la PGX 2 per lo sviluppo.
- **«Nessun collegamento verso l'esterno»:** lo riscriviamo così. Verso la sede escono solo licenza, versione e numeri di utilizzo e monitoraggio, in un formato fisso e controllato; mai file né contenuti.
- **Pagina operatore:** aggiungiamo gli avvisi di licenza, la pagina di blocco e la sezione «Novità in prova». Registriamo fin da subito tempi, errori e provenienza dei lavori, che serviranno al monitoraggio e ai KPI.

---

## Cosa ci serve da te

1. Le risposte ai punti della parte 1 (anche solo «ok» alle proposte).
2. Il via alle correzioni della parte 2 nei documenti del progetto.
3. Una data per l'incontro con Fabio sul punto 1.5.
