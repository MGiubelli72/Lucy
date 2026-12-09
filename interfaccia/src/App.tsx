import { useEffect, useState } from 'react'
import { carica, configurazione, ErroreApi, esci as esciDalServer, ferma, inviaMessaggio, io, scegliOperatore, type Configurazione, type Operatore, type Rifiutato } from './api'
import { useCoda } from './coda'
import { dividi, type Filtro } from './colonne'
import { Chat, type AvvisoCaricamento } from './componenti/Chat'
import { ColonnaDestra } from './componenti/ColonnaDestra'
import { DaGestire } from './componenti/DaGestire'
import { SceltaOperatore } from './componenti/SceltaOperatore'
import { Testata } from './componenti/Testata'
import { ZonaTrascinamento } from './componenti/ZonaTrascinamento'
import type { Elemento } from './trascina'

function Pagina({ config, operatore, esci }: {
  config: Configurazione
  operatore: Operatore
  esci: () => void
}) {
  const { file, consegne, collegato } = useCoda()
  const [avviso, setAvviso] = useState<AvvisoCaricamento | null>(null)
  const [inCaricamento, setInCaricamento] = useState(0)
  const [filtro, setFiltro] = useState<Filtro>('miei')
  const colonne = dividi(file, filtro, operatore.id, new Date())
  // l'ultima consegna dell'operatore: quella su cui lavora Lucy (stessa regola del server)
  const sue = consegne.filter((k) => k.operatore === operatore.id)
  const consegnaAttiva = sue.reduce<(typeof sue)[number] | null>((a, k) => (a === null || k.creata >= a.creata ? k : a), null)

  const segnala = (r: string[]) => setAvviso((a) => ({ id: (a?.id ?? 0) + 1, righe: r }))
  const caricaElementi = (elementi: Elemento[]) => {
    const righe = (r: Rifiutato[]) => r.map((x) => `${x.nome}: ${x.motivo}`)
    setInCaricamento((n) => n + elementi.length)
    carica(elementi)
      .then((esito) => {
        if (esito.rifiutati.length) segnala(['Alcuni file non sono stati caricati:', ...righe(esito.rifiutati)])
      })
      .catch((e) => {
        const r = e instanceof ErroreApi ? [e.message, ...righe(e.rifiutati)] : ['Non riesco a caricare i file.']
        segnala(r)
      })
      .finally(() => setInCaricamento((n) => n - elementi.length))
  }

  return (
    <ZonaTrascinamento onElementi={caricaElementi}
      onErrore={() => segnala(['Non riesco a leggere i file trascinati. Riprova, oppure usa il pulsante «Carica file».'])}>
      <Testata
        config={config}
        operatore={operatore}
        filtro={filtro}
        conteggi={colonne.conteggi}
        onFiltro={setFiltro}
        onEsci={esci}
      />
      {!collegato && (
        <div className="collegamento" role="status">
          Collegamento perso, riprovo…
        </div>
      )}
      <main className="colonne">
        <Chat
          nomeAssistente={config.nome_assistente}
          consegna={consegnaAttiva}
          avviso={avviso}
          inCaricamento={inCaricamento}
          invia={inviaMessaggio}
          ferma={ferma}
          confermaSecondi={config.conferma_secondi}
          onFile={(fs) => caricaElementi(fs.map((f) => ({ file: f, percorso: f.name })))}
        />
        <DaGestire file={colonne.daGestire} filtro={filtro} />
        <ColonnaDestra
          inElaborazione={colonne.inElaborazione}
          pronti={colonne.prontiOggi}
          prontiTotale={colonne.prontiOggiTotale}
          operatori={config.operatori}
        />
      </main>
    </ZonaTrascinamento>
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

  // Quando la finestra torna in primo piano si rilegge chi è l'operatore del cookie (un'altra finestra
  // dello stesso browser può averlo cambiato o aver fatto «Esci»): si allinea la pagina.
  useEffect(() => {
    const rileggi = () => {
      if (document.visibilityState === 'hidden') return
      io()
        .then((o) => setOperatore((corrente) => {
          if (corrente === undefined) return corrente // ancora in caricamento
          if (o === null) return null
          return corrente !== null && corrente.id === o.id ? corrente : o
        }))
        .catch(() => {}) // server irraggiungibile: ci pensa il banner del collegamento
    }
    document.addEventListener('visibilitychange', rileggi)
    window.addEventListener('focus', rileggi)
    return () => {
      document.removeEventListener('visibilitychange', rileggi)
      window.removeEventListener('focus', rileggi)
    }
  }, [])

  const scegli = (id: string) => {
    scegliOperatore(id)
      .then(setOperatore)
      .catch(() => setErrore("Non riesco a salvare la scelta dell'operatore."))
  }

  const esci = () => {
    esciDalServer()
      .then(() => setOperatore(null))
      .catch(() => setErrore("Non riesco a uscire: riprova."))
  }

  if (errore) return <p className="messaggio-pagina" role="alert">{errore}</p>
  if (!config || operatore === undefined) return <p className="messaggio-pagina">Caricamento…</p>
  if (operatore === null) return <SceltaOperatore config={config} onScelta={scegli} />
  return <Pagina key={operatore.id} config={config} operatore={operatore} esci={esci} />
}
