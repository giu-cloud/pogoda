"""Prepara il sito pubblicato su GitHub Pages: una cartella per casa, con la pagina,
il manifest e le icone per aggiungerla alla schermata Home come un'app."""
import json, os, shutil

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.join(QUI, "..")
SITO = os.path.join(RADICE, "_site")

CASE = [  # cartella del sito, suffisso dei dati, nome sotto l'icona, colore della barra
    ("nowica", "", "Nowica", "#46789f"),
    ("fiodor", "_b", "Fiodor's place", "#785fa0"),
]

TESTA = """<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="192x192" href="icona_192.png">
<link rel="apple-touch-icon" href="icona_180.png">
<meta name="theme-color" content="{colore}">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{nome}">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
"""

# Avviso se i dati sono vecchi (il giro e' ogni 3 ore, con ritardi fino a un'ora),
# e ricarica la pagina quando la si riapre dall'icona dopo un po'.
CODA = """<div id="vecchio" style="display:none;position:fixed;left:8px;right:8px;bottom:8px;z-index:99;
background:#fff3cd;color:#5c4400;border:1px solid #e6c65c;border-radius:10px;padding:10px 12px;
font:14px/1.35 system-ui,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.15)"></div>
<script>
(function(){
  var gen = new Date("__GEN__"), aperta = Date.now();
  function controlla(){
    var ore = (Date.now() - gen.getTime()) / 3600000, b = document.getElementById("vecchio");
    if (ore > 8) {
      var pl = document.body.getAttribute("data-l") !== "it";
      var h = Math.floor(ore);
      b.textContent = pl ? ("Prognoza nie była aktualizowana od " + h + " godz. Dane mogą być nieaktualne.")
                         : ("La previsione non si aggiorna da " + h + " ore. I dati potrebbero essere vecchi.");
      b.style.display = "block";
    } else { b.style.display = "none"; }
  }
  controlla();
  document.addEventListener("visibilitychange", function(){
    if (document.visibilityState !== "visible") return;
    if (Date.now() - aperta > 30 * 60000) { location.reload(); } else { controlla(); }
  });
})();
</script>
"""


def main():
    if os.path.isdir(SITO):
        shutil.rmtree(SITO)
    os.makedirs(SITO)
    fatte = 0
    # pagina di prova di Phoenician Forecast: qui solo la pagina, carta e modelli li prende dai rami dei dati.
    # Quando il sito e' su Cloudflare questa diventa un rimando.
    pf = os.path.join(RADICE, "phoenician", "monta.py")
    if os.path.exists(pf):
        import subprocess, sys
        grezzo = "https://raw.githubusercontent.com/giu-cloud/pogoda/"
        subprocess.run([sys.executable, pf, os.path.join(SITO, "phoenician"), grezzo + "phoenician-base/", grezzo + "phoenician/"], check=False)
    # il sito della Sicilia (prova): le pagine le scrive il giro "sicilia" nel suo ramo; se manca, il resto si pubblica lo stesso
    try:
        import tempfile
        for ramo, cart in (("sicilia", "sicilia"), ("ligure-pagine", "mar-ligure")):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", ramo, "https://github.com/giu-cloud/pogoda.git", tmp + "/r"], check=True, timeout=180)
                    shutil.copytree(tmp + "/r/sito", os.path.join(SITO, cart), dirs_exist_ok=True)
                print(cart + ": pagine prese dal ramo")
            except Exception as e:
                print(cart + ": pagine non disponibili:", e)
        # Phoenician Forecast: l'ingresso (forecast/)
        subprocess.run([sys.executable, os.path.join(RADICE, "sicilia", "ingresso.py"), SITO], check=False, timeout=180)
    except Exception as e:
        print("sicilia: pagine non disponibili:", e)
    # neve al suolo in Sicilia (neve/sicilia): per ora in una copia a parte della carta, /neve-sicilia/carta/. Per accenderla sul sito vero:
    # NEVE_SUL_SITO = True qui sotto (oppure accendi("_site/sicilia/carta") da chi monta la carta). Se qualcosa non torna il sito resta com'era.
    NEVE_SUL_SITO = False
    try:
        import sys
        sys.path.insert(0, os.path.join(RADICE, "neve", "sicilia"))
        import accendi as neve
        vera = os.path.join(SITO, "sicilia", "carta")
        neve.prova(vera, os.path.join(SITO, "neve-sicilia", "carta"))
        if NEVE_SUL_SITO:
            neve.accendi(vera)
    except Exception as e:
        print("neve in Sicilia: strato non montato:", type(e).__name__, e)
    # copia dell'ultimo radar dentro il sito: le pagine la usano solo se il ramo "radar" non risponde
    try:
        import urllib.request
        radice = "https://raw.githubusercontent.com/giu-cloud/pogoda/radar/"
        prendi = lambda n: urllib.request.urlopen(urllib.request.Request(radice + n, headers={"User-Agent": "pogoda"}), timeout=30).read()
        ind = json.loads(prendi("index.json"))
        file = {f"{k}_{lato}_{s}.png": None for k in "ab" for lato in (1200, 500) for s in ind["sigle"][-3:]}
        for n in file:
            file[n] = prendi(n)
        rd = os.path.join(SITO, "radar")
        os.makedirs(rd)
        for n, d in file.items():
            open(os.path.join(rd, n), "wb").write(d)
        ind = {**ind, "t": ind["t"][-3:], "sigle": ind["sigle"][-3:]}
        ind.pop("pacchi", None)
        json.dump(ind, open(os.path.join(rd, "index.json"), "w"), separators=(",", ":"))
        print("copia del radar:", ind["t"][-1])
    except Exception as e:
        print("copia del radar non riuscita:", type(e).__name__, e)
    for cartella, suf, nome, colore in CASE:
        usc = os.path.join(RADICE, "previsione", "uscita" + suf)
        pag = os.path.join(usc, "pagina.html")
        if not os.path.exists(pag):
            print(f"{cartella}: pagina mancante, salto")
            continue
        gen = json.load(open(os.path.join(usc, "previsione.json"), encoding="utf-8"))["generato_utc"]
        html = open(pag, encoding="utf-8").read()
        html = html.replace("</head>", TESTA.format(nome=nome, colore=colore) + "</head>", 1)
        html = html.replace("</body>", CODA.replace("__GEN__", gen) + "</body>", 1)
        dest = os.path.join(SITO, cartella)
        os.makedirs(dest)
        open(os.path.join(dest, "index.html"), "w", encoding="utf-8").write(html)
        # carte nitide per lo zoom (la pagina ha dentro quelle leggere e carica queste dopo)
        bd = os.path.join(RADICE, "mappa", "base" + suf)
        for f in sorted(os.listdir(bd)) if os.path.isdir(bd) else []:
            if f.startswith("base_") and f.endswith("_hd.jpg"):
                shutil.copy(os.path.join(bd, f), os.path.join(dest, "carta_" + f[5:-7] + ".jpg"))
        # neve a terra punto per punto (neve/carte.py): un'immagine per carta, letta dalla pagina solo quando serve
        nd = os.path.join(RADICE, "neve_dati")
        for f in sorted(os.listdir(nd)) if os.path.isdir(nd) else []:
            if f.startswith(("b_" if suf else "a_")) and f.endswith(".png"):
                shutil.copy(os.path.join(nd, f), os.path.join(dest, "neve_" + f[2:]))
        for f in os.listdir(os.path.join(QUI, cartella)):
            shutil.copy(os.path.join(QUI, cartella, f), dest)
        man = {"name": nome, "short_name": nome, "start_url": "./", "scope": "./", "display": "standalone",
               "background_color": "#ffffff", "theme_color": colore,
               "icons": [{"src": "icona_192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": "icona_512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
        json.dump(man, open(os.path.join(dest, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"{cartella}: pagina del {gen}")
        fatte += 1
    open(os.path.join(SITO, "index.html"), "w", encoding="utf-8").write(
        '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><title>pogoda</title>')
    # Pietro: la pagina la calcola il lavoro "pietro" e la lascia nella release "pietro"; qui si prende l'ultima
    try:
        import urllib.request
        dest = os.path.join(SITO, "pietro")
        os.makedirs(dest, exist_ok=True)
        req = urllib.request.Request("https://github.com/giu-cloud/pogoda/releases/download/pietro/pietro.html",
                                     headers={"User-Agent": "pogoda"})
        open(os.path.join(dest, "index.html"), "wb").write(urllib.request.urlopen(req, timeout=60).read())
        for f in os.listdir(os.path.join(QUI, "pietro")):
            shutil.copy(os.path.join(QUI, "pietro", f), dest)
        json.dump({"name": "Pietro", "short_name": "Pietro", "start_url": "./", "scope": "./", "display": "standalone",
                   "background_color": "#f2f1ec", "theme_color": "#1f5fa8",
                   "icons": [{"src": "icona_192.png", "sizes": "192x192", "type": "image/png"},
                             {"src": "icona_512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                  open(os.path.join(dest, "manifest.webmanifest"), "w"))
        print("pietro: pagina presa dalla release")
    except Exception as e:
        print("pietro: pagina non disponibile:", e)
        shutil.rmtree(os.path.join(SITO, "pietro"), ignore_errors=True)
    # Pistrice Sailing · Weather Lab: pagina dalla release "pistrice", tessere e nomi dal deposito
    try:
        import urllib.request
        dest = os.path.join(SITO, "pistrice")
        if os.path.exists(os.path.join(QUI, "pistrice", "luoghi.json")):
            shutil.copytree(os.path.join(QUI, "pistrice"), dest, dirs_exist_ok=True)
            req = urllib.request.Request("https://github.com/giu-cloud/pogoda/releases/download/pistrice/pistrice.html",
                                         headers={"User-Agent": "pogoda"})
            open(os.path.join(dest, "index.html"), "wb").write(urllib.request.urlopen(req, timeout=60).read())
            json.dump({"name": "Pistrice Sailing · Weather Lab", "short_name": "Pistrice Lab", "start_url": "./", "scope": "./",
                       "display": "standalone", "background_color": "#cfe3ec", "theme_color": "#9c1a24",
                       "icons": [{"src": "icona_192.png", "sizes": "192x192", "type": "image/png"},
                                 {"src": "icona_512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                      open(os.path.join(dest, "manifest.webmanifest"), "w"))
            print("pistrice: pagina presa dalla release")
    except Exception as e:
        print("pistrice: pagina non disponibile:", e)
        shutil.rmtree(os.path.join(SITO, "pistrice"), ignore_errors=True)
    # il primo indirizzo della seconda casa porta a quello nuovo
    os.makedirs(os.path.join(SITO, "feodor"), exist_ok=True)
    open(os.path.join(SITO, "feodor", "index.html"), "w", encoding="utf-8").write(
        '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=../fiodor/"><link rel="canonical" href="../fiodor/">')
    open(os.path.join(SITO, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
    if not fatte:
        raise SystemExit("nessuna pagina da pubblicare")


if __name__ == "__main__":
    main()
