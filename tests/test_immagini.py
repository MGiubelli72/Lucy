import inspect

import pytest
from conftest import H, W
from PIL import Image

from lucy.immagini import MARGINE_PX, prima_dopo, salva_png
from lucy.prova.pdf_sintetici import pagina as pdf_pagina
from lucy.strumenti import NOMI_STRUMENTI, Strumenti, StrumentoError

FRASE = "Usalo SOLO se l'operatore ha chiesto esplicitamente di vedere qualcosa."
VISIVI = ("mostra_dettaglio", "mostra_pagina", "mostra_prima_dopo")


def _png(fascicolo, risultato):
    img = risultato["immagine"]
    p = fascicolo.cartella_immagini / img["file"]
    assert p.is_file() and "/" not in img["file"]
    with Image.open(p) as im:
        assert (im.width, im.height) == (img["larghezza_px"], img["altezza_px"])
    return img


def test_salva_png_nomi_univoci(tmp_path):
    im = Image.new("RGB", (10, 10))
    a, b = salva_png(im, tmp_path, "pagina"), salva_png(im, tmp_path, "pagina")
    assert a != b and a.endswith(".png") and (tmp_path / a).is_file()


def test_dettaglio_abbondanza(strumenti, fascicolo):
    strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    r = strumenti.mostra_dettaglio("senza_abbondanza.pdf", 1)
    img = _png(fascicolo, r)
    assert max(img["larghezza_px"], img["altezza_px"]) <= 1200
    assert "pagina 1" in img["didascalia"]
    assert r["problema"]["n"] == 1


def test_dettaglio_senza_analisi(strumenti):
    with pytest.raises(StrumentoError, match="analizza prima il file"):
        strumenti.mostra_dettaglio("buono.pdf", 1)


def test_problema_fuori_intervallo(strumenti):
    strumenti.analizza("senza_abbondanza.pdf", "grande_formato", W, H)
    with pytest.raises(StrumentoError, match="da 1 a"):
        strumenti.mostra_dettaglio("senza_abbondanza.pdf", 99)
    with pytest.raises(StrumentoError, match="da 1 a"):
        strumenti.mostra_dettaglio("senza_abbondanza.pdf", 0)


def test_dettaglio_file_senza_problemi(strumenti):
    strumenti.analizza("buono.pdf", "grande_formato", W, H)
    with pytest.raises(StrumentoError, match="nessun problema"):
        strumenti.mostra_dettaglio("buono.pdf", 1)


def test_dettaglio_senza_area_suggerisce_pagina(strumenti, fascicolo):
    caso = {"stato": "in_attesa_decisione", "file": {"nome": "buono.pdf"}, "ricetta": {"nome": "grande_formato"},
            "passi": [{"modulo": "tinte_piatte", "stato": "problemi", "problemi": [
                {"tipo": "tinte.non_ammessa", "messaggio": "tinta X", "pagina": 1,
                 "decisione": {"decisione": "chiedi"}}]}]}
    fascicolo.salva_caso("buono.pdf", caso)
    with pytest.raises(StrumentoError, match="mostra_pagina"):
        strumenti.mostra_dettaglio("buono.pdf", 1)


def test_mostra_pagina(strumenti, fascicolo):
    r = strumenti.mostra_pagina("buono.pdf", 1)
    img = _png(fascicolo, r)
    assert max(img["larghezza_px"], img["altezza_px"]) <= 1600
    assert r["pagine_totali"] == 1


def test_pagina_fuori_intervallo(strumenti):
    with pytest.raises(StrumentoError, match="1 pagina"):
        strumenti.mostra_pagina("buono.pdf", 2)


def test_prima_dopo_larghezza(tmp_path):
    a = pdf_pagina(tmp_path / "a.pdf", (100, 100))
    b = pdf_pagina(tmp_path / "b.pdf", (100, 100), testo_nero_ricco=True)
    im = prima_dopo(a, b, 1, max_px=400)
    assert abs(im.width - (2 * 400 + 3 * MARGINE_PX)) <= 2
    assert im.getpixel((1, 1))[:3] == (0x76, 0x76, 0x76)


def test_mostra_prima_dopo(strumenti, fascicolo_nero_ricco):
    c = strumenti.applica_correzione("nero_ricco.pdf", "testo_nero_k100")["destinazione"]
    r = strumenti.mostra_prima_dopo("nero_ricco.pdf", c)
    _png(fascicolo_nero_ricco, r)
    assert r["originale"] == "nero_ricco.pdf" and r["corretto"] == c


def test_visivi_registrati():
    assert NOMI_STRUMENTI[-3:] == VISIVI


def test_docstring_solo_su_richiesta():
    for nome in VISIVI:
        assert inspect.getdoc(getattr(Strumenti, nome)).startswith(FRASE), nome
