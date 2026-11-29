"""Confronto previsione/osservato davanti al porto di Palermo per un giorno: modelli grezzi a 10 m, profilo verticale, METAR."""
import json, sys, urllib.request
G = sys.argv[1] if len(sys.argv) > 1 else None
def get(u):
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pogoda-diagnosi"}), timeout=60))
    except Exception as e:
        print("ERR", u[:90], e); return None
def txt(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pogoda-diagnosi"}), timeout=60).read().decode()
    except Exception as e:
        return f"ERR {e}"
ROSA = ['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW']
r = lambda d: ROSA[int((d + 11.25) // 22.5) % 16] if d is not None else '-'
punti = {"porto 1nm": (38.140, 13.388), "largo 8nm": (38.25, 13.47), "Boccadifalco": (38.111, 13.313)}
modelli = "italia_meteo_arpae_icon_2i,ecmwf_ifs025,meteofrance_arome_france_hd,icon_d2,meteofrance_arome_france"
for nome, (la, lo) in punti.items():
    u = (f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly=wind_speed_10m,wind_direction_10m,temperature_2m"
         f"&models={modelli}&wind_speed_unit=kn&timezone=UTC&start_date={G}&end_date={G}")
    d = get(u)
    if not d: continue
    h = d["hourly"]; print(f"\n== {nome} {la},{lo} (10 m, kn, da) ==")
    ms = [m for m in modelli.split(",") if f"wind_speed_10m_{m}" in h]
    print("ora  " + "  ".join(f"{m[:18]:>18}" for m in ms))
    for i, t in enumerate(h["time"]):
        if not 5 <= int(t[11:13]) <= 16: continue
        cel = []
        for m in ms:
            s, dd, tt = h[f"wind_speed_10m_{m}"][i], h[f"wind_direction_10m_{m}"][i], h[f"temperature_2m_{m}"][i]
            cel.append("               -" if s is None else f"{s:4.0f} {r(dd):>3} {dd:3.0f} {tt:4.1f}C")
        print(t[11:16], "  ".join(cel))
# profilo verticale sul golfo (inversione? vento in quota?)
la, lo = 38.140, 13.388
liv = [1000, 975, 950, 925, 900, 850]
for m in ["italia_meteo_arpae_icon_2i", "ecmwf_ifs025"]:
    v = ",".join(f"wind_speed_{p}hPa,wind_direction_{p}hPa,temperature_{p}hPa,geopotential_height_{p}hPa" for p in liv)
    d = get(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly={v},temperature_2m,surface_pressure,boundary_layer_height&models={m}&wind_speed_unit=kn&timezone=UTC&start_date={G}&end_date={G}")
    if not d: continue
    h = d["hourly"]; print(f"\n== profilo {m} ==  (vento kn/da, T C, quota m)")
    for i, t in enumerate(h["time"]):
        if int(t[11:13]) not in (6, 8, 10, 12): continue
        s = " | ".join(f"{p}:{(h.get(f'wind_speed_{p}hPa') or [None]*24)[i] or 0:.0f}/{r((h.get(f'wind_direction_{p}hPa') or [None]*24)[i])} {(h.get(f'temperature_{p}hPa') or [None]*24)[i]}C {(h.get(f'geopotential_height_{p}hPa') or [None]*24)[i]}m" for p in liv)
        print(t[11:16], f"T2m {h['temperature_2m'][i]} ps {h['surface_pressure'][i]} BLH {(h.get('boundary_layer_height') or [None]*24)[i]}", "\n      ", s)
print("\n== METAR ==")
print(txt("https://aviationweather.gov/api/data/metar?ids=LICJ,LICP,LICT&hours=14"))
# vento osservato da stazioni sinottiche/costiere via Open-Meteo? no: provo Meteostat-free (non c'e'), quindi solo METAR
