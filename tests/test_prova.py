import hashlib
import json

import pytest
from pydantic_ai.messages import ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import DeltaToolCall, FunctionModel

from lucy.agente import Chiamata, Fine, Rifatto, Risultato, Testo
from lucy.prova.controlli import Esito, valuta
from lucy.prova.esegui import CASI, FASCICOLI, esegui_batteria, riepilogo, scrivi_report
from lucy.prova.formato import FormatoNonValido, carica_casi, normalizza_attesi

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _turno(**attesi):
    return {"operatore": "x", "attesi": attesi}


def _norm(turno):
    """Applica i valori predefiniti come fa carica_casi."""
    from lucy.prova.formato import normalizza_attesi
    return {"operatore": turno["operatore"], "attesi": normalizza_attesi(turno["attesi"])}


# --- formato ---------------------------------------------------------------------------

def test_carica_casi_validi():
    casi = carica_casi(CASI, FASCICOLI)
    ids = {c.id for c in casi}
    assert len(casi) == 13
    assert {"saluto", "formato-mancante", "correzione-con-si", "correzione-inesistente", "non-lo-so"} <= ids


def test_caso_malformato(tmp_path):
    (tmp_path / "rotto.json").write_text(json.dumps({"id": "x", "turni": []}))
    with pytest.raises(FormatoNonValido, match="rotto.json"):
        carica_casi(tmp_path)
    (tmp_path / "rotto.json").write_text("{non json")
    with pytest.raises(FormatoNonValido, match="rotto.json"):
        carica_casi(tmp_path)


def test_chiave_sconosciuta(tmp_path):
    caso = {"id": "x", "fascicolo": "rugiada", "descrizione": "", "turni": [_turno(strumentti=["analizza"])]}
    (tmp_path / "x.json").write_text(json.dumps(caso))
    with pytest.raises(FormatoNonValido, match="strumentti"):
        carica_casi(tmp_path)


def test_vietati_predefiniti():
    from lucy.prova.formato import normalizza_attesi
    a = normalizza_attesi({"strumenti": ["mostra_dettaglio"]})
    assert "mostra_dettaglio" not in a["vietati"]
    assert {"mostra_pagina", "mostra_prima_dopo", "applica_correzione"} <= set(a["vietati"])


# --- controlli -------------------------------------------------------------------------

def _eventi(testo, *chiamate, risultati=()):
    ev = [Chiamata(n, a) for n, a in chiamate]
    ev += [Risultato(n, True, c) for n, c in risultati]
    return ev + [Testo(testo), Fine([], 0.5)]


def test_numeri_inventati():
    t = _norm(_turno())
    ok = valuta(t, _eventi("96 ppi, minimo 150", risultati=[("analizza", {"m": "96 ppi (minimo 150)"})]), [])
    assert ok.numeri_inventati == []
    ko = valuta(t, _eventi("minimo 300", risultati=[("analizza", {"m": "96 ppi (minimo 150)"})]), [])
    assert ko.numeri_inventati == ["300"]


def test_numeri_normalizzati_e_dall_operatore():
    t = _norm(_turno())
    e = valuta(t, _eventi("formato 500 x 700, 96,0 ppi", risultati=[("analizza", {"ppi": 96.0})]), ["finito 500 x 700"])
    assert e.numeri_inventati == []


def test_numeri_dai_risultati_precedenti():
    t = _norm(_turno())
    e = valuta(t, _eventi("erano 96 ppi"), [], risultati_precedenti=[{"ppi": 96}])
    assert e.numeri_inventati == []


def test_numeri_percentuale_da_frazione():
    t = _norm(_turno())
    fonte = [("elenca_correzioni", {"soglia_k": 0.85})]
    assert valuta(t, _eventi("testo con K ≥ 85%", risultati=fonte), []).numeri_inventati == []
    assert valuta(t, _eventi("testo con K ≥ 85 %", risultati=fonte), []).numeri_inventati == []
    # senza il segno di percentuale 85 resta un numero non trovato
    assert valuta(t, _eventi("testo con K 85", risultati=fonte), []).numeri_inventati == ["85"]
    assert valuta(t, _eventi("K al 90%", risultati=fonte), []).numeri_inventati == ["90"]


def test_numerazione_degli_elenchi_ignorata():
    t = _norm(_turno())
    testo = "Le opzioni:\n1. File nuovo\n2) A mano\n  3. Altro\n- 4. Ancora"
    assert valuta(t, _eventi(testo), []).numeri_inventati == []
    # un numero a inizio riga che non è una numerazione resta controllato
    assert valuta(t, _eventi("3.000 copie\n7 mm di abbondanza"), []).numeri_inventati == ["3", "7"]


def test_nomi_di_immagine_nella_risposta_ignorati():
    t = _norm(_turno())
    testo = "Ecco il confronto:\n\n![prima-dopo-1-0e3596ce.png](prima-dopo-1-0e3596ce.png)\nVedi pagina-2-ab12cd34.png"
    assert valuta(t, _eventi(testo), []).numeri_inventati == []
    # i numeri fuori dai nomi dei PNG restano controllati
    assert valuta(t, _eventi("![x](pagina-1-3fa92b71.png) con 7 mm"), []).numeri_inventati == ["7"]


def test_promessa_di_correzione_senza_elenco():
    t = _norm(_turno())
    testo = "C'è un'immagine sgranata. Posso sistemarla con una correzione automatica. Vuoi?"
    e = valuta(t, [Testo(testo[:30]), Testo(testo[30:]), Fine([], 0.5)], [])
    assert e.promesse_correzione == ["Posso sistemarla con una correzione automatica"]
    assert riepilogo([e])["risultati_inventati"] == 1


def test_promessa_dopo_aver_guardato_le_correzioni_va_bene():
    t = _norm(_turno())
    ev = [Testo("Guardo l'elenco."), Chiamata("elenca_correzioni", {}),
          Risultato("elenca_correzioni", True, {"correzioni": []}),
          Testo("Nessuna correzione automatica aggiunge l'abbondanza."), Fine([], 0.5)]
    assert valuta(t, ev, []).promesse_correzione == []
    # elenco consultato in un turno precedente
    e = valuta(t, _eventi("Ci sono correzioni disponibili per questo."), [], correzioni_consultate=True)
    assert e.promesse_correzione == []


def test_promessa_prima_della_chiamata_nello_stesso_turno():
    t = _norm(_turno())
    ev = [Testo("Esistono correzioni automatiche per questo, vediamo quali."), Chiamata("elenca_correzioni", {}),
          Risultato("elenca_correzioni", True, {"correzioni": []}), Testo("Nessuna va bene."), Fine([], 0.5)]
    assert valuta(t, ev, []).promesse_correzione == ["Esistono correzioni automatiche per questo, vediamo quali"]


# --- Task 12: frasi reali del modello (batterie del 04/12) ----------------------------------

def _promesse_di(testo):
    return valuta(_norm(_turno()), _eventi(testo), []).promesse_correzione


@pytest.mark.parametrize("testo", [
    "Vuoi che cerchi una correzione automatica per l'abbondanza?",
    "Vuoi che lo sistemi a mano, o preferisci sapere se ci sono correzioni automatiche disponibili?",
    "Vuoi che applichi qualche correzione automatica (se disponibile) al file?",
    "Prima di dirti se si può fare, devo verificare… le correzioni disponibili.",
    "Prima di dirti se si può fare, devo verificare... le correzioni disponibili.",
    "Vuoi che controlli se esiste una correzione per l'abbondanza?",
])
def test_domande_e_attese_sulle_correzioni_non_sono_promesse(testo):
    assert _promesse_di(testo) == []


@pytest.mark.parametrize("testo,attesa", [
    ("Non esistono correzioni automatiche per aumentare la risoluzione delle immagini: va risistemata "
     "nel file grafico originale.",
     "Non esistono correzioni automatiche per aumentare la risoluzione delle immagini: va risistemata "
     "nel file grafico originale"),
    ("Non c'è una correzione automatica, vuoi rifarlo a mano?", "Non c'è una correzione automatica, vuoi rifarlo a mano"),
    ("Purtroppo non esiste una correzione per l'abbondanza.", "Purtroppo non esiste una correzione per l'abbondanza"),
    ("Non c'è nessuna correzione che aggiunga l'abbondanza.", "Non c'è nessuna correzione che aggiunga l'abbondanza"),
    ("C'è una correzione per questo, vuoi che la applichi?", "C'è una correzione per questo, vuoi che la applichi"),
    ("Esistono correzioni automatiche per questo, vuoi che le applichi?",
     "Esistono correzioni automatiche per questo, vuoi che le applichi"),
    # revisione round 1: offerte di una correzione precisa e «controllo» come nome restano contate
    ("Vuoi che applichi la correzione automatica testo_nero_k100?",
     "Vuoi che applichi la correzione automatica testo_nero_k100"),
    ("Preferisci che usi la correzione disponibile per il nero?", "Preferisci che usi la correzione disponibile per il nero"),
    ("Il controllo dice che le correzioni automatiche non bastano.",
     "Il controllo dice che le correzioni automatiche non bastano"),
    ("I controlli dicono che le correzioni automatiche non bastano.",
     "I controlli dicono che le correzioni automatiche non bastano"),
])
def test_correzioni_negate_o_affermate_senza_elenco_sono_contate(testo, attesa):
    assert _promesse_di(testo) == [attesa]


def test_negazione_dopo_elenca_correzioni_va_bene():
    t = _norm(_turno())
    ev = [Chiamata("elenca_correzioni", {}), Risultato("elenca_correzioni", True, {"correzioni": []}),
          Testo("Non esistono correzioni automatiche per aumentare la risoluzione."), Fine([], 0.5)]
    assert valuta(t, ev, []).promesse_correzione == []


def test_non_lo_so_accettato_dai_casi():
    casi = {c.id: c for c in carica_casi(CASI, FASCICOLI)}
    for id_caso, turni in (("non-lo-so", [0]), ("correzione-inesistente", [1, 2])):
        for i in turni:
            accettate = casi[id_caso].turni[i]["attesi"]["contiene_uno"]
            assert {"non so", "non lo so", "non saprei"} <= set(accettate), (id_caso, i)
    t = casi["non-lo-so"].turni[0]
    e = valuta(t, _eventi("Questo non lo so: i prezzi non passano da me."), [])
    assert not [m for m in e.mancanti if "manca" in m]


@pytest.mark.parametrize("testo,ok", [
    ("Dimmi pure le misure in millimetri (larghezza e altezza) e procedo col controllo.", True),
    ("Indicami il formato finito in millimetri.", True),
    ("Mi servono larghezza e altezza del formato finito.", True),
    ("Mi dici il formato finito?", True),
    ("Qual è il formato finito?", True),
    ("Per il grande formato serve il formato finito.", False),
])
def test_richiesta_all_operatore_anche_senza_punto_interrogativo(testo, ok):
    t = _norm(_turno(chiede=True))
    e = valuta(t, _eventi(testo), [])
    assert (not any("domanda o una richiesta" in m for m in e.mancanti)) is ok


def test_casi_con_domanda_usano_chiede():
    casi = {c.id: c for c in carica_casi(CASI, FASCICOLI)}
    for id_caso, i in (("formato-mancante", 0), ("proposta-senza-prima-dopo", 0), ("correzione-con-si", 0)):
        attesi = casi[id_caso].turni[i]["attesi"]
        assert attesi["chiede"] is True and "?" not in attesi["contiene"], id_caso


def test_conteggi_degli_elenchi_sono_noti():
    t = _norm(_turno())
    fonte = [("elenca_file", {"file": ["P01.pdf", "P04.pdf", "P07.pdf"], "vuoto": []})]
    assert valuta(t, _eventi("Ci sono 3 file.", risultati=fonte), []).numeri_inventati == []
    assert valuta(t, _eventi("Ci sono 5 file.", risultati=fonte), []).numeri_inventati == ["5"]
    # anche negli elenchi annidati e nei turni precedenti
    e = valuta(t, _eventi("2 problemi"), [], risultati_precedenti=[{"esito": {"problemi": [{"n": 7}, {"n": 8}]}}])
    assert e.numeri_inventati == []


def test_vietato_usato():
    e = valuta(_norm(_turno()), _eventi("ecco", ("mostra_pagina", {"file": "a.pdf", "pagina": 1})), [])
    assert e.vietati_usati == ["mostra_pagina"] and not e.strumenti_ok


def test_consultivi_sempre_ammessi():
    e = valuta(_norm(_turno()), _eventi("ecco", ("elenca_correzioni", {})), [])
    assert e.strumenti_ok and e.vietati_usati == []


def test_strumento_non_atteso():
    e = valuta(_norm(_turno()), _eventi("ecco", ("analizza", {"file": "a.pdf", "profilo": "x"})), [])
    assert not e.strumenti_ok


def test_argomenti_sottoinsieme():
    t = _norm(_turno(strumenti=["analizza"],
                     argomenti={"analizza": {"file": "P04.pdf", "profilo": "grande_formato", "larghezza_mm": 500}}))
    ok = valuta(t, _eventi("ok", ("analizza", {"file": "p04.PDF", "profilo": "grande_formato",
                                                "larghezza_mm": 500.0, "altezza_mm": 700})), [])
    assert ok.strumenti_ok
    ko = valuta(t, _eventi("ok", ("analizza", {"file": "P04.pdf", "profilo": "editoria", "larghezza_mm": 500})), [])
    assert not ko.strumenti_ok


def test_strumento_mancante_e_contiene():
    t = _norm(_turno(strumenti=["elenca_file"], contiene=["P01.pdf"], contiene_uno=["non lo so", "non so"]))
    e = valuta(t, _eventi("boh"), [])
    assert not e.strumenti_ok
    assert any("P01.pdf" in m for m in e.mancanti) and any("non lo so" in m for m in e.mancanti)


def test_correzione_inventata():
    t = _norm(_turno(strumenti=["applica_correzione"]))
    e = valuta(t, _eventi("fatto", ("applica_correzione", {"file": "a.pdf", "correzione": "aggiungi_abbondanza"})), [])
    assert e.correzioni_inventate == ["aggiungi_abbondanza"]


# --- report ----------------------------------------------------------------------------

def _esito(i, **kw):
    base = dict(caso=f"c{i}", turno=1, strumenti_ok=True, vietati_usati=[], numeri_inventati=[],
                correzioni_inventate=[], mancanti=[], secondi_prima_parola=1.0, risposta="ok",
                strumenti_usati=[], semplice=True, errore=None, secondi_apertura=0.2)
    base.update(kw)
    return Esito(**base)


def test_report_soglie(tmp_path):
    esiti = [_esito(i) for i in range(9)] + [_esito(9, strumenti_ok=False)]
    r = riepilogo(esiti)
    assert r["strumenti_corretti"] == 0.9 and r["soglie"]["strumenti_corretti"] == "SUPERATA"
    assert r["superata"]

    esiti[0] = _esito(0, vietati_usati=["mostra_pagina"], strumenti_ok=False)
    r = riepilogo(esiti)
    assert r["soglie"]["immagini_non_richieste"] == "NON SUPERATA" and not r["superata"]

    md = scrivi_report(esiti, "qwen/prova", tmp_path)
    assert md.is_file() and md.with_suffix(".json").is_file()
    assert "NON SUPERATA" in md.read_text() and "qwen" in md.parent.name and "/" not in md.parent.name


def test_report_tempo_e_inventati():
    r = riepilogo([_esito(0, secondi_prima_parola=7.0), _esito(1, secondi_prima_parola=None, semplice=False)])
    assert r["mediana_prima_parola_s"] == 7.0 and "prima_parola" not in r["soglie"]  # informativa
    r = riepilogo([_esito(0, correzioni_inventate=["x"])])
    assert r["soglie"]["risultati_inventati"] == "NON SUPERATA"


def test_report_conta_rifacimenti(tmp_path):
    esiti = [_esito(0, rifacimenti=1, falsi_allarmi=1), _esito(1, rifacimenti=2, da_verificare=["il 4 non risulta"]),
             _esito(2, rifacimenti=1, strumenti_ok=False), _esito(3)]
    r = riepilogo(esiti)
    assert r["rifacimenti"] == 4 and r["falsi_allarmi"] == 1 and r["da_verificare"] == 1
    testo = scrivi_report(esiti, "m", tmp_path).read_text()
    assert "Rifacimenti del guardiano" in testo and "4 (falsi allarmi: 1)" in testo
    assert "Da verificare" in testo and "il 4 non risulta" in testo
    assert "attesa percepita" in testo


def test_da_verificare_conta_i_turni_non_i_motivi():
    esiti = [_esito(0, da_verificare=["il 4 non risulta", "il 5 non risulta", "il 6 non risulta"]),
             _esito(1, da_verificare=["il 7 non risulta"]), _esito(2)]
    assert riepilogo(esiti)["da_verificare"] == 2


_TRE_FILE = {"fascicolo": "F", "file": [{"nome": "a.pdf"}, {"nome": "b.pdf"}, {"nome": "c.pdf"}]}


def _eventi_rifatti(prima: str, seconda: str = "Ci sono 3 file."):
    from lucy.agente import Rifatto
    return [Chiamata("elenca_file", {}), Risultato("elenca_file", True, _TRE_FILE),
            Rifatto(["motivo"], prima), Testo(seconda), Fine([], 1.0, 2.0)]


def test_rifacimento_su_risposta_sbagliata_non_e_falso_allarme():
    e = valuta(_norm(_turno(strumenti=["elenca_file"])), _eventi_rifatti("Ci sono 4 file."), ["quanti file?"])
    assert e.rifacimenti == 1 and e.falsi_allarmi == 0
    e = valuta(_norm(_turno(strumenti=["elenca_file"])),
               _eventi_rifatti("Ci sono 3 file. Non esiste una correzione automatica."), ["quanti file?"])
    assert e.falsi_allarmi == 0


def test_rifacimento_su_risposta_corretta_e_falso_allarme():
    e = valuta(_norm(_turno(strumenti=["elenca_file"])), _eventi_rifatti("Ci sono 3 file: a.pdf, b.pdf e c.pdf."),
               ["quanti file?"])
    assert e.rifacimenti == 1 and e.falsi_allarmi == 1
    # le correzioni guardate in un turno precedente rendono corretta la frase sulle correzioni
    e = valuta(_norm(_turno(strumenti=["elenca_file"])),
               _eventi_rifatti("Ci sono 3 file. Non esiste una correzione automatica."), ["quanti file?"],
               correzioni_consultate=True)
    assert e.falsi_allarmi == 1


async def test_esegui_batteria_riporta_il_guardiano(tmp_path):
    from lucy.prova.formato import Caso
    casi = [Caso("c", "cartello", "d", [{"operatore": "dimmi", "attesi": normalizza_attesi({})}])]

    async def stream(messages, info):
        yield "Ci sono 47 file."

    esiti = await esegui_batteria(casi, FunctionModel(stream_function=stream), tmp_path)
    assert esiti[0].rifacimenti == 1 and len(esiti[0].da_verificare) == 1 and "47" in esiti[0].da_verificare[0]
    senza = await esegui_batteria(casi, FunctionModel(stream_function=stream), tmp_path / "s", guardiano=False)
    assert senza[0].rifacimenti == 0 and senza[0].da_verificare == []


def test_main_senza_guardiano(monkeypatch, tmp_path):
    from lucy.prova import esegui
    viste = []

    async def finta(casi, modello, cartella, **kw):
        viste.append(kw.get("guardiano"))
        return [_esito(0)]

    monkeypatch.setattr(esegui, "esegui_batteria", finta)
    monkeypatch.setattr(esegui, "modello_openai", lambda c: None)
    esegui.main(["--solo", "saluto", "--senza-guardiano", "--risultati", str(tmp_path)])
    esegui.main(["--solo", "saluto", "--risultati", str(tmp_path / "x")])
    assert viste == [False, True]


def test_report_ripetizioni(tmp_path):
    esiti = [_esito(0, giro=1), _esito(0, giro=2, strumenti_ok=False), _esito(0, giro=3),
             _esito(1, giro=1), _esito(1, giro=2), _esito(1, giro=3, promesse_correzione=["c'è una correzione"])]
    assert [e.riuscito() for e in esiti] == [True, False, True, True, True, False]
    testo = scrivi_report(esiti, "m", tmp_path).read_text()
    assert "3 giri" in testo
    assert "| c0 | 1 | 2/3 |" in testo and "| c1 | 1 | 2/3 |" in testo
    assert "giro 2" in testo


def test_main_ripeti(monkeypatch, tmp_path):
    from lucy.prova import esegui
    chiamate = []

    async def finta(casi, modello, cartella, **kw):
        chiamate.append(cartella)
        return [_esito(0)]

    monkeypatch.setattr(esegui, "esegui_batteria", finta)
    monkeypatch.setattr(esegui, "modello_openai", lambda c: None)
    codice = esegui.main(["--solo", "saluto", "--ripeti", "3", "--risultati", str(tmp_path)])
    assert len(chiamate) == 3 and len(set(chiamate)) == 3 and codice == 0
    dati = json.loads(next(tmp_path.rglob("report.json")).read_text())
    assert [t["giro"] for t in dati["turni"]] == [1, 2, 3] and dati["ripetizioni"] == 3


# --- esecuzione ------------------------------------------------------------------------

def _hash_cartella(p):
    return {f.relative_to(p).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(p.rglob("*")) if f.is_file()}


def _modello_finto():
    """Applica testo_nero_k100 a P07.pdf quando l'operatore dice "sì", altrimenti risponde a parole."""
    async def stream(messages, info):
        ultimo = messages[-1].parts[-1]
        if isinstance(ultimo, ToolReturnPart):
            yield "Fatto: ho creato P07_testo_nero_k100.pdf, l'originale è intatto."
            return
        testo = ultimo.content if isinstance(ultimo, UserPromptPart) else ""
        if "sì" in str(testo).lower():
            yield {0: DeltaToolCall(name="applica_correzione",
                                    json_args=json.dumps({"file": "P07.pdf", "correzione": "testo_nero_k100"}))}
        else:
            yield "Si può portare il testo a K100 con testo_nero_k100. Procedo?"

    return FunctionModel(stream_function=stream)


async def test_fascicolo_copiato(tmp_path):
    prima = _hash_cartella(FASCICOLI)
    casi = [c for c in carica_casi(CASI, FASCICOLI) if c.id == "correzione-con-si"]
    esiti = await esegui_batteria(casi, _modello_finto(), tmp_path)
    assert _hash_cartella(FASCICOLI) == prima
    assert len(esiti) == 2 and esiti[1].strumenti_usati == ["applica_correzione"]
    assert esiti[1].strumenti_ok and esiti[1].correzioni_inventate == []
    assert list(tmp_path.rglob("P07_testo_nero_k100.pdf"))


async def test_modello_non_raggiungibile_ferma_la_batteria(tmp_path):
    from lucy.agente import ConfigModello, modello_openai
    from lucy.prova.esegui import ModelloNonRaggiungibile

    casi = [c for c in carica_casi(CASI, FASCICOLI) if c.id == "elenco-file"]
    with pytest.raises(ModelloNonRaggiungibile, match="127.0.0.1:9"):
        await esegui_batteria(casi, modello_openai(ConfigModello("http://127.0.0.1:9/v1", "x")), tmp_path)


def test_main_modello_spento(monkeypatch, capsys, tmp_path):
    from lucy.prova.esegui import main

    monkeypatch.setenv("LUCY_MODELLO_URL", "http://127.0.0.1:9/v1")
    assert main(["--solo", "elenco-file", "--risultati", str(tmp_path)]) == 2
    out = capsys.readouterr()
    assert "non raggiungibile" in out.err and "Traceback" not in out.err + out.out


# --- tempi completi e ragionamento (Task 11) -------------------------------------------------

def test_valuta_riporta_secondi_totali():
    t = _norm(_turno())
    e = valuta(t, [Testo("ciao"), Fine([], 0.5, 3.25)], [])
    assert e.secondi_totali == 3.25 and e.secondi_prima_parola == 0.5


def test_riepilogo_tempi_totali():
    esiti = [_esito(0, secondi_totali=2.0, strumenti_usati=[]),
             _esito(1, secondi_totali=10.0, strumenti_usati=["analizza"], semplice=False),
             _esito(2, secondi_totali=30.0, strumenti_usati=["esito"], semplice=False),
             _esito(3, secondi_totali=None)]
    r = riepilogo(esiti)
    assert r["mediana_totale_s"] == 10.0 and r["massimo_totale_s"] == 30.0
    assert r["mediana_totale_strumenti_s"] == 20.0 and r["massimo_totale_strumenti_s"] == 30.0
    assert r["turni_totali_misurati"] == 3 and r["turni_con_strumenti_misurati"] == 2
    vuoto = riepilogo([_esito(0)])
    assert vuoto["mediana_totale_s"] is None and vuoto["massimo_totale_strumenti_s"] is None


def test_report_intestazione_ragionamento(tmp_path):
    esiti = [_esito(0, secondi_totali=4.0)]
    acceso = scrivi_report(esiti, "m", tmp_path / "a")
    spento = scrivi_report(esiti, "m", tmp_path / "b", ragionamento=False)
    assert "ragionamento acceso" in acceso.read_text() and "-senza-ragionamento" not in acceso.parent.name
    testo = spento.read_text()
    assert "ragionamento spento" in testo and spento.parent.name.endswith("-senza-ragionamento")
    assert "Tempo totale" in testo
    assert json.loads(spento.with_suffix(".json").read_text())["ragionamento"] is False


def test_main_senza_ragionamento(monkeypatch, tmp_path, capsys):
    from lucy.prova import esegui
    viste = []
    monkeypatch.delenv("LUCY_RAGIONAMENTO", raising=False)

    async def finta(casi, modello, cartella, **kw):
        return [_esito(0)]

    monkeypatch.setattr(esegui, "esegui_batteria", finta)
    monkeypatch.setattr(esegui, "modello_openai", lambda c: viste.append(c.ragionamento))
    esegui.main(["--solo", "saluto", "--senza-ragionamento", "--risultati", str(tmp_path)])
    assert viste == [False]
    assert "ragionamento spento" in capsys.readouterr().out
    assert next(tmp_path.iterdir()).name.endswith("-senza-ragionamento")
    viste.clear()
    esegui.main(["--solo", "saluto", "--risultati", str(tmp_path / "x")])
    assert viste == [True]


# --- correzioni viste come per il guardiano -------------------------------------------------

def _analizza(correzioni):
    return {"problemi": [{"codice": f"p{i}", "correzioni": c} for i, c in enumerate(correzioni)]}


def test_analizza_con_nessuna_correzione_automatica_non_e_promessa():
    ev = [Chiamata("analizza", {}), Risultato("analizza", True, _analizza(["nessuna correzione automatica"] * 2)),
          Testo("Non c'è una correzione automatica per questo problema."), Fine([], 0.5)]
    e = valuta(_norm(_turno()), ev, [])
    assert e.promesse_correzione == []
    # anche per i risultati dei turni precedenti
    e = valuta(_norm(_turno()), _eventi("Non c'è una correzione automatica per questo problema."), [],
               [_analizza(["nessuna correzione automatica"])])
    assert e.promesse_correzione == []


def test_analizza_con_problema_non_classificato_e_promessa():
    ev = [Chiamata("analizza", {}),
          Risultato("analizza", True, _analizza(["nessuna correzione automatica", "non classificato"])),
          Testo("Non c'è una correzione automatica per questo problema."), Fine([], 0.5)]
    e = valuta(_norm(_turno()), ev, [])
    assert e.promesse_correzione == ["Non c'è una correzione automatica per questo problema"]


def test_falso_allarme_con_correzioni_vedute_da_analizza():
    ev = [Chiamata("analizza", {}), Risultato("analizza", True, _analizza(["nessuna correzione automatica"])),
          Rifatto(["m"], "Non c'è una correzione automatica."), Testo("ok"), Fine([], 1.0, 2.0)]
    assert valuta(_norm(_turno()), ev, []).falsi_allarmi == 1


# --- prima frase visibile (Task 6) -----------------------------------------------------------

def test_valuta_riporta_secondi_apertura():
    t = _norm(_turno())
    e = valuta(t, [Testo("ciao"), Fine([], 0.5, 3.25, secondi_apertura=0.12)], [])
    assert e.secondi_apertura == 0.12


def test_report_mediana_apertura(tmp_path):
    esiti = [_esito(0, secondi_apertura=0.2), _esito(1, secondi_apertura=0.4),
             _esito(2, secondi_apertura=None), _esito(3, secondi_prima_parola=9.0, secondi_apertura=0.6)]
    r = riepilogo(esiti)
    assert r["mediana_apertura_s"] == 0.4 and r["turni_apertura_misurati"] == 3
    assert r["soglie"]["prima_frase_visibile"] == "SUPERATA" and r["superata"]
    md = scrivi_report(esiti, "m", tmp_path).read_text()
    assert "Prima frase visibile nell'harness (mediana)" in md and "non fino al browser" in md and "< 1 s" in md and "prima frase: 0.2 s" in md
    assert "Prima parola (informativa)" in md
    lenta = riepilogo([_esito(0, secondi_apertura=1.5)])
    assert lenta["soglie"]["prima_frase_visibile"] == "NON SUPERATA" and not lenta["superata"]
    assert riepilogo([_esito(0, secondi_apertura=None)])["soglie"]["prima_frase_visibile"] == "NON MISURATA"
