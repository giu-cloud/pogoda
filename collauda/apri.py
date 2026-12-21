"""Collaudo di sola lettura: apre le pagine pubblicate con un browser vero (telefono e tablet), stampa errori e stato,
e salva gli screenshot in una cartella (pubblicata poi su un ramo di servizio)."""
import sys, os, json, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://giu-cloud.github.io/pogoda/"
USCITA = sys.argv[1]
os.makedirs(USCITA, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome in ("fiodor", "nowica", "feodor"):
        url = BASE + nome + "/"
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "collauda"}), timeout=60)
            corpo = r.read()
            print(nome, "HTTP", r.status, "byte", len(corpo), r.headers.get("Content-Type"), flush=True)
        except Exception as e:
            print(nome, "ERRORE rete", type(e).__name__, e, flush=True)
        for vista, w, h, mobile in (("tel", 390, 844, True), ("tab", 1180, 820, False)):
            c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            pg = c.new_page()
            errs, falliti = [], []
            pg.on("pageerror", lambda e: errs.append("JS: " + str(e)[:300]))
            pg.on("console", lambda m: errs.append("console: " + m.text[:300]) if m.type == "error" else None)
            pg.on("requestfailed", lambda q: falliti.append(q.url[:120]))
            pg.on("response", lambda q: falliti.append(f"{q.status} {q.url[:120]}") if q.status >= 400 else None)
            try:
                pg.goto(url, wait_until="load", timeout=90000)
                pg.wait_for_timeout(5000)
                titolo = pg.title()
                dati = pg.evaluate("({scale: document.querySelectorAll('#scale button').length, corpo: document.body.innerText.length, ora: !!document.getElementById('tendina')})")
                print(nome, vista, "titolo:", titolo, dati, flush=True)
                pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}.png"))
                if vista == "tel" and nome != "feodor":
                    pg.goto(url + "#analisi", wait_until="load", timeout=90000)
                    pg.reload(wait_until="load")
                    pg.wait_for_timeout(4000)
                    n = pg.evaluate("({schede: document.querySelectorAll('.lng[data-l=pl] .gg7').length, ins: document.querySelectorAll('.lng[data-l=pl] .gg7.inc').length, tend: !!document.querySelector('.lng[data-l=pl] .tend'), g14: !!document.querySelector('.lng[data-l=pl] .g14'), strato: (document.getElementById('tendina')||{}).innerText})")
                    print(nome, "analisi:", n, flush=True)
                    pg.screenshot(path=os.path.join(USCITA, f"{nome}_analisi_alto.png"))
                    for i, sel in enumerate((".lng[data-l=pl] .sg7", ".lng[data-l=pl] .tend", ".lng[data-l=pl] .g14")):
                        el = pg.query_selector(sel)
                        if el:
                            el.scroll_into_view_if_needed()
                            el.screenshot(path=os.path.join(USCITA, f"{nome}_analisi_{i}.png"))
            except Exception as e:
                print(nome, vista, "NON SI APRE:", type(e).__name__, str(e)[:300], flush=True)
            for e in errs[:8]:
                print("   ", nome, vista, e, flush=True)
            for f in falliti[:8]:
                print("   ", nome, vista, "richiesta fallita:", f, flush=True)
            c.close()
    b.close()
