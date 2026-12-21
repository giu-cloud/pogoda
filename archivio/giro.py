"""Giro d'archivio. A ogni giro: osservazioni IMGW entro 60 km.
Ai giri delle 02, 08, 14, 20 UTC (o a mano): anche le previsioni di tutti i modelli sul punto.
Salva file compressi in archivio/dati/AAAA-MM/. Solo libreria standard: nessuna installazione."""
import datetime as dt, gzip, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import casa, scarica_json, km, pulisci, SCELTI, url_previsione, SUF

RAGGIO_KM = 60
QUI = os.path.dirname(__file__)


def salva(percorso, oggetto):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    with gzip.open(percorso, "wt", encoding="utf-8") as f:
        json.dump(oggetto, f, ensure_ascii=False, separators=(",", ":"))


def osservazioni(lat, lon):
    fuori = {"stazioni": [], "sinottiche": [], "errori": []}
    stato, dati = scarica_json("https://danepubliczne.imgw.pl/api/data/meteo")
    if stato == 200 and isinstance(dati, list):
        for s in dati:
            try:
                d = km(lat, lon, float(s["lat"]), float(s["lon"]))
            except Exception:
                continue
            if d <= RAGGIO_KM:
                s["distanza_km"] = round(d)
                fuori["stazioni"].append(s)
    else:
        fuori["errori"].append(f"meteo: {dati}")
    stato, dati = scarica_json("https://danepubliczne.imgw.pl/api/data/synop")
    if stato == 200 and isinstance(dati, list):
        nomi = ("Nowy Sącz", "Krosno", "Tarnów", "Lesko", "Zakopane", "Kasprowy Wierch", "Rzeszów", "Przemyśl", "Sanok")
        fuori["sinottiche"] = [s for s in dati if s.get("stacja") in nomi]
    else:
        fuori["errori"].append(f"synop: {dati}")
    return fuori


def previsioni(lat, lon):
    elenco = SCELTI
    fuori = {}
    def leggi(modello):
        stato, dati = scarica_json(url_previsione(lat, lon, modello, giorni=10, extra="&past_days=2"), timeout=30, tentativi=3)
        if stato == 200 and isinstance(dati, dict) and "hourly" in dati:
            # tolgo le coordinate: nel file resta solo la quota della cella
            return {"quota_cella": dati.get("elevation"), "hourly": dati["hourly"]}
        return {"errore": pulisci(dati, lat, lon)[:300]}
    for modello in elenco:
        fuori[modello] = leggi(modello)
    # secondo passaggio per i modelli caduti per un guasto di rete passeggero
    for modello in [m for m, v in fuori.items() if "errore" in v and "HTTP 400" not in v["errore"]]:
        fuori[modello] = leggi(modello)
    return fuori


# Insiemi (molte previsioni leggermente diverse dello stesso modello): servono per la seconda settimana e per dire
# quanto ci si puo' fidare. Nome API: (peso del sistema, descrizione). Un sistema che non risponde viene saltato.
INSIEMI = {"ecmwf_ifs025": 0.5, "gfs05": 0.3, "gem_global": 0.2}
VAR_INS = ["temperature_2m", "wind_speed_10m", "wind_gusts_10m", "precipitation", "cloud_cover"]
FUSO = None


def quantile_pesato(coppie, p):
    """coppie = [(valore, peso)]: quantile p (0..1) con interpolazione tra i punti medi."""
    c = sorted((v, w) for v, w in coppie if v is not None and w > 0)
    if not c:
        return None
    tot = sum(w for _, w in c)
    if len(c) == 1:
        return c[0][0]
    acc, cum = 0.0, []
    for v, w in c:
        cum.append((acc + w / 2) / tot)
        acc += w
    if p <= cum[0]:
        return c[0][0]
    if p >= cum[-1]:
        return c[-1][0]
    for i in range(1, len(c)):
        if p <= cum[i]:
            f = (p - cum[i - 1]) / (cum[i] - cum[i - 1])
            return c[i - 1][0] + f * (c[i][0] - c[i - 1][0])


def membri(h, var):
    """Le serie dei membri di una variabile: il nome puo' avere _memberNN e/o il nome del modello."""
    return [v for k, v in h.items() if k != "time" and (k == var or k.startswith(var + "_"))]


def giorni_membro(tempi, serie, quota, zc):
    """Per un membro: statistiche di ogni giorno locale. serie = dict variabile -> lista oraria."""
    global FUSO
    from zoneinfo import ZoneInfo
    FUSO = FUSO or ZoneInfo("Europe/Warsaw")
    corr = 0.0 if quota is None or zc is None else -0.0065 * (quota - zc)
    per = {}
    for i, t in enumerate(tempi):
        d = dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc).astimezone(FUSO).date().isoformat()
        T = (serie["temperature_2m"] or [None] * len(tempi))[i]
        v = (serie["wind_speed_10m"] or [None] * len(tempi))[i]
        g = (serie["wind_gusts_10m"] or [None] * len(tempi))[i] if serie.get("wind_gusts_10m") else None
        pr = (serie["precipitation"] or [None] * len(tempi))[i]
        nu = (serie["cloud_cover"] or [None] * len(tempi))[i] if serie.get("cloud_cover") else None
        r = per.setdefault(d, {"T": [], "v": [], "g": [], "pr": 0.0, "sn": 0.0, "np": 0, "nu": []})
        if nu is not None:
            r["nu"].append(nu)
        if T is not None:
            Tc = T + corr
            r["T"].append(Tc)
            if pr:
                rapp = 1.0 if Tc >= 0 else min(2.0, 1.0 - Tc * 0.1)
                r["sn"] += pr * rapp if Tc <= 1.0 else (pr * 0.5 if Tc <= 2.5 else 0.0)
        if v is not None:
            r["v"].append(v * 3.6)
        if g is not None:
            r["g"].append(g * 3.6)
        if pr is not None:
            r["pr"] += pr
            r["np"] += 1
    fuori = {}
    for d, r in per.items():
        if len(r["T"]) < 6:
            continue
        fuori[d] = {"tx": max(r["T"]), "tn": min(r["T"]), "tm": sum(r["T"]) / len(r["T"]),
                    "v": max(r["v"]) if r["v"] else None, "g": max(r["g"]) if r["g"] else None,
                    "pr": r["pr"], "sn": r["sn"], "nu": sum(r["nu"]) / len(r["nu"]) if r["nu"] else None}
    return fuori


def lungo(lat, lon, quota):
    """Quindici giorni da insiemi ECMWF, GFS e GEM: per ogni giorno locale i quantili (10, 50, 90%) di massima, minima,
    vento, raffica, pioggia, neve; probabilita' di pioggia e neve; confronto tra prima e seconda settimana.
    Si salvano solo i riassunti (pochi KB), non i membri."""
    sistemi = {}
    for nome, peso in INSIEMI.items():
        url = (f"https://ensemble-api.open-meteo.com/v1/ensemble?latitude={lat}&longitude={lon}&hourly={','.join(VAR_INS)}"
               f"&models={nome}&forecast_days=16&timezone=UTC&wind_speed_unit=ms&elevation=nan")
        stato, dati = scarica_json(url, timeout=45, tentativi=2)
        if stato != 200 or not isinstance(dati, dict) or "hourly" not in dati:
            print(f"insieme {nome}: non letto ({pulisci(dati, lat, lon)[:160]})")
            continue
        h = dati["hourly"]
        tempi = h.get("time") or []
        zc = dati.get("elevation")
        T, V, G, P, NU = (membri(h, v) for v in VAR_INS)
        n = len(T)
        if n < 5 or not tempi:
            print(f"insieme {nome}: solo {n} membri, salto")
            continue
        mem = []
        for k in range(n):
            serie = {"temperature_2m": T[k], "wind_speed_10m": V[k] if k < len(V) else None,
                     "wind_gusts_10m": G[k] if k < len(G) else None, "precipitation": P[k] if k < len(P) else None,
                     "cloud_cover": NU[k] if k < len(NU) else None}
            if serie["wind_speed_10m"] is None or serie["precipitation"] is None:
                continue
            mem.append(giorni_membro(tempi, serie, quota, zc))
        sistemi[nome] = {"peso": peso, "membri": mem}
        print(f"insieme {nome}: {len(mem)} membri, {len(tempi)} ore")
    if not sistemi:
        return None
    # pesi: ogni sistema vale il suo peso, diviso tra i suoi membri
    voci = []
    for s in sistemi.values():
        w = s["peso"] / max(1, len(s["membri"]))
        voci += [(m, w) for m in s["membri"]]
    tutti = sorted({d for m, _ in voci for d in m})

    def q(campo, d, ps, soglia=None):
        c = [(m[d][campo], w) for m, w in voci if d in m and m[d].get(campo) is not None]
        if not c:
            return None
        if soglia is not None:
            tot = sum(w for _, w in c)
            return round(sum(w for v, w in c if v >= soglia) / tot, 2) if tot else None
        return [None if x is None else round(x, 1) for x in (quantile_pesato(c, p) for p in ps)]
    giorni = []
    for d in tutti:
        n = sum(1 for m, _ in voci if d in m)
        if n < 10:
            continue
        giorni.append({"d": d, "n": n, "tx": q("tx", d, (.1, .5, .9)), "tn": q("tn", d, (.1, .5, .9)), "tm": q("tm", d, (.1, .5, .9)),
                       "v": q("v", d, (.1, .5, .9)), "g": q("g", d, (.5, .9)), "pr": q("pr", d, (.5, .9)),
                       "pp": q("pr", d, None, 1.0), "sn": q("sn", d, (.5, .9)), "pn": q("sn", d, None, 1.0),
                       "nu": (q("nu", d, (.5,)) or [None])[0]})
    # prima e seconda settimana, membro per membro (cosi' il confronto e' coerente dentro lo stesso scenario)
    sett = None
    if len(tutti) >= 14:
        w1, w2 = tutti[:7], tutti[7:14]
        def agg(m, ds):
            t = [m[d]["tm"] for d in ds if d in m]
            v = [m[d]["v"] for d in ds if d in m and m[d]["v"] is not None]
            p = [m[d]["pr"] for d in ds if d in m]
            return (sum(t) / len(t), sum(v) / len(v) if v else None, sum(p)) if len(t) >= 5 and len(p) >= 5 else None
        dT, dV, dP, a1, a2 = [], [], [], [], []
        for m, w in voci:
            x, y = agg(m, w1), agg(m, w2)
            if x and y:
                dT.append((y[0] - x[0], w))
                if x[1] is not None and y[1] is not None:
                    dV.append((y[1] - x[1], w))
                dP.append((y[2] - x[2], w))
                a1.append((x, w)); a2.append((y, w))
        if dT:
            tot = lambda L: sum(w for _, w in L)
            sett = {"dT": [round(quantile_pesato(dT, p), 1) for p in (.1, .5, .9)], "T_su": round(sum(w for v, w in dT if v > 0) / tot(dT), 2),
                    "dV": [round(quantile_pesato(dV, p), 1) for p in (.1, .5, .9)] if dV else None, "V_su": round(sum(w for v, w in dV if v > 0) / tot(dV), 2) if dV else None,
                    "dP": [round(quantile_pesato(dP, p), 1) for p in (.1, .5, .9)], "P_su": round(sum(w for v, w in dP if v > 0) / tot(dP), 2),
                    "T1": round(quantile_pesato([(x[0], w) for x, w in a1], .5), 1), "T2": round(quantile_pesato([(y[0], w) for y, w in a2], .5), 1),
                    "P1": round(quantile_pesato([(x[2], w) for x, w in a1], .5), 1), "P2": round(quantile_pesato([(y[2], w) for y, w in a2], .5), 1),
                    "V1": round(quantile_pesato([(x[1], w) for x, w in a1 if x[1] is not None], .5), 1) if dV else None,
                    "V2": round(quantile_pesato([(y[1], w) for y, w in a2 if y[1] is not None], .5), 1) if dV else None,
                    "da": w1[0], "d2": w2[0], "a": w2[-1]}
    return {"sistemi": {k: len(v["membri"]) for k, v in sistemi.items()},
            "giorni": giorni, "sett": sett}


def main():
    lat, lon, quota_casa = casa()
    ora = dt.datetime.now(dt.timezone.utc)
    cartella = os.path.join(QUI, "dati" + SUF, ora.strftime("%Y-%m"))
    marca = ora.strftime("%Y%m%d_%H%M")
    oss = osservazioni(lat, lon)
    salva(os.path.join(cartella, f"oss_{marca}.json.gz"), {"letto_utc": ora.isoformat(), **oss})
    print(f"osservazioni: {len(oss['stazioni'])} stazioni, {len(oss['sinottiche'])} sinottiche, errori {len(oss['errori'])}")
    forza = os.environ.get("FORZA_PREVISIONI") == "1"
    # GitHub fa partire i giri anche 45 minuti dopo l'orario: non mi fido dell'ora, guardo l'eta' dell'ultimo file
    import glob
    vecchi = sorted(os.path.basename(f) for f in glob.glob(os.path.join(QUI, "dati" + SUF, "*", "prev_*.json.gz")))
    eta_h = 99.0
    if vecchi:
        ultimo = dt.datetime.strptime(vecchi[-1][5:18], "%Y%m%d_%H%M").replace(tzinfo=dt.timezone.utc)
        eta_h = (ora - ultimo).total_seconds() / 3600
    if forza or eta_h >= 5.0:
        prev = previsioni(lat, lon)
        salva(os.path.join(cartella, f"prev_{marca}.json.gz"), {"letto_utc": ora.isoformat(), "modelli": prev})
        buoni = [m for m, v in prev.items() if "hourly" in v]
        print(f"previsioni: {len(buoni)} modelli su {len(prev)}")
    # insiemi: due volte al giorno bastano (ECMWF esce alle 00 e alle 12 UTC)
    vecchi_l = sorted(os.path.basename(f) for f in glob.glob(os.path.join(QUI, "dati" + SUF, "*", "lungo_*.json.gz")))
    eta_l = 99.0
    if vecchi_l:
        ultimo_l = dt.datetime.strptime(vecchi_l[-1][6:19], "%Y%m%d_%H%M").replace(tzinfo=dt.timezone.utc)
        eta_l = (ora - ultimo_l).total_seconds() / 3600
    if forza or eta_l >= 10.5:
        try:
            lun = lungo(lat, lon, quota_casa)
        except Exception as ex:
            lun = None
            print("insiemi: errore", type(ex).__name__, pulisci(ex, lat, lon)[:200])
        if lun:
            salva(os.path.join(cartella, f"lungo_{marca}.json.gz"), {"letto_utc": ora.isoformat(), **lun})
            print(f"insiemi: {len(lun['giorni'])} giorni, sistemi {lun['sistemi']}")
    if oss["errori"] and not oss["stazioni"]:
        sys.exit("Nessuna osservazione letta")


if __name__ == "__main__":
    main()
