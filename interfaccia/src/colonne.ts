import type { FileCoda, Voce } from './api'

export type Filtro = 'miei' | 'tutti'

export interface Colonne {
  daGestire: FileCoda[]
  inElaborazione: FileCoda[]
  prontiOggi: FileCoda[]
  prontiOggiTotale: number
  conteggi: { miei: number; tutti: number }
}

const GRAVITA: Record<Voce, number> = { errore_da_risolvere: 0, errore_tecnico: 1, serve_informazione: 2 }
const MAX_PRONTI = 6

const stessoGiorno = (a: Date, b: Date) =>
  a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()

const confronta = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0)

/** Divide la coda nelle tre colonne; i conteggi del filtro contano i file da gestire (§7.1). */
export function dividi(file: FileCoda[], filtro: Filtro, operatore: string, oggi: Date): Colonne {
  const visibile = (f: FileCoda) => filtro === 'tutti' || f.responsabile === operatore
  const daGestireTutti = file.filter((f) => f.stato === 'da_gestire')

  const daGestire = daGestireTutti
    .filter(visibile)
    .sort((a, b) => {
      const ga = a.voce ? GRAVITA[a.voce] : 99
      const gb = b.voce ? GRAVITA[b.voce] : 99
      return ga - gb || confronta(a.arrivo, b.arrivo)
    })

  const inElaborazione = file
    .filter((f) => (f.stato === 'in_arrivo' || f.stato === 'in_elaborazione') && visibile(f))
    .sort((a, b) => confronta(a.arrivo, b.arrivo))

  const pronti = file
    .filter(
      (f) =>
        (f.stato === 'pronto' || f.stato === 'in_produzione') &&
        visibile(f) &&
        stessoGiorno(new Date(f.aggiornato), oggi),
    )
    .sort((a, b) => confronta(b.aggiornato, a.aggiornato))

  return {
    daGestire,
    inElaborazione,
    prontiOggi: pronti.slice(0, MAX_PRONTI),
    prontiOggiTotale: pronti.length,
    conteggi: {
      miei: daGestireTutti.filter((f) => f.responsabile === operatore).length,
      tutti: daGestireTutti.length,
    },
  }
}
