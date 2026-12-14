import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import type { EventoChat } from '../api'
import { Chat } from './Chat'

async function* da(eventi: EventoChat[]) {
  for (const e of eventi) yield e
}

function montaggio(invia: (t: string) => AsyncGenerator<EventoChat>) {
  return render(<Chat nomeAssistente="Lucy" consegna={null} avviso={null} invia={invia} onFile={() => {}} confermaSecondi={30} ferma={async () => {}} />)
}

describe('Chat', () => {
  test('titolo con il nome dell’assistente e consegna attiva', () => {
    render(<Chat nomeAssistente="Lucy" consegna={{ id: 'k', nome: 'Rossi', operatore: 'o', creata: '' }} avviso={null}
      invia={() => da([])} onFile={() => {}} confermaSecondi={30} ferma={async () => {}} />)
    expect(screen.getByRole('heading', { name: 'Chat con Lucy' })).toBeInTheDocument()
    expect(screen.getByText(/Rossi/)).toBeInTheDocument()
  })

  test('il testo arriva a pezzi nello stesso messaggio; niente righe ⚙; errore mostrato', async () => {
    const invia = () => da([
      { tipo: 'testo', delta: 'Ho **con' },
      { tipo: 'testo', delta: 'trollato** il file' },
      { tipo: 'strumento', nome: 'analizza', frase: 'Analizzo il file…' },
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
    expect(container.querySelector('.riga-strumento')).toBeNull()
  })

  test('elenchi in markdown senza HTML grezzo', async () => {
    const { container } = montaggio(() => da([{ tipo: 'testo', delta: 'Problemi:\n- uno <b>x</b>\n- due' }, { tipo: 'fine' }]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'dimmi' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await waitFor(() => expect(container.querySelectorAll('li')).toHaveLength(2))
    expect(container.querySelector('b')).toBeNull()
    expect(container.querySelectorAll('li')[0].textContent).toBe('uno <b>x</b>')
  })

  test('da_verificare mostra ⚠ prima del testo', async () => {
    const { container } = montaggio(() => da([
      { tipo: 'da_verificare', motivi: ['il 47 non risulta dagli strumenti'] },
      { tipo: 'testo', delta: 'Ci sono 47 file.' },
      { tipo: 'fine' },
    ]))
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'quanti?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Invia' }))
    await waitFor(() => expect(container.querySelector('.messaggio-lucy')).not.toBeNull())
    const avviso = container.querySelector('.messaggio-avviso')!
    expect([...avviso.querySelectorAll('p')].map((p) => p.textContent)).toEqual([
      '⚠ da verificare', 'il 47 non risulta dagli strumenti'])
    const lucy = container.querySelector('.messaggio-lucy')!
    expect(avviso.compareDocumentPosition(lucy) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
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
    rerender(<Chat nomeAssistente="Lucy" consegna={null} invia={() => da([])} onFile={() => {}} confermaSecondi={30} ferma={async () => {}}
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
      onFile={() => {}} inCaricamento={3} confermaSecondi={30} ferma={async () => {}} />)
    expect(screen.getByRole('status')).toHaveTextContent('Caricamento di 3 file…')
    rerender(<Chat nomeAssistente="Lucy" consegna={null} avviso={null} invia={() => da([])} onFile={() => {}} inCaricamento={0} confermaSecondi={30} ferma={async () => {}} />)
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

describe('Chat: apertura, riga di stato e Ferma', () => {
  // Generatore pilotato a mano: gli eventi escono solo quando il test li spinge.
  function pilotato() {
    const coda: (EventoChat | Error | null)[] = []
    let sveglia: () => void = () => {}
    async function* gen(): AsyncGenerator<EventoChat> {
      for (;;) {
        while (coda.length === 0) await new Promise<void>((r) => { sveglia = r })
        const x = coda.shift()
        if (x === null) return
        if (x instanceof Error) throw x
        yield x as EventoChat
      }
    }
    const spingi = async (x: EventoChat | Error | null) => {
      coda.push(x)
      await act(async () => { sveglia() })
    }
    return { gen, spingi }
  }
  const riga = () => document.querySelector('.riga-stato')
  const avanza = (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  async function invia(opzioni: { nome?: string; conferma?: number; ferma?: () => Promise<void> } = {}) {
    const p = pilotato()
    render(<Chat nomeAssistente={opzioni.nome ?? 'Lucy'} consegna={null} avviso={null} invia={p.gen} onFile={() => {}}
      confermaSecondi={opzioni.conferma ?? 30} ferma={opzioni.ferma ?? (async () => {})} />)
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'ciao' } })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Invia' })) })
    return p
  }
  beforeEach(() => { vi.useFakeTimers() })
  afterEach(() => { vi.useRealTimers() })

  test('apertura e testo nello stesso messaggio, separati da una riga vuota', async () => {
    const p = await invia()
    await p.spingi({ tipo: 'apertura', testo: 'Guardo subito.' })
    await p.spingi({ tipo: 'testo', delta: 'Il file è ' })
    await p.spingi({ tipo: 'testo', delta: 'a posto.' })
    await p.spingi({ tipo: 'fine' })
    const lucy = document.querySelectorAll('.messaggio-lucy')
    expect(lucy).toHaveLength(1)
    const paragrafi = [...lucy[0].querySelectorAll('p')].map((x) => x.textContent)
    expect(paragrafi).toEqual(['Guardo subito.', 'Il file è a posto.'])
  })

  test('il testo si accoda all’apertura anche se in mezzo arrivano immagini o ⚠', async () => {
    const p = await invia()
    await p.spingi({ tipo: 'apertura', testo: 'Guardo subito.' })
    await p.spingi({ tipo: 'immagine', url: '/a.png', didascalia: 'pagina 1' })
    await p.spingi({ tipo: 'da_verificare', motivi: ['il 4 non risulta'] })
    await p.spingi({ tipo: 'testo', delta: 'Ecco la ' })
    await p.spingi({ tipo: 'testo', delta: 'pagina.' })
    await p.spingi({ tipo: 'fine' })
    const lucy = document.querySelectorAll('.messaggio-lucy')
    expect(lucy).toHaveLength(1)
    expect([...lucy[0].querySelectorAll('p')].map((x) => x.textContent)).toEqual(['Guardo subito.', 'Ecco la pagina.'])
  })

  test('il testo di un turno nuovo non finisce nel messaggio del turno prima', async () => {
    const p = await invia()
    await p.spingi({ tipo: 'apertura', testo: 'Guardo.' })
    await p.spingi({ tipo: 'testo', delta: 'Primo.' })
    await p.spingi({ tipo: 'fine' })
    await p.spingi(null)
    // Secondo turno nello stesso componente: p.gen crea un generatore nuovo sulla stessa coda.
    fireEvent.change(screen.getByRole('textbox', { name: /Messaggio/ }), { target: { value: 'ancora' } })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Invia' })) })
    await p.spingi({ tipo: 'testo', delta: 'Secondo.' })
    await p.spingi({ tipo: 'fine' })
    await p.spingi(null)
    const lucy = [...document.querySelectorAll('.messaggio-lucy')].map((x) => x.textContent)
    expect(lucy).toEqual(['Guardo.Primo.', 'Secondo.'])
  })

  test('la riga di stato dice «Ci penso…» all’inizio e mostra la frase dell’ultimo strumento', async () => {
    const p = await invia()
    const r = riga()!
    expect(r.getAttribute('role')).toBe('status')
    expect(r.textContent).toContain('Ci penso…')
    expect(r.textContent).toContain('0 s')
    await p.spingi({ tipo: 'apertura', testo: 'Guardo.' })
    expect(riga()!.textContent).toContain('Ci penso…')
    await p.spingi({ tipo: 'strumento', nome: 'analizza', frase: 'Analizzo il file…' })
    expect(riga()!.textContent).toContain('Analizzo il file…')
    expect(riga()!.textContent).not.toContain('Ci penso')
    expect(document.querySelectorAll('.riga-stato')).toHaveLength(1)
    expect(document.querySelector('.riga-strumento')).toBeNull()
    await avanza(3000)
    expect(riga()!.textContent).toContain('3 s')
  })

  test('dopo confermaSecondi senza eventi: «Ci sto ancora lavorando…»; un evento la fa tornare alla frase', async () => {
    const p = await invia({ conferma: 5 })
    await p.spingi({ tipo: 'strumento', nome: 'analizza', frase: 'Analizzo il file…' })
    await avanza(4000)
    expect(riga()!.textContent).toContain('Analizzo il file…')
    await avanza(1000)
    expect(riga()!.textContent).toContain('Ci sto ancora lavorando…')
    expect(riga()!.textContent).not.toContain('Analizzo il file…')
    await p.spingi({ tipo: 'strumento', nome: 'esito', frase: 'Leggo l’esito…' })
    expect(riga()!.textContent).toContain('Leggo l’esito…')
    await avanza(4000)
    expect(riga()!.textContent).toContain('Leggo l’esito…')
  })

  test('Ferma chiama ferma(), è un pulsante da tastiera, e alla fine la riga sparisce', async () => {
    const ferma = vi.fn(async () => {})
    const p = await invia({ ferma })
    const pulsante = screen.getByRole('button', { name: 'Ferma' })
    expect(pulsante.tagName).toBe('BUTTON')
    expect(riga()!.contains(pulsante)).toBe(true)
    await act(async () => { fireEvent.click(pulsante) })
    expect(ferma).toHaveBeenCalledTimes(1)
    await p.spingi({ tipo: 'fermato' })
    await p.spingi({ tipo: 'testo', delta: 'Mi fermo qui.' })
    await p.spingi({ tipo: 'fine' })
    await p.spingi(null)
    expect(riga()).toBeNull()
    expect(screen.queryByRole('button', { name: 'Ferma' })).toBeNull()
    expect(screen.getByText('Mi fermo qui.')).toBeInTheDocument()
  })

  test('Ferma: se ferma() fallisce (404) nessun errore visibile', async () => {
    await invia({ ferma: async () => { throw new Error('nessuna risposta in corso') } })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Ferma' })) })
    expect(screen.queryByRole('alert')).toBeNull()
  })

  test('Ferma resta disattivato mentre la richiesta è in corso e torna attivo se fallisce', async () => {
    let rifiuta: (e: Error) => void = () => {}
    await invia({ ferma: () => new Promise<void>((_, no) => { rifiuta = no }) })
    const pulsante = screen.getByRole('button', { name: 'Ferma' })
    await act(async () => { fireEvent.click(pulsante) })
    expect(pulsante).toBeDisabled()
    await act(async () => { rifiuta(new Error('rete giù')) })
    expect(screen.getByRole('button', { name: 'Ferma' })).toBeEnabled()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  test('Ferma riuscito: il pulsante resta disattivato', async () => {
    await invia({ ferma: async () => {} })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Ferma' })) })
    expect(screen.getByRole('button', { name: 'Ferma' })).toBeDisabled()
  })

  test('risposta immediata: nessuna riga di stato rimasta, né subito né dopo', async () => {
    const p = await invia()
    await p.spingi({ tipo: 'apertura', testo: 'Ok.' })
    await p.spingi({ tipo: 'testo', delta: 'Fatto.' })
    await p.spingi({ tipo: 'fine' })
    await p.spingi(null)
    expect(riga()).toBeNull()
    await avanza(60000)
    expect(riga()).toBeNull()
    expect(screen.queryByRole('button', { name: 'Ferma' })).toBeNull()
  })

  test('sparisce a fine, a errore e se il flusso si interrompe', async () => {
    let p = await invia()
    await p.spingi({ tipo: 'fine' })
    await p.spingi(null)
    expect(riga()).toBeNull()
    cleanup()
    p = await invia()
    await p.spingi({ tipo: 'errore', messaggio: 'no' })
    expect(riga()).toBeNull()
    await p.spingi(null)
    cleanup()
    p = await invia()
    await p.spingi(null)
    expect(riga()).toBeNull()
  })

  test('allo smontaggio non restano timer', async () => {
    const p = await invia()
    expect(vi.getTimerCount()).toBeGreaterThan(0)
    void p
    cleanup()
    expect(vi.getTimerCount()).toBe(0)
  })
})
