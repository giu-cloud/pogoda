"""Scarica le fonti dell'elenco dei luoghi (una volta sola) e ne tiene la parte siciliana, per sicilia/luoghi.py.
   python3 sicilia/fonti.py CARTELLA
ISTAT: elenco dei comuni e localita' 2021 (CC BY 4.0). GeoNames: IT.zip (CC BY 4.0)."""
import collections, io, json, os, struct, sys, urllib.request, zipfile
from aree import A   # AREA=sicilia | ligure
UA = {"User-Agent": "Mozilla/5.0"}
C = sys.argv[1]; os.makedirs(C, exist_ok=True)
leggi = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=600).read()
def salva(n, x): json.dump(x, open(os.path.join(C, n), "w"), ensure_ascii=False, separators=(",", ":"))
def dbf(b):
    n, h, l = struct.unpack("<IHH", b[4:12]); c = []; p = 32
    while b[p] != 13: c.append((b[p:p + 11].split(b"\0")[0].decode(), b[p + 16])); p += 32
    for i in range(n):
        r = b[h + i * l + 1:h + (i + 1) * l]; o = {}; q = 0
        for nome, k in c: o[nome] = r[q:q + k].decode("utf8", "replace").strip(); q += k
        yield o
righe = [r.split(";") for r in leggi("https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv").decode("latin-1").splitlines()]
com = [r for r in righe if len(r) > 14 and r[4].isdigit() and (A["dentro"] or any(q in r for q in A["regioni"]))]; salva("comuni.json", com); print("comuni", len(com), com[0])
z = zipfile.ZipFile(io.BytesIO(leggi("https://download.geonames.org/export/dump/IT.zip")))
g = [x.split("\t") for x in z.read("IT.txt").decode().splitlines()]
g = [x for x in g if x[10] in A["gn"] and x[6] in "PA"]; salva("geonames.json", g); print("geonames", len(g))
z = zipfile.ZipFile(io.BytesIO(leggi("https://www.istat.it/storage/cartografia/basi_territoriali/2021/LocalitaPuntuali_21.zip")))
print([(i.filename, i.file_size) for i in z.infolist()][:20])
for n in z.namelist():
    if n.lower().endswith(".prj"): print(z.read(n)[:300])
    if not n.lower().endswith(".dbf"): continue
    r = list(dbf(z.read(n))); print(n, len(r), r[0])
    s = z.read(n[:-4] + ".shp"); xy, p = [], 100
    while p < len(s):
        k = struct.unpack(">i", s[p + 4:p + 8])[0] * 2; t = struct.unpack("<i", s[p + 8:p + 12])[0]
        xy.append(struct.unpack("<dd", s[p + 12:p + 28]) if t in (1, 11, 21) else None); p += 8 + k
    f = [dict(a, _xy=b) for a, b in zip(r, xy) if str(a.get("COD_REG", "")).zfill(2)[-2:] in A["regioni"].values() or A["dentro"] and b and 4.6e6 < b[1] < 5.0e6 and 3.9e5 < b[0] < 8.4e5]
    print(A["nome"], len(f), collections.Counter(x.get("TIPO_LOC") for x in f), f[:3]); salva("localita.json", f)
if A["estero"]:   # comuni della Corsica: GeoNames, ADM4 (il comune) e il paese con lo stesso codice
    pa, reg = A["estero"]
    z = zipfile.ZipFile(io.BytesIO(leggi(f"https://download.geonames.org/export/dump/{pa}.zip")))
    g = [x.split("\t") for x in z.read(f"{pa}.txt").decode().splitlines()]
    g = [x for x in g if x[10] == reg and (x[7] == "ADM4" or x[6] == "P")]; salva("estero.json", g); print("estero", len(g), sum(x[7] == "ADM4" for x in g))
