"""Verifica del modello della neve con lo spessore misurato ogni mattina dalle stazioni sinottiche IMGW-PIB (prato aperto, in piano).
Tempo: ICON-EU archiviato da Open-Meteo. Inverni interi, senza ritocchi stazione per stazione.
Fonte dei dati misurati: Instytut Meteorologii i Gospodarki Wodnej - Panstwowy Instytut Badawczy (dati pubblici, elaborati)."""
import csv, datetime as dt, io, json, math, os, sys, time, zipfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import scarica, scarica_json
from neve import modello as M

STAZ = {690: ("Lesko", 49.4664, 22.3417, 420), 670: ("Krosno", 49.7067, 21.7692, 326), 660: ("Nowy Sacz", 49.6272, 20.6886, 292),
        625: ("Zakopane", 49.2939, 19.9603, 855), 650: ("Kasprowy", 49.2325, 19.9819, 1991), 600: ("Bielsko", 49.8069, 19.0003, 396),
        695: ("Przemysl", 49.8042, 22.7722, 279), 520: ("Klodzko", 50.4369, 16.6144, 356), 195: ("Suwalki", 54.1308, 22.9489, 184), 495: ("Lublin", 51.2169, 22.3931, 238), 500: ("Jelenia Gora", 50.9003, 15.7889, 342),
        295: ("Bialystok", 53.1069, 23.1622, 148), 570: ("Kielce", 50.8106, 20.6922, 260), 580: ("Rzeszow", 50.1108, 22.0425, 200), 575: ("Tarnow", 50.0297, 20.9839, 209),
        560: ("Katowice", 50.2406, 19.0328, 278)}
INVERNI = [int(x) for x in os.environ.get("INVERNI", "2023,2024,2025").split(",")]
VAR = ["temperature_2m", "relative_humidity_2m", "precipitation", "cloud_cover_low", "cloud_cover", "wind_speed_10m", "shortwave_radiation", "snow_depth", "soil_temperature_0cm"]


def misure(cod, anni):
    fuori = {}
    for a in anni:
        st, b = scarica(f"https://danepubliczne.imgw.pl/data/dane_pomiarowo_obserwacyjne/dane_meteorologiczne/dobowe/synop/{a}/{a}_{cod}_s.zip", grezzo=True, timeout=60)
        pezzi = [b] if st == 200 else []
        if st != 200:                                    # anno in corso: un file al mese con tutte le stazioni
            for m in range(1, 13):
                st, b = scarica(f"https://danepubliczne.imgw.pl/data/dane_pomiarowo_obserwacyjne/dane_meteorologiczne/dobowe/synop/{a}/{a}_{m:02d}_s.zip", grezzo=True, timeout=60, tentativi=1)
                if st == 200:
                    pezzi.append(b)
        for b in pezzi:
            z = zipfile.ZipFile(io.BytesIO(b))
            for n in z.namelist():
                if not os.path.basename(n).startswith("s_d_") or "_t_" in n:
                    continue
                for r in csv.reader(io.StringIO(z.read(n).decode("cp1250", "replace"))):
                    try:
                        if int(r[0][-3:]) != cod:
                            continue
                        # colonna 16 = wysokosc pokrywy snieznej (cm), 17 = stato della misura (8 = manca, 9 = non c'e' il fenomeno)
                        fuori[dt.date(int(r[2]), int(r[3]), int(r[4]))] = (None if r[17] == "8" else float(r[16] or 0), float(r[13] or 0), float(r[9]))
                    except (ValueError, IndexError):
                        continue
    return fuori


def corsa(lat, lon, q, anno):
    fine = min(dt.date(anno + 1, 3, 31), dt.date.today() - dt.timedelta(days=2))
    st, d = scarica_json(f"https://historical-forecast-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&start_date={anno}-10-25&end_date={fine}"
                         f"&hourly={','.join(VAR)}&models=icon_eu&timezone=UTC&wind_speed_unit=ms&elevation=nan&cell_selection=nearest", timeout=120, tentativi=3)
    if st != 200:
        return None, str(d)[:200]
    h, zc = d["hourly"], d["elevation"]
    def g(k):
        v = np.array([np.nan if x is None else x for x in h[k]], float)
        i = np.arange(len(v)); ok = np.isfinite(v)
        return np.interp(i, i[ok], v[ok]) if ok.any() else v * 0
    T, ur, pr, low, nuv, ws, sw, sd = (g(k) for k in VAR[:8])
    dz = q - zc
    T = T - .0065 * dz
    pr = pr * max(.6, min(1.6, 1 + .0006 * dz))
    terr = M.Terreno([q], [0], [0], np.zeros((36, 1)), [1.0])
    S = M.stato_nuovo((1,), (9, 10, 11))
    serie, vecchio, acc = {}, {}, 0.0
    kt_u = .4
    for i, t in enumerate(h["time"]):
        t_ = dt.datetime.fromisoformat(t)
        f_, seno = terr.fattore(lat, lon, t_)
        if seno > .05:
            kt_u = float(np.clip(sw[i] / (M.fuori_atmosfera(t_) * seno), 0, .85))
        nE = np.clip(low[i] + .6 * max(0, nuv[i] - low[i]), 0, 100) / 100
        a = lambda x: np.array([x], np.float32)
        cm = M.passo(S, a(T[i]), a(ur[i]), a(pr[i]), a(ws[i]), a(sw[i]), (kt_u, seno), f_, a(nE), terr)
        acc = max(0, acc + float(cm[0]) - (T[i] * (.15 + (.12 * pr[i] if T[i] > 1.5 else 0)) if T[i] > 0 else 0))
        if t_.hour == 6:
            serie[t_.date()] = (float(S["d"][0] * 100), float(sd[i] * 100), acc, float(S["Tsup"][0]))
    return serie, zc


def salva(cartella):
    """Mette da parte tempo e misure, per tarare il modello senza rileggere tutto."""
    os.makedirs(cartella, exist_ok=True)
    for cod, (nome, lat, lon, q) in STAZ.items():
        mis = misure(cod, sorted({a for i in INVERNI for a in (i, i + 1)}))
        for anno in INVERNI:
            fine = min(dt.date(anno + 1, 3, 31), dt.date.today() - dt.timedelta(days=2))
            st, d = scarica_json(f"https://historical-forecast-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&start_date={anno}-10-25&end_date={fine}"
                                 f"&hourly={','.join(VAR)}&models=icon_eu&timezone=UTC&wind_speed_unit=ms&elevation=nan&cell_selection=nearest", timeout=120, tentativi=3)
            if st != 200:
                print(nome, anno, str(d)[:150]); continue
            h = d["hourly"]
            giorni = sorted(g for g in mis if dt.date(anno, 10, 25) <= g <= fine)
            np.savez_compressed(os.path.join(cartella, f"{cod}_{anno}.npz"), nome=nome, lat=lat, lon=lon, q=q, zc=d["elevation"], t0=h["time"][0],
                                X=np.array([[np.nan if x is None else x for x in h[k]] for k in VAR], np.float32),
                                giorni=[g.isoformat() for g in giorni], mis=np.array([[np.nan if mis[g][0] is None else mis[g][0], mis[g][1], mis[g][2]] for g in giorni], np.float32))
            print(nome, anno, len(h["time"]), "ore", len(giorni), "misure", flush=True)


def main():
    if os.environ.get("SALVA"):
        return salva(os.environ["SALVA"])
    tot = []
    for cod, (nome, lat, lon, q) in STAZ.items():
        mis = misure(cod, sorted({a for i in INVERNI for a in (i, i + 1)}))
        for anno in INVERNI:
            ser, zc = corsa(lat, lon, q, anno)
            if ser is None:
                print(nome, anno, "tempo non letto", zc); continue
            g = [(d, mis[d][0], *v) for d, v in sorted(ser.items()) if d in mis and mis[d][0] is not None and d >= dt.date(anno, 11, 5)]
            if len(g) < 30:
                print(nome, anno, "misure insufficienti", len(g)); continue
            o = np.array([x[1] for x in g]); P = {n: np.array([x[k] for x in g]) for n, k in (("nostro", 2), ("icon", 3), ("gradi", 4))}
            r = {}
            for n, p in P.items():
                si, sp = o >= 1, p >= 1
                r[n] = (np.mean(np.abs(p - o)), np.mean(p - o), int((sp & ~si).sum()), int((~sp & si).sum()))
            tot.append((nome, anno, len(g), int((o >= 1).sum()), o.max(), r))
            print(f"{nome:10s} {anno}/{(anno+1)%100:02d} cella {zc:.0f} m, stazione {q} m | giorni {len(g)}, con neve {int((o>=1).sum())}, max {o.max():.0f} cm | "
                  + " | ".join(f"{n}: err {a:.1f} scarto {b:+.1f} falsa {c} persa {e}" for n, (a, b, c, e) in r.items()), flush=True)
            if os.environ.get("DETTAGLIO") and str(cod) in os.environ["DETTAGLIO"].split(","):
                print("   ", " ".join(f"{d:%d/%m}:{a:.0f}/{b:.0f}/{c:.0f}" for d, a, b, c, *_ in g[::3]))
    for n in ("nostro", "icon", "gradi"):
        for nomi, filtro in (("senza Kasprowy", lambda x: x[0] != "Kasprowy"), ("Kasprowy", lambda x: x[0] == "Kasprowy")):
            t = [x for x in tot if filtro(x)]
            if t:
                w = sum(x[2] for x in t)
                print(f"TOTALE {n} {nomi}: errore medio {sum(x[5][n][0]*x[2] for x in t)/w:.2f} cm, scarto {sum(x[5][n][1]*x[2] for x in t)/w:+.2f}, giorni con neve falsa {sum(x[5][n][2] for x in t)}, persa {sum(x[5][n][3] for x in t)} su {w} giorni ({sum(x[3] for x in t)} con neve)")


if __name__ == "__main__":
    main()
