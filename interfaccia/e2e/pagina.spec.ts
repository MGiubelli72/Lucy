import { readFileSync } from 'node:fs'
import path from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { CARTELLA_PROVA } from '../playwright.config'

const file = (nome: string) => path.join(CARTELLA_PROVA, 'file', nome)

const UTENTI: Record<string, { utente: string; password: string }> = {
  'Operatore 1': { utente: 'op1', password: 'prova-uno-1' },
  'Operatore 2': { utente: 'op2', password: 'prova-due-2' },
}

async function entra(page: Page, nome: string) {
  await page.goto('/')
  await page.getByLabel('Nome utente').fill(UTENTI[nome].utente)
  await page.getByLabel('Password').fill(UTENTI[nome].password)
  await page.getByRole('button', { name: 'Entra' }).click()
  await expect(page.getByRole('button', { name: new RegExp(`^Operatore: ${nome}`) })).toBeVisible()
}

const caricaFile = (page: Page, ...nomi: string[]) =>
  page.getByLabel('Scegli i file da caricare').setInputFiles(nomi.map(file))

test('accesso: password sbagliata, poi entra ed esce', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Nome utente').fill('op1')
  await page.getByLabel('Password').fill('password-sbagliata')
  await page.getByRole('button', { name: 'Entra' }).click()
  await expect(page.getByRole('alert')).toContainText('nome utente o password errati')

  await page.getByLabel('Password').fill('prova-uno-1')
  await page.getByRole('button', { name: 'Entra' }).click()
  const utente = page.getByRole('button', { name: /^Operatore: Operatore 1/ })
  await expect(utente).toBeVisible()

  await utente.click()
  await page.getByRole('menuitem', { name: 'Esci' }).click()
  await expect(page.getByLabel('Nome utente')).toBeVisible()
})

test('pagina operatore: due operatori, caricamento, filtri, trascinamento, chat e ricollegamento', async ({ browser }) => {
  const c1 = await browser.newContext()
  const c2 = await browser.newContext()
  const p1 = await c1.newPage()
  const p2 = await c2.newPage()
  await entra(p1, 'Operatore 1')
  await entra(p2, 'Operatore 2')

  // Operatore 1 carica tre file
  await caricaFile(p1, 'buono.pdf', 'senza_abbondanza.pdf', 'rotto.pdf')
  const pronti = p1.getByRole('complementary', { name: 'Flusso dei file' })
  await expect(pronti.getByText('buono.pdf')).toBeVisible({ timeout: 60_000 })
  const daGestire = p1.getByRole('region', { name: 'Da gestire' })
  const informazione = daGestire.getByRole('article').filter({ hasText: 'senza_abbondanza.pdf' })
  await expect(informazione.getByText("Serve un'informazione")).toBeVisible({ timeout: 60_000 })
  const tecnico = daGestire.getByRole('article').filter({ hasText: 'rotto.pdf' })
  await expect(tecnico.getByText('Errore tecnico')).toBeVisible({ timeout: 60_000 })
  await expect(tecnico.getByRole('button', { name: 'Riprova' })).toBeVisible()

  // Operatore 2, senza ricaricare: «I miei» non mostra i file dell'altro, «Tutti» sì
  const daGestire2 = p2.getByRole('region', { name: 'Da gestire' })
  await expect(p2.getByRole('button', { name: /^I miei/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(daGestire2.getByText('senza_abbondanza.pdf')).toHaveCount(0)
  await expect(p2.getByRole('complementary', { name: 'Flusso dei file' }).getByText('buono.pdf')).toHaveCount(0)
  await p2.getByRole('button', { name: /^Tutti/ }).click()
  await expect(daGestire2.getByText('senza_abbondanza.pdf')).toBeVisible()
  await expect(daGestire2.getByText('rotto.pdf')).toBeVisible()
  await expect(p2.getByRole('button', { name: 'Tutti, 2 da gestire' })).toBeVisible()

  // trascinamento: un drop con un DataTransfer costruito nella pagina crea una consegna
  const prima = await p1.getByRole('region', { name: 'Da gestire' }).getByRole('article').count()
  await p1.evaluate(() => {
    const dt = new DataTransfer()
    dt.items.add(new File([new TextEncoder().encode('%PDF-1.7 trascinato')], 'trascinato.pdf', { type: 'application/pdf' }))
    const pagina = document.querySelector('.pagina')!
    for (const tipo of ['dragenter', 'dragover', 'drop']) {
      pagina.dispatchEvent(new DragEvent(tipo, { dataTransfer: dt, bubbles: true, cancelable: true }))
    }
  })
  await expect(daGestire.getByRole('article').filter({ hasText: 'trascinato.pdf' })).toBeVisible({ timeout: 60_000 })
  expect(await daGestire.getByRole('article').count()).toBeGreaterThan(prima)

  // chat con il modello finto
  await p1.getByLabel('Messaggio per Lucy').fill('come procede il lavoro?')
  await p1.getByRole('button', { name: 'Invia' }).click()
  await expect(p1.getByRole('log').getByText('Ciao, sono Lucy (modello finto per le prove).')).toBeVisible({ timeout: 30_000 })

  // ricollegamento: Operatore 1 va offline, Operatore 2 carica un file, Operatore 1 torna in linea
  await p1.getByRole('button', { name: /^Tutti/ }).click()
  await c1.setOffline(true)
  await p2.getByLabel('Scegli i file da caricare').setInputFiles({
    name: 'ripreso.pdf',
    mimeType: 'application/pdf',
    buffer: readFileSync(file('buono.pdf')),
  })
  await expect(p2.getByRole('complementary', { name: 'Flusso dei file' }).getByText('ripreso.pdf')).toBeVisible({ timeout: 60_000 })
  await c1.setOffline(false)
  await expect(p1.getByRole('complementary', { name: 'Flusso dei file' }).getByText('ripreso.pdf')).toBeVisible({ timeout: 60_000 })

  await c1.close()
  await c2.close()
})
