"""Pendenza, esposizione e orizzonte di ogni cella delle carte strette (e della casa): dicono chi sta al sole e chi in ombra.
Una tantum, insieme alle carte di base. Rilievo Copernicus GLO-30 letto con un margine intorno alla carta, perche' l'ombra arriva anche da fuori.
Nei file non c'e' nessuna coordinata."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import casa, SUF
from mappa.geo import riquadro, LATI

QUI = os.path.dirname(os.path.abspath(__file__))
N = 150


def campiona(z, r, c):
    """Valore bilineare di z alle righe r e colonne c (indici reali)."""
    r, c = np.clip(r, 0, z.shape[0] - 1.001), np.clip(c, 0, z.shape[1] - 1.001)
    i, j = r.astype(int), c.astype(int)
    a, b = r - i, c - j
    return (z[i, j] * (1 - a) + z[i + 1, j] * a) * (1 - b) + (z[i, j + 1] * (1 - a) + z[i + 1, j + 1] * a) * b


def orizzonte(z, passo, r, c, dmax):
    """Altezza dell'orizzonte (radianti) in 36 direzioni da nord in senso orario, per i punti r, c della matrice z (riga 0 = nord)."""
    q0 = campiona(z, r, c)
    dist, d = [], passo * 1.0
    while d < dmax:
        dist.append(d)
        d = max(d * 1.09, d + passo * .75)
    fuori = np.zeros((36,) + r.shape, np.float32)
    for k in range(36):
        a = 2 * math.pi * k / 36
        m = np.zeros_like(q0)
        for d in dist:
            zz = campiona(z, r - math.cos(a) * d / passo, c + math.sin(a) * d / passo)
            m = np.maximum(m, (zz - q0 - d * d / 1.47e7) / d)   # curvatura della Terra
        fuori[k] = np.arctan(m)
    return fuori


def pendio(z, passo):
    gy, gx = np.gradient(z, passo)          # gy cresce verso sud, gx verso est
    return np.arctan(np.hypot(gx, gy)), np.arctan2(-gx, gy) % (2 * math.pi)   # verso dove scende: est = -gx, nord = +gy


def cielo(oriz, pend, espo):
    """Quota di cielo visibile dal versante (Dozier e Frew 1990)."""
    s = 0
    for k in range(36):
        a = 2 * math.pi * k / 36
        H = math.pi / 2 - np.maximum(oriz[k], 0)
        # il versante stesso copre il cielo dietro di se'
        prop = np.arctan(np.tan(pend) * -np.cos(a - espo))
        H = np.minimum(H, math.pi / 2 - np.maximum(prop, 0))
        s = s + np.cos(pend) * np.sin(H) ** 2 + np.sin(pend) * np.cos(a - espo) * (H - np.sin(H) * np.cos(H))
    return np.clip(s / 36, .2, 1)


def scrivi(f, z, pend, espo, oriz, sv, **altro):
    np.savez_compressed(f, z=np.round(np.clip(z, 0, 6500) * 10).astype(np.uint16), pend=np.round(np.degrees(pend) * 4).astype(np.uint8), espo=np.round(np.degrees(espo) / 360 * 255).astype(np.uint8),
                        oriz=np.round(np.clip(np.degrees(oriz), 0, 63) * 4).astype(np.uint8), cielo=np.round(sv * 250).astype(np.uint8), **altro)


def leggi(f):
    """(z, pend, espo, oriz, cielo) in metri e radianti."""
    d = np.load(f)
    return d["z"] / 10.0, np.radians(d["pend"] / 4.0), np.radians(d["espo"] / 255 * 360), np.radians(d["oriz"] / 4.0), d["cielo"] / 250.0


def carta(lat, lon, lato):
    from mappa.base import rilievo, NB
    margine = 10 if lato <= 30 else 15 if lato <= 70 else 20    # km per parte
    largo = lato + 2 * margine
    z = rilievo(riquadro(lat, lon, largo))
    cella = lato / N * 1000                                      # metri
    # griglia del calcolo: passo = una cella della carta (ma mai sotto i 30 m veri del rilievo)
    fine = largo * 1000 / NB
    k = max(1, int(round(max(cella / 3, 30) / fine)))
    m = NB // k
    zz = z[:m * k, :m * k].reshape(m, k, m, k).mean(axis=(1, 3))
    passo = fine * k
    # la cella della carta e' la media del rilievo; pendenza su un intorno di una cella
    from scipy.ndimage import uniform_filter
    zl = uniform_filter(zz, max(1, int(round(cella / passo))))
    p, e = pendio(zl, passo)
    i = (np.arange(N) + .5) * cella / passo + margine * 1000 / passo - .5
    r, c = np.meshgrid(i, i, indexing="ij")
    ri, ci = np.round(r).astype(int), np.round(c).astype(int)
    q, pend, espo = campiona(zl, r, c), p[ri, ci], e[ri, ci]
    oriz = orizzonte(zz, passo, r, c, margine * 1000)
    sv = cielo(oriz, pend, espo)
    f = os.path.join(QUI, "..", "mappa", "base" + SUF, f"ombre_{lato}.npz")
    scrivi(f, q, pend, espo, oriz, sv)
    print(f"ombre {lato} km: pendenza media {np.degrees(pend).mean():.1f} gradi, massima {np.degrees(pend).max():.0f}; orizzonte medio a sud {np.degrees(oriz[18]).mean():.1f}, massimo {np.degrees(oriz).max():.0f}; {os.path.getsize(f) / 1e3:.0f} KB")
    if lato == min(LATI):                                        # la casa: rilievo a 30 m, pendenza sui 90 m intorno
        zc = uniform_filter(zz, max(1, int(round(90 / passo))))
        pc, ec = pendio(zc, passo)
        u = np.array([(m - 1) / 2.0])
        o = orizzonte(zz, passo, u, u, margine * 1000)
        a, b = int(round(u[0])), int(round(u[0]))
        scrivi(os.path.join(QUI, "..", "mappa", "base" + SUF, "ombre_casa.npz"), campiona(zz, u, u), pc[a:a + 1, b], ec[a:a + 1, b], o, cielo(o, pc[a:a + 1, b], ec[a:a + 1, b]))
        print("ombre della casa: fatte")


def main():
    lat, lon, _ = casa()
    for lato in LATI:
        if lato > 300:
            continue
        try:
            carta(lat, lon, lato)
        except Exception as ex:
            print(f"ombre {lato} km: NON RIUSCITE, {type(ex).__name__}: {ex}")


if __name__ == "__main__":
    main()
