"""Verifica di sola lettura (temporanea): formati di allerte IMGW, mappe EUMETSAT e carta dei fronti DWD."""
import json, os, re, sys, urllib.request
U = sys.argv[1]; os.makedirs(U, exist_ok=True)
def g(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pogoda (deposito giu-cloud/pogoda)"}), timeout=90) as r:
        return r.headers.get("Content-Type"), r.headers.get("Last-Modified"), r.read()
R = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); R.append(s)
for k in ("warningsmeteo", "warningshydro"):
    try:
        t, m, b = g("https://danepubliczne.imgw.pl/api/data/" + k); p(k, t, len(b)); open(f"{U}/{k}.json", "wb").write(b)
    except Exception as ex: p(k, "ERR", ex)
try:
    t, m, b = g("https://view.eumetsat.int/geoserver/wms?service=WMS&version=1.3.0&request=GetCapabilities"); x = b.decode("utf8", "replace"); p("cap", len(b))
    for q in re.split(r"<Layer[ >]", x):
        n = re.search(r"<Name>([^<]+)</Name>", q); ti = re.search(r"<Title>([^<]*)</Title>", q); d = re.search(r'<Dimension name="time"[^>]*default="([^"]+)"', q)
        if n and re.search(r"mtg|msg_fes|li_|snow|h[0-9]+", n.group(1), re.I): p("LAYER", n.group(1), "|", ti.group(1) if ti else "", "|", d.group(1) if d else "")
except Exception as ex: p("cap ERR", ex)
BB = "46.8,11.0,56.0,27.5"
for n in ("mtg_fd:rgb_geocolour", "mtg_fd:li_afa", "mtg_fd:ir105_hrfi", "msg_fes:rgb_eview"):
    try:
        t, m, b = g(f"https://view.eumetsat.int/geoserver/wms?service=WMS&version=1.3.0&request=GetMap&layers={n},backgrounds:ne_boundary_lines_land&styles=&crs=EPSG:4326&bbox={BB}&width=900&height=780&format=image/png&transparent=true")
        p("MAP", n, t, len(b)); open(f"{U}/{n.replace(':','_')}.png", "wb").write(b)
    except Exception as ex: p("MAP", n, "ERR", ex)
for d in ("", "analysis/"):
    try:
        t, m, b = g("https://opendata.dwd.de/weather/charts/" + d); 
        for h in re.findall(r'href="([^"]+)"', b.decode()): p("DWD", d, h)
    except Exception as ex: p("DWD", d, "ERR", ex)
open(f"{U}/registro.txt", "w").write("\n".join(R))
