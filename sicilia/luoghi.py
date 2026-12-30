"""L'elenco dei luoghi del sito (una volta sola): comuni e frazioni ISTAT, quartieri di Palermo da GeoNames, celle dei modelli,
punto di mare, zone di allerta.     python3 sicilia/luoghi.py CARTELLA_FONTI USCITA.json     (serve rasterio, scipy, pyproj)

Celle: per Phoenician 1 km e ICON-2I la cella di terra vicina che somiglia di piu' al paese (distanza e quota); la quota media della
cella serve a correggere la temperatura. Quota del rilievo: Copernicus DEM 90 m."""
import collections, json, math, re, sys, unicodedata
import numpy as np
from scipy import ndimage as nd
from aree import A as AR
F, U = sys.argv[1:3]
S, N, O, E = AR["dem"]
leggi = lambda n: json.load(open(f"{F}/{n}.json"))

# quartieri che per l'ISTAT sono dentro il centro abitato ma che la gente cerca per nome
QUARTIERI = {"082053": {"Mondello": (38.2035, 13.3255), "Partanna Mondello": None, "Sferracavallo": None, "Tommaso Natale": None,
                        "Arenella": (38.1480, 13.3745), "Vergine Maria": (38.1660, 13.3700), "Boccadifalco": None, "Pallavicino": None,
                        "Borgo Nuovo": None, "Villagrazia": None}}
MINUSCOLE = {"di", "del", "della", "dei", "degli", "delle", "dello", "da", "dal", "dalla", "la", "lo", "le", "il", "e", "in", "a", "al", "alla", "ai", "su", "sul", "sulla", "con"}


def rilievo():
    import rasterio
    P = 1200
    z = np.zeros((int((N - S) * P), int((E - O) * P)), np.float32)   # da sud a nord, 0 = mare
    for la in range(int(S), int(N)):
        for lo in range(int(O), int(E)):
            n = f"Copernicus_DSM_COG_30_N{la:02d}_00_E{lo:03d}_00_DEM"
            try:
                with rasterio.open(f"/vsicurl/https://copernicus-dem-90m.s3.amazonaws.com/{n}/{n}.tif") as f:
                    q = f.read(1, out_shape=(P, P))[::-1]
            except Exception:
                continue
            j, i = int((la - S) * P), int((lo - O) * P)
            z[j:j + P, i:i + P] = np.nan_to_num(q)
    return z, P


def nome(s):
    s = re.sub(r"\s+", " ", s.strip())
    s = re.sub(r"(?i)^c/da\b", "Contrada", s)
    p = [w.capitalize() if w.isupper() and len(w) > 3 else w for w in s.split(" ")]
    p = [w.lower() if i and w.lower() in MINUSCOLE else w for i, w in enumerate(p)]
    return " ".join(p)


def indirizzo(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


def main():
    from pyproj import Transformer
    import bollettino as bo
    T = Transformer.from_crs(32632, 4326, always_xy=True)
    com = {r[4]: dict(nome=r[6], prov=r[11].split("/")[0], sigla=r[14]) for r in leggi("comuni")}
    luoghi, scartati = [], collections.Counter()
    loc = leggi("localita")
    if AR["dentro"]:   # le regioni intere piu' i comuni il cui capoluogo cade nell'area a 1 km
        s_, n_, o_, e_ = AR["dentro"]; tieni = set()
        for x in loc:
            if x["CENTRO_CL"] == "1":
                lo, la = T.transform(*x["_xy"])
                if str(x["COD_REG"]).zfill(2)[-2:] in AR["regioni"].values() or s_ <= la <= n_ and o_ <= lo <= e_:
                    tieni.add(x["PRO_COM"].zfill(6))
        com = {c: v for c, v in com.items() if c in tieni}
        loc = [x for x in loc if x["PRO_COM"].zfill(6) in com]
        print("comuni per provincia", collections.Counter(v["sigla"] for v in com.values()))
    if AR["estero"]:
        G = leggi("estero"); P4 = collections.defaultdict(list)
        for g in G:
            if g[6] == "P":
                P4[g[13]].append(g)
        for g in G:
            if g[7] != "ADM4":
                continue
            p = max(P4.get(g[13], []), key=lambda p: (p[1] == g[1], int(p[14] or 0)), default=g)
            la, lo = float(p[4]), float(p[5])
            if s_ <= la <= n_ and o_ <= lo <= e_ and g[13] not in com:
                com[g[13]] = dict(nome=g[1], prov={"2B": "Alta Corsica", "2A": "Corsica del sud"}.get(g[11], "Corsica"), sigla="2B")
                luoghi.append(dict(n=g[1], c=g[13], capo=1, la=round(la, 5), lo=round(lo, 5), q=None, pop=int(p[14] or 0)))
        print("comuni corsi", len(luoghi))
    for x in loc:
        if x["TIPO_LOC"] not in ("1", "2"):
            continue
        c, pop, abi = x["PRO_COM"].zfill(6), int(float(x["POP21"] or 0)), int(float(x["ABI21"] or 0))
        capo = x["CENTRO_CL"] == "1"
        if not capo and (pop < 5 and abi < 30 or re.search(r"(?i)base nato|^SP \d|sigonella$", x["NOME"])):
            scartati[x["TIPO_LOC"]] += 1; continue
        lo, la = T.transform(*x["_xy"])
        q = x["ALTITUDINE"]
        luoghi.append(dict(n=com[c]["nome"] if capo else nome(x["NOME"]), c=c, capo=int(capo), la=round(la, 5), lo=round(lo, 5),
                           q=int(q) if q.lstrip("-").isdigit() else None, pop=pop))
    G = leggi("geonames")
    for c, qq in QUARTIERI.items():
        if c not in com:
            continue
        for n, p in qq.items():
            if p is None:
                g = next((g for g in G if g[12] == c and g[6] == "P" and g[1] == n), None)
                if not g:
                    print("manca", n); continue
                p = float(g[4]), float(g[5])
            luoghi.append(dict(n=n, c=c, capo=0, la=p[0], lo=p[1], q=None, pop=0))
    # indirizzi: /comune/ e /comune/frazione/; doppi: si uniscono se vicini, altrimenti un numero
    tutti = collections.Counter(indirizzo(com[c]["nome"]) for c in com)
    print("stesso nome:", [k for k, v in tutti.items() if v > 1])
    IND = {c: indirizzo(v["nome"]) + ("-" + v["sigla"].lower() if tutti[indirizzo(v["nome"])] > 1 else "") for c, v in com.items()}
    visti, buoni = {}, []
    for l in sorted(luoghi, key=lambda l: (-l["capo"], -l["pop"])):
        b = IND[l["c"]]
        a = b if l["capo"] else f"{b}/{indirizzo(l['n'])}"
        if a in visti:
            if km(l["la"], l["lo"], visti[a]["la"], visti[a]["lo"]) < 3:
                continue
            k = 2
            while f"{a}-{k}" in visti:
                k += 1
            a = f"{a}-{k}"
        l["a"] = a; visti[a] = l; buoni.append(l)
    print("luoghi", len(buoni), "comuni", sum(l["capo"] for l in buoni), "scartati", dict(scartati))

    z, P = rilievo()
    terra = z != 0
    lab, k = nd.label(~terra)
    mare = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    terra = ~mare
    print("rilievo", z.shape, "terra %.1f %%" % (100 * terra.mean()), "quota massima", z.max())
    dm = nd.distance_transform_edt(terra, sampling=(1 / P * 111.2, 1 / P * 87.5))   # km dal mare
    dt_ = nd.distance_transform_edt(mare, sampling=(1 / P * 111.2, 1 / P * 87.5))   # km dalla terra
    ix = lambda la, lo: (min(max(int((la - S) * P), 0), z.shape[0] - 1), min(max(int((lo - O) * P), 0), z.shape[1] - 1))
    memo = {}

    def cella(la, lo, dla, dlo):
        c = (round(la, 4), round(lo, 4), dla)
        if c not in memo:
            j0, i0 = ix(la - dla / 2, lo - dlo / 2); j1, i1 = ix(la + dla / 2, lo + dlo / 2)
            t = terra[j0:j1 + 1, i0:i1 + 1]
            memo[c] = (float(t.mean()), float(z[j0:j1 + 1, i0:i1 + 1].mean()))
        return memo[c]
    # griglie: origine e passo come nei pezzetti di phoenician/dati.py (1 km: centesimi di grado; ICON-2I 0,02 x 0,025 da 35,0 e 7,7; ECMWF 0,1)
    oa, oo = AR["origine"]
    GR = dict(ph1=(oa, oo, .01, .01, 2), icon=(oa, oo, .02, .025, 1), ec=(oa, oo, .1, .1, 1))
    for l in buoni:
        j, i = ix(l["la"], l["lo"])
        zp = float(z[j, i])
        if l["q"] is None:
            l["q"] = round(zp)
        for k, (la0, lo0, da, do, r) in GR.items():
            cj, ci = round((l["la"] - la0) / da), round((l["lo"] - lo0) / do)
            m = None
            for a in range(cj - r, cj + r + 1):
                for b in range(ci - r, ci + r + 1):
                    la, lo = la0 + a * da, lo0 + b * do
                    f, q = cella(la, lo, da, do)
                    d = km(la, lo, l["la"], l["lo"])
                    voto = d / (da * 111) + (0 if f >= .5 else 3) + abs(q - l["q"]) / 150
                    if m is None or voto < m[0]:
                        m = (voto, round(la, 3), round(lo, 3), round(q))
            l[k] = m[1:]
        l["dm"] = round(float(dm[j, i]), 1)
        if l["dm"] <= 3 and l["q"] <= (450 if l["dm"] <= 1.5 else 250):   # paese di mare: un punto in mare a 1-3 km dalla costa, il piu' vicino
            R = int(.09 * P)
            j0, i0 = max(j - R, 0), max(i - R, 0)
            w = dt_[j0:j + R, i0:i + R]
            y, x = np.where((w >= 1.2) & (w <= 3))
            if len(y):
                n = np.hypot((y + j0 - j) * 111.2, (x + i0 - i) * 87.5).argmin()
                l["ma"] = [round(S + (y[n] + j0 + .5) / P, 3), round(O + (x[n] + i0 + .5) / P, 3)]
    # zone di allerta: quella del punto; se cade fuori (coste, isole) la piu' vicina
    zf = bo.scarica()
    b = next(n for n in zf.namelist() if n.endswith("today.shp"))
    fig = [(r["Zona_all"], a) for r, a in zip(bo.dbf(zf.read(b[:-3] + "dbf")), bo.poligoni(zf.read(b))) if r["Zona_all"].startswith(AR["zone"])]

    def dentro(x, y, anelli):
        d = False
        for a in anelli:
            v = np.array(a); x1, y1 = v[:-1].T; x2, y2 = v[1:].T
            t = (y1 > y) != (y2 > y)
            d ^= bool((x < (x2[t] - x1[t]) * (y - y1[t]) / (y2[t] - y1[t]) + x1[t]).sum() % 2)
        return d
    vert = [(s, np.concatenate([np.array(q) for q in a])) for s, a in fig]
    fuori = 0
    for l in buoni:
        if not com[l["c"]]["sigla"].isalpha():   # fuori dall'Italia: niente zona
            l["z"] = ""; continue
        s = next((s for s, a in fig if dentro(l["lo"], l["la"], a)), None)
        if s is None:
            fuori += 1
            s = min(vert, key=lambda q: np.hypot(q[1][:, 0] - l["lo"], (q[1][:, 1] - l["la"]) * 1.27).min())[0]
        l["z"] = s
    print("fuori dalle zone (presa la piu' vicina):", fuori, collections.Counter(l["z"] for l in buoni))
    if AR["dentro"]:   # frazioni: per ora solo le piu' grandi sul mare, con la pagina
        for l in buoni:
            if not l["capo"] and "ma" in l and (l["dm"] <= 1.2 and l["pop"] >= 400 or l["n"] in ("Talamone", "Baratti", "Fetovaia", "Manarola", "Corniglia", "San Fruttuoso", "Porto Santo Stefano")):
                l["pg"] = 1
        buoni = [l for l in buoni if l["capo"] or "pg" in l]
        print("con pagina", len(buoni))
    json.dump(dict(comuni={c: [v["nome"], v["prov"], v["sigla"]] for c, v in com.items()}, luoghi=buoni), open(U, "w"), ensure_ascii=False, separators=(",", ":"))
    for a in (*AR["citta"], "castellammare-del-golfo", "petralia-sottana", "san-biagio-platani", "palermo/mondello", "castellammare-del-golfo/balata-di-baida", "lampedusa-e-linosa", "ustica", "enna"):
        if a in visti: print(visti[a])
    dq = [abs(l["ph1"][2] - l["q"]) for l in buoni]
    print("differenza di quota fra cella a 1 km e paese: media %.0f m, 95%% %.0f m, massima %.0f m; costieri %d" % (np.mean(dq), np.percentile(dq, 95), max(dq), sum("ma" in l for l in buoni)))


main()
