import type { FileCoda } from '../api'
import { urlMiniatura } from '../api'
import { ETICHETTE_VOCE } from '../testi'

interface Props {
  file: FileCoda
  onRiprova: (id: string) => void
}

export function SchedaFile({ file, onRiprova }: Props) {
  const voce = file.voce
  return (
    <article className={`scheda${voce === 'errore_tecnico' ? ' tecnico' : ''}`}>
      <div className="scheda-riga">
        {voce && <span className={`etichetta ${voce}`}>{ETICHETTE_VOCE[voce]}</span>}
        <b className="scheda-nome">{file.nome}</b>
      </div>
      <div className="scheda-corpo">
        {file.miniatura && <img className="miniatura" src={urlMiniatura(file.id)} alt={`Anteprima di ${file.nome}`} />}
        <div className="scheda-testo">
          {file.motivo && <p className="motivo">{file.motivo}</p>}
        </div>
      </div>
      {voce === 'errore_tecnico' && (
        <div className="azioni">
          <button type="button" className="primario" onClick={() => onRiprova(file.id)}>Riprova</button>
        </div>
      )}
    </article>
  )
}
