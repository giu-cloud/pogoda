"""La base della carta di Phoenician Forecast: costa fine, rilievo con le curve di livello, fondali, segnalamenti, nomi, per il
sud Italia (da Lampedusa a Gaeta e Bari). Si fa una volta sola (i segnalamenti si possono rifare ogni tanto).

  python3 phoenician/base.py USCITA [terra] [carta] [nomi]

terra: USCITA/r/{z}/{x}/{y}.webp (512 px, trasparente sul mare) e USCITA/costa/<tessera>.json
carta: USCITA/f/{z}/{x}/{y}.webp (tinte dei fondali) e USCITA/carta/<tessera>.json, USCITA/carta/generale.json
nomi:  USCITA/nomi.json
Fonti: Copernicus DEM GLO-30; EMODnet Bathymetry (CC BY 4.0) e OpenStreetMap (ODbL), gia' in tessere nelle release
carte-fondali e carte-segni di Phoenician-Meteo/shift-wrf; GeoNames (CC BY 4.0)."""
import concurrent.futures as cf
import gzip
import io
import json
import math
import os
import struct
import sys
import time
import urllib.request
import zipfile

import numpy as np

ZONA = os.environ.get("ZONA", "")   # "" = sud Italia; "ligure" = Mar Ligure, Elba e Corsica del nord
import zone
Z = zone.zona(ZONA) if ZONA not in ("", "ligure", "italia") else None   # le altre ZONE sono aree della fabbrica (zone.py)
S, N, W, E = Z["base"] if Z else (35.0, 48.0, 6.0, 20.0) if ZONA == "italia" else (41.0, 46.0, 6.0, 14.0) if ZONA == "ligure" else (35.0, 42.0, 7.6, 19.2)
CARTE = "https://github.com/Phoenician-Meteo/shift-wrf/releases/download"
PX = 512
# dove si arriva piu' vicino col rilievo: (zoom delle tessere da 512 px) -> riquadro sud, nord, ovest, est
FINI = {11: (37.4, 39.05, 11.8, 15.85), 12: (37.95, 38.32, 12.95, 13.72)}
if ZONA == "ligure":
    FINI = {11: (42.1, 44.7, 8.0, 11.75), 12: (42.68, 42.9, 10.05, 10.47)}
if ZONA == "italia":   # tutta Italia: il rilievo fino allo zoom 9, da vicino si passa alle aree
    FINI = {k: (41.89, 41.91, 12.49, 12.51) for k in (10, 11, 12)}
if Z:
    FINI = {11: tuple(Z["f11"]), 12: tuple(Z["f12"])}


def http(u, prove=4, t=180):
    for k in range(prove):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=t).read()
        except Exception as e:
            if getattr(e, "code", 0) in (403, 404):
                return None
            err = e
            time.sleep(3 + 4 * k)
    raise IOError(f"{u}: {err}")


def nome_t(la, lo):
    return f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"


def tessere():
    return [(la, lo) for la in range(math.floor(S), math.ceil(N)) for lo in range(math.floor(W), math.ceil(E))]


def x_di(lon, z):
    return (np.asarray(lon) + 180) / 360 * PX * 2 ** z


def y_di(lat, z):
    r = np.radians(lat)
    return (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * PX * 2 ** z


def lat_di(y, z):
    return np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * np.asarray(y) / (PX * 2 ** z)))))


def delta(p, f=1e5):
    q = np.round(np.asarray(p) * f).astype(int)
    if len(q) > 1:
        q = q[np.r_[True, np.any(np.diff(q, axis=0) != 0, 1)]]
    return np.r_[q[:1], np.diff(q, axis=0)].ravel().tolist()


# ---------------------------------------------------------------- terra: rilievo e costa
QUOTE = np.array([0, 100, 300, 600, 1000, 1500, 2000, 2800, 3600], np.float32)
COLORI = np.array([(211, 224, 184), (222, 229, 190), (234, 227, 182), (227, 207, 162), (211, 185, 140), (191, 159, 124), (171, 141, 115), (194, 184, 174), (236, 236, 236)], np.float32)
CURVE = {5: (), 6: (), 7: (), 8: ((1000, .35),), 9: ((500, .36),), 10: ((200, .24), (1000, .45)), 11: ((100, .26), (500, .50)), 12: ((50, .22), (250, .48))}


def leggi_dem(la, lo):
    """La tessera di un grado a 1 secondo d'arco (3600 x 3600, da sud a nord), int16; None se e' tutta mare."""
    import rasterio
    n = f"Copernicus_DSM_COG_10_{'N' if la >= 0 else 'S'}{abs(la):02d}_00_{'E' if lo >= 0 else 'W'}{abs(lo):03d}_00_DEM"
    d = http(f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif")
    if d is None:
        return None
    with rasterio.open(io.BytesIO(d)) as f:
        a = f.read(1)
    if a.shape != (3600, 3600):
        from scipy.ndimage import zoom
        a = zoom(a, (3600 / a.shape[0], 3600 / a.shape[1]), order=1)
    return a[::-1]


def una_terra(q):
    """DEM di una tessera -> (nome, quota int16 a 1", maschera terra) e scrive la costa fine."""
    la, lo, usc = q
    a = leggi_dem(la, lo)
    if a is None:
        return la, lo, None
    from scipy.ndimage import gaussian_filter, label
    from skimage import measure
    mare = a <= 0.05
    lab, k = label(mare)
    if k:   # le pozze piccole in terra (saline, quote sotto zero) restano terra; il mare sta sul bordo o e' grande
        conta = np.bincount(lab.ravel())
        bordo = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
        tiene = conta > 600        # circa mezzo km2
        tiene[bordo] |= conta[bordo] > 200
        tiene[0] = False
        mare = tiene[lab]
    terra = ~mare
    h = np.where(terra, np.clip(np.round(a), 1, 9000), 0).astype(np.int16)
    if mare.any():
        c = np.pad(gaussian_filter(terra.astype(np.float32), .8), 1)
        pol, lin = [], []
        for r in measure.find_contours(c, .5):
            if len(r) < 8:
                continue
            r = measure.approximate_polygon(r, .45)
            if len(r) < 4:
                continue
            yx = np.stack([la + (np.clip(r[:, 0], .5, 3600.5) - .5) / 3600, lo + (np.clip(r[:, 1], .5, 3600.5) - .5) / 3600], 1)
            pol.append(delta(yx))
            # la linea di costa: senza i tratti che corrono sul bordo della tessera
            orlo = (r[:, 0] < 2) | (r[:, 0] > 3599) | (r[:, 1] < 2) | (r[:, 1] > 3599)
            seg, cur = [], []
            for p, o1, o2 in zip(yx, orlo, np.r_[orlo[1:], orlo[:1]]):
                cur.append(p)
                if o1 and o2:
                    if len(cur) > 1:
                        seg.append(cur)
                    cur = []
            if len(cur) > 1:
                seg.append(cur)
            lin += [delta(x) for x in seg]
        json.dump({"p": pol, "l": lin}, open(os.path.join(usc, "costa", nome_t(la, lo) + ".json"), "w"), separators=(",", ":"))
    else:
        json.dump({"p": [delta([[la, lo], [la, lo + 1], [la + 1, lo + 1], [la + 1, lo], [la, lo]])], "l": []},
                  open(os.path.join(usc, "costa", nome_t(la, lo) + ".json"), "w"), separators=(",", ":"))
    return la, lo, h


def disegna(h, m, z):
    """h quote (m, da nord a sud), m = metri per pixel -> RGBA nello stile di Shift."""
    from scipy.ndimage import gaussian_filter
    terra = h > 0.5
    rgb = np.stack([np.interp(h, QUOTE, COLORI[:, k]) for k in range(3)], -1).astype(np.float32)
    esag = {5: 9, 6: 7, 7: 5, 8: 3.8, 9: 3.0, 10: 2.5, 11: 2.2, 12: 1.8}[z]
    hs = gaussian_filter(h, .8) if z >= 11 else h
    gy, gx = np.gradient(hs, m)
    dx, dy = gx * esag, -gy * esag
    rel = np.clip((.5 * dx - .5 * dy + .7071) / np.sqrt(dx * dx + dy * dy + 1) / .7071, 0, 1.45)
    rgb *= np.clip(.52 + .48 * rel, .55, 1.16)[..., None]
    for ogni, forza in CURVE[z]:
        l = np.floor(h / ogni)
        b = np.zeros(l.shape, bool)
        b[:-1] |= l[:-1] != l[1:]
        b[:, :-1] |= l[:, :-1] != l[:, 1:]
        b &= h > 1
        rgb[b] = rgb[b] * (1 - forza) + np.array((0x7A, 0x5A, 0x3C), np.float32) * forza
    return np.dstack([np.clip(rgb, 0, 255), np.where(terra, 255, 0)]).astype(np.uint8)


def terra(usc):
    from PIL import Image
    from scipy.ndimage import map_coordinates
    os.makedirs(os.path.join(usc, "costa"), exist_ok=True)
    la0, lo0 = math.floor(S), math.floor(W)
    ny, nx = (math.ceil(N) - la0), (math.ceil(E) - lo0)
    # mosaico a 2 secondi d'arco (circa 60 m), da sud a nord; quello fino solo dove serve
    M = np.zeros((ny * 1800, nx * 1800), np.int16)
    f11 = FINI[11]
    fl0, fo0 = math.floor(f11[0]), math.floor(f11[2])
    F = np.zeros(((math.ceil(f11[1]) - fl0) * 3600, (math.ceil(f11[3]) - fo0) * 3600), np.int16)
    n = 0
    with cf.ProcessPoolExecutor(3) as ex:
        for la, lo, h in ex.map(una_terra, [(a, b, usc) for a, b in tessere()]):
            if h is None:
                continue
            n += 1
            b = h.reshape(1800, 2, 1800, 2).astype(np.float32)
            t = (b > 0).sum(axis=(1, 3))
            M[(la - la0) * 1800:(la - la0 + 1) * 1800, (lo - lo0) * 1800:(lo - lo0 + 1) * 1800] = np.where(t >= 2, b.sum(axis=(1, 3)) / np.maximum(t, 1), 0)
            j, i = la - fl0, lo - fo0
            if 0 <= j < F.shape[0] // 3600 and 0 <= i < F.shape[1] // 3600:
                F[j * 3600:(j + 1) * 3600, i * 3600:(i + 1) * 3600] = h
            print("terra", nome_t(la, lo), flush=True)
    print(n, "tessere di terra", flush=True)
    tot = [0, 0]
    piramide = {1: M}
    for f in (2, 4, 8, 16):
        a = piramide[f // 2]
        y, x = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        piramide[f] = a[:y, :x].reshape(y // 2, 2, x // 2, 2).mean(axis=(1, 3), dtype=np.float32)

    def una(z, tx, ty, src, per, so, oo):
        y = ty * PX - 1 + np.arange(PX + 2) + .5
        x = tx * PX - 1 + np.arange(PX + 2) + .5
        la, lo = lat_di(y, z), x / (PX * 2 ** z) * 360 - 180
        r, c = (la - so) * per - .5, (lo - oo) * per - .5
        if r.max() < 0 or c.max() < 0 or r.min() > src.shape[0] or c.min() > src.shape[1]:
            return 0
        r0, r1 = max(0, int(r.min()) - 3), min(src.shape[0], int(r.max()) + 4)
        c0, c1 = max(0, int(c.min()) - 3), min(src.shape[1], int(c.max()) + 4)
        q = src[r0:r1, c0:c1].astype(np.float32)
        if q.size == 0 or not (q > 0).any():
            return 0
        R, C = np.meshgrid(r - r0, c - c0, indexing="ij")
        h = map_coordinates(q, [R, C], order=1, mode="constant", cval=0)
        im = disegna(h, 156543.03 * math.cos(math.radians(float(la.mean()))) / 2 ** (z + 1), z)[1:-1, 1:-1]
        if not im[..., 3].any():
            return 0
        d = os.path.join(usc, "r", str(z), str(tx))
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"{ty}.webp")
        Image.fromarray(im, "RGBA").save(p, "WEBP", quality=72, method=4, exact=False)
        return os.path.getsize(p)
    lavori = []
    for z in range(5, 13):
        s, nn, w, e = FINI.get(z, (S, N, W, E))
        f = {5: 16, 6: 8, 7: 8, 8: 4, 9: 2, 10: 1}.get(z)
        src, per, so, oo = (piramide[f], 1800 / f, la0, lo0) if f else (F, 3600, fl0, fo0)
        for tx in range(int(x_di(w, z) // PX), int(x_di(e, z) // PX) + 1):
            for ty in range(int(y_di(nn, z) // PX), int(y_di(s, z) // PX) + 1):
                lavori.append((z, tx, ty, src, per, so, oo))
    with cf.ThreadPoolExecutor(4) as ex:
        for b in ex.map(lambda a: una(*a), lavori):
            tot[0] += b > 0
            tot[1] += b
    if ZONA:
        costa_leggera(M, la0, lo0, usc)
    print("rilievo:", tot[0], "tessere,", round(tot[1] / 1e6, 1), "MB", flush=True)


def costa_leggera(M, la0, lo0, usc):
    """la costa per le viste larghe (circa 250 m), nello stesso formato di pagina/costa_60.json"""
    from scipy.ndimage import gaussian_filter
    from skimage import measure
    y, x = M.shape
    t = (M > 0).reshape(y // 4, 4, x // 4, 4).mean(axis=(1, 3), dtype=np.float32)
    H, L = t.shape
    pol, lin = [], []
    for r in measure.find_contours(np.pad(gaussian_filter(t, .6), 1), .5):
        r = measure.approximate_polygon(r, .5)
        if len(r) < 5:
            continue
        yx = np.stack([la0 + (np.clip(r[:, 0], .5, H + .5) - .5) / 450, lo0 + (np.clip(r[:, 1], .5, L + .5) - .5) / 450], 1)
        pol.append([delta(yx, 1e4)])
        orlo = (r[:, 0] < 2) | (r[:, 0] > H - 1) | (r[:, 1] < 2) | (r[:, 1] > L - 1)
        cur = []
        for p, o1, o2 in zip(yx, orlo, np.r_[orlo[1:], orlo[:1]]):
            cur.append(p)
            if o1 and o2:
                if len(cur) > 1:
                    lin.append(delta(cur, 1e4))
                cur = []
        if len(cur) > 1:
            lin.append(delta(cur, 1e4))
    json.dump(dict(f=1e4, poligoni=pol, linee=lin), open(os.path.join(usc, "costa_60.json"), "w"), separators=(",", ":"))
    print("costa leggera:", len(pol), "poligoni", flush=True)


# ---------------------------------------------------------------- carta nautica
FASCE = [(0, (0x7D, 0xB3, 0xDB)), (20, (0x96, 0xC3, 0xE2)), (50, (0xAB, 0xD0, 0xE7)), (200, (0xBC, 0xD9, 0xEA)), (1000, (0xC6, 0xDE, 0xEB)), (2000, (0xCF, 0xE3, 0xEC))]
CHIUSO = {"no_entry", "entry_prohibited", "restricted_entry", "permission_required", "no_navigation", "no_access"}
REGOLE = {"no_anchoring": "divieto di ancoraggio", "no_fishing": "divieto di pesca", "no_diving": "divieto di immersione", "no_entry": "divieto di accesso",
          "no_trawling": "divieto di strascico", "no_wake": "non fare onda", "restricted_anchoring": "ancoraggio regolamentato", "restricted_fishing": "pesca regolamentata",
          "restricted_diving": "immersioni regolamentate", "restricted_entry": "accesso regolamentato", "no_dredging": "divieto di dragaggio", "no_discharge": "divieto di scarico",
          "speed_restricted": "velocità limitata", "permission_required": "serve un permesso", "entry_prohibited": "divieto di accesso",
          "anchoring_prohibited": "divieto di ancoraggio", "fishing_prohibited": "divieto di pesca"}
# correzioni a mano, una riga per zona, con la fonte (come in Shift)
CORREZIONI = {"aw308186920": ("vietata", "Ustica, zona A: vietati navigazione, sosta, ancoraggio, pesca e balneazione (DM 12/11/1986)")}


def lettera(n):
    import re
    m = re.search(r"\b(?:zona|zone)\s+([ABCD])\b", n, re.I)
    return m[1].upper() if m else None


def classe(i, k, p):
    if i in CORREZIONI:
        return CORREZIONI[i][0]
    n = (p.get("name") or p.get("name:en") or "")
    l = lettera(n)
    if k == "MIL":
        return "tiro"
    if k == "RES":
        r = [x.strip() for x in (p.get("restriction") or "").replace(":", ";").replace(",", ";").split(";") if x.strip()]
        if l:
            return "vietata" if l == "A" else "regole"
        b = n.lower()
        intera = "area marina protetta" in b or b.startswith("amp ") or "parco" in b
        if r:
            return "regole" if not any(x in CHIUSO for x in r) or (intera and len(r) > 1) else "vietata"
        altri = any(x in b for x in ("anchor", "ancor", "mouillage", "fishing", "pesca", "diving", "immersion", "trawl", "strascico"))
        ingresso = any(x in b for x in ("entry", "accesso", "navigaz", "transit", "interdit", "vietat", "prohibited area"))
        return "regole" if altri and not ingresso else "vietata"
    if k == "PRO":
        return "vietata" if l == "A" else ("regole" if l else "parco")
    return {"TSS": "traffico", "ANC": "ancoraggio"}.get(k)


def semplifica(p, m):
    from skimage.measure import approximate_polygon
    a = np.asarray(p, float)
    k = np.array([1, math.cos(math.radians(a[0, 0]))])
    return approximate_polygon(a * k, m / 111320) / k if len(a) > 3 else a


COL = {"white": "W", "red": "R", "green": "G", "yellow": "Y", "blue": "Bu", "orange": "Or", "violet": "Vi"}


def num(v):
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else f"{f:.1f}"
    except Exception:
        return str(v)


def luce(ls):
    ls = [x for x in ls if x.get("character") or x.get("colour")]
    if not ls or not ls[0].get("character"):
        return None, []
    a = ls[0]
    c = "".join(dict.fromkeys(COL.get((x.get("colour") or "").split(";")[0].lower(), "") for x in ls))
    per = next((x["period"] for x in ls if x.get("period")), None)
    rg = [float(x["range"]) for x in ls if str(x.get("range", "")).replace(".", "", 1).isdigit()]
    t = a["character"] + (f"({a['group']})" if a.get("group") else "") + c + (f" {num(per)}s" if per else "") + (f" {num(max(rg))}M" if rg else "")
    s = []
    for x in ls:
        try:
            s.append([float(x["sector_start"]), float(x["sector_end"]), COL.get((x.get("colour") or "white").split(";")[0].lower(), "W")])
        except Exception:
            pass
    return t, s


def carta(usc):
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, map_coordinates
    for d in ("carta", "f"):
        os.makedirs(os.path.join(usc, d), exist_ok=True)
    la0, lo0 = math.floor(S), math.floor(W)
    n = 960
    D = np.zeros(((math.ceil(N) - la0) * n, (math.ceil(E) - lo0) * n), np.float32)  # profondita', da sud a nord; 0 = terra o niente dato
    gen = {"linee": [], "zone": [], "fari": []}
    viste, peso = set(), 0

    def scarica(q):
        x = nome_t(*q)
        return q, http(f"{CARTE}/carte-fondali/f_{x}.shb.gz"), http(f"{CARTE}/carte-segni/s_{x}.json.gz")
    with cf.ThreadPoolExecutor(6) as ex:
        tutte = list(ex.map(scarica, tessere()))
    for (la, lo), f, s in tutte:
        out = {"iso": {}, "pt": [], "ln": [], "zo": []}
        if f:
            b = gzip.decompress(f)
            _, _, m, passo, _ = struct.unpack_from(">hhHHi", b, 4)
            p = 16
            g = np.frombuffer(b, ">u2", m * m, p).reshape(m, m).astype(np.int64)
            p += 2 * m * m
            g = (np.cumsum(g, axis=1) & 0xFFFF).astype(np.float32)[::-1]
            if m != n:
                g = np.kron(g, np.ones((n // m, n // m), np.float32))
            D[(la - la0) * n:(la - la0 + 1) * n, (lo - lo0) * n:(lo - lo0 + 1) * n] = g
            nl, = struct.unpack_from(">H", b, p); p += 2
            for _ in range(nl):
                liv, k = struct.unpack_from(">HI", b, p); p += 6
                for _ in range(k):
                    q, = struct.unpack_from(">I", b, p); p += 4
                    a = np.frombuffer(b, ">i4", 2 * q, p).reshape(-1, 2) / 1e5; p += 8 * q
                    if liv in (10, 20, 50, 100, 200, 500, 1000):
                        out["iso"].setdefault(str(liv), []).append(delta(a, 1e4))
        if s:
            d = json.loads(gzip.decompress(s))
            for i, tipo, a, o, p in d["pts"]:
                t, sett = luce(p.get("light", []))
                nm = p.get("name") or p.get("ref") or ""
                v = [tipo, a, o, nm, p.get("category", ""), t or "", sett]
                out["pt"].append(v)
                if tipo == "light_major":
                    gen["fari"].append(v)
            for i, k, pts, p in d["lines"]:
                nm = p.get("name") or p.get("seamark:name") or ""
                if i in viste:
                    continue
                viste.add(i)
                if k == "FER":
                    gen["linee"].append([k, nm, delta(semplifica(pts, 150), 1e4)])
                else:
                    out["ln"].append([k, nm, delta(semplifica(pts, 15))])
            for i, k, anelli, p in d["areas"]:
                c = classe(i, k, p)
                if c is None or i in viste:
                    continue
                viste.add(i)
                xy = np.array([q for r in anelli for q in r["pts"]])
                am = float(max(np.ptp(xy[:, 0]), np.ptp(xy[:, 1])))
                nm = p.get("name") or p.get("name:en") or ""
                reg = CORREZIONI[i][1] if i in CORREZIONI else " · ".join(REGOLE.get(x.strip(), x.strip().replace("_", " ")) for x in (p.get("restriction") or "").split(";") if x.strip())
                # le zone stanno tutte nel file generale: poche e semplificate secondo la grandezza
                gen["zone"].append([c, nm, reg, lettera(nm) or "", [delta(semplifica(r["pts"], 12 if am < .1 else 40 if am < .5 else 400)) for r in anelli], [round(float(v), 4) for v in (xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max())]])
        if any(out.values()):
            t = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
            peso += len(t)
            open(os.path.join(usc, "carta", nome_t(la, lo) + ".json"), "w").write(t)
    t = json.dumps(gen, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(usc, "carta", "generale.json"), "w").write(t)
    print("carta:", {k: len(v) for k, v in gen.items()}, round(len(t) / 1e6, 2), "MB generale,", round(peso / 1e6, 2), "MB tessere", flush=True)
    # tinte: vicino a terra si prende la profondita' del mare piu' vicino (fino a circa 1,2 km), poi la terra della pagina copre
    vuoto = D <= 0
    dist, (jj, ii) = distance_transform_edt(vuoto, return_indices=True)
    D = np.where(vuoto & (dist < 11), D[jj, ii], D)
    lim = np.array([f[0] for f in FASCE])
    col = np.array([f[1] for f in FASCE], np.uint8)
    piramide = {1: D}
    for f in (2, 4, 8):
        a = piramide[f // 2]
        b = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2)
        k = (b > 0).sum(axis=(1, 3))
        piramide[f] = np.where(k > 0, b.sum(axis=(1, 3)) / np.maximum(k, 1), 0).astype(np.float32)
    tot = [0, 0]
    for z in range(5, 11):
        f = {5: 8, 6: 8, 7: 4, 8: 2}.get(z, 1)
        src, per = piramide[f], n / f
        for tx in range(int(x_di(W, z) // PX), int(x_di(E, z) // PX) + 1):
            for ty in range(int(y_di(N, z) // PX), int(y_di(S, z) // PX) + 1):
                y, x = ty * PX + np.arange(PX) + .5, tx * PX + np.arange(PX) + .5
                r, c = (lat_di(y, z) - la0) * per - .5, (x / (PX * 2 ** z) * 360 - 180 - lo0) * per - .5
                if r.max() < 0 or c.max() < 0 or r.min() > src.shape[0] or c.min() > src.shape[1]:
                    continue
                r0, r1 = max(0, int(r.min()) - 2), min(src.shape[0], int(r.max()) + 3)
                c0, c1 = max(0, int(c.min()) - 2), min(src.shape[1], int(c.max()) + 3)
                q = src[r0:r1, c0:c1]
                if q.size == 0 or not (q > 0).any():
                    continue
                R, C = np.meshgrid(r - r0, c - c0, indexing="ij")
                h = map_coordinates(q, [R, C], order=1, mode="constant", cval=0)
                pieno = map_coordinates((q > 0).astype(np.float32), [R, C], order=1, mode="constant", cval=0) > .5
                k = np.clip(np.searchsorted(lim, h, side="right") - 1, 0, 5)
                im = np.dstack([col[k], np.where(pieno, 255, 0).astype(np.uint8)])
                d = os.path.join(usc, "f", str(z), str(tx))
                os.makedirs(d, exist_ok=True)
                p = os.path.join(d, f"{ty}.webp")
                Image.fromarray(im, "RGBA").save(p, "WEBP", lossless=True, method=4)
                tot[0] += 1
                tot[1] += os.path.getsize(p)
    print("fondali:", tot[0], "tessere,", round(tot[1] / 1e6, 1), "MB", flush=True)


# ---------------------------------------------------------------- nomi
CL = dict(CAPE=("K", 2), PT=("K", 1), PEN=("K", 3), ISL=("I", 2), ISLS=("I", 3), ISLET=("I", 1), GULF=("B", 3), BAY=("B", 2), COVE=("B", 1),
          STRT=("S", 3), CHN=("S", 2), CHNM=("S", 2), MT=("M", 0), PK=("M", 0), VLC=("M", 0))


def nomi(usc):
    fuori = []
    for paese in Z["paesi"] if Z else ("IT", "FR", "MC", "HR", "TN", "MT") if ZONA == "italia" else ("IT", "FR", "MC") if ZONA == "ligure" else ("IT", "MT", "TN"):
        z = zipfile.ZipFile(io.BytesIO(http(f"https://download.geonames.org/export/dump/{paese}.zip")))
        for r in z.read(f"{paese}.txt").decode().splitlines():
            c = r.split("\t")
            la, lo = float(c[4]), float(c[5])
            if not (S < la < N and W < lo < E):
                continue
            if c[6] == "P" and c[7].startswith("PPL") and c[7] not in ("PPLX", "PPLH", "PPLQ", "PPLW"):
                pop = int(c[14] or 0)
                if pop >= 1500:
                    fuori.append([c[1], la, lo, "C", pop])
            elif c[7] in CL:
                k, g = CL[c[7]]
                q = int(c[15] or c[16] or 0)
                if k == "M" and q < 700:
                    continue
                fuori.append([c[1], la, lo, k, q if k == "M" else g])
    # doppioni (stesso nome entro 5 km): resta il piu' importante
    fuori.sort(key=lambda x: -x[4])
    ok, vist = [], {}
    for x in fuori:
        if any(abs(x[1] - a) < .05 and abs(x[2] - b) < .05 for a, b in vist.get(x[0], [])):
            continue
        vist.setdefault(x[0], []).append((x[1], x[2]))
        ok.append([x[0], round(x[1], 4), round(x[2], 4), x[3], x[4]])
    json.dump(ok, open(os.path.join(usc, "nomi.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("nomi:", len(ok), flush=True)


if __name__ == "__main__":
    u = sys.argv[1]
    os.makedirs(u, exist_ok=True)
    cose = sys.argv[2:] or ["terra", "carta", "nomi"]
    for c in cose:
        t0 = time.time()
        globals()[c](u)
        print(c, round(time.time() - t0), "s", flush=True)
