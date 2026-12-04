import type { ReactNode } from 'react'

// Markdown minimo scritto a mano: **grassetto** ed elenchi con «- » o «* ». Produce elementi React,
// mai HTML grezzo (il testo del modello non viene mai interpretato come HTML).

function inline(testo: string, p: string): ReactNode[] {
  return testo.split(/(\*\*[^*]+\*\*)/g).map((parte, i) =>
    parte.startsWith('**') && parte.endsWith('**') && parte.length > 4
      ? <strong key={`${p}-${i}`}>{parte.slice(2, -2)}</strong>
      : parte,
  )
}

export function Markdown({ testo }: { testo: string }) {
  const blocchi: ReactNode[] = []
  let paragrafo: string[] = []
  let elenco: string[] = []
  const chiudiParagrafo = () => {
    if (paragrafo.length) {
      blocchi.push(<p key={blocchi.length}>{paragrafo.flatMap((r, i) => (i ? [<br key={`b${i}`} />, ...inline(r, `r${i}`)] : inline(r, `r${i}`)))}</p>)
      paragrafo = []
    }
  }
  const chiudiElenco = () => {
    if (elenco.length) {
      blocchi.push(<ul key={blocchi.length}>{elenco.map((v, i) => <li key={i}>{inline(v, `v${i}`)}</li>)}</ul>)
      elenco = []
    }
  }
  for (const riga of testo.split('\n')) {
    const voce = /^\s*[-*] +(.*)$/.exec(riga)
    if (voce) {
      chiudiParagrafo()
      elenco.push(voce[1])
    } else if (riga.trim() === '') {
      chiudiParagrafo()
      chiudiElenco()
    } else {
      chiudiElenco()
      paragrafo.push(riga)
    }
  }
  chiudiParagrafo()
  chiudiElenco()
  return <>{blocchi}</>
}
