"""Che cosa si puo' leggere per la neve in Sicilia: campi di ICON-2I, ECMWF, archivio della stagione, immagini Sentinel-2."""
import datetime as dt, json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}
def leggi(u, t=90, dati=None, testa=None):
    return urllib.request.urlopen(urllib.request.Request(u, data=dati, headers={**UA, **(testa or {})}), timeout=t).read()
ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
R = "https://meteohub.agenziaitaliameteo.it/nwp/"
try:
    print("nwp:", re.findall(r'href="([^"?/]+)/?"', leggi(R).decode()))
except Exception as e:
    print("nwp", e)
for k in range(4):
    c = ora - dt.timedelta(hours=12 * k); c = c.replace(hour=c.hour // 12 * 12)
    try:
        v = re.findall(r'href="([^"?/]+)/?"', leggi(f"{R}ICON-2I_SURFACE_PRESSURE_LEVELS/{c:%Y%m%d%H}/").decode()); print("ICON-2I", f"{c:%Y%m%d%H}", v)
        for x in v:
            if re.search("HSURF|H_SNOW|W_SNOW|CLC|ASWD|ALWD|ATHB|SNOW|RAIN|T_G|TD_2M|FR_LAND|GRAU", x):
                print("  ", x, re.findall(r'href="([^"?/]+)"', leggi(f"{R}ICON-2I_SURFACE_PRESSURE_LEVELS/{c:%Y%m%d%H}/{x}/").decode())[:4])
        break
    except Exception as e:
        print("ICON-2I", c, e)
for k in range(1, 4):
    c = ora - dt.timedelta(hours=12 * k); c = c.replace(hour=c.hour // 12 * 12)
    try:
        for ris, suf, passo in (("0p1", "-sfc", 24), ("0p1", "-sfc", 0), ("0p25", "", 192), ("0p25", "", 0)):
            r = [json.loads(x) for x in leggi(f"https://data.ecmwf.int/forecasts/{c:%Y%m%d}/{c:%H}z/ifs/{ris}/oper/{c:%Y%m%d%H}0000-{passo}h-oper-fc{suf}.index").decode().splitlines()]
            print("ECMWF", ris, passo, sorted({x["param"] for x in r if x.get("levtype") == "sfc"}))
        break
    except Exception as e:
        print("ECMWF", c, e)
V = "temperature_2m,dew_point_2m,precipitation,cloud_cover_low,cloud_cover,wind_speed_10m,shortwave_radiation,snow_depth,snowfall"
for m in ("italia_meteo_arpae_icon_2i", "icon_eu"):
    for u in ("https://api.open-meteo.com/v1/forecast?past_days=61&forecast_days=1", f"https://historical-forecast-api.open-meteo.com/v1/forecast?start_date=2025-11-01&end_date=2026-04-15"):
        try:
            d = json.loads(leggi(f"{u}&latitude=37.755,37.872&longitude=14.995,14.03&hourly={V}&models={m}&timezone=UTC&elevation=nan,nan&cell_selection=nearest"))
            for q in d:
                h = q["hourly"]; t = h["time"]
                print(m, u[8:30], q["latitude"], q["longitude"], "quota", q["elevation"], t[0], t[-1], {k: (sum(x is not None for x in v), None if not any(x is not None for x in v) else round(max(x for x in v if x is not None), 2)) for k, v in h.items() if k != "time"})
        except Exception as e:
            print(m, u[8:30], type(e).__name__, str(e)[:200], getattr(e, "read", lambda: b"")()[:200])
for a, b in (("2025-12-01", "2026-04-15"), ("2026-11-15", "2027-01-01")):
    try:
        q = json.dumps({"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [14.05, 37.87]}, "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z", "limit": 100}).encode()
        d = json.loads(leggi("https://earth-search.aws.element84.com/v1/search", dati=q, testa={"Content-Type": "application/json"}))
        print("Sentinel-2", a, b, [(f["id"], round(f["properties"]["eo:cloud_cover"]), round(f["properties"].get("s2:snow_ice_percentage", -1), 1)) for f in d["features"] if f["properties"]["eo:cloud_cover"] < 45])
        if d["features"]: print(list(d["features"][0]["assets"])[:40], d["features"][0]["assets"]["scl"]["href"])
    except Exception as e:
        print("Sentinel-2", type(e).__name__, e)
