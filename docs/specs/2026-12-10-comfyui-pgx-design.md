# ComfyUI sulla PGX di Lucy (abbondanza di stampa via API) — design

Data: 10/12/2026. Stato: approvato dall'utente il 10/12/2026 (con l'aggiunta dell'accesso dai PC in rete).

## Perché

Il workflow «Qwen Image 2.1 Abbondanza Stampa» (PC di Marco, `Desktop\Dardanelli`) genera l'abbondanza
mancante di un'immagine: outpainting a tessere con Qwen Image 2.1, originale reincollato intatto,
CMYK gestito con il profilo ICC. Oggi gira solo sul PC (RTX 4070 da 8 GB). Lo vogliamo sulla PGX di
Lucy, in un container, pronto per essere chiamato via API **da Lucy, sulla PGX stessa**, e **dai PC della rete dell'ufficio**
(richiesta dell'utente all'approvazione).

## Obiettivi

- Container `comfyui-lucy` su `pgx-lucy` con ComfyUI 0.47.1 e il solo pacchetto di nodi `comfyui_print_bleed`.
- Il workflow eseguito via API (`/upload/image`, `/prompt`, `/history`, `/view`) produce lo stesso
  tipo di risultato del PC: TIF/JPG con abbondanza, pixel originali identici.
- vLLM (`vllm-lucy`) continua a funzionare anche mentre ComfyUI genera.

## Non obiettivi

- Lo strumento di Lucy che chiama ComfyUI (design separato, dopo questo).
- Accesso da fuori dalla rete locale, altri workflow.
- Modifiche al motore di preflight o a `vllm-lucy`.

## Anti-obiettivi (fallimento anche se «funziona»)

- ComfyUI che esaurisce la memoria condivisa e fa chiudere vLLM.
- ComfyUI raggiungibile dalla rete **senza password** (ComfyUI non ne ha: va sempre dietro il proxy).
- Download grossi dalla linea dell'ufficio; dati di clienti nel repository.

## Vincoli verificati (10/12)

- `pgx-lucy`: ~29 GB disponibili con `vllm-lucy` acceso (quota 0,70). Disco 3,3 TB liberi.
- Immagine `nvcr.io/nvidia/vllm:26.11-py3` già presente: Python 3.12.3, PyTorch 2.15.0a0 nv26.11,
  CUDA 13, numpy 2.1, Pillow presente.
- PC: ComfyUI 0.47.1, commit `95dbea1fc` (02/12/2026), avviato con `--disable-all-custom-nodes
  --whitelist-custom-nodes comfyui_print_bleed`; pacchetti `comfy-kitchen 0.2.42`, `comfy-aimdo 0.6.0`.
- `comfyui_print_bleed`: 3 file Python, dipendenze solo torch/numpy/PIL. L'unica chiamata di rete
  (`LMStudioBleedPrompt`, verso 127.0.0.1) non è usata dal workflow. I profili ICC li cerca nella
  cartella `profiles/` del pacchetto o in quella di Windows: su Linux vanno copiati in `profiles/`
  (`CoatedFOGRA39.icc`, `AdobeRGB1998.icc`).
- Modelli (tutti già sul PC in `D:\AI_Staff\models`, ~30,9 GB):
  `Stable-diffusion\QWEN 2.1\qwen_image_2.1_int8_convrot` 7,3 GB → `diffusion_models/QWEN 2.1/`;
  `text_encoder\qwen3vl_8b_int8_convrot` 9,4 GB e `gemma4_12b_int8_convrot` 12,1 GB → `text_encoders/`;
  `Lora\Qwen image 2.1\Tools\turbo8_lora_step2500` 1,4 GB e `qwen-image-2.1-outpaint` 0,16 GB →
  `loras/Qwen image 2.1/Tools/`; `VAE\qwen_image_2.1_vae_bf16` 0,7 GB → `vae/`.
  I percorsi con sottocartella vanno mantenuti, perché il workflow li nomina così.
- I modelli si caricano a turno (Gemma solo se si attiva «enhance prompt»).

## Approcci

- **A — scelto dall'utente:** immagine costruita sopra `vllm:26.11-py3` già sul disco. Nessun download
  grosso, PyTorch per GB10 già collaudato da vLLM. Rischio: `comfy-kitchen` (int8 «convrot») senza
  ruota ARM64 pronta o non compatibile con PyTorch 2.15 → si verifica per primo.
- B — immagine ufficiale NVIDIA PyTorch 26.11: più pulita, ma ~20 GB da scaricare a casa. Riserva se A fallisce.
- C — ambiente Python senza container: scartato, l'utente vuole un container.

## Come (deciso)

- **Immagine** `comfyui-lucy:0.47.1`: `FROM nvcr.io/nvidia/vllm:26.11-py3`; sorgenti di ComfyUI al
  commit `95dbea1fc` (copiati dal PC, senza `venv312`, `custom_nodes` diversi da `comfyui_print_bleed`,
  `models`, `output`); dipendenze di `requirements.txt` installate **senza toccare torch/numpy
  dell'immagine** (vincoli pip), da ruote preparate sul Mac e copiate (niente pip in rete sulla PGX).
- **Dati fuori dall'immagine**, montati come volumi in `~/comfyui/` di `pgx-utente`:
  `models/`, `input/`, `output/`, `user/`, `workflows/`.
- **Modelli** copiati dal PC in rete locale, con sha256 confrontato tra PC e PGX.
- **Rete**: ComfyUI pubblicato solo su `127.0.0.1:8188` della PGX; Lucy lo chiama lì, direttamente.
- **Accesso dai PC in rete** (mia proposta, come la `pgx` di sviluppo): container `caddy-comfyui`
  (immagine `caddy:2` copiata dalla `pgx`, niente download) in ascolto sulla rete locale, **HTTPS con
  certificato interno** e **utente + password** (basic auth, password con hash bcrypt, mai in chat né nel
  repository), che inoltra a ComfyUI comprese le WebSocket (`/ws`). Così dai PC funzionano sia i programmi
  (API) sia, volendo, l'interfaccia web nel browser. Il certificato interno va reso fidato sui PC
  (o accettato al primo accesso).
- **Memoria**: `--memory 24g --memory-swap 24g` sul container: se sfora, il kernel chiude ComfyUI e non vLLM.
  Le opzioni di ComfyUI per la memoria (es. `--disable-smart-memory`, `--cache-none`, `--disable-mmap`)
  si scelgono **misurando**: sul GB10 «togliere dalla GPU» un modello e parcheggiarlo in RAM non libera
  nulla, quindi va verificato che il caricamento a turno scarichi davvero.
- **Avvio**: come `vllm-lucy` (container nominato, avvio manuale con `docker start`).
- **Workflow API**: il JSON del PC è in formato interfaccia (con un sotto-grafo); serve la versione
  «API» (esportata dal ComfyUI del PC con «Esporta (API)»), salvata in `~/comfyui/workflows/` sulla PGX.

## Verifica (criterio di riuscita)

1. `GET /system_stats` risponde; `GET /object_info` contiene `PrintBleedTiledQwen21`, `QwenImage21Cache`.
2. Prova via API con l'immagine del lago (resta solo sulla PGX, mai nel repository): esito completato,
   file salvato con abbondanza, dimensioni attese, pixel originali identici; tempo annotato e confrontato col PC.
3. Picco di memoria del container (`docker stats`, `free`) sotto il tetto, con e senza «enhance prompt».
4. Durante la generazione una domanda a `vllm-lucy` riceve risposta normalmente.
5. Dal PC Windows (192.168.1.24): senza password → 401; con password → `/system_stats` e un lavoro
   completo via API (upload, prompt, WebSocket o `/history`, download). La porta 8188 dalla rete è chiusa.

## Lasciato a chi costruisce

- Le opzioni di memoria esatte (dopo la misura) e il tetto definitivo del container.
- Come copiare i modelli in rete locale (PC → PGX diretto o passando dal Mac).
- Porta del proxy (proposta 8443) e nome utente.
- Se `comfy-kitchen` non va su ARM64: fermarsi e riportare all'utente (eventuale ripiego su B o sui modelli bf16).
