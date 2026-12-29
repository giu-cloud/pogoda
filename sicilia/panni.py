"""Asciugatura dei panni all'ombra: modello 0 del progetto "stendere" (13/12/2026), con l'evaporazione calcolata una volta per ora.
Ore come in regole.py. Parametri da tarare: nessuno e' ancora stato misurato su un balcone vero."""
import math

P, CP, L, SIGMA = 101325.0, 1005.0, 2.45e6, 5.67e-8
F_VENTO, U_MIN, F_SW, F_LW, PIOGGIA_MM, ETA = 0.8, 0.05, 0.15, 0.30, 0.2, 0.10
GM2, X0, XC, XDRY = 180, 0.53, 0.25, 0.11       # carico normale di cotone, centrifuga a 1200 giri


def esat(t):
    return 610.94 * math.exp(17.625 * t / (t + 243.04))


def xeq(ur):
    pts = [(0.0, 0.0), (0.2, 0.03), (0.65, 0.07), (0.8, 0.10), (0.9, 0.14), (0.98, 0.22), (1.0, 0.30)]
    for (a, xa), (b, xb) in zip(pts, pts[1:]):
        if a <= ur <= b:
            return xa + (xb - xa) * (ur - a) / (b - a)
    return 0.30


def flusso(o):
    """evaporazione potenziale kg/(m2 s) del panno all'ombra; si tiene nell'ora perche' non dipende da quando si stende"""
    if "_ev" in o:
        return o["_ev"]
    T, ur = o["T"], o["ur"] / 100
    h = 5.7 + 3.8 * max(U_MIN, F_VENTO * o["w"] / 3.6)
    R = -F_LW * SIGMA * (T + 273.15) ** 4 * (1 - (0.75 + 0.25 * o["nub"] / 100)) + F_SW * o["sf"]
    ea, k = ur * esat(T), 2 * h / CP * 0.622 / P
    lo, hi = T - 25, T + 10
    for _ in range(24):
        m = (lo + hi) / 2
        if 2 * h * (T - m) + R - L * k * (esat(m) - ea) > 0:
            lo = m
        else:
            hi = m
    o["_ev"] = k * (esat((lo + hi) / 2) - ea)
    return o["_ev"]


def simula(ore, partenza=0, orizzonte=60):
    """(ore per asciugare o None, umidita' finale)"""
    X, m = X0, GM2 / 1000
    for i in range(partenza, min(len(ore), partenza + orizzonte)):
        o = ore[i]
        piove = o["pio"] >= PIOGGIA_MM
        if piove:
            X = X0
        E, xe = ETA * flusso(o), xeq(o["ur"] / 100)
        for k in range(6):
            f = 1.0 if X > XC else max(0.0, (X - xe) / (XC - xe)) if XC > xe else 0.0
            if E < 0:
                f = 1.0 if X < xe + 0.05 else 0.3
            X = min(max(X - E * f * 600 / m, 0.0), X0)
            if X <= XDRY and not piove:
                return i - partenza + (k + 1) / 6, X
    return None, X


def prima_pioggia(ore, partenza):
    return next((i - partenza for i in range(partenza, len(ore)) if ore[i]["pio"] >= PIOGGIA_MM), None)
