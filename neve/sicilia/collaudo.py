"""Apre la pagina pubblicata con un browser vero (telefono in piedi, tablet sdraiato), accende la neve, tocca la carta, apre il grafico.
  python3 neve/sicilia/collaudo.py CARTELLA [INDIRIZZO]      senza indirizzo: la pagina di prova e quella vera"""
import os, sys
from playwright.sync_api import sync_playwright
U = sys.argv[1]
BASE = "https://giu-cloud.github.io/pogoda/"
PAGINE = {"prova": BASE + "neve-sicilia/carta/", "sito": BASE + "sicilia/carta/"} if len(sys.argv) < 3 else {"pagina": sys.argv[2]}
os.makedirs(U, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for pag, nome, w, h, tel in [(k,) + v for k in PAGINE for v in (("telefono", 390, 844, True), ("tablet", 1280, 800, True))]:
        URL, nome = PAGINE[pag], pag + "_" + nome
        c = b.new_context(viewport=dict(width=w, height=h), device_scale_factor=2 if tel else 1, is_mobile=tel, has_touch=True, timezone_id="Europe/Rome", locale="it-IT")
        g = c.new_page(); er = []
        g.on("pageerror", lambda e: er.append(str(e)[:200])); g.on("response", lambda r: er.append(f"{r.status} {r.url[-70:]}") if r.status >= 400 else None)
        g.goto(URL, wait_until="load", timeout=60000); g.wait_for_timeout(6000)
        print(nome, "stato", g.evaluate("JSON.stringify([S.campo, NEVE.stato()])"), flush=True)
        if g.evaluate("S.campo!=='neve'"):
            g.evaluate("campo('neve')"); g.wait_for_timeout(2000)
        g.screenshot(path=f"{U}/{nome}_1.png")
        g.evaluate("NEVE.vaiMassimo()"); g.evaluate("map.setView([37.95,14.55],innerWidth>900?10.2:9.4,{animate:false})"); g.wait_for_timeout(6000); g.screenshot(path=f"{U}/{nome}_2.png")
        pieni = g.evaluate("(()=>{const c=tela.campo._c,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>60)n++;return Math.round(n/c.width/c.height*1000)/10})()")
        g.evaluate("map.setView([37.95,14.75],11.4,{animate:false})"); g.wait_for_timeout(4000)
        r = g.evaluate("(()=>{const r=document.getElementById('map').getBoundingClientRect();return [r.left+r.width*.5,r.top+r.height*.6]})()")
        g.touchscreen.tap(*r); g.wait_for_timeout(4000); g.screenshot(path=f"{U}/{nome}_3.png")
        bolla = g.evaluate("document.querySelector('.bolla')?.innerText.replace(/\\s+/g,' ')")
        g.click("#b-neve"); g.wait_for_timeout(4000); g.screenshot(path=f"{U}/{nome}_4.png")
        print(nome, f"carta colorata {pieni} %, tocco: {bolla}", "| grafico:", g.evaluate("document.querySelector('#neve-c .nvt')?.innerText"), g.evaluate("document.querySelectorAll('#neve-c .nb').length"), "barre", flush=True)
        g.evaluate("document.querySelector('#neve-c [data-e]').click()"); g.wait_for_timeout(1500); print(nome, "paesi:", g.evaluate("[...document.querySelectorAll('.nvel button')].slice(0,6).map(b=>b.innerText.replace(/\\s+/g,' ')).join(' | ')"), flush=True)
        print(nome, "errori:", er or "nessuno", flush=True); c.close()
    b.close()
