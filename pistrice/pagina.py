"""Pistrice Sailing · Weather Lab: la carta del vento a tutto schermo, da allargare con le dita come Windy.
Tessere in rilievo (t/{z}/{x}/{y}.webp) sotto, il campo di Lens sopra, scie animate, cassetto in basso."""
import json
import os

QUI = os.path.dirname(os.path.abspath(__file__))


def _leggi(*p):
    return open(os.path.join(QUI, *p), encoding="utf-8").read()


def fonti():
    import base64
    cart = os.path.join(QUI, "lens", "fonti")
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


CSS = r"""
html,body{margin:0;height:100%;overflow:hidden;background:#cfe3ec;font:15px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#14171c;-webkit-tap-highlight-color:transparent}
#map{position:fixed;inset:0;height:100dvh;background:#cfe3ec}
#pc,#oc{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:450}
#bl{position:fixed;left:0;top:0;width:0;height:0;z-index:700;pointer-events:none;display:none}
.campo{mix-blend-mode:multiply}
.brand{position:fixed;top:calc(8px + env(safe-area-inset-top));left:8px;z-index:800;display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.88);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);border-radius:14px;padding:5px 10px 5px 6px;box-shadow:0 2px 10px rgba(0,0,0,.18)}
.brand img{height:30px;display:block}
.brand b{display:block;font-family:'Garamond Stara',Georgia,serif;font-weight:500;font-size:15px;line-height:1.05;letter-spacing:.3px}
.brand em{display:block;font-size:10px;line-height:1.25;color:#55585e;font-family:'Garamond Stara',Georgia,serif}.brand em.cr{font-style:normal;font-family:inherit;font-size:9px;color:#8a8d93;letter-spacing:.3px}
.brand small{display:block;font-size:10.5px;color:#9c1a24;letter-spacing:1.6px;text-transform:uppercase;font-weight:700}
.strati{position:fixed;top:calc(8px + env(safe-area-inset-top));right:8px;z-index:800;display:flex;flex-direction:column;gap:6px}
.strati button,.tondo{font:inherit;font-size:12px;font-weight:650;border:0;background:rgba(255,255,255,.9);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);color:#14171c;border-radius:12px;padding:7px 10px;box-shadow:0 2px 8px rgba(0,0,0,.18);cursor:pointer;min-width:74px;text-align:center}
.strati button[aria-pressed=true]{background:#14171c;color:#fff}
#flx[aria-pressed=true]{background:#1f3a66;color:#fff}
#modbox{display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin:8px 0 0}#modbox>span{font-size:11px;color:#55585e;margin-right:2px}
#modbox button{min-width:0;font-size:12px;padding:7px 10px;white-space:nowrap;border-radius:16px;border:1px solid #cfd2d8;background:#fff;color:#1b1d21;cursor:pointer}
#modbox button[aria-pressed=true]{background:#14233b;border-color:#14233b;color:#fff}
.leaflet-container{background:#cfe3ec;font:inherit}
.leaflet-control-attribution{font-size:9px!important;background:rgba(255,255,255,.6)!important;margin-bottom:var(--cassetto,118px)!important}
.leaflet-control-zoom{display:none}
.nome{white-space:nowrap;font-family:'Garamond Stara',Georgia,serif;font-weight:500;color:#2a2118;text-shadow:0 0 3px #f6efdc,0 0 3px #f6efdc,0 0 2px #f6efdc;pointer-events:none;transform:translate(-50%,-50%);font-size:14px}
.nome.c{font-size:16px;font-variant:small-caps;letter-spacing:1.2px}
.nome.p{font-style:italic;color:#5a3d1e;font-size:13px}
.nome.p:before{content:'▲ ';font-size:9px;font-style:normal}
.pt{position:relative}
.pt i{position:absolute;left:-9px;top:-9px;width:18px;height:18px;border-radius:50%;border:2.5px solid #fff;box-shadow:0 0 0 2px #14171c,0 2px 6px rgba(0,0,0,.4)}
.bolla{position:absolute;left:12px;bottom:12px;background:rgba(20,23,28,.92);color:#fff;border-radius:12px;padding:6px 8px;display:flex;gap:2px;box-shadow:0 4px 14px rgba(0,0,0,.35);white-space:nowrap}
.bolla.sx{left:auto;right:12px}.bolla.giu{bottom:auto;top:12px}
.bolla div{text-align:center;min-width:46px;padding:0 3px}
.bolla div+div{border-left:1px solid rgba(255,255,255,.15)}
.bolla em{display:block;font-style:normal;font-size:9.5px;opacity:.7;letter-spacing:.4px;text-transform:uppercase}
.bolla b{display:block;font-size:17px;line-height:1.1}
.bolla small{display:block;font-size:10.5px;opacity:.85;font-variant-numeric:tabular-nums}
.bolla svg{width:14px;height:14px;vertical-align:-2px;margin-right:2px}
.bolla small.w{margin-top:2px;color:#9fd0ff}
#cas{position:fixed;left:0;right:0;bottom:0;z-index:900;background:rgba(253,253,251,.97);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-radius:18px 18px 0 0;box-shadow:0 -4px 20px rgba(0,0,0,.18);padding:0 12px calc(10px + env(safe-area-inset-bottom));max-height:75dvh;overflow:hidden;touch-action:none}
#cas.anima{transition:transform .25s ease}
#cas.aperto{overflow-y:auto;touch-action:pan-y}
.maniglia{display:block;width:100%;border:0;background:none;padding:8px 0 4px;cursor:pointer}
.maniglia span{display:block;margin:0 auto;width:42px;height:5px;border-radius:3px;background:#c9c6bd}
.riga{display:flex;align-items:center;gap:8px}
.tb{width:34px;height:34px;border-radius:50%;border:1px solid #e2e0d8;background:#fff;font:inherit;font-size:15px;display:grid;place-items:center;padding:0;flex:none;cursor:pointer;color:#14171c}
#play{width:40px;height:40px;background:#14171c;color:#fff;border-color:#14171c}#play.on{background:#9c1a24;border-color:#9c1a24}
.cursore{flex:1;min-width:0;position:relative;padding-bottom:15px}.cursore input{width:100%;margin:0;accent-color:#9c1a24}
#gg{position:absolute;left:8px;right:8px;bottom:0;height:14px;font-size:10.5px;color:#6b6e74}
#gg i{position:absolute;top:-13px;width:1px;height:8px;background:#d8d5cc}#gg em{position:absolute;transform:translateX(-50%);font-style:normal}
#cop{position:relative;margin:2px 8px 0;font-size:9.5px;color:#55585e}
#cop div{position:relative;height:11px;margin-top:2px;border-radius:3px;background:#efede6;cursor:pointer}
#cop div b{position:absolute;top:0;bottom:0;background:#9fb3c8;border-radius:3px}
#cop div.su b{background:#14233b}
#cop div span{position:absolute;left:4px;top:-1px;line-height:12px;font-weight:600;color:#14171c;text-shadow:0 0 2px #fff,0 0 2px #fff;pointer-events:none;white-space:nowrap}
#cop .adesso{position:absolute;top:0;bottom:0;width:2px;background:#9c1a24;margin-left:-1px;pointer-events:none}
.ora{display:flex;justify-content:space-between;align-items:baseline;margin:2px 2px 6px}
.ora b{font-size:16px;font-variant-numeric:tabular-nums;text-transform:capitalize;white-space:nowrap}.ora span{font-size:11.5px;color:#6b6e74;text-align:right;margin-left:10px}
.scala{display:grid;grid-template-columns:repeat(8,1fr);gap:2px;margin:6px 0 0;text-align:center;font-size:10.5px;color:#55585e;font-variant-numeric:tabular-nums}
.scala i{display:block;height:8px;border-radius:3px;margin-bottom:1px}
.altro{margin-top:12px;font-size:13px;color:#3a3d43}
.altro h3{font-size:12px;letter-spacing:1px;text-transform:uppercase;color:#9c1a24;margin:16px 0 6px}
.tab{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:13px}
.tab th{font-weight:600;font-size:11px;color:#6b6e74;text-align:center;padding:2px}
.tab td{text-align:center;padding:4px 2px;border-top:1px solid #ecebe6}
.tab td:first-child,.tab th:first-child{text-align:left}
.vuoto{color:#6b6e74}
.firma{display:flex;align-items:center;gap:10px;margin-top:18px;padding-top:12px;border-top:1px solid #ecebe6}
.firma img{height:44px}.firma p{margin:0;font-size:12px;color:#55585e}
.altro p{margin:.45em 0}
"""

JS = r"""
(async function(){
const D=__DATI__,Q=id=>document.getElementById(id);
function dec(b){const s=atob(b),a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return a}
async function gunzip(b,txt){const r=new Response(new Blob([dec(b)]).stream().pipeThrough(new DecompressionStream('gzip')));return txt?r.text():new Uint8Array(await r.arrayBuffer())}
let P,BIN;
try{P=JSON.parse(await gunzip(D.gz,true));BIN=await gunzip(D.bin,false)}
catch(e){document.body.insertAdjacentHTML('beforeend','<p style="position:fixed;top:40%;left:10%;right:10%;background:#fff;padding:16px;border-radius:12px;z-index:2000">Questo browser è troppo vecchio per aprire la carta: aggiornalo e riprova.</p>');return}
const ORE0=P.ore,NH0=ORE0.length,nx=D.nx,ny=D.ny,N=nx*ny,[S0,N0,O0,E0]=D.interno;
function somma(B,nh,nc,n_){const acc=new Uint8Array(n_);for(let f=0;f<nc;f++){acc.fill(0);for(let n=0;n<nh;n++){const o=(f*nh+n)*n_;for(let k=0;k<n_;k++){acc[k]=(acc[k]+B[o+k])&255;B[o+k]=acc[k]}}}}
somma(BIN,NH0,3,N);
// modelli: quello di sempre e, se ci sono, Phoenician 3 km, 1 km e Kothon 333 m (griglia piu' rada, portata a 100 m quando serve)
const MOD=[{nome:D.modello||'ECMWF e ICON-2I',sig:'ECMWF + ICON-2I',ORE:ORE0,NH:NH0}];
for(const a of (D.alt||[])){try{const B=await gunzip(a.bin,false),na=a.nx*a.ny,nh=a.idx.length;somma(B,nh,2,na);
 MOD.push({nome:a.nome,sig:a.sig,alt:a,B:B,na:na,NH:nh,k:a.k,corsa:a.corsa,ORE:a.idx.map(i=>Object.assign({},ORE0[i],{a2:null,q:null}))})}catch(e){}}
let mi=0,ORE=MOD[0].ORE,NH=MOD[0].NH;
const MAR=new Uint8Array(N);{const m=dec(P.mare);for(let k=0;k<N;k++)MAR[k]=(m[k>>3]>>(7-(k&7)))&1}
const CAMPO={},bi=n=>MOD[mi].alt?MOD[mi].alt.idx[n]:n;
function salva(k,o){const ks=Object.keys(CAMPO);if(ks.length>8)delete CAMPO[ks[0]];return CAMPO[k]=o}
function oraBase(n){const k0='0:'+n;if(CAMPO[k0])return CAMPO[k0];const V=BIN.subarray(n*N,n*N+N),G=BIN.subarray((NH0+n)*N,(NH0+n)*N+N),Dd=BIN.subarray((2*NH0+n)*N,(2*NH0+n)*N+N);
 const o={S:new Float32Array(N),G:new Float32Array(N),U:new Float32Array(N),W:new Float32Array(N),m:ORE0[n]};
 for(let k=0;k<N;k++){const s=V[k]/2,a=Dd[k]*Math.PI/64;o.S[k]=s;o.G[k]=G[k]/2;o.U[k]=-s*Math.sin(a);o.W[k]=-s*Math.cos(a)}
 return salva(k0,o)}
// griglia rada -> griglia della carta (bilineare, sugli stessi estremi)
function ing(c,xa,ya){const o=new Float32Array(N),fx=new Float32Array(nx),ix=new Int32Array(nx);
 for(let i=0;i<nx;i++){let f=Math.max(0,Math.min(xa-1,(i+.5)/nx*xa-.5));const i0=Math.min(xa-2,Math.floor(f));fx[i]=f-i0;ix[i]=i0}
 for(let j=0;j<ny;j++){const f=Math.max(0,Math.min(ya-1,(j+.5)/ny*ya-.5)),j0=Math.min(ya-2,Math.floor(f)),wy=f-j0,r0=j0*xa,r1=r0+xa;
  for(let i=0;i<nx;i++){const i0=ix[i],wx=fx[i];o[j*nx+i]=(c[r0+i0]*(1-wx)+c[r0+i0+1]*wx)*(1-wy)+(c[r1+i0]*(1-wx)+c[r1+i0+1]*wx)*wy}}
 return o}
// Phoenician e Kothon non danno la raffica: si usa il rapporto raffica/vento del modello di sempre alla stessa ora
function oraAlt(M,n){const a=M.alt,na=M.na,V=M.B.subarray(n*na,n*na+na),Dd=M.B.subarray((M.NH+n)*na,(M.NH+n)*na+na),b=oraBase(a.idx[n]);
 const Sc=new Float32Array(na),Uc=new Float32Array(na),Wc=new Float32Array(na);
 for(let k=0;k<na;k++){const s=V[k]/2,an=Dd[k]*Math.PI/64;Sc[k]=s;Uc[k]=-s*Math.sin(an);Wc[k]=-s*Math.cos(an)}
 const o={S:ing(Sc,a.nx,a.ny),U:ing(Uc,a.nx,a.ny),W:ing(Wc,a.nx,a.ny),G:new Float32Array(N),m:M.ORE[n]};
 for(let k=0;k<N;k++){const r=Math.min(2.5,Math.max(1,b.G[k]/Math.max(b.S[k],1)));o.G[k]=Math.max(o.S[k],o.S[k]*r)}
 return o}
function ora(n){if(!MOD[mi].alt)return oraBase(n);const k=mi+':'+n;return CAMPO[k]||salva(k,oraAlt(MOD[mi],n))}
// pioggia e CAPE: griglia del modello su tutto il dominio di calcolo
function blm(a,i,j){if(!a)return 0;const gx=(i+D.m+.5)/D.NX*(D.gx-1),gy=(j+D.m+.5)/D.NY*(D.gy-1),x0=Math.max(0,Math.min(D.gx-2,Math.floor(gx))),y0=Math.max(0,Math.min(D.gy-2,Math.floor(gy))),wx=gx-x0,wy=gy-y0,q=y0*D.gx+x0;
 return(a[q]*(1-wx)+a[q+1]*wx)*(1-wy)+(a[q+D.gx]*(1-wx)+a[q+D.gx+1]*wx)*wy}
const OD=D.onde;
function onda(n,lat,lon){if(!OD)return null;n=bi(n);const [bs,bn,bo,be]=OD.box,fy=(bn-lat)/(bn-bs)*(OD.gy-1),fx=(lon-bo)/(be-bo)*(OD.gx-1);
 if(fx<0||fy<0||fx>OD.gx-1||fy>OD.gy-1)return null;const x0=Math.min(OD.gx-2,Math.floor(fx)),y0=Math.min(OD.gy-2,Math.floor(fy)),wx=fx-x0,wy=fy-y0,q=y0*OD.gx+x0,G=OD.gx;
 const H=OD.h[n],Dd=OD.d[n],T=OD.p[n];if(!H||H[q]==null)return null;
 const b=a=>(a[q]*(1-wx)+a[q+1]*wx)*(1-wy)+(a[q+G]*(1-wx)+a[q+G+1]*wx)*wy;
 let su=0,cu=0;for(const [k,w] of [[q,(1-wx)*(1-wy)],[q+1,wx*(1-wy)],[q+G,(1-wx)*wy],[q+G+1,wx*wy]]){const r=Dd[k]*Math.PI/180;su+=w*Math.sin(r);cu+=w*Math.cos(r)}
 return{h:b(H),d:(Math.atan2(su,cu)*180/Math.PI+360)%360,p:T&&T[q]!=null?b(T):null}}
const SO=[[0,[225,238,246]],[0.25,[175,212,236]],[0.5,[118,174,228]],[1,[64,124,212]],[1.5,[72,84,192]],[2,[122,62,172]],[3,[172,52,122]],[4,[205,42,62]]];
const pioggia=(m,i,j)=>Math.max(0,blm(m.pr,i,j)),temporale=(m,i,j)=>{if(!m.ca)return 0;const c=blm(m.ca,i,j),p=pioggia(m,i,j);return Math.max(0,Math.min(1,(c-300)/700))*Math.min(1,0.3+p/0.6)};
// posizione -> cella (frazionaria) della griglia
const ij=(lat,lon)=>[(lon-O0)/(E0-O0)*nx-.5,(N0-lat)/(N0-S0)*ny-.5];
function campo(a,fi,fj){if(fi<-.5||fj<-.5||fi>nx-.5||fj>ny-.5)return null;const i0=Math.max(0,Math.min(nx-2,Math.floor(fi))),j0=Math.max(0,Math.min(ny-2,Math.floor(fj))),wx=Math.min(1,Math.max(0,fi-i0)),wy=Math.min(1,Math.max(0,fj-j0)),k=j0*nx+i0;
 return(a[k]*(1-wx)+a[k+1]*wx)*(1-wy)+(a[k+nx]*(1-wx)+a[k+nx+1]*wx)*wy}
const WS=[[0,[150,190,228]],[5,[76,175,80]],[10,[192,202,51]],[15,[255,179,0]],[20,[255,112,67]],[25,[229,57,53]],[32,[142,36,170]],[40,[90,20,110]]];
const SP=[[0.1,[190,215,245]],[0.5,[120,170,235]],[1,[60,130,220]],[3,[25,85,190]],[8,[15,45,140]]];
function sfuma(S,v){if(v<=S[0][0])return S[0][1];for(let i=1;i<S.length;i++)if(v<=S[i][0]){const a=S[i-1],b=S[i],t=(v-a[0])/(b[0]-a[0]);return[a[1][0]+(b[1][0]-a[1][0])*t,a[1][1]+(b[1][1]-a[1][1])*t,a[1][2]+(b[1][2]-a[1][2])*t]}return S[S.length-1][1]}
const rgb=c=>'rgb('+c.map(Math.round).join(',')+')';
const num=(x,n)=>(x==null?'–':x.toFixed(n||0).replace('.',','));
const ROSA=['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSO','SO','OSO','O','ONO','NO','NNO'],NOMI=['tramontana','grecale','levante','scirocco','ostro','libeccio','ponente','maestrale'];
const LIM=[1,3.5,6.5,10.5,16.5,21.5,27.5,33.5,40.5];const forza=v=>{let b=0;while(b<LIM.length&&v>=LIM[b])b++;return b};
const fmtOra=t=>new Intl.DateTimeFormat('it',{weekday:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Rome'}).format(new Date(t+':00Z'));
const soloOra=t=>new Intl.DateTimeFormat('it',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Rome'}).format(new Date(t+':00Z'));
// prima ora: quella in corso
let h=0;{const ad=Date.now();for(let n=0;n<NH;n++)if(new Date(ORE[n].t+':00Z').getTime()<=ad)h=n}
let strato='vento',flusso=null,giro=null,sel=null;
// ---- carta
const lim=[[S0-0.03,O0-0.04],[N0+0.03,E0+0.04]];
const map=L.map('map',{zoomControl:false,minZoom:10,maxZoom:16,maxBounds:L.latLngBounds(lim).pad(0.15),maxBoundsViscosity:0.8,attributionControl:true,zoomSnap:0.25,wheelPxPerZoomLevel:90});
L.tileLayer('t/{z}/{x}/{y}.webp',{minZoom:10,maxZoom:16,maxNativeZoom:14,bounds:lim,attribution:'Rilievo Copernicus DEM · ESA WorldCover · © OpenStreetMap · '+D.modello+' via Open-Meteo · Copernicus Sentinel-1'}).addTo(map);
map.fitBounds([[38.04,13.17],[38.25,13.56]]);
{const zmin=map.getBoundsZoom([[S0,O0],[N0,E0]],false);map.setMinZoom(Math.max(10,Math.floor(zmin*4)/4));map.setMaxBounds(L.latLngBounds([[S0,O0],[N0,E0]]).pad(0.08));map.options.maxBoundsViscosity=1}
map.createPane('costa').style.zIndex=430;
fetch('costa.json').then(r=>r.json()).then(c=>{L.polyline(c,{pane:'costa',color:'#2c3e50',weight:1.4,opacity:.9,interactive:false,smoothFactor:1}).addTo(map)}).catch(()=>{});
// campo colorato: un'immagine a griglia, ridisegnata solo quando cambiano ora o strato
const cvF=document.createElement('canvas');cvF.width=nx;cvF.height=ny;const cxF=cvF.getContext('2d');let ovl=null;
function immagine(){const o=ora(h),im=cxF.createImageData(nx,ny),d=im.data;
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const k=j*nx+i;let c=null,a=0;
  if(strato==='vento'){c=sfuma(WS,o.S[k]);a=MAR[k]?190:110}else if(strato==='raff'){c=sfuma(WS,o.G[k]);a=MAR[k]?200:120}
  else if(strato==='onde'){if(MAR[k]){const w=onda(h,N0-(j+.5)/ny*(N0-S0),O0+(i+.5)/nx*(E0-O0));if(w){c=sfuma(SO,w.h);a=200}}}
  else{const p=pioggia(o.m,i,j),t=temporale(o.m,i,j);if(t>0.15){c=[150,60,190];a=Math.min(210,60+150*t)}else if(p>=0.1){c=sfuma(SP,p);a=Math.min(220,90+p*60)}}
  const q=4*k;if(c){d[q]=c[0];d[q+1]=c[1];d[q+2]=c[2];d[q+3]=a}}
 cxF.putImageData(im,0,0);const url=cvF.toDataURL('image/png');
 if(!ovl)ovl=L.imageOverlay(url,[[S0,O0],[N0,E0]],{opacity:1,interactive:false,className:'campo'}).addTo(map);else ovl.setUrl(url)}
// nomi, nitidi a ogni zoom; si tengono solo quelli che non si sovrappongono
const nomi=L.layerGroup().addTo(map);let LU=[];
fetch('luoghi.json').then(r=>r.json()).then(j=>{LU=j.luoghi||[];disponi()}).catch(()=>{});
function disponi(){nomi.clearLayers();const z=map.getZoom(),presi=[],b=map.getBounds().pad(0.1);
 const soglia=z<11?1:z<12?2:z<13?3:z<14?4:9;
 for(const [n,la,lo,pri,t] of LU){if(pri>soglia||!b.contains([la,lo]))continue;const p=map.latLngToContainerPoint([la,lo]);
  const cl=t==='p'?'p':(pri<=1?'c':''),w=(n.length*(cl==='c'?8.5:7))+8,hh=18,r=[p.x-w/2,p.y-hh/2,p.x+w/2,p.y+hh/2];
  if(presi.some(q=>!(r[2]<q[0]||r[0]>q[2]||r[3]<q[1]||r[1]>q[3])))continue;presi.push(r);
  nomi.addLayer(L.marker([la,lo],{interactive:false,keyboard:false,icon:L.divIcon({className:'',html:'<div class="nome '+cl+'">'+n+'</div>',iconSize:[0,0]})}))}}
map.on('zoomend moveend',disponi);
// ---- creste delle onde: si muovono verso dove va l'onda, piu' veloci col periodo, piu' larghe con l'altezza
const oc=Q('oc'),ox=oc.getContext('2d');let cre=[],animO=null,fermoO=false;
function ondeOn(){return strato==='onde'&&!!OD&&(flusso==null||flusso)}
function cresta(){for(let k=0;k<6;k++){const x=Math.random()*innerWidth,y=Math.random()*innerHeight,ll=map.containerPointToLatLng([x,y]),[fi,fj]=ij(ll.lat,ll.lng),i=Math.round(fi),j=Math.round(fj);
  if(i<0||j<0||i>=nx||j>=ny||!MAR[j*nx+i])continue;const w=onda(h,ll.lat,ll.lng);if(!w||w.h<0.05)continue;
  return{x:x,y:y,a:(w.d+180)*Math.PI/180,h:w.h,v:0.09*Math.max(3,w.p||6),e:0,vita:110+Math.random()*90}}return null}
function passoO(){animO=requestAnimationFrame(passoO);if(fermoO)return;const r=window.devicePixelRatio||1;
 if(oc.width!==innerWidth*r){oc.width=innerWidth*r;oc.height=innerHeight*r}ox.setTransform(r,0,0,r,0,0);ox.clearRect(0,0,innerWidth,innerHeight);
 const n=Math.round(Math.min(900,innerWidth*innerHeight/1500));while(cre.length<n){const c=cresta();if(!c)break;c.e=Math.random()*c.vita;cre.push(c)}
 ox.lineCap='round';ox.lineWidth=1.5;
 for(let k=cre.length-1;k>=0;k--){const c=cre[k],dx=Math.sin(c.a),dy=-Math.cos(c.a);c.x+=dx*c.v;c.y+=dy*c.v;c.e++;
  let morta=c.e>c.vita;if(!morta&&c.e%15===0){const ll=map.containerPointToLatLng([c.x,c.y]),[fi,fj]=ij(ll.lat,ll.lng),i=Math.round(fi),j=Math.round(fj);morta=i<0||j<0||i>=nx||j>=ny||!MAR[j*nx+i]}
  if(morta){const nc=cresta();if(nc)cre[k]=nc;else cre.splice(k,1);continue}
  const al=Math.sin(Math.PI*c.e/c.vita)*0.85,L=5+Math.min(13,c.h*5),px_=-dy*L,py_=dx*L;
  ox.strokeStyle='rgba(12,28,58,'+al.toFixed(3)+')';ox.beginPath();ox.moveTo(c.x-px_,c.y-py_);ox.quadraticCurveTo(c.x+dx*3.5,c.y+dy*3.5,c.x+px_,c.y+py_);ox.stroke()}}
function frecceOnde(){cre=[];if(ondeOn()){if(!animO)animO=requestAnimationFrame(passoO)}else{if(animO){cancelAnimationFrame(animO);animO=null}ox.setTransform(1,0,0,1,0,0);ox.clearRect(0,0,oc.width,oc.height)}}
map.on('movestart zoomstart',()=>{fermoO=true;ox.setTransform(1,0,0,1,0,0);ox.clearRect(0,0,oc.width,oc.height)});
map.on('moveend zoomend',()=>{fermoO=false;cre=[]});addEventListener('resize',()=>{cre=[]});
// ---- scie del vento
const pc=Q('pc'),px=pc.getContext('2d');let part=[],anim=null,fermo=false;
function flussoOn(){return flusso==null?(strato!=='pioggia'&&strato!=='onde'):flusso}
function misura(){const r=window.devicePixelRatio||1;pc.width=innerWidth*r;pc.height=innerHeight*r;part=[]}
function nuova(a){return{x:Math.random()*pc.width,y:Math.random()*pc.height,e:a?Math.floor(Math.random()*70):0}}
function passo(){anim=requestAnimationFrame(passo);if(fermo)return;const r=window.devicePixelRatio||1,w=pc.width,hh=pc.height,o=ora(h);
 if(!part.length){const n=Math.round(Math.min(2200,w*hh/(r*r)/110));for(let i=0;i<n;i++)part.push(nuova(true))}
 px.globalCompositeOperation='destination-in';px.fillStyle='rgba(0,0,0,0.92)';px.fillRect(0,0,w,hh);px.globalCompositeOperation='source-over';
 px.lineWidth=1.4*r;px.strokeStyle=strato==='pioggia'?'rgba(20,23,28,.65)':'rgba(255,255,255,.9)';px.beginPath();
 const kv=0.07*r;
 for(const p of part){const ll=map.containerPointToLatLng([p.x/r,p.y/r]),[fi,fj]=ij(ll.lat,ll.lng),u=campo(o.U,fi,fj),v=campo(o.W,fi,fj);
  if(u==null||p.e>70){Object.assign(p,nuova(false));continue}
  const dx=u*kv,dy=-v*kv;px.moveTo(p.x,p.y);px.lineTo(p.x+dx,p.y+dy);p.x+=dx;p.y+=dy;p.e++;
  if(p.x<0||p.y<0||p.x>w||p.y>hh||Math.abs(u)+Math.abs(v)<0.3)Object.assign(p,nuova(false))}
 px.stroke()}
function aggiornaFlusso(){const on=flussoOn();Q('flx').setAttribute('aria-pressed',strato==='onde'?ondeOn():on);
 if(!on){if(anim){cancelAnimationFrame(anim);anim=null}px.clearRect(0,0,pc.width,pc.height);return}if(!anim)anim=requestAnimationFrame(passo)}
map.on('movestart zoomstart',()=>{fermo=true;px.clearRect(0,0,pc.width,pc.height)});
map.on('moveend zoomend',()=>{fermo=false;part=[]});
addEventListener('resize',()=>{misura()});
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(anim){cancelAnimationFrame(anim);anim=null}if(animO){cancelAnimationFrame(animO);animO=null}}else{aggiornaFlusso();frecceOnde()}});
// ---- punto toccato: adesso, tra 1 ora e tra 2 ore, accanto al dito
let mk=null;
function freccia(d){return '<svg viewBox="0 0 20 20"><path d="M10 2 L15 16 L10 13 L5 16 Z" fill="#fff" transform="rotate('+((d+180)%360)+' 10 10)"/></svg>'}
function valori(n,ll){const o=ora(n),[fi,fj]=ij(ll.lat,ll.lng),s=campo(o.S,fi,fj);if(s==null)return null;
 const u=campo(o.U,fi,fj),w=campo(o.W,fi,fj),d=(Math.atan2(-u,-w)*180/Math.PI+360)%360,i=Math.round(fi),j=Math.round(fj);
 const mare=MAR[Math.max(0,Math.min(ny-1,j))*nx+Math.max(0,Math.min(nx-1,i))];
 return{s:s,g:campo(o.G,fi,fj),d:d,p:pioggia(o.m,i,j),t:temporale(o.m,i,j),mare:mare,w:mare?onda(n,ll.lat,ll.lng):null}}
const BL=Q('bl');
function bolla(){if(!sel){BL.style.display='none';BL.innerHTML='';return}
 const col=[];for(const [dh,et] of [[0,'ora'],[1,'+1 h'],[2,'+2 h']]){const n=Math.min(NH-1,h+dh),v=valori(n,sel);if(!v)continue;
  const val=strato==='raff'?v.g:v.s,on=v.w?'<small class="w">≈ '+num(v.w.h,1)+' m '+freccia(v.w.d)+'</small>':'';
  col.push('<div><em>'+(dh?et:soloOra(ORE[n].t))+'</em><b>'+num(val,0)+'</b><small>'+freccia(v.d)+String(Math.round(v.d)).padStart(3,'0')+'°</small>'+on+'</div>')}
 if(!col.length){sel=null;bolla();return}
 const p=map.latLngToContainerPoint(sel),cls='bolla'+(p.x+215>innerWidth?' sx':'')+(p.y<130?' giu':'');
 const html='<div class="pt"><i></i><div class="'+cls+'">'+col.join('')+'</div></div>';
 BL.innerHTML=html;BL.style.display='block';posaBolla()}
function posaBolla(){if(!sel)return;const p=map.latLngToContainerPoint(sel);BL.style.transform='translate('+p.x+'px,'+p.y+'px)';
 const b=BL.querySelector('.bolla');if(b){const w=b.offsetWidth;b.style.right='auto';b.style.left=Math.max(8-p.x,Math.min(innerWidth-8-p.x-w,-w/2))+'px'}}
map.on('move',posaBolla);map.on('zoomstart',()=>{BL.style.display='none'});
map.on('click',e=>{if(sel){sel=null}else{const v=valori(h,e.latlng);sel=v?e.latlng:null}bolla();dettagli()});
map.on('zoomend',()=>{if(sel)bolla()});
// ---- cassetto
function giorni(){let s='';for(let n=0;n<NH;n++){const t=new Date(ORE[n].t+':00Z'),hr=+new Intl.DateTimeFormat('en-GB',{hour:'numeric',hourCycle:'h23',timeZone:'Europe/Rome'}).format(t),x=(n/(NH-1)*100).toFixed(2);
 if(hr===0&&n>0)s+='<i style="left:'+x+'%"></i>';if(hr===12)s+='<em style="left:'+x+'%">'+new Intl.DateTimeFormat('it',{weekday:'short',timeZone:'Europe/Rome'}).format(t)+'</em>'}Q('gg').innerHTML=s;copertura()}
// fascia dei modelli sotto il cursore (Giano 12/12, come in Shift): per ogni modello le ore che copre, sulla stessa scala
// del cursore; Kothon solo dove c'è davvero (di giorno). Un tocco sulla riga sceglie il modello.
function copertura(){const C=Q('cop');if(!C)return;if(MOD.length<2){C.innerHTML='';return}
 const t0=Date.parse(ORE[0].t+':00Z'),t1=Date.parse(ORE[NH-1].t+':00Z'),L=t1-t0||1,px=t=>Math.max(0,Math.min(100,(t-t0)/L*100));
 let s='';MOD.forEach((M,k)=>{let seg=[],a=null,b=null;
  M.ORE.forEach((o,n)=>{if(M.k&&M.nome.indexOf('Kothon')===0&&!M.k[n])return;const t=Date.parse(o.t+':00Z');
   if(a!==null&&t-b>1.5*3600e3){seg.push([a,b]);a=null}if(a===null)a=t;b=t});if(a!==null)seg.push([a,b]);
  const bar=seg.filter(q=>q[1]>=t0&&q[0]<=t1).map(q=>{const x=px(q[0]),w=Math.max(0.6,px(q[1]+3600e3)-x);return '<b style="left:'+x.toFixed(2)+'%;width:'+w.toFixed(2)+'%"></b>'}).join('');
  s+='<div data-m="'+k+'" class="'+(k===mi?'su':'')+'">'+bar+'<span>'+M.sig+'</span></div>'});
 C.innerHTML=s+'<i class="adesso" id="copora"></i>';
 C.querySelectorAll('div[data-m]').forEach(r=>r.onclick=()=>{const b=document.querySelector('#modbox button[data-m="'+r.dataset.m+'"]');if(b)b.click()});
 coporaPosa()}
function coporaPosa(){const i=Q('copora');if(!i)return;const t0=Date.parse(ORE[0].t+':00Z'),t1=Date.parse(ORE[NH-1].t+':00Z');
 i.style.left=((Date.parse(ORE[h].t+':00Z')-t0)/((t1-t0)||1)*100).toFixed(2)+'%'}
function legenda(){if(strato==='onde'){Q('sc').style.gridTemplateColumns='repeat(8,1fr)';Q('sc').innerHTML=SO.map(s=>'<div><i style="background:'+rgb(s[1])+'"></i>'+num(s[0],s[0]%1?(s[0]<1?2:1):0)+'</div>').join('');Q('un').textContent='onda, metri'+(OD?' · '+OD.modello:'');return}
 if(strato==='pioggia'){Q('sc').style.gridTemplateColumns='repeat(6,1fr)';Q('sc').innerHTML=SP.map(s=>'<div><i style="background:'+rgb(s[1])+'"></i>'+num(s[0],s[0]<1?1:0)+'</div>').join('')+'<div><i style="background:rgb(150,60,190)"></i>⚡</div>';Q('un').textContent='mm/h'}
 else{Q('sc').style.gridTemplateColumns='repeat(8,1fr)';Q('sc').innerHTML=WS.map(s=>'<div><i style="background:'+rgb(sfuma(WS,s[0]+2))+'"></i>'+s[0]+'</div>').join('');Q('un').textContent=strato==='raff'?'raffiche, nodi':'vento, nodi'}}
function dettagli(){const m=ORE[h];
 const reg=m.a2==null?'':m.a2>=1?'Aria rimescolata: il vento scavalca i monti.':m.a2>=0.25?'Aria poco stabile: il vento in parte scavalca, in parte aggira i monti.':'Aria stabile: il vento aggira i monti e lascia ridossi lunghi.';
 const ta=reg+(m.q?' A 750 m: '+m.q[0]+' nodi da '+ROSA[Math.round(m.q[1]/22.5)%16]+'.':'');Q('aria').textContent=ta;Q('aria').style.display=ta?'':'none';Q('aria').previousElementSibling.style.display=ta?'':'none';
 if(!sel){Q('punto').innerHTML='<p class="vuoto">Tocca la carta in un punto: accanto al dito compaiono vento e direzione adesso, tra 1 e tra 2 ore. Qui sotto, le prossime ore.</p>';return}
 let r='';for(let dh=0;dh<8;dh++){const n=h+dh;if(n>=NH)break;const v=valori(n,sel);if(!v)break;
  r+='<tr><td>'+soloOra(ORE[n].t)+'</td><td><b>'+num(v.s,0)+'</b></td><td>'+num(v.g,0)+'</td><td>'+ROSA[Math.round(v.d/22.5)%16]+' '+String(Math.round(v.d)).padStart(3,'0')+'°</td><td>'+forza(v.s)+'</td><td>'+(v.t>0.15?'⚡':(v.p>=0.1?num(v.p,1):'–'))+'</td><td>'+(v.w?num(v.w.h,1)+' m'+(v.w.p?' '+num(v.w.p,0)+'s':''):'–')+'</td></tr>'}
 const v0=valori(h,sel);
 Q('punto').innerHTML='<p><b>'+sel.lat.toFixed(4)+'° N, '+sel.lng.toFixed(4)+'° E</b> · '+(v0&&v0.mare?'mare':'terra')+(v0?' · '+NOMI[Math.round(v0.d/45)%8]:'')+'</p><table class="tab"><tr><th>ora</th><th>nodi</th><th>raffica</th><th>da</th><th>Bft</th><th>pioggia</th><th>onda</th></tr>'+r+'</table>'}
function etichetta(){const m=MOD[mi];if(!m.alt)return;let t=m.nome;if(m.nome.indexOf('Kothon')===0&&!m.k[h])t='1 km (Kothon di giorno)';
 Q('un').textContent=(strato==='raff'?'raffiche stimate':Q('un').textContent)+' · '+t}
function tutto(){Q('tl').textContent=fmtOra(ORE[h].t);coporaPosa();immagine();bolla();dettagli();legenda();etichetta();frecceOnde()}
document.querySelectorAll('.strati button[data-v]').forEach(b=>b.addEventListener('click',()=>{strato=b.dataset.v;document.querySelectorAll('.strati button[data-v]').forEach(x=>x.setAttribute('aria-pressed',x===b));tutto();aggiornaFlusso()}));
Q('flx').addEventListener('click',()=>{flusso=strato==='onde'?!ondeOn():!flussoOn();aggiornaFlusso();frecceOnde()});
const cur=Q('cur');cur.max=NH-1;cur.value=h;cur.addEventListener('input',()=>{h=+cur.value;tutto()});
// scelta del modello
if(MOD.length>1){const wm=document.createElement('div');wm.id='modbox';
 wm.innerHTML='<span>Modello</span>'+MOD.map((m,k)=>'<button type="button" data-m="'+k+'" aria-pressed="'+(k===0)+'">'+m.sig+'</button>').join('');
 Q('sc').after(wm);
 wm.querySelectorAll('button').forEach(b=>b.onclick=()=>{const k=+b.dataset.m;if(k===mi)return;
  const t=Date.parse(ORE[h].t+':00Z');mi=k;ORE=MOD[k].ORE;NH=MOD[k].NH;let best=0,bd=1e18;for(let n=0;n<NH;n++){const d=Math.abs(Date.parse(ORE[n].t+':00Z')-t);if(d<bd){bd=d;best=n}}
  h=best;cur.max=NH-1;cur.value=h;wm.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  const pm=Q('pmod');if(pm)pm.hidden=!MOD[k].alt;giorni();tutto();aggiornaFlusso()});
 const pm=Q('pmod');if(pm){pm.hidden=true;const c=MOD[1].corsa;if(c){const dd=new Date(c);pm.querySelector('span').textContent=new Intl.DateTimeFormat('it',{day:'numeric',month:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Rome'}).format(dd)}}}
const vai=d=>{h=Math.max(0,Math.min(NH-1,h+d));cur.value=h;tutto()};Q('prima').onclick=()=>vai(-1);Q('dopo').onclick=()=>vai(1);
Q('play').onclick=()=>{if(giro){clearInterval(giro);giro=null;Q('play').classList.remove('on');Q('play').textContent='▶';return}
 Q('play').classList.add('on');Q('play').textContent='❚❚';giro=setInterval(()=>{h=(h+1)%NH;cur.value=h;tutto()},1100)};
// cassetto: tocco sulla maniglia o trascinamento verso l'alto
const cas=Q('cas');let aperto=false;
function chiuso(){return Math.max(0,cas.offsetHeight-Q('man').offsetHeight-Q('base').offsetHeight-14)}
function posa(){cas.classList.toggle('aperto',aperto);cas.style.transform=aperto?'translateY(0)':'translateY('+chiuso()+'px)';cas.scrollTop=0;
 document.documentElement.style.setProperty('--cassetto',(Q('base').offsetHeight+24)+'px')}
Q('man').onclick=()=>{aperto=!aperto;posa()};Q('brand').onclick=()=>{aperto=true;posa()};
let y0=null;cas.addEventListener('touchstart',e=>{y0=e.touches[0].clientY},{passive:true});
cas.addEventListener('touchend',e=>{if(y0==null)return;const dy=e.changedTouches[0].clientY-y0;if(!aperto&&dy<-30){aperto=true;posa()}else if(aperto&&dy>40&&cas.scrollTop<=0){aperto=false;posa()}y0=null},{passive:true});
addEventListener('resize',posa);
// dati vecchi
{const vec=(Date.now()-new Date(D.generato).getTime())/3600e3;if(vec>20)Q('vecchio').textContent='Attenzione: la carta non si aggiorna da '+Math.floor(vec)+' ore.'}
let ap=Date.now();document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-ap>60*60e3)location.reload()});
misura();giorni();tutto();aggiornaFlusso();posa();setTimeout(()=>{posa();cas.classList.add('anima')},300);
})();
"""


def pagina(dati):
    import datetime as dt
    from zoneinfo import ZoneInfo
    gen = dt.datetime.fromisoformat(dati["generato"]).astimezone(ZoneInfo("Europe/Rome"))
    return f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><title>Pistrice Sailing · Weather Lab</title>
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" type="image/png" href="icona_192.png"><link rel="apple-touch-icon" href="icona_180.png">
<meta name="theme-color" content="#9c1a24"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Pistrice Lab"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<style>{_leggi('web', 'leaflet.css')}{fonti()}{CSS}</style></head><body>
<div id="map"></div><canvas id="oc"></canvas><canvas id="pc"></canvas><div id="bl"></div>
<div class="brand" id="brand"><img src="logo.png" alt="Pistrice Sailing"><div><b>Pistrice Sailing</b><small>Weather Lab</small><em>I like the shape of the sail</em><em class="cr">Crafted by Giuseppe Ferrarella</em></div></div>
<div class="strati"><button type="button" data-v="vento" aria-pressed="true">Vento</button><button type="button" data-v="raff" aria-pressed="false">Raffiche</button><button type="button" data-v="pioggia" aria-pressed="false">Pioggia</button><button type="button" data-v="onde" aria-pressed="false">Onde</button><button type="button" id="flx" aria-pressed="true" title="Scie del vento">≋ scie</button></div>
<div id="cas"><button type="button" class="maniglia" id="man" aria-label="apri il cassetto"><span></span></button>
<div id="base"><div class="ora"><b id="tl"></b><span id="un"></span></div>
<div class="riga"><button type="button" class="tb" id="prima" aria-label="ora prima">‹</button><button type="button" class="tb" id="play" aria-label="scorri">▶</button><button type="button" class="tb" id="dopo" aria-label="ora dopo">›</button>
<div class="cursore"><input type="range" id="cur" min="0" value="0" aria-label="ora"><div id="gg"></div></div></div>
<div id="cop"></div>
<div class="scala" id="sc"></div></div>
<div class="altro"><h3>Nel punto</h3><div id="punto"></div>
<h3>L'aria adesso</h3><p id="aria"></p>
<h3>Informazioni</h3>
<p>Previsione ad alta risoluzione di vento, raffiche, pioggia e onde sui golfi di Palermo e Mondello, prodotta da Pistrice Sailing Weather Lab. Vento e raffiche a 10 m, in nodi; onde come altezza significativa, direzione e periodo.</p>
<p>Si allarga con due dita. Le scie bianche mostrano il flusso e si spengono con «≋ scie». Un tocco sulla carta mostra i valori del punto, un secondo tocco li toglie.</p>
<p id="pmod" hidden>Con i tasti «Modello» scegli tra ECMWF + ICON-2I, Phoenician 3 km, Phoenician 1 km e Kothon 333 m. Phoenician (3 km e 1 km) e Kothon (333 m) sono modelli sperimentali (WRF) ancora in prova e non verificati: Kothon copre solo un riquadro attorno al golfo e solo le ore di luce, altrove vale il 1 km. Le raffiche si stimano dal rapporto raffica/vento degli altri modelli; pioggia, temporali e onde restano quelli degli altri modelli. Ultima corsa: <span></span>.</p>
<p>Aggiornata il {gen:%d/%m alle %H:%M}, due volte al giorno. Previsione indicativa: non sostituisce i bollettini ufficiali. <span id="vecchio" style="color:#9a5b00;font-weight:600"></span></p>
<p style="font-size:11.5px;color:#6b6e74">Fonti dei dati: ECMWF, ICON-2I e modelli del mare via Open-Meteo.com (CC BY 4.0); Phoenician e Kothon: Phoenician-Meteo (WRF, dati ECMWF open data, CC BY 4.0); Copernicus Sentinel-1; Copernicus DEM GLO-30; ESA WorldCover 2021 (CC BY 4.0); © OpenStreetMap contributors (ODbL); Leaflet (BSD).</p>
<div class="firma"><img src="logo.png" alt=""><p><b>Pistrice Sailing · Weather Lab</b><br><i>I like the shape of the sail</i><br>Crafted by Giuseppe Ferrarella</p></div>
</div></div>
<script>{_leggi('web', 'leaflet.js')}</script>
<script>{JS.replace("__DATI__", json.dumps(dati, separators=(",", ":"), ensure_ascii=False))}</script></body></html>"""
