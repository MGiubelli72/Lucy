import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'

const accedi = vi.fn()

vi.mock('../api', async (orig) => ({
  ...(await orig<typeof import('../api')>()),
  accedi: (...a: unknown[]) => accedi(...a),
}))

import { ErroreApi } from '../api'
import { Accesso } from './Accesso'

const config = { nome_soluzione: 'Graphic AI', nome_assistente: 'Lucy', limite_mb: 500, limite_totale_mb: 2000, conferma_secondi: 30 }
const anna = { id: 'a', nome: 'Anna', sigla: 'AN' }

function compila(nome: string, password: string) {
  fireEvent.change(screen.getByLabelText('Nome utente'), { target: { value: nome } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: password } })
}

describe('Accesso', () => {
  test('password sbagliata: compare l\'errore del server', async () => {
    accedi.mockRejectedValueOnce(new ErroreApi(401, 'nome utente o password errati'))
    render(<Accesso config={config} onEntrato={() => {}} />)
    compila('anna', 'sbagliata')
    fireEvent.click(screen.getByRole('button', { name: 'Entra' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('nome utente o password errati')
  })

  test('password giusta: chiama onEntrato con l\'operatore', async () => {
    accedi.mockResolvedValueOnce(anna)
    const onEntrato = vi.fn()
    render(<Accesso config={config} onEntrato={onEntrato} />)
    compila('anna', 'giusta')
    fireEvent.click(screen.getByRole('button', { name: 'Entra' }))
    await waitFor(() => expect(onEntrato).toHaveBeenCalledWith(anna))
    expect(accedi).toHaveBeenLastCalledWith('anna', 'giusta')
  })

  test('«Entra» è disattivato durante la richiesta', async () => {
    let risolvi: (o: typeof anna) => void = () => {}
    accedi.mockReturnValueOnce(new Promise((r) => { risolvi = r }))
    render(<Accesso config={config} onEntrato={() => {}} />)
    compila('anna', 'giusta')
    const entra = screen.getByRole('button', { name: 'Entra' })
    fireEvent.click(entra)
    await waitFor(() => expect(entra).toBeDisabled())
    risolvi(anna)
    await waitFor(() => expect(entra).not.toBeDisabled())
  })

  test('mostra l\'avviso ricevuto e i campi hanno gli autocomplete giusti', () => {
    render(<Accesso config={config} onEntrato={() => {}} avviso="La sessione è scaduta: accedi di nuovo." />)
    expect(screen.getByText('La sessione è scaduta: accedi di nuovo.')).toBeInTheDocument()
    expect(screen.getByLabelText('Nome utente')).toHaveAttribute('autocomplete', 'username')
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password')
    expect(screen.getByLabelText('Password')).toHaveAttribute('autocomplete', 'current-password')
  })
})
