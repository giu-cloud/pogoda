"""Neve al suolo in Sicilia: fa camminare neve/modello.py su ogni cella di terra (circa 120 metri) con il suo versante e la sua ombra.

  python3 neve/sicilia/calcolo.py BASE TEMPO STATO USCITA

BASE = versanti.npz (base.py); TEMPO = icon.npz, ecmwf.npz, stagione.npz (tempo.py); STATO = cartella con stato.npz (la neve gia' a terra);
USCITA = pezzetti da leggere dalla pagina, nel formato di phoenician/dati.py, e indice.json."""
import datetime as dt, gzip, json, math, multiprocessing as mp, os, shutil, sys, time
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(QUI, "..", ".."), QUI]
import griglia as G
from neve import modello as M, ombre as O

E0 = dt.datetime(1970, 1, 1)
ORA = dt.timedelta(hours=1)
CENTRO = (37.75, 14.2)
CHIAVI = ("I", "L", "d", "Ts", "alb", "H", "Tsup")
CAMPI = ("T", "Td", "pr", "low", "nuv", "ws", "kt")
MISCELA = 6                 # ore in cui ICON-2I lascia il posto a ECMWF, per non vedere uno scalino
QUOTA_MIN = 300             # sotto questa quota si calcola solo se e' in arrivo neve (vedi basse())
VERSIONE = 1
CM_TONDA = .4               # centimetri per millimetro d'acqua della neve tonda (circa 250 kg/m3); quella a fiocchi ne fa 1 o piu'
minuti = lambda t: int((t - E0).total_seconds() // 60)
da_minuti = lambda m: E0 + dt.timedelta(minutes=int(m))


# ---------------------------------------------------------------- terreno
class Base:
    def __init__(s, f):
        d = np.load(f)
        s.z, s.pend, s.espo, _, s.cielo = (None,) * 5
        s.z, s.pend, s.espo, s.cielo = d["z"] / 10.0, np.radians(d["pend"] / 4.0), np.radians(d["espo"] / 255 * 360), d["cielo"] / 250.0
        s.sotto = s.z > 6000                      # saline e pozzi sotto il livello del mare: la quota negativa non ci stava nel file e diventava 6553 m
        s.z = np.where(s.sotto, 0, s.z)
        s.oriz8 = d["oriz"]                       # quarti di grado: in radianti solo un pezzo alla volta
        s.j, s.i = d["j"].astype(int), d["i"].astype(int)
        s.la, s.lo = G.LAT[s.j], G.LON[s.i]

    def terreno(s, k):
        t = M.Terreno(s.z[k], s.pend[k], s.espo[k], np.radians(s.oriz8[:, k] / 4.0), s.cielo[k])
        t.profondo = (18.5 - .0062 * s.z[k]).astype(np.float32)          # media dell'anno del terreno in Sicilia: circa 18 gradi sul mare
        t.aria = np.exp(-s.z[k] / 8300).astype(np.float32)
        return t


# ---------------------------------------------------------------- tempo
class Fonte:
    """Un modello meteo sulla sua griglia; ora(t) da' i valori nelle celle scelte."""
    def __init__(s, f):
        d = np.load(f)
        s.nome, s.corsa = os.path.basename(f)[:-4], str(d["corsa"])
        s.la, s.lo, s.z, s.t = d["la"], d["lo"], d["z"].astype(np.float32), d["t"]
        s.F = {k: d[k].astype(np.float32) for k in CAMPI}
        s.F["gr"] = d["gr"].astype(np.float32) if "gr" in d else np.full_like(s.F["T"], .4)      # parte tonda della neve (tempo.py)
        s.ore = d["ore"]
        s.gamma = np.array([pendenza(s.z, T) for T in s.F["T"]], np.float32)

    def copre(s, m):
        return s.t[0] - s.ore[0] * 60 < m <= s.t[-1]

    def pesi(s, la, lo):
        fj, fi = (la - s.la[0]) / (s.la[1] - s.la[0]), (lo - s.lo[0]) / (s.lo[1] - s.lo[0])
        j, i = np.clip(fj.astype(int), 0, len(s.la) - 2), np.clip(fi.astype(int), 0, len(s.lo) - 2)
        b, a = np.clip(fj - j, 0, 1).astype(np.float32), np.clip(fi - i, 0, 1).astype(np.float32)
        n = len(s.lo)
        return [(j * n + i, (1 - b) * (1 - a)), (j * n + i + 1, (1 - b) * a), ((j + 1) * n + i, b * (1 - a)), ((j + 1) * n + i + 1, b * a)]

    def ora(s, m, W):
        """Valori al minuto m (fine dell'ora), celle con i pesi W; T e Td riportate al livello del mare."""
        q = int(np.clip(np.searchsorted(s.t, m), 0, len(s.t) - 1))
        p = max(0, q - 1)
        w = 1.0 if s.t[q] == s.t[p] or m >= s.t[q] else float(np.clip((m - s.t[p]) / (s.t[q] - s.t[p]), 0, 1))
        g = float(s.gamma[p] * (1 - w) + s.gamma[q] * w)
        r = {}
        for k in CAMPI + ("gr",):
            x = s.F[k][q] if k in ("pr", "gr") or w == 1.0 else s.F[k][p] * (1 - w) + s.F[k][q] * w
            x = x - g * s.z / 1000 if k == "T" else x + .002 * s.z if k == "Td" else x
            x = x.ravel()
            r[k] = sum(c * x[i] for i, c in W)
        r["gamma"] = g
        return r


def pendenza(z, T):
    """Gradi per chilometro di quota, dai punti di montagna dello stesso istante."""
    k = z > 450
    if k.sum() < 12:
        return -6.5
    a = np.polyfit(z[k], T[k], 1)[0] * 1000
    return float(np.clip(a, -8.0, -4.0))


class Tempo:
    """Le fonti in fila: la prima che copre l'ora, con una miscela di qualche ora quando una finisce."""
    def __init__(s, fonti, la, lo, z):
        s.f, s.z = fonti, z
        s.W = [f.pesi(la, lo) for f in fonti]
        s.z0 = [sum(c * f.z.ravel()[i] for i, c in W) for f, W in zip(fonti, s.W)]

    def punto(s, n, m):
        v = s.f[n].ora(m, s.W[n])
        v["T"] = v["T"] + v.pop("gamma") * s.z / 1000
        v["Td"] = np.minimum(v["T"], v["Td"] - .002 * s.z)
        v["pr"] = np.maximum(v["pr"], 0) * np.clip(1 + .0006 * (s.z - s.z0[n]), .6, 1.6)
        return v

    def ora(s, t):
        m = minuti(t)
        n = next((k for k, f in enumerate(s.f) if f.copre(m)), None)
        if n is None:
            return None
        v = s.punto(n, m)
        manca = (s.f[n].t[-1] - m) / 60
        dopo = next((k for k in range(n + 1, len(s.f)) if s.f[k].copre(m) and s.f[k].nome != "passato"), None)
        if manca < MISCELA and s.f[n].nome != "passato" and dopo is not None:
            u, w = s.punto(dopo, m), (MISCELA - manca) / (MISCELA + 1)
            v = {k: v[k] * (1 - w) + u[k] * w for k in v}
        T, Td = v["T"], v["Td"]
        ur = np.minimum(100, 100 * np.exp(17.625 * Td / (243.04 + Td) - 17.625 * T / (243.04 + T)))
        low, nuv = np.clip(v["low"], 0, 100), np.clip(v["nuv"], 0, 100)
        sen = float(np.mean([max(0, M.sole(*CENTRO, t - dt.timedelta(minutes=60 * (i + .5) / 4))[0]) for i in range(4)]))
        kt = np.clip(v["kt"], .02, .82)
        return dict(T=T, ur=ur, pr=v["pr"], ws=np.maximum(v["ws"], 0), gr=np.clip(v["gr"], 0, 1), kt=kt, seno=sen, sw=kt * M.fuori_atmosfera(t) * sen,
                    nuvE=np.clip(low + .6 * np.maximum(0, nuv - low), 0, 100) / 100)


def passo(S, tempo, terr, t):
    v = tempo.ora(t)
    f, _ = terr.fattore(*CENTRO, t)
    a = lambda x: np.asarray(x, np.float32)
    return M.passo(S, a(v["T"]), a(v["ur"]), a(v["pr"]), a(v["ws"]), a(v["sw"]), (a(v["kt"]), v["seno"]), a(f), a(v["nuvE"]), terr, cm_mm=a((1 - v["gr"]) * M.cm_per_mm(v["T"]) + v["gr"] * CM_TONDA))


# ---------------------------------------------------------------- lavoro diviso fra i processori
_C = {}


def _lavora(q):
    """Un gruppo di celle: dall'inizio alla fine, lasciando negli array comuni i quadri chiesti."""
    n, k, quando, quadri, freschi, tieni = q
    B, fonti, stato, X = _C["B"], _C["fonti"], _C["stato"], _C["X"]
    terr = B.terreno(k)
    tempo = Tempo(fonti, B.la[k], B.lo[k], B.z[k].astype(np.float32))
    if stato is None:
        S = M.stato_nuovo((len(k),), (15, 16, 17))
        for r, d in enumerate((0, .5, 1.5)):                                  # terreno d'autunno, piu' freddo in alto
            S["H"][r] = M.h_suolo(17.5 + d - .0062 * B.z[k]).astype(np.float32)
        S["Tsup"] = M.t_suolo(S["H"][0]).astype(np.float32)
    else:
        S = {c: (stato[c][:, k] if c == "H" else stato[c][k]).astype(np.float32) for c in CHIAVI}
        nuove = np.isnan(S["Tsup"])                                           # celle basse mai calcolate: terreno alla temperatura dell'aria di questi giorni
        if nuove.any():
            N = M.stato_nuovo((int(nuove.sum()),))
            T = np.mean([tempo.ora(t)["T"] for t in quando[:24]], 0)[nuove]
            N["H"] = np.stack([M.h_suolo(T + d) for d in (1, 2, 3)]).astype(np.float32); N["Tsup"] = T.astype(np.float32)
            for c in CHIAVI:
                S[c][..., nuove] = N[c]
    for t in quando:
        f = passo(S, tempo, terr, t)
        if t in freschi:
            X["nev"][freschi[t], k] = np.clip(np.round(f * 10), 0, 255)
        if t in quadri:
            X["sno"][quadri[t], k] = np.clip(np.round(S["d"] * 400), 0, 32000)
            X["tsu"][quadri[t], k] = np.clip(np.round(M.superficie(S) * 2), -120, 120)
        if t in tieni:
            for c in CHIAVI:
                if c == "H":
                    X["stati"][tieni[t]][c][:, k] = S[c]
                else:
                    X["stati"][tieni[t]][c][k] = S[c]
    return n


def comune(forma, tipo):
    a = np.frombuffer(mp.RawArray("b", int(np.prod(forma)) * np.dtype(tipo).itemsize), tipo).reshape(forma)
    return a


def cammina(B, fonti, stato, celle, quando, quadri=(), freschi=(), tieni=()):
    """Avanza la neve nelle ore «quando». Restituisce gli array dei quadri e gli stati tenuti (per tutte le celle di terra)."""
    n = len(B.z)
    X = dict(sno=comune((len(quadri), n), np.int16), tsu=comune((len(quadri), n), np.int8), nev=comune((len(freschi), n), np.uint8),
             stati=[{c: comune((3, n) if c == "H" else (n,), np.float32) for c in CHIAVI} for _ in tieni])
    _C.update(B=B, fonti=fonti, stato=stato, X=X)
    np_ = os.cpu_count() or 2
    gruppi = np.array_split(celle, max(1, len(celle) // 12000))
    lavori = [(g, k, quando, {t: a for a, t in enumerate(quadri)}, {t: a for a, t in enumerate(freschi)}, {t: a for a, t in enumerate(tieni)}) for g, k in enumerate(gruppi)]
    with mp.get_context("fork").Pool(np_) as p:
        for _ in p.imap_unordered(_lavora, lavori):
            pass
    return X


# ---------------------------------------------------------------- pezzetti per la pagina (formato di phoenician/dati.py)
TS, TC = 64, 12
MANCA = -32768


def pezzo(a):
    """(variabili, istanti, righe, colonne) interi -> gzip delle differenze, due byte: prima tutti i bassi."""
    d = a.astype(np.int64).copy()
    d[..., 1:] = np.diff(a.astype(np.int64), axis=-1)
    d[..., 1:, 0] = np.diff(a[..., 0].astype(np.int64), axis=-1)
    w = (d % 65536).astype(np.uint16).ravel()
    return gzip.compress((w & 255).astype(np.uint8).tobytes() + (w >> 8).astype(np.uint8).tobytes(), 9, mtime=0)


def livello(f):
    return dict(nj=G.NJ // f, ni=G.NI // f, lat0=round(G.LAT0 + (f - 1) / 2 * G.DLAT, 6), lon0=round(G.LON0 + (f - 1) / 2 * G.DLON, 6), dlat=G.DLAT * f, dlon=G.DLON * f)


def _pezzi(q):
    """Un gruppo di istanti di una variabile a tutti i livelli. Si scrivono solo i pezzetti dove c'e' qualcosa: gli altri la pagina sa che sono vuoti."""
    cart, gruppo, chiavi, tc, kk, livelli, vuoto = q
    B, D = _C["B"], _C["D"]
    fatti, peso = [], 0
    strati = {f: [] for f in livelli}
    for c in chiavi:
        for k in kk:
            A = np.full((G.NJ, G.NI), vuoto, np.int32)
            A[B.j, B.i] = D[c][k]
            for f in livelli:
                strati[f].append(A if f == 1 else A[:G.NJ // f * f, :G.NI // f * f].reshape(G.NJ // f, f, G.NI // f, f).mean(axis=(1, 3)).round().astype(np.int32))
    for lev, f in enumerate(livelli):
        A = np.stack(strati[f]).reshape(len(chiavi), len(kk), G.NJ // f, G.NI // f)
        for tj in range(0, A.shape[2], TS):
            for ti in range(0, A.shape[3], TS):
                p = A[:, :, tj:tj + TS, ti:ti + TS]
                if (p == vuoto).all():
                    continue
                z = pezzo(p)
                peso += len(z)
                fatti.append(f"{lev}_{tj // TS}_{ti // TS}_{tc}")
                open(os.path.join(cart, gruppo, fatti[-1] + ".bin"), "wb").write(z)
    return gruppo, tc, fatti, peso


def scrivi(usc, sigla, B, gruppi):
    """gruppi: {nome: (chiavi, {chiave: (istanti, celle)}, livelli, valore vuoto)}. Restituisce {nome: {livello_riga_colonna: bit dei gruppi di istanti presenti}}."""
    cart = os.path.join(usc, sigla)
    shutil.rmtree(cart, ignore_errors=True)
    lavori, D = [], {}
    for g, (chiavi, dati, livelli, vuoto) in gruppi.items():
        os.makedirs(os.path.join(cart, g))
        D.update(dati)
        nt = len(dati[chiavi[0]])
        for tc in range(0, nt, TC):
            lavori.append((cart, g, chiavi, tc // TC, list(range(tc, min(nt, tc + TC))), livelli, vuoto))
    _C.update(B=B, D=D)
    pieni, peso = {g: {} for g in gruppi}, {g: 0 for g in gruppi}
    with mp.get_context("fork").Pool(os.cpu_count() or 2) as p:
        for g, tc, fatti, w in p.imap_unordered(_pezzi, lavori):
            peso[g] += w
            for n in fatti:
                k = n.rsplit("_", 1)[0]
                pieni[g][k] = pieni[g].get(k, 0) | 1 << tc
    print("pezzetti:", {g: (len(pieni[g]), f"{peso[g] / 1e6:.1f} MB") for g in gruppi}, flush=True)
    return pieni


def sole_di_oggi(B, k, giorno):
    """Ore di sole diretto oggi a cielo sereno, e quanta luce diretta rispetto a un prato in piano senza monti intorno."""
    t_ = B.terreno(k)
    tot, piano, ore = np.zeros(len(k), np.float32), 0, np.zeros(len(k), np.float32)
    for q in range(72):
        t = dt.datetime(giorno.year, giorno.month, giorno.day) + dt.timedelta(minutes=20 * q + 10)
        h, az = M.sole(*CENTRO, t)
        if h <= .01:
            continue
        a = az / (2 * math.pi) * 36
        i, w = int(a) % 36, a - int(a)
        lib = math.asin(h) > t_.oriz[i] * (1 - w) + t_.oriz[(i + 1) % 36] * w
        inc = np.cos(t_.pend) * h + np.sin(t_.pend) * math.cos(math.asin(h)) * np.cos(az - t_.espo)
        att = .7 ** ((1 / max(h, .05)) ** .678)
        tot, piano, ore = tot + np.maximum(inc, 0) * lib * att, piano + h * att, ore + (lib & (inc > 0)) / 3
    return ore, tot / max(piano, 1e-6)


def ombreggiatura(B):
    """Chiaroscuro dei versanti (luce da nord-ovest, come il rilievo della carta), 100 = terreno piano: da' forma alla neve sulla carta."""
    h = math.radians(45)
    v = np.cos(B.pend) * math.sin(h) + np.sin(B.pend) * math.cos(h) * np.cos(B.espo - math.radians(315))
    return np.clip(np.round(100 * (.38 + .62 * v / math.sin(h))), 30, 135).astype(np.int32)[None]


# ---------------------------------------------------------------- memoria
def salva_stato(f, t, S, calcolate):
    d = {c: S[c].astype(np.float32 if c == "H" else np.float16) for c in CHIAVI}
    d["Tsup"] = np.where(calcolate, d["Tsup"], np.nan).astype(np.float16)
    np.savez_compressed(f, t=minuti(t), versione=VERSIONE, **d)


def leggi_stato(f, n):
    try:
        d = np.load(f)
        if int(d["versione"]) != VERSIONE or d["I"].shape != (n,):
            return None, None
        return da_minuti(d["t"]), {c: d[c] for c in CHIAVI}
    except (OSError, KeyError, ValueError) as e:
        print("stato non leggibile:", type(e).__name__, e)
        return None, None


def basse(B, fonti, da, a):
    """Celle sotto la quota minima dove nelle prossime ore potrebbe nevicare: dove a 300 metri il bulbo umido scende sotto 2 gradi con precipitazione."""
    k = np.where(B.z < QUOTA_MIN)[0]
    si = np.zeros(len(k), bool)
    for f in fonti:
        ok = np.where((f.t > minuti(da)) & (f.t <= minuti(a)))[0]
        if not len(ok):
            continue
        g = f.gamma[ok][:, None, None]
        T = f.F["T"][ok] + g * (QUOTA_MIN - f.z) / 1000
        Td = np.minimum(T, f.F["Td"][ok] - .002 * (QUOTA_MIN - f.z))
        ur = np.clip(100 * np.exp(17.625 * Td / (243.04 + Td) - 17.625 * T / (243.04 + T)), 1, 100)
        z = ((M.bulbo(T, ur) < 2) & (f.F["pr"][ok] > .05)).any(0).astype(np.float32).ravel()
        if z.any():
            si |= sum(c * z[i] for i, c in f.pesi(B.la[k], B.lo[k])) > 0
    return k[si]


# ---------------------------------------------------------------- giro
def luoghi(B, X, celle_ok, usc, tq, tf, sigla):
    """Le serie dei paesi e delle frazioni (elenco di sicilia/luoghi.json) dove c'e' o arriva neve, pronte per le pagine dei comuni."""
    f = os.path.join(QUI, "..", "..", "sicilia", "luoghi.json")
    if not os.path.exists(f):
        return
    L = json.load(open(f, encoding="utf-8"))["luoghi"]
    griglia = np.full((G.NJ, G.NI), -1, np.int32)
    griglia[B.j, B.i] = np.arange(len(B.j))
    fuori, n = {}, 0
    for l in L:
        j, i = int(round((l["la"] - G.LAT0) / G.DLAT)), int(round((l["lo"] - G.LON0) / G.DLON))
        if not (4 <= j < G.NJ - 4 and 4 <= i < G.NI - 4):
            continue
        q = griglia[j - 4:j + 5, i - 4:i + 5].ravel()
        q = q[q >= 0]
        if not len(q):
            continue
        # fra le celle vicine quella che somiglia di piu' al paese: quota giusta e poco ripida
        jj, ii = B.j[q] - j, B.i[q] - i
        k = q[(np.hypot(jj, ii) * 12 + np.abs(B.z[q] - l["q"]) + np.degrees(B.pend[q]) * 2).argmin()]
        if not celle_ok[k] or not (X["sno"][:, k].max() >= 2 or X["nev"][:, k].max() >= 2):
            continue
        n += 1
        fuori.setdefault(l["c"], []).append(dict(n=l["n"], a=l.get("a", ""), capo=l.get("capo", 0), la=round(float(B.la[k]), 4), lo=round(float(B.lo[k]), 4), q=int(B.z[k]), pend=int(round(np.degrees(B.pend[k]))), espo=int(round(np.degrees(B.espo[k]))),
                                                 cm=(X["sno"][:, k] / 4).round(1).tolist(), ts=(X["tsu"][:, k] / 2).tolist(), nev=(X["nev"][:, k] / 10).tolist()))
    json.dump(dict(fatto=sigla, t=[minuti(t) for t in tq], tn=[minuti(t) for t in tf], comuni=fuori), open(os.path.join(usc, "luoghi.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"paesi e frazioni con neve a terra o in arrivo: {n}")


def main():
    fb, ft, fs, usc = sys.argv[1:5]
    ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, minute=0, second=0, microsecond=0)
    if os.environ.get("ORA"):
        ora = dt.datetime.fromisoformat(os.environ["ORA"])
    os.makedirs(usc, exist_ok=True)
    os.makedirs(fs, exist_ok=True)
    c0 = time.time()
    B = Base(fb)
    n = len(B.z)
    fonti = [Fonte(os.path.join(ft, x + ".npz")) for x in ("icon", "passato", "ecmwf") if os.path.exists(os.path.join(ft, x + ".npz"))]
    print("fonti:", [(f.nome, f.corsa, str(da_minuti(f.t[0])), str(da_minuti(f.t[-1])), f"gradiente {f.gamma.mean():.1f}") for f in fonti], flush=True)
    icon, ec = fonti[0], next((f for f in fonti if f.nome == "ecmwf"), None)
    inizio = da_minuti(icon.t[0]) - ORA                        # inizio della corsa: fin qui la neve e' fatta con ore di previsione cortissime
    alte = np.where(B.z >= QUOTA_MIN)[0]
    f_st = os.path.join(fs, "stato.npz")
    t_st, stato = leggi_stato(f_st, n)
    if stato is not None:
        stato = {c: np.array(v) for c, v in stato.items()}
        for c in ("I", "L", "d"):
            stato[c][B.sotto] = 0
        stato["Tsup"][B.sotto] = np.nan
        h = t_st
        while h < inizio and any(f.copre(minuti(h + ORA)) for f in fonti):
            h += ORA
        if h < inizio or t_st > inizio:
            print("stato del", t_st, "non collegabile alla corsa del", inizio); stato = None
    if stato is None:
        g = os.path.join(ft, "stagione.npz")
        if not os.path.exists(g):
            print("serve la stagione"); sys.exit(3)            # il flusso la scarica e riprova
        st = Fonte(g)
        t0 = da_minuti(st.t[0])
        if da_minuti(st.t[-1]) < inizio - ORA * 3:
            print("serve la stagione"); sys.exit(3)
        quando = [t0 + ORA * k for k in range(1, int((inizio - t0).total_seconds() // 3600) + 1)]
        X = cammina(B, [st] + fonti, None, alte, quando, tieni=[inizio])
        stato, t_st = X["stati"][0], inizio
        stato["Tsup"] = np.where(B.z >= QUOTA_MIN, stato["Tsup"], np.nan)
        print(f"stagione rifatta: {len(quando)} ore in {time.time() - c0:.0f} s", flush=True)
        salva_stato(f_st, inizio, stato, B.z >= QUOTA_MIN)
    fine = min(ora + dt.timedelta(days=7, hours=6), max(da_minuti(f.t[-1]) for f in fonti))
    celle = np.sort(np.r_[alte, basse(B, fonti, inizio, fine)])
    quando = [t_st + ORA * k for k in range(1, int((fine - t_st).total_seconds() // 3600) + 1)]
    lim = inizio + dt.timedelta(hours=72)
    quadri = [t for t in quando if t >= inizio and (t.hour % 3 == 0 if t <= lim else t.hour % 6 == 0)]
    freschi = [t for t in quando if t > inizio]
    X = cammina(B, fonti, stato, celle, quando, quadri, freschi, [inizio] if t_st < inizio else [])
    if t_st < inizio:
        fatte = np.zeros(n, bool); fatte[celle] = True
        salva_stato(f_st, inizio, X["stati"][0], fatte)
    print(f"{len(celle)} celle ({len(celle) - len(alte)} basse), {len(quando)} ore: {time.time() - c0:.0f} s", flush=True)
    ok = np.zeros(n, bool); ok[celle] = True
    # neve che cade: ogni ora per tre giorni, poi a gruppi di tre ore
    tf, nev = [], []
    for a, t in enumerate(freschi):
        if t <= lim:
            tf.append(t); nev.append(X["nev"][a].astype(np.int32))
        elif t.hour % 3 == 0:
            tf.append(t); nev.append(X["nev"][a - 2:a + 1].astype(np.int32).sum(0))
    ore, rap = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for k in np.array_split(alte, 40):
        ore[k], rap[k] = sole_di_oggi(B, k, ora)
    sigla = f"{ora:%Y%m%d_%H}_{icon.corsa[-5:]}_{ec.corsa[-5:] if ec else 'no'}_{int(time.time()) % 10000}"
    D = dict(sno=X["sno"], tsu=np.where(ok, X["tsu"].astype(np.int32), MANCA), nev=np.stack(nev))
    F_ = dict(quo=np.round(B.z)[None], pen=np.round(np.degrees(B.pend))[None], esp=np.round(np.degrees(B.espo))[None], ore=np.round(ore * 10)[None], rap=np.round(rap * 100)[None])
    F_ = {k: np.where(B.z >= QUOTA_MIN, v, MANCA).astype(np.int32) for k, v in F_.items()}
    D["omb"] = ombreggiatura(B)
    pieni = scrivi(usc, sigla, B, {"h": (["omb"], D, (1, 3, 9), 0), "s": (["sno"], D, (1, 3, 9), 0), "g": (["tsu"], D, (1,), MANCA), "n": (["nev"], D, (1,), 0), "f": (["quo", "pen", "esp", "ore", "rap"], F_, (1,), MANCA)})
    luoghi(B, dict(sno=X["sno"], tsu=X["tsu"], nev=np.stack(nev)), ok, usc, quadri, tf, sigla)
    cm = X["sno"] / 4
    mass = [int(round(float(c.max()))) for c in cm]
    km2 = [round(float((c >= 1).sum()) * G.LATO ** 2 / 1e6) for c in cm]
    vecchie = sorted((d for d in os.listdir(usc) if os.path.isdir(os.path.join(usc, d)) and d != sigla), key=lambda d: os.path.getmtime(os.path.join(usc, d)))
    for d in vecchie[:-1]:                                     # la penultima resta: per qualche minuto c'e' chi legge ancora l'indice vecchio
        shutil.rmtree(os.path.join(usc, d))
    json.dump(dict(fatto=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), corsa=sigla, icon=icon.corsa, ecmwf=ec.corsa if ec else "", ts=TS, tc=TC,
                   fino_icon=int(icon.t[-1]), livelli=[livello(f) for f in (1, 3, 9)], scale=dict(omb=100, sno=4, tsu=2, nev=10, quo=1, pen=1, esp=1, ore=10, rap=100),
                   s=[minuti(t) for t in quadri], n=[minuti(t) for t in tf], giorno=f"{ora:%Y-%m-%d}", massimo=mass, km2=km2, pieni=pieni, quota_min=QUOTA_MIN),
              open(os.path.join(usc, "indice.json"), "w"), separators=(",", ":"))
    for t, c, q in zip(quadri, mass, km2):
        if t.hour % 6 == 0:
            print(f"  {t:%d/%m %H} UTC: massimo {c} cm, imbiancati {q} km2")
    print(f"fatto in {time.time() - c0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
