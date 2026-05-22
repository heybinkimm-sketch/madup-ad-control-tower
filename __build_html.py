import pandas as pd, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")

BASE = r"C:\Users\MADUP\Desktop\회사업무_매드업\광고대시보드"
df = pd.read_excel(os.path.join(BASE, "fintech_raw.xlsx"), sheet_name="raw")
df["date"] = pd.to_datetime(df["date"])
df["m"] = df["date"].dt.strftime("%Y-%m")

NUM = ["광고노출","광고클릭","광고비","앱설치","앱실행","회원가입","계좌개설","첫거래","반복사용","자동이체설정","추천완료"]
KEY = ["m","channel","campaign_objective","creative_format","ad_group"]

g = df.groupby(KEY)[NUM].sum().reset_index()
g.columns = KEY + ["imp","clk","cost","inst","run","reg","acct","ftx","rep","auto","ref"]
for c in ["imp","clk","inst","run","reg","acct","ftx","rep","auto","ref"]:
    g[c] = g[c].astype("int64")
g["cost"] = g["cost"].round(0).astype("int64")

DATA_JSON   = json.dumps(g.to_dict("records"), ensure_ascii=False, separators=(",",":"))
MONTHS_JSON = json.dumps(sorted(df["m"].unique().tolist()))
TOTAL_ROWS  = len(df)

CSS = """
:root{--bg:#f1f5f9;--card:#fff;--hdr:#0f172a;--txt:#1e293b;--muted:#64748b;--blue:#3b82f6;--gap:16px;--r:10px}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--txt)}
.app{max-width:1440px;margin:0 auto;padding:var(--gap)}
header{background:var(--hdr);color:#fff;padding:18px 24px;border-radius:var(--r);margin-bottom:var(--gap);display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}
.hdr-l{display:flex;align-items:center;gap:12px}
.hdr-l h1{font-size:19px;font-weight:700}
.hdr-l p{font-size:12px;opacity:.6;margin-top:2px}
.filters{display:flex;gap:8px;flex-wrap:wrap;align-items:flex-end}
.fg{display:flex;flex-direction:column;gap:3px}
.fg label{font-size:11px;opacity:.65;text-transform:uppercase;letter-spacing:.4px}
.fg select{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);color:#fff;padding:5px 10px;border-radius:6px;font-size:13px;cursor:pointer;min-width:110px}
.fg select option{background:#1e293b;color:#fff}
.btn-r{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);color:#fff;padding:6px 14px;border-radius:6px;cursor:pointer;font-size:13px}
.btn-r:hover{background:rgba(255,255,255,.22)}
.kpi-row{display:grid;grid-template-columns:repeat(5,1fr);gap:var(--gap);margin-bottom:var(--gap)}
.kc{background:var(--card);border-radius:var(--r);padding:18px 20px;box-shadow:0 1px 3px rgba(0,0,0,.08);border-top:3px solid var(--a,var(--blue))}
.kc-lbl{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.4px;margin-bottom:5px}
.kc-val{font-size:24px;font-weight:700;margin-bottom:3px;color:var(--txt)}
.kc-sub{font-size:12px;color:var(--muted)}
.sec{margin-bottom:22px}
.sec-ttl{font-size:14px;font-weight:700;margin-bottom:12px;border-left:3px solid var(--blue);padding-left:10px}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap)}
.g3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:var(--gap)}
.cc{background:var(--card);border-radius:var(--r);padding:20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.cc h3{font-size:12px;font-weight:600;color:var(--muted);margin-bottom:14px;text-transform:uppercase;letter-spacing:.3px}
.cc canvas{height:240px!important;max-height:240px}
.funnel-wrap{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap);margin-bottom:22px}
.funnel-box{background:var(--card);border-radius:var(--r);padding:20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.funnel-box h3{font-size:12px;font-weight:600;color:var(--muted);margin-bottom:16px;text-transform:uppercase;letter-spacing:.3px}
#fs{display:flex;flex-direction:column;align-items:center;gap:0}
.fs-row{display:flex;justify-content:center;width:100%}
.fs-bar{display:flex;align-items:center;justify-content:space-between;padding:8px 14px;border-radius:5px;color:#fff;font-size:13px;transition:width .4s}
.fs-label{font-weight:600}
.fs-r{display:flex;gap:8px;font-size:12px;opacity:.85}
.fs-arrow{font-size:11px;color:#94a3b8;text-align:center;padding:2px 0;line-height:1}
.tbl-wrap{background:var(--card);border-radius:var(--r);padding:20px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13px;white-space:nowrap}
th{padding:9px 12px;border-bottom:2px solid #e2e8f0;color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.3px;cursor:pointer;user-select:none;text-align:right;font-weight:600}
th:first-child,th:nth-child(2){text-align:left}
th:hover{color:var(--txt)}
td{padding:9px 12px;border-bottom:1px solid #f1f5f9;text-align:right}
td:first-child,td:nth-child(2){text-align:left}
tr:hover td{background:#f8fafc}
tr:last-child td{border-bottom:none}
.tag{display:inline-block;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;color:#fff}
footer{text-align:center;padding:16px;color:var(--muted);font-size:12px;margin-top:4px}
@media(max-width:1024px){.kpi-row{grid-template-columns:repeat(3,1fr)}.g2,.g3,.funnel-wrap{grid-template-columns:1fr}}
"""

BODY = """
<div class="app">
<header>
  <div class="hdr-l">
    <span style="font-size:30px">💳</span>
    <div><h1>핀테크 광고 성과 대시보드</h1><p id="sub">2025년 전체 · 로딩 중…</p></div>
  </div>
  <div class="filters">
    <div class="fg"><label>채널</label>
      <select id="f-ch" onchange="refresh()"><option value="">전체</option><option>구글</option><option>네이버검색</option><option>페이스북</option></select></div>
    <div class="fg"><label>캠페인목적</label>
      <select id="f-obj" onchange="refresh()"><option value="">전체</option><option>회원가입</option><option>계좌개설</option></select></div>
    <div class="fg"><label>소재형식</label>
      <select id="f-fmt" onchange="refresh()"><option value="">전체</option><option>이미지</option><option>영상</option><option>브랜드키워드</option><option>일반키워드</option></select></div>
    <div class="fg"><label>그룹</label>
      <select id="f-grp" onchange="refresh()"><option value="">전체</option><option>논타겟</option><option>리타겟</option></select></div>
    <button class="btn-r" onclick="resetF()">초기화</button>
  </div>
</header>

<div class="kpi-row">
  <div class="kc" style="--a:#3b82f6"><div class="kc-lbl">총 광고비</div><div class="kc-val" id="k-cost">-</div><div class="kc-sub" id="k-cost2">-</div></div>
  <div class="kc" style="--a:#8b5cf6"><div class="kc-lbl">총 앱설치</div><div class="kc-val" id="k-inst">-</div><div class="kc-sub" id="k-inst2">-</div></div>
  <div class="kc" style="--a:#6366f1"><div class="kc-lbl">총 회원가입</div><div class="kc-val" id="k-reg">-</div><div class="kc-sub" id="k-reg2">-</div></div>
  <div class="kc" style="--a:#0ea5e9"><div class="kc-lbl">총 계좌개설</div><div class="kc-val" id="k-acct">-</div><div class="kc-sub" id="k-acct2">-</div></div>
  <div class="kc" style="--a:#10b981"><div class="kc-lbl">계좌CPA</div><div class="kc-val" id="k-acpa">-</div><div class="kc-sub" id="k-acpa2">-</div></div>
</div>

<div class="sec"><div class="sec-ttl">월별 추이</div>
  <div class="g2">
    <div class="cc"><h3>월별 광고비 & 핵심 전환</h3><canvas id="c-trend"></canvas></div>
    <div class="cc"><h3>채널별 계좌CPA 월별 추이</h3><canvas id="c-cpa-trend"></canvas></div>
  </div>
</div>

<div class="funnel-wrap">
  <div class="funnel-box"><h3>전환 퍼널 (광고클릭 = 100%)</h3><div id="fs"></div></div>
  <div class="cc"><h3>채널별 CPA 비교</h3><canvas id="c-ch-cpa"></canvas></div>
</div>

<div class="sec"><div class="sec-ttl">세그먼트 분석</div>
  <div class="g3">
    <div class="cc"><h3>소재형식별 광고비</h3><canvas id="c-fmt-cost"></canvas></div>
    <div class="cc"><h3>소재형식별 계좌CPA</h3><canvas id="c-fmt-cpa"></canvas></div>
    <div class="cc"><h3>논타겟 vs 리타겟 CPA</h3><canvas id="c-grp"></canvas></div>
  </div>
</div>

<div class="sec"><div class="sec-ttl">채널 × 캠페인목적 상세</div>
  <div class="tbl-wrap" id="tbl"></div>
</div>
<footer>데이터 기간: 2025-01-01 ~ 2025-12-31 &nbsp;·&nbsp; 핀테크_데이터_분석_0418.xlsx</footer>
</div>
"""

JS_DATA = "const DATA=" + DATA_JSON + ";\nconst MONTHS=" + MONTHS_JSON + ";\n"

JS_LOGIC = r"""
const CHC={'구글':'#4285F4','네이버검색':'#03C75A','페이스북':'#1877F2'};
const FMTC={'이미지':'#f59e0b','영상':'#ef4444','브랜드키워드':'#8b5cf6','일반키워드':'#06b6d4'};
const GRPC={'논타겟':'#3b82f6','리타겟':'#f97316'};
const FC=['#1e40af','#1d4ed8','#2563eb','#3b82f6','#60a5fa','#7dd3fc','#a5f3fc','#c7d2fe','#d1fae5'];
const FSTEPS=[{l:'광고클릭',f:'clk'},{l:'앱설치',f:'inst'},{l:'앱실행',f:'run'},{l:'회원가입',f:'reg'},{l:'계좌개설',f:'acct'},{l:'첫거래',f:'ftx'},{l:'반복사용',f:'rep'},{l:'자동이체설정',f:'auto'},{l:'추천완료',f:'ref'}];
let CHS={};

const S=(a,f)=>a.reduce((s,r)=>s+(r[f]||0),0);
function gsum(arr,kfn,fs){
  const g={};
  arr.forEach(r=>{const k=kfn(r);if(!g[k]){g[k]={key:k};fs.forEach(f=>g[k][f]=0);}fs.forEach(f=>g[k][f]+=(r[f]||0));});
  return Object.values(g).sort((a,b)=>String(a.key)<String(b.key)?-1:1);
}
function cpa(c,n){return n>0?Math.round(c/n):null;}
function ctr(c,i){return i>0?(c/i*100):0;}
function fw(n){if(!n)return'0원';if(n>=1e8)return(n/1e8).toFixed(1)+'억원';if(n>=1e6)return(n/1e6).toFixed(0)+'백만원';return n.toLocaleString('ko-KR')+'원';}
function fn(n){if(!n)return'0';if(n>=1e8)return(n/1e8).toFixed(1)+'억';if(n>=1e4)return Math.round(n/1e4)+'만';return n.toLocaleString('ko-KR');}
function fp(n){return n==null?'-':n.toFixed(1)+'%';}
function fc(n){return n==null?'-':n.toLocaleString('ko-KR')+'원';}

function getF(){
  const ch=document.getElementById('f-ch').value,obj=document.getElementById('f-obj').value,fmt=document.getElementById('f-fmt').value,grp=document.getElementById('f-grp').value;
  return DATA.filter(r=>(!ch||r.channel===ch)&&(!obj||r.campaign_objective===obj)&&(!fmt||r.creative_format===fmt)&&(!grp||r.ad_group===grp));
}
function resetF(){['f-ch','f-obj','f-fmt','f-grp'].forEach(id=>document.getElementById(id).value='');refresh();}

function renderKPI(d){
  const cost=S(d,'cost'),inst=S(d,'inst'),reg=S(d,'reg'),acct=S(d,'acct'),clk=S(d,'clk'),ftx=S(d,'ftx');
  document.getElementById('k-cost').textContent=fw(cost);
  document.getElementById('k-cost2').textContent='CTR '+fp(ctr(clk,S(d,'imp')))+' · CPC '+fc(cpa(cost,clk));
  document.getElementById('k-inst').textContent=fn(inst);
  document.getElementById('k-inst2').textContent='설치CPA '+fc(cpa(cost,inst));
  document.getElementById('k-reg').textContent=fn(reg);
  document.getElementById('k-reg2').textContent='가입CPA '+fc(cpa(cost,reg));
  document.getElementById('k-acct').textContent=fn(acct);
  document.getElementById('k-acct2').textContent='전환율 '+fp(acct&&clk?acct/clk*100:0);
  document.getElementById('k-acpa').textContent=fc(cpa(cost,acct));
  document.getElementById('k-acpa2').textContent='첫거래CPA '+fc(cpa(cost,ftx));
  document.getElementById('sub').textContent='선택 데이터 '+d.length+'행 · 2025-01~12';
}

function renderFunnel(d){
  const tot={};FSTEPS.forEach(s=>tot[s.f]=S(d,s.f));
  const base=tot['clk']||1;
  let h='';
  FSTEPS.forEach((s,i)=>{
    const v=tot[s.f],pct=v/base*100;
    const w=25+(75*(pct/100));
    const prev=i>0?tot[FSTEPS[i-1].f]:v;
    const step=i>0&&prev>0?fp(v/prev*100):'100%';
    if(i>0)h+=`<div class="fs-arrow">▼ ${step}</div>`;
    h+=`<div class="fs-row"><div class="fs-bar" style="width:${w}%;background:${FC[i]}"><span class="fs-label">${s.l}</span><div class="fs-r"><span>${fn(v)}</span><span style="opacity:.7">${fp(pct)}</span></div></div></div>`;
  });
  document.getElementById('fs').innerHTML=h;
}

function mk(id,cfg){
  const el=document.getElementById(id);if(!el)return;
  if(CHS[id]){CHS[id].destroy();}
  CHS[id]=new Chart(el,cfg);
}

function renderTrend(d){
  const bym=gsum(d,r=>r.m,['cost','acct','reg','ftx']);
  const mm={};bym.forEach(r=>mm[r.key]=r);
  const lbl=MONTHS.map(m=>m.slice(5));
  const cost=MONTHS.map(m=>(mm[m]||{cost:0}).cost);
  const acct=MONTHS.map(m=>(mm[m]||{acct:0}).acct);
  const reg=MONTHS.map(m=>(mm[m]||{reg:0}).reg);
  mk('c-trend',{data:{labels:lbl,datasets:[
    {type:'bar',label:'광고비',data:cost,backgroundColor:'#3b82f640',borderColor:'#3b82f6',borderWidth:1,yAxisID:'y'},
    {type:'line',label:'계좌개설',data:acct,borderColor:'#0ea5e9',backgroundColor:'transparent',borderWidth:2,tension:.4,pointRadius:3,yAxisID:'y1'},
    {type:'line',label:'회원가입',data:reg,borderColor:'#6366f1',backgroundColor:'transparent',borderWidth:2,tension:.4,pointRadius:3,yAxisID:'y1'},
  ]},options:{responsive:true,maintainAspectRatio:false,animation:false,
    interaction:{mode:'index',intersect:false},
    plugins:{legend:{position:'top',labels:{usePointStyle:true,boxWidth:8,padding:12,font:{size:11}}}},
    scales:{y:{position:'left',ticks:{callback:v=>fw(v)},grid:{color:'#f1f5f9'}},
      y1:{position:'right',grid:{drawOnChartArea:false},ticks:{callback:v=>fn(v)}},x:{grid:{display:false}}}}
  });

  const chs=Object.keys(CHC);
  const ds=chs.map(ch=>{
    const cd=d.filter(r=>r.channel===ch);
    const bm=gsum(cd,r=>r.m,['cost','acct']);const mm2={};bm.forEach(r=>mm2[r.key]=r);
    return{label:ch,data:MONTHS.map(m=>{const r=mm2[m];return r&&r.acct>0?Math.round(r.cost/r.acct):null;}),
      borderColor:CHC[ch],backgroundColor:'transparent',borderWidth:2,tension:.4,pointRadius:3,spanGaps:true};
  });
  mk('c-cpa-trend',{type:'line',data:{labels:lbl,datasets:ds},
    options:{responsive:true,maintainAspectRatio:false,animation:false,
      interaction:{mode:'index',intersect:false},
      plugins:{legend:{position:'top',labels:{usePointStyle:true,boxWidth:8,padding:12,font:{size:11}}}},
      scales:{y:{ticks:{callback:v=>fc(v)},grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}}
  });
}

function renderChCPA(d){
  const chs=Object.keys(CHC);
  const rows=chs.map(ch=>{const r=d.filter(x=>x.channel===ch);const c=S(r,'cost'),ac=S(r,'acct'),re=S(r,'reg'),ins=S(r,'inst');return{ch,i:cpa(c,ins),r:cpa(c,re),a:cpa(c,ac)};});
  mk('c-ch-cpa',{type:'bar',data:{labels:chs,datasets:[
    {label:'설치CPA',data:rows.map(r=>r.i),backgroundColor:'#8b5cf655',borderColor:'#8b5cf6',borderWidth:1},
    {label:'가입CPA',data:rows.map(r=>r.r),backgroundColor:'#6366f155',borderColor:'#6366f1',borderWidth:1},
    {label:'계좌CPA',data:rows.map(r=>r.a),backgroundColor:'#0ea5e955',borderColor:'#0ea5e9',borderWidth:1},
  ]},options:{responsive:true,maintainAspectRatio:false,animation:false,
    plugins:{legend:{position:'top',labels:{usePointStyle:true,boxWidth:8,padding:12,font:{size:11}}}},
    scales:{y:{ticks:{callback:v=>fc(v)},grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}}
  });
}

function renderSeg(d){
  const fmts=['이미지','영상','브랜드키워드','일반키워드'];
  const fd=fmts.map(f=>{const r=d.filter(x=>x.creative_format===f);const c=S(r,'cost'),a=S(r,'acct');return{cost:c,cpa:cpa(c,a)};});
  const bgf=fmts.map(f=>FMTC[f]+'99'),bof=fmts.map(f=>FMTC[f]);
  const commonOpts={responsive:true,maintainAspectRatio:false,animation:false,plugins:{legend:{display:false}},scales:{y:{grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}};
  mk('c-fmt-cost',{type:'bar',data:{labels:fmts,datasets:[{label:'광고비',data:fd.map(r=>r.cost),backgroundColor:bgf,borderColor:bof,borderWidth:1}]},
    options:{...commonOpts,scales:{y:{ticks:{callback:v=>fw(v)},grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}}});
  mk('c-fmt-cpa',{type:'bar',data:{labels:fmts,datasets:[{label:'계좌CPA',data:fd.map(r=>r.cpa),backgroundColor:bgf,borderColor:bof,borderWidth:1}]},
    options:{...commonOpts,scales:{y:{ticks:{callback:v=>fc(v)},grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}}});
  const grps=['논타겟','리타겟'];
  const gd=grps.map(g=>{const r=d.filter(x=>x.ad_group===g);const c=S(r,'cost'),a=S(r,'acct'),re=S(r,'reg');return{rg:cpa(c,re),ag:cpa(c,a)};});
  mk('c-grp',{type:'bar',data:{labels:grps,datasets:[
    {label:'가입CPA',data:gd.map(r=>r.rg),backgroundColor:grps.map(g=>GRPC[g]+'99'),borderColor:grps.map(g=>GRPC[g]),borderWidth:1},
    {label:'계좌CPA',data:gd.map(r=>r.ag),backgroundColor:grps.map(g=>GRPC[g]+'44'),borderColor:grps.map(g=>GRPC[g]),borderWidth:1},
  ]},options:{responsive:true,maintainAspectRatio:false,animation:false,
    plugins:{legend:{position:'top',labels:{usePointStyle:true,boxWidth:8,padding:12,font:{size:11}}}},
    scales:{y:{ticks:{callback:v=>fc(v)},grid:{color:'#f1f5f9'}},x:{grid:{display:false}}}}
  });
}

function renderTable(d){
  const chs=['구글','네이버검색','페이스북'],objs=['회원가입','계좌개설'];
  const rows=[];
  chs.forEach(ch=>objs.forEach(obj=>{
    const r=d.filter(x=>x.channel===ch&&x.campaign_objective===obj);
    if(!r.length)return;
    const cost=S(r,'cost'),clk=S(r,'clk'),imp=S(r,'imp'),inst=S(r,'inst'),reg=S(r,'reg'),acct=S(r,'acct'),ftx=S(r,'ftx');
    rows.push({ch,obj,cost,clk,inst,reg,acct,ftx,ctrv:ctr(clk,imp),cpav:cpa(cost,clk),icpa:cpa(cost,inst),rcpa:cpa(cost,reg),acpa:cpa(cost,acct)});
  }));
  const cols=[
    {k:'ch',l:'채널',fn:v=>`<span class="tag" style="background:${CHC[v]||'#64748b'}">${v}</span>`,al:'left'},
    {k:'obj',l:'목적',fn:v=>v,al:'left'},
    {k:'cost',l:'광고비',fn:fw},{k:'clk',l:'클릭',fn:fn},{k:'inst',l:'앱설치',fn:fn},
    {k:'reg',l:'회원가입',fn:fn},{k:'acct',l:'계좌개설',fn:fn},{k:'ftx',l:'첫거래',fn:fn},
    {k:'ctrv',l:'CTR',fn:fp},{k:'cpav',l:'CPC',fn:fc},{k:'icpa',l:'설치CPA',fn:fc},{k:'rcpa',l:'가입CPA',fn:fc},{k:'acpa',l:'계좌CPA',fn:fc},
  ];
  let sc=null,sd=1;
  function render(data){
    const h=`<table><thead><tr>${cols.map(c=>`<th onclick="ts('${c.k}')" style="text-align:${c.al||'right'}">${c.l}${sc===c.k?(sd>0?' ▼':' ▲'):''}</th>`).join('')}</tr></thead><tbody>${
      data.map(r=>`<tr>${cols.map(c=>`<td style="text-align:${c.al||'right'}">${c.fn(r[c.k])}</td>`).join('')}</tr>`).join('')
    }</tbody></table>`;
    document.getElementById('tbl').innerHTML=h;
  }
  window.ts=function(k){
    if(sc===k)sd*=-1;else{sc=k;sd=-1;}
    rows.sort((a,b)=>{const av=a[k],bv=b[k];return av==null?1:bv==null?-1:(av<bv?sd:av>bv?-sd:0);});
    render(rows);
  };
  render(rows);
}

function refresh(){
  const d=getF();
  renderKPI(d);renderFunnel(d);renderTrend(d);renderChCPA(d);renderSeg(d);renderTable(d);
}
refresh();
"""

HTML = ("<!DOCTYPE html>\n<html lang='ko'>\n<head>\n<meta charset='UTF-8'>\n"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
        "<title>핀테크 광고 성과 대시보드 2025</title>\n"
        "<script src='https://cdn.jsdelivr.net/npm/chart.js@4.5.1' "
        "integrity='sha384-jb8JQMbMoBUzgWatfe6COACi2ljcDdZQ2OxczGA3bGNeWe+6DChMTBJemed7ZnvJ' "
        "crossorigin='anonymous'></script>\n"
        "<style>\n" + CSS + "\n</style>\n</head>\n<body>\n"
        + BODY +
        "\n<script>\n" + JS_DATA + JS_LOGIC + "\n</script>\n</body>\n</html>")

outpath = os.path.join(BASE, "핀테크_광고대시보드.html")
with open(outpath, "w", encoding="utf-8") as fh:
    fh.write(HTML)
print(f"저장: {outpath}")
print(f"크기: {os.path.getsize(outpath)/1024:.0f} KB")
print(f"집계행: {len(g)}")
