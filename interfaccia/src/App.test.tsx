import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, test, vi } from 'vitest'

const operatori = [{ id: 'a', nome: 'Anna', sigla: 'AN' }, { id: 'b', nome: 'Bruno', sigla: 'BR' }]
let corrente: (typeof operatori)[number] | null = operatori[0]
let uscito = false

vi.mock('./api', async (orig) => ({
  ...(await orig<typeof import('./api')>()),
  configurazione: async () => ({ nome_soluzione: 'Graphic AI', nome_assistente: 'Lucy', operatori, limite_mb: 500, limite_totale_mb: 2000, conferma_secondi: 30 }),
  io: async () => (uscito ? null : corrente),
  esci: async () => { uscito = true },
  scegliOperatore: async (id: string) => ((uscito = false), (corrente = operatori.find((o) => o.id === id)!)),
  coda: async () => ({ consegne: [], file: [], ultimo_evento: 0 }),
  inviaMessaggio: async function* () { yield { tipo: 'testo', delta: 'Risposta per Anna' }; yield { tipo: 'fine' } },
}))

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
    vi.stubGlobal('EventSource', EventSourceFinto)
  })

  test('Esci: torna la scelta dell\'operatore e la chat del precedente sparisce', async () => {
    render(<App />)
    const campo = await screen.findByRole('textbox', { name: /Messaggio/ })
    fireEvent.change(campo, { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await screen.findByText('Risposta per Anna')
    fireEvent.click(screen.getByRole('button', { name: /Anna/ }))
    fireEvent.click(await screen.findByRole('menuitem', { name: 'Esci' }))
    fireEvent.click(await screen.findByRole('button', { name: /Bruno/ }))
    await screen.findByRole('textbox', { name: /Messaggio/ })
    expect(screen.queryByText('Risposta per Anna')).toBeNull()
    expect(screen.queryByText('ciao')).toBeNull()
    expect(screen.getByRole('button', { name: /^Operatore: Bruno/ })).toBeInTheDocument()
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
