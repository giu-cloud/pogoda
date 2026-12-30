"""Le aree del sito Phoenician Forecast, parte «Paesi». Si sceglie con la variabile AREA (di serie sicilia)."""
import os

QUALE = os.environ.get("AREA", "sicilia")
TUTTE = {
    "sicilia": dict(
        nome="Sicilia", in_="in Sicilia", tutta="Tutta la Sicilia", suolo="sull’isola", file="luoghi.json", carta="sicilia", cartella="sicilia", ramo="sicilia",
        regioni={"Sicilia": "19"}, gn=("15",), dem=(35.0, 39.0, 11.0, 16.0), origine=(35.0, 7.7), extra=(35.3, 39.0, 11.7, 15.9), zone=("Sici",),
        riq=(36.45, 38.92, 11.8, 15.85), prova={"palermo", "castellammare-del-golfo", "petralia-sottana", "san-biagio-platani"},
        citta=["palermo", "trapani", "messina", "catania", "siracusa", "ragusa", "agrigento", "enna", "cefalu", "sciacca", "gela", "lipari", "pantelleria"],
        # le parti dell'area per la frase del giorno: nome dopo «piogge soprattutto», sigle delle province
        parti=[("nella Sicilia occidentale", "a ovest", ("TP", "PA", "AG")), ("nella Sicilia orientale", "a est", None)], intera="su tutta l’isola", quasi="su quasi tutta l’isola",
        esempio="San Biagio Platani", nota="Prova: i 391 comuni ci sono, le frazioni arrivano.", fuori="Sei fuori dalla Sicilia: cerca un paese"),
    "ligure": dict(
        nome="Mar Ligure", in_="in Liguria e Toscana", tutta="Tutta la Liguria e la Toscana", suolo="sulla costa", file="luoghi_ligure.json", carta="ligure", cartella="mar-ligure", ramo="ligure-pagine",
        regioni={"Liguria": "07", "Toscana": "09"}, gn=(), dem=(42.0, 45.0, 7.0, 13.0), origine=(41.5, 7.0), extra=(41.9, 45.0, 7.2, 12.8), zone=("Ligu", "Tosc"),
        riq=(42.2, 44.75, 7.45, 12.4), prova=set(),
        citta=["genova", "savona", "imperia", "la-spezia", "massa", "lucca", "pisa", "livorno", "firenze", "siena", "arezzo", "grosseto", "piombino", "portoferraio", "capraia-isola", "isola-del-giglio", "pistoia"],
        parti=[("in Liguria", "in Liguria", ("IM", "SV", "GE", "SP")), ("in Toscana", "in Toscana", None)], intera="su Liguria e Toscana", quasi="su quasi tutta la Liguria e la Toscana",
        esempio="Portoferraio", nota="Prova: ci sono tutti i comuni; le frazioni e la Corsica ancora no.", fuori="Sei fuori da Liguria e Toscana: cerca un paese"),
}
A = TUTTE[QUALE]
