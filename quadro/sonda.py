"""Verifica di sola lettura (temporanea): formati di allerte IMGW, mappe EUMETSAT e carta dei fronti DWD."""
import json, os, re, sys, urllib.request
U = sys.argv[1]; os.makedirs(U, exist_ok=True)
def g(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pogoda (deposito giu-cloud/pogoda)"}), timeout=30) as r:
        return r.headers.get("Content-Type"), r.headers.get("Last-Modified"), r.read()
R = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); R.append(s)
for n,u in (("dwd1","https://www.dwd.de/DWD/wetter/wv_spez/hobbymet/wetterkarten/bwk_bodendruck_na_ana.png"),("dwd2","https://opendata.dwd.de/weather/charts/analysis/"),("dwd3","https://opendata.dwd.de/README.txt"),("fu","https://www.met.fu-berlin.de/de/wetter/maps/anabwkna.gif"),("ukmo","https://www.weathercharts.org/ukmomslp.htm"),("leg","https://view.eumetsat.int/geoserver/wms?service=WMS&version=1.3.0&request=GetLegendGraphic&format=image/png&layer=mtg_fd:li_afa")):
    try:
        t,m,b=g(u); p(n,t,m,len(b)); open(f"{U}/{n}.bin","wb").write(b)
    except Exception as ex: p(n,"ERR",ex)
open(f"{U}/registro.txt", "w").write("\n".join(R))
