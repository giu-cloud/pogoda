"""I dati della pagina di Phoenician Forecast: ogni modello su una griglia regolare, tagliato in pezzetti (64 x 64 celle x 12
istanti) che la pagina scarica solo dove e quando servono.

  python3 phoenician/dati.py CARTELLA        (CARTELLA = quello che c'era gia': i modelli senza corsa nuova non si rifanno)

Modelli: Kothon 333 m, Phoenician 1 km e 3 km (release "prove-grib" di Phoenician-Meteo/shift-wrf), ECMWF IFS 0,1 gradi fino a
144 ore e 0,25 dopo, ICON-2I 2,2 km, onde ECMWF. Per ogni istante vale la corsa piu' recente che lo copre (Kothon e 1 km).
Temporali: una stima (livelli 0-3) dalle grandezze dei modelli, con soglie nostre NON tarate su misure (vedi temporali_*).

Formato di un pezzo (gzip): per ogni variabile, per ogni istante, righe da sud a nord; differenze lungo la riga (la prima cella
di ogni riga rispetto alla prima della riga sotto). Gruppo "v": un byte per valore. Altri gruppi: due byte, prima tutti i bassi."""
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

import numpy as np

ZONA = os.environ.get("ZONA", "")   # "" = sud Italia (la pagina di sempre); "ligure" = Mar Ligure, Elba e Corsica del nord
# ogni altra ZONA e' un'area della fabbrica: riquadro, release e maglie si ricavano dalla sua scheda (zone.py)
import zone
Z = zone.zona(ZONA) if ZONA not in ("", "ligure", "italia") else None
BOX = tuple(Z["box"]) if Z else {"ligure": (41.5, 45.3, 7.0, 12.9), "italia": (35.0, 47.2, 6.0, 19.2)}.get(ZONA, (35.0, 41.9, 7.7, 19.1))  # sud, nord, ovest, est: di serie da Lampedusa a Gaeta e Bari
NODI = 1.943844
TS, TC = 64, 12
UA = {"User-Agent": "Mozilla/5.0 (meteo; uso personale)"}
MAX_ORE = 24 * 8 + 6
MANCA = -32768
RIF, REL = "Phoenician-Meteo/shift-wrf", Z["release"] if Z else {"ligure": "alto-tirreno"}.get(ZONA, "prove-grib")


def http(u, testa=None, prove=4, t=120):
    for k in range(prove):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={**UA, **(testa or {})}), timeout=t).read()
        except Exception as e:
            err = e
            if getattr(e, "code", 0) == 404:
                break
            time.sleep(2 + 4 * k)
    raise IOError(f"{u}: {err}")


def messaggi(dati, box=None):
    """(chiavi, lat crescente, lon crescente, valori da sud a nord) di ogni messaggio GRIB, ritagliato sul riquadro."""
    import eccodes as ec
    pos = 0
    while True:
        i = dati.find(b"GRIB", pos)
        if i < 0:
            return
        h = ec.codes_new_from_message(dati[i:])
        g = lambda k: ec.codes_get(h, k)
        n = int(g("totalLength"))
        ni, nj = g("Ni"), g("Nj")
        la1, la2 = g("latitudeOfFirstGridPointInDegrees"), g("latitudeOfLastGridPointInDegrees")
        lo1, di = g("longitudeOfFirstGridPointInDegrees"), g("iDirectionIncrementInDegrees")
        ec.codes_set(h, "missingValue", 1e20)
        v = ec.codes_get_values(h).reshape(nj, ni)
        v = np.where(v > 9e19, np.nan, v).astype(np.float32)
        lat = np.linspace(la1, la2, nj)
        lon = (lo1 + np.arange(ni) * di + 180) % 360 - 180
        o = np.argsort(lon, kind="stable")
        lon, v = lon[o], v[:, o]
        if lat[0] > lat[-1]:
            lat, v = lat[::-1], v[::-1]
        if box:
            j = np.where((lat >= box[0] - 1e-6) & (lat <= box[1] + 1e-6))[0]
            k = np.where((lon >= box[2] - 1e-6) & (lon <= box[3] + 1e-6))[0]
            lat, lon, v = lat[j], lon[k], v[j][:, k]
        rif = dt.datetime.strptime(f"{g('dataDate')}{g('dataTime'):04d}", "%Y%m%d%H%M")
        validi = dt.datetime.strptime(f"{g('validityDate')}{g('validityTime'):04d}", "%Y%m%d%H%M")
        yield dict(cat=g("parameterCategory") if g("edition") == 2 else None, num=g("parameterNumber") if g("edition") == 2 else None,
                   nome=g("shortName"), rif=rif, t=validi, minuti=g("forecastTime") if g("edition") == 2 else None,
                   unita=g("indicatorOfUnitOfTimeRange") if g("edition") == 2 else None), lat, lon, v
        ec.codes_release(h)
        pos = i + max(n, 4)


# ---------------------------------------------------------------- scrittura
def pezzo(a, byte):
    """a: (variabili, istanti, righe, colonne) interi -> gzip delle differenze."""
    d = a.astype(np.int64).copy()
    d[..., 1:] = np.diff(a.astype(np.int64), axis=-1)
    d[..., 1:, 0] = np.diff(a[..., 0].astype(np.int64), axis=-1)
    if byte == 1:
        b = (d % 256).astype(np.uint8).tobytes()
    else:
        w = (d % 65536).astype(np.uint16).ravel()
        b = (w & 255).astype(np.uint8).tobytes() + (w >> 8).astype(np.uint8).tobytes()
    return gzip.compress(b, 9, mtime=0)


def scrivi(cart, chiave, corsa, lat, lon, tempi, gruppi, nome, radi=False, **extra):
    """gruppi: {"v": {"u":..,"v":..,"g":..}, "a": {...}} con (istanti, righe, colonne). Restituisce la voce dell'indice."""
    base = os.path.join(cart, chiave)
    # la corsa di prima resta fino alla prossima: per qualche minuto c'e' chi legge ancora l'indice vecchio (memoria di GitHub, pagine gia' aperte)
    # si tiene quella che l'indice nomina adesso: se la scrittura si ferma, l'indice resta su una cartella che c'e' (2/1/2027)
    try:
        in_uso = json.load(open(os.path.join(cart, "indice.json")))["modelli"][chiave]["corsa"]
    except (OSError, ValueError, KeyError):
        in_uso = None
    for d in (os.listdir(base) if os.path.isdir(base) else []):
        if d != in_uso or d == corsa:
            shutil.rmtree(os.path.join(base, d), ignore_errors=True)
    dest = os.path.join(base, corsa)
    livelli, peso = [], 0
    for lev in ([0, 1] if radi else [0]):
        f = 3 if lev else 1
        nj, ni = len(lat) // f, len(lon) // f
        la = lat[:nj * f].reshape(nj, f).mean(1)
        lo = lon[:ni * f].reshape(ni, f).mean(1)
        livelli.append(dict(nj=nj, ni=ni, lat0=round(float(la[0]), 5), lon0=round(float(lo[0]), 5),
                            dlat=float(la[-1] - la[0]) / (nj - 1), dlon=float(lo[-1] - lo[0]) / (ni - 1)))
        for g, vv in gruppi.items():
            os.makedirs(os.path.join(dest, g), exist_ok=True)
            strati = []
            for k, x in vv.items():
                if f > 1:
                    b = x[:, :nj * f, :ni * f].reshape(len(x), nj, f, ni, f)
                    x = b.max(axis=(2, 4)) if k in ("g", "tmp", "pio") else np.nanmean(b, axis=(2, 4))
                strati.append(quant(k, x))
            A = np.stack(strati)
            for tj in range(0, nj, TS):
                for ti in range(0, ni, TS):
                    for tc in range(0, len(tempi), TC):
                        z = pezzo(A[:, tc:tc + TC, tj:tj + TS, ti:ti + TS], 1 if g == "v" else 2)
                        peso += len(z)
                        open(os.path.join(dest, g, f"{lev}_{tj // TS}_{ti // TS}_{tc // TC}.bin"), "wb").write(z)
    print(f"{nome}: corsa {corsa}, {len(tempi)} istanti da {tempi[0]} a {tempi[-1]}, {len(lat)}x{len(lon)} celle, {peso / 1e6:.1f} MB", flush=True)
    return dict(nome=nome, corsa=corsa, t=[int((x - dt.datetime(1970, 1, 1)).total_seconds() // 60) for x in tempi],
                gruppi={g: list(v) for g, v in gruppi.items()}, livelli=livelli, ts=TS, tc=TC,
                box=[round(float(lat[0]), 4), round(float(lat[-1]), 4), round(float(lon[0]), 4), round(float(lon[-1]), 4)],
                **({"tmpx": riepilogo(lat, lon, gruppi["a"]["tmp"])} if "tmp" in gruppi.get("a", {}) else {}),
                **({"nevx": riepilogo(lat, lon, np.nan_to_num(gruppi["a"]["nev"]) >= .2)} if "nev" in gruppi.get("a", {}) else {}), **extra)


SCALE = dict(pre=(10, 1000), tem=(10, 0), pio=(20, 0), nev=(20, 0), nub=(1, 0), cape=(1, 0), tmp=(1, 0), hs=(100, 0), dir=(1, 0), per=(10, 0),
             pic=(5, 0), hx=(20, 0), hw=(20, 0), dw=(.2, 0), pw=(4, 0), h1=(20, 0), d1=(.2, 0), p1=(4, 0), h2=(20, 0), d2=(.2, 0), p2=(4, 0))


def quant(k, x):
    if k in "uv" and len(k) == 1:   # mezzi nodi con segno
        return np.clip(np.round(np.nan_to_num(x) * NODI * 2), -127, 127).astype(np.int16)
    if k == "g":
        return np.clip(np.round(np.nan_to_num(x) * NODI * 2), 0, 254).astype(np.int16)
    s, o = SCALE[k]
    return np.where(np.isfinite(x), np.clip(np.round((np.nan_to_num(x) - o) * s), -32000, 32000), MANCA).astype(np.int32)


# ---------------------------------------------------------------- temporali (stima, soglie nostre non tarate)
def riepilogo(la, lo, z):
    """per ogni istante il livello piu' alto dentro l'area del sito (Sicilia o Mar Ligure): la carta dice quando sono i prossimi"""
    s, n, o, e = Z["riquadro"] if Z else {"ligure": (42.2, 44.75, 7.5, 12.4)}.get(ZONA, (36.4, 38.95, 11.7, 15.9))
    la, lo = np.asarray(la), np.asarray(lo)
    q = z[:, (la >= s) & (la <= n)][:, :, (lo >= o) & (lo <= e)]
    q = np.where(np.isfinite(q), q, -1)   # un'ora senza dato vale -1: con nan la riga sotto si fermava (2/1/2027)
    return [max(-1, int(x)) for x in q.max(axis=(1, 2))]   # -1 = a quell'ora il dato non c'e'


def temporali_ecmwf(cape, pio):
    """cape J/kg, pio mm/h media del passo. 1 = possibili, 2 = temporali, 3 = forti."""
    c = np.maximum(cape, np.concatenate([cape[:1], cape[:-1]]))
    z = np.zeros(c.shape, np.int16)
    z[(c >= 300) & (pio >= 0.3)] = 1
    z[(c >= 600) & (pio >= 1.0)] = 2
    z[(c >= 1200) & (pio >= 3.0)] = 3
    return z


def temporali_icon(lpi, pio, raf):
    """lpi = indice di fulmini di ICON-2I (J/kg), pio mm/h, raf m/s; si guarda il massimo entro circa 10 km, perche' un modello
    di questo tipo mette la cella giusta spesso nel posto sbagliato di qualche chilometro."""
    from scipy.ndimage import maximum_filter
    z = np.zeros(lpi.shape, np.int16)
    for t in range(len(lpi)):
        l, p, r = (maximum_filter(np.nan_to_num(x[t]), 9) for x in (lpi, pio, raf))
        z[t][l >= 0.5] = 1
        z[t][l >= 3] = 2
        z[t][(l >= 15) & (p >= 10)] = 3
        z[t][(l >= 3) & (r * NODI >= 40)] = 3
    return z


# ---------------------------------------------------------------- pioggia, neve, nubi e temporali del modello nostro (1/1/2027)
# Dai file meteo_phoenician_*.grb2 (shift-wrf, strumenti/meteo_grib.py), stessa griglia del vento, ore intere, "nell'ora che finisce".
METEO = {(1, 8): "pr", (1, 15): "neve", (1, 75): "graupel", (6, 1): "nubi", (16, 5): "dbz", (2, 9): "su"}


def temporali_nostri(dbz, su_, raf):
    """dbz = riflettivita' massima nella colonna e nell'ora, su_ = vento verso l'alto piu' forte nell'ora (m/s), raf m/s. Soglie nostre
    NON tarate su misure. Come per ICON si guarda il massimo entro circa 10 km."""
    from scipy.ndimage import maximum_filter
    yy, xx = np.ogrid[-4:5, -4:5]
    disco = yy * yy + xx * xx <= 18   # tondo, non quadrato: le celle sulla carta non diventano piastrelle
    d, w, r = (maximum_filter(np.nan_to_num(x), footprint=disco) for x in (dbz, su_, raf))
    z = np.zeros(d.shape, np.int16)
    z[(d >= 40) & (w >= 5)] = 1
    z[(d >= 45) & (w >= 8)] = 2
    z[((d >= 52) & (w >= 12)) | ((z >= 2) & (r * NODI >= 40))] = 3
    return z


def meteo_nostri(T, met, forma, raffica):
    """i campi di pagina agli istanti T; {} se i dati del modello non coprono la maggior parte della previsione (allora restano ICON ed ECMWF)"""
    vuoto = np.full(forma, np.nan, np.float32)
    ora_ = lambda t: t if t.minute == 0 else t.replace(minute=0) + dt.timedelta(hours=1)
    def S(nome):
        return np.stack([met.get(ora_(t), {}).get(nome, vuoto) for t in T])
    def c_e(nome):
        a = met
        return sum(nome in a.get(ora_(t), {}) and a[ora_(t)][nome].shape == forma for t in T) > .6 * len(T)
    for h in met.values():
        for k in [k for k, x in h.items() if x.shape != forma]:
            del h[k]
    out = {}
    if c_e("pr"):
        out["pio"] = S("pr")
    if c_e("nubi"):
        out["nub"] = S("nubi")
    if c_e("neve"):
        n = S("neve"); g = np.nan_to_num(S("graupel"))
        out["nev"] = np.maximum(n - 0.6 * np.minimum(g, n), 0)   # cm nell'ora: 1 cm per mm d'acqua, la neve tonda 0,4
    if c_e("dbz") and c_e("su"):
        d, w = S("dbz"), S("su")
        z = np.stack([temporali_nostri(d[i], w[i], raffica[i]) for i in range(len(T))]).astype(np.float32)
        z[~np.isfinite(d).any(axis=(1, 2))] = np.nan
        out["tmp"] = z
    return out


# ---------------------------------------------------------------- ECMWF
EC = "https://data.ecmwf.int/forecasts"


def ec_url(c, ris, passo, est, onde=False):
    if onde:
        return f"{EC}/{c:%Y%m%d}/{c:%H}z/ifs/0p25/wave/{c:%Y%m%d%H}0000-{passo}h-wave-fc.{est}"
    return f"{EC}/{c:%Y%m%d}/{c:%H}z/ifs/{ris}/oper/{c:%Y%m%d%H}0000-{passo}h-oper-fc{'-sfc' if ris == '0p1' else ''}.{est}"


def corsa_ec(onde=False):
    ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    c = ora.replace(hour=ora.hour // 12 * 12, minute=0, second=0, microsecond=0)
    for _ in range(6):
        try:
            ok = [("0p25", 168)] if onde else [("0p1", 144), ("0p25", 192)]
            if all(len(http(ec_url(c, r, p, "index", onde), prove=1, t=30)) > 100 for r, p in ok):
                return c
        except Exception:
            pass
        c -= dt.timedelta(hours=12)
    raise IOError("nessuna corsa ECMWF")


def scarica_ec(c, passi, voluti, onde=False):
    """{passo: {nome: (lat, lon, campo)}}"""
    lavori = []
    with cf.ThreadPoolExecutor(8) as ex:
        ind = list(ex.map(lambda q: (q, http(ec_url(c, q[0], q[1], "index", onde)).decode()), passi))
    for (ris, p), testo in ind:
        for r in testo.splitlines():
            r = json.loads(r)
            if r.get("param") in voluti and (onde or r.get("levtype") == "sfc"):
                lavori.append((ris, p, r["param"], int(r["_offset"]), int(r["_length"])))
    fuori = {}

    def uno(w):
        ris, p, par, a, n = w
        d = http(ec_url(c, ris, p, "grib2", onde), {"Range": f"bytes={a}-{a + n - 1}"})
        m, lat, lon, v = next(messaggi(d, (BOX[0] - .3, BOX[1] + .3, BOX[2] - .3, BOX[3] + .3)))
        return p, par, (lat, lon, v)
    with cf.ThreadPoolExecutor(8) as ex:
        for p, par, x in ex.map(uno, lavori):
            fuori.setdefault(p, {})[par] = x
    return fuori


def su(lat, lon, v, LA, LO):
    fj = np.clip((LA - lat[0]) / (lat[1] - lat[0]), 0, len(lat) - 1.001)
    fi = np.clip((LO - lon[0]) / (lon[1] - lon[0]), 0, len(lon) - 1.001)
    j, i = fj.astype(int), fi.astype(int)
    b, a = (fj - j)[:, None], (fi - i)[None, :]
    return ((1 - b) * (1 - a) * v[j][:, i] + (1 - b) * a * v[j][:, i + 1] + b * (1 - a) * v[j + 1][:, i] + b * a * v[j + 1][:, i + 1])


def ecmwf(cart, prima):
    c = corsa_ec()
    cid = f"{c:%Y%m%d_%H}"
    if prima and prima["corsa"] == cid:
        return prima
    passi = [("0p1", p) for p in range(0, 145, 3)] + [("0p25", p) for p in range(150, MAX_ORE + 1, 6)]
    d = scarica_ec(c, passi, {"10u", "10v", "10fg", "10fg3", "msl", "2t", "tp", "tcc", "mucape"})
    lat = np.round(np.arange(BOX[0], BOX[1] + .001, .1), 3)
    lon = np.round(np.arange(BOX[2], BOX[3] + .001, .1), 3)
    ps = [p for _, p in passi]

    def serie(*nomi):
        fu = []
        for p in ps:
            x = next((d[p][n] for n in nomi if n in d[p]), None)
            fu.append(np.full((len(lat), len(lon)), np.nan) if x is None else su(*x, lat, lon))
        return np.stack(fu)
    u, v, g, msl, t2, tp, cc, cape = (serie(*n) for n in (("10u",), ("10v",), ("10fg", "10fg3"), ("msl",), ("2t",), ("tp",), ("tcc",), ("mucape",)))
    g[0] = np.where(np.isfinite(g[0]), g[0], g[1])
    g = np.fmax(g, np.hypot(u, v))
    tp = np.nan_to_num(tp) * 1000
    dp = np.diff(np.array(ps, float), prepend=ps[0] - 3)
    pio = np.maximum(np.diff(tp, axis=0, prepend=tp[:1]), 0) / dp[:, None, None]
    pio[0] = pio[1]
    cc = cc * (100 if np.nanmax(cc) <= 1.5 else 1)
    return scrivi(cart, "ecmwf", cid, lat, lon, [c + dt.timedelta(hours=p) for p in ps],
                  {"v": dict(u=u, v=v, g=g), "a": dict(pre=msl / 100, tem=t2 - 273.15, pio=pio, nub=cc, tmp=temporali_ecmwf(np.nan_to_num(cape), pio))},
                  "ECMWF", maglia="9 km")


def onde(cart, prima):
    """Copernicus Marine a 4 km (release «onde» di shift-wrf); se manca o e' vecchia, ECMWF come prima"""
    try:
        return onde_med(cart, prima)
    except Exception as e:
        print("onde Copernicus non disponibili:", type(e).__name__, e, flush=True)
        return onde_ec(cart, prima if prima and "med" not in prima["corsa"] else None)


# gruppo o: tutta l'onda (altezza, direzione, periodo medio, periodo di picco, la piu' alta); m: mare vivo e i due mari lunghi
MED = {"o": dict(hs="VHM0", dir="VMDR", per="VTM10", pic="VTPK", hx="VCMX"),
       "m": dict(hw="VHM0_WW", dw="VMDR_WW", pw="VTM01_WW", h1="VHM0_SW1", d1="VMDR_SW1", p1="VTM01_SW1", h2="VHM0_SW2", d2="VMDR_SW2", p2="VTM01_SW2")}


def onde_med(cart, prima):
    import io
    from scipy.ndimage import distance_transform_edt
    U = f"https://github.com/{RIF}/releases/download/onde/onde_med."
    if Z:   # un'area fuori dal riquadro italiano ha un file suo; se non c'e' ancora, quello di tutti basta solo se la copre
        q = Z["riquadro"]
        if not (q[0] - .7 >= 35 and q[1] + .7 <= 45.3 and q[2] - .95 >= 7 and q[3] + .95 <= 19.1):
            U = f"https://github.com/{RIF}/releases/download/onde/onde_{ZONA}."
    info = json.loads(http(U + "json"))
    ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    fatto = dt.datetime.strptime(info["fatto"], "%Y-%m-%dT%H:%MZ")
    if ora - fatto > dt.timedelta(hours=40):
        raise IOError(f"ferme al {info['fatto']}")
    if prima and prima["corsa"].endswith("med" + info["firma"]):
        return prima
    z = np.load(io.BytesIO(http(U + "npz", t=300)))
    lat, lon = z["lat"], z["lon"]
    jj = np.where((lat >= BOX[0] - .05) & (lat <= BOX[1] + .05))[0]; ii = np.where((lon >= BOX[2] - .05) & (lon <= BOX[3] + .05))[0]
    T = [dt.datetime(1970, 1, 1) + dt.timedelta(minutes=int(m)) for m in z["t"]]
    # ogni ora per due giorni, poi ogni tre: il file resta leggero anche sul telefono
    k = [q for q, t in enumerate(T) if t <= ora + dt.timedelta(hours=MAX_ORE) and (t <= ora + dt.timedelta(hours=48) or t.hour % 3 == 0)]
    taglio = np.ix_(k, jj, ii)
    mare = (z["VHM0"][taglio] != MANCA).any(0)
    a, b = distance_transform_edt(~mare, return_indices=True)[1]     # vicino a terra vale il punto di mare piu' vicino
    def campo(v):
        x = z[v][taglio].astype(np.float32)
        x[x == MANCA] = np.nan
        return x[:, a, b] / (1 if v.startswith("VMDR") else 10 if v.startswith("VT") else 100)
    corsa = f"{fatto:%Y%m%d_%H}_med{info['firma']}"
    return scrivi(cart, "onde", corsa, lat[jj], lon[ii], [T[q] for q in k], {g: {n: campo(v) for n, v in q.items()} for g, q in MED.items()},
                  "Onde Copernicus", maglia="4 km")


def onde_ec(cart, prima):
    from scipy.ndimage import distance_transform_edt
    c = corsa_ec(True)
    cid = f"{c:%Y%m%d_%H}"
    if prima and prima["corsa"] == cid:
        return prima
    ps = list(range(0, 145, 3)) + list(range(150, MAX_ORE + 1, 6))
    d = scarica_ec(c, [("0p25", p) for p in ps], {"swh", "mwd", "mwp"}, True)
    lat = np.round(np.arange(BOX[0], BOX[1] + .001, .125), 4)
    lon = np.round(np.arange(BOX[2], BOX[3] + .001, .125), 4)
    H, D, P = [], [], []
    for p in ps:
        la, lo, h = d[p]["swh"]
        nan = ~np.isfinite(h)
        jj, ii = distance_transform_edt(nan, return_indices=True)[1]   # vicino a terra vale il punto di mare piu' vicino
        pieno = lambda x: x[jj, ii]
        dr = np.radians(pieno(d[p]["mwd"][2]))
        s, k = su(la, lo, np.sin(dr), lat, lon), su(la, lo, np.cos(dr), lat, lon)
        H.append(su(la, lo, pieno(h), lat, lon)); P.append(su(la, lo, pieno(d[p]["mwp"][2]), lat, lon))
        D.append(np.degrees(np.arctan2(s, k)) % 360)
    return scrivi(cart, "onde", cid, lat, lon, [c + dt.timedelta(hours=p) for p in ps],
                  {"o": dict(hs=np.stack(H), dir=np.stack(D), per=np.stack(P))}, "Onde ECMWF", maglia="25 km")


# ---------------------------------------------------------------- ICON-2I
IC = "https://meteohub.agenziaitaliameteo.it/nwp/ICON-2I_SURFACE_PRESSURE_LEVELS"
IC_FILE = dict(U_10M="heightAboveGround-10", V_10M="heightAboveGround-10", VMAX_10M="heightAboveGround-10", PMSL="meanSea-0",
               T_2M="heightAboveGround-2", TOT_PREC="surface-0", CLCT="surface-0", LPI="surface-0")


def icon(cart, prima):
    ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    c = ora.replace(hour=ora.hour // 12 * 12, minute=0, second=0, microsecond=0)
    u = lambda c, v: f"{IC}/{c:%Y%m%d%H}/{v}/ICON_2I_SURFACE_PRESSURE_LEVELS_{c:%Y%m%d%H}_{IC_FILE[v]}.grib"

    def pronta(c):
        try:
            for v in IC_FILE:
                r = urllib.request.urlopen(urllib.request.Request(u(c, v), headers=UA, method="HEAD"), timeout=30)
                if r.status != 200 or int(r.headers.get("Content-Length", 1e9)) < 1e5:
                    return False
            return True
        except Exception:
            return False
    for _ in range(6):
        if pronta(c):
            break
        c -= dt.timedelta(hours=12)
    else:
        raise IOError("nessuna corsa ICON-2I")
    cid = f"{c:%Y%m%d_%H}"
    if prima and prima["corsa"] == cid:
        return prima

    def var(v):
        fu, la, lo = {}, None, None
        for m, la, lo, x in messaggi(http(u(c, v), t=900), BOX):
            fu[m["t"]] = x
        print("  ICON-2I", v, len(fu), "istanti", flush=True)
        return v, (la, lo, fu)
    with cf.ThreadPoolExecutor(2) as ex:
        d = dict(ex.map(var, IC_FILE))
    lat, lon, U = d["U_10M"]
    if Z and not (len(lat) and len(lon) and lat[0] < Z["riquadro"][0] and lat[-1] > Z["riquadro"][1] and lon[0] < Z["riquadro"][2] and lon[-1] > Z["riquadro"][3]):
        raise IOError("ICON-2I non copre tutta l'area")
    T = sorted(t for t in U if t in d["V_10M"][2] and t.minute == 0)

    def S(v, riempi=0):
        f = d[v][2]
        ult = np.full((len(lat), len(lon)), np.nan, np.float32)
        out = []
        for t in T:
            x = f.get(t)
            out.append(x if x is not None and x.shape == ult.shape else ult)
        return np.stack(out)
    u10, v10, g, p, t2, tp, cc, lpi = (S(v) for v in ("U_10M", "V_10M", "VMAX_10M", "PMSL", "T_2M", "TOT_PREC", "CLCT", "LPI"))
    g = np.fmax(g, np.hypot(u10, v10))
    tp = np.nan_to_num(tp)
    pio = np.maximum(np.diff(tp, axis=0, prepend=tp[:1]), 0)
    cc = cc * (100 if np.nanmax(cc) <= 1.5 else 1)
    return scrivi(cart, "icon", cid, lat, lon, T,
                  {"v": dict(u=u10, v=v10, g=g), "a": dict(pre=p / 100, tem=t2 - 273.15, pio=pio, nub=cc, tmp=temporali_icon(lpi, pio, g))},
                  "ICON-2I", radi=True, maglia="2,2 km")


# ---------------------------------------------------------------- Phoenician e Kothon
NOSTRI = [  # chiave, area dei file, maglia nel nome, nome, minuti fra gli istanti tenuti, pezzi per una corsa intera
    ("ph3", "tirreno-sud-palermo", "3km", "Phoenician 3 km", 60, 6, "3 km"),
    # 28/12: il 1 km largo passa da sicilia-no a sicilia-nord (fino a Stromboli) e poi a sicilia-b (tutta la Sicilia): si leggono tutte
    # 1/1/2027 (Giano): dalla corsa del 2/1 la Sicilia è a 1,2 km (sic-1200). I campi si riportano sulla griglia di sempre, a centesimi di grado (GRIGLIA_SIC):
    # le celle dei comuni (luoghi.json) restano quelle e oggi si cuce con ieri
    ("ph1", "(?:sicilia-(?:no(?:rd)?|b)|sic-1200)", "(?:1km|1p2km)", "Phoenician 1 km", 30, 5, "1 km"),
    ("kot", "palermo-largo", "333m", "Kothon 333 m", 15, 4, "333 m"),
]

GRIGLIA_SIC = (np.round(np.arange(36.54, 38.9501, .01), 2), np.round(np.arange(11.67, 15.8901, .01), 2))

if ZONA == "ligure":
    NOSTRI = [("ph1", "alto-tirreno", "1km", "Phoenician 1 km", 30, 12, "1 km")]


if ZONA == "italia":   # la carta di tutta l'Italia (1/1/2027): solo ICON-2I, ECMWF e onde, i riquadri portano alle aree
    NOSTRI = []

if Z:   # la maglia larga nostra e, se c'e', quella sotto il chilometro
    NOSTRI = [(k, re.escape(ZONA), zone.ris(km), "Phoenician " + zone.etichetta(km), mi, 12, zone.etichetta(km)) for k, km, mi in zip(("ph1", "kot"), Z["maglie"], Z["minuti"])]


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


def cuci(T, da, altro, C, mezza=120):
    """Le giunte fra i pezzi (ogni pezzo parte per conto suo da ECMWF, quindi dove si danno il cambio il vento salta: Giano lo ha visto nel filmato, 30/12).
    All'ora del cambio ci sono tutti e due i valori: la differenza si distribuisce su «mezza» minuti prima e dopo, meta' per parte.
    E' un aggiusto per la carta e le pagine: i due pezzi restano diversi, non si guadagna precisione. C = {nome: (istanti, righe, colonne)}, modificato sul posto."""
    # (i, istante della giunta): di solito il pezzo vecchio arriva fino al primo istante del nuovo; dove finisce la corsa di oggi e continua
    # quella di ieri e' il contrario, i due si toccano nell'ultimo istante di oggi (31/12: sabato alle 5 il salto era rimasto scoperto)
    cambi, perno = [], []
    for i in range(1, len(T)):
        a, b = da[T[i - 1]], da[T[i]]
        if a != b and a in altro.get(T[i], {}):
            cambi.append(i); perno.append((T[i], altro[T[i]][a], None))
        elif a != b and b in altro.get(T[i - 1], {}):
            cambi.append(i); perno.append((T[i - 1], None, altro[T[i - 1]][b]))
    dU = []
    for n, i in enumerate(cambi):   # prima tutte le differenze sui valori di partenza, poi le correzioni
        qui = i if perno[n][2] is None else i - 1
        att = {k: C[k][qui] for k in C}
        prima, dopo = perno[n][1] or att, perno[n][2] or att
        dU.append({k: prima[k] - dopo[k] for k in C if k in prima and k in dopo})
        dU[-1]["s"] = np.hypot(prima["u"], prima["v"]) - np.hypot(dopo["u"], dopo["v"])
    corr = {}
    for n, i in enumerate(cambi):
        t0 = perno[n][0]; m = lambda j, t0=t0: (T[j] - t0).total_seconds() / 60
        for verso in (-1, 1):
            vicino = [abs(m(j)) for j in cambi if (j - i) * verso > 0]
            H = min([mezza] + [x / 2 for x in vicino])
            j = i if verso > 0 else i - 1
            while 0 <= j < len(T) and abs(m(j)) < H and da[T[j]] == da[T[i if verso > 0 else i - 1]]:
                corr.setdefault(j, []).append((verso * .5 * (1 - abs(m(j)) / H), n))
                j += verso
    for j, ww in corr.items():
        s = np.hypot(C["u"][j], C["v"][j])
        for k in C:
            agg = sum(w * dU[n][k] for w, n in ww if k in dU[n])
            C[k][j] = np.where(np.isfinite(agg), C[k][j] + agg, C[k][j])
        # l'intensita' si media come numero: la media dei vettori inventerebbe calme dove i due pezzi hanno direzioni diverse
        s = np.maximum(s + sum(w * dU[n]["s"] for w, n in ww), 0); r = np.hypot(C["u"][j], C["v"][j])
        f = np.where((r > .05) & np.isfinite(s), s / np.maximum(r, .05), 1)
        C["u"][j] *= f; C["v"][j] *= f
    return len(cambi)


def svelti(T, ist, ogni, soglia=1.9):
    """Un istante ogni «ogni» minuti basta quasi sempre; dove il vento cambia in fretta (un fronte) la media fra due istanti fa sparire e ricomparire
    le figure nello stesso posto (Giano, 31/12: «succede qualcosa di strano» alle 14:40). Li' si tiene anche il quarto d'ora: quando la media
    dei due vicini sbaglia piu' di «soglia» nodi in un punto su venti."""
    tieni, piu = [], 0
    for t in T:
        if t.minute % ogni == 0:
            tieni.append(t); continue
        a, b = t - dt.timedelta(minutes=15), t + dt.timedelta(minutes=15)
        if a in ist and b in ist:
            x = [ist[t][z][1] - (ist[a][z][1] + ist[b][z][1]) / 2 for z in ((2, 2), (2, 3)) if ist[a][z][2] == ist[b][z][2] == ist[t][z][2]]
            if len(x) == 2 and np.nanpercentile(np.hypot(*x), 95) * 1.943844 > soglia:
                tieni.append(t); piu += 1
    print("quarti d'ora tenuti:", piu, flush=True)
    return tieni


def nostri(cart, vecchi, tmp):
    try:
        rid = gh("api", f"repos/{RIF}/releases/tags/{REL}", "--jq", ".id").strip()
    except subprocess.CalledProcessError:
        if not Z:
            raise
        print("release", REL, "non c'e' ancora: area nuova, prima della prima previsione", flush=True)
        return {k: v for k, v in vecchi.items() if k in ("ph1", "kot")}
    nomi = gh("api", "--paginate", f"repos/{RIF}/releases/{rid}/assets?per_page=100", "--jq", '.[] | .name + " " + .updated_at').splitlines()
    nomi = dict(x.split(" ") for x in nomi if " " in x)
    fuori = {}
    for k, area, ris, nome, ogni, interi, maglia in NOSTRI:
        try:
            r = re.compile(rf"^phoenician_{area}_(\d{{8}}_\d{{2}})_h(\d+)_inv-no_\ddom_{ris}\.grb2$")
            per = {}
            for n in nomi:
                m = r.match(n)
                if m:
                    per.setdefault(m[1], []).append((int(m[2]), n))
            corse = sorted(per)[-3:]
            usati = [(c, h, n) for c in corse for h, n in sorted(per[c])]
            if not usati:
                raise IOError("nessun file")
            import hashlib
            firma = hashlib.md5("|".join(n + nomi[n] + nomi.get("meteo_" + n, "") for _, _, n in usati).encode() + b"cuci3meteo1").hexdigest()[:6]
            cid = f"{corse[-1]}_{firma}"
            if vecchi.get(k, {}).get("corsa") == cid and os.path.isdir(os.path.join(cart, k, cid)):
                fuori[k] = vecchi[k]
                continue
            q = os.path.join(tmp, k)
            os.makedirs(q, exist_ok=True)
            met = {}
            ist, griglia, da, altro = {}, None, {}, {}   # altro: quello che i pezzi piu' recenti hanno coperto (serve alle giunte)
            NZ = {(2, 2): "u", (2, 3): "v", (2, 22): "g", (3, 1): "p", (0, 0): "t2"}
            for c, h, n in usati:   # dalla corsa piu' vecchia: le piu' recenti prendono il posto
                gh("release", "download", REL, "-R", RIF, "-p", n, "-D", q, "--clobber")
                for m, la, lo, x in messaggi(open(os.path.join(q, n), "rb").read()):
                    t = m["rif"] + dt.timedelta(minutes=int(m["minuti"]) * (60 if m["unita"] == 1 else 1))
                    if t.minute % min(ogni, 15 if k == "ph1" else ogni):
                        continue
                    if "_sic-1200_" in n:
                        x = su(la, lo, x, *GRIGLIA_SIC).astype(np.float32); la, lo = GRIGLIA_SIC
                    if griglia is None or c == corse[-1] and griglia[2] != c:
                        griglia = (la, lo, c)
                    z = (m["cat"], m["num"])
                    if t in ist and da[t] != (c, h):
                        altro.setdefault(t, {})[da[t]] = {NZ[q]: w[1] for q, w in ist[t].items() if q in NZ and w[2] == la.shape + lo.shape}
                    ist.setdefault(t, {})[z] = (c, x, la.shape + lo.shape)
                    da[t] = (c, h)
                os.remove(os.path.join(q, n))
                mn = "meteo_" + n
                if mn not in nomi:
                    continue
                try:   # se il file meteo e' rotto il vento si pubblica lo stesso
                    gh("release", "download", REL, "-R", RIF, "-p", mn, "-D", q, "--clobber")
                    for m, la, lo, x in messaggi(open(os.path.join(q, mn), "rb").read()):
                        nm = METEO.get((m["cat"], m["num"]))
                        if not nm:
                            continue
                        t = m["rif"] + dt.timedelta(minutes=int(m["minuti"]) * (60 if m["unita"] == 1 else 1))
                        if "_sic-1200_" in n:
                            x = su(la, lo, x, *GRIGLIA_SIC).astype(np.float32)
                        met.setdefault(t, {})[nm] = x
                    os.remove(os.path.join(q, mn))
                except Exception as e:
                    print(mn, "non letto:", type(e).__name__, e, flush=True)
            la, lo, _ = griglia
            forma = la.shape + lo.shape
            ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=9)
            T = [t for t in sorted(ist) if t >= ora and all(z in ist[t] and ist[t][z][2] == forma for z in ((2, 2), (2, 3)))]
            if not T:
                raise IOError("nessun istante ancora valido")
            if k == "ph1" and ogni > 15:
                T = svelti(T, ist, ogni)
            S = lambda z: np.stack([ist[t][z][1] if z in ist[t] and ist[t][z][2] == forma else np.full((len(la), len(lo)), np.nan, np.float32) for t in T])
            u, v, g, p, t2 = (S(z) for z in ((2, 2), (2, 3), (2, 22), (3, 1), (0, 0)))
            g = np.fmax(g, np.hypot(u, v))
            ng = cuci(T, da, altro, dict(u=u, v=v, g=g, p=p, t2=t2))
            g = np.fmax(g, np.hypot(u, v)); print(nome, "giunte cucite:", ng, flush=True)
            if any("_sic-1200_" in n for c, _, n in usati if c == corse[-1]):
                nome, maglia = "Phoenician 1,2 km", "1,2 km"
            altri = {}
            try:
                altri = meteo_nostri(T, met, forma, g)
            except Exception as e:
                print(nome, "campi meteo non usati:", type(e).__name__, e, flush=True)
            print(nome, "campi meteo:", ", ".join(altri) or "nessuno", flush=True)
            fuori[k] = scrivi(cart, k, cid, la, lo, T, {"v": dict(u=u, v=v, g=g), "a": dict(pre=p / 100, tem=t2 - 273.15, **altri)}, nome,
                              maglia=maglia, corse=[da[t][0] for t in T])
        except Exception as e:
            print(nome, "NON aggiornato:", type(e).__name__, e, flush=True)
            if k in vecchi:
                fuori[k] = vecchi[k]
    return fuori


def main():
    cart = sys.argv[1]
    os.makedirs(cart, exist_ok=True)
    f = os.path.join(cart, "indice.json")
    vecchi = json.load(open(f))["modelli"] if os.path.exists(f) else {}
    if os.environ.get("RIFAI") == "1":
        vecchi = {}
    m = nostri(cart, vecchi, os.environ.get("RUNNER_TEMP", "/tmp"))
    for k, fun in (("icon", icon), ("ecmwf", ecmwf), ("onde", onde)):
        t0 = time.time()
        try:
            m[k] = fun(cart, vecchi.get(k))
        except Exception as e:
            print(k, "NON aggiornato:", type(e).__name__, e, flush=True)
            if k in vecchi:
                m[k] = vecchi[k]
        print(f"  {k}: {time.time() - t0:.0f} s", flush=True)
    nuovo = {k: v["corsa"] for k, v in m.items()} != {k: v["corsa"] for k, v in vecchi.items()}
    json.dump(dict(fatto=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), scale={k: list(v) for k, v in SCALE.items()}, modelli=m),
              open(f, "w"), ensure_ascii=False, separators=(",", ":"))
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"nuovo={int(nuovo)}\n")
    print("nuovo:", nuovo, {k: v["corsa"] for k, v in m.items()})


if __name__ == "__main__":
    main()
