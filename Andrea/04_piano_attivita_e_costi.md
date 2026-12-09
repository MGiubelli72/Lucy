# Allegato 4 — Piano attività, impegno e costi (foglio)

Fonte: https://claude.ai/artifact/BwoHFxX7jhYMi3WRnytQS8 — revisione 48 (letta il 01/12/2026). Valori come mostrati nel foglio (formule già calcolate). Il foglio "Calcolo" (matrice tecnica di ripartizione delle giornate per settimana, 120 righe × 16 colonne) non è riportato: serve solo ai calcoli del foglio "Impegno per mese".

---

## Foglio "Riepilogo"

### Parametri (celle gialle, impostati da Andrea)

| Parametro | Valore |
| --- | --- |
| Settimane di progetto | 36 |
| Contingenza sulle stime | 30% |
| Fattore sviluppo assistito dall'AI (1 = nessun aiuto) | 0,40 |

### Impegno e costo per ruolo

| Ruolo | Persona | Gg/sett. disponibili | Costo giornaliero (€) | Gg stimati (scenario) | Gg con contingenza | Gg/sett. necessari (media) | Gg disponibili | Margine (gg) | Costo stimato (€) | Gg stima piena |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Senior | Fabio Castaldi | 2 | — | 65,6 | 85,3 | 2,4 | 72,0 | −13,3 | 0 | 126,0 |
| Junior | Gabriele Garcina | 3 | — | 95,6 | 124,3 | 3,5 | 108,0 | −16,3 | 0 | 174,0 |
| Enfocus 1 | Marco Giubelli | 2 | — | 69,5 | 90,4 | 2,5 | 72,0 | −18,4 | 0 | 69,5 |
| Enfocus 2 | Jacopo Lomio | 2 | — | 71,0 | 92,3 | 2,6 | 72,0 | −20,3 | 0 | 71,0 |
| Proprietario | Andrea Signorini | 1 | — | 61,0 | 79,3 | 2,2 | 36,0 | −43,3 | 0 | 61,0 |
| **Totale** | | **10** | | **362,7** | **471,5** | **13,1** | **360,0** | **−111,5** | **0** | **501,5** |

Le attività F2.21 e F2.22 hanno ancora giornate a zero: i totali non le comprendono. Costi giornalieri ancora da compilare: per questo i costi risultano 0.

### Impegno necessario per fase (gg/settimana per persona, contingenza inclusa)

| Fase | Settimane | Fabio | Gabriele | Marco | Jacopo | Andrea | Costo fase (€) | Dal | Al |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F0 Verifica | 3 | 4,5 | 4,7 | 3,6 | 3,1 | 2,5 | 0 | 30/11/2026 | 18/12/2026 |
| F1 Prototipo | 13 | 1,4 | 2,6 | 2,5 | 2,1 | 2,0 | 0 | 04/01/2027 | 02/04/2027 |
| F2 Release | 13 | 2,5 | 3,5 | 2,2 | 2,3 | 2,3 | 0 | 05/04/2027 | 30/06/2027 |
| F2b Collaudo | 8 | 1,6 | 2,2 | 0,9 | 0,9 | 1,0 | 0 | 01/07/2027 | 31/08/2027 |
| F3 Clienti | 23 | 0,6 | 0,9 | 0,8 | 1,1 | 1,1 | 0 | 01/09/2027 | 25/02/2028 |
| Disponibili (gg/sett.) | | 2,0 | 3,0 | 2,0 | 2,0 | 1,0 | | | |
| **Totale** | **60** | | | | | | **0** | | |

> Incoerenza segnalata: "Settimane di progetto" = 36 (impostato da Andrea, confermato il 01/12/2026) mentre le fasi sommano 60 settimane. I margini sono calcolati su 36.

### Scenario: operatore di prestampa dedicato alla validazione (da inizio Fase 3)

| Voce | Valore |
| --- | --- |
| Settimane in Fase 3 | 23 |
| Costo aziendale mensile (€) | — (da compilare) |
| Costo nel periodo (€) | 0 |
| Costo totale progetto con l'assunzione (€) | 0 |

### Date chiave

| Evento | Data |
| --- | --- |
| Avvio progetto | 30/11/2026 |
| Avvio marketing | 07/12/2026 |
| PGX al partner anticipato (marzo) | marzo 2027 |
| FESPA Global Print Expo, Monaco (6–9 aprile) | 06/04/2027 |
| Print4all, Milano (25–28 maggio) | 25/05/2027 |
| Installazione presso gli altri 2 clienti partner (giugno) | 01/06/2027 |
| Rilascio del progetto | 30/06/2027 |
| Fine collaudo con i clienti partner | 31/08/2027 |
| Prima installazione presso nuovi clienti | 01/09/2027 |
| Viscom Italia, Milano (ottobre, data da confermare) | 27/10/2027 |

---

## Foglio "Attività"

Legenda colonne: **Sett.** = settimana di inizio–fine (settimana 1 = 30/11/2026); **Gg pieni F/G/M/J/A** = giornate a stima piena di Fabio / Gabriele / Marco / Jacopo / Andrea; **Acc.** = sviluppo accelerabile con l'AI (fattore 0,40 applicato a Fabio e Gabriele); **Quota** = quota inclusa nel primo rilascio; **Scenario** = giornate nello scenario (dopo fattore AI e quota, senza contingenza). Stato di tutte le attività al 01/12/2026: **Da iniziare**.

### F0 Verifica

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F0.1 | Configurazione PGX 1 e 2 (sistema, container, rete) | Fabio Castaldi | 1–1 | 5 | 3 / 2 / 0 / 0 / 0 | no | 100% | 5,0 | |
| F0.2 | Motore su Linux ARM64 e tempi, compreso il caso lento | Gabriele Garcina | 1–2 | 5 | 2 / 3 / 0 / 0 / 0 | sì | 100% | 2,0 | |
| F0.3 | Prova di capacità di una PGX (lavori/ora, utenti insieme) | Gabriele Garcina | 2–3 | 4 | 1 / 3 / 0 / 0 / 0 | no | 100% | 4,0 | |
| F0.4 | Confronto motore vs PitStop su 100–200 file reali | Jacopo Lomio | 1–3 | 11 | 0 / 1 / 5 / 5 / 0 | no | 100% | 11,0 | |
| F0.5 | Analisi dei volumi (dai dati Enfocus o presso il partner anticipato) | Andrea Signorini | 1–2 | 3 | 0 / 0 / 0 / 1 / 2 | no | 100% | 3,0 | |
| F0.6 | [TOLTA il 01/12/2026] Prova delle bozze della chat con i grafici | Andrea Signorini | 2–2 | 0 | 0 / 0 / 0 / 0 / 0 | no | 100% | 0,0 | Tolta: bozze superate dalla variante B2 e a dicembre non ci sono grafici a cui mostrarle. Prima: 2 gg pieni |
| F0.7 | Presentazione alla direzione dei cambi | Andrea Signorini | 2–3 | 1,5 | 0,5 / 0 / 0 / 0 / 1 | no | 100% | 1,5 | |
| F0.8 | Punti tecnici: priorità e piano della Fase 1 | Fabio Castaldi | 3–3 | 3 | 2 / 0,5 / 0 / 0 / 0,5 | no | 100% | 3,0 | |
| F0.9 | Gate 1 | Andrea Signorini | 3–3 | 2,5 | 0,5 / 0,5 / 0,5 / 0,5 / 0,5 | no | 100% | 2,5 | |
| F0.10 | Passaggio di consegne su LUCY (codice, motore, scelte) | Marco Giubelli | 1–3 | 6 | 2 / 2 / 2 / 0 / 0 | no | 100% | 6,0 | |

### F1 Prototipo

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.1 | Scelta del modello sulla PGX: prove finali (Qwen3.6, Inkling 2 Mini) con il requisito "nessun rifiuto"; batteria di prova già fatta | Fabio Castaldi | 4–7 | 5 | 2 / 2 / 0 / 1 / 0 | no | 100% | 5,0 | Ridotta da 10 a 5 gg il 01/12/2026: batteria di prova e prova sui rifiuti già fatte da Marco. Stima provvisoria, da confermare con Fabio e Marco |
| F1.2 | Lucy sulla PGX: server, accesso, chat in tempo reale; motore della chat e prove automatiche già fatti | Gabriele Garcina | 4–8 | 7 | 2 / 5 / 0 / 0 / 0 | sì | 100% | 2,8 | Ridotta da 14 a 7 gg il 01/12/2026: motore della chat già fatto da Marco. Stima provvisoria, da confermare con Fabio e Marco |
| F1.3 | Caricamento di file grandi e fascicoli | Gabriele Garcina | 8–10 | 8 | 2 / 6 / 0 / 0 / 0 | sì | 100% | 3,2 | |
| F1.4 | Anteprime sempre visibili: coda e dettaglio file (anteprima grande, guide, zoom, prima/dopo) | Gabriele Garcina | 10–12 | 6 | 1 / 5 / 0 / 0 / 0 | sì | 100% | 2,4 | Trasformata il 01/12/2026: le anteprime si vedono sempre, come nella B2 |
| F1.5 | Correzioni dalla chat, notifiche, segnalazioni | Gabriele Garcina | 12–14 | 8 | 2 / 6 / 0 / 0 / 0 | sì | 100% | 3,2 | |
| F1.6 | Azioni di correzione: abbondanza e testo in tracciati | Fabio Castaldi | 6–12 | 9 | 6 / 0 / 3 / 0 / 0 | sì | 100% | 5,4 | |
| F1.7 | Ricette grande formato: da "chiedi" a regole | Marco Giubelli | 4–14 | 9 | 0 / 0 / 6 / 3 / 0 | no | 100% | 9,0 | |
| F1.8 | Rilasci sviluppo → produzione con ritorno indietro | Fabio Castaldi | 12–15 | 6 | 4 / 2 / 0 / 0 / 0 | sì | 100% | 2,4 | |
| F1.9 | Prova della B2 con i grafici del partner anticipato | Andrea Signorini | 13–16 | 6 | 0 / 2 / 1 / 1 / 2 | no | 100% | 6,0 | Trasformata il 01/12/2026: la coda è già disegnata nel mockup B2 |
| F1.10 | Prove sui browser e prova con il partner anticipato | Gabriele Garcina | 14–16 | 8 | 0 / 3 / 2 / 2 / 1 | no | 100% | 8,0 | Grafico freelance a ore in sede per i casi dubbi: ore e costo esterno da definire (non inclusi) |
| F1.12 | Recupero conoscenza Enfocus 1/3: censimento clienti, accordi, inventario (profili, action list, flussi, log) | Jacopo Lomio | 4–8 | 9 | 0 / 0 / 2 / 4 / 3 | no | 100% | 9,0 | Censimento avviato da Andrea già a dicembre; prima log e profili (senza file), file solo con consenso scritto; report di analisi gratuito al cliente |
| F1.13 | Scelta dei 3 clienti partner e accordo di partnership | Andrea Signorini | 6–12 | 5 | 0 / 0 / 1 / 1 / 3 | no | 100% | 5,0 | Profili diversi: piccolo ufficio, cliente con gestionale/e-commerce, ufficio multi-grafico |
| F1.14 | Recupero conoscenza Enfocus 2/3: strumenti di estrazione da profili, flussi e log (senza file grafici) | Gabriele Garcina | 6–10 | 5 | 1 / 4 / 0 / 0 / 0 | sì | 100% | 2,0 | Programmi che leggono profili, flussi e log e restituiscono dati strutturati |
| F1.15 | Recupero conoscenza Enfocus 3/3: traduzione in regole del prodotto e verifica sul set di test | Marco Giubelli | 8–16 | 10 | 1 / 0 / 5 / 4 / 0 | no | 100% | 10,0 | Tassonomia provvisoria, consolidata in F2.2; da chiudere entro marzo per la release del partner anticipato |
| F1.16 | Partner anticipato: preparazione della PGX, installazione e formazione (marzo 2027) | Gabriele Garcina | 13–16 | 8 | 1 / 4 / 1 / 1 / 1 | no | 100% | 8,0 | Serve una PGX in più disponibile a febbraio (costo hardware non incluso); giornate da confermare |
| F1.17 | Partner anticipato: scelta, accordo e firma entro febbraio; raccolta delle prime misure | Andrea Signorini | 4–16 | 3 | 0 / 0 / 0 / 1 / 2 | no | 100% | 3,0 | Condizioni migliori degli altri partner in cambio di uso reale, misure e caso di studio |
| F1.11 | Gate 2 | Andrea Signorini | 16–16 | 2,5 | 0,5 / 0,5 / 0,5 / 0,5 / 0,5 | no | 100% | 2,5 | |

### F2 Release

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F2.1 | Logiche grafiche del primo profilo (regole PitStop) | Marco Giubelli | 17–29 | 16 | 2 / 0 / 10 / 4 / 0 | no | 100% | 16,0 | |
| F2.2 | Tassonomia dei difetti e set di test | Jacopo Lomio | 17–22 | 12 | 0 / 2 / 2 / 8 / 0 | no | 100% | 12,0 | |
| F2.3 | Memoria locale e comune | Fabio Castaldi | 17–22 | 12 | 6 / 6 / 0 / 0 / 0 | sì | 100% | 4,8 | |
| F2.4 | API di ingresso e uscita, webhook | Fabio Castaldi | 17–23 | 14 | 6 / 8 / 0 / 0 / 0 | sì | 100% | 5,6 | |
| F2.5 | Primi connettori verso e-commerce e gestionali | Gabriele Garcina | 22–29 | 14 | 3 / 10 / 0 / 0 / 1 | sì | 100% | 6,2 | |
| F2.6 | Coda lavori e dashboard multiutente | Gabriele Garcina | 20–28 | 16 | 4 / 12 / 0 / 0 / 0 | sì | 50% | 3,2 | 1° rilascio: coda lavori semplice; dashboard multiutente completa con il primo cliente di livello Team |
| F2.7 | Formato delle estensioni e filtro di uscita | Fabio Castaldi | 22–28 | 13 | 8 / 4 / 0 / 1 / 0 | sì | 100% | 5,8 | |
| F2.8 | Quattro modalità configurabili | Fabio Castaldi | 26–29 | 7 | 3 / 4 / 0 / 0 / 0 | sì | 100% | 2,8 | |
| F2.9 | Più PGX: coda, database replicato, backup | Fabio Castaldi | 23–29 | 12 | 8 / 4 / 0 / 0 / 0 | sì | 0% | 0,0 | Fuori dal 1° rilascio: serve solo con il primo cliente di livello Team |
| F2.10 | Modello commerciale, listino, contratti | Andrea Signorini | 17–29 | 7 | 1 / 0 / 0 / 0 / 6 | no | 100% | 7,0 | |
| F2.12 | Modalità ombra: esecuzione silenziosa presso i clienti e metriche | Fabio Castaldi | 24–29 | 9 | 4 / 4 / 0 / 1 / 0 | sì | 100% | 4,2 | |
| F2.13 | Incontri e prove con i clienti partner, registro del loro contributo | Andrea Signorini | 17–29 | 7 | 0 / 1 / 2 / 2 / 2 | no | 100% | 7,0 | Il registro del contributo è la base della proposta commerciale |
| F2.14 | Avvio con gli altri 2 clienti partner (condizioni, pianificazione delle installazioni) | Andrea Signorini | 24–29 | 6 | 0 / 0 / 1 / 0 / 5 | no | 100% | 6,0 | |
| F2.15 | Installazione e formazione presso gli altri 2 clienti partner (giugno 2027) | Gabriele Garcina | 26–29 | 11 | 0 / 4 / 3 / 3 / 1 | no | 100% | 11,0 | Il partner anticipato è installato a marzo (F1.16): qui solo gli altri 2. Giornate ridotte da 16 a 11 il 27/11/2026 |
| F2.16 | Licenza e protezione 1/2 (lato PGX): dialogo con "gest" (licenza, versione, utilizzo, scadenza subscription con avviso 30 giorni prima, visibile a tutti i grafici), contatore offline (10+10 gg, blocco dal 21°), pulsante "Aggiorna licenza" e codice di riserva, monitoraggio in sede | Fabio Castaldi | 20–27 | 6 | 2 / 4 / 0 / 0 / 0 | sì | 100% | 2,4 | Decisioni di Andrea 26–27/11/2026. Lato gest (API, comando "Sblocca 7 giorni", codice di riserva, registro): sviluppato dal gruppo interno degli sviluppatori di gest, fuori da queste giornate. Giornate lato PGX da confermare con Fabio |
| F2.17 | Licenza e protezione 2/2: disco cifrato legato alla licenza, motore compilato, regole cifrate e firmate, aggiornamenti firmati | Fabio Castaldi | 22–29 | 5 | 3 / 2 / 0 / 0 / 0 | sì | 100% | 2,0 | Nessun accesso amministrativo del cliente (nel contratto); sola lettura dei registri per il suo reparto informatico |
| F2.18 | Monitoraggio 1/3: invio dati dalle PGX alla master (solo in uscita, cifrato, firmato ed etichettato, controllo del formato, quarantena, richieste di dettaglio) | Fabio Castaldi | 20–27 | 6 | 3 / 3 / 0 / 0 / 0 | sì | 100% | 2,4 | Decisioni di Andrea 27/11/2026; nessuna porta da aprire nel firewall del cliente; negli invii solo numeri e codici (cliente, PGX, operatore, lavoro), mai file né nomi in chiaro |
| F2.19 | Monitoraggio 2/3: console sulla PGX master con anagrafica clienti in chiaro e definizione dei codici; elenco PGX in campo, dettaglio per cliente (carico, file gestiti e in errore, richieste), filtri per periodo, operatore, tipo | Gabriele Garcina | 22–29 | 9 | 2 / 6 / 0 / 1 / 0 | sì | 100% | 4,2 | Serve prima delle installazioni di giugno; versione minima già per il partner anticipato da valutare |
| F2.20 | Monitoraggio 3/3: PGX master con replica locale e backup cifrato in cloud, procedura di ripristino provata | Fabio Castaldi | 24–29 | 4 | 2 / 2 / 0 / 0 / 0 | no | 100% | 4,0 | Backup locale su NAS Synology e in cloud su Dropbox Business (licenze già in uso), cifrati prima di uscire; ipotesi: acquisto di 2 PGX tra febbraio e marzo 2027 (partner anticipato e master), costo non incluso |
| F2.21 | Correzioni del mockup nel primo rilascio: scala, conversione RGB→CMYK, estendi fondo, applica a tutti i file simili, occhielli; confezione (giunte, pannelli, livello di bianco) | Fabio Castaldi | 17–27 | da stimare | — | sì | 100% | — | Aggiunta il 01/12/2026 (decisione di Andrea: tutto nel primo rilascio). Giornate da stimare con Fabio e Marco |
| F2.22 | Menu Impostazioni per l'amministratore della soluzione: tempo di conservazione di file e versioni (partenza 90 giorni dalla consegna), caricamento dei profili colore del cliente oltre a quelli standard | Gabriele Garcina | 20–27 | da stimare | — | sì | 100% | — | Aggiunta il 01/12/2026. Giornate da stimare con Fabio |
| F2.11 | Gate 3 | Andrea Signorini | 29–29 | 2,5 | 0,5 / 0,5 / 0,5 / 0,5 / 0,5 | no | 100% | 2,5 | |

### F2b Collaudo

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C.1 | Collaudo finale: test, correzioni di bug, ultime aggiunte (luglio–agosto 2027) | Fabio Castaldi | 30–37 | 22 | 6 / 8 / 3 / 4 / 1 | no | 100% | 22,0 | Con i clienti partner in produzione; dal 01/09/2027 installazioni presso i nuovi clienti |
| C.2 | Assistenza ai clienti partner e correzioni durante il collaudo | Gabriele Garcina | 30–37 | 16 | 6 / 10 / 0 / 0 / 0 | sì | 100% | 6,4 | |

### F3 Clienti

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F3.2 | PGX centrale e strumenti di validazione | Fabio Castaldi | 38–48 | 16 | 8 / 8 / 0 / 0 / 0 | sì | 100% | 6,4 | |
| F3.3 | Sincronizzazione e rilasci a ondate | Fabio Castaldi | 42–52 | 12 | 6 / 6 / 0 / 0 / 0 | sì | 50% | 2,4 | 1° rilascio: aggiornamenti manuali ai pochi clienti pilota; automazione completa dopo |
| F3.5 | Validazione delle estensioni dai clienti partner e dai nuovi clienti | Jacopo Lomio | 38–60 | 18 | 2 / 0 / 6 / 10 / 0 | no | 100% | 18,0 | |
| F3.7 | Caso di studio con i numeri del partner anticipato e degli altri clienti partner | Andrea Signorini | 38–42 | 4 | 0 / 0 / 0 / 1 / 3 | no | 100% | 4,0 | |
| F3.8 | Decisione sull'operatore di prestampa dedicato alla validazione | Andrea Signorini | 38–40 | 1,5 | 0 / 0 / 0 / 0,5 / 1 | no | 100% | 1,5 | |
| F3.9 | Prime installazioni presso i nuovi clienti (dal 01/09/2027) e formazione | Gabriele Garcina | 38–46 | 12 | 0 / 6 / 2 / 2 / 2 | no | 100% | 12,0 | |

### Trasversale

| ID | Attività | Responsabile | Sett. | Tot. gg | Gg pieni F/G/M/J/A | Acc. | Quota | Scenario | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M.1 | Marketing: nome, posizionamento, sito e lista d'attesa | Andrea Signorini | 2–8 | 5 | 0 / 0 / 1 / 0 / 4 | no | 100% | 5,0 | Avvio dic 2026/gen 2027; costi esterni (agenzia, sito) non inclusi |
| M.2 | Marketing: contenuti, caso di studio del partner anticipato, fiere (FESPA Monaco 6–9/4, Print4all Milano 25–28/5) | Andrea Signorini | 9–29 | 8 | 0 / 0 / 2 / 1 / 5 | no | 100% | 8,0 | Alle fiere 2027 il prodotto non è ancora rilasciato: incontri e anteprime private |
| M.3 | Marketing: lancio, materiali di vendita, Viscom Italia (ottobre 2027) | Andrea Signorini | 30–40 | 6 | 0 / 1 / 1 / 0 / 4 | no | 100% | 6,0 | Lancio pubblico dopo le prime installazioni |
| M.4 | Protezione legale: accordi di riservatezza (dipendenti, freelance, partner), contratto di licenza, deposito del marchio | Andrea Signorini | 2–29 | 2 | 0 / 0 / 0 / 0 / 2 | no | 100% | 2,0 | Riservatezza già da dicembre, prima di coinvolgere freelance e partner; marchio dopo la scelta del nome; costi esterni (avvocato, deposito) non inclusi |
| T.1 | Coordinamento: riunioni settimanali e demo | Tutti | 1–60 | 35 | 7 / 7 / 7 / 7 / 7 | no | 100% | 35,0 | |

---

## Foglio "Impegno per mese"

Le giornate di ogni attività sono distribuite in modo uniforme sulle sue settimane, con la contingenza inclusa. Le disponibilità mensili (celle gialle) sono oggi tutte uguali a quelle del Riepilogo: Fabio 2, Gabriele 3, Marco 2, Jacopo 2, Andrea 1 gg/settimana.

### Calendario mesi → settimane

| Mese | Dalla sett. | Alla sett. | Settimane |
| --- | --- | --- | --- |
| Dic 2026 | 1 | 3 | 3 |
| Gen 2027 | 4 | 7 | 4 |
| Feb 2027 | 8 | 11 | 4 |
| Mar 2027 | 12 | 16 | 5 |
| Apr 2027 | 17 | 20 | 4 |
| Mag 2027 | 21 | 25 | 5 |
| Giu 2027 | 26 | 29 | 4 |
| Lug 2027 | 30 | 33 | 4 |
| Ago 2027 | 34 | 37 | 4 |
| Set 2027 | 38 | 42 | 5 |
| Ott 2027 | 43 | 46 | 4 |
| Nov 2027 | 47 | 50 | 4 |
| Dic 2027 | 51 | 53 | 3 |
| Gen 2028 | 54 | 57 | 4 |
| Feb 2028 | 58 | 60 | 3 |

### Giornate necessarie (contingenza inclusa)

| Mese | Fabio | Gabriele | Marco | Jacopo | Andrea | Totale |
| --- | --- | --- | --- | --- | --- | --- |
| Dic 2026 | 13,2 | 13,7 | 10,6 | 8,9 | 7,3 | 53,7 |
| Gen 2027 | 5,1 | 6,1 | 7,8 | 8,3 | 9,0 | 36,2 |
| Feb 2027 | 4,9 | 7,2 | 10,4 | 6,7 | 6,5 | 35,6 |
| Mar 2027 | 7,2 | 18,1 | 13,7 | 11,6 | 10,2 | 60,7 |
| Apr 2027 | 6,1 | 8,0 | 7,6 | 10,2 | 5,4 | 37,3 |
| Mag 2027 | 12,9 | 16,4 | 8,7 | 9,4 | 9,6 | 56,9 |
| Giu 2027 | 12,0 | 19,6 | 11,3 | 9,9 | 12,3 | 65,1 |
| Lug 2027 | 6,1 | 8,9 | 3,0 | 3,2 | 3,1 | 24,3 |
| Ago 2027 | 6,1 | 8,9 | 3,0 | 3,2 | 3,1 | 24,3 |
| Set 2027 | 3,4 | 7,5 | 4,3 | 7,0 | 8,8 | 30,9 |
| Ott 2027 | 3,1 | 6,2 | 3,1 | 4,0 | 1,8 | 18,2 |
| Nov 2027 | 2,4 | 1,9 | 2,0 | 2,9 | 0,6 | 9,8 |
| Dic 2027 | 1,1 | 0,7 | 1,5 | 2,2 | 0,5 | 5,9 |
| Gen 2028 | 1,1 | 0,6 | 2,0 | 2,9 | 0,6 | 7,1 |
| Feb 2028 | 0,8 | 0,5 | 1,5 | 2,2 | 0,5 | 5,3 |
| **Totale** | **85,3** | **124,3** | **90,4** | **92,3** | **79,3** | **471,5** |

### Utilizzo della disponibilità (necessario / disponibile)

Valori sopra 100% = impegno superiore alla disponibilità.

| Mese | Fabio | Gabriele | Marco | Jacopo | Andrea | Team |
| --- | --- | --- | --- | --- | --- | --- |
| Dic 2026 | 220% | 152% | 176% | 148% | 244% | 179% |
| Gen 2027 | 64% | 51% | 97% | 103% | 225% | 91% |
| Feb 2027 | 61% | 60% | 130% | 84% | 161% | 89% |
| Mar 2027 | 72% | 121% | 137% | 116% | 204% | 121% |
| Apr 2027 | 76% | 67% | 95% | 127% | 135% | 93% |
| Mag 2027 | 129% | 109% | 87% | 94% | 192% | 114% |
| Giu 2027 | 150% | 163% | 141% | 123% | 309% | 163% |
| Lug 2027 | 76% | 74% | 38% | 40% | 79% | 61% |
| Ago 2027 | 76% | 74% | 38% | 40% | 79% | 61% |
| Set 2027 | 34% | 50% | 43% | 70% | 176% | 62% |
| Ott 2027 | 39% | 51% | 39% | 50% | 44% | 45% |
| Nov 2027 | 30% | 16% | 25% | 36% | 15% | 24% |
| Dic 2027 | 18% | 8% | 25% | 36% | 15% | 20% |
| Gen 2028 | 13% | 5% | 25% | 36% | 15% | 18% |
| Feb 2028 | 13% | 5% | 25% | 36% | 15% | 18% |
| **Periodo intero** | **71%** | **69%** | **75%** | **77%** | **132%** | **79%** |

> Nota: sull'intero periodo di 60 settimane il team è al 79% (solo Andrea oltre il 100%); i margini negativi del Riepilogo dipendono dal calcolo su 36 settimane. I picchi critici sono dicembre 2026, marzo 2027 e giugno 2027. F2.21 e F2.22 non sono ancora comprese.
