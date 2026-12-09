# Allineamento del motore AI preflight tra MasterFLOW e le PGX — proposta

Data: 2026-12-04 · Per: Fabio (attività F1.8 «Rilasci sviluppo → produzione con ritorno indietro» e F2.17 «aggiornamenti firmati, motore compilato») · Stato: **proposta**, da discutere.

## Il problema

Lo stesso motore gira in tre posti con esigenze diverse:
- **MasterFLOW** (server sulla porta 3003, Windows): uso quotidiano, non deve rompersi.
- **Graphic AI sulle PGX di sviluppo e collaudo** (PGX 1 e 2): cambia spesso, con Lucy.
- **Graphic AI sulle PGX dei clienti** (partner anticipato da marzo 2027, poi gli altri): devono avere una combinazione provata, aggiornabile e reversibile, senza che il cliente possa metterci mano.

Oggi Lucy usa il motore direttamente dalla cartella di sviluppo sul Mac: va bene per sviluppare, non per installare.

## Decisione già presa (utente, 04/12)

**MasterFLOW segue il canale stabile.**

## Proposta

1. **Un solo repository, versioni numerate.** Il motore si sviluppa solo nel suo repository. Ogni rilascio ha un numero (es. 0.4.0) e un tag git. Il motore è Python puro: **lo stesso pacchetto** gira su Windows, Mac e ARM64. Provato il 04/12: stessi test verdi sulla PGX di Lucy (423 su 425: i due che non passano dipendono dall'ambiente in comune con Lucy, non dal processore), e tempi simili al Mac.
2. **Installazioni a versione fissa.** MasterFLOW e le PGX installano **una versione precisa**, cioè un pacchetto costruito una volta dal tag, mai la cartella di sviluppo. Graphic AI dichiara la versione del motore con cui è stata provata.
3. **Due canali.**
   - **Prova:** PGX di sviluppo, PGX 1 di collaudo, partner anticipato. Coincide con le «Novità in prova» del piano di Andrea.
   - **Stabile:** MasterFLOW e tutti gli altri clienti.

   Una versione passa da prova a stabile solo dopo il collaudo, e si può sempre tornare alla precedente (F1.8).
4. **Una sola batteria di verifica per ogni rilascio.** Test e file campione con i risultati attesi girano su Windows (MasterFLOW), Mac e PGX: stessa versione, stessi esiti. Il motore ha già i campioni di riferimento: va aggiunta solo l'esecuzione su tutte e tre le macchine prima di ogni rilascio.
5. **Ricette separate dal codice.** Le ricette di base viaggiano con la versione del motore. Quelle del cliente stanno sulla sua PGX e dichiarano la versione minima del motore che serve loro. Con F2.17 saranno cifrate e firmate.
6. **Il formato del risultato è un contratto.** Il caso JSON lo leggono MasterFLOW (tramite il server 3003) e Graphic AI (come libreria). Ha una sua versione: i cambi devono restare compatibili, altrimenti si alza la versione e si avvisa chi lo legge. Il caso registra già `versione_motore`, quindi ogni esito è riconducibile alla versione che l'ha prodotto.
7. **Sulle PGX dei clienti il motore sta dentro l'immagine Docker di Graphic AI**, con la versione scritta nell'immagine. Un aggiornamento cambia l'immagine intera, firmata (F2.17), così ogni cliente ha una combinazione nota e provata di motore, Lucy e ricette. Il «motore compilato» di F2.17 si costruisce dallo stesso tag.

## Da decidere con Fabio

- Numerazione delle versioni e chi può firmare un passaggio da prova a stabile.
- Dove vengono costruiti e firmati i pacchetti (PGX di sviluppo o macchina dedicata), senza servizi esterni.
- Ogni quanto aggiornare MasterFLOW sul canale stabile: a ogni versione stabile o a date fisse.
- Se il server 3003 di MasterFLOW deve passare anche lui a Docker, o restare installato su Windows come oggi.
