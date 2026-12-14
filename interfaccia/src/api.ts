// Tipi e chiamate verso il server della pagina (stessi campi dei to_dict() Python).

export type Stato = 'in_arrivo' | 'in_elaborazione' | 'da_gestire' | 'pronto' | 'in_produzione'
export type Voce = 'errore_da_risolvere' | 'serve_informazione' | 'errore_tecnico'

export interface Operatore {
  id: string
  nome: string
  sigla: string
  ruolo?: 'operatore' | 'amministratore'
}

export interface Consegna {
  id: string
  nome: string
  operatore: string
  creata: string
}

export interface FileCoda {
  id: string
  consegna: string
  nome: string
  responsabile: string
  stato: Stato
  voce: Voce | null
  motivo: string
  problemi: string[]
  arrivo: string
  aggiornato: string
  miniatura: boolean
}

export interface Configurazione {
  nome_soluzione: string
  nome_assistente: string
  limite_mb: number
  limite_totale_mb: number
  conferma_secondi: number
}

export interface StatoCoda {
  consegne: Consegna[]
  file: FileCoda[]
  ultimo_evento: number
}

export interface Rifiutato {
  nome: string
  motivo: string
}

export class ErroreApi extends Error {
  stato: number
  rifiutati: Rifiutato[]
  constructor(stato: number, messaggio: string, rifiutati: Rifiutato[] = []) {
    super(messaggio)
    this.stato = stato
    this.rifiutati = rifiutati
  }
}

let allaSessioneScaduta: (() => void) | null = null

/** Registra (o toglie, con null) la funzione chiamata a ogni 401 di una API protetta. */
export function suSessioneScaduta(fn: (() => void) | null): void {
  allaSessioneScaduta = fn
}

// /api/accesso e /api/io gestiscono il 401 da sé: là è una risposta normale, non una sessione scaduta.
const SENZA_AVVISO_401 = ['/api/accesso', '/api/io']

async function chiama<T>(percorso: string, opzioni?: RequestInit): Promise<T> {
  const r = await fetch(percorso, opzioni)
  if (!r.ok) {
    if (r.status === 401 && !SENZA_AVVISO_401.includes(percorso)) allaSessioneScaduta?.()
    let messaggio = `errore ${r.status}`
    let rifiutati: Rifiutato[] = []
    try {
      const corpo = await r.json()
      if (corpo && typeof corpo.errore === 'string') messaggio = corpo.errore
      if (corpo && Array.isArray(corpo.rifiutati)) rifiutati = corpo.rifiutati
    } catch {
      // corpo non JSON: resta il messaggio generico
    }
    throw new ErroreApi(r.status, messaggio, rifiutati)
  }
  return (await r.json()) as T
}

export const configurazione = () => chiama<Configurazione>('/api/configurazione')

/** Chi è entrato (cookie di sessione) e l'elenco degli operatori, o null se non c'è una sessione. */
export async function io(): Promise<{ operatore: Operatore; operatori: Operatore[] } | null> {
  try {
    return await chiama<{ operatore: Operatore; operatori: Operatore[] }>('/api/io')
  } catch (e) {
    if (e instanceof ErroreApi && e.stato === 401) return null
    throw e
  }
}

/** Accesso con nome utente e password; lancia ErroreApi (401 dati errati, 429 troppi tentativi). */
export async function accedi(nome: string, password: string): Promise<Operatore> {
  const r = await chiama<{ operatore: Operatore }>('/api/accesso', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nome, password }),
  })
  return r.operatore
}

/** Esci: il server chiude la sessione e cancella il cookie. */
export async function esci(): Promise<void> {
  await chiama<{ ok: boolean }>('/api/io', { method: 'DELETE' })
}

export const coda = () => chiama<StatoCoda>('/api/coda')

export async function riprova(id: string): Promise<FileCoda> {
  return (await chiama<{ file: FileCoda }>(`/api/file/${encodeURIComponent(id)}/riprova`, { method: 'POST' })).file
}

export const urlMiniatura = (id: string) => `/api/file/${encodeURIComponent(id)}/miniatura`
export const urlScarica = (id: string) => `/api/file/${encodeURIComponent(id)}/scarica`

export interface ElementoCarica {
  file: File
  percorso: string
}

export interface EsitoCarica {
  consegna: Consegna
  accettati: FileCoda[]
  rifiutati: Rifiutato[]
}

/** Caricamento semplice: un campo `file` e un campo `percorso` per elemento, nello stesso ordine. */
export function carica(elementi: ElementoCarica[]): Promise<EsitoCarica> {
  const dati = new FormData()
  for (const e of elementi) {
    dati.append('file', e.file)
    dati.append('percorso', e.percorso)
  }
  return chiama<EsitoCarica>('/api/consegne', { method: 'POST', body: dati })
}

// Eventi SSE di /api/chat (evento «chat», dati JSON con `tipo`), come in lucy/pagina/chat.py.
export type EventoChat =
  | { tipo: 'apertura'; testo: string }
  | { tipo: 'testo'; delta: string }
  | { tipo: 'strumento'; nome: string; frase: string }
  | { tipo: 'fermato' }
  | { tipo: 'bloccato' }
  | { tipo: 'immagine'; url: string; didascalia: string }
  | { tipo: 'da_verificare'; motivi: string[] }
  | { tipo: 'errore'; messaggio: string }
  | { tipo: 'fine' }

function evento(blocco: string): EventoChat | null {
  let nome = 'message'
  const dati: string[] = []
  for (const riga of blocco.split('\n')) {
    if (riga === '' || riga.startsWith(':')) continue // commento (ping)
    const i = riga.indexOf(':')
    const campo = i < 0 ? riga : riga.slice(0, i)
    const valore = i < 0 ? '' : riga.slice(i + 1).replace(/^ /, '')
    if (campo === 'event') nome = valore
    else if (campo === 'data') dati.push(valore)
  }
  if (nome !== 'chat' || dati.length === 0) return null
  try {
    return JSON.parse(dati.join('\n')) as EventoChat
  } catch {
    return { tipo: 'errore', messaggio: 'Ho ricevuto una risposta che non riesco a leggere. Riprova.' }
  }
}

/** Legge il corpo SSE: blocchi separati da riga vuota, anche spezzati fra due pezzi letti. */
export async function* leggiFlusso(risposta: Response): AsyncGenerator<EventoChat> {
  if (!risposta.body) return
  const lettore = risposta.body.getReader()
  const decodifica = new TextDecoder()
  let resto = ''
  try {
    for (;;) {
      const { done, value } = await lettore.read()
      resto += done ? decodifica.decode() : decodifica.decode(value, { stream: true })
      resto = resto.replace(/\r\n/g, '\n')
      let fine: number
      while ((fine = resto.indexOf('\n\n')) >= 0) {
        const e = evento(resto.slice(0, fine))
        resto = resto.slice(fine + 2)
        if (e) yield e
      }
      if (done) break
    }
    const ultimo = resto.trim() ? evento(resto) : null
    if (ultimo) yield ultimo
  } finally {
    await lettore.cancel().catch(() => {})
  }
}

export async function* inviaMessaggio(testo: string): AsyncGenerator<EventoChat> {
  const r = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messaggio: testo }),
  })
  if (!r.ok) {
    if (r.status === 401) allaSessioneScaduta?.()
    let messaggio = `errore ${r.status}`
    try {
      const corpo = await r.json()
      if (corpo && typeof corpo.errore === 'string') messaggio = corpo.errore
    } catch {
      // corpo non JSON
    }
    throw new ErroreApi(r.status, messaggio)
  }
  yield* leggiFlusso(r)
}

/** Chiede al server di fermare la risposta in corso. Il 404 («nessuna risposta in corso») non è un errore: il turno può essere appena finito. */
export async function ferma(): Promise<void> {
  try {
    await chiama<{ fermato: boolean }>('/api/chat/ferma', { method: 'POST' })
  } catch (e) {
    if (e instanceof ErroreApi && e.stato === 404) return
    throw e
  }
}
