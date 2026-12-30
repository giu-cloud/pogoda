"""L'ingresso di Phoenician Forecast (forecast/) e la carta del Mar Ligure (mar-ligure/).   python3 sicilia/ingresso.py _site
Le aree sono in carta.SITI: una nuova si aggiunge li' e in AREE qui sotto. Le figure sono carte ferme gia' disegnate."""
import datetime as dt
import hashlib
import os
import shutil
import sys
import urllib.request
from zoneinfo import ZoneInfo

import carta

QUI = os.path.dirname(os.path.abspath(__file__))
sito = sys.argv[1]
carta.monta(os.path.join(sito, "mar-ligure"), "ligure")
u = os.path.join(sito, "forecast")
os.makedirs(u, exist_ok=True)
css = open(os.path.join(QUI, "pagina", "stile.css"), "rb").read()
open(os.path.join(u, "stile.css"), "wb").write(css)
for f in ("garamond.woff2", "garamond-i.woff2"):
    shutil.copy(os.path.join(carta.PAG, f), u)

ora = {}
try:   # la Sicilia: la figura che c'e' gia' nelle sue pagine
    shutil.copy(os.path.join(sito, "sicilia", "c", "sicilia.webp"), os.path.join(u, "sicilia.webp"))
    ora["sicilia"] = open(os.path.join(sito, "sicilia", "c", "ora.txt")).read().strip()
except OSError as x:
    print("ingresso: figura della Sicilia:", x)
adesso = dt.datetime.now(dt.timezone.utc)
for k in (0, -1, 1):   # il Mar Ligure: quella dell'ora di adesso
    t = adesso + dt.timedelta(hours=k)
    try:
        open(os.path.join(u, "ligure.webp"), "wb").write(urllib.request.urlopen(f"{carta.GREZZO}ligure/viste/{t:%Y%m%d%H}.webp", timeout=40).read())
        ora["ligure"] = str(t.astimezone(ZoneInfo("Europe/Rome")).hour)
        break
    except Exception as x:
        print("ingresso: figura del Mar Ligure:", x)

AREE = [("sicilia", "../sicilia/", "Sicilia", "Il tempo di tutti i 391 comuni, ora per ora, e la carta del vento con le isole."),
        ("ligure", "../mar-ligure/", "Mar Ligure", "La carta del vento da Savona all’Argentario, con l’Elba e la Corsica del nord.")]
schede = "".join(f'<a class="aria" href="{h}">' + (f'<img src="{k}.webp?{hashlib.md5(open(os.path.join(u, k + ".webp"), "rb").read()).hexdigest()[:8]}" alt="Carta del vento, {n}, ore {ora[k]}" width="720" height="576">' if k in ora else "")
                 + f'<div><b>{n}</b><span class="s2">{d}</span>' + (f'<span class="s3">Vento alle ore {ora[k]}</span>' if k in ora else "") + "</div></a>" for k, h, n, d in AREE)
descr = "Il vento a un chilometro di dettaglio, ora per ora: Sicilia e Mar Ligure."
open(os.path.join(u, "index.html"), "w", encoding="utf-8").write(f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Phoenician Forecast</title>
<meta name="description" content="{descr}">
<meta property="og:title" content="Phoenician Forecast"><meta property="og:description" content="{descr}"><meta property="og:locale" content="it_IT">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#FBF8F1">
<link rel="stylesheet" href="stile.css?{hashlib.md5(css).hexdigest()[:8]}">
</head>
<body class="home">
<header class="t"><span class="nome">Phoenician Forecast</span></header>
<main id="c" style="max-width:980px;margin:0 auto">
<section style="padding-top:6px"><h1>Il vento, a un chilometro</h1><p class="s2" style="margin:6px 0 0">Scegli l’area.</p></section>
<section><div class="arie">{schede}</div></section>
</main>
<footer><b>Non è un servizio ufficiale.</b> Phoenician è un modello sperimentale: per le allerte vale solo la <a href="https://mappe.protezionecivile.gov.it/it/mappe-rischi/bollettino-di-criticita/">Protezione Civile</a>. Dati di partenza: ECMWF (CC BY 4.0).</footer>
</body>
</html>''')
print("ingresso: fatto,", ora)
