import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import type { FileCoda } from '../api'
import { SchedaFile } from './SchedaFile'

function f(extra: Partial<FileCoda>): FileCoda {
  return {
    id: 'x1', consegna: 'k1', nome: 'Telo.pdf', responsabile: 'op1', stato: 'da_gestire', voce: 'errore_tecnico',
    motivo: 'il motore si è fermato', problemi: [], arrivo: '', aggiornato: '', miniatura: false, ...extra,
  }
}

describe('SchedaFile', () => {
  test('scheda errore tecnico mostra Riprova e al massimo tre pulsanti', () => {
    const riprova = vi.fn()
    render(<SchedaFile file={f({})} onRiprova={riprova} />)
    const pulsanti = screen.getAllByRole('button')
    expect(pulsanti.length).toBeLessThanOrEqual(3)
    fireEvent.click(screen.getByRole('button', { name: 'Riprova' }))
    expect(riprova).toHaveBeenCalledWith('x1')
  })

  test("scheda mostra l'etichetta della voce e il motivo", () => {
    render(<SchedaFile file={f({ voce: 'serve_informazione', motivo: 'Misura diversa dall’ordine' })} onRiprova={() => {}} />)
    expect(screen.getByText("Serve un'informazione")).toBeInTheDocument()
    expect(screen.getByText('Misura diversa dall’ordine')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Riprova' })).toBeNull()
  })

  test('la miniatura viene dal server solo se presente', () => {
    const { container, rerender } = render(<SchedaFile file={f({ miniatura: true })} onRiprova={() => {}} />)
    expect(container.querySelector('img')?.getAttribute('src')).toBe('/api/file/x1/miniatura')
    rerender(<SchedaFile file={f({ miniatura: false })} onRiprova={() => {}} />)
    expect(container.querySelector('img')).toBeNull()
  })
})
