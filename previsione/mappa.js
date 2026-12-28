(function(){
const MM=__DATI__,TXT=__TXT__;
let lang='pl';
const box=document.getElementById('mw');
function lingua(l){lang=l;document.body.dataset.l=l;if(window.alAdesso)setTimeout(alAdesso,0);
 document.querySelectorAll('.lsw button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.l===l));
 if(box){const h=document.querySelector('.lng[data-l="'+l+'"] h1'),t=document.getElementById('tt');if(h&&t){const p=h.textContent.split(' · ');t.innerHTML='<b>'+p[0]+'</b>'+(p[1]?'<small>'+p[1]+'</small>':'')}testi()}}
document.querySelectorAll('.lsw button').forEach(b=>b.addEventListener('click',()=>lingua(b.dataset.l)));
if(!box||!MM){lingua(lang);return}
// quello che si e' scelto resta sul dispositivo (una memoria per ciascuna casa): valori accesi, carta e posizione, lingua, punto toccato, grafico della neve.
// L'ora del cursore si ritrova solo se si torna entro 6 ore e non e' ancora passata; altrimenti si riparte da adesso, per non leggere come attuale un'ora vecchia.
const RIC_K='pogoda_mappa_'+((MM.rd&&MM.rd.s)||'x');let RIC={};try{RIC=JSON.parse(localStorage.getItem(RIC_K))||{}}catch(e){}
if(TXT[RIC.l])lang=RIC.l;
const Q=id=>document.getElementById(id);
const pul=a=>a.map(x=>x==null?0:x);
// strati: 0 terreno, 1 nube, 2 pioggia, 3 neve, 4 neve accumulata, 5 vento, 6 temperatura (gruppo principale)
// 7 raffiche, 8 percepita, 9 umidita', 10 visibilita', 11 nuvolosita', 12 sole, 13 pressione, 14 temporali, 15 1500 m
// piu' valori insieme: ATT e' l'elenco dei valori accesi, in ordine di accensione. L'ultimo toccato colora la carta (strato),
// gli altri si leggono come numeri, scie o frecce (vento), linee (pressione) o velo bianco (nubi). Il radar vale solo per l'ora di adesso
// e sta sopra il colore scelto: accenderlo non nasconde gli altri valori, e accendere un altro valore non nasconde il radar.
const VOCI=[17,5,2,3,16,4,6,8,7,11,1,13,9,10,12,14,15];
const ICO={17:'📡',5:'🌬️',2:'🌧️',3:'🌨️',16:'⛄',4:'➕',6:'🌡️',8:'🥶',7:'💨',11:'☁️',1:'🌫️',13:'◎',9:'💧',10:'👁️',12:'☀️',14:'⛈️',15:'⛰️'};
let ATT=[5,17];const VELI=[11,1],TINTA={17:'#1450d7',2:'#1f6fe0',5:'#1c8a75',6:'#d2571c',11:'#7b8799',13:'#6a4fa3',16:'#5f41b9'};
function acceso(i){return ATT.includes(i)}
function presente(i){return !(manca(i)||(i==16&&!MD)||(i==17&&!MM.rd))}
function adessoH(){const h=Math.floor((Date.now()-Date.parse(C.t0+':00Z'))/3600e3);return Math.max(0,Math.min(H-1,h))}
function radarOra(){return acceso(17)&&!!MM.rd&&ora===adessoH()}
// lontano da adesso il radar non c'e': al suo posto, nello stesso punto dell'elenco, la precipitazione prevista
function visti(){const rr=radarOra(),a=[];for(const i of ATT){const v=i===17?(rr||!MM.rd?0:2):i;if(v&&presente(v)&&!a.includes(v))a.push(v)}return a}
// segue: il cursore sta su "adesso" e ci resta quando scocca l'ora, anche se la pagina e' rimasta aperta in tasca
let segue=true;
function risolvi(){if(segue&&ora!==adessoH()){ora=adessoH();Q('cur').value=ora}
 const a=visti(),rr=radarOra(),f=a.filter(i=>i!==13&&!VELI.includes(i)&&!(rr&&i===5));strato=f.length?f[f.length-1]:rr?17:(a.length?a[a.length-1]:0)}
let MD=null,C,N,H,dem,I,WX,AT,scalaK=null,im,ora=0,ora0=false,strato=17,sel=null,selL=null,giro=null,ACC=null,altri=false;
const fkc=Q('fk'),fkx=fkc.getContext('2d');let FK=null;
const cv=Q('ov'),cx=cv.getContext('2d'),lc=Q('lc'),lx=lc.getContext('2d'),pc=Q('pc'),px=pc.getContext('2d');
const VENTO={},UV={};
const mw=Q('mw'),st=Q('st');let S=1,z=1,tx=0,ty=0,VW=1,VH=1;
const LATI=MM.k.map(Number).sort((a,b)=>b-a);
function misura(){VW=mw.clientWidth;VH=mw.clientHeight;const s0=S;S=Math.max(VW,VH);return s0}
function zmin(){return +scalaK===LATI[0]?0.55:0.5}
function margine(){return +scalaK===LATI[0]?(largo.matches?56:104):0}
function limita(){const W=S*z,M=margine();tx=W>=VW?Math.min(0,Math.max(VW-W,tx)):(VW-W)/2;ty=W+M>=VH?Math.min(M,Math.max(VH-W,ty)):M+(VH-M-W)/2}
function applica(){limita();st.style.width=st.style.height=S+'px';st.style.transform='translate('+tx+'px,'+ty+'px) scale('+z+')';
 st.style.setProperty('--k',1/z);etichette();scalaGrafica()}
// le scritte restano della stessa grandezza: avvicino ogni scritta al suo punto quando si ingrandisce
function etichette(){const k=1/z;st.querySelectorAll('svg[data-k="'+scalaK+'"] text[data-a]').forEach(t=>{
 if(!t._a){const a=t.dataset.a.split(' ').map(Number);t._a=a;t._x=+t.getAttribute('x');t._y=+t.getAttribute('y')}
 t.setAttribute('x',t._a[0]+(t._x-t._a[0])*k);t.setAttribute('y',t._a[1]+(t._y-t._a[1])*k)})}
// passaggio tra le carte: stessi metri per pixel, la casa resta dov'e'
function cambia(k2){const l1=+scalaK,l2=+k2,hx=tx+S*z/2,hy=ty+S*z/2;if(!carica(k2))return false;z=z*l2/l1;tx=hx-S*z/2;ty=hy-S*z/2;part=[];testi();disegna();return true}
let fx_=null,fy_=null,avanti_=false;
function scegli(){const l=+scalaK,i=LATI.indexOf(l);
 if(i<LATI.length-1){const f=LATI[i+1],z2=z*f/l,hx=tx+S*z/2,hy=ty+S*z/2,t2=hx-S*z2/2,u2=hy-S*z2/2;
  const copre=t2<=1&&u2<=1&&t2+S*z2>=VW-1&&u2+S*z2>=VH-1;
  // la casa non e' al centro dello schermo: se si continua a ingrandire dentro la carta piu' stretta ci si passa lo stesso, con un piccolo spostamento
  const qx=((fx_==null?VW/2:fx_)-t2)/(S*z2),qy=((fy_==null?VH/2:fy_)-u2)/(S*z2),dentro=qx>.03&&qx<.97&&qy>.03&&qy<.97;
  if((copre&&z2>=1.15)||(avanti_&&dentro&&z2>=1.45))return cambia(String(f))}
 if(i>0&&z<0.98)return cambia(String(LATI[i-1]));
 return false}
function zoomA(f,x,y){const z2=Math.max(zmin(),Math.min(+scalaK===LATI[LATI.length-1]?4:5,z*f));tx=x-(x-tx)*z2/z;ty=y-(y-ty)*z2/z;z=z2;fx_=x;fy_=y;avanti_=f>1;scegli();applica();mosso()}
function mosso(){px.clearRect(0,0,pc.width,pc.height);if(modoV==='f'&&flussoAttivo())frecce();linee();fiocchi();if(sel!=null)info()}
// gesti: un dito sposta, due dita ingrandiscono, un tocco senza movimento sceglie il punto
const dita=new Map();let tocco=null,pizzico=false;
// il primo dito di un gesto azzera quelli rimasti appesi (un "alzato" perso rendeva muti tutti i tocchi seguenti)
mw.addEventListener('pointerdown',e=>{if(e.isPrimary)dita.clear();try{mw.setPointerCapture(e.pointerId)}catch(x){}dita.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(dita.size===1){tocco={x:e.clientX,y:e.clientY,t:Date.now(),fermo:true};pizzico=false}else{pizzico=true;if(tocco)tocco.fermo=false}mw.classList.add('tira')});
mw.addEventListener('pointermove',e=>{const p=dita.get(e.pointerId);if(!p)return;const r=mw.getBoundingClientRect();
 if(dita.size===1){if(tocco&&tocco.fermo&&Math.hypot(e.clientX-tocco.x,e.clientY-tocco.y)<(e.pointerType==='mouse'?5:14))return;if(tocco)tocco.fermo=false;tx+=e.clientX-p.x;ty+=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;applica();mosso();return}
 const [a,b]=[...dita.values()],d0=Math.hypot(a.x-b.x,a.y-b.y),m0=[(a.x+b.x)/2,(a.y+b.y)/2];p.x=e.clientX;p.y=e.clientY;
 const d1=Math.hypot(a.x-b.x,a.y-b.y),m1=[(a.x+b.x)/2,(a.y+b.y)/2];tx+=m1[0]-m0[0];ty+=m1[1]-m0[1];if(d0>0)zoomA(d1/d0,m1[0]-r.left,m1[1]-r.top)});
function fine(e){if(!dita.has(e.pointerId))return;dita.delete(e.pointerId);if(dita.size)return;mw.classList.remove('tira');
 if(e.type==='pointerup'&&tocco&&!pizzico&&tocco.fermo&&Date.now()-tocco.t<1200)tap(e);tocco=null;if(RD.vis&&strato!==17)rdDisegna();aggiornaFlusso()}
mw.addEventListener('pointerup',fine);mw.addEventListener('pointercancel',fine);
mw.addEventListener('wheel',e=>{e.preventDefault();const r=mw.getBoundingClientRect();zoomA(Math.exp(-e.deltaY*0.0018),e.clientX-r.left,e.clientY-r.top)},{passive:false});
mw.addEventListener('dblclick',e=>{const r=mw.getBoundingClientRect();zoomA(2,e.clientX-r.left,e.clientY-r.top)});
// un tocco apre i valori del punto; un tocco altrove li sposta li'; un tocco sullo stesso punto o la x li chiude
function tap(e){const r=st.getBoundingClientRect(),fx=(e.clientX-r.left)/r.width,fy=(e.clientY-r.top)/r.height;if(fx<0||fy<0||fx>1||fy>1){sel=null;info();return}
 if(sel!=null&&Math.hypot((fx-(sel%N+.5)/N)*r.width,(fy-(Math.floor(sel/N)+.5)/N)*r.height)<Math.max(22,r.width/N*.75)){sel=null;info();return}
 sel=Math.min(N-1,Math.floor(fy*N))*N+Math.min(N-1,Math.floor(fx*N));selL=+scalaK;info()}
// la prima carta (la piu' larga) si apre con circa 900 km di larghezza in vista: tutta la Polonia e i vicini, anche su un telefono in verticale
function centra(){z=+scalaK===LATI[0]&&LATI[0]>=1000?Math.min(1,Math.max(zmin(),1.33*VW/S,(VH-margine())/S)):1;tx=(VW-S*z)/2;ty=margine()||(VH-S*z)/2}
// carte nitide (3000 pixel) caricate dopo la pagina, se ci sono
function nitida(k){const img=st.querySelector('img[data-k="'+k+'"]');if(!img||img._hd)return;img._hd=1;const i=new Image();i.onload=()=>{img.src=i.src};i.src='carta_'+k+'.jpg'}
// ore arrivate vuote: si prende la riga piena piu' vicina (il 27/12 un'ora senza vento bloccava tutte le carte ravvicinate)
function righePiene(v){return v.map((r,i)=>{if(r&&r.some(x=>x!=null))return pul(r);for(let d=1;d<v.length;d++)for(const j of [i-d,i+d]){const q=v[j];if(q&&q.some(x=>x!=null))return pul(q)}throw new Error('campo vuoto')})}
function togliCarta(k){const i=LATI.indexOf(+k);if(i>=0)LATI.splice(i,1);const b=document.querySelector('#scale button[data-k="'+k+'"]');if(b){b.disabled=true;b.style.opacity=.4}}
// restituisce false se la carta non si puo' aprire: resta quella di prima
function carica(k){const m=MM.m[k];if(!m.pronto){try{prepara(m,k)}catch(e){console.error('carta '+k,e);togliCarta(k);return false}}scalaK=k;monta(m,k);return true}
function prepara(m,k){m.c.z=pul(m.c.z);['T','Td','pr','low','nuv','ws','wd','wg'].forEach(q=>{m.c[q]=righePiene(m.c[q])});
  ['p','cape','sw','vis','T850'].forEach(q=>{m.c[q]=(m.c[q]&&m.c[q].length&&m.c[q].some(r=>r&&r.some(x=>x!=null)))?m.c[q].map(r=>r&&r.some(x=>x!=null)?pul(r):null):null});
  const n=m.n,bin=atob(m.dem),d=new Uint16Array(n*n);for(let i=0;i<n*n;i++)d[i]=bin.charCodeAt(2*i)|(bin.charCodeAt(2*i+1)<<8);
  // interpolazione bicubica (Catmull-Rom) della griglia del modello: campi morbidi, senza quadretti
  const gi=new Uint16Array(16*n*n),gw=new Float32Array(16*n*n);
  const cr=t=>{const t2=t*t,t3=t2*t;return[(-t3+2*t2-t)/2,(3*t3-5*t2+2)/2,(-3*t3+4*t2+t)/2,(t3-t2)/2]};
  const G=m.c.G||13,cl=v=>Math.max(0,Math.min(G-1,v));
  for(let r=0;r<n;r++)for(let c=0;c<n;c++){const gx=(c+.5)/n*(G-1),gy=(r+.5)/n*(G-1),x0=Math.min(G-2,Math.floor(gx)),y0=Math.min(G-2,Math.floor(gy)),q=16*(r*n+c);
   const ax=cr(gx-x0),ay=cr(gy-y0);let j=0;
   for(let a=0;a<4;a++)for(let b=0;b<4;b++){gi[q+j]=cl(y0-1+a)*G+cl(x0-1+b);gw[q+j]=ay[a]*ax[b];j++}}
  // atlante del vento: risposte del rilievo a un vento unitario, riportate sulla griglia della carta
  let at=null;
  if(m.v){const nv=m.v.n,bv=atob(m.v.f),otto=!!m.v.scala,by=otto?1:2,nf=bv.length/by/(nv*nv),raw=new Float32Array(nf*nv*nv);
   for(let i=0;i<raw.length;i++){if(otto){let x=bv.charCodeAt(i);if(x>127)x-=256;raw[i]=x/m.v.scala}else{let x=bv.charCodeAt(2*i)|(bv.charCodeAt(2*i+1)<<8);if(x>32767)x-=65536;raw[i]=x/100}}
   at=[];for(let f=0;f<nf;f++){const a=new Float32Array(n*n);
    for(let r=0;r<n;r++)for(let c=0;c<n;c++){const fx=Math.max(0,Math.min(nv-1.001,(c+.5)/n*nv-.5)),fy=Math.max(0,Math.min(nv-1.001,(r+.5)/n*nv-.5)),x0=Math.floor(fx),y0=Math.floor(fy),wx=fx-x0,wy=fy-y0,o=f*nv*nv;
     a[r*n+c]=(raw[o+y0*nv+x0]*(1-wx)+raw[o+y0*nv+x0+1]*wx)*(1-wy)+(raw[o+(y0+1)*nv+x0]*(1-wx)+raw[o+(y0+1)*nv+x0+1]*wx)*wy}
    at.push(a)}}
  m.d=d;m.gi=gi;m.gw=gw;m.at=at;espandi(m.c);VENTO[k]={};UV[k]={};m.pronto=true}
function monta(m,k){C=m.c;N=m.n;H=C.ore;dem=m.d;I=m.gi;WX=m.gw;AT=m.at;ACC=m.acc||null;MD=null;if(m.md&&m.md.sd&&m.md.sd.length===C.z.length)MD={sd:m.md.sd.map(v=>v||0),z:m.md.z.map((v,i)=>v==null?C.z[i]:v)};cv.width=N;cv.height=N;im=cx.createImageData(N,N);
 if(!ora0){ora=adessoH();ora0=true}if(ora>H-1)ora=H-1;Q('cur').max=H-1;Q('cur').value=ora;if(sel!=null&&(!selL||selL!==+k)){const l=selL||+k,x=.5+((sel%N+.5)/N-.5)*l/+k,y=.5+((Math.floor(sel/N)+.5)/N-.5)*l/+k;sel=x>0&&y>0&&x<1&&y<1?Math.floor(y*N)*N+Math.floor(x*N):null}selL=+k;
 document.querySelectorAll('#mw [data-k]').forEach(e=>{e.style.display=e.dataset.k===k?'':'none'});
 document.querySelectorAll('#scale button').forEach(b=>{const on=b.dataset.k===k;b.setAttribute('aria-pressed',on);if(on&&b.offsetWidth){const s=Q('scale');s.scrollLeft=b.offsetLeft-s.offsetLeft-(s.clientWidth-b.offsetWidth)/2}});
 risolvi();
 giorni();nitida(k)}
function bl(a,k){const q=16*k;let v=0;for(let j=0;j<16;j++)v+=a[I[q+j]]*WX[q+j];return v}
// vento del modello come componenti (verso est, verso nord), km/h, sulla griglia del modello
function uvModello(h){const c=UV[scalaK];if(c[h])return c[h];
 const u=C.ws[h].map((v,i)=>-v*Math.sin(C.wd[h][i]*Math.PI/180)),v=C.ws[h].map((v,i)=>-v*Math.cos(C.wd[h][i]*Math.PI/180));return c[h]=[u,v]}
// stabilita' dell'ora: numero di Froude dal vento medio e dal gradiente termico tra le celle del modello
function froude(h){const m=MM.m[scalaK];if(!m.v)return 1;
 const U=Math.max(0.5,C.ws[h].reduce((a,b)=>a+b,0)/C.ws[h].length/3.6),T=C.T[h].reduce((a,b)=>a+b,0)/C.T[h].length/10;
 const N2=9.81/(273.15+T)*(C.gamma[h]/1000+0.0098);if(N2<=1e-6)return 4;
 const fr=U/(Math.sqrt(N2)*Math.max(100,m.v.rilievo));return fr*fr}
function pesiClassi(h){const cl=MM.m[scalaK].v.classi,f2=froude(h);
 if(f2>=cl[0])return[[0,1]];if(f2<=cl[cl.length-1])return[[cl.length-1,1]];
 for(let i=0;i<cl.length-1;i++)if(f2<=cl[i]&&f2>=cl[i+1]){const w=Math.log(cl[i]/f2)/Math.log(cl[i]/cl[i+1]);return[[i,1-w],[i+1,w]]}
 return[[0,1]]}
// vento sul rilievo (metodo Lens): combinazione delle risposte unitarie pesata con il vento del modello in ogni punto
function vento(h){const c=VENTO[scalaK];if(c[h])return c[h];if(Object.keys(c).length>50)for(const q in c)delete c[q];
 const [mu,mv]=uvModello(h),u=new Float32Array(N*N),v=new Float32Array(N*N),s=new Float32Array(N*N),r=new Float32Array(N*N);
 const pc_=AT?pesiClassi(h):null;
 for(let k=0;k<N*N;k++){const U=bl(mu,k),V=bl(mv,k);let a=U,b=V;
  if(AT){a=0;b=0;for(const [ci,w] of pc_){const o=4*ci;a+=w*(U*AT[o][k]+V*AT[o+2][k]);b+=w*(U*AT[o+1][k]+V*AT[o+3][k])}}
  u[k]=a;v[k]=b;s[k]=Math.hypot(a,b);r[k]=Math.max(0.5,Math.min(1.9,s[k]/Math.max(3,Math.hypot(U,V))))}
 return c[h]={u:u,v:v,s:s,r:r,fr:AT?froude(h):null}}
const sat=x=>Math.exp(17.625*x/(243.04+x));
function tw(t,u){u=Math.max(5,Math.min(99,u));return t*Math.atan(0.151977*Math.sqrt(u+8.313659))+Math.atan(t+u)-Math.atan(u-1.676331)+0.00391838*Math.pow(u,1.5)*Math.atan(0.023101*u)-4.686035}
// i campi arrivano ogni ora per i primi due giorni, poi ogni 3 ore: qui si riempie in mezzo, cosi' il resto del codice ragiona a ore
function espandi(c){if(!c.hh||c.piena)return;const hh=c.hh,n=hh[hh.length-1]+1,K=['T','Td','low','nuv','ws','wg','p','cape','sw','vis','T850'];
 const giu=new Int32Array(n);let j=0;for(let h=0;h<n;h++){while(j+1<hh.length&&hh[j+1]<=h)j++;giu[h]=j}
 const lin=(a,b,w)=>!a||!b?(w<1e-9?a:null):a.map((x,i)=>x==null?b[i]:b[i]==null?x:x+(b[i]-x)*w);
 const q=(h)=>{const a=giu[h],b=Math.min(a+1,hh.length-1),w=b>a?(h-hh[a])/(hh[b]-hh[a]):0;return[a,b,w]};
 for(const k of K){const v=c[k];if(!v)continue;const o=[];for(let h=0;h<n;h++){const [a,b,w]=q(h);o.push(w<1e-9?v[a]:lin(v[a],v[b],w))}c[k]=o}
 {const v=c.wd,o=[];for(let h=0;h<n;h++){const [a,b,w]=q(h);o.push(w<1e-9?v[a]:v[a].map((x,i)=>{const d=((v[b][i]-x+540)%360)-180;return x+d*w}))}c.wd=o}
 {const v=c.pr,o=[],g=[];for(let h=0;h<n;h++){const [a,b,w]=q(h);o.push(w<1e-9?v[a]:v[b]);g.push(c.gamma[a]+(c.gamma[b]-c.gamma[a])*w)}c.pr=o;c.gamma=g}
 c.ore=n;c.piena=true}
const CHIAVE={12:'sw',13:'p',14:'cape',15:'T850'};
function manca(i){const k=CHIAVE[i];return !!k&&!(C[k]&&C[k][ora])}
function modelloOra(){let m=null;for(const [h,n] of C.seg||[])if(ora>=h)m=n;return m?(MM.nomi[m]||m):(MM.m[scalaK].nm||MM.modello)}
function punto(k,h){const z0=bl(C.z,k),T0=bl(C.T[h],k)/10,D0=bl(C.Td[h],k)/10,g=C.gamma[h],dz=dem[k]-z0;
 const T=T0+g*dz/1000,Td=Math.min(T,D0-0.002*dz),ur=Math.min(100,100*sat(Td)/sat(T));
 const base=z0+125*Math.max(0,T0-D0),low=Math.max(0,bl(C.low[h],k)),nube=ur>=96||(g<-2&&base<=dem[k]&&low>=50);
 // precipitazione che cresce con la quota rispetto alla cella del modello (circa +6% ogni 100 m, valore tipico dei Carpazi)
 const pr=Math.max(0,bl(C.pr[h],k)/10)*Math.max(0.6,Math.min(1.6,1+0.0006*dz));
 const sn=Math.max(Math.min(1,Math.max(0,(ur-94)/3)),(g<-2&&low>=50)?Math.min(1,Math.max(0,(dem[k]-base+40)/80)):0);
 const w=tw(T,ur);
 return{z:dem[k],T:T,Td:Td,ur:ur,nube:nube,sn:sn,mgla:nube&&g>=-2&&dz<0,low:low,pr:pr,tw:w,neve:pr>=0.1&&w<=1.0,cm:pr*Math.max(0,Math.min(1,(pr-0.05)/0.1))*(w<=0.5?1:w<=1.5?1-0.5*(w-0.5):w<=2?(2-w):0)*(T>=0?1:Math.min(2,1-T*0.1)),base:base}}
function percepita(T,v){return(T<=10&&v>4.8)?13.12+0.6215*T-11.37*Math.pow(v,0.16)+0.3965*T*Math.pow(v,0.16):T}
function visib(p,k,h){const v=C.vis&&C.vis[h]?Math.max(0.05,bl(C.vis[h],k)/10):null;const f=p.sn>0.5?0.15+0.5*(1-p.sn):null;
 return v==null?f:(f==null?v:Math.min(v,f))}
// neve fresca che resta al suolo, ora per ora e punto per punto: quella che cade meno quella che fonde (gradi-ora)
function accumula(){const m=MM.m[scalaK];if(m.acc){ACC=m.acc;return}
 const a=new Float32Array(H*N*N);for(let h=0;h<H;h++){const o=h*N*N,q=(h-1)*N*N;for(let k=0;k<N*N;k++){const p=punto(k,h);
  const fusione=p.T>0?p.T*(0.15+(p.tw>1.5?0.12*p.pr:0)):0;a[o+k]=Math.max(0,(h?a[q+k]:0)+p.cm-fusione)}}
 m.acc=a;ACC=a}
// scale di colore: [valore, [r,g,b]] sfumate, oppure a gradini per la neve
const SF=[[0.1,[214,218,252],'0,1'],[0.5,[160,155,235],'0,5'],[1,[118,98,210],'1'],[2,[78,42,160],'2+']];
// manto al suolo dal modello, corretto per la quota (circa +15% ogni 100 m sopra la cella del modello)
function manto(k){if(!MD)return null;const d=bl(MD.sd,k),z0=bl(MD.z,k);const oggi=Math.max(0,d*Math.max(0,Math.min(2.5,1+0.0015*(dem[k]-z0)))),h=adessoH();
 if(ora===h)return oggi;if(!ACC)accumula();return Math.max(0,oggi+ACC[ora*N*N+k]-ACC[h*N*N+k])}
const SM=[[1,[232,236,255],'1'],[5,[196,200,248],'5'],[10,[160,155,235],'10'],[20,[125,105,215],'20'],[40,[95,65,185],'40'],[80,[65,30,135],'80+']];
const SA=[[0.5,[232,236,255],'0,5'],[2,[196,200,248],'2'],[5,[160,155,235],'5'],[10,[125,105,215],'10'],[20,[95,65,185],'20'],[40,[65,30,135],'40+']];
const ST=[[-20,[40,30,110]],[-14,[49,54,149]],[-7,[69,117,180]],[-2,[116,173,209]],[0,[205,232,243]],[2,[255,250,200]],[6,[254,217,118]],[11,[253,160,80]],[17,[240,101,60]],[24,[212,45,38]],[32,[150,0,38]]];
const SW=[[0,[214,226,236]],[5,[170,205,226]],[10,[118,180,212]],[20,[86,170,150]],[30,[150,200,90]],[40,[245,210,80]],[55,[244,150,60]],[70,[218,70,64]],[90,[160,40,120]]];
const SU=[[30,[168,120,70]],[50,[222,196,140]],[70,[200,226,214]],[85,[96,180,190]],[100,[30,110,160]]];
const SV=[[0.1,[250,250,252]],[0.5,[225,228,234]],[1,[190,196,210]],[3,[150,160,180]],[10,[120,130,150]]];
const SP=[[985,[70,110,190]],[1000,[150,180,225]],[1013,[240,240,240]],[1025,[240,190,150]],[1040,[200,100,80]]];
const SC=[[50,[255,245,170]],[300,[253,200,90]],[1000,[240,110,50]],[2500,[190,30,60]]];
const SS=[[0,[60,70,90]],[100,[150,140,110]],[300,[250,214,120]],[600,[255,180,40]]];
function sfuma(S,t){if(t<=S[0][0])return S[0][1];for(let i=1;i<S.length;i++)if(t<=S[i][0]){const a=S[i-1],b=S[i],w=(t-a[0])/(b[0]-a[0]);return[a[1][0]+(b[1][0]-a[1][0])*w,a[1][1]+(b[1][1]-a[1][1])*w,a[1][2]+(b[1][2]-a[1][2])*w]}return S[S.length-1][1]}
function classe(S,v){let c=S[0][1];for(const x of S)if(v>=x[0])c=x[1];return c}
const num=(x,n)=>(x==null||isNaN(x))?'–':x.toFixed(n||0).replace('.',',').replace('-','−');
const MANCA={12:'sw',13:'p',14:'cape',15:'T850'};
// ---- campi di precipitazione e neve: calcolati su tutta la carta e lisciati (piu' per le carte larghe), cosi' il fondo e' sfumato e non a chiazze
function raggio(){const l=+scalaK;return l>=1000?3:l>=400?2:l>=100?1:0}
function sfoca(a,r){if(!r)return a;const n=N,b=new Float32Array(n*n),w=2*r+1;
 for(let y=0;y<n;y++){let s=0;for(let x=-r;x<=r;x++)s+=a[y*n+Math.max(0,Math.min(n-1,x))];for(let x=0;x<n;x++){b[y*n+x]=s/w;s+=a[y*n+Math.min(n-1,x+r+1)]-a[y*n+Math.max(0,x-r)]}}
 for(let x=0;x<n;x++){let s=0;for(let y=-r;y<=r;y++)s+=b[Math.max(0,Math.min(n-1,y))*n+x];for(let y=0;y<n;y++){a[y*n+x]=s/w;s+=b[Math.min(n-1,y+r+1)*n+x]-b[Math.max(0,y-r)*n+x]}}
 return a}
const frNeve=tw=>Math.max(0,Math.min(1,(1.8-tw)/1.3));  // 1 = neve, 0 = pioggia, continuo
function campiPrec(){const n=N*N,pr=new Float32Array(n),cm=new Float32Array(n),fp=new Float32Array(n);
 for(let k=0;k<n;k++){const p=punto(k,ora);pr[k]=p.pr>=0.05?p.pr:0;cm[k]=p.cm;fp[k]=pr[k]*frNeve(p.tw)}
 const r=raggio();sfoca(pr,r);sfoca(cm,r);sfoca(fp,r);return{pr:pr,cm:cm,fr:k=>pr[k]>0.01?fp[k]/pr[k]:0}}
function campoUnico(f){const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=f(k);return sfoca(a,raggio())}
function disegna(){risolvi();const d=im.data;if(visti().includes(4))accumula();const velo=visti().filter(i=>VELI.includes(i)&&i!==strato);const vuoto=manca(strato)||(strato==16&&!MD);
 const CP=(strato==2||strato==3)&&!vuoto?campiPrec():null,CA=strato==4&&!vuoto?campoUnico(k=>ACC[ora*N*N+k]):null,CM=strato==16&&!vuoto?campoUnico(k=>manto(k)):null;
 const W=(strato==5||strato==7||strato==8)?vento(ora):null,nevica=visti().includes(2)||visti().includes(3);let fk=CP?new Float32Array(N*N):null;
 if(!fk&&nevica){const q=campiPrec();fk=new Float32Array(N*N);for(let k=0;k<N*N;k++)if(q.cm[k]>=0.02&&q.fr(k)>0.05)fk[k]=Math.max(0.03,q.cm[k])}
 for(let k=0;k<N*N;k++){let c=null,a=0;
  if(strato&&!vuoto){const p=(strato==2||strato==3||strato==4||strato==16)?null:punto(k,ora);
   switch(strato){
   case 1:{const q=p.sn;c=[95+155*q,102+148*q,118+135*q];a=Math.max(222*q,p.low*1.15*(1-q));break}
   case 2:{const q=CP.pr[k];if(q>=0.03){const f=CP.fr(k),sb=Math.min(1,q/0.25),ac=(1-f)*Math.min(235,90+q*90)+f*Math.min(175,55+q*60);
     c=[30+146*f,100+70*f,210+28*f];a=ac*sb;if(f>0.05)fk[k]=Math.max(0.03,CP.cm[k])}break}
   case 3:{const v=CP.cm[k];if(v>=0.02){c=sfuma(SF,v);a=215*Math.min(1,v/0.25);fk[k]=v}break}
   case 4:{const v=CA[k];if(v>=0.1){c=sfuma(SA,v);a=215*Math.min(1,v/0.6)}break}
   case 16:{const v=CM[k];if(v>=0.3){c=sfuma(SM,v);a=205*Math.min(1,v/2)}break}
   case 5:c=sfuma(SW,W.s[k]);a=165;break;
   case 6:c=sfuma(ST,p.T);a=155;break;
   case 7:c=sfuma(SW,bl(C.wg[ora],k)*W.r[k]);a=165;break;
   case 8:c=sfuma(ST,percepita(p.T,W.s[k]));a=155;break;
   case 9:c=sfuma(SU,p.ur);a=150;break;
   case 10:{const v=visib(p,k,ora);if(v!=null&&v<10){c=sfuma(SV,v);a=Math.min(225,60+165*Math.max(0,1-Math.log10(v*10)/2))}break}
   case 11:{const v=Math.max(0,Math.min(100,bl(C.nuv[ora],k)));c=[248,249,252];a=v*2.0;break}
   case 12:{const v=Math.max(0,bl(C.sw[ora],k));c=sfuma(SS,v);a=v<5?120:150;break}
   case 13:c=sfuma(SP,bl(C.p[ora],k)/10);a=110;break;
   case 14:{const v=Math.max(0,bl(C.cape[ora],k));if(v>=50){c=sfuma(SC,v);a=Math.min(200,80+v/10)}break}
   case 15:c=sfuma(ST,bl(C.T850[ora],k)/10);a=155;break}}
  // nubi come velo bianco (o grigio) sopra il colore gia' scelto
  for(const q of velo){let vc,va;if(q===11){vc=[250,250,252];va=Math.max(0,Math.min(100,bl(C.nuv[ora],k)))/100*.62}else{const g=punto(k,ora),w=g.sn;vc=[95+155*w,102+148*w,118+135*w];va=Math.max(.85*w,g.low/100*.4*(1-w))}
   const a0=c?a/255:0,A=va+a0*(1-va);if(A>0){c=[0,1,2].map(j=>(vc[j]*va+(c?c[j]:0)*a0*(1-va))/A);a=A*255}}
  const o=4*k;if(c){d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=a}else{d[o+3]=0}}
 cx.putImageData(im,0,0);FK=fk;linee();fiocchi();aggiornaFlusso();tempo();info()}
// ---- linee: isobare, isoterma di zero gradi (quadrati in marcia sulla griglia della carta)
function campoLinea(strato){if(strato==13){const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=bl(C.p[ora],k)/10;return{a:a,passo:2,fmt:v=>num(v,0)}}
 if(strato==6||strato==8){const a=new Float32Array(N*N);const W=strato==8?vento(ora):null;for(let k=0;k<N*N;k++){const p=punto(k,ora);a[k]=W?percepita(p.T,W.s[k]):p.T}return{a:a,livelli:[0],fmt:()=>'0°'}}
 if(strato==15){const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=bl(C.T850[ora],k)/10;return{a:a,passo:2,fmt:v=>num(v,0)+'°'}}
 return null}
function linee(){const r=window.devicePixelRatio||1,w=VW*r,h=VH*r;if(lc.width!==w)lc.width=w;if(lc.height!==h)lc.height=h;
 lx.clearRect(0,0,w,h);const a=visti();for(const i of [13,6,8,15])if(a.includes(i)&&(i==13||i==6||i===strato))linea(campoLinea(i),r);numeri(r)}
// ---- numeri sulla carta per i valori accesi che non danno il colore: una targhetta per punto, una riga per valore
function valore(i,p,k,W){switch(i){
 case 2:return p.pr>=0.1?[(p.tw<=1.5?'🌨️ ':'🌧️ ')+num(p.pr,1)+' mm',p.tw<=1.5?'#5f41b9':'#1450c0']:null;
 case 3:return p.cm>=0.1?['🌨️ '+num(p.cm,1)+' cm/h','#5f41b9']:null;
 case 4:{const v=ACC?ACC[ora*N*N+k]:0;return v>=0.5?['+'+num(v,0)+' cm','#5f41b9']:null}
 case 5:return[num(W.s[k],0)+' km/h','#0f6354',Math.atan2(W.u[k],W.v[k])];
 case 6:return[num(p.T,0)+'°',p.T<=0?'#1450c0':'#b23c0a'];
 case 7:return['↯ '+num(bl(C.wg[ora],k)*W.r[k],0)+' km/h','#8a2f1f'];
 case 8:return['~'+num(percepita(p.T,W.s[k]),0)+'°','#7a3d8c'];
 case 9:return[num(p.ur,0)+' %','#1e6ea0'];
 case 10:{const v=visib(p,k,ora);return v==null?null:[(v<1?num(v*1000,0)+' m':num(v,0)+' km'),'#4a4f5c']}
 case 12:return[num(Math.max(0,bl(C.sw[ora],k)),0)+' W','#8f6100'];
 case 14:{const v=bl(C.cape[ora],k);return v>=50?[num(v,0)+' J','#b01e3c']:null}
 case 15:return[num(bl(C.T850[ora],k)/10,0)+'°','#8a4a00'];
 case 16:{const v=manto(k);return v>=0.5?[num(v,0)+' cm '+TXT[lang].aterra,'#5f41b9']:null}}return null}
let NOMI={k:''};
function nomi(){const q=S*z,k=scalaK+'|'+q.toFixed(0)+'|'+lang;if(NOMI.k===k)return NOMI.b;const o=st.getBoundingClientRect(),b=[];
 st.querySelectorAll('svg[data-k="'+scalaK+'"] text').forEach(t=>{const c=t.getBoundingClientRect();if(c.width)b.push([c.left-o.left,c.top-o.top,c.right-o.left,c.bottom-o.top])});NOMI={k:k,b:b};return b}
const SCARTI=[[0,0],[0,-20],[0,20],[-24,0],[24,0],[0,-34],[0,34],[-26,-24],[26,-24],[-26,24],[26,24]];
function libero(X,Y,w,h){const b=nomi();let m=null,mv=1e9;for(const [dx,dy] of SCARTI){const x=X+dx-tx,y=Y+dy-ty;let a=0;for(const c of b){const u=Math.min(x+w/2,c[2])-Math.max(x-w/2,c[0]),v=Math.min(y+h/2,c[3])-Math.max(y-h/2,c[1]);if(u>0&&v>0)a+=u*v}if(a<mv-.5){mv=a;m=[X+dx,Y+dy]}if(!a)break}return m}
function numeri(r){if(analisi())return;const el=visti().filter(i=>i!==strato&&!VELI.includes(i)&&i!==13&&i!==5);if(!el.length)return;
 if(el.includes(4)&&!ACC)accumula();const W=vento(ora),q=S*z,n=Math.max(1,Math.round(q/(largo.matches?128:96))),dy=15,alt=el.length*dy+5;
 lx.textBaseline='middle';lx.textAlign='left';lx.font='700 '+(12*r)+'px system-ui,sans-serif';
 const alto=largo.matches?66:104,basso=VH-34;
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const fx=(i+.5)/n,fy=(j+.5)/n;let X=tx+fx*q,Y=ty+fy*q;if(X<26||X>VW-26||Y<alto+alt/2||Y>basso-alt/2)continue;
  const k=Math.floor(fy*N)*N+Math.floor(fx*N),p=punto(k,ora),L=el.map(v=>valore(v,p,k,W)).filter(Boolean);if(!L.length)continue;
  const wd=L.map(l=>lx.measureText(l[0]).width+(l[2]!=null?15*r:0)),w=Math.max(...wd)+10*r,h=(L.length*dy+5)*r;[X,Y]=libero(X,Y,w/r,h/r);const x0=X*r-w/2,y0=Y*r-h/2;
  lx.beginPath();if(lx.roundRect)lx.roundRect(x0,y0,w,h,6*r);else lx.rect(x0,y0,w,h);lx.fillStyle='rgba(255,253,246,.86)';lx.fill();
  L.forEach((l,m)=>{const y=y0+(2.5+dy*(m+.5))*r;let x=X*r-wd[m]/2;lx.fillStyle=l[1];
   if(l[2]!=null){lx.save();lx.translate(x+5.5*r,y);lx.rotate(l[2]);lx.beginPath();lx.moveTo(0,-6*r);lx.lineTo(4*r,5*r);lx.lineTo(0,2.5*r);lx.lineTo(-4*r,5*r);lx.closePath();lx.fill();lx.restore();x+=15*r}
   lx.fillText(l[0],x,y+.5*r)})}}
function linea(L,r){if(!L)return;const a=L.a;let lo=1e9,hi=-1e9;for(const v of a){if(v<lo)lo=v;if(v>hi)hi=v}
 const liv=L.livelli||(()=>{const o=[];for(let v=Math.ceil(lo/L.passo)*L.passo;v<=hi;v+=L.passo)o.push(v);return o})();
 const q_=S*z/N*r,P=(c,rr)=>[tx*r+(c+.5)*q_,ty*r+(rr+.5)*q_];
 lx.lineJoin='round';lx.lineCap='round';
 for(const v of liv){const seg=[];
  for(let r=0;r<N-1;r++)for(let c=0;c<N-1;c++){const q=[a[r*N+c],a[r*N+c+1],a[(r+1)*N+c+1],a[(r+1)*N+c]];
   const idx=(q[0]>v?8:0)|(q[1]>v?4:0)|(q[2]>v?2:0)|(q[3]>v?1:0);if(idx===0||idx===15)continue;
   const e=[(()=>{const t=(v-q[0])/(q[1]-q[0]);return[c+t,r]})(),(()=>{const t=(v-q[1])/(q[2]-q[1]);return[c+1,r+t]})(),(()=>{const t=(v-q[3])/(q[2]-q[3]);return[c+t,r+1]})(),(()=>{const t=(v-q[0])/(q[3]-q[0]);return[c,r+t]})()];
   const T={1:[[2,3]],2:[[1,2]],3:[[1,3]],4:[[0,1]],5:[[0,3],[1,2]],6:[[0,2]],7:[[0,3]],8:[[0,3]],9:[[0,2]],10:[[0,1],[2,3]],11:[[0,1]],12:[[1,3]],13:[[1,2]],14:[[2,3]]}[idx];
   for(const [i,j] of T)seg.push([e[i],e[j]])}
  if(!seg.length)continue;
  const zero=L.livelli;
  lx.strokeStyle='rgba(255,255,255,.8)';lx.lineWidth=(zero?3.6:3.2)*r;lx.beginPath();for(const [p,q] of seg){const A=P(p[0],p[1]),B=P(q[0],q[1]);lx.moveTo(A[0],A[1]);lx.lineTo(B[0],B[1])}lx.stroke();
  lx.strokeStyle=zero?'#1b3f8f':'rgba(30,34,48,.8)';lx.lineWidth=(zero?1.6:1.3)*r;if(zero)lx.setLineDash([5*r,4*r]);lx.stroke();lx.setLineDash([]);
  // etichetta: sul tratto piu' vicino al centro di ogni quarto di carta in cui la linea passa
  const usati=[];for(const [qx,qy] of [[.3,.3],[.7,.7],[.7,.3],[.3,.7]]){let best=null,bd=1e9;
   for(const [p] of seg){const dd=Math.hypot(p[0]/N-qx,p[1]/N-qy);if(dd<bd){bd=dd;best=p}}
   if(!best||bd>.22||usati.some(u=>Math.hypot(u[0]-best[0],u[1]-best[1])<N*.25))continue;usati.push(best);
   const A=P(best[0],best[1]),t=L.fmt(v);lx.font=(600*1)+' '+(11*r)+'px system-ui,sans-serif';lx.textAlign='center';lx.textBaseline='middle';
   lx.lineWidth=3.5*r;lx.strokeStyle='rgba(255,255,255,.95)';lx.strokeText(t,A[0],A[1]);lx.fillStyle=zero?'#1b3f8f':'#1e2230';lx.fillText(t,A[0],A[1])}}}
// ---- fiocchi di neve (come su Windy): piu' fitti e piu' grandi dove nevica di piu'. Ancorati alla carta, non allo schermo.
function fiocchi(){const r=window.devicePixelRatio||1,w=VW*r,h=VH*r;if(fkc.width!==w)fkc.width=w;if(fkc.height!==h)fkc.height=h;
 fkx.clearRect(0,0,w,h);if(!FK||analisi())return;
 const q=S*z,gf=22/q,n=Math.ceil(1/gf),i0=Math.max(0,Math.floor(-tx/q/gf)),i1=Math.min(n,Math.ceil((VW-tx)/q/gf)),j0=Math.max(0,Math.floor(-ty/q/gf)),j1=Math.min(n,Math.ceil((VH-ty)/q/gf));
 const rnd=(i,j,s)=>{let x=Math.imul(i+1,374761393)^Math.imul(j+1,668265263)^Math.imul(s+7,1274126177);x=Math.imul(x^(x>>>13),1103515245);return((x^(x>>>16))>>>0)/4294967296};
 const lista=[];
 for(let j=j0;j<j1;j++)for(let i=i0;i<i1;i++){const fx=(i+.1+.8*rnd(i,j,1))*gf,fy=(j+.1+.8*rnd(i,j,2))*gf;if(fx>=1||fy>=1)continue;
  const v=FK[Math.floor(fy*N)*N+Math.floor(fx*N)];if(!(v>=0.03))continue;
  if(rnd(i,j,3)>0.9*(1-Math.exp(-v/0.9)))continue;
  lista.push([(tx+fx*q)*r,(ty+fy*q)*r,(1.5+Math.min(5,3.3*Math.sqrt(v))*(0.85+0.3*rnd(i,j,4)))*r,v<0.25?0:1])}
 const traccia=L=>{fkx.beginPath();for(const [x,y,R] of L){for(let a=0;a<3;a++){const t=a*Math.PI/3+Math.PI/6,c=Math.cos(t)*R,s_=Math.sin(t)*R;fkx.moveTo(x-c,y-s_);fkx.lineTo(x+c,y+s_)}
   if(R>5*r)for(let a=0;a<6;a++){const t=a*Math.PI/3+Math.PI/6,c=Math.cos(t),s_=Math.sin(t),b=R*0.62,l=R*0.3,tx_=-s_,ty_=c;
    fkx.moveTo(x+c*b+tx_*l,y+s_*b+ty_*l);fkx.lineTo(x+c*R*0.9,y+s_*R*0.9);fkx.lineTo(x+c*b-tx_*l,y+s_*b-ty_*l)}}};
 fkx.lineCap='round';fkx.lineJoin='round';
 // nevicata debole: fiocchi piccoli, sottili e un po' trasparenti; forte: pieni e con bordo scuro
 for(const forte of [0,1]){const L=lista.filter(f=>f[3]===forte);if(!L.length)continue;
  fkx.globalAlpha=forte?1:0.78;traccia(L);fkx.strokeStyle='rgba(28,45,110,.9)';fkx.lineWidth=(forte?2.9:2.2)*r;fkx.stroke();
  traccia(L);fkx.strokeStyle='#fff';fkx.lineWidth=(forte?1.3:1.0)*r;fkx.stroke()}
 fkx.globalAlpha=1}
// ---- vento: scie che seguono il flusso (di base) oppure frecce ferme, a scelta. La scelta resta sul dispositivo.
// L'inchiostro si decide sul colore vero che c'e' sotto (carta + strato + radar): scuro sul chiaro, chiaro sullo scuro.
let part=[],anim=null,fuoriVista=false,modoV='s';try{if(localStorage.getItem('pogoda_vento')==='f')modoV='f'}catch(e){}
const SCURO='#0f1a33',CHIARO='#ffffff',FONDO={};let LUM=null;
function fondo(){if(FONDO[scalaK])return FONDO[scalaK];const img=st.querySelector('img[data-k="'+scalaK+'"]');if(!img)return null;
 if(!img.complete||!img.naturalWidth){if(!img._l){img._l=1;img.addEventListener('load',()=>{if(flussoAttivo())aggiornaFlusso()},{once:true})}return null}
 const c=document.createElement('canvas');c.width=c.height=N;c.getContext('2d').drawImage(img,0,0,N,N);return FONDO[scalaK]=c}
const lumC=document.createElement('canvas');
function luce(){try{lumC.width=lumC.height=N;const x=lumC.getContext('2d',{willReadFrequently:true}),f=fondo();x.fillStyle='#d8dccf';x.fillRect(0,0,N,N);if(f)x.drawImage(f,0,0);
  x.drawImage(cv,0,0,N,N);if(rdc.style.display!=='none'&&rdc.width>10)x.drawImage(rdc,0,0,N,N);
  const d=x.getImageData(0,0,N,N).data;LUM=new Uint8Array(N*N);for(let k=0;k<N*N;k++)LUM[k]=.3*d[4*k]+.59*d[4*k+1]+.11*d[4*k+2]>112?1:0}catch(e){LUM=null}}
function flussoAttivo(){return !analisi()&&!fuoriVista&&(acceso(5)||acceso(7))}
function aggiornaFlusso(){const on=flussoAttivo(),f=modoV==='f';
 if((!on||f)&&anim){cancelAnimationFrame(anim);anim=null}
 if(!on){px.clearRect(0,0,pc.width,pc.height);return}
 const r=window.devicePixelRatio||1,w=VW*r,h=VH*r;if(pc.width!==w||pc.height!==h){pc.width=w;pc.height=h;part=[]}
 luce();if(f){frecce();return}
 if(!part.length){const n=Math.round(Math.min(1400,w*h/(r*r)/90));for(let i=0;i<n;i++)part.push(nuova(w,h,true))}
 if(!anim)anim=requestAnimationFrame(passo)}
function nuova(w,h,a){return{x:Math.random()*w,y:Math.random()*h,e:a?Math.floor(Math.random()*90):0}}
function passo(){const r=window.devicePixelRatio||1,w=pc.width,h=pc.height,W=vento(ora);
 px.globalCompositeOperation='destination-in';px.fillStyle='rgba(0,0,0,0.93)';px.fillRect(0,0,w,h);px.globalCompositeOperation='source-over';
 const chiare=[];px.lineCap='round';px.beginPath();
 const k_=0.03*S*r/370*Math.sqrt(z),q_=S*z*r;
 for(const p of part){const fx=(p.x-tx*r)/q_,fy=(p.y-ty*r)/q_;if(fx<0||fy<0||fx>=1||fy>=1){Object.assign(p,nuova(w,h,false));continue}
  const k=Math.floor(fy*N)*N+Math.floor(fx*N);
  const dx=W.u[k]*k_,dy=-W.v[k]*k_,x2=p.x+dx,y2=p.y+dy;
  if(Math.abs(dx)+Math.abs(dy)>0.02){if(!LUM||LUM[k]){px.moveTo(p.x,p.y);px.lineTo(x2,y2)}else chiare.push(p.x,p.y,x2,y2)}
  p.x=x2;p.y=y2;p.e++;
  if(p.e>90||p.x<0||p.y<0||p.x>w||p.y>h||W.s[k]<0.7)Object.assign(p,nuova(w,h,false))}
 px.lineWidth=1.35*r;px.globalAlpha=.74;px.strokeStyle=SCURO;px.stroke();
 if(chiare.length){px.beginPath();for(let i=0;i<chiare.length;i+=4){px.moveTo(chiare[i],chiare[i+1]);px.lineTo(chiare[i+2],chiare[i+3])}px.lineWidth=1.6*r;px.globalAlpha=.95;px.strokeStyle=CHIARO;px.stroke()}
 px.globalAlpha=1;anim=requestAnimationFrame(passo)}
// frecce: una ogni 46 pixel circa, ferme sulla carta; piu' lunghe e spesse dove il vento e' piu' forte, un punto dove e' calmo. Lasciano liberi i nomi.
function frecce(){const r=window.devicePixelRatio||1,W=vento(ora),q=S*z,n=Math.max(4,Math.round(q/(largo.matches?54:46))),nn=nomi();
 px.setTransform(1,0,0,1,0,0);px.clearRect(0,0,pc.width,pc.height);if(!LUM)luce();const G=[[],[]];
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const fx=(i+.5)/n,fy=(j+.5)/n,X=tx+fx*q,Y=ty+fy*q;if(X<-20||Y<-20||X>VW+20||Y>VH+20)continue;
  if(Math.hypot(X-tx-q/2,Y-ty-q/2)<18||nn.some(c=>X-tx>c[0]-5&&X-tx<c[2]+5&&Y-ty>c[1]-3&&Y-ty<c[3]+3))continue;
  const k=Math.floor(fy*N)*N+Math.floor(fx*N);G[!LUM||LUM[k]?0:1].push([X,Y,W.u[k],W.v[k],W.s[k]])}
 px.lineCap='round';px.lineJoin='round';
 G.forEach((L,g)=>{for(const fase of [0,1]){px.strokeStyle=px.fillStyle=fase?(g?CHIARO:SCURO):(g?'rgba(15,26,51,.55)':'rgba(255,255,255,.75)');
  for(const [X,Y,u,v,s] of L){if(s<2){px.beginPath();px.arc(X*r,Y*r,(fase?1.7:2.9)*r,0,7);px.fill();continue}
   const l=Math.min(38,16+s*.42),sp=1.5+Math.min(1.6,s/40),t=5.6+Math.min(4,s/18);
   px.save();px.translate(X*r,Y*r);px.rotate(Math.atan2(-v,u));px.scale(r,r);
   px.beginPath();px.moveTo(-l/2,0);px.lineTo(l/2-t*.7,0);px.lineWidth=fase?sp:sp+2.4;px.stroke();
   px.beginPath();px.moveTo(l/2,0);px.lineTo(l/2-t*1.5,-t*.68);px.lineTo(l/2-t*1.1,0);px.lineTo(l/2-t*1.5,t*.68);px.closePath();px.fill();if(!fase){px.lineWidth=2.2;px.stroke()}
   px.restore()}}})}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&anim){cancelAnimationFrame(anim);anim=null}else if(!document.hidden)aggiornaFlusso()});
// ---- scala grafica e giorni sotto il cursore del tempo
function scalaGrafica(){const ppk=S*z/(+scalaK),pas=[0.1,0.2,0.5,1,2,5,10,20,25,50,100,200,500];let km=pas[0];for(const v of pas)if(v*ppk<=110)km=v;
 Q('sb').innerHTML='<span style="width:'+(km*ppk).toFixed(0)+'px"></span><b>'+num(km,km<1?1:0)+' km</b>'}
function giorni(){const t0=new Date(C.t0+':00Z');let s='';
 for(let h=0;h<H;h++){const t=new Date(t0.getTime()+h*3600e3);const ore=+new Intl.DateTimeFormat('en-GB',{hour:'numeric',hourCycle:'h23',timeZone:'Europe/Warsaw'}).format(t);
  if(ore===0&&h>0)s+='<i style="left:'+(h/(H-1)*100).toFixed(2)+'%"></i>';
  if(ore===12){let g;try{g=new Intl.DateTimeFormat(lang,{weekday:'short',timeZone:'Europe/Warsaw'}).format(t)}catch(e){g=''}s+='<em data-h="'+h+'" style="left:'+(h/(H-1)*100).toFixed(2)+'%">'+g+'</em>'}}
 s+='<b class="ora" style="left:'+(adessoH()/(H-1)*100).toFixed(2)+'%"></b>';
 Q('gg').innerHTML=s}
function tempo(){const t=new Date(C.t0+':00Z');t.setUTCHours(t.getUTCHours()+ora);
 let s;try{s=new Intl.DateTimeFormat(lang,{weekday:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'}).format(t)}catch(e){s=t.toISOString().slice(5,16)}
 Q('tl').textContent=s;const g=(ora-adessoH())/24;if(g>=3)Q('tl').innerHTML+=' <small>'+TXT[lang][g>=5?'lontano':'medio']+'</small>';
 if(ora!==adessoH())Q('tl').innerHTML+=' <button type="button" id="tnow">↺ '+TXT[lang].or_adesso+'</button>'}
function rosa(u,v){const d=(Math.atan2(-u,-v)*180/Math.PI+360)%360;return(lang=='pl'?['N','NE','E','SE','S','SW','W','NW']:['N','NE','E','SE','S','SO','O','NO'])[Math.round(d/45)%8]}
function info(){const T=TXT[lang],mk=Q('mk');if(sel==null){Q('info').innerHTML='';Q('info').classList.remove('on');mk.style.display='none';return}
 const p=punto(sel,ora),W=vento(ora),x=(sel%N+.5)/N*100,y=(Math.floor(sel/N)+.5)/N*100;
 mk.style.display='block';mk.style.left=x+'%';mk.style.top=y+'%';Q('info').classList.add('on');
 const vis=visib(p,sel,ora),pr=p.pr>=0.1?(p.tw<=0.5?T.f_neve:(p.tw<=1.5?T.f_mista:T.f_pioggia)):T.asciutto;
 const righe=[[T.quota,p.z+' m'],[T.temp,num(p.T,1)+' °C'],[T.percepita,num(percepita(p.T,W.s[sel]),0)+' °C'],
  [T.vento,num(W.s[sel],0)+' km/h '+rosa(W.u[sel],W.v[sel])],[T.raffica,num(bl(C.wg[ora],sel)*W.r[sel],0)+' km/h'],
  [T.precip,num(p.pr,1)+' mm/h · '+pr],[T.ur,num(p.ur,0)+' %'],[T.cielo,p.mgla?T.nebbia:(p.nube?T.in_nube:T.fuori_nube)],
  [T.visib,vis==null?'–':(vis<1?num(vis*1000,0)+' m':num(vis,vis<10?1:0)+' km')],[T.pressione,C.p&&C.p[ora]?num(bl(C.p[ora],sel)/10,0)+' hPa':'–']];
 if(ACC)righe.push([T.nuova,num(ACC[ora*N*N+sel],0)+' cm']);
 if(MD)righe.push([T.manto,num(manto(sel),0)+' cm']);
 Q('info').innerHTML='<button type="button" id="infox" aria-label="×">×</button><div class="ig">'+righe.map(r=>'<span>'+r[0]+'</span><b>'+r[1]+'</b>').join('')+'</div>';posaInfo()}
// la scheda sta sotto i pulsanti; se coprirebbe il punto toccato va in basso
function posaInfo(){const el=Q('info'),m=mw.getBoundingClientRect(),b=Q('barre').getBoundingClientRect(),y=ty+(Math.floor(sel/N)+.5)/N*S*z,h=el.offsetHeight,su=b.bottom-m.top+6;
 el.style.top=(y>su-20&&y<su+h+26&&VH-h-52>su?Math.max(su,VH-h-52):su)+(largo.matches?0:0)+'px'}
function scalaHtml(S,a,b,tacche,unita){return '<div class="scala" style="background:linear-gradient(90deg,'+S.filter(s=>s[0]>=a&&s[0]<=b).map(s=>'rgb('+s[1].map(Math.round).join(',')+') '+((s[0]-a)/(b-a)*100).toFixed(0)+'%').join(',')+')"></div><div class="tacche">'+tacche.map(t=>'<span>'+t+'</span>').join('')+'<span class="u">'+unita+'</span></div>'}
function scalaClassi(S,unita){return '<div class="classi">'+S.map(x=>'<div><i style="background:rgb('+x[1].join(',')+')"></i>'+x[2]+'</div>').join('')+'<div class="u">'+unita+'</div></div>'}
function legenda(i,T){
 if(i==17)return rdHtml(T);if(i==2)return scalaClassi([[0,[178,202,236],'0,1'],[0,[112,156,226],'0,5'],[0,[30,100,210],'1,5+ mm/h'],[0,[176,170,238],'❄ '+T.f_neve]],'');if(i==3)return scalaClassi(SF,'cm/h');if(i==4)return scalaClassi(SA,'cm');if(i==16)return scalaClassi(SM,'cm');
 if(i==5||i==7)return scalaHtml(SW,0,90,['0','10','20','40','70','90'],'km/h');
 if(i==6||i==8||i==15)return scalaHtml(ST,-20,24,['−20','−10','0','10','24'],'°C');
 if(i==9)return scalaHtml(SU,30,100,['30','50','70','85','100'],'%');if(i==10)return scalaHtml(SV,0.1,10,['0,1','1','3','10'],'km');
 if(i==12)return scalaHtml(SS,0,600,['0','100','300','600'],'W/m²');if(i==13)return scalaHtml(SP,985,1040,['985','1000','1013','1025','1040'],'hPa');
 if(i==14)return scalaHtml(SC,50,2500,['50','300','1000','2500'],'J/kg');return ''}
// vento: scie o frecce, un solo tocco
function modi(T){return '<div class="modo" role="group"><span>'+T.vento_come+'</span>'+[['s',T.fo_scie],['f',T.fo_frecce]].map(m=>'<button type="button" data-w="'+m[0]+'" aria-pressed="'+(modoV===m[0])+'">'+m[1]+'</button>').join('')+'</div>'}
// un valore acceso che su questa carta o a quest'ora non c'e' si dice, non si lascia la mappa muta
function mancanti(T){const m=ATT.filter(i=>i!==17&&!presente(i));return m.length?'<div class="rdw">'+m.map(i=>T.corti[i]||T.strati[i]).join(', ')+': '+T.nonqui+'</div>':''}
function testi(){const T=TXT[lang];risolvi();const a=visti();
 const nome=i=>T.corti[i]||T.strati[i],col=i=>' style="--t:'+(TINTA[i]||'#5a3d1e')+'"',V=VOCI.filter(i=>i!==17||MM.rd);
 const sc=Q('piul')?Q('piul').scrollTop:0;
 Q('piu').innerHTML='<button type="button" id="piub" aria-expanded="'+altri+'">'+(altri?T.meno:T.piu)+'</button>'+(altri?'':V.filter(acceso).map(i=>'<button type="button" class="att" data-s="'+i+'"'+col(i)+' aria-label="'+nome(i)+' ×">'+nome(i)+(i==17?'<span id="rdk">'+rdSegno()+'</span>':'')+' <b>×</b></button>').join(''))+
  '<div id="piul"'+(altri?'':' hidden')+'><p>'+T.scegli+'</p>'+V.map(i=>'<button type="button" class="voce" data-s="'+i+'" aria-pressed="'+acceso(i)+'"'+(presente(i)?'':' disabled')+col(i)+'><i aria-hidden="true">'+ICO[i]+'</i><span>'+nome(i)+(presente(i)||i==17?'':'<small>'+T.davicino+'</small>')+'</span><u aria-hidden="true">'+(acceso(i)?'✓':'')+'</u></button>'+(i==5&&(acceso(5)||acceso(7))?modi(T):'')).join('')+'<button type="button" id="soloB">'+T.base+'</button></div>';
 if(altri)Q('piul').scrollTop=sc;
 document.querySelectorAll('#mw .casa-t').forEach(e=>{e.textContent=MM.casa[lang]+' '+MM.quota+' m'});
 let lg=T.leg[strato];if(strato==16){if(MM.m[scalaK].nv)lg=T.nv_leg;else{lg+=T.mantoF;if(MM.suolo!=null)lg+=' '+T.suolo+': '+MM.suolo+' cm.'}}
 const rr=radarOra(),soffia=a.includes(5)||a.includes(7),ven=AT&&(soffia||a.includes(8));let st='';if(ven){const fr=Math.sqrt(froude(ora));st=' '+(fr>1?T.fr_alto:fr>0.4?T.fr_medio:T.fr_basso).replace('#',num(fr,fr<1?2:1))}
 // che cosa si sta guardando: il colore e, accanto, gli altri valori accesi con la loro forma
 const forma=i=>i==13?T.fo_linee:VELI.includes(i)?T.fo_velo:i==5?(modoV==='f'?T.fo_frecce:T.fo_scie):T.fo_numeri;
 const altriV=a.filter(i=>i!==strato).map(i=>'<span style="--t:'+(TINTA[i]||'#5a3d1e')+'">'+T.strati[i]+' <em>'+forma(i)+'</em></span>').join('');
 Q('leg').innerHTML='<div class="lt">'+T.strati[strato]+(strato==17?' <em class="mis">'+T.misurato+'</em>':strato?' <em>'+T.previsto+'</em>':'')+'</div>'+legenda(strato,T)+
  (rr&&strato!==17?'<div class="lt due">'+T.strati[17]+' <em class="mis">'+T.misurato+'</em></div>'+rdHtml(T):'')+(altriV?'<div class="anche">'+altriV+'</div>':'')+
  (soffia?modi(T):'')+mancanti(T)+
  (acceso(17)&&!rr?'<div class="rdw">'+T.rd_adesso+' <button type="button" id="torna">'+T.torna+'</button></div>':'')+
  '<p>'+lg+st+'</p><p class="src">'+T.modello+': '+modelloOra()+(ven?' · '+T.lens:'')+'</p>';
 const vb=document.querySelectorAll('#vsw button');if(vb.length){vb[0].textContent=T.vm;vb[1].textContent=T.va}
 giorni();tempo();info()}
document.addEventListener('click',e=>{
 {const w=e.target.closest('[data-w]');if(w){modoV=w.dataset.w;try{localStorage.setItem('pogoda_vento',modoV)}catch(x){}part=[];testi();aggiornaFlusso();return}}
 if(e.target.closest('#infox')){sel=null;info();return}
 if(e.target.closest('#piub')){altri=!altri;testi();return}
 if(e.target.closest('#torna,#tnow')){vaiOra(adessoH());return}
 const m=e.target.closest('[data-mostra]');if(m){const i=+m.dataset.mostra;ATT=ATT.filter(x=>x!==i&&x!==17).concat(i);vista('m');testi();disegna();return}
 if(e.target.closest('#soloB')){ATT=[5,17];altri=false;vaiOra(adessoH());testi();return}
 const b=e.target.closest('#piu .att,#piul .voce');if(!b){if(altri&&!e.target.closest('#piu')){altri=false;testi()}return}
 // radar (misurato) e precipitazione prevista dicono la stessa cosa con gli stessi colori: uno esclude l'altro
 const i=+b.dataset.s;ATT=acceso(i)?ATT.filter(x=>x!==i):ATT.filter(x=>!(i==2&&x==17||i==17&&x==2)).concat(i);
 if(i==17&&acceso(17)){segue=true;ora=adessoH();rdSubito()}Q('cur').value=ora;testi();disegna()});
function vaiOra(h){segue=h===adessoH();const s0=strato,m0=modelloOra();ora=h;Q('cur').value=h;disegna();if(strato!==s0||m0!==modelloOra()||strato==5||strato==7||strato==8)testi()}
Q('scale').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.disabled)return;if(!carica(b.dataset.k)){b.textContent+=' ⚠';return}centra();part=[];testi();disegna();applica();mosso()});
Q('cur').addEventListener('input',e=>vaiOra(+e.target.value));
function avanti(d){vaiOra(Math.max(0,Math.min(H-1,ora+d)))}
Q('gg').addEventListener('click',e=>{const m=e.target.closest('em');if(m)vaiOra(+m.dataset.h)});
Q('pr').addEventListener('click',()=>avanti(-1));Q('nx').addEventListener('click',()=>avanti(1));
Q('play').addEventListener('click',()=>{if(giro){clearInterval(giro);giro=null;Q('play').classList.remove('on');return}
 Q('play').classList.add('on');giro=setInterval(()=>vaiOra(ora>=H-1?adessoH():Math.min(H-1,ora+(ora-adessoH()>=48?3:1))),700)});
// telefono (e tablet in verticale): una colonna sola che scorre, la mappa e' la prima cosa. Tablet in orizzontale: mappa a sinistra, colonna a destra.
const cas=Q('cas'),largo=matchMedia('(min-width:900px) and (orientation:landscape)');
function analisi(){return false}
let vistaOra='m';
function segna(v){if(v===vistaOra&&document.body.dataset.v===v)return;vistaOra=v;document.body.dataset.v=v;document.querySelectorAll('#vsw button[data-v]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v))}
function vista(v,secco){const altro=Q('altro');if(largo.matches){cas.scrollTo({top:0,behavior:'smooth'})}
 else window.scrollTo({top:v==='a'?altro.getBoundingClientRect().top+scrollY-58:0,behavior:secco?'auto':'smooth'});segna(v)}
Q('vsw').addEventListener('click',e=>{const b=e.target.closest('button[data-v]');if(b)vista(b.dataset.v)});
addEventListener('scroll',()=>{if(largo.matches)return;segna(scrollY>VH*.55?'a':'m');const f=scrollY>VH*.9;if(f!==fuoriVista){fuoriVista=f;aggiornaFlusso()}},{passive:true});
// in basso restano sempre in vista i pulsanti, il tempo e l'inizio della legenda; il resto scorre
function posa(){const b=Math.min(Q('sotto').offsetHeight,Q('leg').getBoundingClientRect().top-Q('sotto').getBoundingClientRect().top+(largo.matches?0:82));document.documentElement.style.setProperty('--sotto',b+'px')}
function rifai(){posa();if(mw.clientWidth===VW&&mw.clientHeight===VH)return;const VW0=VW,VH0=VH,s0=misura(),cx_=(VW0/2-tx)/(s0*z),cy_=(VH0/2-ty)/(s0*z);tx=VW/2-cx_*S*z;ty=VH/2-cy_*S*z;applica();part=[];mosso();aggiornaFlusso()}
// tablet: la banda laterale si allarga trascinando il bordo, o con un tocco (stretta <-> larga). La misura scelta resta sul dispositivo.
const manL=Q('tira');let latR=0;
function latBase(){return innerWidth>=1200?440:400}
function latOra(){return cas.offsetWidth}
function lat(w,salva){w=Math.round(Math.max(340,Math.min(innerWidth-280,w)));document.documentElement.style.setProperty('--lat',w+'px');if(!latR)latR=requestAnimationFrame(()=>{latR=0;rifai()});
 document.body.classList.toggle('larga',w>latBase()+120);bottoniL();if(salva)try{localStorage.setItem('pogoda_lat',w)}catch(e){}}
function bottoniL(){const g=document.body.classList.contains('larga');document.querySelectorAll('.grande').forEach(b=>{b.textContent=g?b.dataset.b:b.dataset.a})}
function alterna(){lat(document.body.classList.contains('larga')?latBase():innerWidth*.68,true)}
{let x0=null,w0=0,mosso_=false;manL.addEventListener('pointerdown',e=>{x0=e.clientX;w0=latOra();mosso_=false;manL.setPointerCapture(e.pointerId);e.preventDefault()});
 manL.addEventListener('pointermove',e=>{if(x0==null)return;if(Math.abs(e.clientX-x0)>5)mosso_=true;if(mosso_)lat(w0+x0-e.clientX)});
 const su=()=>{if(x0==null)return;x0=null;if(mosso_)lat(latOra(),true);else alterna()};manL.addEventListener('pointerup',su);manL.addEventListener('pointercancel',()=>{x0=null});
 manL.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')lat(latOra()+40,true);else if(e.key==='ArrowRight')lat(latOra()-40,true);else if(e.key==='Enter'||e.key===' '){e.preventDefault();alterna()}});
 try{const w=+localStorage.getItem('pogoda_lat');if(w&&largo.matches)lat(w)}catch(e){}}
document.addEventListener('click',e=>{const b=e.target.closest('.grande');if(!b)return;const c=b.closest('.card');alterna();setTimeout(()=>c.scrollIntoView({block:'start',behavior:'smooth'}),120)});
window.addEventListener('resize',()=>{if(largo.matches&&cas.offsetWidth>innerWidth-280)lat(innerWidth-280)});
window.addEventListener('resize',rifai);largo.addEventListener('change',()=>{fuoriVista=false;rifai()});

// ---- radar IMGW: immagini gia' riproiettate sulla carta (1200 e 500 km), ogni 10 minuti, ultime 2 ore.
// All'apertura si scarica solo l'ultima immagine; le altre undici arrivano (in un pacco solo) quando si preme play o si muove il cursore del radar.
// Ogni richiesta ha un tempo massimo, una seconda strada (la copia dentro il sito) e si ritenta da sola: un'immagine persa non lascia la mappa muta.
const SR=[[5,[150,205,255]],[12,[105,170,250]],[20,[60,125,240]],[27,[25,80,215]],[33,[20,60,185]],[38,[30,165,130]],[43,[150,205,60]],[48,[250,215,40]],[53,[245,135,30]],[58,[225,45,45]],[65,[205,40,165]]];
const RD={f:{},p:{},idx:null,u:'',b:-1,i:0,t:null,h:0,corso:null,tutte:{},err:0,pross:0,vis:false},RDU=MM.rd?[MM.rd.u,'../radar/']:[];
const rdc=Q('rd');
function rdLato(){return +scalaK>600?1200:500}
function rdMin(){return RD.idx?(Date.now()-Date.parse(RD.idx.t[RD.idx.t.length-1]))/60000:0}
function rdImg(L,i){return RD.idx?RD.f[L+'_'+RD.idx.sigle[i]]:null}
function rdChiedi(url,tipo,ms){const a=new AbortController(),t=setTimeout(()=>a.abort(),ms);return fetch(url,{signal:a.signal}).then(r=>{if(!r.ok)throw new Error(r.status);return r[tipo]()}).finally(()=>clearTimeout(t))}
function rdImmagine(b){return new Promise((si,no)=>{const u=URL.createObjectURL(b),im=new Image();im.onload=()=>{si(im);setTimeout(()=>URL.revokeObjectURL(u),0)};im.onerror=()=>{URL.revokeObjectURL(u);no(new Error('immagine'))};im.src=u})}
function rdPrendi(L,sigla,u){const k=L+'_'+sigla;if(RD.f[k])return Promise.resolve();const c=(u||RD.u)+k;return RD.p[c]||(RD.p[c]=rdChiedi((u||RD.u)+MM.rd.s+'_'+k+'.png','blob',9000).then(rdImmagine).then(im=>{RD.f[k]=im}).finally(()=>{delete RD.p[c]}))}
function rdEtichetta(T){if(!RD.idx)return RD.err?T.rd_no:T.rd_carica;const d=new Date(RD.idx.t[RD.i]),m=Math.round((Date.now()-d.getTime())/60000);
 if(!rdImg(rdLato(),RD.i))return RD.err?T.rd_no:T.rd_carica;
 let o;try{o=new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'}).format(d)}catch(e){o=d.toISOString().slice(11,16)}
 return o+' · '+Math.max(0,m)+' '+T.rd_fa}
function rdRotto(){return RD.err>0&&!rdImg(rdLato(),RD.i)}
function rdHtml(T){const n=RD.idx?RD.idx.t.length:1;
 let h='<div class="rdc"><button type="button" id="rdp" aria-label="play">'+(RD.t?'❚❚':'▶')+'</button><input type="range" id="rds" min="0" max="'+(n-1)+'" value="'+RD.i+'" aria-label="radar"><span id="rdt">'+rdEtichetta(T)+'</span><button type="button" id="rdr"'+(rdRotto()?'':' hidden')+'>'+T.riprova+'</button></div>';
 if(RD.idx&&rdMin()>25)h+='<div class="rdw">'+T.rd_vecchio.replace('{m}',Math.round(rdMin()))+'</div>';
 return h+scalaHtml(SR,5,65,['5','20','35','50','65'],'dBZ')+'<div class="rda">'+T.rd_attr+'</div>'}
// accanto al nome acceso sulla mappa: … mentre arriva, ⚠ se non si riesce a leggerlo
function rdSegno(){return !radarOra()||rdImg(rdLato(),RD.i)?'':RD.err?' ⚠':' …'}
function rdAgg(){const T=TXT[lang],k=Q('rdk'),t=Q('rdt'),s=Q('rds'),b=Q('rdr');if(k)k.textContent=rdSegno();if(t)t.textContent=rdEtichetta(T);if(b)b.hidden=!rdRotto();if(s){s.max=RD.idx?RD.idx.t.length-1:0;s.value=RD.i}}
// se l'immagine di questa carta non e' ancora arrivata si usa, ritagliata o rimpicciolita, quella dell'altra: stesso centro, un po' meno fine
const rdo=document.createElement('canvas');
function rdDisegna(){const L=rdLato(),x=rdc.getContext('2d');let im=rdImg(L,RD.i),lato=L;if(!im){lato=L===1200?500:1200;im=rdImg(lato,RD.i)}
 if(rdc.width!==1000)rdc.width=rdc.height=1000;x.setTransform(1,0,0,1,0,0);x.clearRect(0,0,1000,1000);if(!im)return;
 const w=im.naturalWidth,km=+scalaK,f=km/lato,posa=c=>{c.imageSmoothingEnabled=true;const d=1000/f;c.drawImage(im,0,0,w,w,500-d/2,500-d/2,d,d)};
 if(strato!==17){ // sopra un altro colore: un bordo scuro stacca gli echi dal fondo
  if(rdo.width!==1000)rdo.width=rdo.height=1000;const o=rdo.getContext('2d');o.globalCompositeOperation='source-over';o.clearRect(0,0,1000,1000);posa(o);o.globalCompositeOperation='source-in';o.fillStyle='#101a3a';o.fillRect(0,0,1000,1000);
  const e=1.3*1000/(S*z);x.globalAlpha=.6;for(let a=0;a<8;a++)x.drawImage(rdo,e*Math.cos(a*Math.PI/4),e*Math.sin(a*Math.PI/4));
  x.globalAlpha=1;x.globalCompositeOperation='destination-out';x.drawImage(rdo,0,0);x.drawImage(rdo,0,0);x.globalCompositeOperation='source-over'}
 x.globalAlpha=.93;posa(x);x.globalAlpha=1;if(flussoAttivo())luce()}
function rdFermo(){if(RD.t){clearInterval(RD.t);RD.t=null}const b=Q('rdp');if(b)b.textContent='▶'}
// tutte le ore del radar per la carta in uso: un pacco solo se c'e', altrimenti una per volta, poche insieme
function rdTutte(){const L=rdLato(),x=RD.idx;if(!x)return Promise.resolve();const ult=x.sigle[x.sigle.length-1],ch=L+'_'+ult;if(RD.tutte[ch])return RD.tutte[ch];
 const manc=()=>x.sigle.map((s,i)=>i).filter(i=>!RD.f[L+'_'+x.sigle[i]]).reverse();if(!manc().length)return Promise.resolve();
 const pesi=x.pacchi&&x.pacchi[MM.rd.s+'_'+L];
 const pacco=pesi?rdChiedi(RD.u+MM.rd.s+'_'+L+'_'+ult+'.bin','arrayBuffer',25000).then(b=>{let o=0;return Promise.all(pesi.map((n,i)=>{const p=new Blob([b.slice(o,o+n)],{type:'image/png'});o+=n;return rdImmagine(p).then(im=>{RD.f[L+'_'+x.sigle[i]]=im})}))}):Promise.reject(new Error('senza pacco'));
 const p=pacco.catch(()=>{const l=manc(),uno=()=>{if(RD.idx!==x||!l.length)return;const i=l.shift();return rdPrendi(L,x.sigle[i]).catch(()=>{}).then(uno)};return Promise.all([uno(),uno(),uno()])}).then(()=>{delete RD.tutte[ch];rdDisegna();rdAgg()});
 return RD.tutte[ch]=p}
function rdVia(){rdFermo();RD.h=0;rdTutte();RD.t=setInterval(()=>{const n=RD.idx.t.length,L=rdLato();if(RD.i>=n-1&&RD.h<3){RD.h++;return}RD.h=0;for(let k=1;k<=n;k++){const j=(RD.i+k)%n;if(rdImg(L,j)){RD.i=j;break}}rdDisegna();rdAgg()},550);const b=Q('rdp');if(b)b.textContent='❚❚'}
// indice e ultima immagine: prima il ramo del radar, poi la copia nel sito. Se vanno male tutte e due si riprova dopo 5, 15, 30, 60 secondi.
function rdLeggi(u){return rdChiedi(u+'index.json?b='+Math.floor(Date.now()/300000),'json',8000).then(j=>{if(!j.sigle||!j.sigle.length)throw new Error('vuoto');
  const v=RD.idx,n=j.sigle.length-1;if(v&&j.sigle[n]<v.sigle[v.sigle.length-1])throw new Error('piu vecchio');
  let q=v&&RD.i<v.sigle.length-1?j.sigle.indexOf(v.sigle[RD.i]):n;if(q<0)q=n;
  // l'elenco nuovo entra in uso solo quando la sua immagine e' arrivata: intanto resta quella di prima
  return rdPrendi(rdLato(),j.sigle[q],u).then(()=>{RD.idx=j;RD.u=u;RD.i=q;for(const k in RD.f)if(!j.sigle.includes(k.split('_')[1]))delete RD.f[k]})})}
function rdAggiorna(){if(RD.corso)return RD.corso;const b=Math.floor(Date.now()/300000);
 return RD.corso=rdLeggi(RDU[0]).catch(()=>rdLeggi(RDU[1])).then(()=>{RD.err=0;RD.b=b},()=>{RD.err++;RD.pross=Date.now()+[5,15,30,60][Math.min(3,RD.err-1)]*1000})
  .then(()=>{RD.corso=null;if(!RD.vis)return;rdDisegna();testi();disegnaNumeri();if(RD.t)rdTutte();if(RD.err)setTimeout(rdControlla,Math.max(500,RD.pross-Date.now()+50));else rdControlla()})}
function rdSubito(){RD.pross=0}
// mette in ordine cio' che manca: chiamata a ogni disegno, ogni 30 secondi, al ritorno sulla pagina e quando torna la rete
function rdControlla(){if(document.hidden||!radarOra())return;const L=rdLato(),b=Math.floor(Date.now()/300000);
 if((!RD.idx||RD.b!==b||RD.err)&&Date.now()>=RD.pross){rdAggiorna();return}
 if(RD.idx&&!rdImg(L,RD.i)&&!RD.corso){rdPrendi(L,RD.idx.sigle[RD.i]).then(()=>{if(RD.vis){rdDisegna();rdAgg()}},()=>{RD.err++;RD.pross=Date.now()+4000;rdAgg();setTimeout(rdControlla,4100)});return}
 rdAgg()}
function rdMostra(){if(!MM.rd)return;rdc.style.display='';RD.vis=true;rdDisegna();rdControlla()}
function disegnaNumeri(){linee()}
function rdNascondi(){if(!RD.vis)return;RD.vis=false;rdc.style.display='none';rdFermo();if(flussoAttivo())luce()}
const disegna0=disegna;disegna=function(){disegna0();if(radarOra())rdMostra();else rdNascondi()};

// ---- sintesi sulla carta: neve attesa nelle prossime 24 h (somma oraria del modello, lisciata), "fino a" = 95o percentile, e alla casa (centro)
const CMH={};let sintGen=0;
function cmOra(h){const key=scalaK+'_'+h;if(CMH[key])return CMH[key];if(Object.keys(CMH).length>160)for(const q in CMH)delete CMH[q];
 const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=punto(k,h).cm;return CMH[key]=a}
function arrotonda(v){return v<1?null:v<10?Math.round(v):Math.round(v/5)*5}
function neveOn(){const a=visti();return [2,3,4].some(i=>a.includes(i))}
function sintesi(){const el=Q('sint'),g=++sintGen;if(!neveOn()){el.style.display='none';return}
 const T=TXT[lang],h0=ora,n=Math.min(24,H-h0),sum=new Float32Array(N*N),tit=n<24?T.snN.replace('{n}',n):(h0===adessoH()?T.sn24:T.sn24x);
 el.style.display='';el.innerHTML='<b>❄ '+tit+'</b><span>'+T.sn_calc+'</span>';let h=0;
 const passo=()=>{if(g!==sintGen)return;const a=cmOra(h0+h);for(let k=0;k<N*N;k++)sum[k]+=a[k];h++;if(h<n)setTimeout(passo,0);else fine()};
 const fine=()=>{sfoca(sum,raggio());const s=Float32Array.from(sum).sort(),p95=s[Math.floor(0.95*(s.length-1))],c=N>>1;let casa=0;for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)casa+=sum[(c+y)*N+c+x]/9;
  const A=arrotonda(Math.max(p95,casa)),B=arrotonda(casa),f=(v,k)=>v==null?T.sn_poco:T[k].replace('{x}',v);
  el.innerHTML='<b>❄ '+tit+'</b><span>'+(p95<0.3&&casa<0.3?T.sn_brak:f(A,'sn_fino')+' · '+(casa<0.3?T.sn_brak:f(B,'sn_casa')))+'</span>'};
 setTimeout(passo,40)}
const lingua0=lingua;lingua=function(l){lingua0(l);if(neveOn())sintesi()};
const disegna1=disegna;disegna=function(){disegna1();sintesi()};
// l'ora che scocca, il telefono che si riapre, la rete che torna: "adesso" resta adesso e il radar si rimette in pari
function risveglio(){if(document.hidden)return;if(segue&&ora!==adessoH())vaiOra(adessoH());else rdControlla()}
setInterval(risveglio,30000);document.addEventListener('visibilitychange',risveglio);addEventListener('pageshow',risveglio);addEventListener('online',()=>{rdSubito();risveglio()});
document.addEventListener('click',e=>{if(e.target.closest('#rdr')){rdSubito();rdControlla();return}if(e.target.closest('#rdp')){if(RD.t){rdFermo()}else if(RD.idx)rdVia()}});
document.addEventListener('input',e=>{if(e.target.id==='rds'){rdFermo();RD.i=+e.target.value;rdDisegna();rdAgg();rdTutte()}});
if(Array.isArray(RIC.v))ATT=RIC.v.filter((i,j,a)=>VOCI.includes(i)&&a.indexOf(i)===j);
if(!(RIC.k&&MM.m[RIC.k]&&carica(RIC.k)))carica(MM.k[0]);
const stessaCarta=RIC.k===scalaK;
if(RIC.o&&Date.now()-RIC.quando<6*3600e3){const i=Math.round((RIC.o-Date.parse(C.t0+':00Z'))/3600e3);if(i>adessoH()&&i<H){segue=false;ora=i;Q('cur').value=i}}
if(stessaCarta&&Array.isArray(RIC.s)&&RIC.s.every(v=>v>0&&v<1)){sel=Math.floor(RIC.s[1]*N)*N+Math.floor(RIC.s[0]*N);selL=+scalaK}
testi();posa();misura();centra();
if(stessaCarta&&RIC.z>0&&RIC.x>0&&RIC.x<1&&RIC.y>0&&RIC.y<1){z=Math.max(zmin(),Math.min(5,RIC.z));tx=VW/2-RIC.x*S*z;ty=VH/2-RIC.y*S*z}
lingua(lang);disegna();applica();mosso();posa();rifai();
if(location.hash==='#analisi')setTimeout(()=>vista('a',true),50);

// ---- colonna: allerte, satellite, fulmini e fronti (stesso ramo del radar, ogni 10 minuti) e lettura dei meteogrammi col dito
const QD={};
function oraLoc(t,g){return new Intl.DateTimeFormat(lang,Object.assign({hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'},g?{weekday:'short',day:'numeric'}:{})).format(new Date(t))}
function pulito(x){const d=document.createElement('div');d.textContent=x;return d.innerHTML}
function quadro(){const T=TXT[lang],q=QD.d;document.querySelectorAll('.lng[data-l="'+lang+'"] [data-q]').forEach(el=>{const n=el.dataset.q,v=q&&q[n];
  if(!q&&!QD.err){el.textContent='…';return}
  if(n==='allerte'){const eta=q?(Date.now()-Date.parse(v&&v.letto||q.generato))/3600e3:99;
   if(!v||!v.ok||eta>3){el.innerHTML='<p class="qno">⚠ '+T.q_no+'</p>';return}
   const L=v.lista.filter(w=>w.c.some(c=>el.dataset.c.split(',').includes(c)));
   el.innerHTML=(L.length?L.map(w=>'<div class="qal g'+(+w.grado||1)+'"><b>'+pulito(w.nome)+' · '+T.q_st+' '+pulito(w.grado)+'</b><span>'+T.q_da+' '+pulito(w.da.slice(0,16))+' '+T.q_a+' '+pulito(w.a.slice(0,16))+(w.prob?' · '+T.q_prob+' '+pulito(w.prob)+'%':'')+'</span><p>'+pulito(w.testo)+'</p></div>').join(''):'<p class="qok">✓ '+T.q_nook+' ('+el.dataset.n+')</p>')+'<p class="note">'+T.q_letto+' '+oraLoc(v.letto)+'</p>';return}
  const est={satellite:'satellite.jpg',fulmini:'fulmini.png',fronti:'fronti.jpg'}[n];
  if(!v||!v.ok){el.innerHTML='<p class="qno">'+T.q_img+'</p>';return}
  const h=(Date.now()-Date.parse(v.t))/3600e3,lim=n==='fronti'?14:2;
  el.innerHTML='<p class="note qt">'+T.q_ore+' <b>'+oraLoc(v.t,n==='fronti')+'</b>'+(n==='fulmini'&&!v.px?' · '+T.q_ful0:'')+'</p>'+(h>lim?'<div class="rdw">'+T.q_vecchio.replace('{h}',Math.round(h))+'</div>':'')+
   '<a href="'+MM.q+est+'?t='+encodeURIComponent(v.t)+'" target="_blank" rel="noopener"><img loading="lazy" alt="" src="'+MM.q+est+'?t='+encodeURIComponent(v.t)+'"></a>'})}
function quadroCarica(){fetch(MM.q+'quadro.json?b='+Math.floor(Date.now()/300000)).then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{QD.d=j;QD.err=false;quadro()}).catch(()=>{if(!QD.d)QD.err=true;quadro()})}
const lingua2=lingua;lingua=function(l){lingua2(l);quadro()};
quadroCarica();setInterval(()=>{if(document.visibilityState==='visible')quadroCarica()},600000);
document.querySelectorAll('.mg').forEach(g=>{const D=JSON.parse(g.querySelector('script').textContent),sv=g.querySelector('svg'),ln=sv.querySelector('.cur'),out=g.querySelector('.mgv');
 const leggi=e=>{const r=sv.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*D.w,i=Math.max(0,Math.min(D.v.length-1,Math.floor((x-D.x)/D.p)));const cx=D.x+(i+.5)*D.p;
  ln.setAttribute('x1',cx);ln.setAttribute('x2',cx);ln.style.display='';out.innerHTML=D.v[i];out.classList.add('on')};
 sv.addEventListener('pointerdown',leggi);sv.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'||e.buttons)leggi(e)})});


})();
