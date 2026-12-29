"""Il motore di regole del sito della Sicilia: dalle ore di un luogo alla frase del giorno, alle cose da sapere e alle risposte per
attivita'. Niente testo inventato: solo regole, soglie in soglie.json, casi di prova in prove.py.

Un'ora = dict(t, T, P, w, g, dir, pio, nub, tmp, ur, sd, sf, tg, neve, notte): t = ora italiana, P = percepita, w e g in km/h,
dir = da dove viene il vento, pio = mm fra t e t+1, tmp = temporali 0-3, sd e sf = sole diretto e diffuso W/m2.
Mare (solo costa): dict(hs, per, dir, w, g, wd) con una lista per ora, acqua."""
import datetime as dt
import json
import math
import os

import panni

S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "soglie.json"), encoding="utf-8"))
OK, ATT, NO = "ok", "att", "no"
ORA = dt.timedelta(hours=1)
VENTI = [("tramontana", "la"), ("grecale", "il"), ("levante", "il"), ("scirocco", "lo"), ("ostro", "l'"), ("libeccio", "il"), ("ponente", "il"), ("maestrale", "il")]
VOCALI = "aeiou"


# ------------------------------------------------------------------ parole
def vento_nome(d):
    return VENTI[int(((d + 22.5) % 360) // 45)][0]


def forza(w):
    return "debole" if w < 12 else "moderato" if w < 28 else "teso" if w < 39 else "forte" if w < 62 else "di burrasca"


def con_forza(nome, w):
    a = forza(w)
    if nome == "tramontana":
        a = {"moderato": "moderata", "teso": "tesa"}.get(a, a)
    return f"{nome} {a}"


def _ora(p, h):
    h %= 24
    if h == 0:
        return {"a": "a mezzanotte", "da": "da mezzanotte", "verso": "verso mezzanotte"}[p]
    if h == 12:
        return {"a": "a mezzogiorno", "da": "da mezzogiorno", "verso": "verso mezzogiorno"}[p]
    if h == 1:
        return {"a": "all’una", "da": "dall’una", "verso": "verso l’una"}[p]
    return {"a": "alle ", "da": "dalle ", "verso": "verso le "}[p] + str(h)


def giorno_di(t, rif):
    """prefisso per un'ora che non e' del giorno di riferimento"""
    d = (t.date() - rif).days
    if d == 0:
        return ""
    if d == 1:
        return "stanotte " if t.hour < 5 else "domani "
    return ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"][t.weekday()] + " "


def fino(b, rif):
    d = (b.date() - rif).days
    if b.hour == 0 and d == 1:
        return "fino a mezzanotte"
    if d == 1:
        return ("fino " + _ora("a", b.hour) + " di notte") if b.hour < 5 else "fino " + ("a domani " + _ora("a", b.hour))
    return "fino " + _ora("a", b.hour)


def quando(a, b, adesso, rif=None):
    """periodo [a, b) in parole; adesso = inizio dell'ora corrente"""
    rif = rif or adesso.date()
    if a <= adesso:
        return "da adesso, per un’ora" if b <= adesso + ORA else fino(b, rif)
    if (b - a) <= ORA:
        return giorno_di(a, rif) + _ora("verso", a.hour)
    fine = _ora("a", b.hour) + ("" if b.date() == a.date() or b.hour == 0 else " di notte" if b.hour < 5 else " di domani" if (b.date() - adesso.date()).days == 1 else " del giorno dopo")
    return giorno_di(a, rif) + _ora("da", a.hour) + " " + fine


def maiusc(s):
    return s[:1].upper() + s[1:]


def num(x, c=0):
    return f"{x:.{c}f}".replace(".", ",").replace("-", "−")


def cinque(x):
    return int(5 * round(x / 5))


def lista(p):
    return p[0] if len(p) == 1 else ", ".join(p[:-1]) + (" ed " if p[-1][:1] in "eE" else " e ") + p[-1]


# ------------------------------------------------------------------ grandezze
def percepita(T, ur, w):
    """freddo del vento sotto i 18 gradi, afa sopra i 26 (formule di Environment Canada e del servizio meteo USA)"""
    if T <= 20 and w > 5:
        c = 13.12 + .6215 * T - 11.37 * w ** .16 + .3965 * T * w ** .16
        c = min(c, T)
        return c if T <= 16 else c + (T - c) * (T - 16) / 4
    if T >= 26:
        f = T * 9 / 5 + 32
        h = (-42.379 + 2.04901523 * f + 10.14333127 * ur - .22475541 * f * ur - 6.83783e-3 * f * f - 5.481717e-2 * ur * ur
             + 1.22874e-3 * f * f * ur + 8.5282e-4 * f * ur * ur - 1.99e-6 * f * f * ur * ur)
        return max(T, (h - 32) * 5 / 9) if f >= 80 and ur >= 40 else T
    return T


def thi(T, ur):
    return 1.8 * T + 32 - (.55 - .0055 * ur) * (1.8 * T - 26)


def gruppi(ore, cond, buco=1):
    """periodi [inizio, fine) di indici in cui vale cond, uniti se separati al piu' da 'buco' ore"""
    g = []
    for i, o in enumerate(ore):
        if cond(o):
            if g and i - g[-1][1] <= buco:
                g[-1][1] = i + 1
            else:
                g.append([i, i + 1])
    return g


def media_dir(oo):
    x = sum(o["w"] * math.sin(math.radians(o["dir"])) for o in oo)
    y = sum(o["w"] * math.cos(math.radians(o["dir"])) for o in oo)
    return math.degrees(math.atan2(x, y)) % 360


def scarto(a, b):
    return abs((a - b + 180) % 360 - 180)


def livello(x, s):
    return sum(x >= q for q in s)


def tipo_pioggia(oo):
    tot, mx, tm = sum(o["pio"] for o in oo), max(o["pio"] for o in oo), max(o["tmp"] for o in oo)
    if sum(o["pio"] for o in oo if o["neve"]) > tot / 2:
        return "neve"
    if tm >= 2:
        return "temporali"
    if tot < 1 and mx < .6:
        return "qualche goccia"
    if tm == 1 or mx >= 3:
        return "rovesci"
    return "pioggia"


def icona(o):
    if o["pio"] >= S["pioggia_presente"]:
        return "snow" if o["neve"] else "storm" if o["tmp"] >= 2 else "rain"
    n = o["nub"]
    if o["ur"] >= S["nebbia"]["ur"] and o["w"] < S["nebbia"]["vento"]:
        return "fog"
    if o["notte"]:
        return "moon" if n < 30 else "moonc" if n < 80 else "cloud"
    return "sun" if n < 25 else "part" if n < 75 else "cloud"


def cielo(oo):
    n, notte = sum(o["nub"] for o in oo) / len(oo), sum(o["notte"] for o in oo) > len(oo) / 2
    if notte:
        return "cielo sereno" if n < 25 else "qualche nuvola" if n < 55 else "nuvole sparse" if n < 80 else "cielo coperto"
    return "sole" if n < 25 else "sole con qualche nuvola" if n < 50 else "nuvole e sole" if n < 80 else "cielo coperto"


# ------------------------------------------------------------------ frase del giorno
def frase_cielo(oo, adesso, rif, intero):
    """oo = le ore del periodo; adesso = inizio dell'ora corrente se il periodo comincia adesso, altrimenti None"""
    a0 = adesso or oo[0]["t"] - ORA * 24
    R = [r for r in gruppi(oo, lambda o: o["pio"] >= S["pioggia_presente"], 3) if sum(o["pio"] for o in oo[r[0]:r[1]]) >= .3]
    fine = oo[-1]["t"] + ORA
    if not R:
        giorno = [o for o in oo if not o["notte"]]
        if len(giorno) >= 6:
            m = lambda q: sum(o["nub"] for o in q) / len(q)
            d, k = max((abs(m(giorno[:k]) - m(giorno[k:])), k) for k in range(2, len(giorno) - 1))
            if d >= 45:
                h = giorno[k]["t"].hour
                if m(giorno[:k]) < m(giorno[k:]):
                    return f"{cielo(giorno[:k])} fino {_ora('a', h)}, poi si copre"
                return f"nuvole fino {_ora('a', h)}, poi esce il sole"
        q = giorno if len(giorno) >= 3 else oo
        c = cielo(q)
        if c == "cielo coperto":
            return "cielo coperto, ma senza pioggia"
        return c + (" tutto il giorno" if intero and c == "sole" else "")
    pezzi = [oo[a:b] for a, b in R]
    peggio = max(pezzi, key=lambda p: (max(o["tmp"] for o in p) >= 2, sum(o["pio"] for o in p)))
    tp = tipo_pioggia(peggio)
    a, b = R[0][0], R[-1][1]
    ta, tb = oo[a]["t"], oo[b - 1]["t"] + ORA
    if tp == "qualche goccia":
        prima = [o for o in oo if not o["notte"]] or oo
        return f"{cielo(prima)}, qualche goccia possibile {_ora('verso', peggio[0]['t'].hour)}"
    riprese = " a più riprese" if len(R) > 1 else ""
    if a <= (0 if adesso else 1):
        if tb >= fine - ORA:
            return tp + riprese + (" fino al mattino" if fine.hour in (5, 6, 7) else " per tutto il giorno" if len(oo) > 10 else " fino a notte" if oo[-1]["notte"] else " per il resto della giornata")
        dopo = [o for o in oo[b:] if not o["notte"]]
        return f"{tp}{riprese} {fino(tb, rif)}, poi " + ("torna il sole" if len(dopo) >= 2 and sum(o["nub"] for o in dopo) / len(dopo) < 45 else "asciutto")
    prima = [o for o in oo[:a] if not o["notte"]] if sum(not o["notte"] for o in oo[:a]) >= 2 else oo[:a]
    coda = (" fino al mattino" if fine.hour in (5, 6, 7) else " fino a notte") if tb >= fine - ORA else f" {fino(tb, rif)}"
    if tb - ta <= ORA:
        return f"{cielo(prima)}, {tp} {_ora('verso', ta.hour)}"
    return f"{cielo(prima)} fino {_ora('a', ta.hour)}, poi {tp}{riprese}{coda}"


def frase_vento(oo, adesso, rif):
    wm, gm = max(o["w"] for o in oo), max(o["g"] for o in oo)
    if wm < 12 and gm < 25:
        return "vento debole"
    forti = [o for o in oo if o["w"] >= .7 * wm]
    nome = vento_nome(media_dir(forti))
    n = len(oo)
    if n >= 9:
        A, B = oo[:n // 3], oo[-(n // 3):]
        da, db = media_dir(A), media_dir(B)
        if scarto(da, db) >= 67 and min(sum(o["w"] for o in q) / len(q) for q in (A, B)) >= 9:
            k = next((o for o in oo if scarto(o["dir"], db) < 45 and scarto(o["dir"], da) > 30), oo[n // 2])
            base = f"{con_forza(vento_nome(da), max(o['w'] for o in A))}, {_ora('verso', k['t'].hour)} gira a {vento_nome(db)}"
            return base + (f": raffiche fino a {cinque(gm)} km/h" if gm >= 45 else "")
    base = con_forza(nome, wm)
    if gm < 45:
        return base
    r = gruppi(oo, lambda o: o["g"] >= max(40, .8 * gm), 2)
    a, b = max(r, key=lambda q: q[1] - q[0])
    ta, tb = oo[a]["t"], oo[b - 1]["t"] + ORA
    if a <= 0 or b - a >= .75 * n:
        if tb < oo[-1]["t"] and b - a < .75 * n:
            return f"{base}, raffiche a {cinque(gm)} km/h {fino(tb, rif)}"
        return f"{base}, raffiche fino a {cinque(gm)} km/h"
    return f"{base}: {_ora('da', ta.hour)} raffiche a {cinque(gm)} km/h"


def frase(ore, i0, rif_domani):
    """La frase del giorno. rif_domani = e' gia' sera: stanotte in breve e poi domani."""
    adesso = ore[i0]["t"]
    oggi = adesso.date()

    def periodo(da, a):
        return [o for o in ore if da <= o["t"] < a]
    mezzanotte = dt.datetime.combine(oggi + dt.timedelta(days=1), dt.time(), adesso.tzinfo)

    def coda(oo):
        mx, mn = max(o["T"] for o in oo), min(o["T"] for o in oo)
        return f" Caldo: fino a {num(mx)}°." if mx >= 33 else f" Freddo: si scende a {num(mn)}°." if round(mn) <= 1 else ""
    if not rif_domani:
        oo = periodo(adesso, mezzanotte)
        f = f"{maiusc(frase_cielo(oo, adesso, oggi, len(oo) >= 12))}. {maiusc(frase_vento(oo, adesso, oggi))}."
        n = periodo(mezzanotte, mezzanotte + dt.timedelta(hours=9))
        mn = min((o["T"] for o in n), default=9)
        if adesso.hour >= 12 and round(mn) <= 1 and mn < min(o["T"] for o in oo):
            return f + f" Notte fredda: si scende a {num(mn)}°."
        return f + coda(oo)
    n = periodo(adesso, mezzanotte + dt.timedelta(hours=6))
    d = periodo(mezzanotte + dt.timedelta(hours=6), mezzanotte + dt.timedelta(hours=24))
    f = ("Stanotte " + frase_cielo(n, adesso, oggi, False)).replace("Stanotte cielo sereno", "Notte serena").replace("Stanotte cielo coperto, ma senza pioggia", "Notte nuvolosa e asciutta")
    gn = max(o["g"] for o in n)
    if gn >= 45:
        f += f", raffiche fino a {cinque(gn)} km/h"
    dom = oggi + dt.timedelta(days=1)
    return f"{f}. Domani {frase_cielo(d, None, dom, True)}. {maiusc(frase_vento(d, None, dom))}.{coda(d)}"


# ------------------------------------------------------------------ da sapere
def avvisi(ore, i0, mare=None, quota=0, finestra=24):
    """[{liv 1-3, t, d, chi, k}] delle prossime 24 ore, la piu' seria in alto. Sono stime nostre: mai la parola 'allerta'."""
    oo = ore[i0:i0 + finestra]
    adesso = oo[0]["t"]
    def q(a, b):
        if b >= len(oo) - 1 and len(oo) > 12:      # arriva alla fine della finestra: non si sa ancora quando smette
            return "per tutta la giornata" if a <= 1 else giorno_di(oo[a]["t"], adesso.date()) + _ora("da", oo[a]["t"].hour) + " in poi"
        return quando(oo[a]["t"], oo[b - 1]["t"] + ORA, adesso)
    fuori = []

    def metti(liv, k, t, d, *chi):
        fuori.append(dict(liv=liv, k=k, t=t, d=d, chi=list(chi)))
    lungo = lambda r: max(r, key=lambda p: p[1] - p[0])
    # vento
    gm = max(o["g"] for o in oo)
    l = livello(gm, S["raffica"])
    if l:
        a, b = lungo(gruppi(oo, lambda o: o["g"] >= S["raffica"][0] - 3, 3))
        pk = max(oo[a:b], key=lambda o: o["g"])
        metti(l, "vento", ["Raffiche forti ", "Raffiche molto forti ", "Vento pericoloso "][l - 1] + q(a, b),
              f"Fino a {cinque(gm)} km/h da {vento_nome(pk['dir'])}" + [", attenzione sui viadotti e agli oggetti sui balconi.", ": legare tende e vasi, evitare viadotti e moto.",
              ": meglio non mettersi in viaggio e stare lontani dagli alberi."][l - 1], "guida", "tutti")
    # pioggia e temporali
    p1 = max(o["pio"] for o in oo); tot = sum(o["pio"] for o in oo)
    lp = max(livello(p1, S["pioggia_1h"]), livello(tot, S["pioggia_24h"]))
    bagnate = gruppi(oo, lambda o: o["pio"] >= S["pioggia_presente"], 3)
    lt = max(o["tmp"] for o in oo)
    if lt:
        a, b = lungo(gruppi(oo, lambda o: o["tmp"] >= 1, 3))
        d = f"Circa {num(tot)} mm di pioggia in tutto" if tot >= 1 else "Poca pioggia, ma con qualche tuono"
        d += {1: ".", 2: ", anche con colpi di vento.", 3: ". Grandine non esclusa, colpi di vento."}[lt]
        metti(max(lt, lp), "temporali", {1: "Temporali possibili ", 2: "Temporali probabili ", 3: "Temporali forti "}[lt] + q(a, b), d, "tutti", "naviga" if mare else "coltiva")
    if lp and not lt or lp > lt:
        forti = gruppi(oo, lambda o: o["pio"] >= max(2, .3 * p1), 3) or bagnate
        a, b = lungo(forti)
        neve = oo[a]["neve"]
        metti(lp, "pioggia", ["Pioggia forte ", "Pioggia molto forte ", "Pioggia eccezionale "][lp - 1] + q(a, b),
              f"Circa {num(tot)} mm in 24 ore, fino a {num(p1)} mm in un’ora." + (" Attenzione a sottopassi e torrenti." if lp > 1 else ""), "tutti", "guida")
    # neve, ghiaccio, nebbia
    nv = [o for o in oo if o["neve"]]
    if sum(o["pio"] for o in nv) >= .5:
        a, b = lungo(gruppi(oo, lambda o: o["neve"], 3)); cm = sum(o["pio"] for o in nv)
        metti(1 + (cm >= 5) + (cm >= 15), "neve", "Neve possibile " + q(a, b), f"Circa {max(1, round(cm))} cm, se resta sotto lo zero. Catene a bordo.", "guida", "tutti")
    ghi = [i for i, o in enumerate(oo) if min(o["tg"], o["T"]) <= S["ghiaccio_strada"] and any(x["pio"] >= .1 for x in ore[max(0, i0 + i - 8):i0 + i + 1])]
    if ghi and not nv:
        metti(2, "ghiaccio", "Ghiaccio possibile sulle strade " + quando(oo[ghi[0]]["t"], oo[ghi[-1]]["t"] + ORA, adesso), "Asfalto bagnato e temperatura vicina a zero: attenzione a curve e ponti.", "guida")
    ne = gruppi(oo, lambda o: o["ur"] >= S["nebbia"]["ur"] and o["w"] < S["nebbia"]["vento"] and o["pio"] < .1 and o["notte"], 2)
    if ne and lungo(ne)[1] - lungo(ne)[0] >= 3:
        metti(1, "nebbia", "Foschia o nebbia possibile " + q(*lungo(ne)), "Aria ferma e molto umida: visibilità ridotta nelle valli.", "guida")
    # caldo
    pm = max(o["P"] for o in oo); l = livello(pm, S["caldo_percepito"])
    if l:
        a, b = lungo(gruppi(oo, lambda o: o["P"] >= S["caldo_percepito"][0] - 1, 2))
        metti(l, "caldo", ["Caldo intenso ", "Caldo molto forte ", "Caldo pericoloso "][l - 1] + q(a, b), f"Percepiti fino a {num(pm)}°. Bere spesso, evitare il sole nelle ore centrali.", "tutti")
    sc = gruppi(oo, lambda o: o["T"] >= S["scirocco_secco"]["T"] and o["ur"] <= S["scirocco_secco"]["ur"] and o["w"] >= S["scirocco_secco"]["vento"], 2)
    if sc:
        a, b = lungo(sc)
        metti(2, "secco", f"{maiusc(vento_nome(media_dir(oo[a:b])))} caldo e secco " + q(a, b), f"Umidità fino al {num(min(o['ur'] for o in oo[a:b]))} %: le piante perdono molta acqua. Non accendere fuochi; per il rischio incendi vale il bollettino regionale.", "coltiva", "tutti")
    # freddo
    mn = min(range(len(oo)), key=lambda i: oo[i]["T"]); T = oo[mn]["T"]; tt = oo[mn]["t"]
    alba = "all’alba" if 4 <= tt.hour <= 8 else _ora("verso", tt.hour)
    alba = (giorno_di(tt, adesso.date()) if tt.hour > 8 or tt.date() == adesso.date() else "domani ") + alba
    if T <= S["gelo"][0]:
        metti(2 + (T <= S["gelo"][1]), "gelo", ("Gelata " if T > S["gelo"][1] else "Gelata forte ") + alba, f"Minima di {num(T)}°. Coprire le piante delicate e proteggere i tubi all’aperto.", "coltiva", "tutti")
    elif T <= S["brina"]["T"] and oo[mn]["w"] < S["brina"]["vento"] and oo[mn]["nub"] < S["brina"]["nuvole"]:
        metti(1, "brina", "Possibile brina " + alba, f"Minima di {num(T)}° con aria ferma e cielo sereno: nei fondovalle fa più freddo.", "coltiva")
    # mare
    if mare:
        m = range(i0, min(i0 + finestra, len(ore)))
        hs = max(mare["hs"][i] for i in m); l = livello(hs, S["onda"])
        if l:
            a, b = lungo(gruppi([mare["hs"][i] for i in m], lambda h: h >= .85 * S["onda"][0], 3))
            metti(l, "onda", maiusc(stato_mare(hs)) + " " + q(a, b), f"Onda al largo fino a {num(hs, 1)} m.", "naviga")
        gn = [mare["g"][i] / 1.852 for i in m]; l = livello(max(gn), S["raffica_mare_nodi"])
        if l:
            a, b = lungo(gruppi(gn, lambda g: g >= S["raffica_mare_nodi"][0] - 1, 3))
            k = max(range(len(gn)), key=lambda i: gn[i])
            metti(l, "raffica_mare", f"In mare raffiche a {num(max(gn))} nodi " + q(a, b), f"Da {vento_nome(mare['wd'][i0 + k])}. " + ["Attenzione con le barche piccole.", "Meglio restare in porto.", "Restare in porto."][l - 1], "naviga")
        sv = S["salto_vento"]
        for i in list(m)[:-1]:
            if min(mare["w"][i], mare["w"][i + 1]) >= sv["nodi"] * 1.852 and scarto(mare["wd"][i], mare["wd"][i + 1]) >= sv["gradi"]:
                t = ore[i]["t"] + ORA
                metti(1, "salto", f"Salto di vento {giorno_di(t, adesso.date())}{_ora('verso', t.hour)}", f"Da {vento_nome(mare['wd'][i])} a {vento_nome(mare['wd'][i + 1])} in un’ora.", "naviga")
                break
    # animali
    h = max(thi(o["T"], o["ur"]) for o in oo); l = livello(h, S["animali_thi"])
    if l:
        metti(l, "bestiame", "Caldo pesante per gli animali", f"Indice di disagio {num(h)}: ombra, acqua fresca e niente spostamenti nelle ore calde.", "alleva")
    ordine = ["temporali", "vento", "pioggia", "neve", "gelo", "ghiaccio", "caldo", "onda", "raffica_mare", "secco", "bestiame", "salto", "brina", "nebbia"]
    return sorted(fuori, key=lambda x: (-x["liv"], ordine.index(x["k"])))


def stato_mare(h):
    return "mare " + ("quasi calmo" if h < .1 else "poco mosso" if h < .5 else "mosso" if h < 1.25 else "molto mosso" if h < 2.5 else "agitato" if h < 4 else "molto agitato" if h < 6 else "grosso")


# ------------------------------------------------------------------ oggi, per te
def _finestra(oo, buona, minimo):
    g = [r for r in gruppi(oo, buona, 1) if r[1] - r[0] >= minimo]
    return max(g, key=lambda r: r[1] - r[0]) if g else None


def attivita(ore, i0, rif, mare=None, av=None):
    """[{k, v, e}] per il giorno rif (oggi, o domani se e' gia' sera)"""
    adesso = ore[i0]["t"]
    idx = [i for i in range(i0, len(ore)) if ore[i]["t"].date() == rif and ore[i]["t"].hour >= 6]
    if not idx:
        return []
    oo = [ore[i] for i in idx]
    dom = rif != adesso.date()
    ora0 = adesso if not dom else oo[0]["t"] - ORA    # "adesso" per le parole del periodo: domani nessuna ora e' adesso
    q = lambda a, b: quando(oo[a]["t"], oo[b - 1]["t"] + ORA, ora0, rif)
    r = []
    metti = lambda k, v, e: r.append(dict(k=k, v=v, e=e))
    giorno = [o for o in oo if not o["notte"]] or oo[:1]
    pioggia = lambda o: o["pio"] >= S["pioggia_presente"]

    # panni
    def prova(p):
        t, _ = panni.simula(ore, partenza=p)
        return t, panni.prima_pioggia(ore, p)

    def esito(p, dire):
        t, tp = prova(p)
        rit = None if tp is None else ore[p + tp]["t"]
        if t is None or tp is not None and t > tp:
            return None
        t1 = max(1, math.ceil(t))
        q1 = "in un’ora" if t1 == 1 else f"all’ombra in {t1} ore"
        vento = " Molle ben strette: c’è vento." if max(o["g"] for o in ore[p:p + t1]) >= 50 else ""
        if tp is not None and tp - t < max(2, .25 * tp) and tp <= 30:
            return f"{dire}, ma ritira entro {_ora('a', rit.hour).replace('alle ', 'le ').replace('all’una', 'l’una').replace('a mezz', 'mezz')}: poi piove.{vento}", ATT
        if t1 > 14:
            return ("Asciugano a fatica: serve più di un giorno." if t1 > 26 else "Asciugano piano: serve circa un giorno.") + vento, ATT
        return f"{dire}: asciutti {q1}.{vento}", OK if not vento else ATT
    presto = not dom and ore[i0]["notte"] and ore[i0]["t"].hour < 9
    p = i0 if not dom and not presto else next(i for i in idx if ore[i]["t"].hour >= 8)
    dire = "Stendi domani mattina" if dom else "Stendi stamattina alle 8" if presto else "Stendi adesso"
    e = esito(p, dire)
    if ore[p]["pio"] >= S["pioggia_presente"]:
        e = None
    if e:
        metti("Panni", *e)
    else:
        piove = prova(p)[1]
        perche = "sta piovendo" if piove == 0 and p == i0 else "piove" if piove == 0 else f"piove {giorno_di(ore[p + piove]['t'], rif)}{_ora('da', ore[p + piove]['t'].hour)}" if piove is not None and piove < 24 else "l’aria è troppo umida"
        dopo = None
        for j in range(p + 1, min(p + 60, len(ore) - 24)):
            if ore[j]["t"].hour in (8, 10, 12, 14) and not pioggia(ore[j]):
                t, tp = prova(j)
                if t is not None and t <= 14 and (tp is None or tp - t >= 2):
                    dopo = j; break
        coda = f" Meglio {'oggi' if ore[dopo]['t'].date() == adesso.date() else 'domani' if (ore[dopo]['t'].date() - adesso.date()).days == 1 else giorno_di(ore[dopo]['t'], adesso.date() - dt.timedelta(days=5)).strip()} {_ora('da', ore[dopo]['t'].hour)}." if dopo else ""
        metti("Panni", f"{'Domani no' if dom else 'Stamattina no' if presto else 'Non ora'}: {perche}.{coda}", NO)

    # mare
    if mare:
        ii = [i for i in idx if 8 <= ore[i]["t"].hour <= 19 and not ore[i]["notte"]] or idx[:1]
        hs, gm = max(mare["hs"][i] for i in ii), max(mare["g"][i] for i in ii)
        ac = mare["acqua"]; piove = sum(ore[i]["pio"] for i in ii) >= 1
        v = f"{maiusc(stato_mare(hs))}, onda di {num(hs, 1)} m. Acqua a {num(ac)}°"
        if hs >= S["onda"][0]:
            metti("Mare e spiaggia", v + ".", NO)
        elif piove or gm >= 40:
            metti("Mare e spiaggia", v + (", ma piove." if piove else ", ma c’è troppo vento."), NO if piove and gm >= 40 else ATT)
        elif ac < 19 or hs >= .5 or gm >= 28:
            metti("Mare e spiaggia", v + (": bagno per pochi." if ac < 19 else "."), ATT)
        else:
            metti("Mare e spiaggia", v + ": giornata da mare.", OK)
        # barca
        buona = lambda i: mare["g"][i] / 1.852 < 18 and mare["hs"][i] < 1 and ore[i]["tmp"] < 1
        g = _finestra([dict(b=buona(i)) for i in idx], lambda o: o["b"], 4)
        gn, hm = max(mare["g"][i] for i in idx) / 1.852, max(mare["hs"][i] for i in idx)
        if g and g[1] - g[0] >= len(idx) - 1:
            metti("Barca e pesca", f"Si può uscire: raffiche fino a {num(gn)} nodi, onda sotto {num(max(hm, .1) + .05, 1)} m.", OK)
        elif g and gn < S["raffica_mare_nodi"][2 if g[0] == 0 else 1]:      # dopo una burrasca il mare resta brutto: niente "finestra" di sera
            fuori = [i for n, i in enumerate(idx) if not g[0] <= n < g[1]]
            g2, h2 = max(mare["g"][i] for i in fuori) / 1.852, max(mare["hs"][i] for i in fuori)
            metti("Barca e pesca", f"Finestra buona {q(*g)}; fuori da lì " + (f"raffiche a {num(g2)} nodi." if g2 >= 18 else f"onda di {num(h2, 1)} m." if h2 >= 1 else "temporali possibili."), ATT)
        else:
            k = next(i for i in idx if mare["g"][i] / 1.852 >= .9 * gn)
            da = "" if ore[k]["t"] <= ora0 or gn < 18 else _ora("da", ore[k]["t"].hour) + " "
            metti("Barca e pesca", f"Meglio restare in porto: {da}" + (f"raffiche a {num(gn)} nodi" if gn >= 18 else "mare formato") + f", onda di {num(hm, 1)} m.", NO)

    # campagna
    tr = S["trattamenti"]
    asciutto = lambda i: all(not pioggia(o) for o in ore[i:i + tr["ore_asciutte"]]) and not any(o["pio"] >= .1 for o in ore[max(0, i - 3):i])
    adatta = lambda i: ore[i]["w"] < tr["vento"] and ore[i]["g"] < 2.2 * tr["vento"] and asciutto(i) and 4 < ore[i]["T"] < tr["T_max"] and ore[i]["ur"] <= tr["ur_max"]
    ii = [i for i in idx if not ore[i]["notte"]] or idx[:1]
    g = _finestra([dict(b=adatta(i)) for i in ii], lambda o: o["b"], 2)
    gelo = next((a for a in av or [] if a["k"] in ("gelo", "brina")), None)
    if g:
        metti("Campagna", f"Trattamenti possibili {q(*g)}." + (f" {gelo['t']}." if gelo else ""), ATT if gelo else OK)
    else:
        cose = {"vento": sum(ore[i]["w"] >= tr["vento"] or ore[i]["g"] >= 2.2 * tr["vento"] for i in ii), "pioggia": sum(not asciutto(i) for i in ii),
                "troppo caldo": sum(ore[i]["T"] >= tr["T_max"] for i in ii), "foglie bagnate": sum(ore[i]["ur"] > tr["ur_max"] for i in ii), "freddo": sum(ore[i]["T"] <= 4 for i in ii)}
        cause = [k for k, v in cose.items() if v > .35 * len(ii)] or [max(cose, key=cose.get)]
        metti("Campagna", f"{'Domani niente' if dom else 'Niente'} trattamenti: {lista(cause)}." + (f" {gelo['t']}." if gelo else ""), NO if "pioggia" in cause or gelo and gelo["liv"] > 1 else ATT)

    # animali
    h, fr = max(thi(o["T"], o["ur"]) for o in oo), min(o["P"] for o in oo)
    bagnato = [o for o in oo if o["pio"] >= S["animali_freddo"]["pioggia"] and o["P"] <= 6]
    l = livello(h, S["animali_thi"])
    if l:
        metti("Animali", ["Caldo: ombra e acqua a disposizione.", "Molto caldo: spostarli solo al mattino presto.", "Caldo pericoloso: ombra, acqua, niente spostamenti."][l - 1], ATT if l == 1 else NO)
    elif len(bagnato) >= 2:
        metti("Animali", "Freddo, pioggia e vento insieme: serve un riparo, soprattutto per i piccoli.", ATT)
    elif fr <= S["animali_freddo"]["percepita"]:
        metti("Animali", f"Freddo pungente, percepiti {num(fr)}°: riparo per i piccoli.", ATT)
    else:
        metti("Animali", "Nessun problema al pascolo." + (" Riparo dal vento." if max(o["g"] for o in oo) >= 50 else ""), OK)

    # strada
    cose = {a["k"]: a for a in av or []}
    fatti = [(max(oo, key=lambda o: o["g"])["g"], "vento di traverso", lambda o: o["g"] >= 50), (max(o["pio"] for o in oo) * 10, "pioggia forte", lambda o: o["pio"] >= 5)]
    vv = [(n, gruppi(oo, c, 3)) for x, n, c in fatti if any(c(o) for o in oo)]
    if "neve" in cose or "ghiaccio" in cose:
        k = cose.get("neve") or cose["ghiaccio"]
        metti("Strada", f"{k['t']}: catene a bordo, prudenza.", NO if k["liv"] > 2 else ATT)
    elif vv:
        a, b = min(x[0][0] for _, x in vv), max(x[-1][1] for _, x in vv)
        grave = max(o["g"] for o in oo) >= S["raffica"][2] or max(o["pio"] for o in oo) >= S["pioggia_1h"][1]
        metti("Strada", f"Attenzione {q(a, b)}: {lista([n for n, _ in vv])}.", NO if grave else ATT)
    elif "nebbia" in cose:
        metti("Strada", cose["nebbia"]["t"] + ".", ATT)
    elif any(pioggia(o) for o in oo):
        metti("Strada", "Asfalto bagnato, per il resto nessun problema.", OK)
    else:
        metti("Strada", "Nessun problema.", OK)

    # all'aperto
    ii = [o for o in oo if 7 <= o["t"].hour <= 20]
    if ii:
        buona = lambda o: o["pio"] < S["pioggia_presente"] and o["tmp"] < 2 and o["g"] < 50 and 2 <= o["P"] <= 33
        g = _finestra(ii, buona, 2)
        q2 = lambda a, b: quando(ii[a]["t"], ii[b - 1]["t"] + ORA, ora0, rif)
        if g and g[1] - g[0] >= len(ii) - 1:
            metti("All’aperto", "Giornata buona per camminare, correre, pedalare." if len(ii) > 4 else "Si sta bene fuori.", OK)
        elif g:
            fu = [o for n, o in enumerate(ii) if not g[0] <= n < g[1]]
            perche = "piove" if any(pioggia(o) for o in fu) else "troppo vento" if any(o["g"] >= 50 for o in fu) else "troppo caldo" if any(o["P"] > 33 for o in fu) else "fa freddo"
            metti("All’aperto", f"Meglio {q2(*g)}: {'poi' if g[0] == 0 else 'nelle altre ore'} {perche}.", ATT)
        else:
            perche = "pioggia" if any(pioggia(o) for o in ii) else "vento forte" if any(o["g"] >= 50 for o in ii) else "troppo caldo" if any(o["P"] > 33 for o in ii) else "freddo"
            metti("All’aperto", f"Meglio al riparo: {perche}.", NO)
    return r


# ------------------------------------------------------------------ giorni
def icona_giorno(oo):
    g = [o for o in oo if 7 <= o["t"].hour <= 20] or oo
    tot = sum(o["pio"] for o in g)
    if sum(o["pio"] for o in g if o["neve"]) >= 1:
        return "snow"
    if tot >= 1:
        return "storm" if max(o["tmp"] for o in g) >= 2 else "rain" if tot >= 3 or sum(o["pio"] >= .2 for o in g) >= 4 else "partr"
    n = [o["nub"] for o in g if not o["notte"]] or [o["nub"] for o in g]
    n = sum(n) / len(n)
    return "sun" if n < 25 else "part" if n < 75 else "cloud"


def giorni(ore):
    r = {}
    for o in ore:
        r.setdefault(o["t"].date(), []).append(o)
    return [dict(d=d, ic=icona_giorno(oo), max=max(o["T"] for o in oo), min=min(o["T"] for o in oo), mm=sum(o["pio"] for o in oo), g=max(o["g"] for o in oo),
                 w=con_forza(vento_nome(media_dir([o for o in oo if o["w"] >= .7 * max(x["w"] for x in oo)])), max(o["w"] for o in oo))) for d, oo in r.items() if len(oo) >= 12]
