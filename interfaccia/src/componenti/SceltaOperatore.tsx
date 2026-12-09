import type { Configurazione } from '../api'

export function SceltaOperatore({ config, onScelta }: { config: Configurazione; onScelta: (id: string) => void }) {
  return (
    <main className="scelta-operatore">
      <div className="logo grande" aria-hidden="true">G</div>
      <h1>{config.nome_soluzione}</h1>
      <p>Chi sei?</p>
      <ul>
        {config.operatori.map((o) => (
          <li key={o.id}>
            <button type="button" onClick={() => onScelta(o.id)}>
              <span className="sigla">{o.sigla}</span>
              {o.nome}
            </button>
          </li>
        ))}
      </ul>
    </main>
  )
}
