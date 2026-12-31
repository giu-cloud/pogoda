"""Le aree fatte con la «fabbrica» di shift-wrf: la carta di «vento e mare» si costruisce da sola dalla loro scheda.

  python3 phoenician/zone.py elenco            le aree accese (scheda.json con "ogni_giorno": true), una riga JSON per il giro aree.yml
  python3 phoenician/zone.py figura DATI BASE  disegna DATI/fig/area.webp per l'ingresso (variabile ZONA)

Sicilia e Mar Ligure restano scritte a mano (sicilia/carta.py): qui si saltano. Niente da aggiungere a mano per un'area nuova."""
import json
import math
import os
import sys
import urllib.request

RIF = "Phoenician-Meteo/shift-wrf"
A_MANO = {"alto-tirreno", "sicilia-b"}
# paesi per i nomi di GeoNames: riquadro grossolano (sud, nord, ovest, est)
PAESI = {"IT": (35.4, 47.1, 6.6, 18.6), "FR": (41.3, 51.1, -5.2, 9.6), "MC": (43.7, 43.8, 7.4, 7.5), "ES": (35.9, 43.8, -9.4, 4.4), "PT": (36.9, 42.2, -9.6, -6.2), "GI": (36.1, 36.2, -5.4, -5.3),
         "MT": (35.8, 36.1, 14.1, 14.6), "TN": (30.2, 37.6, 7.5, 11.6), "DZ": (30, 37.2, -8.7, 12), "MA": (27.6, 36, -13.2, -1), "LY": (30, 33.2, 9.4, 25.2), "EG": (30, 31.7, 24.7, 36.9),
         "HR": (42.4, 46.6, 13.4, 19.5), "SI": (45.4, 46.9, 13.3, 16.6), "BA": (42.5, 45.3, 15.7, 19.6), "ME": (41.8, 43.6, 18.4, 20.4), "AL": (39.6, 42.7, 19.2, 21.1), "GR": (34.8, 41.8, 19.3, 29.7),
         "TR": (35.8, 42.1, 25.6, 44.8), "CY": (34.5, 35.7, 32.2, 34.6), "BG": (41.2, 44.2, 22.3, 28.7), "SY": (32.3, 37.3, 35.7, 42.4), "LB": (33, 34.7, 35.1, 36.6), "IL": (29.5, 33.3, 34.2, 35.9),
         "CH": (45.8, 47.8, 5.9, 10.5), "AT": (46.4, 49, 9.5, 17.2), "DE": (47.3, 55.1, 5.9, 15), "GB": (49.9, 60.9, -8.6, 1.8), "IE": (51.4, 55.4, -10.5, -6), "BE": (49.5, 51.5, 2.5, 6.4),
         "NL": (50.8, 53.6, 3.4, 7.2), "DK": (54.6, 57.8, 8.1, 15.2), "NO": (58, 71.2, 4.6, 31), "SE": (55.3, 69.1, 11, 24.2), "FI": (59.8, 70.1, 20.6, 31.6), "PL": (49, 54.8, 14.1, 24.1)}
virg = lambda x: f"{x:g}".replace(".", ",")
r1 = lambda x: round(x, 1)


def http(u):
    t = os.environ.get("GH_TOKEN")
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pogoda", **({"Authorization": "Bearer " + t} if t and "api.github.com" in u else {})}), timeout=60).read()


def scheda(nome):
    return json.loads(http(f"https://raw.githubusercontent.com/{RIF}/main/aree/{nome}/scheda.json"))


def da_scheda(s):
    """tutto quello che serve a dati.py, base.py e carta.py, ricavato dalla scheda"""
    fini = [int(x) for x in str(s["pezzi"]["domini_grib"]).split(",")]
    D = [d for i, d in enumerate(s["domini"], 1) if i in fini]
    S, N, W, E = D[0]["riquadro"]                       # la maglia larga delle nostre, di solito 1-1,2 km
    pic = D[-1]["riquadro"] if len(D) > 1 else None
    kx = math.cos(math.radians((S + N) / 2)); mx = .7 / kx
    m = min(1.8, max(.7, (1.9 * (E - W) * kx - (N - S)) / 2))   # sul telefono, in verticale, attorno a un'area larga si vede molto mare sopra e sotto: lo riempiono gli altri modelli
    box = [r1(math.floor((S - m) * 10) / 10), r1(math.ceil((N + m) * 10) / 10), r1(math.floor((W - mx) * 10) / 10), r1(math.ceil((E + mx) * 10) / 10)]
    base = [math.floor(box[0]), math.ceil(box[1]), math.floor(box[2]), math.ceil(box[3])]
    cy, cx = ((pic[0] + pic[1]) / 2, (pic[2] + pic[3]) / 2) if pic else ((S + N) / 2, (W + E) / 2)
    f11 = [S - .1, N + .1, W - .1, E + .1]; f12 = [pic[0], pic[1], pic[2], pic[3]] if pic else [cy - .02, cy + .02, cx - .03, cx + .03]
    titolo = s.get("titolo") or s["nome"].replace("-", " ").capitalize()
    return dict(nome=s["nome"], titolo=titolo, riga=s.get("riga", ""), release=s["release"], ordine=s.get("ordine", 9), riquadro=[S, N, W, E], box=box, base=base, f11=f11, f12=f12, centro=[round(cy, 3), round(cx, 3)],
                maglie=[d["maglia_km"] for d in D], paesi=[p for p, q in PAESI.items() if q[0] < base[1] and q[1] > base[0] and q[2] < base[3] and q[3] > base[2]],
                zone=s.get("zone", {}), minuti=[30, 15][:len(D)])


def zona(nome):
    f = os.environ.get("SCHEDA")
    return da_scheda(json.load(open(f)) if f else scheda(nome))


def ris(km):
    """la maglia come sta nei nomi dei GRIB (wrf_grib.py): 1km, 1p2km, 400m, 333m"""
    return f"{km:g}".replace(".", "p") + "km" if km >= 1 else f"{round(km * 1000)}m"


def etichetta(km):
    return virg(km) + " km" if km >= 1 else f"{round(km * 1000)} m"


def per_carta(z):
    """la voce di carta.SITI"""
    q = lambda b: [[b[0], b[2]], [b[1], b[3]]]
    b, S = z["base"], z["riquadro"]
    n = z["titolo"]; v = {z["nome"]: ("Tutto", *S), **{k: (k2[0], *k2[1:]) for k, k2 in z["zone"].items()}}
    G = f"https://raw.githubusercontent.com/giu-cloud/pogoda/area-{z['nome']}-base/"
    return dict(nome=n, in_="", base=f"area-{z['nome']}-base/", dati=f"area-{z['nome']}/", zone=v, tess=(b[0], b[1], b[2], b[3]), memoria="pf_" + z["nome"].replace("-", "_"), titolo=f"Vento e mare, {n}",
                descr=f"{n}: il vento a {etichetta(z['maglie'][-1])} di dettaglio e le onde, ora per ora.", riga=z["riga"], maglie=z["maglie"],
                pf=dict(limiti=q(b), fuori=[[b[0] - .5, b[2] - .7], [b[1] + .5, b[3] + .7]], costa=G + "costa_60.json", tessere=b, fini=[q(z["f11"]), q(z["f12"])], box=z["box"], centro=z["centro"], utile=S))


def elenco():
    albero = json.loads(http(f"https://api.github.com/repos/{RIF}/git/trees/main?recursive=1"))["tree"]
    nomi = sorted(x["path"].split("/")[1] for x in albero if x["path"].startswith("aree/") and x["path"].endswith("/scheda.json"))
    s = [scheda(n) for n in nomi if n not in A_MANO]
    return [x["nome"] for x in sorted((x for x in s if x.get("ogni_giorno")), key=lambda x: (x.get("ordine", 9), x["nome"]))]


def figura(dati, base):
    import datetime as dt
    from zoneinfo import ZoneInfo
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sicilia"))
    import carta
    import serie
    z = zona(os.environ["ZONA"])
    ora = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    mi = (ora - serie.E0).total_seconds() / 60
    P = [serie.Pezzi(dati, k) for k in ("kot", "ph1", "icon", "ecmwf")]
    campi = [carta.campo(p, mi) for p in P if p.m and p.t[0] <= mi <= p.t[-1]]
    A = per_carta(z)
    import shutil
    d = os.path.join(dati, "fig"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    # la stessa forma delle altre schede dell'ingresso (1080 x 820): si allarga il lato corto
    S, N, W, E = z["riquadro"]; kx = math.cos(math.radians((S + N) / 2)); f = 1080 / 820
    la, lo = N - S, (E - W) * kx
    if lo / la < f: g = (la * f - lo) / 2 / kx; W -= g; E += g
    else: g = (lo / f - la) / 2; S -= g; N += g
    carta.disegna(os.path.join(d, "area.webp"), campi, carta.coste(os.path.join(base, "costa"), A), (S, N, W, E), 1080, 60, 62)
    open(os.path.join(d, "ora.txt"), "w").write(str(dt.datetime.now(ZoneInfo("Europe/Rome")).hour))
    json.dump(z, open(os.path.join(dati, "area.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    if sys.argv[1] == "elenco":
        print(json.dumps(elenco()))
    else:
        figura(sys.argv[2], sys.argv[3])
