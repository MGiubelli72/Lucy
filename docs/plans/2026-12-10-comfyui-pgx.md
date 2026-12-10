# ComfyUI sulla PGX di Lucy — piano di implementazione

> **Per chi esegue:** SKILL RICHIESTA: superpowers:subagent-driven-development (consigliata) oppure
> superpowers:executing-plans, compito per compito. I passi usano le caselle (`- [ ]`).

**Obiettivo:** container `comfyui-lucy` su `pgx-lucy` che esegue via API il workflow «Qwen Image 2.1
Abbondanza Stampa», chiamabile da Lucy in locale e dai PC della rete tramite Caddy con password.

**Architettura:** immagine Docker costruita sopra `nvcr.io/nvidia/vllm:26.11-py3` (PyTorch 2.15 per GB10
già presente), con ComfyUI 0.47.1 e il solo pacchetto `comfyui_print_bleed`; modelli, ingressi e uscite
in volumi sotto `~/comfyui/`. ComfyUI ascolta su `127.0.0.1:8188`; un container Caddy espone HTTPS con
utente e password sulla rete locale. Un piccolo client Python (solo libreria standard) prova il giro API
e servirà da riferimento per lo strumento di Lucy.

**Tecnologie:** Docker 29 + Container Toolkit, ComfyUI 0.47.1, Caddy 2, Python 3.12 (libreria standard), pytest.

**Spec:** `docs/specs/2026-12-10-comfyui-pgx-design.md`

## Vincoli globali

- Lingua: italiano in codice nuovo, messaggi, commit e documenti (regola di Lucy).
- **Niente download grossi dalla linea dell'ufficio**: nessun `pip install` in rete sulla PGX; le ruote
  si preparano sul Mac. Se le ruote da scaricare superano **500 MB in totale**, fermarsi e chiedere.
- ComfyUI al commit **`95dbea1fc`** (v0.47.1), unico pacchetto di nodi **`comfyui_print_bleed`**.
- Nell'immagine **non si toccano** `torch`, `torchvision`, `numpy` dell'immagine vLLM (file di vincoli = `pip freeze` dell'immagine).
- ComfyUI pubblicato solo su **`127.0.0.1:8188`**; dalla rete solo tramite Caddy (HTTPS + basic auth, porta **8443**).
- Container ComfyUI con **`--memory 24g --memory-swap 24g`**.
- `vllm-lucy`, il motore e i file di `~/lucy/` non si modificano.
- Password e chiavi: mai in chat, nei file del repository o nei log; le scrive l'utente nel Terminale.
- Nessun dato di clienti nel repository: l'immagine del lago resta solo sul PC e in `~/comfyui/input/` della PGX.
- Nessuna modifica al PC Windows (192.168.1.24): solo lettura e copia.
- Se `comfy-kitchen` non funziona su ARM64/GB10: **fermarsi e riferire** (ripiego B o modelli bf16 li decide l'utente).

## Punti di attenzione per la revisione

1. **Memoria condivisa sul GB10:** un modello «scaricato» dalla GPU e parcheggiato in RAM occupa la stessa
   memoria. Atteso: con le opzioni scelte il picco del container resta sotto 24 GB e `vllm-lucy` non viene mai chiuso → Compito 3, passo di misura.
2. **Nomi dei modelli con sottocartelle e spazi** (`QWEN 2.1/…`, `Qwen image 2.1/Tools/…`): atteso che il
   workflow li trovi senza modifiche → Compito 2, verifica con `/object_info`.
3. **Immagine CMYK senza profilo incorporato:** atteso che il nodo usi `CoatedFOGRA39.icc` da `profiles/`
   e salvi un TIF CMYK → Compito 3, prova con un CMYK sintetico (nessun dato di clienti).
4. **Due lavori inviati insieme** (Lucy e un PC): atteso che ComfyUI li metta in coda e li esegua uno alla
   volta senza superare il tetto → Compito 3, prova con due invii consecutivi.
5. **Richiesta dalla rete senza password o alla porta 8188:** atteso 401 sulla 8443 e connessione rifiutata sulla 8188 → Compito 4.

---

### Compito 0: prerequisiti dall'utente (nessun codice)

- [ ] **Passo 1:** chiedere all'utente il workflow esportato da ComfyUI del PC con «Esporta (API)», salvato in
  `C:\Users\marco\Desktop\Dardanelli\` (nome suggerito `Qwen Image 2.1 Abbondanza Stampa API.json`).
- [ ] **Passo 2:** verificare che sia in formato API (oggetto con chiavi numeriche e `class_type`, nessuna
  chiave `nodes`) e che contenga esattamente un nodo `PrintBleedLoad` e uno `PrintBleedSave`.
- [ ] **Passo 3:** copiarlo in `pgx/comfyui/workflows/abbondanza_api.json` con l'ingresso `image` di
  `PrintBleedLoad` impostato a `"esempio.jpg"` (nessun nome di file di clienti nel repository).

### Compito 1: immagine Docker `comfyui-lucy:0.47.1`

**File:**
- Crea: `pgx/comfyui/Dockerfile`, `pgx/comfyui/vincoli.txt`, `pgx/comfyui/requisiti.txt`, `pgx/comfyui/prepara-ruote.sh`, `pgx/comfyui/costruisci.sh`
- Crea: `pgx/comfyui/README.md` (si completa nei compiti successivi)

**Interfacce:**
- Produce: immagine `comfyui-lucy:0.47.1` sulla PGX; dentro, ComfyUI in `/opt/comfyui`, avvio
  `python main.py --listen 0.0.0.0 --port 8188 --disable-all-custom-nodes --whitelist-custom-nodes comfyui_print_bleed`
  più le opzioni di memoria passate dal Compito 3 come argomenti del container.
- Cartelle attese dai volumi: `/opt/comfyui/models`, `/input`, `/output`, `/user`.

- [ ] **Passo 1:** `vincoli.txt` = `pip freeze` dell'immagine vLLM (già letto: 214 righe, `torch 2.15.0a0+nv26.11`,
  `numpy 2.1.0`, `pillow 13.0.0`, `transformers 5.20.2`); le righe `@ file:///` diventano `nome==versione`.
- [ ] **Passo 2:** `requisiti.txt` = i requisiti di ComfyUI **assenti** dall'immagine: `comfyui-frontend-package==1.59.15`,
  `comfyui-workflow-templates==0.11.124`, `comfyui-embedded-docs==0.5.18`, `comfy-aimdo==0.6.0`,
  `comfy-kitchen==0.2.42`, `torchsde`, `alembic`, `SQLAlchemy>=2.0.0`, `av>=17.1.0`, `simpleeval>=1.0.0`,
  `kornia>=0.7.1`, `spandrel`. Esclusi `PyOpenGL` e `comfy-angle` (non servono al workflow).
- [ ] **Passo 3:** `prepara-ruote.sh` (gira sul Mac): `pip download --platform manylinux_2_28_aarch64
  --platform manylinux_2_34_aarch64 --platform linux_aarch64 --python-version 3.12 --only-binary=:all:
  -c vincoli.txt -r requisiti.txt -d ~/.cache/lucy-script/comfyui-ruote/`. Prima stampa la dimensione totale;
  se > 500 MB si ferma.
- [ ] **Passo 4:** eseguirlo. Atteso: tutte le ruote trovate. Se `comfy-kitchen` non ha una ruota aarch64
  → fermarsi e riferire (vincolo globale).
- [ ] **Passo 5:** copiare sulla PGX in `~/comfyui/costruzione/`: le ruote, i sorgenti di ComfyUI dal PC
  (`ssh pc "tar -C D:/ComfyUI -cf - --exclude=venv312 --exclude=custom_nodes --exclude=models --exclude=output --exclude=input --exclude=temp --exclude=user --exclude=.git ." | ssh pgx-lucy "tar -C ~/comfyui/costruzione/comfyui -xf -"`),
  il pacchetto `custom_nodes/comfyui_print_bleed` (senza `__pycache__`) e i due profili ICC dal PC
  (`C:\Windows\System32\spool\drivers\color\CoatedFOGRA39.icc`, `AdobeRGB1998.icc`) in `comfyui_print_bleed/profiles/`.
  Annotare nel README l'origine (commit `95dbea1fc`) perché senza `.git` non si vede.
- [ ] **Passo 6:** `Dockerfile`: `FROM nvcr.io/nvidia/vllm:26.11-py3`, `ENTRYPOINT` neutralizzato, copia di ComfyUI
  in `/opt/comfyui`, `pip install --no-index --find-links /ruote -c vincoli.txt -r requisiti.txt`, utente non root
  con UID/GID di `pgx-utente`, `HF_HUB_OFFLINE=1`, `EXPOSE 8188`.
- [ ] **Passo 7:** `costruisci.sh` (gira sulla PGX): `docker build --network none -t comfyui-lucy:0.47.1`.
  Atteso: costruzione riuscita senza rete.
- [ ] **Passo 8: prova del rischio principale.** `docker run --rm --gpus all comfyui-lucy:0.47.1 python -c` che importa
  `comfy_kitchen`, verifica `torch.__version__` invariato (`2.15.0a0+fd23299d96.nv26.11`) e `torch.cuda.is_available()`.
  Atteso: import riuscito e versione invariata. Se fallisce → fermarsi e riferire.
- [ ] **Passo 9: commit** dei file di `pgx/comfyui/` (non le ruote né i sorgenti copiati).

### Compito 2: modelli e cartelle sulla PGX

**File:**
- Crea: `pgx/comfyui/copia-modelli.sh`
- Modifica: `pgx/comfyui/README.md` (sezione Modelli)

**Interfacce:**
- Produce: `~/comfyui/models/` con questa disposizione (nomi esatti, il workflow li cita così):
  - `diffusion_models/QWEN 2.1/qwen_image_2.1_int8_convrot.safetensors`
  - `text_encoders/qwen3vl_8b_int8_convrot.safetensors`, `text_encoders/gemma4_12b_int8_convrot.safetensors`
  - `loras/Qwen image 2.1/Tools/turbo8_lora_step2500.safetensors`, `loras/Qwen image 2.1/Tools/qwen-image-2.1-outpaint.safetensors`
  - `vae/qwen_image_2.1_vae_bf16.safetensors`
- Produce: `~/comfyui/{input,output,user}` di proprietà di `pgx-utente`.

- [ ] **Passo 1:** `copia-modelli.sh` (gira sul Mac): per ognuno dei 6 file, copia dal PC alla PGX passando dal Mac
  in streaming (`ssh pc "tar -C D:/AI_Staff/models -cf - <percorso>" | ssh pgx-lucy "tar -C … -xf -"`), poi
  `sha256` su entrambi i lati (PC: `certutil -hashfile … SHA256`; PGX: `sha256sum`) e confronto.
  Dimensioni attese in byte: 7.256.783.064 / 9.350.798.360 / 12.055.234.634 / 1.359.148.744 / 159.436.576 / 675.509.688.
- [ ] **Passo 2:** eseguirlo (in background, ~31 GB). Atteso: 6 impronte uguali.
- [ ] **Passo 3: commit** di script e README.

### Compito 3: avvio, client API e prova completa

**File:**
- Crea: `pgx/comfyui/avvia.sh`
- Crea: `scripts/comfyui_lavoro.py`
- Test: `tests/test_comfyui_lavoro.py`
- Modifica: `pgx/comfyui/README.md` (avvio, opzioni di memoria scelte, misure)

**Interfacce:**
- Consuma: immagine del Compito 1, cartelle del Compito 2, `pgx/comfyui/workflows/abbondanza_api.json` (Compito 0).
- Produce in `scripts/comfyui_lavoro.py` (solo libreria standard, gira anche sul PC Windows):
  - `prepara_lavoro(workflow: dict, immagine: str) -> dict` — copia profonda; imposta `inputs.image` dell'unico
    nodo `PrintBleedLoad`; `ValueError` in italiano se i nodi `PrintBleedLoad` sono 0 o più di 1.
  - `file_prodotti(storia: dict, prompt_id: str) -> list[str]` — nomi dei file in uscita: `ui.text` dei nodi
    `PrintBleedSave` e `images[].filename` degli altri nodi; lista vuota se il lavoro non c'è.
  - `esegui(url: str, workflow: dict, immagine: Path, uscita: Path, utente: str | None, password: str | None, ca: Path | None, attesa_max: float = 1800) -> list[Path]` —
    `POST /upload/image` (multipart), `POST /prompt`, attesa su `GET /history/{id}` ogni 2 s, scarica con
    `GET /view?filename=…&type=output`. Proxy disattivati, redirect rifiutati, errori di ComfyUI (`node_errors`,
    `status.status_str == "error"`) restituiti come eccezione con messaggio in italiano.
  - riga di comando: `--url` (predefinito `http://127.0.0.1:8188`), `--workflow`, `--immagine`, `--uscita`,
    `--utente`, `--ca`; password da variabile d'ambiente `COMFYUI_PASSWORD`.

- [ ] **Passo 1: test che falliscono** in `tests/test_comfyui_lavoro.py`:
  - `test_prepara_imposta_immagine`: workflow minimo `{"101": {"class_type": "PrintBleedLoad", "inputs": {"image": "x.jpg"}}}` →
    `inputs.image == "nuova.tif"` e l'originale resta `"x.jpg"`.
  - `test_prepara_senza_loader` / `test_prepara_due_loader`: `ValueError`.
  - `test_file_prodotti_print_bleed`: storia `{"abc": {"outputs": {"104": {"text": ["stampa_abbondanza_00001_.tif"]}}, ...}}` con il nodo 104 `PrintBleedSave` nel `prompt` della storia → `["stampa_abbondanza_00001_.tif"]`.
  - `test_file_prodotti_lavoro_assente`: `[]`.
  - `test_esegui_errore_nodo`: server finto (`http.server` in un thread) che risponde a `/prompt` con `node_errors` non vuoto → eccezione con il messaggio del nodo.
- [ ] **Passo 2:** `uv run pytest tests/test_comfyui_lavoro.py -v` → FAIL (modulo assente).
- [ ] **Passo 3:** implementare `scripts/comfyui_lavoro.py`.
- [ ] **Passo 4:** `uv run pytest -q` → tutti verdi (i test esistenti compresi).
- [ ] **Passo 5:** `avvia.sh`: `docker run -d --name comfyui-lucy --gpus all -p 127.0.0.1:8188:8188 --memory 24g --memory-swap 24g`,
  volumi `~/comfyui/{models,input,output,user}`, `--restart no` (come `vllm-lucy`), opzioni di memoria come argomenti.
  Prima prova senza opzioni extra di memoria.
- [ ] **Passo 6:** sulla PGX: `curl 127.0.0.1:8188/system_stats` risponde; `/object_info` contiene `PrintBleedLoad`,
  `PrintBleedTiledQwen21`, `PrintBleedSave`, `QwenImage21Cache`, `ModelAttentionBackend`, e l'elenco dei modelli di
  `UNETLoader`/`CLIPLoader`/`LoraLoaderModelOnly`/`VAELoader` contiene i nomi del Compito 2.
- [ ] **Passo 7: prova reale.** Copiare `595,2x347,2 originale_lago.jpg` dal PC in `~/comfyui/input/` (solo lì) e
  lanciare `comfyui_lavoro.py` sulla PGX. In parallelo registrare ogni 2 s `free -m` e `docker stats comfyui-lucy`.
  Atteso: file in uscita; i pixel dell'originale identici a quelli del file sorgente (confronto con PIL nella zona
  interna); tempo annotato.
- [ ] **Passo 8: misura della memoria.** Ripetere la prova con «enhance prompt» attivo (Gemma). Se il picco supera
  22 GB o il caricamento a turno non libera memoria, provare nell'ordine `--disable-smart-memory`, `--cache-none`,
  `--disable-mmap` (anche combinate) e tenere la combinazione col picco più basso a parità di tempo. Annotare
  tutte le misure nel README.
- [ ] **Passo 9:** CMYK sintetico (immagine generata con PIL, senza profilo, 2000×1200) → TIF CMYK in uscita con
  i pixel interni identici. Due invii consecutivi senza aspettare → entrambi completati, picco sotto il tetto.
- [ ] **Passo 10:** durante una generazione, una domanda a `vllm-lucy` (`/v1/chat/completions`, chiave da
  `~/lucy/.chiave-vllm` letta sulla PGX) risponde; `docker ps` mostra `vllm-lucy` sempre acceso.
- [ ] **Passo 11: commit** (client, test, `avvia.sh`, README).

### Compito 4: accesso dai PC in rete (Caddy)

**File:**
- Crea: `pgx/comfyui/Caddyfile`, `pgx/comfyui/avvia-caddy.sh`, `pgx/comfyui/crea-ca.sh`, `pgx/comfyui/password.sh`
- Modifica: `pgx/comfyui/README.md` (accesso dai PC, installazione della CA su Windows)

**Interfacce:**
- Consuma: ComfyUI su `127.0.0.1:8188` (Compito 3), `scripts/comfyui_lavoro.py`.
- Produce: `https://<indirizzo-pgx>:8443` con basic auth che inoltra tutto (comprese le WebSocket `/ws`) a ComfyUI.

- [ ] **Passo 1:** copiare l'immagine `caddy:2` dalla `pgx` (`docker save` | `docker load`, 88 MB, in rete locale).
- [ ] **Passo 2:** `crea-ca.sh`: CA radice propria di ComfyUI con **name constraints** limitati all'IP riservato della PGX in
  ufficio (192.168.1.37) e al nome `thinkstationpgx-dc6a.local`, sul modello di `scripts/make-pgx-ca.sh` della `pgx`
  (`/srv/llm/stack/scripts/`, solo da leggere). Chiave privata con permessi 600 in `~/comfyui/caddy/ca/`, mai nel repository.
- [ ] **Passo 3:** `password.sh`: chiede la password nel Terminale (non a schermo), ne calcola l'hash bcrypt con
  `caddy hash-password` e lo scrive in `~/comfyui/caddy/.env` (permessi 600). La password la sceglie e la scrive l'utente.
- [ ] **Passo 4:** `Caddyfile`: blocco `pki` con la CA del passo 2, sito `https://{$COMFY_HOST}:8443` con `tls internal`,
  `basic_auth` con utente e hash dal `.env`, `reverse_proxy` verso ComfyUI. `avvia-caddy.sh`: container `caddy-comfyui`
  con `--network host` (per raggiungere `127.0.0.1:8188`), solo porta 8443.
- [ ] **Passo 5: verifiche dal PC Windows** (192.168.1.24), con la CA passata al client e non installata nel sistema:
  senza password → 401; password sbagliata → 401; `https://…:8443/system_stats` con password → 200;
  `http://192.168.1.37:8188` → connessione rifiutata; un lavoro completo con
  `python comfyui_lavoro.py --url https://…:8443 --utente … --ca root.crt` sull'immagine sintetica → file scaricato.
- [ ] **Passo 6:** README: come installare la CA sui PC Windows (certmgr, «Autorità di certificazione radice
  attendibili»), cosa vuol dire il name constraint, come cambiare password.
- [ ] **Passo 7: commit.**

### Compito 5: chiusura

- [ ] **Passo 1:** aggiornare il diario (`stato-lavori.md`) e `MEMORY.md` con: container, porte, opzioni di memoria scelte,
  misure (tempo, picco), dove sono CA e password (senza i valori).
- [ ] **Passo 2:** segnalare all'utente: avvio manuale (`docker start comfyui-lucy caddy-comfyui`), IP da riservare sul
  router, e che lo strumento di Lucy che usa ComfyUI è il prossimo design.
