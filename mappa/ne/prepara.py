"""Prepara i ritagli di Natural Earth (dominio pubblico) per la carta larga (Europa centrale):
confini di stato, confini delle regioni (voivodati e simili) e citta' con il nome in polacco.
Si lancia a mano una volta (servono i file scaricati da github.com/nvkelso/natural-earth-vector, cartella geojson):
  python3 prepara.py CARTELLA_CON_I_GEOJSON
Scrive confini.json, regioni.json, fiumi.json, citta.json qui accanto. Coordinate arrotondate a 3 decimali."""
import json, os, sys

QUI = os.path.dirname(os.path.abspath(__file__))
O0, O1, A0, A1 = 11.0, 35.0, 43.0, 58.0  # lon min, lon max, lat min, lat max


def righe(g):
    return [g["coordinates"]] if g["type"] == "LineString" else (g["coordinates"] if g["type"] == "MultiLineString" else [])


def taglia(linea):
    """Tiene i tratti dentro il riquadro."""
    fuori, cor = [], []
    for p in linea:
        if O0 <= p[0] <= O1 and A0 <= p[1] <= A1:
            cor.append([round(p[0], 3), round(p[1], 3)])
        else:
            if len(cor) > 1: fuori.append(cor)
            cor = []
    if len(cor) > 1: fuori.append(cor)
    return fuori


def linee(nome, filtro=None):
    d = json.load(open(os.path.join(sys.argv[1], nome)))
    out = []
    for f in d["features"]:
        if filtro and not filtro(f["properties"]): continue
        for l in righe(f["geometry"]): out += taglia(l)
    return out


def main():
    json.dump(linee("ne_10m_admin_0_boundary_lines_land.geojson"), open(os.path.join(QUI, "confini.json"), "w"), separators=(",", ":"))
    json.dump(linee("ne_10m_admin_1_states_provinces_lines.geojson", lambda p: (p.get("ADM0_A3") or p.get("adm0_a3")) == "POL"),
              open(os.path.join(QUI, "regioni.json"), "w"), separators=(",", ":"))
    fi = []
    d = json.load(open(os.path.join(sys.argv[1], "ne_10m_rivers_lake_centerlines.geojson")))
    for f in d["features"]:
        p = f["properties"]
        if (p.get("scalerank") or 99) > 8: continue
        for l in righe(f["geometry"]):
            for t in taglia(l): fi.append({"n": p.get("name_en") or p.get("name"), "p": t})
    json.dump(fi, open(os.path.join(QUI, "fiumi.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    d = json.load(open(os.path.join(sys.argv[1], "ne_10m_populated_places.geojson")))
    c = []
    for f in d["features"]:
        p = f["properties"]
        lon, lat = p["LONGITUDE"], p["LATITUDE"]
        if not (O0 <= lon <= O1 and A0 <= lat <= A1) or (p["POP_MAX"] or 0) < 30000: continue
        nome = (p.get("NAME_PL") if p.get("ISO_A2") == "PL" else None) or p.get("NAME") or p.get("NAME_EN")
        c.append({"n": nome, "lon": round(lon, 3), "lat": round(lat, 3), "p": int(p["POP_MAX"]), "s": p.get("ISO_A2"), "cap": 1 if (p.get("ADM0CAP") or 0) == 1 else 0})
    json.dump(c, open(os.path.join(QUI, "citta.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("confini", len(json.load(open(os.path.join(QUI, "confini.json")))), "regioni", len(json.load(open(os.path.join(QUI, "regioni.json")))), "citta", len(c))


if __name__ == "__main__":
    main()
