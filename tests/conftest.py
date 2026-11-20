from pathlib import Path

import pytest

from lucy.fascicolo import Fascicolo
from lucy.prova.pdf_sintetici import pagina

RICETTE = Path(__file__).resolve().parents[2] / "AI prefiight" / "ricette"
W, H = 500, 700


@pytest.fixture
def ricette() -> Path:
    return RICETTE


@pytest.fixture
def fascicolo(tmp_path) -> Fascicolo:
    f = Fascicolo(tmp_path / "Prova")
    pagina(f.radice / "originali" / "buono.pdf", (W, H))
    pagina(f.radice / "originali" / "senza_abbondanza.pdf", (W, H), abbondanza_mm=0)
    return f
