"""Bollettino di criticita' del Dipartimento della Protezione Civile (dati aperti, CC BY 4.0): livello per zona di allerta.
   python3 sicilia/bollettino.py       -> stampa quello siciliano"""
import datetime as dt, io, re, struct, urllib.request, zipfile
from aree import A as AR
URL = "https://raw.githubusercontent.com/pcm-dpc/DPC-Bollettini-Criticita-Idrogeologica-Idraulica/master/files/all/latest_all.zip"
UFFICIALE = "https://mappe.protezionecivile.gov.it/it/mappe-rischi/bollettino-di-criticita/"
LIVELLI = {"NESSUNA": 0, "GIALLA": 1, "ARANCIONE": 2, "ROSSA": 3}
RISCHI = {"Idrogeo": "rischio idrogeologico", "Temporali": "temporali", "Idraulico": "rischio idraulico"}


def dbf(b):
    n, h, l = struct.unpack("<IHH", b[4:12]); c = []; p = 32
    while b[p] != 13:
        c.append((b[p:p + 11].split(b"\0")[0].decode(), b[p + 16])); p += 32
    for i in range(n):
        r = b[h + i * l + 1:h + (i + 1) * l]; o = {}; q = 0
        for nome, k in c:
            o[nome] = r[q:q + k].decode("utf8", "replace").strip(); q += k
        yield o


def poligoni(b):
    """anelli [(x, y)...] di ogni figura di uno shapefile di poligoni"""
    p = 100
    while p < len(b):
        k = struct.unpack(">i", b[p + 4:p + 8])[0] * 2
        r = b[p + 8:p + 8 + k]; p += 8 + k
        if struct.unpack("<i", r[:4])[0] not in (5, 15, 25):
            yield []; continue
        np_, nq = struct.unpack("<ii", r[36:44])
        ini = list(struct.unpack(f"<{np_}i", r[44:44 + 4 * np_])) + [nq]
        q = struct.unpack(f"<{2 * nq}d", r[44 + 4 * np_:44 + 4 * np_ + 16 * nq])
        yield [[(q[2 * i], q[2 * i + 1]) for i in range(a, z)] for a, z in zip(ini, ini[1:])]


def scarica():
    return zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()))


def livello(testo):
    m = re.search(r"NESSUNA|GIALLA|ARANCIONE|ROSSA", testo.upper())
    return LIVELLI[m[0]] if m else None   # None = "valutazione non trasmessa"


def leggi(z=None):
    """{emesso: 'AAAA-MM-GGTHH:MM' (ora italiana), oggi: 'AAAA-MM-GG', zone: {sigla: {nome, oggi: {rischio: livello}, domani: {...}}}}"""
    z = z or scarica()
    f = {("oggi" if "today" in n else "domani"): n for n in z.namelist() if n.lower().endswith(".dbf")}
    q = re.search(r"(\d{8})_(\d{4})", f["oggi"])
    emesso = dt.datetime.strptime(q[1] + q[2], "%Y%m%d%H%M")
    zone = {}
    for g, n in f.items():
        for r in dbf(z.read(n)):
            if r["Zona_all"].startswith(AR["zone"]):
                zone.setdefault(r["Zona_all"], dict(nome=r["Nome_zona"]))[g] = {RISCHI[k]: livello(r[k]) for k in RISCHI}
    return dict(emesso=emesso.isoformat(timespec="minutes"), oggi=f"{emesso:%Y-%m-%d}", zone=zone)


def per_zone(b, sigle, giorno):
    """l'allerta piu' alta per un giorno ('AAAA-MM-GG') fra le zone di un comune: (livello, [rischi]) oppure None se il bollettino non lo copre"""
    g0 = dt.date.fromisoformat(b["oggi"])
    k = {g0.isoformat(): "oggi", (g0 + dt.timedelta(days=1)).isoformat(): "domani"}.get(giorno)
    if not k:
        return None
    v = {}
    for s in sigle:
        for r, l in b["zone"].get(s, {}).get(k, {}).items():
            v[r] = max(v.get(r, 0), l or 0)
    m = max(v.values(), default=0)
    return m, [r for r in v if v[r] == m and m]


if __name__ == "__main__":
    b = leggi(); print(b["emesso"])
    for s, x in sorted(b["zone"].items()):
        print(s, x)
