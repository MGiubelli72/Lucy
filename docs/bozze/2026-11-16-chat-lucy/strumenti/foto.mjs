// Foto delle bozze su Chromium, Firefox e WebKit, con controlli di caratteri, contrasto, larghezza e focus.
import { chromium, firefox, webkit } from "playwright";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const QUI = dirname(fileURLToPath(import.meta.url));
const BOZZE = join(QUI, "..");
const FOTO = join(BOZZE, "foto");
mkdirSync(FOTO, { recursive: true });

const VARIANTI = (process.env.VARIANTI || "a,b,c,d").split(",");
const STATI = ["conversazione", "inizio", "rilascio", "fascicolo", "zoom"];
const MOTORI = { chromium, firefox, webkit };
const FINESTRE = [{ width: 1440, height: 900 }, { width: 1024, height: 768 }];

// testi da controllare (stato in cui sono visibili)
const CONTRASTO = {
  conversazione: [".lucy .testo p", ".operatore .testo p", ".chi", ".rapida", ".invia", ".fascicolo-link", ".fonte"],
  inizio: [".lucy .testo li", ".file"],
  fascicolo: [".fascicolo h2", ".fascicolo-sotto", ".fascicolo .stato", ".scarica a"],
  zoom: [".zoom-misure", ".zoom .chiudi"],
};

async function controlli(page, stato) {
  return page.evaluate(async ({ stato, selettori }) => {
    await document.fonts.ready;
    const esiti = [];
    const ok = (nome, vero, dettaglio = "") => esiti.push({ nome, ok: !!vero, dettaglio });
    const rgb = (s) => (s.match(/[\d.]+/g) || []).map(Number);
    const lum = ([r, g, b]) => {
      const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
      return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
    };
    const fondo = (el) => {
      for (let e = el; e; e = e.parentElement) {
        const c = rgb(getComputedStyle(e).backgroundColor);
        if (c.length >= 3 && (c.length === 3 || c[3] > 0.5)) return c.slice(0, 3);
      }
      return [255, 255, 255];
    };
    const caricato = (fam) => [...document.fonts].some((f) => f.family.replace(/"/g, "") === fam && f.status === "loaded");
    ok("carattere Literata caricato", caricato("Literata"));
    ok("carattere Atkinson caricato", caricato("Atkinson Hyperlegible Next"));
    const imgs = [...document.images].filter((i) => i.offsetParent !== null || getComputedStyle(i).position === "fixed");
    ok("immagini visibili decodificate", imgs.every((i) => i.complete && i.naturalWidth > 0));
    if (stato === "inizio") {
      ok("elenco dei 12 file nel copione", document.querySelectorAll(".elenco-file li").length === 12,
         String(document.querySelectorAll(".elenco-file li").length));
      ok("conversazione mostrata dall'inizio", document.querySelector(".conversazione").scrollTop === 0);
    }
    if (stato === "conversazione") {
      const sfondi = [...document.querySelectorAll(".rapida")].map((b) => getComputedStyle(b).backgroundColor + getComputedStyle(b).color);
      ok("risposte rapide con lo stesso peso", new Set(sfondi).size === 1, sfondi.join(" | "));
      const t = getComputedStyle(document.querySelector(".testata"));
      ok("testata separata dalla conversazione", t.borderBottomStyle !== "none" ||
         t.backgroundColor !== getComputedStyle(document.querySelector(".conversazione")).backgroundColor);
      const ta = document.querySelector("textarea");
      const ph = getComputedStyle(ta, "::placeholder");
      const pc = rgb(ph.color).slice(0, 3), op = parseFloat(ph.opacity || "1");
      const bg = fondo(ta);
      const mix = pc.map((c, i) => c * op + bg[i] * (1 - op));
      const rr = (Math.max(lum(mix), lum(bg)) + 0.05) / (Math.min(lum(mix), lum(bg)) + 0.05);
      ok("contrasto testo guida del campo", rr >= 4.5, rr.toFixed(2));
    }
    ok("nessuno scorrimento orizzontale", document.documentElement.scrollWidth <= window.innerWidth,
       `${document.documentElement.scrollWidth} > ${window.innerWidth}`);

    for (const sel of selettori) {
      const el = [...document.querySelectorAll(sel)].find((e) => e.offsetParent !== null || getComputedStyle(e).position === "fixed");
      if (!el) { ok(`contrasto ${sel}`, false, "elemento non visibile"); continue; }
      const a = lum(rgb(getComputedStyle(el).color).slice(0, 3)), b = lum(fondo(el));
      const r = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      ok(`contrasto ${sel}`, r >= 4.5, r.toFixed(2));
    }
    return esiti;
  }, { stato, selettori: CONTRASTO[stato] || [] });
}

async function focusVisibile(page) {
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  return page.evaluate(() => {
    const el = document.activeElement;
    const s = getComputedStyle(el);
    return { ok: el !== document.body && (s.outlineStyle !== "none" || (s.boxShadow && s.boxShadow !== "none")),
             dettaglio: el.textContent.trim().slice(0, 30) };
  });
}

const risultati = [];
let falliti = 0;
for (const [nomeMotore, motore] of Object.entries(MOTORI)) {
  const browser = await motore.launch();
  for (const finestra of FINESTRE) {
    const page = await browser.newPage({ viewport: finestra });
    for (const v of VARIANTI) {
      for (const stato of STATI) {
        const url = pathToFileURL(join(BOZZE, `variante-${v}.html`)).href + `?stato=${stato}`;
        // "inizio": finestra alta, per vedere tutta la giornata (anche l'elenco dei 12 file)
        await page.setViewportSize(stato === "inizio" ? { width: finestra.width, height: 2400 } : finestra);
        await page.goto(url);
        await page.evaluate(async () => {
          await document.fonts.ready;
          await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
        });
        const file = `${v}-${stato}-${nomeMotore}-${finestra.width}.png`;
        await page.screenshot({ path: join(FOTO, file) });
        const esiti = await controlli(page, stato);
        if (stato === "conversazione") {
          const f = await focusVisibile(page);
          esiti.push({ nome: "focus visibile dopo tre Tab", ...f });
        }
        for (const e of esiti) if (!e.ok) { falliti++; console.log(`FALLITO ${file}: ${e.nome} (${e.dettaglio})`); }
        risultati.push({ variante: v, stato, motore: nomeMotore, larghezza: finestra.width, file, esiti });
      }
    }
    await page.close();
  }
  await browser.close();
}
writeFileSync(join(FOTO, "esiti.json"), JSON.stringify(risultati, null, 2));
console.log(`${risultati.length} foto, ${falliti} controlli falliti`);
process.exit(falliti ? 1 : 0);
