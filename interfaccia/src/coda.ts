import { useEffect, useState } from 'react'
import { coda as caricaCoda, type Consegna, type FileCoda } from './api'

const RIPROVA_MS = 3000

interface EventoCoda {
  tipo: 'consegna' | 'file'
  dati: FileCoda | Consegna
}

function sostituisci<T extends { id: string }>(elenco: T[], nuovo: T): T[] {
  return elenco.some((x) => x.id === nuovo.id) ? elenco.map((x) => (x.id === nuovo.id ? nuovo : x)) : [...elenco, nuovo]
}

/**
 * Coda in diretta: carica /api/coda, poi segue /api/eventi (SSE, evento «coda»).
 * Al ricollegamento automatico il browser manda Last-Event-ID da solo; se il browser rinuncia
 * (risposta non valida) si riapre il flusso dall'ultimo evento visto.
 */
export function useCoda(): { file: FileCoda[]; consegne: Consegna[]; collegato: boolean } {
  const [file, setFile] = useState<FileCoda[]>([])
  const [consegne, setConsegne] = useState<Consegna[]>([])
  // vero finché un tentativo non fallisce: il banner non deve lampeggiare all'avvio
  const [collegato, setCollegato] = useState(true)

  useEffect(() => {
    let chiuso = false
    let flusso: EventSource | null = null
    let timer: ReturnType<typeof setTimeout> | undefined
    let ultimo = 0

    const apri = () => {
      flusso = new EventSource(`/api/eventi?dopo=${ultimo}`)
      flusso.onopen = () => setCollegato(true)
      flusso.onerror = () => {
        setCollegato(false)
        if (flusso && flusso.readyState === EventSource.CLOSED && !chiuso) {
          flusso.close()
          timer = setTimeout(avvia, RIPROVA_MS)
        }
      }
      flusso.addEventListener('coda', (e) => {
        const m = e as MessageEvent<string>
        const id = Number(m.lastEventId)
        if (Number.isFinite(id) && id > ultimo) ultimo = id
        let ev: EventoCoda
        try {
          ev = JSON.parse(m.data) as EventoCoda
        } catch {
          return // evento illeggibile: si ignora, il prossimo ricollegamento lo recupera
        }
        if (ev.tipo === 'file') setFile((v) => sostituisci(v, ev.dati as FileCoda))
        else if (ev.tipo === 'consegna') setConsegne((v) => sostituisci(v, ev.dati as Consegna))
      })
      // il server conosce meno eventi di quelli già visti (dati azzerati): si riparte da zero
      flusso.addEventListener('riparti', () => {
        flusso?.close()
        ultimo = 0
        void avvia()
      })
    }

    const avvia = async () => {
      try {
        const stato = await caricaCoda()
        if (chiuso) return
        setFile(stato.file)
        setConsegne(stato.consegne)
        ultimo = Math.max(ultimo, stato.ultimo_evento)
        apri()
      } catch {
        if (chiuso) return
        setCollegato(false)
        timer = setTimeout(avvia, RIPROVA_MS)
      }
    }

    void avvia()
    return () => {
      chiuso = true
      clearTimeout(timer)
      flusso?.close()
    }
  }, [])

  return { file, consegne, collegato }
}
