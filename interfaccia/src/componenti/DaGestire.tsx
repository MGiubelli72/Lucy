import { useState } from 'react'
import { riprova, type FileCoda } from '../api'
import type { Filtro } from '../colonne'
import { SchedaFile } from './SchedaFile'

export function DaGestire({ file, filtro }: { file: FileCoda[]; filtro: Filtro }) {
  const [errore, setErrore] = useState<string | null>(null)
  const riprovaFile = (id: string) => {
    setErrore(null)
    riprova(id).catch((e: Error) => setErrore(e.message))
  }
  return (
    <section className="da-gestire" aria-label="Da gestire">
      <div className="intestazione">
        <h2>Da gestire · {file.length}</h2>
        <span className="sottotitolo">{filtro === 'miei' ? 'I tuoi lavori' : 'Tutti i lavori'}</span>
      </div>
      {errore && <p className="errore" role="alert">{errore}</p>}
      {file.length === 0 && <p className="vuoto">Niente da gestire.</p>}
      {file.map((f) => <SchedaFile key={f.id} file={f} onRiprova={riprovaFile} />)}
    </section>
  )
}
