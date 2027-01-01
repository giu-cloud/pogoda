"use strict";
/* Strato «Neve al suolo» sopra la carta di Phoenician Forecast (phoenician/pagina/app.js). Si carica dopo app.js e non ne cambia una riga:
   aggiunge un campo, disegna i suoi pezzetti (neve/sicilia/calcolo.py), la bolla del punto toccato e il foglio col grafico.
   Se i dati della neve non arrivano il pulsante sparisce e la carta resta com'era. */
(() => {
  const BN = PF.neve || "https://raw.githubusercontent.com/giu-cloud/pogoda/neve-sicilia/";
  let N = null, posto = null, lungo = null, rilievo0 = null, era = false; const pz = new Map(); let inRete = 0;
  CAMPI.neve = ["Neve al suolo", "s", "sno"];
  LUT.neve = mk([[0, [255, 255, 255], 0], [.4, [255, 255, 255], 0], [1, [250, 253, 255], .86], [3, [238, 246, 255], .95], [8, [204, 226, 252]], [20, [146, 188, 244]], [40, [98, 138, 228]], [80, [96, 82, 198]], [140, [122, 48, 160]], [200, [104, 18, 112]]], 2001, 200);
  SCALE.neve = [[1, 5, 10, 20, 40, 80, 150], "cm"];
  const GR = {s: 1, g: 1, n: 1, h: 1, f: 5}, acceso = () => S.campo === "neve";
  const num = (v, n = 0) => v.toFixed(n).replace(".", ","), cm = v => !(v === v) ? "–" : v < .25 ? "0" : v < 1 ? "meno di 1" : num(v, v < 9.5 && v % 1 > .05 ? 1 : 0);
  const fL = o => new Intl.DateTimeFormat("it-IT", {timeZone: FUSO, ...o}), fB = fL({weekday: "short", day: "numeric", hour: "2-digit", minute: "2-digit"});
  const quando = x => fL({weekday: "long"}).format(x * MIN) + (x - Date.now() / MIN > 5 * 1440 ? " " + fL({day: "numeric"}).format(x * MIN) : "") + " alle " + oraLoc(x);

  /* ---- pezzetti */
  const tempi = g => g === "f" || g === "h" ? [0] : g === "n" ? N.n : N.s;
  function pezzoN(g, lev, tj, ti, tc) {
    const chi = lev + "_" + tj + "_" + ti, id = g + chi + "_" + tc, L0 = N.livelli[lev]; let p = pz.get(id); if (p) { pz.delete(id); pz.set(id, p); return p; }
    const nj = Math.min(N.ts, L0.nj - tj * N.ts), ni = Math.min(N.ts, L0.ni - ti * N.ts), nt = Math.min(N.tc, tempi(g).length - tc * N.tc);
    p = {nj, ni, nt, v: null, vuoto: !((N.pieni[g][chi] || 0) >> tc & 1), att: null}; pz.set(id, p); if (p.vuoto) return p;
    inRete++;
    p.att = fetch(`${BN}${N.corsa}/${g}/${chi}_${tc}.bin`).then(r => { if (!r.ok) throw r.status; return gunzip(r); }).then(b => {
      const n = GR[g] * nt * nj * ni, o = new Int16Array(n); let i = 0;
      for (let q = 0; q < GR[g] * nt; q++) { let pr = 0; for (let j = 0; j < nj; j++) { let c = pr; for (let a = 0; a < ni; a++, i++) { c = c + (b[i] | b[i + n] << 8) & 65535; if (!a) pr = c; o[i] = c > 32767 ? c - 65536 : c; } } }
      p.v = o; return p;
    }).catch(() => { setTimeout(() => pz.delete(id), 4000); return null; }).finally(() => { inRete--; if (acceso()) ridisegna(); });
    if (pz.size > 700) for (const [a, q] of pz) { if (pz.size <= 520) break; if (q.v || q.vuoto) pz.delete(a); }
    return p;
  }
  function traN(T, tt) { if (tt <= T[0]) return [0, 0, 0]; const u = T.length - 1; if (tt >= T[u]) return [u, u, 0]; let a = 0; while (T[a + 1] <= tt) a++; return [a, a + 1, (tt - T[a]) / (T[a + 1] - T[a])]; }

  /* ---- la carta */
  const f0 = tela.campo._f, sopra0 = window.sopraCampo;
  tela.campo._f = v => acceso() ? disegnaN(v) : f0(v);
  window.sopraCampo = (v, l) => acceso() ? (S.isobare && IDX && isobare(v, l)) : sopra0(v, l);
  const tl = document.createElement("canvas");
  function disegnaN(v) {
    FV = null; if (!N) return;
    let lev = v.mpp <= 75 ? 0 : v.mpp <= 230 ? 1 : 2, L0, j0, j1, i0, i1;
    for (; ; lev++) { L0 = N.livelli[lev]; j0 = Math.max(0, Math.floor((v.su - L0.lat0) / L0.dlat) - 1); j1 = Math.min(L0.nj - 1, Math.ceil((v.n - L0.lat0) / L0.dlat) + 1); i0 = Math.max(0, Math.floor((v.o - L0.lon0) / L0.dlon) - 1); i1 = Math.min(L0.ni - 1, Math.ceil((v.e - L0.lon0) / L0.dlon) + 1); if (lev === 2 || (j1 - j0) * (i1 - i0) < 380000) break; }
    const NJ = j1 - j0 + 1, NI = i1 - i0 + 1; if (NJ < 2 || NI < 2) return;
    const X = new Float32Array(NJ * NI), O = new Float32Array(NJ * NI).fill(1), [a, b, w] = traN(N.s, t), ts = N.ts, sc = 1 / N.scale.sno; let qualcosa = false;
    for (let tj = Math.floor(j0 / ts); tj <= Math.floor(j1 / ts); tj++) for (let ti = Math.floor(i0 / ts); ti <= Math.floor(i1 / ts); ti++) { let neve = false; for (const [q, k] of w ? [[a, 1 - w], [b, w]] : [[a, 1]]) {
      const P = pezzoN("s", lev, tj, ti, Math.floor(q / N.tc)); if (!P.v) continue; neve = qualcosa = true; const S0 = P.nj * P.ni, o = q % N.tc * S0, f = k * sc;
      const ja = Math.max(j0, tj * ts), jb = Math.min(j1, tj * ts + P.nj - 1), ia = Math.max(i0, ti * ts), ib = Math.min(i1, ti * ts + P.ni - 1);
      for (let j = ja; j <= jb; j++) { let x = o + (j - tj * ts) * P.ni + ia - ti * ts, y = (j - j0) * NI + ia - i0; for (let i = ia; i <= ib; i++, x++, y++) X[y] += P.v[x] * f; }
    }
    if (neve) { const P = pezzoN("h", lev, tj, ti, 0); if (P.v) { const ja = Math.max(j0, tj * ts), jb = Math.min(j1, tj * ts + P.nj - 1), ia = Math.max(i0, ti * ts), ib = Math.min(i1, ti * ts + P.ni - 1); for (let j = ja; j <= jb; j++) { let x = (j - tj * ts) * P.ni + ia - ti * ts, y = (j - j0) * NI + ia - i0; for (let i = ia; i <= ib; i++, x++, y++) if (P.v[x]) O[y] = P.v[x] / 100; } } } }
    if (!qualcosa) return;
    const P = 2, W = Math.ceil(v.W / P), H = Math.ceil(v.H / P), im = new ImageData(W, H), d = im.data, l = LUT.neve, k = (l.n - 1) / l.max, ci = new Int16Array(W), ca = new Float32Array(W);
    for (let x = 0; x < W; x++) { const f = (v.lonDi((x + .5) * P) - L0.lon0) / L0.dlon - i0; ci[x] = f < 0 || f > NI - 1 ? -1 : Math.min(NI - 2, Math.floor(f)); ca[x] = f - ci[x]; }
    for (let y = 0; y < H; y++) { const f = (v.latDi((y + .5) * P) - L0.lat0) / L0.dlat - j0; if (f < 0 || f > NJ - 1) continue; const j = Math.min(NJ - 2, Math.floor(f)), u = f - j;
      for (let x = 0, p = y * W * 4; x < W; x++, p += 4) { const i = ci[x]; if (i < 0) continue; const q = j * NI + i, c = ca[x], z = (1 - u) * ((1 - c) * X[q] + c * X[q + 1]) + u * ((1 - c) * X[q + NI] + c * X[q + NI + 1]); if (z < .4) continue; const e = Math.min(l.n - 1, z * k | 0) * 4, m = (1 - u) * ((1 - c) * O[q] + c * O[q + 1]) + u * ((1 - c) * O[q + NI] + c * O[q + NI + 1]), n = Math.min(1, m), r = m > 1 ? (m - 1) * 120 : 0; d[p] = l.a[e] * n * (.94 + .06 * n) + r; d[p + 1] = l.a[e + 1] * n * (.97 + .03 * n) + r; d[p + 2] = l.a[e + 2] * (.35 + .65 * n) + r; d[p + 3] = l.a[e + 3]; } }
    tl.width = W; tl.height = H; tl.getContext("2d").putImageData(im, 0, 0); v.x.imageSmoothingEnabled = true; v.x.imageSmoothingQuality = "high"; v.x.globalAlpha = 1; v.x.drawImage(tl, 0, 0, W * P, H * P);
  }

  /* ---- un punto: quota, versante, sole di oggi e le serie */
  const cella = (la, lo) => { const L0 = N.livelli[0], j = Math.round((la - L0.lat0) / L0.dlat), i = Math.round((lo - L0.lon0) / L0.dlon); return j < 0 || i < 0 || j >= L0.nj || i >= L0.ni ? null : [j, i]; };
  const legge = (P, q, o, j, i) => P && P.v ? P.v[(q * P.nt + o) * P.nj * P.ni + j % N.ts * P.ni + i % N.ts] : NaN;
  const arriva = P => P.v || P.vuoto ? P : P.att.then(x => x || P);
  async function fermo(j, i) { const P = await arriva(pezzoN("f", 0, j / N.ts | 0, i / N.ts | 0, 0)), q = k => legge(P, k, 0, j, i); return !P.v || q(0) === -32768 ? null : {j, i, quo: q(0), pen: q(1), esp: q(2), ore: q(3) / 10, rap: q(4) / 100}; }
  async function serieN(g, j, i) { const T = tempi(g), tj = j / N.ts | 0, ti = i / N.ts | 0, P = await Promise.all(Array.from({length: Math.ceil(T.length / N.tc)}, (_, c) => arriva(pezzoN(g, 0, tj, ti, c)))), s = N.scale[{s: "sno", g: "tsu", n: "nev"}[g]];
    return T.map((_, q) => { const p = P[q / N.tc | 0]; if (p.vuoto) return g === "g" ? NaN : 0; const x = legge(p, 0, q % N.tc, j, i); return x === -32768 ? NaN : x / s; }); }
  const in_ = (T, V, tt) => { const [a, b, w] = traN(T, tt); return V[a] * (1 - w) + V[b] * w; };
  const DIR = ["nord", "nord-est", "est", "sud-est", "sud", "sud-ovest", "ovest", "nord-ovest"], dir = d => DIR[Math.round(d / 45) % 8];
  async function prendi(la, lo) {
    const c = cella(la, lo), id = N.corsa + c; if (!c) return null; if (posto && posto.id === id) return posto.p;
    const p = (async () => { const f = await fermo(...c); if (!f) return null; const [sno, tsu, nev] = await Promise.all([serieN("s", ...c), serieN("g", ...c), serieN("n", ...c)]); return {...f, sno, tsu, nev}; })();
    posto = {id, p}; p.then(x => { if (posto && posto.id === id) posto.p = x; }); return p;
  }
  /* due versanti veri alla stessa quota, qui intorno: uno al sole e uno in ombra */
  async function confronto(f) {
    const R = 20, ts = N.ts, pp = {}; for (const a of [f.j - R, f.j + R]) for (const b of [f.i - R, f.i + R]) { const tj = a / ts | 0, ti = b / ts | 0; if (a < 0 || b < 0 || !N.pieni.f["0_" + tj + "_" + ti]) continue; pp[tj + "_" + ti] = await arriva(pezzoN("f", 0, tj, ti, 0)); }
    let su = null, giu = null; for (let j = f.j - R; j <= f.j + R; j++) for (let i = f.i - R; i <= f.i + R; i++) { const P = pp[(j / ts | 0) + "_" + (i / ts | 0)]; if (!P || !P.v) continue; const q = legge(P, 0, 0, j, i), pen = legge(P, 1, 0, j, i); if (q === -32768 || Math.abs(q - f.quo) > 50 || pen < 9 || pen > 38) continue; const r = legge(P, 4, 0, j, i) / 100, lon = Math.hypot(j - f.j, i - f.i) * .018 + Math.abs(q - f.quo) * .006; if (!su || r - lon > su.v) su = {j, i, rap: r, v: r - lon, pen, esp: legge(P, 2, 0, j, i)}; if (!giu || r + lon < giu.v) giu = {j, i, rap: r, v: r + lon, pen, esp: legge(P, 2, 0, j, i)}; }
    if (!su || !giu || su.rap - giu.rap < .5) return null; [su.sno, giu.sno] = await Promise.all([serieN("s", su.j, su.i), serieN("s", giu.j, giu.i)]); return {su, giu};
  }
  const bolla0 = bolla;
  bolla = async function () {
    if (!acceso() || !N) return bolla0(); if (!segnato) return; const la = punto.lat, lo = punto.lon, f = await prendi(la, lo); if (!acceso() || !segnato || la !== punto.lat || lo !== punto.lon) return;
    const e = segno && segno.getElement(); if (!e) return; let h = "<i></i>";
    if (!f) h += `<div class="bolla"><div>Qui la neve non si calcola<br>(mare, o sotto i ${N.quota_min} metri)</div></div>`;
    else h += `<div class="bolla"><div class="q"><b>${cm(in_(N.s, f.sno, t)).replace("meno di 1", "&lt;1")}</b><small>cm a terra</small></div><div class="d"><em>quota</em><b>${f.quo}</b><small>metri</small></div><div class="d"><em>${f.pen < 4 ? "terreno" : "guarda a"}</em><b>${f.pen < 4 ? "piano" : dir(f.esp)}</b><small>${f.pen < 4 ? "" : "pendenza " + f.pen + "°"}</small></div><div class="d"><em>sole diretto</em><b>${num(f.ore, f.ore < 9.95 ? 1 : 0)} h</b><small>oggi, se sereno</small></div></div>`;
    if (e._h !== h) { e.innerHTML = e._h = h; const p = map.latLngToContainerPoint([la, lo]), b = e.querySelector(".bolla"); b.classList.toggle("sotto", p.y < 190); const w = b.offsetWidth / 2, W = map.getSize().x, dx = p.x < w + 6 ? w + 6 - p.x : p.x > W - w - 70 ? W - w - 70 - p.x : 0; b.style.marginLeft = Math.max(-w + 14, Math.min(w - 14, dx)) + "px"; }
  };
  const segna0 = segna; segna = (la, lo) => { segna0(la, lo); if (acceso() && !Q("neve").hidden) foglio(); };

  /* ---- scritte: da che modello viene, e quando arriva la neve se adesso non ce n'e' */
  const ora0 = oraTesto; oraTesto = () => { ora0(); if (!acceso() || !N) return; const c = t <= N.fino_icon ? N.icon : N.ecmwf; Q("sotto").textContent = `da ${t <= N.fino_icon ? "ICON-2I" : "ECMWF"} · ${+c.slice(6, 8)}/${+c.slice(4, 6)} ore ${oraLoc(Date.UTC(+c.slice(0, 4), c.slice(4, 6) - 1, +c.slice(6, 8), +c.slice(9, 11)) / MIN)}`; avviso(); };
  function avviso() {
    let e = document.querySelector(".quando.nv"); const k = acceso() && N ? traN(N.s, t)[0] : -1; if (k < 0 || N.massimo[k] >= 1 && N.km2[k] >= 1 || gioca) { e && e.remove(); return; }
    const q = N.s.findIndex((x, i) => x > t && N.km2[i] >= 1); if (!e) { e = document.createElement("div"); e.className = "quando nv"; Q("vista").append(e); } if (e._q === q) return; e._q = q;
    e.innerHTML = `<span>${q < 0 ? "Nei prossimi giorni niente neve a terra in Sicilia." : "A quest'ora niente neve a terra."}</span>`; if (q >= 0) { const b = document.createElement("button"); b.textContent = "Arriva " + quando(N.s[q]); b.onclick = () => vai(N.s[q]); e.append(b); }
  }
  const campo0 = campo; campo = k => { campo0(k); modo(); };
  function modo() {
    const si = acceso(); document.documentElement.classList.toggle("neve", si);
    if (si && !era) { rilievo0 = S.rilievo; if (!S.rilievo) { S.rilievo = true; accendi(); Q("b-rilievo").setAttribute("aria-pressed", true); } } else if (!si && era && rilievo0 === false) { S.rilievo = false; accendi(); Q("b-rilievo").setAttribute("aria-pressed", false); }
    if (si && !era) mostraTasto(); era = si;
    Q("b-neve").hidden = !si; if (segno && segno.getElement()) segno.getElement()._h = ""; avviso(); bolla();
  }

  /* ---- il foglio col grafico */
  document.body.insertAdjacentHTML("beforeend", '<div id="neve" class="foglio" hidden><div class="fc"><div class="ft"><b>Neve: cade, resta, fonde</b><button class="chiudi">Chiudi</button></div><div id="neve-c"></div></div></div>');
  const FN = Q("neve"); FN.onclick = e => { if (e.target === FN || e.target.closest(".chiudi")) FN.hidden = true; }; addEventListener("keydown", e => { if (e.key === "Escape") FN.hidden = true; });
  Q("b-graf").insertAdjacentHTML("afterend", '<button id="b-neve" class="graf" hidden>Grafico</button>'); Q("b-neve").onclick = () => { FN.hidden = false; foglio(); };
  let paesi = null, giro = 0;
  async function foglio() {
    const C = Q("neve-c"), io = ++giro; if (!segnato) return elenco(C, io); if (!C.querySelector("svg")) C.innerHTML = '<p class="nota">Carico…</p>';
    const f = await prendi(punto.lat, punto.lon); if (io !== giro) return; if (!f) { C.innerHTML = `<p class="nvt">Qui la neve non si calcola: è mare, oppure si sta sotto i ${N.quota_min} metri e non ne è prevista. Tocca un altro punto della carta.</p>`; return elenco(C, io, true); }
    if (f.cf === undefined) f.cf = await confronto(f).catch(() => null); if (io !== giro) return; disegnaF(C, f);
  }
  async function elenco(C, io, coda) {
    if (!paesi) paesi = fetch(BN + "luoghi.json?" + N.corsa).then(r => r.ok ? r.json() : null).catch(() => null); const d = await paesi; if (io !== giro) return;
    const r = !d ? [] : Object.values(d.comuni).flat().filter(l => l.capo || l.q > 1000).map(l => ({...l, mx: Math.max(...l.cm)})).filter(l => l.mx >= 1).sort((a, b) => b.mx - a.mx).slice(0, 24);
    const x = r.length ? `<h3>Dove ne resta di più nei prossimi giorni</h3><div class="nvel">${r.map((l, i) => `<button data-i="${i}"><b></b><small>${l.q} m</small><u style="width:${Math.max(3, l.mx / r[0].mx * 100)}%"></u><em>${cm(l.mx)} cm</em></button>`).join("")}</div>` : '<p class="nvt">Nessun paese con neve a terra nei prossimi giorni.</p>';
    C.innerHTML = (coda ? C.innerHTML : '<p class="nvt">Tocca un punto della carta per vedere la neve lì, ora per ora. Oppure scegli un paese.</p>') + x + nota();
    C.querySelectorAll("[data-i]").forEach(b => { const l = r[+b.dataset.i]; b.querySelector("b").textContent = l.n; if (l.la) b.onclick = () => { map.setView([l.la, l.lo], Math.max(11.5, map.getZoom()), {animate: false}); segna0(l.la, l.lo); foglio(); }; });
  }
  const nota = () => `<details class="nota"><summary>Come si calcola e quanto fidarsi</summary><p>Per ogni quadretto di circa 120 metri si fa il conto ora per ora: neve che cade, sole sul versante con l'ombra dei monti intorno, aria, vento, pioggia, calore che sale dal terreno. La neve tonda, frequente qui con l'aria fredda sul mare caldo, fa meno centimetri di quella a fiocchi. Fino a tre giorni il tempo viene da ICON-2I, poi da ECMWF, che è più grossolano.</p><p>È una stima sperimentale per terreno aperto: non vede boschi, strade, neve spostata dal vento, e sulle cime ventose sbaglia di più. Non vale per le valanghe né per decidere se mettersi in viaggio: per quello ci sono i bollettini ufficiali.</p></details>`;
  const passoA = m => { for (const p of [.1, .2, .5, 1, 2, 5, 10, 20, 50, 100]) if (m / p <= 4) return p; return 200; };
  function disegnaF(C, f) {
    const ora = Date.now() / MIN; if (lungo === null) { const s = (q, V) => V.reduce((a, v, i) => a + (N.n[i] > ora && N.n[i] <= ora + q ? v : 0), 0); lungo = s(2880, f.nev) < 2 && s(10080, f.nev) >= 2; }
    const W = Math.max(300, Math.min(900, (C.clientWidth || innerWidth - 32))), X0 = 30, X1 = W - 8, a0 = Math.max(N.s[0], ora - 360), a1 = Math.min(N.s[N.s.length - 1], lungo ? a0 + 7.25 * 1440 : a0 + 54 * 60), X = x => X0 + (x - a0) / (a1 - a0) * (X1 - X0);
    let y = 0, g = "", sf = ""; const pan = [], tit = (s, u) => { g += `<text class="nt" x="0" y="${y + 12}">${s} <tspan>${u}</tspan></text>`; y += 20; };
    const asse = (mx, mi, h) => { const p = passoA(mx - mi), Y = v => y + h - (v - mi) / (mx - mi) * h; for (let v = Math.ceil(mi / p) * p; v <= mx + 1e-6; v += p) g += `<path class="gr" d="M${X0} ${Y(v).toFixed(1)}H${X1}"/><text x="${X0 - 5}" y="${(Y(v) + 3.5).toFixed(1)}" text-anchor="end">${num(v, p < 1 ? 1 : 0)}</text>`; return Y; };
    const B = N.n.map((x, i) => [i ? N.n[i - 1] : x - 60, x, f.nev[i]]).filter(b => b[1] > a0 && b[0] < a1), somma = (p, q) => B0.reduce((s, b) => b[0] >= p - 1 && b[1] <= q + 1 ? s + b[2] : s, 0), B0 = N.n.map((x, i) => [i ? N.n[i - 1] : x - 60, x, f.nev[i]]);
    const barre = (t1, gruppo, h, scritte) => {
      tit(t1, "cm"); y += scritte ? 10 : 2; const G = []; for (const b of B) { const u = G[G.length - 1], chiave = gruppo ? Math.ceil((b[1] - .5) / gruppo) : b[1]; if (u && gruppo && u[3] === chiave) { u[1] = b[1]; u[2] += b[2]; } else G.push([b[0], b[1], b[2], chiave]); }
      const mx = Math.max(gruppo ? 1 : .5, ...G.map(b => b[2])) * 1.08, Y = asse(mx, 0, h);
      for (const b of G) { const x0 = Math.max(X0, X(b[0])), w0 = Math.min(X1, X(b[1])) - x0, w = Math.max(1, w0 - (w0 > 5 ? 2 : .6)); if (b[2] < .05) continue; const yy = Y(b[2]), r = Math.min(3, w / 2, (y + h - yy) / 2), x = x0 + (w0 - w) / 2; g += `<path class="nb" d="M${x.toFixed(1)} ${y + h}V${(yy + r).toFixed(1)}q0-${r.toFixed(1)} ${r.toFixed(1)}-${r.toFixed(1)}h${(w - 2 * r).toFixed(1)}q${r.toFixed(1)} 0 ${r.toFixed(1)} ${r.toFixed(1)}V${y + h}Z"/>`; if (scritte && b[2] >= .3 && w > 13) g += `<text class="nn" text-anchor="middle" x="${(x + w / 2).toFixed(1)}" y="${(yy - 3).toFixed(1)}">${num(b[2], b[2] < 9.5 && w > 17 ? 1 : 0)}</text>`; }
      if (!G.some(b => b[2] >= .05)) g += `<text class="nz" text-anchor="middle" x="${(X0 + X1) / 2}" y="${y + h / 2 + 4}">niente neve</text>`; pan.push([y, h]); y += h + 16;
    };
    const linea = (V, Y, c) => { let d = "", su = false; N.s.forEach((x, i) => { if (x < a0 - 1 || x > a1 + 1 || !(V[i] === V[i])) { su = false; return; } d += (su ? "L" : "M") + X(x).toFixed(1) + " " + Y(V[i]).toFixed(1); su = true; }); return `<path class="${c}" d="${d}"/>`; }, fin = V => V.filter((v, i) => N.s[i] >= a0 - 1 && N.s[i] <= a1 + 1 && v === v);
    if (!lungo) barre("Neve che cade ogni ora", 0, 54); barre("Neve che cade ogni 3 ore", 180, 58, true);
    const LL = [...(f.cf ? [[f.cf.su.sno, "ns", "al sole"], [f.cf.giu.sno, "no", "in ombra"]] : []), [f.sno, "nc", "qui"]];
    tit("Neve a terra", "cm"); { const h = 104, Y = asse(Math.max(2, ...LL.flatMap(l => fin(l[0]))) * 1.08, 0, h); for (const l of LL) g += linea(l[0], Y, l[1]); pan.push([y, h]); y += h + 16; }
    if (fin(f.tsu).length) { tit("Temperatura della superficie del terreno", "°C"); const V = fin(f.tsu), mi = Math.min(-1, ...V) - .3, mx = Math.max(1, ...V) + .3, h = 58, Y = asse(mx, mi, h); g += `<path class="zero" d="M${X0} ${Y(0).toFixed(1)}H${X1}"/>` + linea(f.tsu, Y, "nc"); pan.push([y, h]); y += h + 4; }
    const riga = (c, x) => pan.map(p => `<path class="${c}" d="M${x.toFixed(1)} ${p[0] - 3}V${p[0] + p[1]}"/>`).join("");
    for (let x = Math.ceil(a0 / 60) * 60; x <= a1; x += 60) { const o = oraLoc(x); if (o === 0) sf += riga("dy", X(x)); if (!lungo && o % 6 === 0) g += `<text text-anchor="middle" x="${X(x).toFixed(1)}" y="${y + 12}">${o}</text>`; if (o === 12 && X(x) > X0 + 14 && X(x) < X1 - 12) g += `<text class="ng" text-anchor="middle" x="${X(x).toFixed(1)}" y="${y + (lungo ? 13 : 27)}">${fL(lungo && W < 520 ? {weekday: "short"} : {weekday: "short", day: "numeric"}).format(x * MIN).replace(",", "")}</text>`; }
    if (ora > a0 && ora < a1) g += riga("na", X(ora)); const H = y + (lungo ? 18 : 32);
    // in parole
    const c48 = somma(ora - 30, ora + 2880), c7 = somma(ora - 30, ora + 10080), qui = in_(N.s, f.sno, ora); let im = -1; N.s.forEach((x, i) => { if (x >= ora && (im < 0 || f.sno[i] > f.sno[im] + .3)) im = i; });
    let p = `<b>Prossimi due giorni: ${cm(c48)} cm di neve fresca. In una settimana: ${cm(c7)} cm.</b> Adesso a terra ${qui < .25 ? "non ce n'è" : "ce ne sono " + cm(qui) + " cm"}.`;
    if (im >= 0 && f.sno[im] >= 1 && f.sno[im] > qui + .5) p += ` Il massimo a terra, ${cm(f.sno[im])} cm, è previsto ${quando(N.s[im])}.`; else if (c7 >= 1 && f.sno[im] < 1) p += " Quella che cade fonde quasi subito: il terreno è ancora tiepido o l'aria è sopra lo zero.";
    if (f.cf) { let k = -1; N.s.forEach((x, i) => { if (x >= ora && (k < 0 || f.cf.giu.sno[i] - f.cf.su.sno[i] > f.cf.giu.sno[k] - f.cf.su.sno[k] + .2)) k = i; }); if (k >= 0 && f.cf.giu.sno[k] - f.cf.su.sno[k] >= 1) p += ` Alla stessa quota, ${quando(N.s[k])}, sul versante in ombra ne restano <b>${cm(f.cf.giu.sno[k])} cm</b>, su quello al sole <b>${cm(f.cf.su.sno[k])}</b>.`; }
    const dove_ = `${f.quo} metri, ${f.pen < 4 ? "terreno quasi piano" : `versante che guarda a ${dir(f.esp)}, pendenza ${f.pen}°`}. Oggi, se è sereno, ${f.ore < .2 ? "niente sole diretto" : num(f.ore, 1) + " ore di sole diretto"}.`;
    C.innerHTML = `<div class="nvb"><button data-l="0" aria-pressed="${!lungo}">2 giorni</button><button data-l="1" aria-pressed="${lungo}">7 giorni</button><button data-e>Scegli un paese</button></div><p class="nvd">${dove_}</p><p class="nvt">${p}</p><div class="nvv">Tocca il grafico per leggere i valori</div>
      <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Neve che cade e neve a terra">${sf}${g}<path class="cur" d=""/></svg>
      <div class="nvl">${[...LL].reverse().map(l => `<span><i class="${l[1]}"></i>${l[2] === "qui" ? "qui" : "versante vicino " + l[2] + `, guarda a ${dir((l[1] === "ns" ? f.cf.su : f.cf.giu).esp)}`}</span>`).join("")}</div>${nota()}`;
    C.querySelectorAll("[data-l]").forEach(b => b.onclick = () => { lungo = b.dataset.l === "1"; disegnaF(C, f); }); C.querySelector("[data-e]").onclick = () => elenco(C, ++giro);
    const sv = C.querySelector("svg"), cu = sv.querySelector(".cur"), out = C.querySelector(".nvv"), leggi_ = e => { const r = sv.getBoundingClientRect(), x = Math.max(a0, Math.min(a1, a0 + ((e.clientX - r.left) / r.width * W - X0) / (X1 - X0) * (a1 - a0))); cu.setAttribute("d", `M${X(x)} ${pan[0][0] - 3}V${y}`);
      const b = B0.find(q => q[0] < x && q[1] >= x), t3 = Math.ceil((x - .5) / 180) * 180; out.innerHTML = `<b>${fB.format(Math.round(x / 60) * 60 * MIN)}</b> · cadono ${b ? cm(b[2]) : "0"} cm ${b && b[1] - b[0] > 70 ? "in 3 ore" : "nell'ora"}, ${cm(somma(t3 - 180, t3))} in 3 ore<br>A terra: ${[...LL].reverse().map(l => l[2] + " <b>" + cm(in_(N.s, l[0], x)) + "</b>").join(", ")} cm${fin(f.tsu).length ? ` · terreno ${num(in_(N.s, f.tsu, x), 1)} °C` : ""}`; };
    sv.addEventListener("pointerdown", leggi_); sv.addEventListener("pointermove", e => { if (e.pointerType === "mouse" || e.buttons) leggi_(e); });
  }
  let larg = 0; addEventListener("resize", () => { if (!FN.hidden && innerWidth !== larg) { larg = innerWidth; foglio(); } });

  const mostraTasto = () => { const b = document.querySelector('#campi [data-k="neve"]'), r = Q("campi"); if (b && r && !b.hidden) r.scrollLeft = b.offsetLeft - 90; };

  /* ---- partenza: l'indice della neve; senza, niente pulsante */
  const tasti = si => document.querySelectorAll('#campi [data-k="neve"]').forEach(b => b.hidden = !si);
  async function caricaN() {
    const r = await fetch(BN + "indice.json?" + Math.floor(Date.now() / 3e5), {cache: "no-store"}); if (!r.ok) throw r.status; const d = await r.json(); if (N && N.corsa === d.corsa) return;
    if (d.s[d.s.length - 1] < Date.now() / MIN) throw "vecchio"; N = d; pz.clear(); posto = null; paesi = null; tasti(true); if (acceso()) mostraTasto(); if (IDX && acceso()) { oraTesto(); ridisegna(true); bolla(); if (!FN.hidden) foglio(); }
  }
  caricaN().catch(() => { if (!N) { tasti(false); delete CAMPI.neve; if (acceso()) campo("vento"); } });
  setInterval(() => { if (!document.hidden) caricaN().catch(() => {}); }, 20 * MIN);
  addEventListener("visibilitychange", () => { if (!document.hidden) caricaN().catch(() => {}); });
  window.NEVE = {stato: () => ({pronta: !!N, corsa: N && N.corsa, rete: inRete, acceso: acceso()}), prendi, vaiMassimo: () => vai(N.s[N.massimo.indexOf(Math.max(...N.massimo))])};
})();
