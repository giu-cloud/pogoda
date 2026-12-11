"""Phoenician (3 km e 1 km) e Kothon (333 m) sulla griglia della carta, accanto al modello di prima (ECMWF e ICON-2I).

I GRIB li fa il deposito pubblico Phoenician-Meteo/shift-wrf (release "prove-grib"):
  - ultima_tirreno-sud-palermo.json: indice dell'ultima corsa intera a 1 km sul golfo di Palermo;
  - phoenician_palermo-*_<corsa>_h<N>_inv-no_3dom_333m.grb2: Kothon, solo ore di luce, pezzi da 3-4 ore.
Dentro hanno vento a 10 m (u, v), pressione e temperatura a 2 m: niente raffica, niente pioggia.
  - Pioggia e temporali restano quelli del modello di prima (si leggono con lo stesso orario).
  - La raffica la ricava la pagina dal rapporto raffica/vento del modello di prima, ora per ora e cella per cella.
  - Kothon copre solo le ore di luce e solo un riquadro: dove manca vale il 1 km (con una sfumatura sul bordo).

Uso nel lavoro "pagina": python3 pistrice/fenice.py scarica CARTELLA   (serve gh e GH_TOKEN)
unisci.py chiama alternative(d, ore, CARTELLA) e mette il risultato in dati["alt"]."""
import base64
import datetime as dt
import glob
import gzip
import json
import os
import re
import subprocess
import sys

import numpy as np

NODI = 1.943844
RIF = "Phoenician-Meteo/shift-wrf"
REL = "prove-grib"
INDICE = "ultima_tirreno-sud-palermo.json"
KOTHON = re.compile(r"^phoenician_(palermo[a-z-]*)_(\d{8}_\d{2})_h(\d+)_inv-no_3dom_333m\.grb2$")
SFUMA_KM = (1.0, 3.5)  # Kothon pesa 0 a 1 km dal bordo del suo riquadro e 1 a 3,5 km (i bordi dei nidi sono i punti piu' deboli)


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


def scarica(cart):
    """Scarica l'indice, i pezzi a 1 km dell'ultima corsa e i pezzi di Kothon delle due corse piu' recenti."""
    os.makedirs(cart, exist_ok=True)
    gh("release", "download", REL, "-R", RIF, "-p", INDICE, "-D", cart, "--clobber")
    corsa = json.load(open(os.path.join(cart, INDICE)))["corsa_id"]
    for d in ("1km", "3km"):
        try:
            gh("release", "download", REL, "-R", RIF, "-p", f"phoenician_tirreno-sud-palermo_{corsa}_h*_inv-no_2dom_{d}.grb2",
               "-D", cart, "--clobber")
        except Exception as e:
            if d == "1km":
                raise
            print("3 km non scaricato:", e)
    try:
        rid = gh("api", f"repos/{RIF}/releases/tags/{REL}", "--jq", ".id").strip()
        nomi = gh("api", "--paginate", f"repos/{RIF}/releases/{rid}/assets?per_page=100", "--jq", ".[].name").split()
        corse = sorted({m.group(2) for n in nomi for m in [KOTHON.match(n)] if m})[-2:]
        for c in corse:
            gh("release", "download", REL, "-R", RIF, "-p", f"phoenician_palermo*_{c}_h*_inv-no_3dom_333m.grb2",
               "-D", cart, "--clobber")
        print("Kothon, corse:", corse)
    except Exception as e:  # senza Kothon la pagina si fa lo stesso, solo con il 1 km
        print("Kothon non scaricato:", e)
    print("scaricato in", cart, ":", len(os.listdir(cart)), "file")


def leggi(percorso):
    """{istante: (lat, lon, u, v)} di un GRIB di Phoenician (vento a 10 m); lat dall'alto in basso."""
    import eccodes as ec
    tutti = {}
    with open(percorso, "rb") as f:
        while True:
            h = ec.codes_grib_new_from_file(f)
            if h is None:
                break
            cat, num = ec.codes_get(h, "parameterCategory"), ec.codes_get(h, "parameterNumber")
            if (cat, num) in ((2, 2), (2, 3)):
                rif = dt.datetime.strptime(f"{ec.codes_get(h, 'dataDate')}{ec.codes_get(h, 'dataTime'):04d}", "%Y%m%d%H%M")
                t = rif + dt.timedelta(minutes=ec.codes_get(h, "forecastTime"))
                ni, nj = ec.codes_get(h, "Ni"), ec.codes_get(h, "Nj")
                glat = ec.codes_get_array(h, "distinctLatitudes")
                glon = ec.codes_get_array(h, "distinctLongitudes")
                val = ec.codes_get_values(h).reshape(nj, ni)
                if ec.codes_get(h, "jScansPositively") == 0:
                    glat = np.sort(glat)[::-1]
                else:
                    glat = np.sort(glat)
                e = tutti.setdefault(t, [glat, glon, None, None])
                e[2 if num == 2 else 3] = val
            ec.codes_release(h)
    return {t: tuple(v) for t, v in tutti.items() if v[2] is not None and v[3] is not None}


def su_griglia(glat, glon, campo, lat, lon):
    """Bilineare dal campo regolare ai punti (lat 1D, lon 1D) -> (len(lat), len(lon)); fuori dal campo vale il bordo."""
    if glat[0] > glat[-1]:
        glat, campo = glat[::-1], campo[::-1]
    fj = np.interp(lat, glat, np.arange(len(glat)))
    fi = np.interp(lon, glon, np.arange(len(glon)))
    j0 = np.minimum(np.floor(fj).astype(int), len(glat) - 2)
    i0 = np.minimum(np.floor(fi).astype(int), len(glon) - 2)
    b, a = (fj - j0)[:, None], (fi - i0)[None, :]
    c = campo
    return ((1 - a) * (1 - b) * c[j0][:, i0] + a * (1 - b) * c[j0][:, i0 + 1]
            + (1 - a) * b * c[j0 + 1][:, i0] + a * b * c[j0 + 1][:, i0 + 1])


def pesi_kothon(glat, glon, lat, lon):
    """0-1 per ogni cella: quanto vale Kothon (0 fuori dal riquadro e sul bordo, 1 a piu' di 3,5 km dentro)."""
    la0, la1, lo0, lo1 = glat.min(), glat.max(), glon.min(), glon.max()
    LA, LO = lat[:, None], lon[None, :]
    k = 111.2
    d = np.minimum.reduce([(LA - la0) * k + 0 * LO, (la1 - LA) * k + 0 * LO,
                           (LO - lo0) * k * np.cos(np.radians(LA)), (lo1 - LO) * k * np.cos(np.radians(LA))])
    return np.clip((d - SFUMA_KM[0]) / (SFUMA_KM[1] - SFUMA_KM[0]), 0, 1)


def istanti_1km(cart, dom="1km"):
    """{istante: (lat, lon, u, v)}, dove due pezzi si toccano vale il pezzo dopo; e la corsa. dom: "1km" o "3km"."""
    corsa = json.load(open(os.path.join(cart, INDICE)))["corsa_id"]
    def inizio(f):
        return int(re.search(r"_h(\d+)_", os.path.basename(f)).group(1))
    out = {}
    for f in sorted(glob.glob(os.path.join(cart, f"phoenician_tirreno-sud-palermo_{corsa}_h*_inv-no_2dom_{dom}.grb2")), key=inizio):
        out.update(leggi(f))
    return out, corsa


def istanti_kothon(cart):
    """{istante all'ora piena: (lat, lon, u, v)} di Kothon: per ogni ora la corsa piu' recente che la copre."""
    out, corse = {}, {}
    for f in glob.glob(os.path.join(cart, "phoenician_palermo*_333m.grb2")):
        m = KOTHON.match(os.path.basename(f))
        if m:
            corse.setdefault(m.group(2), []).append((int(m.group(3)), f))
    for c in sorted(corse):  # dalla piu' vecchia: le piu' recenti sovrascrivono
        for _, f in sorted(corse[c]):
            for t, v in leggi(f).items():
                if t.minute == 0:
                    out[t] = v + (c,)
    return out


FATTORE = {"3km": 6, "1km": 4, "333m": 3}  # celle della carta (100 m) per cella salvata: 600 m per il 3 km, 400 m per il 1 km, 300 m per Kothon


def codifica(v, dd):
    """Come unisci.py, ma solo forza e direzione: mezzi nodi, 128 direzioni, differenze ora per ora, gzip e base64.
    La raffica non si salva: la pagina la ricava dal rapporto raffica/vento del modello di prima."""
    n = v[0].size
    blocchi = {"v": [], "d": []}
    for vv, d in zip(v, dd):
        blocchi["v"].append(np.clip(np.round(vv * 2), 0, 255).astype(np.int64).ravel())
        blocchi["d"].append(np.round(d / 360 * 128).astype(np.int64).ravel() % 128)
    pezzi = []
    for k in ("v", "d"):
        a = np.stack(blocchi[k])
        pezzi.append((np.diff(np.concatenate([np.zeros((1, n), np.int64), a]), axis=0) % 256).astype(np.uint8).ravel())
    return base64.b64encode(gzip.compress(np.concatenate(pezzi).tobytes(), 9)).decode()


def alternative(d, ore, cart):
    """d: dati di base della pagina (nx, ny, interno); ore: [(meta, ...)] del modello di prima (serve meta["t"]).
    Restituisce i modelli in piu' (lista di dict) oppure [] se i GRIB non ci sono. Ogni modello ha la sua griglia
    (nx, ny) piu' rada di quella della carta, sugli stessi estremi: la pagina la porta a 100 m."""
    try:
        uno, corsa = istanti_1km(cart)
    except Exception as e:
        print("Phoenician non letto:", e)
        return []
    if not uno:
        return []
    kot = istanti_kothon(cart)
    try:
        tre = istanti_1km(cart, "3km")[0]
    except Exception as e:
        print("Phoenician 3 km non letto:", e)
        tre = {}
    S0, N0, O0, E0 = d["interno"]
    out = []
    emessa = dt.datetime.strptime(corsa, "%Y%m%d_%H").strftime("%Y-%m-%dT%H:%MZ")
    for nome, titolo, sig in (("3km", "Phoenician 3 km", "Phoenician 3 km"), ("1km", "Phoenician 1 km", "Phoenician 1 km"),
                              ("333m", "Kothon 333 m", "Kothon 333 m")):
        if nome == "333m" and not kot:
            continue
        if nome == "3km" and not tre:
            continue
        nx, ny = max(8, round(d["nx"] / FATTORE[nome])), max(8, round(d["ny"] / FATTORE[nome]))
        lat = N0 - (np.arange(ny) + .5) / ny * (N0 - S0)
        lon = O0 + (np.arange(nx) + .5) / nx * (E0 - O0)
        idx, vv, dd, kk, pk = [], [], [], [], None
        for n, o in enumerate(ore):
            o = o[0] if isinstance(o, tuple) else o
            t = dt.datetime.strptime(o["t"], "%Y-%m-%dT%H:%M")
            sorg = tre if nome == "3km" else uno
            if t not in sorg:
                continue
            glat, glon, u1, v1 = sorg[t]
            U, V, usa = su_griglia(glat, glon, u1, lat, lon), su_griglia(glat, glon, v1, lat, lon), 0
            if nome == "333m" and t in kot:
                kla, klo, uk, vk, _c = kot[t]
                if pk is None:
                    pk = pesi_kothon(kla, klo, lat, lon)
                U = pk * su_griglia(kla, klo, uk, lat, lon) + (1 - pk) * U
                V = pk * su_griglia(kla, klo, vk, lat, lon) + (1 - pk) * V
                usa = 1
            idx.append(n)
            vv.append(np.hypot(U, V) * NODI)
            dd.append((np.degrees(np.arctan2(-U, -V)) + 360) % 360)
            kk.append(usa)
        if not idx or (nome == "333m" and not any(kk)):
            continue
        out.append({"nome": titolo, "sig": sig, "nx": nx, "ny": ny, "idx": idx, "k": kk, "corsa": emessa,
                    "bin": codifica(vv, dd)})
        print(titolo, ":", len(idx), "ore,", sum(kk), "con Kothon, griglia", nx, "x", ny, ", corsa", emessa,
              ",", len(out[-1]["bin"]) // 1024, "KB")
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "scarica":
        scarica(sys.argv[2])
    else:
        sys.exit(__doc__)
