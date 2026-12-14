# Lucy sulla PGX: accesso dalla rete

Gli operatori aprono **https://192.168.1.37:8444** (o `https://thinkstationpgx-dc6a.local:8444`) ed entrano con
nome utente e password. Lucy ascolta solo su 127.0.0.1:8100; dalla rete si passa da Caddy (`caddy-comfyui`), che
usa la stessa CA di ComfyUI.

## File sulla PGX

| File | Cosa |
|---|---|
| `~/lucy/pagina.sh` | avvio della pagina: modello, `LUCY_DATI`, `LUCY_UTENTI=~/lucy/utenti.json`, `LUCY_HOST_AMMESSI=192.168.1.37:8444,thinkstationpgx-dc6a.local:8444` |
| `~/lucy/utenti.json` | utenti con password scrypt (permessi 600), gestiti con `lucy.pagina.utenti` |
| `~/comfyui/caddy/Caddyfile` | in fondo il blocco di `Caddyfile-lucy.txt` |
| `/etc/systemd/system/lucy-pagina.service` | copia di `lucy-pagina.service` |

## Utenti

```
ssh -t pgx-lucy '~/lucy/.venv/bin/python -m lucy.pagina.utenti --file ~/lucy/utenti.json elenco'
ssh -t pgx-lucy '~/lucy/.venv/bin/python -m lucy.pagina.utenti --file ~/lucy/utenti.json aggiungi ID --nome "Nome" --sigla XX [--amministratore]'
ssh -t pgx-lucy '~/lucy/.venv/bin/python -m lucy.pagina.utenti --file ~/lucy/utenti.json password ID'
ssh -t pgx-lucy '~/lucy/.venv/bin/python -m lucy.pagina.utenti --file ~/lucy/utenti.json disattiva ID'   # chiude anche le sue sessioni
```

La password si scrive al terminale senza eco, mai come argomento. La sessione dura 12 ore.

## Caddy

```
cd ~/comfyui/caddy
cp -p Caddyfile Caddyfile.bak-AAAA-MM-GG      # copia prima di cambiare
# aggiungere in fondo il blocco di Caddyfile-lucy.txt, poi:
./avvia-caddy.sh
```

Controllo: `https://192.168.1.37:8443` (ComfyUI) chiede ancora la password; `https://192.168.1.37:8444` mostra
l'accesso di Lucy; `curl http://192.168.1.37:8100` da un altro PC non risponde.

## Servizio di avvio

```
sudo cp ~/lucy/lucy-pagina.service /etc/systemd/system/
pkill -f "[l]ucy\.pagina\.avvio"              # ferma la pagina avviata a mano
sudo systemctl daemon-reload
sudo systemctl enable --now lucy-pagina
systemctl status lucy-pagina                   # active (running)
ss -ltn | grep 8100                            # solo 127.0.0.1:8100
```

Log: `~/lucy/pagina.log`. Riavvio a mano dopo un aggiornamento: `sudo systemctl restart lucy-pagina`.
