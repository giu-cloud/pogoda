"""Radar meteo per le pagine della Polonia: scarica il composito CMAX dell'IMGW (riflettivita' in dBZ, 1 km, ogni 5 minuti,
ODIM HDF5, proiezione azimutale equidistante), lo porta sul riquadro di ogni carta (1200 e 500 km, centrate sulla casa) e
scrive piccole immagini PNG trasparenti. Le coordinate della casa vengono dai Secrets e non finiscono nei file.

Uscita (cartella passata come primo argomento): <sito>_<lato>_<AAAAMMGGhhmm>.png per gli ultimi 12 passi da 10 minuti
(due ore) e index.json con gli orari. Quella cartella viene poi pubblicata su un ramo "radar" che si riscrive ogni volta.

Fonte dati: IMGW-PIB (Instytut Meteorologii i Gospodarki Wodnej), dati pubblici; qui elaborati (riproiettati, colorati)."""
import concurrent.futures as cf, datetime as dt, io, json, math, os, re, sys, urllib.parse, urllib.request

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import SITI  # noqa: E402
from mappa.geo import riquadro  # noqa: E402

P = "Oper/Polrad/Produkty/HVD/HVD_COMPO_CMAX_250.comp.cmax"
B = "https://danepubliczne.imgw.pl"
UA = {"User-Agent": "Mozilla/5.0 (pogoda radar; contatto: deposito giu-cloud/pogoda)"}
PASSI = 12          # immagini per carta
SALTO = 2           # un'immagine ogni 2 file della fonte = 10 minuti
LATI = {1200: 600, 500: 500}  # lato della carta (km) -> pixel dell'immagine
R = 6370997.0       # sfera della proiezione (+ellps=sphere di PROJ)

# dBZ -> colore: azzurro per la pioggia/neve debole, blu per la moderata, verde-giallo-rosso per la forte
STOP = [(5, (150, 205, 255, 95)), (12, (105, 170, 250, 150)), (20, (60, 125, 240, 190)), (27, (25, 80, 215, 215)),
        (33, (20, 60, 185, 230)), (38, (30, 165, 130, 235)), (43, (150, 205, 60, 240)), (48, (250, 215, 40, 245)),
        (53, (245, 135, 30, 250)), (58, (225, 45, 45, 255)), (65, (205, 40, 165, 255))]
SOGLIA, PASSO_DBZ = 5.0, 2.5


def prendi(url, dati=None, tentativi=3):
    ultimo = None
    for _ in range(tentativi):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=dati, headers=UA), timeout=60) as x:
                return x.read()
        except Exception as ex:
            ultimo = ex
    raise ultimo


def aeqd(lat, lon, lat0, lon0):
    """Proiezione azimutale equidistante su sfera: ritorna (x, y) in metri dal centro."""
    la, lo, la0, lo0 = map(np.radians, (lat, lon, lat0, lon0))
    dl = lo - lo0
    cosc = np.clip(np.sin(la0) * np.sin(la) + np.cos(la0) * np.cos(la) * np.cos(dl), -1, 1)
    c = np.arccos(cosc)
    k = np.where(c < 1e-9, 1.0, c / np.maximum(np.sin(c), 1e-12))
    return R * k * np.cos(la) * np.sin(dl), R * k * (np.cos(la0) * np.sin(la) - np.sin(la0) * np.cos(la) * np.cos(dl))


def leggi(dati):
    """-> (matrice dBZ float32 con NaN dove non c'e' eco, geometria)"""
    import h5py
    f = h5py.File(io.BytesIO(dati))
    q = f["dataset1/what"].attrs
    raw = f["dataset1/data1/data"][()]
    w = f["where"].attrs
    proj = w["projdef"].decode() if isinstance(w["projdef"], bytes) else str(w["projdef"])
    lon0 = float(re.search(r"lon_0=([-\d.]+)", proj).group(1))
    lat0 = float(re.search(r"lat_0=([-\d.]+)", proj).group(1))
    dbz = raw.astype(np.float32) * float(q["gain"]) + float(q["offset"])
    dbz[(raw == int(q["nodata"])) | (raw == int(q["undetect"]))] = np.nan
    # la griglia e' centrata sull'origine della proiezione (gli angoli dichiarati danno +-446,6 e +-452,3 pixel invece di +-450:
    # differenza di ellissoide, 3 km al bordo, trascurabile)
    ny, nx = raw.shape
    geo = dict(lat0=lat0, lon0=lon0, x0=-nx / 2 * float(w["xscale"]), y0=ny / 2 * float(w["yscale"]),
               dx=float(w["xscale"]), dy=float(w["yscale"]))
    return dbz, geo


def riproietta(dbz, geo, bbox, pix, sovra):
    """Campiona la griglia radar sui pixel (pix x pix) del riquadro. Con sovra=2 campiona al doppio e tiene il massimo."""
    s, n, o, e = bbox
    m = pix * sovra
    lat = n - (np.arange(m) + 0.5) / m * (n - s)
    lon = o + (np.arange(m) + 0.5) / m * (e - o)
    LON, LAT = np.meshgrid(lon, lat)
    x, y = aeqd(LAT, LON, geo["lat0"], geo["lon0"])
    col = np.floor((x - geo["x0"]) / geo["dx"]).astype(int)
    riga = np.floor((geo["y0"] - y) / geo["dy"]).astype(int)
    dentro = (col >= 0) & (col < dbz.shape[1]) & (riga >= 0) & (riga < dbz.shape[0])
    out = np.full((m, m), np.nan, np.float32)
    out[dentro] = dbz[riga[dentro], col[dentro]]
    if sovra > 1:
        blocchi = out.reshape(pix, sovra, pix, sovra)
        with np.errstate(all="ignore"):
            out = np.fmax.reduce(np.fmax.reduce(blocchi, axis=3), axis=1)
    return out


def png(dbz):
    """Immagine a palette con trasparenza: 0 = niente eco; poi un livello ogni 2,5 dBZ."""
    nlv = int((STOP[-1][0] - SOGLIA) / PASSO_DBZ) + 1
    liv = np.zeros(dbz.shape, np.uint8)
    ok = np.isfinite(dbz) & (dbz >= SOGLIA)
    liv[ok] = np.clip(np.floor((dbz[ok] - SOGLIA) / PASSO_DBZ) + 1, 1, nlv).astype(np.uint8)
    xs = [a for a, _ in STOP]
    pal, tr = [0, 0, 0], [0]
    for i in range(1, nlv + 1):
        v = SOGLIA + (i - 0.5) * PASSO_DBZ
        c = [int(round(np.interp(v, xs, [t[1][k] for t in STOP]))) for k in range(4)]
        pal += c[:3]
        tr.append(c[3])
    im = Image.fromarray(liv, "P")
    im.putpalette(pal + [0] * (768 - len(pal)))
    b = io.BytesIO()
    im.save(b, "PNG", transparency=bytes(tr))
    return b.getvalue(), float(ok.mean())


def siti():
    for k, c in SITI.items():
        pre = c["prefisso"]
        try:
            lat, lon = float(os.environ[pre + "_LAT"].replace(",", ".")), float(os.environ[pre + "_LON"].replace(",", "."))
        except (KeyError, ValueError):
            print(f"sito {k}: mancano i Secrets, salto")
            continue
        yield k, lat, lon


def main(uscita, locale=None):
    os.makedirs(uscita, exist_ok=True)
    if locale:  # prova con un file gia' scaricato
        elenco = [(os.path.basename(locale)[:12], open(locale, "rb").read())]
    else:
        pagina = prendi(B + "/en/datastore/getFilesList", urllib.parse.urlencode({"path": P}).encode()).decode()
        nomi = sorted(set(re.findall(r"(\d{16}dBZ\.cmax\.h5)", pagina)))
        if not nomi:
            raise SystemExit("elenco radar vuoto")
        scelti = nomi[::-1][::SALTO][:PASSI][::-1]
        print("ultimo file della fonte:", nomi[-1], "- file scelti:", len(scelti))
        def scarica(nome):
            try:
                return nome, prendi(f"{B}/datastore/getfiledown/{P}/{nome}")
            except Exception as ex:
                print("non scaricato", nome, type(ex).__name__)
                return nome, None
        with cf.ThreadPoolExecutor(6) as ex:
            elenco = [(n[:12], d) for n, d in ex.map(scarica, scelti) if d]
    istanti, per_sito = [], {}
    for sigla, dati in elenco:
        try:
            dbz, geo = leggi(dati)
        except Exception as ex:
            print("file non leggibile", sigla, type(ex).__name__, ex)
            continue
        if not istanti:
            print("geometria radar:", {k: round(v, 1) for k, v in geo.items()})
        istanti.append(sigla)
        for k, lat, lon in siti():
            for lato, pix in LATI.items():
                im, frazione = png(riproietta(dbz, geo, riquadro(lat, lon, lato), pix, 2 if lato > 600 else 1))
                open(os.path.join(uscita, f"{k}_{lato}_{sigla}.png"), "wb").write(im)
                per_sito.setdefault((k, lato), []).append(round(frazione, 3))
    if not istanti:
        raise SystemExit("nessun fotogramma radar valido")
    t = [dt.datetime.strptime(s, "%Y%m%d%H%M").replace(tzinfo=dt.timezone.utc).isoformat().replace("+00:00", "Z") for s in istanti]
    # un pacco solo per carta con tutte le ore in fila: la pagina lo scarica quando si preme play (una richiesta invece di dodici)
    pacchi = {}
    for (k, lato) in per_sito:
        parti = [open(os.path.join(uscita, f"{k}_{lato}_{s}.png"), "rb").read() for s in istanti]
        open(os.path.join(uscita, f"{k}_{lato}_{istanti[-1]}.bin"), "wb").write(b"".join(parti))
        pacchi[f"{k}_{lato}"] = [len(x) for x in parti]
    json.dump({"generato": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"), "t": t, "sigle": istanti, "pacchi": pacchi,
               "passo_min": 10 if not locale else 5, "fonte": "IMGW-PIB",
               "nota": "Dati IMGW-PIB (Instytut Meteorologii i Gospodarki Wodnej), riproiettati e colorati"},
              open(os.path.join(uscita, "index.json"), "w"), separators=(",", ":"))
    print("fotogrammi:", len(istanti), "da", t[0], "a", t[-1])
    for ch, v in sorted(per_sito.items()):
        print(f"  sito {ch[0]} carta {ch[1]} km: quota di pixel con eco per fotogramma {v}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
