"""La serie della neve alla casa, per il grafico: stessi 12 modelli delle altre schede (mediana), stato iniziale dalla carta da 7 km.
Accanto alla casa, due pendii veri alla stessa quota entro tre chilometri e mezzo: uno al sole e uno in ombra."""
import datetime as dt, json, math, os
import numpy as np
from comune.base import SUF, SITO
from neve import modello as M, ombre as O, carte as NV

LATO = 7


def scegli(terr, quota, rap):
    """Celle del pendio al sole e di quello in ombra: quota della casa (entro 40 m) e pendenza di almeno 6 gradi."""
    ok = np.where((np.abs(terr.z - quota) <= 40) & (np.degrees(terr.pend) >= 6))[0]
    if len(ok) < 60:
        ok = np.where((np.abs(terr.z - quota) <= 80) & (np.degrees(terr.pend) >= 4))[0]
    if len(ok) < 20:
        return None
    r = rap[ok]
    return [int(ok[np.argmin(np.abs(r - np.quantile(r, q)))]) for q in (.9, .1)]


def serie(ris, lat, lon):
    base, mb = os.path.join(NV.DATI, f"{SITO}_{LATO}"), os.path.join(NV.RAD, "mappa", "base" + SUF)
    fc = os.path.join(NV.RAD, "mappa", "uscita" + SUF, f"campi_{LATO}.json")
    if not all(os.path.exists(f) for f in (base + ".npz", fc, os.path.join(mb, "ombre_casa.npz"), os.path.join(mb, f"ombre_{LATO}.npz"))):
        return None
    stati = NV.leggi_stato(base + ".npz", NV.N ** 2)
    if not stati:
        return None
    grande, qui = NV.terreno(os.path.join(mb, f"ombre_{LATO}.npz")), NV.terreno(os.path.join(mb, "ombre_casa.npz"))
    adesso = legge_ora(ris["ore"][0]["t"])
    rap, ore_sole = NV.sole_di_oggi(grande, lat, lon, adesso)
    due = scegli(grande, ris["quota"], rap)
    if not due:
        return None
    centro = (NV.N // 2) * NV.N + NV.N // 2
    # cinque colonne: casa, pendio al sole, pendio in ombra, casa con i modelli piu' nevosi, casa con i meno nevosi
    un = lambda nome: np.concatenate([getattr(qui, nome)[..., :1], getattr(grande, nome)[..., due], getattr(qui, nome)[..., :1], getattr(qui, nome)[..., :1]], axis=-1)
    z = un("z")
    z[[0, 3, 4]] = ris["quota"]
    T5 = M.Terreno(z, un("pend"), un("espo"), un("oriz"), un("cielo"))
    idx = [centro, due[0], due[1], centro, centro]
    c = json.load(open(fc))
    mezzo = np.array([.5])
    tempo = NV.Tempo(c, lat, lon, mezzo, mezzo, np.array([float(ris["quota"])]))
    noti = {o["t"]: o for o in (ris.get("prima") or []) + ris["ore"]}
    fine = min(tempo.t0 + (tempo.n - 1) * NV.ORA, legge_ora(ris["ore"][-1]["t"]), adesso + dt.timedelta(hours=168))
    # si parte dallo stato piu' vecchio disponibile: cosi' le ultime 24 ore stanno nel grafico
    t, S = stati["prima"]
    S = {k: (v[:, idx] if k == "H" else v[idx]).copy() for k, v in S.items()}
    out = {"t0": None, "ora": None, "cm": [], "cm90": [], "mm": [], "Ta": [], "d": [[] for _ in range(5)], "g": [[] for _ in range(3)], "tipo": []}
    while t < fine:
        t += NV.ORA
        h = int((t - tempo.t0).total_seconds() // 3600)
        if h < 0 or h >= tempo.n:
            continue
        v, o = tempo.ora(h), noti.get(t.strftime(NV.FMT))
        Ta, ur, pr, ws = float(v["T"][0]), float(v["ur"][0]), float(v["pr"][0]), float(v["ws"][0])
        T10, T90, nE = Ta - 1, Ta + 1, float(v["nuvE"][0])
        cm = cm90 = None
        if o and o.get("T") is not None:
            Ta, ur = o["T"], o["UR"] if o.get("UR") is not None else ur
            T10, T90 = (o.get("T10") if o.get("T10") is not None else Ta - 1), (o.get("T90") if o.get("T90") is not None else Ta + 1)
            pr = o.get("pr") or 0.0
            ws = o["vento"] / 3.6 if o.get("vento") is not None else ws
            cm, cm90 = o.get("neve_cm") or 0.0, max(o.get("neve90") or 0.0, o.get("neve_cm") or 0.0)
            pr = max(pr, cm / float(M.cm_per_mm(np.array(Ta))))
        if cm is None:
            cm = float(pr * M.quota_neve(M.bulbo(np.array(Ta), np.array(ur))) * M.cm_per_mm(np.array(Ta)))
            cm90 = cm
        g = tempo.nodi(h)["gamma"]
        T = np.array([Ta, Ta + g * (z[1] - z[0]) / 1000, Ta + g * (z[2] - z[0]) / 1000, Ta - .5 * (Ta - min(T10, Ta)), Ta + .5 * (max(T90, Ta) - Ta)], np.float32)
        cadono = np.array([cm, cm, cm, cm90, cm * .5]) / M.cm_per_mm(np.full(5, Ta))
        prec = np.array([pr, pr, pr, max(pr, cadono[3]), pr])
        f, _ = T5.fattore(lat, lon, t)
        uno = np.ones(5, np.float32)
        M.passo(S, T, uno * ur, prec, uno * ws, uno * float(v["sw"][0]), (float(v["kt"][0]), v["seno"]), f, uno * nE, T5, neve_mm=cadono)
        if t < adesso - dt.timedelta(hours=24):
            continue
        if out["t0"] is None:
            out["t0"] = t.strftime(NV.FMT)
            out["ora"] = int((adesso - t).total_seconds() // 3600)
        out["cm"].append(round(cm, 2)); out["cm90"].append(round(cm90, 2)); out["mm"].append(round(max(0, pr - cadono[0]), 2)); out["Ta"].append(round(Ta, 1))
        for i in range(5):
            out["d"][i].append(round(float(S["d"][i]) * 100, 1))
        gt = M.superficie(S)
        for i in range(3):
            out["g"][i].append(round(float(gt[i]), 1))
    if out["t0"] is None or len(out["cm"]) < 30:
        return None
    r1, o1 = NV.sole_di_oggi(qui, lat, lon, adesso)
    posto = lambda terr, i, r, o: {"pend": round(math.degrees(float(terr.pend[i]))), "espo": round(math.degrees(float(terr.espo[i]))), "sole": round(float(r[i]) * 100), "ore": round(float(o[i]), 1), "z": round(float(terr.z[i]))}
    out["posti"] = [posto(qui, 0, r1, o1), posto(grande, due[0], rap, ore_sole), posto(grande, due[1], rap, ore_sole)]
    out["posti"][0]["z"] = round(ris["quota"])
    return out


def legge_ora(s):
    return NV.legge(s)
