import type { ReactNode } from 'react'

// Markdown minimo scritto a mano: **grassetto**, titoli («# …») in grassetto ed elenchi puntati («- », «* »)
// o numerati («1. »). Produce elementi React,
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
  let numerato = false
  const chiudiParagrafo = () => {
    if (paragrafo.length) {
      blocchi.push(<p key={blocchi.length}>{paragrafo.flatMap((r, i) => (i ? [<br key={`b${i}`} />, ...inline(r, `r${i}`)] : inline(r, `r${i}`)))}</p>)
      paragrafo = []
    }
  }
  const chiudiElenco = () => {
    if (elenco.length) {
      const voci = elenco.map((v, i) => <li key={i}>{inline(v, `v${i}`)}</li>)
      blocchi.push(numerato ? <ol key={blocchi.length}>{voci}</ol> : <ul key={blocchi.length}>{voci}</ul>)
      elenco = []
    }
  }
  for (const riga of testo.split('\n')) {
    const puntata = /^\s*[-*] +(.*)$/.exec(riga)
    const numero = /^\s*\d+[.)] +(.*)$/.exec(riga)
    const titolo = /^\s{0,3}#{1,6} +(.*?)\s*#*\s*$/.exec(riga)
    const voce = puntata ?? numero
    if (voce) {
      chiudiParagrafo()
      if (elenco.length && numerato !== (numero !== null)) chiudiElenco()
      numerato = numero !== null
      elenco.push(voce[1])
    } else if (titolo) {
      chiudiParagrafo()
      chiudiElenco()
      blocchi.push(<p key={blocchi.length} className="titolo-markdown"><strong>{inline(titolo[1], 't')}</strong></p>)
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
