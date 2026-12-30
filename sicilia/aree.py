"""Le aree del sito Phoenician Forecast, parte «Paesi». Si sceglie con la variabile AREA (di serie sicilia)."""
import os

QUALE = os.environ.get("AREA", "sicilia")
TUTTE = {
    "sicilia": dict(
        nome="Sicilia", in_="in Sicilia", tutta="Tutta la Sicilia", suolo="sull’isola", file="luoghi.json", carta="sicilia", cartella="sicilia", ramo="sicilia",
        regioni={"Sicilia": "19"}, dentro=None, estero=None, gn=("15",), dem=(35.0, 39.0, 11.0, 16.0), origine=(35.0, 7.7), extra=(35.3, 39.0, 11.7, 15.9), zone=("Sici",),
        riq=(36.45, 38.92, 11.8, 15.85), prova={"palermo", "castellammare-del-golfo", "petralia-sottana", "san-biagio-platani"},
        citta=["palermo", "trapani", "messina", "catania", "siracusa", "ragusa", "agrigento", "enna", "cefalu", "sciacca", "gela", "lipari", "pantelleria"],
        # le parti dell'area per la frase del giorno: nome dopo «piogge soprattutto», sigle delle province
        parti=[("nella Sicilia occidentale", "a ovest", ("TP", "PA", "AG")), ("nella Sicilia orientale", "a est", None)], intera="su tutta l’isola", quasi="su quasi tutta l’isola",
        esempio="San Biagio Platani", nota="Prova: i 391 comuni ci sono, le frazioni arrivano.", fuori="Sei fuori dalla Sicilia: cerca un paese"),
    "ligure": dict(
        nome="Mar Ligure", in_="in Liguria e Toscana", tutta="Tutti i comuni di Liguria e Toscana, e quelli di Emilia, Piemonte, Lombardia, Lazio e Corsica che cadono nell’area", suolo="sulla costa", file="luoghi_ligure.json", carta="ligure", cartella="mar-ligure", ramo="ligure-pagine",
        regioni={"Liguria": "07", "Toscana": "09"},
        # in piu' (Giano, 30/12: «tutti i comuni che stanno nell'area»): ogni comune il cui capoluogo cade nell'area a 1 km (sud, nord, ovest, est), e quelli corsi da GeoNames
        dentro=(42.2, 44.6, 8.1, 11.65), estero=("FR", "94"), gn=(), dem=(42.0, 45.0, 7.0, 13.0), origine=(41.5, 7.0), extra=(41.9, 45.0, 7.2, 12.8), zone=("Ligu", "Tosc", "Emil", "Piem", "Lomb", "Lazi", "Umbr"),
        riq=(42.2, 44.75, 7.45, 12.4), prova=set(),
        citta=["genova", "savona", "imperia", "la-spezia", "massa", "lucca", "pisa", "livorno", "firenze", "siena", "arezzo", "grosseto", "piombino", "portoferraio", "capraia-isola", "isola-del-giglio", "pistoia"],
        parti=[("in Liguria", "in Liguria", ("IM", "SV", "GE", "SP")), ("in Toscana", "in Toscana", ("MS", "LU", "PT", "PO", "FI", "LI", "PI", "AR", "SI", "GR"))], intera="su Liguria e Toscana", quasi="su quasi tutta la Liguria e la Toscana",
        esempio="Portoferraio", nota="Prova: ci sono tutti i comuni; fra le frazioni, per ora, solo le più grandi sul mare.", fuori="Sei fuori dall’area: cerca un paese"),
}
A = TUTTE[QUALE]
