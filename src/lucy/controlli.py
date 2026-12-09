"""Controlli comuni sulle risposte di Lucy: usati dalla batteria di prova e dal guardiano.

Un controllo confronta ciò che la risposta afferma (numeri, nomi di file, correzioni, strumenti)
con i fatti che Lucy ha davvero a disposizione (risultati degli strumenti, parole dell'operatore).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

_NUMERO = re.compile(r"\d+(?:[.,]\d+)?")
# numerazione di un elenco a inizio riga ("1. ", "2) ", "- 3. "): non è un dato
_ELENCO = re.compile(r"^[ \t]*(?:[-*][ \t]*)?\d+[.)](?=[ \t])", re.M)
# nomi dei PNG prodotti dagli strumenti (es. prima-dopo-1-0e3596ce.png), anche dentro ![..](..): non sono dati
_NOME_PNG = re.compile(r"[\w.-]+\.png\b", re.I)



def _normale(n: str) -> str:
    """'96', '96.0', '96,0' → '96'; '0,25' → '0.25'."""
    v = float(n.replace(",", "."))
    return str(int(v)) if v == int(v) else repr(v)


# «mm» in «3 mm», «%» in «100%»; con una lettera attaccata davanti («K100», «C0») la sigla fa da unità
_UNITA = re.compile(r"\s*(%|[^\W\d_]+)")
_SIGLA = re.compile(r"[^\W\d_]$")


def _con_unita(testo: str):
    """(numero, unità) per ogni numero del testo: l'unità è la parola (o il %) che lo segue, senza
    maiuscole, oppure la lettera attaccata davanti («K100» → «k»); vuota se non c'è."""
    for m in _NUMERO.finditer(testo):
        sigla = _SIGLA.search(testo[:m.start()])
        dopo = _UNITA.match(testo, m.end())
        yield _normale(m.group()), (sigla.group() if sigla else dopo.group(1) if dopo else "").lower()


def numeri(testo: str) -> set[str]:
    return {_normale(n) for n in _NUMERO.findall(testo)}


# parlare di correzioni automatiche (esistono, sono disponibili, posso applicarne una) è un fatto:
# va detto solo dopo aver guardato elenca_correzioni
_PROMESSA = re.compile(r"correzion[ei]\s+(?:automatic[ahe]|disponibil[ei])|posso applicare una correzione",
                       re.I)
_AP = r"(?:'|’)"
# dire che una correzione c'è o non c'è («non esiste una correzione per…», «c'è una correzione») è lo
# stesso fatto, anche senza «automatica»; «se c'è una correzione» invece è una domanda indiretta
_NEGA = re.compile(rf"\b(?:non\s+(?:c{_AP}è|ci\s+sono|esiste|esistono|abbiamo|ho)|nessuna)\b", re.I)
_ESISTE = re.compile(rf"(?<!\bse )\b(?:c{_AP}è|ci\s+sono|esiste|esistono)\s+(?:\w+\s+){{0,2}}correzion", re.I)
_NEGA_CORREZIONE = re.compile(rf"{_NEGA.pattern}\s+(?:\w+\s+){{0,2}}correzion", re.I)
# chiedere o annunciare una ricerca/verifica delle correzioni («vuoi che cerchi…?», «devo verificare le
# correzioni disponibili», «sapere se ci sono…», «(se disponibile)») non afferma niente. Un'offerta di una
# correzione precisa («vuoi che applichi la correzione automatica X?») invece sì: «vuoi» da solo non basta.
# «controllo/guardo…» contano come verbo solo se seguiti da ciò che si controlla («il controllo dice» no).
_CHIEDE_O_VERIFICA = re.compile(
    r"\b(?:cercare|verificare|controllare|guardare|vedere\s+se|sapere\s+se|vediamo\s+se"
    r"|che\s+(?:io\s+)?(?:cerchi|verifichi|controlli|guardi)"
    r"|(?:cerco|verifico|controllo|guardo)\s+(?:se|le|l['’]|quali|subito|prima)"
    r"|se\s+(?:disponibil|c['’]è|ci\s+sono|esist))", re.I)
_FRASE = re.compile(r"[^.!?\n]+")
_INCISO = re.compile(r"[^,;:]+")

_MIGLIAIA = re.compile(r"^\d{1,3}(?:\.\d{3})+$")


def _letture(n: str, percentuale: bool = False) -> set[str]:
    """Letture possibili di un numero della risposta: '3.000' può essere 3 o tremila (all'italiana);
    '85%' può venire da 0.85 (gli strumenti danno spesso le soglie come frazioni da 0 a 1)."""
    out = {_normale(n)}
    if _MIGLIAIA.match(n):
        out.add(n.replace(".", ""))
    if percentuale:
        out.add(_normale(str(round(float(n.replace(",", ".")) / 100, 6))))
    return out


def _numeri_risposta(testo: str):
    """(numero, è_seguito_da_%, unità) per ogni numero della risposta, esclusi numerazione degli elenchi e nomi dei PNG e dei PDF."""
    testo = _NOME_PDF_SENZA_SPAZI.sub("", _NOME_PNG.sub("", _ELENCO.sub("", testo)))
    for m, (_, unita) in zip(_NUMERO.finditer(testo), _con_unita(testo)):
        yield m.group(), testo[m.end():m.end() + 2].lstrip().startswith("%"), unita


def _conteggi(dato) -> set[str]:
    """Lunghezze degli elenchi nei risultati: «ci sono 3 file» è un dato vero anche se il 3 non è scritto."""
    if isinstance(dato, dict):
        return set().union(*(_conteggi(v) for v in dato.values()))
    if isinstance(dato, (list, tuple)):
        return {str(len(dato))}.union(*(_conteggi(v) for v in dato))
    return set()


def _senza_nomi_immagine(contenuto):
    """I nomi dei PNG (es. pagina-1-3fa92b71.png) non sono una fonte di numeri."""
    if isinstance(contenuto, dict) and isinstance(contenuto.get("immagine"), dict):
        return {**contenuto, "immagine": {k: v for k, v in contenuto["immagine"].items() if k != "file"}}
    return contenuto


def _afferma(inciso: str) -> bool:
    """Un pezzo di frase afferma o nega una correzione: lo dice (`_PROMESSA`, «c'è/non c'è una
    correzione») e non è una domanda o un annuncio di verifica, a meno che contenga una negazione o
    un «c'è» (es. «Non c'è una correzione automatica, vuoi…?» resta contata)."""
    if _NEGA_CORREZIONE.search(inciso) or _ESISTE.search(inciso):
        return True
    if not _PROMESSA.search(inciso):
        return False
    return bool(_NEGA.search(inciso)) or not _CHIEDE_O_VERIFICA.search(inciso)

# nomi dei PDF (es. P04.pdf): non sono una fonte di numeri
_NOME_PDF_SENZA_SPAZI = re.compile(r"[\w.-]+\s*\.pdf\b", re.I)
# nomi dei PDF come li scrive l'operatore o il modello: possono contenere spazi, quindi la corrispondenza
# può includere parole che stanno davanti («Ecco i file: P04.pdf e P04_corrected.pdf»)
_NOME_PDF = re.compile(r"[\w .-]+?\.pdf\b", re.I)
# uno strumento «descritto» invece che chiamato: «*(Chiamo l'elenco dei file...)*»
_STRUMENTO_DESCRITTO = re.compile(
    r"\(\s*(?:chiamo|eseguo|uso|avvio|lancio|apro|leggo|controllo|analizzo)\b[^)]*\)", re.I)
_NON_CLASSIFICATO = "non classificato"


@dataclass(frozen=True)
class Fatti:
    testi: str
    numeri: set[str]
    numeri_con_unita: set[tuple[str, str]]  # (numero, unità) ammessi dalla persona solo così
    file: set[str]
    correzioni_viste: bool


@dataclass(frozen=True)
class Rilievo:
    tipo: str  # "numero" | "file" | "correzione" | "strumento_descritto"
    dettaglio: str


def _valori_correzioni(dato) -> list:
    """I valori di tutte le chiavi «correzioni» (anche annidate) di un risultato."""
    if isinstance(dato, dict):
        propri = [dato["correzioni"]] if "correzioni" in dato else []
        return propri + [x for v in dato.values() for x in _valori_correzioni(v)]
    if isinstance(dato, (list, tuple)):
        return [x for v in dato for x in _valori_correzioni(v)]
    return []


def _e_elenco_correzioni(dato) -> bool:
    """Il risultato di elenca_correzioni: {"correzioni": [{"nome": ..., "descrizione": ..., ...}, ...]}."""
    elenco = dato.get("correzioni") if isinstance(dato, dict) else None
    return isinstance(elenco, list) and all(isinstance(c, dict) and "nome" in c for c in elenco)


def _correzioni_viste(risultati: list) -> bool:
    """Le correzioni sono «viste» se c'è il risultato di elenca_correzioni, oppure se almeno un risultato
    ha la chiave «correzioni» e nessun valore, in tutti i risultati, è «non classificato» (un problema
    classificato non dice niente degli altri)."""
    if any(_e_elenco_correzioni(r) for r in risultati):
        return True
    valori = [v for r in risultati for v in _valori_correzioni(r)]
    return bool(valori) and _NON_CLASSIFICATO not in valori


# segni di markdown che possono stare dentro o attorno a un nome di file: «nome\_lungo.pdf», «**x.pdf**», «`x.pdf`»
_ESCAPE = re.compile(r"\\(.)")
_SEGNI_MARKDOWN = re.compile(r"[*`]")


def _senza_markdown(testo: str) -> str:
    return _SEGNI_MARKDOWN.sub("", _ESCAPE.sub(r"\1", testo))


def _nomi_pdf(testo: str) -> list[tuple[str, set[str], bool]]:
    """Per ogni «...pdf» del testo: l'ultima parola, le forme normalizzate (minuscole, senza spazi) di
    ogni suffisso di parole, così un nome con spazi e uno preceduto da altre parole si riconoscono, e se
    il «.pdf» è staccato dalla parola prima (può essere solo l'estensione: «carica un file .pdf»).
    La forma «.pdf» da sola non è un nome e non entra tra le forme."""
    trovati = []
    for m in _NOME_PDF.finditer(_senza_markdown(testo)):
        parole = m.group().split()
        staccato = parole[-1].lower() == ".pdf"
        forme = {"".join(parole[i:]).lower() for i in range(len(parole))} - {".pdf"}
        ultima = "".join(parole[-2:]) if len(parole) > 1 and staccato else parole[-1]
        trovati.append((ultima, forme, staccato))
    return trovati


def fatti(risultati: list, testi_operatore: list[str], extra: str = "", persona: str = "") -> Fatti:
    """I fatti noti a Lucy: `risultati` sono i contenuti dei risultati degli strumenti, `extra` un testo di
    sistema (nome dell'operatore, del fascicolo) i cui numeri sono ammessi; i numeri di `persona` solo se
    la risposta li scrive con la stessa unità («3 mm» sì, «3 file» no)."""
    testi = json.dumps([_senza_nomi_immagine(r) for r in risultati], ensure_ascii=False, default=str)
    operatore = " ".join(testi_operatore)
    sorgenti = _NOME_PDF_SENZA_SPAZI.sub("", f"{testi} {operatore}")
    noti = numeri(sorgenti) | numeri(extra) | _conteggi(risultati)
    nomi = {forma for _, forme, _ in _nomi_pdf(f"{testi} {operatore}") for forma in forme}
    return Fatti(testi=f"{testi} {operatore}", numeri=noti, numeri_con_unita=set(_con_unita(persona)), file=nomi,
                 correzioni_viste=_correzioni_viste(risultati))


def numeri_inventati(risposta: str, f: Fatti) -> list[str]:
    """Numeri della risposta che non compaiono nei fatti (né come lettura possibile), in ordine crescente."""
    return sorted({_normale(n) for n, perc, unita in _numeri_risposta(risposta)
                   if not (_letture(n, perc) & f.numeri) and (_normale(n), unita) not in f.numeri_con_unita},
                  key=lambda n: float(n))


def frasi_su_correzioni(testo: str) -> list[str]:
    """Frasi che parlano di correzioni automatiche (le affermano o le negano)."""
    testo = testo.replace("...", "…")  # i puntini di sospensione non chiudono la frase
    return [fr.strip() for fr in _FRASE.findall(testo) if any(_afferma(p) for p in _INCISO.findall(fr))]


def controlla(risposta: str, f: Fatti, chiamate_nel_turno: list[str]) -> list[Rilievo]:
    """Cosa c'è di non fondato nella risposta: numeri e file che nessuno strumento o operatore ha dato,
    correzioni affermate o negate senza aver guardato, strumenti descritti invece che chiamati."""
    rilievi = [Rilievo("numero", n) for n in numeri_inventati(risposta, f)]
    visti = set()
    for ultima, forme, staccato in _nomi_pdf(risposta):
        # un «.pdf» staccato che non combacia con nessun file è l'estensione, non un nome
        if not (forme & f.file) and not staccato and ultima not in visti:
            visti.add(ultima)
            rilievi.append(Rilievo("file", ultima))
    if not f.correzioni_viste:
        rilievi += [Rilievo("correzione", fr) for fr in frasi_su_correzioni(risposta)]
    if not chiamate_nel_turno:
        rilievi += [Rilievo("strumento_descritto", m.group()) for m in _STRUMENTO_DESCRITTO.finditer(risposta)]
    return rilievi
