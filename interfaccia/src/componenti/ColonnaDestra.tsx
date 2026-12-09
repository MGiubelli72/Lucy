import { ETICHETTE_STATO } from '../testi'
import { urlScarica, type FileCoda, type Operatore } from '../api'

interface Props {
  inElaborazione: FileCoda[]
  pronti: FileCoda[]
  prontiTotale: number
  operatori: Operatore[]
}

const ora = (iso: string) =>
  new Date(iso).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })

export function ColonnaDestra({ inElaborazione, pronti, prontiTotale, operatori }: Props) {
  const sigla = (id: string) => operatori.find((o) => o.id === id)?.sigla ?? '?'
  return (
    <aside className="flusso" aria-label="Flusso dei file">
      <h2 className="titolo-riquadro">In elaborazione · {inElaborazione.length}</h2>
      <ul className="elenco-flusso">
        {inElaborazione.map((f) => (
          <li key={f.id} className="in-corso">
            <div className="in-corso-testo">
              <div className="nome-file" title={f.nome}>{f.nome}</div>
              {/* barra indeterminata: non si sa quanto manca (§7.2) */}
              <div className="barra" role="progressbar" aria-label={`Elaborazione di ${f.nome}`}>
                <div className="barra-corsa" />
              </div>
            </div>
            <span className="sigla" title={sigla(f.responsabile)}>{sigla(f.responsabile)}</span>
          </li>
        ))}
      </ul>
      <div className="intestazione-pronti">
        <h2>Pronti oggi · {prontiTotale}</h2>
        <span className="sottotitolo">ultimi 6</span>
      </div>
      <ul className="elenco-pronti">
        {pronti.map((f) => (
          <li key={f.id}>
            {f.stato === 'in_produzione' ? (
              <span className="stato-produzione" aria-label={ETICHETTE_STATO.in_produzione}>{ETICHETTE_STATO.in_produzione}</span>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1C7A3E" strokeWidth="2.6"
                role="img" aria-label={ETICHETTE_STATO.pronto}><path d="M5 12l4 4 10-10" /></svg>
            )}
            <span className="nome-file" title={f.nome}>{f.nome}</span>
            <span className="meta">{sigla(f.responsabile)} · {ora(f.aggiornato)}</span>
            <a className="scarica" href={urlScarica(f.id)} download={f.nome} aria-label={`Scarica ${f.nome}`}>Scarica</a>
          </li>
        ))}
      </ul>
    </aside>
  )
}
