// Lettura di ciò che l'operatore trascina sulla pagina: file sciolti e cartelle (anche annidate).

export interface Elemento {
  file: File
  percorso: string
}

interface EntryFile {
  isFile: true
  isDirectory: false
  name: string
  file(ok: (f: File) => void, errore?: (e: unknown) => void): void
}
interface EntryCartella {
  isFile: false
  isDirectory: true
  name: string
  createReader(): { readEntries(ok: (e: Entry[]) => void, errore?: (e: unknown) => void): void }
}
type Entry = EntryFile | EntryCartella

const leggiFile = (e: EntryFile) => new Promise<File>((ok, no) => e.file(ok, no))

/** Il browser dà le voci a blocchi (100): si richiama readEntries finché restituisce un elenco vuoto. */
async function voci(c: EntryCartella): Promise<Entry[]> {
  const lettore = c.createReader()
  const tutte: Entry[] = []
  for (;;) {
    const blocco = await new Promise<Entry[]>((ok, no) => lettore.readEntries(ok, no))
    if (blocco.length === 0) return tutte
    tutte.push(...blocco)
  }
}

async function percorri(entry: Entry, prefisso: string, fuori: Elemento[]): Promise<void> {
  const percorso = prefisso + entry.name
  if (entry.isFile) {
    fuori.push({ file: await leggiFile(entry), percorso })
  } else {
    for (const figlio of await voci(entry)) await percorri(figlio, `${percorso}/`, fuori)
  }
}

export async function leggiTrascinamento(dt: DataTransfer): Promise<Elemento[]> {
  // Le entry vanno prese subito, in modo sincrono: dopo il primo await il DataTransfer si svuota.
  const radici: Entry[] = []
  const sciolti: File[] = []
  const voceSenzaEntry = (f: File | null) => {
    if (f) sciolti.push(f)
  }
  if (dt.items && dt.items.length > 0) {
    for (const item of Array.from(dt.items)) {
      if (item.kind !== 'file') continue
      const entry = item.webkitGetAsEntry?.() as Entry | null | undefined
      if (entry) radici.push(entry)
      else voceSenzaEntry(item.getAsFile())
    }
  } else {
    for (const f of Array.from(dt.files ?? [])) voceSenzaEntry(f)
  }
  const risultato: Elemento[] = []
  for (const entry of radici) await percorri(entry, '', risultato)
  for (const f of sciolti) risultato.push({ file: f, percorso: f.name })
  return risultato
}
