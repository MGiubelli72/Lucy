// Parole degli stati e delle voci: elenco unico (A21), identico in pagina, chat e codice dei testi.
import type { Stato, Voce } from './api'

export const ETICHETTE_STATO: Record<Stato, string> = {
  in_arrivo: 'In arrivo',
  in_elaborazione: 'In elaborazione',
  da_gestire: 'Da gestire',
  pronto: 'Pronto',
  in_produzione: 'In produzione',
}

export const ETICHETTE_VOCE: Record<Voce, string> = {
  errore_da_risolvere: 'Errore da risolvere',
  serve_informazione: "Serve un'informazione",
  errore_tecnico: 'Errore tecnico',
}
