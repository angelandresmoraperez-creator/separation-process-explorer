/* Compare tab: any two distillation conditions, side by side. Reads the same data files as the distillation tab. */
{
const id=i=>document.getElementById(i),root=id('vsx'),others=['dist','more'].map(id),tabs=id('tabs'),sub=document.querySelector('header .sub');
/* z, xD, xB: feed and target mole fractions of the lighter component; w: molar masses, g/mol */
const MIX={BT:{a:'benzene',b:'toluene',z:.5,xD:.99,xB:.01,P:1.01325,w:[78.114,92.14]},MW:{a:'methanol',b:'water',z:.4,xD:.99,xB:.01,P:1.01325,w:[32.042,18.015]},EW:{a:'ethanol',b:'water',z:.1,xD:.84,xB:.005,P:1.01325,w:[46.069,18.015]},
 AC:{a:'acetone',b:'chloroform',z:.6,xD:.98,xB:.4,P:1.01325,w:[58.08,119.378]},EBS:{a:'ethylbenzene',b:'styrene',z:.58,xD:.98,xB:.01,P:.1,w:[106.167,104.152]},PP:{a:'propylene',b:'propane',z:.6,xD:.995,xB:.05,P:20,w:[42.081,44.097]}};
const MODE=['Reflux, new column each time','Reflux, existing column','Feed heat, purity held','Feed heat, reflux held'];
const FEED={'Tbub-40':'Cold liquid feed','Tbub-20':'Cool liquid feed','q=1.0':'Boiling liquid feed','q=0.75':'25% vapor feed','q=0.5':'50% vapor feed','q=0.25':'75% vapor feed','q=0.0':'Saturated vapor feed','Tdew+20':'Hot vapor feed','Tdew+40':'Very hot vapor feed'},FO=Object.keys(FEED);
const TRY=[['Low or high reflux',{k:'BT',s:0,P:1.01325,m:1.02},{k:'BT',s:0,P:1.01325,m:2}],['Low or high pressure',{k:'MW',s:0,P:.5,m:1.2},{k:'MW',s:0,P:5,m:1.2}],['Easy or hard mixture',{k:'BT',s:0,P:1.01325,m:1.2},{k:'PP',s:0,P:20,m:1.2}],['Cold or vapor feed',{k:'AC',s:2,P:1.01325,f:'Tbub-40'},{k:'AC',s:2,P:1.01325,f:'q=0.0'}],['Right-sized or flooding',{k:'EBS',s:1,P:.1,m:1.2},{k:'EBS',s:1,P:.1,m:2}]];
const HOURS=8000,nf=(v,d=0)=>v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}),cap1=s=>s[0].toUpperCase()+s.slice(1),pb=p=>String(+p.toPrecision(3)),refl=v=>nf(v,v<10?2:1);
const usd=v=>v>=1e6?'$'+nf(v/1e6,2)+'M':v>=1e4?'$'+nf(v/1e3)+'K':v>=1e3?'$'+nf(v):'$'+nf(v,v<100?2:0),sig=v=>v>=100?nf(v):v>=10?nf(v,1):v>=.01||!v?nf(v,2):'<0.01',pct=v=>nf(v,v>99.5&&v<100?2:1)+'%';
/* each side is {k mixture, s study, P pressure, m times the minimum reflux (studies 0,1) or f feed (2,3)} */
let S={A:{k:'BT',s:0,P:1.01325,m:1.2},B:{k:'PP',s:0,P:20,m:1.2},yr:10,sp:100,per:1},D={},R={},on=false,seq=0;
const save=()=>{try{localStorage.setItem('cmpx',JSON.stringify(S))}catch(e){}};
async function get(k){if(!D[k]){const r=await fetch('data/'+k+'.json');if(!r.ok)throw Error(k);D[k]=await r.json()}return D[k]}
const list=q=>{const l=D[q.k].filter(r=>r.s==q.s&&r.P==q.P);return q.s<2?l.sort((a,b)=>a.R-b.R):l.sort((a,b)=>FO.indexOf(a.f)-FO.indexOf(b.f))};
const label=r=>r.s<2?`Reflux ${refl(r.R)}, ${nf(r.m,2)} × minimum`:FEED[r.f]+(r.low?' (reflux raised)':'');
/* bring a side to a real condition: nearest reflux, or the same feed */
function settle(q){
 if(!MIX[q.k])q.k='BT';if(!(q.s in MODE))q.s=0;const ps=[...new Set(D[q.k].filter(r=>r.s==q.s).map(r=>r.P))].sort((a,b)=>a-b);if(!ps.includes(q.P))q.P=ps.includes(MIX[q.k].P)?MIX[q.k].P:ps[0];
 const l=list(q);let i;if(q.s<2){const m=q.m||1.2;i=l.reduce((b,r,j)=>Math.abs(r.m-m)<Math.abs(l[b].m-m)?j:b,0);q.m=l[i].m}else{i=l.findIndex(r=>r.f==(q.f||'q=1.0'));if(i<0)i=0;q.f=l[i].f}
 return {ps,l,i,r:l[i]}}
function calc(q,r){const x=MIX[q.k],n=100*(x.z-x.xB)/(x.xD-x.xB),kg=n*(r.xD*x.w[0]+(1-r.xD)*x.w[1]),ty=kg*HOURS/1000,ut=r.st*S.sp/100+r.cw,tot=r.cap+S.yr*ut,p=S.per;
 return {imp:(1-r.xD)*100,lost:(1-r.rec)*100,qr:p?r.Qr/kg*1000:r.Qr,qc:p?r.Qc/kg*1000:r.Qc,cap:p?r.cap/(ty*S.yr):r.cap,ut:p?ut/ty:ut,tot:p?tot/(ty*S.yr):tot}}
const GR=()=>{const e=v=>S.per?sig(v)+' kWh/t':nf(v)+' kW',c=v=>S.per?usd(v)+'/t':usd(v),y=S.yr+' year'+(S.yr>1?'s':'');return [['Purity',[['imp','Impurity in the distillate',v=>sig(v)+'%'],['lost','Light component lost',v=>sig(v)+'%']]],['Energy',[['qr','Reboiler heat',e],['qc','Condenser cooling',e]]],['Cost',[['cap',S.per?`Capital, spread over ${y}`:'Capital',c],['ut',S.per?'Utilities':'Utilities per year',c],['tot',`Total over ${y}`,c]]]]};
const problem=(q,r)=>r.bad?'No Aspen result':r.fl>100.05?'Floods':r.xD<MIX[q.k].xD-1e-4?'Misses purity':'';

function side(n){const q=S[n],o=settle(q),x=MIX[q.k],opt=(v,t,c)=>`<option value="${v}"${c?' selected':''}>${t}</option>`;R[n]=o.r;
 id('k'+n).innerHTML=Object.entries(MIX).map(([k,m])=>opt(k,cap1(m.a)+' / '+m.b,k==q.k)).join('');id('s'+n).innerHTML=MODE.map((t,i)=>opt(i,t,i==q.s)).join('');
 id('p'+n).innerHTML=o.ps.map(p=>opt(p,pb(p)+' bar',p==q.P)).join('');id('p'+n).disabled=o.ps.length<2;id('c'+n).innerHTML=o.l.map((r,i)=>opt(i,label(r)+(r.bad?' (no result)':''),i==o.i)).join('');
 const pr=problem(q,o.r);id('t'+n).innerHTML=o.r.bad?'<span class="vs-warn">No Aspen result.</span> Pick another condition.':`${pr?`<span class="vs-warn">${pr}.</span> `:''}${pct(o.r.xD*100)} ${x.a}, target ${pct(x.xD*100)}. ${o.r.N} stages.${o.r.low?` Reflux raised to ${refl(o.r.R)}, close to the lowest that runs with this feed.`:''}`}

const ramp=x=>{const c=[[179,18,63],[242,118,46],[255,210,63]];x=Math.max(0,Math.min(1,x))*2;const i=x<1?0:1,t=x-i;return `rgb(${c[i].map((v,j)=>Math.round(v+(c[i+1][j]-v)*t))})`};
function draw(){const s=id('vsv'),W=s.clientWidth,H=s.clientHeight;if(!W)return;s.setAttribute('viewBox',`0 0 ${W} ${H}`);const ok=['A','B'].filter(n=>!R[n].bad),hm=Math.max(1,...ok.map(n=>R[n].H)),dm=Math.max(.1,...ok.map(n=>R[n].D)),gy=H-74,av=gy-76;
 let o=`<rect x="0" y="${gy}" width="${W}" height="${H-gy}" fill="#0a2d32"/>`;const said=[];
 ['A','B'].forEach((n,i)=>{const r=R[n],q=S[n],cx=W*(i?.74:.26),t=(x,y,v,c='',a='middle')=>`<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${v}</text>`;
  o+=t(cx,26,`${n}: ${cap1(MIX[q.k].a)} / ${MIX[q.k].b}`,'h');if(r.bad){o+=t(cx,gy/2,'No Aspen result','s');return}
  const h=Math.max(26,av*r.H/hm),w=Math.max(9,Math.min(W*.17,120)*r.D/dm),y=gy-h,x=cx-w/2,fy=y+h*(r.nf-1)/(r.N-1);
  o+=`<defs><linearGradient id="vg${n}" x1="0" y1="0" x2="0" y2="1">${Array.from({length:13},(_,j)=>`<stop offset="${j/12}" stop-color="${ramp(r.x[Math.round(j/12*(r.N-1))])}"/>`).join('')}</linearGradient></defs><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(w/2.4,h/3)}" fill="url(#vg${n})" stroke="#d9e8e8" stroke-width="2"/><path d="M${x-34} ${fy}H${x-9}" stroke="#fff" stroke-width="3"/><path d="M${x-2} ${fy}l-10 -6v12z" fill="#fff"/>`;
  o+=t(cx,gy+24,`${nf(r.H,1)} m tall, ${nf(r.D,2)} m wide`)+t(cx,gy+44,`${pb(q.P)} bar, reflux ${refl(r.R)}`,'s')+t(cx,gy+63,`${nf(r.T[0])} °C top, ${nf(r.T[r.N-1])} °C bottom`,'s');said.push(`${n} is ${nf(r.H,1)} metres tall`)});
 s.innerHTML=o;s.setAttribute('aria-label','Two columns drawn to one height scale. '+said.join(', '))}

const diff=(a,b)=>{if(a<=0&&b<=0)return 0;return (b/a-1)*100};
function chart(){
 const A=R.A,B=R.B,box=id('vsb'),bad=A.bad||B.bad;id('vsk').hidden=!!bad;
 if(bad){id('vsh').textContent='Pick two conditions that have a result';id('vsd').textContent='Aspen has no result for '+(A.bad&&B.bad?'either side':A.bad?'side A':'side B')+', so there is nothing to compare yet.';box.innerHTML='';id('vst').innerHTML='';return}
 const a=calc(S.A,A),b=calc(S.B,B),g=GR(),word=(d,s,l)=>Math.abs(d)<.5?'the same':d>=100?`${nf(1+d/100,d<900?1:0)} times as ${l}`:`${nf(Math.abs(d))}% ${d<0?s:'more'}`;
 const dt=diff(a.tot,b.tot),dq=diff(a.qr,b.qr),y=S.yr+' year'+(S.yr>1?'s':''),same=JSON.stringify(S.A)==JSON.stringify(S.B);
 id('vsh').textContent=same?'Both sides show the same condition':Math.abs(dt)<.5?`Over ${y}, A and B cost about the same`:(()=>{const w=dt<0?'B':'A',l=dt<0?'A':'B',f=dt<0?(1-b.tot/a.tot)*100:(1-a.tot/b.tot)*100;return `Over ${y}, ${w} costs ${nf(f)}% less${S.per?' per tonne of distillate':''} than ${l}`})();
 const pa=problem(S.A,A),pb_=problem(S.B,B),say=[same?'Change one side to see a difference.':`B uses ${word(dq,'less','much')} reboiler heat ${Math.abs(dq)<.5||dq>=100?'as':'than'} A${S.per?', per tonne of distillate':''}.`];
 if(pa||pb_)say.push([pa&&`A ${pa.toLowerCase()}`,pb_&&`B ${pb_.toLowerCase()}`].filter(Boolean).join(' and ')+', so this is not a like-for-like comparison.');
 if(S.A.k!=S.B.k)say.push('The two mixtures have different purity targets.');
 if((S.A.s>1||S.B.s>1)&&A.f!=B.f)say.push('Heating the feed upstream is not costed, so hotter feeds look cheaper than they are.');
 id('vsd').textContent=say.join(' ');
 box.innerHTML=g.map(([t,rs])=>`<div class="vs-g"><h3>${t}</h3><div>${rs.map(([k,n,f])=>{const m=Math.max(a[k],b[k],1e-12),bar=(v,c)=>`<div><i style="width:max(2px,calc((100% - 112px)*${(v/m).toFixed(4)}));background:var(--${c})"></i>${f(v)}</div>`,d=diff(a[k],b[k]),dd=Math.abs(d)<.5?'Same':d>=100?`B ${nf(1+d/100,d<900?1:0)}× A`:`B ${nf(Math.abs(d))}% ${d<0?'lower':'higher'}`;
  return `<div class="vs-r"><span class="n">${n}</span><div class="vs-b">${bar(a[k],'cap')}${bar(b[k],'util')}</div><span class="d">${dd}</span></div>`}).join('')}</div></div>`).join('');
 const row=(n,f)=>[n,f(A,S.A),f(B,S.B)],T=[row('Mixture',(r,q)=>cap1(MIX[q.k].a)+' / '+MIX[q.k].b),row('Study',(r,q)=>MODE[q.s]),row('Pressure',(r,q)=>pb(q.P)+' bar'),row('Condition',r=>label(r)),row('Distillate purity',r=>pct(r.xD*100)),row('Bottoms, heavy component',r=>pct((1-r.xB)*100)),row('Light component recovered',r=>pct(r.rec*100)),row('Reflux ratio',r=>refl(r.R)),row('Aspen stages',r=>r.N),row('Real trays',r=>r.tr),row('Height',r=>nf(r.H,1)+' m'),row('Diameter',r=>nf(r.D,2)+' m'),row('Flooding',r=>nf(r.fl)+'%'),row('Top temperature',r=>nf(r.T[0],1)+' °C'),row('Bottom temperature',r=>nf(r.T[r.N-1],1)+' °C'),row('Cooling',r=>r.cu.replace(/ \(.*/,'')),row('Heating',r=>r.hu.replace(/ \(.*/,''))];
 id('vst').innerHTML='<thead><tr><th>Measure</th><th>A</th><th>B</th></tr></thead><tbody>'+T.concat(g.flatMap(([,rs])=>rs.map(([k,n,f])=>[n,f(a[k]),f(b[k])]))).map(r=>`<tr>${r.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')+'</tbody>'}

async function show(){const me=++seq;id('yrV').value=S.yr;id('spV').value=S.sp;id('yrVo').textContent=S.yr;id('spVo').textContent=S.sp+'% of base';root.querySelectorAll('[data-per]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.per==S.per));
 try{await Promise.all([get(S.A.k),get(S.B.k)])}catch(e){if(me==seq){id('vsh').textContent='The results did not load';id('vsd').textContent='Reload the page to try again.'}return}
 if(me!=seq)return;side('A');side('B');draw();chart();save()}

root.innerHTML=`<div class="vs-top">${['A','B'].map((n,i)=>`<div class="vs-side" style="order:${i*2}"><h2><i style="background:var(--${i?'util':'cap'})"></i>Column ${n}</h2><label for="k${n}">Mixture<select id="k${n}"></select></label><label for="s${n}">What changes<select id="s${n}"></select></label><label for="p${n}">Pressure<select id="p${n}"></select></label><label for="c${n}">Condition<select id="c${n}"></select></label><p id="t${n}"></p>${i?'<button class="btn" id="vsw">Swap A and B</button>':'<button class="btn" id="vsc">Copy A into B</button>'}</div>`).join('')}
<div class="vs-stage" style="order:1"><svg id="vsv" role="img"></svg><p>Heights share one scale. Widths share a wider one. Yellow is the lighter component, red the heavier.</p></div></div>
<div class="vs-try"><span class="sub">Try a comparison:</span>${TRY.map((t,i)=>`<button class="btn" data-try="${i}">${t[0]}</button>`).join('')}</div>
<section class="band" style="border-top:1px solid var(--rule)"><h2 id="vsh" aria-live="polite">Loading the Aspen results</h2><p class="vs-say" id="vsd"></p>
<div class="vs-ctl"><div><span id="perl">Energy and cost shown</span><div class="seg" role="group" aria-labelledby="perl"><button data-per="1">Per tonne of distillate</button><button data-per="0">Whole plant</button></div></div>
<label for="yrV"><span>Years of operation: <output id="yrVo"></output></span><input type="range" id="yrV" min="1" max="20"></label><label for="spV"><span>Steam price: <output id="spVo"></output></span><input type="range" id="spV" min="50" max="300" step="10"></label></div>
<div class="vs-key" id="vsk"><span><i style="background:var(--cap)"></i>A</span><span><i style="background:var(--util)"></i>B</span><span class="sub">Shorter is better on every row. Each pair is scaled to its own longer bar.</span></div><div id="vsb"></div>
<p class="src">Purity, recovery and duties: Aspen Plus V15. Costs and sizes: Luyben-type correlations applied to the Aspen results, for comparing designs rather than quoting. Every column is fed 100 kmol/h and runs ${nf(HOURS)} h a year. Capital is counted on both sides, even for a column that is already built.</p>
<details><summary>Show both columns as a table</summary><div class="scroll"><table id="vst"></table></div></details></section>`;

for(const n of ['A','B']){
 id('k'+n).onchange=e=>{S[n].k=e.target.value;S[n].P=MIX[S[n].k].P;show()};id('s'+n).onchange=e=>{S[n].s=+e.target.value;show()};id('p'+n).onchange=e=>{S[n].P=+e.target.value;show()};
 id('c'+n).onchange=e=>{const r=list(S[n])[+e.target.value];if(S[n].s<2)S[n].m=r.m;else S[n].f=r.f;show()}}
id('vsw').onclick=()=>{[S.A,S.B]=[S.B,S.A];show()};id('vsc').onclick=()=>{S.B={...S.A};show()};
root.querySelectorAll('[data-try]').forEach(b=>b.onclick=()=>{const t=TRY[+b.dataset.try];S.A={...t[1]};S.B={...t[2]};show()});
root.querySelectorAll('[data-per]').forEach(b=>b.onclick=()=>{S.per=+b.dataset.per;show()});
for(const [i,k] of [['yrV','yr'],['spV','sp']])id(i).oninput=e=>{S[k]=+e.target.value;show()};
const roV=new ResizeObserver(()=>{if(on&&R.A&&R.B)draw()});roV.observe(id('vsv'));

/* the other two scripts show their own tab on every hash change; this runs after them */
function route(){on=location.hash=='#compare';root.hidden=!on;if(!on)return;others.forEach(o=>o.hidden=true);tabs.querySelectorAll('a').forEach(a=>a.hash=='#compare'?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));tabs.querySelector('[aria-current]').scrollIntoView({block:'nearest',inline:'nearest'});sub.textContent='Two distillation columns, 100 kmol/h feed each';show()}
/* called by the distillation tab: put its open condition on side A */
self.compareWith=q=>{S.A={...q};location.hash='compare';if(on)show()};
try{const o=JSON.parse(localStorage.getItem('cmpx'));if(o&&o.A&&o.B&&MIX[o.A.k]&&MIX[o.B.k])for(const k in S)if(o[k]!=null)S[k]=o[k]}catch(e){}
addEventListener('hashchange',route);route();
}
