import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, test, vi } from 'vitest'

const operatori = [{ id: 'a', nome: 'Anna', sigla: 'AN' }, { id: 'b', nome: 'Bruno', sigla: 'BR' }]
let corrente: (typeof operatori)[number] | null = operatori[0]
let uscito = false
let avvisaScaduta = false
let callbackScaduta: (() => void) | null = null

vi.mock('./api', async (orig) => ({
  ...(await orig<typeof import('./api')>()),
  configurazione: async () => ({ nome_soluzione: 'Graphic AI', nome_assistente: 'Lucy', limite_mb: 500, limite_totale_mb: 2000, conferma_secondi: 30 }),
  io: async () => (uscito || !corrente ? null : { operatore: corrente, operatori }),
  esci: async () => { uscito = true },
  accedi: async (nome: string) => ((uscito = false), (corrente = operatori.find((o) => o.nome.toLowerCase() === nome)!)),
  suSessioneScaduta: (fn: (() => void) | null) => { callbackScaduta = fn },
  coda: async () => ({ consegne: [], file: [], ultimo_evento: 0 }),
  inviaMessaggio: async function* () {
    if (avvisaScaduta) { callbackScaduta?.(); throw new ErroreApi(401, 'sessione scaduta o assente: accedi di nuovo') }
    yield { tipo: 'testo', delta: 'Risposta per Anna' }; yield { tipo: 'fine' } },
}))

import { ErroreApi } from './api'
import App from './App'

class EventSourceFinto {
  static CLOSED = 2
  readyState = 1
  onopen: (() => void) | null = null
  onerror: (() => void) | null = null
  addEventListener() {}
  close() {}
}

describe('App', () => {
  beforeEach(() => {
    corrente = operatori[0]
    uscito = false
    avvisaScaduta = false
    vi.stubGlobal('EventSource', EventSourceFinto)
  })

  test('Esci: torna la pagina di accesso e la chat del precedente sparisce', async () => {
    render(<App />)
    const campo = await screen.findByRole('textbox', { name: /Messaggio/ })
    fireEvent.change(campo, { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await screen.findByText('Risposta per Anna')
    fireEvent.click(screen.getByRole('button', { name: /Anna/ }))
    fireEvent.click(await screen.findByRole('menuitem', { name: 'Esci' }))
    fireEvent.change(await screen.findByLabelText('Nome utente'), { target: { value: 'bruno' } })
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'segreta' } })
    fireEvent.click(screen.getByRole('button', { name: 'Entra' }))
    await screen.findByRole('textbox', { name: /Messaggio/ })
    expect(screen.queryByText('Risposta per Anna')).toBeNull()
    expect(screen.queryByText('ciao')).toBeNull()
    expect(screen.getByRole('button', { name: /^Operatore: Bruno/ })).toBeInTheDocument()
  })

  test('401 da una chiamata qualunque riporta all\'accesso', async () => {
    avvisaScaduta = true
    render(<App />)
    const campo = await screen.findByRole('textbox', { name: /Messaggio/ })
    fireEvent.change(campo, { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    expect(await screen.findByText('La sessione è scaduta: accedi di nuovo.')).toBeInTheDocument()
    expect(screen.getByLabelText('Nome utente')).toBeInTheDocument()
  })

  test('al ritorno in primo piano si allinea all\'operatore del cookie', async () => {
    render(<App />)
    await screen.findByRole('button', { name: /^Operatore: Anna/ })
    corrente = operatori[1] // un'altra finestra ha scelto Bruno
    fireEvent(window, new Event('focus'))
    await screen.findByRole('button', { name: /^Operatore: Bruno/ })
    corrente = null // un'altra finestra ha fatto «Esci»
    fireEvent(window, new Event('focus'))
    await screen.findByRole('heading', { level: 1 })
    expect(screen.queryByRole('textbox', { name: /Messaggio/ })).toBeNull()
  })
})
