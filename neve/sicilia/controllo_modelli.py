"""Mette da parte la neve che ICON-2I ed ECMWF prevedono per conto loro (caduta e a terra), per confrontarla con la nostra.
  python3 neve/sicilia/controllo_modelli.py CARTELLA"""
import datetime as dt, os, sys
import numpy as np
import tempo as P
ph = P.ph
cart = sys.argv[1]
c = dt.datetime.strptime(str(np.load(os.path.join(cart, "icon.npz"))["corsa"]), "%Y%m%d_%H") if len(sys.argv) < 3 else dt.datetime.strptime(sys.argv[2], "%Y%m%d_%H")
out = {}
for v in ("SNOW_GSP", "SNOW_CON", "GRAU_GSP", "RAIN_GSP", "RAIN_CON", "W_SNOW", "H_SNOW", "SNOWLMT"):
    try:
        x = {}
        for m, la, lo, q in ph.messaggi(ph.http(P.ic_url(c, v, "isothermZero-0" if v == "SNOWLMT" else "surface-0"), t=900), P.BOX):
            if m["t"].hour % 3 == 0:
                x[m["t"]] = q
        t = sorted(x); out[v] = np.stack([x[k] for k in t]).astype(np.float32); out["t_" + v] = np.array([P.minuti(k) for k in t]); print(v, len(t), float(np.nanmax(out[v])), flush=True)
    except Exception as e:
        print(v, type(e).__name__, e, flush=True)
base = dict(la=la, lo=lo)
np.savez_compressed(os.path.join(cart, "controllo.npz"), **base, **out)
e = ph.corsa_ec(); ph.BOX = P.BOX
ps = list(range(0, 145, 6))
la_, lo_ = np.round(np.arange(P.BOX[0], P.BOX[1], .1), 3), np.round(np.arange(P.BOX[2], P.BOX[3], .1), 3)
for prova in range(3):
    try:
        d = ph.scarica_ec(e, [("0p1", p) for p in ps], {"sf", "tp", "sd", "rsn"})
        for k in ("sf", "tp", "sd", "rsn"):
            out["ec_" + k] = np.stack([ph.su(*d[p][k], la_, lo_) for p in ps]).astype(np.float32)
        base.update(ela=la_, elo=lo_, et=np.array([P.minuti(e + dt.timedelta(hours=p)) for p in ps]))
        break
    except Exception as x:
        print("ECMWF", type(x).__name__, x, flush=True)
np.savez_compressed(os.path.join(cart, "controllo.npz"), **base, **out)
