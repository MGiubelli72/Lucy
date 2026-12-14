import { afterEach, describe, expect, test, vi } from 'vitest'
import { accedi, carica, coda, ErroreApi, ferma, esci, inviaMessaggio, io, leggiFlusso, suSessioneScaduta, type EventoChat } from './api'

function flusso(pezzi: string[]): Response {
  const codifica = new TextEncoder()
  const corpo = new ReadableStream<Uint8Array>({
    start(c) {
      for (const p of pezzi) c.enqueue(codifica.encode(p))
      c.close()
    },
  })
  return new Response(corpo)
}

async function tutti(r: Response): Promise<EventoChat[]> {
  const v: EventoChat[] = []
  for await (const e of leggiFlusso(r)) v.push(e)
  return v
}

afterEach(() => vi.unstubAllGlobals())

describe('leggiFlusso', () => {
  test('evento spezzato tra due pezzi', async () => {
    const r = flusso(['event: chat\r\ndata: {"tipo":"te', 'sto","delta":"Cia"}\r\n\r\n'])
    expect(await tutti(r)).toEqual([{ tipo: 'testo', delta: 'Cia' }])
  })

  test('più eventi in un pezzo, poi fine', async () => {
    const r = flusso([
      ': ping\r\n\r\nevent: chat\r\ndata: {"tipo":"testo","delta":"a"}\r\n\r\nevent: chat\r\ndata: {"tipo":"strumento","nome":"analizza"}\r\n\r\n',
      'event: chat\ndata: {"tipo":"fine"}\n\n',
    ])
    expect(await tutti(r)).toEqual([
      { tipo: 'testo', delta: 'a' },
      { tipo: 'strumento', nome: 'analizza' },
      { tipo: 'fine' },
    ])
  })
})

describe('carica', () => {
  test('FormData con file e percorso ripetuti nello stesso ordine', async () => {
    const mock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ consegna: { id: 'k' }, accettati: [], rifiutati: [] }), { status: 201 }),
    )
    vi.stubGlobal('fetch', mock)
    const a = new File(['1'], 'a.pdf')
    const b = new File(['2'], 'b.pdf')
    await carica([{ file: a, percorso: 'Rossi/a.pdf' }, { file: b, percorso: 'Rossi/sub/b.pdf' }])
    const [url, opz] = mock.mock.calls[0]
    expect(url).toBe('/api/consegne')
    expect(opz.method).toBe('POST')
    const fd = opz.body as FormData
    expect(fd.getAll('percorso')).toEqual(['Rossi/a.pdf', 'Rossi/sub/b.pdf'])
    expect((fd.getAll('file') as File[]).map((f) => f.name)).toEqual(['a.pdf', 'b.pdf'])
  })

  test('errore del server con i rifiutati', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ errore: 'nessun PDF accettato', rifiutati: [{ nome: 'x.txt', motivo: 'non è un PDF' }] }), { status: 400 }),
    ))
    const e = await carica([{ file: new File(['x'], 'x.txt'), percorso: 'x.txt' }]).catch((x) => x)
    expect(e).toBeInstanceOf(ErroreApi)
    expect(e.rifiutati).toEqual([{ nome: 'x.txt', motivo: 'non è un PDF' }])
  })
})

describe('inviaMessaggio', () => {
  test('manda il messaggio e rende gli eventi; 409 diventa ErroreApi', async () => {
    const mock = vi.fn().mockResolvedValueOnce(flusso(['event: chat\ndata: {"tipo":"fine"}\n\n']))
      .mockResolvedValueOnce(new Response(JSON.stringify({ errore: 'Lucy sta ancora rispondendo' }), { status: 409 }))
    vi.stubGlobal('fetch', mock)
    const ev: EventoChat[] = []
    for await (const e of inviaMessaggio('ciao')) ev.push(e)
    expect(ev).toEqual([{ tipo: 'fine' }])
    expect(JSON.parse(mock.mock.calls[0][1].body)).toEqual({ messaggio: 'ciao' })
    await expect((async () => { for await (const _ of inviaMessaggio('ancora')) void _ })()).rejects.toMatchObject({ stato: 409 })
  })
})

describe('JSON malformato e uscita', () => {
  test('un evento di chat con JSON illeggibile diventa un errore in italiano', async () => {
    const r = flusso(['event: chat\ndata: {non json\n\n'])
    const v = await tutti(r)
    expect(v).toHaveLength(1)
    expect(v[0].tipo).toBe('errore')
    expect(v[0].tipo === 'errore' && v[0].messaggio).toMatch(/non riesco a leggere/)
  })

  test('esci chiama DELETE /api/io', async () => {
    const fetchFinto = vi.fn(async () => new Response('{"ok":true}'))
    vi.stubGlobal('fetch', fetchFinto)
    await esci()
    expect(fetchFinto).toHaveBeenCalledWith('/api/io', { method: 'DELETE' })
  })
})

describe('sessione scaduta', () => {
  const r401 = () => new Response('{"errore":"sessione scaduta o assente: accedi di nuovo"}', { status: 401 })
  afterEach(() => suSessioneScaduta(null))

  test('un 401 da una API protetta (anche ferma) invoca il callback', async () => {
    const cb = vi.fn()
    suSessioneScaduta(cb)
    vi.stubGlobal('fetch', vi.fn(async () => r401()))
    await expect(coda()).rejects.toMatchObject({ stato: 401 })
    await expect(ferma()).rejects.toMatchObject({ stato: 401 })
    expect(cb).toHaveBeenCalledTimes(2)
  })

  test('inviaMessaggio con 401 invoca il callback', async () => {
    const cb = vi.fn()
    suSessioneScaduta(cb)
    vi.stubGlobal('fetch', vi.fn(async () => r401()))
    await expect((async () => { for await (const _ of inviaMessaggio('x')) void _ })()).rejects.toMatchObject({ stato: 401 })
    expect(cb).toHaveBeenCalledTimes(1)
  })

  test('/api/accesso e /api/io gestiscono il 401 da sé, senza callback', async () => {
    const cb = vi.fn()
    suSessioneScaduta(cb)
    vi.stubGlobal('fetch', vi.fn(async () => r401()))
    expect(await io()).toBeNull()
    await expect(accedi('anna', 'x')).rejects.toMatchObject({ stato: 401 })
    expect(cb).not.toHaveBeenCalled()
  })
})
