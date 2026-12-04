import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import type { EventoChat } from '../api'
import { Chat } from './Chat'

async function* da(eventi: EventoChat[]) {
  for (const e of eventi) yield e
}

function montaggio(invia: (t: string) => AsyncGenerator<EventoChat>) {
  return render(<Chat nomeAssistente="Lucy" consegna={null} avviso={null} invia={invia} onFile={() => {}} />)
}

describe('Chat', () => {
  test('titolo con il nome dell’assistente e consegna attiva', () => {
    render(<Chat nomeAssistente="Lucy" consegna={{ id: 'k', nome: 'Rossi', operatore: 'o', creata: '' }} avviso={null}
      invia={() => da([])} onFile={() => {}} />)
    expect(screen.getByRole('heading', { name: 'Chat con Lucy' })).toBeInTheDocument()
    expect(screen.getByText(/Rossi/)).toBeInTheDocument()
  })

  test('il testo arriva a pezzi nello stesso messaggio; strumento in grigio; errore mostrato', async () => {
    const invia = () => da([
      { tipo: 'testo', delta: 'Ho **con' },
      { tipo: 'testo', delta: 'trollato** il file' },
      { tipo: 'strumento', nome: 'analizza' },
      { tipo: 'errore', messaggio: 'modello non raggiungibile' },
      { tipo: 'fine' },
    ])
    const { container } = montaggio(invia)
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await waitFor(() => expect(screen.getByText('modello non raggiungibile')).toBeInTheDocument())
    expect(screen.getByText('ciao')).toBeInTheDocument()
    const lucy = container.querySelectorAll('.messaggio-lucy')
    expect(lucy).toHaveLength(1)
    expect(lucy[0].textContent).toBe('Ho controllato il file')
    expect(lucy[0].querySelector('strong')?.textContent).toBe('controllato')
    expect(container.querySelector('.riga-strumento')?.textContent).toBe('⚙ analizza')
  })

  test('elenchi in markdown senza HTML grezzo', async () => {
    const { container } = montaggio(() => da([{ tipo: 'testo', delta: 'Problemi:\n- uno <b>x</b>\n- due' }, { tipo: 'fine' }]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'dimmi' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await waitFor(() => expect(container.querySelectorAll('li')).toHaveLength(2))
    expect(container.querySelector('b')).toBeNull()
    expect(container.querySelectorAll('li')[0].textContent).toBe('uno <b>x</b>')
  })

  test('Invio manda, Maiusc+Invio non manda; pulsante disattivato mentre Lucy risponde', async () => {
    let sblocca: () => void = () => {}
    const invia = vi.fn(async function* (): AsyncGenerator<EventoChat> {
      await new Promise<void>((r) => { sblocca = r })
      yield { tipo: 'fine' }
    })
    montaggio(invia)
    const campo = screen.getByRole('textbox', { name: /Messaggio/ })
    fireEvent.change(campo, { target: { value: 'uno' } })
    fireEvent.keyDown(campo, { key: 'Enter', shiftKey: true })
    expect(invia).not.toHaveBeenCalled()
    fireEvent.keyDown(campo, { key: 'Enter' })
    expect(invia).toHaveBeenCalledWith('uno')
    await waitFor(() => expect(screen.getByRole('button', { name: 'Invia' })).toBeDisabled())
    fireEvent.change(campo, { target: { value: 'due' } })
    fireEvent.keyDown(campo, { key: 'Enter' })
    expect(invia).toHaveBeenCalledTimes(1)
    sblocca()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Invia' })).toBeEnabled())
  })

  test('immagine cliccabile a tutta pagina; avviso del caricamento nella chat', async () => {
    const { rerender } = montaggio(() => da([{ tipo: 'immagine', url: '/api/consegne/k/immagini/a.png', didascalia: 'Pagina 1' }, { tipo: 'fine' }]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'mostra' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    fireEvent.click(await screen.findByRole('button', { name: /Ingrandisci: Pagina 1/ }))
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Chiudi' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    rerender(<Chat nomeAssistente="Lucy" consegna={null} invia={() => da([])} onFile={() => {}}
      avviso={{ id: 1, righe: ['x.txt: non è un PDF'] }} />)
    expect(screen.getByText('x.txt: non è un PDF')).toBeInTheDocument()
  })
})

describe('Chat: interruzioni e caricamento', () => {
  test('flusso chiuso senza «fine»: avviso visibile', async () => {
    montaggio(() => da([{ tipo: 'testo', delta: 'Sto controllando' }]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Risposta interrotta: riprova.')
  })

  test('flusso concluso con «fine»: nessun avviso di interruzione', async () => {
    montaggio(() => da([{ tipo: 'testo', delta: 'Fatto' }, { tipo: 'fine' }]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'ciao' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await screen.findByText('Fatto')
    await waitFor(() => expect(screen.getByRole('button', { name: 'Invia' })).toBeDisabled()) // campo vuoto, risposta finita
    expect(screen.queryByRole('alert')).toBeNull()
  })

  test('riga «Caricamento di N file…» finché il caricamento è in corso', () => {
    const { rerender } = render(<Chat nomeAssistente="Lucy" consegna={null} avviso={null} invia={() => da([])}
      onFile={() => {}} inCaricamento={3} />)
    expect(screen.getByRole('status')).toHaveTextContent('Caricamento di 3 file…')
    rerender(<Chat nomeAssistente="Lucy" consegna={null} avviso={null} invia={() => da([])} onFile={() => {}} inCaricamento={0} />)
    expect(screen.queryByText(/Caricamento di/)).toBeNull()
  })
})

describe('Markdown', () => {
  test('elenchi numerati e titoli, sempre come elementi React', async () => {
    const { Markdown } = await import('../markdown')
    const { container } = render(<Markdown testo={'## Esito <i>x</i>\n1. primo\n2. secondo\n\n- a\n- b'} />)
    expect(container.querySelectorAll('ol > li')).toHaveLength(2)
    expect(container.querySelectorAll('ul > li')).toHaveLength(2)
    const titolo = container.querySelector('p.titolo-markdown > strong')
    expect(titolo?.textContent).toBe('Esito <i>x</i>')
    expect(container.querySelector('i')).toBeNull()
    expect(container.textContent).not.toContain('##')
    expect(container.textContent).not.toContain('1.')
  })


  test('grassetto su più righe dello stesso paragrafo: nessuna chiave duplicata', async () => {
    const { Markdown } = await import('../markdown')
    const errori = vi.spyOn(console, 'error').mockImplementation(() => {})
    const { container } = render(<Markdown testo={'a **uno** b\nc **due** d\ne **tre**'} />)
    expect(container.querySelectorAll('strong')).toHaveLength(3)
    expect(errori).not.toHaveBeenCalled()
    errori.mockRestore()
  })
})
