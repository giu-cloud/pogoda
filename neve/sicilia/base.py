"""Rilievo della Sicilia per la neve (una volta sola): quota, pendenza, verso dove guarda il versante, orizzonte in 36 direzioni (le ombre
portate dai monti intorno) e quanto cielo si vede, per ogni cella di griglia.py. Rilievo Copernicus GLO-30, lo stesso della carta del sito.

  python3 neve/sicilia/base.py USCITA"""
import io, math, os, sys
import concurrent.futures as cf
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(QUI, "..", ".."), os.path.join(QUI, "..", "..", "phoenician"), QUI]
import griglia as G
from neve import ombre as O

LONTANO = 22000                                 # metri: fin dove si cercano i monti che fanno ombra
M = math.ceil(LONTANO / G.LATO)                 # margine in celle
_Z = None


def mosaico():
    """Quote medie per cella, con il margine; riga 0 = sud."""
    from base import leggi_dem                  # phoenician/base.py
    s, o = G.S - M * G.DLAT, G.O - M * G.DLON
    nj, ni = G.NJ + 2 * M, G.NI + 2 * M
    A, C = np.zeros((nj, ni), np.float64), np.zeros((nj, ni), np.int32)
    acqua = np.zeros((nj, ni), np.int32)
    for la in range(math.floor(s), math.ceil(s + nj * G.DLAT)):
        for lo in range(math.floor(o), math.ceil(o + ni * G.DLON)):
            a = leggi_dem(la, lo)               # 3600 x 3600 da sud a nord, o niente se e' tutto mare
            if a is None:
                continue
            j = np.floor((la + (np.arange(3600) + .5) / 3600 - s) / G.DLAT + 1e-9).astype(int)
            i = np.floor((lo + (np.arange(3600) + .5) / 3600 - o) / G.DLON + 1e-9).astype(int)
            oj, oi = (j >= 0) & (j < nj), (i >= 0) & (i < ni)
            k = (j[oj][:, None] * ni + i[oi][None]).ravel()
            v = a[oj][:, oi].astype(np.float64).ravel()
            A += np.bincount(k, v, nj * ni).reshape(nj, ni)
            C += np.bincount(k, minlength=nj * ni).reshape(nj, ni).astype(np.int32)
            acqua += np.bincount(k, v <= .05, nj * ni).reshape(nj, ni).astype(np.int32)
            print("rilievo", la, lo, "massimo", a.max(), flush=True)
    return np.where(C > 0, A / np.maximum(C, 1), 0).astype(np.float32), (C > 0) & (acqua < C * .5)


def _striscia(q):
    """Orizzonte per un gruppo di celle. La matrice ha la riga 0 a sud: si passa a quella con il nord in alto, come vuole ombre.py."""
    r, c = q
    return O.orizzonte(_Z, G.LATO, r, c, LONTANO)


def main():
    global _Z
    usc = sys.argv[1]
    os.makedirs(usc, exist_ok=True)
    z, terra = mosaico()
    zn = z[::-1]                                # nord in alto
    pend, espo = O.pendio(zn, G.LATO)
    J, I = np.meshgrid(np.arange(G.NJ), np.arange(G.NI), indexing="ij")
    t = terra[M:M + G.NJ, M:M + G.NI]
    j, i = J[t], I[t]                           # solo la terra, da sud a nord
    r, c = (z.shape[0] - 1 - (j + M)).astype(float), (i + M).astype(float)
    _Z = zn
    pezzi = np.array_split(np.arange(len(j)), 64)
    with cf.ProcessPoolExecutor(os.cpu_count()) as ex:
        oriz = np.concatenate(list(ex.map(_striscia, [(r[p], c[p]) for p in pezzi])), axis=1)
    ri, ci = r.astype(int), c.astype(int)
    p, e = pend[ri, ci], espo[ri, ci]
    sv = O.cielo(oriz, p, e)
    f = os.path.join(usc, "versanti.npz")
    O.scrivi(f, zn[ri, ci], p, e, oriz, sv, j=j.astype(np.int16), i=i.astype(np.int16))
    # quota media a maglie larghe: serve a sapere a che altezza stanno le celle dei modelli meteo
    b = z[:z.shape[0] // 4 * 4, :z.shape[1] // 4 * 4].reshape(z.shape[0] // 4, 4, -1, 4).mean(axis=(1, 3))
    np.savez_compressed(os.path.join(usc, "quote.npz"), z=np.round(b).astype(np.int16), s=G.S - M * G.DLAT, o=G.O - M * G.DLON, dj=G.DLAT * 4, di=G.DLON * 4)
    g = np.degrees(p)
    q = zn[ri, ci]
    print(f"celle di terra {len(j)} su {G.NJ} x {G.NI}; oltre 300 m {int((q > 300).sum())}, oltre 800 m {int((q > 800).sum())}, massimo {q.max():.0f} m; pendenza media {g.mean():.1f}, oltre 800 m {g[q > 800].mean():.1f}; {os.path.getsize(f) / 1e6:.1f} MB")
    for nome, la, lo in (("Piano Battaglia", 37.876, 14.027), ("Pizzo Carbonara", 37.893, 14.025), ("Rifugio Sapienza", 37.700, 14.999), ("Etna cima", 37.751, 14.994), ("Floresta", 37.988, 14.909), ("Enna", 37.567, 14.279)):
        k = np.hypot((G.LAT[j] - la), (G.LON[i] - lo) * .79).argmin()
        print(f"  {nome}: {q[k]:.0f} m, pendenza {g[k]:.0f}, verso {np.degrees(e[k]):.0f}, orizzonte a sud {np.degrees(oriz[18, k]):.0f}, cielo {sv[k]:.2f}")


if __name__ == "__main__":
    main()
