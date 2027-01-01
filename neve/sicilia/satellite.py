"""Neve vista da Sentinel-2 (20 metri) riportata sulle celle della neve: serve a controllare il calcolo, versante per versante.

  python3 neve/sicilia/satellite.py CARTELLA DA A      per esempio 2025-12-01 2026-04-15

Ogni giorno: sat_AAAAMMGG.npz con f = parte della cella coperta di neve (0-200, 255 = nuvole o niente) e u = immagini unite.
Neve: indice NDSI (verde contro infrarosso) oppure classe «neve» di Sen2Cor; nuvole e loro ombre dalla classe di Sen2Cor, allargate di 100 m.
Fonte: dati Copernicus Sentinel, elaborati; lettura dall'archivio pubblico Element 84 su AWS."""
import json, math, os, sys, urllib.request
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griglia as G

R = (37.50, 38.10, 13.20, 15.12)      # Sicani alti, Madonie, Nebrodi, Etna
TILE = ("33SVB", "33SVC", "33SUB", "33SUC")


def cerca(da, a):
    out, u = [], "https://earth-search.aws.element84.com/v1/search"
    q = {"collections": ["sentinel-2-l2a"], "bbox": [R[2], R[0], R[3], R[1]], "datetime": f"{da}T00:00:00Z/{a}T23:59:59Z", "limit": 200, "query": {"eo:cloud_cover": {"lt": 60}}}
    while True:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(q).encode(), headers={"Content-Type": "application/json"}), timeout=90).read())
        out += d["features"]
        n = [l for l in d.get("links", []) if l["rel"] == "next"]
        if not n or not d["features"]:
            return [f for f in out if any(t in f["id"] for t in TILE)]
        q = n[0]["body"]


def main():
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window
    from scipy.ndimage import binary_dilation
    cart, da, a = sys.argv[1:4]
    os.makedirs(cart, exist_ok=True)
    j0, j1 = int((R[0] - G.S) / G.DLAT), int((R[1] - G.S) / G.DLAT)
    i0, i1 = int((R[2] - G.O) / G.DLON), int((R[3] - G.O) / G.DLON)
    giorni = {}
    for f in cerca(da, a):
        giorni.setdefault(f["id"].split("_")[2], []).append(f)
    print({k: [(f["id"][:9], round(f["properties"]["eo:cloud_cover"])) for f in v] for k, v in sorted(giorni.items())}, flush=True)
    for g, ff in sorted(giorni.items()):
        N, C, V = (np.zeros((j1 - j0) * (i1 - i0)) for _ in range(3))
        for f in ff:
            try:
                A = f["assets"]
                with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3"):
                    with rasterio.open(A["scl"]["href"]) as s:
                        tr, crs, h, w = s.transform, s.crs, s.height, s.width
                        # finestra che copre la zona
                        xs, ys = transform("EPSG:4326", crs, [R[2], R[3], R[2], R[3]], [R[0], R[0], R[1], R[1]])
                        c0, c1 = max(0, int((min(xs) - tr.c) / 20)), min(w, int((max(xs) - tr.c) / 20) + 1)
                        r0, r1 = max(0, int((tr.f - max(ys)) / 20)), min(h, int((tr.f - min(ys)) / 20) + 1)
                        if c1 - c0 < 20 or r1 - r0 < 20:
                            continue
                        W = Window(c0, r0, c1 - c0, r1 - r0)
                        scl = s.read(1, window=W)
                    with rasterio.open(A["swir16"]["href"]) as s:
                        sw = s.read(1, window=W).astype(np.float32)
                    W2 = Window(c0 * 2, r0 * 2, (c1 - c0) * 2, (r1 - r0) * 2)
                    b = {}
                    for k in ("green", "red", "nir"):
                        with rasterio.open(A[k]["href"]) as s:
                            x = s.read(1, window=W2).astype(np.float32)
                            b[k] = x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2).mean(axis=(1, 3))
                if not f["properties"].get("earthsearch:boa_offset_applied", True):
                    sw -= 1000; b = {k: v - 1000 for k, v in b.items()}
                ndsi = (b["green"] - sw) / np.maximum(b["green"] + sw, 1)
                neve = (scl == 11) | ((ndsi > .4) & (b["green"] > 900) & (b["nir"] > 800))
                nube = binary_dilation(np.isin(scl, (8, 9, 10)), iterations=5) & ~((scl == 11)) | np.isin(scl, (0, 1, 3))
                neve &= (scl != 6)
                X = tr.c + (np.arange(c0, c1) + .5) * 20; Y = tr.f - (np.arange(r0, r1) + .5) * 20
                # posizione di ogni pixel: la proiezione si calcola ogni 20 pixel e si interpola
                kx, ky = np.unique(np.r_[np.arange(0, len(X), 20), len(X) - 1]), np.unique(np.r_[np.arange(0, len(Y), 20), len(Y) - 1])
                gx, gy = np.meshgrid(X[kx], Y[ky])
                lo, la = transform(crs, "EPSG:4326", gx.ravel(), gy.ravel())
                from scipy.interpolate import RegularGridInterpolator as RI
                P = np.stack(np.meshgrid(np.arange(len(Y)), np.arange(len(X)), indexing="ij"), -1).reshape(-1, 2)
                la, lo = (RI((ky, kx), np.array(q).reshape(gx.shape))(P) for q in (la, lo))
                j, i = np.floor((la - G.S) / G.DLAT).astype(int) - j0, np.floor((lo - G.O) / G.DLON).astype(int) - i0
                ok = (j >= 0) & (j < j1 - j0) & (i >= 0) & (i < i1 - i0)
                k = j[ok] * (i1 - i0) + i[ok]
                buono, nv = (~nube).ravel()[ok], neve.ravel()[ok]
                m = len(N)
                C += np.bincount(k, minlength=m); V += np.bincount(k, buono, m); N += np.bincount(k, nv & buono, m)
                print("  ", f["id"], f"neve {100 * (neve & ~nube).mean():.2f} %, nuvole {100 * nube.mean():.0f} %", flush=True)
            except Exception as e:
                print("  ", f["id"], "non letta:", type(e).__name__, str(e)[:200], flush=True)
        q = np.where((C > 0) & (V >= .7 * C), np.round(200 * N / np.maximum(V, 1)), 255).astype(np.uint8).reshape(j1 - j0, i1 - i0)
        if (q != 255).mean() < .05:
            continue
        np.savez_compressed(os.path.join(cart, f"sat_{g}.npz"), f=q, j0=j0, i0=i0)
        print(g, f"visibile {100 * (q != 255).mean():.0f} %, con neve {((q != 255) & (q >= 100)).sum() * G.LATO ** 2 / 1e6:.0f} km2", flush=True)


if __name__ == "__main__":
    main()
