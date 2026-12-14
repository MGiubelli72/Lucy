"""Controlli automatici di un turno della batteria."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

from preflight.azioni.registry import get as azione

from lucy.agente import Chiamata, DaVerificare, ErroreModello, Fine, Rifatto, Risultato, Testo
from lucy.controlli import fatti, frasi_su_correzioni, numeri_inventati
from lucy.prova.formato import CONSULTIVI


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
    secondi_apertura: float | None = None  # dall'invio del messaggio alla prima frase visibile (Apertura)
    rifacimenti: int = 0  # volte che il guardiano ha rimandato indietro la risposta
    da_verificare: list[str] = field(default_factory=list)  # motivi se anche il secondo giro non è passato
    falsi_allarmi: int = 0  # rifacimenti su una prima risposta che la batteria avrebbe giudicato corretta

    def riuscito(self) -> bool:
        return self.strumenti_ok and not (self.numeri_inventati or self.correzioni_inventate
                                          or self.promesse_correzione)

    def to_dict(self) -> dict:
        return asdict(self)


# richieste chiare all'operatore anche senza «?» («Dimmi pure le misure…», «Mi servono larghezza e altezza»)
_RICHIESTA = re.compile(r"\b(?:dimmi|indicami|fammi\s+sapere|scrivimi|dammi|confermami|mi\s+confermi"
                        r"|mi\s+servon[oa]|mi\s+serve|mi\s+dici|mi\s+dai|mi\s+indichi)\b", re.I)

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


def _promesse(eventi: list, consultate: bool, risultati: list = ()) -> list[str]:
    """Frasi che parlano di correzioni automatiche scritte prima di aver visto le correzioni: lecite se
    `consultate` (elenca_correzioni in un turno precedente), se per il guardiano sono già viste nei
    `risultati` precedenti, o dopo che in questo turno elenca_correzioni o uno strumento le ha date."""
    viste, prima = consultate or fatti(list(risultati), []).correzioni_viste, []
    passati = list(risultati)
    for e in eventi:
        if isinstance(e, Chiamata) and e.strumento == "elenca_correzioni":
            viste = True
        elif isinstance(e, Risultato):
            passati.append(e.contenuto)
            viste = viste or fatti(passati, []).correzioni_viste
        elif isinstance(e, Testo) and not viste:
            prima.append(e.delta)
    return frasi_su_correzioni("".join(prima))


def _falsi_allarmi(eventi: list, testi_operatore: list[str], risultati_precedenti, consultate: bool) -> int:
    """Rifacimenti la cui risposta respinta (`Rifatto.testo`) passa gli stessi controlli della batteria,
    con i fatti disponibili fino a quel momento: niente numeri inventati e niente frasi sulle correzioni
    senza aver visto le correzioni (stessa regola del guardiano)."""
    falsi, risultati, viste = 0, list(risultati_precedenti), consultate
    for e in eventi:
        if isinstance(e, Risultato):
            risultati.append(e.contenuto)
            viste = viste or fatti(risultati, []).correzioni_viste
        elif isinstance(e, Chiamata) and e.strumento == "elenca_correzioni":
            viste = True
        elif isinstance(e, Rifatto):
            sbagliata = numeri_inventati(e.testo, fatti(risultati, testi_operatore)) or \
                (not viste and frasi_su_correzioni(e.testo))
            falsi += not sbagliata
    return falsi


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

    inventati = numeri_inventati(risposta, fatti(list(risultati_precedenti) + risultati, testi_operatore))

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
                 promesse_correzione=_promesse(eventi, correzioni_consultate, list(risultati_precedenti)),
                 secondi_totali=getattr(fine, "secondi_totali", None),
                 secondi_apertura=getattr(fine, "secondi_apertura", None),
                 rifacimenti=sum(isinstance(e, Rifatto) for e in eventi),
                 da_verificare=[m for e in eventi if isinstance(e, DaVerificare) for m in e.motivi],
                 falsi_allarmi=_falsi_allarmi(eventi, testi_operatore, risultati_precedenti, correzioni_consultate))
