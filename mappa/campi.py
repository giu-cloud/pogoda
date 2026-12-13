"""Campi meteo sul quadrato della mappa: una griglia G x G di punti dal modello piu' fine che copre la zona.
Scrive mappa/uscita/campi.json (senza coordinate). Gira solo quando girano le previsioni."""
import datetime as dt, json, math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import casa, scarica_json, pulisci, SUF
from mappa.geo import griglia, ngrid, LATI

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
ORE = 48
PASSATE = 36


def leggi(punti, modello, var=VAR):
    tutti = []
    peso = math.ceil(len(var) / 10)
    for i in range(0, len(punti), 85):
        p = punti[i:i + 85]
        base = ("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(f"{a:.4f}" for a, _ in p)
                + "&longitude=" + ",".join(f"{b:.4f}" for _, b in p) + "&hourly=" + ",".join(var)
                + f"&models={modello}&past_days=2&forecast_days=3&timezone=UTC&wind_speed_unit=kmh&cell_selection=nearest")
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


def main():
    ora = dt.datetime.now(dt.timezone.utc)
    # stessa regola del giro d'archivio: i campi si rileggono quando il giro ha appena letto le previsioni
    import glob
    v = sorted(os.path.basename(f) for f in glob.glob(os.path.join(QUI, "..", "archivio", "dati" + SUF, "*", "prev_*.json.gz")))
    fresco = bool(v) and (ora - dt.datetime.strptime(v[-1][5:18], "%Y%m%d_%H%M").replace(tzinfo=dt.timezone.utc)).total_seconds() < 900
    if os.environ.get("FORZA_PREVISIONI") != "1" and not fresco:
        print("campi: non e' un giro di previsioni")
        return
    lat, lon, _ = casa()
    for lato in LATI:
        campo(lat, lon, lato, ora)
        manto(lat, lon, lato, ora)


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
            dati = leggi(punti, m, VAR_LARGA if larga else VAR)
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
    n = min(ORE + (ia - i0), len(tempi) - i0)
    z = [x.get("elevation") for x in dati]
    col = lambda k, h, f=1: [None if k not in x["hourly"] or x["hourly"][k][i0 + h] is None else round(x["hourly"][k][i0 + h] * f) for x in dati]
    out = {"modello": usato, "t0": tempi[i0], "ore": n, "passate": ia - i0, "G": G, "z": [None if a is None else round(a) for a in z],
           "T": [], "Td": [], "pr": [], "low": [], "nuv": [], "ws": [], "wd": [], "wg": [], "gamma": [],
           "p": [], "cape": [], "sw": [], "vis": [], "T850": []}
    for h in range(n):
        out["T"].append(col("temperature_2m", h, 10)); out["Td"].append(col("dew_point_2m", h, 10))
        out["pr"].append(col("precipitation", h, 10)); out["low"].append(col("cloud_cover_low", h))
        out["nuv"].append(col("cloud_cover", h)); out["ws"].append(col("wind_speed_10m", h))
        out["wd"].append(col("wind_direction_10m", h)); out["wg"].append(col("wind_gusts_10m", h))
        out["p"].append(col("pressure_msl", h, 10)); out["cape"].append(col("cape", h))
        out["sw"].append(col("shortwave_radiation", h)); out["vis"].append(col("visibility", h, 0.01))
        out["T850"].append(col("temperature_850hPa", h, 10))
        # carta larga: su 500 km la regressione T-quota mescolerebbe i gradienti orizzontali con quello verticale; uso quello standard
        out["gamma"].append(-6.0 if larga else round(pendenza(z, [x["hourly"]["temperature_2m"][i0 + h] for x in dati]), 2))
    os.makedirs(os.path.join(QUI, "uscita" + SUF), exist_ok=True)
    json.dump(out, open(os.path.join(QUI, "uscita" + SUF, f"campi_{lato}.json"), "w"), separators=(",", ":"))
    print(f"campi {lato} km: {usato}, {n} ore, quote celle {min(a for a in z if a is not None):.0f}-{max(a for a in z if a is not None):.0f} m, gradienti {min(out['gamma'])}..{max(out['gamma'])}")


if __name__ == "__main__":
    main()
