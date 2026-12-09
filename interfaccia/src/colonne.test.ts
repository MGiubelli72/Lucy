import { describe, expect, test } from 'vitest'
import type { FileCoda } from './api'
import { dividi } from './colonne'

const OGGI = new Date(2026, 11, 4, 15, 0, 0)

function f(
  id: string,
  responsabile: string,
  stato: FileCoda['stato'],
  voce: FileCoda['voce'] = null,
  extra: Partial<FileCoda> = {},
): FileCoda {
  return {
    id, consegna: 'k1', nome: `${id}.pdf`, responsabile, stato, voce, motivo: '', problemi: [],
    arrivo: '2026-12-04T08:00:00Z', aggiornato: '2026-12-04T08:00:00Z', miniatura: false, ...extra,
  }
}

describe('dividi', () => {
  test('filtro miei e conteggi', () => {
    const r = dividi(
      [f('a', 'op1', 'da_gestire', 'serve_informazione'), f('b', 'op2', 'da_gestire', 'errore_da_risolvere'),
        f('c', 'op1', 'in_elaborazione')],
      'miei', 'op1', OGGI,
    )
    expect(r.daGestire.map((x) => x.id)).toEqual(['a'])
    expect(r.conteggi).toEqual({ miei: 1, tutti: 2 })
  })

  test('tutti mostra anche i file degli altri', () => {
    const r = dividi(
      [f('a', 'op1', 'da_gestire', 'serve_informazione'), f('b', 'op2', 'da_gestire', 'errore_da_risolvere')],
      'tutti', 'op1', OGGI,
    )
    expect(r.daGestire.map((x) => x.id)).toEqual(['b', 'a'])
  })

  test('ordine per gravità poi arrivo', () => {
    const r = dividi(
      [
        f('i2', 'op1', 'da_gestire', 'serve_informazione', { arrivo: '2026-12-04T09:00:00Z' }),
        f('t1', 'op1', 'da_gestire', 'errore_tecnico', { arrivo: '2026-12-04T07:00:00Z' }),
        f('e2', 'op1', 'da_gestire', 'errore_da_risolvere', { arrivo: '2026-12-04T10:00:00Z' }),
        f('i1', 'op1', 'da_gestire', 'serve_informazione', { arrivo: '2026-12-04T06:00:00Z' }),
        f('e1', 'op1', 'da_gestire', 'errore_da_risolvere', { arrivo: '2026-12-04T05:00:00Z' }),
      ],
      'tutti', 'op1', OGGI,
    )
    expect(r.daGestire.map((x) => x.id)).toEqual(['e1', 'e2', 't1', 'i1', 'i2'])
  })

  test('in elaborazione: in arrivo e in elaborazione, filtrati per responsabile', () => {
    const r = dividi(
      [f('a', 'op1', 'in_arrivo'), f('b', 'op1', 'in_elaborazione'), f('c', 'op2', 'in_elaborazione')],
      'miei', 'op1', OGGI,
    )
    expect(r.inElaborazione.map((x) => x.id)).toEqual(['a', 'b'])
  })

  test('pronti oggi: solo oggi, massimo 6, totale giusto', () => {
    const file: FileCoda[] = []
    for (let i = 1; i <= 8; i++) {
      file.push(f(`p${i}`, 'op1', 'pronto', null, { aggiornato: `2026-12-04T0${i}:30:00Z` }))
    }
    file.push(f('ieri', 'op1', 'pronto', null, { aggiornato: '2026-12-03T12:00:00Z' }))
    file.push(f('prod', 'op1', 'in_produzione', null, { aggiornato: '2026-12-04T09:30:00Z' }))
    const r = dividi(file, 'tutti', 'op1', new Date('2026-12-04T12:00:00'))
    expect(r.prontiOggiTotale).toBe(9)
    expect(r.prontiOggi).toHaveLength(6)
    expect(r.prontiOggi[0].id).toBe('prod')
    expect(r.prontiOggi.map((x) => x.id)).not.toContain('ieri')
  })
})
