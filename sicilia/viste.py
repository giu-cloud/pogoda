"""Le carte ferme del Mar Ligure per la pagina d'ingresso: una per ogni ora, da adesso alle prossime 12.
  python3 sicilia/viste.py CARTELLA_DATI        -> CARTELLA_DATI/viste/<AAAAMMGGHH utc>.webp"""
import datetime as dt
import os
import shutil
import sys

import carta
import serie as sr

d = sys.argv[1]
usc = os.path.join(d, "viste")
shutil.rmtree(usc, ignore_errors=True)
P = {k: sr.Pezzi(d, k) for k in ("ph1", "icon", "ecmwf")}
terre = carta.coste(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "coste_ligure"), carta.SITI["ligure"])
ora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, minute=0, second=0, microsecond=0)
for h in range(13):
    t = ora + dt.timedelta(hours=h)
    m = (t - sr.E0).total_seconds() / 60
    campi = [carta.campo(p, m) for p in P.values() if p.m and p.t[0] <= m <= p.t[-1]]
    if campi:
        carta.disegna(os.path.join(usc, f"{t:%Y%m%d%H}.webp"), campi, terre, (42.2, 44.6, 8.1, 11.65), 720, 40)
print("carte ferme:", len(os.listdir(usc)))
