"""La griglia della neve in Sicilia: celle di 4 secondi di latitudine per 5 di longitudine (circa 123 x 122 metri), da sud a nord."""
import numpy as np

S, N, O, E = 36.60, 38.84, 12.30, 15.70        # Sicilia, Eolie, Egadi, Ustica
P, Q = 4, 5                                    # secondi d'arco per cella
NJ, NI = round((N - S) * 3600 / P), round((E - O) * 3600 / Q)
DLAT, DLON = P / 3600, Q / 3600
LAT0, LON0 = S + DLAT / 2, O + DLON / 2        # centro della prima cella
LATO = 122.8                                   # metri
LAT, LON = LAT0 + np.arange(NJ) * DLAT, LON0 + np.arange(NI) * DLON
