"""La carta del sito della Sicilia: e' quella di phoenician/pagina (stesso motore, stessi dati) con un altro vestito: fasce di colore, km/h,
zone a portata di dito, tocco -> paese piu' vicino. Qui le poche modifiche; se una non trova piu' il suo posto ci si ferma subito.
Disegna anche le carte ferme (webp) che si vedono prima di quella viva."""
import hashlib
import json
import math
import os
import shutil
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
# in mare si leggono i nodi, dentro le pagine dei paesi i km/h; si cambia da «Strati» e resta nel telefono
UNITA = ' { const K = /[?&](in|n)=/.test(location.search) ? "pfup" : "pfum"; let v = null; try { v = localStorage[K]; } catch (e) {} PF.kmh = v ? v === "kmh" : K === "pfup"; PF.f = PF.kmh ? 1.852 : 1; PF.unita = () => { try { localStorage[K] = PF.kmh ? "nodi" : "kmh"; } catch (e) {} location.reload(); }; }'
# le aree del sito Phoenician Forecast: ramo della base e dei dati, zone, tessere di costa da leggere per le carte ferme
SITI = {
    "sicilia": dict(nome="Sicilia", base="phoenician-base/", dati="phoenician/", zone=ZONE, su="../../", tess=(35, 39, 11, 16), pf={}, memoria="pfsic",
                    titolo="Mare e vento in Sicilia", descr="Il vento sulla Sicilia a 1 km di dettaglio, ora per ora: si ingrandisce e si tocca."),
    "ligure": dict(nome="Mar Ligure", base="ligure-base/", dati="ligure/", zone=ZONE_L, su="../../", tess=(41, 46, 7, 13), memoria="pflig",
                   titolo="Mare e vento nel Mar Ligure", descr="Il vento da Savona all'Argentario, con l'Elba e la Corsica del nord, a 1 km di dettaglio: si ingrandisce e si tocca.",
                   pf=dict(limiti=[[41.4, 6.9], [45.4, 13.0]], fuori=[[40.6, 5.6], [46.0, 14.2]], costa=GREZZO + "ligure-base/costa_60.json", tessere=[41, 46, 6, 14],
                           fini=[[[42.1, 8.0], [44.7, 11.75]], [[42.68, 10.05], [42.9, 10.47]]], box=[41.5, 45.3, 7.0, 12.9], centro=[43.4, 9.9], utile=[42.22, 44.58, 8.12, 11.63],
                           # i nomi da mettere avanti (nome da scrivere, rango); le altre isolette e i golfi piccoli si vedono solo da vicino
                           nomi={"Isola d'Elba": ["Elba", 4], "Corsica Island": ["Corsica", 4], "Isola di Capraia": ["Capraia", 3], "Isola di Gorgona": ["Gorgona", 3], "Isola del Giglio": ["Giglio", 3],
                                 "Isola di Montecristo": ["Montecristo", 3], "Isola Pianosa": ["Pianosa", 2], "Isola di Giannutri": ["Giannutri", 2], "Punta Ala": ["Punta Ala", 3], "Punta Portofino": ["Portofino", 3],
                                 "Golfo di Genova": ["Golfo di Genova", 3], "Golfo della Spezia": ["Golfo della Spezia", 2], "Golfo Tigullio": ["Golfo del Tigullio", 2], "Golfo di Follonica": ["Golfo di Follonica", 2],
                                 "Golfe de Saint-Florent": ["Golfe de Saint-Florent", 2], "Golfe de Calvi": ["Golfe de Calvi", 2]}))}
FASCE = [(0, (48, 18, 59)), (2, (66, 73, 177)), (4, (70, 125, 244)), (6, (49, 175, 245)), (8, (24, 217, 200)), (10, (56, 244, 145)), (12, (132, 255, 81)), (14, (188, 245, 52)),
         (16, (233, 213, 57)), (20, (254, 169, 51)), (24, (248, 114, 28)), (28, (223, 63, 8)), (34, (180, 27, 1)), (40, (122, 4, 3))]


def cambia(s, *coppie):
    for a, b in coppie:
        if a not in s:
            raise SystemExit(f"carta: non trovo piu' «{a[:70]}» in phoenician/pagina")
        s = s.replace(a, b)
    return s


def facce(qui):
    """le due facce di un'area, in testa alla carta: i paesi (per tutti) e il mare"""
    return '<span class="aree"><a href="../" target="_top">Paesi</a><a href="./" target="_top" aria-current="true">Mare</a></span>'


def monta(usc, area="sicilia"):
    A = SITI[area]; ZONE = A["zone"]
    os.makedirs(usc, exist_ok=True)
    for f in ("leaflet.js", "leaflet.css", "fflate.js", "costa_60.json", "garamond.woff2", "garamond-i.woff2", "leaflet-LICENZA.txt"):
        shutil.copy(os.path.join(PAG, f), usc)
    leggi = lambda f, d=PAG: open(os.path.join(d, f), encoding="utf-8").read()
    carta = cambia(leggi("carta.js"), ("carta: true, fondali: true", "carta: false, fondali: true"), ('stile: "particelle", isobare: false, fasce: false', 'stile: "frecce", isobare: false, fasce: true'))
    app = cambia(leggi("app.js"), ("localStorage.pf2", "localStorage." + A["memoria"]), ('const ORDINE = ["kot", "ph1", "ph3", "icon", "ecmwf"]', 'const ORDINE = ["ph1", "icon", "ecmwf"]'),
                 ('vento: [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], raffica: [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"]', 'vento: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"], raffica: PF.kmh ? [[0, 10, 20, 30, 40, 50, 65], "km/h"] : [[0, 5, 10, 15, 20, 25, 30, 40], "nodi"]'),
                 ('const n = typeof x === "string" ? i + 1 : x,', 'const n = typeof x === "string" ? i + 1 : S.campo === "vento" || S.campo === "raffica" ? x / PF.f + .01 : x,'),
                 # attorno al riquadro a 1 km la carta continua con ICON-2I (o ECMWF): niente mare vuoto
                 ("if (fj < -.5 || fi < -.5 || fj > F.NJ - .5 || fi > F.NI - .5) return NaN;", "if (fj < -.5 || fi < -.5 || fj > F.NJ - .5 || fi > F.NI - .5) return F.sotto ? leggi(F.sotto, n, lat, lon) : NaN;"),
                 ("  const P = fasce() ? 2 : 4, w = Math.ceil(v.W / P)", "  if (mod === 'ph1' && FV && g !== 'o') { const z = istanti('icon', t) ? 'icon' : 'ecmwf'; FV.sotto = finestraVista(z, 'v', v, t); if (F !== FV && k === 'ph1') F.sotto = finestraVista(z, g, v, t); }\n  const P = fasce() ? 2 : 4, w = Math.ceil(v.W / P)"),
                 ("  fuori.width = w; fuori.height = h;", "  if (F.sotto) for (let b = 0, p = 0; b < h; b++) { const la = v.latDi((b + .5) * P); for (let a = 0; a < w; a++, p += 4) { if (d[p + 3]) continue; const lo = v.lonDi((a + .5) * P), z = g === 'v' && !raf ? Math.hypot(leggi(F.sotto, 'u', la, lo), leggi(F.sotto, 'v', la, lo)) : leggi(F.sotto, raf ? 'g' : nome, la, lo); if (!(z === z)) continue; const e = Math.max(0, Math.min(l.n - 1, (z - l.min) * sx | 0)) * 4; d[p] = l.a[e]; d[p + 1] = l.a[e + 1]; d[p + 2] = l.a[e + 2]; d[p + 3] = l.a[e + 3]; } }\n  fuori.width = w; fuori.height = h;"),
                 ("fasce() ? .2 : S.rilievo", "fasce() ? .58 : S.rilievo"), ("Math.round(vv.f)", "Math.round(vv.f * PF.f)"), ("Math.round(vv.g)", "Math.round(vv.g * PF.f)"), ("Math.round(z.f)", "Math.round(z.f * PF.f)"),
                 ("t = Math.max(T0, Math.min(T1, tt)); if", "t = Math.max(T0, Math.min(T1, tt)); PF.modello(); if"),
                 ('${sw("isobare", "Isobare", S.isobare)}', '${sw("isobare", "Isobare", S.isobare)}${sw("kmh", "Vento in km/h", PF.kmh, false, "se no in nodi")}'),
                 ('const k = b.dataset.s; if (k === "scie")', 'const k = b.dataset.s; if (k === "kmh") return PF.unita(); if (k === "scie")'),
                 ("function avvisa() {\n", "function avvisa() {\n  if (IDX) { Q('avviso').classList.remove('on'); return; }\n"),
                 ("  righe(); scala(); vai(t);", "  if (prima) PF.parti(); righe(); scala(); vai(t);"))
    css = leggi("app.css")
    for n, x in (("carta.js", carta), ("app.js", app), ("app.css", css), ("sicilia.js", leggi("carta.js", os.path.join(QUI, "pagina"))), ("sicilia.css", leggi("carta.css", os.path.join(QUI, "pagina")))):
        open(os.path.join(usc, n), "w", encoding="utf-8").write(x)
    h = leggi("index.html")
    a, b = h.index('  <header class="marchio">'), h.index("  </header>") + len("  </header>\n")
    h = h[:a] + ('  <header class="marchio"><div class="alto"><a href="' + A["su"] + 'forecast/" target="_top" class="nome">Phoenician Forecast</a>' + facce(area) + '</div><div class="scala" id="scala"></div></header>\n  <nav class="zone" id="zone" aria-label="Zone">'
                 + "".join(f'<a href="{"./" if k == area else k + "/"}" data-z="{k}">{v[0]}</a>' for k, v in ZONE.items())
                 + "".join(f'<a class="altra" href="{A["su"]}{d}/carta/" target="_top">{SITI[k]["nome"]} →</a>' for k, d in (("sicilia", "sicilia"), ("ligure", "mar-ligure")) if k != area) + "</nav>\n") + h[b:]
    i = h.index('<title>'); j = h.index('<link rel="stylesheet" href="leaflet.css">')
    h = h[:i] + f'<title>{A["titolo"]} · Phoenician Forecast</title>\n<meta name="description" content="{A["descr"]}">\n' + '<meta name="robots" content="noindex">\n<meta name="theme-color" content="#FBF8F1">\n' + h[j:]
    h = cambia(h, ('window.PF = {base: "base/", dati: "dati/"};', 'window.PF = {base: "' + GREZZO + A["base"] + '", dati: "' + GREZZO + A["dati"] + '", zone: ' + json.dumps({k: v[1:] for k, v in ZONE.items()}) + "".join(f", {k}: {json.dumps(v)}" for k, v in A["pf"].items()) + f', zona: "{area}"}};' + UNITA),
               ('<link rel="stylesheet" href="app.css">', '<link rel="stylesheet" href="app.css">\n<link rel="stylesheet" href="sicilia.css">'), ('<script src="carta.js"></script>', '<script src="sicilia.js"></script>\n<script src="carta.js"></script>'))
    for x in ("app.css", "app.js", "carta.js", "leaflet.js", "leaflet.css", "sicilia.js", "sicilia.css"):
        v = hashlib.md5(open(os.path.join(usc, x), "rb").read()).hexdigest()[:8]
        h = h.replace(f'"{x}"', f'"{x}?{v}"')
    open(os.path.join(usc, "index.html"), "w", encoding="utf-8").write(h)
    for k, v in ZONE.items():
        if k != area:
            os.makedirs(os.path.join(usc, k), exist_ok=True)
            open(os.path.join(usc, k, "index.html"), "w", encoding="utf-8").write(
                h.replace("<meta charset=\"utf-8\">", '<meta charset="utf-8">\n<base href="../">').replace(f'zona: "{area}"', f'zona: "{k}"').replace(A["titolo"], f"Carta del vento, {v[0]}"))


# ------------------------------------------------------------------ carte ferme
def coste(cart, A=SITI["sicilia"]):
    """poligoni della terra (lat, lon) attorno all'area, tenuti in una cartella perche' non cambiano"""
    os.makedirs(cart, exist_ok=True)
    out = []
    for la in range(*A["tess"][:2]):
        for lo in range(*A["tess"][2:]):
            f = os.path.join(cart, f"N{la:02d}E{lo:03d}.json")
            if not os.path.exists(f):
                try:
                    d = urllib.request.urlopen(f"{GREZZO}{A['base']}costa/N{la:02d}E{lo:03d}.json", timeout=60).read()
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


def disegna(file, campi, terre, riq, w, frecce=46, q=62):
    """campi: dal piu' fine al piu' grosso; riq = sud, nord, ovest, est"""
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    S, N, O, E = riq
    h = round(w * (N - S) / ((E - O) * math.cos(math.radians((S + N) / 2))))
    lon = O + (np.arange(w) + .5) / w * (E - O); lat = N - (np.arange(h) + .5) / h * (N - S)
    U = np.full((h, w), np.nan); V = U.copy()
    for c in campi:
        jj, ii = np.meshgrid((lat - c["la"][0]) / (c["la"][1] - c["la"][0]), (lon - c["lo"][0]) / (c["lo"][1] - c["lo"][0]), indexing="ij")
        for A, k in ((U, "u"), (V, "v")):
            z = map_coordinates(c[k], [jj, ii], order=1, mode="constant", cval=np.nan)
            b = np.isnan(A); A[b] = z[b]
    sp = np.hypot(U, V)
    B, C = [f[0] for f in FASCE], np.array([f[1] for f in FASCE], float)
    img = C[np.clip(np.searchsorted(B, np.nan_to_num(sp), side="right") - 1, 0, len(B) - 1)] * .8 + 51
    m = Image.new("L", (w, h)); dm = ImageDraw.Draw(m)
    vicine = [x for x in terre if x[2][0] < N and x[3][0] > S and x[2][1] < E and x[3][1] > O]
    px = lambda a: list(zip(((a[:, 1] - O) / (E - O) * w).tolist(), ((N - a[:, 0]) / (N - S) * h).tolist()))
    for t, a, _, _ in vicine:
        if t == 0 and len(a) > 2:
            dm.polygon(px(a), fill=255)
    t = np.array(m) > 127
    img[t] = img[t] * .42 + np.array([241, 234, 215]) * .58
    im = Image.fromarray(img.astype(np.uint8)); dr = ImageDraw.Draw(im)
    for t, a, _, _ in vicine:
        if t == 1 and len(a) > 1:
            dr.line(px(a), fill=(31, 45, 58), width=2)
    for b in range(frecce // 2, h, frecce):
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
