"""Casi di prova del motore di regole: giornata di sole, scirocco, fronte, gelata, temporale, coperto, notte. Se uno fallisce il giro si ferma e
restano in linea le pagine di prima.     python3 sicilia/prove.py [-v]"""
import datetime as dt
import sys
from zoneinfo import ZoneInfo

import regole as R

ROMA = ZoneInfo("Europe/Rome")


def giornata(anno, mese, g, alba, tramonto, f, ore=72):
    """f(k) -> dict delle grandezze all'ora k dall'inizio del giorno; il resto ha un valore tranquillo"""
    t0, oo = dt.datetime(anno, mese, g, tzinfo=ROMA), []
    for k in range(ore):
        t = t0 + dt.timedelta(hours=k)
        o = dict(t=t, T=15., w=8., g=15., dir=315., pio=0., nub=10., tmp=0, ur=60., sd=0., sf=0., tg=None, neve=False, notte=not alba <= t.hour < tramonto)
        o.update(f(k))
        if not o["notte"] and "sf" not in f(k):
            o["sf"] = 90.
        o["tg"] = o["T"] if o["tg"] is None else o["tg"]
        o["neve"] = o["neve"] or o["T"] <= 1 and o["pio"] >= .1
        o["P"] = R.percepita(o["T"], o["ur"], o["w"])
        oo.append(o)
    return oo


def mare(oo, hs, acqua, piu=1.2):
    return dict(hs=[hs(k) if callable(hs) else hs for k in range(len(oo))], per=[5.] * len(oo), dir=[o["dir"] for o in oo], w=[o["w"] * piu for o in oo],
                g=[o["g"] * piu for o in oo], wd=[o["dir"] for o in oo], acqua=acqua)


def curva(mn, mx, k):
    """temperatura: minima alle 6, massima alle 14"""
    import math
    h = k % 24
    return mn + (mx - mn) * (.5 - .5 * math.cos(math.pi * (h - 6) / 8) if 6 <= h <= 14 else .5 + .5 * math.cos(math.pi * ((h - 14) % 24) / 16))


errori, parla = [], "-v" in sys.argv


def vale(nome, avuto, atteso):
    ok = atteso(avuto) if callable(atteso) else avuto == atteso
    if parla or not ok:
        print("  " + ("bene  " if ok else "MALE  "), nome, "->", avuto, "" if ok or callable(atteso) else f"\n           atteso: {atteso}")
    if not ok:
        errori.append(nome)


def tutto(oo, i0, m=None, domani=False):
    rif = oo[i0]["t"].date() + dt.timedelta(days=int(domani))
    f = R.frase(oo, i0, domani); a = R.avvisi(oo, i0, m); s = {x["k"]: (x["v"], x["e"]) for x in R.attivita(oo, i0, rif, m, a)}
    for q in [f] + [x["t"] + x["d"] for x in a] + [v for v, _ in s.values()]:
        if "allerta" in q.lower() or "  " in q or ".." in q or "None" in q or "nan" in q.split():
            errori.append("parole: " + q); print("MALE  parole:", q)
    if parla:
        print("   ", f); [print("     *", x["liv"], x["t"], "|", x["d"], "|", x["chi"]) for x in a]; [print("     -", k, v) for k, v in s.items()]
    return f, {x["k"]: x for x in a}, s


print("1. Giornata di sole a maggio, ore 9")
oo = giornata(2026, 5, 12, 6, 20, lambda k: dict(T=curva(14, 24, k), ur=55, nub=5, w=9, g=20, dir=0))
f, a, s = tutto(oo, 9, mare(oo, .3, 19.5))
vale("frase", f, "Sole tutto il giorno. Vento debole.")
vale("avvisi", list(a), [])
vale("panni", s["Panni"], lambda x: x[1] == "ok" and x[0].startswith("Stendi adesso: asciutti all’ombra in"))
vale("mare", s["Mare e spiaggia"], ("Mare poco mosso, onda di 0,3 m. Acqua a 20°: giornata da mare.", "ok"))
vale("barca", s["Barca e pesca"][1], "ok")
vale("campagna", s["Campagna"], lambda x: x[1] == "ok" and "Trattamenti possibili" in x[0])
vale("strada", s["Strada"], ("Nessun problema.", "ok"))
vale("aperto", s["All’aperto"][1], "ok")

print("2. Scirocco caldo e secco a luglio, ore 10")
oo = giornata(2026, 7, 20, 6, 20, lambda k: dict(T=curva(26, 40, k), ur=18, nub=15, w=36, g=62, dir=140))
f, a, s = tutto(oo, 10, mare(oo, 1.6, 25))
vale("frase", f, "Sole tutto il giorno. Scirocco teso, raffiche fino a 60 km/h. Caldo: fino a 40°.")
vale("avvisi", {k: v["liv"] for k, v in a.items()}, lambda x: x["secco"] == 2 and x["vento"] == 1 and x["caldo"] == 2 and x["onda"] == 1)
vale("campagna", s["Campagna"], ("Niente trattamenti: vento e troppo caldo.", "att"))
vale("mare", s["Mare e spiaggia"][1], "no")
vale("panni", s["Panni"], lambda x: "Molle ben strette" in x[0])

print("3. Fronte da ovest a dicembre, ore 10: piove dalle 15 alle 19")
def fronte(k):
    d = dict(T=14 if k < 15 else 10, nub=20 if k < 15 else 95 if k < 19 else 30, ur=60 if k < 15 else 90, w=18 if k < 15 else 34, g=26 if k < 15 else 57, dir=200 if k < 15 else 310)
    if 15 <= k < 19: d.update(pio=[1.5, 4, 2.5, .6][k - 15], tmp=1 if k == 16 else 0)
    if k >= 22: d.update(w=14, g=28, T=9)
    return d
oo = giornata(2026, 12, 29, 7, 17, fronte)
f, a, s = tutto(oo, 10, mare(oo, lambda k: .6 if k < 15 else 2., 16))
vale("frase", f, "Sole fino alle 15, poi rovesci fino alle 19. Ostro moderato, alle 15 gira a maestrale: raffiche fino a 55 km/h.".replace("alle 15 gira", "verso le 15 gira"))
vale("temporali", a["temporali"]["t"], "Temporali possibili alle 16".replace("alle 16", "verso le 16"))
vale("vento", (a["vento"]["t"], a["vento"]["liv"]), ("Raffiche forti dalle 15 alle 22", 1))
vale("panni", s["Panni"], lambda x: x[1] in ("no", "att") and "15" in x[0])
vale("campagna", s["Campagna"][1], "no")
vale("strada", s["Strada"], ("Attenzione dalle 15 alle 22: vento di traverso.", "att"))
vale("aperto", s["All’aperto"], ("Meglio fino alle 15: poi piove.", "att"))
vale("barca", s["Barca e pesca"], ("Meglio restare in porto: dalle 15 raffiche a 37 nodi, onda di 2,0 m.", "no"))

print("4. Gelata in montagna a gennaio, ore 16")
oo = giornata(2027, 1, 14, 7, 17, lambda k: dict(T=curva(-4, 7, k), ur=75, nub=5, w=4, g=9, dir=20))
f, a, s = tutto(oo, 16)
vale("frase", f, "Cielo sereno. Vento debole. Notte fredda: si scende a −4°.")
vale("gelo", (a["gelo"]["t"], a["gelo"]["liv"]), ("Gelata forte domani all’alba", 3))
vale("campagna", s["Campagna"][0], lambda x: "Gelata forte domani all’alba" in x)
f, a, s = tutto(oo, 20, domani=True)
vale("frase della sera", f, "Notte serena. Domani sole tutto il giorno. Vento debole. Freddo: si scende a −4°.")
vale("niente brina doppia", "brina" in a, False)

print("5. Temporali forti a settembre, ore 8")
def temp(k):
    if 13 <= k < 18: return dict(T=20, nub=100, ur=92, pio=[3, 22, 14, 6, 1][k - 13], tmp=[2, 3, 3, 2, 1][k - 13], w=26, g=74, dir=250)
    return dict(T=curva(19, 28, k), nub=55, ur=75, w=12, g=24, dir=170)
oo = giornata(2026, 9, 15, 7, 19, temp)
f, a, s = tutto(oo, 8, mare(oo, .8, 25))
vale("frase", f, lambda x: x.startswith("Nuvole e sole fino all’una, poi temporali fino alle 18.".replace("all’una", "alle 13")))
vale("temporali", (a["temporali"]["t"], a["temporali"]["liv"]), ("Temporali forti dalle 13 alle 18", 3))
vale("grandine", "Grandine non esclusa" in a["temporali"]["d"], True)
vale("strada", s["Strada"][1], "no")
vale("barca", s["Barca e pesca"], ("Meglio restare in porto: dalle 13 raffiche a 48 nodi, onda di 0,8 m.", "no"))
vale("panni", s["Panni"][0], lambda x: "13" in x)

print("6. Coperto e umido senza pioggia, ore 9")
oo = giornata(2026, 11, 10, 7, 17, lambda k: dict(T=curva(12, 16, k), nub=95, ur=94, w=5, g=12, dir=100, sf=40))
f, a, s = tutto(oo, 9)
vale("frase", f, "Cielo coperto, ma senza pioggia. Vento debole.")
vale("panni", s["Panni"][1], lambda x: x in ("no", "att"))
vale("campagna", s["Campagna"][0], "Niente trattamenti: foglie bagnate.")

print("7. Pioggia che comincia dopo mezzanotte, ore 21")
oo = giornata(2026, 12, 29, 7, 17, lambda k: dict(T=11, nub=90 if k > 22 else 30, ur=80, pio=1.2 if 26 <= k < 40 else 0, w=20, g=38, dir=230))
f, a, s = tutto(oo, 21, domani=True)
vale("frase", f, "Stanotte nuvole sparse fino alle 2, poi pioggia fino al mattino. Domani pioggia fino alle 16, poi asciutto. Libeccio moderato.")
vale("panni", s["Panni"][0], lambda x: x.startswith("Domani no: piove."))

print("8. Orari")
t = lambda g, h: dt.datetime(2026, 12, g, h, tzinfo=ROMA)
vale("da-a", R.quando(t(29, 16), t(29, 21), t(29, 10)), "dalle 16 alle 21")
vale("mezzanotte", R.quando(t(29, 16), t(30, 0), t(29, 10)), "dalle 16 a mezzanotte")
vale("stanotte", R.quando(t(30, 2), t(30, 6), t(29, 21)), "stanotte dalle 2 alle 6")
vale("domani", R.quando(t(30, 13), t(30, 17), t(29, 21)), "domani dalle 13 alle 17")
vale("fino a domani", R.quando(t(29, 15), t(30, 10), t(29, 10)), "dalle 15 alle 10 di domani")
vale("una", R.quando(t(29, 13), t(29, 14), t(29, 10)), "verso le 13")
vale("nomi", [R.vento_nome(x) for x in (0, 45, 90, 135, 180, 225, 270, 315, 350)], ["tramontana", "grecale", "levante", "scirocco", "ostro", "libeccio", "ponente", "maestrale", "tramontana"])

print("9. Corsa nuova che comincia a meta' giornata (guasto del 29/12)")
import numpy as np
import serie as SR
x = SR.Serie(); u0 = dt.datetime(2026, 12, 28, 23)
x.ore_utc = [u0 + dt.timedelta(hours=k) for k in range(30)]; x.ore = [q.replace(tzinfo=dt.timezone.utc).astimezone(ROMA) for q in x.ore_utc]
x.d = {k: np.ones((30, 2)) for k in ("T", "pio", "w")}; x.d["T"][:3] = np.nan; x.fonte = np.full((30, 2), "ec"); x.mare = {0: dict(hs=[1.] * 30, acqua=16.)}
x.adesso = dt.datetime(2026, 12, 29, 10, 46)
SR.taglia(x)
vale("prime ore tolte", (x.ore_utc[0], len(x.ore), len(x.d["w"]), len(x.mare[0]["hs"])), (dt.datetime(2026, 12, 29, 2), 27, 27, 27))

print("Tutto bene." if not errori else f"{len(errori)} prove fallite: {errori}")
sys.exit(bool(errori))
