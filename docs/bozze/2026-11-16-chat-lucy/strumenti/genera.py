"""Unisce markup comune, base e CSS della variante in variante-<x>.html (bozze statiche)."""
from pathlib import Path

QUI = Path(__file__).parent
OUT = QUI.parent
TITOLI = {"a": "Banco di prestampa", "b": "Foglio di lavoro", "c": "Tavolo luminoso", "d": "Foglio di lavoro sul tavolo luminoso"}

markup = (QUI / "markup.html").read_text(encoding="utf-8")
base = (QUI / "base.css").read_text(encoding="utf-8")
js = (QUI / "stati.js").read_text(encoding="utf-8")
for v, titolo in TITOLI.items():
    css = (QUI / f"variante-{v}.css").read_text(encoding="utf-8")
    html = f"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lucy, bozza {v.upper()}: {titolo}</title>
<link rel="stylesheet" href="comune.css">
<style>
{base}
{css}
</style>
</head>
<body class="variante-{v}">
{markup}
<script>
{js}
</script>
</body>
</html>
"""
    (OUT / f"variante-{v}.html").write_text(html, encoding="utf-8")
    print("scritta", f"variante-{v}.html")
