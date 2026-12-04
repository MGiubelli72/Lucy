import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, test, vi } from 'vitest'

const operatori = [{ id: 'a', nome: 'Anna', sigla: 'AN' }, { id: 'b', nome: 'Bruno', sigla: 'BR' }]
let corrente = operatori[0]

vi.mock('./api', async (orig) => ({
  ...(await orig<typeof import('./api')>()),
  configurazione: async () => ({ nome_soluzione: 'Graphic AI', nome_assistente: 'Lucy', operatori, limite_mb: 500, limite_totale_mb: 2000 }),
  io: async () => corrente,
  scegliOperatore: async (id: string) => (corrente = operatori.find((o) => o.id === id)!),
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
    vi.stubGlobal('EventSource', EventSourceFinto)
  })

  test('cambiando operatore la chat del precedente sparisce', async () => {
    render(<App />)
    const campo = await screen.findByRole('textbox', { name: /Messaggio/ })
    fireEvent.change(campo, { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await screen.findByText('Risposta per Anna')
    fireEvent.click(screen.getByRole('button', { name: /Anna/ }))
    fireEvent.click(await screen.findByRole('menuitem', { name: /Bruno/ }))
    await waitFor(() => expect(screen.queryByText('Risposta per Anna')).toBeNull())
    expect(screen.queryByText('ciao')).toBeNull()
  })
})
