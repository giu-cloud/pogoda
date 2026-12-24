"""Una tantum: quote e copertura del suolo per i biglietti di Natale. Riquadri generici della zona, nessuna coordinata privata."""
import os, sys
import numpy as np
os.environ.setdefault("CASA_LAT", "0"); os.environ.setdefault("CASA_LON", "0"); os.environ.setdefault("CASA_QUOTA", "0")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mappa import base
for nome, bbox in {"nowica": (49.43, 49.665, 20.90, 21.51), "fiodor": (49.14, 49.46, 22.08, 22.90)}.items():
    z, c = base.rilievo(bbox), base.copertura(bbox)
    np.savez_compressed(os.path.join(sys.argv[1], nome + ".npz"), z=np.round(z * 2).astype(np.uint16), c=c, bbox=np.array(bbox))
    print(nome, float(z.min()), float(z.max()))
