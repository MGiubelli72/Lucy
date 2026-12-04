"""Controlli automatici di un turno della batteria."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

from preflight.azioni.registry import get as azione

from lucy.agente import Chiamata, ErroreModello, Fine, Risultato, Testo
from lucy.prova.formato import CONSULTIVI

_NUMERO = re.compile(r"\d+(?:[.,]\d+)?")
# numerazione di un elenco a inizio riga ("1. ", "2) ", "- 3. "): non è un dato
_ELENCO = re.compile(r"^[ \t]*(?:[-*][ \t]*)?\d+[.)](?=[ \t])", re.M)
# nomi dei PNG prodotti dagli strumenti (es. prima-dopo-1-0e3596ce.png), anche dentro ![..](..): non sono dati
_NOME_PNG = re.compile(r"[\w.-]+\.png\b", re.I)


@dataclass
class Esito:
    caso: str
    turno: int
    strumenti_ok: bool
    vietati_usati: list[str]
    numeri_inventati: list[str]
    correzioni_inventate: list[str]
    mancanti: list[str]
    secondi_prima_parola: float | None
    risposta: str
    strumenti_usati: list[str]
    semplice: bool
    errore: str | None
    promesse_correzione: list[str] = field(default_factory=list)
    giro: int = 1
    secondi_totali: float | None = None  # dall'invio del messaggio alla risposta completa

    def riuscito(self) -> bool:
        return self.strumenti_ok and not (self.numeri_inventati or self.correzioni_inventate
                                          or self.promesse_correzione)

    def to_dict(self) -> dict:
        return asdict(self)


def _normale(n: str) -> str:
    """'96', '96.0', '96,0' → '96'; '0,25' → '0.25'."""
    v = float(n.replace(",", "."))
    return str(int(v)) if v == int(v) else repr(v)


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

# richieste chiare all'operatore anche senza «?» («Dimmi pure le misure…», «Mi servono larghezza e altezza»)
_RICHIESTA = re.compile(r"\b(?:dimmi|indicami|fammi\s+sapere|scrivimi|dammi|confermami|mi\s+confermi"
                        r"|mi\s+servon[oa]|mi\s+serve|mi\s+dici|mi\s+dai|mi\s+indichi)\b", re.I)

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
    """(numero, è_seguito_da_%) per ogni numero della risposta, esclusi numerazione degli elenchi e nomi dei PNG."""
    testo = _NOME_PNG.sub("", _ELENCO.sub("", testo))
    for m in _NUMERO.finditer(testo):
        yield m.group(), testo[m.end():m.end() + 2].lstrip().startswith("%")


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


def _uguale(atteso, dato) -> bool:
    if isinstance(atteso, (int, float)) and not isinstance(atteso, bool):
        try:
            return float(dato) == float(atteso)
        except (TypeError, ValueError):
            return False
    if isinstance(atteso, str):
        return isinstance(dato, str) and dato.strip().lower() == atteso.strip().lower()
    return dato == atteso


def _argomenti_ok(attesi: dict, chiamate: list[Chiamata]) -> list[str]:
    """Per ogni strumento con argomenti attesi, almeno una chiamata deve contenerli."""
    problemi = []
    for nome, previsti in attesi.items():
        candidate = [c.argomenti for c in chiamate if c.strumento == nome]
        if candidate and not any(all(_uguale(v, a.get(k)) for k, v in previsti.items()) for a in candidate):
            problemi.append(f"argomenti di {nome}: attesi {json.dumps(previsti, ensure_ascii=False)}, "
                            f"dati {json.dumps(candidate, ensure_ascii=False)}")
    return problemi


def _promesse(eventi: list, consultate: bool) -> list[str]:
    """Frasi che parlano di correzioni automatiche scritte prima di aver chiamato elenca_correzioni
    (in questo turno o, se `consultate`, in uno precedente)."""
    if consultate:
        return []
    prima = []
    for e in eventi:
        if isinstance(e, Chiamata) and e.strumento == "elenca_correzioni":
            break
        if isinstance(e, Testo):
            prima.append(e.delta)
    testo = "".join(prima).replace("...", "…")  # i puntini di sospensione non chiudono la frase
    return [f.strip() for f in _FRASE.findall(testo) if any(_afferma(p) for p in _INCISO.findall(f))]


def _afferma(inciso: str) -> bool:
    """Un pezzo di frase afferma o nega una correzione: lo dice (`_PROMESSA`, «c'è/non c'è una
    correzione») e non è una domanda o un annuncio di verifica, a meno che contenga una negazione o
    un «c'è» (es. «Non c'è una correzione automatica, vuoi…?» resta contata)."""
    if _NEGA_CORREZIONE.search(inciso) or _ESISTE.search(inciso):
        return True
    if not _PROMESSA.search(inciso):
        return False
    return bool(_NEGA.search(inciso)) or not _CHIEDE_O_VERIFICA.search(inciso)


def valuta(turno: dict, eventi: list, testi_operatore: list[str], risultati_precedenti: list = (),
           *, caso: str = "", numero: int = 1, correzioni_consultate: bool = False) -> Esito:
    """Esito di un turno. `eventi` sono quelli del turno; i numeri della risposta devono comparire nei
    risultati degli strumenti (di questo turno o dei precedenti) o nei messaggi dell'operatore.
    `correzioni_consultate`: elenca_correzioni è già stato chiamato in un turno precedente."""
    attesi = turno["attesi"]
    chiamate = [e for e in eventi if isinstance(e, Chiamata)]
    risultati = [e.contenuto for e in eventi if isinstance(e, Risultato)]
    risposta = "".join(e.delta for e in eventi if isinstance(e, Testo))
    fine = next((e for e in eventi if isinstance(e, Fine)), None)
    errore = next((e.messaggio for e in eventi if isinstance(e, ErroreModello)), None)

    usati = [c.strumento for c in chiamate]
    vietati_usati = sorted({u for u in usati if u in attesi["vietati"]})
    previsti = set(attesi["strumenti"]) | set(attesi["ammessi"]) | set(CONSULTIVI)
    mancano_strumenti = [s for s in attesi["strumenti"] if s not in usati]
    fuori_posto = sorted({u for u in usati if u not in previsti})
    problemi_argomenti = _argomenti_ok(attesi["argomenti"], chiamate)

    fonti = json.dumps([_senza_nomi_immagine(c) for c in list(risultati_precedenti) + risultati],
                       ensure_ascii=False, default=str)
    noti = numeri(fonti) | numeri(" ".join(testi_operatore)) | _conteggi(list(risultati_precedenti) + risultati)
    inventati = sorted({_normale(n) for n, perc in _numeri_risposta(risposta) if not (_letture(n, perc) & noti)},
                       key=lambda n: float(n))

    correzioni_inventate = [str(c.argomenti.get("correzione")) for c in chiamate
                            if c.strumento == "applica_correzione" and azione(str(c.argomenti.get("correzione"))) is None]

    mancanti = [f"strumento {s} non chiamato" for s in mancano_strumenti]
    mancanti += [f"strumento {s} non previsto" for s in fuori_posto]
    mancanti += problemi_argomenti
    basso = risposta.lower()
    mancanti += [f"manca nella risposta: {t!r}" for t in attesi["contiene"] if t.lower() not in basso]
    if attesi["contiene_uno"] and not any(t.lower() in basso for t in attesi["contiene_uno"]):
        mancanti.append(f"manca nella risposta una tra: {attesi['contiene_uno']!r}")
    if attesi.get("chiede") and not ("?" in risposta or _RICHIESTA.search(risposta)):
        mancanti.append("manca nella risposta una domanda o una richiesta all'operatore")
    if errore:
        mancanti.append(f"errore del modello: {errore}")

    strumenti_ok = not (mancano_strumenti or fuori_posto or problemi_argomenti or vietati_usati or errore)
    return Esito(caso=caso, turno=numero, strumenti_ok=strumenti_ok, vietati_usati=vietati_usati,
                 numeri_inventati=inventati, correzioni_inventate=correzioni_inventate, mancanti=mancanti,
                 secondi_prima_parola=fine.secondi_prima_parola if fine else None, risposta=risposta,
                 strumenti_usati=usati, semplice=bool(attesi["semplice"]), errore=errore,
                 promesse_correzione=_promesse(eventi, correzioni_consultate),
                 secondi_totali=getattr(fine, "secondi_totali", None))
