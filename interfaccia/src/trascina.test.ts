import { describe, expect, test } from 'vitest'
import { leggiTrascinamento } from './trascina'

type Voce = { nome: string; figli?: Voce[] }

function entryFinta(v: Voce): unknown {
  if (!v.figli) {
    return { isFile: true, isDirectory: false, name: v.nome, file: (ok: (f: File) => void) => ok(new File(['x'], v.nome)) }
  }
  return {
    isFile: false,
    isDirectory: true,
    name: v.nome,
    createReader() {
      let dato = 0
      return {
        // il browser dà le voci a blocchi di 100 e chiude con un elenco vuoto
        readEntries(ok: (e: unknown[]) => void) {
          const blocco = v.figli!.slice(dato, dato + 100).map(entryFinta)
          dato += blocco.length
          ok(blocco)
        },
      }
    },
  }
}

function trascinamento(voci: Voce[]): DataTransfer {
  return {
    items: voci.map((v) => ({ kind: 'file', webkitGetAsEntry: () => entryFinta(v), getAsFile: () => null })),
    files: [],
  } as unknown as DataTransfer
}

describe('leggiTrascinamento', () => {
  test('cartella con sottocartelle e più di 100 file', async () => {
    const molti = Array.from({ length: 250 }, (_, i) => ({ nome: `f${i}.pdf` }))
    const dt = trascinamento([{ nome: 'Rossi', figli: [{ nome: 'a.pdf' }, { nome: 'sub', figli: [{ nome: 'b.pdf' }] }, ...molti] }])
    const r = await leggiTrascinamento(dt)
    expect(r).toHaveLength(252)
    const percorsi = r.map((e) => e.percorso)
    expect(percorsi).toContain('Rossi/a.pdf')
    expect(percorsi).toContain('Rossi/sub/b.pdf')
    expect(percorsi).toContain('Rossi/f249.pdf')
    expect(r.find((e) => e.percorso === 'Rossi/sub/b.pdf')?.file.name).toBe('b.pdf')
  })

  test('file sciolti senza cartella', async () => {
    const r = await leggiTrascinamento(trascinamento([{ nome: 'uno.pdf' }, { nome: 'due.pdf' }]))
    expect(r.map((e) => e.percorso)).toEqual(['uno.pdf', 'due.pdf'])
  })

  test('file senza entry: il percorso è il nome', async () => {
    const f = new File(['x'], 'solo.pdf')
    const dt = { items: [{ kind: 'file', webkitGetAsEntry: () => null, getAsFile: () => f }], files: [f] } as unknown as DataTransfer
    const r = await leggiTrascinamento(dt)
    expect(r).toEqual([{ file: f, percorso: 'solo.pdf' }])
  })
})
