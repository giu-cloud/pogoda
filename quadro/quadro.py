"""Quadro generale per la colonna delle pagine della Polonia (uguale per le due case, nessuna coordinata privata):
 - allerte.json   allerte meteo ufficiali IMGW-PIB (solo le contee delle pagine)
 - satellite.jpg  Meteosat MTG, GeoColour, Polonia e vicini (EUMETSAT)
 - fulmini.png    fulmini dell'ultima ora visti dal satellite MTG Lightning Imager (EUMETSAT)
 - fronti.jpg     carta al suolo con i fronti, Europa centrale (DWD Open Data)
 - quadro.json    orari e stato di ogni pezzo: se un pezzo non si legge la pagina lo dice, non finge che sia tutto a posto
Uso: python3 quadro/quadro.py CARTELLA"""
import datetime as dt, io, json, os, re, sys, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = 60_000_000
QUI = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "pogoda (deposito giu-cloud/pogoda)"}
S, O, N, E = 46.8, 11.0, 56.0, 27.5
W, H = 900, 780
WMS = "https://view.eumetsat.int/geoserver/wms?service=WMS&version=1.3.0"
CONTEE = {"1205": "gorlicki", "1821": "leski", "1801": "bieszczadzki"}


def prendi(u, t=45, n=3):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
                return r.read()
        except Exception as ex:
            ult = ex
    raise ult


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def campo(w, *nomi):
    """I nomi dei campi dell'IMGW cambiano tra allerte meteo e idro: si prende il primo che c'e'."""
    for n in nomi:
        if w.get(n) not in (None, ""):
            return str(w[n])
    return ""


def codici(w):
    fuori = set()
    def gira(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if "teryt" in k.lower() or "powiat" in k.lower() or isinstance(v, (dict, list)):
                    gira(v)
        elif isinstance(x, list):
            for v in x:
                gira(v)
        else:
            m = re.match(r"^\d{4}", str(x))
            if m:
                fuori.add(m.group(0))
            for c, n in CONTEE.items():
                if str(x).strip().lower() == n:
                    fuori.add(c)
    gira(w)
    return fuori


def allerte():
    d = json.loads(prendi("https://danepubliczne.imgw.pl/api/data/warningsmeteo"))
    if isinstance(d, dict):
        if "brak" in str(d.get("message", "")).lower():
            return [], 0
        raise ValueError("risposta IMGW non riconosciuta")
    if not isinstance(d, list):
        raise ValueError("risposta IMGW non riconosciuta")
    fuori, senza = [], 0
    for w in d:
        c = codici(w)
        if not c:
            senza += 1
        mie = sorted(c & set(CONTEE))
        if mie:
            fuori.append({"c": mie, "nome": campo(w, "nazwa_zdarzenia", "zdarzenie"), "grado": campo(w, "stopien", "stopień"),
                          "prob": campo(w, "prawdopodobienstwo"), "da": campo(w, "obowiazuje_od", "data_od"), "a": campo(w, "obowiazuje_do", "data_do"),
                          "testo": campo(w, "tresc", "przebieg")[:700]})
    if d and senza == len(d):  # nessuna allerta ha un territorio leggibile: il formato e' cambiato
        raise ValueError("allerte IMGW senza territorio leggibile")
    return fuori, len(d)


def predefiniti():
    x = prendi(WMS + "&request=GetCapabilities").decode("utf8", "replace")
    fuori = {}
    for q in re.split(r"<Layer[ >]", x):
        n = re.search(r"<Name>([^<]+)</Name>", q)
        d = re.search(r'<Dimension name="time"[^>]*default="([^"]+)"', q)
        if n and d:
            fuori[n.group(1)] = dt.datetime.fromisoformat(d.group(1)[:19]).replace(tzinfo=dt.timezone.utc)
    return fuori


def mappa(strato, t, trasparente=False, riq=(S, O, N, E), dim=(W, H)):
    u = (f"{WMS}&request=GetMap&layers={strato}&styles=&crs=EPSG:4326&bbox={','.join(map(str, riq))}&width={dim[0]}&height={dim[1]}"
         f"&format=image/{'png&transparent=true' if trasparente else 'jpeg'}&time={iso(t)}&tiled=false")
    b = prendi(u)
    im = Image.open(io.BytesIO(b))
    return im.convert("RGBA" if trasparente else "RGB")


def xy(lo, la):
    return (lo - O) / (E - O) * W, (N - la) / (N - S) * H


def carattere(px):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


CITTA = [("Warszawa", 21.01, 52.23), ("Kraków", 19.94, 50.06), ("Gdańsk", 18.65, 54.35), ("Poznań", 16.93, 52.41), ("Wrocław", 17.03, 51.11),
         ("Rzeszów", 22.0, 50.04), ("Berlin", 13.4, 52.52), ("Praha", 14.42, 50.08), ("Wien", 16.37, 48.21), ("Budapest", 19.04, 47.5), ("Lviv", 24.03, 49.84)]


def contorni(im, linea, scritta, alone):
    d = ImageDraw.Draw(im)
    for l in json.load(open(os.path.join(QUI, "..", "mappa", "ne", "confini.json"))):
        p = [xy(*q) for q in l]
        if len(p) > 1:
            d.line(p, fill=linea, width=2)
    f = carattere(17)
    for n, lo, la in CITTA:
        x, y = xy(lo, la)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=scritta, outline=alone)
        d.text((x + 6, y - 9), n, font=f, fill=scritta, stroke_width=2, stroke_fill=alone)
    return im


def main():
    dove = sys.argv[1]
    os.makedirs(dove, exist_ok=True)
    ora = dt.datetime.now(dt.timezone.utc)
    q = {"generato": iso(ora)}
    try:
        a, tot = allerte()
        q["allerte"] = {"ok": True, "letto": iso(ora), "paese": tot, "lista": a}
    except Exception as ex:
        q["allerte"] = {"ok": False}
        print("allerte:", type(ex).__name__, ex)
    try:
        cap = predefiniti()
    except Exception as ex:
        cap = {}
        print("EUMETSAT:", type(ex).__name__, ex)
    try:
        t = cap["mtg_fd:rgb_geocolour"]
        im = contorni(mappa("mtg_fd:rgb_geocolour", t), (255, 226, 120), (255, 255, 255), (0, 0, 0))
        im.save(os.path.join(dove, "satellite.jpg"), quality=84)
        q["satellite"] = {"ok": True, "t": iso(t)}
    except Exception as ex:
        q["satellite"] = {"ok": False}
        print("satellite:", type(ex).__name__, ex)
    try:
        t = cap["mtg_fd:li_afa"]
        som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        letti = 0
        for k in range(12, -1, -1):  # dal piu' vecchio al piu' nuovo, ogni 5 minuti: l'ultima ora
            try:
                som.alpha_composite(mappa("mtg_fd:li_afa", t - dt.timedelta(minutes=5 * k), True))
                letti += 1
            except Exception as ex:
                print("fulmini", k, type(ex).__name__)
        if letti < 4:
            raise ValueError(f"solo {letti} immagini")
        # prova che il dato e' vivo: sull'Africa equatoriale qualche fulmine c'e' sempre. Se non ce n'e', l'immagine e' vuota per un guasto
        prova = sum(1 for k in range(0, 13, 3) for v in mappa("mtg_fd:li_afa", t - dt.timedelta(minutes=5 * k), True, (-30, -20, 15, 45), (500, 350)).getchannel("A").getdata() if v > 40)
        print("fulmini, prova sull'Africa:", prova, "pixel")
        if not prova:
            raise ValueError("strato dei fulmini vuoto anche sull'Africa")
        im = Image.new("RGBA", (W, H), (236, 238, 232, 255))
        im.alpha_composite(som)
        contorni(im, (110, 110, 105), (45, 45, 45), (255, 255, 255)).convert("RGB").quantize(128).save(os.path.join(dove, "fulmini.png"))
        px = sum(1 for v in som.getchannel("A").getdata() if v > 40)
        q["fulmini"] = {"ok": True, "t": iso(t), "n": letti, "px": px}
    except Exception as ex:
        q["fulmini"] = {"ok": False}
        print("fulmini:", type(ex).__name__, ex)
    try:
        base = "https://opendata.dwd.de/weather/charts/analysis/"
        f = [x for x in re.findall(r'href="([^"]+)"', prendi(base).decode()) if "bwkman_dwdna_" in x and x.endswith("_WV12.png") and re.search(r"_(\d{12})_WV12", x)]
        u = max(f, key=lambda x: re.search(r"_(\d{12})_WV12", x).group(1))
        t = dt.datetime.strptime(re.search(r"_(\d{12})_WV12", u).group(1), "%Y%m%d%H%M")
        im = Image.open(io.BytesIO(prendi(base + u, 90)))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            sf = Image.new("RGBA", im.size, "white")
            sf.alpha_composite(im)
            im = sf
        im = im.convert("RGB")
        a, b = im.size
        im = im.crop((int(a * .47), int(b * .10), a, int(b * .94)))  # dalle isole britanniche al Mar Nero, la Polonia al centro
        im.thumbnail((1300, 1300), Image.LANCZOS)
        im.save(os.path.join(dove, "fronti.jpg"), quality=82)
        q["fronti"] = {"ok": True, "t": iso(t)}
    except Exception as ex:
        q["fronti"] = {"ok": False}
        print("fronti:", type(ex).__name__, ex)
    json.dump(q, open(os.path.join(dove, "quadro.json"), "w"), ensure_ascii=False)
    print(json.dumps(q, ensure_ascii=False)[:1500])


if __name__ == "__main__":
    main()
