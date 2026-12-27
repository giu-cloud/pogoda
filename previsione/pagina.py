"""Costruisce la pagina (HTML unico, senza risorse esterne) dalla previsione calcolata."""
import datetime as dt, html, json, math
from zoneinfo import ZoneInfo
from previsione.testi import TR, JS, GIORNI as GG, ROSA, NOMI_MODELLI
from comune.base import CFG, SITO

FUSO = ZoneInfo("Europe/Warsaw")
L = "pl"          # lingua in corso (la pagina viene composta una volta per lingua)
GIORNI = GG["pl"]


def lingua(l):
    global L, GIORNI
    L, GIORNI = l, GG[l]


def tr(k, **kw):
    v = TR[L][k]
    return v.format(**kw) if kw else v
PX, SX, DX, ORE_GRAF = 13, 34, 12, 72

CSS = """
:root{color-scheme:light dark;--bg:#f4f3ef;--card:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--ink3:#8a8984;--line:#e3e1da;
--c1:#2a78d6;--c2:#eb6834;--c5:#8a7fd6;--fog:#6f7f93;--ok:#1a7f4b;--warn:#b25e00;--bad:#c0392b;--chip:#eeece6}
@media (prefers-color-scheme:dark){:root{--bg:#121211;--card:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--ink3:#8d8c85;--line:#2e2e2b;
--c1:#3987e5;--c2:#d95926;--c5:#a197e8;--fog:#8fa0b5;--ok:#4cc38a;--warn:#e0a03a;--bad:#e66767;--chip:#262624}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px 14px 40px}
h1{font-size:1.5rem;margin:.2em 0 0}h2{font-size:1.05rem;margin:0 0 .6em}
.sub{color:var(--ink2);font-size:.9rem;margin:0 0 14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:0 0 12px}
.ora{display:flex;gap:18px;align-items:baseline;flex-wrap:wrap}.big{font-size:3rem;font-weight:650;line-height:1}
.kv{color:var(--ink2);font-size:.92rem}.kv b{color:var(--ink);font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0;padding:0;list-style:none}
.chips li{background:var(--chip);border-radius:10px;padding:8px 10px;font-size:.92rem;border-left:4px solid var(--ink3)}
.chips li.w{border-left-color:var(--warn)}.chips li.b{border-left-color:var(--bad)}.chips li.g{border-left-color:var(--ok)}
table{border-collapse:collapse;width:100%;font-size:.9rem;font-variant-numeric:tabular-nums}
th,td{padding:6px 6px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--ink2);font-weight:600;font-size:.8rem}
.scorri{overflow-x:auto;-webkit-overflow-scrolling:touch}
.gt{position:sticky;left:0;display:inline-block;font-size:.85rem;font-weight:600;margin:10px 0 2px;background:var(--card);padding-right:8px}
.gt small{font-weight:400;color:var(--ink2)}
svg{display:block}svg text{font:11px system-ui,sans-serif;fill:var(--ink2)}
.gr{stroke:var(--line);stroke-width:1}.dy{stroke:var(--ink3);stroke-width:1;stroke-dasharray:2 3}
.l1{fill:none;stroke:var(--c1);stroke-width:2;stroke-linejoin:round}.l2{fill:none;stroke:var(--c2);stroke-width:2;stroke-linejoin:round}
.b1{fill:var(--c1);fill-opacity:.18}.f1{fill:var(--c1)}.f5{fill:var(--c5)}.ff{fill:var(--fog)}.wk{stroke:var(--ink3);stroke-width:1.5}
.zero{stroke:var(--ink);stroke-width:1;stroke-dasharray:4 3}
.leg{font-size:.8rem;color:var(--ink2);margin:2px 0 0}.leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 10px;vertical-align:-1px}
.sett svg{width:100%;height:auto}.sett .gt{position:static}
.sg7{display:grid;grid-template-columns:repeat(auto-fill,minmax(104px,1fr));gap:8px;margin:0}
.gg7{background:var(--chip);border:1px solid var(--line);border-radius:12px;padding:8px 8px 7px;font-size:.82rem;line-height:1.35;min-width:0}
.gg7.inc{border-style:dashed;opacity:.82}.gg7 .gn{font-weight:650;font-size:.88rem}.gg7 .gi{font-size:1.7rem;line-height:1.25}
.gg7 .gtt{font-variant-numeric:tabular-nums;font-weight:650;font-size:1.02rem}.gg7 .gtt small{font-weight:500;color:var(--ink2);font-size:.82rem}
.gg7 .gv{color:var(--ink2);font-variant-numeric:tabular-nums;white-space:nowrap}.gg7 .ga{display:flex;gap:4px;flex-wrap:wrap;margin-top:4px;min-height:1.5em}
.al{display:inline-flex;align-items:center;justify-content:center;min-width:1.7em;height:1.7em;border-radius:8px;font-size:1rem;background:var(--card);border:1.5px solid var(--warn)}
.al.b{border-color:var(--bad);background:color-mix(in srgb,var(--bad) 14%,var(--card))}.gg7.inc .al{border-style:dashed}
.alk{display:flex;flex-wrap:wrap;gap:6px 14px;margin:10px 0 0;font-size:.8rem;color:var(--ink2)}
.cf{margin-top:5px;font-size:.8rem;letter-spacing:2px;line-height:1}.cf.l2{color:var(--ok)}.cf.l1{color:var(--warn)}.cf.l0{color:var(--bad)}.cf.l0 i,.cf.l1 i{font-style:normal;opacity:.35}
.gg7 .gp{color:var(--ink2);font-size:.76rem;font-variant-numeric:tabular-nums}
.fr{display:inline-block;font-weight:700;line-height:1}.big small{font-size:1rem;font-weight:500;color:var(--ink2)}
.vv{display:flex;gap:18px;align-items:baseline;flex-wrap:wrap}.vv .big{font-size:3.4rem}.t2{font-size:1.5rem;font-weight:650}
.tend{list-style:none;margin:0 0 6px;padding:0}.tend li{display:grid;grid-template-columns:5.5em 1fr;gap:2px 10px;padding:7px 0;border-bottom:1px solid var(--line)}
.tend li:last-child{border-bottom:0}.tend .tk{color:var(--ink2);font-size:.85rem;font-weight:600}.tend .tz{color:var(--ink2);font-size:.8rem;grid-column:2}
.tend b{font-size:1rem}.g14 svg text.m{font-size:10px}
.mg svg{width:100%;height:auto;touch-action:pan-y;cursor:crosshair}.mg svg text{font-size:10px}.mg svg .gm{font-weight:700;font-size:11px;fill:var(--ink)}.mg svg .tm{font-weight:650;font-size:10px;fill:var(--ink)}.mg svg .em{font-size:15px}
.mg .notte{fill:var(--ink);fill-opacity:.045}.mg .bt{fill:var(--c2);fill-opacity:.16}.mg .vm{stroke:var(--ok)}.mg .rf{stroke:var(--warn);stroke-width:1.5}.mg .lp{fill:none;stroke:var(--ink2);stroke-width:1.8}
.mg .fv{fill:var(--ink)}.mg .nb{fill:var(--fog)}.mg .cur{stroke:var(--ink);stroke-width:1}
.mgv{min-height:2.9em;font-size:.88rem;line-height:1.45;font-variant-numeric:tabular-nums;padding:6px 10px;margin:0 0 8px;border-radius:10px;background:var(--chip)}
.leg2{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.78rem;color:var(--ink2);margin-top:6px}.leg2 i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}.leg2 i.ln{height:3px;width:14px;vertical-align:3px}
.q h3{font-size:.86rem;margin:12px 0 6px;color:var(--ink2)}.q h3:first-of-type{margin-top:0}.q img{display:block;width:100%;height:auto;border-radius:10px;border:1px solid var(--line);background:var(--chip)}.q .qt{margin:-4px 0 6px}.qs{margin:-4px 0 8px}
.qok{margin:0;font-weight:600;color:var(--ok)}.qno{margin:0;font-weight:600;color:var(--warn)}.qal{border-left:5px solid #e0b000;background:var(--chip);border-radius:10px;padding:8px 10px;margin-bottom:8px;font-size:.9rem}.qal.g2{border-color:#e06a00}.qal.g3{border-color:#c0201c}.qal b,.qal span{display:block}.qal span{color:var(--ink2);font-size:.82rem}.qal p{margin:4px 0 0}
.q a{color:var(--c1)}.mostra{font:600 .9rem system-ui,sans-serif;min-height:42px;padding:8px 16px;border-radius:999px;border:1px solid var(--line);background:var(--ink);color:var(--card);cursor:pointer;margin-bottom:8px}
details summary{cursor:pointer;font-weight:600}.note{color:var(--ink2);font-size:.85rem}.note li{margin:.3em 0}
"""


def loc(t):
    return dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc).astimezone(FUSO)


def e(x):
    return html.escape(str(x))


def f(x, n=0, u=""):
    if x is None:
        return "–"
    s = f"{x:.{n}f}".replace(".", ",").replace("-", "−")
    return s + u


def card_dir(g):
    if g is None:
        return ""
    return ROSA[L][int((g + 22.5) % 360 // 45)]


# ---------------- grafici ----------------
def cornice(ore, alto, ymin, ymax, passo, unita, corpo, zero=False):
    larg = SX + PX * len(ore) + DX
    y = lambda v: 8 + (alto - 26) * (1 - (v - ymin) / (ymax - ymin))
    s = [f'<svg width="{larg}" height="{alto}" viewBox="0 0 {larg} {alto}" role="img">']
    v = ymin
    while v <= ymax + 1e-9:
        s.append(f'<line class="gr" x1="{SX}" x2="{larg - DX}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text x="{SX - 5}" y="{y(v) + 4:.1f}" text-anchor="end">{f(v)}</text>')
        v += passo
    for i, o in enumerate(ore):
        l = loc(o["t"])
        x = SX + i * PX
        if l.hour == 0 and (PX >= 5 or i > 0):
            s.append(f'<line class="dy" x1="{x}" x2="{x}" y1="4" y2="{alto - 18}"/>')
            s.append(f'<text x="{x + 3}" y="{alto - 4}" font-weight="600">{GIORNI[l.weekday()]} {l.day}</text>')
        elif l.hour in (6, 12, 18) and PX >= 5:
            s.append(f'<text x="{x}" y="{alto - 4}" text-anchor="middle">{l.hour}</text>')
    if zero and ymin < 0 < ymax:
        s.append(f'<line class="zero" x1="{SX}" x2="{larg - DX}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
    np_ = sum(1 for o in ore if o.get("passato"))
    if np_:
        s.append(f'<rect x="{SX}" y="4" width="{np_ * PX}" height="{alto - 22}" fill="#8a8478" fill-opacity="0.10"/>')
        s.append(f'<line class="adesso" data-x="{SX + np_ * PX}" x1="{SX + np_ * PX}" x2="{SX + np_ * PX}" y1="4" y2="{alto - 18}" stroke="#c0392b" stroke-width="1.5"/>')
        if PX >= 5:
            s.append(f'<text x="{SX + np_ * PX - 4}" y="16" text-anchor="end" font-style="italic">{tr("passato")}</text>')
    s.append(corpo(y))
    s.append(f'<text x="{SX + 4}" y="16">{unita}</text></svg>')
    return "".join(s)


def scala(vmin, vmax, minimo_span):
    import math
    span = max(vmax - vmin, minimo_span)
    passo = next(p for p in (1, 2, 5, 10, 20, 25, 50) if span / p <= 5)
    a = math.floor(vmin / passo) * passo
    b = math.ceil(vmax / passo) * passo
    if b - a < passo * 2:
        b = a + passo * 2
    return a, b, passo


def g_temp(ore):
    lo = [o["T10"] for o in ore if o["T10"] is not None]
    hi = [o["T90"] for o in ore if o["T90"] is not None]
    a, b, p = scala(min(lo), max(hi), 6)
    xc = lambda i: SX + i * PX + PX / 2

    def corpo(y):
        su = " ".join(f"{xc(i):.1f},{y(o['T90']):.1f}" for i, o in enumerate(ore))
        giu = " ".join(f"{xc(i):.1f},{y(o['T10']):.1f}" for i, o in reversed(list(enumerate(ore))))
        med = " ".join(f"{xc(i):.1f},{y(o['T']):.1f}" for i, o in enumerate(ore))
        return f'<polygon class="b1" points="{su} {giu}"/><polyline class="l1" points="{med}"/>'
    return cornice(ore, 170, a, b, p, "°C", corpo, zero=True)


def bw():
    """(spostamento, larghezza) delle barre orarie: a passo stretto (grafici della settimana) quasi si toccano."""
    return (1, PX - 2) if PX >= 6 else (PX * 0.08, PX * 0.84)


def con_passo(px, sx, dx, fn, *a):
    """Chiama un grafico con un passo orario diverso (px per ora): la settimana intera in una larghezza di telefono."""
    global PX, SX, DX
    vecchi = (PX, SX, DX)
    PX, SX, DX = px, sx, dx
    try:
        return fn(*a)
    finally:
        PX, SX, DX = vecchi


def g_prec(ore):
    top = max([o["pr90"] or 0 for o in ore] + [o["pr"] or 0 for o in ore] + [1.0])
    a, b, p = scala(0, top, 2)

    def corpo(y):
        s = []
        for i, o in enumerate(ore):
            dx_, w_ = bw()
            x = SX + i * PX + dx_
            if o["pr"] and o["pr"] >= 0.1:
                h = y(0) - y(o["pr"])
                cl = "f5" if o["fase"] in ("neve", "mista") else "f1"
                s.append(f'<rect class="{cl}" x="{x:.1f}" y="{y(o["pr"]):.1f}" width="{w_:.1f}" height="{h:.1f}" rx="{2 if PX >= 6 else 0}"><title>{loc(o["t"]):%d/%m %H}:00 · {f(o["pr"], 1)} mm</title></rect>')
            if o["pr90"] and o["pr90"] >= 0.3 and o["pr90"] > (o["pr"] or 0) + 0.1:
                s.append(f'<line class="wk" x1="{x + (2 if PX >= 6 else 0):.1f}" x2="{x + w_ - (2 if PX >= 6 else 0):.1f}" y1="{y(o["pr90"]):.1f}" y2="{y(o["pr90"]):.1f}"/>')
        return "".join(s)
    return cornice(ore, 130, a, b, p, "mm/h", corpo)


def g_neve_cum(ore):
    """Neve fresca che si accumula da adesso (somma dei cm orari): quanta ne arriva nella settimana, e quando."""
    acc, t = 0.0, []
    for o in ore:
        acc += o["neve_cm"] or 0
        t.append(acc)
    a, b, p = scala(0, max(t + [1]), 5)
    xc = lambda i: SX + i * PX + PX / 2

    def corpo(y):
        pts = " ".join(f"{xc(i):.1f},{y(v):.1f}" for i, v in enumerate(t))
        area = f"{xc(0):.1f},{y(0):.1f} {pts} {xc(len(t) - 1):.1f},{y(0):.1f}"
        return f'<polygon class="b1" style="fill:var(--c5)" points="{area}"/><polyline class="l1" style="stroke:var(--c5)" points="{pts}"/>'
    return cornice(ore, 110, a, b, p, "cm", corpo)


def g_nube(ore):
    def corpo(y):
        s = []
        for i, o in enumerate(ore):
            v = (o["nube"] or 0) * 100
            if v > 0:
                s.append(f'<rect class="ff" x="{SX + i * PX + 1}" y="{y(v):.1f}" width="{PX - 2}" height="{y(0) - y(v):.1f}" rx="2" fill-opacity="{0.35 + 0.65 * v / 100:.2f}"><title>{loc(o["t"]):%d/%m %H}:00 · {v:.0f}%</title></rect>')
        return "".join(s)
    return cornice(ore, 110, 0, 100, 50, tr("u_n"), corpo)


def g_valle(ore):
    def corpo(y):
        s = []
        for i, o in enumerate(ore):
            v = (o["valle"] or 0) * 100
            if v > 0:
                s.append(f'<rect class="ff" x="{SX + i * PX + 1}" y="{y(v):.1f}" width="{PX - 2}" height="{y(0) - y(v):.1f}" rx="2" fill-opacity="{0.35 + 0.65 * v / 100:.2f}"><title>{loc(o["t"]):%d/%m %H}:00 · {v:.0f}%</title></rect>')
        return "".join(s)
    return cornice(ore, 96, 0, 100, 50, tr("u_n"), corpo)


def g_vento(ore):
    top = max([o["raffica"] or 0 for o in ore] + [o["vento"] or 0 for o in ore] + [20])
    a, b, p = scala(0, top, 20)
    xc = lambda i: SX + i * PX + PX / 2

    def corpo(y):
        r = " ".join(f"{xc(i):.1f},{y(o['raffica']):.1f}" for i, o in enumerate(ore) if o["raffica"] is not None)
        m = " ".join(f"{xc(i):.1f},{y(o['vento']):.1f}" for i, o in enumerate(ore) if o["vento"] is not None)
        return f'<polyline class="l2" points="{r}"/><polyline class="l1" points="{m}"/>'
    return cornice(ore, 130, a, b, p, "km/h", corpo)


# ---------------- testi ----------------
def quando(o):
    l = loc(o["t"])
    return tr("quando", g=GIORNI[l.weekday()], d=l.day, h=l.hour)


def avvisi(ore):
    o48 = ore[:48]
    out = []
    if not o48:
        return out
    gelo = [o for o in o48 if o["T"] is not None and o["T"] <= 0]
    tmin = min(o48, key=lambda o: o["T"])
    if gelo:
        out.append(("b", tr("gelo", q=quando(gelo[0]), t=f(tmin["T"], 1), q2=quando(tmin))))
    elif tmin["T10"] is not None and tmin["T10"] <= 0.5:
        out.append(("w", tr("gelata", t=f(tmin["T"], 1), t10=f(tmin["T10"], 1), q=quando(tmin))))
    else:
        out.append(("g", tr("no_gelo", t=f(tmin["T"], 1), q=quando(tmin))))
    neve = sum(o["neve_cm"] or 0 for o in o48)
    if neve >= 1:
        primo = next(o for o in o48 if (o["neve_cm"] or 0) > 0)
        neve90 = sum(o.get("neve90") or 0 for o in o48)
        out.append(("b" if neve >= 10 else "w", tr("neve", c=f(neve), c90=f(max(neve, neve90)), q=quando(primo))))
    pioggia = sum((o["pr"] or 0) for o in o48 if o["fase"] == "pioggia")
    if pioggia >= 5:
        out.append(("w" if pioggia >= 20 else "", tr("pioggia", m=f(pioggia))))
    gel = [o for o in o48 if o["gelicidio"]]
    if gel:
        out.append(("b", tr("gelicidio", q=quando(gel[0]))))
    nb = [o for o in o48 if (o["nube"] or 0) >= 0.5]
    if nb:
        out.append(("w", tr("nube", n=len(nb), q=quando(nb[0]))))
    else:
        forse = [o for o in o48 if (o["nube"] or 0) >= 0.25]
        if forse:
            out.append(("", tr("nube_forse", n=len(forse))))
    vl = [o for o in o48 if (o["valle"] or 0) >= 0.4 and (o["nube"] or 0) < 0.4]
    if len(vl) >= 2:
        out.append(("", tr("valle", q=quando(vl[0]), n=len(vl))))
    gh = [o for o in o48 if o.get("ghiaccio")]
    if gh:
        out.append(("b" if len(gh) >= 6 else "w", tr("ghiaccio", n=len(gh), q=quando(gh[0]))))
    tp = [o for o in ore[:72] if (o.get("temporale") or 0) >= 0.25]
    if tp:
        forte = max(tp, key=lambda o: o["temporale"])
        out.append(("w", tr("temporale", q=quando(tp[0]), p=f(forte["temporale"] * 100))))
    rf = max(o48, key=lambda o: o["raffica"] or 0)
    if (rf["raffica"] or 0) >= 50:
        out.append(("b" if rf["raffica"] >= 75 else "w", tr("vento", r=f(rf["raffica"]), d=card_dir(rf["dir"]), q=quando(rf))))
    return out


def allarmi_giorno(v):
    """Allarmi del giorno da stime dei modelli: (icona, livello 'w'/'b', testo)."""
    out = []
    # ghiaccio: pioggia che gela (grave), oppure molte ore intorno a zero con fondo bagnato (ghiaccio nero), non col gran freddo che e' normale
    tmin = min((o["T"] for o in v if o["T"] is not None), default=-99)
    if any(o.get("gelicidio") for o in v):
        out.append(("🧊", "b", tr("al_ghiaccio")))
    elif sum(1 for o in v if o.get("ghiaccio")) >= 6 and tmin > -3:
        out.append(("🧊", "w", tr("al_ghiaccio")))
    raff = max((o["raffica"] or 0) for o in v)
    if raff >= 60:
        out.append(("💨", "b" if raff >= 80 else "w", tr("al_vento", r=f(raff))))
    if sum(1 for o in v if (o["neve_cm"] or 0) >= 0.5 and (o["raffica"] or 0) >= 50) >= 2:
        out.append(("🌨️", "b", tr("al_bufera")))
    if any((o.get("temporale") or 0) >= 0.25 for o in v):
        out.append(("⛈️", "w", tr("al_temporale")))
    return out


def puntini(liv, extra=""):
    """Affidabilita' del giorno: tre pallini (2 alta, 1 media, 0 bassa), dall'accordo tra gli scenari degli insiemi."""
    if liv is None:
        return ""
    t = tr("cf")[liv]
    pien = "●" * (liv + 1)
    vuoti = "○" * (2 - liv)
    return f'<div class="cf l{liv}" title="{e(t)}{extra}" aria-label="{e(t)}">{pien}<i>{vuoti}</i></div>'


def icona_ins(g, t):
    """Icona di un giorno dagli insiemi: neve o pioggia se probabili, altrimenti dalla nuvolosita' media."""
    if (g.get("pn") or 0) >= 0.5 or ((g.get("sn") or [0])[0] or 0) >= 0.5:
        return "🌨️"
    if (g.get("pp") or 0) >= 0.5 or ((g.get("pr") or [0])[0] or 0) >= 1.0:
        return "🌧️"
    n = g.get("nu")
    if n is None:
        return "⛅"
    return "☁️" if n >= 80 else ("⛅" if n >= 35 else "☀️")


def scheda_ins(g, d):
    """Scheda di un giorno dalla seconda settimana (insiemi): solo tendenza, bordo tratteggiato."""
    tx, tn, v, gr, pr, sn = g["tx"], g["tn"], g.get("v"), g.get("g"), g.get("pr") or [0, 0], g.get("sn") or [0, 0]
    sp = (tx[2] - tx[0]) / 2 if tx and None not in tx else None
    neve = sn[0] or 0
    pio = max(0.0, (pr[0] or 0) - neve / 1.2)
    raff = (gr[0] if gr and gr[0] is not None else (v[1] if v and v[1] is not None else None))
    al = ""
    if raff is not None and raff >= 60:
        x = tr("al_vento", r=f(raff))
        al = f'<span class="al {"b" if raff >= 80 else ""}" title="{e(x)}" aria-label="{e(x)}">💨</span>'
    extra = f" · {tr('cf_sp', s=f(sp))}" if sp is not None else ""
    pp = g.get("pp")
    return (f'<div class="gg7 inc"><div class="gn">{GIORNI[d.weekday()]} {d.day}</div><div class="gi">{icona_ins(g, d)}</div>'
            f'<div class="gtt">{f(tx[1])}° <small>/ {f(tn[1])}°</small></div>'
            f'<div class="gp">±{f(sp)}°</div>'
            f'<div class="gv">❄ {f(neve, 1 if neve < 10 else 0)} cm</div><div class="gv">💧 {f(pio, 1 if pio < 10 else 0)} mm</div>'
            f'<div class="gv">💨 {f(raff)} km/h</div><div class="ga">{al}</div>{puntini(g.get("liv"), extra)}</div>')


def settimana(ore, lungo=None):
    """Una scheda per giorno: 7 giorni dai modelli (con allarmi), poi altri 7 dagli insiemi (tendenza). Pallini = affidabilita'."""
    per = {}
    for o in ore:
        per.setdefault(loc(o["t"]).date(), []).append(o)
    ins = {g["d"]: g for g in (lungo or {}).get("giorni", [])}
    sch = []
    t0 = loc(ore[0]["t"])
    d0 = t0.date()
    for d, v in list(per.items())[:7]:
        if len(v) < 6:
            continue
        t = [o["T"] for o in v if o["T"] is not None]
        if not t:
            continue
        neve = sum(o["neve_cm"] or 0 for o in v)
        pio = sum((o["pr"] or 0) for o in v if o["fase"] != "neve")
        raff = max((o["raffica"] or 0) for o in v)
        # icona del giorno: la neve o la pioggia se ce n'e' di rilevante, altrimenti l'ora di mezzogiorno
        if neve >= 0.5:
            ic = "🌨️"
        elif pio >= 1:
            ic = "🌧️"
        else:
            ic = icona(min(v, key=lambda o: abs(loc(o["t"]).hour - 13)))
        al = "".join(f'<span class="al {c}" title="{e(x)}" aria-label="{e(x)}">{i}</span>' for i, c, x in allarmi_giorno(v))
        inc = (loc(v[0]["t"]) - t0).total_seconds() / 3600 >= 96
        gi = ins.get(d.isoformat())
        sch.append(f'<div class="gg7{" inc" if inc else ""}"><div class="gn">{GIORNI[d.weekday()]} {d.day}</div><div class="gi">{ic}</div>'
                   f'<div class="gtt">{f(max(t))}° <small>/ {f(min(t))}°</small></div>'
                   f'<div class="gv">❄ {f(neve, 1 if neve < 10 else 0)} cm</div><div class="gv">💧 {f(pio, 1 if pio < 10 else 0)} mm</div>'
                   f'<div class="gv">💨 {f(raff)} km/h</div><div class="ga">{al}</div>{puntini(gi.get("liv") if gi else None)}</div>')
    n2 = 0
    for k in range(7, 14):
        d = d0 + dt.timedelta(days=k)
        g = ins.get(d.isoformat())
        if g and g.get("tx") and None not in g["tx"] and g.get("tn") and None not in g["tn"]:
            sch.append(scheda_ins(g, d))
            n2 += 1
    chiave = (f'<div class="alk"><span><span class="al">🧊</span> {e(tr("al_ghiaccio"))}</span><span><span class="al">💨</span> {e(tr("al_vento", r="60+"))}</span>'
              f'<span><span class="al">🌨️</span> {e(tr("al_bufera"))}</span><span><span class="al">⛈️</span> {e(tr("al_temporale"))}</span></div>')
    cf = ""
    if ins:
        cf = (f'<div class="alk"><span class="cf l2">●●●</span> {e(tr("cf")[2])}<span class="cf l1">●●<i>○</i></span> {e(tr("cf")[1])}'
              f'<span class="cf l0">●<i>○○</i></span> {e(tr("cf")[0])}</div><p class="note">{e(tr("cf_nota"))}</p>')
    nota = tr("al_nota") + (" " + tr("sett2_nota", n=sum((lungo.get("sistemi") or {}).values())) if n2 else "")
    return f'<div class="sg7">{"".join(sch)}</div>{chiave}{cf}<p class="note">{e(nota)}</p>'


def tendenza(lungo):
    """Seconda settimana rispetto alla prima, scenario per scenario: quanto cambia e quanti scenari sono d'accordo."""
    sw = (lungo or {}).get("sett")
    if not sw:
        return ""
    def riga(chiave, nome, dm, su, unita, soglia, cresc, cala, uguale, dec=1):
        if dm is None or su is None:
            return ""
        x = dm[1]
        acc = max(su, 1 - su) * 100
        if abs(x) < soglia:
            testo = tr(uguale)
        else:
            testo = tr(cresc if x > 0 else cala, x=f(abs(x), dec))
        zg = tr("tn_zg", p=f(acc), a=f(dm[0], dec), b=f(dm[2], dec), u=unita)
        return f'<li><span class="tk">{e(nome)}</span><span><b>{testo}</b></span><span class="tz">{zg}</span></li>'
    righe = (riga("T", tr("tn_T"), sw["dT"], sw["T_su"], "°C", 1.0, "tn_T_su", "tn_T_giu", "tn_T_uguale") +
             riga("V", tr("tn_V"), sw.get("dV"), sw.get("V_su"), "km/h", 3.0, "tn_V_su", "tn_V_giu", "tn_V_uguale", 0) +
             riga("P", tr("tn_P"), sw["dP"], sw["P_su"], "mm", 3.0, "tn_P_su", "tn_P_giu", "tn_P_uguale", 0))
    d1, d2 = dt.date.fromisoformat(sw.get("d2") or sw["da"]), dt.date.fromisoformat(sw["a"])
    num = tr("tn_cifre", t=f(sw["T2"], 1), v=f(sw.get("V2")), p=f(sw["P2"]))
    return (f'<div class="card"><h2>{tr("tn_titolo")}</h2><p class="note" style="margin:-4px 0 6px">{tr("tn_sub", a=f"{d1.day}.{d1.month:02d}", b=f"{d2.day}.{d2.month:02d}")}</p>'
            f'<ul class="tend">{righe}</ul><p class="kv">{num}</p><p class="note">{tr("tn_nota")}</p></div>')


def g14(lungo, ore):
    """Quattordici giorni in grafico: temperatura, vento e precipitazione con la fascia 10-90% degli scenari."""
    if not lungo or not lungo.get("giorni"):
        return ""
    d0 = loc(ore[0]["t"]).date()
    gs = [g for g in lungo["giorni"] if d0 <= dt.date.fromisoformat(g["d"]) < d0 + dt.timedelta(days=14)]
    if len(gs) < 8:
        return ""
    W, SXg, DXg = 50, 34, 8
    larg = SXg + W * len(gs) + DXg
    xc = lambda i: SXg + i * W + W / 2

    def pannello(alto, ymin, ymax, passo, unita, corpo, zero=False, ytop=8):
        y = lambda v: ytop + (alto - ytop - 20) * (1 - (v - ymin) / (ymax - ymin))
        r = [f'<svg width="{larg}" height="{alto}" viewBox="0 0 {larg} {alto}" role="img" style="margin-bottom:4px">']
        v = ymin
        while v <= ymax + 1e-9:
            r.append(f'<line class="gr" x1="{SXg}" x2="{larg - DXg}" y1="{y(v):.1f}" y2="{y(v):.1f}"/><text x="{SXg - 5}" y="{y(v) + 4:.1f}" text-anchor="end">{f(v)}</text>')
            v += passo
        for i, g in enumerate(gs):
            d = dt.date.fromisoformat(g["d"])
            lb = f"{GIORNI[d.weekday()]} {d.day}"
            fine = ' font-weight="600"' if d.weekday() in (5, 6) else ""
            r.append(f'<text x="{xc(i):.1f}" y="{alto - 5}" text-anchor="middle" class="m"{fine}>{lb}</text>')
            if i == 7:
                r.append(f'<line class="dy" x1="{SXg + i * W}" x2="{SXg + i * W}" y1="4" y2="{alto - 18}"/>')
        if zero and ymin < 0 < ymax:
            r.append(f'<line class="zero" x1="{SXg}" x2="{larg - DXg}" y1="{y(0):.1f}" y2="{y(0):.1f}"/>')
        r.append(corpo(y))
        r.append(f'<text x="{SXg + 4}" y="12">{unita}</text></svg>')
        return "".join(r)

    def banda(y, chiave, cls, mediana):
        su = " ".join(f"{xc(i):.1f},{y(g[chiave][2]):.1f}" for i, g in enumerate(gs) if g.get(chiave) and None not in g[chiave])
        giu = " ".join(f"{xc(i):.1f},{y(g[chiave][0]):.1f}" for i, g in reversed(list(enumerate(gs))) if g.get(chiave) and None not in g[chiave])
        med = " ".join(f"{xc(i):.1f},{y(g[chiave][1]):.1f}" for i, g in enumerate(gs) if g.get(chiave) and None not in g[chiave])
        return f'<polygon points="{su} {giu}" style="fill:var({cls});fill-opacity:.2"/><polyline class="{mediana}" points="{med}"/>'

    lo = min(g["tn"][0] for g in gs if g.get("tn") and g["tn"][0] is not None)
    hi = max(g["tx"][2] for g in gs if g.get("tx") and g["tx"][2] is not None)
    a, b, p = scala(lo, hi, 8)
    t_ = pannello(170, a, b, p, "°C", lambda y: banda(y, "tx", "--c2", "l2") + banda(y, "tn", "--c1", "l1"), zero=True)
    topv = max([g["v"][2] for g in gs if g.get("v") and g["v"][2] is not None] + [g["g"][0] for g in gs if g.get("g") and g["g"][0] is not None] + [30])
    raff = lambda y: '<polyline class="l2" style="stroke:var(--warn)" points="' + " ".join(f'{xc(i):.1f},{y(g["g"][0]):.1f}' for i, g in enumerate(gs) if g.get("g") and g["g"][0] is not None) + '"/>'
    a2, b2, p2 = scala(0, topv, 20)
    v_ = pannello(140, a2, b2, p2, "km/h", lambda y: banda(y, "v", "--c1", "l1") + raff(y))

    def corpo_p(y):
        r = []
        for i, g in enumerate(gs):
            pr = g.get("pr") or [0, 0]
            x = xc(i) - W * 0.34
            if pr[0] and pr[0] >= 0.1:
                cl = "f5" if (g.get("pn") or 0) >= 0.5 else "f1"
                r.append(f'<rect class="{cl}" x="{x:.1f}" y="{y(pr[0]):.1f}" width="{W * 0.68:.1f}" height="{y(0) - y(pr[0]):.1f}" rx="2"><title>{f(pr[0], 1)} mm</title></rect>')
            if pr[1] and pr[1] > (pr[0] or 0) + 0.2:
                r.append(f'<line class="wk" x1="{x + 4:.1f}" x2="{x + W * 0.68 - 4:.1f}" y1="{y(pr[1]):.1f}" y2="{y(pr[1]):.1f}"/>')
            pp = g.get("pp")
            if pp is not None and pp >= 0.3:
                r.append(f'<text x="{xc(i):.1f}" y="{y(max(pr[1] or 0, pr[0] or 0)) - 4:.1f}" text-anchor="middle" class="m">{pp * 100:.0f}%</text>')
        return "".join(r)
    topp = max([(g.get("pr") or [0, 0])[1] or 0 for g in gs] + [4])
    a3, b3, p3 = scala(0, topp, 4)
    p_ = pannello(150, a3, b3, p3, "mm", corpo_p, ytop=18)
    pun = "".join(f'<text x="{xc(i):.1f}" y="12" text-anchor="middle" class="m" style="fill:var(--{["bad", "warn", "ok"][g["liv"]]})">{"●" * (g["liv"] + 1)}</text>' for i, g in enumerate(gs) if g.get("liv") is not None)
    ic = "".join(f'<text x="{xc(i):.1f}" y="20" text-anchor="middle" style="font-size:20px">{icona_ins(g, None)}</text>' for i, g in enumerate(gs))
    nubi = "".join(f'<rect x="{SXg + i * W + 1}" y="0" width="{W - 2}" height="14" style="fill:var(--fog);fill-opacity:{.06 + .8 * g["nu"] / 100:.2f}"/>' for i, g in enumerate(gs) if g.get("nu") is not None)
    icone_ = f'<svg width="{larg}" height="26" viewBox="0 0 {larg} 26" role="img">{ic}</svg>'
    nubi_ = f'<svg width="{larg}" height="16" viewBox="0 0 {larg} 16" role="img">{nubi}</svg>'
    cima = f'<svg width="{larg}" height="16" viewBox="0 0 {larg} 16" role="img">{pun}</svg>'
    return (f'<div class="card sett g14"><h2>{tr("g14")}{grande()}</h2><p class="note" style="margin:-4px 0 6px">{tr("g14_n")}</p><p class="note lato">↔ {tr("scorri_")}</p><div class="scorri">'
            f'{cima}{icone_}<span class="gt">{tr("g14_t")}</span>{t_}<div class="leg"><i style="background:var(--c2)"></i>{tr("g14_max")}<i style="background:var(--c1)"></i>{tr("g14_min")}</div>'
            f'<span class="gt">{tr("g14_v")}</span>{v_}<div class="leg"><i style="background:var(--c1)"></i>{tr("l_vento")}<i style="background:var(--warn)"></i>{tr("l_raff")}</div><span class="gt">{tr("g14_p")}</span>{p_}'
            f'<div class="leg"><i style="background:var(--c1)"></i>{tr("l_pioggia")}<i style="background:var(--c5)"></i>{tr("l_neve")}</div><span class="gt">{tr("g14_c")}</span>{nubi_}</div></div>')


def tabella(teste, righe):
    return "<table><tr>" + "".join(f"<th>{e(t)}</th>" for t in teste) + "</tr>" + "".join(righe) + "</table>"


def giorni(ore):
    per = {}
    for o in ore:
        per.setdefault(loc(o["t"]).date(), []).append(o)
    righe = []
    for d, v in list(per.items())[:6]:
        if len(v) < 6:
            continue
        t = [o["T"] for o in v if o["T"] is not None]
        righe.append(f"<tr><td>{GIORNI[d.weekday()]} {d.day}</td><td>{f(min(t))}° / {f(max(t))}°</td>"
                     f"<td>{f(sum((o['pr'] or 0) for o in v if o['fase'] != 'neve'))}</td><td>{f(sum(o['neve_cm'] or 0 for o in v))}</td>"
                     f"<td>{f(max((o['raffica'] or 0) for o in v))}</td><td>{sum(1 for o in v if (o['nube'] or 0) >= 0.5)}</td>"
                     f"<td>{min(o['n'] for o in v)}</td></tr>")
    return tabella(tr("g_h"), righe)


def orario(ore):
    r = []
    for o in ore[:48]:
        l = loc(o["t"])
        fen = tr("fen").get(o["fase"], "") if (o["pr"] or 0) >= 0.1 else ""
        r.append(f"<tr><td>{GIORNI[l.weekday()]} {l.day}, {l.hour}:00</td><td>{f(o['T'], 1)}</td><td>{f(o['T10'])}…{f(o['T90'])}</td><td>{f(o['UR'])}</td>"
                 f"<td>{f(o['pr'], 1)} {fen}</td><td>{f(o['vento'])} / {f(o['raffica'])} {card_dir(o['dir'])}</td><td>{f((o['nube'] or 0) * 100)}%</td></tr>")
    return tabella(tr("o_h"), r)


def di_giorno(t):
    """Sole sopra l'orizzonte? Calcolo approssimato per la regione (49,5 N, 21 E), basta per scegliere l'icona."""
    n = t.timetuple().tm_yday
    decl = math.radians(-23.44 * math.cos(2 * math.pi * (n + 10) / 365))
    ang = math.radians(15 * (t.hour + t.minute / 60 + 21.0 / 15 - 12))
    fi = math.radians(49.5)
    return math.sin(fi) * math.sin(decl) + math.cos(fi) * math.cos(decl) * math.cos(ang) > 0


def icona(o):
    t = dt.datetime.fromisoformat(o["t"])
    if (o["pr"] or 0) >= 0.2:
        return "🌨️" if o["fase"] in ("neve", "mista") else "🌧️"
    if (o["nube"] or 0) >= 0.5:
        return "🌫️"
    g = di_giorno(t)
    n = o["nuv"] if o["nuv"] is not None else 50
    if n >= 80:
        return "☁️"
    if n >= 35:
        return "⛅" if g else "☁️"
    return "☀️" if g else "🌙"


def freccia(d, extra=""):
    """Freccia che punta dove va il vento (la direzione dei dati e' quella da cui arriva)."""
    if d is None:
        return ""
    return f'<span class="fr" {extra} style="transform:rotate({(d + 180) % 360:.0f}deg)" aria-hidden="true">↑</span>'


def tessere(ore):
    """Sei momenti in ordine, uno sotto l'altro: adesso, poi le 7, le 13 e le 19 locali. Le unita' stanno nell'intestazione."""
    scelte = [0] + [k for k in range(2, len(ore)) if loc(ore[k]["t"]).hour in (7, 13, 19)][:5]
    d0 = loc(ore[0]["t"]).date()
    out, prima = [], None
    for k in scelte:
        o = ore[k]
        l = loc(o["t"])
        dist = (l.date() - d0).days
        giorno = tr("oggi") if dist == 0 else (tr("domani") if dist == 1 else f"{GIORNI[l.weekday()]} {l.day}.{l.month:02d}")
        ora_ = tr("ora") if k == 0 else tr("alle", h=f"{l.hour}:00")
        gelo = ' class="gelo"' if o["T"] is not None and o["T"] <= 0 else ""
        out.append(f'<tr{" class=nuovo" if prima is not None and giorno != prima else ""}><th scope="row"><b>{giorno}</b> {ora_}</th><td class="ti">{icona(o)}</td><td class="tt"><span{gelo}>{f(o["T"])}°</span></td>'
                   f'<td><b>{f(o["vento"])}</b> {freccia(o["dir"])}</td><td><b>{f(o["raffica"])}</b></td></tr>')
        prima = giorno
    return (f'<div class="card tes"><table><thead><tr><th></th><th></th><th>°C</th><th>{tr("vento_k")}<br>km/h</th><th>{tr("raf_k")}<br>km/h</th></tr></thead><tbody>{"".join(out)}</tbody></table>'
            f'<p class="note">{tr("tes_nota")}</p></div>')


def grande():
    """Pulsante che allarga la banda laterale (solo tablet in orizzontale)."""
    return f'<button type="button" class="grande" data-a="{tr("allarga")}" data-b="{tr("stringi")}">{tr("allarga")}</button>'


def met_due(ore, passo):
    """Lo stesso meteogramma disegnato per la colonna stretta e per quella larga: cosi' le scritte restano della stessa misura."""
    return f'<div class="mgs">{meteogramma(ore, passo)}</div><div class="mgl">{meteogramma(ore, passo, 780)}</div>'


def blocco_adesso(ris):
    a, ore, q = ris.get("adesso"), ris["ore"], ris["quota"]
    p = []
    o0 = ore[0] if ore else None
    # il vento per primo: e' la cosa che cambia di piu' e che si sente di piu'
    ogni = [[o["t"], f(o["T"], 1), tr("modelli_ora", t=f(o["T"], 1), a=f(o["T10"], 1), b=f(o["T90"], 1), v=f(o["vento"]), r=f(o["raffica"]), d=card_dir(o["dir"])),
             f(o["vento"]), f(o["raffica"]), card_dir(o["dir"]), (o["dir"] + 180) % 360 if o["dir"] is not None else 0] for o in ore[:12]]
    if o0:
        p.append(f'<div class="vv"><div class="big"><span data-ora-v>{f(o0["vento"])}</span> <small>km/h</small></div>'
                 f'<div class="kv"><span class="fr" data-ora-fr style="transform:rotate({((o0["dir"] or 0) + 180) % 360:.0f}deg);font-size:1.6rem">↑</span> '
                 f'<b data-ora-d>{card_dir(o0["dir"])}</b><br>{tr("raf_k")} <b data-ora-r>{f(o0["raffica"])}</b> km/h</div></div>')
    if a and a.get("T_stima") is not None:
        p.append(f'<div class="ora" style="margin-top:10px"><div class="t2">{f(a["T_stima"], 1)}°</div><div class="kv">{tr("stima")}<br>'
                 f'({e(", ".join(a["T_stima_da"][:5]))})</div></div>')
    elif o0:
        p.append(f'<div class="ora" style="margin-top:10px"><div class="t2" data-ora-t>{f(o0["T"], 1)}°</div><div class="kv">{tr("dai_modelli")}</div></div>')
    p.append(f'<script type="application/json" class="ore-casa">{json.dumps(ogni, ensure_ascii=False)}</script>')
    righe = []
    if o0:
        righe.append('<span data-ora-m>' + tr("modelli_ora", t=f(o0["T"], 1), a=f(o0["T10"], 1), b=f(o0["T90"], 1), v=f(o0["vento"]), r=f(o0["raffica"]), d=card_dir(o0["dir"])) + '</span>')
    cs = ris.get("corr_staz")
    if cs is not None and abs(cs) >= 0.5:
        righe.append(tr("corr_staz", c=("+" if cs > 0 else "−") + f(abs(cs), 1)))
    if a and a.get("base_nubi") is not None:
        b = a["base_nubi"]
        nome = e(a["base_da"]["nome"])
        righe.append(tr("base_sotto", b=f(b), st=nome) if b <= q + 25 else tr("base_sopra", b=f(b), d=f(b - q), st=nome))
    if a and a.get("nebbia_valle"):
        bd = a["base_da"]
        righe.append(tr("nebbia_valle", st=e(bd["nome"]), z=f(bd["quota"]), u=f(bd["UR"])))
    if a and a.get("grad_oss") is not None:
        st = tr("inv") if a.get("inversione") and a["grad_oss"] > 0 else (tr("stab") if a["grad_oss"] > -3 else tr("mix"))
        gd = a["grad_da"]
        righe.append(tr("grad", g=f(a["grad_oss"], 1), s=st, a=e(gd[0]), za=f(gd[1]), c=e(gd[2]), zc=f(gd[3])))
    p.append('<p class="kv">' + "<br>".join(righe) + "</p>")
    if a:
        t = [f"<tr><td>{e(s['nome'])}</td><td>{f(s['quota'])} m</td><td>{f(s['T'], 1)}°</td><td>{f(s['UR'])}%</td>"
             f"<td>{f(s['vento_kmh'])} {card_dir(s['dir'])}</td></tr>" for s in a["stazioni"]]
        ora = a["stazioni"][0].get("ora") or ""
        p.append(f"<details><summary>{tr('stazioni', h=e(ora[11:16]))}</summary>{tabella(tr('st_h'), t)}</details>")
    return "".join(p)


def meteogramma(ore, passo, larg=360):
    """Un grafico unico, con lo stesso asse del tempo per tutto: icone, temperatura, precipitazione, vento e raffiche, nubi, pressione.
    passo = ore per casella (1 per le 48 ore, 3 per i 6 giorni). Tutto entra nella larghezza del telefono."""
    X0, X1 = 26, larg - 6
    n = len(ore) // passo
    p = (X1 - X0) / n
    g = []
    for i in range(n):
        v = ore[i * passo:(i + 1) * passo]
        o = v[len(v) // 2]
        val = lambda k: [x[k] for x in v if x.get(k) is not None]
        md = lambda k: sum(val(k)) / len(val(k)) if val(k) else None
        pr = sum(val("pr"))
        g.append({"l": loc(v[0]["t"]), "o": {**o, "pr": pr / len(v)}, "T": md("T"), "a": min(val("T10") or [None]) if val("T10") else None, "b": max(val("T90")) if val("T90") else None,
                  "pr": pr, "sn": sum(val("neve_cm")), "v": md("vento"), "r": max(val("raffica")) if val("raffica") else None, "d": o["dir"], "nuv": md("nuv"), "p": md("p"),
                  "neve": sum(x["pr"] or 0 for x in v if x["fase"] in ("neve", "mista")) > pr / 2})
    xc = lambda i: X0 + (i + .5) * p
    s = []
    t_ = lambda x, y, tx, c="", a="middle": f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}"{(" class=" + chr(34) + c + chr(34)) if c else ""}>{tx}</text>'
    Y = {"ic": 34, "T": (62, 158), "P": (182, 232), "V": (256, 332), "F": 346, "N": (366, 378), "H": (400, 440)}
    FINE = 444
    # notte e giorni
    i = 0
    while i < n:
        if not di_giorno(dt.datetime.fromisoformat(g[i]["o"]["t"])):
            j = i
            while j < n and not di_giorno(dt.datetime.fromisoformat(g[j]["o"]["t"])):
                j += 1
            s.append(f'<rect x="{X0 + i * p:.1f}" y="18" width="{(j - i) * p:.1f}" height="{FINE - 18}" class="notte"/>')
            i = j
        else:
            i += 1
    for i, q in enumerate(g):
        h = q["l"].hour
        x = X0 + i * p
        if h < passo and i > 0:
            s.append(f'<line class="dy" x1="{x:.1f}" x2="{x:.1f}" y1="4" y2="{FINE}"/>')
        if (h < passo or i == 0) and (n - i) * p > 40 and not (i == 0 and any(z["l"].hour < passo for z in g[1:int(46 / p) + 1])):
            s.append(t_(x + 3, 12, f"{GIORNI[q['l'].weekday()]} {q['l'].day}", "gm", "start"))
        if passo == 1 and h % (3 if larg > 500 else 6) == 0:
            s.append(t_(x, FINE + 12, f"{h:02d}"))
        if passo > 1 and 12 <= h < 12 + passo:
            s.append(t_(xc(i), FINE + 12, f"{GIORNI[q['l'].weekday()]}"))
    ogni = max(1, round(26 / p))
    for i in range(ogni // 2, n, ogni):
        s.append(f'<text x="{xc(i):.1f}" y="{Y["ic"] + 5}" text-anchor="middle" class="em">{icona(g[i]["o"])}</text>')

    def asse(nome, lo, hi, minimo, titolo, zero=False):
        a, b, ps = scala(lo, hi, minimo)
        while (b - a) / ps > (Y[nome][1] - Y[nome][0]) / 13:
            ps *= 2
            a, b = math.floor(a / ps) * ps, math.ceil(b / ps) * ps
        y0, y1 = Y[nome]
        y = lambda v: y1 - (v - a) / (b - a) * (y1 - y0)
        v = a
        while v <= b + 1e-9:
            s.append(f'<line class="{"zero" if zero and v == 0 else "gr"}" x1="{X0}" x2="{X1}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>' + t_(X0 - 4, y(v) + 4, f(v), "", "end"))
            v += ps
        s.append(t_(X0, y0 - 6, titolo, "tm", "start"))
        return y
    linea_ = lambda k, y, c: f'<polyline class="{c}" points="{" ".join(f"{xc(i):.1f},{y(q[k]):.1f}" for i, q in enumerate(g) if q[k] is not None)}"/>'
    # temperatura: rossa sopra zero, blu sotto
    y = asse("T", min(q["a"] for q in g if q["a"] is not None), max(q["b"] for q in g if q["b"] is not None), 6, tr("m_t"), True)
    su = " ".join(f"{xc(i):.1f},{y(q['b']):.1f}" for i, q in enumerate(g) if q["b"] is not None)
    giu = " ".join(f"{xc(i):.1f},{y(q['a']):.1f}" for i, q in reversed(list(enumerate(g))) if q["a"] is not None)
    s.append(f'<polygon points="{su} {giu}" class="bt"/>')
    uid = f"{L}{passo}_{larg}"
    s.append(f'<defs><clipPath id="c{uid}"><rect x="0" y="0" width="{larg}" height="{y(0):.1f}"/></clipPath><clipPath id="f{uid}"><rect x="0" y="{y(0):.1f}" width="{larg}" height="600"/></clipPath></defs>')
    s.append(f'<g clip-path="url(#c{uid})">{linea_("T", y, "l2")}</g><g clip-path="url(#f{uid})">{linea_("T", y, "l1")}</g>')
    # precipitazione
    y = asse("P", 0, max([q["pr"] for q in g] + [2 if passo == 1 else 4]), 2, tr("m_p", h=passo if passo > 1 else ""))
    for i, q in enumerate(g):
        if q["pr"] >= 0.1:
            s.append(f'<rect class="{"f5" if q["neve"] else "f1"}" x="{xc(i) - p * .42:.1f}" y="{y(q["pr"]):.1f}" width="{p * .84:.1f}" height="{y(0) - y(q["pr"]):.1f}"/>')
    # vento
    y = asse("V", 0, max([q["r"] or 0 for q in g] + [30]), 20, tr("m_v"))
    s.append(linea_("r", y, "l2 rf") + linea_("v", y, "l1 vm"))
    og = max(1, round(21 / p))
    for i in range(og // 2, n, og):
        if g[i]["d"] is not None:
            s.append(f'<path d="M0,-6L3.6,5L0,2.6L-3.6,5Z" class="fv" transform="translate({xc(i):.1f},{Y["F"]}) rotate({(g[i]["d"] + 180) % 360:.0f})"/>')
    # nubi
    s.append(t_(X0, Y["N"][0] - 3, tr("m_c"), "tm", "start"))
    for i, q in enumerate(g):
        if q["nuv"] is not None:
            s.append(f'<rect class="nb" x="{X0 + i * p:.1f}" y="{Y["N"][0]}" width="{p + .3:.1f}" height="12" style="fill-opacity:{.06 + .8 * q["nuv"] / 100:.2f}"/>')
    # pressione
    pp = [q["p"] for q in g if q["p"] is not None]
    if pp:
        y = asse("H", min(pp), max(pp), 10, tr("m_pr"))
        s.append(linea_("p", y, "lp"))
    s.append(f'<line class="cur" x1="0" x2="0" y1="18" y2="{FINE}" style="display:none"/>')
    voci = []
    for q in g:
        fine = (q["l"] + dt.timedelta(hours=passo)).hour
        voci.append(f"<b>{GIORNI[q['l'].weekday()]} {q['l'].day}, {q['l'].hour:02d}{':00' if passo == 1 else f'–{fine:02d}'}</b> {f(q['T'])}° · "
                    + (f"{f(q['pr'], 1)} mm" + (f" ({f(q['sn'], 1)} cm ❄)" if q["sn"] >= .1 else "") if q["pr"] >= .1 else "0 mm")
                    + f" · {f(q['v'])}/{f(q['r'])} km/h {card_dir(q['d'])}" + (f" · {f(q['p'])} hPa" if q["p"] is not None else ""))
    dati = json.dumps({"w": larg, "x": X0, "p": p, "v": voci}, ensure_ascii=False).replace("</", "<\\/")
    leg = (f'<div class="leg2"><span><i style="background:var(--c1)"></i>{tr("l_pioggia")}</span><span><i style="background:var(--c5)"></i>{tr("l_neve")}</span>'
           f'<span><i class="ln" style="background:var(--ok)"></i>{tr("l_vento")}</span><span><i class="ln" style="background:var(--warn)"></i>{tr("l_raff")}</span><span>{tr("m_band")}</span></div>')
    return (f'<div class="mg"><div class="mgv">{voci[0]}</div><svg viewBox="0 0 {larg} {FINE + 16}" role="img">{"".join(s)}</svg>{leg}'
            f'<script type="application/json">{dati}</script></div>')


def corpo(ris, l, mappa):
    lingua(l)
    ore = ris["ore"]
    gen = dt.datetime.fromisoformat(ris["generato_utc"]).astimezone(FUSO)
    og = (ris.get("prima") or []) + ore[:ORE_GRAF]
    n24 = ris.get("neve24")
    prima = [("w", tr("neve24", c=f(n24)))] if n24 is not None and n24 >= 0.5 else []
    av = "".join(f'<li class="{c}">{t}</li>' for c, t in prima + avvisi(ore)) or f"<li>{tr('nessun')}</li>"
    letta = ris.get("previsioni_lette_utc")
    letta = dt.datetime.fromisoformat(letta).astimezone(FUSO).strftime("%d.%m %H:%M") if letta else "?"
    grafici = ""
    if len(og) >= 12:
        grafici = (f'<div class="card"><details><summary>{tr("det72")}</summary><h2 style="margin-top:10px">{tr("grafici", n=min(len(ore), ORE_GRAF))}</h2><div class="scorri">'
                   f'<span class="gt">{tr("g_t")} <small>{tr("g_t2")}</small></span>{g_temp(og)}'
                   f'<span class="gt">{tr("g_p")} <small>{tr("g_p2")}</small></span>{g_prec(og)}'
                   f'<div class="leg"><i style="background:var(--c1)"></i>{tr("l_pioggia")}<i style="background:var(--c5)"></i>{tr("l_neve")}</div>'
                   f'<span class="gt">{tr("g_n")} <small>{tr("g_n2")}</small></span>{g_nube(og)}'
                   f'<span class="gt">{tr("g_f")} <small>{tr("g_f2")}</small></span>{g_valle(og)}'
                   f'<span class="gt">{tr("g_v")}</span>{g_vento(og)}'
                   f'<div class="leg"><i style="background:var(--c2)"></i>{tr("l_raff")}<i style="background:var(--c1)"></i>{tr("l_vento")}</div>'
                   f'</div></details></div>')
    nm = len(ris["modelli"])
    met = ""
    if len(ore) >= 48:
        met = f'<div class="card"><h2>{tr("m48")}{grande()}</h2><p class="note qs">{tr("m_n", n=nm)}</p>{met_due(ore[:48], 1)}</div>'
    if len(ore) >= 144:
        met += f'<div class="card"><h2>{tr("m6")}{grande()}</h2>{met_due(ore[:144], 3)}</div>'
    contee = {"a": "1205", "b": "1821,1801"}.get(SITO, "")
    anno = gen.year
    est = lambda k, tit, nota: f'<div class="card q"><h2>{tr(tit)}</h2><div data-q="{k}">…</div><p class="note">{tr(nota, a=anno) if "{a}" in TR[L][nota] else tr(nota)}</p></div>'
    allerte = (f'<div class="card q"><h2>{tr("q_all")}</h2><h3>{tr("q_imgw")}</h3><div data-q="allerte" data-c="{contee}" data-n="{ {"a": "gorlicki", "b": "leski, bieszczadzki"}.get(SITO, "") }">…</div>'
               f'<p class="note"><a href="https://meteo.imgw.pl/" target="_blank" rel="noopener">{tr("q_link")}</a></p><h3>{tr("q_nostre")}</h3><ul class="chips">{av}</ul></div>') if mappa else f'<div class="card"><h2>{tr("h48")}</h2><ul class="chips">{av}</ul></div>'
    quadro = est("fulmini", "q_ful", "q_ful_n") + est("satellite", "q_sat", "q_sat_n") + est("fronti", "q_fro", "q_fro_n") if mappa else ""
    suolo = next((o.get("suolo_cm") for o in ore[:3] if o.get("suolo_cm") is not None), None)
    neve_ = (f'<div class="card sett"><h2>{tr("q_neve")}</h2><p class="kv">{tr("neve_ora", c=f(suolo)) if suolo is not None else tr("neve_no")}</p>'
             + (f'<button type="button" class="mostra" data-mostra="16">❄ {tr("mostra")}</button>' if mappa else "")
             + (f'<span class="gt" style="display:block">{tr("neve_7")}</span>{con_passo(2.2, 30, 6, g_neve_cum, ore[:144])}' if len(ore) >= 48 else "") + "</div>")
    lungo = ris.get("lungo")
    settimana_ = f'<div class="card"><h2>{tr("sett2" if lungo else "sett")}</h2><p class="note" style="margin:-4px 0 10px">{tr("sett2_n" if lungo else "sett_n")}</p>{settimana(ore, lungo)}</div>' if len(ore) >= 24 else ""
    settimana_ += tendenza(lungo) if len(ore) >= 24 else ""
    met += g14(lungo, ore) if len(ore) >= 24 else ""
    mm = NOMI_MODELLI.get(mappa[min(mappa, key=int)]["campi"].get("modello"), "–") if mappa else "–"
    note = "".join(f"<li>{n.format(mm=mm)}</li>" for n in tr("note")[: 5 if mappa else 4])
    nevec = f'<div class="card nvcard"><h2>❄ {tr("nv_tit")}{grande()}</h2><div class="nevec"></div></div>' if ris.get("neve") and mappa else ""
    if nevec:
        neve_ = ""
    return f"""<script>function oraVera(){{document.querySelectorAll('script.ore-casa').forEach(sc=>{{const L=JSON.parse(sc.textContent),d=new Date(),k=d.toISOString().slice(0,13)+':00';let r=null;for(const x of L)if(x[0]<=k)r=x;if(!r)return;const c=sc.closest('.card')||sc.parentNode;const b=c.querySelector('[data-ora-t]'),m=c.querySelector('[data-ora-m]');if(b)b.textContent=r[1]+'°';if(m)m.innerHTML=r[2];const q=x=>c.querySelector(x);if(q('[data-ora-v]')){{q('[data-ora-v]').textContent=r[3];q('[data-ora-r]').textContent=r[4];q('[data-ora-d]').textContent=r[5];q('[data-ora-fr]').style.transform='rotate('+r[6]+'deg)'}}}})}}addEventListener('load',oraVera);setInterval(oraVera,600000);
function alAdesso(){{document.querySelectorAll('.scorri').forEach(d=>{{const a=d.querySelector('line.adesso');if(a)d.scrollLeft=Math.max(0,+a.dataset.x-70)}})}}addEventListener('load',alAdesso)</script>
<div class="lng" data-l="{l}">
<h1>{e(CFG['titolo'][l])} · {f(ris['quota'])} m</h1>
<p class="sub">{tr('sub', g=GIORNI[gen.weekday()], d=gen.strftime('%d.%m'), h=gen.strftime('%H:%M'), l=letta, n=len(ris['modelli']))}</p>
{tessere(ore)}
{nevec}
<div class="card"><h2>{tr('adesso')}</h2>{blocco_adesso(ris)}</div>
{met}
{allerte}
{quadro}
{neve_}
{settimana_}
{grafici}
<div class="card"><details><summary>{tr('tab_dni')}</summary><div class="scorri">{giorni(ore)}</div></details></div>
<div class="card"><details><summary>{tr('orario')}</summary><div class="scorri">{orario(ore)}</div></details></div>
<div class="card"><h2>{tr('leggere')}</h2><ul class="note">{note}</ul><p class="note">{tr('fonti', m=e(', '.join(ris['modelli'])))}</p></div>
</div>"""


# ---------------- mappa ----------------
_QUI = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
CSS_MAPPA = open(__import__("os").path.join(_QUI, "mappa.css"), encoding="utf-8").read()
JS_MAPPA = open(__import__("os").path.join(_QUI, "mappa.js"), encoding="utf-8").read().rstrip()
assert JS_MAPPA.endswith("})();")
JS_MAPPA = JS_MAPPA[:-5] + open(__import__("os").path.join(_QUI, "neve.js"), encoding="utf-8").read() + "\n})();"


def svg_mappa(ris, mappa, lato):
    """Etichette sopra la carta: stazioni vere con la temperatura, paesi, cime, e la casa al centro."""
    p = []
    presi = [(0.40, 0.46, 0.60, 0.515)]  # riquadri gia' occupati: la casa e la sua scritta
    fiumi = []
    for i, fl in enumerate(mappa["base"].get("nomi_fiumi", [])):
        d = "M" + " L".join(f"{x * 1000:.0f} {y * 1000:.0f}" for x, y in fl["p"])
        fiumi.append(f'<path id="f{lato}_{i}" d="{d}" fill="none"/><text class="fi" dy="-7"><textPath href="#f{lato}_{i}" startOffset="50%" text-anchor="middle">{e(fl["n"])}</textPath></text>')
    def posto(x, y, testo, largo):
        """Riquadro della scritta, a destra del punto o a sinistra se non ci sta. None se si sovrappone."""
        w = len(testo) * largo + 0.03
        for verso in (1, -1):
            x0, x1 = (x - 0.012, x + w) if verso > 0 else (x - w, x + 0.012)
            r = (x0, y - 0.024, x1, y + 0.024)
            if x0 > 0.005 and x1 < 0.995 and 0.03 < y < 0.975 and all(r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3] for q in presi):
                presi.append(r)
                return verso
        return None
    # sulla carta larga (mezza Polonia) le stazioni si affollerebbero intorno alla casa e coprirebbero le citta'
    for s in ([] if int(lato) > 300 else sorted(ris.get("mappa_stazioni", {}).get(lato, []), key=lambda s: s.get("T") is None)):
        x, y = s["x"], s["y"]
        if s.get("T") is not None:
            testo = f'{s["n"]} {f(s["T"], 1)}°'
            v = posto(x, y, testo, 0.0128)
            if v:
                p.append(f'<circle cx="{x * 1000:.0f}" cy="{y * 1000:.0f}" r="8" fill="#fffdf5" stroke="#14140f" stroke-width="3"/>'
                         f'<text class="st" data-a="{x * 1000:.0f} {y * 1000:.0f}" x="{x * 1000 + 14 * v:.0f}" y="{y * 1000 + 8:.0f}" text-anchor="{"start" if v > 0 else "end"}">{e(testo)}</text>')
        else:
            v = posto(x, y, s["n"], 0.0108)
            if v:
                p.append(f'<circle cx="{x * 1000:.0f}" cy="{y * 1000:.0f}" r="4" fill="#33332c"/>'
                         f'<text class="pi" data-a="{x * 1000:.0f} {y * 1000:.0f}" x="{x * 1000 + 12 * v:.0f}" y="{y * 1000 + 7:.0f}" text-anchor="{"start" if v > 0 else "end"}">{e(s["n"])}</text>')
    for c in mappa["base"].get("paesi", []):
        cl = {1: "pi mi", 0: "pi", -1: "pi fr"}.get(c.get("c", 0), "pi")
        v = posto(c["x"], c["y"], c["n"], 0.017 if c.get("c") == 1 else 0.013)
        if v:
            p.append(f'<circle cx="{c["x"] * 1000:.0f}" cy="{c["y"] * 1000:.0f}" r="{5 if c.get("c") == 1 else 4}" fill="none" stroke="#2a2118" stroke-width="2.5"/>'
                     f'<text class="{cl}" data-a="{c["x"] * 1000:.0f} {c["y"] * 1000:.0f}" x="{c["x"] * 1000 + 12 * v:.0f}" y="{c["y"] * 1000 + 8:.0f}" text-anchor="{"start" if v > 0 else "end"}">{e(c["n"])}</text>')
    for c in mappa["base"].get("cime", []):
        testo = f'{c["n"]} {c["q"]}'
        v = posto(c["x"], c["y"], testo, 0.0108)
        if v:
            p.append(f'<path d="M{c["x"] * 1000 - 9:.0f} {c["y"] * 1000 + 7:.0f}l9 -15l9 15z" fill="#5a3d1e"/>'
                     f'<text class="ci" data-a="{c["x"] * 1000:.0f} {c["y"] * 1000:.0f}" x="{c["x"] * 1000 + 14 * v:.0f}" y="{c["y"] * 1000 + 7:.0f}" text-anchor="{"start" if v > 0 else "end"}">{e(testo)}</text>')
    casa = ('<g transform="translate(500 500)"><circle r="9" fill="#c0392b" stroke="#fffdf5" stroke-width="4"/>'
            '<text class="casa-t" data-a="0 0" x="0" y="-20" text-anchor="middle"></text></g>')
    return (f'<svg data-k="{lato}" viewBox="0 0 1000 1000" preserveAspectRatio="none">{"".join(fiumi)}{"".join(p)}{casa}'
            '<g class="sg" visibility="hidden"><circle r="13" fill="none" stroke="#fffdf5" stroke-width="6"/><circle r="13" fill="none" stroke="#14140f" stroke-width="2.5"/></g></svg>')


def blocco_mappa(ris, mappe):
    chiavi = sorted(mappe, key=lambda k: -int(k))
    primo = mappe[chiavi[0]]["campi"]
    suolo = next((o.get("suolo_cm") for o in ris["ore"][:3] if o.get("suolo_cm") is not None), None)
    dati = {"casa": CFG["casa"], "q": "https://raw.githubusercontent.com/giu-cloud/pogoda/radar/", "quota": round(ris["quota"]), "suolo": suolo, "neve": ris.get("neve"), "modello": NOMI_MODELLI.get(primo.get("modello"), primo.get("modello")), "k": chiavi, "nomi": NOMI_MODELLI,
            "rd": {"u": "https://raw.githubusercontent.com/giu-cloud/pogoda/radar/", "s": SITO} if any(int(k) >= 500 for k in chiavi) else None,
            "m": {k: {"n": m["base"]["n"], "dem": m["base"]["dem"], "c": m["campi"], "v": m.get("vento"), "md": m.get("manto"), "nv": m.get("neve"),
                "nm": NOMI_MODELLI.get(m["campi"].get("modello"), m["campi"].get("modello"))} for k, m in mappe.items()}}
    scale = "".join(f'<button type="button" data-k="{k}">{k} × {k} km</button>' for k in chiavi)
    strati_img = "".join(f'<img data-k="{k}" alt="" src="data:image/jpeg;base64,{mappe[k]["jpg"]}">' for k in chiavi)
    etichette = "".join(svg_mappa(ris, mappe[k], k) for k in chiavi)
    nascosto = ' hidden' if len(chiavi) < 2 else ''
    nord = ('<svg class="nord" viewBox="0 0 26 34"><path d="M13 2L20 22L13 18L6 22Z" fill="#222" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/>'
            '<text x="13" y="32" text-anchor="middle" style="font:700 10px system-ui;fill:#222;stroke:#fff;stroke-width:3px;paint-order:stroke">N</text></svg>')
    html_ = {
        "mw": (f'<div class="mw" id="mw"><div id="st">{strati_img}<canvas id="ov" width="150" height="150"></canvas><canvas id="rd" width="10" height="10" style="display:none"></canvas>{etichette}<div id="mk"></div></div>'
               f'<canvas id="lc"></canvas><canvas id="fk"></canvas><canvas id="pc"></canvas><div id="sint" style="display:none"></div>{nord}<div class="sb" id="sb"></div>'
               '</div>'),
        "barre": f'<div id="barre"><div class="strati" id="scale"{nascosto}>{scale}</div><div id="piu"></div></div>',
        "base": ('<div class="tempo"><button type="button" class="tb" id="pr" aria-label="-1 h">‹</button><button type="button" class="tb" id="play" aria-label="play">▶</button>'
                 '<button type="button" class="tb" id="nx" aria-label="+1 h">›</button><div class="cursore"><input type="range" id="cur" min="0" max="47" value="0" aria-label="czas"><div id="gg"></div></div></div>'
                 '<div class="tl" id="tl"></div><div class="leg" id="leg"></div>'),
    }
    js = JS_MAPPA.replace("__DATI__", json.dumps(dati, separators=(",", ":"))).replace("__TXT__", json.dumps(JS, ensure_ascii=False))
    return html_, js


def fonti():
    """EB Garamond (SIL Open Font License) incorporato: le scritte della carta non dipendono dalla rete."""
    import base64, os
    cart = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonti")
    gamme = {"latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2212",
             "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+2C60-2C7F,U+A720-A7FF"}
    out = ""
    for sub, gamma in gamme.items():
        for stile in ("normal", "italic"):
            f = os.path.join(cart, f"eb-garamond-{sub}-500-{stile}.woff2")
            if os.path.exists(f):
                b = base64.b64encode(open(f, "rb").read()).decode()
                out += (f"@font-face{{font-family:'Garamond Stara';font-style:{stile};font-weight:500;font-display:swap;"
                        f"src:url(data:font/woff2;base64,{b}) format('woff2');unicode-range:{gamma}}}")
    return out


def pagina(ris, mappa=None):
    mappa = {k: m for k, m in (mappa or {}).items() if m.get("base") and m.get("campi") and m.get("jpg")} or None
    corpi = "".join(corpo(ris, l, mappa) for l in ("pl", "it"))
    vsw = ('<div class="vsw" id="vsw" role="tablist"><button type="button" role="tab" data-v="m" aria-pressed="true">Mapa</button>'
           '<button type="button" role="tab" data-v="a" aria-pressed="false">Prognoza</button><button type="button" id="vneve" aria-label="śnieg / neve">❄</button></div>')
    lsw = '<div class="lsw"><button type="button" data-l="pl" aria-pressed="true">PL</button><button type="button" data-l="it" aria-pressed="false">IT</button></div>'
    testa = f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><title>{e(CFG['titolo']['pl'])}</title><style>{fonti() if mappa else ''}{CSS}{CSS_MAPPA}</style></head>"""
    if not mappa:
        js = JS_MAPPA.replace("__DATI__", "null").replace("__TXT__", json.dumps(JS, ensure_ascii=False))
        return f"""{testa}<body data-l="pl"><main>{lsw}{corpi}</main><script>{js}</script></body></html>"""
    mh, js = blocco_mappa(ris, mappa)
    return f"""{testa}<body data-l="pl" data-v="m" class="piena">
{mh['mw']}
<div id="testa"><div class="tt" id="tt"></div>{vsw}{lsw}</div>
{mh['barre']}
<div id="info" class="info"></div>
<div id="tira" role="separator" aria-orientation="vertical" tabindex="0" aria-label="szerokość / larghezza"><i>⟷</i></div><div id="cas"><div id="sotto"><div id="base">{mh['base']}</div></div><div class="altro" id="altro"><main>{corpi}</main></div></div>
<script>{js}</script></body></html>"""
