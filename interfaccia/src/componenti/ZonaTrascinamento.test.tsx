import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { ZonaTrascinamento } from './ZonaTrascinamento'

describe('ZonaTrascinamento', () => {
  test('se la lettura del rilascio fallisce chiama onErrore e non onElementi', async () => {
    const onErrore = vi.fn()
    const onElementi = vi.fn()
    const { container } = render(<ZonaTrascinamento onElementi={onElementi} onErrore={onErrore}><p>x</p></ZonaTrascinamento>)
    const dt = {
      types: ['Files'],
      items: [{ kind: 'file', webkitGetAsEntry: () => ({ isFile: true, isDirectory: false, name: 'a.pdf',
        file: (_ok: unknown, no: (e: unknown) => void) => no(new Error('illeggibile')) }), getAsFile: () => null }],
      files: [],
    }
    fireEvent.drop(container.firstElementChild!, { dataTransfer: dt })
    await waitFor(() => expect(onErrore).toHaveBeenCalledTimes(1))
    expect(onElementi).not.toHaveBeenCalled()
    expect(screen.getByText('x')).toBeInTheDocument()
  })
})
