"""Le pagine «Paesi» del sito Phoenician Forecast, gia' scritte in HTML.     python3 sicilia/pagine.py CARTELLA_DATI EXTRA.npz USCITA
Passo 1 (prova): tutti i comuni, e le frazioni solo dei quattro posti di prova. Testi: regole.py. Vestito: pagina/stile.css."""
import collections
import datetime as dt
import hashlib
import html
import json
import math
import os
import shutil
import sys
import time

import numpy as np

import bollettino
import carta
from aree import A as AR
import regole as R
import serie as sr

QUI = os.path.dirname(os.path.abspath(__file__))
PROVA = AR["prova"]
SITO = "Phoenician Forecast"
GG = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
MODELLI = {"ph1": "Phoenician 1 km", "icon": "ICON-2I, 2 km", "ec": "ECMWF, 9 km"}
CHI = {"guida": "per chi guida", "tutti": "per tutti", "naviga": "per chi naviga", "coltiva": "per chi coltiva", "alleva": "per chi alleva"}
DETTO = {"sun": "Sole", "part": "Sole e nuvole", "partr": "Nuvole e qualche pioggia", "cloud": "Coperto", "rain": "Pioggia", "moon": "Sereno", "moonc": "Qualche nuvola", "storm": "Temporale", "snow": "Neve", "fog": "Foschia"}
NUV = 'fill="#fff" stroke="#51606E" stroke-width="1.5" stroke-linejoin="round"'
GOCCE = '<path d="M9 17.5l-1 3M13 17.5l-1 3M17 17.5l-1 3" stroke="#2F6FB0" stroke-width="1.8" stroke-linecap="round"/>'
SU = 'M7 15h10.2a3.6 3.6 0 0 0 .5-7.2 5 5 0 0 0-9.5 1.3A3 3 0 0 0 7 15z'
SOLE_P = '<circle cx="8.5" cy="8.5" r="3.6" fill="#E9B44C" stroke="#B7791F" stroke-width="1.3"/>'
LUNA = '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z" fill="#E8E4F0" stroke="#51606E" stroke-width="1.5" stroke-linejoin="round"/>'
SIMBOLI = {
    "sun": '<circle cx="12" cy="12" r="4.4" fill="#E9B44C" stroke="#B7791F" stroke-width="1.4"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" stroke="#B7791F" stroke-width="1.6" stroke-linecap="round" fill="none"/>',
    "part": SOLE_P + f'<path d="M8 19.5h9.2a3.6 3.6 0 0 0 .5-7.2 5 5 0 0 0-9.5 1.3A3 3 0 0 0 8 19.5z" {NUV}/>',
    "partr": SOLE_P + f'<path d="M8 17h9.2a3.6 3.6 0 0 0 .5-7.2 5 5 0 0 0-9.5 1.3A3 3 0 0 0 8 17z" {NUV}/><path d="M11 19l-.8 2.4M15 19l-.8 2.4" stroke="#2F6FB0" stroke-width="1.8" stroke-linecap="round"/>',
    "cloud": f'<path d="M7 18h10.2a3.6 3.6 0 0 0 .5-7.2 5 5 0 0 0-9.5 1.3A3 3 0 0 0 7 18z" {NUV}/>',
    "rain": f'<path d="{SU}" {NUV}/>{GOCCE}',
    "storm": f'<path d="{SU}" {NUV}/><path d="M13 13l-3 5h3l-1.2 4 4-5.6h-3L14.5 13z" fill="#E9B44C" stroke="#B7791F" stroke-width="1" stroke-linejoin="round"/>',
    "snow": f'<path d="{SU}" {NUV}/><g fill="#7FA9CF"><circle cx="8.5" cy="18.5" r="1.2"/><circle cx="12.5" cy="20.5" r="1.2"/><circle cx="16.5" cy="18.5" r="1.2"/></g>',
    "fog": f'<path d="M7 13h10.2a3.6 3.6 0 0 0 .5-7.2 5 5 0 0 0-9.5 1.3A3 3 0 0 0 7 13z" {NUV}/><path d="M4 16.5h16M6 20h12" stroke="#8A97A3" stroke-width="1.7" stroke-linecap="round"/>',
    "moon": LUNA, "moonc": f'<g transform="translate(-2.5 -2.5) scale(.82)">{LUNA}</g><path d="M9 20h8.4a3.3 3.3 0 0 0 .4-6.6 4.6 4.6 0 0 0-8.7 1.2A2.75 2.75 0 0 0 9 20z" {NUV}/>',
    "arrow": '<path d="M12 4v14M12 18l-4.5-5M12 18l4.5-5" stroke="#1F2D3A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'}
SPRITE = '<svg aria-hidden="true" style="position:absolute;width:0;height:0">' + "".join(f'<symbol id="i-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in SIMBOLI.items()) + "</svg>"
LENTE = '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1F2D3A" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>'
TRIANGOLO = '<svg aria-hidden="true" class="i" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M12 3.5L2.8 19.5h18.4z"/><path d="M12 10v4.5M12 17.2v.3"/></svg>'
LEGENDA = '<div><div class="s3" style="margin-bottom:4px">Colori e frecce: il vento</div><div class="leg" aria-hidden="true">' + "".join(f'<i style="background:rgb({",".join(str(round(x * .8 + 51)) for x in c)})"></i>' for _, c in carta.FASCE[:12]) + '</div><div class="legn"><span>0</span><span>11</span><span>22</span><span>33</span><span>52 km/h</span></div></div>'
ORE_P = 12   # la pioggia sulla carta della pagina iniziale: quella delle prossime 12 ore (un'ora sola sarebbe quasi sempre vuota)
_leg = lambda t, ff, nn: f'<div><div class="s3" style="margin-bottom:4px">{t}</div><div class="leg" aria-hidden="true">' + "".join(f'<i style="background:rgb({",".join(str(round(x * .8 + 51)) for x in c)})"></i>' for c in ff) + '</div><div class="legn">' + "".join(f"<span>{n}</span>" for n in nn) + "</div></div>"
LEG_T = _leg("Temperatura adesso", [c for _, c in carta.GRADI[2:15]], ("sotto 0", "9", "18", "27", "oltre 33 °C"))
LEG_P = _leg(f"Pioggia nelle prossime {ORE_P} ore", [c for _, c in carta.MM[1:]], ("0,5", "2", "5", "10", "20", "40 mm"))
e = html.escape
num = R.num
ico = lambda k, w, t="": f'<svg class="i" width="{w}" height="{w}"' + (f' role="img" aria-label="{t}"' if t else ' aria-hidden="true"') + f'><use href="#i-{k}"/></svg>'
tinta = lambda w: "v0" if w < 20 else "v1" if w < 39 else "v2" if w < 62 else "v3"
VER = {}


def testata(titolo, descr, r, casa=False):
    cerca = f'<div class="cerca" role="search"><label for="cerca" class="{"s2" if casa else "vh"}">Cerca il tuo comune o la tua frazione</label><div class="campo">{LENTE}<input id="cerca" type="search" autocomplete="off" placeholder="{"Per esempio: " + AR["esempio"] if casa else "Cerca un comune o una frazione"}"></div><div id="trova" class="trova" hidden></div></div>'
    nav = f'<nav aria-label="Sito"><a href="{r}carta/">Carta</a><a class="largo" href="{r}come-funziona/">Come funziona</a></nav>'
    return f'''<!doctype html>
<html lang="it" data-r="{r}" data-area="{carta.SITI[AR["carta"]]["memoria"]}" data-fuori="{AR["fuori"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titolo)}</title>
<meta name="description" content="{e(descr)}">
<meta property="og:title" content="{e(titolo)}"><meta property="og:description" content="{e(descr)}"><meta property="og:locale" content="it_IT">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#FBF8F1">
<link rel="stylesheet" href="{r}stile.css?{VER["stile.css"]}">
</head>
<body{' class="home"' if casa else ""}>
<a class="salta" href="#c">Vai alla previsione</a>
{SPRITE}
<header class="t"><a class="nome" href="{r}../forecast/">{SITO}</a>{nav}{"" if casa else cerca}</header>''', cerca


def piede(r):
    return f'''<footer><b>Non è un servizio ufficiale.</b> Phoenician è un modello sperimentale: per le allerte vale solo la <a href="{bollettino.UFFICIALE}">Protezione Civile</a>.<br>
Dati: {MODELLI["ph1"]} da ECMWF · ICON-2I, Agenzia ItaliaMeteo e Arpae · ECMWF dati aperti · Dipartimento della Protezione Civile · ISTAT e GeoNames · Copernicus DEM.<br>Per chi va in mare: <a href="{r}../mare/{"sicilia" if AR["carta"] == "sicilia" else "mar-ligure"}/">vento e mare</a>. <a href="{r}come-funziona/">Come funziona</a> · <a href="{r}come-funziona/#fonti">Fonti e licenze</a></footer>
<script src="{r}sito.js?{VER["sito.js"]}" defer></script>
</body>
</html>
'''


def data_lunga(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


def ufficiale(b, zona, adesso):
    if not zona:
        return '<section class="uff"><div class="s3">In Corsica le allerte sono di Météo-France: <a href="https://vigilance.meteofrance.fr/">guarda quella ufficiale</a>.</div></section>'
    if not b:
        return '<section class="uff"><div class="s3">Il bollettino della Protezione Civile adesso non si legge: ' + f'<a href="{bollettino.UFFICIALE}">guarda quello ufficiale</a>.</div></section>'
    oggi, dom = adesso.date(), adesso.date() + dt.timedelta(days=1)
    A = [(q, bollettino.per_zone(b, [zona], g.isoformat())) for q, g in (("oggi", oggi), ("domani", dom))]
    em = dt.datetime.fromisoformat(b["emesso"])
    quando = f"bollettino del {em.day}/{em.month}, ore {em:%H:%M}"
    out = []
    for q, a in A:
        if a and a[0]:
            col = ["", "gialla", "arancione", "rossa"][a[0]]
            out.append(f'<div class="b l{a[0]}">{TRIANGOLO}<div><b>Protezione Civile: allerta {col}</b> {"oggi fino a mezzanotte" if q == "oggi" else "domani"}, per {R.lista(a[1])}. <a href="{bollettino.UFFICIALE}">Leggi il bollettino</a></div></div>')
    if not out:
        if not A[0][1]:
            return f'<section class="uff"><div class="s3">Bollettino della Protezione Civile di oggi non ancora uscito. <a href="{bollettino.UFFICIALE}">Guarda</a></div></section>'
        return f'<section class="uff"><div class="s3">Protezione Civile: nessuna allerta {"oggi e domani" if A[1][1] else "oggi"} ({quando}). <a href="{bollettino.UFFICIALE}">Guarda</a></div></section>'
    return f'<section class="uff" aria-label="Allerta ufficiale">{"".join(out)}<div class="s3">{maiuscola(quando)}, zona {e(b["zone"][zona]["nome"])}</div></section>'


maiuscola = R.maiusc


def colonna(o, primo, oggi):
    h = o["t"].hour
    et = "adesso" if primo else f"{GG[o['t'].weekday()]} {o['t'].day}" if h == 0 else str(h)
    mm = o["pio"]
    barra = f'{num(mm, 0 if mm >= 9.5 else 1)}<i style="height:{max(2, min(14, round(3 * math.sqrt(mm) * 1.6)))}px"></i>' if mm >= .1 else ""
    ic = R.icona(o)
    return (f'<div class="o{" n" if o["notte"] else ""}{" g" if primo else ""}"><span>{et}</span>{ico(ic, 26, DETTO[ic])}<b>{num(o["T"])}°</b><div class="p">{barra}</div>'
            f'<svg class="i" aria-hidden="true" width="18" height="18" style="transform:rotate({round(o["dir"])}deg)"><use href="#i-arrow"/></svg><div class="v {tinta(o["w"])}">{num(o["w"])}</div></div>')


def tacche(a):
    chi = " · ".join(CHI[c] for c in a["chi"])
    return f'<div class="carta sa"><div class="ta t{a["liv"]}" role="img" aria-label="livello {a["liv"]} su 3"><i></i><i></i><i></i></div><div><b>{e(a["t"])}</b><div class="s2">{e(a["d"])}</div><div class="chi">{chi}</div></div></div>'


class Sito:
    def __init__(self, cart, extra, usc, ora=None):
        self.usc = usc
        self.s = s = sr.serie(cart, extra, ora)
        MODELLI["ph1"] = (json.load(open(os.path.join(cart, "indice.json")))["modelli"].get("ph1") or {}).get("nome") or MODELLI["ph1"]   # 1 km o 1,2 km: lo dicono i dati
        L = sr.luoghi()
        self.com, self.L = L["comuni"], s.luoghi
        self.adesso = s.adesso.replace(tzinfo=dt.timezone.utc).astimezone(sr.ROMA)
        self.i0 = next(k for k, t in enumerate(s.ore) if t <= self.adesso < t + R.ORA)
        self.sera = self.adesso.hour >= 18
        self.rif = self.adesso.date() + dt.timedelta(days=int(self.sera))
        self.pag = [i for i, l in enumerate(self.L) if l["capo"] or l.get("pg") or l["a"].split("/")[0] in PROVA]
        self.ha = set(self.pag)
        try:
            self.b = bollettino.leggi()
        except Exception as x:
            print("bollettino non letto:", x); self.b = None
        self.corsa = max(dt.datetime.strptime(c, "%Y%m%d_%H") for c in s.corse.values())
        la, lo = np.array([l["la"] for l in self.L]), np.array([l["lo"] for l in self.L])
        m0 = s.mezzanotte
        A = np.stack([sr.sole_v(la, lo, m0 + dt.timedelta(minutes=5 * k)) for k in range(288)]) > -.833
        self.alba, self.tram = A.argmax(0) * 5, 1435 - A[::-1].argmax(0) * 5
        self.la, self.lo = la, lo
        self.ore = {i: sr.ore_di(s, i) for i in self.pag}
        self.av = {i: R.avvisi(self.ore[i], self.i0, s.mare.get(i)) for i in self.pag}

    def scrivi(self, a, x):
        d = os.path.join(self.usc, a)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(x)

    def prov(self, l):
        c = self.com[l["c"]]
        return c[1] if l["capo"] else f"{c[0]}, {c[1]}" if c[0] != c[1] else c[0]

    # ---------------------------------------------------------------- pagina di un luogo
    def luogo(self, i):
        l, oo, av, i0 = self.L[i], self.ore[i], self.av[i], self.i0
        r = "../" * (l["a"].count("/") + 1)
        o = oo[i0]
        fr = R.frase(oo, i0, self.sera)
        att = R.attivita(oo, i0, self.rif, self.s.mare.get(i), av)
        ic = R.icona(o)
        vn = "Calma" if o["w"] < 3 else maiuscola(R.vento_nome(o["dir"]))
        mm = lambda m: f"{m // 60}:{m % 60:02d}"
        testa, cerca = testata(f"{l['n']}: meteo ora per ora · Phoenician Forecast", f"{l['n']}, {num(o['T'])}°. {fr}", r)
        m1, m2 = MODELLI[o["src"]], MODELLI["icon"]
        fonte = m1 if o["src"] != "ph1" or self.s.fonte_pioggia[i0][i] == "ph1" else f"{m1} per vento e temperatura, ICON-2I per pioggia e nuvole"
        sx = f'''<section class="adesso" id="c">
<div class="riga" style="align-items:flex-start"><div><h1>{e(l["n"])}</h1><div class="s2" style="margin-top:4px">{e(self.prov(l))} · {l["q"]} m sul mare · {data_lunga(self.adesso)}</div></div>
<button class="tondo" id="stella" data-n="{e(l["n"])}" data-a="{l["a"]}" aria-pressed="false" aria-label="Aggiungi ai tuoi posti"><svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#7B2D5B" stroke-width="2" stroke-linejoin="round"><path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8z"/></svg></button></div>
<div class="num"><span id="ic">{ico(ic, 72, DETTO[ic])}</span><b class="T" id="T">{num(o["T"])}°</b><div class="s2">Percepiti <b id="P">{num(o["P"])}°</b><br><span id="Vn">{vn}</span> <b id="V">{num(o["w"])} km/h</b><br>Raffiche <b id="G">{num(o["g"])} km/h</b></div></div>
<p class="frase">{e(fr)}</p>
<div class="s3">Aggiornato alle {self.adesso:%H:%M} · {fonte} · <a href="{r}come-funziona/">come nasce</a><br>Sole dalle {mm(self.alba[i])} alle {mm(self.tram[i])}</div>
</section>
{ufficiale(self.b, l["z"], self.adesso)}
<section class="ore"><div class="riga nota"><h2>Le prossime ore</h2><span class="s3">48 ore, scorri</span></div>
<div class="nastro" tabindex="0" role="group" aria-label="Previsione ora per ora">{"".join(colonna(x, k == 0, self.rif) for k, x in enumerate(oo[i0:i0 + 48]))}</div>
<div class="s3 nota">Pioggia in mm · vento in km/h, la freccia dice dove va</div></section>'''
        gi, cambio = "", False
        for g in R.giorni(oo):
            q = [x for x in oo if x["t"].date() == g["d"]]
            if not cambio and sum(x["src"] == "ec" for x in q) > 12:
                cambio = True; gi += '<div class="cam">Da qui in poi modello europeo ECMWF: meno dettaglio, più incertezza</div>'
            nome = "Oggi" if g["d"] == self.adesso.date() else f"{GG[g['d'].weekday()].capitalize()} {g['d'].day}"
            gi += (f'<div class="gi"><b>{nome}</b>{ico(g["ic"], 26, DETTO[g["ic"]])}<span><b>{num(g["max"])}°</b> <span class="s2">{num(g["min"])}°</span></span>'
                   f'<span class="r mm">{num(g["mm"], 0 if g["mm"] >= 1 else 1) + " mm" if g["mm"] >= .3 else ""}</span><span class="r"><span class="v {tinta(g["g"] * .75)}">{num(g["g"])}</span></span></div>')
        sx += f'<section class="giorni"><h2>I prossimi giorni</h2><div class="carta">{gi}</div><div class="s3">Massima e minima · pioggia · raffica più forte in km/h</div></section>'
        # vicini: prima le frazioni del comune (per popolazione), poi i comuni attorno
        d = np.hypot((self.la - l["la"]) * 111.2, (self.lo - l["lo"]) * 111.2 * math.cos(math.radians(l["la"])))
        fra = [k for k in self.pag if k != i and self.L[k]["c"] == l["c"]][:14]
        vic = [k for k in np.argsort(d) if k in self.ha and k != i and self.L[k]["capo"] and self.L[k]["c"] != l["c"]][:6]
        pil = lambda kk: '<div class="pillole">' + "".join(f'<a class="pi" href="{r}{self.L[k]["a"]}/">{e(self.L[k]["n"])} <span>{num(self.ore[k][i0]["T"])}°</span></a>' for k in kk) + "</div>"
        sx += '<section class="vicini">' + (f'<h2>{"Frazioni e quartieri" if l["capo"] else "Nello stesso comune"}</h2>{pil(fra)}' if fra else "") + f"<h2>Paesi vicini</h2>{pil(vic)}</section>"
        # colonna di destra
        sap = "".join(tacche(a) for a in av[:3]) or '<div class="carta sa"><div><b>Niente da segnalare</b><div class="s2">Nelle prossime 24 ore nessuna delle nostre soglie è superata.</div></div></div>'
        if len(av) > 3:
            sap += f'<details><summary>Altre {len(av) - 3}</summary><div style="padding:0 10px 10px;display:flex;flex-direction:column;gap:8px">{"".join(tacche(a) for a in av[3:])}</div></details>'
        dx = f'''<section class="sapere"><div class="riga"><h2>Da sapere {"stanotte e domani" if self.sera else "oggi"}</h2><span class="s3">stime nostre</span></div>{sap}</section>
<section class="perte"><div class="riga"><h2>{"Domani" if self.sera else "Oggi"}, per te</h2><button class="lk" id="scegli" hidden>Scegli cosa vedere</button></div>
<div class="carta">{"".join(f'<div class="pt" data-k="{e(a["k"])}"><span class="e {a["e"]}" role="img" aria-label="{dict(ok="va bene", att="con attenzione", no="meglio di no")[a["e"]]}"></span><div><small>{e(a["k"])}</small><b>{e(a["v"])}</b></div></div>' for a in att)}</div>
<div class="s3 lg"><span><span class="e ok"></span>va bene</span><span><span class="e att"></span>con attenzione</span><span><span class="e no"></span>meglio di no</span></div></section>
<section class="piu"><h2>Per chi vuole di più</h2><details><summary>Tutti i numeri, ora per ora<small>umidità, nuvole, pressione, modello usato</small></summary><div class="tab"><table><tr><th>Ora<th>°C<th>Perc.<th>Umid.<th>Vento<th>Raff.<th>Da<th>mm<th>Nuvole<th>hPa<th>Modello</tr>{"".join(self.riga(x) for x in oo[i0:i0 + 48])}</table></div></details></section>'''
        q = f"c={l['la']:.4f},{l['lo']:.4f}&z=10.4&n={html.escape(l['n']).replace(' ', '%20')}"
        img = f"c/{l['a'].replace('/', '--')}.webp"
        self.riquadro(l, img)
        ma = f'''<section class="mappa"><div class="riga"><h2>La carta qui intorno</h2><span class="s3">ore {self.adesso.hour}</span></div>
<a class="fm" href="{r}carta/?{q}" data-viva="{r}carta/?{q}&in=1" aria-label="Apri la carta del vento"><img src="{r}{img}" alt="Carta del vento attorno a {e(l["n"])}" width="720" height="540" loading="lazy"><span class="pin"><span>{e(l["n"])}</span></span><span class="ap">Apri e ingrandisci</span></a>{LEGENDA}</section>'''
        dati = json.dumps(dict(t0=int(o["t"].timestamp()), corsa=int(self.corsa.replace(tzinfo=dt.timezone.utc).timestamp()),
                               o=[[num(x["T"]), num(x["P"]), "Calma" if x["w"] < 3 else maiuscola(R.vento_nome(x["dir"])), num(x["w"]), num(x["g"]), R.icona(x)] for x in oo[i0:i0 + 40]]), ensure_ascii=False, separators=(",", ":"))
        self.scrivi(l["a"], f'''{testa}
<div class="vecchia" id="vecchia" hidden role="status">Previsione non aggiornata: i dati hanno più di 30 ore.</div>
<main class="c"><div class="sx">{sx}</div><div>{ma}</div><div class="dx">{dx}</div></main>
<script type="application/json" id="dati">{dati}</script>
{piede(r)}''')
        return fr, av, att

    def riga(self, x):
        t = x["t"]
        return (f'<tr><td>{f"<b>{GG[t.weekday()]} {t.day}</b> " if t.hour == 0 else ""}{t.hour}<td>{num(x["T"], 1)}<td>{num(x["P"])}<td>{num(x["ur"])}%<td>{num(x["w"])}<td>{num(x["g"])}<td>{R.vento_nome(x["dir"]).capitalize()}'
                f'<td>{num(x["pio"], 1) if x["pio"] >= .1 else ""}<td>{num(x["nub"])}%<td>{num(x["p"])}<td>{dict(ph1="Phoen.", icon="ICON-2I", ec="ECMWF")[x["src"]]}</tr>')

    def riquadro(self, l, img):
        a = .19; b = a / math.cos(math.radians(l["la"])) * 4 / 3
        carta.disegna(os.path.join(self.usc, img), self.campi, self.terre, (l["la"] - a, l["la"] + a, l["lo"] - b, l["lo"] + b), 640, 46, 55)

    # ---------------------------------------------------------------- pagina iniziale
    def isola(self):
        """la frase per tutta l'isola, dai capoluoghi di comune"""
        capi = [i for i in self.pag if self.L[i]["capo"]]
        if AR["parti"][1][2]:
            capi = [i for i in capi if self.com[self.L[i]["c"]][2] in AR["parti"][0][2] + AR["parti"][1][2]]
        zona = lambda i: 0 if self.com[self.L[i]["c"]][2] in AR["parti"][0][2] else 1
        fine = dt.datetime.combine(self.rif + dt.timedelta(days=1), dt.time(), sr.ROMA)
        ini = max(self.adesso.replace(minute=0, second=0, microsecond=0), dt.datetime.combine(self.rif, dt.time(6), sr.ROMA))
        P = {i: [o for o in self.ore[i] if ini <= o["t"] < fine] for i in capi}
        bagn = {z: np.mean([sum(o["pio"] for o in P[i]) >= 1 for i in capi if zona(i) == z]) for z in (0, 1)}
        tutto = [o for i in capi for o in P[i]]
        w = float(np.percentile([max(o["w"] for o in P[i]) for i in capi], 75))
        nome = R.vento_nome(R.media_dir([o for o in tutto if o["w"] >= .5 * w]))
        g = sorted(max(o["g"] for o in P[i]) for i in capi)[-5]
        n = float(np.mean([o["nub"] for o in tutto if not o["notte"]] or [50]))
        cielo = "sole quasi ovunque" if n < 30 else "sole e nuvole" if n < 65 else "cielo spesso coperto"
        if max(bagn.values()) < .08:
            f = f"{cielo}, asciutto {AR["intera"]}"
        elif min(bagn.values()) > .55:
            f = "piogge " + AR["quasi"]
        else:
            z = max(bagn, key=bagn.get)
            f = f"piogge soprattutto {AR['parti'][z][0]}" if bagn[z] > .3 else f"{cielo}, qualche pioggia sparsa" + (f" {AR['parti'][z][1]}" if min(bagn.values()) < .05 else "")
        v = "Vento debole" if w < 12 else maiuscola(R.con_forza(nome, w)) + (f", raffiche fino a {R.cinque(g)} km/h nei posti più esposti" if g >= 50 else "")
        return ("Domani: " + f if self.sera else maiuscola(f)) + f". {v}."

    def categorie(self):
        out = []
        for k, t in (("coltiva", "Per chi coltiva"), ("naviga", "Per chi naviga"), ("guida", "Per chi guida"), ("tutti", "Per tutti")):
            c = collections.defaultdict(list)
            for i in self.pag:
                if self.L[i]["capo"]:
                    for a in self.av[i]:
                        if k in a["chi"]:
                            c[a["k"]].append((a["liv"], i, a))
            c = {a: v for a, v in c.items() if len(v) >= 3 or max(x[0] for x in v) >= 2}      # un comune solo appena sopra soglia non fa notizia
            if not c:
                out.append((t, "Niente da segnalare", "nelle prossime 24 ore", 0)); continue
            q = max(c.values(), key=lambda v: (max(x[0] for x in v), len(v)))
            liv = max(x[0] for x in q); a = next(x[2] for x in q if x[0] == liv)
            nome = {"vento": "Raffiche forti", "pioggia": "Pioggia forte", "temporali": " ".join(a["t"].split()[:2]), "neve": "Neve possibile", "ghiaccio": "Ghiaccio sulle strade", "nebbia": "Foschia o nebbia nella notte",
                    "caldo": "Caldo intenso", "secco": "Vento caldo e secco", "gelo": "Gelate", "brina": "Possibile brina", "onda": R.maiusc(R.stato_mare([0, 1.3, 2.6, 4.1][liv])), "raffica_mare": f"In mare raffiche sopra i {[0, 22, 28, 34][liv]} nodi", "salto": "Salti di vento", "bestiame": "Caldo per gli animali"}[a["k"]]
            pr = collections.Counter(self.com[self.L[x[1]]["c"]][1] for x in q).most_common(2)
            n = len(q)
            out.append((t, nome, f"{n} comuni, soprattutto {R.lista([p[0] for p in pr])}" if n > 1 else f"a {self.L[q[0][1]]['n']}", liv))
        return out

    def home(self):
        riq = AR["riq"]
        w, h = carta.disegna(os.path.join(self.usc, "c/area.webp"), self.campi, self.terre, riq, 1080, 60, 62)
        mi = (self.s.ore_utc[self.i0] - sr.E0).total_seconds() / 60
        P = [p for p in self.s.pezzi.values() if p.m and p.t[0] <= mi <= p.t[-1]]
        carta.disegna(os.path.join(self.usc, "c/area-t.webp"), [x for x in (carta.scalare(p, mi, "tem") for p in P) if x], self.terre, riq, 1080, 60, 62, carta.GRADI)
        carta.disegna(os.path.join(self.usc, "c/area-p.webp"), [x for x in (carta.scalare(p, mi, "pio", ORE_P) for p in P) if x], self.terre, riq, 1080, 60, 62, carta.MM)
        A = {l["a"]: i for i, l in enumerate(self.L)}
        citta = AR["citta"]
        pin = ""
        for a in citta:
            i = A[a]; l = self.L[i]; o = self.ore[i][self.i0]
            col = lambda v, s: next(c for t, c in s if v < t)
            v = f'{num(o["w"])}|{col(o["w"], ((20, "#CFE8DC"), (39, "#F3E3B4"), (62, "#F3CDA6"), (999, "#EDB3A6")))}'
            mm = sum(x["pio"] for x in self.ore[i][self.i0 + 1:self.i0 + 1 + ORE_P])
            p = f'{num(mm) if mm >= .95 else "<1" if mm >= .2 else "0"}|{"#B9D4F0" if mm >= .2 else "#fff"}'
            t = f'{num(o["T"])}°|{col(o["T"], ((5, "#CFDCF3"), (12, "#DCEAF0"), (18, "#E2EFD9"), (25, "#F6E7B8"), (32, "#F5CFA0"), (99, "#EDB3A6")))}'
            x, y = (l["lo"] - riq[2]) / (riq[3] - riq[2]) * 100, (riq[1] - l["la"]) / (riq[1] - riq[0]) * 100
            pin += f'<a href="{l["a"]}/" style="left:{max(x, 5.5):.1f}%;top:{y:.1f}%;background:{t.split("|")[1]}" data-t="{t}" data-v="{v}" data-p="{p}" aria-label="{e(l["n"])}"><em>{e(l["n"].split(" del")[0])}</em><span>{t.split("|")[0]}</span></a>'
        uff = ""
        if self.b:
            g = self.adesso.date().isoformat(); z = [(s, bollettino.per_zone(self.b, [s], g)) for s in self.b["zone"] if s.startswith(AR["zone"][:2])]
            su = [(s, a) for s, a in z if a and a[0]]
            em = dt.datetime.fromisoformat(self.b["emesso"])
            if su:
                m = max(a[0] for _, a in su); ris = sorted({r for _, a in su if a[0] == m for r in a[1]})
                uff = f'<section class="uff" aria-label="Allerta ufficiale"><div class="b l{m}">{TRIANGOLO}<div><b>Protezione Civile: allerta {["", "gialla", "arancione", "rossa"][m]}</b> oggi in {sum(a[0] == m for _, a in su)} zone su {len(z)}, per {R.lista(ris)}. <a href="{bollettino.UFFICIALE}">Guarda le zone</a></div></div></section>'
            elif any(a for _, a in z):
                uff = f'<section class="uff"><div class="s3">Protezione Civile: nessuna allerta oggi {AR["in_"]} (bollettino del {em.day}/{em.month}, ore {em:%H:%M}). <a href="{bollettino.UFFICIALE}">Guarda</a></div></section>'
        testa, cerca = testata(f"Il tempo {AR['in_']} · Phoenician Forecast", f"Il meteo di tutti i comuni {AR['in_']}, ora per ora, con il vento calcolato a circa 1 km.", "./", True)
        open(os.path.join(self.usc, "c", "ora.txt"), "w").write(str(self.adesso.hour))
        zone = "".join(f'<a class="pi" href="carta/{k}/">{v[0]}</a>' for k, v in carta.SITI[AR["carta"]]["zone"].items() if k != AR["carta"])
        cat = "".join(f'<div class="carta"><span class="chi" style="margin:0">{t}</span><b>{e(n)}</b><span class="s3">{e(d)}</span></div>' for t, n, d, _ in self.categorie())
        self.scrivi("", f'''{testa}
<main id="c" class="h">
<section class="testa"><div><h1>Il tempo {AR["in_"]}</h1><p class="s2" style="margin:6px 0 0">{AR["tutta"]}. {AR["nota"]}</p></div>
{cerca}
<button class="bot p" id="qui"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2.5v4M12 17.5v4M2.5 12h4M17.5 12h4"/></svg><span>Usa la mia posizione</span></button></section>
<section id="posti" hidden><h2>I tuoi posti</h2><div class="pillole"></div></section>
<section class="isola1"><div class="riga"><h2>Adesso</h2><span class="s3">ore {self.adesso.hour}</span></div>
<p class="frase">{e(self.isola())}</p>
<div class="seg" role="group" aria-label="Che cosa mostrare sulla carta"><button data-c="t" aria-pressed="true">Temperatura</button><button data-c="v" aria-pressed="false">Vento</button><button data-c="p" aria-pressed="false">Pioggia</button></div>
<div class="isola"><img id="area" src="c/area-t.webp" data-t="c/area-t.webp" data-v="c/area.webp" data-p="c/area-p.webp" width="{w}" height="{h}" alt="Carta {AR["in_"]}">{pin}</div>
<div data-l="t">{LEG_T}</div><div data-l="v" hidden>{LEGENDA}</div><div data-l="p" hidden>{LEG_P}</div>
<div class="pillole" role="group" aria-label="Carta per zona">{zone}</div>
<a class="bot" id="grande" href="carta/?campo=temperatura">Apri la carta grande</a></section>
{uff}
<section><div class="riga"><h2>Da sapere {"stanotte e domani" if self.sera else "oggi"}</h2><span class="s3">stime nostre</span></div><div class="quattro">{cat}</div></section>
</main>
{piede("./")}''')

    def come(self):
        testa, _ = testata("Come funziona · Phoenician Forecast", "Da dove vengono i numeri, le soglie e i limiti.", "../")
        S = R.S
        self.scrivi("come-funziona", f'''{testa}
<main id="c" style="max-width:680px;margin:0 auto">
<section style="padding-top:10px"><h1>Come funziona</h1>
<p><b>Vento, temperatura, pioggia, neve, nuvole e temporali</b> dei primi giorni vengono da Phoenician, un modello meteorologico che gira ogni giorno con una maglia di circa 1 km su due aree, la Sicilia e il Mar Ligure, partendo dai dati del centro europeo ECMWF. È sperimentale: può sbagliare, e lo confrontiamo con gli altri modelli.</p>
<p><b>Umidità e sole</b> vengono da ICON-2I, il modello italiano a 2 km (72 ore), che subentra anche dove Phoenician non arriva. Dal terzo o quarto giorno tutto viene da ECMWF, che ha meno dettaglio. In fondo a ogni pagina, in «Tutti i numeri», c’è scritto il modello usato ora per ora.</p>
<p><b>La temperatura</b> è corretta per la quota vera del paese: 6,5 gradi ogni 1.000 metri di differenza con la quota del modello.</p>
<p><b>Le frasi e i consigli</b> li scrive un motore di regole, sempre uguale, non un’intelligenza artificiale che improvvisa. I consigli sono stime: chi va in mare o in montagna guardi anche i bollettini ufficiali.</p></section>
<section><h2>Le soglie</h2><p class="s2" style="margin:0">Quando un valore supera una di queste soglie compare in «Da sapere oggi», con una, due o tre tacche. Sono scelte nostre, ancora da tarare.</p>
<div class="carta"><div class="tab" style="border:0"><table><tr><th>Che cosa<th>1 tacca<th>2 tacche<th>3 tacche</tr>
{"".join(f"<tr><td>{n}" + "".join(f"<td>{num(x, 2 if x % 1 else 0)}" for x in S[k]) + "</tr>" for n, k in (("Raffica, km/h", "raffica"), ("Raffica in mare, nodi", "raffica_mare_nodi"), ("Pioggia in un’ora, mm", "pioggia_1h"), ("Pioggia in 24 ore, mm", "pioggia_24h"), ("Caldo percepito, °C", "caldo_percepito"), ("Onda al largo, m", "onda"), ("Disagio degli animali, THI", "animali_thi")))}
</table></div></div></section>
<section id="fonti"><h2>Fonti e licenze</h2><p style="margin:0">Phoenician: calcolo nostro con WRF, da dati aperti ECMWF (CC BY 4.0). ICON-2I: Agenzia ItaliaMeteo e Arpae, via MeteoHub (CC BY 4.0). Previsioni oltre le 72 ore, onde e acqua: ECMWF dati aperti (CC BY 4.0). Allerta: Dipartimento della Protezione Civile (CC BY 4.0). Comuni e località: ISTAT (CC BY 4.0), GeoNames (CC BY 4.0). Rilievo: Copernicus DEM, © DLR e Airbus, fornito da Unione europea ed ESA. Mappa: Leaflet.</p></section>
<section><h2>I tuoi dati</h2><p style="margin:0">Nessun cookie, nessun account. I posti preferiti e la posizione restano nel tuo telefono.</p></section>
</main>
{piede("../")}''')

    def tutto(self, coste_cart):
        t0 = time.time()
        u = self.usc
        shutil.rmtree(u, ignore_errors=True); os.makedirs(u)
        for f in ("stile.css", "sito.js"):
            x = open(os.path.join(QUI, "pagina", f), "rb").read()
            VER[f] = hashlib.md5(x).hexdigest()[:8]; open(os.path.join(u, f), "wb").write(x)
        for f in ("garamond.woff2", "garamond-i.woff2"):
            shutil.copy(os.path.join(carta.PAG, f), u)
        carta.monta(os.path.join(u, "carta"), AR["carta"])
        m = self.s.ore_utc[self.i0]; mi = (m - sr.E0).total_seconds() / 60
        self.terre = carta.coste(coste_cart, carta.SITI[AR["carta"]])
        self.campi = [carta.campo(p, mi) for k, p in self.s.pezzi.items() if p.m and p.t[0] <= mi <= p.t[-1]]
        json.dump(dict(l=[[l["n"], l["a"], round(l["la"], 3), round(l["lo"], 3), self.prov(l), int(i in self.ha)] + ([round(self.ore[i][self.i0]["T"])] if i in self.ha else []) for i, l in enumerate(self.L)]),
                  open(os.path.join(u, "luoghi.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        self.come(); self.home()
        for i in self.pag:
            fr, av, att = self.luogo(i)
            if self.L[i]["a"] in PROVA:
                print("\n" + self.L[i]["n"] + ":", fr); [print("   *", a["liv"], a["t"], "|", a["d"]) for a in av]; [print("   -", a["k"], a["e"], a["v"]) for a in att]
        print("\nisola:", self.isola()); [print("  ", c) for c in self.categorie()]
        print(f"{len(self.pag)} pagine in {time.time() - t0:.0f} s; corse {self.s.corse}")


if __name__ == "__main__":
    Sito(*sys.argv[1:4]).tutto(os.path.join(os.path.dirname(sys.argv[2]), "coste"))
