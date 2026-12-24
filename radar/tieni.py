"""Tiene per un po' le immagini del giro precedente.
Uso: tieni.py <cartella del ramo di prima> <cartella nuova>
Perche': il ramo "radar" si riscrive a ogni giro, e l'elenco (index.json) puo' restare fino a 5 minuti nella memoria di GitHub.
In quei minuti le pagine leggono l'elenco vecchio e chiedono immagini gia' cancellate: radar vuoto (visto il 24/12, quando gli
orari passano da :05/:15 a :00/:10 non resta neppure un nome in comune). Le immagini restano 150 minuti, i pacchi 40."""
import datetime as dt, os, re, shutil, sys


def main(prima, nuova):
    if not os.path.isdir(prima):
        print("nessun giro precedente")
        return
    ora, n = dt.datetime.now(dt.timezone.utc), 0
    for f in sorted(os.listdir(prima)):
        m = re.fullmatch(r"[a-z]_\d+_(\d{12})\.(png|bin)", f)
        if not m or os.path.exists(os.path.join(nuova, f)):
            continue
        eta = (ora - dt.datetime.strptime(m[1], "%Y%m%d%H%M").replace(tzinfo=dt.timezone.utc)).total_seconds() / 60
        if eta <= (150 if m[2] == "png" else 40):
            shutil.copy(os.path.join(prima, f), nuova)
            n += 1
    print("immagini del giro precedente tenute:", n)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
