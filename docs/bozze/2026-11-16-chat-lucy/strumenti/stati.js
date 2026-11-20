// Stati della bozza: conversazione | inizio (conversazione dall'alto) | rilascio | fascicolo | zoom (anche da ?stato=)
(function () {
  const STATI = ["conversazione", "inizio", "rilascio", "fascicolo", "zoom"];
  const body = document.body;
  function imposta(stato) {
    body.dataset.stato = STATI.includes(stato) ? stato : "conversazione";
    const bersaglio = { fascicolo: ".fascicolo", zoom: ".zoom" }[body.dataset.stato];
    if (bersaglio) document.querySelector(bersaglio).focus();
  }
  const conv = document.querySelector(".conversazione");
  const inFondo = () => { conv.scrollTop = body.dataset.stato === "inizio" ? 0 : conv.scrollHeight; };
  imposta(new URLSearchParams(location.search).get("stato"));
  inFondo();
  document.fonts.ready.then(inFondo);
  window.addEventListener("load", inFondo);
  document.addEventListener("click", (e) => {
    const apri = e.target.closest("[data-apri]");
    if (apri) imposta(apri.dataset.apri);
    if (e.target.closest("[data-chiudi]")) imposta("conversazione");
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") imposta("conversazione"); });
  let profondita = 0;
  document.addEventListener("dragenter", (e) => { e.preventDefault(); profondita++; imposta("rilascio"); });
  document.addEventListener("dragover", (e) => e.preventDefault());
  document.addEventListener("dragleave", () => { if (--profondita <= 0) { profondita = 0; imposta("conversazione"); } });
  document.addEventListener("drop", (e) => { e.preventDefault(); profondita = 0; imposta("conversazione"); });
})();
