import { useRef, useState, type DragEvent, type ReactNode } from 'react'
import { leggiTrascinamento, type Elemento } from '../trascina'

const contieneFile = (e: DragEvent) => Array.from(e.dataTransfer?.types ?? []).includes('Files')

/** Copre tutta la pagina: si evidenzia durante il trascinamento e consegna i file rilasciati. */
export function ZonaTrascinamento({ onElementi, onErrore, children }: {
  onElementi: (e: Elemento[]) => void
  onErrore: () => void
  children: ReactNode
}) {
  const [sopra, setSopra] = useState(false)
  const profondita = useRef(0) // dragenter/dragleave scattano anche sui figli

  return (
    <div
      className="pagina"
      onDragEnter={(e) => {
        if (!contieneFile(e)) return
        e.preventDefault()
        profondita.current += 1
        setSopra(true)
      }}
      onDragOver={(e) => {
        if (contieneFile(e)) e.preventDefault()
      }}
      onDragLeave={(e) => {
        if (!contieneFile(e)) return
        profondita.current = Math.max(0, profondita.current - 1)
        if (profondita.current === 0) setSopra(false)
      }}
      onDrop={(e) => {
        if (!contieneFile(e)) return
        e.preventDefault()
        profondita.current = 0
        setSopra(false)
        // la lettura può fallire (file sparito, cartella illeggibile): l'operatore va avvisato
        void Promise.resolve()
          .then(() => leggiTrascinamento(e.dataTransfer))
          .then((el) => {
            if (el.length) onElementi(el)
          })
          .catch(onErrore)
      }}
    >
      {children}
      {sopra && (
        <div className="zona-rilascio" role="status">
          <p>Rilascia qui i file o la cartella</p>
        </div>
      )}
    </div>
  )
}
