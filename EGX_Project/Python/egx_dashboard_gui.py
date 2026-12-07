"""EGX INSIGHTS dashboard. Builds ONE self-contained HTML file (2 pages) and opens it in its own browser tab.
   Page 1: Market overview (before predictions)      Page 2: Machine-learning results (after predictions)
Run:   python egx_dashboard_gui.py [results_folder]        (default folder: gui_data, written by the Part 2 notebook)
Needs: plotly (only to embed plotly.js).  Add  --no-open  to build the file without opening the browser.
The notebook (section 14) writes  gui_data/dashboard_data.json  which this script turns into  gui_data/EGX_Dashboard.html
"""
import sys, json, webbrowser
from pathlib import Path

FOLDER = Path("gui_data")

CSS = r"""
:root{--bg:#0B0D10;--card:#12161B;--card2:#171C22;--gold:#D9A441;--gold2:#E8C77A;--up:#1FA67A;--teal:#3CC4C0;--down:#E5484D;--text:#F2EBDD;--muted:#9A968C;--grid:#232932;--gap:14px}
*{box-sizing:border-box;margin:0;padding:0}
body{background:radial-gradient(1200px 600px at 80% -10%,#1d1810 0%,var(--bg) 60%);color:var(--text);font:14px/1.45 "Segoe UI",system-ui,Arial,sans-serif;min-height:100vh}
.app{display:flex;min-height:100vh}
.side{width:220px;flex:none;background:linear-gradient(180deg,#0e1115,#0a0c0f);border-right:1px solid var(--grid);padding:24px 16px;position:sticky;top:0;height:100vh;display:flex;flex-direction:column}
.logo{font:700 44px Georgia,serif;color:var(--gold);letter-spacing:1px;line-height:1}
.logo small{display:block;font:500 13px "Segoe UI";color:var(--gold2);letter-spacing:.5px;margin-top:6px}
.nav{margin-top:34px;display:flex;flex-direction:column;gap:8px}
.nav button{background:transparent;border:1px solid transparent;color:var(--muted);text-align:left;padding:12px 14px;border-radius:12px;font:600 14px "Segoe UI";cursor:pointer;transition:.15s}
.nav button:hover{color:var(--text);background:var(--card)}
.nav button.on{background:linear-gradient(90deg,#3a2c12,#1b150a);color:var(--gold2);border-color:#5b4519}
.side .foot{margin-top:auto;color:var(--muted);font-size:11px;letter-spacing:3px}
main{flex:1;min-width:0;padding:20px 26px 40px}
header{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;padding-bottom:12px;border-bottom:2px solid var(--gold);margin-bottom:14px}
h1{font:700 38px Georgia,serif;color:var(--gold2);letter-spacing:1px} h1 span{color:var(--text);font-size:30px}
.sub{color:var(--muted);margin-top:2px}
.chip{background:var(--card);border:1px solid var(--grid);border-radius:12px;padding:8px 14px;color:var(--muted);font-size:12px}
.chip b{color:var(--gold2);display:block;font-size:13px}

/* ---------- filters ---------- */
.filters{position:sticky;top:0;z-index:20;background:rgba(11,13,16,.94);backdrop-filter:blur(6px);padding:10px 0;margin:0 0 var(--gap);border-bottom:1px solid var(--grid)}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.bar label{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:1px}
.fg{display:flex;align-items:center;gap:8px;padding-right:14px;margin-right:4px;border-right:1px solid var(--grid)}
.fg:last-of-type{border-right:0}
.seg{display:flex;background:var(--card);border:1px solid var(--grid);border-radius:999px;padding:3px}
.seg button{background:transparent;border:0;color:var(--muted);padding:5px 14px;border-radius:999px;font:600 13px "Segoe UI";cursor:pointer}
.seg button.on{background:var(--gold);color:#0B0D10}
select,input[type=text]{background:var(--card);color:var(--text);border:1px solid var(--grid);border-radius:10px;padding:7px 12px;font:13px "Segoe UI";outline:none;min-width:150px}
select:focus,input:focus{border-color:var(--gold)}
input[type=range]{accent-color:var(--gold);width:120px}
.btn{background:transparent;border:1px solid var(--gold);color:var(--gold2);border-radius:10px;padding:6px 14px;font:600 12px "Segoe UI";cursor:pointer}
.btn:hover{background:var(--gold);color:#0B0D10}
.shown{margin-left:auto;color:var(--gold2);font-size:12px;background:var(--card);border:1px solid var(--grid);border-radius:999px;padding:5px 12px}

/* ---------- grid: every row adds up to 12 columns, every card in a row has the same height ---------- */
.row{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--gap);margin-bottom:var(--gap)}
.c2{grid-column:span 2}.c3{grid-column:span 3}.c4{grid-column:span 4}.c5{grid-column:span 5}.c6{grid-column:span 6}.c7{grid-column:span 7}.c8{grid-column:span 8}.c12{grid-column:span 12}
.row>.card{height:var(--h,360px)}
.row.kp>.card{height:auto}
#idxcards{display:contents}
.sec{display:flex;align-items:center;gap:12px;margin:22px 0 10px;color:var(--gold2);font:600 13px "Segoe UI";letter-spacing:2px;text-transform:uppercase}
.sec:first-of-type{margin-top:4px}
.sec::before{content:"";width:22px;height:2px;background:var(--gold)}
.sec::after{content:"";flex:1;height:1px;background:var(--grid)}
.card{background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--grid);border-radius:16px;padding:14px 16px 10px;position:relative;overflow:hidden;display:flex;flex-direction:column;min-width:0}
.card h3{font:600 15px "Segoe UI";color:var(--gold2);margin-bottom:1px}
.card .hint{color:var(--muted);font-size:12px;margin-bottom:6px;min-height:17px}
.kpi{padding:12px 16px 8px;border-left:4px solid var(--gold)}
.kpi.up{border-left-color:var(--up)} .kpi.down{border-left-color:var(--down)} .kpi.teal{border-left-color:var(--teal)}
.kpi .l{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:1px}
.kpi .v{font:700 26px "Segoe UI";margin-top:3px;white-space:nowrap}
.kpi .d{font:600 12px "Segoe UI";margin-top:2px;min-height:17px} .pos{color:var(--up)} .neg{color:var(--down)}
.kpi .spark{height:38px;margin:2px -6px -4px}
.plot{width:100%;flex:1;min-height:0}
.rank{display:flex;flex-direction:column;justify-content:space-between;gap:4px;flex:1;min-height:0;padding-bottom:4px}
.rk{display:grid;grid-template-columns:22px 62px 1fr 64px;align-items:center;gap:8px;font-size:13px}
.rk i{color:var(--muted);font-style:normal} .rk b{color:var(--text)}
.rk .t{height:9px;border-radius:6px;background:var(--grid);overflow:hidden}.rk .t span{display:block;height:100%;border-radius:6px}
.rk em{font-style:normal;text-align:right;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:13px}
th{color:var(--gold);text-align:left;font-weight:600;padding:8px 10px;border-bottom:1px solid var(--grid);cursor:pointer;position:sticky;top:0;background:var(--card);user-select:none;white-space:nowrap}
td{padding:7px 10px;border-bottom:1px solid #1b2027} tr:hover td{background:#1a2027}
.scroll{flex:1;min-height:0;overflow:auto;border-radius:10px}
.pill{padding:2px 10px;border-radius:999px;font-size:12px;font-weight:600}
.pill.Strong{background:#10382c;color:var(--up)} .pill.Weak{background:#3b1a1c;color:var(--down)} .pill.Neutral{background:#3a2f14;color:var(--gold2)}
.big{font:700 52px Georgia,serif;line-height:1.05;margin:4px 0}
.note{color:var(--muted);font-size:12px;margin-top:8px;border-top:1px dashed var(--grid);padding-top:8px}
.page{display:none}.page.on{display:block}
.tabs{display:none;gap:8px;margin:0 0 12px}
.tabs button{background:var(--card);border:1px solid var(--grid);color:var(--muted);padding:9px 18px;border-radius:999px;font:600 13px "Segoe UI";cursor:pointer}
.tabs button.on{background:var(--gold);color:#0B0D10;border-color:var(--gold)}
.tools{display:flex;align-items:flex-start;gap:10px;margin-bottom:4px}
.tools select{margin-left:auto;min-width:130px}
@media (max-width:1300px){.tabs{display:flex}.c2{grid-column:span 4}.c3,.c4{grid-column:span 6}.c5,.c6,.c7,.c8{grid-column:span 12}.side{display:none}.row>.card{height:var(--h,360px)}}
@media (max-width:760px){.c2,.c3,.c4{grid-column:span 12}}
"""

JS = r"""
const C={bg:'#0B0D10',card:'#12161B',gold:'#D9A441',gold2:'#E8C77A',up:'#1FA67A',teal:'#3CC4C0',down:'#E5484D',text:'#F2EBDD',muted:'#9A968C',grid:'#232932'};
const PAL=[C.gold,C.teal,C.up,C.down,C.gold2,'#8E7CC3','#F28F3B','#5DA9E9'];
const CFGP={displayModeBar:false,responsive:true};
const $=s=>document.querySelector(s);
/* a NEW axis object every time: Plotly writes into the objects it is given, so sharing one would leak 'date' type etc. between charts */
const ax=o=>Object.assign({gridcolor:C.grid,zerolinecolor:C.grid,linecolor:C.grid,automargin:true},o||{});
function lay(o){return Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'Segoe UI,Arial',color:C.text,size:12},margin:{l:48,r:14,t:8,b:36},
  xaxis:ax(),yaxis:ax(),legend:{orientation:'h',y:1.12,x:0,bgcolor:'rgba(0,0,0,0)'},hoverlabel:{bgcolor:C.card,font:{color:C.text}}},o||{});}
const pct=(v,d=1)=>v==null?'–':(v*100).toFixed(d)+'%';
const sgn=v=>v==null?'–':(v>=0?'+':'')+pct(v,2);
const num=(v,d=0)=>v==null?'–':v.toLocaleString(undefined,{maximumFractionDigits:d,minimumFractionDigits:d});
const big=v=>v>=1e12?(v/1e12).toFixed(2)+'T':v>=1e9?(v/1e9).toFixed(1)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':num(v);
function med(a){a=a.filter(x=>x!=null).sort((x,y)=>x-y);if(!a.length)return null;const m=a.length>>1;return a.length%2?a[m]:(a[m-1]+a[m])/2;}
const has=k=>D[k]!==undefined&&D[k]!==null;

/* ---------- navigation (page 2 is drawn the first time it is opened, so every chart gets its real size) ---------- */
let P2=false;
function resizeAll(root){root.querySelectorAll('.js-plotly-plot').forEach(el=>{try{Plotly.Plots.resize(el)}catch(e){}});}
function go(id){document.querySelectorAll('.page').forEach(p=>p.classList.toggle('on',p.id===id));
  document.querySelectorAll('[data-p]').forEach(b=>b.classList.toggle('on',b.dataset.p===id));
  if(id==='p2'&&!P2){P2=true;initP2();}
  window.scrollTo(0,0);requestAnimationFrame(()=>resizeAll($('#'+id)));}
document.querySelectorAll('[data-p]').forEach(b=>b.onclick=()=>go(b.dataset.p));

/* ---------- Page 1 ---------- */
let PER='r12',SEC='All',LIQ='all';
const PN={r1:'1 month',r3:'3 months',r6:'6 months',r12:'12 months'}, VK={r1:'v1',r3:'v3',r6:'v6',r12:'v12'};
function spark(el,y,color){Plotly.newPlot(el,[{y:y,type:'scatter',mode:'lines',line:{color:color,width:2},fill:'tozeroy',fillcolor:color+'22',hoverinfo:'skip'}],
  {paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',margin:{l:0,r:0,t:0,b:0},xaxis:{visible:false},yaxis:{visible:false}},{staticPlot:true});}
function idxCards(){
  const dts=D.idx.dates, box=$('#idxcards'); box.innerHTML='';
  Object.keys(D.idx).filter(k=>k!=='dates').slice(0,3).forEach((k,i)=>{
    const s=D.idx[k]; let j=s.length-1; while(j>0&&s[j]==null)j--;
    const ref=new Date(dts[j]); ref.setMonth(ref.getMonth()-1);
    let r=j; while(r>0&&new Date(dts[r])>ref)r--; const ch=s[j]/s[r]-1;
    const el=document.createElement('div');el.className='card kpi c2 '+(ch>=0?'up':'down');
    el.innerHTML=`<div class="l">${k}</div><div class="v">${num(s[j],2)}</div><div class="d ${ch>=0?'pos':'neg'}">${ch>=0?'▲':'▼'} ${sgn(ch)} <span style="color:var(--muted);font-weight:400">1M</span></div><div class="spark" id="sp${i}"></div>`;
    box.appendChild(el); spark('sp'+i,s.slice(Math.max(0,j-250),j+1).filter(x=>x!=null),ch>=0?C.up:C.down);});
}
/* filters: period + liquidity decide the pool of companies; sector narrows it further */
function liqSet(){if(LIQ==='all')return null;const vk=VK[PER];
  return new Set(D.ret.filter(r=>r[vk]>0).sort((a,b)=>b[vk]-a[vk]).slice(0,+LIQ).map(r=>r.s));}
function pool(){const L=liqSet();return D.ret.filter(r=>r[PER]!=null&&(!L||L.has(r.s)));}      // all sectors
function rows(){return pool().filter(r=>SEC==='All'||r.sec===SEC);}                              // + sector filter
function rankHtml(list,col){const mx=Math.max(...list.map(r=>Math.abs(r[PER])),1e-9);
  return list.map((r,i)=>`<div class="rk"><i>${i+1}</i><b title="${r.d}">${r.s}</b><div class="t"><span style="width:${Math.max(4,Math.abs(r[PER])/mx*100)}%;background:${col}"></span></div><em style="color:${col}">${sgn(r[PER])}</em></div>`).join('')||'<div class="hint">No companies match the filters</div>';}
function p1(){
  const vk=VK[PER], RR=rows(), PP=pool(), R=RR.slice().sort((a,b)=>b[PER]-a[PER]);
  /* KPIs follow the filters */
  const tot=RR.reduce((a,r)=>a+(r[vk]||0),0), up=RR.filter(r=>r[PER]>0).length, dn=RR.filter(r=>r[PER]<0).length, m=med(RR.map(r=>r[PER]));
  $('#k_val').textContent=big(tot)+' EGP';$('#k_valp').textContent='traded in the last '+PN[PER];
  $('#k_adv').innerHTML=`<span class="pos">${up}</span><span style="color:var(--muted);font-size:18px"> / </span><span class="neg">${dn}</span>`;$('#k_advp').textContent='rising / falling · '+PN[PER];
  const km=$('#k_med');km.textContent=sgn(m);km.className='v '+(m>=0?'pos':'neg');$('#k_medp').textContent='median company · '+PN[PER];
  $('#nshow').textContent=RR.length+' companies shown';
  $('#gain').innerHTML=rankHtml(R.slice(0,10),C.up); $('#lose').innerHTML=rankHtml(R.slice(-10).reverse(),C.down);
  $('#pname').textContent='Best '+PN[PER]+(SEC==='All'?'':' · '+SEC);
  $('#lname').textContent='Worst '+PN[PER]+(SEC==='All'?'':' · '+SEC);
  /* sector view (all sectors, period + liquidity filters) */
  const bysec={},vsec={};PP.forEach(r=>{(bysec[r.sec]=bysec[r.sec]||[]).push(r[PER]);vsec[r.sec]=(vsec[r.sec]||0)+(r[vk]||0);});
  const sec=Object.entries(bysec).map(([k,v])=>({k,v,n:v.length,m:med(v),adv:v.filter(x=>x>0).length/v.length,val:vsec[k]})).sort((a,b)=>a.m-b.m);
  Plotly.react('secbar',[{type:'bar',orientation:'h',y:sec.map(x=>x.k),x:sec.map(x=>x.m),marker:{color:sec.map(x=>x.m>=0?C.up:C.down)},hovertemplate:'%{y}<br>median %{x:.1%}<extra></extra>'}],
    lay({margin:{l:150,r:14,t:6,b:30},xaxis:ax({tickformat:'.0%'}),yaxis:ax({tickfont:{size:11}})}),CFGP);
  Plotly.react('advbar',[{type:'bar',orientation:'h',name:'Rising',y:sec.map(x=>x.k),x:sec.map(x=>x.adv),marker:{color:C.up},hovertemplate:'%{y}<br>%{x:.0%} rising<extra></extra>'},
    {type:'bar',orientation:'h',name:'Falling or flat',y:sec.map(x=>x.k),x:sec.map(x=>1-x.adv),marker:{color:C.down},hovertemplate:'%{y}<br>%{x:.0%} falling/flat<extra></extra>'}],
    lay({barmode:'stack',margin:{l:150,r:14,t:6,b:30},xaxis:ax({tickformat:'.0%',range:[0,1]}),yaxis:ax({tickfont:{size:11}}),showlegend:false}),CFGP);
  const bx=sec.slice().reverse();
  Plotly.react('secbox',bx.map(x=>({type:'box',y:x.v.map(v=>Math.max(-.8,Math.min(v,1.5))),name:x.k.slice(0,16),boxpoints:false,marker:{color:C.gold},line:{color:C.gold,width:1.4},fillcolor:'rgba(217,164,65,.15)',showlegend:false})),
    lay({margin:{l:48,r:10,t:6,b:100},yaxis:ax({tickformat:'.0%'}),xaxis:ax({tickangle:-40,tickfont:{size:10}})}),CFGP);
  $('#sectb').innerHTML=sec.slice().reverse().map(x=>`<tr><td><b>${x.k}</b></td><td>${x.n}</td><td class="${x.m>=0?'pos':'neg'}" style="font-weight:600">${sgn(x.m)}</td><td>${(x.adv*100).toFixed(0)}%</td><td>${big(x.val)}</td></tr>`).join('');
  /* company views (all filters) */
  Plotly.react('hist',[{type:'histogram',x:RR.map(r=>Math.max(-.8,Math.min(r[PER],1.5))),nbinsx:36,marker:{color:C.gold},hovertemplate:'return %{x:.0%}<br>%{y} companies<extra></extra>'}],
    lay({margin:{l:46,r:14,t:6,b:44},xaxis:ax({tickformat:'.0%',title:'Return (clipped to -80% / +150%)'}),yaxis:ax({title:'Companies'}),
         shapes:[{type:'line',yref:'paper',y0:0,y1:1,x0:0,x1:0,line:{color:C.text,dash:'dash',width:1}}]}),CFGP);
  const TV=RR.filter(r=>r[vk]).sort((a,b)=>b[vk]-a[vk]).slice(0,10).reverse();
  Plotly.react('topv',[{type:'bar',orientation:'h',y:TV.map(r=>r.s),x:TV.map(r=>r[vk]),marker:{color:TV.map(r=>r[PER]>=0?C.up:C.down)},customdata:TV.map(r=>[r.d,r[PER]]),
    hovertemplate:'%{y} · %{customdata[0]}<br>%{x:,.0f} EGP<br>return %{customdata[1]:.1%}<extra></extra>'}],lay({margin:{l:60,r:14,t:6,b:30}}),CFGP);
  const SC=RR.filter(r=>r[vk]>0);
  Plotly.react('scat',[{type:'scatter',mode:'markers',x:SC.map(r=>r[vk]),y:SC.map(r=>Math.max(-.9,Math.min(r[PER],3))),text:SC.map(r=>r.s+' · '+r.d),
    marker:{size:8,opacity:.75,color:SC.map(r=>r[PER]),colorscale:[[0,C.down],[.35,'#2a2f36'],[1,C.up]],cmid:0},hovertemplate:'%{text}<br>traded %{x:,.0f}<br>return %{y:.1%}<extra></extra>'}],
    lay({margin:{l:55,r:14,t:6,b:44},xaxis:ax({type:'log',title:'Value traded (log scale)'}),yaxis:ax({tickformat:'.0%',title:'Return'})}),CFGP);
  const TM=RR.filter(r=>r[vk]>0), secs_=[...new Set(TM.map(r=>r.sec))];
  Plotly.react('tree',[{type:'treemap',labels:['Market',...secs_,...TM.map(r=>r.s)],parents:['',...secs_.map(_=>'Market'),...TM.map(r=>r.sec)],
    values:[0,...secs_.map(_=>0),...TM.map(r=>r[vk])],branchvalues:'remainder',
    marker:{colors:[0,...secs_.map(_=>0),...TM.map(r=>Math.max(-.5,Math.min(r[PER],.8)))],colorscale:[[0,C.down],[.4,'#2a2f36'],[1,C.up]],cmid:0,line:{color:C.bg,width:1}},
    text:['',...secs_.map(_=>''),...TM.map(r=>sgn(r[PER]))],textinfo:'label+text',hovertemplate:'%{label}<br>%{text}<extra></extra>',pathbar:{visible:false}}],
    lay({margin:{l:4,r:4,t:4,b:4}}),CFGP);
  const vs={};PP.forEach(r=>{const v=r[vk];if(v)vs[r.sec]=(vs[r.sec]||0)+v;});
  let ve=Object.entries(vs).sort((a,b)=>b[1]-a[1]);const top=ve.slice(0,7),rest=ve.slice(7).reduce((a,b)=>a+b[1],0);if(rest)top.push(['Others',rest]);
  Plotly.react('donut',[{type:'pie',labels:top.map(x=>x[0]),values:top.map(x=>x[1]),hole:.62,sort:false,textinfo:'none',marker:{colors:PAL,line:{color:C.bg,width:2}},hovertemplate:'%{label}<br>%{value:,.0f} EGP<br>%{percent}<extra></extra>'}],
    lay({margin:{l:6,r:6,t:6,b:6},legend:{orientation:'v',x:1,y:.5,font:{size:11}},annotations:[{text:'<b>'+big(ve.reduce((a,b)=>a+b[1],0))+'</b><br><span style="font-size:11px;color:#9A968C">traded</span>',showarrow:false,font:{size:18,color:C.gold2}}]}),CFGP);
}
function perfChart(){
  const keys=Object.keys(D.idx).filter(k=>k!=='dates').slice(0,3);
  const tr=keys.map((k,i)=>{const s=D.idx[k];let b=s.findIndex(x=>x!=null);
    return {type:'scatter',mode:'lines',name:k,x:D.idx.dates,y:s.map(x=>x==null?null:x/s[b]*100),line:{color:PAL[i],width:2.4},connectgaps:true};});
  Plotly.react('perf',tr,lay({margin:{l:55,r:14,t:6,b:30},hovermode:'x unified',legend:{orientation:'h',x:1,xanchor:'right',y:1.07},yaxis:ax({title:'Rebased to 100'}),
    xaxis:ax({rangeselector:{bgcolor:C.card,activecolor:C.gold,font:{color:C.text},buttons:[{count:1,label:'1M',step:'month',stepmode:'backward'},{count:3,label:'3M',step:'month',stepmode:'backward'},{count:6,label:'6M',step:'month',stepmode:'backward'},{count:1,label:'1Y',step:'year',stepmode:'backward'},{step:'all',label:'All'}]}})}),CFGP);
  const dd=keys.map((k,i)=>{let mx=-Infinity;const y=D.idx[k].map(v=>{if(v==null)return null;mx=Math.max(mx,v);return v/mx-1;});
    return {type:'scatter',mode:'lines',name:k,x:D.idx.dates,y:y,line:{color:PAL[i],width:1.8},connectgaps:true,hovertemplate:'%{y:.1%}'};});
  Plotly.react('dd',dd,lay({margin:{l:55,r:14,t:6,b:30},hovermode:'x unified',legend:{orientation:'h',x:1,xanchor:'right',y:1.12},yaxis:ax({tickformat:'.0%'})}),CFGP);
}
function macroCharts(){
  Plotly.react('fx',[{type:'scatter',mode:'lines',x:D.macro.m,y:D.macro.usd,name:'USD/EGP',line:{color:C.gold,width:2.6}},
    {type:'scatter',mode:'lines',x:D.macro.m,y:D.macro.policy,name:'Policy rate %',yaxis:'y2',line:{color:C.teal,width:2}}],
    lay({margin:{l:46,r:46,t:6,b:30},yaxis2:{overlaying:'y',side:'right',showgrid:false,ticksuffix:'%'},hovermode:'x unified'}),CFGP);
  Plotly.react('breadth',[{type:'bar',x:D.breadth.m,y:D.breadth.v,marker:{color:D.breadth.v.map(v=>v>=.5?C.up:C.down)},hovertemplate:'%{x|%b %Y}<br>%{y:.0%} rose<extra></extra>'}],
    lay({yaxis:ax({tickformat:'.0%',range:[0,1]}),shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:.5,y1:.5,line:{color:C.gold,dash:'dash',width:1}}]}),CFGP);
  const ys=[...new Set(D.seas.y)].sort(),mn=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const z=ys.map(y=>mn.map((_,k)=>{const i=D.seas.y.findIndex((yy,j)=>yy===y&&D.seas.m[j]===k+1);return i<0?null:D.seas.v[i];}));
  Plotly.react('infl',[{type:'scatter',mode:'lines',x:D.macro.m,y:D.macro.infl,fill:'tozeroy',fillcolor:C.teal+'22',line:{color:C.teal,width:2.6},hovertemplate:'%{x|%b %Y}<br>%{y:.1f}%<extra></extra>'}],lay({yaxis:ax({ticksuffix:'%'})}),CFGP);
  Plotly.react('seas',[{type:'heatmap',z:z,x:mn,y:ys.map(String),zmid:0,colorscale:[[0,C.down],[.5,'#1b2027'],[1,C.up]],showscale:false,hovertemplate:'%{y} %{x}<br>%{z:.1%}<extra></extra>'}],
    lay({margin:{l:44,r:10,t:6,b:30},yaxis:ax({autorange:'reversed',type:'category'})}),CFGP);
}
function company(){
  const s=$('#csel').value,P=D.prices[s]; if(!P)return;
  const info=D.ret.find(r=>r.s===s)||{};$('#ctitle').textContent=s+' · '+(info.d||'')+(info.sec?'  ('+info.sec+')':'');
  Plotly.react('cplot',[{type:'candlestick',x:P.d,open:P.o,high:P.h,low:P.l,close:P.c,increasing:{line:{color:C.up}},decreasing:{line:{color:C.down}},name:s,xaxis:'x',yaxis:'y'},
    {type:'bar',x:P.d,y:P.v,marker:{color:C.gold},name:'Volume',xaxis:'x',yaxis:'y2',opacity:.8}],
    lay({margin:{l:55,r:14,t:6,b:30},showlegend:false,xaxis:ax({rangeslider:{visible:false}}),yaxis:ax({domain:[.3,1]}),yaxis2:ax({domain:[0,.22]})}),CFGP);
}
function setSeg(id,key){document.querySelectorAll('#'+id+' button').forEach(x=>x.classList.toggle('on',x.dataset.k===key));}
function resetP1(){PER='r12';SEC='All';LIQ='all';setSeg('per','r12');$('#secsel').value='All';$('#liqsel').value='all';p1();}
function initP1(){
  const k=D.kpi;
  $('#k_last').textContent=k.last_day;
  idxCards(); perfChart(); macroCharts();
  const secs=[...new Set(D.ret.map(r=>r.sec))].sort();$('#secsel').innerHTML='<option>All</option>'+secs.map(s=>`<option>${s}</option>`).join('');
  $('#secsel').onchange=e=>{SEC=e.target.value;p1();};
  $('#liqsel').onchange=e=>{LIQ=e.target.value;p1();};
  document.querySelectorAll('#per button').forEach(b=>b.onclick=()=>{PER=b.dataset.k;setSeg('per',PER);p1();});
  $('#reset1').onclick=resetP1;
  const syms=Object.keys(D.prices).sort();$('#csel').innerHTML=syms.map(s=>`<option ${s==='COMI'?'selected':''}>${s}</option>`).join('');$('#csel').onchange=company;
  p1();company();
}

/* ---------- Page 2 ---------- */
function initP2(){
  const k=D.kpi;
  $('#m_best').textContent=k.best_model;$('#m_auc').textContent=k.auc.toFixed(3);$('#m_acc').textContent=pct(k.accuracy);$('#m_f1').textContent=k.f1.toFixed(3);
  $('#m_prec').textContent=pct(k.precision);$('#m_rec').textContent=pct(k.recall);
  $('#m_base').textContent='guessing "up" always gives '+pct(k.base_rate);
  const MET={roc_auc:'ROC AUC',accuracy:'Accuracy',f1:'F1 score',precision:'Precision',recall:'Recall',cv_auc:'CV AUC (training)'};
  $('#metsel').innerHTML=Object.entries(MET).map(([a,b])=>`<option value="${a}">${b}</option>`).join('');
  const drawM=()=>{const key=$('#metsel').value,M=D.models.filter(m=>m[key]!=null).sort((a,b)=>a[key]-b[key]),ref=key==='roc_auc'||key==='cv_auc'?.5:null,mx=Math.max(...M.map(m=>m[key]));
    Plotly.react('mcmp',[{type:'bar',orientation:'h',y:M.map(m=>m.model),x:M.map(m=>m[key]),marker:{color:M.map(m=>m.model===k.best_model?C.gold:C.teal)},text:M.map(m=>m[key].toFixed(3)),textposition:'outside',cliponaxis:false,hovertemplate:'%{y}<br>'+MET[key]+' %{x:.3f}<extra></extra>'}],
      lay({margin:{l:130,r:44,t:6,b:30},xaxis:ax({range:[Math.max(0,Math.min(...M.map(m=>m[key]))-.08),mx+.06]}),shapes:ref?[{type:'line',yref:'paper',y0:0,y1:1,x0:ref,x1:ref,line:{color:C.down,dash:'dash',width:1}}]:[]}),CFGP);};
  $('#metsel').onchange=drawM;drawM();
  const tr=[{type:'scatter',mode:'lines',x:[0,1],y:[0,1],line:{color:C.muted,dash:'dash'},name:'random',hoverinfo:'skip'}];
  Object.entries(D.roc).slice(0,5).forEach(([n,v],i)=>tr.push({type:'scatter',mode:'lines',name:n,x:v.fpr,y:v.tpr,line:{color:PAL[i],width:n===k.best_model?3.4:1.6}}));
  Plotly.react('roc',tr,lay({xaxis:ax({title:'False positive rate'}),yaxis:ax({title:'True positive rate'}),legend:{orientation:'h',y:-.28,font:{size:10}},margin:{l:50,r:14,t:6,b:70}}),CFGP);
  const cm=D.cm;Plotly.react('cm',[{type:'heatmap',z:cm,x:['Predicted down','Predicted up'],y:['Real down','Real up'],colorscale:[[0,'#1b2027'],[1,C.gold]],showscale:false,
    text:cm.map(r=>r.map(String)),texttemplate:'%{text}',textfont:{size:24,color:C.text},hoverinfo:'skip'}],lay({margin:{l:80,r:10,t:6,b:40},yaxis:ax({autorange:'reversed'})}),CFGP);
  const I=D.imp.slice(0,12).reverse();
  Plotly.react('imp',[{type:'bar',orientation:'h',y:I.map(x=>x.feature),x:I.map(x=>x.importance),marker:{color:C.gold},hovertemplate:'%{y}<br>%{x:.4f}<extra></extra>'}],lay({margin:{l:110,r:14,t:6,b:30}}),CFGP);
  const B=D.bt,nm={top20:'Model top 20%',market:'All stocks',bottom20:'Model bottom 20%'},cl={top20:C.up,market:C.gold,bottom20:C.down};
  Plotly.react('bt',['top20','market','bottom20'].map(c=>({type:'scatter',mode:'lines',name:nm[c],x:B.m,y:B[c],line:{color:cl[c],width:2.8}})),lay({yaxis:ax({tickformat:'.0%'}),hovermode:'x unified'}),CFGP);
  Plotly.react('prob',[{type:'histogram',x:D.probs.down,name:'Went down',marker:{color:C.down},opacity:.7,nbinsx:30,histnorm:'probability density'},{type:'histogram',x:D.probs.up,name:'Went up',marker:{color:C.up},opacity:.7,nbinsx:30,histnorm:'probability density'}],
    lay({barmode:'overlay',xaxis:ax({title:'Predicted probability of rising'})}),CFGP);
  extraP2();
  /* company lookup + filters */
  const ps=D.pred.slice().sort((a,b)=>a.s.localeCompare(b.s));
  $('#psel').innerHTML=ps.map(p=>`<option value="${p.s}">${p.s} · ${p.d.slice(0,28)}</option>`).join('');$('#psel').onchange=look;
  const secs=[...new Set(D.pred.map(p=>p.sec))].sort();$('#psec').innerHTML='<option>All sectors</option>'+secs.map(s=>`<option>${s}</option>`).join('');
  $('#psec').onchange=pfilt;$('#pq').oninput=tbl;
  $('#pmin').oninput=e=>{PMIN=e.target.value/100;$('#pminv').textContent=(PMIN*100).toFixed(0)+'%';pfilt();};
  document.querySelectorAll('#psig button').forEach(b=>b.onclick=()=>{PSIG=b.dataset.k;setSeg('psig',PSIG);pfilt();});
  $('#reset2').onclick=()=>{PSIG='All';PMIN=0;setSeg('psig','All');$('#psec').value='All sectors';$('#pmin').value=0;$('#pminv').textContent='0%';$('#pq').value='';pfilt();};
  look();pfilt();
  $('#pmonth').textContent=k.prediction_month;
}
/* extra model-quality charts */
function extraP2(){
  if(has('dec')){const d=D.dec;
    Plotly.react('calib',[{type:'scatter',mode:'lines',x:[0,1],y:[0,1],line:{color:C.muted,dash:'dash'},hoverinfo:'skip',name:'perfect'},
      {type:'scatter',mode:'lines+markers',x:d.p,y:d.up,name:'Model',line:{color:C.gold,width:2.6},marker:{size:9},text:d.n,hovertemplate:'predicted %{x:.1%}<br>really rose %{y:.1%}<br>%{text} company-months<extra></extra>'}],
      lay({xaxis:ax({title:'Average predicted probability (10 equal groups)',tickformat:'.0%',range:[Math.min(...d.p,...d.up)-.05,Math.max(...d.p,...d.up)+.05]}),
           yaxis:ax({title:'Share that really rose',tickformat:'.0%',range:[Math.min(...d.p,...d.up)-.05,Math.max(...d.p,...d.up)+.05]}),showlegend:false,margin:{l:58,r:14,t:6,b:46}}),CFGP);
    Plotly.react('decile',[{type:'bar',x:d.p.map((_,i)=>'G'+(i+1)),y:d.ret,marker:{color:d.ret.map(v=>v>=0?C.up:C.down)},hovertemplate:'group %{x}<br>avg next-month return %{y:.2%}<extra></extra>'}],
      lay({xaxis:ax({title:'Model groups: G1 = least likely to rise, G10 = most likely'}),yaxis:ax({tickformat:'.1%'}),margin:{l:58,r:14,t:6,b:46}}),CFGP);}
  if(has('cv')){Plotly.react('cvbox',Object.entries(D.cv).map(([n,v],i)=>({type:'box',y:v,name:n,marker:{color:PAL[i%8]},boxpoints:'all',jitter:.4,pointpos:0,showlegend:false})),
      lay({margin:{l:48,r:10,t:6,b:100},xaxis:ax({tickangle:-40,tickfont:{size:10}}),yaxis:ax({title:'CV AUC'}),shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:.5,y1:.5,line:{color:C.down,dash:'dash',width:1}}]}),CFGP);}
  const G=D.models.filter(m=>m.gap!=null).sort((a,b)=>a.gap-b.gap);
  Plotly.react('gap',[{type:'bar',x:G.map(m=>m.model),y:G.map(m=>m.gap),marker:{color:G.map(m=>m.gap>.15?C.down:C.teal)},hovertemplate:'%{x}<br>train − test AUC = %{y:.3f}<extra></extra>'}],
    lay({margin:{l:48,r:10,t:6,b:100},xaxis:ax({tickangle:-40,tickfont:{size:10}}),yaxis:ax({title:'Train AUC − test AUC'}),shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:.15,y1:.15,line:{color:C.gold,dash:'dash',width:1}}]}),CFGP);
}
function look(){const p=D.pred.find(x=>x.s===$('#psel').value);if(!p)return;const col=p.p>=.55?C.up:p.p<.45?C.down:C.gold2;
  $('#pbig').innerHTML=`<span style="color:${col}">${pct(p.p)}</span>`;$('#pinfo').innerHTML=`<b>${p.s}</b> · ${p.d}<br><span style="color:var(--muted)">${p.sec}</span><br><span class="pill ${p.sig}">${p.sig}</span>`;
  Plotly.react('gauge',[{type:'indicator',mode:'gauge',value:p.p*100,gauge:{shape:'angular',axis:{range:[0,100],tickcolor:C.muted},bar:{color:col,thickness:.35},bgcolor:'#1b2027',borderwidth:0,
    steps:[{range:[0,45],color:'#2a1517'},{range:[45,55],color:'#2b2412'},{range:[55,100],color:'#10261f'}],threshold:{line:{color:C.text,width:2},value:50}}}],
    {paper_bgcolor:'rgba(0,0,0,0)',margin:{l:20,r:20,t:10,b:0},font:{color:C.text}},CFGP);}
let SORT={k:'p',d:-1},PSIG='All',PMIN=0;
const r12m={};D.ret.forEach(r=>r12m[r.s]=r.r12);
function pf(){const sc=$('#psec').value;return D.pred.filter(p=>(sc==='All sectors'||p.sec===sc)&&(PSIG==='All'||p.sig===PSIG)&&p.p>=PMIN);}
function prank(list,col){return list.map((p,i)=>`<div class="rk"><i>${i+1}</i><b title="${p.d}">${p.s}</b><div class="t"><span style="width:${Math.max(4,p.p*100)}%;background:${col}"></span></div><em style="color:${col}">${pct(p.p)}</em></div>`).join('')||'<div class="hint">No companies match the filters</div>';}
function pfilt(){
  const F=pf().slice().sort((a,b)=>b.p-a.p);
  $('#ptop').innerHTML=prank(F.slice(0,10),C.up);$('#pbot').innerHTML=prank(F.slice(-10).reverse(),C.down);
  const cnt={Strong:0,Neutral:0,Weak:0};F.forEach(p=>cnt[p.sig]=(cnt[p.sig]||0)+1);
  $('#s_n').textContent=F.length;$('#s_avg').textContent=F.length?pct(F.reduce((a,p)=>a+p.p,0)/F.length):'–';$('#s_str').textContent=cnt.Strong;$('#s_weak').textContent=cnt.Weak;
  $('#nshow2').textContent=F.length+' companies shown';
  const lbl=Object.keys(cnt).filter(x=>cnt[x]),colr={Strong:C.up,Neutral:C.gold,Weak:C.down};
  Plotly.react('psplit',[{type:'pie',labels:lbl,values:lbl.map(x=>cnt[x]),hole:.62,sort:false,marker:{colors:lbl.map(x=>colr[x]),line:{color:C.bg,width:2}},textinfo:'label+value',
    hovertemplate:'%{label}: %{value} companies (%{percent})<extra></extra>'}],lay({margin:{l:6,r:6,t:6,b:6},showlegend:false,annotations:[{text:'<b>'+F.length+'</b><br><span style="font-size:11px;color:#9A968C">companies</span>',showarrow:false,font:{size:22,color:C.gold2}}]}),CFGP);
  const S=F.filter(p=>r12m[p.s]!=null);
  Plotly.react('pscat',[{type:'scatter',mode:'markers',x:S.map(p=>Math.max(-.9,Math.min(r12m[p.s],4))),y:S.map(p=>p.p),text:S.map(p=>p.s+' · '+p.d),
    marker:{size:9,opacity:.8,color:S.map(p=>p.p),colorscale:[[0,C.down],[.5,'#2a2f36'],[1,C.up]],cmin:.2,cmax:.8},hovertemplate:'%{text}<br>12M return %{x:.0%}<br>prob. up %{y:.1%}<extra></extra>'}],
    lay({margin:{l:55,r:14,t:6,b:44},xaxis:ax({tickformat:'.0%',title:'Return over the last 12 months'}),yaxis:ax({tickformat:'.0%',title:'Predicted probability of rising'}),
      shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:.5,y1:.5,line:{color:C.gold,dash:'dash',width:1}}]}),CFGP);
  const bs={};F.forEach(p=>(bs[p.sec]=bs[p.sec]||[]).push(p.p));const B=Object.entries(bs).map(([a,v])=>[a,v.reduce((x,y)=>x+y,0)/v.length]).sort((a,b)=>a[1]-b[1]);
  Plotly.react('psecbar',[{type:'bar',orientation:'h',y:B.map(x=>x[0]),x:B.map(x=>x[1]),marker:{color:B.map(x=>x[1]>=.55?C.up:x[1]<.45?C.down:C.gold)},hovertemplate:'%{y}<br>%{x:.1%}<extra></extra>'}],
    lay({margin:{l:150,r:14,t:6,b:30},xaxis:ax({tickformat:'.0%',range:[.3,.7]}),yaxis:ax({tickfont:{size:11}}),shapes:[{type:'line',yref:'paper',y0:0,y1:1,x0:.5,x1:.5,line:{color:C.text,dash:'dash',width:1}}]}),CFGP);
  tbl();}
function tbl(){const q=$('#pq').value.toLowerCase();
  let L=pf().filter(p=>p.s.toLowerCase().includes(q)||p.d.toLowerCase().includes(q));
  L.sort((a,b)=>(typeof a[SORT.k]==='string'?a[SORT.k].localeCompare(b[SORT.k]):a[SORT.k]-b[SORT.k])*SORT.d);
  $('#ptb').innerHTML=L.map(p=>`<tr><td><b>${p.s}</b></td><td>${p.d}</td><td>${p.sec}</td><td>${num(p.close,2)}</td><td style="font-weight:600;color:${p.p>=.55?C.up:p.p<.45?C.down:C.gold2}">${pct(p.p)}</td><td><span class="pill ${p.sig}">${p.sig}</span></td></tr>`).join('');
  $('#pcount').textContent=L.length+' companies';}
document.querySelectorAll('#ptbl th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;SORT={k:k,d:SORT.k===k?-SORT.d:-1};tbl();});
initP1();
"""

BODY = r"""
<div class="app">
<aside class="side"><div class="logo">EGX<small>The Egyptian Exchange</small></div>
 <div class="nav"><button class="on" data-p="p1">▦&nbsp; Market overview</button><button data-p="p2">★&nbsp; ML results</button></div>
 <div class="foot">INVEST · ANALYZE · GROW</div></aside>
<main>
<header><div><h1>EGX <span>INSIGHTS</span></h1><div class="sub">Egyptian Stock Exchange &nbsp;|&nbsp; Market Intelligence &amp; Analytics</div></div>
 <div class="chip">Last trading day<b id="k_last"></b></div></header>

<!-- =================================== PAGE 1 =================================== -->
<div class="tabs"><button class="on" data-p="p1">Market overview</button><button data-p="p2">ML results</button></div>
<section class="page on" id="p1">
 <div class="filters"><div class="bar">
   <div class="fg"><label>Period</label><div class="seg" id="per"><button data-k="r1">1M</button><button data-k="r3">3M</button><button data-k="r6">6M</button><button class="on" data-k="r12">1Y</button></div></div>
   <div class="fg"><label>Sector</label><select id="secsel"></select></div>
   <div class="fg"><label>Companies</label><select id="liqsel"><option value="all">All companies</option><option value="100">Top 100 by value traded</option><option value="50">Top 50 by value traded</option><option value="30">Top 30 by value traded</option></select></div>
   <button class="btn" id="reset1">Reset</button><span class="shown" id="nshow"></span></div></div>

 <div class="row kp">
  <div id="idxcards"></div>
  <div class="card kpi c2"><div class="l">Value traded</div><div class="v" id="k_val"></div><div class="d" style="color:var(--muted)" id="k_valp"></div></div>
  <div class="card kpi teal c2"><div class="l">Rising / falling</div><div class="v" id="k_adv"></div><div class="d" style="color:var(--muted)" id="k_advp"></div></div>
  <div class="card kpi c2"><div class="l">Median return</div><div class="v" id="k_med"></div><div class="d" style="color:var(--muted)" id="k_medp"></div></div>
 </div>

 <div class="sec">Market pulse</div>
 <div class="row" style="--h:400px">
  <div class="card c8"><h3>Market performance</h3><div class="hint">The three EGX indices rebased to 100. Use the buttons to zoom</div><div id="perf" class="plot"></div></div>
  <div class="card c4"><h3>Sector performance</h3><div class="hint">Median return of the companies in each sector</div><div id="secbar" class="plot"></div></div>
 </div>
 <div class="row" style="--h:310px">
  <div class="card c6"><h3>Index drawdown</h3><div class="hint">How far each index sits below its previous peak</div><div id="dd" class="plot"></div></div>
  <div class="card c6"><h3>Market breadth</h3><div class="hint">Share of stocks that rose in each month</div><div id="breadth" class="plot"></div></div>
 </div>

 <div class="sec">Winners and losers</div>
 <div class="row" style="--h:400px">
  <div class="card c4"><h3>Top 10 gainers</h3><div class="hint" id="pname"></div><div class="rank" id="gain"></div></div>
  <div class="card c4"><h3>Top 10 losers</h3><div class="hint" id="lname"></div><div class="rank" id="lose"></div></div>
  <div class="card c4"><h3>Value traded by sector</h3><div class="hint">Share of the money traded in the period</div><div id="donut" class="plot"></div></div>
 </div>
 <div class="row" style="--h:430px">
  <div class="card c8"><h3>Market map</h3><div class="hint">Box size = value traded, colour = return. Hover for details</div><div id="tree" class="plot"></div></div>
  <div class="card c4"><h3>How returns are spread</h3><div class="hint">Number of companies per return bucket</div><div id="hist" class="plot"></div></div>
 </div>

 <div class="sec">Where the money goes</div>
 <div class="row" style="--h:350px">
  <div class="card c4"><h3>Most traded companies</h3><div class="hint">Top 10 by value traded</div><div id="topv" class="plot"></div></div>
  <div class="card c4"><h3>Return vs money traded</h3><div class="hint">Each dot is a company</div><div id="scat" class="plot"></div></div>
  <div class="card c4"><h3>Rising vs falling by sector</h3><div class="hint">Share of companies up or down in the period</div><div id="advbar" class="plot"></div></div>
 </div>
 <div class="row" style="--h:400px">
  <div class="card c7"><h3>Return range by sector</h3><div class="hint">Box = middle 50% of companies, line = median (returns clipped to -80% / +150%)</div><div id="secbox" class="plot"></div></div>
  <div class="card c5"><h3>Sector scorecard</h3><div class="hint">All sectors, same period and company filter</div>
   <div class="scroll"><table><thead><tr><th>Sector</th><th>Cos.</th><th>Median</th><th>Rising</th><th>Traded</th></tr></thead><tbody id="sectb"></tbody></table></div></div>
 </div>

 <div class="sec">Macro backdrop</div>
 <div class="row" style="--h:310px">
  <div class="card c4"><h3>USD / EGP and policy rate</h3><div class="hint">Month-end values</div><div id="fx" class="plot"></div></div>
  <div class="card c4"><h3>Inflation</h3><div class="hint">Headline inflation, year on year</div><div id="infl" class="plot"></div></div>
  <div class="card c4"><h3>Seasonality</h3><div class="hint">Average next-month return by year and month</div><div id="seas" class="plot"></div></div>
 </div>

 <div class="sec">Single company</div>
 <div class="row" style="--h:470px">
  <div class="card c12"><div class="tools"><div><h3 id="ctitle"></h3><div class="hint">Last 18 months: candlesticks and volume. Pick any company</div></div><select id="csel"></select></div><div id="cplot" class="plot"></div></div>
 </div>
</section>

<!-- =================================== PAGE 2 =================================== -->
<section class="page" id="p2">
 <div class="row kp">
  <div class="card kpi c2"><div class="l">Best model</div><div class="v" id="m_best" style="font-size:19px;padding-top:6px;white-space:normal"></div></div>
  <div class="card kpi teal c2"><div class="l">ROC AUC</div><div class="v" id="m_auc"></div></div>
  <div class="card kpi up c2"><div class="l">Accuracy</div><div class="v" id="m_acc"></div><div class="d" style="color:var(--muted);font-size:11px" id="m_base"></div></div>
  <div class="card kpi c2"><div class="l">F1 score</div><div class="v" id="m_f1"></div></div>
  <div class="card kpi teal c2"><div class="l">Precision</div><div class="v" id="m_prec"></div></div>
  <div class="card kpi up c2"><div class="l">Recall</div><div class="v" id="m_rec"></div></div>
 </div>

 <div class="sec">How good is the model?</div>
 <div class="row" style="--h:380px">
  <div class="card c4"><div class="tools"><div><h3>Model comparison</h3><div class="hint">Test period (red line = random guess)</div></div><select id="metsel"></select></div><div id="mcmp" class="plot"></div></div>
  <div class="card c4"><h3>ROC curves</h3><div class="hint">Top models. Higher and to the left is better</div><div id="roc" class="plot"></div></div>
  <div class="card c4"><h3>Confusion matrix</h3><div class="hint">Best model on the test period</div><div id="cm" class="plot"></div></div>
 </div>
 <div class="row" style="--h:340px">
  <div class="card c4"><h3>What drives the predictions</h3><div class="hint">Top 12 features (drop in AUC when shuffled)</div><div id="imp" class="plot"></div></div>
  <div class="card c4"><h3>If we followed the model</h3><div class="hint">Cumulative return: model's top 20% vs all vs bottom 20%</div><div id="bt" class="plot"></div></div>
  <div class="card c4"><h3>Predicted probability</h3><div class="hint">The two curves should separate if the model works</div><div id="prob" class="plot"></div></div>
 </div>
 <div class="row" style="--h:340px">
  <div class="card c6"><h3>Can we trust the probabilities?</h3><div class="hint">Points on the dashed line = predicted chance matches what really happened</div><div id="calib" class="plot"></div></div>
  <div class="card c6"><h3>Return by model group</h3><div class="hint">Stocks sorted into 10 groups by predicted probability. Bars should climb from G1 to G10</div><div id="decile" class="plot"></div></div>
 </div>
 <div class="row" style="--h:340px">
  <div class="card c6"><h3>Stability over time</h3><div class="hint">CV AUC across the time folds. A short box = stable</div><div id="cvbox" class="plot"></div></div>
  <div class="card c6"><h3>Over-fitting check</h3><div class="hint">Train AUC minus test AUC. Red = the model memorised the training period</div><div id="gap" class="plot"></div></div>
 </div>

 <div class="sec">Next-month predictions</div>
 <div class="filters"><div class="bar">
   <div class="fg"><label>Sector</label><select id="psec"></select></div>
   <div class="fg"><label>Signal</label><div class="seg" id="psig"><button class="on" data-k="All">All</button><button data-k="Strong">Strong</button><button data-k="Neutral">Neutral</button><button data-k="Weak">Weak</button></div></div>
   <div class="fg"><label>Min. probability</label><input type="range" id="pmin" min="0" max="80" value="0"><b id="pminv" style="color:var(--gold2);min-width:34px">0%</b></div>
   <button class="btn" id="reset2">Reset</button><span class="shown" id="nshow2"></span></div></div>
 <div class="row kp">
  <div class="card kpi c3"><div class="l">Companies selected</div><div class="v" id="s_n"></div></div>
  <div class="card kpi teal c3"><div class="l">Average probability up</div><div class="v" id="s_avg"></div></div>
  <div class="card kpi up c3"><div class="l">Strong signals</div><div class="v" id="s_str"></div></div>
  <div class="card kpi down c3"><div class="l">Weak signals</div><div class="v" id="s_weak"></div></div>
 </div>
 <div class="row" style="--h:400px">
  <div class="card c4"><h3>Most likely to rise</h3><div class="hint">Top 10 by predicted probability</div><div class="rank" id="ptop"></div></div>
  <div class="card c4"><h3>Least likely to rise</h3><div class="hint">Bottom 10 by predicted probability</div><div class="rank" id="pbot"></div></div>
  <div class="card c4"><h3>Signal split</h3><div class="hint">How many companies get each signal</div><div id="psplit" class="plot"></div></div>
 </div>
 <div class="row" style="--h:420px">
  <div class="card c8"><h3>Prediction vs last 12 months</h3><div class="hint">Do last year's winners look strong again? Each dot is a company</div><div id="pscat" class="plot"></div></div>
  <div class="card c4"><h3>Outlook by sector</h3><div class="hint">Average predicted probability of rising</div><div id="psecbar" class="plot"></div></div>
 </div>
 <div class="row" style="--h:540px">
  <div class="card c4"><h3>Company prediction</h3><div class="hint">Probability of rising in the month after <b id="pmonth"></b></div>
    <select id="psel" style="width:100%;margin:6px 0"></select><div class="big" id="pbig"></div><div id="pinfo"></div><div id="gauge" style="height:170px;margin-top:6px"></div>
    <div class="note">A probability near 50% means the model has no strong opinion. This is a statistical estimate, not investment advice.</div></div>
  <div class="card c8"><div class="tools"><div><h3>All predictions</h3><div class="hint"><span id="pcount"></span> · click a column title to sort</div></div>
     <input type="text" id="pq" placeholder="Search symbol or name" style="margin-left:auto"></div>
    <div class="scroll"><table id="ptbl"><thead><tr><th data-k="s">Symbol</th><th data-k="d">Company</th><th data-k="sec">Sector</th><th data-k="close">Last close</th><th data-k="p">Prob. up</th><th data-k="sig">Signal</th></tr></thead><tbody id="ptb"></tbody></table></div></div>
 </div>
</section>
</main></div>
"""

def build_html(folder=FOLDER):
    from plotly.offline import get_plotlyjs
    folder = Path(folder)
    src = folder / "dashboard_data.json"
    if not src.exists():
        raise SystemExit(f"Missing {src}. Run section 14 of the Part 2 notebook first (it writes dashboard_data.json).")
    data = json.load(open(src, encoding="utf-8"))
    html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>EGX Insights</title><style>" + CSS + "</style></head><body>" + BODY +
            "<script>" + get_plotlyjs() + "</script><script>const D=" + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";" + JS + "</script></body></html>")
    out = folder / "EGX_Dashboard.html"
    out.write_text(html, encoding="utf-8")
    return out

if __name__ == "__main__":
    ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = build_html(ARGS[0] if ARGS else FOLDER)
    print("Dashboard saved:", out.resolve())
    if "--no-open" not in sys.argv:
        webbrowser.open(out.resolve().as_uri())