import { render, screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { FileCoda } from '../api'
import { ColonnaDestra } from './ColonnaDestra'

const f = (id: string, stato: FileCoda['stato']): FileCoda => ({
  id, consegna: 'k', nome: `${id}.pdf`, responsabile: 'a', stato, voce: null, motivo: '', problemi: [],
  arrivo: '2026-12-04T10:00:00', aggiornato: '2026-12-04T10:05:00', miniatura: false,
})

describe('ColonnaDestra', () => {
  test('«In produzione» si vede con la sua etichetta al posto di «Pronto»', () => {
    render(<ColonnaDestra inElaborazione={[]} pronti={[f('p1', 'pronto'), f('p2', 'in_produzione')]} prontiTotale={2}
      operatori={[{ id: 'a', nome: 'Anna', sigla: 'AN' }]} />)
    expect(screen.getAllByRole('img', { name: 'Pronto' })).toHaveLength(1)
    expect(screen.getByLabelText('In produzione')).toHaveTextContent('In produzione')
  })
})
