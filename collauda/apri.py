"""Collaudo di sola lettura: apre le pagine pubblicate con un browser vero (telefono e tablet), stampa errori e stato,
e salva gli screenshot in una cartella (pubblicata poi su un ramo di servizio)."""
import sys, os, json, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://giu-cloud.github.io/pogoda/"
USCITA = sys.argv[1]
os.makedirs(USCITA, exist_ok=True)
def memoria(pg, nome, vista):
    """Sceglie neve a terra sulla carta da 20 km, chiude e riapre: deve ritrovare tutto."""
    leggi = "[...document.querySelectorAll('#piu .att')].map(b=>b.dataset.s).join()+' su '+document.querySelector('#scale button[aria-pressed=true]').dataset.k+' km, ora '+document.getElementById('cur').value"
    pg.evaluate("document.querySelector('#scale button[data-k=\"20\"]').click();document.querySelector('#piub').click();document.querySelector('#piul .voce[data-s=\"16\"]').click();document.querySelector('#piub').click()")
    pg.evaluate("(()=>{const c=document.getElementById('cur');c.value=+c.value+20;c.dispatchEvent(new Event('input',{bubbles:true}))})()"); pg.wait_for_timeout(900)
    prima = pg.evaluate(leggi); pg.reload(wait_until="load"); pg.wait_for_timeout(2500); dopo = pg.evaluate(leggi)
    print(nome, vista, "memoria:", prima, "->", dopo, "OK" if prima == dopo else "DIVERSO", flush=True)
    pg.evaluate("document.querySelector('#scale button').click();document.querySelector('#piub').click();document.querySelector('#soloB').click()"); pg.wait_for_timeout(800)


def valori(pg, nome, vista):
    """Accende e spegne i valori come farebbe un dito: per ognuno quanti pixel colora la mappa e quanti ne ha il radar; poi le frecce."""
    pieni = """(id)=>{const c=document.getElementById(id);if(getComputedStyle(c).display==='none')return -1;try{const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>20)n++;return n}catch(e){return 'illeggibile'}}"""
    def tocca(*ii):
        pg.click("#piub")
        for i in ii:
            pg.click(f'#piul .voce[data-s="{i}"]')
        pg.click("#piub")
        pg.wait_for_timeout(700)
    def stato():
        return f"colore {pg.evaluate(pieni, 'ov')} radar {pg.evaluate(pieni, 'rd')} [{pg.evaluate("document.querySelector('#leg .lt').innerText.replace(/\\s+/g,' ')")}]"
    # ogni carta si deve aprire, e ogni tocco deve aprire i valori del punto
    esiti = []
    for k in pg.evaluate("[...document.querySelectorAll('#scale button')].map(b=>b.dataset.k)"):
        pg.evaluate("k=>document.querySelector('#scale button[data-k=\"'+k+'\"]').click()", k); pg.wait_for_timeout(500)
        aperta = pg.evaluate("document.querySelector('#scale button[aria-pressed=true]').dataset.k")
        r = pg.evaluate("(()=>{const r=document.getElementById('mw').getBoundingClientRect();return [r.left+r.width*.4,r.top+r.height*.62]})()")
        tocchi = []
        for d in (0, 60):
            pg.mouse.click(r[0] + d, r[1] - d); pg.wait_for_timeout(150)
            tocchi.append(pg.evaluate("document.getElementById('info').classList.contains('on')&&document.getElementById('info').innerText.length>60"))
        if k in ("20", "7"): pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_{k}km.png"))
        pg.evaluate("document.getElementById('infox')&&document.getElementById('infox').click()")
        esiti.append(f"{k}: {'ok' if aperta == k else 'NON SI APRE'} tocchi {tocchi}")
    # neve: carta a terra sui 7 km, grafico nel punto toccato e alla casa
    pg.evaluate("document.querySelector('#scale button[data-k=\"7\"]').click()")
    pg.evaluate("document.querySelector('#piub').click();document.querySelector('#piul .voce[data-s=\"16\"]').click();document.querySelector('#piub').click()"); pg.wait_for_timeout(2500)
    pg.evaluate("(()=>{const c=document.getElementById('cur');c.value=+c.value+30;c.dispatchEvent(new Event('input',{bubbles:true}))})()"); pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_neve7.png"))
    pg.mouse.click(r[0], r[1]); pg.wait_for_timeout(300)
    testo = "(()=>{const e=[...document.querySelectorAll('.nevec')].find(x=>x.offsetParent);return e?e.querySelector('.nvf').innerText+' ['+e.querySelectorAll('.nb').length+' barre]':'MANCA IL GRAFICO'})()"
    print(nome, vista, "neve alla casa:", pg.evaluate(testo), flush=True)
    pg.evaluate("document.getElementById('nvqui').click()"); pg.wait_for_timeout(1200)
    print(nome, vista, "neve nel punto:", pg.evaluate(testo), flush=True)
    pg.evaluate("[...document.querySelectorAll('[data-nv=casa]')].find(x=>x.offsetParent).click()"); pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_neve.png"))
    pg.evaluate("[...document.querySelectorAll('[data-nv=\"7\"]')].find(x=>x.offsetParent).click()"); pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_neve_sett.png"))
    pg.evaluate("window.scrollTo(0,0);document.querySelector('#piub').click();document.querySelector('#soloB').click()"); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelector('#scale button').click()"); pg.wait_for_timeout(400)
    print(nome, vista, "carte:", " | ".join(esiti), flush=True)
    print(nome, vista, "apertura:", stato(), flush=True)
    tocca(17); print("   radar spento:", stato(), flush=True)
    tocca(17); print("   radar riacceso:", stato(), flush=True)
    for i in (6, 16, 11, 7):
        tocca(i); print(f"   valore {i}:", stato(), flush=True)
        if i == 6: pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_temp.png"))
        tocca(i)
    pg.click("#rdp"); pg.wait_for_timeout(2500); print("   animazione radar:", pg.evaluate("document.getElementById('rdt').innerText"), flush=True); pg.click("#rdp")
    pg.click("#piub"); pg.click('#piul [data-w="f"]'); pg.click("#piub"); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}_frecce.png"))
    pg.click("#piub"); pg.click('#piul [data-w="s"]'); pg.click("#piub"); pg.click("#piub"); pg.click("#soloB")


def phoenician(b, url):
    """Phoenician Forecast: telefono in verticale e in orizzontale, tablet; valori letti e tessere caricate."""
    for vista, w, h, mob in (("vert", 390, 844, True), ("oriz", 844, 390, True), ("tab", 1180, 820, False)):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob, locale="it-IT", timezone_id="Europe/Rome")
        pg = c.new_page()
        er, ko, nb = [], [], [0, 0]
        pg.on("pageerror", lambda e: er.append(str(e)[:300]))
        pg.on("response", lambda q: ko.append(f"{q.status} {q.url[-70:]}") if q.status >= 400 and "/r/" not in q.url and "/f/" not in q.url else None)
        pg.on("requestfinished", lambda q: nb.__setitem__(0, nb[0] + 1))
        pg.goto(url, wait_until="load", timeout=90000)
        pg.wait_for_timeout(7000)
        if vista == "vert":
            pg.click("#b-graf"); pg.wait_for_timeout(6000)
        print("phoenician", vista, pg.evaluate("""({ora: document.getElementById('ora').innerText, sotto: document.getElementById('sotto').innerText, righe: document.querySelectorAll('.riga u').length,
            bolla: (document.querySelector('.bolla')||{}).innerText, grafico: document.querySelectorAll('#svg rect').length, tessere: [...document.querySelectorAll('.leaflet-tile')].filter(i=>i.naturalWidth>1).length,
            modelli: Object.fromEntries(Object.entries(IDX.modelli).map(([k,m])=>[k,m.corsa])), largo: document.documentElement.scrollWidth-innerWidth})"""), "richieste", nb[0], "errori", er[:5], ko[:5], flush=True)
        pg.screenshot(path=os.path.join(USCITA, f"phoenician_{vista}.png"))
        c.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    phoenician(b, os.environ.get("PF_URL") or BASE + "phoenician/")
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
                dati = pg.evaluate("({scale: document.querySelectorAll('#scale button').length, corpo: document.body.innerText.length, accesi: [...document.querySelectorAll('#piu .att')].map(x=>x.innerText.trim()).join('+'), strato: (document.querySelector('.leg .lt')||{}).innerText, radar: (document.getElementById('rdt')||{}).innerText, largo: document.documentElement.scrollWidth - innerWidth})")
                print(nome, vista, "titolo:", titolo, dati, flush=True)
                pg.screenshot(path=os.path.join(USCITA, f"{nome}_{vista}.png"))
                if nome != "feodor":
                    valori(pg, nome, vista)
                    memoria(pg, nome, vista)
                if vista == "tel" and nome != "feodor":
                    pg.goto(url + "#analisi", wait_until="load", timeout=90000)
                    pg.reload(wait_until="load")
                    pg.wait_for_timeout(4000)
                    n = pg.evaluate("({schede: document.querySelectorAll('.lng[data-l=pl] .gg7').length, meteogrammi: document.querySelectorAll('.lng[data-l=pl] .mg svg').length, tend: !!document.querySelector('.lng[data-l=pl] .tend'), quadro: [...document.querySelectorAll('.lng[data-l=pl] [data-q]')].map(e=>e.dataset.q+': '+e.innerText.slice(0,70)).join(' | ')})")
                    print(nome, "colonna:", n, flush=True)
                    pg.evaluate("window.scrollTo(0,0);const c=document.getElementById('cur');c.value=c.max;c.dispatchEvent(new Event('input',{bubbles:true}))")
                    pg.wait_for_timeout(1500)
                    print(nome, "cursore:", pg.evaluate("document.getElementById('cur').max+' | '+document.getElementById('tl').innerText+' | '+[...document.querySelectorAll('#gg em')].map(e=>e.textContent).join(' ')"), flush=True)
                    pg.screenshot(path=os.path.join(USCITA, f"{nome}_7giorni.png"))
                    for q in pg.query_selector_all(".lng[data-l=pl] .q img"):
                        q.scroll_into_view_if_needed()
                        pg.wait_for_timeout(1200)
                    print(nome, "immagini:", pg.evaluate("[...document.querySelectorAll('.lng[data-l=pl] .q img')].map(i=>i.src.split('/').pop().split('?')[0]+' '+i.naturalWidth)"), flush=True)
                    pg.screenshot(path=os.path.join(USCITA, f"{nome}_colonna.png"), full_page=True)
            except Exception as e:
                print(nome, vista, "NON SI APRE:", type(e).__name__, str(e)[:300], flush=True)
            for e in errs[:8]:
                print("   ", nome, vista, e, flush=True)
            for f in falliti[:8]:
                print("   ", nome, vista, "richiesta fallita:", f, flush=True)
            c.close()
    b.close()
