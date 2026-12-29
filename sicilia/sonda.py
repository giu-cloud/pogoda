"""Sonda delle fonti per il sito della Sicilia (passo 0). Stampa soltanto."""
import datetime as dt, io, json, re, urllib.request, zipfile
UA = {"User-Agent": "Mozilla/5.0"}
def leggi(u, t=90, n=None):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t); return r.read(n) if n else r.read()
def prova(nome, f):
    print("=====", nome, flush=True)
    try: f()
    except Exception as e: print("NO:", type(e).__name__, str(e)[:200], flush=True)
def istat():
    d = leggi("https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv").decode("latin-1").splitlines()
    print(len(d)); print(d[0][:600]); s = [r for r in d if ";Sicilia;" in r]; print(len(s), s[:2])
prova("ISTAT elenco comuni", istat)
for u in ("https://www.istat.it/notizia/basi-territoriali-e-variabili-censuarie/", "https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/"):
    prova(u, lambda: print("\n".join(sorted(set(re.findall(r'https?://[^"\' ]+\.(?:zip|7z|xlsx?|csv)', leggi(u).decode("utf8", "ignore"))))[:60])))
def geon():
    z = zipfile.ZipFile(io.BytesIO(leggi("https://download.geonames.org/export/dump/IT.zip", 300)))
    r = [x.split("\t") for x in z.read("IT.txt").decode().splitlines()]
    s = [x for x in r if x[10] == "15"]
    import collections
    print(len(r), "Sicilia", len(s), collections.Counter(x[7] for x in s if x[6] == "P")); 
    print(collections.Counter(x[7] for x in s if x[6] == "A"))
    for n in ("Balata di Baida", "Scopello", "San Biagio Platani", "Petralia Sottana", "Mondello", "Castellammare del Golfo", "Marina di Ragusa", "Linosa"):
        print(n, [(x[4], x[5], x[7], x[12], x[13], x[14], x[15], x[16]) for x in s if x[1] == n][:3])
prova("GeoNames", geon)
R = "https://meteohub.agenziaitaliameteo.it/nwp/ICON-2I_SURFACE_PRESSURE_LEVELS"
def icon():
    o = dt.datetime.now(dt.timezone.utc)
    for k in range(5):
        c = o - dt.timedelta(hours=12 * k); c = c.replace(hour=c.hour // 12 * 12)
        try: h = leggi(f"{R}/{c:%Y%m%d%H}/").decode()
        except Exception as e: print(c, e); continue
        v = re.findall(r'href="([^"?/]+)/?"', h); print(f"{c:%Y%m%d%H}", v)
        for x in v:
            if re.search("RELHUM|TD_2M|QV_2M|ASOB|ASWDI|SNOW|CLCT|T_G|T_SO|VIS|CAPE|HZERO|SNOWLMT", x): print("  ", x, re.findall(r'href="([^"?/]+)"[^\n]*', leggi(f"{R}/{c:%Y%m%d%H}/{x}/").decode())[:3])
        break
prova("ICON-2I", icon)
def ec():
    o = dt.datetime.now(dt.timezone.utc)
    for k in range(1, 5):
        c = o - dt.timedelta(hours=12 * k); c = c.replace(hour=c.hour // 12 * 12)
        try:
            for ris, suf, p in (("0p1", "-sfc", 24), ("0p25", "", 192)):
                r = [json.loads(x) for x in leggi(f"https://data.ecmwf.int/forecasts/{c:%Y%m%d}/{c:%H}z/ifs/{ris}/oper/{c:%Y%m%d%H}0000-{p}h-oper-fc{suf}.index").decode().splitlines()]
                print(c, ris, sorted({x["param"] for x in r if x.get("levtype") == "sfc"}))
            break
        except Exception as e: print(c, e)
prova("ECMWF", ec)
prova("DRPC Sicilia", lambda: print(leggi("https://www.protezionecivilesicilia.it/it/", 40)[:300]))
prova("SIAS", lambda: print(leggi("http://www.sias.regione.sicilia.it/", 40)[:300]))
