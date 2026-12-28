// ---- neve: carta a terra punto per punto (sole, ombra, terreno) e grafico dedicato, per la casa e per il punto toccato
// I quadri stanno in un'immagine PNG: rosso = spessore, verde = temperatura della superficie; i primi due quadri sono fissi (sole, versante).
const NEVE=MM.neve||null,NVD={};let nvPosto='casa',nvLungo=!!RIC.g,nvP=null;
function nvCarta(k){const q=MM.m[k]&&MM.m[k].nv;if(!q)return null;const s=NVD[k];if(s&&s.px)return s;if(s&&(!s.err||Date.now()<s.err+15000))return null;
 const D=NVD[k]={q:q};const im=new Image();
 im.onload=()=>{try{const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0);D.w=c.width;D.dh=Math.round((Date.parse(MM.m[k].c.t0+':00Z')-Date.parse(q.t0+':00Z'))/3600e3);D.px=x.getImageData(0,0,c.width,c.height).data;
   if(k===scalaK){if(acceso(16))disegna();testi();if(nvPosto==='punto')nvPrendi()}}catch(e){D.err=Date.now()}};
 im.onerror=()=>{D.err=Date.now()};im.src='neve_'+k+'.png?v='+q.v;return null}
function nvByte(D,f,c,b){const n=MM.m[scalaK].n,q=D.q;return D.px[4*((Math.floor(f/q.col)*n+Math.floor(c/n))*D.w+(f%q.col)*n+c%n)+b]}
function nvTra(D,h){if(D.uh===h)return D.ut;const o=D.q.ore,x=h+D.dh;let j=0;while(j<o.length-1&&o[j+1]<=x)j++;const b=Math.min(j+1,o.length-1),w=b>j?Math.max(0,Math.min(1,(x-o[j])/(o[b]-o[j]))):0;D.uh=h;return D.ut=[j+D.q.fissi,b+D.q.fissi,w]}
function nvCm(D,c,h){const [a,b,w]=nvTra(D,h),f=v=>v*v/256;return f(nvByte(D,a,c,0))*(1-w)+f(nvByte(D,b,c,0))*w}
function nvT(D,c,h){const [a,b,w]=nvTra(D,h),f=v=>v/4-30;return f(nvByte(D,a,c,1))*(1-w)+f(nvByte(D,b,c,1))*w}
const manto0=manto;manto=function(k){const D=nvCarta(scalaK);return D?nvCm(D,k,ora):manto0(k)};
// serie oraria del punto toccato: precipitazione dal modello della carta, neve a terra dai quadri
function nvPrendi(){if(sel==null)return;const D=nvCarta(scalaK),a=adessoH(),h0=Math.max(0,a-24),s={t0:Date.parse(C.t0+':00Z')+h0*3600e3,ora:a-h0,cm:[],cm90:null,d:[[]],g:[[]],k:scalaK,z:dem[sel],terra:!!D,manca:!MM.m[scalaK].nv};
 for(let h=h0;h<H;h++){const p=punto(sel,h);s.cm.push(p.cm);s.d[0].push(D?nvCm(D,sel,h):null);s.g[0].push(D?nvT(D,sel,h):null)}
 if(D)s.posto={pend:nvByte(D,1,sel,0)/4,sole:nvByte(D,0,sel,1)*2,espo:nvByte(D,0,sel,2)/255*360,ore:nvByte(D,1,sel,1)/10,z:dem[sel]};
 nvP=s;nvDisegna()}
function nvSerie(){if(nvPosto==='punto'&&nvP)return nvP;if(!NEVE)return null;const o=Math.floor((Date.now()-Date.parse(NEVE.t0+':00Z'))/3600e3);
 return{t0:Date.parse(NEVE.t0+':00Z'),ora:Math.max(0,Math.min(NEVE.cm.length-1,o)),cm:NEVE.cm,cm90:NEVE.cm90,d:NEVE.d,g:NEVE.g,casa:true,terra:true,posto:NEVE.posti[0],posti:NEVE.posti}}
const nvF=(v,n)=>v==null?'–':v<.05?'0':num(v,n==null?(v<10?1:0):n);
function nvOraLoc(t,o){try{return new Intl.DateTimeFormat(lang,Object.assign({timeZone:'Europe/Warsaw'},o)).format(new Date(t))}catch(e){return ''}}
const NVDIR={it:['nord','nord-est','est','sud-est','sud','sud-ovest','ovest','nord-ovest'],pl:['północny','północno-wschodni','wschodni','południowo-wschodni','południowy','południowo-zachodni','zachodni','północno-zachodni']};
function nvLuogo(p,T){if(!p)return'';const sole=T.nv_sole.replace('{h}',num(p.ore,1)).replace('{r}',Math.round(p.sole));
 return (p.pend<3?T.nv_piano:T.nv_versante.replace('{d}',NVDIR[lang][Math.round(p.espo/45)%8]).replace('{p}',Math.round(p.pend))).replace('{z}',p.z)+' '+sole}
function nvPasso(m){for(const p of [.1,.2,.5,1,2,5,10,20,50,100])if(m/p<=4)return p;return 200}
function nvDisegna(){const el=document.querySelector('.lng[data-l="'+lang+'"] .nevec');if(!el)return;const T=TXT[lang],s=nvSerie();
 if(!s){el.innerHTML='<p class="note">'+T.nv_no+'</p>';return}
 const W=Math.max(300,Math.min(1000,el.clientWidth||340)),X0=30,X1=W-10,n=s.cm.length,i0=Math.max(0,s.ora-(nvLungo?24:12)),i1=Math.min(n,s.ora+(nvLungo?168:48)),m=i1-i0,px_=(X1-X0)/m,X=i=>X0+(i-i0)*px_;
 const lh=+nvOraLoc(s.t0,{hour:'2-digit',hourCycle:'h23'})||0,ol=i=>(lh+i)%24;  // ora locale dell'indice i; il valore i e' caduto nell'ora che finisce li'
 const somma=(a,b,v)=>{let q=0;for(let i=Math.max(0,a);i<Math.min(n,b);i++)q+=(v||s.cm)[i]||0;return q};
 let y=0,g='';const pann=[];
 const titolo=(t)=>{g+='<text class="nt" x="0" y="'+(y+12)+'">'+t+'</text>';y+=20};
 const asse=(max,min,h,un)=>{const p=nvPasso(max-min),Y=v=>y+h-(v-min)/(max-min)*h;for(let v=Math.ceil(min/p)*p;v<=max+1e-6;v+=p)g+='<line class="gr" x1="'+X0+'" x2="'+X1+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'"/><text x="'+(X0-5)+'" y="'+(Y(v)+3.5).toFixed(1)+'" text-anchor="end">'+num(v,p<1?1:0)+'</text>';return Y};
 const barre=(tit,passo,h,scritte)=>{titolo(tit);y+=scritte?10:2;const B=[];
  for(let i=i0;i<i1;){let j=i+1;while(j<i1&&(passo===3?ol(j-1)%3!==0:passo===24&&ol(j-1)!==0))j++;B.push([i,j,somma(i,j),s.cm90?somma(i,j,s.cm90):null]);i=j}
  const mx=Math.max(passo===1?.5:1,...B.map(b=>Math.max(b[2],Math.min(b[3]||0,b[2]*3+1))))*1.06,Y=asse(mx,0,h);
  for(const b of B){const x=X(b[0])+(px_*(b[1]-b[0])>5?1:.4),w=Math.max(1,px_*(b[1]-b[0])-(px_*(b[1]-b[0])>5?2:.8)),y1=Y(b[2]);if(b[2]>=.03)g+='<path class="nb'+(b[1]<=s.ora+1?' ps':'')+'" d="M'+x.toFixed(1)+' '+(y+h)+'V'+(y1+Math.min(3,(y+h-y1)/2)).toFixed(1)+'q0 -'+Math.min(3,(y+h-y1)/2).toFixed(1)+' '+Math.min(3,w/2).toFixed(1)+' -'+Math.min(3,(y+h-y1)/2).toFixed(1)+'h'+Math.max(0,w-2*Math.min(3,w/2)).toFixed(1)+'q'+Math.min(3,w/2).toFixed(1)+' 0 '+Math.min(3,w/2).toFixed(1)+' '+Math.min(3,(y+h-y1)/2).toFixed(1)+'V'+(y+h)+'Z"/>';
   if(b[3]!=null&&b[3]>b[2]+.15){const y9=Y(Math.min(b[3],mx));g+='<line class="wk" x1="'+(x+w/2).toFixed(1)+'" x2="'+(x+w/2).toFixed(1)+'" y1="'+y1.toFixed(1)+'" y2="'+y9.toFixed(1)+'"/>'}
   if(scritte&&b[2]>=.1)g+='<text class="nn'+(w<19?' st':'')+'" text-anchor="middle" x="'+(x+w/2).toFixed(1)+'" y="'+(Y(b[2])-3).toFixed(1)+'">'+num(b[2],b[2]<9.5?1:0)+'</text>'}
  if(!B.some(b=>b[2]>=.03))g+='<text class="nz" text-anchor="middle" x="'+(X0+X1)/2+'" y="'+(y+h/2+4)+'">'+T.nv_niente+'</text>';pann.push([y,h]);y+=h+16};
 const linea=(v,Y,c)=>{let d='',su=false;for(let i=i0;i<i1;i++){if(v[i]==null){su=false;continue}d+=(su?'L':'M')+(X(i)+px_).toFixed(1)+' '+Y(v[i]).toFixed(1);su=true}return '<path class="'+c+'" d="'+d+'"/>'};
 if(!nvLungo)barre(T.nv_p1,1,58,false);barre(T.nv_p3,3,62,!nvLungo);if(nvLungo)barre(T.nv_pg,24,62,true);
 const linee=s.casa?[[s.d[1],s.g[1],'ns',T.nv_alsole],[s.d[2],s.g[2],'no',T.nv_ombra],[s.d[0],s.g[0],'nc',T.nv_casa]]:[[s.d[0],s.g[0],'nc',T.nv_qua]];
 if(s.terra){titolo(T.nv_a);const fin=v=>v.slice(i0,i1).filter(x=>x!=null),mx=Math.max(2,...linee.map(l=>Math.max(...fin(l[0]))),...(s.casa?[Math.min(Math.max(...fin(s.d[3])),Math.max(...fin(s.d[0]))*2.5+2)]:[]))*1.08,h=96,Y=asse(mx,0,h);
  if(s.casa){let su='',giu='';for(let i=i0;i<i1;i++){su+=(su?'L':'M')+(X(i)+px_).toFixed(1)+' '+Y(Math.min(mx,s.d[3][i])).toFixed(1);giu='L'+(X(i)+px_).toFixed(1)+' '+Y(Math.min(s.d[4][i],s.d[0][i])).toFixed(1)+giu}g+='<path class="nf" d="'+su+giu+'Z"/>'}
  for(const l of linee)g+=linea(l[0],Y,l[2]);pann.push([y,h]);y+=h+16;
  titolo(T.nv_t);const tv=linee.flatMap(l=>fin(l[1])),tm=Math.min(-1,...tv),tM=Math.max(1,...tv),h2=64,Y2=asse(tM+.3,tm-.3,h2);g+='<line class="zero" x1="'+X0+'" x2="'+X1+'" y1="'+Y2(0).toFixed(1)+'" y2="'+Y2(0).toFixed(1)+'"/>';for(const l of linee)g+=linea(l[1],Y2,l[2]);pann.push([y,h2]);y+=h2+4}
 // tempo: mezzanotti, ore, giorni, adesso
 let sotto='';const alto=pann[0][0]-4,basso=y,riga=(c,x)=>pann.map(p=>'<line class="'+c+'" x1="'+x.toFixed(1)+'" x2="'+x.toFixed(1)+'" y1="'+(p[0]-3)+'" y2="'+(p[0]+p[1])+'"/>').join('');for(let i=i0;i<=i1;i++){const o=ol(i);if(o===0)sotto+=riga('dy',X(i));
  if(!nvLungo&&o%6===0&&i<i1)g+='<text text-anchor="middle" x="'+X(i).toFixed(1)+'" y="'+(basso+12)+'">'+o+'</text>';
  if(o===12&&X(i)>X0+14&&X(i)<X1-8)g+='<text class="ng" text-anchor="middle" x="'+X(i).toFixed(1)+'" y="'+(basso+(nvLungo?13:27))+'">'+nvOraLoc(s.t0+i*3600e3,nvLungo&&W<520?{weekday:'short'}:{weekday:'short',day:'numeric'})+'</text>'}
 const xa=X(s.ora)+px_;g+=riga('na',xa)+'<line class="cur" style="display:none" y1="'+alto+'" y2="'+basso+'"/>';
 const HT=basso+(nvLungo?18:32);
 // in parole
 const c48=somma(s.ora+1,s.ora+49),c7=somma(s.ora+1,s.ora+169);let f='<b>'+T.nv_f1.replace('{a}',nvF(c48)).replace('{b}',nvF(c7))+'</b>';
 if(s.terra){const D=s.d[0];let im=s.ora;for(let i=s.ora;i<n;i++)if(D[i]>D[im]+.05)im=i;
  f+=' '+(s.casa?T.nv_f2:T.nv_f2p).replace('{x}',nvF(D[s.ora])).replace('{s}',s.casa?nvF(s.d[1][s.ora]):'').replace('{o}',s.casa?nvF(s.d[2][s.ora]):'');
  if(im>s.ora&&D[im]>=.5)f+=' '+T.nv_f3.replace('{m}',nvF(D[im])).replace('{q}',nvOraLoc(s.t0+im*3600e3,{weekday:'long',hour:'2-digit',minute:'2-digit'}));
  let ip=-1;for(let i=s.ora+1;i<Math.min(n,s.ora+73);i++)if(s.cm[i]>=.1){ip=i;break}
  // attacca o fonde? quanta ne resta a terra dopo le prime sei ore, rispetto a quella caduta
  if(ip>0&&s.d[0][ip-1]<.5){const j=Math.min(n-1,ip+5),cad=somma(ip,j+1),resta=s.d[0][j]-s.d[0][ip-1];f+=' '+(resta<.45*cad?(s.g[0][ip-1]>.3?T.nv_f4:T.nv_f6):T.nv_f5).replace('{g}',num(s.g[0][ip-1],1))}}
 else f+=' '+(s.manca?T.nv_larga:T.rd_carica);
 const leg=linee.length>1?linee.slice().reverse().map(l=>'<span><i class="'+l[2]+'"></i>'+l[3]+'</span>').join('')+'<span><i class="nf"></i>'+T.nv_banda+'</span>':'';
 const y0=window.scrollY;
 el.innerHTML='<div class="nvb"><button type="button" data-nv="2" aria-pressed="'+!nvLungo+'">'+T.nv_2+'</button><button type="button" data-nv="7" aria-pressed="'+nvLungo+'">'+T.nv_7+'</button>'+
  (nvP?'<span class="nvs"></span><button type="button" data-nv="casa" aria-pressed="'+(nvPosto==='casa')+'">'+MM.casa[lang]+'</button><button type="button" data-nv="punto" aria-pressed="'+(nvPosto==='punto')+'">'+T.nv_punto+'</button>':'')+'</div>'+
  '<p class="nvf">'+f+'</p><div class="mgv nvv">'+T.nv_tocca+'</div>'+
  '<svg viewBox="0 0 '+W+' '+HT+'" width="'+W+'" height="'+HT+'" role="img" aria-label="'+T.nv_tit+'">'+sotto+g+'</svg><div class="leg2 nvl">'+leg+'<span><i class="nb"></i>'+T.nv_barre+'</span>'+(s.cm90?'<span><i class="wk"></i>'+T.nv_wk+'</span>':'')+'</div>'+
  (s.posto?'<p class="note">'+(s.casa?'':T.nv_punto+': ')+nvLuogo(s.posto,T)+(s.casa?'<br>'+T.nv_due.replace('{a}',Math.round(s.posti[1].sole)).replace('{b}',Math.round(s.posti[2].sole)):'')+'</p>':'')+
  '<button type="button" class="mostra" data-mostra="16">❄ '+T.nv_mappa+'</button>'+'<details class="note"><summary>'+T.nv_come+'</summary><p>'+T.nv_nota+'</p></details>';
 const sv=el.querySelector('svg'),cu=sv.querySelector('.cur'),out=el.querySelector('.nvv');
 const leggi=e=>{const r=sv.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*W,i=Math.max(i0,Math.min(i1-1,Math.floor((x-X0)/px_)+i0));cu.setAttribute('x1',X(i)+px_/2);cu.setAttribute('x2',X(i)+px_/2);cu.style.display='';
  let a=i;while(a>i0&&ol(a-1)%3!==0)a--;const b=a+3;
  out.innerHTML='<b>'+nvOraLoc(s.t0+i*3600e3,{weekday:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})+'</b> · '+T.nv_l1.replace('{a}',nvF(s.cm[i])).replace('{b}',nvF(somma(a,b)))+(s.terra?'<br>'+T.nv_l2+' '+linee.slice().reverse().map(l=>l[3]+' <b>'+nvF(l[0][i])+'</b>').join(', ')+' cm · '+T.nv_l3+' '+num(s.g[0][i],1)+' °C':'')};
 sv.addEventListener('pointerdown',leggi);sv.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'||e.buttons)leggi(e)})}
function nvVai(){const el=document.querySelector('.lng[data-l="'+lang+'"] .nevec');if(!el)return;const c=el.closest('.card');if(largo.matches)cas.scrollTo({top:c.offsetTop-cas.firstElementChild.offsetTop-6,behavior:'smooth'});else window.scrollTo({top:c.getBoundingClientRect().top+scrollY-64,behavior:'smooth'})}
document.addEventListener('click',e=>{const b=e.target.closest('[data-nv]');if(b){const v=b.dataset.nv;if(v==='2'||v==='7')nvLungo=v==='7';else nvPosto=v;nvDisegna();return}
 if(e.target.closest('#nvqui')){nvPosto='punto';nvPrendi();nvVai();return}if(e.target.closest('#vneve')){nvVai()}});
// la scheda del punto ha il pulsante del grafico; se il grafico guarda gia' il punto toccato, lo segue
const info0=info;let nvSel=null;info=function(){info0();if(sel==null)return;const T=TXT[lang],D=nvCarta(scalaK),g=Q('info').querySelector('.ig');
 if(D)g.insertAdjacentHTML('beforeend','<span>'+T.nv_terreno+'</span><b>'+num(nvT(D,sel,ora),1)+' °C</b>');
 g.insertAdjacentHTML('beforeend','<button type="button" id="nvqui">❄ '+T.nv_qui+'</button>');posaInfo();
 const q=scalaK+'_'+sel;if(nvPosto==='punto'&&q!==nvSel)nvPrendi();nvSel=q};
const lingua3=lingua;lingua=function(l){lingua3(l);nvDisegna()};
let nvW=0;new ResizeObserver(()=>{const el=document.querySelector('.lng[data-l="'+lang+'"] .nevec');if(el&&Math.abs(el.clientWidth-nvW)>4){nvW=el.clientWidth;nvDisegna()}}).observe(cas);
nvDisegna();
// ritrovato quello che c'era: lo strato della neve e la scheda del punto si ridisegnano con i quadri della neve
if(acceso(16)){disegna();testi()}else if(sel!=null)info();
if(RIC.p&&sel!=null){nvPosto='punto';nvPrendi()}
function ricorda(){if(!(VW>0&&VH>0))return;const r=v=>Math.round(v*1e4)/1e4;
 try{localStorage.setItem(RIC_K,JSON.stringify({v:ATT,l:lang,k:scalaK,z:r(z),x:r((VW/2-tx)/(S*z)),y:r((VH/2-ty)/(S*z)),o:segue?0:Date.parse(C.t0+':00Z')+ora*3600e3,s:sel==null?null:[r((sel%N+.5)/N),r((Math.floor(sel/N)+.5)/N)],g:nvLungo?1:0,p:nvPosto==='punto'?1:0,quando:Date.now()}))}catch(e){}}
let ricT=0;const ricDopo=()=>{clearTimeout(ricT);ricT=setTimeout(ricorda,400)};
['click','pointerup','pointercancel','input','wheel','keyup'].forEach(q=>document.addEventListener(q,ricDopo,{passive:true,capture:true}));
document.addEventListener('visibilitychange',()=>{if(document.hidden)ricorda()});addEventListener('pagehide',ricorda);
