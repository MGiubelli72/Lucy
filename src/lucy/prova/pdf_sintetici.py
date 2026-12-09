"""Piccoli PDF di prova, generati da zero con pikepdf (nessun contenuto di clienti)."""

from __future__ import annotations

import zlib
from pathlib import Path

import pikepdf
from pikepdf import Array, Dictionary, Name

MM = 72 / 25.4


def _mm(v: float) -> float:
    return round(v * MM, 4)


def _immagine_cmyk(pdf: pikepdf.Pdf, w_px: int, h_px: int) -> pikepdf.Stream:
    dati = zlib.compress(bytes([20, 40, 60, 0]) * (w_px * h_px), 6)
    s = pikepdf.Stream(pdf, b"")
    s.write(dati, filter=Name.FlateDecode)
    s.Type, s.Subtype = Name.XObject, Name.Image
    s.Width, s.Height = w_px, h_px
    s.ColorSpace, s.BitsPerComponent = Name.DeviceCMYK, 8
    return s


def _separation(pdf: pikepdf.Pdf, nome: str) -> Array:
    fn = Dictionary(FunctionType=2, Domain=Array([0, 1]), C0=Array([0, 0, 0, 0]), C1=Array([0, 1, 0, 0]), N=1)
    return Array([Name.Separation, Name("/" + nome), Name.DeviceCMYK, pdf.make_indirect(fn)])


def pagina(
    path: Path,
    finito_mm: tuple[float, float],
    abbondanza_mm: float = 3.0,
    *,
    testo_nero_ricco: bool = False,
    immagine_ppi: int | None = None,
    tinta_taglio: str | None = None,
) -> Path:
    """Una pagina: TrimBox = formato finito, BleedBox/MediaBox allargati dell'abbondanza
    (0 = senza abbondanza), un fondo di colore fino al bordo dell'abbondanza e, a richiesta,
    testo in nero di registro, un'immagine CMYK a `immagine_ppi` effettivi, un tracciato
    di taglio nella tinta `tinta_taglio`."""
    w, h = finito_mm
    a = abbondanza_mm
    pdf = pikepdf.new()
    risorse = Dictionary()
    # origine nell'angolo in basso a sinistra del formato finito
    righe = [f"1 0 0 1 {_mm(a)} {_mm(a)} cm".encode(),
             f"0.1 0.3 0.6 0 k {_mm(-a)} {_mm(-a)} {_mm(w + 2 * a)} {_mm(h + 2 * a)} re f".encode()]
    if immagine_ppi:
        iw, ih = w / 2, h / 2
        px_w = max(1, round(iw / 25.4 * immagine_ppi))
        px_h = max(1, round(ih / 25.4 * immagine_ppi))
        risorse.XObject = Dictionary(Im1=_immagine_cmyk(pdf, px_w, px_h))
        righe.append(f"q {_mm(iw)} 0 0 {_mm(ih)} {_mm(w / 4)} {_mm(h / 4)} cm /Im1 Do Q".encode())
    if testo_nero_ricco:
        risorse.Font = Dictionary(F1=Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica))
        righe.append(f"1 1 1 1 k BT /F1 48 Tf {_mm(20)} {_mm(h - 40)} Td (Prova di testo) Tj ET".encode())
    if tinta_taglio:
        risorse.ColorSpace = Dictionary(CS1=_separation(pdf, tinta_taglio))
        m = 10
        righe.append(f"q /CS1 CS 1 SCN 0.5 w {_mm(m)} {_mm(m)} {_mm(w - 2 * m)} {_mm(h - 2 * m)} re S Q".encode())
    media = Array([0, 0, _mm(w + 2 * a), _mm(h + 2 * a)])
    pagina_pdf = Dictionary(
        Type=Name.Page,
        MediaBox=media,
        BleedBox=media,
        TrimBox=Array([_mm(a), _mm(a), _mm(a + w), _mm(a + h)]),
        Resources=risorse,
        Contents=pdf.make_stream(b"\n".join(righe)),
    )
    pdf.pages.append(pikepdf.Page(pdf.make_indirect(pagina_pdf)))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.save(path, static_id=True)  # stessi byte a ogni generazione
    return path
