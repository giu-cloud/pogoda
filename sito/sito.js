"use strict";
/* Il sito funziona anche senza: qui solo quello che si muove (adesso, ricerca, posti, posizione, carta viva). Niente esce dal telefono. */
(() => {
  const Q = s => document.querySelector(s), R = document.documentElement.dataset.r || "./", AR = (document.documentElement.dataset.area || "pfsic").replace("pfsic", "sic"), mem = (k, v) => { try { if (v === undefined) return JSON.parse(localStorage[AR + "-" + k] || "null"); localStorage[AR + "-" + k] = JSON.stringify(v); } catch (e) { return null; } };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  // indice dei luoghi: [nome, indirizzo, lat, lon, comune o provincia, 1 = la pagina c'e', temperatura adesso]
  let _l; const luoghi = () => { if (!_l) _l = fetch(R + "luoghi.json").then(r => r.json()).then(d => { d.l.forEach(l => l.k = chiave(l[0])); return d; }).catch(() => { _l = null; return null; }); return _l; };
  const chiave = s => " " + s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/['’.\-\/]/g, " ").replace(/\b(san|sant|santa|santo|s|ss|santi|sta|sto)\b/g, "s").replace(/\s+/g, " ").trim();
  const campo = Q("#cerca"), lista = Q("#trova"); let giro = 0, su = -1;
  if (campo) {
    const vai = async () => {
      const io = ++giro, q = chiave(campo.value).trim(); if (q.length < 2) { lista.hidden = true; return; }
      const d = await luoghi(); if (io !== giro || !d) return;
      const p = q.split(" "), r = []; for (const l of d.l) if (p.every(x => l.k.includes(" " + x))) { r.push(l); if (r.length > 60) break; }
      r.sort((a, b) => b[5] - a[5] || b.k.startsWith(" " + q) - a.k.startsWith(" " + q) || (b.k === " " + q) - (a.k === " " + q));
      lista.textContent = ""; su = -1;
      for (const l of r.slice(0, 7)) { const a = el(l[5] ? "a" : "div", l[5] ? "" : "no", l[0]); a.append(el("small", "", l[4] + (l[5] ? "" : " · pagina in arrivo"))); if (l[5]) a.href = R + l[1] + "/"; lista.append(a); }
      if (!r.length) lista.append(el("div", "", "Nessun paese con questo nome")); lista.hidden = false;
    };
    campo.addEventListener("input", vai); campo.addEventListener("focus", () => { luoghi(); vai(); });
    campo.addEventListener("keydown", e => { const a = [...lista.querySelectorAll("a")]; if (e.key === "Escape") lista.hidden = true; else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); su = Math.max(0, Math.min(a.length - 1, su + (e.key === "ArrowDown" ? 1 : -1))); a.forEach((x, i) => x.classList.toggle("su", i === su)); } else if (e.key === "Enter" && a.length) { e.preventDefault(); location.href = a[Math.max(0, su)].href; } });
    document.addEventListener("click", e => { if (!e.target.closest(".cerca")) lista.hidden = true; });
  }
  const qui = Q("#qui"); if (qui) qui.onclick = () => {
    const di = x => qui.lastChild.textContent = x; if (!navigator.geolocation) return di("Posizione non disponibile"); di("Cerco…");
    navigator.geolocation.getCurrentPosition(async p => { const d = await luoghi(), {latitude: a, longitude: o} = p.coords; if (!d) return di("Rete non disponibile"); let r = 1e9, q; for (const l of d.l) if (l[5]) { const x = Math.hypot(l[2] - a, (l[3] - o) * .79) * 111; if (x < r) { r = x; q = l; } } r < 40 ? location.href = R + q[1] + "/" : di(document.documentElement.dataset.fuori); }, () => di("Posizione non disponibile: cerca il paese"), {timeout: 12000, maximumAge: 6e5});
  };
  // posti preferiti
  const io = Q("#stella"), posti = () => mem("posti") || [];
  if (io) { const n = io.dataset.n, a = io.dataset.a, ha = () => posti().some(p => p[1] === a), dis = () => { io.setAttribute("aria-pressed", ha()); io.setAttribute("aria-label", ha() ? "Togli dai tuoi posti" : "Aggiungi ai tuoi posti"); }; dis(); io.onclick = () => { mem("posti", ha() ? posti().filter(p => p[1] !== a) : [[n, a], ...posti()].slice(0, 12)); dis(); }; }
  const pp = Q("#posti"); if (pp && posti().length) luoghi().then(d => { const T = new Map(d ? d.l.map(l => [l[1], l[6]]) : []); pp.querySelector(".pillole").replaceChildren(...posti().map(([n, a]) => { const e = el("a", "pi", n); e.href = R + a + "/"; if (T.get(a) != null) e.append(el("span", "", T.get(a) + "°")); return e; })); pp.hidden = false; });
  // la pagina e' scritta ogni ora circa: se si apre dopo, le ore passate si tolgono e "adesso" si aggiorna
  const D = Q("#dati"); if (D) {
    const d = JSON.parse(D.textContent), agg = () => {
      const k = Math.min(Math.floor((Date.now() / 1000 - d.t0) / 3600), d.o.length - 1), n = Q(".nastro"); if (k < 1 || d.fatto >= k) return;
      for (let i = d.fatto || 0; i < k && n.children.length > 8; i++) n.firstElementChild.remove(); d.fatto = k; const f = n.firstElementChild; f.classList.add("g"); f.firstElementChild.textContent = "adesso";
      const o = d.o[k]; Q("#T").textContent = o[0] + "°"; Q("#P").textContent = o[1] + "°"; Q("#Vn").textContent = o[2]; Q("#V").textContent = o[3] + " km/h"; Q("#G").textContent = o[4] + " km/h"; Q("#ic use").setAttribute("href", "#i-" + o[5]);
    }; agg(); setInterval(agg, 6e4); document.addEventListener("visibilitychange", () => document.hidden || agg());
    if (Date.now() / 1000 - d.corsa > 30 * 3600) Q("#vecchia").hidden = false;
  }
  // "Oggi, per te": ognuno tiene le righe che gli servono
  const sc = Q("#scegli"); if (sc) {
    const via = () => new Set(mem("via") || []), righe = [...document.querySelectorAll(".pt[data-k]")]; let ap = false;
    const dis = () => { const v = via(); righe.forEach(r => { const f = v.has(r.dataset.k); r.hidden = f && !ap; r.classList.toggle("via", f); let b = r.querySelector("button"); if (ap && !b) { b = el("button"); b.onclick = () => { const w = via(); w.has(r.dataset.k) ? w.delete(r.dataset.k) : w.add(r.dataset.k); mem("via", [...w]); dis(); }; r.append(b); } if (b) ap ? b.textContent = f ? "Mostra" : "Nascondi" : b.remove(); }); sc.textContent = ap ? "Fatto" : "Scegli cosa vedere"; };
    sc.hidden = false; sc.onclick = () => { ap = !ap; dis(); }; dis();
  }
  // carta viva al posto di quella ferma dove c'e' spazio
  const fm = Q(".fm[data-viva]"); if (fm) { const mq = matchMedia("(min-width:700px)"), v = () => { if (!mq.matches || fm.querySelector("iframe")) return; const f = el("iframe"); f.title = "Carta del vento"; f.src = fm.dataset.viva; f.onload = () => fm.classList.add("viva"); fm.append(f); fm.removeAttribute("href"); }; v(); mq.addEventListener("change", v); }
  document.querySelectorAll(".seg button").forEach(b => b.onclick = () => { document.querySelectorAll(".seg button").forEach(x => x.setAttribute("aria-pressed", x === b)); document.querySelectorAll(".isola a").forEach(a => { const [v, c] = a.dataset[b.dataset.c].split("|"); a.lastChild.textContent = v; a.style.background = c; }); const k = b.dataset.c, i = Q("#area"); if (i) { i.src = i.dataset[k]; document.querySelectorAll("[data-l]").forEach(x => x.hidden = x.dataset.l !== k); Q("#grande").href = "carta/?campo=" + {t: "temperatura", v: "vento", p: "pioggia"}[k]; } });
})();
