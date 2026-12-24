"""Che cosa offrono oggi le fonti: variabili di ICON-2I su MeteoHub e parametri di superficie di ECMWF 0,1° e 0,25°."""
import datetime as dt, json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}
def leggi(u, t=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
ora = dt.datetime.utcnow()
R = "https://meteohub.agenziaitaliameteo.it/nwp/ICON-2I_SURFACE_PRESSURE_LEVELS"
for k in range(5):
    c = (ora - dt.timedelta(hours=12 * k)).replace(hour=(ora - dt.timedelta(hours=12 * k)).hour // 12 * 12)
    try:
        h = leggi(f"{R}/{c:%Y%m%d%H}/").decode()
        v = re.findall(r'href="([^"?/]+)/?"', h); print("ICON-2I", f"{c:%Y%m%d%H}", v)
        for x in v:
            if re.search("LPI|CAPE|TOT_PREC|CLCT|T_2M|PMSL|VMAX|U_10M", x):
                print("  ", x, re.findall(r'href="([^"?/]+)"[^\n]*', leggi(f"{R}/{c:%Y%m%d%H}/{x}/").decode())[:4])
        break
    except Exception as e:
        print("ICON-2I", c, e)
for k in range(1, 5):
    c = (ora - dt.timedelta(hours=12 * k)); c = c.replace(hour=c.hour // 12 * 12)
    ok = 0
    for ris, suf, passo in (("0p1", "-sfc", 24), ("0p1", "-sfc", 144), ("0p25", "", 24), ("0p25", "", 192)):
        u = f"https://data.ecmwf.int/forecasts/{c:%Y%m%d}/{c:%H}z/ifs/{ris}/oper/{c:%Y%m%d%H}0000-{passo}h-oper-fc{suf}.index"
        try:
            r = [json.loads(x) for x in leggi(u).decode().splitlines()]
            print(u.split("/")[-1], ris, {x["param"]: round(x["_length"] / 1e6, 2) for x in r if x.get("levtype") == "sfc"}); ok += 1
        except Exception as e:
            print(ris, passo, c, e)
    if ok >= 3: break
