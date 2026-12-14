import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import type { Consegna, EventoChat } from '../api'
import { Markdown } from '../markdown'

export interface AvvisoCaricamento {
  id: number
  righe: string[]
}

type Messaggio =
  | { tipo: 'operatore'; testo: string }
  | { tipo: 'lucy'; testo: string; soloApertura?: boolean }
  | { tipo: 'immagine'; url: string; didascalia: string }
  | { tipo: 'errore'; testo: string }
  | { tipo: 'avviso'; righe: string[] }

interface Props {
  nomeAssistente: string
  /** L'ultima consegna dell'operatore: quella su cui lavora Lucy. */
  consegna: Consegna | null
  avviso: AvvisoCaricamento | null
  invia: (testo: string) => AsyncGenerator<EventoChat>
  /** Chiede al server di fermare la risposta in corso. */
  ferma: () => Promise<void>
  /** Secondi senza eventi dopo i quali la riga di stato dice che Lucy sta ancora lavorando. */
  confermaSecondi: number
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

const FRASE_INIZIALE = 'Ci penso…'
const FRASE_CONFERMA = 'Ci sto ancora lavorando…'

/**
 * La riga di stato unica sotto il messaggio in corso: frase, secondi dall'invio e pulsante Ferma.
 * `evento` cambia a ogni evento ricevuto: riparte il conto per la conferma periodica.
 */
function RigaStato({ frase, inizio, evento, confermaSecondi, onFerma }: {
  frase: string; inizio: number; evento: number; confermaSecondi: number; onFerma: () => Promise<void>
}) {
  const [secondi, setSecondi] = useState(0)
  const [conferma, setConferma] = useState(false)
  const [fermando, setFermando] = useState(false)
  useEffect(() => {
    const t = setInterval(() => setSecondi(Math.floor((Date.now() - inizio) / 1000)), 1000)
    return () => clearInterval(t)
  }, [inizio])
  useEffect(() => {
    setConferma(false)
    const t = setTimeout(() => setConferma(true), confermaSecondi * 1000)
    return () => clearTimeout(t)
  }, [evento, confermaSecondi])
  return (
    <div className="riga-stato" role="status" aria-live="polite">
      <span>{conferma ? FRASE_CONFERMA : frase}</span>
      <span className="stato-secondi" aria-hidden="true">{secondi} s</span>
      <button type="button" className="pulsante-ferma" disabled={fermando}
        onClick={() => {
          setFermando(true)
          // Se la richiesta fallisce (rete, server) il pulsante torna attivo e si può riprovare.
          onFerma().catch(() => setFermando(false))
        }}>Ferma</button>
    </div>
  )
}

export function Chat({ nomeAssistente, consegna, avviso, invia, ferma, confermaSecondi, onFile, inCaricamento = 0 }: Props) {
  const [messaggi, setMessaggi] = useState<Messaggio[]>([])
  const [testo, setTesto] = useState('')
  const [risponde, setRisponde] = useState(false)
  const [aperta, setAperta] = useState<{ url: string; didascalia: string } | null>(null)
  const elenco = useRef<HTMLDivElement>(null)
  const sceltaFile = useRef<HTMLInputElement>(null)
  // Riga di stato: null = non si aspetta il modello. `evento` cresce a ogni evento ricevuto.
  const [stato, setStato] = useState<{ frase: string; inizio: number; evento: number } | null>(null)
  const inCorso = useRef(false) // blocco sincrono: due Invio ravvicinati non partono entrambi

  useEffect(() => {
    if (avviso) setMessaggi((m) => [...m, { tipo: 'avviso', righe: avviso.righe }])
  }, [avviso])

  useEffect(() => {
    const e = elenco.current
    if (e) e.scrollTop = e.scrollHeight
  }, [messaggi])

  const applica = (ev: EventoChat) => {
    if (ev.tipo === 'fine' || ev.tipo === 'errore') setStato(null)
    else setStato((s) => s && { ...s, frase: ev.tipo === 'strumento' ? ev.frase : s.frase, evento: s.evento + 1 })
    setMessaggi((m) => {
      switch (ev.tipo) {
        case 'apertura':
          return [...m, { tipo: 'lucy', testo: ev.testo, soloApertura: true }]
        case 'testo': {
          // Il testo va nel messaggio di Lucy di questo turno, anche se dopo l'apertura sono arrivati
          // immagini o avvisi; il turno comincia con l'ultimo messaggio dell'operatore.
          let i = m.length - 1
          while (i >= 0 && m[i].tipo !== 'lucy' && m[i].tipo !== 'operatore') i--
          const suo = m[i]
          if (suo?.tipo === 'lucy') {
            const sep = suo.soloApertura ? '\n\n' : ''
            return [...m.slice(0, i), { tipo: 'lucy', testo: suo.testo + sep + ev.delta }, ...m.slice(i + 1)]
          }
          return [...m, { tipo: 'lucy', testo: ev.delta }]
        }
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
    setStato({ frase: FRASE_INIZIALE, inizio: Date.now(), evento: 0 })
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
      setStato(null)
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
        {stato && (
          <RigaStato frase={stato.frase} inizio={stato.inizio} evento={stato.evento}
            confermaSecondi={confermaSecondi} onFerma={ferma} />
        )}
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
