#!/usr/bin/env python3
"""Render looker_studio/dashboard-preview.html from db/support_metrics.db.

The HTML is self-contained (no CDN, no external assets) and recomputes the same
metrics as queries/*.sql from embedded ticket rows, so the visual dashboard and
the SQL results always agree. It mirrors the Looker Studio layout in
looker_studio/dashboard-spec.md.

Usage: python3 scripts/build_dashboard_html.py
"""
import csv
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
  .wrap{max-width:1240px;margin:0 auto;padding:24px 20px 48px}
  header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:18px}
  h1{margin:0;font-size:24px;letter-spacing:-.02em}
  .sub{color:var(--muted);font-size:13px;margin-top:4px}
  .controls{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
  select{border:1px solid var(--line);background:#fff;border-radius:8px;padding:7px 10px;font:inherit;color:var(--ink)}
  label{font-size:12px;color:var(--muted);display:flex;gap:6px;align-items:center}
  .kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin-bottom:16px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);padding:16px}
  .kpi .label{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
  .kpi .value{font-size:28px;font-weight:700;margin-top:6px;letter-spacing:-.02em}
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
  .pill{display:inline-block;padding:2px 7px;border-radius:999px;font-size:11px;font-weight:600}
  .pill.bad{background:#fee2e2;color:#b91c1c}.pill.warn{background:#fef3c7;color:#b45309}.pill.good{background:#d1fae5;color:#047857}
  footer{color:var(--muted);font-size:12px;margin-top:18px}
  a{color:var(--blue)}
  @media(max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.grid2{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Support Metrics &amp; Bug Trend Dashboard</h1>
      <div class="sub">500 synthetic tickets &middot; Sep–Nov 2026 &middot; SQL-backed metrics matching <code>results/*.csv</code> &middot; Looker Studio spec included</div>
    </div>
    <div class="controls">
      <label>Month <select id="fMonth"><option value="ALL">All (Sep–Nov)</option><option value="2026-09">2026-09</option><option value="2026-10">2026-10</option><option value="2026-11">2026-11</option></select></label>
      <label>Category <select id="fCat"></select></label>
      <label>Channel <select id="fChan"></select></label>
    </div>
  </header>

  <section class="kpis" id="kpis"></section>

  <div class="card" style="margin-bottom:16px">
    <h2>Monthly ticket volume &amp; first-response SLA breaches</h2>
    <p class="desc">SLA target: first response within 60 minutes. Right axis: % of tickets breaching SLA.</p>
    <div id="monthlyTrend"></div>
  </div>

  <div class="grid2">
    <div class="card">
      <h2>CSAT by category (1–5)</h2>
      <p class="desc">Sorted lowest first to surface unhappy product areas. Unrated open tickets excluded.</p>
      <div id="csatChart"></div>
    </div>
    <div class="card">
      <h2>Top recurring bug tags</h2>
      <p class="desc">Ticket count per tag; pill shows average CSAT for that tag.</p>
      <div id="tagChart"></div>
    </div>
  </div>

  <div class="card" style="margin-bottom:16px">
    <h2>Monthly bug-tag trend (top 5 tags)</h2>
    <p class="desc">Stacked ticket counts per month — highlights the November webhook regression.</p>
    <div id="trendStack"></div>
    <div class="legend" id="trendLegend"></div>
  </div>

  <div class="card">
    <h2>First Response Time by scope</h2>
    <p class="desc">Computed from raw timestamps (avg / median / P90 in minutes; % over 60-minute SLA).</p>
    <div style="overflow-x:auto"><table id="frtTable"></table></div>
  </div>

  <footer>
    Synthetic dataset modeled on the CC0 Kaggle <em>Customer Support Ticket Dataset</em> schema
    (<a href="https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset">suraj520/customer-support-ticket-dataset</a>).
    SQL in <code>queries/</code>, exported results in <code>results/</code>, Looker Studio build guide in
    <a href="LOOKER_STUDIO_SETUP.md">looker_studio/LOOKER_STUDIO_SETUP.md</a>.
  </footer>
</div>
<script>
const ROWS = __ROWS__;
// Row format: [ticket_id, month, category, priority, channel, frt_min, csat|null, status, tags_pipe]
const COLORS = ['#2563eb','#dc2626','#059669','#d97706','#7c3aed','#0891b2','#db2777'];
const $ = (id) => document.getElementById(id);
const avg = (a) => a.length ? a.reduce((s,x)=>s+x,0)/a.length : 0;
const pct = (n,d) => d ? (100*n/d) : 0;
const median = (a) => { const s=[...a].sort((x,y)=>x-y); const m=Math.floor(s.length/2); return s.length%2?s[m]:(s[m-1]+s[m])/2; };
const p90 = (a) => { const s=[...a].sort((x,y)=>x-y); return s[Math.min(s.length-1, Math.ceil(0.9*s.length)-1)]; };
const esc = (s) => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function filtered() {
  const m = $('fMonth').value, c = $('fCat').value, ch = $('fChan').value;
  return ROWS.filter(r => (m==='ALL'||r[1]===m) && (c==='ALL'||r[2]===c) && (ch==='ALL'||r[4]===ch));
}
function initFilters() {
  const cats = [...new Set(ROWS.map(r=>r[2]))].sort();
  const chans = [...new Set(ROWS.map(r=>r[4]))].sort();
  $('fCat').innerHTML = '<option value="ALL">All categories</option>' + cats.map(c=>`<option>${esc(c)}</option>`).join('');
  $('fChan').innerHTML = '<option value="ALL">All channels</option>' + chans.map(c=>`<option>${esc(c)}</option>`).join('');
  ['fMonth','fCat','fChan'].forEach(id => $(id).addEventListener('change', render));
}
function renderKpis(rows) {
  const frts = rows.map(r=>r[5]);
  const csats = rows.map(r=>r[6]).filter(x=>x!==null);
  const breach = frts.filter(x=>x>60).length;
  const open = rows.filter(r=>r[7]==='Open').length;
  const cards = [
    ['Total tickets', rows.length, 'Selected scope'],
    ['Avg first response', avg(frts).toFixed(1)+' min', 'Median '+median(frts).toFixed(0)+' min · P90 '+p90(frts).toFixed(0)+' min'],
    ['FRT over 60 min', pct(breach,rows.length).toFixed(1)+'%', breach+' tickets breached SLA', breach/rows.length>0.2?'bad':'good'],
    ['Avg CSAT', avg(csats).toFixed(2), csats.length+' rated responses', avg(csats)<3?'bad':'good'],
    ['Open tickets', open, pct(open,rows.length).toFixed(1)+'% of selected scope'],
  ];
  $('kpis').innerHTML = cards.map(([l,v,h,cls])=>`<div class="card kpi"><div class="label">${l}</div><div class="value">${v}</div><div class="hint ${cls||''}">${h}</div></div>`).join('');
}
function renderMonthly(rows) {
  const months = ['2026-09','2026-10','2026-11'];
  const data = months.map(m => { const rs=rows.filter(r=>r[1]===m); return {m, n:rs.length, breach:pct(rs.filter(r=>r[5]>60).length,rs.length)}; });
  const W=1100,H=200,pad={l:50,r:55,t:16,b:30};
  const iw=W-pad.l-pad.r, ih=H-pad.t-pad.b;
  const maxN=Math.max(10,...data.map(d=>d.n));
  const x=(i)=>pad.l+iw*(i+0.5)/data.length;
  const grid=[0,.25,.5,.75,1].map(f=>{const y=pad.t+ih*(1-f);return `<line x1="${pad.l}" y1="${y}" x2="${W-pad.r}" y2="${y}" stroke="#e2e8f0"/><text x="${pad.l-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${Math.round(maxN*f)}</text>`}).join('');
  const bars=data.map((d,i)=>{const h=ih*d.n/maxN;return `<rect x="${x(i)-34}" y="${pad.t+ih-h}" width="68" height="${h}" rx="5" fill="#2563eb"/><text x="${x(i)}" y="${pad.t+ih-h-6}" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">${d.n}</text><text x="${x(i)}" y="${H-8}" text-anchor="middle" font-size="12" fill="#64748b">${d.m}</text>`}).join('');
  const pts=data.map((d,i)=>`${x(i)},${pad.t+ih*(1-d.breach/40)}`).join(' ');
  const dots=data.map((d,i)=>`<circle cx="${x(i)}" cy="${pad.t+ih*(1-d.breach/40)}" r="5" fill="#dc2626"/><text x="${x(i)}" y="${pad.t+ih*(1-d.breach/40)-10}" text-anchor="middle" font-size="11" font-weight="600" fill="#dc2626" paint-order="stroke" stroke="#ffffff" stroke-width="3">${d.breach.toFixed(1)}%</text>`).join('');
  $('monthlyTrend').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly tickets and SLA breach rate">${grid}${bars}<polyline fill="none" stroke="#dc2626" stroke-width="2.5" points="${pts}"/>${dots}</svg><div class="legend"><span><i class="swatch" style="background:#2563eb"></i>Tickets</span><span><i class="swatch" style="background:#dc2626"></i>% FRT &gt; 60 min (right scale 0–40%)</span></div>`;
}
function renderCsat(rows) {
  const groups={};
  rows.forEach(r=>{if(r[6]===null)return;(groups[r[2]] ||= []).push(r[6]);});
  const items=Object.entries(groups).map(([k,v])=>[k,avg(v),v.length]).sort((a,b)=>a[1]-b[1]);
  const W=520,rowH=34,H=items.length*rowH+8,labelW=185,maxW=W-labelW-55;
  const bars=items.map(([name,val,n],i)=>{
    const y=i*rowH+6,w=Math.max(4,maxW*val/5);
    const col=val<3?'#dc2626':val<3.5?'#d97706':'#059669';
    return `<text x="0" y="${y+15}" font-size="12" fill="#0f172a">${esc(name)}</text><rect x="${labelW}" y="${y+3}" width="${maxW}" height="18" rx="4" fill="#f1f5f9"/><rect x="${labelW}" y="${y+3}" width="${w}" height="18" rx="4" fill="${col}"/><text x="${labelW+maxW+8}" y="${y+16}" font-size="12" font-weight="600" fill="#0f172a">${val.toFixed(2)} <tspan fill="#64748b" font-weight="400">(${n})</tspan></text>`;
  }).join('');
  $('csatChart').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Average CSAT by category">${bars}</svg>`;
}
function renderTags(rows) {
  const counts={}, csats={};
  rows.forEach(r=>{r[8].split('|').filter(Boolean).forEach(t=>{(counts[t] ||= 0);counts[t]++; (csats[t] ||= []).push(r[6]);});});
  const items=Object.entries(counts).map(([t,n])=>[t,n,avg(csats[t].filter(x=>x!==null))]).sort((a,b)=>b[1]-a[1]).slice(0,7);
  const W=520,rowH=34,H=items.length*rowH+8,labelW=185,maxW=W-labelW-95;
  const max=Math.max(1,...items.map(i=>i[1]));
  const bars=items.map(([tag,n,c],i)=>{
    const y=i*rowH+6,w=maxW*n/max;
    const pill=c<2.5?'bad':c<3?'warn':'good';
    return `<text x="0" y="${y+15}" font-size="12" fill="#0f172a">${esc(tag)}</text><rect x="${labelW}" y="${y+3}" width="${maxW}" height="18" rx="4" fill="#f1f5f9"/><rect x="${labelW}" y="${y+3}" width="${w}" height="18" rx="4" fill="#2563eb"/><text x="${labelW+maxW+8}" y="${y+16}" font-size="12" font-weight="600" fill="#0f172a">${n}</text>`;
  }).join('');
  $('tagChart').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Top recurring bug tags">${bars}</svg>`;
  return items.slice(0,5).map(i=>i[0]);
}
function renderStack(rows,topTags) {
  const months=['2026-09','2026-10','2026-11'];
  const W=1100,H=220,pad={l:44,r:20,t:12,b:28},iw=W-pad.l-pad.r,ih=H-pad.t-pad.b;
  const cells=months.map((m,mi)=>{
    const rs=rows.filter(r=>r[1]===m);
    const counts=topTags.map(t=>rs.filter(r=>r[8].split('|').includes(t)).length);
    return {m,total:counts.reduce((a,b)=>a+b,0),counts};
  });
  const max=Math.max(10,...cells.map(c=>c.total));
  const bw=120;
  let svg=[0,.5,1].map(f=>{const y=pad.t+ih*(1-f);return `<line x1="${pad.l}" y1="${y}" x2="${W-pad.r}" y2="${y}" stroke="#e2e8f0"/><text x="${pad.l-8}" y="${y+4}" text-anchor="end" font-size="11" fill="#64748b">${Math.round(max*f)}</text>`}).join('');
  cells.forEach((c,mi)=>{
    const cx=pad.l+iw*(mi+0.5)/3, x=cx-bw/2;
    let yBottom=pad.t+ih;
    c.counts.forEach((n,ti)=>{
      if(!n)return;
      const h=ih*n/max; yBottom-=h;
      svg+=`<rect x="${x}" y="${yBottom}" width="${bw}" height="${h}" fill="${COLORS[ti]}"><title>${esc(topTags[ti])} · ${c.m}: ${n}</title></rect>`;
    });
    svg+=`<text x="${cx}" y="${H-8}" text-anchor="middle" font-size="12" fill="#64748b">${c.m}</text><text x="${cx}" y="${pad.t+ih-ih*c.total/max-6}" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">${c.total}</text>`;
  });
  $('trendStack').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly bug tag trend">${svg}</svg>`;
  $('trendLegend').innerHTML=topTags.map((t,i)=>`<span><i class="swatch" style="background:${COLORS[i]}"></i>${esc(t)}</span>`).join('');
}
function renderFrtTable(rows) {
  const groups=[['Overall', rows], ['Category', rows], ['Priority', rows]];
  const out=[];
  groups.forEach(([type,rs])=>{
    const map={};
    rs.forEach(r=>{const k=type==='Overall'?'All tickets':r[type==='Category'?2:3];(map[k] ||= []).push(r[5]);});
    Object.entries(map).forEach(([k,a])=>out.push([type,k,a.length,avg(a),median(a),p90(a),pct(a.filter(x=>x>60).length,a.length)]));
  });
  $('frtTable').innerHTML='<thead><tr><th>Scope</th><th>Segment</th><th class="num">Tickets</th><th class="num">Avg (min)</th><th class="num">Median</th><th class="num">P90</th><th class="num">&gt;60 min</th></tr></thead><tbody>'+
    out.map(([t,k,n,a,m,p,b])=>`<tr><td>${t}</td><td>${esc(k)}</td><td class="num">${n}</td><td class="num">${a.toFixed(1)}</td><td class="num">${m.toFixed(0)}</td><td class="num">${p.toFixed(0)}</td><td class="num">${b.toFixed(1)}%</td></tr>`).join('')+'</tbody>';
}
function render() {
  const rows=filtered();
  renderKpis(rows);
  renderMonthly(rows);
  renderCsat(rows);
  const topTags=renderTags(rows);
  renderStack(rows,topTags);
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
    rows = conn.execute("""
        SELECT ticket_id, substr(ticket_created_at,1,7), ticket_category,
               ticket_priority, ticket_channel, first_response_minutes,
               csat_rating, ticket_status, bug_tags
        FROM tickets ORDER BY ticket_created_at
    """).fetchall()
    conn.close()
    payload = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]] for r in rows]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(HTML.replace("__ROWS__", json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes, {len(payload)} embedded rows)")


if __name__ == "__main__":
    main()
