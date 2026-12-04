# Graphic AI · pagina operatore — punti per la riunione

27/11/2026 · Design completo: `docs/specs/2026-11-27-pagina-operatore-design.md`

## 1. Cosa abbiamo deciso

- **L'interfaccia è la proposta B2 di Andrea:** una pagina a tre colonne.
  - A sinistra la **chat con Lucy**.
  - Al centro la coda **Da gestire**, ordinata per consegna.
  - A destra i file **In elaborazione** e quelli **Pronti oggi**.
  - Un filtro **I miei / Tutti** e un **dettaglio del file** con anteprima, guide, scheda d'ordine e versioni.
- **Le regole precedenti della chat erano una bozza e cadono:** «solo conversazione», «immagini solo su richiesta», tema scuro.
- **Primo rilascio solo con file caricati a mano.** Gli ordini via API (gestionale, e-commerce) vengono in un secondo momento.
- **La scheda d'ordine la compila Lucy,** leggendo il nome del file e le indicazioni dell'operatore. L'operatore la vede e la corregge.
- **Le correzioni nuove si sviluppano a parte, nel motore:** abbondanza, scala, RGB→CMYK, occhielli. Quando ci sono, la pagina le mostra da sola.

## 2. Come lavora l'operatore

```
trascina i file ──► Lucy chiede subito, una volta per consegna:
                    «6 file di Rossi: dai nomi leggo 4 banner 300×100
                     e 2 roll-up 85×200. Supporto, finiture, consegna?»
                    (intanto il motore li sta già controllando)
risponde        ──► schede d'ordine compilate ──► controllo con le misure
                ──► file a posto: Pronti
                ──► file con problemi: Da gestire, con motivo e pulsanti
                    (correggi · va bene così · chiedi file nuovo · prendo io)
```

L'originale del cliente non si tocca mai. Ogni correzione crea una nuova versione, che si può annullare.

## 3. A che punto siamo

| Pezzo | Stato |
|---|---|
| Motore di preflight | Funziona; per ora ha 2 correzioni (nero K100, nomi delle tinte di taglio) |
| Cervello dell'assistente (strumenti, persona, prove) | Fatto e collaudato con modelli locali |
| Modello | Qwen3.6-35B: 51 risposte giuste su 57 nella batteria di prova, 0 rifiuti con il ragionamento attivo; da riprovare sul PGX |
| PGX | Arrivato, non ancora configurato |
| Pagina operatore | Design pronto, da approvare |

## 4. Proposta di lavoro

1. **Tappa 1, sul Mac:** la pagina della B2 funzionante e collegata al motore, con file di prova. Serve per l'approvazione di Andrea. Niente database e niente password: è una versione per vedere e provare.
2. **Tappa 2, sul PGX:** database, accesso con password, caricamenti grandi (fino a 20 GB), il modello vero, prove sulla PGX 1 e poi con il partner anticipato.
3. **In parallelo, nel motore:** le correzioni nuove.
4. **Dopo:** ordini via API, regole per cliente salvate («per Edil Nord sempre mesh 340»), «applica a tutti i file simili».

## 5. Da discutere

**Per Andrea (prodotto)**
1. ~~Nome del prodotto~~ **deciso da Andrea il 01/12:** la soluzione si chiama **Graphic AI**, l'assistente in chat **Lucy**, anche verso i clienti (marchi da sottoporre al consulente).
2. **Consegna senza risposta dell'operatore:** proponiamo di metterla in cima alla coda come «Aspetta indicazioni». Va bene?
3. **Responsabile del file:** chi lo carica; un collega lo prende con «Prendo io». Basta, o serve che qualcuno assegni i lavori?
4. **Due cose nuove rispetto al mockup:**
   - il pulsante **«Va bene così»**, per accettare un avviso e mandare il file in stampa lo stesso;
   - lo stato **«Errore tecnico»**, quando il motore si blocca.
5. **Dettaglio del file:** proponiamo di tenere la chat visibile accanto, per poter chiedere a Lucy mentre si guarda il file.
6. **«Chiedi file nuovo al cliente»:** all'inizio prepara solo il testo da copiare. Più avanti dovrà mandare l'email?

**Per lo sviluppo**
7. **Priorità delle correzioni nel motore.** La nostra proposta: abbondanza, poi scala ed estensione del fondo, poi RGB→CMYK, poi occhielli.
   - Ogni correzione deve dichiarare quali problemi risolve: così la pagina mostra il pulsante giusto in automatico.
   - **Attenzione al roll-up del mockup:** un file 80 × 200 scalato al 106% diventa 85 × **212,5**, non 85 × 200. La correzione deve offrire alternative: estendere i lati, oppure scalare e far finire l'eccedenza nella base.
8. **Ordini via API:** quali gestionali ed e-commerce, e in che formato arrivano gli ordini? Serve saperlo presto, anche se si fa dopo.
9. **MasterFLOW** continua a usare il server 3003 del motore. Graphic AI sul PGX avrà una sua installazione del motore. Ci sono controindicazioni?
10. **File in scala:** nel grande formato quanto spesso arrivano tavole in scala 1:10 o in altre scale? Lucy deve riconoscerle per leggere bene le misure.

## 6. Cosa ci serve alla fine della riunione

- Il via (o le correzioni) sul design, per partire con la tappa 1.
- Le risposte ai punti 2–4.
- Chi si occupa delle correzioni nel motore, e in che ordine.
