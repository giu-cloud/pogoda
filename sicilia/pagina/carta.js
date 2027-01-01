"use strict";
/* Le carte del sito Phoenician Forecast sopra la carta di Phoenician: zona o paese da inquadrare, modello scelto da solo, tocco -> paese piu' vicino.
   Indirizzo: ?c=lat,lon&z=zoom&n=Nome  e &in=1 quando sta dentro la pagina di un comune. */
(() => {
  const U = new URLSearchParams(location.search), num = s => (s || "").split(",").map(Number), radice = document.baseURI.replace(/carta\/.*$/, "");
  const dentro = U.get("in") === "1", c = num(U.get("c")); if (dentro) document.documentElement.classList.add("dentro");
  const cent = c.length === 2 && c.every(isFinite) ? c : null;
  // il modello lo sceglie la carta: 1 km finche' copre ora e posto, poi ICON-2I, poi ECMWF
  PF.modello = () => {
    if (!IDX || eOnda()) return; const b = map.getBounds(), T = PF.utile || [36.6, 38.8, 11.9, 15.65], su = Math.max(b.getSouth(), T[0]), no = Math.min(b.getNorth(), T[1]), ov = Math.max(b.getWest(), T[2]), es = Math.min(b.getEast(), T[3]), m = map.getCenter(), vuota = no <= su || es <= ov;
    // quanta parte dell'area in vista e' coperta dal modello
    const copre = x => vuota ? m.lat > x[0] && m.lat < x[1] && m.lng > x[2] && m.lng < x[3] : Math.max(0, Math.min(no, x[1]) - Math.max(su, x[0])) * Math.max(0, Math.min(es, x[3]) - Math.max(ov, x[2])) > .8 * (no - su) * (es - ov);
    const k = ORDINE.find(k => { const x = IDX.modelli[k]; return x && istanti(k, t) && copre(x.box) && (CAMPI[S.campo][1] !== "a" || x.gruppi.a?.includes(CAMPI[S.campo][2])); }) || (S.campo === "nevica" ? "ph1" : "ecmwf");
    if (k !== mod) { mod = k; ridisegna(true); }
  };
  const inquadra = k => { const b = PF.zone[k]; map.fitBounds([[b[0], b[2]], [b[1], b[3]]], {animate: false, paddingTopLeft: [6, dentro ? 60 : 100], paddingBottomRight: [6, 16]}); };
  const accesa = k => document.querySelectorAll("#zone a[data-z]").forEach(a => a.dataset.z === k ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
  /* temporali: se a quest'ora non ce ne sono lo dice, e porta alla prossima ora in cui ce ne sono */
  PF.tempo = () => {
    let e = document.querySelector(".quando"); const lista = () => { const P = IDX.modelli.ph1, I = IDX.modelli.icon, E = IDX.modelli.ecmwf, r = []; if (P?.tmpx) P.t.forEach((x, i) => { if (P.tmpx[i] >= 0) r.push([x, P.tmpx[i]]); }); const g = r.length ? r[r.length - 1][0] : 0; if (I?.tmpx) I.t.forEach((x, i) => { if (x > g) r.push([x, I.tmpx[i]]); }); const f = r.length ? r[r.length - 1][0] : 0; if (E?.tmpx) E.t.forEach((x, i) => { if (x > f) r.push([x, E.tmpx[i]]); }); return r; };
    const neve = S.campo === "nevica", P1 = IDX?.modelli.ph1;
    const L = IDX && S.campo === "temporali" ? lista() : neve && P1?.nevx ? P1.t.map((x, i) => [x, Math.max(0, P1.nevx[i])]) : []; if (!L.length) { e && e.remove(); return; }
    const p = L.filter(x => x[0] >= t - 31), qui = p[0]; if (qui && qui[1] && Math.abs(qui[0] - t) < 95) { e && e.remove(); return; }
    if (!e) { e = document.createElement("div"); e.className = "quando"; document.getElementById("vista").append(e); }
    const n = p.find(x => x[1]), f = n && new Intl.DateTimeFormat("it-IT", {weekday: "long", day: "numeric", hour: "2-digit", timeZone: "Europe/Rome"}).format(new Date(n[0] * 6e4));
    e.innerHTML = "<span></span>"; e.firstChild.textContent = neve ? (n ? "Nessuna neve in caduta a quest'ora." : "Nessuna neve in arrivo nei prossimi giorni.") : n ? "Nessun temporale previsto a quest'ora." : "Nessun temporale previsto nei prossimi giorni.";
    if (n) { const b = document.createElement("button"); b.textContent = (neve ? "Neve " : ["", "Possibili ", "Probabili ", "Forti "][n[1]]) + f.replace(/,? (alle )?(ore )?(\d\d)$/, ", ore $3"); b.onclick = () => vai(n[0]); e.append(b); }
  };
  /* sito del tempo: i pulsanti in alto dicono che cosa colorare */
  PF.campi = () => document.querySelectorAll("#campi button").forEach(b => { const si = b.dataset.k === S.campo; b.setAttribute("aria-pressed", si); });
  PF.parti = () => {
    const c0 = campo; campo = k => { c0(k); if (PF.modello) PF.modello(); PF.tempo(); PF.campi(); }; const v0 = vai; vai = (...a) => { v0(...a); PF.tempo(); }; setTimeout(PF.tempo, 0);
    if (PF.faccia === "mare") { if (CAMPI[U.get("campo")]) S.campo = U.get("campo"); document.querySelectorAll("#campi button").forEach(b => { b.hidden = !!ONDA[b.dataset.k] && !IDX.modelli.onde?.gruppi[CAMPI[b.dataset.k][1]]; b.onclick = () => campo(b.dataset.k); }); PF.campi(); }
    if (PF.faccia === "tempo") { S.campo = CAMPI[U.get("campo")] ? U.get("campo") : "vento"; const c = CAMPI[S.campo]; if (c[1] === "a" && !IDX.modelli[mod].gruppi.a?.includes(c[2])) mod = istanti("icon", t) ? "icon" : "ecmwf"; document.querySelectorAll("#campi button").forEach(b => { if (b.dataset.k === "nevica") b.hidden = !Object.values(IDX.modelli).some(m => m.gruppi.a?.includes("nev")); b.onclick = () => campo(b.dataset.k); }); if (S.campo === "nevica") mod = "ph1"; if (!IDX.modelli[mod]?.gruppi.a?.includes(CAMPI[S.campo][2]) && CAMPI[S.campo][1] === "a") { S.campo = "vento"; } PF.campi(); }
    if (cent) {
      map.setView(cent, +U.get("z") || 10.2, {animate: false});
      if (U.get("n")) L.marker(cent, {interactive: false, keyboard: false, icon: L.divIcon({className: "", iconSize: [0, 0], html: `<div class="qua"></div>`})}).addTo(map).getElement().firstChild.textContent = U.get("n");
    } else { inquadra(PF.zona); accesa(PF.zona); }
    map.on("moveend", PF.modello); if (PF.faccia === "tempo") map.on("click", e => vicino(e.latlng.lat, e.latlng.lng));
  };
  let luoghi = null;
  async function vicino(la, lo) {
    if (!luoghi) luoghi = fetch(radice + "luoghi.json").then(r => r.json()).catch(() => null); const d = await luoghi; if (!d) return;
    let r = 1e9, q = null; const k = Math.cos(la * Math.PI / 180);
    for (const l of d.l) { if (!l[5]) continue; const x = Math.hypot(l[2] - la, (l[3] - lo) * k) * 111; if (x < r) { r = x; q = l; } }
    let e = document.querySelector(".apri"); if (!q || r > 30) { e && e.remove(); return; }
    if (!e) { e = document.createElement("div"); e.className = "apri"; document.getElementById("vista").append(e); }
    e.innerHTML = "<span><b></b><small></small></span><a target='_top'>Apri la pagina</a>"; e.querySelector("b").textContent = q[0]; e.querySelector("small").textContent = r < 1.5 ? "qui" : "il paese più vicino, a " + Math.round(r) + " km"; e.querySelector("a").href = radice + q[1] + "/";
  }
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("#zone a[data-z]").forEach(a => a.addEventListener("click", e => { e.preventDefault(); inquadra(a.dataset.z); accesa(a.dataset.z); if (!dentro && !cent) try { history.replaceState(null, "", a.href); } catch (e) {} }));
    const b = document.createElement("div"); b.style.display = "contents"; b.className = "pm"; b.innerHTML = '<button aria-label="Ingrandisci">+</button><button aria-label="Rimpicciolisci">−</button>'; document.querySelector(".bott").append(b);
    const [p, m] = b.children; p.onclick = () => map.zoomIn(1); m.onclick = () => map.zoomOut(1);
  });
})();

/* La carta d'Italia: i riquadri delle aree a circa 1 km, si toccano e si entra. */
addEventListener("load", () => {
  (PF.riquadri || []).forEach(([nome, s, n, o, e, via]) => {
    const r = L.rectangle([[s, o], [n, e]], {color: "#08264D", weight: 2.5, fillColor: "#FBFBF8", fillOpacity: .08}).addTo(map);
    r.bindTooltip(nome + " · 1 km ›", {permanent: true, direction: "center", interactive: true, className: "riq"});
    const vai = x => { L.DomEvent.stopPropagation(x); location.href = via; };
    r.on("click", vai); r.getTooltip().on("click", vai);
  });
});
