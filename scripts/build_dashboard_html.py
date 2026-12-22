#!/usr/bin/env python3
"""Render looker_studio/dashboard-preview.html from db/support_metrics.db.

Self-contained interactive preview (no CDN, no external assets) mirroring the
Looker Studio report spec. Embeds compact ticket rows (~3 MB for 100k tickets)
so every scorecard, chart, filter, and table recomputes from the full dataset.

Usage: python3 scripts/build_dashboard_html.py
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "support_metrics.db"
OUT = ROOT / "looker_studio" / "dashboard-preview.html"

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Support Metrics &amp; Bug Trend Dashboard</title>
<style>
  :root{--bg:#f5f7fb;--card:#fff;--ink:#0f172a;--muted:#64748b;--line:#e2e8f0;--blue:#2563eb;--red:#dc2626;--amber:#d97706;--green:#059669;--shadow:0 1px 3px rgba(15,23,42,.08)}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  .wrap{max-width:1280px;margin:0 auto;padding:24px 20px 48px}
  header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:18px}
  h1{margin:0;font-size:24px;letter-spacing:-.02em}
  .sub{color:var(--muted);font-size:13px;margin-top:4px}
  .controls{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
  select{border:1px solid var(--line);background:#fff;border-radius:8px;padding:7px 10px;font:inherit;color:var(--ink);max-width:190px}
  label{font-size:12px;color:var(--muted);display:flex;gap:6px;align-items:center}
  .kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin-bottom:16px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);padding:16px}
  .kpi .label{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
  .kpi .value{font-size:26px;font-weight:700;margin-top:6px;letter-spacing:-.02em}
  .kpi .hint{font-size:11px;color:var(--muted);margin-top:4px}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
  .card h2{margin:0 0 4px;font-size:15px}
  .card .desc{color:var(--muted);font-size:12px;margin:0 0 12px}
  svg{width:100%;display:block;overflow:visible}
  .legend{display:flex;flex-wrap:wrap;gap:12px;font-size:11px;color:var(--muted);margin-top:10px}
  .swatch{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line)}
  th{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);font-weight:600}
  td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
  .num{font-variant-numeric:tabular-nums}
  .pill{display:inline-block;padding:2px 7px;border-radius:999px;font-size:11px;font-weight:600}
  .pill.bad{background:#fee2e2;color:#b91c1c}.pill.warn{background:#fef3c7;color:#b45309}.pill.good{background:#d1fae5;color:#047857}
  .note{font-size:11px;color:var(--muted)}
  footer{color:var(--muted);font-size:12px;margin-top:18px}
  a{color:var(--blue)}
  @media(max-width:1050px){.kpis{grid-template-columns:repeat(3,1fr)}}
  @media(max-width:800px){.kpis{grid-template-columns:repeat(2,1fr)}.grid2{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Support Metrics &amp; Bug Trend Dashboard</h1>
      <div class="sub">__TOTAL__ IT support tickets &middot; Jan 2022 – Dec 2025 &middot; SQLite + SQL &middot; Looker Studio-ready data + spec included</div>
    </div>
    <div class="controls">
      <label>Period <select id="fPeriod"></select></label>
      <label>Issue type <select id="fIssue"></select></label>
      <label>Priority <select id="fPrio"></select></label>
      <label>Channel <select id="fChan"></select></label>
      <label>Product area <select id="fArea"></select></label>
    </div>
  </header>

  <section class="kpis" id="kpis"></section>

  <div class="card" style="margin-bottom:16px">
    <h2>Monthly ticket volume &amp; FRT SLA breaches</h2>
    <p class="desc">Bars: tickets created per month. Line: % of tickets missing their priority-based first-response target (urgent 30m, high 2h, medium 8h, low 24h).</p>
    <div id="monthlyTrend"></div>
  </div>

  <div class="grid2">
    <div class="card">
      <h2>CSAT by issue type (1–5)</h2>
      <p class="desc">Sorted lowest first. Unrated tickets (csat = 0 in raw data) are excluded from averages.</p>
      <div id="csatIssue"></div>
    </div>
    <div class="card">
      <h2>CSAT by product area (1–5)</h2>
      <p class="desc">Product-area CSAT is a tight band; issue type is the sharper lens.</p>
      <div id="csatArea"></div>
    </div>
  </div>

  <div class="card" style="margin-bottom:16px">
    <h2>Top recurring bug tags &amp; engineering priority</h2>
    <p class="desc">Bug tickets (<code>issue_type = bug</code>) grouped by symptom tag derived from the customer's message. Bug Priority Index (BPI, 0–100) = 40% relative volume + 20% high/urgent share + 20% backlog share + 10% reopen rate + 10% dissatisfaction. § MoM compares the latest two months in the selected period.</p>
    <div style="overflow-x:auto"><table id="tagTable"></table></div>
  </div>

  <div class="grid2">
    <div class="card">
      <h2>Monthly bug-tag trend</h2>
      <p class="desc">Bug tickets per month by symptom tag (stacked).</p>
      <div id="trendStack"></div>
      <div class="legend" id="trendLegend"></div>
    </div>
    <div class="card">
      <h2>First Response Time by scope</h2>
      <p class="desc">Modeled FRT in minutes (see methodology): avg / median / P90 and % of tickets meeting the priority-based SLA target.</p>
      <div style="overflow-x:auto"><table id="frtTable"></table></div>
    </div>
  </div>

  <footer>
    Dataset: <a href="https://www.kaggle.com/datasets/ahsanneural/synthetic-it-support-tickets">Synthetic IT Support Tickets</a> by ahsanneural (Kaggle, CC BY 4.0) &mdash; 100,000 synthetic IT support tickets.
    FRT is <strong>modeled</strong> because the raw CSV has no reply timestamp (see <code>docs/methodology.md</code>); symptom tags are derived from <code>issue_type</code> + <code>initial_message</code>.
    SQL in <code>queries/</code>, exported results in <code>results/</code>, Looker Studio build guide in <code>looker_studio/LOOKER_STUDIO_SETUP.md</code>.
  </footer>
</div>
<script>
const D = __DATA__;
const ROWS = D.rows;
// Row format: [monthIdx, issueIdx, prioIdx, chanIdx, areaIdx, frtMin, csat(0=unrated), status(0=resolved,1=closed_no_action,2=backlog), reopened, slaMet, frtTarget, bugTagIdx(-1 if not bug)]
const COLORS = ['#2563eb','#dc2626','#059669','#d97706','#7c3aed','#0891b2','#db2777'];
const $ = (id) => document.getElementById(id);
const avg = (a) => a.length ? a.reduce((s,x)=>s+x,0)/a.length : 0;
const pct = (n,d) => d ? (100*n/d) : 0;
const median = (a) => { if(!a.length) return 0; const s=[...a].sort((x,y)=>x-y); const m=Math.floor(s.length/2); return s.length%2?s[m]:(s[m-1]+s[m])/2; };
const p90 = (a) => { if(!a.length) return 0; const s=[...a].sort((x,y)=>x-y); return s[Math.min(s.length-1, Math.ceil(0.9*s.length)-1)]; };
const esc = (s) => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtInt = (n) => n.toLocaleString('en-US');

function initFilters() {
  const periods = [['2025','2025 (last 12 months)'],['ALL','All time (2022–2025)'],['2024','2024'],['2023','2023'],['2022','2022']];
  $('fPeriod').innerHTML = periods.map(([v,l])=>`<option value="${v}">${l}</option>`).join('');
  const opts = (arr) => '<option value="ALL">All</option>' + arr.map(x=>`<option>${esc(x)}</option>`).join('');
  $('fIssue').innerHTML = opts(D.issues);
  $('fPrio').innerHTML = opts(D.priorities);
  $('fChan').innerHTML = opts(D.channels);
  $('fArea').innerHTML = opts(D.areas);
  ['fPeriod','fIssue','fPrio','fChan','fArea'].forEach(id => $(id).addEventListener('change', render));
}

function activeMonths() {
  const p = $('fPeriod').value;
  return D.months.map((m,i)=>({m,i})).filter(o => p==='ALL' || o.m.startsWith(p));
}

function filtered() {
  const p = $('fPeriod').value, issue = $('fIssue').value, prio = $('fPrio').value, chan = $('fChan').value, area = $('fArea').value;
  return ROWS.filter(r =>
    (p==='ALL' || D.months[r[0]].startsWith(p)) &&
    (issue==='ALL' || D.issues[r[1]]===issue) &&
    (prio==='ALL' || D.priorities[r[2]]===prio) &&
    (chan==='ALL' || D.channels[r[3]]===chan) &&
    (area==='ALL' || D.areas[r[4]]===area)
  );
}

function renderKpis(rows) {
  const n = rows.length;
  const frts = rows.map(r=>r[5]);
  const rated = rows.filter(r=>r[6]>0);
  const csatAvg = avg(rated.map(r=>r[6]));
  const satisfied = pct(rated.filter(r=>r[6]>=4).length, rated.length);
  const slaAtt = pct(rows.filter(r=>r[9]===1).length, n);
  const backlog = rows.filter(r=>r[7]===2);
  const bugs = rows.filter(r=>r[1]===D.issueIdx['bug']);
  const bugRated = bugs.filter(r=>r[6]>0);
  const cards = [
    ['Tickets', fmtInt(n), 'Selected scope'],
    ['Avg FRT (modeled)', avg(frts).toFixed(0)+' min', 'Median '+median(frts).toFixed(0)+'m · P90 '+p90(frts).toFixed(0)+'m'],
    ['FRT SLA attainment', slaAtt.toFixed(1)+'%', (n-rows.filter(r=>r[9]===1).length).toLocaleString()+' breaches', slaAtt>=92?'good':'bad'],
    ['Avg CSAT', csatAvg.toFixed(2), satisfied.toFixed(1)+'% satisfied · '+pct(rated.length,n).toFixed(0)+'% rated', csatAvg<3?'bad':csatAvg<3.4?'warn':'good'],
    ['Backlog', pct(backlog.length,n).toFixed(1)+'%', fmtInt(backlog.length)+' open / in progress / on hold'],
    ['Bug tickets', fmtInt(bugs.length), pct(bugs.length,n).toFixed(1)+'% of scope · CSAT '+(bugRated.length?avg(bugRated.map(r=>r[6])).toFixed(2):'—')],
  ];
  $('kpis').innerHTML = cards.map(([l,v,h,cls])=>`<div class="card kpi"><div class="label">${l}</div><div class="value">${v}</div><div class="hint ${cls||''}">${h}</div></div>`).join('');
}

function renderMonthly(rows) {
  const months = activeMonths();
  const data = months.map(({m,i}) => {
    const rs = rows.filter(r=>r[0]===i);
    return {m, n:rs.length, breach: pct(rs.filter(r=>r[9]===0).length, rs.length)};
  });
  const W=1150,H=215,pad={l:56,r:58,t:18,b:32},iw=W-pad.l-pad.r,ih=H-pad.t-pad.b;
  const maxN=Math.max(10,...data.map(d=>d.n));
  const step=iw/data.length, x=(i)=>pad.l+step*(i+0.5);
  const bw=Math.min(64, Math.max(6, step*0.56));
  const grid=[0,.25,.5,.75,1].map(f=>{const y=pad.t+ih*(1-f);return `<line x1="${pad.l}" y1="${y}" x2="${W-pad.r}" y2="${y}" stroke="#e2e8f0"/><text x="${pad.l-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${fmtInt(Math.round(maxN*f))}</text>`}).join('');
  const labelEvery = data.length > 16 ? 6 : 1;
  const bars=data.map((d,i)=>{
    if(!d.n) return '';
    const h=ih*d.n/maxN;
    const lbl = (i % labelEvery === 0) ? `<text x="${x(i)}" y="${H-10}" text-anchor="middle" font-size="11" fill="#64748b">${d.m}</text>` : '';
    const val = (data.length <= 14) ? `<text x="${x(i)}" y="${pad.t+ih-h-6}" text-anchor="middle" font-size="11" font-weight="600" fill="#0f172a">${fmtInt(d.n)}</text>` : '';
    return `<rect x="${x(i)-bw/2}" y="${pad.t+ih-h}" width="${bw}" height="${h}" rx="3" fill="#2563eb"><title>${d.m}: ${fmtInt(d.n)} tickets, ${d.breach.toFixed(1)}% SLA breach</title></rect>${lbl}${val}`;
  }).join('');
  const maxB = Math.max(15, Math.ceil(Math.max(...data.map(d=>d.breach),0)/5)*5);
  const pts=data.map((d,i)=>`${x(i)},${pad.t+ih*(1-d.breach/maxB)}`).join(' ');
  const dots=data.length<=14?data.map((d,i)=>`<circle cx="${x(i)}" cy="${pad.t+ih*(1-d.breach/maxB)}" r="4" fill="#dc2626"/><text x="${x(i)}" y="${pad.t+ih*(1-d.breach/maxB)-9}" text-anchor="middle" font-size="11" font-weight="600" fill="#dc2626" paint-order="stroke" stroke="#ffffff" stroke-width="3">${d.breach.toFixed(1)}%</text>`).join(''):'';
  $('monthlyTrend').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly tickets and FRT SLA breach rate">${grid}${bars}<polyline fill="none" stroke="#dc2626" stroke-width="2.5" points="${pts}"/>${dots}</svg><div class="legend"><span><i class="swatch" style="background:#2563eb"></i>Tickets</span><span><i class="swatch" style="background:#dc2626"></i>% FRT SLA breach (right scale 0–${maxB}%)</span></div>`;
}

function barList(items, maxVal) {
  const W=540,rowH=32,H=items.length*rowH+8,labelW=175,maxW=W-labelW-86,max=Math.max(maxVal||5, ...items.map(i=>i[1]));
  const bars=items.map(([name,val,n],i)=>{
    const y=i*rowH+6,w=Math.max(4,maxW*val/max);
    const col=val<3?'#dc2626':val<3.5?'#d97706':'#059669';
    return `<text x="0" y="${y+15}" font-size="12" fill="#0f172a">${esc(name)}</text><rect x="${labelW}" y="${y+3}" width="${maxW}" height="17" rx="4" fill="#f1f5f9"/><rect x="${labelW}" y="${y+3}" width="${w}" height="17" rx="4" fill="${col}"/><text x="${labelW+maxW+8}" y="${y+16}" font-size="12" font-weight="600" fill="#0f172a">${val.toFixed(2)} <tspan fill="#64748b" font-weight="400">(${n})</tspan></text>`;
  }).join('');
  return `<svg viewBox="0 0 ${W} ${H}" role="img">${bars}</svg>`;
}

function renderCsat(rows, key, el, colorBars) {
  const names = key === 'issues' ? D.issues : D.areas;
  const idx = key === 'issues' ? 1 : 4;
  const groups = {};
  rows.forEach(r => { if (r[6] > 0) { const k = names[r[idx]]; (groups[k] ||= []).push(r[6]); } });
  const items = Object.entries(groups).map(([k,v])=>[k, avg(v), v.length]).sort((a,b)=>a[1]-b[1]);
  $(el).innerHTML = barList(items, 5).replace(/#(dc2626|d97706|059669)/g, m => colorBars ? '#2563eb' : m);
}

function computeTagStats(rows, months) {
  const bugRows = rows.filter(r=>r[11] >= 0);
  const stats = D.bugTags.map((tag,ti)=>{
    const rs = bugRows.filter(r=>r[11]===ti);
    const rated = rs.filter(r=>r[6]>0);
    const n = rs.length;
    const latest = months.length>=1 ? months[months.length-1].i : -1;
    const prev = months.length>=2 ? months[months.length-2].i : -1;
    const latestN = rs.filter(r=>r[0]===latest).length;
    const prevN = rs.filter(r=>r[0]===prev).length;
    return {
      tag, n, share: pct(n,bugRows.length),
      avgFrt: avg(rs.map(r=>r[5])), csat: rated.length?avg(rated.map(r=>r[6])):0,
      satisfied: pct(rated.filter(r=>r[6]>=4).length, rated.length),
      hiUrg: pct(rs.filter(r=>r[2]<2).length, n),
      backlog: rs.filter(r=>r[7]===2).length, backlogPct: pct(rs.filter(r=>r[7]===2).length, n),
      reopenPct: pct(rs.filter(r=>r[8]===1).length, n),
      latestN, prevN, mom: prevN ? pct(latestN-prevN, prevN) : null,
    };
  }).filter(s=>s.n>0);
  const maxN = Math.max(1, ...stats.map(s=>s.n));
  stats.forEach(s=>{ s.bpi = 100*(0.40*(s.n/maxN)+0.20*(s.hiUrg/100)+0.20*(s.backlogPct/100)+0.10*(s.reopenPct/100)+0.10*(1-s.satisfied/100)); });
  stats.sort((a,b)=>b.bpi-a.bpi || b.n-a.n);
  return stats;
}

function renderTags(rows, months) {
  const stats = computeTagStats(rows, months);
  if(!stats.length){ $('tagTable').innerHTML='<tbody><tr><td>No bug tickets match the current filter.</td></tr></tbody>'; return stats; }
  const latestLabel = months.length ? months[months.length-1].m : '';
  const prevLabel = months.length>1 ? months[months.length-2].m : '';
  $('tagTable').innerHTML =
    `<thead><tr><th>#</th><th>Bug tag</th><th class="num">Tickets</th><th class="num">% of bugs</th><th class="num">${latestLabel} vs ${prevLabel}</th><th class="num">Avg FRT</th><th class="num">CSAT</th><th class="num">Satisfied</th><th class="num">High/urgent</th><th class="num">Backlog</th><th class="num">Reopen</th><th class="num">BPI</th></tr></thead><tbody>` +
    stats.map((s,i)=>{ const pill = s.bpi>=58?'bad':s.bpi>=50?'warn':'good';
      return `<tr><td>${i+1}</td><td><strong>${esc(s.tag)}</strong></td><td class="num">${fmtInt(s.n)}</td><td class="num">${s.share.toFixed(1)}%</td><td class="num">${s.prevN} → ${s.latestN} (${s.mom===null?'—':(s.mom>=0?'+':'')+s.mom.toFixed(1)+'%'})</td><td class="num">${s.avgFrt.toFixed(0)}m</td><td class="num">${s.csat.toFixed(2)}</td><td class="num">${s.satisfied.toFixed(1)}%</td><td class="num">${s.hiUrg.toFixed(1)}%</td><td class="num">${fmtInt(s.backlog)} (${s.backlogPct.toFixed(1)}%)</td><td class="num">${s.reopenPct.toFixed(1)}%</td><td class="num"><span class="pill ${pill}">${s.bpi.toFixed(1)}</span></td></tr>`;
    }).join('') + '</tbody>';
  return stats;
}

function renderStack(rows, months) {
  const tags = D.bugTags;
  const W=540,H=235,pad={l:48,r:16,t:16,b:30},iw=W-pad.l-pad.r,ih=H-pad.t-pad.b;
  const bugRows = rows.filter(r=>r[11]>=0);
  const cells = months.map(({m,i})=>{
    const rs = bugRows.filter(r=>r[0]===i);
    const counts = tags.map((_,ti)=>rs.filter(r=>r[11]===ti).length);
    return {m, counts, total: counts.reduce((a,b)=>a+b,0)};
  });
  const max = Math.max(10, ...cells.map(c=>c.total));
  const MON = ['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const compact = cells.length <= 12;
  const labelEvery = compact ? 1 : (cells.length <= 24 ? 2 : 6);
  let svg=[0,.5,1].map(f=>{const y=pad.t+ih*(1-f);return `<line x1="${pad.l}" y1="${y}" x2="${W-pad.r}" y2="${y}" stroke="#e2e8f0"/><text x="${pad.l-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${Math.round(max*f)}</text>`}).join('');
  const bw=Math.min(48, Math.max(5, (iw/cells.length)*0.62));
  cells.forEach((c,mi)=>{
    const cx=pad.l+iw*(mi+0.5)/cells.length, x=cx-bw/2;
    let yBottom=pad.t+ih;
    c.counts.forEach((n,ti)=>{ if(!n) return; const h=ih*n/max; yBottom-=h; svg+=`<rect x="${x}" y="${yBottom}" width="${bw}" height="${h}" fill="${COLORS[ti]}"><title>${esc(tags[ti])} · ${c.m}: ${n}</title></rect>`; });
    const lab = compact ? MON[+c.m.slice(5,7)] : c.m;
    if(mi % labelEvery === 0) svg+=`<text x="${cx}" y="${H-10}" text-anchor="middle" font-size="11" fill="#64748b">${lab}</text>`;
    if(cells.length<=14) svg+=`<text x="${cx}" y="${pad.t+ih-ih*c.total/max-5}" text-anchor="middle" font-size="10" font-weight="600" fill="#0f172a">${c.total}</text>`;
  });
  $('trendStack').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly bug tag trend">${svg}</svg>`;
  $('trendLegend').innerHTML=tags.map((t,i)=>`<span><i class="swatch" style="background:${COLORS[i]}"></i>${esc(t)}</span>`).join('');
}

function renderFrtTable(rows) {
  const defs = [
    ['Overall', () => [['All tickets', rows]]],
    ['Issue type', () => groupBy(rows, r=>D.issues[r[1]])],
    ['Priority', () => D.priorities.map(p=>[p, rows.filter(r=>D.priorities[r[2]]===p)]).filter(x=>x[1].length)],
    ['SLA plan', () => D.slaPlans.map((p,i)=>[p, rows.filter(r=>r[12]===i)]).filter(x=>x[1].length)],
  ];
  function groupBy(rs, keyFn){ const m={}; rs.forEach(r=>{ const k=keyFn(r); (m[k] ||= []).push(r); }); return Object.entries(m); }
  const out=[];
  defs.forEach(([type, fn])=>{
    fn().forEach(([seg, rs])=>{
      const a=rs.map(r=>r[5]);
      out.push([type, seg, rs.length, avg(a), median(a), p90(a), pct(rs.filter(r=>r[9]===1).length, rs.length)]);
    });
  });
  $('frtTable').innerHTML='<thead><tr><th>Scope</th><th>Segment</th><th class="num">Tickets</th><th class="num">Avg</th><th class="num">Med.</th><th class="num">P90</th><th class="num">SLA met</th></tr></thead><tbody>'+
    out.map(([t,k,n,a,m,p,b])=>`<tr><td>${t}</td><td>${esc(k)}</td><td class="num">${fmtInt(n)}</td><td class="num">${a.toFixed(0)}</td><td class="num">${m.toFixed(0)}</td><td class="num">${p.toFixed(0)}</td><td class="num">${b.toFixed(1)}%</td></tr>`).join('')+'</tbody>';
}

function render() {
  const rows=filtered();
  const months=activeMonths();
  renderKpis(rows);
  renderMonthly(rows);
  renderCsat(rows, 'issues', 'csatIssue', false);
  renderCsat(rows, 'areas', 'csatArea', true);
  renderTags(rows, months);
  renderStack(rows, months);
  renderFrtTable(rows);
}
initFilters();
render();
</script>
</body>
</html>
"""


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    months = [r[0] for r in conn.execute("SELECT DISTINCT substr(created_at,1,7) m FROM tickets ORDER BY m")]
    issues = [r[0] for r in conn.execute("SELECT DISTINCT issue_type FROM tickets ORDER BY issue_type")]
    priorities = ["urgent", "high", "medium", "low"]
    channels = [r[0] for r in conn.execute("SELECT DISTINCT channel FROM tickets ORDER BY channel")]
    areas = [r[0] for r in conn.execute("SELECT DISTINCT product_area FROM tickets ORDER BY product_area")]
    sla_plans = ["platinum", "gold", "standard"]
    bug_tags = [r[0] for r in conn.execute("""
        SELECT tt.tag
        FROM ticket_tags tt
        JOIN tickets t ON t.ticket_id = tt.ticket_id
        WHERE tt.tag_type = 'symptom' AND t.issue_type = 'bug'
        GROUP BY tt.tag ORDER BY COUNT(*) DESC, tt.tag
    """)]
    mi = {m: i for i, m in enumerate(months)}
    ii = {x: i for i, x in enumerate(issues)}
    pi = {x: i for i, x in enumerate(priorities)}
    ci = {x: i for i, x in enumerate(channels)}
    ai = {x: i for i, x in enumerate(areas)}
    si = {x: i for i, x in enumerate(sla_plans)}
    ti = {x: i for i, x in enumerate(bug_tags)}
    status_code = {"resolved": 0, "closed_no_action": 1, "open": 2, "in_progress": 2, "on_hold": 2}

    rows = []
    for r in conn.execute("""
        SELECT v.created_at, v.issue_type, v.priority, v.channel, v.product_area, v.sla_plan,
               v.first_response_minutes, v.csat_score, v.status, v.reopened, v.frt_sla_met,
               v.frt_target_minutes,
               (SELECT tt.tag FROM ticket_tags tt
                 WHERE tt.ticket_id = v.ticket_id AND tt.tag_type = 'symptom') AS symptom_tag
        FROM v_ticket_metrics v
    """):
        rows.append([
            mi[r["created_at"][:7]], ii[r["issue_type"]], pi[r["priority"]], ci[r["channel"]],
            ai[r["product_area"]], r["first_response_minutes"], r["csat_score"],
            status_code[r["status"]], r["reopened"], r["frt_sla_met"], r["frt_target_minutes"],
            ti.get(r["symptom_tag"], -1) if r["issue_type"] == "bug" else -1,
            si[r["sla_plan"]],
        ])
    conn.close()

    data = {
        "months": months, "issues": issues, "priorities": priorities, "channels": channels,
        "areas": areas, "slaPlans": sla_plans, "bugTags": bug_tags,
        "issueIdx": ii, "rows": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    html = HTML.replace("__DATA__", json.dumps(data, separators=(",", ":"))).replace("__TOTAL__", f"{len(rows):,}")
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes, {len(rows):,} embedded rows)")


if __name__ == "__main__":
    main()
