"""Campi meteo sul quadrato della mappa: una griglia G x G di punti dal modello piu' fine che copre la zona.
Scrive mappa/uscita/campi.json (senza coordinate). Gira solo quando girano le previsioni."""
import datetime as dt, json, math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import casa, scarica_json, pulisci, SUF
from mappa.geo import griglia, ngrid, riquadro, LATI

QUI = os.path.dirname(__file__)
MODELLI = ["chmi_aladin_central_europe_2km", "icon_eu"]
VAR = ["temperature_2m", "dew_point_2m", "precipitation", "cloud_cover_low", "cloud_cover",
       "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m",
       "pressure_msl", "cape", "shortwave_radiation", "visibility", "temperature_850hPa"]
# Open-Meteo conta ogni punto come una richiesta (di piu' oltre 10 variabili), con un tetto di 600 al minuto:
# qui si tiene il conto e si aspetta quando serve.
# Carta larga (mezza Polonia): solo dieci variabili (conta una chiamata per punto, non due) e solo ICON-EU, che la copre tutta.
VAR_LARGA = ["temperature_2m", "dew_point_2m", "precipitation", "cloud_cover_low", "cloud_cover",
             "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "pressure_msl", "cape"]
LARGA = 300  # oltre questo lato (km) la carta e' "larga"
SPESI = []


def attendi(n):
    while True:
        ora = time.time()
        SPESI[:] = [(t, k) for t, k in SPESI if ora - t < 62]
        if sum(k for _, k in SPESI) + n <= 480:
            SPESI.append((ora, n))
            return
        time.sleep(5)
ORE = 48          # ore ogni ora; poi un valore ogni 3 ore (la pagina riempie in mezzo) fino a ORE_LUNGHE
ORE_LUNGHE = 168  # sette giorni
PASSATE = 36
MISCELA = 6       # ore in cui un modello sfuma nel successivo, per non vedere uno scalino
NOMI = [("T", "temperature_2m", 10), ("Td", "dew_point_2m", 10), ("pr", "precipitation", 10), ("low", "cloud_cover_low", 1), ("nuv", "cloud_cover", 1),
        ("ws", "wind_speed_10m", 1), ("wd", "wind_direction_10m", 1), ("wg", "wind_gusts_10m", 1), ("p", "pressure_msl", 10), ("cape", "cape", 1),
        ("sw", "shortwave_radiation", 1), ("vis", "visibility", 0.01), ("T850", "temperature_850hPa", 10)]


ESSENZIALI = ("T", "Td", "pr", "low", "nuv", "ws", "wd", "wg")


def ripara(out):
    """Riempie i buchi dei campi che la pagina non puo' fare a meno di avere: ogni cella prende il valore valido piu' vicino nel tempo."""
    rotti = {}
    for k in ESSENZIALI:
        v, n = out[k], len(out["z"])
        righe = [r if r else [None] * n for r in v]
        for j in range(n):
            buoni = [i for i, r in enumerate(righe) if r[j] is not None]
            if len(buoni) == len(righe):
                continue
            if not buoni:
                raise RuntimeError(f"campo {k} vuoto in una cella")
            for i, r in enumerate(righe):
                if r[j] is None:
                    rotti[k] = rotti.get(k, 0) + 1
                    if r is not v[i]:
                        v[i] = r
                    q = min(buoni, key=lambda b: abs(b - i))
                    r[j] = righe[q][j]
    if rotti:
        print("campi riparati (valori mancanti):", rotti)


def leggi(punti, modello, var=VAR, giorni=3, passati=2):
    tutti = []
    peso = math.ceil(len(var) / 10)
    for i in range(0, len(punti), 85):
        p = punti[i:i + 85]
        base = ("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(f"{a:.4f}" for a, _ in p)
                + "&longitude=" + ",".join(f"{b:.4f}" for _, b in p) + "&hourly=" + ",".join(var)
                + f"&models={modello}&past_days={passati}&forecast_days={giorni}&timezone=UTC&wind_speed_unit=kmh&cell_selection=nearest")
        d = None
        attendi(len(p) * peso)
        for extra in ("&elevation=nan", "&elevation=" + ",".join(["nan"] * len(p)), ""):
            stato, d = scarica_json(base + extra, timeout=60)
            if stato == 429:
                time.sleep(62)
                stato, d = scarica_json(base + extra, timeout=60)
            if stato == 200 and isinstance(d, (list, dict)):
                break
        else:
            raise RuntimeError(str(d)[:200])
        d = d if isinstance(d, list) else [d]
        if len(d) != len(p):
            raise RuntimeError(f"attesi {len(p)} punti, arrivati {len(d)}")
        tutti += d
    return tutti


def pendenza(z, t):
    """Gradi per km dalla relazione temperatura-quota tra i punti della griglia (minimi quadrati)."""
    c = [(a, b) for a, b in zip(z, t) if a is not None and b is not None]
    if len(c) < 20:
        return -6.5
    mz, mt = sum(a for a, _ in c) / len(c), sum(b for _, b in c) / len(c)
    v = sum((a - mz) ** 2 for a, _ in c)
    if v < len(c) * 60 ** 2:  # quote troppo simili: niente stima
        return -6.5
    g = sum((a - mz) * (b - mt) for a, b in c) / v * 1000
    return max(-9.8, min(8.0, g))


def valori(dati, i):
    """Tutti i campi all'indice i (non arrotondati). La precipitazione e' la media oraria delle ultime 3 ore: serve per le righe ogni 3 ore."""
    r = {}
    for nome, api, _ in NOMI:
        v = []
        for x in dati:
            a = x["hourly"].get(api)
            if a is None or i >= len(a):
                v.append(None)
            elif nome == "pr":
                q = [b for b in a[max(0, i - 2):i + 1] if b is not None]
                v.append(sum(q) / len(q) if q else None)
            else:
                v.append(a[i])
        r[nome] = v
    return r


def coda(lat, lon, lato, g, modello, ora, var):
    """Giorni lontani: pochi punti (i modelli lontani hanno celle grandi), riletti ogni 10 ore. Nel file nessuna coordinata.
    La temperatura e' riportata al livello del mare con il gradiente standard: poi si riporta alla quota di ogni cella della carta."""
    f = os.path.join(QUI, "uscita" + SUF, f"coda_{lato}_{modello}.json")
    vecchia = None
    if os.path.exists(f):
        try:
            vecchia = json.load(open(f))
            if (ora - dt.datetime.fromisoformat(vecchia["letto"])).total_seconds() < 10 * 3600 and vecchia["G"] == g:
                return vecchia
        except Exception:
            vecchia = None
    s, n, o, e = riquadro(lat, lon, lato)
    punti = [(n - r * (n - s) / (g - 1), o + c * (e - o) / (g - 1)) for r in range(g) for c in range(g)]
    try:
        dati = leggi(punti, modello, var, giorni=9, passati=0)
    except Exception as ex:
        print(f"coda {lato} km {modello}:", pulisci(f"{type(ex).__name__}: {ex}", lat, lon)[:200])
        return vecchia
    tempi = dati[0]["hourly"]["time"]
    z = [x.get("elevation") or 0 for x in dati]
    out = {"letto": ora.isoformat(), "modello": modello, "G": g, "tempi": [], "righe": []}
    da = (ora + dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M")
    for i, t in enumerate(tempi):
        if t < da or int(t[11:13]) % 3:
            continue
        r = valori(dati, i)
        # l'ultima ora di un modello puo' arrivare a meta' (temperatura si', vento no): allora non si usa
        if any(v is None for n_ in ESSENZIALI for v in r[n_]):
            continue
        for k in ("T", "Td"):
            r[k] = [None if v is None else round(v + 0.0065 * z[j], 2) for j, v in enumerate(r[k])]
        out["tempi"].append(t)
        out["righe"].append({k: None if all(v is None for v in r[k]) else [None if v is None else round(v, 2) for v in r[k]] for k in r})
    if not out["tempi"]:
        print(f"coda {lato} km {modello}: vuota")
        return vecchia
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(out, open(f, "w"), separators=(",", ":"))
    print(f"coda {lato} km: {modello}, {len(punti)} punti, fino a {out['tempi'][-1]}")
    return out


def uv(v, d):
    return -v * math.sin(math.radians(d)), -v * math.cos(math.radians(d))


def da_coda(c, t, lato_coda, lato, G, z):
    """I campi della coda all'ora t sulla griglia G x G della carta, con la temperatura alla quota z di ogni cella."""
    if not c or t not in c["tempi"]:
        return None
    r, g = c["righe"][c["tempi"].index(t)], c["G"]
    pesi = []
    for a in range(G):
        for b in range(G):
            y, x = ((.5 + (q / (G - 1) - .5) * lato / lato_coda) * (g - 1) for q in (a, b))
            y0, x0 = min(g - 2, max(0, int(y))), min(g - 2, max(0, int(x)))
            fy, fx = y - y0, x - x0
            pesi.append([(y0 * g + x0, (1 - fy) * (1 - fx)), (y0 * g + x0 + 1, (1 - fy) * fx), ((y0 + 1) * g + x0, fy * (1 - fx)), ((y0 + 1) * g + x0 + 1, fy * fx)])
    def media(v):
        f = []
        for p in pesi:
            q = [(v[i], w) for i, w in p if v[i] is not None and w > 1e-9]
            tot = sum(w for _, w in q)
            f.append(sum(a * w for a, w in q) / tot if tot else None)
        return f
    out = {k: None if v is None else media(v) for k, v in r.items() if k not in ("ws", "wd")}
    if r.get("ws") and r.get("wd"):
        c_ = [uv(a or 0, b or 0) for a, b in zip(r["ws"], r["wd"])]
        U, V = media([a for a, _ in c_]), media([b for _, b in c_])
        out["ws"] = media(r["ws"])
        out["wd"] = [math.degrees(math.atan2(-a, -b)) % 360 for a, b in zip(U, V)]
    for k in ("T", "Td"):
        if out.get(k):
            out[k] = [None if v is None else v - 0.0065 * (z[i] or 0) for i, v in enumerate(out[k])]
    return out


def mescola(a, b, w):
    """w = quanto conta b (0..1)."""
    out = {}
    for k in a:
        if a[k] is None or b.get(k) is None or all(v is None for v in a[k]):
            out[k] = b.get(k) if w >= .5 else a[k]
        elif k == "wd":
            out[k] = []
            for i in range(len(a[k])):
                u1, v1 = uv(1, a[k][i] or 0)
                u2, v2 = uv(1, b[k][i] or 0)
                out[k].append(math.degrees(math.atan2(-(u1 * (1 - w) + u2 * w), -(v1 * (1 - w) + v2 * w))) % 360)
        else:
            out[k] = [y if x is None else (x if y is None else x * (1 - w) + y * w) for x, y in zip(a[k], b[k])]
    return out


def main():
    ora = dt.datetime.now(dt.timezone.utc)
    # stessa regola del giro d'archivio: i campi si rileggono quando il giro ha appena letto le previsioni
    import glob
    v = sorted(os.path.basename(f) for f in glob.glob(os.path.join(QUI, "..", "archivio", "dati" + SUF, "*", "prev_*.json.gz")))
    fresco = bool(v) and (ora - dt.datetime.strptime(v[-1][5:18], "%Y%m%d_%H%M").replace(tzinfo=dt.timezone.utc)).total_seconds() < 900
    if os.environ.get("FORZA_PREVISIONI") != "1" and not fresco:
        print("campi: non e' un giro di previsioni")
        for lato in LATI:
            if lato <= 10 and 20 in LATI and not os.path.exists(os.path.join(QUI, "uscita" + SUF, f"campi_{lato}.json")):
                stringi(20, lato)
        return
    lat, lon, _ = casa()
    for lato in LATI:
        if lato <= 10 and 20 in LATI:
            stringi(20, lato)
            continue
        campo(lat, lon, lato, ora)
        manto(lat, lon, lato, ora)


def stringi(da, a):
    """Campi e manto della carta stretta ricavati da quella piu' larga: il modello ha celle di 2,3 km e non saprebbe dire di piu'."""
    cart = os.path.join(QUI, "uscita" + SUF)
    try:
        c = json.load(open(os.path.join(cart, f"campi_{da}.json")))
    except Exception as ex:
        print(f"campi {a} km: carta da {da} non leggibile ({type(ex).__name__})")
        return
    g, G_ = c["G"], ngrid(a)
    pesi = []
    for r in range(G_):
        for q in range(G_):
            y, x = ((.5 + (i / (G_ - 1) - .5) * a / da) * (g - 1) for i in (r, q))
            y0, x0 = min(g - 2, int(y)), min(g - 2, int(x))
            fy, fx = y - y0, x - x0
            pesi.append([(y0 * g + x0, (1 - fy) * (1 - fx)), (y0 * g + x0 + 1, (1 - fy) * fx), ((y0 + 1) * g + x0, fy * (1 - fx)), ((y0 + 1) * g + x0 + 1, fy * fx)])

    def med(v, cifre=0):
        if v is None:
            return None
        f = []
        for p in pesi:
            q = [(v[i], w) for i, w in p if v[i] is not None and w > 1e-9]
            f.append(round(sum(x * w for x, w in q) / sum(w for _, w in q), cifre) if q else None)
        return f
    out = {**c, "G": G_, "z": med(c["z"])}
    for nome, _, _ in NOMI:
        out[nome] = [med(r, 1 if nome in ("T", "Td", "pr") else 0) for r in c[nome]]
    # la direzione si media come vettore
    out["wd"] = []
    for ws, wd in zip(c["ws"], c["wd"]):
        U = [uv(max(v or 0, .3), d or 0) for v, d in zip(ws, wd)]
        out["wd"].append([round(math.degrees(math.atan2(-x, -y)) % 360) for x, y in zip(med([u for u, _ in U], 3), med([v for _, v in U], 3))])
    json.dump(out, open(os.path.join(cart, f"campi_{a}.json"), "w"), separators=(",", ":"))
    try:
        m = json.load(open(os.path.join(cart, f"manto_{da}.json")))
        json.dump({**m, "sd": med(m["sd"], 1), "z": med(m["z"])}, open(os.path.join(cart, f"manto_{a}.json"), "w"), separators=(",", ":"))
    except Exception as ex:
        print(f"manto {a} km: {type(ex).__name__}")
    print(f"campi {a} km: ricavati dalla carta da {da} km")


def manto(lat, lon, lato, ora):
    """Spessore della neve al suolo dal modello (ICON-EU: tiene il conto di tutta la neve caduta e fusa).
    Una volta ogni 20 ore: cambia lentamente e costa una chiamata per punto."""
    f = os.path.join(QUI, "uscita" + SUF, f"manto_{lato}.json")
    if os.path.exists(f) and os.environ.get("FORZA_PREVISIONI") != "1":
        try:
            att = json.load(open(f))
            vecchio = dt.datetime.fromisoformat(att["t"]).replace(tzinfo=dt.timezone.utc)
            if (ora - vecchio).total_seconds() < 20 * 3600 and len(att["sd"]) == len(griglia(lat, lon, lato)):
                return
        except Exception:
            pass
    punti = griglia(lat, lon, lato)
    t0 = ora.replace(minute=0, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M")
    sd, zz = [], []
    for i in range(0, len(punti), 85):
        p = punti[i:i + 85]
        u = ("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(f"{a:.4f}" for a, _ in p)
             + "&longitude=" + ",".join(f"{b:.4f}" for _, b in p) + "&hourly=snow_depth&models=icon_eu&forecast_days=1&timezone=UTC&cell_selection=nearest")
        attendi(len(p))
        stato, d = scarica_json(u, timeout=60)
        if stato != 200:
            print(f"manto {lato} km: non letto ({stato})")
            return
        d = d if isinstance(d, list) else [d]
        for x in d:
            h = x["hourly"]
            k = h["time"].index(t0) if t0 in h["time"] else 0
            v = h["snow_depth"][k]
            sd.append(None if v is None else round(v * 100, 1))
            zz.append(None if x.get("elevation") is None else round(x["elevation"]))
    os.makedirs(os.path.join(QUI, "uscita" + SUF), exist_ok=True)
    json.dump({"t": t0, "modello": "icon_eu", "sd": sd, "z": zz}, open(f, "w"), separators=(",", ":"))
    print(f"manto {lato} km: {sum(1 for v in sd if v)} punti con neve, massimo {max([v for v in sd if v is not None] or [0])} cm")


def campo(lat, lon, lato, ora):
    punti = griglia(lat, lon, lato)
    G = ngrid(lato)
    larga = lato > LARGA
    dati, usato = None, None
    for m in (["icon_eu"] if larga else MODELLI):
        try:
            dati = leggi(punti, m, VAR_LARGA if larga else VAR, giorni=6 if larga else 3)
            # il modello deve coprire tutta la carta, non solo il centro
            if sum(1 for x in dati if x["hourly"]["temperature_2m"][0] is not None) >= 0.97 * len(dati):
                usato = m
                break
        except Exception as ex:
            print("campi:", m, pulisci(f"{type(ex).__name__}: {ex}", lat, lon)[:300])
    if not usato:
        print(f"campi {lato} km: nessun modello letto, tengo il file precedente")
        return
    tempi = dati[0]["hourly"]["time"]
    adesso = ora.replace(minute=0, second=0, microsecond=0)
    t0 = adesso.strftime("%Y-%m-%dT%H:%M")
    ia = tempi.index(t0) if t0 in tempi else 0
    # anche le 24 ore passate (previste dal modello), per la neve caduta di recente
    i0 = max(0, ia - PASSATE)
    z = [x.get("elevation") for x in dati]
    out = {"modello": usato, "t0": tempi[i0], "passate": ia - i0, "G": G, "z": [None if a is None else round(a) for a in z], "hh": [], "seg": [[0, usato]], "gamma": []}
    for nome, _, _ in NOMI:
        out[nome] = []

    def riga(h, r, gamma):
        out["hh"].append(h)
        out["gamma"].append(gamma)
        for nome, _, f in NOMI:
            v = r.get(nome)
            out[nome].append(None if v is None or all(a is None for a in v) else [None if a is None else round(a * f) for a in v])
    pieno = lambda i: i < len(tempi) and all(x["hourly"]["temperature_2m"][i] is not None for x in dati)
    grad = lambda t: -6.0 if larga else round(pendenza(z, t), 2)
    # ogni ora fino a 48 ore da adesso
    h = 0
    while h < ORE + (ia - i0) and pieno(i0 + h):
        r = valori(dati, i0 + h)
        r["pr"] = [x["hourly"]["precipitation"][i0 + h] for x in dati]
        riga(h, r, grad(r["T"]))
        h += 1
    # poi ogni 3 ore: lo stesso modello finche' c'e', poi ICON-EU (carte strette) e infine ECMWF
    fine = i0 + h - 1
    while pieno(fine + 1):
        fine += 1
    lc = lato if larga else 150
    code = ([] if larga else [coda(lat, lon, lc, 5, "icon_eu", ora, VAR)]) + [coda(lat, lon, lc, (7 if lato > 700 else 5) if larga else 3, "ecmwf_ifs025", ora, VAR_LARGA if larga else VAR)]
    code = [c for c in code if c]
    base = dt.datetime.fromisoformat(tempi[i0])
    ultima = lambda c: int((dt.datetime.fromisoformat(c["tempi"][-1]) - base).total_seconds() // 3600)
    fonti = [(usato, fine - i0, lambda k: valori(dati, i0 + k) if i0 + k <= fine else None)]
    fonti += [(c["modello"], ultima(c), lambda k, c=c: da_coda(c, (base + dt.timedelta(hours=k)).strftime("%Y-%m-%dT%H:%M"), lc, lato, G, z)) for c in code]
    for k in range(h, ia - i0 + ORE_LUNGHE + 3):
        if (base + dt.timedelta(hours=k)).hour % 3:
            continue
        r = None
        for q, (nome, fin, f) in enumerate(fonti):
            r = f(k) if k <= fin else None
            if not r:
                continue
            w = (k - (fin - MISCELA)) / (MISCELA + 3)
            b = fonti[q + 1][2](k) if w > 0 and q + 1 < len(fonti) else None
            if b:
                r = mescola(r, b, w)
            if out["seg"][-1][1] != nome:
                out["seg"].append([k, nome])
            break
        if not r:
            break
        riga(k, r, grad(r["T"]))
    n = out["hh"][-1] + 1
    out["ore"] = n
    ripara(out)
    os.makedirs(os.path.join(QUI, "uscita" + SUF), exist_ok=True)
    json.dump(out, open(os.path.join(QUI, "uscita" + SUF, f"campi_{lato}.json"), "w"), separators=(",", ":"))
    print(f"campi {lato} km: {usato}, {n} ore, quote celle {min(a for a in z if a is not None):.0f}-{max(a for a in z if a is not None):.0f} m, gradienti {min(out['gamma'])}..{max(out['gamma'])}")


if __name__ == "__main__":
    main()
