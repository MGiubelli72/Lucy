import os from 'node:os'
import path from 'node:path'
import { defineConfig } from '@playwright/test'

// Cartella temporanea: dati del server e PDF di prova (ricreata a ogni avvio del server).
export const CARTELLA_PROVA = path.join(os.tmpdir(), 'lucy-prova-browser')
const PORTA = 8101

export default defineConfig({
  testDir: './e2e',
  timeout: 120_000,
  workers: 1,
  reporter: 'list',
  use: { baseURL: `http://127.0.0.1:${PORTA}`, channel: 'chrome', trace: 'retain-on-failure' },
  webServer: {
    command:
      `rm -rf "${CARTELLA_PROVA}" && mkdir -p "${CARTELLA_PROVA}/file" && npm run build && ` +
      `uv run --project .. python -m lucy.pagina.file_prova "${CARTELLA_PROVA}/file" && ` +
      `UTENTI="${CARTELLA_PROVA}/utenti.json" && ` +
      `printf 'prova-uno-1\\n' | uv run --project .. python -m lucy.pagina.utenti --file "$UTENTI" ` +
      `aggiungi op1 --nome "Operatore 1" --sigla O1 --password-stdin && ` +
      `printf 'prova-due-2\\n' | uv run --project .. python -m lucy.pagina.utenti --file "$UTENTI" ` +
      `aggiungi op2 --nome "Operatore 2" --sigla O2 --password-stdin && ` +
      `LUCY_UTENTI="$UTENTI" LUCY_MODELLO_FINTO=1 LUCY_DATI="${CARTELLA_PROVA}/dati" uv run --project .. lucy-pagina --porta ${PORTA}`,
    url: `http://127.0.0.1:${PORTA}/api/configurazione`,
    reuseExistingServer: false,
    timeout: 180_000,
  },
})
