"""Immagini mostrate all'operatore su richiesta: ritaglio di un problema, pagina intera, prima/dopo.

Le funzioni restituiscono immagini PIL; `salva_png` le scrive in immagini/ del fascicolo.
Gli errori sono ImmagineError, con messaggi per il modello (Strumenti li converte in StrumentoError).
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from PIL import Image
from preflight.pdf.backend import AnalysisError, open_document
from preflight.report.geometria import anteprime

from lucy.riassunto import voci_problemi

GRIGIO = (0x76, 0x76, 0x76)  # fondo neutro delle immagini (spec chat §7)
MARGINE_PX = 24


class ImmagineError(Exception):
    """Immagine non producibile; il messaggio è pensato per il modello."""


def salva_png(img: Image.Image, cartella: Path, prefisso: str) -> str:
    """Salva `img` in `cartella` con un nome nuovo e restituisce il nome del file."""
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", prefisso).strip("_") or "immagine"
    nome = f"{base}-{uuid.uuid4().hex[:8]}.png"
    img.convert("RGB").save(Path(cartella) / nome, "PNG")
    return nome


def _pagina_valida(numero: int, totale: int) -> None:
    if not 1 <= numero <= totale:
        pagine = "1 pagina" if totale == 1 else f"{totale} pagine (da 1 a {totale})"
        raise ImmagineError(f"la pagina {numero} non esiste: il file ha {pagine}.")


def ritaglio(pdf: Path, caso: dict, n: int, max_px: int = 1200) -> Image.Image:
    """Ritaglio della zona del problema numero `n` (numerazione del riassunto, da 1)."""
    problemi = voci_problemi(caso)
    if not problemi:
        raise ImmagineError("nell'ultima analisi di questo file non c'è nessun problema da mostrare.")
    if not 1 <= n <= len(problemi):
        raise ImmagineError(f"il problema {n} non esiste: i problemi vanno da 1 a {len(problemi)}.")
    voce = problemi[n - 1]
    try:
        with open_document(pdf) as doc:
            img = anteprime(doc, [voce], limite=1, max_px=max_px).get(0)
    except AnalysisError as e:
        raise ImmagineError(f"non riesco a disegnare il file: {e}") from e
    if img is None:
        dove = f"la pagina {voce.pagina} con mostra_pagina" if voce.pagina else "la pagina con mostra_pagina"
        raise ImmagineError(f"il problema {n} non ha una posizione precisa nella pagina: "
                            f"se l'operatore vuole vederlo, mostra {dove}.")
    return img


def pagina(pdf: Path, numero: int, max_px: int = 1600) -> Image.Image:
    """La pagina `numero` (da 1) intera."""
    try:
        with open_document(pdf) as doc:
            _pagina_valida(numero, doc.info().page_count)
            return doc.render(numero - 1, max_px)
    except AnalysisError as e:
        raise ImmagineError(f"non riesco a disegnare il file: {e}") from e


def pagine_totali(pdf: Path) -> int:
    try:
        with open_document(pdf) as doc:
            return doc.info().page_count
    except AnalysisError as e:
        raise ImmagineError(f"non riesco a leggere il file: {e}") from e


def prima_dopo(prima: Path, dopo: Path, numero: int, max_px: int = 1200) -> Image.Image:
    """Le due versioni della pagina `numero` affiancate su fondo grigio neutro."""
    a, b = pagina(prima, numero, max_px), pagina(dopo, numero, max_px)
    w = a.width + b.width + 3 * MARGINE_PX
    h = max(a.height, b.height) + 2 * MARGINE_PX
    out = Image.new("RGB", (w, h), GRIGIO)
    out.paste(a.convert("RGB"), (MARGINE_PX, MARGINE_PX))
    out.paste(b.convert("RGB"), (2 * MARGINE_PX + a.width, MARGINE_PX))
    return out
