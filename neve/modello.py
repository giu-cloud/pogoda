"""Neve al suolo punto per punto: bilancio di energia e di massa, ora per ora.
Per ogni cella del rilievo tiene il conto di: ghiaccio e acqua nel manto, spessore, temperatura della neve, bianchezza (albedo),
calore del terreno in tre strati (con il gelo dell'acqua del suolo). La neve che cade si posa, si assesta e fonde secondo:
 - sole diretto sul versante, con l'ombra portata dalle colline intorno (orizzonte in 36 direzioni), e luce diffusa dal cielo visibile;
 - calore che irraggia dal cielo (nubi) e dai versanti di fronte, e quello perso verso il cielo sereno;
 - aria e vento, umidita', pioggia sulla neve;
 - calore che sale dal terreno: la prima neve su un suolo tiepido fonde da sotto.
Terreno aperto (prato): bosco, neve spostata dal vento e strade non ci sono.
Formule: Anderson 1976 (assestamento), Erbs 1982 (luce diretta e diffusa), Dilley e O'Brien 1998 (cielo sereno), Sturm 1997 (conducibilita')."""
import datetime as dt, math
import numpy as np

SB, LF, LV, LS, CI, CW, CP, G = 5.670e-8, 3.34e5, 2.501e6, 2.835e6, 2100.0, 4186.0, 1005.0, 9.81
DZ = (0.07, 0.21, 0.72)              # strati del terreno, metri
KG, CU, CF, ACQUA = 1.1, 2.6e6, 1.9e6, 0.28 * 1000 * LF   # conducibilita', capacita' (sgelato, gelato), calore di gelo dell'acqua del suolo (J/m3)
ALB_SUOLO, ALB_NUOVA, ALB_VECCHIA = 0.20, 0.85, 0.50
F = np.float32
FONDO = 0.2                           # quanto bene la neve tocca il terreno (erba e aria in mezzo: meno di 1)


def sole(lat, lon, t):
    """Altezza (seno) e azimut (radianti da nord in senso orario) del sole all'istante t (UTC senza fuso)."""
    n = (t - dt.datetime(2000, 1, 1, 12)).total_seconds() / 86400
    L, g = math.radians((280.460 + 0.9856474 * n) % 360), math.radians((357.528 + 0.9856003 * n) % 360)
    la = L + math.radians(1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    ep = math.radians(23.439 - 4e-7 * n)
    ra, de = math.atan2(math.cos(ep) * math.sin(la), math.cos(la)), math.asin(math.sin(ep) * math.sin(la))
    H = math.radians(((6.697375 + 0.0657098242 * n + (t.hour + t.minute / 60 + t.second / 3600)) % 24) * 15 + lon) - ra
    fi = math.radians(lat)
    s = math.sin(fi) * math.sin(de) + math.cos(fi) * math.cos(de) * math.cos(H)
    az = math.atan2(-math.cos(de) * math.sin(H), math.sin(de) * math.cos(fi) - math.cos(de) * math.sin(fi) * math.cos(H))
    return s, az % (2 * math.pi)


def fuori_atmosfera(t):
    return 1361.0 * (1 + 0.033 * math.cos(2 * math.pi * t.timetuple().tm_yday / 365.25))


class Terreno:
    """pend, espo in radianti (espo = verso dove scende, da nord in senso orario); oriz[36, ...] altezza dell'orizzonte in radianti; cielo = quota di cielo visibile."""
    def __init__(s, z, pend, espo, oriz, cielo):
        s.z, s.pend, s.espo, s.oriz, s.cielo = (np.asarray(a, F) for a in (z, pend, espo, oriz, cielo))
        s.profondo, s.aria = 8.0, .95    # temperatura del terreno a tre metri (C) e densita' dell'aria rispetto al livello del mare: di serie le colline della Polonia

    def fattore(s, lat, lon, t, passi=4):
        """Per l'ora che finisce in t: (rapporto tra luce diretta sul versante e in piano, seno medio dell'altezza del sole)."""
        num, den = 0.0, 0.0
        for q in range(passi):
            h, az = sole(lat, lon, t - dt.timedelta(minutes=60 * (q + .5) / passi))
            if h <= 0.01:
                continue
            a = az / (2 * math.pi) * 36
            i, w = int(a) % 36, a - int(a)
            o = s.oriz[i] * (1 - w) + s.oriz[(i + 1) % 36] * w
            alt = math.asin(h)
            libero = np.clip((alt - o) / 0.010 + 0.5, 0, 1)      # il disco del sole non sparisce di colpo
            inc = np.cos(s.pend) * h + np.sin(s.pend) * math.cos(alt) * np.cos(az - s.espo)
            num, den = num + np.maximum(inc, 0) * libero, den + h
        return (np.zeros_like(s.z), 0.0) if den == 0 else (np.minimum(num / den, 6.0).astype(F), den / passi)


def es(T):
    """Pressione di vapore saturo (hPa) su acqua sopra zero, su ghiaccio sotto."""
    return np.where(T >= 0, 6.112 * np.exp(17.62 * T / (243.12 + T)), 6.112 * np.exp(22.46 * T / (272.62 + T)))


def bulbo(t, ur):
    u = np.clip(ur, 5, 99)
    return (t * np.arctan(0.151977 * np.sqrt(u + 8.313659)) + np.arctan(t + u) - np.arctan(u - 1.676331)
            + 0.00391838 * u ** 1.5 * np.arctan(0.023101 * u) - 4.686035)


def quota_neve(tw):
    """Parte della precipitazione che cade come neve (stessa regola della mappa)."""
    return np.where(tw <= .5, 1.0, np.where(tw <= 1.5, 1 - .5 * (tw - .5), np.where(tw <= 2, 2 - tw, 0.0)))


def cm_per_mm(T):
    return np.where(T >= 0, 1.0, np.minimum(2.0, 1 - .1 * T))


def t_suolo(H):
    return np.where(H > 0, H / CU, np.where(H < -ACQUA, (H + ACQUA) / CF, 0.0))


def h_suolo(T):
    return np.where(T > 0, T * CU, np.where(T < 0, T * CF - ACQUA, -0.2 * ACQUA))


def superficie(S):
    """Temperatura della superficie del terreno: la pelle del prato, o il terreno sotto la neve quando e' coperto."""
    return np.where(S["I"] > .01, np.minimum(t_suolo(S["H"][0]), 0), S["Tsup"])


def stato_nuovo(forma, Tsuolo=(6.0, 8.0, 9.0)):
    z = lambda v=0.0: np.full(forma, v, F)
    return {"I": z(), "L": z(), "d": z(), "Ts": z(), "alb": z(ALB_NUOVA), "H": np.stack([np.full(forma, float(h_suolo(np.array(t))), F) for t in Tsuolo]), "Tsup": z(Tsuolo[0])}


def passo(S, T, ur, prec, vento, sw, kt_h, fatt, nuvE, terr, dt_s=3600, sub=4, neve_mm=None, cm_mm=None):
    """Avanza lo stato di un'ora. T aria (C), ur (%), prec (mm/h), vento (m/s), sw globale in piano (W/m2), kt_h = (clearness, seno del sole),
    fatt = luce diretta sul versante / in piano, nuvE = copertura efficace (0-1). Restituisce i centimetri di neve fresca caduti nell'ora."""
    I, L, d, Ts, alb, H, Tsup = (S[k] for k in ("I", "L", "d", "Ts", "alb", "H", "Tsup"))
    kt, seno = kt_h
    # luce diretta e diffusa (Erbs)
    if seno > 0.02:
        kd = np.where(kt <= .22, 1 - .09 * kt, np.where(kt <= .8, .9511 - .1604 * kt + 4.388 * kt ** 2 - 16.638 * kt ** 3 + 12.336 * kt ** 4, .165))
        kd = np.clip(kd, 0.12, 1)
    else:
        kd = 1.0
    TK = T + 273.15
    ea = es(np.minimum(T, 60)) * ur / 100
    w = 465.0 * ea / TK
    cielo_sereno = 59.38 + 113.7 * (TK / 273.16) ** 6 + 96.96 * np.sqrt(np.maximum(w, .1) / 25)
    cielo = cielo_sereno * (1 - nuvE) + 0.985 * SB * TK ** 4 * nuvE
    tw = bulbo(T, ur)
    fn = quota_neve(tw)
    neve, pioggia = prec * fn, prec * (1 - fn)
    if neve_mm is not None:                                  # neve gia' decisa da chi chiama (mediana dei modelli)
        neve, pioggia = neve_mm, np.maximum(prec - neve_mm, 0)
    fresca = neve * (cm_per_mm(T) if cm_mm is None else cm_mm) / 100                       # metri di neve fresca nell'ora
    U = np.maximum(vento, .5)
    rho, hpa = 1.293 * 273.15 / TK * terr.aria, 1000 * terr.aria
    dts = dt_s / sub
    for _ in range(sub):
        # neve che si posa: piu' bianca quanto piu' copre
        q = neve / sub
        nuovo = q > 0
        tot = I + q
        Ts = np.where(nuovo, (I * Ts + q * np.minimum(T, 0)) / np.maximum(tot, 1e-6), Ts)
        I, d = tot, d + fresca / sub
        alb = np.where(nuovo & (tot - q <= .01), ALB_NUOVA - .05, alb)   # neve sul prato nudo: si riparte dal bianco
        alb = np.where(nuovo, alb + (ALB_NUOVA - alb) * np.clip(q / 2.0, 0, 1) * np.clip(1.15 - np.maximum(tw, 0) * .3, .3, 1), alb)
        ce = I > 0.01
        cop = np.where(ce, np.clip(d / 0.04, 0.15, 1.0), 0.0)  # sotto i 4 cm il prato spunta
        alb_medio = cop * alb + (1 - cop) * ALB_SUOLO
        # luce che arriva al versante: diretta (con ombre), diffusa dal cielo visibile, riflessa dai versanti di fronte
        arriva = sw * ((1 - kd) * fatt + kd * terr.cielo + (1 - terr.cielo) * alb_medio)
        sole_neve, sole_suolo = arriva * (1 - alb) * cop, arriva * (1 - ALB_SUOLO) * (1 - cop)
        lw_in = terr.cielo * cielo + (1 - terr.cielo) * 0.98 * SB * TK ** 4
        Tg = t_suolo(H)
        rho_n = np.clip(np.where(ce, I / np.maximum(d, 1e-4), 100), 50, 600)
        r = rho_n / 1000
        kn = np.where(r < .156, .023 + .234 * r, .138 - 1.01 * r + 3.233 * r ** 2)
        # temperatura della pelle (neve o prato): bilancio in equilibrio con cio' che sta sotto
        sotto = np.where(ce, Ts, Tg[0])
        cond = np.where(ce, kn / np.clip(d / 2, .01, .08), KG / (DZ[0] / 2))
        assorbe = np.where(ce, sole_neve, arriva * (1 - ALB_SUOLO))
        ch0 = .16 / (math.log(10 / .01) * math.log(2 / .001))
        X = np.where(ce, np.minimum(Tsup, 0), Tsup)
        umido = np.where(ce, 1.0, 0.5)
        for it in range(4):
            Ri = G * 2 * (T - X) / (TK * U ** 2)
            fs = np.where(Ri >= 0, 1 / (1 + 10 * np.clip(Ri, 0, 5)), np.minimum((1 - 16 * np.clip(Ri, -5, 0)) ** .75, 3))
            c = rho * ch0 * fs * U
            lat = np.where(X >= 0, LV, LS) * .622 / hpa * umido
            e0 = es(X)
            de = e0 * np.where(X >= 0, 17.62 * 243.12 / (243.12 + X) ** 2, 22.46 * 272.62 / (272.62 + X) ** 2)
            XK = X + 273.15
            f_ = assorbe + .98 * (lw_in - SB * XK ** 4) + c * CP * (T - X) + c * lat * (ea - e0) + cond * (sotto - X)
            df = -.98 * 4 * SB * XK ** 3 - c * CP - c * lat * de - cond
            X = np.clip(X - f_ / df, T - 25, T + 35)
            X = np.where(ce, np.minimum(X, 0), X)
        # sulla neve a zero gradi cio' che avanza fonde
        Ri = G * 2 * (T - X) / (TK * U ** 2)
        fs = np.where(Ri >= 0, 1 / (1 + 10 * np.clip(Ri, 0, 5)), np.minimum((1 - 16 * np.clip(Ri, -5, 0)) ** .75, 3))
        c = rho * ch0 * fs * U
        vap = c * .622 / hpa * umido * (ea - es(X))            # kg/m2/s (positivo = brina)
        netto = assorbe + .98 * (lw_in - SB * (X + 273.15) ** 4) + c * CP * (T - X) + np.where(X >= 0, LV, LS) * vap
        giu = cond * (X - sotto)                                # calore che entra in cio' che sta sotto
        avanza = np.where(ce & (X >= 0), np.maximum(netto - giu, 0), 0)
        Tsup = X.astype(F)
        # terreno <-> neve
        res = np.where(ce, np.minimum(d / 2, .5) / kn, 0) + DZ[0] / 2 / KG
        # suolo sopra zero: la base della neve sta a zero e fonde da sotto; suolo gelato: scambio lento attraverso la neve
        dal_suolo = np.where(ce, np.where(Tg[0] > 0, Tg[0] * KG / (DZ[0] / 2) * FONDO, (Tg[0] - Ts) / res), 0)
        # calore del manto: prima si porta a zero, poi fonde
        E = I * CI * Ts + dts * np.where(ce, giu + dal_suolo + avanza + pioggia / 3600 * CW * np.maximum(T, 0), 0)
        fonde = np.where(ce, np.clip(np.maximum(E, 0) / LF, 0, I), 0)
        resto = np.where(ce, np.maximum(E - fonde * LF, 0), 0)   # neve finita: il calore in piu' va al terreno
        # sotto zero l'acqua nel manto rigela
        freddo = np.where(ce, np.maximum(-E, 0), 0)
        gela = np.minimum(L, freddo / LF)
        E = np.where(E > 0, 0, E + gela * LF)
        I2 = I - fonde + gela
        dens0 = np.where(I > 0.01, d / np.maximum(I, .01), 0)
        d = np.maximum(d - fonde * dens0, 0)
        L = L + fonde - gela + np.where(ce, pioggia / 3600 * dts, 0)
        sub_ = np.where(ce, np.clip(vap * dts, -I2, 5), 0)
        d = np.maximum(d + np.where(sub_ < 0, sub_ * dens0, 0), 0)
        I = np.maximum(I2 + sub_, 0)
        L = np.minimum(L, .05 * I)
        Ts = np.where(I > 0.01, np.clip(E / np.maximum(I * CI, 1), -40, 0), 0)
        # assestamento (Anderson): da se', sotto il peso, piu' in fretta se bagnata
        rn = np.where(I > .01, I / np.maximum(d, 1e-4), 100)
        met = 2.777e-6 * np.exp(.04 * Ts) * np.where(rn > 100, np.exp(-.046 * (rn - 100)), 1) * np.where(L > .005 * I, 2, 1)
        peso = (I / 2) / (9e5 * np.exp(np.minimum(-.08 * Ts + .023 * rn, 20)))
        rn = np.minimum(rn * (1 + dts * (met + peso)), 550)
        d = np.where(I > .01, I / rn, 0)
        # invecchia: asciutta perde poco bianco, bagnata molto
        bagn = L > .002 * I
        alb = np.where(bagn, ALB_VECCHIA + (alb - ALB_VECCHIA) * np.exp(-.24 * dts / 86400 * 1.0), np.maximum(alb - .008 * dts / 86400, ALB_VECCHIA))
        finita = I <= .01
        I, L, d, Ts = (np.where(finita, 0, a) for a in (I, L, d, Ts))
        # terreno
        g01, g12 = (Tg[0] - Tg[1]) * KG / ((DZ[0] + DZ[1]) / 2), (Tg[1] - Tg[2]) * KG / ((DZ[1] + DZ[2]) / 2)
        entra = np.where(ce, sole_suolo - dal_suolo, giu) + resto / dts
        fondo = (terr.profondo - Tg[2]) * KG / 2.0                        # a tre metri circa la media dell'anno
        H = np.stack([H[0] + dts * (entra - g01) / DZ[0], H[1] + dts * (g01 - g12) / DZ[1], H[2] + dts * (g12 + fondo) / DZ[2]])
        H = np.clip(H, h_suolo(np.array(-25.0)), h_suolo(np.array(40.0)))
    for k, v in (("I", I), ("L", L), ("d", d), ("Ts", Ts), ("alb", alb), ("H", H), ("Tsup", Tsup)):
        S[k] = np.asarray(v, F)
    return fresca * 100
