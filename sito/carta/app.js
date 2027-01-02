"use strict";
/* I dati dei modelli, il colore sulla carta, le ore, il grafico. */
const ORDINE = ["ph1", "icon", "ecmwf"];
const MOD = {kot: {n: "Kothon", l: "Kothon 333 m", c: "#e8b04f"}, ph1: {n: "Phoen. 1 km", l: "Phoenician 1 km", c: "#6fb583"}, ph3: {n: "Phoen. 3 km", l: "Phoenician 3 km", c: "#82b4d6"},
  icon: {n: "ICON-2I", l: "ICON-2I", c: "#d98f7a"}, ecmwf: {n: "ECMWF", l: "ECMWF", c: "#a79cc4"}};
const CAMPI = {vento: ["Vento", "v"], raffica: ["Raffica", "v"], pioggia: ["Pioggia", "a", "pio"], nevica: ["Neve che cade", "a", "nev"], temporali: ["Temporali", "a", "tmp"], temperatura: ["Temperatura", "a", "tem"], nubi: ["Nuvole", "a", "nub"], onde: ["Onde", "o"]};
/* le onde: altezza, direzione, periodo di quello che si guarda. Mare vivo, mare lungo e creste in movimento solo dove la pagina li chiede (PF.onde) */
const ONDA = {onde: ["hs", "dir", "per"], vivo: ["hw", "dw", "pw"], lungo: ["h1", "d1", "p1"], periodo: ["hs", "dir", "per"]};
if (PF.onde) Object.assign(CAMPI, {vivo: ["Mare vivo", "m", "hw"], lungo: ["Mare lungo", "m", "h1"], periodo: ["Periodo dell'onda", "o", "per"]});
const eOnda = () => !!ONDA[S.campo], VICINO = {dir: 1, tmp: 1, dw: 1, d1: 1, d2: 1};
const FUSO = "Europe/Rome", MIN = 60000;
const fO = new Intl.DateTimeFormat("it-IT", {weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: FUSO});
const fG = new Intl.DateTimeFormat("it-IT", {weekday: "short", day: "numeric", timeZone: FUSO});
const fH = new Intl.DateTimeFormat("it-IT", {hour: "2-digit", minute: "2-digit", timeZone: FUSO});
const fD = new Intl.DateTimeFormat("it-IT", {day: "numeric", month: "numeric", timeZone: FUSO});
const oraLoc = t => +new Intl.DateTimeFormat("en-GB", {hour: "2-digit", hourCycle: "h23", timeZone: FUSO}).format(t * MIN);
const VERSI = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"];
const verso = d => VERSI[Math.round(d / 45) % 8];

const BX = PF.box || [35, 41.9, 7.7, 19.1];   // sud, nord, ovest, est dei dati
let IDX = null, mod = "ecmwf", gmod = "ecmwf", T0 = 0, T1 = 0, t = 0, punto = {lat: 38.165, lon: 13.42}, segnato = false;

/* ---- scale di colore */
const mk = (st, n = 256, max) => { const a = new Uint8ClampedArray(n * 4); for (let i = 0; i < n; i++) { const v = i / (n - 1) * max; let k = 0; while (k < st.length - 2 && v > st[k + 1][0]) k++; const [p, c, ca = 1] = st[k], [q, d, da = 1] = st[k + 1], w = Math.max(0, Math.min(1, (v - p) / (q - p))); for (let j = 0; j < 3; j++) a[i * 4 + j] = c[j] + (d[j] - c[j]) * w; a[i * 4 + 3] = 255 * (ca + (da - ca) * w); } return {a, n, max, min: 0}; };
const K = 1.943844;
const WINDY = [[0, [98, 113, 183]], [1, [57, 97, 159]], [3, [74, 148, 169]], [5, [77, 141, 123]], [7, [83, 165, 83]], [9, [53, 159, 53]], [11, [167, 157, 81]], [13, [159, 127, 58]], [15, [161, 108, 92]], [17, [129, 58, 78]], [19, [175, 80, 136]], [21, [117, 74, 147]], [24, [109, 97, 163]], [27, [68, 105, 141]], [29, [92, 144, 152]], [36, [125, 68, 165]]].map(([v, c]) => [v * K, c]);
const LUT = {
  vento: mk(WINDY, 512, 70),
  pioggia: mk([[0, [120, 170, 220], 0], [.1, [120, 170, 220], 0], [.3, [128, 180, 226], .75], [1, [84, 144, 212]], [3, [46, 96, 190]], [8, [58, 52, 160]], [15, [130, 44, 160]], [30, [200, 40, 110]]], 600, 30),
  nevica: mk([[0, [170, 150, 230], 0], [.05, [170, 150, 230], 0], [.15, [196, 180, 240], .8], [.5, [160, 136, 224]], [1, [126, 96, 204]], [2, [104, 64, 180]], [5, [150, 40, 150]], [10, [196, 32, 110]]], 600, 10),
  temporali: mk([[0, [240, 200, 60], 0], [.5, [240, 200, 60], 0], [1, [243, 205, 78], .75], [2, [235, 130, 40], .92], [3, [190, 28, 48]]], 128, 3),
  nubi: mk([[0, [255, 255, 255], 0], [10, [250, 250, 250], .05], [60, [232, 236, 240], .75], [100, [178, 188, 198], .92]], 128, 100),
  onde: mk([[0, [122, 178, 214]], [.5, [84, 158, 186]], [1, [70, 150, 120]], [1.5, [106, 172, 84]], [2.2, [196, 176, 70]], [3, [206, 122, 56]], [4, [182, 62, 70]], [6, [128, 50, 128]]], 256, 6),
  temperatura: Object.assign(mk([[0, [110, 80, 170]], [8, [80, 110, 200]], [14, [90, 170, 210]], [20, [110, 190, 140]], [26, [200, 205, 100]], [32, [230, 165, 70]], [38, [212, 90, 60]], [44, [160, 40, 70]], [52, [110, 20, 60]]], 256, 52), {min: -10}),
};
if (PF.onde) {
  LUT.onde = LUT.vivo = LUT.lungo = mk([[0, [126, 200, 196]], [.5, [56, 172, 178]], [1, [40, 146, 204]], [1.6, [44, 104, 200]], [2.1, [104, 88, 206]], [2.7, [164, 96, 210]], [3.4, [210, 92, 172]], [4.2, [218, 62, 92]], [5.5, [182, 30, 48]], [8, [92, 14, 40]]], 512, 8);
  LUT.periodo = mk([[0, [170, 214, 200]], [3, [96, 184, 170]], [5, [52, 146, 176]], [7, [54, 100, 176]], [9, [96, 74, 172]], [11, [156, 62, 146]], [14, [196, 52, 84]]], 256, 14);
}
/* la stessa scala a fasce delle carte ferme di Phoenician: colori pieni ogni 2 nodi, piu' larghe sopra i 16 */
const FASCE = [[0, [48, 18, 59]], [2, [66, 73, 177]], [4, [70, 125, 244]], [6, [49, 175, 245]], [8, [24, 217, 200]], [10, [56, 244, 145]], [12, [132, 255, 81]], [14, [188, 245, 52]], [16, [233, 213, 57]], [20, [254, 169, 51]], [24, [248, 114, 28]], [28, [223, 63, 8]], [34, [180, 27, 1]], [40, [122, 4, 3]]];
LUT.fasce = (() => { const n = 701, a = new Uint8ClampedArray(n * 4); for (let i = 0; i < n; i++) { let k = FASCE.length - 1; while (k && i / 10 < FASCE[k][0]) k--; a.set([...FASCE[k][1], 255], i * 4); } return {a, n, max: 70, min: 0}; })();
const fasce = () => S.fasce && (S.campo === "vento" || S.campo === "raffica");
const lut = () => LUT[fasce() ? "fasce" : S.campo === "raffica" ? "vento" : S.campo];
const colore = (l, v) => { const i = Math.max(0, Math.min(l.n - 1, Math.round((v - l.min) / l.max * (l.n - 1)))) * 4; return `rgb(${l.a[i]},${l.a[i + 1]},${l.a[i + 2]})`; };
const SCALE = {vento: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], raffica: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], pioggia: [[.5, 1, 3, 8, 15, 30], "mm/h"], nevica: [[.2, .5, 1, 2, 5], "cm/h"], onde: [[.5, 1, 1.5, 2, 3, 4], "m"], temperatura: [[0, 5, 10, 15, 20, 25, 30], "°C"], nubi: [[25, 50, 75, 100], "%"], temporali: [["possibili", "probabili", "forti"], ""]};

if (PF.onde) Object.assign(SCALE, {onde: [[.5, 1, 1.5, 2, 3, 4, 6], "m"], vivo: [[.5, 1, 1.5, 2, 3, 4, 6], "m"], lungo: [[.5, 1, 1.5, 2, 3, 4, 6], "m"], periodo: [[3, 5, 7, 9, 11, 13], "s"]});

/* ---- pezzetti di dati */
const pez = new Map(); let inArrivo = 0;
async function gunzip(r) {
  if (typeof DecompressionStream !== "undefined") return new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  if (!window.fflate) await new Promise((ok, no) => { const s = document.createElement("script"); s.src = "fflate.js"; s.onload = ok; s.onerror = no; document.head.append(s); });
  return fflate.gunzipSync(new Uint8Array(await r.arrayBuffer()));
}
function pezzo(k, g, lev, tj, ti, tc) {
  const id = k + g + lev + "_" + tj + "_" + ti + "_" + tc; let p = pez.get(id);
  if (p) { pez.delete(id); pez.set(id, p); return p; }
  const m = IDX.modelli[k], L0 = m.livelli[lev], nj = Math.min(m.ts, L0.nj - tj * m.ts), ni = Math.min(m.ts, L0.ni - ti * m.ts), nt = Math.min(m.tc, m.t.length - tc * m.tc), nv = m.gruppi[g].length;
  p = {nj, ni, nt, nv, v: null, att: null}; pez.set(id, p); inArrivo++;
  p.att = fetch(`${D}${k}/${m.corsa}/${g}/${lev}_${tj}_${ti}_${tc}.bin`).then(r => { if (!r.ok) throw r.status; return gunzip(r); }).then(b => {
    const N = nv * nt * nj * ni, o = new Int16Array(N), uno = b.length === N; let i = 0;
    for (let v = 0; v < nv; v++) { const segno = m.gruppi[g][v] !== "g"; for (let q = 0; q < nt; q++) { let pr = 0; for (let j = 0; j < nj; j++) { let c = pr; for (let a = 0; a < ni; a++, i++) { c = uno ? c + b[i] & 255 : c + (b[i] | b[i + N] << 8) & 65535; if (!a) pr = c; o[i] = uno ? (segno && c > 127 ? c - 256 : c) : (c > 32767 ? c - 65536 : c); } } } }
    p.v = o; return p;
  }).catch(() => { setTimeout(() => pez.delete(id), 4000); return null; }).finally(() => { inArrivo--; ridisegna(); });
  if (pez.size > 420) for (const [a, q] of pez) { if (pez.size <= 320) break; if (q.v) pez.delete(a); }
  return p;
}
function istanti(k, tt) {   // i due istanti attorno a tt e il peso; null se il modello non c'e' (anche nei buchi, come la notte di Kothon)
  const T = IDX.modelli[k]?.t; if (!T || tt < T[0] || tt > T[T.length - 1]) return null;
  let a = 0, b = T.length - 1; while (b - a > 1) { const c = a + b >> 1; T[c] <= tt ? a = c : b = c; }
  if (T[a] === tt) return [a, a, 0]; if (T[b] === tt) return [b, b, 0];
  if (T[b] - T[a] > IDX.modelli[k].passo * 2.2 && T[b] - T[a] > 60 && k !== "ecmwf" && k !== "onde") return null;
  return [a, b, (tt - T[a]) / (T[b] - T[a])];
}
/* i valori di una finestra di celle all'istante tt: {nome: Float32Array}; i due istanti si mescolano (il vento per componenti) */
function finestra(k, g, lev, j0, j1, i0, i1, tt) {
  const q = istanti(k, tt); if (!q) return null;
  const m = IDX.modelli[k], nomi = m.gruppi[g]; if (!nomi) return null;
  const NJ = j1 - j0 + 1, NI = i1 - i0 + 1, out = {}, pieni = {n: 0, m: 0};
  nomi.forEach(n => out[n] = new Float32Array(NJ * NI).fill(NaN));
  const [a, b, w] = q, ts = m.ts;
  for (let tj = Math.floor(j0 / ts); tj <= Math.floor(j1 / ts); tj++) for (let ti = Math.floor(i0 / ts); ti <= Math.floor(i1 / ts); ti++) {
    const P = pezzo(k, g, lev, tj, ti, Math.floor(a / m.tc)), R = Math.floor(b / m.tc) === Math.floor(a / m.tc) ? P : pezzo(k, g, lev, tj, ti, Math.floor(b / m.tc));
    if (!P.v || !R.v) { pieni.m++; continue; } pieni.n++;
    const ja = Math.max(j0, tj * ts), jb = Math.min(j1, tj * ts + P.nj - 1), ia = Math.max(i0, ti * ts), ib = Math.min(i1, ti * ts + P.ni - 1), S0 = P.nj * P.ni;
    nomi.forEach((n, v) => {
      const o = out[n], sc = n === "u" || n === "v" || n === "g" ? [2, 0] : IDX.scale[n], vic = VICINO[n];
      const oa = v * P.nt * S0 + a % m.tc * S0, ob = v * R.nt * S0 + b % m.tc * S0;
      for (let j = ja; j <= jb; j++) { let x = (j - tj * ts) * P.ni + ia - ti * ts, y = (j - j0) * NI + ia - i0; for (let i = ia; i <= ib; i++, x++, y++) { const A = P.v[oa + x], C = R.v[ob + x]; if (A === -32768 || C === -32768) continue; o[y] = (vic ? (w < .5 ? A : C) : A + (C - A) * w) / sc[0] + sc[1]; } }
    });
  }
  return {k, lev, j0, i0, NJ, NI, L: m.livelli[lev], out, manca: pieni.m};
}
function leggi(F, n, lat, lon) {   // bilineare; NaN fuori
  const fj = (lat - F.L.lat0) / F.L.dlat - F.j0, fi = (lon - F.L.lon0) / F.L.dlon - F.i0;
  if (fj < -.5 || fi < -.5 || fj > F.NJ - .5 || fi > F.NI - .5) return F.sotto ? leggi(F.sotto, n, lat, lon) : NaN;
  const j = Math.max(0, Math.min(F.NJ - 2, Math.floor(fj))), i = Math.max(0, Math.min(F.NI - 2, Math.floor(fi))), b = Math.max(0, Math.min(1, fj - j)), a = Math.max(0, Math.min(1, fi - i)), o = F.out[n], q = j * F.NI + i;
  if (!o) return NaN;   // la finestra di questo modello non ha il campo chiesto
  return VICINO[n] ? o[(b > .5 ? q + F.NI : q) + (a > .5 ? 1 : 0)] : (1 - b) * ((1 - a) * o[q] + a * o[q + 1]) + b * ((1 - a) * o[q + F.NI] + a * o[q + F.NI + 1]);
}
function finestraVista(k, g, v, tt) {
  const m = IDX.modelli[k]; if (!m || !m.gruppi[g]) return null;
  let lev = 0;
  const lim = L0 => { const j0 = Math.floor((v.su - L0.lat0) / L0.dlat) - 1, j1 = Math.ceil((v.n - L0.lat0) / L0.dlat) + 1, i0 = Math.floor((v.o - L0.lon0) / L0.dlon) - 1, i1 = Math.ceil((v.e - L0.lon0) / L0.dlon) + 1; return [Math.max(0, j0), Math.min(L0.nj - 1, j1), Math.max(0, i0), Math.min(L0.ni - 1, i1)]; };
  let q = lim(m.livelli[0]);
  if (m.livelli[1] && (q[1] - q[0]) * (q[3] - q[2]) > 16000) { lev = 1; q = lim(m.livelli[1]); }
  if (q[1] - q[0] < 1 || q[3] - q[2] < 1) return null;
  return finestra(k, g, lev, ...q, tt);
}

/* ---- il colore sulla carta */
let FV = null;       // finestra del vento che si sta mostrando (per frecce e scie)
const fuori = document.createElement("canvas");
const modCampo = () => eOnda() ? "onde" : mod;
function sfuma(F) {
  const G = F.sotto, o = F.out, L = F.L; if (!G || F.sfumata) return; F.sfumata = true;
  const kj = 15 / (Math.abs(L.dlat) * 111.2), ki = 15 / (L.dlon * 111.2 * Math.cos((L.lat0 + L.nj * L.dlat / 2) * Math.PI / 180)), nomi = Object.keys(o).filter(n => G.out[n] && !VICINO[n]);
  for (let b = 0, q = 0; b < F.NJ; b++) { const j = F.j0 + b, dj = Math.min(j, L.nj - 1 - j) / kj; for (let a = 0; a < F.NI; a++, q++) {
    const i = F.i0 + a, e = Math.min(dj, Math.min(i, L.ni - 1 - i) / ki); if (e >= 1) continue;
    const w = e * e * (3 - 2 * e), la = L.lat0 + j * L.dlat, lo = L.lon0 + i * L.dlon, s0 = o.u ? Math.hypot(o.u[q], o.v[q]) : 0; let s1 = 0;
    if (o.u && G.out.u) { s1 = Math.hypot(leggi(G, "u", la, lo), leggi(G, "v", la, lo)); if (!(s1 === s1)) continue; }
    for (const n of nomi) { const z = leggi(G, n, la, lo); if (z === z) o[n][q] = w * o[n][q] + (1 - w) * z; }
    if (o.u && G.out.u) { const r = Math.hypot(o.u[q], o.v[q]), f = r > .1 ? (w * s0 + (1 - w) * s1) / r : 1; o.u[q] *= f; o.v[q] *= f; }   // l'intensita' si media come numero
  } }
}
tela.campo = new Tela("campo", v => {
  FV = null; if (!IDX) return;
  const k = modCampo(), [, g, nome] = CAMPI[S.campo], F = finestraVista(k, g, v, t); if (!F) return;
  if (g === "v") FV = F; else if (g === "a") FV = finestraVista(mod, "v", v, t); else { FV = F; FV.onda = ONDA[S.campo]; }
  if (mod === 'ph1' && FV && !eOnda()) { const z = istanti('icon', t) ? 'icon' : 'ecmwf'; FV.sotto = finestraVista(z, 'v', v, t); if (F !== FV && k === 'ph1') F.sotto = finestraVista(z, g, v, t); sfuma(FV); if (F !== FV) sfuma(F); }
  const P = fasce() ? 2 : 4, w = Math.ceil(v.W / P), h = Math.ceil(v.H / P), im = new ImageData(w, h), d = im.data, l = lut(), sx = (l.n - 1) / l.max;
  const ci = new Int16Array(w), ca = new Float32Array(w), {NI, NJ, out} = F, U = out.u, V = out.v, X = g === "v" ? out.g : out[nome || "hs"], raf = S.campo === "raffica";
  if (!X) return;   // il modello scelto non ha questo campo
  for (let a = 0; a < w; a++) { const f = (v.lonDi((a + .5) * P) - F.L.lon0) / F.L.dlon - F.i0; if (f < -.5 || f > NI - .5) { ci[a] = -1; continue; } ci[a] = Math.max(0, Math.min(NI - 2, Math.floor(f))); ca[a] = Math.max(0, Math.min(1, f - ci[a])); }
  for (let b = 0; b < h; b++) {
    const f = (v.latDi((b + .5) * P) - F.L.lat0) / F.L.dlat - F.j0; if (f < -.5 || f > NJ - .5) continue;
    const j = Math.max(0, Math.min(NJ - 2, Math.floor(f))), bb = Math.max(0, Math.min(1, f - j));
    for (let a = 0, p = b * w * 4; a < w; a++, p += 4) {
      const i = ci[a]; if (i < 0) continue; const aa = ca[a], q = j * NI + i, r = q + NI, m0 = (1 - bb) * (1 - aa), m1 = (1 - bb) * aa, m2 = bb * (1 - aa), m3 = bb * aa; let z;
      if (g === "v" && !raf) { const uu = m0 * U[q] + m1 * U[q + 1] + m2 * U[r] + m3 * U[r + 1], vv = m0 * V[q] + m1 * V[q + 1] + m2 * V[r] + m3 * V[r + 1]; z = Math.sqrt(uu * uu + vv * vv); }
      else z = m0 * X[q] + m1 * X[q + 1] + m2 * X[r] + m3 * X[r + 1];
      if (!(z === z)) continue;
      const e = Math.max(0, Math.min(l.n - 1, (z - l.min) * sx | 0)) * 4; d[p] = l.a[e]; d[p + 1] = l.a[e + 1]; d[p + 2] = l.a[e + 2]; d[p + 3] = l.a[e + 3];
    }
  }
  if (F.sotto) for (let b = 0, p = 0; b < h; b++) { const la = v.latDi((b + .5) * P); for (let a = 0; a < w; a++, p += 4) { if (d[p + 3]) continue; const lo = v.lonDi((a + .5) * P); if (g === 'a') { const y = (la - F.L.lat0) / F.L.dlat, x = (lo - F.L.lon0) / F.L.dlon; if (y >= 0 && x >= 0 && y <= F.L.nj - 1 && x <= F.L.ni - 1 && Number.isFinite(leggi(F, nome, la, lo))) continue; } const z = g === 'v' && !raf ? Math.hypot(leggi(F.sotto, 'u', la, lo), leggi(F.sotto, 'v', la, lo)) : leggi(F.sotto, raf ? 'g' : nome, la, lo); if (!(z === z)) continue; const e = Math.max(0, Math.min(l.n - 1, (z - l.min) * sx | 0)) * 4; d[p] = l.a[e]; d[p + 1] = l.a[e + 1]; d[p + 2] = l.a[e + 2]; d[p + 3] = l.a[e + 3]; } }
  fuori.width = w; fuori.height = h; fuori.getContext("2d").putImageData(im, 0, 0);
  const x = v.x, base = g === "a" && nome !== "tem"; x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "high";
  x.globalAlpha = eOnda() && PF.onde ? S.carta ? .7 : 1 : base || fasce() ? .85 : S.carta ? .56 : .8; x.drawImage(fuori, 0, 0, w * P, h * P);
  // sulla terra il colore e' un velo (il rilievo deve restare leggibile); le onde sulla terra spariscono
  if (!base) { x.globalAlpha = 1; x.globalCompositeOperation = "destination-out"; v.mondo(); x.fillStyle = `rgba(0,0,0,${eOnda() ? 1 : fasce() ? .58 : S.rilievo ? .66 : S.carta ? .74 : .5})`; for (const c of terre(v)) x.fill(c.p, "nonzero"); v.schermo(); x.globalCompositeOperation = "source-over"; }
  if (FV && FV.onda) mareVivo(v);
});
/* cornice del modello e isobare: sotto i segni */
window.sopraCampo = (v, libero) => {
  if (!IDX) return; const {x} = v, m = IDX.modelli[modCampo()];
  if (m && !eOnda() && mod !== "ecmwf" && mod !== "icon") {
    const a = v.px(m.box[2]), b = v.py(m.box[1]), c = v.px(m.box[3]), d = v.py(m.box[0]);
    x.setLineDash([6, 5]); x.lineWidth = 1.2; x.strokeStyle = "rgba(31,45,58,.6)"; x.strokeRect(a, b, c - a, d - b); x.setLineDash([]);
  }
  if (S.isobare) isobare(v, libero);
};
function isobare(v, libero) {
  const F = finestraVista(mod, "a", v, t); if (!F || !F.out.pre) return;
  const {NI, NJ} = F; let p = F.out.pre; const passo = v.z < 7.6 ? 2 : 1;
  for (let g = 0; g < (F.L.dlat < .06 ? 8 : 2); g++) { const q = new Float32Array(p.length); for (let j = 0; j < NJ; j++) for (let i = 0; i < NI; i++) { let s = 0, n = 0; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { const J = j + b, I = i + a; if (J >= 0 && I >= 0 && J < NJ && I < NI && p[J * NI + I] === p[J * NI + I]) { s += p[J * NI + I]; n++; } } q[j * NI + i] = n ? s / n : NaN; } p = q; }
  const xs = Array.from({length: NI}, (_, i) => v.px(F.L.lon0 + (F.i0 + i) * F.L.dlon)), ys = Array.from({length: NJ}, (_, j) => v.py(F.L.lat0 + (F.j0 + j) * F.L.dlat)), x = v.x, et = {};
  let mi = 1e9, ma = -1e9; for (const q of p) { if (q < mi) mi = q; if (q > ma) ma = q; }
  x.strokeStyle = "rgba(31,45,58,.82)";
  for (let l = Math.ceil(mi / passo) * passo; l <= ma; l += passo) {
    x.beginPath(); x.lineWidth = l % 4 ? 1 : 1.7;
    for (let j = 0; j < NJ - 1; j++) for (let i = 0; i < NI - 1; i++) {
      const q = j * NI + i, a = p[q] - l, b = p[q + 1] - l, c = p[q + NI + 1] - l, d = p[q + NI] - l, z = []; if (!(a + b + c + d === a + b + c + d)) continue;
      const f = (m, n) => m / (m - n);
      if (a > 0 !== b > 0) z.push([xs[i] + (xs[i + 1] - xs[i]) * f(a, b), ys[j]]); if (b > 0 !== c > 0) z.push([xs[i + 1], ys[j] + (ys[j + 1] - ys[j]) * f(b, c)]);
      if (d > 0 !== c > 0) z.push([xs[i] + (xs[i + 1] - xs[i]) * f(d, c), ys[j + 1]]); if (a > 0 !== d > 0) z.push([xs[i], ys[j] + (ys[j + 1] - ys[j]) * f(a, d)]);
      for (let k = 0; k + 1 < z.length; k += 2) { x.moveTo(...z[k]); x.lineTo(...z[k + 1]); const [X, Y] = z[k]; if (X > 60 && Y > 60 && X < v.W - 60 && Y < v.H - 60) (et[l] ||= []).push(z[k]); }
    }
    x.stroke();
  }
  x.font = "700 11.5px system-ui"; x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round";
  for (const l in et) for (let k = et[l].length >> 1, n = 0; k < et[l].length && n < 2; k += Math.max(40, et[l].length >> 2)) { const [a, b] = et[l][k]; if (!libero(a - 15, b - 8, 30, 16)) continue; n++; x.lineWidth = 4; x.strokeStyle = "rgba(255,255,255,.85)"; x.strokeText(l, a, b); x.fillStyle = "#1f2d3a"; x.fillText(l, a, b); x.strokeStyle = "rgba(31,45,58,.82)"; }
}
/* frecce ferme (vento, o onde) */
const uv = (F, lat, lon) => { if (F.out.u) return [leggi(F, "u", lat, lon), leggi(F, "v", lat, lon)]; const [H, D] = F.onda, h = leggi(F, H, lat, lon), d = (leggi(F, D, lat, lon) + 180) * Math.PI / 180; return [h * 8 * Math.sin(d), h * 8 * Math.cos(d)]; };
tela.frecce = new Tela("frecce", v => {
  if (!FV || (FV.onda ? creste() : S.stile !== "frecce")) return;
  const {x} = v, celle = Math.abs(v.py(FV.L.lat0) - v.py(FV.L.lat0 + FV.L.dlat)), P = Math.max(38, Math.min(90, celle)), ox = (Math.ceil(v.x0 / P) * P - v.x0), oy = (Math.ceil(v.y0 / P) * P - v.y0);
  x.strokeStyle = x.fillStyle = "rgba(24,34,44,.85)"; x.lineWidth = 1.5; x.lineCap = "round";
  for (let b = oy; b < v.H; b += P) for (let a = ox; a < v.W; a += P) {
    const [u, w] = uv(FV, v.latDi(b), v.lonDi(a)); if (!(u === u)) continue; const n = Math.hypot(u, w); if (n < .6) { x.beginPath(); x.arc(a, b, 1.6, 0, 7); x.fill(); continue; }
    const c = u / n, s = -w / n, l = 6.5 + Math.min(n, 32) * .26; x.beginPath(); x.moveTo(a - c * l, b - s * l); x.lineTo(a + c * l, b + s * l); x.stroke();
    x.beginPath(); x.moveTo(a + c * (l + 2.5), b + s * (l + 2.5)); x.lineTo(a + c * (l - 4) - s * 3.4, b + s * (l - 4) + c * 3.4); x.lineTo(a + c * (l - 4) + s * 3.4, b + s * (l - 4) - c * 3.4); x.closePath(); x.fill();
  }
});
/* onde in movimento: creste corte e bianche, di traverso alla direzione, che avanzano; piu' lunghe se l'onda e' alta, piu' svelte se il periodo e' lungo */
const creste = () => PF.onde && S.onda === "creste" && !calmo;
let MM_ = null;   // dove c'e' mare in questa vista: dal colore gia' ritagliato sulla costa
const _mm = document.createElement("canvas");
function mareVivo(v) {
  const ora = performance.now(), id = v.x0 + "," + v.y0 + "," + v.z; if (gioca && MM_ && MM_.id === id && ora - MM_.quando < 800) return;
  const w = _mm.width = Math.ceil(v.W / 3), h = _mm.height = Math.ceil(v.H / 3), x = _mm.getContext("2d", {willReadFrequently: true}); x.drawImage(v.x.canvas, 0, 0, w, h); const d = x.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
  let c = 0; for (let i = 0; i < a.length; i++) c += a[i] = d[i * 4 + 3] > 110; MM_ = {q: c / a.length, id, quando: ora, w, h, a, x0: v.x0, y0: v.y0};
}
let cre = [], creQ = 0;   // [x, y, eta', durata, ux, uy, velocita']: secondi e pixel, uguali su ogni schermo
/* misurate sul filmato di Giano (30/12): una cresta vive circa 1,5 s e avanza poco piu' della sua lunghezza; resta corta, con la coda che svanisce */
function animaOnde(s, p0, sc) {
  const ora = performance.now(), dt = Math.min(.1, (ora - creQ) / 1000); if (dt < .015) return; creQ = ora;
  SX.clearRect(0, 0, s.x, s.y); if (!MM_) return; const N = Math.min(1600, s.x * s.y * MM_.q / 330 | 0), [H, D, P] = FV.onda, l = 4;
  const mare = (x, y) => { const a = (x + p0.x - MM_.x0) / 3 | 0, b = (y + p0.y - MM_.y0) / 3 | 0; return a >= 0 && b >= 0 && a < MM_.w && b < MM_.h && MM_.a[b * MM_.w + a]; };
  const nasce = p => {
    for (let q = 0; q < 6; q++) {
      const x = Math.random() * s.x, y = Math.random() * s.y; if (!mare(x, y)) continue;
      const lon = (x + p0.x) / sc / M0 * 360 - 180, lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + p0.y) / sc / M0))) * 180 / Math.PI, h = leggi(FV, H, lat, lon), g = (leggi(FV, D, lat, lon) + 180) * Math.PI / 180;
      if (!(h > .08) || !(g === g)) continue;
      p[0] = x; p[1] = y; p[2] = 0; p[3] = 1.7 + Math.random() * .7; p[4] = Math.sin(g); p[5] = -Math.cos(g); p[6] = .95 * Math.min(12, leggi(FV, P, lat, lon) || 4); return;
    }
    p[2] = 0; p[3] = 0;
  };
  while (cre.length < N) { const p = []; nasce(p); p[2] = Math.random() * p[3]; cre.push(p); } if (cre.length > N) cre.length = N;
  const gr = Array.from({length: 16}, () => []);   // sedici gradi di bianco: la dissolvenza non va a scatti
  for (const p of cre) {
    p[2] += dt; if (p[2] >= p[3]) { nasce(p); continue; }
    const u = p[4], w = p[5]; p[0] += u * p[6] * dt; p[1] += w * p[6] * dt; if (!mare(p[0], p[1])) { p[2] = 9; continue; }
    const e = Math.min(1, p[2] / .55, (p[3] - p[2]) / .85), f = e * e * (3 - 2 * e), fatti = p[2] * p[6];
    for (let q = 0; q < 3; q++) { const z = q * 1.3; if (z > fatti) break; const o = f * [1, .6, .28][q] * 16 | 0; if (o < 1) continue; const x = p[0] - u * z, y = p[1] - w * z; gr[Math.min(15, o - 1)].push(x - w * l, y + u * l, x + w * l, y - u * l); }
  }
  SX.lineCap = "butt"; SX.strokeStyle = "#fff"; SX.lineWidth = 1.7;
  gr.forEach((q, i) => { if (!q.length) return; SX.globalAlpha = (i + 1) * .9 / 16; SX.beginPath(); for (let j = 0; j < q.length; j += 4) { SX.moveTo(q[j], q[j + 1]); SX.lineTo(q[j + 2], q[j + 3]); } SX.stroke(); }); SX.globalAlpha = 1;
}
/* scie animate */
const scie = document.createElement("canvas"), SX = scie.getContext("2d"); map.createPane("scie").style.zIndex = 345; map.getPane("scie").style.pointerEvents = "none"; map.getPane("scie").append(scie); scie.style.position = "absolute"; let part = [], ferma = false, _fr = 0, calmo = matchMedia("(prefers-reduced-motion:reduce)").matches;
function pulisciScie() { const r = Math.min(2, devicePixelRatio || 1), s = map.getSize(); if (scie.width !== s.x * r || scie.height !== s.y * r) { scie.width = s.x * r; scie.height = s.y * r; scie.style.width = s.x + "px"; scie.style.height = s.y + "px"; } L.DomUtil.setPosition(scie, map.containerPointToLayerPoint([0, 0])); SX.setTransform(r, 0, 0, r, 0, 0); SX.clearRect(0, 0, s.x, s.y); part = []; cre = []; }
function anima() {
  requestAnimationFrame(anima);
  if (ferma || document.hidden || calmo || !FV || (FV.onda ? !creste() : S.stile !== "particelle" || ++_fr % 2)) return;
  const s = map.getSize(), N = Math.min(1500, s.x * s.y / 420 | 0), z = map.getZoom(), p0 = map.getPixelOrigin().subtract(map._getMapPanePos()), sc = 2 ** (z - Z0);
  if (FV.onda) return animaOnde(s, p0, sc);
  SX.globalAlpha = 1; while (part.length < N) part.push([Math.random() * s.x, Math.random() * s.y, Math.random() * 60 | 0]);
  SX.globalCompositeOperation = "destination-in"; SX.fillStyle = "rgba(0,0,0,.93)"; SX.fillRect(0, 0, s.x, s.y); SX.globalCompositeOperation = "source-over";
  SX.lineWidth = 1.25; SX.strokeStyle = S.carta || S.campo !== "vento" && S.campo !== "raffica" ? "rgba(31,45,58,.6)" : "rgba(255,255,255,.86)"; SX.beginPath();
  for (const p of part) {
    const lon = (p[0] + p0.x) / sc / M0 * 360 - 180, lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (p[1] + p0.y) / sc / M0))) * 180 / Math.PI, [u, w] = uv(FV, lat, lon);
    if (--p[2] < 0 || !(u === u) || p[0] < 0 || p[1] < 0 || p[0] > s.x || p[1] > s.y) { p[0] = Math.random() * s.x; p[1] = Math.random() * s.y; p[2] = 40 + Math.random() * 50 | 0; continue; }
    const n = Math.hypot(u, w), k = .13 * (1 + 6 / (n + 4)); SX.moveTo(p[0], p[1]); p[0] += u * k; p[1] -= w * k; SX.lineTo(p[0], p[1]);
  }
  SX.stroke();
}
map.on("movestart zoomstart", () => { ferma = true; SX.clearRect(0, 0, 9999, 9999); scie.style.visibility = "hidden"; });
map.on("moveend resize", () => { ferma = false; scie.style.visibility = ""; pulisciScie(); avvisa(); });

let _rd = 0;
function ridisegna(tutto) { if (tutto) _rd = 2; if (_rd === 1 || _rd === 3) { if (tutto) _rd = 3; return; } _rd = _rd === 2 ? 3 : 1; requestAnimationFrame(() => { const p = _rd; _rd = 0; if (!tela.campo._c) return; tela.campo.disegna(); tela.frecce.disegna(); if (p === 3 || S.isobare) tela.segni.disegna(); bolla(); }); }

/* ---- serie nel tempo in un punto */
async function serie(k, g, lat, lon) {
  const m = IDX.modelli[k]; if (!m || !m.gruppi[g]) return null; const L0 = m.livelli[0], fj = (lat - L0.lat0) / L0.dlat, fi = (lon - L0.lon0) / L0.dlon;
  if (fj < 0 || fi < 0 || fj > L0.nj - 1 || fi > L0.ni - 1) return null;
  const j = Math.min(L0.nj - 2, Math.floor(fj)), i = Math.min(L0.ni - 2, Math.floor(fi)), b = fj - j, a = fi - i, ts = m.ts, ass = [];
  for (let tc = 0; tc * m.tc < m.t.length; tc++) for (const J of new Set([Math.floor(j / ts), Math.floor((j + 1) / ts)])) for (const I of new Set([Math.floor(i / ts), Math.floor((i + 1) / ts)])) { const p = pezzo(k, g, 0, J, I, tc); if (!p.v) ass.push(p.att); }
  await Promise.all(ass);
  const o = {t: m.t}; m.gruppi[g].forEach((n, v) => {
    const sc = "uvg".includes(n) && n.length === 1 ? [2, 0] : IDX.scale[n], vic = VICINO[n];
    const val = (q, J, I) => { const p = pezzo(k, g, 0, Math.floor(J / ts), Math.floor(I / ts), Math.floor(q / m.tc)); if (!p.v) return NaN; const x = p.v[v * p.nt * p.nj * p.ni + (q % m.tc) * p.nj * p.ni + (J % ts) * p.ni + I % ts]; return x === -32768 ? NaN : x / sc[0] + sc[1]; };
    o[n] = m.t.map((_, q) => vic ? val(q, b > .5 ? j + 1 : j, a > .5 ? i + 1 : i) : (1 - b) * ((1 - a) * val(q, j, i) + a * val(q, j, i + 1)) + b * ((1 - a) * val(q, j + 1, i) + a * val(q, j + 1, i + 1)));
  });
  if (o.u) { o.f = o.u.map((u, q) => Math.hypot(u, o.v[q])); o.d = o.u.map((u, q) => (Math.atan2(-u, -o.v[q]) * 180 / Math.PI + 360) % 360); }
  return o;
}

/* ---- il punto toccato */
let segno = null, SB = {k: "", s: null};
const FR = d => `<svg viewBox="0 0 12 12" style="transform:rotate(${Math.round(d + 180)}deg)"><path d="M6 0l3.6 11L6 8.6 2.4 11z"/></svg>`;
function valoreIn(s, tt) { const T = s.t; if (tt < T[0] || tt > T[T.length - 1]) return null; let a = 0; while (a < T.length - 2 && T[a + 1] <= tt) a++; const w = Math.max(0, Math.min(1, (tt - T[a]) / (T[a + 1] - T[a]))), mi = n => s[n][a] + (s[n][a + 1] - s[n][a]) * w; if (T[a + 1] - T[a] > 200 && s.buchi) return null; if (s.hs) { const r = {}; for (const n in s) if (Array.isArray(s[n]) && n !== "t") r[n] = VICINO[n] ? s[n][w < .5 ? a : a + 1] : mi(n); return r; } const u = mi("u"), v = mi("v"); return {f: Math.hypot(u, v), g: mi("g"), d: (Math.atan2(-u, -v) * 180 / Math.PI + 360) % 360}; }
/* tutto sull'onda nel punto toccato: insieme, mare vivo, mare lungo, la piu' alta, ripidita', che cosa succede dopo */
function bollaOnda(v, s) {
  if (!(v.hs === v.hs)) return `<div class="bolla"><div>Qui non c'è mare</div></div>`;
  const m = x => x.toFixed(1).replace(".", ","), riga = (n, h, d, p) => h >= .15 ? `<tr><th>${n}<td><b>${m(h)} m</b><td>${FR(d)} ${verso(d)}<td>${Math.round(p)} s` : "";
  const T = v.pic || v.per, rip = v.hs >= .5 ? v.hs / (1.56 * T * T) : 0, come = rip > .04 ? "corta e ripida" : rip > .022 ? "formata" : rip > 0 ? "lunga, poco ripida" : "";
  const poi = [3, 6, 12, 24].map(q => [q, valoreIn(s, t + q * 60)]).filter(q => q[1] && q[1].hs === q[1].hs);
  return `<div class="bolla onda"><div class="su"><div class="q"><b>${m(v.hs)}</b><small>metri</small></div><div class="d"><em>da ${verso(v.dir)}</em><b>${FR(v.dir)} ${Math.round(v.dir)}°</b></div><div class="d"><em>periodo</em><b>${Math.round(v.per)} s</b></div></div><table>`
    + (v.hw === undefined ? "" : riga("Mare vivo", v.hw, v.dw, v.pw) + riga("Mare lungo", v.h1, v.d1, v.p1) + riga("2° mare lungo", v.h2, v.d2, v.p2)) + "</table>"
    + (v.hx ? `<p>La più alta fino a <b>${m(v.hx)} m</b>${come ? ` · ${come}` : ""}</p>` : "") + (poi.length ? `<div class="poi">${poi.map(([q, z]) => `<span><em>+${q} h</em><b>${m(z.hs)}</b></span>`).join("")}</div>` : "") + "</div>";
}
async function bolla() {
  if (!segnato || !IDX) return;
  const onde = eOnda(), k = onde ? "onde" : mod, id = k + IDX.modelli[k].corsa + punto.lat + "," + punto.lon;
  if (SB.k !== id) { SB = {k: id, s: null}; const s = await serie(k, onde ? "o" : "v", punto.lat, punto.lon); if (SB.k !== id) return; if (s && onde && PF.onde && IDX.modelli[k].gruppi.m) { const m = await serie(k, "m", punto.lat, punto.lon); if (SB.k !== id) return; Object.assign(s, m); } if (s) s.buchi = k === "kot"; SB.s = s; }
  const e = segno && segno.getElement(); if (!e) return; const s = SB.s;
  const vv = s && valoreIn(s, t), raf = S.campo === "raffica"; let h = "<i></i>";
  if (vv && onde && PF.onde) h += bollaOnda(vv, s);
  else if (vv) h += onde ? `<div class="bolla"><div class="q"><b>${vv.hs.toFixed(1)}</b><small>metri</small></div><div class="d"><em>da ${verso(vv.dir)}</em><b>${FR(vv.dir)} ${Math.round(vv.dir)}°</b><small>${vv.per.toFixed(0)} s</small></div></div>`
    : `<div class="bolla"><div class="q"><b>${Math.round((raf ? vv.g : vv.f) * PF.f)}</b><small>${raf ? "raffica" : `raff. ${Math.round(vv.g * PF.f)}`}</small></div>${raf ? `<div class="d"><em>vento</em><b>${Math.round(vv.f * PF.f)}</b></div>` : ""}<div class="d"><em>da ${verso(vv.d)}</em><b>${FR(vv.d)}</b><small>${Math.round(vv.d)}°</small></div>` + [60, 120, 180].map(q => { const z = valoreIn(s, t + q); return z ? `<div class="d"><em>+${q / 60} h</em><b>${Math.round((raf ? z.g : z.f) * PF.f)}</b><small>${FR(z.d)} ${Math.round(z.d)}°</small></div>` : ""; }).join("") + "</div>";
  else if (s === null) h += `<div class="bolla"><div>${MOD[mod]?.l || "Onde"} qui non arriva</div></div>`;
  if (e._h !== h) { e.innerHTML = e._h = h; const p = map.latLngToContainerPoint([punto.lat, punto.lon]); const b = e.querySelector(".bolla"); if (b) { b.classList.toggle("sotto", p.y < (b.classList.contains("onda") ? 330 : 150)); const w = b.offsetWidth / 2, W = map.getSize().x, dx = p.x < w + 6 ? w + 6 - p.x : p.x > W - w - 70 ? W - w - 70 - p.x : 0; b.style.marginLeft = Math.max(-w + 14, Math.min(w - 14, dx)) + "px"; } }
}
function segna(lat, lon) {
  punto = {lat: Math.max(BX[0], Math.min(BX[1], lat)), lon: Math.max(BX[2], Math.min(BX[3], lon))}; segnato = true;
  if (segno) segno.setLatLng([punto.lat, punto.lon]); else segno = L.marker([punto.lat, punto.lon], {interactive: false, keyboard: false, icon: L.divIcon({className: "punto", iconSize: [0, 0]})}).addTo(map);
  segno.getElement()._h = ""; bolla(); grafico();
}
/* un tocco sul riquadro lo chiude */
function togli() { segnato = false; if (segno) { segno.remove(); segno = null; } SB = {k: "", s: null}; grafico(); salva(); }
map.on("click", e => {
  const bo = segno?.getElement()?.querySelector(".bolla")?.getBoundingClientRect(), {clientX: X, clientY: Y} = e.originalEvent;
  if (bo && X >= bo.left - 4 && X <= bo.right + 4 && Y >= bo.top - 4 && Y <= bo.bottom + 4) return togli();
  const m = tocco(e.containerPoint), z = zoneIn(e.latlng.lat, e.latlng.lng);
  if (m) return scheda(NOMI_S[m[0]] ?? "Segnalamento", m[3], [m[5] && "Luce: " + m[5], m[4] && /lateral|cardinal/.test(m[0]) && {port: "rosso, da lasciare a sinistra entrando", starboard: "verde, da lasciare a dritta entrando", north: "cardinale nord", south: "cardinale sud", east: "cardinale est", west: "cardinale ovest"}[m[4]]]);
  if (z.length) scheda(ZONA[z[0].c], z[0].nome, [z[0].reg]); else Q("scheda").hidden = true;
  segna(e.latlng.lat, e.latlng.lng);
});
const NOMI_S = {light_major: "Faro", light_minor: "Fanale", harbour: "Porto", small_craft_facility: "Servizi per la nautica", wreck: "Relitto", rock: "Scoglio", obstruction: "Ostacolo", anchorage: "Ancoraggio", buoy_lateral: "Boa laterale", beacon_lateral: "Meda laterale", buoy_cardinal: "Boa cardinale", beacon_cardinal: "Meda cardinale", buoy_special_purpose: "Boa speciale", beacon_special_purpose: "Meda speciale", buoy_isolated_danger: "Pericolo isolato", beacon_isolated_danger: "Pericolo isolato", buoy_safe_water: "Acque sicure", landmark: "Punto cospicuo", mooring: "Ormeggio"};
const ZONA = {tiro: "Zona militare o poligono: non entrare", vietata: "Zona vietata", regole: "Zona con regole: si passa", parco: "Parco o riserva", traffico: "Schema di separazione del traffico", ancoraggio: "Zona di ancoraggio"};
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
function scheda(t0, nome, righe) { const s = Q("scheda"); s.innerHTML = `<b>${esc(nome || t0)}</b>${nome ? `<p>${esc(t0)}</p>` : ""}${righe.filter(Boolean).map(r => `<p>${esc(r)}</p>`).join("")}<button aria-label="Chiudi">×</button>`; s.hidden = false; s.querySelector("button").onclick = () => s.hidden = true; }

/* ---- ore */
const cur = Q("cur"); let gioca = 0;
function vai(tt, daCur) { t = Math.max(T0, Math.min(T1, tt)); PF.modello(); if (!daCur) cur.value = Math.round((t - T0) / 15); oraTesto(); ridisegna(); steccaG(); avvisa(); }
function oraTesto() {
  Q("ora").textContent = fO.format(t * MIN).replace(",", "").replace(/ (\d\d:)/, ", $1");
  const m = IDX.modelli[modCampo()]; let c = "";
  if (m) { const q = istanti(modCampo(), t), id = (q && m.corse ? m.corse[q[0]] : m.corsa).split("_"); const e = Date.UTC(+id[0].slice(0, 4), id[0].slice(4, 6) - 1, +id[0].slice(6), +id[1]); c = `${eOnda() ? PF.onde ? IDX.modelli.onde.nome : "Onde" : MOD[mod].n} · ${fD.format(e)} ore ${oraLoc(e / MIN)}`; }
  Q("sotto").textContent = c;
  document.querySelectorAll(".stecca.q").forEach(s => s.style.left = (t - T0) / (T1 - T0) * 100 + "%");
}
cur.addEventListener("input", () => { ferma_(); vai(T0 + cur.value * 15, true); });
const ferma_ = () => { if (gioca) { cancelAnimationFrame(gioca); gioca = 0; Q("play").innerHTML = '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>'; Q("play").setAttribute("aria-label", "Scorri le ore"); } };
Q("play").onclick = () => {
  if (gioca) return ferma_();
  Q("play").innerHTML = '<svg viewBox="0 0 24 24"><path d="M7 5h3.6v14H7zM13.4 5H17v14h-3.6z"/></svg>'; Q("play").setAttribute("aria-label", "Ferma");
  const T = IDX.modelli[modCampo()].t; if (t >= T[T.length - 1] - 5 || t < T[0]) vai(Math.max(T0, T[0])); let p = performance.now();
  const g = n => { const dt = Math.min(120, n - p); if (dt > 45) { p = n; if (inArrivo < 3) { let nt = t + dt * .11, q = istanti(modCampo(), nt); if (!q) { const s = T.find(x => x > nt); if (s === undefined) return ferma_(); nt = s; } vai(nt); } } gioca = requestAnimationFrame(g); }; gioca = requestAnimationFrame(g);
};
Q("meno").onclick = () => { ferma_(); vai(Math.ceil(t / 60 - 1) * 60); }; Q("piu").onclick = () => { ferma_(); vai(Math.floor(t / 60 + 1) * 60); };
Q("adesso").onclick = () => { ferma_(); vai(Date.now() / MIN); scorriG(true); };

function righe() {
  Q("righe").innerHTML = ORDINE.filter(k => IDX.modelli[k]).map(k => {
    const T = IDX.modelli[k].t, seg = [], ps = IDX.modelli[k].passo; let a = T[0];
    for (let i = 1; i <= T.length; i++) if (i === T.length || (T[i] - T[i - 1] > ps * 2.2 && T[i] - T[i - 1] > 60 && k !== "ecmwf")) { seg.push([a, T[i - 1]]); a = T[i]; }
    const pc = x => Math.max(0, Math.min(100, (x - T0) / (T1 - T0) * 100));
    return `<button class="riga" role="radio" aria-checked="${k === mod}" data-k="${k}" aria-label="${MOD[k].l}, fino a ${fO.format(T[T.length - 1] * MIN)}"><span class="n">${MOD[k].n}</span><span class="t">${seg.filter(s => s[1] > T0).map(s => `<u style="left:${pc(s[0])}%;width:${Math.max(.8, pc(s[1]) - pc(s[0]))}%;background:${MOD[k].c}"></u>`).join("")}<i class="stecca ora0" style="left:${pc(Date.now() / MIN)}%"></i><i class="stecca q"></i></span></button>`;
  }).join("");
  Q("righe").querySelectorAll("button").forEach(b => b.onclick = () => { scelto = b.dataset.k; scegli(scelto); });
  let g = "", d = T0; const giorno = x => fG.format(x * MIN); let inizio = T0;
  for (let x = T0 + 15; x <= T1 + 15; x += 15) if (x > T1 || giorno(x) !== giorno(inizio)) { const w = (Math.min(x, T1) - inizio) / (T1 - T0) * 100; g += `<button data-t="${inizio}" style="left:${(inizio - T0) / (T1 - T0) * 100}%;width:${w}%">${w / 100 * Q("giorni").clientWidth > 44 ? giorno(inizio).replace(",", "") : w / 100 * Q("giorni").clientWidth > 24 ? giorno(inizio).slice(0, 3) : ""}</button>`; inizio = x; }
  Q("giorni").innerHTML = g; Q("giorni").querySelectorAll("button").forEach(b => b.onclick = () => { ferma_(); const a = +b.dataset.t; let x = a; while (oraLoc(x) !== 12 && x < a + 1440) x += 30; vai(giorno(x) === giorno(a) ? x : a + 60); scorriG(); });
}
function scegli(k, zitto) {
  mod = k; if (eOnda()) S.campo = "vento";
  if (CAMPI[S.campo][1] === "a" && !IDX.modelli[k].gruppi.a?.includes(CAMPI[S.campo][2])) S.campo = "vento";
  Q("righe").querySelectorAll("button").forEach(b => b.setAttribute("aria-checked", b.dataset.k === k)); scala(); oraTesto(); ridisegna(true); if (!zitto) avvisa();
}
/* quando il modello scelto non arriva all'ora o al posto che si guarda, lo si dice e si offre la strada */
function avvisa() {
  if (IDX) { Q('avviso').classList.remove('on'); return; }
  const a = Q("avviso"); if (!IDX) return; const m = IDX.modelli[mod], q = istanti(mod, t), b = map.getBounds(); let msg = "", tasto = "", az = null;
  if (eOnda()) { a.classList.remove("on"); return; }
  if (!q) { const pr = m.t.find(x => x > t), z = ORDINE.find(k => k !== mod && ORDINE.indexOf(k) > ORDINE.indexOf(mod) && istanti(k, t)); msg = `${MOD[mod].l} a quest'ora non c'è`; if (z) { tasto = "Vedi " + MOD[z].n.replace("Phoen.", "Phoenician"); az = () => scegli(z); } else if (pr) { tasto = "Vai a " + fH.format(pr * MIN); az = () => vai(pr); } }
  else if (b.getSouth() > m.box[1] || b.getNorth() < m.box[0] || b.getWest() > m.box[3] || b.getEast() < m.box[2]) { msg = `${MOD[mod].l} qui non arriva`; tasto = "Vai dove c'è"; az = () => map.fitBounds([[m.box[0], m.box[2]], [m.box[1], m.box[3]]]); }
  a.classList.toggle("on", !!msg); if (msg) { a.innerHTML = `<span>${msg}</span>${tasto ? `<button>${tasto}</button>` : ""}`; const y = a.querySelector("button"); if (y) y.onclick = az; }
}
function scala() {
  const [v, u] = SCALE[S.campo], l = lut();
  Q("scala").innerHTML = v.map((x, i) => { const n = typeof x === "string" ? i + 1 : S.campo === "vento" || S.campo === "raffica" ? x / PF.f + .01 : x, c = colore(l, n), [r, g, b] = c.match(/\d+/g).map(Number); return `<span class="${r * .3 + g * .59 + b * .11 > 150 ? "s" : ""}" style="background:${c}">${x}</span>`; }).join("") + (u ? `<em>${u}</em>` : "");
}

/* ---- grafico settimanale */
const EXTRA = {pre: ["Pressione", "hPa"], tem: ["Temperatura", "°C"], pio: ["Pioggia", "mm/h"], nub: ["Nuvole", "%"], onde: ["Onde", "m"]}; let extra = new Set(), _g = 0;
const PO = 6, GX0 = 0;   // pixel per ora
function dove() {
  if (!nomi) return ["", ""]; let r = 1e9, q = null; const c = Math.cos(punto.lat * Math.PI / 180);
  for (const n of nomi) { if (!"CKI".includes(n[3]) || (n[3] === "C" && n[4] < 4000) || (n[3] !== "C" && n[4] < 2) || (n[3] === "I" && n[4] > 2)) continue; const d = Math.hypot((n[1] - punto.lat) * 60, (n[2] - punto.lon) * 60 * c) * (n[3] === "C" && n[4] > 40000 ? .8 : 1); if (d < r) { r = d; q = n; } }
  const g = v => { const a = Math.abs(v), d = Math.floor(a); return `${d}°${((a - d) * 60).toFixed(1).padStart(4, "0")}′`; }, co = `${g(punto.lat)} N  ${g(punto.lon)} E`;
  if (!q) return [co, ""]; const dy = (punto.lat - q[1]) * 60, dx = (punto.lon - q[2]) * 60 * c, m = Math.hypot(dx, dy);
  return [m < 1.2 ? q[0] : `${m < 10 ? m.toFixed(0) : Math.round(m)} mn a ${verso((Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360)} di ${q[0]}`, co];
}
async function grafico() {
  if (!IDX || !Q("grafico").offsetParent) return; const io = ++_g, [a, b] = dove(); Q("dove").textContent = a; Q("dovec").textContent = b;
  const dentro = k => { const x = IDX.modelli[k]?.box; return x && punto.lat >= x[0] && punto.lat <= x[1] && punto.lon >= x[2] && punto.lon <= x[3]; };
  if (!dentro(gmod)) gmod = "ecmwf";
  Q("gm").innerHTML = [...ORDINE].reverse().filter(k => IDX.modelli[k]).map(k => `<button role="radio" data-k="${k}" aria-checked="${k === gmod}" ${dentro(k) ? "" : "disabled"}>${MOD[k].n.replace("Phoen.", "Phoenician")}</button>`).join("");
  Q("gm").querySelectorAll("button").forEach(x => x.onclick = () => { gmod = x.dataset.k; grafico(); });
  Q("gv").innerHTML = Object.entries(EXTRA).map(([k, v]) => `<button data-k="${k}" aria-pressed="${extra.has(k)}">${v[0]}</button>`).join("");
  Q("gv").querySelectorAll("button").forEach(x => x.onclick = () => { extra.has(x.dataset.k) ? extra.delete(x.dataset.k) : extra.add(x.dataset.k); grafico(); });
  const [W, E, AE, A, O] = await Promise.all([serie(gmod, "v", punto.lat, punto.lon), gmod === "ecmwf" ? null : serie("ecmwf", "v", punto.lat, punto.lon), serie("ecmwf", "a", punto.lat, punto.lon), gmod === "ecmwf" ? null : serie(gmod, "a", punto.lat, punto.lon), extra.has("onde") ? serie("onde", "o", punto.lat, punto.lon) : null]);
  if (io !== _g || !W) return; disegnaG(W, E, AE, A, O);
}
function disegnaG(W, E, AE, A, O) {
  const w = (T1 - T0) / 60 * PO, X = x => (x - T0) / 60 * PO, dentro = i => i >= T0 - 180 && i <= T1 + 180; let s = "", y = 0; const TX = "#1f2d3a", T2 = "#55636f", FL = "#dfe3e2";
  const buco = (T, i, k) => T[i] - T[i - 1] > IDX.modelli[k].passo * 2.2 && T[i] - T[i - 1] > 60 && k !== "ecmwf" && k !== "onde";
  const linea = (T, V, Y, k) => { let p = "", su = false; T.forEach((x, i) => { if (!dentro(x) || !(V[i] === V[i])) { su = false; return; } p += (su && !buco(T, i, k) ? "L" : "M") + X(x).toFixed(1) + " " + Y(V[i]).toFixed(1); su = true; }); return p; };
  // giorni
  let gg = "", mez = []; for (let x = Math.ceil(T0 / 60) * 60; x <= T1; x += 60) { const h = oraLoc(x); if (h === 0) mez.push(x); if (h === 6 || h === 12 || h === 18) gg += `<text x="${X(x)}" y="27" font-size="10" fill="${T2}" text-anchor="middle">${String(h).padStart(2, "0")}</text>`; }
  const basso = innerHeight <= 480 && innerWidth > innerHeight, HV = basso ? 58 : innerHeight > 700 && innerWidth > innerHeight ? 170 : 100, tit = 32, max = Math.max(20, Math.ceil((Math.max(...W.g.filter((v, i) => dentro(W.t[i]) && v === v), ...(E ? E.g.filter((v, i) => dentro(E.t[i]) && v === v) : [0])) + 2) / 10) * 10), Y = v => tit + HV - v / max * HV;
  for (let v = 0; v <= max; v += 10) s += `<path d="M0 ${Y(v)}H${w}" stroke="${FL}"/>`;
  if (E) s += `<path d="${linea(E.t, E.f, Y, "ecmwf")}" fill="none" stroke="#8f86a8" stroke-width="1.6" stroke-dasharray="5 4"/>`;
  // area del vento colorata con la scala della carta
  const gr = `<linearGradient id="gv1" x1="0" x2="0" y1="${Y(0)}" y2="${Y(max)}" gradientUnits="userSpaceOnUse">${Array.from({length: 13}, (_, i) => `<stop offset="${i / 12}" stop-color="${colore(LUT.vento, max * i / 12)}"/>`).join("")}</linearGradient>`;
  let ar = "", cu = []; const chiudi = () => { if (cu.length > 1) ar += `M${X(cu[0][0])} ${Y(0)}` + cu.map(([x, v]) => `L${X(x).toFixed(1)} ${Y(v).toFixed(1)}`).join("") + `L${X(cu[cu.length - 1][0])} ${Y(0)}Z`; cu = []; };
  W.t.forEach((x, i) => { if (!dentro(x)) return; if (cu.length && buco(W.t, i, gmod)) chiudi(); if (W.f[i] === W.f[i]) cu.push([x, W.f[i]]); }); chiudi();
  s += `<path d="${ar}" fill="url(#gv1)" opacity=".9"/><path d="${linea(W.t, W.f, Y, gmod)}" fill="none" stroke="${TX}" stroke-width="1.8"/><path d="${linea(W.t, W.g, Y, gmod)}" fill="none" stroke="${TX}" stroke-width="1.3" stroke-dasharray="1.5 3" stroke-linecap="round"/>`;
  y = tit + HV + 4;
  // caselle ogni 3 ore: direzione, vento, raffica
  const cel = 3 * PO, alle = []; for (let x = Math.ceil(T0 / 180) * 180; x <= T1; x += 180) alle.push(x);
  const val = (S1, x) => { let i = S1.t.findIndex(q => q >= x); if (i < 0) return null; if (S1.t[i] !== x) { if (!i || buco(S1.t, i, gmod)) return null; } const v = valoreIn(S1, x); return v && v.f === v.f ? v : null; };
  for (const x of alle) {
    const v = val(W, x); if (!v || X(x) < cel / 2 || X(x) > w - cel / 2) continue; const cx = X(x), box = (yy, n) => { const c = colore(LUT.vento, n), [r, g, b] = c.match(/\d+/g).map(Number); return `<rect x="${cx - cel / 2 + .5}" y="${yy}" width="${cel - 1}" height="17" fill="${c}"/><text x="${cx}" y="${yy + 12.5}" font-size="11" font-weight="650" text-anchor="middle" fill="${r * .3 + g * .59 + b * .11 > 150 ? TX : "#fff"}">${Math.round(n)}</text>`; };
    s += `<g transform="translate(${cx} ${y + 9}) rotate(${Math.round(v.d + 180)})"><path d="M0-7.5L4.2 6 0 3.2-4.2 6z" fill="${TX}"/></g>` + box(y + 20, v.f) + box(y + 38, v.g);
  }
  const yN = [[y + 12, "da"], [y + 32, "nodi"], [y + 50, "raff."]]; y += 60;
  // temporali: dal modello scelto se li ha, se no da ECMWF
  const TM = A && A.tmp ? [A, gmod] : [AE, "ecmwf"]; let tm = "", nt = 0, tf = 0;
  if (TM[0]) { let i = 0; const T = TM[0].t, C = ["", "#f3cd4e", "#eb8228", "#be1c30"]; while (i < T.length) { const l = TM[0].tmp[i]; if (!(l > 0) || !dentro(T[i])) { i++; continue; } let j = i; while (j + 1 < T.length && TM[0].tmp[j + 1] === l) j++; const pa = i ? T[i - 1] : T[i] - 60, a = Math.max(0, X(TM[1] === "ecmwf" ? pa : (pa + T[i]) / 2)), b = Math.min(w, X(T[j])); if (b > a) { tm += `<rect x="${a}" y="${y + 3}" width="${Math.max(4, b - a)}" height="16" rx="3" fill="${C[l]}"/>`; if (b - a > 10) tm += `<path transform="translate(${(a + b) / 2 - 5} ${y + 4})" d="M6 0 1 8h3.6L3 14l6-8.4H5.4z" fill="${l === 1 ? TX : "#fff"}"/>`; nt++; if (l === 3) tf++; } i = j + 1; } }
  s += `<rect x="0" y="${y + 3}" width="${w}" height="16" rx="3" fill="#eceeec"/>` + tm; yN.push([y + 15, "tempor."]); y += 24;
  // valori in piu', ognuno nella sua striscia
  for (const k of ["pre", "tem", "pio", "nub", "onde"]) {
    if (!extra.has(k)) continue; const S1 = k === "onde" ? O : A && A[k] ? A : AE, n = k === "onde" ? "hs" : k, mk1 = k === "onde" ? "onde" : A && A[k] ? gmod : "ecmwf"; if (!S1) continue;
    const V = S1[n], u = V.filter((v, i) => dentro(S1.t[i]) && v === v); if (!u.length) continue; let lo = Math.min(...u), hi = Math.max(...u);
    if (k === "pre") { lo = Math.floor((lo - 1) / 4) * 4; hi = Math.ceil((hi + 1) / 4) * 4; } else if (k === "tem") { lo = Math.floor((lo - 1) / 2) * 2; hi = Math.ceil((hi + 1) / 2) * 2; } else { lo = 0; hi = k === "nub" ? 100 : k === "pio" ? Math.max(2, Math.ceil(hi)) : Math.max(1, Math.ceil(hi * 2) / 2); }
    const h = 50, y0 = y + 20, YY = v => y0 + h - (v - lo) / (hi - lo) * h, C = {pre: "#1f2d3a", tem: "#b4472e", pio: "#2e60be", nub: "#7b8893", onde: "#1f7a8c"}[k];
    s += `<path d="M0 ${YY(lo)}H${w}M0 ${YY(hi)}H${w}" stroke="${FL}"/>`;
    if (k === "pio") S1.t.forEach((x, i) => { if (dentro(x) && V[i] >= .05 && i) s += `<rect x="${X(S1.t[i - 1]) + .5}" y="${YY(V[i])}" width="${Math.max(1, X(x) - X(S1.t[i - 1]) - 1)}" height="${y0 + h - YY(V[i])}" fill="${C}"/>`; });
    else { const p = linea(S1.t, V, YY, mk1); if (k === "nub") s += `<path d="${p}L${X(Math.min(T1 + 180, S1.t[S1.t.length - 1]))} ${YY(0)}L${X(Math.max(T0 - 180, S1.t[0]))} ${YY(0)}Z" fill="${C}" opacity=".4"/>`; else s += `<path d="${p}" fill="none" stroke="${C}" stroke-width="1.8"/>`; }
    for (const x of alle) if (oraLoc(x) % 12 < 3 && X(x) > 20 && X(x) < w - 20) { const i = S1.t.findIndex(q => q >= x); if (i >= 0 && k !== "nub" && (k !== "pio" || V[i] >= .1) && V[i] === V[i]) s += `<text x="${X(x)}" y="${Math.max(y0 + 1, YY(V[i]) - 5)}" font-size="10.5" font-weight="600" text-anchor="middle" fill="${TX}" stroke="#fdfcf9" stroke-width="3" paint-order="stroke">${k === "pre" || k === "tem" ? Math.round(V[i]) : V[i].toFixed(1)}</text>`; }
    s += `<text class="fisso" data-f="1" x="0" y="${y + 12}" font-size="11.5" font-weight="650" fill="${TX}">${EXTRA[k][0]} <tspan fill="${T2}" font-weight="500">${EXTRA[k][1]}${mk1 !== gmod && k !== "onde" ? " · ECMWF" : ""}</tspan></text>`; y = y0 + h + 6;
  }
  const H = y + 2;
  gg += mez.map(x => `<path d="M${X(x)} 2V${H}" stroke="#b9c2c5"/>`).join("") + [T0, ...mez].map((x, i, l) => (l[i + 1] || T1) - x > 400 ? `<text x="${X(x) + 5}" y="12" font-size="11.5" font-weight="650" fill="${TX}">${fG.format((x + 60) * MIN).replace(",", "")}</text>` : "").join("");
  const no = X(Date.now() / MIN);
  Q("svg").innerHTML = `<svg width="${w}" height="${H}" viewBox="0 0 ${w} ${H}" role="img" aria-label="Vento, raffica e direzione per sette giorni"><defs>${gr}</defs>${s}${gg}<path d="M${no} 16V${H}" stroke="#9c1a24" stroke-width="1.5"/><path id="gs" d="M0 16V${H}" stroke="${TX}" stroke-width="2"/><g id="et">${yN.map(([b, x]) => `<text x="4" y="${b}" font-size="10" font-weight="600" fill="${T2}" stroke="#fdfcf9" stroke-width="3.5" paint-order="stroke">${x}</text>`).join("")}${Array.from({length: max / 10}, (_, i) => `<text x="4" y="${Y((i + 1) * 10) + 10}" font-size="10" fill="${T2}" stroke="#fdfcf9" stroke-width="3" paint-order="stroke">${(i + 1) * 10}</text>`).join("")}</g></svg>`;
  Q("svg").firstChild.onclick = e => { ferma_(); const r = e.currentTarget.getBoundingClientRect(); vai(Math.round((T0 + (e.clientX - r.left) / PO * 60) / 30) * 30); };
  const fin = x => fO.format(x[x.length - 1] * MIN).replace(",", "");
  Q("gn").innerHTML = `Linea piena il vento, puntini la raffica${E ? `, tratteggio ECMWF per confronto. ${MOD[gmod].l} arriva a ${fin(W.t)}` : ""}. ${nt ? (tf ? "Temporali forti possibili (rosso)" : "Temporali possibili") + `, stima da ${MOD[TM[1]].l}, non tarata.` : `Nessun temporale visto da ${MOD[TM[1]].l}.`}`;
  steccaG(); etichette(); if (!disegnaG.fatto) { disegnaG.fatto = 1; scorriG(true); }
}
function steccaG() { const g = Q("gs"); if (g) g.setAttribute("transform", `translate(${(t - T0) / 60 * PO} 0)`); if (gioca) scorriG(); }
function scorriG(sub) { const s = Q("scorri"), x = (t - T0) / 60 * PO; if (sub || x < s.scrollLeft + 60 || x > s.scrollLeft + s.clientWidth - 40) s.scrollLeft = x - 90; }
const etichette = () => { const e = Q("et"), x = Q("scorri").scrollLeft; if (e) e.setAttribute("transform", `translate(${x} 0)`); document.querySelectorAll("#svg [data-f]").forEach(q => q.setAttribute("transform", `translate(${x + 4} 0)`)); };
Q("scorri").addEventListener("scroll", etichette, {passive: true});
/* quando il riquadro cambia misura il centro resta il centro (e il punto toccato resta in vista) */
function ricentra() { const c = map.getCenter(), z = map.getZoom(); map.invalidateSize({pan: false}); const v = map.getSize(); map.setView(c, z, {animate: false}); if (segnato && Q("pan").classList.contains("aperto")) { const p = map.latLngToContainerPoint([punto.lat, punto.lon]); if (p.y > v.y - 30 || p.y < 110) map.panBy([0, p.y - v.y * .72], {animate: false}); } }
Q("b-graf").onclick = () => { const a = Q("pan").classList.toggle("aperto"); Q("b-graf").setAttribute("aria-expanded", a); Q("b-graf").textContent = a ? "Chiudi" : "Grafico"; ricentra(); if (a && !segnato) segna(punto.lat, punto.lon); grafico(); };

/* ---- strati, pulsanti, info */
/* le scelte restano sul dispositivo: strati, colore, modello toccato, posizione della carta, punto. L'ora si ritrova solo entro 6 ore e se non e' passata. */
let PRIMA = {}, partita = false, scelto = null; try { PRIMA = JSON.parse(localStorage.pfsictempo || "{}") || {}; } catch (e) {}
const salva = () => { if (!partita) return; const c = map.getCenter(); try { localStorage.pfsictempo = JSON.stringify({campo: S.campo, mod: scelto, gmod, c: [+c.lat.toFixed(4), +c.lng.toFixed(4)], z: +map.getZoom().toFixed(2), p: segnato ? [+punto.lat.toFixed(4), +punto.lon.toFixed(4)] : null, t: Math.abs(t - Date.now() / MIN) > 30 ? Math.round(t) : 0, quando: Date.now(), rilievo: S.rilievo, carta: S.carta, fondali: S.fondali, fari: S.fari, rotte: S.rotte, zone: S.zone, stile: S.stile, isobare: S.isobare, fasce: S.fasce, onda: S.onda, extra: [...extra]}); } catch (e) {} };
function strati() {
  const ha = k => ONDA[k] ? !!IDX.modelli.onde?.gruppi[CAMPI[k][1]] : k !== "nevica" || Object.values(IDX.modelli).some(m => m.gruppi.a?.includes("nev"));
  const sw = (k, n, on, dis, sub) => `<button class="voce" role="switch" data-s="${k}" aria-checked="${!!on}" ${dis ? "disabled" : ""}><span>${n}${sub ? `<small>${sub}</small>` : ""}</span><i></i></button>`;
  Q("strati-c").innerHTML = `<h3>Colore sulla carta</h3><div class="campi" role="radiogroup">${Object.keys(CAMPI).filter(ha).map(k => `<button role="radio" data-c="${k}" aria-checked="${k === S.campo}">${CAMPI[k][0]}</button>`).join("")}</div>
  ${PF.onde ? `<h3>Onde</h3>${sw("creste", "Onde in movimento", S.onda === "creste", false, "se no frecce ferme")}` : ""}<h3>Vento</h3>${sw("fasce", "Fasce di colore", S.fasce, S.campo !== "vento" && S.campo !== "raffica", "colori netti, anche sulla terra")}${sw("scie", "Scie animate", S.stile === "particelle")}${sw("frecce", "Frecce", S.stile === "frecce")}${sw("isobare", "Isobare", S.isobare)}${sw("kmh", "Vento in km/h", PF.kmh, false, "se no in nodi")}
  <h3>Carta</h3>${sw("rilievo", "Rilievo e curve di livello", S.rilievo)}${sw("carta", "Carta nautica", S.carta)}${sw("fondali", "Fondali", S.fondali, !S.carta, "20, 50, 200 m")}${sw("fari", "Fari, fanali, boe, porti", S.fari, !S.carta)}${sw("rotte", "Traghetti e traffico", S.rotte, !S.carta)}${sw("zone", "Zone vietate e riserve", S.zone, !S.carta)}`;
  Q("strati-c").querySelectorAll("[data-c]").forEach(b => b.onclick = () => { campo(b.dataset.c); strati(); });
  Q("strati-c").querySelectorAll("[data-s]").forEach(b => b.onclick = () => { const k = b.dataset.s; if (k === "kmh") return PF.unita(); if (k === "scie") S.stile = S.stile === "particelle" ? "" : "particelle"; else if (k === "creste") S.onda = S.onda === "creste" ? "frecce" : "creste"; else if (k === "frecce") S.stile = S.stile === "frecce" ? "" : "frecce"; else { S[k] = !S[k]; if (k === "fasce" && S.fasce) S.stile = "frecce"; } scala(); aggiorna(); strati(); });
}
function campo(k) {
  S.campo = k; const c = CAMPI[k];
  if (c[1] === "a" && !IDX.modelli[mod].gruppi.a?.includes(c[2])) { const ce = q => IDX.modelli[q]?.gruppi.a?.includes(c[2]), z = ["ph1", "icon", "ecmwf"].find(q => ce(q) && istanti(q, t)) || ["ph1", "icon", "ecmwf"].find(ce) || "ecmwf"; const n = mod; scegli(z, true); S.campo = k; const a = Q("avviso"); scala(); oraTesto(); ridisegna(true); a.innerHTML = `<span>${c[0]}: ${MOD[n].l} non ce l'ha, vedi ${MOD[z].l}</span>`; a.classList.add("on"); setTimeout(avvisa, 4500); return; }
  scala(); oraTesto(); ridisegna(true); pulisciScie(); avvisa(); SB.k = "";
}
function aggiorna() { Q("b-rilievo").setAttribute("aria-pressed", S.rilievo); Q("b-carta").setAttribute("aria-pressed", S.carta); accendi(); pulisciScie(); ridisegna(true); if (!S.carta) Q("scheda").hidden = true; salva(); }
Q("b-rilievo").onclick = () => { S.rilievo = !S.rilievo; aggiorna(); }; Q("b-carta").onclick = () => { S.carta = !S.carta; aggiorna(); };
const apri = (id, si) => { Q(id).hidden = !si; if (id === "strati") Q("b-strati").setAttribute("aria-expanded", si); };
Q("b-strati").onclick = () => { strati(); apri("strati", true); };
Q("b-info").onclick = () => {
  Q("info-c").innerHTML = `<img src="logo.png" alt="Pistrice Sailing"><p><b>Phoenician e Kothon sono modelli sperimentali</b>, calcolati partendo da ECMWF. Vanno confrontati con gli altri e con quello che si vede in mare: non sostituiscono i bollettini ufficiali.</p>
  <p>La carta nautica è un ausilio, non una carta ufficiale: i segnalamenti vengono da volontari e possono mancare o essere vecchi.</p>
  <p>I temporali sono una stima ricavata dal modello che si guarda: Phoenician (intensità della nube e vento verso l'alto), ICON-2I (indice dei fulmini) o ECMWF (energia dell'aria e pioggia), con soglie nostre non ancora tarate. La neve che cade è solo di Phoenician.</p>
  <p>Vento in nodi a 10 metri; direzione da cui viene. Ore italiane. Vicino a terra le onde valgono per il largo.</p>
  <p><b>Fonti.</b> ECMWF dati aperti (CC BY 4.0). Onde: E.U. Copernicus Marine Service Information, modello del Mediterraneo a 4 km. ICON-2I: Agenzia ItaliaMeteo e Arpae, via MeteoHub (CC BY 4.0). Fondali: EMODnet Bathymetry (CC BY 4.0). Segnalamenti, traghetti e zone: © OpenStreetMap contributors (ODbL). Rilievo: Copernicus DEM GLO-30, © DLR e Airbus, fornito da Unione europea ed ESA. Costa: GSHHG e Copernicus DEM. Nomi: GeoNames (CC BY 4.0). Mappa: Leaflet.</p>
  <p>Dati letti ${fO.format(new Date(IDX.fatto))}.</p><p class="motto">I like the shape of the sail</p><p>Crafted by Giuseppe Ferrarella</p>`; apri("info", true);
};
document.querySelectorAll("[data-chiudi]").forEach(b => b.onclick = () => apri(b.dataset.chiudi, false)); document.querySelectorAll(".foglio").forEach(f => f.onclick = e => { if (e.target === f) apri(f.id, false); });
addEventListener("keydown", e => { if (e.key === "Escape") { apri("strati", false); apri("info", false); } });
Q("b-qui").onclick = () => navigator.geolocation ? navigator.geolocation.getCurrentPosition(p => { const {latitude: a, longitude: o} = p.coords; if (a < BX[0] || a > BX[1] || o < BX[2] || o > BX[3]) return dillo("Sei fuori dalla zona della carta"); map.setView([a, o], Math.max(11, map.getZoom())); segna(a, o); }, () => dillo("Posizione non disponibile: controlla il permesso"), {enableHighAccuracy: true, timeout: 12000}) : dillo("Posizione non disponibile");
function dillo(m) { const a = Q("avviso"); a.innerHTML = `<span>${m}</span>`; a.classList.add("on"); setTimeout(avvisa, 4000); }

/* ---- partenza */
async function carica(prima) {
  const r = await fetch(D + "indice.json?" + Math.floor(Date.now() / 3e5), {cache: "no-store"}); if (!r.ok) throw r.status; const d = await r.json();
  if (!prima && d.fatto === IDX.fatto) return; IDX = d;
  if (d.modelli.ph1?.maglia) { MOD.ph1.n = "Phoen. " + d.modelli.ph1.maglia; MOD.ph1.l = "Phoenician " + d.modelli.ph1.maglia; }   // la maglia la dicono i dati
  for (const k in d.modelli) { const T = d.modelli[k].t, q = T.slice(1).map((x, i) => x - T[i]).sort((a, b) => a - b); d.modelli[k].passo = q[q.length >> 1] || 60; }
  const ora = Date.now() / MIN; T0 = Math.floor(ora / 60 - 3) * 60; const F = d.modelli.ecmwf || Object.values(d.modelli)[0]; T1 = Math.min(T0 + 7 * 1440 + 180, F.t[F.t.length - 1]); cur.max = Math.floor((T1 - T0) / 15);
  if (prima) {
    t = PRIMA.t > ora && PRIMA.t < T1 && Date.now() - PRIMA.quando < 6 * 3600e3 ? PRIMA.t : ora;
    if (IDX.modelli[PRIMA.mod] && MOD[PRIMA.mod]) scelto = PRIMA.mod;
    mod = [scelto, "ph1", "ph3", "icon", "ecmwf"].find(k => k && istanti(k, t)) || "ecmwf"; if (IDX.modelli[PRIMA.gmod] && MOD[PRIMA.gmod]) gmod = PRIMA.gmod;
    if (!CAMPI[S.campo] || (eOnda() && !d.modelli.onde?.gruppi[CAMPI[S.campo][1]])) S.campo = "vento";
    const x = d.modelli.kot?.box || [37.93, 38.32, 13.03, 13.62]; map.fitBounds([[x[0], x[2]], [x[1], x[3]]], {animate: false, padding: innerWidth > innerHeight && innerHeight > 500 ? [70, 50] : [8, 8]});
    if (Array.isArray(PRIMA.c) && PRIMA.z > 0) map.setView(PRIMA.c, PRIMA.z, {animate: false});
    if (Array.isArray(PRIMA.p)) punto = {lat: PRIMA.p[0], lon: PRIMA.p[1]};
  } else { pez.clear(); SB.k = ""; if (!IDX.modelli[mod]) mod = "ecmwf"; }
  if (prima) PF.parti(); righe(); scala(); vai(t); ridisegna(true); avvisa(); grafico(); if (prima && S.campo !== "vento") campo(S.campo);
}
try { const s = JSON.parse(localStorage.pfsictempo || "{}"); for (const k in s) if (k === "extra") extra = new Set(s.extra); else if (k in S) S[k] = s[k]; } catch (e) {}
map.setView(PF.centro || [38.19, 13.42], innerWidth > innerHeight ? 10.3 : 10.1);
tela.terra.addTo(map); tela.campo.addTo(map); tela.segni.addTo(map); tela.frecce.addTo(map); aggiorna();
new ResizeObserver(ricentra).observe(Q("vista"));
matchMedia("(orientation:landscape)").addEventListener("change", () => setTimeout(() => { ricentra(); if (segnato) map.setView([punto.lat, punto.lon], map.getZoom(), {animate: false}); righe(); oraTesto(); grafico(); }, 120));
let salvaT = 0; const salvaDopo = () => { clearTimeout(salvaT); salvaT = setTimeout(salva, 400); };
["click", "pointerup", "input", "keyup"].forEach(q => document.addEventListener(q, salvaDopo, {passive: true, capture: true})); map.on("moveend", salvaDopo);
document.addEventListener("visibilitychange", () => { if (document.hidden) salva(); }); addEventListener("pagehide", salva);
carica(true).then(() => { partita = true; if (Array.isArray(PRIMA.p) || Q("grafico").offsetParent) segna(punto.lat, punto.lon); anima(); }).catch(() => { Q("ora").textContent = "Previsione non disponibile"; Q("sotto").textContent = "Controlla la rete e riapri la pagina"; });
let vista_ = Date.now(); document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - vista_ > 10 * MIN) { vista_ = Date.now(); carica(false).catch(() => {}); } }); setInterval(() => { if (!document.hidden) { vista_ = Date.now(); carica(false).catch(() => {}); } }, 20 * MIN);
