import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import type { Consegna, EventoChat } from '../api'
import { Markdown } from '../markdown'

export interface AvvisoCaricamento {
  id: number
  righe: string[]
}

type Messaggio =
  | { tipo: 'operatore'; testo: string }
  | { tipo: 'lucy'; testo: string }
  | { tipo: 'strumento'; nome: string }
  | { tipo: 'immagine'; url: string; didascalia: string }
  | { tipo: 'errore'; testo: string }
  | { tipo: 'avviso'; righe: string[] }

interface Props {
  nomeAssistente: string
  /** L'ultima consegna dell'operatore: quella su cui lavora Lucy. */
  consegna: Consegna | null
  avviso: AvvisoCaricamento | null
  invia: (testo: string) => AsyncGenerator<EventoChat>
  onFile: (file: File[]) => void
  /** Quanti file si stanno caricando adesso (0 = nessun caricamento in corso). */
  inCaricamento?: number
}

function Ingrandita({ url, didascalia, onChiudi }: { url: string; didascalia: string; onChiudi: () => void }) {
  const chiudi = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    chiudi.current?.focus()
    const tasto = (e: globalThis.KeyboardEvent) => {
      if (e.key === 'Escape') onChiudi()
    }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [onChiudi])
  return (
    <div className="immagine-intera" role="dialog" aria-modal="true" aria-label={didascalia || 'Immagine'}>
      <button type="button" ref={chiudi} className="chiudi-immagine" onClick={onChiudi}>Chiudi</button>
      <img src={url} alt={didascalia} />
      {didascalia && <p>{didascalia}</p>}
    </div>
  )
}

/** Riga «sta pensando»: i secondi contano dal montaggio; cambiando `key` l'attesa riparte da 0. */
function Pensando({ nome }: { nome: string }) {
  const [secondi, setSecondi] = useState(0)
  useEffect(() => {
    const inizio = Date.now()
    const t = setInterval(() => setSecondi(Math.floor((Date.now() - inizio) / 1000)), 1000)
    return () => clearInterval(t)
  }, [])
  return (
    <div className="riga-pensando" role="status" aria-live="polite">
      {nome} sta pensando…{' '}
      <span className="pensando-secondi" aria-hidden="true">{secondi} s</span>
    </div>
  )
}

export function Chat({ nomeAssistente, consegna, avviso, invia, onFile, inCaricamento = 0 }: Props) {
  const [messaggi, setMessaggi] = useState<Messaggio[]>([])
  const [testo, setTesto] = useState('')
  const [risponde, setRisponde] = useState(false)
  const [aperta, setAperta] = useState<{ url: string; didascalia: string } | null>(null)
  const elenco = useRef<HTMLDivElement>(null)
  const sceltaFile = useRef<HTMLInputElement>(null)
  const [attesa, setAttesa] = useState<number | null>(null) // id dell'attesa corrente (null = non si aspetta il modello)
  const contaAttese = useRef(0)
  const nuovaAttesa = () => setAttesa(++contaAttese.current)
  const inCorso = useRef(false) // blocco sincrono: due Invio ravvicinati non partono entrambi

  useEffect(() => {
    if (avviso) setMessaggi((m) => [...m, { tipo: 'avviso', righe: avviso.righe }])
  }, [avviso])

  useEffect(() => {
    const e = elenco.current
    if (e) e.scrollTop = e.scrollHeight
  }, [messaggi])

  const applica = (ev: EventoChat) => {
    if (ev.tipo === 'testo') setAttesa(null)
    else if (ev.tipo === 'strumento') nuovaAttesa()
    else if (ev.tipo === 'fine' || ev.tipo === 'errore') setAttesa(null)
    setMessaggi((m) => {
      switch (ev.tipo) {
        case 'testo': {
          const ultimo = m[m.length - 1]
          if (ultimo?.tipo === 'lucy') return [...m.slice(0, -1), { tipo: 'lucy', testo: ultimo.testo + ev.delta }]
          return [...m, { tipo: 'lucy', testo: ev.delta }]
        }
        case 'strumento':
          return [...m, { tipo: 'strumento', nome: ev.nome }]
        case 'immagine':
          return [...m, { tipo: 'immagine', url: ev.url, didascalia: ev.didascalia }]
        case 'da_verificare':
          return [...m, { tipo: 'avviso', righe: ['⚠ da verificare', ...ev.motivi] }]
        case 'errore':
          return [...m, { tipo: 'errore', testo: ev.messaggio }]
        default:
          return m
      }
    })
  }

  const manda = async () => {
    const t = testo.trim()
    if (!t || inCorso.current) return
    inCorso.current = true
    setRisponde(true)
    nuovaAttesa()
    setTesto('')
    setMessaggi((m) => [...m, { tipo: 'operatore', testo: t }])
    try {
      let concluso = false // `fine` o `errore` ricevuti: altrimenti il flusso si è chiuso a metà
      for await (const ev of invia(t)) {
        if (ev.tipo === 'fine' || ev.tipo === 'errore') concluso = true
        applica(ev)
      }
      if (!concluso) applica({ tipo: 'errore', messaggio: 'Risposta interrotta: riprova.' })
    } catch (e) {
      applica({ tipo: 'errore', messaggio: e instanceof Error ? e.message : 'Non riesco a parlare con il server.' })
    } finally {
      inCorso.current = false
      setRisponde(false)
      setAttesa(null)
    }
  }

  const tasto = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      void manda()
    }
  }

  return (
    <section className="chat" aria-label={`Chat con ${nomeAssistente}`}>
      <div className="chat-testata">
        <h2 className="titolo-riquadro">Chat con {nomeAssistente}</h2>
        <p className="chat-consegna">
          {consegna ? `Sta lavorando su: ${consegna.nome}` : 'Nessuna consegna ancora'}
        </p>
      </div>
      <div className="chat-messaggi" ref={elenco} role="log" aria-live="polite" aria-label={`Conversazione con ${nomeAssistente}`}>
        {messaggi.length === 0 && (
          <p className="vuoto">Scrivi a {nomeAssistente} o trascina qui dei PDF.</p>
        )}
        {messaggi.map((m, i) => {
          switch (m.tipo) {
            case 'operatore':
              return <div key={i} className="messaggio messaggio-operatore">{m.testo}</div>
            case 'lucy':
              return <div key={i} className="messaggio messaggio-lucy"><Markdown testo={m.testo} /></div>
            case 'strumento':
              return <div key={i} className="riga-strumento">⚙ {m.nome}</div>
            case 'immagine':
              return (
                <button key={i} type="button" className="immagine-chat" aria-label={`Ingrandisci: ${m.didascalia || 'immagine'}`}
                  onClick={() => setAperta({ url: m.url, didascalia: m.didascalia })}>
                  <img src={m.url} alt={m.didascalia} />
                  {m.didascalia && <span>{m.didascalia}</span>}
                </button>
              )
            case 'errore':
              return <div key={i} className="messaggio messaggio-errore" role="alert">{m.testo}</div>
            case 'avviso':
              return (
                <div key={i} className="messaggio messaggio-avviso" role="status">
                  {m.righe.map((r, j) => <p key={j}>{r}</p>)}
                </div>
              )
          }
        })}
        {attesa !== null && <Pensando key={attesa} nome={nomeAssistente} />}
        {inCaricamento > 0 && (
          <div className="riga-caricamento" role="status">
            {inCaricamento === 1 ? 'Caricamento di 1 file…' : `Caricamento di ${inCaricamento} file…`}
          </div>
        )}
      </div>
      <form className="chat-scrittura" onSubmit={(e) => { e.preventDefault(); void manda() }}>
        <input ref={sceltaFile} type="file" multiple hidden aria-label="Scegli i file da caricare"
          onChange={(e) => {
            const scelti = Array.from(e.target.files ?? [])
            e.target.value = ''
            if (scelti.length) onFile(scelti)
          }} />
        <button type="button" className="pulsante-icona" aria-label="Carica file" title="Carica file"
          onClick={() => sceltaFile.current?.click()}>📎</button>
        <textarea value={testo} rows={2} aria-label={`Messaggio per ${nomeAssistente}`} placeholder={`Scrivi a ${nomeAssistente}…`}
          onChange={(e) => setTesto(e.target.value)} onKeyDown={tasto} />
        <button type="submit" className="pulsante-invia" disabled={risponde || !testo.trim()}>Invia</button>
      </form>
      {aperta && <Ingrandita url={aperta.url} didascalia={aperta.didascalia} onChiudi={() => setAperta(null)} />}
    </section>
  )
}
