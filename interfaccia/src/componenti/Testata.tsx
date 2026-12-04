import { useState } from 'react'
import type { Configurazione, Operatore } from '../api'
import type { Filtro } from '../colonne'

interface Props {
  config: Configurazione
  operatore: Operatore
  filtro: Filtro
  conteggi: { miei: number; tutti: number }
  onFiltro: (f: Filtro) => void
  onCambiaOperatore: (id: string) => void
}

export function Testata({ config, operatore, filtro, conteggi, onFiltro, onCambiaOperatore }: Props) {
  const [menuAperto, setMenuAperto] = useState(false)
  return (
    <header className="testata">
      <div className="logo" aria-hidden="true">G</div>
      <span className="nome-soluzione">{config.nome_soluzione}</span>
      <span className="invito">Trascina file in qualunque punto della pagina</span>

      <div className="filtro" role="group" aria-label="Quali lavori vedere">
        <button type="button" aria-pressed={filtro === 'miei'} aria-label={`I miei, ${conteggi.miei} da gestire`}
          onClick={() => onFiltro('miei')}>
          I miei <span className="conteggio">{conteggi.miei}</span>
        </button>
        <button type="button" aria-pressed={filtro === 'tutti'} aria-label={`Tutti, ${conteggi.tutti} da gestire`}
          onClick={() => onFiltro('tutti')}>
          Tutti <span className="conteggio">{conteggi.tutti}</span>
        </button>
      </div>

      <div className="operatore">
        <button type="button" className="chip-operatore" aria-haspopup="menu" aria-expanded={menuAperto}
          aria-label={`Operatore: ${operatore.nome}. Cambia operatore`} onClick={() => setMenuAperto((v) => !v)}>
          <span className="sigla">{operatore.sigla}</span>
          {operatore.nome}
        </button>
        {menuAperto && (
          <ul className="menu-operatori" role="menu" aria-label="Cambia operatore">
            {config.operatori.map((o) => (
              <li key={o.id} role="none">
                <button type="button" role="menuitem" aria-current={o.id === operatore.id}
                  onClick={() => { setMenuAperto(false); if (o.id !== operatore.id) onCambiaOperatore(o.id) }}>
                  <span className="sigla">{o.sigla}</span>
                  {o.nome}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </header>
  )
}
