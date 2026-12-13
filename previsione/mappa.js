(function(){
const MM=__DATI__,TXT=__TXT__;
let lang='pl';
const box=document.getElementById('mw');
function lingua(l){lang=l;document.body.dataset.l=l;if(window.alAdesso)setTimeout(alAdesso,0);
 document.querySelectorAll('.lsw button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.l===l));
 if(box){const h=document.querySelector('.lng[data-l="'+l+'"] h1'),t=document.getElementById('tt');if(h&&t){const p=h.textContent.split(' · ');t.innerHTML='<b>'+p[0]+'</b>'+(p[1]?'<small>'+p[1]+'</small>':'')}testi()}}
document.querySelectorAll('.lsw button').forEach(b=>b.addEventListener('click',()=>lingua(b.dataset.l)));
if(!box||!MM){lingua(lang);return}
const Q=id=>document.getElementById(id);
const pul=a=>a.map(x=>x==null?0:x);
// strati: 0 terreno, 1 nube, 2 pioggia, 3 neve, 4 neve accumulata, 5 vento, 6 temperatura (gruppo principale)
// 7 raffiche, 8 percepita, 9 umidita', 10 visibilita', 11 nuvolosita', 12 sole, 13 pressione, 14 temporali, 15 1500 m
const PRINC=[0,1,2,17,3,4,16,5,6],ALTRI=[7,8,9,10,11,12,13,14,15];
let MD=null,C,N,H,dem,I,WX,AT,scalaK=null,im,ora=0,ora0=false,strato=0,sel=null,giro=null,ACC=null,flusso=null,altri=false;
const fkc=Q('fk'),fkx=fkc.getContext('2d');let FK=null;
const cv=Q('ov'),cx=cv.getContext('2d'),lc=Q('lc'),lx=lc.getContext('2d'),pc=Q('pc'),px=pc.getContext('2d');
const VENTO={},UV={};
const mw=Q('mw'),st=Q('st');let S=1,z=1,tx=0,ty=0,VW=1,VH=1;
const LATI=MM.k.map(Number).sort((a,b)=>b-a);
function misura(){VW=mw.clientWidth;VH=mw.clientHeight;const s0=S;S=Math.max(VW,VH);return s0}
function zmin(){return +scalaK===LATI[0]?0.55:0.5}
function limita(){const W=S*z;tx=W>=VW?Math.min(0,Math.max(VW-W,tx)):(VW-W)/2;ty=W>=VH?Math.min(0,Math.max(VH-W,ty)):(VH-W)/2}
function applica(){limita();st.style.width=st.style.height=S+'px';st.style.transform='translate('+tx+'px,'+ty+'px) scale('+z+')';
 st.style.setProperty('--k',1/z);etichette();scalaGrafica()}
// le scritte restano della stessa grandezza: avvicino ogni scritta al suo punto quando si ingrandisce
function etichette(){const k=1/z;st.querySelectorAll('svg[data-k="'+scalaK+'"] text[data-a]').forEach(t=>{
 if(!t._a){const a=t.dataset.a.split(' ').map(Number);t._a=a;t._x=+t.getAttribute('x');t._y=+t.getAttribute('y')}
 t.setAttribute('x',t._a[0]+(t._x-t._a[0])*k);t.setAttribute('y',t._a[1]+(t._y-t._a[1])*k)})}
// passaggio tra le carte: stessi metri per pixel, la casa resta dov'e'
function cambia(k2){const l1=+scalaK,l2=+k2,hx=tx+S*z/2,hy=ty+S*z/2;z=z*l2/l1;tx=hx-S*z/2;ty=hy-S*z/2;carica(k2);part=[];testi();disegna()}
function scegli(){const l=+scalaK,i=LATI.indexOf(l);
 if(i<LATI.length-1){const f=LATI[i+1],z2=z*f/l,hx=tx+S*z/2,hy=ty+S*z/2,t2=hx-S*z2/2,u2=hy-S*z2/2;
  if(z2>=1.15&&t2<=1&&u2<=1&&t2+S*z2>=VW-1&&u2+S*z2>=VH-1){cambia(String(f));return true}}
 if(i>0&&z<0.98){cambia(String(LATI[i-1]));return true}
 return false}
function zoomA(f,x,y){const z2=Math.max(zmin(),Math.min(+scalaK===LATI[LATI.length-1]?4:5,z*f));tx=x-(x-tx)*z2/z;ty=y-(y-ty)*z2/z;z=z2;scegli();applica();mosso()}
function mosso(){px.clearRect(0,0,pc.width,pc.height);linee();fiocchi();if(sel!=null)info()}
// gesti: un dito sposta, due dita ingrandiscono, un tocco senza movimento sceglie il punto
const dita=new Map();let tocco=null,pizzico=false;
mw.addEventListener('pointerdown',e=>{if(e.target.closest('#flx'))return;mw.setPointerCapture(e.pointerId);dita.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(dita.size===1){tocco={x:e.clientX,y:e.clientY,t:Date.now()};pizzico=false}else{pizzico=true}mw.classList.add('tira')});
mw.addEventListener('pointermove',e=>{const p=dita.get(e.pointerId);if(!p)return;const r=mw.getBoundingClientRect();
 if(dita.size===1){tx+=e.clientX-p.x;ty+=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;applica();mosso();return}
 const [a,b]=[...dita.values()],d0=Math.hypot(a.x-b.x,a.y-b.y),m0=[(a.x+b.x)/2,(a.y+b.y)/2];p.x=e.clientX;p.y=e.clientY;
 const d1=Math.hypot(a.x-b.x,a.y-b.y),m1=[(a.x+b.x)/2,(a.y+b.y)/2];tx+=m1[0]-m0[0];ty+=m1[1]-m0[1];if(d0>0)zoomA(d1/d0,m1[0]-r.left,m1[1]-r.top)});
function fine(e){if(!dita.has(e.pointerId))return;dita.delete(e.pointerId);if(dita.size)return;mw.classList.remove('tira');
 if(tocco&&!pizzico&&Math.hypot(e.clientX-tocco.x,e.clientY-tocco.y)<8&&Date.now()-tocco.t<500)tap(e);tocco=null;aggiornaFlusso()}
mw.addEventListener('pointerup',fine);mw.addEventListener('pointercancel',fine);
mw.addEventListener('wheel',e=>{e.preventDefault();const r=mw.getBoundingClientRect();zoomA(Math.exp(-e.deltaY*0.0018),e.clientX-r.left,e.clientY-r.top)},{passive:false});
mw.addEventListener('dblclick',e=>{const r=mw.getBoundingClientRect();zoomA(2,e.clientX-r.left,e.clientY-r.top)});
function tap(e){const r=st.getBoundingClientRect();if(sel!=null){sel=null;info();return}
 const fx=(e.clientX-r.left)/r.width,fy=(e.clientY-r.top)/r.height;if(fx<0||fy<0||fx>1||fy>1)return;
 sel=Math.min(N-1,Math.floor(fy*N))*N+Math.min(N-1,Math.floor(fx*N));info()}
// la prima carta (la piu' larga) si apre con circa 900 km di larghezza in vista: tutta la Polonia e i vicini, anche su un telefono in verticale
function centra(){z=+scalaK===LATI[0]&&LATI[0]>=1000?Math.min(1,Math.max(zmin(),1.33*VW/S)):1;tx=(VW-S*z)/2;ty=(VH-S*z)/2}
// carte nitide (3000 pixel) caricate dopo la pagina, se ci sono
function nitida(k){const img=st.querySelector('img[data-k="'+k+'"]');if(!img||img._hd)return;img._hd=1;const i=new Image();i.onload=()=>{img.src=i.src};i.src='carta_'+k+'.jpg'}
function carica(k){const m=MM.m[k];scalaK=k;
 if(!m.pronto){m.c.z=pul(m.c.z);['T','Td','pr','low','nuv','ws','wd','wg'].forEach(q=>{m.c[q]=m.c[q].map(pul)});
  ['p','cape','sw','vis','T850'].forEach(q=>{m.c[q]=(m.c[q]&&m.c[q].length&&m.c[q][0].some(x=>x!=null))?m.c[q].map(pul):null});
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
  m.d=d;m.gi=gi;m.gw=gw;m.at=at;m.pronto=true;VENTO[k]={};UV[k]={}}
 C=m.c;N=m.n;H=C.ore;dem=m.d;I=m.gi;WX=m.gw;AT=m.at;ACC=m.acc||null;MD=null;if(m.md&&m.md.sd&&m.md.sd.length===C.z.length)MD={sd:m.md.sd.map(v=>v||0),z:m.md.z.map((v,i)=>v==null?C.z[i]:v)};cv.width=N;cv.height=N;im=cx.createImageData(N,N);
 if(!ora0){ora=C.passate||0;ora0=true}if(ora>H-1)ora=H-1;Q('cur').max=H-1;Q('cur').value=ora;sel=null;
 document.querySelectorAll('#mw [data-k]').forEach(e=>{e.style.display=e.dataset.k===k?'':'none'});
 document.querySelectorAll('#scale button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===k));
 if((MANCA[strato]&&!C[MANCA[strato]])||(strato==16&&!MD))strato=0;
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
function vento(h){const c=VENTO[scalaK];if(c[h])return c[h];
 const [mu,mv]=uvModello(h),u=new Float32Array(N*N),v=new Float32Array(N*N),s=new Float32Array(N*N),r=new Float32Array(N*N);
 const pc_=AT?pesiClassi(h):null;
 for(let k=0;k<N*N;k++){const U=bl(mu,k),V=bl(mv,k);let a=U,b=V;
  if(AT){a=0;b=0;for(const [ci,w] of pc_){const o=4*ci;a+=w*(U*AT[o][k]+V*AT[o+2][k]);b+=w*(U*AT[o+1][k]+V*AT[o+3][k])}}
  u[k]=a;v[k]=b;s[k]=Math.hypot(a,b);r[k]=Math.max(0.5,Math.min(1.9,s[k]/Math.max(3,Math.hypot(U,V))))}
 return c[h]={u:u,v:v,s:s,r:r,fr:AT?froude(h):null}}
const sat=x=>Math.exp(17.625*x/(243.04+x));
function tw(t,u){u=Math.max(5,Math.min(99,u));return t*Math.atan(0.151977*Math.sqrt(u+8.313659))+Math.atan(t+u)-Math.atan(u-1.676331)+0.00391838*Math.pow(u,1.5)*Math.atan(0.023101*u)-4.686035}
function punto(k,h){const z0=bl(C.z,k),T0=bl(C.T[h],k)/10,D0=bl(C.Td[h],k)/10,g=C.gamma[h],dz=dem[k]-z0;
 const T=T0+g*dz/1000,Td=Math.min(T,D0-0.002*dz),ur=Math.min(100,100*sat(Td)/sat(T));
 const base=z0+125*Math.max(0,T0-D0),low=Math.max(0,bl(C.low[h],k)),nube=ur>=96||(g<-2&&base<=dem[k]&&low>=50);
 // precipitazione che cresce con la quota rispetto alla cella del modello (circa +6% ogni 100 m, valore tipico dei Carpazi)
 const pr=Math.max(0,bl(C.pr[h],k)/10)*Math.max(0.6,Math.min(1.6,1+0.0006*dz));
 const sn=Math.max(Math.min(1,Math.max(0,(ur-94)/3)),(g<-2&&low>=50)?Math.min(1,Math.max(0,(dem[k]-base+40)/80)):0);
 const w=tw(T,ur);
 return{z:dem[k],T:T,Td:Td,ur:ur,nube:nube,sn:sn,mgla:nube&&g>=-2&&dz<0,low:low,pr:pr,tw:w,neve:pr>=0.1&&w<=1.0,cm:pr*Math.max(0,Math.min(1,(pr-0.05)/0.1))*(w<=0.5?1:w<=1.5?1-0.5*(w-0.5):w<=2?(2-w):0)*(T>=0?1:Math.min(2,1-T*0.1)),base:base}}
function percepita(T,v){return(T<=10&&v>4.8)?13.12+0.6215*T-11.37*Math.pow(v,0.16)+0.3965*T*Math.pow(v,0.16):T}
function visib(p,k,h){const v=C.vis?Math.max(0.05,bl(C.vis[h],k)/10):null;const f=p.sn>0.5?0.15+0.5*(1-p.sn):null;
 return v==null?f:(f==null?v:Math.min(v,f))}
// neve fresca che resta al suolo, ora per ora e punto per punto: quella che cade meno quella che fonde (gradi-ora)
function accumula(){const m=MM.m[scalaK];if(m.acc){ACC=m.acc;return}
 const a=new Float32Array(H*N*N);for(let h=0;h<H;h++){const o=h*N*N,q=(h-1)*N*N;for(let k=0;k<N*N;k++){const p=punto(k,h);
  const fusione=p.T>0?p.T*(0.15+(p.tw>1.5?0.12*p.pr:0)):0;a[o+k]=Math.max(0,(h?a[q+k]:0)+p.cm-fusione)}}
 m.acc=a;ACC=a}
// scale di colore: [valore, [r,g,b]] sfumate, oppure a gradini per la neve
const SF=[[0.1,[214,218,252],'0,1'],[0.5,[160,155,235],'0,5'],[1,[118,98,210],'1'],[2,[78,42,160],'2+']];
// manto al suolo dal modello, corretto per la quota (circa +15% ogni 100 m sopra la cella del modello)
function manto(k){if(!MD)return null;const d=bl(MD.sd,k),z0=bl(MD.z,k);return Math.max(0,d*Math.max(0,Math.min(2.5,1+0.0015*(dem[k]-z0))))}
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
function disegna(){const d=im.data;if(strato==4)accumula();const vuoto=(MANCA[strato]&&!C[MANCA[strato]])||(strato==16&&!MD);
 const CP=(strato==2||strato==3)&&!vuoto?campiPrec():null,CA=strato==4&&!vuoto?campoUnico(k=>ACC[ora*N*N+k]):null,CM=strato==16&&!vuoto?campoUnico(k=>manto(k)):null;
 const W=(strato==5||strato==7||strato==8)?vento(ora):null,fk=CP?new Float32Array(N*N):null;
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
  const o=4*k;if(c){d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=a}else{d[o+3]=0}}
 cx.putImageData(im,0,0);FK=fk;linee();fiocchi();aggiornaFlusso();tempo();info()}
// ---- linee: isobare, isoterma di zero gradi (quadrati in marcia sulla griglia della carta)
function campoLinea(){if(MANCA[strato]&&!C[MANCA[strato]])return null;if(strato==13){const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=bl(C.p[ora],k)/10;return{a:a,passo:2,fmt:v=>num(v,0)}}
 if(strato==6||strato==8){const a=new Float32Array(N*N);const W=strato==8?vento(ora):null;for(let k=0;k<N*N;k++){const p=punto(k,ora);a[k]=W?percepita(p.T,W.s[k]):p.T}return{a:a,livelli:[0],fmt:()=>'0°'}}
 if(strato==15){const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=bl(C.T850[ora],k)/10;return{a:a,passo:2,fmt:v=>num(v,0)+'°'}}
 return null}
function linee(){const r=window.devicePixelRatio||1,w=VW*r,h=VH*r;if(lc.width!==w)lc.width=w;if(lc.height!==h)lc.height=h;
 lx.clearRect(0,0,w,h);const L=campoLinea();if(!L)return;const a=L.a;let lo=1e9,hi=-1e9;for(const v of a){if(v<lo)lo=v;if(v>hi)hi=v}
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
// ---- flusso del vento: particelle che seguono il vento sul rilievo
let part=[],anim=null;
function flussoAttivo(){if(analisi())return false;return flusso==null?strato==5||strato==7:flusso}
function aggiornaFlusso(){const on=flussoAttivo();Q('flx').setAttribute('aria-pressed',on);
 if(!on){if(anim){cancelAnimationFrame(anim);anim=null}px.clearRect(0,0,pc.width,pc.height);return}
 const r=window.devicePixelRatio||1,w=VW*r,h=VH*r;if(pc.width!==w||pc.height!==h){pc.width=w;pc.height=h;part=[]}
 if(!part.length){const n=Math.round(Math.min(1400,w*h/(r*r)/90));for(let i=0;i<n;i++)part.push(nuova(w,h,true))}
 if(!anim)anim=requestAnimationFrame(passo)}
function nuova(w,h,a){return{x:Math.random()*w,y:Math.random()*h,e:a?Math.floor(Math.random()*90):0}}
function passo(){const r=window.devicePixelRatio||1,w=pc.width,h=pc.height,W=vento(ora);
 px.globalCompositeOperation='destination-in';px.fillStyle='rgba(0,0,0,0.92)';px.fillRect(0,0,w,h);px.globalCompositeOperation='source-over';
 px.lineWidth=1.25*r;px.strokeStyle=strato==5||strato==7?'rgba(255,255,255,.88)':'rgba(25,30,45,.75)';px.beginPath();
 const k_=0.03*S*r/370*Math.sqrt(z),q_=S*z*r;
 for(const p of part){const fx=(p.x-tx*r)/q_,fy=(p.y-ty*r)/q_;if(fx<0||fy<0||fx>=1||fy>=1){Object.assign(p,nuova(w,h,false));continue}
  const k=Math.floor(fy*N)*N+Math.floor(fx*N);
  const dx=W.u[k]*k_,dy=-W.v[k]*k_,x2=p.x+dx,y2=p.y+dy;
  if(Math.abs(dx)+Math.abs(dy)>0.02){px.moveTo(p.x,p.y);px.lineTo(x2,y2)}
  p.x=x2;p.y=y2;p.e++;
  if(p.e>90||p.x<0||p.y<0||p.x>w||p.y>h||W.s[k]<0.7)Object.assign(p,nuova(w,h,false))}
 px.stroke();anim=requestAnimationFrame(passo)}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&anim){cancelAnimationFrame(anim);anim=null}else if(!document.hidden)aggiornaFlusso()});
// ---- scala grafica e giorni sotto il cursore del tempo
function scalaGrafica(){const ppk=S*z/(+scalaK),pas=[0.1,0.2,0.5,1,2,5,10,20,25,50,100,200,500];let km=pas[0];for(const v of pas)if(v*ppk<=110)km=v;
 Q('sb').innerHTML='<span style="width:'+(km*ppk).toFixed(0)+'px"></span><b>'+num(km,km<1?1:0)+' km</b>'}
function giorni(){const t0=new Date(C.t0+':00Z');let s='';
 for(let h=0;h<H;h++){const t=new Date(t0.getTime()+h*3600e3);const ore=+new Intl.DateTimeFormat('en-GB',{hour:'numeric',hourCycle:'h23',timeZone:'Europe/Warsaw'}).format(t);
  if(ore===0&&h>0)s+='<i style="left:'+(h/(H-1)*100).toFixed(2)+'%"></i>';
  if(ore===12){let g;try{g=new Intl.DateTimeFormat(lang,{weekday:'short',timeZone:'Europe/Warsaw'}).format(t)}catch(e){g=''}s+='<em style="left:'+(h/(H-1)*100).toFixed(2)+'%">'+g+'</em>'}}
 if(C.passate)s+='<b class="ora" style="left:'+(C.passate/(H-1)*100).toFixed(2)+'%"></b>';
 Q('gg').innerHTML=s}
function tempo(){const t=new Date(C.t0+':00Z');t.setUTCHours(t.getUTCHours()+ora);
 let s;try{s=new Intl.DateTimeFormat(lang,{weekday:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'}).format(t)}catch(e){s=t.toISOString().slice(5,16)}
 Q('tl').textContent=s}
function rosa(u,v){const d=(Math.atan2(-u,-v)*180/Math.PI+360)%360;return(lang=='pl'?['N','NE','E','SE','S','SW','W','NW']:['N','NE','E','SE','S','SO','O','NO'])[Math.round(d/45)%8]}
function info(){const T=TXT[lang],mk=Q('mk');if(sel==null){Q('info').innerHTML='';Q('info').classList.remove('on');mk.style.display='none';return}
 const p=punto(sel,ora),W=vento(ora),x=(sel%N+.5)/N*100,y=(Math.floor(sel/N)+.5)/N*100;
 mk.style.display='block';mk.style.left=x+'%';mk.style.top=y+'%';Q('info').classList.add('on');
 const vis=visib(p,sel,ora),pr=p.pr>=0.1?(p.tw<=0.5?T.f_neve:(p.tw<=1.5?T.f_mista:T.f_pioggia)):T.asciutto;
 const righe=[[T.quota,p.z+' m'],[T.temp,num(p.T,1)+' °C'],[T.percepita,num(percepita(p.T,W.s[sel]),0)+' °C'],
  [T.vento,num(W.s[sel],0)+' km/h '+rosa(W.u[sel],W.v[sel])],[T.raffica,num(bl(C.wg[ora],sel)*W.r[sel],0)+' km/h'],
  [T.precip,num(p.pr,1)+' mm/h · '+pr],[T.ur,num(p.ur,0)+' %'],[T.cielo,p.mgla?T.nebbia:(p.nube?T.in_nube:T.fuori_nube)],
  [T.visib,vis==null?'–':(vis<1?num(vis*1000,0)+' m':num(vis,vis<10?1:0)+' km')],[T.pressione,C.p?num(bl(C.p[ora],sel)/10,0)+' hPa':'–']];
 if(ACC)righe.push([T.nuova,num(ACC[ora*N*N+sel],0)+' cm']);
 if(MD)righe.push([T.manto,num(manto(sel),0)+' cm']);
 Q('info').innerHTML='<div class="ig">'+righe.map(r=>'<span>'+r[0]+'</span><b>'+r[1]+'</b>').join('')+'</div>'}
function scalaHtml(S,a,b,tacche,unita){return '<div class="scala" style="background:linear-gradient(90deg,'+S.filter(s=>s[0]>=a&&s[0]<=b).map(s=>'rgb('+s[1].map(Math.round).join(',')+') '+((s[0]-a)/(b-a)*100).toFixed(0)+'%').join(',')+')"></div><div class="tacche">'+tacche.map(t=>'<span>'+t+'</span>').join('')+'<span class="u">'+unita+'</span></div>'}
function scalaClassi(S,unita){return '<div class="classi">'+S.map(x=>'<div><i style="background:rgb('+x[1].join(',')+')"></i>'+x[2]+'</div>').join('')+'<div class="u">'+unita+'</div></div>'}
function testi(){const T=TXT[lang];
 const manca=i=>(MANCA[i]&&!C[MANCA[i]])||(i==16&&!MD);
 const bott=ids=>ids.filter(i=>!manca(i)).map(i=>'<button type="button" data-s="'+i+'" aria-pressed="'+(i==strato)+'">'+T.strati[i]+'</button>').join('');
 // con la carta a tutto schermo: un solo pulsante con lo strato scelto, che apre l'elenco di tutti
 if(Q('tendina')){Q('tendina').innerHTML='<span>'+T.strati[strato]+'</span><i>▾</i>';Q('strati').innerHTML=bott(PRINC.concat(ALTRI));Q('strati2').hidden=true}
 else{Q('strati').innerHTML=bott(PRINC)+'<button type="button" class="piu" data-piu aria-expanded="'+altri+'">'+(altri?T.meno:T.piu)+'</button>';
 Q('strati2').innerHTML=bott(ALTRI);Q('strati2').hidden=!altri&&!ALTRI.includes(strato)}
 document.querySelectorAll('#mw .casa-t').forEach(e=>{e.textContent=MM.casa[lang]+' '+MM.quota+' m'});
 let lg=T.leg[strato],h='';
 if(strato==3)h=scalaClassi(SF,'cm/h');
 if(strato==4)h=scalaClassi(SA,'cm');
 if(strato==16){h=scalaClassi(SM,'cm');if(MM.suolo!=null)lg+=' '+T.suolo+': '+MM.suolo+' cm.'}
 if(strato==5||strato==7)h=scalaHtml(SW,0,90,['0','10','20','40','70','90'],'km/h');
 if(strato==6||strato==8||strato==15)h=scalaHtml(ST,-20,24,['−20','−10','0','10','24'],'°C');
 if(strato==9)h=scalaHtml(SU,30,100,['30','50','70','85','100'],'%');
 if(strato==10)h=scalaHtml(SV,0.1,10,['0,1','1','3','10'],'km');
 if(strato==12)h=scalaHtml(SS,0,600,['0','100','300','600'],'W/m²');
 if(strato==13)h=scalaHtml(SP,985,1040,['985','1000','1013','1025','1040'],'hPa');
 if(strato==14)h=scalaHtml(SC,50,2500,['50','300','1000','2500'],'J/kg');
 if(strato==17)h=rdHtml(T);
 let st='';if(AT&&(strato==5||strato==7||strato==8)){const f=froude(ora),fr=Math.sqrt(f);st=' '+(fr>1?T.fr_alto:fr>0.4?T.fr_medio:T.fr_basso).replace('#',num(fr,fr<1?2:1))}
 Q('leg').innerHTML='<div class="lt">'+T.strati[strato]+'</div>'+h+'<p>'+lg+st+'</p>'+(strato==17?'':'<p class="src">'+T.modello+': '+(MM.m[scalaK].nm||MM.modello)+(AT&&(strato==5||strato==7||strato==8)?' · '+T.lens:'')+'</p>');
 Q('flx').title=T.flusso;const vb=document.querySelectorAll('#vsw button');if(vb.length){vb[0].textContent=T.vm;vb[1].textContent=T.va}
 giorni();tempo();info()}
document.addEventListener('click',e=>{const bar=Q('barre');
 if(e.target.closest('#tendina')){bar.classList.toggle('menu');return}
 if(bar&&bar.classList.contains('menu')&&!e.target.closest('#strati'))bar.classList.remove('menu');
 const b=e.target.closest('#strati button,#strati2 button');if(!b)return;if(bar)bar.classList.remove('menu');
 if(b.dataset.piu!=null){altri=!altri;testi();return}strato=+b.dataset.s;testi();disegna()});
Q('scale').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;carica(b.dataset.k);centra();part=[];testi();disegna();applica();mosso()});
Q('cur').addEventListener('input',e=>{ora=+e.target.value;disegna();if(strato==5||strato==7||strato==8)testi()});
Q('flx').addEventListener('click',e=>{e.stopPropagation();flusso=!flussoAttivo();aggiornaFlusso()});
function avanti(d){ora=Math.max(0,Math.min(H-1,ora+d));Q('cur').value=ora;disegna()}
Q('pr').addEventListener('click',()=>avanti(-1));Q('nx').addEventListener('click',()=>avanti(1));
Q('play').addEventListener('click',()=>{if(giro){clearInterval(giro);giro=null;Q('play').classList.remove('on');return}
 Q('play').classList.add('on');giro=setInterval(()=>{ora=(ora+1)%H;Q('cur').value=ora;disegna()},700)});
// telefono: o la mappa con la striscia del tempo in basso, o l'analisi a tutto schermo (linguette in alto). Sul tablet in orizzontale: mappa a sinistra, pannello a destra.
const cas=Q('cas'),largo=matchMedia('(min-width:900px)');
function analisi(){return document.body.dataset.v==='a'&&!largo.matches}
function posa(){document.documentElement.style.setProperty('--vis',(largo.matches||analisi()?0:cas.offsetHeight)+'px')}
function vista(v){document.body.dataset.v=v;document.querySelectorAll('#vsw button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v));
 try{history.replaceState(null,'',v==='a'?'#analisi':location.pathname+location.search)}catch(e){}
 posa();aggiornaFlusso();fiocchi();if(v==='a'&&window.alAdesso)setTimeout(alAdesso,30)}
Q('vsw').addEventListener('click',e=>{const b=e.target.closest('button');if(b)vista(b.dataset.v)});
function rifai(){const s0=misura(),cx_=(VW/2-tx)/(s0*z),cy_=(VH/2-ty)/(s0*z);tx=VW/2-cx_*S*z;ty=VH/2-cy_*S*z;applica();part=[];mosso();aggiornaFlusso();posa()}
window.addEventListener('resize',rifai);largo.addEventListener('change',rifai);

// ---- radar IMGW: immagini gia' riproiettate sulla carta (1200 e 500 km), ogni 10 minuti, ultime 2 ore
const SR=[[5,[150,205,255]],[12,[105,170,250]],[20,[60,125,240]],[27,[25,80,215]],[33,[20,60,185]],[38,[30,165,130]],[43,[150,205,60]],[48,[250,215,40]],[53,[245,135,30]],[58,[225,45,45]],[65,[205,40,165]]];
const RD={ls:{},idx:null,b:-1,i:0,t:null,h:0,fetch:false,err:false,vis:false};
const rdc=Q('rd');
function rdLato(){return +scalaK>600?1200:500}
function rdMin(){return RD.idx?(Date.now()-Date.parse(RD.idx.t[RD.idx.t.length-1]))/60000:0}
function rdEtichetta(T){if(!RD.idx)return T.rd_carica;const n=RD.idx.t.length,d=new Date(RD.idx.t[RD.i]),m=Math.round((Date.now()-d.getTime())/60000);
 let o;try{o=new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'}).format(d)}catch(e){o=d.toISOString().slice(11,16)}
 return o+' · '+Math.max(0,m)+' '+T.rd_fa}
function rdHtml(T){const n=RD.idx?RD.idx.t.length:1;
 let h='<div class="rdc"><button type="button" id="rdp" aria-label="play">'+(RD.t?'❚❚':'▶')+'</button><input type="range" id="rds" min="0" max="'+(n-1)+'" value="'+RD.i+'" aria-label="radar"><span id="rdt">'+(RD.err?T.rd_no:rdEtichetta(T))+'</span></div>';
 if(RD.idx&&rdMin()>25)h+='<div class="rdw">'+T.rd_vecchio.replace('{m}',Math.round(rdMin()))+'</div>';
 return h+scalaHtml(SR,5,65,['5','20','35','50','65'],'dBZ')+'<div class="rda">'+T.rd_attr+'</div>'}
function rdAgg(){const T=TXT[lang],t=Q('rdt'),s=Q('rds');if(t)t.textContent=RD.err?T.rd_no:rdEtichetta(T);if(s){s.max=RD.idx?RD.idx.t.length-1:0;s.value=RD.i}}
function rdDisegna(){const a=RD.ls[rdLato()];if(!a)return;const im=a[RD.i],x=rdc.getContext('2d');
 if(rdc.width!==1000){rdc.width=rdc.height=1000}x.clearRect(0,0,1000,1000);if(!im||!im.naturalWidth)return;
 const w=im.naturalWidth,f=rdLato()===1200?1:Math.min(1,+scalaK/500),o=(1-f)/2*w;x.imageSmoothingEnabled=true;x.globalAlpha=.93;x.drawImage(im,o,o,w*f,w*f,0,0,1000,1000)}
function rdFermo(){if(RD.t){clearInterval(RD.t);RD.t=null}const b=Q('rdp');if(b)b.textContent='▶'}
function rdVia(){rdFermo();RD.h=0;RD.t=setInterval(()=>{const n=RD.idx.t.length;if(RD.i>=n-1&&RD.h<3){RD.h++;return}RD.h=0;RD.i=(RD.i+1)%n;rdDisegna();rdAgg()},550);const b=Q('rdp');if(b)b.textContent='❚❚'}
function rdFrames(fine){const L=rdLato();if(RD.ls[L]){fine();return}const a=RD.idx.sigle.map(s=>{const im=new Image();im.src=MM.rd.u+MM.rd.s+'_'+L+'_'+s+'.png';return im});RD.ls[L]=a;let n=0;
 a.forEach(im=>{im.onload=im.onerror=()=>{if(++n===a.length)fine()}})}
function rdCarica(fine){if(RD.fetch)return;const b=Math.floor(Date.now()/300000);if(RD.idx&&RD.b===b){rdFrames(fine);return}RD.fetch=true;
 fetch(MM.rd.u+'index.json?b='+b).then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{const nuovo=!RD.idx||j.sigle[j.sigle.length-1]!==RD.idx.sigle[RD.idx.sigle.length-1];RD.fetch=false;RD.err=false;RD.b=b;if(nuovo){RD.idx=j;RD.ls={};RD.i=j.sigle.length-1}rdFrames(fine)})
  .catch(()=>{RD.fetch=false;RD.err=true;rdAgg()})}
function rdMostra(){if(!MM.rd)return;rdc.style.display='';RD.vis=true;
 rdCarica(()=>{if(strato!==17)return;rdDisegna();testi();if(!RD.visto){RD.visto=true;rdVia()}})}
function rdNascondi(){if(!RD.vis)return;RD.vis=false;RD.visto=false;rdc.style.display='none';rdFermo()}
const disegna0=disegna;disegna=function(){disegna0();if(strato==17)rdMostra();else rdNascondi()};

// ---- sintesi sulla carta: neve attesa nelle prossime 24 h (somma oraria del modello, lisciata), "fino a" = 95o percentile, e alla casa (centro)
const CMH={};let sintGen=0;
function cmOra(h){const key=scalaK+'_'+h;if(CMH[key])return CMH[key];if(Object.keys(CMH).length>160)for(const q in CMH)delete CMH[q];
 const a=new Float32Array(N*N);for(let k=0;k<N*N;k++)a[k]=punto(k,h).cm;return CMH[key]=a}
function arrotonda(v){return v<1?null:v<10?Math.round(v):Math.round(v/5)*5}
function sintesi(){const el=Q('sint'),g=++sintGen;if(!(strato==2||strato==3||strato==4)){el.style.display='none';return}
 const T=TXT[lang],h0=ora,n=Math.min(24,H-h0),sum=new Float32Array(N*N),tit=n<24?T.snN.replace('{n}',n):(h0===(C.passate||0)?T.sn24:T.sn24x);
 el.style.display='';el.innerHTML='<b>❄ '+tit+'</b><span>'+T.sn_calc+'</span>';let h=0;
 const passo=()=>{if(g!==sintGen)return;const a=cmOra(h0+h);for(let k=0;k<N*N;k++)sum[k]+=a[k];h++;if(h<n)setTimeout(passo,0);else fine()};
 const fine=()=>{sfoca(sum,raggio());const s=Float32Array.from(sum).sort(),p95=s[Math.floor(0.95*(s.length-1))],c=N>>1;let casa=0;for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)casa+=sum[(c+y)*N+c+x]/9;
  const A=arrotonda(Math.max(p95,casa)),B=arrotonda(casa),f=(v,k)=>v==null?T.sn_poco:T[k].replace('{x}',v);
  el.innerHTML='<b>❄ '+tit+'</b><span>'+(p95<0.3&&casa<0.3?T.sn_brak:f(A,'sn_fino')+' · '+(casa<0.3?T.sn_brak:f(B,'sn_casa')))+'</span>'};
 setTimeout(passo,40)}
const lingua0=lingua;lingua=function(l){lingua0(l);if(strato==2||strato==3||strato==4)sintesi()};
const disegna1=disegna;disegna=function(){disegna1();sintesi()};
setInterval(()=>{if(strato==17&&document.visibilityState==='visible'){const b=Math.floor(Date.now()/300000);if(b!==RD.b){RD.visto=true;rdCarica(()=>{rdDisegna();rdAgg()})}else rdAgg()}},60000);
document.addEventListener('click',e=>{if(e.target.closest('#rdp')){if(RD.t){rdFermo()}else if(RD.idx)rdVia()}});
document.addEventListener('input',e=>{if(e.target.id==='rds'){rdFermo();RD.i=+e.target.value;rdDisegna();rdAgg()}});
if(!MM.rd){const i=PRINC.indexOf(17);if(i>=0)PRINC.splice(i,1)}
carica(MM.k[0]);misura();centra();lingua(lang);disegna();applica();mosso();posa();
if(location.hash==='#analisi')vista('a');

})();
