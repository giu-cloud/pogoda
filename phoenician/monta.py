"""Mette insieme il sito di Phoenician Forecast.
  python3 phoenician/monta.py USCITA BASE_URL DATI_URL     (BASE_URL e DATI_URL: dove la pagina trova carta e modelli)"""
import hashlib, os, shutil, sys
QUI = os.path.dirname(os.path.abspath(__file__))
usc, base, dati = sys.argv[1:4]
shutil.copytree(os.path.join(QUI, "pagina"), usc, dirs_exist_ok=True)
f = os.path.join(usc, "index.html")
h = open(f, encoding="utf-8").read()
h = h.replace('window.PF = {base: "base/", dati: "dati/"}', f'window.PF = {{base: "{base}", dati: "{dati}"}}')
for x in ("app.css", "app.js", "carta.js", "leaflet.js", "leaflet.css"):   # la versione nel nome: chi ha gia' aperto la pagina non resta con quella vecchia
    v = hashlib.md5(open(os.path.join(usc, x), "rb").read()).hexdigest()[:8]
    h = h.replace(f'"{x}"', f'"{x}?{v}"')
open(f, "w", encoding="utf-8").write(h)
