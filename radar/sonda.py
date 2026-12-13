"""Sonda di sola lettura: guarda come risponde il servizio radar di IMGW (elenco dei file, formato, CORS). Non scrive nulla."""
import urllib.request, urllib.parse

P = "Oper/Polrad/Produkty/HVD/HVD_COMPO_CMAX_250.comp.cmax"
UA = {"User-Agent": "Mozilla/5.0 (pogoda radar sonda)"}


def prova(nome, url, dati=None, n=700):
    print("=" * 8, nome)
    try:
        r = urllib.request.Request(url, data=dati, headers=UA)
        with urllib.request.urlopen(r, timeout=40) as x:
            b = x.read()
            print("stato", x.status, "tipo", x.headers.get("Content-Type"), "byte", len(b), "CORS", x.headers.get("Access-Control-Allow-Origin"))
            print(b[:n])
    except Exception as e:
        print("ERRORE", type(e).__name__, str(e)[:300])


B = "https://danepubliczne.imgw.pl/en/datastore"
prova("lista GET senza parametri", B + "/getFilesList")
prova("lista GET path", B + "/getFilesList?path=" + urllib.parse.quote(P))
prova("lista POST path", B + "/getFilesList", urllib.parse.urlencode({"path": P}).encode())
prova("cartella diretta", B + "/getfiledown/" + P + "/")
