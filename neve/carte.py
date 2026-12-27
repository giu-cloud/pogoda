"""Neve a terra sulle carte strette e alla casa: fa camminare neve/modello.py con i campi gia' letti per la mappa.
Memoria: il ramo "neve" del deposito (stato del manto di ogni cella). Se manca o e' troppo vecchio, si riparte dal 1 novembre con ICON-EU archiviato.
Uscite, senza coordinate: neve_dati/<sito>_<lato>.png (neve e temperatura del terreno ogni 3 ore, dentro i colori), .json (orari), .npz (stato)."""
import datetime as dt, json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from comune.base import casa, scarica_json, pulisci, SUF, SITO
from mappa.geo import riquadro, LATI
from neve import modello as M, ombre as O

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, "..")
DATI = os.environ.get("NEVE_DATI", os.path.join(RAD, "neve_dati"))
N = 150
CAMPI = ("T", "Td", "pr", "low", "nuv", "ws", "sw")
CHIAVI = ("I", "L", "d", "Ts", "alb", "H", "Tsup")
ORA = dt.timedelta(hours=1)
FMT = "%Y-%m-%dT%H:%M"


def legge(s):
    return dt.datetime.strptime(s[:16], FMT)


# ---------------------------------------------------------------- tempo
def pesi(G, x, y):
    """Interpolazione bicubica (Catmull-Rom) della griglia G x G nei punti x, y (0-1, y verso sud): la stessa della mappa."""
    def cr(t):
        t2, t3 = t * t, t * t * t
        return np.stack([(-t3 + 2 * t2 - t) / 2, (3 * t3 - 5 * t2 + 2) / 2, (-3 * t3 + 4 * t2 + t) / 2, (t3 - t2) / 2])
    gx, gy = x * (G - 1), y * (G - 1)
    x0, y0 = np.clip(np.floor(gx), 0, G - 2).astype(int), np.clip(np.floor(gy), 0, G - 2).astype(int)
    ax, ay = cr(gx - x0), cr(gy - y0)
    W = np.zeros((x.size, G * G), np.float32)
    k = np.arange(x.size)
    for a in range(4):
        for b in range(4):
            np.add.at(W, (k, np.clip(y0 - 1 + a, 0, G - 1) * G + np.clip(x0 - 1 + b, 0, G - 1)), (ay[a] * ax[b]).astype(np.float32))
    return W


class Tempo:
    """I campi (griglia G x G, a righe orarie e poi ogni 3 ore) letti ora per ora nei punti di una carta."""
    def __init__(s, c, lat, lon, x, y, z):
        s.lat, s.lon, s.t0 = lat, lon, legge(c["t0"])
        s.hh = c.get("hh") or list(range(len(c["T"])))
        s.G, s.n = c["G"], s.hh[-1] + 1
        s.gamma = np.array(c["gamma"], float)
        m = len(c["z"])
        def r(k, f):
            v = np.full((len(s.hh), m), np.nan)
            for i, q in enumerate(c.get(k) or []):
                if q:
                    v[i] = [np.nan if a is None else a * f for a in q]
            i = np.arange(len(v))
            for j in range(m):                            # buchi: valore vicino nel tempo
                ok = np.isfinite(v[:, j])
                v[:, j] = np.interp(i, i[ok], v[ok, j]) if ok.any() else (np.nan if k == "sw" else 0)
            return v
        s.F = {"T": r("T", .1), "Td": r("Td", .1), "pr": r("pr", .1), "low": r("low", 1), "nuv": r("nuv", 1), "ws": r("ws", 1 / 3.6), "sw": r("sw", 1)}
        s.sole_noto = bool(np.isfinite(s.F["sw"]).all())
        # chiarezza del cielo: rapporto tra la luce prevista e quella fuori dall'atmosfera, solo nelle ore di sole
        ok, kt = [], []
        for i, h in enumerate(s.hh):
            sen = s.seno(h)
            if sen > .06 and s.sole_noto:
                ok.append(h)
                kt.append(np.clip(s.F["sw"][i] / (M.fuori_atmosfera(s.quando(h)) * sen), 0.02, .82))
        s.kt_h, s.kt = np.array(ok), np.array(kt)
        W = pesi(s.G, x, y)
        s.z0 = W @ np.array([a if a is not None else 0 for a in c["z"]], np.float32)
        s.W, s.dz = W, z - s.z0
        s.plu = np.clip(1 + .0006 * s.dz, .6, 1.6)

    def quando(s, h):
        return s.t0 + h * ORA

    def seno(s, h, q=4):
        return float(np.mean([max(0, M.sole(s.lat, s.lon, s.quando(h) - dt.timedelta(minutes=60 * (i + .5) / q))[0]) for i in range(q)]))

    def nodi(s, h):
        j = int(np.searchsorted(s.hh, h))
        a = j if j < len(s.hh) and s.hh[j] == h else j - 1
        b = min(a + 1, len(s.hh) - 1)
        w = 0 if s.hh[a] == h or a == b else (h - s.hh[a]) / (s.hh[b] - s.hh[a])
        v = {k: s.F[k][a] * (1 - w) + s.F[k][b] * w for k in ("T", "Td", "low", "nuv", "ws")}
        v["pr"] = s.F["pr"][a] if w == 0 else s.F["pr"][b]
        v["gamma"] = s.gamma[a] * (1 - w) + s.gamma[b] * w
        if len(s.kt_h):
            i = int(np.clip(np.searchsorted(s.kt_h, h), 1, max(1, len(s.kt_h) - 1)))
            p, q = i - 1, min(i, len(s.kt_h) - 1)
            u = 0 if p == q else np.clip((h - s.kt_h[p]) / (s.kt_h[q] - s.kt_h[p]), 0, 1)
            v["kt"] = s.kt[p] * (1 - u) + s.kt[q] * u
        else:
            v["kt"] = .65 * (1 - .75 * (v["nuv"] / 100) ** 3.4)     # senza la luce del modello: dalle nubi (Kasten)
        return v

    def ora(s, h):
        """T, ur, pr, vento, sw in piano, clearness, nubi efficaci nei punti della carta."""
        v = s.nodi(h)
        A = s.W @ np.stack([v[k] for k in ("T", "Td", "pr", "low", "nuv", "ws", "kt")], 1).astype(np.float32)
        T = A[:, 0] + v["gamma"] * s.dz / 1000
        Td = np.minimum(T, A[:, 1] - .002 * s.dz)
        ur = np.minimum(100, 100 * np.exp(17.625 * Td / (243.04 + Td) - 17.625 * T / (243.04 + T)))
        low, nuv = np.clip(A[:, 3], 0, 100), np.clip(A[:, 4], 0, 100)
        kt, sen = np.clip(A[:, 6], .02, .82), s.seno(h)
        return dict(T=T, ur=ur, pr=np.maximum(A[:, 2], 0) * s.plu, ws=np.maximum(A[:, 5], 0), sw=kt * M.fuori_atmosfera(s.quando(h)) * sen, kt=kt, seno=sen,
                    nuvE=np.clip(low + .6 * np.maximum(0, nuv - low), 0, 100) / 100)


def avanza(S, tempo, terr, h):
    v = tempo.ora(h)
    f, _ = terr.fattore(tempo.lat, tempo.lon, tempo.quando(h))
    return M.passo(S, v["T"], v["ur"], v["pr"], v["ws"], v["sw"], (v["kt"], v["seno"]), f, v["nuvE"], terr), v


# ---------------------------------------------------------------- memoria
def copia(S):
    return {k: S[k].copy() for k in CHIAVI}


def salva_stato(f, stati):
    d = {}
    for nome, (t, S) in stati.items():
        d[nome + "_t"] = t.strftime(FMT)
        for k in CHIAVI:
            d[f"{nome}_{k}"] = S[k].astype(np.float32 if k == "H" else np.float16)
    np.savez_compressed(f, **d)


def leggi_stato(f, punti):
    if not os.path.exists(f):
        return {}
    try:
        d, out = np.load(f), {}
        for nome in ("prima", "ora"):
            S = {k: d[f"{nome}_{k}"].astype(np.float32) for k in CHIAVI}
            if S["I"].shape != (punti,):
                return {}
            out[nome] = (legge(str(d[nome + "_t"])), S)
        return out
    except Exception as ex:
        print("stato non leggibile:", type(ex).__name__, ex)
        return {}


STAGIONE = {}


def stagione(lat, lon, lato, fino):
    """Il tempo dal 1 novembre (al massimo 90 giorni) su 5 x 5 punti, da ICON-EU archiviato."""
    from mappa.campi import attendi, pendenza
    if lato in STAGIONE:
        return STAGIONE[lato]
    inizio = max(dt.datetime(fino.year if fino.month >= 8 else fino.year - 1, 11, 1), fino - dt.timedelta(days=90))
    giorni, g = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).date() - inizio.date()).days, 5
    s, n, o, e = riquadro(lat, lon, lato)
    p = [(n - r * (n - s) / (g - 1), o + c * (e - o) / (g - 1)) for r in range(g) for c in range(g)]
    var = ["temperature_2m", "dew_point_2m", "precipitation", "cloud_cover_low", "cloud_cover", "wind_speed_10m", "shortwave_radiation", "snow_depth"]
    attendi(min(470, int(len(p) * max(1, giorni / 14)) + 1))
    st, d = scarica_json("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(f"{a:.4f}" for a, _ in p) + "&longitude=" + ",".join(f"{b:.4f}" for _, b in p)
                         + "&hourly=" + ",".join(var) + f"&models=icon_eu&past_days={giorni}&forecast_days=1&timezone=UTC&wind_speed_unit=kmh&cell_selection=nearest&elevation=" + ",".join(["nan"] * len(p)),
                         timeout=180, tentativi=3)
    if st != 200:
        raise RuntimeError("stagione non letta: " + pulisci(str(d), lat, lon)[:200])
    q = d if isinstance(d, list) else [d]
    c = {"t0": q[0]["hourly"]["time"][0], "G": g, "z": [x["elevation"] for x in q], "gamma": []}
    for nome, api, f in (("T", var[0], 10), ("Td", var[1], 10), ("pr", var[2], 10), ("low", var[3], 1), ("nuv", var[4], 1), ("ws", var[5], 1), ("sw", var[6], 1), ("sd", var[7], 100)):
        c[nome] = [[None if x["hourly"][api][i] is None else x["hourly"][api][i] * f for x in q] for i in range(len(q[0]["hourly"]["time"]))]
    for r in c["T"]:
        c["gamma"].append(pendenza(c["z"], [None if a is None else a / 10 for a in r]))
    while c["T"] and any(a is None for a in c["T"][-1]):
        for k in ("T", "Td", "pr", "low", "nuv", "ws", "sw", "sd", "gamma"):
            c[k].pop()
    print(f"stagione su {lato} km: {giorni} giorni, {len(c['T'])} ore")
    STAGIONE[lato] = c
    return c


class Ancora:
    """Tiene il manto calcolato vicino a quello di ICON-EU, che ogni giorno usa le misure delle stazioni.
    Si confronta un prato in piano alla quota della cella di ICON-EU, e la correzione passa a tutte le celle con il loro sole e la loro ombra."""
    PESO = 0.35

    def __init__(s, c, lat, lon):
        g = c["G"]
        a = np.arange(g) / (g - 1)
        y, x = np.meshgrid(a, a, indexing="ij")
        z = np.array([v or 0 for v in c["z"]], np.float32)
        s.terr = M.Terreno(z, z * 0, z * 0, np.zeros((36, g * g)), z * 0 + 1)
        s.tempo = Tempo(c, lat, lon, x.ravel(), y.ravel(), z)


def correggi(S, rap, piu, terr):
    """rap = fattore sul manto che c'e'; piu = centimetri d'acqua equivalente (mm) da aggiungere dove il calcolo non ha neve e ICON-EU si'."""
    c_ = S["I"] > .01
    for k in ("I", "L", "d"):
        S[k] = np.where(c_, S[k] * rap, S[k]).astype(np.float32)
    agg = np.where(~c_ & (piu > .5), piu, 0)
    S["I"] = (S["I"] + agg).astype(np.float32)
    S["d"] = (S["d"] + agg / 200).astype(np.float32)


# ---------------------------------------------------------------- una carta
def terreno(f):
    z, p, e, o, c = O.leggi(f)
    return M.Terreno(z.ravel(), p.ravel(), e.ravel(), o.reshape(36, -1), c.ravel())


def cresci(lat, lon, larg_carta, terr, x, y, fino):
    """Dal 1 novembre fino all'ora 'fino': stato del manto, con la correzione quotidiana verso ICON-EU."""
    larg = 150 if larg_carta > 70 else 60
    c = stagione(lat, lon, larg, fino)
    f = larg_carta / larg
    tempo = Tempo(c, lat, lon, .5 + (x - .5) * f, .5 + (y - .5) * f, terr.z)
    anc = Ancora(c, lat, lon)
    S, R = M.stato_nuovo(terr.z.shape, (7, 9, 10)), M.stato_nuovo((25,), (7, 9, 10))
    W = np.clip(tempo.W, 0, None)
    W = W / W.sum(1, keepdims=True)
    lontano = np.exp(-np.abs(tempo.dz) / 300)              # la correzione vale alla quota della cella di ICON-EU, meno piu' in alto o piu' in basso
    fine = min(tempo.n - 1, int((fino - tempo.t0).total_seconds() // 3600))
    for h in range(1, fine + 1):
        avanza(S, tempo, terr, h)
        avanza(R, anc.tempo, anc.terr, h)
        if tempo.quando(h).hour == 6:
            icon = np.array([np.nan if v is None else v for v in c["sd"][h]], float)
            rap, piu = rapporto(R, icon, Ancora.PESO)
            correggi(R, rap, piu, anc.terr)
            correggi(S, np.exp((W @ np.log(rap)) * lontano), (W @ piu) * lontano, terr)
    return tempo.quando(fine), S, (tempo, R)


def rapporto(R, icon_cm, peso):
    """Confronto tra il prato in piano calcolato (R) e lo spessore di ICON-EU (cm), nodo per nodo."""
    nostro = R["d"] * 100
    ok = np.isfinite(icon_cm)
    r = np.where(nostro > .3, np.clip((np.where(ok, icon_cm, nostro) + .3) / (nostro + .3), .1, 4), 1)
    piu = np.where(ok & (nostro <= .3) & (icon_cm >= 1), peso * icon_cm * 2.0, 0)     # 200 kg/m3: 1 cm = 2 mm
    return np.exp(peso * np.log(r)), piu


def codice_neve(cm):
    return np.clip(np.round(np.sqrt(np.maximum(cm, 0)) * 16), 0, 255).astype(np.uint8)


def codice_t(t):
    return np.clip(np.round((t + 30) * 2) * 2, 0, 255).astype(np.uint8)


def sole_di_oggi(terr, lat, lon, giorno):
    """Quanto sole diretto riceverebbe oggi il versante a cielo sereno, rispetto a un prato in piano senza ostacoli; e quante ore."""
    tot, piano, ore = 0, 0, 0
    for k in range(48):
        t = dt.datetime(giorno.year, giorno.month, giorno.day) + dt.timedelta(minutes=30 * k + 15)
        h, az = M.sole(lat, lon, t)
        if h <= .01:
            continue
        a = az / (2 * math.pi) * 36
        i, w = int(a) % 36, a - int(a)
        lib = math.asin(h) > terr.oriz[i] * (1 - w) + terr.oriz[(i + 1) % 36] * w
        inc = np.cos(terr.pend) * h + np.sin(terr.pend) * math.cos(math.asin(h)) * np.cos(az - terr.espo)
        att = .7 ** ((1 / max(h, .05)) ** .678)
        tot, piano, ore = tot + np.maximum(inc, 0) * lib * att, piano + h * att, ore + (lib & (inc > 0)) * .5
    return tot / max(piano, 1e-6), ore


def carta(lat, lon, lato, adesso):
    from PIL import Image
    fc, fo = os.path.join(RAD, "mappa", "uscita" + SUF, f"campi_{lato}.json"), os.path.join(RAD, "mappa", "base" + SUF, f"ombre_{lato}.npz")
    base = os.path.join(DATI, f"{SITO}_{lato}")
    if not (os.path.exists(fc) and os.path.exists(fo)):
        print(f"neve {lato} km: mancano campi o ombre")
        return
    c = json.load(open(fc))
    vecchio = json.load(open(base + ".json")) if os.path.exists(base + ".json") else {}
    firma = [c["t0"], c["modello"], os.path.getsize(fo), VERSIONE]
    if vecchio.get("firma") == firma and os.environ.get("NEVE_RIFAI") != "1":
        print(f"neve {lato} km: campi gia' usati")
        return
    t_ = time.time()
    terr = terreno(fo)
    a = (np.arange(N) + .5) / N
    y, x = np.meshgrid(a, a, indexing="ij")
    x, y = x.ravel(), y.ravel()
    tempo = Tempo(c, lat, lon, x, y, terr.z)
    stati = leggi_stato(base + ".npz", N * N) if vecchio.get("firma", [0] * 4)[2:] == firma[2:] and os.environ.get("NEVE_RIFAI") != "1" else {}
    t0 = tempo.t0
    if stati and stati["prima"][0] >= t0:
        ts, S = stati["prima"]
    elif stati and stati["ora"][0] >= t0:
        ts, S = stati["ora"]
    else:
        ts, S, _ = cresci(lat, lon, lato, terr, x, y, t0)
    # un salto tra la fine della stagione e l'inizio dei campi non deve esserci
    h = int((ts - t0).total_seconds() // 3600)
    h_ora = int((adesso - t0).total_seconds() // 3600)
    manto = os.path.join(RAD, "mappa", "uscita" + SUF, f"manto_{lato}.json")
    quadri, ore = [], []
    nuovi = {}
    man, W1 = None, None
    try:
        q = json.load(open(manto))
        if len(q["sd"]) == c["G"] ** 2:
            man = (int((legge(q["t"]) - t0).total_seconds() // 3600), np.array([np.nan if v is None else v for v in q["sd"]], float), np.array([v or 0 for v in q["z"]], float))
            W1 = np.clip(tempo.W, 0, None)
            W1 = W1 / W1.sum(1, keepdims=True)
            zn = W1 @ man[2]
            lontano = np.exp(-np.abs(terr.z - zn) / 300)
    except (OSError, ValueError, KeyError):
        pass
    h_prima = max(h + 1, h_ora - 24)
    for k in range(max(h + 1, 0), tempo.n):
        avanza(S, tempo, terr, k)
        if man and k == man[0]:
            # media delle celle quasi piane vicine alla quota del modello, nodo per nodo: e' il "prato" da confrontare con ICON-EU
            peso = W1 * (np.exp(-((terr.z - zn) / 120) ** 2) * np.exp(-np.degrees(terr.pend) / 8))[:, None]
            nostro = {"d": (peso.T @ S["d"]) / np.maximum(peso.sum(0), 1e-6)}
            rap, piu = rapporto(nostro, man[1], Ancora.PESO)
            correggi(S, np.exp((W1 @ np.log(rap)) * lontano), (W1 @ piu) * lontano, terr)
        if k == h_prima:
            nuovi["prima"] = (tempo.quando(k), copia(S))
        if k == h_ora:
            nuovi["ora"] = (tempo.quando(k), copia(S))
        if tempo.quando(k).hour % (3 if k <= h_ora + 60 else 6) == 0:      # piu' lontano di due giorni e mezzo basta ogni 6 ore
            quadri.append((codice_neve(S["d"] * 100), codice_t(M.superficie(S))))
            ore.append(k)
    nuovi.setdefault("ora", (tempo.quando(tempo.n - 1), S))
    nuovi.setdefault("prima", nuovi["ora"])
    rap, soleore = sole_di_oggi(terr, lat, lon, adesso)
    fissi = [(np.round(terr.cielo * 250), np.round(np.clip(rap, 0, 5) * 50), np.round(np.degrees(terr.espo) / 360 * 255)),
             (np.round(np.degrees(terr.pend) * 4), np.round(soleore * 10), terr.pend * 0)]
    col = 9
    tot = len(fissi) + len(quadri)
    righe = math.ceil(tot / col)
    A = np.zeros((righe * N, col * N, 3), np.uint8)
    for i in range(tot):
        r, q = divmod(i, col)
        strati = fissi[i] if i < len(fissi) else (*quadri[i - len(fissi)], np.zeros(N * N))
        for b in range(3):
            A[r * N:(r + 1) * N, q * N:(q + 1) * N, b] = np.clip(strati[b], 0, 255).astype(np.uint8).reshape(N, N)
    os.makedirs(DATI, exist_ok=True)
    Image.fromarray(A).save(base + ".png", optimize=True)
    salva_stato(base + ".npz", nuovi)
    dd = nuovi["ora"][1]["d"] * 100
    json.dump({"firma": firma, "t0": c["t0"], "ore": ore, "col": col, "fissi": len(fissi), "v": adesso.strftime("%d%H%M") + str(int(time.time()) % 1000)}, open(base + ".json", "w"), separators=(",", ":"))
    print(f"neve {lato} km: adesso media {dd.mean():.1f} cm, massimo {dd.max():.0f}, celle con neve {100 * (dd >= 1).mean():.0f}%; {len(ore)} quadri, {os.path.getsize(base + '.png') / 1e3:.0f} KB, {time.time() - t_:.0f} s", flush=True)


VERSIONE = 1


def main():
    lat, lon, _ = casa()
    adesso = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).replace(minute=0, second=0, microsecond=0)
    for lato in sorted(LATI):
        if lato > 300:
            continue
        try:
            carta(lat, lon, lato, adesso)
        except Exception as ex:
            import traceback
            print(f"neve {lato} km: NON RIUSCITA:", pulisci(f"{type(ex).__name__}: {ex}", lat, lon)[:300])
            if os.environ.get("NEVE_DEBUG"):
                traceback.print_exc()


if __name__ == "__main__":
    main()
