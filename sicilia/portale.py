"""L'ingresso unico (Giano, 1/1/2027): forecast/ con le aree, ognuna con Meteo e Vento e mare, e forecast/routing/.
Lo chiama ingresso.py alla fine; se qualcosa va storto resta l'ingresso di prima."""
import os

LETTERA = ('M478.9 526.1 L611.1 349.8 L724.6 525.9 L632.7 811.1 L725.5 840.9 L906.4 279.5 L821.1 235.3 L730.8 355.7 L617.1 179.3 '
           'L484.9 355.7 L374.2 183.9 L199.3 383.2 L272.6 447.5 L362.2 345.2 Z')
MEM = f'<svg viewBox="180 150 750 720" width="58" height="56" aria-hidden="true"><path fill="#FBFBF8" d="{LETTERA}"/></svg>'

STILE = '''body.po{--blu:#08264D}
.po .testa{background:var(--blu);color:#FBFBF8;padding:28px 20px 26px;text-align:center}
.po .testa svg{margin:0 auto 10px;display:block}.po .testa h1{font-size:44px;letter-spacing:.5px}
.po .testa p{margin:4px 0 0;font-size:13px;letter-spacing:2.5px;text-transform:uppercase;opacity:.85}
.po main{max-width:980px;margin:0 auto}.po .intro{padding:20px 16px 4px;gap:8px}.po .intro p{margin:0}
.po .area{background:#fff;border:1px solid var(--filo);border-radius:18px;overflow:hidden}
.po .area img{display:block;width:100%;height:auto;aspect-ratio:13/9;object-fit:cover;background:#CFE3EC}
.po .area .tx{padding:12px 16px 16px}.po .area b{display:block;font:600 26px/1.2 var(--gar)}
.po .due{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
.po .due a{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:58px;border-radius:14px;text-decoration:none;font-weight:600;border:1.5px solid var(--blu);color:var(--blu);text-align:center}
.po .due a small{font-weight:400;font-size:11.5px;opacity:.8}.po .due a.m{background:var(--blu);color:#FBFBF8}
.po .sotto{padding:22px 16px 0}.po .sotto .bot{border-color:var(--blu);color:var(--blu)}.po footer{margin-top:28px}
'''

ITALIA = '<a class="bot" href="../mare/italia/" style="margin-bottom:10px">Vento e mare: la carta di tutta l’Italia</a>'

def _pagina(titolo, corpo, stile, su=""):
    return f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{titolo}</title>
<meta name="description" content="Phoenician, Routing and Forecast: meteo, vento e mare in Sicilia e nel Mar Ligure.">
<meta property="og:title" content="{titolo}"><meta property="og:locale" content="it_IT">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#08264D">
<link rel="stylesheet" href="{su}stile.css?{stile}">
<style>{STILE}</style>
</head>
<body class="home po">
<header class="testa">{MEM}<h1>Phoenician</h1><p>Routing and Forecast</p></header>
{corpo}
<footer><b>Non è un servizio ufficiale.</b> Phoenician è un modello sperimentale: per le allerte vale solo la <a href="https://mappe.protezionecivile.gov.it/it/mappe-rischi/bollettino-di-criticita/">Protezione Civile</a>. Dati di partenza: ECMWF (CC BY 4.0).</footer>
</body>
</html>'''


def scrivi(cartella, aree, figure, stile, italia=False):
    """aree: (chiave, cartella, nome, riga, ha_meteo); figure: chiave -> nome del file già copiato in forecast/."""
    schede = ""
    for k, d, nome, riga, meteo in aree:
        fig = f'<img src="{figure[k]}" alt="" width="1080" height="820">' if k in figure else ""
        m = f'<a class="m" href="../{d}/">Meteo<small>nei comuni, ora per ora</small></a>' if meteo else ""
        schede += (f'<div class="area">{fig}<div class="tx"><b>{nome}</b><span class="s2">{riga}</span>'
                   f'<div class="due">{m}<a href="../mare/{d}/">Vento e mare<small>in nodi, con le onde</small></a></div></div></div>')
    corpo = f'''<main>
<section class="intro"><p class="frase">Il tempo e il mare calcolati da un modello nostro, a circa un chilometro.</p>
<p class="s2">Phoenician è un modello WRF che gira ogni mattina partendo dai dati del centro europeo (ECMWF, corsa delle 00 UTC) e calcola i primi tre giorni su una griglia di circa 1 km, dove coste, isole e monti cambiano il vento. Oltre i tre giorni e fuori dai riquadri si passa a ICON-2I e a ECMWF, e la pagina lo dice.</p></section>
<div class="arie">{schede}</div>
<section class="sotto">{ITALIA if italia else ""}<a class="bot" href="routing/">Phoenician Weather Routing, l'app</a></section>
</main>'''
    open(os.path.join(cartella, "index.html"), "w", encoding="utf-8").write(_pagina("Phoenician · Routing and Forecast", corpo, stile))
    r = '''<main><section class="intro"><h2>Phoenician Weather Routing</h2>
<p>Un'app per tablet Android che cerca la rotta più veloce: legge i file del vento (GRIB) e le prestazioni della barca, e calcola dove passare e quando.</p>
<p>È nata per le regate d'altura e per la navigazione, ed è in sviluppo: per ora non si scarica e non si compra.</p></section>
<section class="sotto"><a class="bot" href="../">Torna a meteo, vento e mare</a></section></main>'''
    os.makedirs(os.path.join(cartella, "routing"), exist_ok=True)
    open(os.path.join(cartella, "routing", "index.html"), "w", encoding="utf-8").write(_pagina("Phoenician Weather Routing", r, stile, "../"))
