"""L'ingresso di Phoenician Forecast (forecast/): per ogni area due facce, «Paese per paese» e «Mare».   python3 sicilia/ingresso.py _site
Le aree sono in aree.py e carta.SITI: una nuova si aggiunge li' e in AREE qui sotto. Le figure sono quelle delle pagine «Paesi»."""
import hashlib
import os
import shutil
import sys

import carta

QUI = os.path.dirname(os.path.abspath(__file__))
sito = sys.argv[1]
u = os.path.join(sito, "forecast")
os.makedirs(u, exist_ok=True)
css = open(os.path.join(QUI, "pagina", "stile.css"), "rb").read()
open(os.path.join(u, "stile.css"), "wb").write(css)
for f in ("garamond.woff2", "garamond-i.woff2"):
    shutil.copy(os.path.join(carta.PAG, f), u)

AREE = [("sicilia", "sicilia", "Sicilia", "Tutti i 391 comuni, le Eolie, le Egadi, Ustica e Pantelleria.", "Tutti i comuni dell’isola"),
        ("ligure", "mar-ligure", "Mar Ligure", "Liguria e Toscana, l’Elba, la Corsica del nord.", "Tutti gli 856 comuni dell’area")]
schede = ""
for k, d, n, descr, paesi in AREE:
    if not os.path.exists(os.path.join(sito, d, "index.html")):
        print("ingresso: manca", d); continue
    fig = ""
    try:
        shutil.copy(os.path.join(sito, d, "c", "area.webp"), os.path.join(u, k + ".webp"))
        ora = open(os.path.join(sito, d, "c", "ora.txt")).read().strip()
        fig = f'<a class="fig" href="../{d}/carta/" tabindex="-1" aria-hidden="true"><img src="{k}.webp?{hashlib.md5(open(os.path.join(u, k + ".webp"), "rb").read()).hexdigest()[:8]}" alt="" width="1080" height="820"><span>Vento, ore {ora}</span></a>'
    except OSError as x:
        print("ingresso: figura di", n, x)
    schede += (f'<section class="aria">{fig}<div class="tx"><h2>{n}</h2><p class="s2">{descr}</p><div class="due"><a href="../{d}/"><b>Paese per paese</b><span>{paesi}, ora per ora</span></a>'
               f'<a class="ma" href="../{d}/carta/"><b>Mare</b><span>La carta del vento e delle onde, in nodi</span></a></div></div></section>')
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
<section style="padding-top:6px"><h1>Il vento, a un chilometro</h1><p class="s2" style="margin:6px 0 0">Scegli l’area, e poi se ti serve il tempo in un paese o il vento in mare.</p></section>
<div class="arie">{schede}</div>
</main>
<footer><b>Non è un servizio ufficiale.</b> Phoenician è un modello sperimentale: per le allerte vale solo la <a href="https://mappe.protezionecivile.gov.it/it/mappe-rischi/bollettino-di-criticita/">Protezione Civile</a>. Dati di partenza: ECMWF (CC BY 4.0).</footer>
</body>
</html>''')
print("ingresso: fatto")
