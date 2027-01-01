"""Le serie ora per ora di ogni luogo del sito della Sicilia.

  serie(CARTELLA_DATI, extra) -> Serie     CARTELLA_DATI = il ramo "phoenician" (pezzetti fatti da phoenician/dati.py)
  python3 sicilia/serie.py CARTELLA_DATI EXTRA.npz       scarica umidita', sole e neve che nei pezzetti non ci sono (solo a corsa nuova)

Riga h (ora italiana): temperatura, vento e nuvole alle h; pioggia, raffica e temporali fra le h e le h+1.
Vento, raffica e temperatura: Phoenician 1 km finche' c'e', poi ICON-2I, poi ECMWF. Pioggia, nuvole, temporali: Phoenician finche' ha i suoi file meteo (dal 2/1/2027), poi ICON-2I, poi ECMWF. Umidita' e sole: ICON-2I poi ECMWF."""
import datetime as dt
import gzip
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

from aree import A as AR

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, "..", "phoenician"))
ROMA = ZoneInfo("Europe/Rome")
E0 = dt.datetime(1970, 1, 1)
GRAD = 6.5e-3            # gradi per metro di quota
MANCA = -32768
VER = 3                  # si cambia quando cambia il contenuto di extra.npz


def luoghi():
    return json.load(open(os.path.join(QUI, AR["file"]), encoding="utf-8"))


class Pezzi:
    """legge i valori di un modello in punti dati, dai pezzetti"""
    def __init__(self, cart, chiave):
        ind = json.load(open(os.path.join(cart, "indice.json")))
        self.m = ind["modelli"].get(chiave)
        self.k, self.cart, self.scale = chiave, cart, ind["scale"]
        if self.m:
            self.t = np.array(self.m["t"])        # minuti dal 1970, UTC
            self.L = self.m["livelli"][0]

    def dentro(self, la, lo):
        L = self.L
        j, i = (la - L["lat0"]) / L["dlat"], (lo - L["lon0"]) / L["dlon"]
        return (j > -.5) & (j < L["nj"] - .5) & (i > -.5) & (i < L["ni"] - .5)

    def punti(self, la, lo):
        """{variabile: (istanti, punti)}; fuori dall'area: nan"""
        L, m, TS, TC = self.L, self.m, self.m["ts"], self.m["tc"]
        ok = self.dentro(la, lo)
        J = np.clip(np.rint((la - L["lat0"]) / L["dlat"]), 0, L["nj"] - 1).astype(int)
        I = np.clip(np.rint((lo - L["lon0"]) / L["dlon"]), 0, L["ni"] - 1).astype(int)
        nt, out = len(self.t), {}
        for g, vv in m["gruppi"].items():
            A = np.full((len(vv), nt, len(la)), np.nan, np.float32)
            for tj, ti in {(j // TS, i // TS) for j, i, o in zip(J, I, ok) if o}:
                q = np.where(ok & (J // TS == tj) & (I // TS == ti))[0]
                nj, ni = min(TS, L["nj"] - tj * TS), min(TS, L["ni"] - ti * TS)
                for tc in range(0, nt, TC):
                    f = os.path.join(self.cart, self.k, m["corsa"], g, f"0_{tj}_{ti}_{tc // TC}.bin")
                    b = np.frombuffer(gzip.decompress(open(f, "rb").read()), np.uint8)
                    n = min(TC, nt - tc)
                    if g == "v":
                        d = b.astype(np.int64)
                    else:
                        h = len(b) // 2
                        d = b[:h].astype(np.int64) + 256 * b[h:].astype(np.int64)
                    d = d.reshape(len(vv), n, nj, ni).copy()
                    d[..., 0] = np.cumsum(d[..., 0], axis=-1)
                    d = np.cumsum(d, axis=-1)[:, :, J[q] - tj * TS, I[q] - ti * TS]
                    for w, k in enumerate(vv):
                        if g == "v":
                            x = d[w] % 256
                            x = (np.where(x > 127, x - 256, x) if k in "uv" else x) / 2 * 1.852   # km/h
                        else:
                            x = d[w] % 65536
                            x = np.where(x > 32767, x - 65536, x)
                            s, o = self.scale[k]
                            x = np.where(x == MANCA, np.nan, x / s + o)
                        A[w, tc:tc + n, q] = x.T
            out.update({k: A[w] for w, k in enumerate(vv)})
        return out


    def strato(self, k, g="v"):
        """un istante intero del gruppo: {variabile: (nj, ni)} (vento in nodi, il resto nelle sue unita')"""
        L, m, TS, TC = self.L, self.m, self.m["ts"], self.m["tc"]
        vv, tc = m["gruppi"][g], k // TC
        A = np.full((len(vv), L["nj"], L["ni"]), np.nan, np.float32)
        n = min(TC, len(self.t) - tc * TC)
        for tj in range(-(-L["nj"] // TS)):
            for ti in range(-(-L["ni"] // TS)):
                nj, ni = min(TS, L["nj"] - tj * TS), min(TS, L["ni"] - ti * TS)
                f = os.path.join(self.cart, self.k, m["corsa"], g, f"0_{tj}_{ti}_{tc}.bin")
                b = np.frombuffer(gzip.decompress(open(f, "rb").read()), np.uint8).astype(np.int64)
                if g != "v":   # due byte: prima i bassi poi gli alti
                    b = b[:len(b) // 2] + 256 * b[len(b) // 2:]
                    d = b.reshape(len(vv), n, nj, ni)[:, k % TC].copy()
                    d[..., 0] = np.cumsum(d[..., 0], axis=-1)
                    d = np.cumsum(d, axis=-1) % 65536
                    for w, q in enumerate(vv):
                        x = np.where(d[w] > 32767, d[w] - 65536, d[w]); s, o = self.scale[q]
                        A[w, tj * TS:tj * TS + nj, ti * TS:ti * TS + ni] = np.where(x == MANCA, np.nan, x / s + o)
                    continue
                d = b.reshape(len(vv), n, nj, ni)[:, k % TC].copy()
                d[..., 0] = np.cumsum(d[..., 0], axis=-1)
                d = np.cumsum(d, axis=-1) % 256
                for w, q in enumerate(vv):
                    x = np.where(d[w] > 127, d[w] - 256, d[w]) if q in "uv" else d[w]
                    A[w, tj * TS:tj * TS + nj, ti * TS:ti * TS + ni] = x / 2
        return {q: A[w] for w, q in enumerate(vv)}


# ---------------------------------------------------------------- quello che nei pezzetti non c'e'
def scarica_extra(cart, file):
    import concurrent.futures as cf
    import dati as ph       # phoenician/dati.py
    LL = luoghi()["luoghi"]
    ind = json.load(open(os.path.join(cart, "indice.json")))["modelli"]
    ci, ce = ind["icon"]["corsa"], ind["ecmwf"]["corsa"]
    if os.path.exists(file):
        v = np.load(file)
        if "ver" in v and int(v["ver"]) == VER and str(v["icon"]) == ci and str(v["ec"]) == ce and len(v["i_ur"][0]) == len(LL):
            print("extra: gia' quelli di", ci, ce); return
    out = dict(icon=ci, ec=ce, ver=VER)
    box = AR["extra"]
    P = lambda k: (np.array([l[k][0] for l in LL]), np.array([l[k][1] for l in LL]))
    vicino = lambda la, lo, a, b: (np.abs(la[:, None] - a).argmin(0), np.abs(lo[:, None] - b).argmin(0))
    # ICON-2I
    c = dt.datetime.strptime(ci, "%Y%m%d_%H")
    fl = dict(T_2M="heightAboveGround-2", TD_2M="heightAboveGround-2", ASWDIR_S="surface-0", ASWDIFD_S="surface-0", T_G="surface-0", H_SNOW="surface-0")
    a, b = P("icon")

    def var(v):
        x = {}
        for m, la, lo, q in ph.messaggi(ph.http(f"{ph.IC}/{c:%Y%m%d%H}/{v}/ICON_2I_SURFACE_PRESSURE_LEVELS_{c:%Y%m%d%H}_{fl[v]}.grib", t=900), box):
            j, i = vicino(la, lo, a, b)
            x[m["t"]] = q[j, i]
        print("  ICON-2I", v, len(x), "istanti", flush=True)
        return v, x
    with cf.ThreadPoolExecutor(2) as ex:
        d = dict(ex.map(var, fl))
    T = [E0 + dt.timedelta(minutes=int(t)) for t in ind["icon"]["t"]]
    vuoto = np.full(len(LL), np.nan, np.float32)
    S = {v: np.stack([d[v].get(t, vuoto) for t in T]) for v in fl}
    es = lambda t: np.exp(17.625 * t / (t + 243.04))
    out["i_ur"] = np.clip(100 * es(S["TD_2M"] - 273.15) / es(S["T_2M"] - 273.15), 1, 100)
    out["i_tg"] = S["T_G"] - 273.15
    out["i_ns"] = S["H_SNOW"] * 100
    n = np.arange(len(T))[:, None]
    for v, k in (("ASWDIR_S", "i_sd"), ("ASWDIFD_S", "i_sf")):   # medie dall'inizio della corsa -> medie dell'ora che finisce all'istante
        q = np.nan_to_num(S[v]) * n
        out[k] = np.maximum(np.diff(q, axis=0, prepend=q[:1]), 0)
    # ECMWF
    c = dt.datetime.strptime(ce, "%Y%m%d_%H")
    ore = [int(t - ind["ecmwf"]["t"][0]) // 60 for t in ind["ecmwf"]["t"]]
    d = ph.scarica_ec(c, [("0p1" if p <= 144 else "0p25", p) for p in ore], {"2t", "2d", "ssrd", "sf", "skt"})
    a, b = P("ec")
    MA = [i for i, l in enumerate(LL) if "ma" in l]
    ma, mb = np.array([LL[i]["ma"][0] for i in MA]), np.array([LL[i]["ma"][1] for i in MA])

    def al(p, k, a, b):
        if k not in d[p]:
            return np.full(len(a), np.nan)
        la, lo, q = d[p][k]
        j, i = vicino(la, lo, a, b)
        return q[j, i]
    G = lambda k: np.stack([al(p, k, a, b) for p in ore])
    out["e_ur"] = np.clip(100 * es(G("2d") - 273.15) / es(G("2t") - 273.15), 1, 100)
    dp = np.diff(np.array(ore, float), prepend=ore[0] - 3)[:, None]
    rad = np.nan_to_num(G("ssrd")); out["e_sw"] = np.maximum(np.diff(rad, axis=0, prepend=rad[:1]), 0) / dp / 3600
    sf = np.nan_to_num(G("sf")) * 1000; out["e_nv"] = np.maximum(np.diff(sf, axis=0, prepend=sf[:1]), 0) / dp
    # acqua del mare: temperatura della superficie di notte, la piu' alta fra le celle vicine (di notte la terra e' piu' fredda del mare)
    acqua = np.full(len(LL), np.nan)
    notti = [p for p in ore if p <= 48 and (c.hour + p) % 24 == 3]
    q9 = []
    for p in notti:
        la, lo, q = d[p]["skt"]
        j, i = vicino(la, lo, ma, mb)
        q9.append(np.max([q[np.clip(j + a_, 0, len(la) - 1), np.clip(i + b_, 0, len(lo) - 1)] for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)], axis=0))
    acqua[MA] = np.mean(q9, axis=0) - 273.15
    # dove attorno c'e' quasi solo terra (coste ripide) la superficie di notte e' troppo fredda: vale il valore tipico dei posti di mare entro 60 km
    a0 = acqua[MA].copy()
    for k in range(len(MA)):
        d_ = np.hypot((ma - ma[k]) * 111.2, (mb - mb[k]) * 82)
        tip = np.median(np.sort(a0[d_ < 60])[-max(1, int((d_ < 60).sum() * .6)):])
        if a0[k] < tip - 1.2:
            acqua[MA[k]] = tip
    out["acqua"] = acqua
    np.savez_compressed(file, **{k: (v.astype(np.float32) if hasattr(v, "dtype") else v) for k, v in out.items()})
    print("extra: ICON-2I", ci, "ECMWF", ce)
    for k in ("i_ur", "i_tg", "i_ns", "i_sd", "i_sf", "e_ur", "e_sw", "e_nv", "acqua"):
        q = out[k]; print(f"  {k}: min {np.nanmin(q):.1f} media {np.nanmean(q):.1f} max {np.nanmax(q):.1f} mancanti {np.isnan(q).mean():.1%}")


# ---------------------------------------------------------------- serie
def sole(la, lo, t):
    return float(sole_v(la, lo, t))


def sole_v(la, lo, t):
    """altezza del sole in gradi (t: datetime UTC; la, lo anche vettori)"""
    g = (t - dt.datetime(2000, 1, 1, 12)).total_seconds() / 86400
    L, M = np.radians((280.46 + .9856474 * g) % 360), np.radians((357.528 + .9856003 * g) % 360)
    la_ = L + np.radians(1.915) * np.sin(M) + np.radians(.02) * np.sin(2 * M)
    ob = np.radians(23.439)
    ra, de = np.arctan2(np.cos(ob) * np.sin(la_), np.cos(la_)), np.arcsin(np.sin(ob) * np.sin(la_))
    ts = np.radians((280.46061837 + 360.98564736629 * g + lo) % 360) - ra
    return np.degrees(np.arcsin(np.sin(np.radians(la)) * np.sin(de) + np.cos(np.radians(la)) * np.cos(de) * np.cos(ts)))


def alba_tramonto(la, lo, giorno):
    """ore locali decimali di alba e tramonto (giorno: date)"""
    m = dt.datetime.combine(giorno, dt.time(), ROMA).astimezone(dt.timezone.utc).replace(tzinfo=None)
    h = [sole(la, lo, m + dt.timedelta(minutes=k)) > -.833 for k in range(0, 1440, 2)]
    su = next((k for k in range(1, 720) if h[k] and not h[k - 1]), 0)
    giu = next((k for k in range(1, 720) if h[k - 1] and not h[k]), 719)
    return su / 30, giu / 30


class Serie:
    pass


def memoria(s, d, extra, m0):
    """Le corse nuove cominciano a meta' giornata: le ore di oggi che non coprono piu' si prendono dal giro di prima (ore.npz),
    cosi' massima e minima di oggi restano giuste. Poi si riscrive il file con le ore di oggi e dei due giorni dopo."""
    f = os.path.join(os.path.dirname(os.path.abspath(extra)), "ore.npz")
    t = np.array([(x - E0).total_seconds() for x in s.ore_utc])
    n = len(s.luoghi)
    if os.path.exists(f):
        v = np.load(f)
        if v["T"].shape[1] == n:
            buco = np.isnan(d["T"]).any(1) | np.isnan(d["pio"]).any(1) | np.isnan(d["ur"]).any(1)
            for i in np.where(buco & (s.ore_utc_arr <= np.datetime64(s.adesso)))[0]:
                j = np.where(v["t"] == t[i])[0]
                if len(j):
                    for k in d:
                        if k in v:
                            d[k][i] = v[k][j[0]]
                    s.fonte[i] = v["fonte"][j[0]]
    buone = [i for i in range(min(48, len(t))) if np.isfinite(d["T"][i]).all() and np.isfinite(d["pio"][i]).all()]
    np.savez_compressed(f, t=t[buone], fonte=s.fonte[buone], **{k: a[buone].astype(np.float32) for k, a in d.items()})


def taglia(s):
    """via le prime ore che nessuna corsa copre (tutte le liste restano allineate); le altre devono esserci per ogni luogo"""
    ok = np.isfinite(s.d["T"]).all(1) & np.isfinite(s.d["pio"]).all(1) & np.isfinite(s.d["w"]).all(1)
    h0 = int(ok.argmax())
    if not ok[h0] or s.ore_utc[h0] > s.adesso:
        raise SystemExit(f"serie: nessun dato per l'ora corrente ({s.adesso:%d/%m %H:%M} UTC); restano le pagine di prima")
    s.d = {k: a[h0:] for k, a in s.d.items()}
    s.ore, s.ore_utc, s.fonte = s.ore[h0:], s.ore_utc[h0:], s.fonte[h0:]
    if hasattr(s, "fonte_pioggia"):
        s.fonte_pioggia = s.fonte_pioggia[h0:]
    for m in s.mare.values():
        for k in m:
            if k != "acqua":
                m[k] = m[k][h0:]


def serie(cart, extra, ora=None):
    LL = luoghi()["luoghi"]
    n = len(LL)
    x = np.load(extra)
    ora = ora or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    q = np.array([l["q"] for l in LL], float)
    M = {k: Pezzi(cart, s) for k, s in (("ph1", "ph1"), ("icon", "icon"), ("ec", "ecmwf"))}
    D, Z = {}, {}
    for k, p in M.items():
        if p.m:
            la, lo, z = (np.array([l[k][w] for l in LL], float) for w in range(3))
            D[k] = p.punti(la, lo); Z[k] = z
    oggi = ora.replace(tzinfo=dt.timezone.utc).astimezone(ROMA).date()
    m0 = dt.datetime.combine(oggi, dt.time(), ROMA).astimezone(dt.timezone.utc).replace(tzinfo=None)
    fine = E0 + dt.timedelta(minutes=int(M["ec"].t[-1]))
    H = [m0 + dt.timedelta(hours=k) for k in range(int((fine - m0).total_seconds() // 3600)) if (m0 + dt.timedelta(hours=k)) < m0 + dt.timedelta(days=7, hours=2)]
    H = [t for t in H if (t.replace(tzinfo=dt.timezone.utc).astimezone(ROMA).date() - oggi).days < 7]
    tm = np.array([(t - E0).total_seconds() / 60 for t in H])
    nh = len(H)

    def ist(k, a):
        """valore all'istante h (interpolato fra gli istanti del modello, nan fuori)"""
        t = M[k].t
        j = np.clip(np.searchsorted(t, tm, "right") - 1, 0, len(t) - 2)
        w = np.clip((tm - t[j]) / (t[j + 1] - t[j]), 0, 1)[:, None]
        r = a[j] * (1 - w) + a[j + 1] * w
        r = np.where(w == 0, a[j], np.where(w == 1, a[j + 1], r))
        r[(tm < t[0]) | (tm > t[-1])] = np.nan
        return r

    def dopo(k, a, massimo=False):
        """valore del passo che contiene h -> h+1 (nei modelli sta all'istante di fine passo)"""
        t = M[k].t
        if massimo:
            r = np.full((nh, a.shape[1]), np.nan)
            for i, h in enumerate(tm):
                s = np.where((t > h) & (t <= h + 60))[0]
                if not len(s) and t[0] <= h < t[-1]:
                    s = [np.searchsorted(t, h, "right")]
                if len(s):
                    r[i] = a[s].max(0)
            return r
        j = np.searchsorted(t, tm, "right")
        r = a[np.minimum(j, len(t) - 1)].astype(float).copy()
        r[(tm < t[0]) | (j >= len(t))] = np.nan
        return r
    vuoto = np.full((nh, n), np.nan)
    V = {k: {} for k in D}
    for k, d in D.items():
        V[k].update(T=ist(k, d["tem"]) + GRAD * (Z[k] - q), u=ist(k, d["u"]), v=ist(k, d["v"]), g=dopo(k, d["g"], True), p=ist(k, d["pre"]))
        if "pio" in d:
            V[k]["pio"] = dopo(k, d["pio"])
        if "nub" in d:
            V[k]["nub"] = ist(k, d["nub"])
        if "tmp" in d:
            V[k]["tmp"] = dopo(k, d["tmp"], True)
    sw = dopo("ec", x["e_sw"]); nub_e = V["ec"]["nub"] / 100
    V["icon"].update(ur=ist("icon", x["i_ur"]), sd=dopo("icon", x["i_sd"]), sf=dopo("icon", x["i_sf"]), tg=ist("icon", x["i_tg"]) + GRAD * (Z["icon"] - q),
                     ns=ist("icon", x["i_ns"]))
    V["ec"].update(ur=ist("ec", x["e_ur"]), sf=sw * (.2 + .8 * nub_e), sd=sw * .8 * (1 - nub_e))

    def primo(v, *kk):
        r, f = vuoto.copy(), np.full((nh, n), "", "U4")
        for k in kk:
            if k in V and v in V[k]:
                b = np.isnan(r) & ~np.isnan(V[k][v])
                r[b] = V[k][v][b]; f[b] = k
        return r, f
    s = Serie()
    s.luoghi, s.ore_utc, s.oggi, s.adesso = LL, H, oggi, ora
    s.ore_utc_arr = np.array(H, "datetime64[s]")
    s.ore = [t.replace(tzinfo=dt.timezone.utc).astimezone(ROMA) for t in H]
    # vento e temperatura dallo stesso modello nella stessa ora
    com = np.isfinite(V["ph1"]["u"]) & np.isfinite(V["ph1"]["T"]) & np.isfinite(V["ph1"]["g"]) if "ph1" in V else np.zeros((nh, n), bool)
    if "ph1" in V:
        for k in ("T", "u", "v", "g", "p"):
            V["ph1"][k][~com] = np.nan
    d = s.d = {}
    for k in ("T", "u", "v", "g", "p"):
        d[k], f = primo(k, "ph1", "icon", "ec")
        if k == "u":
            s.fonte = f
    for k in ("pio", "nub", "tmp", "ur", "sd", "sf", "tg", "ns"):
        d[k], f = primo(k, "ph1", "icon", "ec")
        if k == "pio":
            s.fonte_pioggia = f
        if k == "nub":
            nub_nostre = f == "ph1"
    d["w"] = np.hypot(d["u"], d["v"])
    d["dir"] = np.degrees(np.arctan2(-d["u"], -d["v"])) % 360        # da dove viene
    d["g"] = np.fmax(d["g"], d["w"])
    d["ns"] = np.nan_to_num(d["ns"])
    # neve: pioggia con temperatura al paese sotto 1 grado (stima; sopra i 600 m)
    d["neve"] = (d["T"] <= 1.0) & (d["pio"] >= .1)
    memoria(s, d, extra, m0)
    # mare
    o = Pezzi(cart, "onde")
    s.mare = {}
    if o.m:
        ii = [i for i, l in enumerate(LL) if "ma" in l]
        w = o.punti(np.array([LL[i]["ma"][0] for i in ii]), np.array([LL[i]["ma"][1] for i in ii]))
        t = o.t
        f = lambda a: np.stack([np.interp(tm, t, a[:, k]) for k in range(a.shape[1])], 1)
        hs, per = f(w["hs"]), f(w["per"])
        dr = np.radians(w["dir"]); di = np.degrees(np.arctan2(f(np.sin(dr)), f(np.cos(dr)))) % 360
        W = np.full((3, nh, len(ii)), np.nan)          # vento sul punto di mare: Phoenician 1 km, poi ICON-2I, poi ECMWF
        ma, mb = np.array([LL[i]["ma"][0] for i in ii]), np.array([LL[i]["ma"][1] for i in ii])
        for k in ("ph1", "icon", "ec"):
            if k in V:
                a = M[k].punti(ma, mb)
                z = np.stack([ist(k, a["u"]), ist(k, a["v"]), dopo(k, a["g"], True)])
                b = np.isnan(W).any(0) & ~np.isnan(z).any(0)
                W[:, b] = z[:, b]
        w = np.hypot(W[0], W[1]); g = np.fmax(W[2], w); wd = np.degrees(np.arctan2(-W[0], -W[1])) % 360
        s.mare = {i: dict(hs=hs[:, k].tolist(), per=per[:, k].tolist(), dir=di[:, k].tolist(), w=w[:, k].tolist(), g=g[:, k].tolist(), wd=wd[:, k].tolist(),
                          acqua=float(x["acqua"][i])) for k, i in enumerate(ii)}
    # nuvole che si sentono: di giorno conta quanto sole arriva (le velature alte non fanno "coperto")
    alt = np.array([[0.] * n] * nh); mez = np.zeros((nh, n))
    gla, glo = np.array([l["la"] for l in LL]), np.array([l["lo"] for l in LL])
    for i, t in enumerate(H):
        alt[i] = sole_v(gla, glo, t); mez[i] = sole_v(gla, glo, t + dt.timedelta(minutes=30))
    d["notte"] = alt < -.833
    si = np.sin(np.radians(np.maximum(mez, 1)))
    chiaro = 1098 * si * np.exp(-.057 / si)
    vela = np.clip(100 * (1 - (d["sd"] + d["sf"]) / chiaro) / .7, 0, 100)
    d["nub"] = np.where((mez > 12) & np.isfinite(vela) & ~nub_nostre, np.minimum(d["nub"], vela), d["nub"])   # il sole di ICON non corregge le nuvole nostre
    d["alt"] = alt
    s.pezzi, s.mezzanotte = M, m0
    taglia(s)
    s.corse = {k: p.m["corsa"][:11] for k, p in M.items() if p.m}
    return s


def ore_di(s, i):
    """le ore di un luogo nella forma che vuole regole.py"""
    from regole import percepita
    c = {k: s.d[k][:, i].tolist() for k in ("T", "w", "g", "dir", "pio", "nub", "tmp", "ur", "sd", "sf", "tg", "neve", "notte", "p")}
    r = []
    for h, t in enumerate(s.ore):
        o = {k: v[h] for k, v in c.items()}
        if o["T"] != o["T"] or o["pio"] != o["pio"]:
            break
        if o["tg"] != o["tg"]:
            o["tg"] = o["T"]
        o["tmp"] = int(o["tmp"])
        o["t"], o["P"], o["src"] = t, percepita(o["T"], o["ur"], o["w"]), s.fonte[h, i]
        r.append(o)
    return r


if __name__ == "__main__":
    scarica_extra(sys.argv[1], sys.argv[2])
