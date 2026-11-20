"""Pagina di riepilogo delle foto (foto/esiti.json → riepilogo.html)."""
import json
from html import escape
from pathlib import Path

B = Path(__file__).parent.parent
esiti = json.loads((B / "foto" / "esiti.json").read_text(encoding="utf-8"))
NOMI = {"a": "A, Banco di prestampa", "b": "B, Foglio di lavoro", "c": "C, Tavolo luminoso", "d": "D, Foglio di lavoro sul tavolo luminoso (B con i colori di C)"}
STATI = {"inizio": "Inizio della giornata", "conversazione": "Conversazione (ultimi messaggi)", "rilascio": "Rilascio dei file", "fascicolo": "Fascicolo", "zoom": "Ingrandimento"}
falliti = [(r["file"], e) for r in esiti for e in r["esiti"] if not e["ok"]]
controlli = sum(len(r["esiti"]) for r in esiti)

parti = []
for v, nome in NOMI.items():
    parti.append(f'<section><h2>{escape(nome)}</h2><p><a href="variante-{v}.html">Apri la bozza</a></p>')
    for s, etichetta in STATI.items():
        parti.append(f"<h3>{etichetta}</h3><div class='riga'>")
        for r in esiti:
            if r["variante"] == v and r["stato"] == s and r["larghezza"] == 1440:
                parti.append(f"<figure><a href='foto/{r['file']}'><img src='foto/{r['file']}' alt='{escape(nome)}, {etichetta}, {r['motore']}' loading='lazy'></a><figcaption>{r['motore']}, 1440 px</figcaption></figure>")
        r1024 = next(r for r in esiti if r["variante"] == v and r["stato"] == s and r["larghezza"] == 1024 and r["motore"] == "webkit")
        parti.append(f"<figure><a href='foto/{r1024['file']}'><img src='foto/{r1024['file']}' alt='{escape(nome)}, {etichetta}, finestra stretta' loading='lazy'></a><figcaption>webkit, 1024 px</figcaption></figure></div>")
    parti.append("</section>")

esito = ("<p class='ok'>Tutti i controlli superati.</p>" if not falliti
         else "<ul>" + "".join(f"<li>{escape(f)}: {escape(e['nome'])} ({escape(str(e['dettaglio']))})</li>" for f, e in falliti) + "</ul>")
html = f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lucy, riepilogo delle bozze</title><link rel="stylesheet" href="comune.css">
<style>
body {{ font-family: "Atkinson Hyperlegible Next", system-ui, sans-serif; background: #F2F2F2; color: #222222; padding: 2rem clamp(1rem, 4vw, 4rem); line-height: 1.5; }}
h1, h2 {{ font-family: "Literata", serif; font-weight: 600; }}
h2 {{ margin-top: 3rem; border-top: 1px solid #CFCFCF; padding-top: 1.5rem; }}
h3 {{ margin: 1.5rem 0 .5rem; font-size: 1rem; }}
.riga {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }}
figure {{ margin: 0; }} img {{ width: 100%; height: auto; border: 1px solid #CFCFCF; }}
figcaption {{ font-size: .85rem; color: #595959; }}
.nota {{ max-width: 75ch; }} a {{ color: #00658F; }} .ok {{ font-weight: 700; }}
</style></head><body>
<h1>Lucy, riepilogo delle bozze</h1>
<p class="nota">{len(esiti)} foto: 3 varianti, 5 stati, Chromium (Chrome ed Edge), Firefox e WebKit (Safari), finestra larga 1440 px e stretta 1024 px. Per ogni foto sono stati controllati: caratteri caricati, nessuno scorrimento orizzontale, contrasto del testo almeno 4,5:1 (WCAG AA) e, nella conversazione, focus visibile da tastiera. Controlli eseguiti: {controlli}.</p>
{esito}
<p class="nota">Da scegliere insieme alla variante: Atkinson Hyperlegible Next disegna lo zero barrato (0), che distingue lo zero dalla O nei nomi dei file ma somiglia al simbolo del diametro Ø, presente nei vostri file (Ø175). Le misure del logo sono di esempio.</p>
{''.join(parti)}
</body></html>
"""
(B / "riepilogo.html").write_text(html, encoding="utf-8")
print("riepilogo.html:", len(esiti), "foto,", len(falliti), "controlli falliti")
