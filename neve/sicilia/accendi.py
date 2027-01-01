"""Mette lo strato «Neve al suolo» in una carta gia' montata da sicilia/carta.py (facce «tempo»), senza toccare i suoi file sorgente.

  python3 neve/sicilia/accendi.py CARTELLA_DELLA_CARTA            accende lo strato li' dentro
  python3 neve/sicilia/accendi.py CARTELLA_DELLA_CARTA PROVA      lo accende in una copia (PROVA), per guardarlo prima; RADICE = dove stanno le pagine dei comuni

Da un altro programma:  from accendi import accendi; accendi(cartella)
Se la pagina e' cambiata e non trova il posto dei pulsanti non tocca niente e lo dice: la carta resta quella di prima."""
import hashlib, os, shutil, sys

QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pagina")
TASTO = '<button data-k="neve" hidden>Neve al suolo</button>'


def accendi(cart, primo=False):
    """primo = la carta si apre gia' sulla neve (serve alla pagina di prova)."""
    pagine = [os.path.join(c, "index.html") for c, _, f in os.walk(cart) if "index.html" in f]
    v = {n: hashlib.md5(open(os.path.join(QUI, n), "rb").read()).hexdigest()[:8] for n in ("neve.js", "neve.css")}
    nuove = {}
    for p in pagine:
        h = open(p, encoding="utf-8").read()
        if "neve.js" in h:
            continue
        i = h.find('id="campi"')
        j = h.find("</nav>", i)
        k = h.find('<script src="app.js')
        e = h.find("</script>", k)
        if min(i, j, k, e) < 0 or "</head>" not in h:
            print("neve: nella carta non trovo piu' il posto dello strato, resta com'era:", p)
            return False
        h = h[:e + 9] + f'\n<script src="neve.js?{v["neve.js"]}"></script>' + h[e + 9:]
        h = h[:j] + TASTO + h[j:]
        h = h.replace("</head>", f'<link rel="stylesheet" href="neve.css?{v["neve.css"]}">\n</head>', 1)
        if primo:
            h = h.replace("<head>", '<head>\n<script>if(!/[?&]campo=/.test(location.search))history.replaceState(null,"",location.pathname+(location.search?location.search+"&":"?")+"campo=neve")</script>', 1)
        nuove[p] = h
    for p, h in nuove.items():
        open(p, "w", encoding="utf-8").write(h)
    for n in v:
        shutil.copy(os.path.join(QUI, n), cart)
    print(f"neve: strato acceso in {len(nuove)} pagine di {cart}")
    return True


def prova(carta, dove, radice="../../sicilia/"):
    """Una copia della carta con la neve, a parte: il sito resta com'e'."""
    shutil.rmtree(dove, ignore_errors=True)
    shutil.copytree(carta, dove)
    f = os.path.join(dove, "sicilia.js")
    s = open(f, encoding="utf-8").read()
    a = 'radice = document.baseURI.replace(/carta\\/.*$/, "")'
    if a in s:
        open(f, "w", encoding="utf-8").write(s.replace(a, f'radice = new URL("{radice}", document.baseURI).href'))
    for c, _, ff in os.walk(dove):      # gli indirizzi verso il resto del sito restano quelli veri
        if "index.html" in ff:
            p = os.path.join(c, "index.html")
            h = open(p, encoding="utf-8").read()
            open(p, "w", encoding="utf-8").write(h.replace('<a href="../" target="_top" class="nome">', f'<a href="{radice}" target="_top" class="nome">'))
    return accendi(dove, True)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        prova(sys.argv[1], sys.argv[2])
    else:
        accendi(sys.argv[1])
