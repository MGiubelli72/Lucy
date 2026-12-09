import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'

const coda = vi.fn()
vi.mock('./api', async (orig) => ({ ...(await orig<typeof import('./api')>()), coda: () => coda() }))

import { useCoda } from './coda'

class FlussoFinto {
  static CLOSED = 2
  static istanze: FlussoFinto[] = []
  readyState = 1
  onopen: (() => void) | null = null
  onerror: (() => void) | null = null
  ascoltatori = new Map<string, (e: unknown) => void>()
  chiuso = false
  url: string
  constructor(url: string) { this.url = url; FlussoFinto.istanze.push(this) }
  addEventListener(nome: string, f: (e: unknown) => void) { this.ascoltatori.set(nome, f) }
  close() { this.chiuso = true }
}

const stato = (ultimo: number) => ({ consegne: [], file: [], ultimo_evento: ultimo })

describe('useCoda', () => {
  beforeEach(() => {
    FlussoFinto.istanze = []
    coda.mockReset()
    vi.stubGlobal('EventSource', FlussoFinto)
  })
  afterEach(() => vi.unstubAllGlobals())

  test('all\'avvio «collegato» è vero: nessun banner che lampeggia', async () => {
    coda.mockResolvedValue(stato(0))
    const { result } = renderHook(() => useCoda())
    expect(result.current.collegato).toBe(true)
    await act(async () => {})
    expect(result.current.collegato).toBe(true)
  })

  test('il primo tentativo fallito segnala «collegato» falso', async () => {
    coda.mockRejectedValue(new Error('giù'))
    const { result } = renderHook(() => useCoda())
    await act(async () => {})
    expect(result.current.collegato).toBe(false)
  })

  test('evento «riparti»: il flusso si richiude e si ricomincia da 0', async () => {
    coda.mockResolvedValueOnce(stato(40)).mockResolvedValueOnce(stato(3))
    renderHook(() => useCoda())
    await act(async () => {})
    expect(FlussoFinto.istanze[0].url).toBe('/api/eventi?dopo=40')
    await act(async () => { FlussoFinto.istanze[0].ascoltatori.get('riparti')!({}) })
    expect(FlussoFinto.istanze[0].chiuso).toBe(true)
    expect(FlussoFinto.istanze).toHaveLength(2)
    expect(FlussoFinto.istanze[1].url).toBe('/api/eventi?dopo=3')
  })

  test('evento con JSON illeggibile: ignorato senza eccezioni', async () => {
    coda.mockResolvedValue(stato(0))
    renderHook(() => useCoda())
    await act(async () => {})
    expect(() => FlussoFinto.istanze[0].ascoltatori.get('coda')!({ data: '{rotto', lastEventId: '1' })).not.toThrow()
  })
})
