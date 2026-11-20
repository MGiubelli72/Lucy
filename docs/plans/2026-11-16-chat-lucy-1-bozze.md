# Chat di Lucy — Tappa 1: bozze grafiche — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tre bozze grafiche statiche e cliccabili dello schermo di Lucy, fotografate su Chromium, Firefox e WebKit, da mostrare all'utente per scegliere la direzione visiva prima di costruire.

**Architecture:** Pagine HTML + CSS statiche (nessun framework, nessun server), una per variante, con contenuti italiani realistici presi dal caso Rugiada. Un piccolo script Playwright fotografa ogni variante in quattro stati sui tre motori dei browser e verifica i contrasti. Le bozze sono materiale di decisione, non codice di produzione: la tappa 2 ricostruisce l'interfaccia in React partendo dalla variante scelta.

**Tech Stack:** HTML5, CSS (custom properties, `@font-face` locale), JavaScript minimo per cambiare stato; caratteri Literata e Atkinson Hyperlegible Next (OFL); Node + Playwright (Apache 2.0) solo per le foto.

**Spec:** `docs/superpowers/specs/2026-11-16-chat-lucy-design.md` (§6 esperienza, §7 aspetto, §10 passo 1)

## Global Constraints

- Tutti i testi in italiano, frasi da collega, nessun codice tecnico del motore visibile (es. mai `trasparenze.sovrastampa_bianco`).
- Immagini mostrate da Lucy su intorno **grigio neutro senza dominante** (R=G=B); mai sfondi caldi o colorati dietro le anteprime.
- Elemento memorabile: immagini incorniciate da **crocini di taglio** + riga di misure. Nient'altro di decorativo.
- Lucy in **Literata**, operatore e interfaccia in **Atkinson Hyperlegible Next**, cifre tabellari per le misure.
- Un solo colore d'azione ispirato al ciano di quadricromia; magenta solo per evidenziare problemi sulle immagini.
- Contrasto testo/sfondo ≥ 4,5:1 (WCAG AA), focus da tastiera visibile, `prefers-reduced-motion` rispettato.
- Nessuna risorsa da internet nelle pagine: caratteri locali con il loro file di licenza OFL.
- Colonna di conversazione con righe sotto gli 80 caratteri, allineata a sinistra.
- Da evitare (direzione della skill di design): crema + terracotta, nero + verde acido, "card" identiche arrotondate con ombra grigia, etichette tutte maiuscole sopra i titoli, `→` nei pulsanti.

## Review Focus

- Finestra stretta (portatile 13", 1280×800 e 1024 px di larghezza): la colonna e il fascicolo non devono sovrapporsi né tagliare testo → foto anche a 1024×768 (Task 3).
- Nomi di file lunghi e con caratteri accentati (`P02_FCC26_Menu_Disco45_Ø175_Plancia_700x500_R6_Fronte_PRINT.pdf`) → devono andare a capo o accorciarsi senza rompere il layout (contenuto in ogni variante, Task 2).
- Messaggio di Lucy lungo (elenco di 12 file) → leggibile, non un muro di testo (contenuto in ogni variante, Task 2).
- Firefox e WebKit rendono caratteri e `@font-face` in modo diverso → foto su tutti e tre i motori e controllo che il carattere caricato sia quello giusto (Task 3).
- Uso solo da tastiera → focus visibile su campo, risposte rapide e pulsanti del fascicolo (controllo nel Task 3).

---

### Task 1: Caratteri e base comune

**Files:**
- Create: `docs/bozze/2026-11-16-chat-lucy/fonts/` (file `.woff2` di Literata e Atkinson Hyperlegible Next, più `OFL-Literata.txt`, `OFL-AtkinsonHyperlegibleNext.txt`)
- Create: `docs/bozze/2026-11-16-chat-lucy/comune.css` (solo `@font-face` e reset minimo)
- Create: `docs/bozze/2026-11-16-chat-lucy/contenuti.md` (il copione della conversazione usato da tutte le varianti)

**Interfaces:**
- Produces: famiglie CSS `"Literata"` (400, 400 italic, 600) e `"Atkinson Hyperlegible Next"` (400, 700) da `comune.css`; il copione in `contenuti.md`.

- [ ] **Step 1: Scaricare i caratteri dai repository ufficiali** (Literata: `googlefonts/literata`; Atkinson Hyperlegible Next: repository ufficiale del Braille Institute o `googlefonts`), in una cartella temporanea nuova; copiare solo `.woff2` e licenze OFL. Verificare che ogni licenza sia SIL OFL 1.1.

- [ ] **Step 2: Scrivere `comune.css`** con un `@font-face` per ogni peso (`font-display: swap`, percorso relativo `fonts/…`).

- [ ] **Step 3: Scrivere `contenuti.md`**: il copione di una giornata, uguale per tutte le varianti:
  - divisore "martedì 17 novembre";
  - Lucy: "Buongiorno Marco, cosa facciamo oggi?";
  - Marco: "Ciao Lucy, ti allego la cartella Rugiada da controllare con il profilo Grande formato" + 12 file trascinati;
  - Lucy: riassunto (10 a posto; P04 con 42 testi in nero di registro e un logo a 96 ppi; P02 con nome file lungo e accentato) + collegamento "📁 Rugiada";
  - Lucy: "Ho trovato 42 testi in nero di registro, quattro inchiostri al 100%. Devo portarli a nero pieno?" + tre pulsanti di risposta rapida: "Sì, convertili", "No", "Fammi vedere prima";
  - Marco: "fammi vedere il logo a bassa risoluzione";
  - Lucy: messaggio visivo *dettaglio* (ritaglio + misure su due righe: "96 ppi effettivi", "minimo richiesto 150 ppi") + "Hai un originale migliore o lo segnalo al cliente?".

- [ ] **Step 4: Commit**

```bash
git add docs/bozze/2026-11-16-chat-lucy/fonts docs/bozze/2026-11-16-chat-lucy/comune.css docs/bozze/2026-11-16-chat-lucy/contenuti.md
git commit -m "docs: caratteri OFL e copione per le bozze della chat di Lucy"
```

### Task 2: Tre varianti

**Files:**
- Create: `docs/bozze/2026-11-16-chat-lucy/variante-a.html`, `variante-b.html`, `variante-c.html` (CSS e JS minimo dentro la pagina)
- Create: `docs/bozze/2026-11-16-chat-lucy/immagini/logo-96ppi.png`, `pagina-p04.png` (ottenute con il motore dal file Rugiada P04: ritaglio e pagina, `preflight` esistente o `render_region`)
- Create: `docs/bozze/2026-11-16-chat-lucy/index.html` (indice con le tre varianti)
- Create: `docs/bozze/2026-11-16-chat-lucy/.gitignore` (`immagini/`)

**Interfaces:**
- Consumes: `comune.css`, `contenuti.md` (Task 1).
- Produces: ogni variante accetta `?stato=conversazione|rilascio|fascicolo|zoom` e mostra quello stato (usato dal Task 3); senza parametro mostra `conversazione`.

Prima di scrivere il codice, per ciascuna variante annotare in testa al file (commento HTML) il piano della skill di design: 4–6 colori con nome ed esadecimale, ruoli dei caratteri, concetto di layout in una frase, cosa la rende diversa dalle altre due. Rileggere il piano contro i "da evitare" dei Global Constraints e correggerlo prima di scrivere CSS.

Le tre direzioni (differiscono davvero, non solo nel colore):
- **A — Banco di prestampa:** messaggi senza fumetti; Lucy a sinistra in Literata, Marco rientrato a destra in Atkinson con un sottile filetto ciano a sinistra; immagini con crocini e riga di misure su grigio neutro medio; fascicolo come pannello laterale a destra che restringe la conversazione.
- **B — Foglio di lavoro:** fondo neutro chiarissimo, conversazione come pagina di un taccuino di prestampa (margine sinistro con l'ora); operatore in fumetto neutro pieno; immagini più grandi, a tutta colonna, con crocini; fascicolo a tutto schermo sopra la chat con pulsante "Torna alla conversazione".
- **C — Tavolo luminoso:** interfaccia scura neutra (grigio, non nero tinto), testo chiaro; le immagini diventano la parte più luminosa dello schermo su grigio neutro; fascicolo come cassetto dal basso.

Ogni variante contiene tutti e quattro gli stati: conversazione (copione completo), rilascio (finestra intera evidenziata "Rilascia per darli a Lucy"), fascicolo aperto ("Rugiada": 12 file, esiti, P04 con 2 problemi, file corretti, report), zoom (immagine del logo a tutto schermo).

- [ ] **Step 1: Generare le immagini** dal file reale Rugiada P04 (cercarlo con `find ~/Desktop -name "P04_AML_Rugiada*"`), ritaglio del logo e pagina intera, in PNG. Sono immagini di un cliente: la cartella `immagini/` va in `.gitignore` e **non** entra in git.
- [ ] **Step 2: Scrivere `variante-a.html`** secondo il piano annotato.
- [ ] **Step 3: Scrivere `variante-b.html`.**
- [ ] **Step 4: Scrivere `variante-c.html`.**
- [ ] **Step 5: Scrivere `index.html`** con i collegamenti alle tre varianti e ai quattro stati.
- [ ] **Step 6: Aprire ogni variante in Chrome** (`open -a "Google Chrome" docs/bozze/2026-11-16-chat-lucy/index.html`), controllare a occhio i quattro stati e la navigazione da tastiera; correggere.
- [ ] **Step 7: Commit**

```bash
git add docs/bozze/2026-11-16-chat-lucy/*.html docs/bozze/2026-11-16-chat-lucy/.gitignore
git commit -m "docs: tre varianti delle bozze della chat di Lucy"
```

### Task 3: Foto sui tre browser e controllo contrasti

**Files:**
- Create: `docs/bozze/2026-11-16-chat-lucy/strumenti/package.json` (solo `playwright` come dipendenza di sviluppo)
- Create: `docs/bozze/2026-11-16-chat-lucy/strumenti/foto.mjs`
- Create: `docs/bozze/2026-11-16-chat-lucy/foto/<variante>-<stato>-<browser>-<larghezza>.png` (contengono le immagini del cliente: anche `foto/` in `.gitignore`)
- Create: `docs/bozze/2026-11-16-chat-lucy/riepilogo.html` (tutte le foto in una pagina, più l'esito dei controlli)

**Interfaces:**
- Consumes: varianti con parametro `?stato=` (Task 2).

- [ ] **Step 1: Installare Playwright** nella cartella `strumenti/` (`npm install`, `npx playwright install chromium firefox webkit`).
- [ ] **Step 2: Scrivere `foto.mjs`**: per ogni variante × stato × motore (chromium, firefox, webkit) × larghezza (1440×900, 1024×768), apre il file locale e salva la foto; per ogni pagina verifica e stampa:
  - `document.fonts.check('16px "Literata"')` e `document.fonts.check('16px "Atkinson Hyperlegible Next"')` veri;
  - contrasto ≥ 4,5:1 tra colore del testo e sfondo calcolato per i messaggi di Lucy, dell'operatore, risposte rapide e pulsanti (formula WCAG sui colori calcolati);
  - nessun elemento con larghezza di scorrimento maggiore della finestra (niente barra orizzontale);
  - dopo tre `Tab` dal campo di scrittura, l'elemento attivo ha un contorno di focus visibile (`outline-style` diverso da `none` o `box-shadow` non vuoto).
  Esce con codice diverso da 0 se un controllo fallisce.
- [ ] **Step 3: Eseguire** `node foto.mjs` dentro `strumenti/`. Atteso: 48 foto, tutti i controlli "ok", codice di uscita 0. Correggere le varianti finché non è così.
- [ ] **Step 4: Scrivere `riepilogo.html`** che affianca le foto per variante e stato, con l'esito dei controlli.
- [ ] **Step 5: Commit** (senza `node_modules`, aggiunto a `.gitignore` della cartella)

```bash
git add docs/bozze/2026-11-16-chat-lucy/strumenti/package.json docs/bozze/2026-11-16-chat-lucy/strumenti/foto.mjs docs/bozze/2026-11-16-chat-lucy/riepilogo.html docs/bozze/2026-11-16-chat-lucy/.gitignore docs/bozze/2026-11-16-chat-lucy/strumenti/.gitignore
git commit -m "docs: foto delle bozze di Lucy su Chromium, Firefox e WebKit"
```

### Fine della tappa 1: fermarsi

Mostrare all'utente `riepilogo.html` (e le varianti aperte nel browser). **Non iniziare la tappa 2 senza il sì dell'utente sulla variante** (eventualmente con modifiche).

## Tappe successive (piani separati, da scrivere dopo la scelta della bozza)

2. Scheletro: server di Lucy (FastAPI, PostgreSQL in Docker), accesso, conversazione con risposte in tempo reale (libreria per agenti, modello finto nei test, LM Studio a mano), interfaccia React + TypeScript dalla variante scelta.
3. Trascinamento, caricamento a pezzi con ripresa, fascicolo per consegna creato dall'analisi del motore.
4. Messaggi visivi (strumenti `mostra_*`), visore con zoom a tasselli.
5. Risposte rapide, correzioni con le azioni esistenti, notifiche, segnalazioni; motore e azioni come server MCP.
6. Test Playwright sui tre motori e prova con il reparto.
