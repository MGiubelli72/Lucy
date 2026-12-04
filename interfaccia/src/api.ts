// Tipi e chiamate verso il server della pagina (stessi campi dei to_dict() Python).

export type Stato = 'in_arrivo' | 'in_elaborazione' | 'da_gestire' | 'pronto' | 'in_produzione'
export type Voce = 'errore_da_risolvere' | 'serve_informazione' | 'errore_tecnico'

export interface Operatore {
  id: string
  nome: string
  sigla: string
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
  operatori: Operatore[]
  limite_mb: number
  limite_totale_mb: number
}

export interface StatoCoda {
  consegne: Consegna[]
  file: FileCoda[]
  ultimo_evento: number
}

export class ErroreApi extends Error {
  stato: number
  constructor(stato: number, messaggio: string) {
    super(messaggio)
    this.stato = stato
  }
}

async function chiama<T>(percorso: string, opzioni?: RequestInit): Promise<T> {
  const r = await fetch(percorso, opzioni)
  if (!r.ok) {
    let messaggio = `errore ${r.status}`
    try {
      const corpo = await r.json()
      if (corpo && typeof corpo.errore === 'string') messaggio = corpo.errore
    } catch {
      // corpo non JSON: resta il messaggio generico
    }
    throw new ErroreApi(r.status, messaggio)
  }
  return (await r.json()) as T
}

export const configurazione = () => chiama<Configurazione>('/api/configurazione')

/** L'operatore scelto (cookie), o null se non ne è ancora stato scelto uno. */
export async function io(): Promise<Operatore | null> {
  try {
    return (await chiama<{ operatore: Operatore }>('/api/io')).operatore
  } catch (e) {
    if (e instanceof ErroreApi && e.stato === 401) return null
    throw e
  }
}

export async function scegliOperatore(id: string): Promise<Operatore> {
  const r = await chiama<{ operatore: Operatore }>('/api/operatore', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id }),
  })
  return r.operatore
}

export const coda = () => chiama<StatoCoda>('/api/coda')

export async function riprova(id: string): Promise<FileCoda> {
  return (await chiama<{ file: FileCoda }>(`/api/file/${encodeURIComponent(id)}/riprova`, { method: 'POST' })).file
}

export const urlMiniatura = (id: string) => `/api/file/${encodeURIComponent(id)}/miniatura`
export const urlScarica = (id: string) => `/api/file/${encodeURIComponent(id)}/scarica`
