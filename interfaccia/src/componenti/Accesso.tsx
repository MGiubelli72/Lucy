import { useState, type FormEvent } from 'react'
import { accedi, ErroreApi, type Configurazione, type Operatore } from '../api'

export function Accesso({ config, onEntrato, avviso }: {
  config: Configurazione
  onEntrato: (o: Operatore) => void
  avviso?: string | null
}) {
  const [nome, setNome] = useState('')
  const [password, setPassword] = useState('')
  const [errore, setErrore] = useState<string | null>(null)
  const [inCorso, setInCorso] = useState(false)

  const invia = (e: FormEvent) => {
    e.preventDefault()
    if (inCorso) return
    setInCorso(true)
    setErrore(null)
    accedi(nome.trim(), password)
      .then(onEntrato)
      .catch((x) => setErrore(x instanceof ErroreApi ? x.message : 'Non riesco a collegarmi al server.'))
      .finally(() => setInCorso(false))
  }

  return (
    <main className="accesso">
      <div className="logo grande" aria-hidden="true">G</div>
      <h1>{config.nome_soluzione}</h1>
      {avviso && <p role="status">{avviso}</p>}
      <form onSubmit={invia}>
        <label>
          Nome utente
          <input type="text" autoComplete="username" autoCapitalize="none" spellCheck={false} required
            value={nome} onChange={(e) => setNome(e.target.value)} />
        </label>
        <label>
          Password
          <input type="password" autoComplete="current-password" required
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {errore && <p className="errore-accesso" role="alert">{errore}</p>}
        <button type="submit" disabled={inCorso}>Entra</button>
      </form>
    </main>
  )
}
