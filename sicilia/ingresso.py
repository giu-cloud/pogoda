"""Gli ingressi dei due siti, tenuti separati (Giano, 30/12 sera), e le carte del secondo.   python3 sicilia/ingresso.py _site
  forecast/  Phoenician Forecast: il tempo, per tutti. Le aree sono sicilia/ e mar-ligure/ (pagine scritte dal giro "sicilia").
  mare/      Phoenician Forecast, vento e mare: vento e onde, in nodi. Le carte sono mare/sicilia/ e mare/mar-ligure/.
Un'area nuova si aggiunge in aree.py, carta.SITI, carta.MARE e in AREE qui sotto."""
import hashlib
import os
import shutil
import sys
import urllib.request

import carta

QUI = os.path.dirname(os.path.abspath(__file__))
sito = sys.argv[1]
md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()[:8]
carta.aree_nuove()
for k, d in carta.MARE:
    carta.monta(os.path.join(sito, "mare", d), k, "mare")

# area, cartella, nome nel sito del tempo e sua riga, nome nel sito del mare e sua riga
AREE = [("sicilia", "sicilia", "Sicilia", "391 comuni, con le Eolie, le Egadi, Ustica e Pantelleria.", "Sicilia", "Con le Eolie, le Egadi, Ustica e Pantelleria."),
        ("ligure", "mar-ligure", "Liguria e Toscana", "856 comuni, con l’Elba e la Corsica del nord.", "Mar Ligure", "Da Savona all’Argentario, con l’Elba e la Corsica del nord.")]
# le aree della fabbrica: solo vento e mare (le pagine dei comuni si fanno a mano, vedi il manuale)
NUOVE = [(k, d, None, None, carta.SITI[k]["nome"], carta.SITI[k]["riga"]) for k, d in carta.MARE if "maglie" in carta.SITI[k]]
SITI = [("forecast", "Phoenician Forecast", "Che tempo fa", "Ora per ora, in ogni comune. Scegli dove.", "area-t.webp", "Temperatura", lambda d: f"../{d}/", 'Per chi va in mare: <a href="../mare/">vento e mare</a>.'),
        ("mare", "Phoenician Forecast, vento e mare", "Vento e onde, ora per ora", "In nodi, con il vento calcolato a un chilometro.", "area.webp", "Vento", lambda d: f"{d}/", 'Per la terraferma: <a href="../forecast/">il tempo nei comuni</a>.')]
for cart, nome, h1, sotto, figura, che, link, altro in SITI:
    u = os.path.join(sito, cart)
    os.makedirs(u, exist_ok=True)
    shutil.copy(os.path.join(QUI, "pagina", "stile.css"), u)
    for f in ("garamond.woff2", "garamond-i.woff2"):
        shutil.copy(os.path.join(carta.PAG, f), u)
    schede = ""
    for k, d, nt, rt, nm, rm in AREE + (NUOVE if cart == "mare" else []):
        n, riga = (nm, rm) if cart == "mare" else (nt, rt)
        if nt is None:   # figura fatta dal giro aree, nel ramo dei dati
            fig = ""
            try:
                p = lambda f: urllib.request.urlopen(f"{carta.GREZZO}area-{k}/fig/{f}", timeout=30).read()
                x, ora = p("area.webp"), p("ora.txt").decode()
                open(os.path.join(u, k + ".webp"), "wb").write(x)
                fig = f'<span class="fig"><img src="{k}.webp?{hashlib.md5(x).hexdigest()[:8]}" alt="" width="1080" height="820"><span>{che}, ore {ora}</span></span>'
            except Exception as e:
                print("ingresso: figura di", n, e)
            schede += f'<a class="aria" href="{link(d)}">{fig}<span class="tx"><b>{n}</b><span class="s2">{riga}</span></span></a>'
            continue
        if not os.path.exists(os.path.join(sito, d, "index.html")):
            print("ingresso: manca", d); continue
        fig = ""
        try:
            dest = os.path.join(u, k + ".webp")
            shutil.copy(os.path.join(sito, d, "c", figura), dest)
            ora = open(os.path.join(sito, d, "c", "ora.txt")).read().strip()
            fig = f'<span class="fig"><img src="{k}.webp?{md5(dest)}" alt="" width="1080" height="820"><span>{che}, ore {ora}</span></span>'
        except OSError as x:
            print("ingresso: figura di", n, x)
        schede += f'<a class="aria" href="{link(d)}">{fig}<span class="tx"><b>{n}</b><span class="s2">{riga}</span></span></a>'
    descr = f"{h1}: Sicilia, {'Mar Ligure' if cart == 'mare' else 'Liguria e Toscana'}. {sotto}"
    open(os.path.join(u, "index.html"), "w", encoding="utf-8").write(f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{nome}</title>
<meta name="description" content="{descr}">
<meta property="og:title" content="{nome}"><meta property="og:description" content="{descr}"><meta property="og:locale" content="it_IT">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#FBF8F1">
<link rel="stylesheet" href="stile.css?{md5(os.path.join(u, "stile.css"))}">
</head>
<body class="home">
<header class="t"><span class="nome">{nome.replace(", vento e mare", " <i>vento e mare</i>")}</span></header>
<main id="c" style="max-width:980px;margin:0 auto">
<section style="padding-top:6px"><h1>{h1}</h1><p class="s2" style="margin:6px 0 0">{sotto}</p></section>
<div class="arie">{schede}</div>
</main>
<footer><b>Non è un servizio ufficiale.</b> Phoenician è un modello sperimentale: per le allerte vale solo la <a href="https://mappe.protezionecivile.gov.it/it/mappe-rischi/bollettino-di-criticita/">Protezione Civile</a>. Dati di partenza: ECMWF (CC BY 4.0).<br>{altro}</footer>
</body>
</html>''')
    print("ingresso:", nome)

# la carta d'Italia: si monta solo quando i suoi dati ci sono (giro italia.yml); allora mare/ porta li'
italia = False
try:
    urllib.request.urlopen(carta.GREZZO + "italia/indice.json", timeout=30).read(1)
    urllib.request.urlopen(carta.GREZZO + "italia-base/costa_60.json", timeout=30).read(1)
    carta.monta(os.path.join(sito, "mare", "italia"), "italia", "mare")
    italia = True
    print("italia: carta montata")
except Exception as e:
    print("italia: carta non montata:", type(e).__name__, e)

# 1/1/2027 (Giano): un ingresso solo in forecast/, con Meteo e Vento e mare per ogni area. Se fallisce resta quello sopra.
try:
    import portale
    u = os.path.join(sito, "forecast")
    aree, figure = [], {}
    for k, d, nt, rt, nm, rm in AREE + NUOVE:
        meteo = nt is not None and os.path.exists(os.path.join(sito, d, "index.html"))
        if not os.path.exists(os.path.join(sito, "mare", d, "index.html")):
            continue
        aree.append((k, d, nt or nm, rt or rm, meteo))
        if os.path.exists(os.path.join(u, k + ".webp")):
            figure[k] = f"{k}.webp?{md5(os.path.join(u, k + '.webp'))}"
        elif os.path.exists(os.path.join(sito, "mare", k + ".webp")):
            shutil.copy(os.path.join(sito, "mare", k + ".webp"), u)
            figure[k] = k + ".webp"
    if aree:
        portale.scrivi(u, aree, figure, md5(os.path.join(u, "stile.css")), italia)
        print("portale: scritto")
except Exception as e:
    print("portale: non scritto:", type(e).__name__, e)
