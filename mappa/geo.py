"""Geometria delle mappe: quadrati centrati sulla casa, uno largo e uno ravvicinato.
Il riquadro si ricalcola ogni volta dai Secrets e non si scrive mai nei file."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from comune.base import CFG

LATI = CFG["lati"]  # km di lato delle mappe di questa casa
SOLO = [int(x) for x in os.environ.get("SOLO", "").split(",") if x.strip()]  # carte da rifare (vuoto = tutte)
G = 13  # punti per lato della griglia dei campi meteo


def riquadro(lat, lon, lato):
    dlat = (lato / 2) / 111.19
    dlon = (lato / 2) / (111.19 * math.cos(math.radians(lat)))
    return lat - dlat, lat + dlat, lon - dlon, lon + dlon  # S, N, O, E


def ngrid(lato):
    """Punti per lato della griglia dei campi. Le carte strette ne hanno meno: il modello ha celle di 2-7 km, quindi
    oltre un punto ogni 2 km si chiederebbe piu' volte la stessa cella (e ogni punto e' una chiamata a Open-Meteo)."""
    return 7 if lato <= 10 else (9 if lato <= 25 else (11 if 100 < lato <= 300 else (G if lato <= 100 else (10 if lato <= 700 else 9))))


def griglia(lat, lon, lato):
    s, n, o, e = riquadro(lat, lon, lato)
    g = ngrid(lato)
    return [(n - r * (n - s) / (g - 1), o + c * (e - o) / (g - 1)) for r in range(g) for c in range(g)]  # riga 0 = nord
