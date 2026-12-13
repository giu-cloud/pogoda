"""Sonda di sola lettura (2): scarica l'ultimo file radar di IMGW e ne stampa formato, dimensioni, georeferenza. Non scrive nel deposito."""
import re, urllib.request, urllib.parse, io

P = "Oper/Polrad/Produkty/HVD/HVD_COMPO_CMAX_250.comp.cmax"
UA = {"User-Agent": "Mozilla/5.0 (pogoda radar sonda)"}
B = "https://danepubliczne.imgw.pl/en/datastore"


def prendi(url, dati=None):
    r = urllib.request.Request(url, data=dati, headers=UA)
    with urllib.request.urlopen(r, timeout=60) as x:
        return x.read(), x.headers


lista, _ = prendi(B + "/getFilesList", urllib.parse.urlencode({"path": P}).encode())
nomi = sorted(set(re.findall(r"(\d{16}dBZ\.cmax\.h5)", lista.decode())))
print("file nell'elenco:", len(nomi), "primo", nomi[0], "ultimo", nomi[-1])
ultimo = nomi[-1]
dati = None
for u in (f"https://danepubliczne.imgw.pl/datastore/getfiledown/{P}/{ultimo}",
          f"{B}/getfiledown/{P}/{ultimo}",
          f"https://danepubliczne.imgw.pl/en/datastore/getfiledown/{P}/{ultimo}"):
    try:
        dati, h = prendi(u)
        print("SCARICATO da", u, len(dati), "byte, CORS:", h.get("Access-Control-Allow-Origin"), h.get("Content-Type"))
        break
    except Exception as e:
        print("no", u, type(e).__name__, str(e)[:120])
if dati:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--break-system-packages", "h5py", "numpy"], check=True)
    import h5py, numpy as np
    f = h5py.File(io.BytesIO(dati))
    def mostra(nome, o):
        if isinstance(o, h5py.Dataset):
            print("DATASET", nome, o.shape, o.dtype)
        for k, v in o.attrs.items():
            print("  attr", nome or "/", k, "=", (v if not hasattr(v, "shape") or v.size < 12 else f"array{v.shape}"))
    mostra("", f)
    f.visititems(mostra)
    for g in f:
        for d in ("data1/data",):
            pass
    try:
        a = f["dataset1/data1/data"][()]
        print("valori: min", a.min(), "max", a.max(), "distinti", len(np.unique(a)), "campione", np.unique(a)[:20])
        print("quota di celle con eco:", float((a != a.max()).mean()))
    except Exception as e:
        print("data non letto:", e)
