/* 2D and 3D: draw() paints the 2D canvas, three() hands the same row to plant3d_more.js. */
/* Absorption, stripping, extraction and flash tabs. One engine (Explorer) draws all of them; each entry of UNITS says what its
   studies, numbers, picture and charts are. Data: data/ABS|STR|LLE|FL2|FL3.json, written by step3-more-separations/model/build_data.py. */
{
const root=document.getElementById('more'),Q=s=>root.querySelector(s),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const nf=(v,d=0)=>v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}),trim=(v,d=2)=>String(+(+v).toFixed(d));
const usd=v=>v>=1e6?'$'+nf(v/1e6,2)+'M':v>=1000?'$'+nf(v/1e3)+'K':'$'+nf(v),kW=v=>nf(v)+' kW',km=v=>nf(v,v<10?2:1)+' kmol/h',deg=v=>nf(v,1)+' °C',met=v=>nf(v,2)+' m';
const share=v=>{const p=v*100;return nf(p,p>99.99&&p<100?3:p>99&&p<100?2:1)+'%'};
const frac=v=>v==null?'none':v>=.01?nf(v*100,1)+'%':v>=1e-4?nf(v*100,v>=1e-3?2:3)+'%':v>=1e-6?nf(v*1e6,v>=1e-5?0:1)+' ppm':v>0?nf(v*1e9,v>=1e-8?0:1)+' ppb':'0%';
const PAL=[[24,120,190],[242,118,46],[255,210,63]],ramp=x=>{x=Math.max(0,Math.min(1,x))*2;const i=x<1?0:1,t=x-i;return PAL[i].map((v,j)=>Math.round(v+(PAL[i+1][j]-v)*t))},rgb=(x,a=1)=>`rgba(${ramp(x)},${a})`;
const still=matchMedia('(prefers-reduced-motion: reduce)');

/* ---------- what each unit is ---------- */
const COST={total:['Total cost over the years chosen',usd],run:['Running cost per year',usd],cap:['Capital cost',usd]};
const tower={H:['Column height',v=>nf(v,1)+' m',r=>r.H],D:['Column diameter',met,r=>r.D]},drum={H:['Drum height',v=>nf(v,1)+' m',r=>r.H],D:['Drum diameter',met,r=>r.D]};
const UNITS=[
{id:'absorber',grp:0,f:'ABS',n:'Absorber',d:'Water washes acetone out of air',model:'UNIFAC',feed:'100 kmol/h of air with acetone',pic:'tower',top:'Water',bot:'Gas in',third:1,rows:d=>d.rows,
 st:{water:{n:'Water flow',v:'w',s:'P',sl:'Column pressure, bar',sb:2,b:100,t:r=>nf(r.w)+' kmol/h water',l:r=>`${trim(r.w/100)} kmol of water per kmol of gas`},
  stages:{n:'Number of stages',v:'N',s:'P',sl:'Column pressure, bar',sb:2,b:6,t:r=>r.N+' stages',l:r=>`${r.tr} real trays, ${nf(r.H,1)} m tall`},
  temp:{n:'Water temperature',v:'Tw',s:'P',sl:'Column pressure, bar',sb:2,b:10,t:r=>r.Tw+' °C water',l:r=>`Liquid leaves at ${deg(r.Tl)}`},
  load:{own:1,n:'Acetone in the gas',v:'yi',s:'P',sl:'Column pressure, bar',sb:2,b:.032,t:r=>trim(r.yi*100)+'% acetone in',l:r=>'Same water flow for every slide'}},
 l2:r=>`${share(r.rec)} of the acetone recovered`,flag:r=>[share(r.rec)+' recovered',0],
 met:{rec:['Acetone recovered',share,r=>r.rec],yo:['Acetone left in the gas',frac,r=>r.yo],xo:['Acetone in the water leaving',frac,r=>r.xo],...tower},
 side:[['Acetone recovered',share,r=>r.rec]],what:'recovery',
 lab:r=>({tl:['Water in',km(r.w),deg(r.Tw)],bl:['Gas in',km(100),frac(r.yi)+' acetone'],tr:['Clean gas '+frac(r.yo),'acetone left',km(r.Gn)+', '+deg(r.Tg)],br:['Water out '+frac(r.xo),'acetone, '+km(r.Ln),deg(r.Tl)]}),
 dims:r=>`${nf(r.H,1)} m tall, ${met(r.D)} wide, ${r.tr} real trays`,c1:yx,c2:prof,pk:['Composition','Temperature','Flows'],
 tab:[['Water kmol/h',r=>nf(r.w)],['Stages',r=>r.N],['Pressure bar',r=>r.P],['Recovered',r=>share(r.rec)],['Gas out',r=>frac(r.yo)],['Water out',r=>frac(r.xo)],['Height m',r=>nf(r.H,1)],['Diameter m',r=>nf(r.D,2)]]},
{id:'stripper',grp:0,f:'STR',n:'Steam stripper',d:'Steam drives the acetone back out of the water',model:'UNIFAC',feed:'The absorber\'s water, 101.9 kmol/h with 2.6% acetone',pic:'tower',third:1,rows:d=>d.rows.filter(r=>r.st!='lab'),
 st:{steam:{n:'Steam flow',v:'S',s:'P',sl:'Column pressure, bar',sb:1,b:7.8,t:r=>trim(r.S)+' kmol/h steam',l:r=>'Saturated steam, 85 °C feed'},
  stages:{n:'Number of stages',v:'N',s:'S',sl:'Steam flow, kmol/h',sb:7.8,b:6,t:r=>r.N+' stages',l:r=>`${r.tr} real trays, ${nf(r.H,1)} m tall`},
  feedT:{n:'Feed temperature',v:'Tf',s:'S',sl:'Steam flow, kmol/h',sb:7.8,b:85,t:r=>r.Tf+' °C feed',l:r=>'A colder feed condenses more steam'},
  quality:{n:'Steam condition',v:'i',s:'P',sl:'Column pressure, bar (this study has one)',sb:1,b:4,t:r=>r.q[0]=='V'?(r.q=='V1'?'Saturated steam':trim(r.vs*100,0)+'% vapor steam'):r.vs==0?nf(r.Ts)+' °C water':nf(r.Ts)+' °C steam',l:r=>'15 kmol/h on every slide'}},
 l2:r=>`${frac(r.xo)} acetone left in the water`,flag:r=>r.xo<1e-4?['Meets the target',0]:['Misses the target',1],good:r=>r.xo<1e-4,goal:'the target of 100 ppm acetone in the water',miss:'misses target',
 bad:'The steam condenses in the colder liquid before it can strip, so Aspen has no working column here.',
 met:{xo:['Acetone left in the water',frac,r=>r.xo],rec:['Acetone removed',share,r=>r.rec],yo:['Acetone in the overhead vapor',frac,r=>r.yo],Qs:['Heat in the stripping steam',kW,r=>r.Qs],...tower},
 side:[['Acetone left in the water',frac,r=>r.xo]],
 lab:r=>({tl:['Feed','101.9 kmol/h, 2.6% acetone',deg(r.Tf)],bl:[r.vs==0?'Hot water':'Steam',km(r.S),deg(r.Ts)],tr:['Overhead '+frac(r.yo),'acetone, '+km(r.Gn),deg(r.Tg)],br:['Water out '+frac(r.xo),'acetone, '+km(r.Ln),deg(r.Tl)]}),
 dims:r=>`${nf(r.H,1)} m tall, ${met(r.D)} wide, ${r.tr} real trays`,c1:yx,c2:prof,pk:['Composition','Temperature','Flows'],
 tab:[['Steam kmol/h',r=>trim(r.S)],['Stages',r=>r.N],['Pressure bar',r=>r.P],['Feed °C',r=>r.Tf],['Acetone in water',r=>frac(r.xo)],['Overhead',r=>frac(r.yo)],['Height m',r=>nf(r.H,1)],['Diameter m',r=>nf(r.D,2)]]},
{id:'extraction-column',grp:1,f:'LLE',n:'Countercurrent column',d:'Solvent rises against the water, stage by stage',model:'UNIQUAC (UNIQ-RK)',feed:'100 kmol/h of water with acetone',pic:'extract',third:1,rows:d=>d.rows.filter(r=>r.N>0),
 st:{solvent:{n:'Solvent flow',v:'S',s:'N',sl:'Stages (1 is a single decanter)',sb:3,b:100,t:r=>nf(r.S)+' kmol/h solvent',l:r=>`${trim(r.S/100)} kmol per kmol of feed`},
  stages:{n:'Number of stages',v:'N',s:'S',sl:'Solvent flow, kmol/h',sb:100,b:3,t:r=>r.N==1?'1 stage':r.N+' stages',l:r=>r.N==1?'A single decanter':'Feed at the top, solvent at the bottom'},
  temp:{n:'Temperature',v:'T',s:'N',sl:'Stages (1 is a single decanter)',sb:3,b:19.85,t:r=>nf(r.T)+' °C',l:r=>'Feed and solvent both enter at this temperature'},
  load:{own:1,n:'Acetone in the feed',v:'z',s:'N',sl:'Stages (1 is a single decanter)',sb:3,b:.1,t:r=>trim(r.z*100,1)+'% acetone in',l:r=>'100 kmol/h of solvent on every slide'}},...lleBase()},
{id:'crossflow',grp:1,f:'LLE',n:'Crossflow decanters',d:'Fresh solvent in every tank',model:'UNIQUAC (UNIQ-RK)',feed:'100 kmol/h of water with acetone',pic:'cross',third:1,rows:d=>d.rows.filter(r=>r.N<0||(r.st=='solvent')),
 st:{cross:{n:'Total solvent, split evenly',v:'S',s:'N',neg:1,sl:'Decanters in series',sb:-2,b:100,t:r=>nf(r.S)+' kmol/h solvent',l:r=>`${nf(r.S/-r.N,1)} kmol/h into each tank`}},...lleBase(1)},
{id:'flash',grp:2,f:'FL2',n:'Butane / hexane',d:'One vapor, one liquid',model:'Peng-Robinson',feed:'100 kmol/h of boiling liquid, at 1 atm unless the study sets its pressure',pic:'drum',rows:d=>d.rows,
 st:{vf:{own:1,n:'Share of the feed vaporized',v:'vf',s:'P',sl:'Drum pressure, atm',sb:.8,b:.4,t:r=>trim(r.vf*100,0)+'% vaporized',l:r=>`Drum at ${deg(r.T)}`},
  comp:{own:1,n:'Butane in the feed',v:'z',s:'P',sl:'Drum pressure, atm',sb:.8,b:.45,t:r=>trim(r.z*100,0)+'% butane in',l:r=>`40% vaporized, drum at ${deg(r.T)}`},
  letdown:{own:1,n:'Pressure drop, no heat added',v:'Pd',desc:1,s:'P',sl:'Feed pressure, atm (boiling liquid)',sb:10,b:3,t:r=>`Down to ${trim(r.Pd)} atm`,l:r=>`${trim(r.vf*100,0)}% flashes, cooling to ${deg(r.T)}`}},
 l2:r=>`Vapor is ${share(r.y)} butane`,flag:r=>[trim(r.vf*100,0)+'% vaporized',0],
 met:{y:['Butane in the vapor',share,r=>r.y],x:['Butane left in the liquid',share,r=>r.x],rec:['Butane recovered in the vapor',share,r=>r.rec],T:['Drum temperature',deg,r=>r.T],Q:['Heat added',kW,r=>r.Q],...drum},
 side:[['Butane in the vapor',share,r=>r.y],['Butane recovered',share,r=>r.rec]],
 lab:r=>({l:['Feed','100 kmol/h',trim(r.z*100,0)+'% butane, '+deg(r.Tf)],q:r.st=='letdown'?['No heat','valve only']:[kW(Math.abs(r.Q)),r.Q>=0?'heat in':'heat out'],tr:['Vapor '+share(r.y),'butane, '+km(r.V),deg(r.T)+', '+trim(r.Pd)+' atm'],br:['Liquid '+share(1-r.x),'hexane, '+km(r.L),deg(r.T)]}),
 dims:r=>`${nf(r.H,1)} m tall, ${met(r.D)} wide`,c1:txy,c2:trend,
 tab:[['Pressure atm',r=>trim(r.Pd)],['Drum °C',r=>nf(r.T,1)],['Vaporized',r=>share(r.vf)],['Vapor butane',r=>share(r.y)],['Liquid butane',r=>share(r.x)],['Heat kW',r=>nf(r.Q)],['Height m',r=>nf(r.H,1)],['Diameter m',r=>nf(r.D,2)]]},
{id:'three-phase-flash',grp:2,f:'FL3',n:'Benzene / water',d:'One vapor, two liquids',model:'NRTL',feed:'100 kmol/h, boiling at 5 atm',pic:'drum3',rows:d=>d.rows,
 st:{vf:{own:1,n:'Share of the feed vaporized',v:'vf',s:'T',sl:'Drum temperature, °C',sb:120,b:.4,t:r=>trim(r.vf*100,0)+'% vaporized',l:r=>`Drum at ${nf(r.P,2)} bar`},
  comp:{own:1,n:'Benzene in the feed',v:'z',s:'T',sl:'Drum temperature, °C',sb:120,b:.55,t:r=>trim(r.z*100,0)+'% benzene in',l:r=>`40% vaporized, drum at ${nf(r.P,2)} bar`}},
 l2:r=>r.O>1e-3&&r.W>1e-3?'Benzene layer over a water layer':r.O>1e-3?'Only a benzene layer is left':'Only a water layer is left',flag:r=>r.O>1e-3&&r.W>1e-3?['Two liquid layers',0]:['One liquid layer',1],
 met:{P:['Drum pressure',v=>nf(v,2)+' bar',r=>r.P],y:['Benzene in the vapor',share,r=>r.y],O:['Benzene layer',km,r=>r.O],W:['Water layer',km,r=>r.W],Q:['Heat added',kW,r=>r.Q],...drum},
 side:[['Benzene in the vapor',share,r=>r.y],['Drum pressure',v=>nf(v,2)+' bar',r=>r.P]],
 lab:r=>({l:['Feed','100 kmol/h',trim(r.z*100,0)+'% benzene, '+deg(r.Tf)],q:[kW(Math.abs(r.Q)),r.Q>=0?'heat in':'heat out'],tr:['Vapor '+share(r.y),'benzene, '+km(r.V),nf(r.T)+' °C, '+nf(r.P,2)+' bar'],mr:r.O>1e-3?['Benzene layer '+share(r.xo),km(r.O)]:['No benzene layer'],br:r.W>1e-3?['Water layer '+frac(1-r.xw),km(r.W)]:['No water layer']}),
 dims:r=>`${nf(r.H,1)} m tall, ${met(r.D)} wide`,c1:split,c2:trend,
 tab:[['Drum °C',r=>nf(r.T)],['Pressure bar',r=>nf(r.P,2)],['Vapor kmol/h',r=>nf(r.V,1)],['Benzene layer',r=>nf(r.O,1)],['Water layer',r=>nf(r.W,1)],['Vapor benzene',r=>share(r.y)],['Heat kW',r=>nf(r.Q)],['Height m',r=>nf(r.H,1)]]}];
function lleBase(x){return {l2:r=>`${share(r.rec)} of the acetone extracted`,flag:r=>[share(r.rec)+' extracted',0],
 met:{rec:['Acetone extracted',share,r=>r.rec],xr:['Acetone left in the water',frac,r=>r.xr],xe:['Acetone in the extract',frac,r=>r.xe],Qr:['Solvent recovery reboiler',kW,r=>r.Qr],H:[x?'Tank height':'Extractor height',v=>nf(v,1)+' m',r=>r.H],D:[x?'Tank diameter':'Extractor diameter',met,r=>r.D]},
 side:[['Acetone extracted',share,r=>r.rec],['Recovery reboiler',kW,r=>r.Qr]],
 lab:r=>({tl:['Feed','100 kmol/h, '+trim(r.z*100,1)+'% acetone',nf(r.T)+' °C'],bl:['Solvent',km(r.S)+(r.N<0?' in total':''),'3-methylhexane'],tr:['Extract '+frac(r.xe),'acetone, '+km(r.En),'to solvent recovery'],br:['Water out '+frac(r.xr),'acetone, '+km(r.Rn),'']}),
 dims:r=>r.N>1?`Extractor ${nf(r.H,1)} m tall, ${met(r.D)} wide. Solvent recovery column ${nf(r.Hc,1)} m tall.`:`${r.N<0?-r.N+' tanks, each':'Tank'} ${nf(r.H,1)} m by ${met(r.D)}. Solvent recovery column ${nf(r.Hc,1)} m tall.`,c1:ternary,c2:x?versus:lleProf,
 tab:[['Solvent kmol/h',r=>nf(r.S)],['Stages',r=>Math.abs(r.N)],['Feed °C',r=>nf(r.T)],['Extracted',r=>share(r.rec)],['Left in water',r=>frac(r.xr)],['Extract',r=>frac(r.xe)],['Recovery reflux',r=>nf(r.RR,1)],['Recovery kW',r=>nf(r.Qr)]]}}
const TABS=[['Absorption and stripping','Aspen Plus V15 results for acetone, water and air'],['Liquid-liquid extraction','Aspen Plus V15 results for a 100 kmol/h feed'],['Flash','Aspen Plus V15 results for a 100 kmol/h feed']];

/* ---------- page skeleton: same parts and look as the distillation tab ---------- */
root.innerHTML=`<section class="x-bench"><nav class="x-menu" aria-label="Units"><h2>Unit</h2><div class="x-mix"></div></nav>
 <div class="x-stage"><div class="x-cap"><div><h2 class="x-mname"></h2><p class="x-mdesc"></p></div><span class="x-flag" role="status"></span></div>
  <div class="seg x-vs" role="group" aria-label="View"><button data-v="0" aria-pressed="true">2D view</button><button data-v="1" aria-pressed="false">3D plant</button></div>
  <div class="x-cv"><canvas class="x-col" role="img"></canvas>${['tl','bl','l','q','tr','mr','br'].map(k=>`<div class="lab x-l-${k}"></div>`).join('')}<div class="lab x-dims"></div><div class="x-none" hidden></div><div class="x-c3" hidden><div class="x-msg3"></div><div class="x-zm"><button data-z="1.25" aria-label="Zoom in">+</button><button data-z="0.8" aria-label="Zoom out">&minus;</button></div></div></div>
  <div class="x-p3" hidden><div class="x-cams" role="group" aria-label="Camera"></div><dl class="x-d3"></dl><p class="x-n3"></p></div>
  <div class="x-insp"><label for="x-st">Inspect stage</label><input type="range" id="x-st" min="1" value="1"><output for="x-st" class="x-sto"></output></div>
  <div class="x-key"><span class="x-kh"></span><i></i><span class="x-kl"></span></div></div>
 <div class="x-side"><h2>Conditions</h2><label class="fld" for="x-mode">What changes from slide to slide<select id="x-mode"></select></label>
  <div class="fld x-pf"><span id="x-pl"></span><div class="seg x-ps" role="group" aria-labelledby="x-pl"></div></div>
  <div class="x-deck" tabindex="0" role="group" aria-label="Condition slides. Use left and right arrow keys."></div>
  <div class="x-nav"><button class="x-prev" aria-label="Previous condition"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M13 3 6 10l7 7"/></svg></button><button class="x-play"><span class="x-pt">Play</span> <span class="x-pos"></span></button><button class="x-next" aria-label="Next condition"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m7 3 7 7-7 7"/></svg></button></div>
  <div class="x-money"><dl class="x-dl"></dl><button class="btn x-pin">Pin this condition to compare</button></div></div></section>
<section class="band"><h2 class="x-find">Loading the Aspen results</h2><div class="x-ctl"><label for="x-met">Compare slides by<select id="x-met"></select></label>
 <label for="x-yr"><span>Years of operation: <output class="x-yro"></output></span><input type="range" id="x-yr" min="1" max="20"></label>
 <label for="x-sp"><span>Steam price: <output class="x-spo"></output></span><input type="range" id="x-sp" min="50" max="300" step="10"></label>
 <label for="x-ac" class="x-acl"><span>Value of lost acetone: <output class="x-aco"></output></span><input type="range" id="x-ac" min="0" max="3" step="0.1"></label></div>
 <div class="leg x-bleg"></div><div class="x-bars"></div><p class="src x-bsrc"></p><details><summary>Show these conditions as a table</summary><div class="scroll"><table class="x-tab"></table></div></details></section>
<section class="band two"><div class="ch"><h2 class="x-t1"></h2><div class="leg x-g1" style="margin-top:12px"></div><svg class="x-c1" role="img"></svg><p class="src x-s1"></p></div>
 <div class="ch"><h2 class="x-t2"></h2><div class="seg sm x-pk" role="group" aria-label="Profile shown"></div><div class="leg x-g2" style="margin-top:12px"></div><svg class="x-c2" role="img"></svg><p class="src x-s2"></p></div></section>
<section class="band x-notes"><h2>Where the numbers come from</h2><ul></ul></section>`;

/* ---------- state ---------- */
let S={u:0,per:{},yr:10,sp:100,ac:1,pk:0,pin:null,v:0},data={},rows=[],cur=null,hs=null,shown=false,playing=0,ready=false,box=null;
const U=()=>UNITS[S.u],P=()=>S.per[U().id]||(S.per[U().id]={}),ST=()=>U().st[P().st];
const el=c=>Q('.x-'+c),id=i=>document.getElementById('x-'+i);
const price=(k,v)=>k=='s'?v*S.sp/100:k=='l'?v*S.ac:v,run=r=>r.it.reduce((a,[,v,k])=>a+price(k,v),0),total=r=>r.cap+S.yr*run(r);
const M=k=>COST[k]||U().met[k],val=(r,k)=>k=='total'?total(r):k=='run'?run(r):k=='cap'?r.cap:U().met[k][2](r);
function save(){try{localStorage.setItem('sepx',JSON.stringify({...S,pin:null}))}catch(e){}}
async function get(f){if(!data[f]){const r=await fetch('data/'+f+'.json');if(!r.ok)throw Error(f);const d=await r.json(),n={};d.rows.forEach(r=>{if(r.st=='quality')r.i=n.q=(n.q??-1)+1});data[f]=d}return data[f]}
async function pick(i){
 stop();ready=false;S.u=i;S.pin=null;const u=U(),want=i;el('mix').innerHTML=UNITS.map((m,j)=>m.grp==u.grp?`<button data-i="${j}" aria-pressed="${j==i}"><b>${m.n}</b><span>${m.d}</span></button>`:'').join('');
 el('mname').textContent=u.n;el('mdesc').textContent='Loading the Aspen results';
 try{await get(u.f)}catch(e){el('find').textContent='The results for this unit did not load. Reload the page to try again.';return}
 if(S.u!==want)return;
 el('mdesc').textContent=`${u.d}. ${u.model}. Feed: ${u.feed[0].toLowerCase()+u.feed.slice(1)}.`;
 id('mode').innerHTML=Object.entries(u.st).map(([k,s])=>`<option value="${k}">${s.n}</option>`).join('');
 if(!u.st[P().st])Object.assign(P(),{st:Object.keys(u.st)[0],s:null,i:null});
 id('met').innerHTML=Object.entries({...COST,...u.met}).map(([k,v])=>`<option value="${k}">${v[0]}</option>`).join('');if(!M(P().met))P().met='total';id('met').value=P().met;
 el('acl').hidden=!u.third;el('ctl').classList.toggle('four',!!u.third);el('insp').hidden=u.pic!='tower'&&u.pic!='extract';
 const water=u.f=='FL3';el('kh').textContent=u.f=='FL2'?'All hexane':water?'All water':'No acetone';el('kl').textContent=u.f=='FL2'?'All butane':water?'All benzene':'Most acetone here';
 el('notes').querySelector('ul').innerHTML=NOTES[u.f].concat(NOTES.all).map(([a,b])=>`<li><b>${a}</b> ${b}</li>`).join('');
 ready=true;study()}
function study(){
 const u=U(),s=ST(),all=u.rows(data[u.f]).filter(r=>r.st==P().st),ss=[...new Set(all.map(r=>r[s.s]))].sort((a,b)=>s.neg?b-a:a-b);if(!ss.includes(P().s))P().s=ss.includes(s.sb)?s.sb:ss[0];
 rows=all.filter(r=>r[s.s]==P().s).sort((a,b)=>(a[s.v]-b[s.v])*(s.desc?-1:1));
 if(P().i==null||!rows[P().i]){let b=0;rows.forEach((r,j)=>{if(Math.abs(r[s.v]-s.b)<Math.abs(rows[b][s.v]-s.b))b=j});P().i=b}
 id('mode').value=P().st;document.getElementById('x-pl').textContent=s.sl;el('ps').innerHTML=ss.map(p=>`<button data-p="${p}" aria-pressed="${p==P().s}">${trim(Math.abs(p))}</button>`).join('');
 deck();go(P().i,true)}
function change(r,q){if(!q)return 'First slide. Step forward to see what changes.';if(r.bad||q.bad)return '';
 const pc=(a,b)=>{if(!b)return a?'no longer zero':'still zero';const d=(a/b-1)*100;return Math.abs(d)<.5?'about the same':(d>0?'up ':'down ')+nf(Math.abs(d))+'%'},[n,f,g]=U().side[0];
 return `Since the last slide: ${n.toLowerCase()} ${f(g(q))} to ${f(g(r))}, capital ${pc(r.cap,q.cap)}, running cost ${pc(run(r),run(q))}.`}
function deck(){const s=ST(),u=U();el('deck').innerHTML=rows.map((r,i)=>`<div class="sl x-sl"><h3>${s.t(r)}</h3><p>${r.bad?'No working column':u.l2(r)}<br>${s.l(r)}</p><p class="d">${r.bad?'Nothing is estimated in its place.':change(r,rows[i-1])}</p></div>`).join('')}
let lock=0,tw=1,from=null;
function go(i,jump){P().i=Math.max(0,Math.min(rows.length-1,i));from=cur&&!cur.bad&&cur!==rows[P().i]?cur:null;cur=rows[P().i];hs=null;tw=from&&!still.matches?0:1;
 const d=el('deck'),x=P().i*d.clientWidth;if(Math.abs(d.scrollLeft-x)>2){lock=performance.now()+(jump?150:700);d.scrollTo({left:x,behavior:jump||still.matches?'instant':'smooth'})}
 el('prev').disabled=P().i==0;el('next').disabled=P().i==rows.length-1;el('pos').textContent=`${P().i+1} of ${rows.length}`;
 const n=cur.prof?cur.prof.x.length:0;id('st').max=Math.max(1,n);id('st').value=1;id('st').disabled=!n||!!cur.bad;show();save()}
function show(){const f=cur.bad?['No result',1]:U().flag(cur);el('flag').textContent=f[0];el('flag').classList.toggle('bad',!!f[1]);money();compare();charts();inspect();draw(0);if(S.v)three()}
function money(){const r=cur,p=S.pin;el('pin').disabled=!!r.bad&&!p;if(r.bad){el('dl').innerHTML='<div><dt>No sizes or costs without a working column</dt></div>';return}
 const L=[['Capital',usd,r=>r.cap],['Running cost per year',usd,run],[`Total over ${S.yr} year${S.yr>1?'s':''}`,usd,total],...U().side];
 el('dl').innerHTML=L.map(([n,f,g])=>`<div><dt>${n}</dt><dd>${f(g(r))}${p?`<small>pinned ${f(g(p.r))}</small>`:''}</dd></div>`).join('');el('pin').textContent=p?'Clear pinned: '+p.n:'Pin this condition to compare'}
function compare(){
 const u=U(),k=P().met,own=ST().own,ok=rows.filter(r=>!r.bad),good=own?[]:ok.filter(u.good||(()=>1)),best=good.length?good.reduce((a,b)=>total(b)<total(a)?b:a):null,mx=Math.max(...ok.map(r=>Math.abs(val(r,k))),1e-12),f=M(k)[1],s=ST();
 const sel=s.sl.split(/,| \(/)[0].toLowerCase();
 el('find').textContent=own?`${s.t(cur)}: ${usd(total(cur))} over ${S.yr} year${S.yr>1?'s':''}`:best?`Over ${S.yr} year${S.yr>1?'s':''}, ${s.t(best)} costs least: ${usd(total(best))}`:`No condition here meets ${u.goal}`;
 el('bleg').innerHTML=k=='total'?'<span><i style="background:var(--cap)"></i>Capital</span><span><i style="background:var(--util)"></i>Running cost</span>':'';
 el('bars').innerHTML=rows.map((r,i)=>{const lab=s.t(r);if(r.bad)return `<button data-i="${i}" aria-pressed="${i==P().i}"><span>${lab}</span><span class="sub">No working column</span></button>`;
  const v=val(r,k),W=q=>`max(2px,calc((100% - var(--lab,190px))*${(Math.abs(q)/mx).toFixed(4)}))`,n=[r==best?'lowest cost':'',u.good&&!u.good(r)?u.miss:''].filter(Boolean).join(', ');
  const seg=k=='total'?`<i style="width:${W(r.cap)};background:var(--cap)"></i>${v-r.cap>.5?`<i class="e" style="width:${W(v-r.cap)};background:var(--util)"></i>`:''}`:`<i class="e" style="width:${W(v)};background:var(--${k=='run'?'util':'cap'})"></i>`;
  return `<button data-i="${i}" aria-pressed="${i==P().i}"><span>${lab}${n?`<small>${n}</small>`:''}</span><span class="t">${seg}<span>${f(v)}${n?` <em>${n}</em>`:''}</span></span></button>`}).join('');
 el('yro').textContent=S.yr;el('spo').textContent=S.sp+'% of base';el('aco').textContent='$'+nf(S.ac,2)+' per kg';
 const it=cur.bad?[]:cur.it.map(([n,v,q])=>[n,price(q,v)]).filter(q=>q[1]>=1).sort((a,b)=>b[1]-a[1]);
 el('bsrc').textContent=/total|run|cap/.test(k)?(it.length?`Running cost at ${s.t(cur)}, per year: ${it.map(([n,v])=>n.toLowerCase()+' '+usd(v)).join(', ')}.`:cur.bad?'':'Nothing to buy each year at this condition: the pressure drop does the work.'):/^[HD]$/.test(k)?'Sizes: correlations applied to Aspen flows.':'Source: Aspen Plus V15.';
 if(own)el('bsrc').textContent+=' These slides make different amounts or purities of product, so the lowest cost is not automatically the best choice.';
 el('tab').innerHTML='<thead><tr>'+['Condition',...u.tab.map(t=>t[0]),'Capital','Running / yr'].map(h=>`<th>${h}</th>`).join('')+'</tr></thead><tbody>'+rows.map(r=>`<tr><td>${s.t(r)}</td>`+(r.bad?'<td>no result</td>'+'<td></td>'.repeat(u.tab.length+1):[...u.tab.map(t=>t[1](r)),usd(r.cap),usd(run(r))].map(c=>`<td>${c}</td>`).join(''))+'</tr>').join('')+'</tbody>'}

/* ---------- charts ---------- */
const C=['var(--cap)','var(--util)','var(--hot)','var(--soft)'];
const ticks=(a,b,n=5)=>{if(!(b>a))return[a];const s=(b-a)/n,m=10**Math.floor(Math.log10(s)),q=[1,2,2.5,5,10].find(v=>v*m>=s*.999)*m,o=[];for(let t=Math.ceil(a/q-1e-9)*q;t<=b+q*1e-6;t+=q)o.push(+t.toPrecision(8));return o};
const tick=v=>{const a=Math.abs(v);return a==0?'0':a>=1000?nf(v):String(+v.toPrecision(3))};
/* series: {n, c, pts [[x,y]], dots, dash, line}. o: xl, yl, log (y), flip (y grows downward), xr, yr, marks, vline */
function plot(svg,se,o={}){const W=svg.clientWidth,H=svg.clientHeight,l=o.log?64:54,t=14,R=W-16,B=H-46;svg.setAttribute('viewBox',`0 0 ${W} ${H}`);const p=se.flatMap(s=>s.pts).filter(q=>q[1]!=null&&(!o.log||q[1]>0));
 if(!p.length){svg.innerHTML=`<text x="${W/2}" y="${H/2}" text-anchor="middle">No result for this condition</text>`;return}
 const xr=o.xr||[Math.min(...p.map(q=>q[0])),Math.max(...p.map(q=>q[0]))],yv=p.map(q=>q[1]);let yr=o.yr||(o.log?[10**Math.floor(Math.log10(Math.min(...yv))),10**Math.ceil(Math.log10(Math.max(...yv))-1e-9)]:[Math.min(0,...yv),Math.max(...yv)*1.04]);if(yr[0]==yr[1])yr=[yr[0]-1,yr[1]+1];
 const X=v=>l+(v-xr[0])/(xr[1]-xr[0]||1)*(R-l),lg=Math.log10,Y=v=>{const f=o.log?(lg(v)-lg(yr[0]))/(lg(yr[1])-lg(yr[0])):(v-yr[0])/(yr[1]-yr[0]);return o.flip?t+f*(B-t):B-f*(B-t)};let s='';
 for(const v of o.xt||ticks(xr[0],xr[1],W<420?4:6))s+=`<path d="M${X(v)} ${t}V${B}" stroke="var(--hair)"/><text x="${X(v)}" y="${B+18}" text-anchor="middle">${o.xf?o.xf(v):tick(v)}</text>`;
 let yt=o.yt||(o.log?Array.from({length:Math.round(lg(yr[1])-lg(yr[0]))+1},(_,i)=>yr[0]*10**i):ticks(yr[0],yr[1],6));if(o.log&&yt.length>7){const k=Math.ceil(yt.length/6);yt=yt.filter((_,i)=>i%k==0)}
 for(const v of yt)s+=`<path d="M${l} ${Y(v)}H${R}" stroke="var(--hair)"/><text x="${l-8}" y="${Y(v)+4}" text-anchor="end">${o.yf?o.yf(v):tick(v)}</text>`;
 s+=`<text x="${(l+R)/2}" y="${B+38}" text-anchor="middle">${o.xl||''}</text><text transform="translate(13 ${(t+B)/2}) rotate(-90)" text-anchor="middle">${o.yl||''}</text>`;
 if(o.vline!=null)s+=`<path d="M${X(o.vline)} ${t}V${B}" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="5 4"/>`;
 for(const q of se){const g=q.pts.filter(z=>z[1]!=null&&(!o.log||z[1]>0)).map(z=>[X(z[0]),Y(z[1])]);if(q.line!==0&&g.length>1)s+=`<path d="M${g.map(z=>z.join(' ')).join('L')}" fill="none" stroke="${q.c}" stroke-width="${q.w||2}" stroke-linejoin="round"${q.dash?' stroke-dasharray="6 4"':''}/>`;if(q.dots)s+=g.map(z=>`<circle cx="${z[0]}" cy="${z[1]}" r="${q.dots}" fill="${q.c}" stroke="var(--bg)" stroke-width="1.5"/>`).join('')}
 for(const [x,y,n,c,dx=9,dy=-9,a='start'] of o.marks||[])if(y!=null)s+=`<circle cx="${X(x)}" cy="${Y(y)}" r="6" fill="${c||'var(--ink)'}" stroke="var(--bg)" stroke-width="2"/>${n?`<text class="b" x="${X(x)+dx}" y="${Y(y)+dy}" text-anchor="${a}">${n}</text>`:''}`;
 svg.innerHTML=s}
const legend=(e,q)=>e.innerHTML=q.map(([n,c,sq])=>`<span><i${sq?'':' class="ln"'} style="background:${c}"></i>${n}</span>`).join('');
function charts(){if(!shown||!cur)return;const u=U(),a=el('c1'),b=el('c2');if(!a.clientWidth)return;el('pk').hidden=!u.pk;if(u.pk)el('pk').innerHTML=u.pk.map((p,i)=>`<button data-i="${i}" aria-pressed="${i==S.pk}">${p}</button>`).join('');
 const none=(s,n)=>{s.setAttribute('viewBox',`0 0 ${s.clientWidth} ${s.clientHeight}`);s.innerHTML=`<text x="${s.clientWidth/2}" y="${s.clientHeight/2}" text-anchor="middle">No working column at this condition</text>`;el('g'+n).innerHTML='';el('s'+n).textContent=''};
 const go1=(f,s,n)=>{const r=f(s,cur,n);el('t'+n).textContent=r.t;el('s'+n).textContent=r.s||'';legend(el('g'+n),r.l||[]);s.setAttribute('aria-label',r.t)};
 if(cur.bad&&u.f=='STR'){none(a,1);none(b,2);el('t1').textContent='Operating line and equilibrium';el('t2').textContent='Inside the column';return}
 go1(u.c1,a,1);go1(u.c2,b,2)}
function yx(svg,r){const p=r.prof,n=p.x.length,abs=U().f=='ABS',x0=abs?0:.02642,yN=abs?r.yi:0,op=[[x0,p.y[0]]];for(let i=0;i<n;i++)op.push([p.x[i],i<n-1?p.y[i+1]:yN]);const eq=p.x.map((x,i)=>[x,p.y[i]]).sort((a,b)=>a[0]-b[0]),st=[[x0,p.y[0]]];for(let i=0;i<n;i++){st.push([p.x[i],p.y[i]]);st.push([p.x[i],i<n-1?p.y[i+1]:yN])}
 plot(svg,[{pts:[[0,0],...eq],c:C[0]},{pts:op,c:C[3]},{pts:st,c:C[1],w:1.75}],{xl:'Acetone in liquid, mole fraction',yl:'Acetone in '+(abs?'gas':'vapor')+', mole fraction',marks:hs?[[p.x[hs-1],p.y[hs-1],'Stage '+hs,C[2]]]:[]});
 return{t:'Operating line and equilibrium',l:[['Equilibrium',C[0]],['Operating line',C[3]],['Stages',C[1]]],s:abs?'The gas has more acetone than equilibrium allows, so the operating line sits above the curve and acetone moves into the water. Each stage warms or cools a little, so the curve follows the stages.':'Here the operating line sits below the curve, so acetone moves out of the water into the vapor. Equilibrium is taken from the stages Aspen solved.'}}
function prof(svg,r){const p=r.prof,n=p.x.length,at=v=>v.map((q,i)=>[q,i+1]),k=S.pk,se=[[{pts:at(p.x),c:C[0],dots:4},{pts:at(p.y),c:C[1],dots:4}],[{pts:at(p.T),c:C[0],dots:4}],[{pts:at(p.L),c:C[0],dots:4},{pts:at(p.V),c:C[1],dots:4}]][k],v=se.flatMap(s=>s.pts.map(q=>q[0])),lo=k==1?Math.min(...v)-1:0,hi=Math.max(...v)*(k==1?1:1.04)+(k==1?1:0);
 plot(svg,se,{flip:1,xr:[lo,hi],yr:[1,n],yt:Array.from({length:n},(_,i)=>i+1).filter(i=>n<9||i%2),xl:['Acetone, mole fraction','Temperature, °C','Flow, kmol/h'][k],yl:'Stage, top to bottom',marks:hs?se.map(s=>[s.pts[hs-1][0],hs,'',s.c]):[]});
 return{t:'Inside the column',l:[[['In liquid',C[0]],['In vapor',C[1]]],[['Temperature',C[0]]],[['Liquid down',C[0]],['Gas up',C[1]]]][k],s:'Every stage is from Aspen Plus V15.'}}
function lleProf(svg,r){if(!r.prof){trendOf(svg,'xr','Acetone left in the water',true);return{t:'Acetone left in the water',s:'A single decanter has no stages to plot, so this shows every slide of this study instead.'}}
 const p=r.prof,n=p.x.length;plot(svg,[{pts:p.x.map((q,i)=>[i+1,q]),c:C[0]},{pts:p.y.map((q,i)=>[i+1,q]),c:C[1]},{pts:p.pr.map(i=>[i,p.x[i-1]]),c:C[0],dots:4,line:0},{pts:p.pr.map(i=>[i,p.y[i-1]]),c:C[1],dots:4,line:0}],{log:1,xt:Array.from({length:n},(_,i)=>i+1),xl:'Stage, top to bottom',yl:'Acetone, mole fraction (log)',marks:hs?[[hs,p.x[hs-1],'',C[0]],[hs,p.y[hs-1],'',C[1]]]:[]});
 return{t:'Inside the extractor',l:[['In water',C[0]],['In solvent',C[1]]],s:'Every stage cuts the acetone by about the same factor, so the lines are nearly straight on a log scale. '+(p.pr.length<n?'Dots are stages Aspen printed. The line between them is interpolated.':'Every stage is from Aspen Plus V15.')}}
function trendOf(svg,k,yl,log){const s=ST();plot(svg,[{pts:rows.map(r=>[r[s.v],r[k]]),c:C[0],dots:3.5}],{log,xl:s.n,yl,vline:cur[s.v]})}
function versus(svg,r){const all=data.LLE.rows,k=-r.N,g=(f,c,d)=>({pts:all.filter(f).map(q=>[q.S,q.xr]).sort((a,b)=>a[0]-b[0]),c,dash:d,dots:3}),cc=[2,3].includes(k);
 plot(svg,[g(q=>q.st=='cross'&&q.N==r.N,C[1]),...(cc?[g(q=>q.st=='solvent'&&q.N==k,C[0])]:[]),g(q=>q.st=='solvent'&&q.N==1,C[3],1)],{log:1,xl:'Total solvent, kmol/h',yl:'Acetone left in the water, mole fraction (log)',vline:r.S});
 const m=cc&&all.find(q=>q.st=='solvent'&&q.N==k&&q.S==r.S);return{t:'Crossflow against countercurrent',l:[[k+' crossflow tanks',C[1]],...(cc?[[k+'-stage column',C[0]]]:[]),['One tank',C[3]]],s:m?`With the same ${nf(r.S)} kmol/h of solvent, ${k} crossflow tanks extract ${share(r.rec)} and a ${k}-stage countercurrent column extracts ${share(m.rec)}.`:'Pick 2 or 3 tanks to see the matching countercurrent column.'}}
function ternary(svg,r){const W=svg.clientWidth,H=svg.clientHeight;svg.setAttribute('viewBox',`0 0 ${W} ${H}`);const top=24,a=Math.min(W-90,(H-top-44)/.866),x0=(W-a)/2,yb=top+a*.866,T=data.LLE.tie.reduce((p,q)=>Math.abs(q.T-r.T)<Math.abs(p.T-r.T)?q:p),pt=([A,w,s])=>[x0+(s+A/2)*a,yb-A*.866*a],P2=q=>pt(q).map(v=>v.toFixed(1)).join(' ');let s='';
 for(const v of [.2,.4,.6,.8])s+=`<path d="M${P2([v,1-v,0])}L${P2([v,0,1-v])}M${P2([0,1-v,v])}L${P2([1-v,0,v])}M${P2([0,v,1-v])}L${P2([1-v,v,0])}" stroke="var(--hair)"/><text x="${pt([v,1-v,0])[0]-8}" y="${pt([v,1-v,0])[1]+4}" text-anchor="end">${v*100}%</text>`;
 s+=`<path d="M${P2([1,0,0])}L${P2([0,1,0])}L${P2([0,0,1])}Z" fill="none" stroke="var(--soft)" stroke-width="1.5"/><text class="b" x="${x0+a/2}" y="${top-8}" text-anchor="middle">Acetone</text><text class="b" x="${x0+6}" y="${yb+22}" text-anchor="end">Water</text><text class="b" x="${x0+a}" y="${yb+22}" text-anchor="middle">Solvent</text>`;
 s+=T.l.map(([e,w])=>`<path d="M${P2(e)}L${P2(w)}" stroke="var(--soft)" opacity=".55"/>`).join('')+`<path d="M${T.l.map(q=>P2(q[0])).join('L')}" fill="none" stroke="${C[1]}" stroke-width="2.5"/><path d="M${T.l.map(q=>P2(q[1])).join('L')}" fill="none" stroke="${C[0]}" stroke-width="2.5"/>`;
 const E=[r.xe,r.ws/r.En,1-r.xe-r.ws/r.En],R=[r.xr,1-r.xr,0],F=[r.z,1-r.z,0],Mx=[r.z*100/(100+r.S),(1-r.z)*100/(100+r.S),r.S/(100+r.S)];
 s+=`<path d="M${P2(F)}L${P2([0,0,1])}" stroke="var(--ink)" stroke-dasharray="5 4"/>`;
 for(const [q,n,c,dx,dy,an] of [[F,'Feed','var(--ink)',10,-10,'start'],[E,'Extract',C[1],-10,-10,'end'],[R,'Water out',C[0],12,18,'start'],[Mx,'Mix','var(--ink)',0,-11,'middle']]){const [x,y]=pt(q);s+=`<circle cx="${x}" cy="${y}" r="5.5" fill="${c}" stroke="var(--bg)" stroke-width="2"/><text class="b" x="${x+dx}" y="${y+dy}" text-anchor="${an}">${n}</text>`}
 svg.innerHTML=s;return{t:'Ternary diagram',l:[['Solvent phase',C[1]],['Water phase',C[0]],['Tie lines',C[3]]],s:`Mole fractions, tie lines from Aspen decanters at ${nf(T.T)} °C${Math.abs(T.T-r.T)>1?`, the nearest set to this slide's ${nf(r.T)} °C`:''}. Water and solvent barely dissolve in each other, so the two curves hug the sides.`}}
function txy(svg,r){const v=r.st!='letdown'&&data.FL2.vle.find(q=>q.P==r.Pd);if(!v){const s=rows;plot(svg,[{pts:s.map(q=>[q.Pd,q.vf*100]),c:C[1],dots:4}],{xl:'Drum pressure, atm',yl:'Feed vaporized, %',vline:r.Pd});return{t:'The lower the pressure, the more flashes',s:`The feed is a boiling liquid at ${r.P} atm and ${deg(r.Tf)}. No heat is added, so the vapor takes its heat from the liquid and both cool.`}}
 const lo=Math.min(...v.pts.map(q=>q[2])),hi=Math.max(...v.pts.map(q=>q[2]));plot(svg,[{pts:v.pts.map(q=>[q[0],q[2]]),c:C[0]},{pts:v.pts.map(q=>[q[1],q[2]]),c:C[1]},{pts:[[r.x,r.T],[r.y,r.T]],c:'var(--ink)',dash:1}],{xr:[0,1],yr:[Math.floor(lo/10)*10,Math.ceil(hi/10)*10],xl:'Butane, mole fraction',yl:'Temperature, °C',marks:[[r.x,r.T,'Liquid',C[0],-10,16,'end'],[r.y,r.T,'Vapor',C[1],10,-8],[r.z,r.T,'Feed','var(--ink)',0,-12,'middle']]});
 return{t:'T-xy diagram',l:[['Boiling liquid',C[0]],['Condensing vapor',C[1]]],s:`Equilibrium at ${trim(r.Pd)} atm from Aspen Plus V15. The feed splits along the dashed line: the closer it sits to the vapor point, the more is vaporized.`}}
function trend(svg,r){const s=ST(),three=U().f=='FL3',se=three?[{pts:rows.map(q=>[q[s.v],q.y]),c:C[1],dots:3.5},{pts:rows.map(q=>[q[s.v],q.O>1e-3?q.xo:null]),c:C[0],dots:3.5},{pts:rows.map(q=>[q[s.v],q.W>1e-3?q.xw:null]),c:C[3],dots:3.5}]:[{pts:rows.map(q=>[q[s.v],q.y]),c:C[1],dots:3.5},{pts:rows.map(q=>[q[s.v],q.x]),c:C[0],dots:3.5}];
 plot(svg,se,{yr:[0,1],xl:P().st=='letdown'?'Drum pressure, atm':s.n+', fraction',yl:(three?'Benzene':'Butane')+', mole fraction',vline:r[s.v]});
 return{t:three?'Compositions stay put while three phases exist':'Vapor and liquid across the slides',l:three?[['Vapor',C[1]],['Benzene layer',C[0]],['Water layer',C[3]]]:[['Vapor',C[1]],['Liquid',C[0]]],s:three?'With two liquids and a vapor, fixing the temperature fixes the pressure and all three compositions. Vaporizing more only changes how much there is of each, until one liquid runs out.':P().st=='vf'?'Vaporizing more recovers more butane but carries hexane along, so the vapor gets less pure.':'Every point is an Aspen Plus V15 flash.'}}
function split(svg,r){const s=ST(),W=svg.clientWidth,H=svg.clientHeight,l=54,t=14,B=H-46,R=W-16,n=rows.length,w=(R-l)/n;svg.setAttribute('viewBox',`0 0 ${W} ${H}`);let o='';const Y=v=>B-v/100*(B-t);
 for(const v of [0,25,50,75,100])o+=`<path d="M${l} ${Y(v)}H${R}" stroke="var(--hair)"/><text x="${l-8}" y="${Y(v)+4}" text-anchor="end">${v}</text>`;
 rows.forEach((q,i)=>{let y=0;for(const [v,c] of [[q.W,C[3]],[q.O,C[0]],[q.V,C[1]]]){if(v>.05)o+=`<rect x="${l+i*w+w*.14}" y="${Y(y+v)}" width="${w*.72}" height="${Math.max(0,Y(y)-Y(y+v)-1)}" fill="${c}"/>`;y+=v}
  if(q===r)o+=`<rect x="${l+i*w+w*.05}" y="${t-4}" width="${w*.9}" height="${B-t+8}" fill="none" stroke="var(--ink)" stroke-width="2" rx="3"/>`;if(n<9||W>430||i%2==0)o+=`<text x="${l+(i+.5)*w}" y="${B+18}" text-anchor="middle">${trim(q[s.v]*100,0)}</text>`});
 svg.innerHTML=o+`<text x="${(l+R)/2}" y="${B+38}" text-anchor="middle">${s.n}, %</text><text transform="translate(13 ${(t+B)/2}) rotate(-90)" text-anchor="middle">kmol/h</text>`;
 return{t:'Where the feed goes',l:[['Vapor',C[1],1],['Benzene layer',C[0],1],['Water layer',C[3],1]],s:'Each bar is one slide, 100 kmol/h in total. The outlined bar is the slide you are on.'}}
function inspect(){const p=cur.prof,o=el('sto');if(!p||cur.bad||el('insp').hidden){o.textContent=U().pic=='extract'&&!cur.bad?'A single decanter has no stages to inspect.':'';return}const i=hs||+id('st').value;
 o.textContent=p.T?`Stage ${i}: ${deg(p.T[i-1])}. Liquid ${frac(p.x[i-1])} acetone, vapor ${frac(p.y[i-1])}.`:`Stage ${i}: water phase ${frac(p.x[i-1])} acetone, solvent phase ${frac(p.y[i-1])}.${p.pr.includes(i)?'':' Between printed Aspen stages.'}`}
function hover(i,ev){if(i!==hs){hs=i;if(i)id('st').value=i;charts();inspect();if(still.matches)draw(0)}const t=document.getElementById('tip');if(i&&ev&&ev.pointerType!='touch'){t.hidden=false;t.textContent=el('sto').textContent.replace(/: |\. /g,'\n');t.style.left=Math.min(innerWidth-t.offsetWidth-8,ev.clientX+16)+'px';t.style.top=Math.max(8,ev.clientY-t.offsetHeight-12)+'px'}else t.hidden=true}

/* ---------- pictures ---------- */
const cv=el('col'),g=cv.getContext('2d');let W=0,H=0,clock=0,last=0,seen=true;
const rnd=i=>{const v=Math.sin(i*127.1+11.7)*43758.5;return v-Math.floor(v)},mix=(a,b,e)=>a+(b-a)*e;
function pipe(p,c,w,sp=38){g.beginPath();p.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q));g.lineJoin='round';g.setLineDash([]);g.strokeStyle='#06262b';g.lineWidth=w+4;g.stroke();g.strokeStyle=c;g.lineWidth=w;g.stroke();if(sp){g.setLineDash([3,11]);g.lineDashOffset=-clock*sp;g.strokeStyle='rgba(255,255,255,.75)';g.lineWidth=Math.max(1.5,w*.4);g.stroke();g.setLineDash([])}}
function arrow(x,y,c){g.fillStyle=c;g.beginPath();g.moveTo(x+11,y);g.lineTo(x,y-7);g.lineTo(x,y+7);g.fill()}
function gloss(x,y,w,h,r){const s=g.createLinearGradient(x,0,x+w,0);s.addColorStop(0,'rgba(0,20,24,.42)');s.addColorStop(.25,'rgba(255,255,255,.2)');s.addColorStop(.45,'rgba(255,255,255,0)');s.addColorStop(1,'rgba(0,20,24,.5)');g.fillStyle=s;g.fillRect(x,y,w,h);g.restore();g.strokeStyle='#d9e8e8';g.lineWidth=2.5;g.beginPath();g.roundRect(x,y,w,h,r);g.stroke()}
function vessel(x,y,w,h,r){g.save();g.beginPath();g.roundRect(x,y,w,h,r);g.clip();g.fillStyle='#12474e';g.fillRect(x,y,w,h)}
const GAS='#a9d8dd',peak=()=>Math.max(...rows.filter(r=>!r.bad&&r.prof).flatMap(r=>[...r.prof.x]),1e-9);
function setLab(L,pos){for(const k of ['tl','bl','l','q','tr','mr','br']){const e=el('l-'+k);const v=L&&L[k];e.hidden=!v;if(!v||!pos[k])continue;const h=`<b>${esc(v[0])}</b>`+v.slice(1).filter(Boolean).map(q=>`<span>${esc(q)}</span>`).join('');if(e.dataset.h!==h){e.innerHTML=h;e.dataset.h=h}const [x,y,w,up]=pos[k];e.style.left=x+'px';e.style.width=w+'px';e.style.top=Math.max(2,up?y-e.offsetHeight:y)+'px'}}
function draw(dt){if(!shown||!W||!cur||S.v)return;g.clearRect(0,0,W,H);const gy=H-46,u=U();g.fillStyle='#0a2d32';g.fillRect(0,gy,W,H-gy);el('none').hidden=!cur.bad;el('dims').hidden=!!cur.bad;box=null;
 if(cur.bad){el('none').textContent=u.bad||'No Aspen result at this condition.';setLab(null,{});g.strokeStyle='rgba(255,255,255,.35)';g.setLineDash([6,6]);g.lineWidth=2;g.beginPath();g.roundRect(W*.42,30,W*.16,gy-42,W*.06);g.stroke();g.setLineDash([]);return}
 el('dims').textContent=u.dims(cur);el('dims').style.top=gy+(W<420?6:13)+'px';const e=tw<1?1-(1-tw)**3:1;
 cv.setAttribute('aria-label',`${u.n}: ${ST().t(cur)}. ${u.l2(cur)}.`);
 (u.pic=='tower'?towerPic:u.pic=='extract'?(cur.N>1?extractPic:crossPic):u.pic=='cross'?crossPic:drumPic)(cur,from||cur,e,gy)}
function frameDims(r,a,e,gy){const ok=rows.filter(q=>!q.bad),hm=Math.max(...ok.map(q=>q.H)),dm=Math.max(...ok.map(q=>q.D)),h=q=>(gy-62)*(.62+.38*q.H/hm),w=q=>W*(W<420?.13:.1)+W*.12*q.D/dm;return[mix(w(a),w(r),e),mix(h(a),h(r),e)]}
const side=(x,w)=>({lw:Math.max(74,x-24),rx:x+w+30,rw:W-x-w-36});
function towerPic(r,a,e,gy){const [w,h]=frameDims(r,a,e,gy),x=W*.44-w/2,yb=gy-10,y=yb-h,hd=Math.min(w*.3,24),n=r.prof.x.length,T=y+hd+6,ih=h-2*hd-6,p=ih/n,mx=peak(),col=v=>rgb(v/mx),pw=W<420?5:7,L=side(x,w);box={x,w,T,p,n,y,yb};
 g.fillStyle='#51757a';g.fillRect(x+w*.12,yb-hd*.5,w*.76,gy-yb+hd*.5);
 const c0=U().f=='ABS'?'#1878be':rgb(.02642/mx),cN=col(r.prof.x[n-1]);
 pipe([[8,T-4],[x,T-4]],c0,pw);arrow(x-13,T-4,c0);pipe([[8,yb-hd-4],[x,yb-hd-4]],GAS,pw+2,60);arrow(x-13,yb-hd-4,GAS);
 pipe([[x+w/2,y+3],[x+w/2,y-14],[W-22,y-14]],GAS,pw+2,60);arrow(W-23,y-14,GAS);pipe([[x+w/2,yb-4],[x+w/2,gy+1],[W-22,gy+1]],cN,pw);arrow(W-23,gy+1,cN);
 vessel(x,y,w,h,hd);for(let i=0;i<n;i++){const yy=T+i*p,c=col(r.prof.x[i]),s=i%2,dc=w*.14,lh=Math.max(4,p*.3);g.fillStyle=rgb(Math.min(1,r.prof.y[i]/Math.max(...r.prof.y)),.16);g.fillRect(x,yy,w,p+.5);
  g.fillStyle=c;g.fillRect(x+(s?dc:0),yy+p-lh,w-dc,lh);g.fillRect(s?x+w-dc*.75:x,yy-p*.2,dc*.75,p*1.05);g.fillStyle='#e6f0f0';g.fillRect(x+(s?dc:0),yy+p-1.5,w-dc,2)}
 g.fillStyle=cN;g.fillRect(x,yb-hd,w,hd);const cnt=Math.round(30+60*Math.min(1,r.prof.V[0]/100)+(U().f=='STR'?60*Math.min(1,r.prof.V[n-1]/30):0));g.fillStyle='rgba(255,255,255,.6)';for(let i=0;i<cnt;i++){const f=(rnd(i)+clock*.12*(.6+rnd(i+300)))%1;g.beginPath();g.arc(x+6+rnd(i+77)*(w-12)+Math.sin(f*40+i)*2,yb-hd-f*(h-hd-8),1+rnd(i+9)*1.7,0,7);g.fill()}
 gloss(x,y,w,h,hd);mark();setLab(U().lab(r),{tl:[12,T+8,L.lw],bl:[12,yb-hd-16,L.lw,1],tr:[L.rx,y,L.rw],br:[L.rx,gy-10,L.rw,1]})}
function mark(){if(hs&&box){g.strokeStyle='#fff';g.lineWidth=2.5;g.strokeRect(box.x-4,box.T+(hs-1)*box.p-1,box.w+8,box.p+1)}}
function extractPic(r,a,e,gy){const [w0,h]=frameDims(r,a,e,gy),w=w0*1.1,x=W*.44-w/2,yb=gy-10,y=yb-h,hd=18,n=r.prof.x.length,T=y+hd+14,ih=h-2*hd-28,p=ih/n,xm=peak(),ym=Math.max(...rows.filter(q=>q.prof).flatMap(q=>q.prof.y)),pw=W<420?5:7,L=side(x,w),cw=v=>rgb(v/xm),cs=v=>rgb(v/ym);box={x,w,T,p,n,y,yb};
 const cf=rgb(1),co=cs(r.prof.y[0]),cb=cw(r.prof.x[n-1]);g.fillStyle='#51757a';g.fillRect(x+w*.12,yb-hd*.5,w*.76,gy-yb+hd*.5);
 pipe([[8,T],[x,T]],cf,pw);arrow(x-13,T,cf);pipe([[8,yb-hd-12],[x,yb-hd-12]],'#1878be',pw);arrow(x-13,yb-hd-12,'#1878be');pipe([[x+w/2,y+3],[x+w/2,y-14],[W-22,y-14]],co,pw);arrow(W-23,y-14,co);pipe([[x+w/2,yb-4],[x+w/2,gy+1],[W-22,gy+1]],cb,pw);arrow(W-23,gy+1,cb);
 vessel(x,y,w,h,hd);g.fillStyle=co;g.fillRect(x,y,w,T-y);for(let i=0;i<n;i++){g.fillStyle=cw(r.prof.x[i]);g.fillRect(x,T+i*p,w,p+.5)}g.fillStyle=cb;g.fillRect(x,T+ih,w,yb-T-ih);
 g.fillStyle='#e9f1f1';g.fillRect(x+w/2-2,T,4,ih);for(let i=0;i<n;i++){const yy=T+i*p;g.fillStyle='rgba(230,240,240,.9)';if(i){g.fillRect(x,yy-1,w*.22,2.5);g.fillRect(x+w*.78,yy-1,w*.22,2.5)}const k=Math.abs(Math.cos(clock*4+i));g.fillStyle='#ffd23f';g.fillRect(x+w/2-w*.2*k,yy+p/2-2,w*.4*k,4)}
 const cnt=Math.round(50+110*Math.min(1,r.S/200));for(let i=0;i<cnt;i++){const f=(rnd(i)+clock*.07*(.6+rnd(i+300)))%1,s=Math.min(n-1,Math.floor((1-f)*n)),c=cs(r.prof.y[s]);g.fillStyle=c;g.strokeStyle='rgba(255,255,255,.75)';g.lineWidth=1;g.beginPath();g.arc(x+7+rnd(i+77)*(w-14)+Math.sin(f*26+i)*3,T+(1-f)*ih,2.2+rnd(i+9)*2.4,0,7);g.fill();g.stroke()}
 g.fillStyle='rgba(255,255,255,.6)';g.fillRect(x,T-1,w,1.5);gloss(x,y,w,h,hd);mark();setLab(U().lab(r),{tl:[12,T+12,L.lw],bl:[12,yb-hd-24,L.lw,1],tr:[L.rx,y,L.rw],br:[L.rx,gy-10,L.rw,1]})}
function crossPic(r,a,e,gy){const k=Math.max(1,-r.N),zone=gy-150,xs=r.xs||[r.xr],ex=r.ex,xm=Math.max(r.z/ (1-r.z)*.9,1e-9),em=Math.max(...rows.flatMap(q=>q.ex||[0]),1e-9),tw_=Math.min(W*(k==1?.4:.86/k-.05),220),th=Math.min(tw_*.62,130),gap=k==1?0:(W*.9-k*tw_)/(k-1),x0=k==1?W/2-tw_/2:W*.05,cy=80+(zone-60)/2+10,y=cy-th/2,sv=r.S/k*146/1e3,wv=100*20/1e3,fs=Math.max(.14,Math.min(.8,sv/(sv+wv))),pw=W<420?4:6,topY=y-46,botY=y+th+44;
 pipe([[8,y+th*.3],[x0+4,y+th*.3]],rgb(1),pw);pipe([[8,botY],[x0+(k-1)*(tw_+gap)+tw_*.22,botY]],'#1878be',pw);pipe([[x0+tw_*.8,topY],[W-20,topY]],rgb(Math.min(1,r.xe/em)),pw);arrow(W-21,topY,rgb(Math.min(1,r.xe/em)));
 for(let i=0;i<k;i++){const x=x0+i*(tw_+gap),cs=rgb(ex[i]/em),cw=rgb(xs[i]/xm),yi=y+th*fs;pipe([[x+tw_*.22,botY],[x+tw_*.22,y+th-4]],'#1878be',pw);pipe([[x+tw_*.8,y+6],[x+tw_*.8,topY]],cs,pw);if(i<k-1)pipe([[x+tw_-4,y+th*.86],[x+tw_+gap*.5,y+th*.86],[x+tw_+gap*.5,y+th*.3],[x+tw_+gap+4,y+th*.3]],cw,pw);else{pipe([[x+tw_*.62,y+th-4],[x+tw_*.62,botY+22],[W-20,botY+22]],cw,pw);arrow(W-21,botY+22,cw)}
  vessel(x,y,tw_,th,th*.45);g.fillStyle=cs;g.fillRect(x,y,tw_,yi-y);g.fillStyle=cw;g.fillRect(x,yi,tw_,y+th-yi);for(let j=0;j<26;j++){const f=(rnd(j+i*50)+clock*.16*(.5+rnd(j)))%1,up=j%2,yy=up?y+th-f*(y+th-yi):y+f*(yi-y);g.fillStyle=up?cs:cw;g.strokeStyle='rgba(255,255,255,.6)';g.lineWidth=.8;g.beginPath();g.arc(x+10+rnd(j+9)*tw_*.4,yy,1.6+rnd(j+3)*1.8,0,7);g.fill();g.stroke()}
  g.fillStyle='rgba(255,255,255,.8)';g.fillRect(x,yi-1,tw_,2);gloss(x,y,tw_,th,th*.45);g.fillStyle='#fff';g.font=`600 ${W<420?12:14}px Barlow,sans-serif`;g.textAlign='center';if(k>1&&tw_>84)g.fillText(frac(xs[i])+' left',x+tw_*.64,Math.min(y+th-8,yi+(y+th-yi)/2+5))}
 g.textAlign='start';setLab(U().lab(r),{tl:[12,8,W*.42],bl:[12,botY+34,W*.42],tr:[W*.56,8,W*.42],br:[W*.56,botY+34,W*.42]})}
function drumPic(r,a,e,gy){const three=U().f=='FL3',[w0,h0]=frameDims(r,a,e,gy),h=h0*.84,w=w0*1.45,x=W*.5-w/2,yb=gy-26,y=yb-h,hd=Math.min(w*.32,30),L=side(x,w),mid=y+h*.42,pw=W<420?5:7;
 const c=v=>rgb(v),qv=three?r.y:r.y,liq=three?1-mix(a.vf,r.vf,e):1-mix(a.vf,r.vf,e),lh=(h-hd)*(.12+.42*liq),yl=yb-lh,ff=three?r.W*18/(r.W*18+r.O*89||1):0,yw=yb-lh*ff;
 g.fillStyle='#51757a';g.fillRect(x+w*.1,yb-hd*.6,8,gy-yb+hd*.6);g.fillRect(x+w*.9-8,yb-hd*.6,8,gy-yb+hd*.6);
 const fc=c(r.z),hx=Math.max(34,x*.46),let_=r.st=='letdown';pipe([[8,mid],[x,mid]],fc,pw);arrow(x-13,mid,fc);
 const pv=3+7*r.vf;pipe([[x+w/2,y+3],[x+w/2,y-14],[W-22,y-14]],c(r.y),pv+2,60);arrow(W-23,y-14,c(r.y));
 if(three){if(r.O>1e-3){const yo=(yl+yw)/2;pipe([[x+w-2,yo],[W-22,yo]],c(r.xo),pw);arrow(W-23,yo,c(r.xo))}if(r.W>1e-3){pipe([[x+w/2,yb-3],[x+w/2,gy+1],[W-22,gy+1]],c(r.xw),pw);arrow(W-23,gy+1,c(r.xw))}}else{pipe([[x+w/2,yb-3],[x+w/2,gy+1],[W-22,gy+1]],c(r.x),pw);arrow(W-23,gy+1,c(r.x))}
 if(let_){g.fillStyle='#e9f1f1';g.beginPath();g.moveTo(hx-13,mid-11);g.lineTo(hx+13,mid+11);g.lineTo(hx+13,mid-11);g.lineTo(hx-13,mid+11);g.fill()}else{g.fillStyle='#e9f1f1';g.beginPath();g.arc(hx,mid,16,0,7);g.fill();g.strokeStyle=r.Q>=0?'#e0492b':'#2b8fd0';g.lineWidth=3;g.beginPath();g.moveTo(hx-22,mid+13);g.lineTo(hx-6,mid+2);g.lineTo(hx+1,mid-6);g.lineTo(hx+6,mid+5);g.lineTo(hx+22,mid-13);g.stroke()}
 vessel(x,y,w,h,hd);g.fillStyle=c(r.y).replace(/,1\)$/,',.32)');g.fillRect(x,y,w,yl-y);if(three){g.fillStyle=r.O>1e-3?c(r.xo):c(r.xw);g.fillRect(x,yl,w,yw-yl+1);g.fillStyle=r.W>1e-3?c(r.xw):c(r.xo);g.fillRect(x,yw,w,yb-yw);if(ff>.01&&ff<.99){g.fillStyle='rgba(255,255,255,.85)';g.fillRect(x,yw-1,w,2)}}else{g.fillStyle=c(r.x);g.fillRect(x,yl,w,yb-yl)}
 g.fillStyle='rgba(255,255,255,.7)';g.fillRect(x,yl-1,w,1.5);const nb=Math.round(14+90*r.vf);g.fillStyle='rgba(255,255,255,.62)';for(let i=0;i<nb;i++){const f=(rnd(i)+clock*.16*(.6+rnd(i+300)))%1;g.beginPath();g.arc(x+8+rnd(i+77)*(w-16)+Math.sin(f*20+i)*3,yb-6-f*(h-16),1.2+rnd(i+9)*2,0,7);g.fill()}
 for(let i=0;i<26;i++){const f=(rnd(i+500)+clock*.8)%1;g.fillStyle=fc;g.beginPath();g.arc(x+4+f*w*.35*(.5+rnd(i)),mid+f*f*(yl-mid),2,0,7);g.fill()}
 g.fillStyle='#d9e8e8';g.fillRect(x+w*.12,y+hd*.9,w*.76,5);gloss(x,y,w,h,hd);
 const b=U().lab(r);setLab(b,{l:[12,mid-28,Math.max(74,x-22),1],q:[Math.max(8,hx-34),mid+24,Math.max(70,x-hx+20)],tr:[L.rx,y-2,L.rw],mr:[L.rx,Math.min((yl+yw)/2-8,gy-70),L.rw,1],br:[L.rx,gy-10,L.rw,1]})}
function place(){const d=devicePixelRatio||1,b=el('cv');W=b.clientWidth;H=b.clientHeight;cv.width=W*d;cv.height=H*d;g.setTransform(d,0,0,d,0,0)}
function frame(t){const dt=Math.min(50,t-last);last=t;if(shown&&seen&&ready&&!document.hidden&&!still.matches){clock+=dt/1000;if(tw<1)tw=Math.min(1,tw+dt/650);draw(dt)}requestAnimationFrame(frame)}
const io=new IntersectionObserver(e=>{seen=e[0].isIntersecting;if(F3&&S.v&&ready&&cur&&!cur.bad)F3.run(seen&&shown)});io.observe(el('cv'));
const ro=new ResizeObserver(()=>{if(!shown)return;place();if(F3&&S.v)F3.resize();if(ready){draw(0);charts();const d=el('deck');lock=performance.now()+200;d.scrollTo({left:P().i*d.clientWidth,behavior:'instant'})}});for(const c of ['cv','c1','deck'])ro.observe(el(c));

/* ---------- 3D plant ---------- */
let F3=null,lib=null;
const add=u=>new Promise((ok,no)=>{const s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=()=>{s.remove();no(Error(u))};document.head.append(s)});
function need3(){return lib??=(async()=>{if(!self.THREE)await add('lib/three.min.js');if(!THREE.OrbitControls)await add('lib/OrbitControls.js');if(!self.PlantMore)await add('plant3d_more.js');F3=PlantMore(el('c3'),still.matches,(i,e)=>{if(i!==hs)F3.mark(i);hover(i,e)});F3.canvas.setAttribute('role','img')})()}
const css=x=>`rgb(${ramp(x)})`,BLUE='#1878be',FMT={nf,kW,km,deg,met,share,frac,trim};
function scene3(r){const u=U(),f=u.f,all=u.rows(data[f]).filter(q=>!q.bad),top=k=>Math.max(...all.map(q=>q[k])),b={u:f,r,hf:r.H/top('H'),df:r.D/top('D')};
 if(f=='ABS'||f=='STR'){const m=peak(),x=r.prof.x.map(v=>css(v/m)),a=f=='ABS';return{...b,x,y:[],c:{in:a?BLUE:css(.02642/m),out:x.at(-1),gas:a?css(r.yi/.08):'#dbeef0',gasOut:a?css(r.yo/.08):css(r.yo)}}}
 if(f=='LLE'){const one=r.N<2,xm=one?r.z/(1-r.z)*.9:peak(),ym=Math.max(...rows.flatMap(q=>one?q.ex||[0]:q.prof?q.prof.y:[0]),1e-9),x=one?r.xs||[r.xr]:r.prof.x,y=one?r.ex:r.prof.y;return{...b,x:x.map(v=>css(v/xm)),y:y.map(v=>css(v/ym)),c:{feed:css(1),solv:BLUE,ext:css(Math.min(1,r.xe/ym)),raf:css(x.at(-1)/xm),ace:css(1)}}}
 return{...b,x:[],y:[],c:{feed:css(r.z),vap:css(r.y),liq:css(f=='FL3'?r.xw:r.x),org:css(r.xo??1)}}}
async function three(){const say=t=>{el('msg3').textContent=t;el('msg3').hidden=!t},blank=()=>{el('d3').innerHTML='';el('n3').textContent='';el('cams').innerHTML=''};
 if(!F3){say('Loading the 3D model');try{await need3()}catch(e){lib=null;blank();say('The 3D model could not start in this browser. The 2D view still works.');return}if(!S.v||!shown||!ready)return;F3.resize()}
 const r=cur;el('c3').classList.toggle('off',!!r.bad);if(r.bad){F3.run(false);blank();say(U().bad||'No Aspen result at this condition.');return}
 say('');F3.set(scene3(r));F3.canvas.setAttribute('aria-label',`3D plant, ${U().n}: ${ST().t(r)}. ${U().l2(r)}.`);facts();F3.run(seen)}
function facts(){const [F,t]=PlantMore.facts(U().f,cur,F3.mode,FMT);el('cams').innerHTML=F3.views.map(v=>`<button data-c="${v[0]}" aria-pressed="${v[0]==F3.mode}">${v[1]}</button>`).join('');
 el('d3').innerHTML=F.map(([a,b])=>`<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('');el('n3').textContent=t+' Point at or tap a part to see its name. Drag to turn the model. The layout is not to scale.'}
function setv(v){S.v=v;el('stage').classList.toggle('v3',!!v);el('c3').hidden=el('p3').hidden=!v;el('vs').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v==v));if(v){if(ready&&shown)three()}else{F3&&F3.run(false);if(ready)draw(0)}save()}

/* ---------- notes ---------- */
const NOTES={all:[['3D plant.','A schematic layout, not to scale. The main vessel, its stages, liquid levels and colors follow the Aspen results. Pumps, pipes, tanks, mixers and frames are drawn for this page, any sizes given for them are estimates, and they are not in the cost totals.'],['Costs.','Equipment costs are Luyben-type correlations in 2006 dollars, multiplied by 1.78 to bring them to October 2026. The multiplier is an estimate from the CEPCI plant cost index, which averaged <a href="https://issuu.com/androsov.info/docs/che_2013_04/84" target="_blank" rel="noopener">499.6 in 2006</a> and is about 890 now, built from its <a href="https://www.chemengonline.com/2026-cepci-updates-october-prelim-and-september-final/" target="_blank" rel="noopener">published yearly changes</a> because the exact 2026 values are not public. Plants run 8,000 h per year. Use the costs to compare designs, not as quotes. Totals over several years are not discounted. Utility prices were looked up in December 2026 and cover running the utility plant, not building it. Steam is $8.47 per GJ at 160 °C, $8.91 at 184 °C and $10.59 at 254 °C, worked out with the <a href="https://www1.eere.energy.gov/manufacturing/tech_assistance/pdfs/tech_brief_true_cost.pdf" target="_blank" rel="noopener">DOE method</a> from US industrial natural gas at $5.33 per 1,000 cubic feet, the average for August 2025 to July 2026 (<a href="https://www.eia.gov/dnav/ng/hist/n3035us3m.htm" target="_blank" rel="noopener">EIA</a>). Cooling water is $1.31, chilled water $5.83 and refrigerant at -20 °C $11.17 per GJ. Those are estimates from electricity at 9.16 cents per kWh (<a href="https://www.eia.gov/electricity/monthly/epm_table_grapher.php?+t=epmt_5_6_a" target="_blank" rel="noopener">EIA</a>), tower water at $1.00 per tonne (<a href="https://www.osti.gov/servlets/purl/1975260" target="_blank" rel="noopener">PNNL</a>), <a href="https://www.energy.gov/eere/femp/purchasing-energy-efficient-water-cooled-electric-chillers" target="_blank" rel="noopener">federal chiller efficiency</a> and a typical <a href="https://baltimoreaircoil.com/es/download_api_endpoint/528/ashrae_journal_feb2014_savingnrgwithct.pdf" target="_blank" rel="noopener">cooling plant power split</a>.']],
ABS:[['Aspen Plus V15.','Compositions, flows and temperatures come from 200 RadFrac columns (UNIFAC, petroleum/wide-boiling convergence). The base case has 6 stages at 2 bar and 100 kmol/h of water at 10 °C. It gives 101.92 kmol/h of liquid with 2.64% acetone, and 84.1% of the acetone is recovered.'],['Gas compressor.','The air is taken at 1 atm, so any higher column pressure needs a compressor and a cooler. Their duties are Aspen results at 72% efficiency. At 1 bar there is no compressor.'],['Sizes.','Diameter from the Fair flooding correlation at 80% of flooding, tray count from the O\'Connell absorber correlation, 0.61 m tray spacing.'],['Prices.','Acetone is $1.00 per kg. The US average over the last four reported quarters, Q4 2025 to Q3 2026, is $0.99 (<a href="https://www.chemanalyst.com/Pricing-data/acetone-12" target="_blank" rel="noopener">ChemAnalyst</a>), but single quarters ranged from $0.75 to $1.31. The slider covers that range. Process water is $1.00 per tonne, from the $3.86 per 1,000 gallons that large US industrial users paid in 2021 (<a href="https://www.osti.gov/servlets/purl/1975260" target="_blank" rel="noopener">PNNL</a>). Water is chilled or heated from 20 °C. What happens to the acetone water afterwards is the stripper\'s cost, not included here.']],
STR:[['Aspen Plus V15.','Results come from 185 RadFrac columns (UNIFAC). For reference, 7.8 kmol/h of steam leaves 89 ppm acetone and 20 kmol/h leaves 0.16 ppm.'],['The target.','Less than 100 ppm (a mole fraction of 0.0001) of acetone in the water.'],['No working column.','In 21 conditions Aspen reports that the vapor disappears. The feed is so far below its boiling point that the steam condenses to heat it. They stay in the slideshow, marked, with nothing filled in.'],['What is costed.','The steam, heating the feed from the absorber\'s 14.7 °C, cooling the overhead vapor to 40 °C, the column, and the acetone that leaves with the water at $1.00 per kg, about the US average over the last four reported quarters (<a href="https://www.chemanalyst.com/Pricing-data/acetone-12" target="_blank" rel="noopener">ChemAnalyst</a>). Treating the water is not included.'],['Sizes.','Many of these columns are at the 0.30 m minimum diameter, so their cost barely changes with steam flow. Tray count uses the O\'Connell absorber correlation.']],
LLE:[['Aspen Plus V15.','Extract and Decanter blocks with UNIQ-RK, for 100 kmol/h of feed.'],['A gap in the model.','Aspen has no parameters for acetone with 3-methylhexane, so that pair uses the default. Real acetone forms azeotropes with similar alkanes, so recovering the solvent would be harder than shown here.'],['Solvent recovery.','Each extract also goes through an Aspen distillation column with 25 stages that returns the solvent with 0.02% acetone. It is included because the solvent would otherwise look free. The small acetone content of the returned solvent is not fed back.'],['Possible second liquid.','In 56 of the 206 cases Aspen notes that a second liquid could form on some stages of the recovery column, because extracted water collects there. The column is solved with one liquid, so those duties are less certain.'],['Sizes.','Estimates for this page: 1 m of height per stage and 25 m/h of total liquid in the extractor, 20 minutes of hold-up in each decanter.'],['Prices.','Acetone is $1.00 per kg. The US average over the last four reported quarters, Q4 2025 to Q3 2026, is $0.99 (<a href="https://www.chemanalyst.com/Pricing-data/acetone-12" target="_blank" rel="noopener">ChemAnalyst</a>), but single quarters ranged from $0.75 to $1.31. The slider covers that range. No market price was found for 3-methylhexane, so solvent is $2.40 per kg, close to US n-heptane in Q3 2026: $2.36 (<a href="https://www.imarcgroup.com/n-heptane-pricing-report" target="_blank" rel="noopener">IMARC</a>) to $2.60 (<a href="https://www.chemanalyst.com/Pricing-data/n-heptane-1152" target="_blank" rel="noopener">ChemAnalyst</a>).']],
FL2:[['Aspen Plus V15.','Flash2 blocks with Peng-Robinson. The feed is 100 kmol/h. At 20% vaporized, for example, the drum is at 21.12 °C with 34.8% butane in the liquid and 85.7% in the vapor.'],['Sizes.','Drum diameter from a 0.107 m/s Souders-Brown velocity and five minutes of liquid hold-up. The cost is the drum and its heater or cooler.'],['Not costed.','Condensing the vapor, a vacuum system below 1 atm, or raising the feed pressure for the pressure-drop study.']],
FL3:[['Aspen Plus V15.','Flash3 blocks with NRTL. The two liquid layers hold 95.6% and 0.16% benzene, and the drum pressure at 120 °C is 4.85 bar.'],['Heat duty.','Benzene and water arrive as two liquids, so the feed is modeled that way. Treating it as a single liquid would make the duty at 120 °C about 73 kW lower per 100 kmol/h.'],['Sizes.','Drum diameter from a 0.107 m/s Souders-Brown velocity and five minutes of liquid hold-up. The cost is the drum and its heater or cooler.'],['Not costed.','Condensing the vapor, or a vacuum system for the coldest drums.']]};

/* ---------- events ---------- */
function stop(){clearInterval(playing);playing=0;el('pt').textContent='Play'}
const btn=(e,f)=>{const b=e.target.closest('button');if(b)f(b)};
el('mix').onclick=e=>btn(e,b=>{try{history.replaceState(null,'','#'+UNITS[b.dataset.i].id)}catch(x){}pick(+b.dataset.i).then(()=>el('mix').querySelector('[aria-pressed=true]').focus({preventScroll:true}))});
id('mode').onchange=e=>{stop();Object.assign(P(),{st:e.target.value,s:null,i:null});S.pin=null;if(ready)study()};
el('ps').onclick=e=>btn(e,b=>{stop();P().s=+b.dataset.p;study();el('ps').querySelector('[aria-pressed=true]').focus()});
el('prev').onclick=()=>{stop();go(P().i-1)};el('next').onclick=()=>{stop();go(P().i+1)};
el('play').onclick=()=>{if(playing)return stop();if(!ready)return;if(P().i==rows.length-1)go(0);el('pt').textContent='Pause';playing=setInterval(()=>P().i<rows.length-1?go(P().i+1):stop(),2200)};
el('deck').onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(d){e.preventDefault();stop();go(P().i+d)}};
let sc,byHand=0;for(const n of ['pointerdown','touchmove','touchend','wheel'])el('deck').addEventListener(n,()=>{byHand=performance.now()},{passive:true});
el('deck').onscroll=()=>{clearTimeout(sc);sc=setTimeout(()=>{const d=el('deck');if(performance.now()<lock||!ready||!d.clientWidth)return;if(performance.now()-byHand>2500){d.scrollTo({left:P().i*d.clientWidth,behavior:'instant'});return}const i=Math.round(d.scrollLeft/d.clientWidth);if(i!=P().i){stop();go(i)}},90)};
el('bars').onclick=e=>btn(e,b=>{stop();const i=+b.dataset.i;go(i);el('bars').children[i].focus({preventScroll:true})});
el('pk').onclick=e=>btn(e,b=>{S.pk=+b.dataset.i;charts();save();el('pk').children[S.pk].focus()});
el('vs').onclick=e=>btn(e,b=>setv(+b.dataset.v));
el('cams').onclick=e=>btn(e,b=>{if(!F3||cur.bad)return;F3.view(b.dataset.c);facts();el('cams').querySelector('[aria-pressed=true]').focus({preventScroll:true})});
el('zm').onclick=e=>btn(e,b=>{if(F3&&!cur.bad)F3.zoom(+b.dataset.z)});
el('pin').onclick=()=>{S.pin=S.pin?null:{n:ST().t(cur),r:cur};money()};
id('met').onchange=e=>{P().met=e.target.value;compare();save()};
for(const k of ['yr','sp','ac'])id(k).oninput=e=>{S[k]=+e.target.value;if(ready){money();compare();save()}};
id('st').oninput=e=>hover(+e.target.value);id('st').onblur=()=>hover(null);
cv.onpointermove=cv.onpointerdown=e=>{if(!box||cur.bad)return;const b=cv.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;hover(x>box.x-10&&x<box.x+box.w+10&&y>box.T&&y<box.T+box.p*box.n?Math.floor((y-box.T)/box.p)+1:null,e)};
cv.onpointerleave=e=>{if(e.pointerType!='touch')hover(null)};

/* ---------- top tabs: 0 is distillation (its own script), 1 to 3 are here ---------- */
const dist=document.getElementById('dist'),tabs=document.getElementById('tabs'),h1=document.querySelector('header .sub');const sub0=h1.textContent;let first=true;
function route(){const i=UNITS.findIndex(u=>'#'+u.id==location.hash);open(i<0?null:i)}
function open(i){shown=i!=null;root.hidden=!shown;dist.hidden=shown;const t=shown?UNITS[i].grp+1:0;tabs.querySelectorAll('a').forEach((a,j)=>j==t?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));tabs.querySelector('[aria-current]').scrollIntoView({block:'nearest',inline:'nearest'});h1.textContent=shown?TABS[t-1][1]:sub0;stop();document.getElementById('tip').hidden=true;if(!shown&&F3)F3.run(false);
 if(shown){if(first){first=false;requestAnimationFrame(frame)}place();if(S.u!=i||!ready)pick(i);else show()}}
addEventListener('hashchange',route);
function boot(d){let o={};try{o=JSON.parse(localStorage.getItem('sepx'))||{}}catch(e){}for(const k of ['yr','sp','ac','pk'])if(Number.isFinite(o[k]))S[k]=o[k];if(o.v)S.v=1;if(o.per&&typeof o.per=='object')S.per=o.per;id('yr').value=S.yr;id('sp').value=S.sp;id('ac').value=S.ac;setv(S.v);route()}
boot();
}
