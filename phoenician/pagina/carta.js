"use strict";
/* La carta: costa, rilievo, fondali, segnalamenti, nomi. Le forme stanno in coordinate "mondo" allo zoom 12 riferite a un
   punto fisso (OX, OY): si calcolano una volta e poi si spostano con una trasformazione, cosi' zoom e trascinamento sono rapidi. */
const Q = id => document.getElementById(id);
const B = PF.base, D = PF.dati;
const Z0 = 12, M0 = 256 * 2 ** Z0;
const wx = lon => (lon + 180) / 360 * M0;
const wy = lat => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * M0; };
const OX = wx(13.4), OY = wy(38.2);
const LIMITI = PF.limiti || [[34.9, 7.6], [42.0, 19.2]];

const map = L.map("map", {zoomControl: false, attributionControl: false, zoomSnap: 0, zoomDelta: 1, wheelPxPerZoomLevel: 90, minZoom: 5.6, maxZoom: 14.5,
  maxBounds: PF.fuori || [[33.6, 5.6], [43.2, 21.2]], maxBoundsViscosity: .8, tap: true, bounceAtZoomLimits: false, fadeAnimation: true});
for (const [n, z] of [["fondali", 205], ["terra", 215], ["rilievo", 220], ["campo", 300], ["segni", 350], ["frecce", 400]]) {
  const p = map.createPane(n); p.style.zIndex = z; p.style.pointerEvents = "none";
}

/* ---- una tela che copre la vista con un margine, e durante lo zoom si deforma invece di sparire (come il disegnatore di Leaflet) */
const Tela = L.Layer.extend({
  initialize(pane, f, margine = .22) { this._p = pane; this._f = f; this._m = margine; },
  onAdd() {
    const c = this._c = L.DomUtil.create("canvas", "leaflet-zoom-animated", map.getPane(this._p));
    c.style.transformOrigin = "0 0";
    map.on("moveend resize viewreset", this.rifai, this).on("zoom", this._zoom, this).on("zoomanim", this._anim, this);
    this.rifai();
  },
  onRemove() { this._c.remove(); map.off("moveend resize viewreset", this.rifai, this).off("zoom", this._zoom, this).off("zoomanim", this._anim, this); },
  _tr(centro, z) {
    const s = map.getZoomScale(z, this._z), meta = map.getSize().multiplyBy(.5 + this._m);
    L.DomUtil.setTransform(this._c, meta.multiplyBy(-s).add(map.project(this._ce, z)).subtract(map._getNewPixelOrigin(centro, z)), s);
  },
  _zoom() { if (this._ce) this._tr(map.getCenter(), map.getZoom()); },
  _anim(e) { if (this._ce) this._tr(e.center, e.zoom); },
  rifai() {
    const sz = map.getSize(); if (!sz.x || !sz.y) return;
    this._ce = map.getCenter(); this._z = map.getZoom();
    const W = Math.ceil(sz.x * (1 + 2 * this._m)), H = Math.ceil(sz.y * (1 + 2 * this._m)), r = Math.min(2, devicePixelRatio || 1), c = this._c;
    if (c.width !== Math.round(W * r) || c.height !== Math.round(H * r)) { c.width = Math.round(W * r); c.height = Math.round(H * r); c.style.width = W + "px"; c.style.height = H + "px"; }
    this._tr(this._ce, this._z);
    this.disegna();
  },
  disegna() {
    if (!this._ce) return;
    const c = this._c, r = Math.min(2, devicePixelRatio || 1), x = c.getContext("2d"), sz = map.getSize();
    const W = c.width / r, H = c.height / r, s = 2 ** (this._z - Z0), p = map.project(this._ce, this._z);
    const v = {x, W, H, r, s, z: this._z, x0: p.x - W / 2, y0: p.y - H / 2,
      px: lon => wx(lon) * s - v.x0, py: lat => wy(lat) * s - v.y0,
      lonDi: a => (a + v.x0) / s / M0 * 360 - 180, latDi: b => Math.atan(Math.sinh(Math.PI * (1 - 2 * (b + v.y0) / s / M0))) * 180 / Math.PI,
      mondo() { x.setTransform(s * r, 0, 0, s * r, (OX * s - v.x0) * r, (OY * s - v.y0) * r); },
      schermo() { x.setTransform(r, 0, 0, r, 0, 0); }};
    v.o = v.lonDi(0); v.e = v.lonDi(W); v.n = v.latDi(0); v.su = v.latDi(H);
    v.mpp = 156543.03 * Math.cos(this._ce.lat * Math.PI / 180) / 2 ** this._z;
    v.schermo(); x.globalAlpha = 1; x.globalCompositeOperation = "source-over"; x.clearRect(0, 0, W, H);
    this._f(v);
  }
});

/* ---- file: una richiesta sola per ciascuno */
const _json = new Map();
function json(u) { if (!_json.has(u)) _json.set(u, fetch(u).then(r => r.ok ? r.json() : null).catch(() => { _json.delete(u); return null; })); return _json.get(u); }
const nomeT = (la, lo) => (la >= 0 ? "N" : "S") + String(Math.abs(la)).padStart(2, "0") + (lo >= 0 ? "E" : "W") + String(Math.abs(lo)).padStart(3, "0");
function traccia(path, q, f, chiudi) {   // differenze intere (lat, lon) -> tracciato in coordinate mondo
  let a = 0, o = 0;
  for (let i = 0; i < q.length; i += 2) { a += q[i]; o += q[i + 1]; const X = wx(o / f) - OX, Y = wy(a / f) - OY; i ? path.lineTo(X, Y) : path.moveTo(X, Y); }
  if (chiudi) path.closePath();
}
const punti = (q, f) => { const p = []; let a = 0, o = 0; for (let i = 0; i < q.length; i += 2) { a += q[i]; o += q[i + 1]; p.push([a / f, o / f]); } return p; };

/* ---- costa: da lontano quella leggera, da vicino quella fine a tessere di un grado */
let costaL = null; const costaF = new Map();
json(PF.costa || "costa_60.json").then(d => { if (!d) return; costaL = {p: new Path2D(), l: new Path2D()}; d.poligoni.forEach(an => an.forEach(a => traccia(costaL.p, a, d.f, true))); d.linee.forEach(a => traccia(costaL.l, a, d.f)); rifaiBase(); });
const TESS = PF.tessere || [35, 42, 7, 20];
function tessereIn(v, k = 0) { const t = []; for (let a = Math.floor(v.su - k); a <= Math.floor(v.n + k); a++) for (let o = Math.floor(v.o - k); o <= Math.floor(v.e + k); o++) if (a >= TESS[0] && a < TESS[1] && o >= TESS[2] && o < TESS[3]) t.push([a, o]); return t; }
const FINE_Z = 8.6;
function terre(v) {   // i tracciati della terra da usare in questa vista
  if (v.z < FINE_Z) return costaL ? [costaL] : [];
  const t = []; let manca = false;
  for (const [a, o] of tessereIn(v)) {
    const k = nomeT(a, o);
    if (!costaF.has(k)) {
      costaF.set(k, null);
      json(B + "costa/" + k + ".json").then(d => { const c = {p: new Path2D(), l: new Path2D(), ok: 1}; if (d) { d.p.forEach(q => traccia(c.p, q, 1e5, true)); d.l.forEach(q => traccia(c.l, q, 1e5)); } costaF.set(k, c); rifaiBase(); });
    }
    const c = costaF.get(k); c ? t.push(c) : manca = true;
  }
  return manca && costaL ? [costaL] : t;
}
const S = {rilievo: false, carta: true, fondali: true, fari: true, rotte: true, zone: true, stile: "particelle", isobare: false, fasce: false, campo: "vento", onda: "creste"};
const tela = {};
tela.terra = new Tela("terra", v => {
  v.mondo(); v.x.fillStyle = "#f3f0e8";
  for (const c of terre(v)) v.x.fill(c.p, "nonzero");
});
let _rb = 0;
function rifaiBase() { if (_rb) return; _rb = requestAnimationFrame(() => { _rb = 0; for (const k of ["terra", "campo", "segni"]) if (tela[k] && tela[k]._c) tela[k].disegna(); }); }

/* ---- rilievo e fondali: tessere da 512 */
const VUOTA = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==";
const tess = (u, p, mz, fini) => L.tileLayer(B + u + "/{z}/{x}/{y}.webp", {pane: p, tileSize: 512, zoomOffset: -1, minZoom: 5, maxZoom: 15, minNativeZoom: 6, maxNativeZoom: mz, bounds: fini || LIMITI, errorTileUrl: VUOTA, keepBuffer: 1, updateWhenZooming: false});
const rilievo = L.layerGroup([tess("r", "rilievo", 11), tess("r", "rilievo", 12, PF.fini?.[0] || [[37.4, 11.8], [39.05, 15.85]]), tess("r", "rilievo", 13, PF.fini?.[1] || [[37.95, 12.95], [38.32, 13.72]])]);
rilievo.getLayers()[0].options.maxZoom = 15;
rilievo.getLayers()[1].options.minZoom = 11.5; rilievo.getLayers()[2].options.minZoom = 12.5;
const fondali = tess("f", "fondali", 11);
function accendi() {
  S.rilievo ? rilievo.addTo(map) : rilievo.remove();
  S.carta && S.fondali ? fondali.addTo(map) : fondali.remove();
}

/* ---- carta nautica */
let gen = null; const tcarta = new Map();
function caricaCarta() {
  if (!gen) json(B + "carta/generale.json").then(d => {
    if (!d || gen) return;
    gen = {fer: new Path2D(), zone: [], fari: d.fari};
    d.linee.forEach(l => traccia(gen.fer, l[2], 1e4));
    d.zone.forEach(z => { const p = new Path2D(); z[4].forEach(a => traccia(p, a, 1e5, true)); gen.zone.push({c: z[0], nome: z[1], reg: z[2], let: z[3], p, an: z[4], b: z[5], grande: z[0] === "parco" && z[5][1] - z[5][0] > .5 && z[5][3] - z[5][2] > .5}); });
    gen.zone.sort((a, b) => (b.b[1] - b.b[0]) - (a.b[1] - a.b[0]));
    rifaiBase();
  });
}
function cartaT(a, o) {
  const k = nomeT(a, o);
  if (!tcarta.has(k)) {
    tcarta.set(k, null);
    json(B + "carta/" + k + ".json").then(d => {
      const t = {iso: {}, ln: [], pt: []};
      if (d) {
        for (const l in d.iso) { const p = new Path2D(), e = []; d.iso[l].forEach(q => { traccia(p, q, 1e4); if (q.length > 40) { const m = punti(q, 1e4); e.push(m[m.length >> 1]); } }); t.iso[l] = {p, e}; }
        d.ln.forEach(l => { const p = new Path2D(); traccia(p, l[2], 1e5); t.ln.push([l[0], l[1], p]); });
        t.pt = d.pt;
      }
      tcarta.set(k, t); rifaiBase();
    });
  }
  return tcarta.get(k);
}
const MAG = "#b0127a", NERO = "#1f2d3a", ROS = "#e53935", VER = "#2e9e4f", GIA = "#f4c430", BIA = "#f2c94c";
const COLL = {W: BIA, Y: BIA, R: ROS, G: VER};
function simbolo(x, m, a, b, u) {   // i simboli di Shift: forme semplici, codice IALA A
  const t = m[0], c = m[4] || "", P = Math.PI;
  const giro = (k, r, f) => { x.beginPath(); x.arc(a, k, r, 0, 2 * P); x.fillStyle = f; x.fill(); };
  const lin = (x1, y1, x2, y2, w, f) => { x.beginPath(); x.moveTo(x1, y1); x.lineTo(x2, y2); x.lineWidth = w; x.strokeStyle = f; x.stroke(); };
  const pol = (q, f) => { x.beginPath(); q.forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])); x.closePath(); x.fillStyle = f; x.fill(); };
  const ret = (X, Y, w, h, f) => { x.fillStyle = f; x.fillRect(X, Y, w, h); };
  if (/^light|landmark/.test(t)) {
    const an = -P / 4, len = (t === "light_major" || t === "light_vessel" ? 1.6 : 1.15) * u, cx = a + Math.cos(an) * len * .62, cy = b + Math.sin(an) * len * .62, r = len * .34;
    x.beginPath(); x.moveTo(a, b); x.lineTo(cx - Math.sin(an) * r, cy + Math.cos(an) * r); x.arc(cx, cy, r, an + P / 2, an - P / 2, true); x.closePath(); x.fillStyle = "rgba(176,18,122,.88)"; x.fill();
    giro(b, .19 * u, NERO);
  } else if (/lateral/.test(t)) {
    const port = c.startsWith("port") || c === "preferred_channel_starboard", be = t.startsWith("beacon"), y = be ? b - .55 * u : b, w = .62 * u, h = .85 * u;
    if (be) lin(a, b, a, y, .12 * u, NERO);
    port ? ret(a - w / 2, y - h, w, h, ROS) : pol([[a - w * .6, y], [a + w * .6, y], [a, y - h * 1.1]], VER);
    giro(b, .16 * u, NERO);
  } else if (/cardinal/.test(t)) {
    const w = .5 * u, h = .9 * u, y = b - h, f = {north: [NERO, GIA], south: [GIA, NERO], east: [NERO, GIA, NERO]}[c] || [GIA, NERO, GIA];
    f.forEach((k, i) => ret(a - w / 2, y + h * i / f.length, w, h / f.length + .3, k));
    const s = .26 * u, cono = (q, su) => pol(su ? [[a - s, q], [a + s, q], [a, q - s * 1.3]] : [[a - s, q - s * 1.3], [a + s, q - s * 1.3], [a, q]], NERO), y0 = y - .08 * u, y1 = y0 - .42 * u;
    ({north: [1, 1], south: [0, 0], east: [0, 1]}[c] || [1, 0]).forEach((k, i) => cono(i ? y1 : y0, k));
  } else if (/isolated_danger/.test(t)) { const w = .55 * u, h = .85 * u; ret(a - w / 2, b - h, w, h, NERO); ret(a - w / 2, b - h * .62, w, h * .3, ROS); giro(b - h - .2 * u, .14 * u, NERO); giro(b - h - .52 * u, .14 * u, NERO); }
  else if (/safe_water/.test(t)) { const r = .38 * u; giro(b - r, r, ROS); ret(a - r * .18, b - 2 * r, r * .36, 2 * r, "#fff"); giro(b - 2 * r - .22 * u, .15 * u, ROS); }
  else if (/special_purpose|installation|mooring/.test(t)) { const s = .3 * u, y = b - .55 * u; giro(y, .36 * u, GIA); lin(a - s, y - s, a + s, y + s, .1 * u, NERO); lin(a - s, y + s, a + s, y - s, .1 * u, NERO); }
  else if (t === "wreck") { const w = .7 * u; lin(a - w, b, a + w, b, .11 * u, NERO); for (const k of [-1, 0, 1]) lin(a + k * w * .5, b - .3 * u, a + k * w * .5, b + .3 * u, .09 * u, NERO); }
  else if (/^rock|obstruction|foul/.test(t)) { const s = .4 * u; lin(a - s, b, a + s, b, .1 * u, NERO); lin(a, b - s, a, b + s, .1 * u, NERO); }
  else if (/harbour|small_craft|berth/.test(t) && t !== "anchor_berth") { giro(b, .42 * u, "#1565c0"); lin(a, b - .25 * u, a, b + .22 * u, .08 * u, "#fff"); x.beginPath(); x.arc(a, b + .05 * u, .22 * u, .35, P - .35); x.lineWidth = .08 * u; x.strokeStyle = "#fff"; x.stroke(); }
  else if (/anchor/.test(t)) { const s = .45 * u; lin(a, b - s, a, b + s, .11 * u, MAG); lin(a - s * .5, b - s * .55, a + s * .5, b - s * .55, .11 * u, MAG); x.beginPath(); x.arc(a, b + s * .3, s * .8, .2, P - .2); x.lineWidth = .11 * u; x.strokeStyle = MAG; x.stroke(); }
  else return false;
  return true;
}
const visti = [];   // i segnalamenti disegnati, per il tocco
function nautica(v, libero) {
  const {x, s} = v, lw = w => w / s;
  caricaCarta(); visti.length = 0;
  v.mondo(); x.lineJoin = "round";
  const tt = v.mpp < 1000 ? tessereIn(v).map(q => cartaT(...q)).filter(Boolean) : [];
  if (S.fondali) {
    const min = v.mpp < 60 ? 10 : v.mpp < 250 ? 20 : 50;
    for (const t of tt) for (const l of [20, 50, 200]) if (l >= min && t.iso[l]) { x.strokeStyle = l >= 200 ? "rgba(94,134,163,.5)" : "rgba(94,134,163,.78)"; x.lineWidth = lw(l <= 20 ? 1 : .8); x.stroke(t.iso[l].p); }
  }
  if (S.zone && gen) for (const z of gen.zone) {
    if (z.b[1] < v.su || z.b[0] > v.n || z.b[3] < v.o || z.b[2] > v.e) continue;
    if ((z.b[1] - z.b[0]) / 360 * M0 * s < 3) continue;
    const [li, fi, w, tr] = {tiro: ["#d50000", "rgba(213,0,0,.15)", 1.8, 0], vietata: ["#c62828", "rgba(213,0,0,.10)", 1.4, 0], regole: ["#ef6c00", "rgba(239,108,0,.06)", 1.2, 1], parco: [z.grande ? "rgba(46,125,50,.4)" : "rgba(46,125,50,.75)", null, .9, 1], traffico: [null, "rgba(176,18,122,.16)", 0, 0], ancoraggio: [MAG, null, 1.1, 1]}[z.c];
    if (fi) { x.fillStyle = fi; x.fill(z.p, "evenodd"); }
    if (li) { x.strokeStyle = li; x.lineWidth = lw(w); x.setLineDash(tr ? [lw(8), lw(5)] : []); x.stroke(z.p); x.setLineDash([]); }
  }
  if (S.rotte) {
    if (gen) { const [w, a, d] = v.mpp >= 1500 ? [.6, .3, 5] : v.mpp >= 400 ? [.8, .38, 8] : [1.2, .5, 12]; x.strokeStyle = `rgba(57,73,171,${a})`; x.lineWidth = lw(w); x.setLineDash([lw(d), lw(d * .6)]); x.stroke(gen.fer); x.setLineDash([]); }
    if (v.mpp < 400) for (const t of tt) for (const [k, , p] of t.ln) { x.strokeStyle = `rgba(176,18,122,${k === "TSL" ? .7 : k === "CAB" ? .42 : .6})`; x.lineWidth = lw(k === "TSL" ? 1.4 : 1); x.setLineDash(k === "TSL" ? [] : [lw(5), lw(5)]); x.stroke(p); x.setLineDash([]); }
  }
  v.schermo();
  if (S.zone && gen && v.mpp < 120) { x.font = "700 13px system-ui"; x.textAlign = "center"; x.textBaseline = "middle"; for (const z of gen.zone) if (z.let) { const q = punti(z.an[0], 1e5), a = v.px(q.reduce((k, p) => k + p[1], 0) / q.length), b = v.py(q.reduce((k, p) => k + p[0], 0) / q.length); if (a > 0 && b > 0 && a < v.W && b < v.H) { x.fillStyle = z.c === "vietata" ? "#c62828" : "#ef6c00"; x.fillText(z.let, a, b); } } }
  if (S.fondali && v.mpp < 150) { x.font = "10px system-ui"; x.textAlign = "center"; x.textBaseline = "middle"; for (const t of tt) for (const l of [20, 50, 200]) if (t.iso[l]) for (const e of t.iso[l].e) { const a = v.px(e[1]), b = v.py(e[0]); if (a > 0 && b > 0 && a < v.W && b < v.H && libero(a - 12, b - 7, 24, 14)) { x.strokeStyle = "rgba(227,239,244,.95)"; x.lineWidth = 3; x.strokeText(l, a, b); x.fillStyle = "#4d7794"; x.fillText(l, a, b); } } }
  if (!S.fari) return;
  const u = v.mpp > 300 ? 9 : v.mpp > 90 ? 11 : 13.5, VIC = 260, lista = [];
  if (v.mpp < VIC) for (const t of tt) for (const p of t.pt) lista.push(p); else if (gen && v.mpp < 1300) lista.push(...gen.fari);
  lista.sort((a, b) => (b[0] === "light_major") - (a[0] === "light_major"));
  x.lineCap = "butt";
  for (const m of lista) {
    const a = v.px(m[2]), b = v.py(m[1]); if (a < -50 || b < -50 || a > v.W + 50 || b > v.H + 50) continue;
    if (v.mpp > 110 && /^(harbour|small_craft|berth|wreck|rock|obstruction|foul|anchor)/.test(m[0]) && !(m[0] === "harbour" && v.mpp < 180)) continue;
    if (m[6].length && v.mpp < 110) for (const [s0, s1, c] of m[6]) {   // rilevamenti dal mare: si disegnano a +180 gradi
      const da = (s0 + 90) * Math.PI / 180; let am = ((s1 - s0) % 360 + 360) % 360; if (am < .5) am = 360;
      x.beginPath(); x.arc(a, b, 38, da, da + am * Math.PI / 180); x.lineWidth = 2; x.strokeStyle = COLL[c] || BIA; x.stroke();
      x.setLineDash([4, 4]); x.lineWidth = .7; x.strokeStyle = "rgba(31,45,58,.4)";
      for (const g of [da, da + am * Math.PI / 180]) { x.beginPath(); x.moveTo(a, b); x.lineTo(a + Math.cos(g) * 46, b + Math.sin(g) * 46); x.stroke(); } x.setLineDash([]);
    }
    if (!simbolo(x, m, a, b, u)) continue;
    visti.push([a, b, m]);
    if (m[5] && (m[0] === "light_major" ? v.mpp < 700 : v.mpp < 55)) {
      const t = (m[0] === "light_major" && m[3] && v.mpp < 200 ? m[3] + "  " : "") + m[5]; x.font = "600 10.5px system-ui"; const w = x.measureText(t).width;
      if (libero(a + u * .9, b - u * 1.4, w, 13)) { x.textAlign = "left"; x.textBaseline = "top"; x.strokeStyle = "rgba(255,255,255,.85)"; x.lineWidth = 2.5; x.strokeText(t, a + u * .9, b - u * 1.4); x.fillStyle = MAG; x.fillText(t, a + u * .9, b - u * 1.4); }
    }
  }
}

/* ---- nomi */
let nomi = null;
const ITA = {Genoa: "Genova", Milan: "Milano", Turin: "Torino", Florence: "Firenze", Nice: "Nizza", Padua: "Padova", Venice: "Venezia", "Reggio nell'Emilia": "Reggio Emilia", "Cap Corse": "Capo Corso", "Gulf of Venice": "Golfo di Venezia", Rome: "Roma", Naples: "Napoli", Syracuse: "Siracusa", Tunis: "Tunisi", "La Goulette": "La Goletta", Bizerte: "Biserta", Sousse: "Susa", "Strait of Messina": "Stretto di Messina", "Isola di Sicilia": "Sicilia", Sicily: "Sicilia", "Gulf of Taranto": "Golfo di Taranto", "Gulf of Naples": "Golfo di Napoli", "Aeolian Islands": "Isole Eolie", "Cheradi Islands": "Isole Cheradi", "Phlegrean Islands": "Isole Flegree", "Maltese Islands": "Malta", "Gulf of Tunis": "Golfo di Tunisi", "Cani Islands": "Isole Cani", "Linosa Island": "Linosa", "Comino Island": "Comino", "Zembra Island": "Zembra", "Zembretta Island": "Zembretta"};
json(B + "nomi.json").then(d => { if (!d) return; nomi = d.map(n => PF.nomi ? PF.nomi[n[0]] ? [PF.nomi[n[0]][0], n[1], n[2], n[3], PF.nomi[n[0]][1]] : "IB".includes(n[3]) && n[4] > 1 ? [...n.slice(0, 4), 1] : n : n).map(n => [ITA[n[0]] || n[0], n[1], n[2], n[3], n[4]]).filter(n => n[0] !== "Sicilia" && n[0] !== "Italian Peninsula" && !(n[3] === "C" && n[4] < 90000 && n[2] < 11.4 && n[1] < 37.6 && n[2] > 7.5) && !/^(Sīdī|Rawad|El Mour|Le Kram|Douar|Ben Arous|Msaken|Aryanah|Sukrah|Acilia|Fuorigrotta|Great|Little)/.test(n[0])); rifaiBase(); });
function sogliaNome(k, r) {
  if (k === "C") return r >= 250000 ? 5 : r >= 90000 ? 7.2 : r >= 40000 ? 8.6 : r >= 15000 ? 9.8 : r >= 6000 ? 10.8 : 11.6;
  return {K: [99, 11.8, 10, 9.4], I: [99, 12, 8.6, 8, 6.4], B: [99, 12.6, 11, 8.4], S: [99, 11, 9.5, 8]}[k]?.[r] ?? (k === "M" ? (r >= 1800 ? 9 : r >= 1200 ? 10.4 : 11.3) : 99);
}
const ORD = {S: 0, B: 1, I: 2, C: 3, K: 4, M: 5};
function scriviNomi(v, libero) {
  if (!nomi) return;
  const {x} = v, l = [];
  for (const n of nomi) { if (v.z < sogliaNome(n[3], n[4]) || n[1] < v.su || n[1] > v.n || n[2] < v.o || n[2] > v.e) continue; l.push(n); }
  const peso = n => n[3] === "C" ? n[4] : n[3] === "M" ? n[4] * 2 : 30000 * n[4] / (ORD[n[3]] + 1);
  l.sort((a, b) => peso(b) - peso(a));
  x.lineJoin = "round"; x.textBaseline = "middle";
  let k = 0;
  for (const n of l) {
    if (k > 90) break;
    const a = v.px(n[2]), b = v.py(n[1]), acq = n[3] === "B" || n[3] === "S", mon = n[3] === "M";
    const t = mon ? n[0] + " " + n[4] : n[0], gr = n[3] === "C" ? (n[4] >= 250000 ? 14.5 : n[4] >= 40000 ? 12.8 : 11.8) : n[3] === "I" ? 12.5 : 11.5;
    x.font = (acq || mon || n[3] === "K" ? "italic 500 " : n[3] === "C" && n[4] >= 40000 ? "650 " : "550 ") + gr + "px system-ui,-apple-system,'Segoe UI',Roboto,sans-serif";
    const w = x.measureText(t).width, cen = acq || n[3] === "I" || mon, X = cen ? a - w / 2 : a + 6;
    if (!libero(X - 2, b - gr * .6, w + 4, gr * 1.2)) continue;
    if (n[3] === "C") { x.beginPath(); x.arc(a, b, n[4] >= 40000 ? 2.6 : 2, 0, 7); x.fillStyle = "#1f2d3a"; x.fill(); }
    x.textAlign = "left"; x.lineWidth = 3; x.strokeStyle = "rgba(255,255,255,.78)"; x.strokeText(t, X, b);
    x.fillStyle = acq ? "#1f5f8b" : mon ? "#6d4c2f" : "#1f2d3a"; x.fillText(t, X, b); k++;
  }
}
tela.segni = new Tela("segni", v => {
  const {x} = v, presi = [];
  const libero = (a, b, w, h) => { for (const p of presi) if (a < p[0] + p[2] && a + w > p[0] && b < p[1] + p[3] && b + h > p[1]) return false; presi.push([a, b, w, h]); return true; };
  if (window.sopraCampo) sopraCampo(v, libero);     // isobare e cornice del modello, da app.js
  if (S.carta) nautica(v, libero);
  v.mondo(); x.strokeStyle = S.carta || S.rilievo ? "rgba(52,72,88,.85)" : "#7c92a3"; x.lineWidth = (v.z > 9 ? 1.15 : .9) / v.s; x.lineJoin = "round";
  for (const c of terre(v)) x.stroke(c.l);
  v.schermo(); scriviNomi(v, libero);
});
function tocco(p) {   // il segnalamento piu' vicino al dito (punto nel riquadro della carta), o le zone sotto
  if (!S.carta) return null;
  const m = tela.segni._m, sz = map.getSize(), a = p.x + sz.x * m, b = p.y + sz.y * m; let r = 22, q = null;
  for (const [x, y, s] of visti) { const d = Math.hypot(x - a, y - 5 - b); if (d < r) { r = d; q = s; } }
  return q;
}
function zoneIn(lat, lon) {
  if (!S.carta || !S.zone || !gen) return [];
  const dentro = an => { let k = false; for (const q of an) { const p = punti(q, 1e5); for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][0] > lat) !== (p[j][0] > lat) && lon < (p[j][1] - p[i][1]) * (lat - p[i][0]) / (p[j][0] - p[i][0]) + p[i][1]) k = !k; } return k; };
  return gen.zone.filter(z => !z.grande && lat >= z.b[0] && lat <= z.b[1] && lon >= z.b[2] && lon <= z.b[3] && dentro(z.an));
}
