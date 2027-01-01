"""La carta del sito della Sicilia: e' quella di phoenician/pagina (stesso motore, stessi dati) con un altro vestito: fasce di colore, km/h,
zone a portata di dito, tocco -> paese piu' vicino. Qui le poche modifiche; se una non trova piu' il suo posto ci si ferma subito.
Disegna anche le carte ferme (webp) che si vedono prima di quella viva."""
import hashlib
import json
import math
import os
import shutil
import sys
import urllib.request

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
PAG = os.path.join(QUI, "..", "phoenician", "pagina")
GREZZO = "https://raw.githubusercontent.com/giu-cloud/pogoda/"
ZONE = {   # chiave: (nome, sud, nord, ovest, est)
    "sicilia": ("Tutta la Sicilia", 36.6, 38.85, 11.85, 15.75), "occidentale": ("Occidentale", 37.35, 38.3, 12.25, 14.1), "orientale": ("Orientale", 36.6, 38.2, 14.2, 15.75),
    "stretto": ("Stretto", 37.85, 38.4, 15.3, 15.85), "eolie": ("Eolie", 38.3, 38.85, 14.3, 15.3), "egadi": ("Egadi", 37.85, 38.15, 11.98, 12.6),
    "ustica": ("Ustica", 38.6, 38.8, 13.05, 13.3), "pantelleria": ("Pantelleria", 36.68, 36.9, 11.85, 12.12), "pelagie": ("Pelagie", 35.42, 35.95, 12.3, 12.95)}
ZONE_L = {
    "ligure": ("Tutto", 42.22, 44.58, 8.12, 11.63), "genova": ("Golfo di Genova", 43.95, 44.5, 8.2, 9.5), "spezia": ("Spezia e Versilia", 43.45, 44.2, 9.5, 10.4),
    "elba": ("Elba", 42.55, 43.1, 9.9, 10.95), "corsica": ("Corsica del nord", 42.25, 43.1, 8.5, 9.7), "argentario": ("Argentario", 42.22, 42.65, 10.75, 11.6)}
# Due siti separati (Giano, 30/12 sera): «tempo» = Phoenician Forecast, per tutti, in km/h, si sceglie che cosa colorare;
# «mare» = Phoenician Forecast, vento e mare (nome deciso da Giano il 31/12), in nodi, si sceglie la zona. L'unita' si cambia da «Strati» e resta nel telefono.
UNITA = ' { const K = "pfu-" + PF.faccia; let v = null; try { v = localStorage[K]; } catch (e) {} PF.kmh = v ? v === "kmh" : PF.faccia === "tempo"; PF.f = PF.kmh ? 1.852 : 1; PF.unita = () => { try { localStorage[K] = PF.kmh ? "nodi" : "kmh"; } catch (e) {} location.reload(); }; }'
SITO = {"tempo": "Phoenician Forecast", "mare": "Phoenician Forecast, vento e mare"}
CAMPI_M = [("vento", "Vento"), ("raffica", "Raffica"), ("onde", "Onde"), ("vivo", "Mare vivo"), ("lungo", "Mare lungo"), ("periodo", "Periodo")]
CAMPI_T = [("vento", "Vento"), ("temperatura", "Temperatura"), ("pioggia", "Pioggia"), ("nubi", "Nuvole"), ("temporali", "Temporali"), ("nevica", "Neve che cade")]
# le aree del sito Phoenician Forecast: ramo della base e dei dati, zone, tessere di costa da leggere per le carte ferme
SITI = {
    "sicilia": dict(nome="Sicilia", in_="in Sicilia", base="phoenician-base/", dati="phoenician/", zone=ZONE, tess=(35, 39, 11, 16), pf={}, memoria="pfsic",
                    titolo="Mare e vento in Sicilia", descr="Il vento sulla Sicilia a circa 1 km di dettaglio, ora per ora: si ingrandisce e si tocca."),
    "ligure": dict(nome="Mar Ligure", in_="in Liguria e Toscana", base="ligure-base/", dati="ligure/", zone=ZONE_L, tess=(41, 46, 7, 13), memoria="pflig",
                   titolo="Mare e vento nel Mar Ligure", descr="Il vento da Savona all'Argentario, con l'Elba e la Corsica del nord, a 1 km di dettaglio: si ingrandisce e si tocca.",
                   pf=dict(limiti=[[41.4, 6.9], [45.4, 13.0]], fuori=[[40.6, 5.6], [46.0, 14.2]], costa=GREZZO + "ligure-base/costa_60.json", tessere=[41, 46, 6, 14],
                           fini=[[[42.1, 8.0], [44.7, 11.75]], [[42.68, 10.05], [42.9, 10.47]]], box=[41.5, 45.3, 7.0, 12.9], centro=[43.4, 9.9], utile=[42.22, 44.58, 8.12, 11.63],
                           # i nomi da mettere avanti (nome da scrivere, rango); le altre isolette e i golfi piccoli si vedono solo da vicino
                           nomi={"Isola d'Elba": ["Elba", 4], "Corsica Island": ["Corsica", 4], "Isola di Capraia": ["Capraia", 3], "Isola di Gorgona": ["Gorgona", 3], "Isola del Giglio": ["Giglio", 3],
                                 "Isola di Montecristo": ["Montecristo", 3], "Isola Pianosa": ["Pianosa", 2], "Isola di Giannutri": ["Giannutri", 2], "Punta Ala": ["Punta Ala", 3], "Punta Portofino": ["Portofino", 3],
                                 "Golfo di Genova": ["Golfo di Genova", 3], "Golfo della Spezia": ["Golfo della Spezia", 2], "Golfo Tigullio": ["Golfo del Tigullio", 2], "Golfo di Follonica": ["Golfo di Follonica", 2],
                                 "Golfe de Saint-Florent": ["Golfe de Saint-Florent", 2], "Golfe de Calvi": ["Golfe de Calvi", 2]}))}
# 1/1/2027 (Giano): la carta di tutta l'Italia (ICON-2I ed ECMWF) in mare/italia/, con i riquadri delle aree precise da toccare. Dati: giro italia.yml
SITI["italia"] = dict(nome="Italia", in_="in Italia", base="italia-base/", dati="italia/", zone={"italia": ("Italia", 36.2, 46.2, 7.2, 18.8)}, tess=(35, 48, 6, 20), memoria="pfita",
                      titolo="Mare e vento in Italia", descr="Vento e onde su tutta l'Italia (ICON-2I ed ECMWF). Nei riquadri il modello Phoenician a circa 1 km.",
                      pf=dict(limiti=[[35.0, 6.0], [47.2, 19.2]], fuori=[[32.5, 2.0], [49.5, 23.0]], costa=GREZZO + "italia-base/costa_60.json", tessere=[35, 48, 6, 20],
                              fini=[[[41.89, 12.49], [41.91, 12.51]], [[41.89, 12.49], [41.91, 12.51]]], box=[35.0, 47.2, 6.0, 19.2], centro=[41.6, 12.4], utile=[36.2, 46.2, 7.2, 18.8]))
MARE = [("sicilia", "sicilia"), ("ligure", "mar-ligure")]   # area, cartella dentro mare/


def aree_nuove():
    """le aree della fabbrica accese, dal ramo «aree» (le scrive il giro aree.yml): entrano da sole in vento e mare. Se il ramo manca, restano le due di sempre."""
    sys.path.insert(0, os.path.join(QUI, "..", "phoenician"))
    import zone
    try:
        f = os.environ.get("AREE_NUOVE")
        L = json.load(open(f)) if f else json.loads(urllib.request.urlopen(GREZZO + "aree/elenco.json", timeout=30).read())
        for z in L:
            if z["nome"] not in SITI:
                SITI[z["nome"]] = zone.per_carta(z); MARE.append((z["nome"], z["nome"]))
    except Exception as e:
        print("aree nuove:", type(e).__name__, e)


def nome_tess(la, lo):
    return f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
FASCE = [(0, (48, 18, 59)), (2, (66, 73, 177)), (4, (70, 125, 244)), (6, (49, 175, 245)), (8, (24, 217, 200)), (10, (56, 244, 145)), (12, (132, 255, 81)), (14, (188, 245, 52)),
         (16, (233, 213, 57)), (20, (254, 169, 51)), (24, (248, 114, 28)), (28, (223, 63, 8)), (34, (180, 27, 1)), (40, (122, 4, 3))]

GRADI = [(-99, (98, 82, 163)), (-6, (86, 110, 190)), (-3, (84, 140, 210)), (0, (96, 170, 222)), (3, (118, 196, 224)), (6, (140, 212, 205)), (9, (160, 218, 170)), (12, (190, 226, 140)), (15, (225, 232, 125)),
         (18, (248, 224, 110)), (21, (252, 200, 88)), (24, (250, 170, 72)), (27, (244, 136, 62)), (30, (230, 98, 56)), (33, (206, 62, 54)), (36, (166, 34, 56)), (40, (118, 16, 60))]
MM = [(-1, None), (.5, (190, 219, 240)), (2, (138, 188, 228)), (5, (84, 148, 212)), (10, (48, 104, 186)), (20, (88, 72, 170)), (40, (140, 48, 140))]


def cambia(s, *coppie):
    for a, b in coppie:
        if a not in s:
            raise SystemExit(f"carta: non trovo piu' «{a[:70]}» in phoenician/pagina")
        s = s.replace(a, b)
    return s


SFUMA = """function sfuma(F) {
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
"""


def monta(usc, area="sicilia", faccia="tempo"):
    """faccia tempo: sta in <area>/carta/; faccia mare: in mare/<area>/"""
    A = SITI[area]; ZONE = A["zone"]; mare = faccia == "mare"; sito = SITO[faccia]
    if area == "italia":   # i riquadri: [nome, sud, nord, ovest, est, indirizzo]
        A = dict(A, pf=dict(A["pf"], riquadri=[[SITI[k]["nome"], *SITI[k]["zone"][k][1:], f"../{d}/"] for k, d in MARE if k in SITI[k]["zone"]]))
    titolo = A["titolo"] if mare else f"La carta del tempo {A['in_']}"
    os.makedirs(usc, exist_ok=True)
    for f in ("leaflet.js", "leaflet.css", "fflate.js", "costa_60.json", "garamond.woff2", "garamond-i.woff2", "leaflet-LICENZA.txt"):
        shutil.copy(os.path.join(PAG, f), usc)
    leggi = lambda f, d=PAG: open(os.path.join(d, f), encoding="utf-8").read()
    carta = cambia(leggi("carta.js"), ("carta: true, fondali: true", "carta: false, fondali: true"), ('stile: "particelle", isobare: false, fasce: false', 'stile: "frecce", isobare: false, fasce: true'))
    app = cambia(leggi("app.js"), ("localStorage.pf2", "localStorage." + A["memoria"] + faccia), ('const ORDINE = ["kot", "ph1", "ph3", "icon", "ecmwf"]', 'const ORDINE = ["ph1", "icon", "ecmwf"]'),
                 ('vento: [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], raffica: [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"]', 'vento: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], raffica: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"]'),
                 ('const n = typeof x === "string" ? i + 1 : x,', 'const n = typeof x === "string" ? i + 1 : S.campo === "vento" || S.campo === "raffica" ? x / PF.f + .01 : x,'),
                 # attorno al riquadro a 1 km la carta continua con ICON-2I (o ECMWF): niente mare vuoto
                 ("if (fj < -.5 || fi < -.5 || fj > F.NJ - .5 || fi > F.NI - .5) return NaN;", "if (fj < -.5 || fi < -.5 || fj > F.NJ - .5 || fi > F.NI - .5) return F.sotto ? leggi(F.sotto, n, lat, lon) : NaN;"),
                 ("  const P = fasce() ? 2 : 4, w = Math.ceil(v.W / P)", "  if (mod === 'ph1' && FV && !eOnda()) { const z = istanti('icon', t) ? 'icon' : 'ecmwf'; FV.sotto = finestraVista(z, 'v', v, t); if (F !== FV && k === 'ph1') F.sotto = finestraVista(z, g, v, t); sfuma(FV); if (F !== FV) sfuma(F); }\n  const P = fasce() ? 2 : 4, w = Math.ceil(v.W / P)"),
                 ("  fuori.width = w; fuori.height = h;", "  if (F.sotto) for (let b = 0, p = 0; b < h; b++) { const la = v.latDi((b + .5) * P); for (let a = 0; a < w; a++, p += 4) { if (d[p + 3]) continue; const lo = v.lonDi((a + .5) * P); if (g === 'a') { const y = (la - F.L.lat0) / F.L.dlat, x = (lo - F.L.lon0) / F.L.dlon; if (y >= 0 && x >= 0 && y <= F.L.nj - 1 && x <= F.L.ni - 1 && Number.isFinite(leggi(F, nome, la, lo))) continue; } const z = g === 'v' && !raf ? Math.hypot(leggi(F.sotto, 'u', la, lo), leggi(F.sotto, 'v', la, lo)) : leggi(F.sotto, raf ? 'g' : nome, la, lo); if (!(z === z)) continue; const e = Math.max(0, Math.min(l.n - 1, (z - l.min) * sx | 0)) * 4; d[p] = l.a[e]; d[p + 1] = l.a[e + 1]; d[p + 2] = l.a[e + 2]; d[p + 3] = l.a[e + 3]; } }\n  fuori.width = w; fuori.height = h;"),
                 # sul bordo del riquadro i due modelli si passano la mano in 15 km (Giano, 31/12: una striscia di vento tagliata di netto a est della Corsica, venerdi' alle 14:40)
                 ("tela.campo = new Tela(", SFUMA + "tela.campo = new Tela("),
                 ("fasce() ? .2 : S.rilievo", "fasce() ? .58 : S.rilievo"), ("Math.round(vv.f)", "Math.round(vv.f * PF.f)"), ("Math.round(vv.g)", "Math.round(vv.g * PF.f)"), ("Math.round(raf ? z.g : z.f)", "Math.round((raf ? z.g : z.f) * PF.f)"), ("Math.round(raf ? vv.g : vv.f)", "Math.round((raf ? vv.g : vv.f) * PF.f)"),
                 ("t = Math.max(T0, Math.min(T1, tt)); if", "t = Math.max(T0, Math.min(T1, tt)); PF.modello(); if"),
                 ('${sw("isobare", "Isobare", S.isobare)}', '${sw("isobare", "Isobare", S.isobare)}${sw("kmh", "Vento in km/h", PF.kmh, false, "se no in nodi")}'),
                 ('const k = b.dataset.s; if (k === "scie")', 'const k = b.dataset.s; if (k === "kmh") return PF.unita(); if (k === "scie")'),
                 ("function avvisa() {\n", "function avvisa() {\n  if (IDX) { Q('avviso').classList.remove('on'); return; }\n"),
                 ("  righe(); scala(); vai(t);", "  if (prima) PF.parti(); righe(); scala(); vai(t);"))
    if "maglie" in A:   # area della fabbrica: i nomi dei modelli con la sua maglia, e la maglia fina davanti
        import zone
        n = [zone.etichetta(k) for k in A["maglie"]]
        app = cambia(app, ('const ORDINE = ["ph1",', 'const ORDINE = ["kot", "ph1",'), ('n: "Phoen. 1 km", l: "Phoenician 1 km"', f'n: "Phoen. {n[0]}", l: "Phoenician {n[0]}"'), ('n: "Kothon", l: "Kothon 333 m"', f'n: "Phoen. {n[-1]}", l: "Phoenician {n[-1]}"'))
    css = leggi("app.css")
    for n, x in (("carta.js", carta), ("app.js", app), ("app.css", css), ("sicilia.js", leggi("carta.js", os.path.join(QUI, "pagina"))), ("sicilia.css", leggi("carta.css", os.path.join(QUI, "pagina")))):
        open(os.path.join(usc, n), "w", encoding="utf-8").write(x)
    h = leggi("index.html")
    a, b = h.index('  <header class="marchio">'), h.index("  </header>") + len("  </header>\n")
    if mare:
        # con due aree si passa dall'una all'altra; da tre in su la riga non basta e si torna all'ingresso
        vie = "".join(f'<a href="../{d}/" target="_top"{" aria-current=true" if k == area else ""}>{SITI[k]["nome"]}</a>' for k, d in MARE) if len(MARE) < 3 else f'<a href="./" aria-current="true">{A["nome"]}</a><a href="../" target="_top">Altre aree</a>'
        testa = ('<a href="../" target="_top" class="nome">Phoenician Forecast <i>vento e mare</i></a><span class="aree">' + ('' if len(MARE) >= 3 else f'<a href="../italia/" target="_top"{" aria-current=true" if area == "italia" else ""}>Italia</a>') + vie + "</span>")
        riga = '<nav class="zone" id="zone" aria-label="Zone">' + "".join(f'<a href="{"./" if k == area else k + "/"}" data-z="{k}">{v[0]}</a>' for k, v in ZONE.items()) + "</nav>" if len(ZONE) > 1 else ""
        riga += '\n  <nav class="zone" id="campi" aria-label="Che cosa guardare">' + "".join(f'<button data-k="{k}">{n}</button>' for k, n in CAMPI_M) + "</nav>"
    else:
        testa = '<a href="../" target="_top" class="nome">' + sito + "</a>"
        riga = '<nav class="zone" id="campi" aria-label="Che cosa colorare">' + "".join(f'<button data-k="{k}">{n}</button>' for k, n in CAMPI_T) + "</nav>"
    h = h[:a] + '  <header class="marchio"><div class="alto">' + testa + '</div><div class="scala" id="scala"></div></header>\n  ' + riga + "\n" + h[b:]
    i = h.index('<title>'); j = h.index('<link rel="stylesheet" href="leaflet.css">')
    h = h[:i] + f'<title>{titolo} · {sito}</title>\n<meta name="description" content="{A["descr"]}">\n' + '<meta name="robots" content="noindex">\n<meta name="theme-color" content="#FBF8F1">\n' + h[j:]
    h = cambia(h, ('window.PF = {base: "base/", dati: "dati/"};', 'window.PF = {base: "' + GREZZO + A["base"] + '", dati: "' + GREZZO + A["dati"] + '", zone: ' + json.dumps({k: v[1:] for k, v in ZONE.items()}) + "".join(f", {k}: {json.dumps(v)}" for k, v in A["pf"].items()) + f', faccia: "{faccia}", zona: "{area}", onde: true}};' + (' document.documentElement.classList.add("mare"' + ('' if len(ZONE) > 1 else ', "una"') + ');' if mare else "") + UNITA),
               ('<link rel="stylesheet" href="app.css">', '<link rel="stylesheet" href="app.css">\n<link rel="stylesheet" href="sicilia.css">'), ('<script src="carta.js"></script>', '<script src="sicilia.js"></script>\n<script src="carta.js"></script>'))
    for x in ("app.css", "app.js", "carta.js", "leaflet.js", "leaflet.css", "sicilia.js", "sicilia.css"):
        v = hashlib.md5(open(os.path.join(usc, x), "rb").read()).hexdigest()[:8]
        h = h.replace(f'"{x}"', f'"{x}?{v}"')
    open(os.path.join(usc, "index.html"), "w", encoding="utf-8").write(h)
    for k, v in ZONE.items():
        if k != area:
            os.makedirs(os.path.join(usc, k), exist_ok=True)
            open(os.path.join(usc, k, "index.html"), "w", encoding="utf-8").write(
                h.replace("<meta charset=\"utf-8\">", '<meta charset="utf-8">\n<base href="../">').replace(f'zona: "{area}"', f'zona: "{k}"').replace(titolo, f"{'Mare e vento' if mare else 'La carta del tempo'}, {v[0]}"))


# ------------------------------------------------------------------ carte ferme
def coste(cart, A=SITI["sicilia"]):
    """poligoni della terra (lat, lon) attorno all'area, tenuti in una cartella perche' non cambiano"""
    os.makedirs(cart, exist_ok=True)
    out = []
    for la in range(*A["tess"][:2]):
        for lo in range(*A["tess"][2:]):
            f = os.path.join(cart, nome_tess(la, lo) + ".json")
            if not os.path.exists(f):
                try:
                    d = urllib.request.urlopen(f"{GREZZO}{A['base']}costa/{nome_tess(la, lo)}.json", timeout=60).read()
                except Exception as e:
                    if getattr(e, "code", 0) != 404:
                        raise
                    d = b'{"p":[],"l":[]}'
                open(f, "wb").write(d)
            d = json.load(open(f))
            for w, chiave in ((0, "p"), (1, "l")):
                for q in d[chiave]:
                    a = np.cumsum(np.array(q, float).reshape(-1, 2), axis=0) / 1e5
                    out.append((w, a, a.min(0), a.max(0)))
    return out


def campo(pezzi, ora_utc):
    """(u, v) in nodi e griglia di un modello all'istante piu' vicino"""
    k = int(np.abs(pezzi.t - ora_utc).argmin())
    L = pezzi.L
    la = L["lat0"] + np.arange(L["nj"]) * L["dlat"]; lo = L["lon0"] + np.arange(L["ni"]) * L["dlon"]
    d = pezzi.strato(k)
    return dict(la=la, lo=lo, u=d["u"], v=d["v"])


def scalare(pezzi, ora_utc, nome, ore=0):
    """temperatura all'istante piu' vicino, o pioggia caduta nelle prossime «ore» (mm)"""
    if "a" not in pezzi.m["gruppi"] or nome not in pezzi.m["gruppi"]["a"]:
        return None
    L = pezzi.L
    if ore:
        kk = [k for k, t in enumerate(pezzi.t) if ora_utc < t <= ora_utc + ore * 60]
        if not kk or pezzi.t[-1] < ora_utc + ore * 60:
            return None
        z = sum(np.nan_to_num(pezzi.strato(k, "a")[nome]) * (pezzi.t[k] - pezzi.t[k - 1] if k else 60) / 60 for k in kk)
    else:
        z = pezzi.strato(int(np.abs(pezzi.t - ora_utc).argmin()), "a")[nome]
    return dict(la=L["lat0"] + np.arange(L["nj"]) * L["dlat"], lo=L["lon0"] + np.arange(L["ni"]) * L["dlon"], z=z)


def disegna(file, campi, terre, riq, w, frecce=46, q=62, fasce=None):
    """campi: dal piu' fine al piu' grosso; riq = sud, nord, ovest, est. Senza fasce e' il vento con le frecce, con fasce un campo solo (GRADI, MM)"""
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    S, N, O, E = riq
    h = round(w * (N - S) / ((E - O) * math.cos(math.radians((S + N) / 2))))
    lon = O + (np.arange(w) + .5) / w * (E - O); lat = N - (np.arange(h) + .5) / h * (N - S)
    U = np.full((h, w), np.nan); V = U.copy()
    for c in campi:
        jj, ii = np.meshgrid((lat - c["la"][0]) / (c["la"][1] - c["la"][0]), (lon - c["lo"][0]) / (c["lo"][1] - c["lo"][0]), indexing="ij")
        for A, k in ((U, "z"),) if fasce else ((U, "u"), (V, "v")):
            z = map_coordinates(c[k], [jj, ii], order=1, mode="constant", cval=np.nan)
            b = np.isnan(A); A[b] = z[b]
    sp = U if fasce else np.hypot(U, V)
    FF = fasce or FASCE
    B, C = [f[0] for f in FF], np.array([f[1] or (207, 227, 236) for f in FF], float)
    img = C[np.clip(np.searchsorted(B, np.nan_to_num(sp), side="right") - 1, 0, len(B) - 1)] * .8 + 51
    m = Image.new("L", (w, h)); dm = ImageDraw.Draw(m)
    vicine = [x for x in terre if x[2][0] < N and x[3][0] > S and x[2][1] < E and x[3][1] > O]
    px = lambda a: list(zip(((a[:, 1] - O) / (E - O) * w).tolist(), ((N - a[:, 0]) / (N - S) * h).tolist()))
    for t, a, _, _ in vicine:
        if t == 0 and len(a) > 2:
            dm.polygon(px(a), fill=255)
    t = np.array(m) > 127
    vuoto = np.nan_to_num(sp) < .5 if fasce is MM else np.zeros_like(t)
    velo = .75 if fasce else .42   # il vento si vela sulla terra; temperatura e pioggia servono proprio li'
    img[t] = img[t] * velo + np.array([241, 234, 215]) * (1 - velo)
    img[vuoto] = [214, 230, 238]; img[t & vuoto] = [243, 237, 221]
    im = Image.fromarray(img.astype(np.uint8)); dr = ImageDraw.Draw(im)
    for t, a, _, _ in vicine:
        if t == 1 and len(a) > 1:
            dr.line(px(a), fill=(31, 45, 58), width=2)
    for b in range(frecce // 2, 0 if fasce else h, frecce):
        for a in range(frecce // 2, w, frecce):
            n = sp[b, a]
            if not n >= 1:
                continue
            c, s = U[b, a] / n, -V[b, a] / n; l = frecce * (.17 + min(n, 30) * .005)
            dr.line([(a - c * l, b - s * l), (a + c * l, b + s * l)], fill=(24, 34, 44), width=2)
            dr.polygon([(a + c * (l + 3), b + s * (l + 3)), (a + c * (l - 4) - s * 4, b + s * (l - 4) + c * 4), (a + c * (l - 4) + s * 4, b + s * (l - 4) - c * 4)], fill=(24, 34, 44))
    os.makedirs(os.path.dirname(file), exist_ok=True)
    im.save(file, quality=q, method=4)
    return w, h
