"""Carta di base (una tantum): rilievo vero, boschi, abitati, acqua, fiumi, paesi, cime.
Fonti: Copernicus DEM GLO-30 (ESA/Copernicus), ESA WorldCover 2021 v200 (CC BY 4.0),
OpenStreetMap (ODbL) via Overpass. Scrive mappa/base/base.jpg e mappa/base/base.json."""
import base64, json, math, os, sys, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import casa, UA, SUF
from mappa.geo import riquadro, LATI, SOLO

QUI = os.path.dirname(__file__)
NB = 3000   # pixel di lavoro (e della carta nitida per lo zoom)
NOUT = 1000  # pixel dell'immagine dentro la pagina (quella nitida si carica a parte)
SP = NB / 1500  # spessore delle linee rispetto alla carta di prima
LARGA = 300  # oltre questo lato (km) la carta e' "larga": niente WorldCover ne' Overpass
NDEM = 150  # lato del rilievo passato alla pagina
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")


def mosaico(urls_di_tessera, passo, bbox, ricampiona, tipo, vuoto):
    import rasterio
    from rasterio.windows import from_bounds
    s, n, o, e = bbox
    fuori = np.full((NB, NB), vuoto, dtype=tipo)
    lat0 = math.floor(s / passo) * passo
    while lat0 < n:
        lon0 = math.floor(o / passo) * passo
        while lon0 < e:
            w1, e1, s1, n1 = max(o, lon0), min(e, lon0 + passo), max(s, lat0), min(n, lat0 + passo)
            c0, c1 = round((w1 - o) / (e - o) * NB), round((e1 - o) / (e - o) * NB)
            r0, r1 = round((n - n1) / (n - s) * NB), round((n - s1) / (n - s) * NB)
            if c1 > c0 and r1 > r0:
                url = urls_di_tessera(lat0, lon0)
                try:
                    with rasterio.open(url) as ds:
                        a = ds.read(1, window=from_bounds(w1, s1, e1, n1, ds.transform), out_shape=(r1 - r0, c1 - c0),
                                    resampling=ricampiona, boundless=True)
                    fuori[r0:r1, c0:c1] = a
                    print("letta", os.path.basename(url), a.shape)
                except Exception as ex:  # tessera assente: succede in mare aperto (Baltico), dove il rilievo vale zero
                    if (n - s) <= 8:
                        raise
                    print("tessera assente:", os.path.basename(url), type(ex).__name__)
            lon0 += passo
        lat0 += passo
    return fuori


def ns(v):
    return ("N" if v >= 0 else "S") + f"{abs(int(v)):02d}"


def eo(v):
    return ("E" if v >= 0 else "W") + f"{abs(int(v)):03d}"


def rilievo(bbox):
    from rasterio.enums import Resampling
    # carte larghissime (oltre ~8 gradi di lato): rilievo a 90 m, nove volte meno dati e nessuna perdita a 1200 km su 3000 pixel
    grosso = (bbox[1] - bbox[0]) > 8
    def url(la, lo):
        nome = f"Copernicus_DSM_COG_{30 if grosso else 10}_{ns(la)}_00_{eo(lo)}_00_DEM"
        return f"https://copernicus-dem-{90 if grosso else 30}m.s3.amazonaws.com/{nome}/{nome}.tif"
    return mosaico(url, 1, bbox, Resampling.cubic, np.float32, 0).astype(np.float32)


def copertura(bbox):
    from rasterio.enums import Resampling
    def url(la, lo):
        return f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{ns(la)}{eo(lo)}_Map.tif"
    return mosaico(url, 3, bbox, Resampling.mode, np.uint8, 0)


def osm(bbox, lato):
    s, n, o, e = bbox
    # riquadro arrotondato verso l'esterno: a Overpass non arriva il centro esatto
    b = f"{math.floor(s * 10) / 10},{math.floor(o * 10) / 10},{math.ceil(n * 10) / 10},{math.ceil(e * 10) / 10}"
    acque = "river" if lato > 30 else "^(river|stream)$"
    op = "=" if lato > 30 else "~"
    luoghi = "^(town|village|hamlet)$" if lato <= 10 else ("^(city|town)$" if lato > 100 else "^(town|village)$")
    q = (f'[out:json][timeout:90];(way["waterway"{op}"{acque}"]({b});node["place"~"{luoghi}"]({b});'
         f'node["natural"="peak"]["name"]["ele"]({b}););out geom;')
    for server in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                   "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
        for metodo in ("POST", "GET"):
            try:
                if metodo == "POST":
                    req = urllib.request.Request(server, data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
                else:
                    req = urllib.request.Request(server + "?" + urllib.parse.urlencode({"data": q}), headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.loads(r.read())["elements"]
            except Exception as ex:
                ERRORI.append(f"{server.split('/')[2]} {metodo}: {type(ex).__name__}: {str(ex)[:120]}")
                print("Overpass", ERRORI[-1])
    return []


ERRORI = []


# Tinte per quota prese da Shift (carta scolastica: verde chiaro in basso, giallo e ocra in collina, bruno in alto),
# con le fasce strette sulle quote di questa zona, che va da 200 a 1100 m.
RAMPA = [(200, (0xD3, 0xE0, 0xB8)), (300, (0xDE, 0xE5, 0xBE)), (420, (0xEA, 0xE3, 0xB6)), (560, (0xE3, 0xCF, 0xA2)),
         (720, (0xD3, 0xB9, 0x8C)), (900, (0xBF, 0x9F, 0x7C)), (1100, (0xAB, 0x8D, 0x73)), (1400, (0xC2, 0xB8, 0xAE))]


def fiumi_con_nome(el, s, n, o, e, quanti):
    """I fiumi con nome piu' lunghi dentro la carta, come linee lisce in coordinate 0-1, per scriverne il nome
    lungo il corso alla maniera delle carte antiche. I tratti di OSM con lo stesso nome si uniscono per i nodi comuni."""
    tratti = {}
    for x in el:
        if x.get("type") == "way" and x.get("geometry") and x.get("tags", {}).get("name"):
            tratti.setdefault(x["tags"]["name"], []).append([(g["lon"], g["lat"]) for g in x["geometry"]])
    scelti = []
    for nome, pezzi in tratti.items():
        linee = []
        for p in pezzi:  # unione greedy per estremi coincidenti
            p = list(p)
            cambiato = True
            while cambiato:
                cambiato = False
                for q in linee:
                    if q[-1] == p[0]: q.extend(p[1:]); p = None
                    elif q[0] == p[-1]: q[:0] = p[:-1]; p = None
                    elif q[0] == p[0]: q[:0] = p[::-1][:-1]; p = None
                    elif q[-1] == p[-1]: q.extend(p[::-1][1:]); p = None
                    if p is None:
                        linee.remove(q); p = q; cambiato = True
                        break
            linee.append(p)
        for l in linee:
            # tratto piu' lungo dentro la carta, lontano dai bordi
            pts = [((lo - o) / (e - o), (n - la) / (n - s)) for lo, la in l]
            corsa, migliore = [], []
            for p in pts + [None]:
                if p and 0.03 < p[0] < 0.97 and 0.03 < p[1] < 0.97:
                    corsa.append(p)
                else:
                    if len(corsa) > len(migliore):
                        migliore = corsa
                    corsa = []
            if len(migliore) < 3:
                continue
            # ricampiona a passo fisso e liscia: il nome segue l'andamento, non le anse
            lun = [0.0]
            for a, b in zip(migliore, migliore[1:]):
                lun.append(lun[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
            L = lun[-1]
            if L < 0.22:
                continue
            k = max(8, int(L / 0.01))
            xs = np.interp(np.linspace(0, L, k), lun, [p[0] for p in migliore])
            ys = np.interp(np.linspace(0, L, k), lun, [p[1] for p in migliore])
            w = max(1, int(0.06 / (L / k)))
            ker = np.ones(2 * w + 1) / (2 * w + 1)
            xs = np.convolve(np.pad(xs, w, mode="edge"), ker, "valid")
            ys = np.convolve(np.pad(ys, w, mode="edge"), ker, "valid")
            if xs[-1] < xs[0]:
                xs, ys = xs[::-1], ys[::-1]
            passo = max(1, k // 30)
            scelti.append({"n": nome, "L": round(L, 3), "p": [[round(float(a), 4), round(float(b), 4)] for a, b in zip(xs[::passo], ys[::passo])]})
    scelti.sort(key=lambda f: -f["L"])
    fuori, visti = [], set()
    for f in scelti:
        if f["n"] in visti:
            continue
        visti.add(f["n"])
        fuori.append(f)
        if len(fuori) >= quanti:
            break
    return fuori


def tinte(z):
    q = np.array([p[0] for p in RAMPA], dtype=np.float32)
    return np.stack([np.interp(z, q, [p[1][k] for p in RAMPA]) for k in range(3)], axis=-1)


PL_FIUMI = {"Vistula": "Wisła", "Oder": "Odra", "Dniester": "Dniestr", "Danube": "Dunaj", "Donau": "Dunaj", "Tisa": "Cisa", "Tisza": "Cisa",
            "Southern Bug": "Boh Południowy", "Mures": "Marusza", "Mureș": "Marusza", "Pripyat": "Prypeć", "Morava": "Morawa"}


def larga_ne(img, bbox, px):
    """Carta larga (mezza Polonia): fiumi, confini di stato, voivodati e citta' da Natural Earth (dominio pubblico,
    ritagli in mappa/ne), perche' a 500 km Overpass e WorldCover sarebbero troppo pesanti. Disegna sull'immagine e
    restituisce (numero di fiumi, citta', nomi dei fiumi lungo il corso)."""
    s, n, o, e = bbox
    d = ImageDraw.Draw(img)
    carica = lambda f: json.load(open(os.path.join(QUI, "ne", f), encoding="utf-8"))
    for l in carica("regioni.json"):  # voivodati: sottili
        pts = [px(la, lo) for lo, la in l]
        if len(pts) > 1:
            d.line(pts, fill=(150, 98, 128), width=round(2 * SP), joint="curve")
    nf, per_nome = 0, {}
    for f in carica("fiumi.json"):
        pts = [px(la, lo) for lo, la in f["p"]]
        d.line(pts, fill=(66, 128, 204), width=round(3 * SP), joint="curve")
        nf += 1
        if f.get("n"):
            per_nome.setdefault(f["n"], []).append(f["p"])
    for l in carica("confini.json"):  # confini di stato: piu' marcati
        pts = [px(la, lo) for lo, la in l]
        d.line(pts, fill=(96, 40, 84), width=round(4.5 * SP), joint="curve")
    paesi = []
    for c in carica("citta.json"):
        if s < c["lat"] < n and o < c["lon"] < e:
            paesi.append({"n": c["n"], "x": round((c["lon"] - o) / (e - o), 4), "y": round((n - c["lat"]) / (n - s), 4),
                          "c": 1 if (c["p"] >= 150000 or c["cap"]) else 0, "p": c["p"]})
    nomi = []
    for nome, pezzi in per_nome.items():
        pezzo = max(pezzi, key=len)
        pts = [((lo - o) / (e - o), (n - la) / (n - s)) for lo, la in pezzo]
        dentro = [p for p in pts if 0.04 < p[0] < 0.96 and 0.04 < p[1] < 0.96]
        if len(dentro) < 6:
            continue
        L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(dentro, dentro[1:]))
        if L < 0.15:
            continue
        if dentro[-1][0] < dentro[0][0]:
            dentro = dentro[::-1]
        passo = max(1, len(dentro) // 20)
        nomi.append({"n": PL_FIUMI.get(nome, nome), "L": round(L, 3), "p": [[round(a, 4), round(b, 4)] for a, b in dentro[::passo]]})
    nomi.sort(key=lambda f: -f["L"])
    return nf, paesi, nomi[:4]


def carta(lat, lon, quota, lato):
    bbox = riquadro(lat, lon, lato)
    s, n, o, e = bbox
    larga = lato > LARGA
    z = rilievo(bbox)
    try:
        if larga:
            raise RuntimeError("carta larga: niente copertura del suolo")
        cov = copertura(bbox)
    except Exception as ex:
        print("WorldCover non letto:", type(ex).__name__, ex)
        cov = np.zeros((NB, NB), np.uint8)
    rgb = tinte(z)
    def mescola(maschera, colore, k):
        rgb[maschera] = rgb[maschera] * (1 - k) + np.array(colore, np.float32) * k
    mescola(cov == 10, (126, 164, 110), 0.50)  # bosco: velo verde, la tinta di quota resta leggibile sotto
    mescola(cov == 50, (206, 150, 140), 0.60)  # abitato: grigio rosato
    mescola(cov == 80, (120, 172, 222), 0.92)  # acqua
    # ombreggiatura come in Shift: luce da nord-ovest alta 45 gradi, mai troppo scura
    passo = lato * 1000 / NB
    esag = 6.0 if larga else 3.2 if lato > 30 else (2.6 if lato > 10 else 2.0)
    zo = z
    if larga:
        mescola(z <= 0, (120, 172, 222), 0.92)  # mare (il rilievo vale zero)
    if passo < 20:  # carte strette: il rilievo a 30 m ingrandito fa le faccette, lo ammorbidisco solo per l'ombra
        from scipy.ndimage import gaussian_filter
        zo = gaussian_filter(z, 12.0 / passo)
    gy, gx = np.gradient(zo, passo)
    dzdx, dzdy = gx * esag, -gy * esag
    rel = np.clip((0.5 * dzdx - 0.5 * dzdy + 0.7071) / np.sqrt(dzdx ** 2 + dzdy ** 2 + 1.0) / 0.7071, 0.0, 1.45)
    rgb *= np.clip(0.52 + 0.48 * rel, 0.55, 1.16)[..., None]
    # curve di livello brune, piu' marcate le direttrici
    inchiostro = np.array((0x7A, 0x5A, 0x3C), np.float32)
    passo_curve, direttrici = ((1000, 2000) if lato > 700 else (500, 1500)) if larga else (200, 1000) if lato > 100 else ((100, 500) if lato > 30 else ((50, 250) if lato > 10 else (20, 100)))
    def curve(intervallo, forza):
        liv = np.floor(z / intervallo)
        bordo = np.zeros(liv.shape, dtype=bool)
        bordo[:-1, :] |= liv[:-1, :] != liv[1:, :]
        bordo[:, :-1] |= liv[:, :-1] != liv[:, 1:]
        if SP >= 1.5:  # stesso peso visivo della carta a 1500 pixel
            b2 = bordo.copy()
            b2[1:, :] |= bordo[:-1, :]
            b2[:, 1:] |= bordo[:, :-1]
            bordo = b2
        rgb[bordo] = rgb[bordo] * (1 - forza) + inchiostro * forza
    curve(passo_curve, 0.34)
    curve(direttrici, 0.62)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    px = lambda la, lo: ((lo - o) / (e - o) * NB, (n - la) / (n - s) * NB)
    if larga:
        el, fiumi_ne, paesi_ne, nomi_ne = [], *larga_ne(img, bbox, px)
    else:
        el = osm(bbox, lato)
    d = ImageDraw.Draw(img)
    fiumi = 0
    for x in el:
        if x.get("type") == "way" and x.get("geometry"):
            grosso = x.get("tags", {}).get("waterway") == "river"
            if not grosso and not x.get("tags", {}).get("name"):
                continue  # i rigagnoli senza nome riempirebbero la carta
            d.line([px(g["lat"], g["lon"]) for g in x["geometry"]], fill=(66, 128, 204), width=round(((3 if lato > 100 else 4) if grosso else 3) * SP), joint="curve")
            fiumi += 1
    dentro = lambda la, lo: s < la < n and o < lo < e
    paesi, cime = [], []
    for x in el:
        if x.get("type") != "node" or not dentro(x["lat"], x["lon"]):
            continue
        t = x.get("tags", {})
        fx, fy = (x["lon"] - o) / (e - o), (n - x["lat"]) / (n - s)
        if t.get("place") in ("city", "town", "village", "hamlet") and t.get("name"):
            pop = 0
            try:
                pop = int(str(t.get("population", "0")).replace(" ", ""))
            except ValueError:
                pass
            paesi.append({"n": t["name"], "x": round(fx, 4), "y": round(fy, 4), "c": {"city": 1, "town": 1 if lato <= 100 else 0, "village": 0}.get(t["place"], -1), "p": pop})
        elif t.get("natural") == "peak":
            try:
                cime.append({"n": t["name"], "x": round(fx, 4), "y": round(fy, 4), "q": round(float(str(t["ele"]).replace(",", ".").split()[0]))})
            except ValueError:
                pass
    def sfoltisci(v, chiave, dmin, massimo):
        scelti = []
        for p in sorted(v, key=chiave, reverse=True):
            if all(math.hypot(p["x"] - q["x"], p["y"] - q["y"]) > dmin for q in scelti) and 0.04 < p["x"] < 0.96 and 0.04 < p["y"] < 0.96:
                scelti.append(p)
            if len(scelti) >= massimo:
                break
        return scelti
    if larga:
        paesi, fiumi, nomi_fiumi = sfoltisci(paesi_ne, lambda p: p["p"], 0.075, 22), fiumi_ne, nomi_ne
    else:
        paesi = sfoltisci(paesi, lambda p: (p["c"], p["p"]), 0.13, 16)
        nomi_fiumi = fiumi_con_nome(el, s, n, o, e, 5 if lato > 100 else (4 if lato > 30 else 3))
    cime = sfoltisci(cime, lambda p: p["q"], 0.16, 7)
    os.makedirs(os.path.join(QUI, "base" + SUF), exist_ok=True)
    img.save(os.path.join(QUI, "base" + SUF, f"base_{lato}_hd.jpg"), quality=80, optimize=True, progressive=True)
    img = img.resize((NOUT, NOUT), Image.LANCZOS)
    img.save(os.path.join(QUI, "base" + SUF, f"base_{lato}.jpg"), quality=82, optimize=True)
    k = NB // NDEM
    zd = z.reshape(NDEM, k, NDEM, k).mean(axis=(1, 3))
    zc = float(z[NB // 2 - 3:NB // 2 + 3, NB // 2 - 3:NB // 2 + 3].mean())
    # rugosita' del suolo per l'atlante del vento (media dei logaritmi su ogni cella del rilievo)
    Z0 = np.full(256, 0.1, np.float32)
    for c, v in {10: 0.8, 20: 0.15, 30: 0.03, 40: 0.06, 50: 0.7, 60: 0.01, 70: 0.005, 80: 0.0003, 90: 0.05, 100: 0.03}.items():
        Z0[c] = v
    rug = np.exp(np.log(Z0[cov]).reshape(NDEM, k, NDEM, k).mean(axis=(1, 3)))
    np.save(os.path.join(QUI, "base" + SUF, f"rug_{lato}.npy"), rug.astype(np.float16))
    json.dump({"n": NDEM, "dem": base64.b64encode(np.clip(zd, 0, 65535).astype("<u2").tobytes()).decode(),
               "zmin": round(float(z.min())), "zmax": round(float(z.max())), "quota_dem_centro": round(zc),
               "bosco_pct": round(float((cov == 10).mean()) * 100), "paesi": paesi, "cime": cime, "fiumi": fiumi, "nomi_fiumi": nomi_fiumi, "lato_km": lato,
               "osm_errori": list(ERRORI)},
              open(os.path.join(QUI, "base" + SUF, f"base_{lato}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"base {lato} km: quote {z.min():.0f}-{z.max():.0f} m, centro {zc:.0f} m, fiumi {fiumi}, paesi {len(paesi)}, cime {len(cime)}")


def main():
    lat, lon, quota = casa()
    for lato in LATI:
        if SOLO and lato not in SOLO:
            continue
        ERRORI.clear()
        try:
            carta(lat, lon, quota, lato)
        except Exception as ex:  # una carta che non riesce non deve fermare le altre
            print(f"base {lato} km: NON RIUSCITA, {type(ex).__name__}: {ex}")


if __name__ == "__main__":
    main()
