import { useEffect, useState } from 'react'
import { configurazione, io, scegliOperatore, type Configurazione, type Operatore } from './api'
import { useCoda } from './coda'
import { dividi, type Filtro } from './colonne'
import { ColonnaDestra } from './componenti/ColonnaDestra'
import { DaGestire } from './componenti/DaGestire'
import { SceltaOperatore } from './componenti/SceltaOperatore'
import { Testata } from './componenti/Testata'

function Pagina({ config, operatore, cambia }: {
  config: Configurazione
  operatore: Operatore
  cambia: (id: string) => void
}) {
  const { file, collegato } = useCoda()
  const [filtro, setFiltro] = useState<Filtro>('miei')
  const colonne = dividi(file, filtro, operatore.id, new Date())

  return (
    <div className="pagina">
      <Testata
        config={config}
        operatore={operatore}
        filtro={filtro}
        conteggi={colonne.conteggi}
        onFiltro={setFiltro}
        onCambiaOperatore={cambia}
      />
      {!collegato && (
        <div className="collegamento" role="status">
          Collegamento perso, riprovo…
        </div>
      )}
      <main className="colonne">
        <section className="chat" aria-label={`Chat con ${config.nome_assistente}`}>
          <h2 className="titolo-riquadro">Chat con {config.nome_assistente}</h2>
        </section>
        <DaGestire file={colonne.daGestire} filtro={filtro} />
        <ColonnaDestra
          inElaborazione={colonne.inElaborazione}
          pronti={colonne.prontiOggi}
          prontiTotale={colonne.prontiOggiTotale}
          operatori={config.operatori}
        />
      </main>
    </div>
  )
}

export default function App() {
  const [config, setConfig] = useState<Configurazione | null>(null)
  const [operatore, setOperatore] = useState<Operatore | null | undefined>(undefined)
  const [errore, setErrore] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([configurazione(), io()])
      .then(([c, o]) => {
        setConfig(c)
        setOperatore(o)
        document.title = c.nome_soluzione
      })
      .catch(() => setErrore('Non riesco a collegarmi al server.'))
  }, [])

  const scegli = (id: string) => {
    scegliOperatore(id)
      .then(setOperatore)
      .catch(() => setErrore("Non riesco a salvare la scelta dell'operatore."))
  }

  if (errore) return <p className="messaggio-pagina" role="alert">{errore}</p>
  if (!config || operatore === undefined) return <p className="messaggio-pagina">Caricamento…</p>
  if (operatore === null) return <SceltaOperatore config={config} onScelta={scegli} />
  return <Pagina config={config} operatore={operatore} cambia={scegli} />
}
