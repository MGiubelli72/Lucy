# Accesso degli operatori dalla rete — design

Data: 11/12/2026. Approccio scelto dall'utente: **1** (login in Lucy, utenti in un file sulla PGX, gestione
da comando).

## Perché

Lucy gira sulla PGX (`pgx-lucy`, 192.168.1.37). Il Mac resta solo per lo sviluppo. Per cominciare a usarla
internamente gli operatori devono aprirla dal browser del loro PC ed entrare ognuno con le proprie
credenziali. Oggi la pagina ascolta solo su 127.0.0.1:8100 della PGX: si raggiunge solo con un tunnel SSH e
l'operatore si sceglie da un elenco, senza password.

## Obiettivi

- Dai PC dell'ufficio: `https://192.168.1.37:8444` (e `https://thinkstationpgx-dc6a.local:8444`) apre la
  pagina di accesso di Lucy.
- **Accesso con nome utente e password.** Decisioni del 04/12 e del 09/12:
  - sessione di una giornata;
  - per cambiare operatore si fa **log out**;
  - una sessione per browser;
  - ruolo **amministratore** oltre a quello di operatore.
- Gli utenti li crea il responsabile con un **comando sulla PGX**.
- La pagina riparte da sola quando si accende la PGX.

## Non obiettivi

- Pagina di gestione degli utenti nel browser: arriva dopo, sullo stesso file degli utenti (approccio 2
  rimandato).
- PostgreSQL: il passaggio resta per più avanti.
- Accesso da internet, recupero della password via e-mail, accesso tramite un servizio esterno.
- **Chat salvata su disco.** Oggi la chat sta solo in memoria e si perde quando la pagina si riavvia. Sarà un
  lavoro separato, subito dopo questo (decisione del 04/12: una conversazione per consegna, 90 giorni).
  Scelta dell'utente, 11/12. Nel frattempo gli aggiornamenti si fanno a fine giornata.

## Da evitare (sarebbe un fallimento anche se funziona)

- Password in chiaro: nel file, nei log, in chat, nel repository o in rete senza HTTPS.
- Qualunque API della pagina (coda, file, chat, SSE) raggiungibile senza una sessione valida.
- Lucy (uvicorn) raggiungibile dalla rete senza passare da Caddy.
- Un'autorità di certificazione nuova senza limiti di nome, o un certificato da accettare a ogni accesso.

## Approcci considerati

1. **Login in Lucy, utenti in un file sulla PGX, gestione da comando: scelto.** Si fa in poco e si comincia
   subito. Per aggiungere un operatore deve intervenire chi sa usare la PGX.
2. Come la 1, più la gestione degli utenti nella pagina amministratore. Il responsabile sarebbe autonomo, ma
   servono più schermate e più punti da proteggere: rimandato.
3. Password di Caddy (basic auth) come login: **scartato**. Il browser la ricorda e non permette un vero log
   out.

Dove stanno gli utenti: **file sulla PGX** (scelta dell'utente, 11/12), non PostgreSQL.

## Come è fatto

### Utenti

- File JSON fuori dal repository, in `LUCY_UTENTI` (sulla PGX: `~/lucy/utenti.json`, permessi 600).
- Ogni utente ha: `id`, `nome`, `sigla`, `ruolo` (`operatore` | `amministratore`), `attivo` e l'hash della
  password.
- Hash con **`hashlib.scrypt`** della libreria standard, con sale casuale per utente e parametri salvati
  insieme all'hash. Nessuna dipendenza nuova.
- Il file sostituisce `LUCY_OPERATORI`. Gli `id` degli operatori restano quelli usati nei registri e nelle
  conversazioni.
- Comando `lucy-utenti` (sulla PGX: `python -m lucy.pagina.utenti`):
  - `aggiungi`, `password`, `disattiva`, `riattiva`, `elenco`;
  - la password si scrive al terminale senza eco (`getpass`), mai come argomento;
  - `disattiva` chiude anche le sessioni aperte di quell'utente.

### Sessioni e accesso

- `POST /api/accesso` riceve nome utente e password e crea una sessione. Il cookie contiene un token casuale
  (`secrets`), con `HttpOnly`, `SameSite=Strict` e `Secure` quando si arriva in HTTPS.
- Le sessioni sono salvate sul server in un file nella cartella dei dati: sopravvivono a un riavvio e il log
  out le chiude davvero.
- **Durata: 12 ore fisse dall'accesso**, senza uscita per inattività: confermata dall'utente l'11/12 (ogni
  operatore ha il suo PC). Quando la sessione scade non si perde nulla: la chat e la coda restano legate
  all'operatore, non alla sessione.
- `DELETE /api/io` (Esci) cancella la sessione sul server e il cookie.
- `chi(request)` legge l'operatore dalla sessione, non più da un cookie con l'id. `POST /api/operatore` e
  l'elenco degli operatori in `/api/configurazione` spariscono.
- Tutte le API, compresi i flussi SSE e lo scaricamento dei file, richiedono una sessione valida.
  Restano libere solo: la pagina statica (HTML, JS, CSS, carattere), `/api/configurazione` (solo i nomi
  mostrati) e `/api/accesso`.
- **Tentativi sbagliati:** messaggio unico «nome utente o password errati», che non rivela se l'utente esiste.
  Dopo 5 errori di fila per lo stesso nome utente, pausa crescente per quel nome. Il conteggio sta in memoria
  (scelta di Claude).
- Ruolo amministratore: salvato e restituito da `/api/io`. Oggi la pagina non ha ancora un menu riservato;
  quando arriverà, sarà protetto anche lato server.

### Interfaccia

- `SceltaOperatore` diventa una **pagina di accesso**: nome utente, password, pulsante «Entra» ed errore in
  chiaro. Stesso stile della pagina.
- Una risposta 401 da qualunque API, per esempio a sessione scaduta, riporta alla pagina di accesso.
- Il pulsante Esci della testata resta com'è e chiama il nuovo log out.

### Rete e HTTPS

- Lucy resta in ascolto su **127.0.0.1:8100**.
- Al Caddy esistente (`caddy-comfyui`, `~/comfyui/caddy/`) si aggiunge un blocco
  `https://{$COMFY_HOST}:8444, https://{$COMFY_NOME}:8444` con `tls internal`, **senza basic_auth**, e
  `reverse_proxy 127.0.0.1:8100` con `flush_interval -1`, così gli SSE e i caricamenti grandi passano
  subito.
- Stessa autorità di certificazione, già limitata a 192.168.1.37 e a `thinkstationpgx-dc6a.local`: chi l'ha
  resa fidata per ComfyUI non deve fare altro.
- Porta 8444 e non 443, perché Caddy gira come utente 1000 e non può aprire porte sotto la 1024 (scelta di
  Claude).
- `sicurezza.py`:
  - nomi e porte ammessi scritti per intero (es. `LUCY_HOST_AMMESSI=192.168.1.37:8444,thinkstationpgx-dc6a.local:8444`),
    non più legati alla porta di uvicorn;
  - `Origin` ammessa sia `http://` sia `https://`, sempre confrontata con l'elenco.
- **Da fare sul router:** riservare l'IP 192.168.1.37 alla PGX. È già nel diario come cosa da fare.

### Avvio automatico

- Servizio systemd `lucy-pagina` che esegue il contenuto di `~/lucy/pagina.sh`, con `Restart=on-failure`,
  dopo `docker` e `vllm-lucy`. Va installato con sudo: la password la scrive l'utente nel Terminale.
- La chiave di vLLM resta letta da `~/lucy/.chiave-vllm`.

## Verifica

1. pytest per:
   - hash e verifica delle password;
   - file degli utenti e comando `lucy-utenti`;
   - accesso giusto e sbagliato, pausa dopo gli errori;
   - scadenza e log out;
   - utente disattivato;
   - ogni API (anche SSE e scaricamento) che risponde 401 senza sessione;
   - `Host` e `Origin` dietro HTTPS.
2. vitest per la pagina di accesso e il ritorno all'accesso dopo un 401.
3. Playwright: le prove esistenti passano con l'accesso; più una prova di accesso e uscita.
4. Sulla PGX, dal PC Windows (192.168.1.24):
   - `https://192.168.1.37:8444` mostra l'accesso;
   - con la password sbagliata si resta fuori; con quella giusta si entra;
   - chat e caricamento funzionano;
   - con Esci si torna all'accesso;
   - la porta 8100 non è raggiungibile dalla rete.
5. Si riavvia la PGX: la pagina riparte da sola e le sessioni aperte restano valide.

## Ordine

Il ramo `harness-2` va prima chiuso: M4, M6, M2, prova a mano e unione con il sì dell'utente. Poi un ramo
nuovo da `main` per questo lavoro.

## Lasciato a chi costruisce

- Parametri esatti di scrypt e formato del file delle sessioni.
- Come gestire `Secure` sul cookie in sviluppo (http://127.0.0.1) e dietro Caddy.
- Il testo esatto dei messaggi, nello stile della pagina.
