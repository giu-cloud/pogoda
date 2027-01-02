"""Il tempo che serve alla neve, sulla griglia di ogni modello: temperatura, punto di rugiada, precipitazione, nubi basse e totali, vento, sole.

  python3 neve/sicilia/tempo.py CARTELLA           ICON-2I (72 ore, 2,2 km) ed ECMWF (fino a 7 giorni e mezzo)
  python3 neve/sicilia/tempo.py CARTELLA stagione  dal 1 novembre a oggi, ICON-2I archiviato da Open-Meteo, solo sui monti

Ogni fonte e' un file .npz con: la, lo, z (quota della cella del modello), t (minuti dal 1970: fine dell'ora), e (istanti, righe, colonne) di
T, Td (gradi), pr (mm nell'ora), low, nuv (%), ws (m/s), kt (sole che arriva / sole fuori dall'atmosfera).
Tutti i campi di un'ora vengono dallo STESSO modello: mescolare la pioggia di uno con la temperatura di un altro sbaglia la neve proprio
quando passa il fronte. Phoenician oggi pubblica solo vento, raffiche, pressione e temperatura: appena i suoi GRIB avranno anche pioggia,
umidita', nubi e sole basta aggiungere qui una fonte come le altre (funzione phoenician) e passa davanti da sola."""
import concurrent.futures as cf
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(QUI, "..", ".."), os.path.join(QUI, "..", "..", "phoenician"), QUI]
import griglia as G
from neve import modello as M
import dati as ph

E0 = dt.datetime(1970, 1, 1)
BOX = (G.S - .15, G.N + .15, G.O - .15, G.E + .15)
CENTRO = (37.75, 14.2)
CAMPI = ("T", "Td", "pr", "low", "nuv", "ws", "kt")
minuti = lambda t: int((t - E0).total_seconds() // 60)


def fuori(t, ore=1.0, q=12):
    """Sole fuori dall'atmosfera su un piano orizzontale, media delle «ore» che finiscono in t (W/m2)."""
    return float(np.mean([M.fuori_atmosfera(t) * max(0, M.sole(*CENTRO, t - dt.timedelta(hours=ore * (i + .5) / q))[0]) for i in range(q)]))


def chiarezza(sw, T, ore):
    """Da W/m2 a chiarezza del cielo; di notte e col sole basso vale quella dell'ultima (o della prima) ora buona."""
    E = np.array([fuori(t, o) for t, o in zip(T, ore)])
    kt = np.full(sw.shape, np.nan, np.float32)
    for i in np.where(E > 60)[0]:
        kt[i] = np.clip(sw[i] / E[i], .02, .82)
    buone = np.where(E > 60)[0]
    if not len(buone):
        return np.full(sw.shape, .4, np.float32)
    for i in range(len(kt)):
        if E[i] <= 60:
            kt[i] = kt[buone[np.abs(buone - i).argmin()]]
    return kt


def salva(f, la, lo, z, T, c, **altro):
    ok = {k: c[k].astype(np.float16 if k != "pr" else np.float32) for k in CAMPI}
    for k, v in ok.items():
        if not np.isfinite(v).all():
            raise IOError(f"{k}: {int((~np.isfinite(v)).sum())} valori mancanti")
    np.savez_compressed(f, la=la, lo=lo, z=z.astype(np.float32), t=np.array([minuti(t) for t in T]), **ok, **altro)
    print(f"{os.path.basename(f)}: {len(T)} istanti da {T[0]} a {T[-1]}, {len(la)} x {len(lo)}, T {np.nanmin(c['T']):.1f}..{np.nanmax(c['T']):.1f}, "
          f"pioggia al massimo {np.nansum(c['pr'] * (altro.get('ore', np.ones(len(T)))[:, None, None]), 0).max():.0f} mm, {os.path.getsize(f) / 1e6:.1f} MB", flush=True)


# ---------------------------------------------------------------- ICON-2I
IC = dict(T_2M="heightAboveGround-2", TD_2M="heightAboveGround-2", TOT_PREC="surface-0", CLCL="isobaricLayer-800", CLCT="surface-0", U_10M="heightAboveGround-10",
          V_10M="heightAboveGround-10", ASWDIR_S="surface-0", ASWDIFD_S="surface-0", H_SNOW="surface-0", SNOW_GSP="surface-0", GRAU_GSP="surface-0")


SOMME = ("TOT_PREC", "SNOW_GSP", "GRAU_GSP", "ASWDIR_S", "ASWDIFD_S")


def ore_piene(v, x, T, c, somma):
    """Campi {istante: quadro} -> un quadro per ogni ora di T, interpolando le ore che mancano."""
    if somma:
        x = {t: np.nan_to_num(q) for t, q in x.items()}
    if somma and c not in x:
        x = {**x, c: np.zeros_like(next(iter(x.values())))}
    t = sorted(x)
    buchi = [u for u in T if u not in x]
    if buchi:
        print(f"  {v}: mancano {len(buchi)} ore su {len(T)}:", ", ".join(f"{u:%d/%H}" for u in buchi[:12]), flush=True)
        if max((b - a).total_seconds() for a, b in zip(t, t[1:])) > 4 * 3600 or t[0] > T[0] + dt.timedelta(hours=1):
            raise IOError(f"{v}: buco troppo lungo")
    out = []
    for u in T:
        if u in x:
            out.append(x[u]); continue
        a, b = max((k for k in t if k < u), default=t[0]), min((k for k in t if k > u), default=t[-1])
        w = 0 if a == b else (u - a) / (b - a)
        out.append(x[a] * (1 - w) + x[b] * w)
    return np.stack(out).astype(np.float32)


def ic_url(c, v, liv):
    return f"{ph.IC}/{c:%Y%m%d%H}/{v}/ICON_2I_SURFACE_PRESSURE_LEVELS_{c:%Y%m%d%H}_{liv}.grib"


TONDA = .4      # quota di neve tonda dove il modello non la dice (ECMWF, archivio della stagione): circa quella media di ICON-2I sui monti


def quota_graupel(ne, gr):
    """Parte tonda della precipitazione solida, su tre ore e circa 6 km; dove non cade niente di solido vale TONDA."""
    from scipy.ndimage import uniform_filter
    a, b = uniform_filter(ne, (3, 3, 3)), uniform_filter(gr, (3, 3, 3))
    return np.where(a + b > .05, b / np.maximum(a + b, .05), TONDA)


def ricorda_passato(cart, c):
    """Le ore gia' trascorse delle corse di prima (fino all'inizio c della nuova) restano in passato.npz: collegano lo stato della neve alla corsa nuova."""
    f, g = os.path.join(cart, "icon.npz"), os.path.join(cart, "passato.npz")
    if not os.path.exists(f):
        return
    v, fine = np.load(f), minuti(c)
    pezzi = [(v["t"], v, v["t"] <= fine)]
    if os.path.exists(g):
        q = np.load(g)
        if q["la"].shape == v["la"].shape and q["lo"].shape == v["lo"].shape:
            pezzi.insert(0, (q["t"], q, (q["t"] < v["t"][0]) & (q["t"] > fine - 72 * 60)))
    t = np.concatenate([a[k] for a, _, k in pezzi])
    if not len(t):
        return
    np.savez_compressed(g, la=v["la"], lo=v["lo"], z=v["z"], t=t, corsa=f"passato_{c:%Y%m%d_%H}", ore=np.ones(len(t), np.float32), **{k: np.concatenate([d[k][u] for _, d, u in pezzi]) for k in CAMPI}, gr=np.concatenate([(d["gr"] if "gr" in d else np.full(d["T"].shape, TONDA, np.float16))[u] for _, d, u in pezzi]))
    print("passato:", len(t), "ore fino a", c)


def icon(cart):
    """True se c'e' una corsa nuova."""
    f = os.path.join(cart, "icon.npz")
    ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    c = ora.replace(hour=ora.hour // 12 * 12, minute=0, second=0, microsecond=0)

    def pronta(c):
        try:
            for v, l in IC.items():
                r = urllib.request.urlopen(urllib.request.Request(ic_url(c, v, l), headers=ph.UA, method="HEAD"), timeout=30)
                if int(r.headers.get("Content-Length", 1e9)) < 1e5:
                    return False
            return True
        except Exception:
            return False
    for _ in range(4):
        if pronta(c):
            break
        c -= dt.timedelta(hours=12)
    else:
        raise IOError("nessuna corsa ICON-2I")
    if os.path.exists(f) and str(np.load(f)["corsa"]) == f"{c:%Y%m%d_%H}" and "gr" in np.load(f) and np.ptp(np.load(f)["t"]) == 60 * (len(np.load(f)["t"]) - 1):
        print("ICON-2I: gia' la corsa", c)
        return False

    ricorda_passato(cart, c)

    def var(v):
        x = {}
        for m, la, lo, q in ph.messaggi(ph.http(ic_url(c, v, IC.get(v, "surface-0")), t=900), BOX):
            x[m["t"]] = q
            griglia[:] = [la, lo]
        return v, x
    griglia = []
    with cf.ThreadPoolExecutor(3) as ex:
        d = dict(ex.map(var, IC))
    la, lo = griglia
    # griglia di ore intere dall'inizio alla fine; se a un campo manca qualche ora (succede: 2/1/2027) la si ricava dalle due vicine.
    # Le medie dall'inizio della corsa diventano prima somme, cosi' pioggia e sole di un'ora mancante non si contano due volte ne' si perdono.
    ultima = min(max(d[v]) for v in IC)
    T = [c + dt.timedelta(hours=h) for h in range(int((ultima - c).total_seconds() // 3600) + 1)]
    S = {v: ore_piene(v, {t: q * ((t - c).total_seconds() / 3600) if v.startswith("ASW") else q for t, q in d[v].items()}, T, c, v in SOMME) for v in IC}
    # la quota delle celle non cambia da una corsa all'altra e a volte il file manca (2/1/2027): si tiene quella gia' letta
    v = np.load(f) if os.path.exists(f) else None
    if v is not None and v["z"].shape == (len(la), len(lo)) and abs(float(v["la"][0]) - float(la[0])) < 1e-3 and abs(float(v["lo"][0]) - float(lo[0])) < 1e-3:
        z = v["z"]
    else:
        z = next(iter(var("HSURF")[1].values()))
    sw = S["ASWDIR_S"] + S["ASWDIFD_S"]                                           # gia' somma dall'inizio della corsa: la differenza e' la media dell'ora
    sw = np.maximum(np.diff(sw, axis=0, prepend=sw[:1]), 0)
    tp = np.nan_to_num(S["TOT_PREC"])
    pr = np.maximum(np.diff(tp, axis=0, prepend=tp[:1]), 0)
    # quanta della precipitazione solida e' neve tonda (graupel): in Sicilia, con l'aria fredda sul mare caldo, e' spesso piu' di meta', e fa meno centimetri
    d1 = lambda x: np.maximum(np.diff(np.nan_to_num(x), axis=0, prepend=np.nan_to_num(x[:1])), 0)
    gr = quota_graupel(d1(S["SNOW_GSP"]), d1(S["GRAU_GSP"]))
    k = slice(1, None)                                                            # l'istante zero non ha un'ora alle spalle
    salva(f, la, lo, z, T[1:], dict(T=S["T_2M"][k] - 273.15, Td=S["TD_2M"][k] - 273.15, pr=pr[k], low=np.clip(S["CLCL"][k], 0, 100), nuv=np.clip(S["CLCT"][k], 0, 100),
                                    ws=np.hypot(S["U_10M"], S["V_10M"])[k], kt=chiarezza(sw[k], T[1:], np.ones(len(T) - 1))),
          corsa=f"{c:%Y%m%d_%H}", sd=(S["H_SNOW"][k][::6] * 100).astype(np.float32), ore=np.ones(len(T) - 1, np.float32), gr=gr[k].astype(np.float16))
    return True


# ---------------------------------------------------------------- ECMWF
def ecmwf(cart):
    f = os.path.join(cart, "ecmwf.npz")
    c = ph.corsa_ec()
    if os.path.exists(f) and str(np.load(f)["corsa"]) == f"{c:%Y%m%d_%H}":
        print("ECMWF: gia' la corsa", c)
        return False
    ph.BOX = BOX
    passi = [("0p1", p) for p in range(0, 145, 3)] + [("0p25", p) for p in range(150, 193, 6)]
    d = ph.scarica_ec(c, passi, {"2t", "2d", "tp", "lcc", "tcc", "10u", "10v", "ssrd"})
    la, lo = np.round(np.arange(BOX[0], BOX[1], .1), 3), np.round(np.arange(BOX[2], BOX[3], .1), 3)
    qz = ph.scarica_ec(c, [("0p1", 0)], {"z"})[0]["z"]
    z = ph.su(*qz, la, lo) / 9.80665
    zl = ph.su(*ph.scarica_ec(c, [("0p25", 0)], {"z"})[0]["z"], la, lo) / 9.80665
    ps = [p for _, p in passi]
    S = {k: np.stack([ph.su(*d[p][k], la, lo) for p in ps]) for k in ("2t", "2d", "tp", "lcc", "tcc", "10u", "10v", "ssrd") }
    for i, p in enumerate(ps):                                                    # dopo 144 ore la maglia e' di 0,25 gradi: altra orografia
        if p > 144:
            S["2t"][i] += .0065 * (zl - z); S["2d"][i] += .002 * (zl - z)
    ore = np.diff(np.array(ps, float), prepend=-3)
    per_ora = lambda x: np.maximum(np.diff(np.nan_to_num(x), axis=0, prepend=np.nan_to_num(x[:1])), 0) / ore[:, None, None]
    pc = lambda x: np.clip(x * (100 if np.nanmax(x) <= 1.5 else 1), 0, 100)
    T = [c + dt.timedelta(hours=p) for p in ps]
    k = slice(1, None)
    salva(f, la, lo, z, T[1:], dict(T=S["2t"][k] - 273.15, Td=S["2d"][k] - 273.15, pr=per_ora(S["tp"])[k] * 1000, low=pc(S["lcc"])[k], nuv=pc(S["tcc"])[k], ws=np.hypot(S["10u"], S["10v"])[k],
                                    kt=chiarezza(per_ora(S["ssrd"])[k] / 3600, T[1:], ore[1:])), corsa=f"{c:%Y%m%d_%H}", ore=ore[1:].astype(np.float32))
    return True


# ---------------------------------------------------------------- la stagione passata
OM = dict(T="temperature_2m", Td="dew_point_2m", pr="precipitation", low="cloud_cover_low", nuv="cloud_cover", ws="wind_speed_10m", sw="shortwave_radiation", sd="snow_depth")


def punti_monte(quote, passo=(.08, .10), soglia=900):
    """Nodi di una griglia larga che hanno intorno terra alta: solo li' si chiede la stagione (ogni nodo costa chiamate a Open-Meteo)."""
    la, lo = np.arange(37.0, 38.25, passo[0]), np.arange(12.9, 15.5, passo[1])
    zj, zi = quote["s"] + (np.arange(quote["z"].shape[0]) + .5) * quote["dj"], quote["o"] + (np.arange(quote["z"].shape[1]) + .5) * quote["di"]
    m = np.zeros((len(la), len(lo)))
    for a, y in enumerate(la):
        for b, x in enumerate(lo):
            q = quote["z"][np.ix_(np.abs(zj - y) <= passo[0] * .6, np.abs(zi - x) <= passo[1] * .6)]
            m[a, b] = np.percentile(q, 97) if q.size else 0
    return la, lo, m >= soglia


def stagione(cart, quote, inizio, fine, nome="stagione", modello="italia_meteo_arpae_icon_2i"):
    from scipy.ndimage import distance_transform_edt
    la, lo, si = punti_monte(quote)
    J, I = np.where(si)
    gg = (fine - inizio).days + 1
    conto = len(J) * max(1, gg / 14) * max(1, len(OM) / 10)
    print(f"stagione {inizio} - {fine}: {len(J)} punti, circa {conto:.0f} chiamate", flush=True)
    out, z, t = {k: None for k in OM}, np.zeros(si.shape), None
    lotto = 40
    for a in range(0, len(J), lotto):
        j, i = J[a:a + lotto], I[a:a + lotto]
        u = ("https://historical-forecast-api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(dict(latitude=",".join(f"{x:.3f}" for x in la[j]), longitude=",".join(f"{x:.3f}" for x in lo[i]),
             start_date=inizio, end_date=fine, hourly=",".join(OM.values()), models=modello, timezone="UTC", wind_speed_unit="ms", elevation=",".join(["nan"] * len(j)), cell_selection="nearest"), safe=","))
        for k in range(5):
            try:
                d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=ph.UA), timeout=240).read())
                break
            except Exception as e:
                print("  riprovo", type(e).__name__, getattr(e, "read", lambda: b"")()[:160], flush=True)
                time.sleep(65)
        else:
            raise IOError("stagione non letta")
        t = d[0]["hourly"]["time"]
        for q, jj, ii in zip(d, j, i):
            z[jj, ii] = q["elevation"]
            for k, v in OM.items():
                if out[k] is None:
                    out[k] = np.full((len(t),) + si.shape, np.nan, np.float32)
                x = np.array([np.nan if y is None else y for y in q["hourly"][v]], float)
                ok = np.isfinite(x)
                out[k][:, jj, ii] = np.interp(np.arange(len(x)), np.where(ok)[0], x[ok]) if ok.any() else np.nan
        time.sleep(max(1, lotto * gg / 14 / 480 * 60))                            # non piu' di circa 480 chiamate al minuto
    # dove non si e' chiesto: il nodo piu' vicino, riportato alla sua quota
    jj, ii = distance_transform_edt(~si, return_indices=True)[1]
    z = z[jj, ii]
    out = {k: v[:, jj, ii] for k, v in out.items()}
    T = [dt.datetime.fromisoformat(x) for x in t]
    salva(os.path.join(cart, nome + ".npz"), la, lo, z, T, dict({k: out[k] for k in ("T", "Td", "pr", "low", "nuv", "ws")}, kt=chiarezza(np.nan_to_num(out["sw"]), T, np.ones(len(T)))),
          corsa=f"{inizio}_{fine}", sd=(out["sd"][::24] * 100).astype(np.float32), ore=np.ones(len(T), np.float32), nodi=si)


def main():
    cart = sys.argv[1]
    os.makedirs(cart, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "stagione":
        q = np.load(sys.argv[3])
        a, b = (dt.date.fromisoformat(x) for x in sys.argv[4:6])
        return stagione(cart, q, a, b, sys.argv[6] if len(sys.argv) > 6 else "stagione")
    nuovo = False
    for f in (icon, ecmwf):
        t0 = time.time()
        try:
            nuovo |= f(cart)
        except Exception as e:
            print(f.__name__, "NON aggiornato:", type(e).__name__, e, flush=True)
        print(f"  {f.__name__}: {time.time() - t0:.0f} s", flush=True)
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"nuovo={int(nuovo)}\n")


if __name__ == "__main__":
    main()
