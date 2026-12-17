"use strict";

// The bundled data file works offline without a server.
const data=window.CASEBOOK, rows=data.rows, $=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('en-US'), pct=(n,d)=>d?(100*n/d).toFixed(1)+'%':'—';
function esc(x){let el=document.createElement('span');el.textContent=x??'—';return el.innerHTML}
function date(s){return new Date(s+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})}
const first=rows[0].filed, end=rows[0].as_of;
$('badge').textContent=data.demo?'Synthetic data':'Local data';
$('subtitle').textContent='Filings since '+date(first)+'  ·  Snapshot on '+ date(end);
$('foot').textContent=data.demo?'Fictional case records for analysis practice. Figures do not describe actual courts.':'Local snapshot. Exported rows reflect the active filters.';
for(let k of ['city','category','outcome'])for(let s of [...new Set(rows.map(r=>r[k]).filter(Boolean))].sort())$(k).add(new Option(s,s));
let selected=rows, results=[], yearly=false, page=0, detail=false;
const empty='<div class="empty">No matching cases</div>';

// Recalculate the overview for the selected city and category.
function summarize(){
 const n=selected.length, closed=selected.filter(r=>r.closed), c=closed.length,pending=selected.filter(r=>!r.closed),p=n-c;
 const days=closed.map(r=>r.resolution_days).sort((a,b)=>a-b),median=c?(days[Math.floor(c/2)]+days[Math.floor((c-1)/2)])/2:null;
 const old=pending.filter(r=>r.age_days>365).length;
 $('metrics').innerHTML=[['Total cases',fmt(n),'All filings in selection',''],['Completed',fmt(c),n?pct(c,n)+' of filings':'No filings','teal'],['Pending',fmt(p),fmt(old)+' over 365 days','orange'],['Median resolution',c?fmt(median)+' days':'—','Completed cases only','']].map(([a,b,d,k],i)=>'<button class="metric" data-status="'+['','Completed','Pending','Completed'][i]+'" title="View matching cases"><span>'+a+'</span><b class="'+k+'">'+b+'</b><small>'+d+'</small></button>').join('');
 const groups=new Map();
 for(let r of selected){if(!groups.has(r.category))groups.set(r.category,[0,0]);let a=groups.get(r.category);a[0]++;if(r.closed)a[1]++}
 const cats=[...groups].sort((a,b)=>b[1][0]-a[1][0]);
 $('cats').innerHTML=cats.map(([k,[t,v]])=>'<button class="cat" title="'+v+' completed, '+(t-v)+' pending"><span>'+esc(k)+'</span><span class="track"><span style="width:'+100*t/cats[0][1][0]+'%"><i style="width:'+100*v/t+'%"></i><em style="flex:1"></em></span></span><b>'+fmt(t)+'</b></button>').join('')||empty;
 const outs=new Map();for(let r of closed)outs.set(r.outcome,(outs.get(r.outcome)||0)+1);
 $('outcomes').innerHTML=[...outs].sort((a,b)=>b[1]-a[1]).map(([k,v])=>'<button class="out"><span>'+esc(k)+'</span><span class="track"><i style="width:'+100*v/c+'%"></i></span><b>'+fmt(v)+'</b><small>'+pct(v,c)+'</small></button>').join('')||'<p>No completed cases</p>';
 const recent=pending.filter(r=>r.age_days<=90).length;
 $('age').innerHTML=[['0–90 days',recent],['91–365 days',p-recent-old],['Over 365 days',old]].map(([k,v],i)=>'<button data-status="'+['recent','middle','aged'][i]+'"><small>'+k+'</small><b>'+fmt(v)+'</b><span class="track"><i style="width:'+(p?v*100/p:0)+'%"></i></span></button>').join('');
 $('ageNote').innerHTML=p?'<p><strong>'+pct(old,p)+'</strong> of pending cases have been open for over a year.</p>':'<p>No pending cases</p>';plot()
}


// Count the two events on their own dates, including months with no events.
function plot(){
 const buckets=new Map(),step=yearly?4:7;
 for(let d=new Date(first.slice(0,7)+'-01T00:00:00Z');d.toISOString().slice(0,10)<=end;d.setUTCMonth(d.getUTCMonth()+1))buckets.set(d.toISOString().slice(0,step),[0,0]);
 for(let r of selected){
   buckets.get(r.filed.slice(0,step))[0]++;
   if(r.closed)buckets.get(r.closed.slice(0,step))[1]++;
 }
 const pts=[...buckets],N=pts.length,w=Math.max(255,$('plot').clientWidth),h=209,
  peak=Math.max(1,...pts.flatMap(a=>a[1])),tick=Math.max(1,Math.ceil(peak/4/(peak>=100?25:peak>20?5:1))*(peak>=100?25:peak>20?5:1)),
  gap=(w-56)/N, x=i=>40+gap*(i+.5),y=v=>h-34-v*(h-47)/(tick*4);
 const label=s=>yearly?s:new Date(s+'-01T00:00:00Z').toLocaleString('en-GB',{month:'short',year:'2-digit',timeZone:'UTC'});
 let svg='<svg height="'+h+'" role="img" aria-label="Filed and closed cases by '+(yearly?'year':'month')+'">';
 for(let i=0;i<=4;i++){let Y=y(i*tick);svg+='<path d="M38 '+Y+' H'+(w-7)+'" stroke="#e0e8eb" stroke-dasharray="3 3"/><text x="29" y="'+(Y+4)+'" text-anchor="end">'+fmt(i*tick)+'</text>'}
 for(let j=0;j<2;j++){
  const color=['#345f85','#0a9481'][j];
  svg+='<polyline fill="none" points="'+pts.map((a,i)=>x(i)+','+y(a[1][j])).join(' ')+'" stroke="'+color+'" stroke-width="2.6" stroke-linejoin="round"/>';
  pts.forEach(([k,v],i)=>{svg+='<circle cx="'+x(i)+'" cy="'+y(v[j])+'" r="'+(N>15?2:4)+'" fill="'+color+'"/>'})
 }
 const freq=Math.max(1,Math.ceil(65/gap));
 pts.forEach(([k,v],i)=>{
   if(i%freq===0&&x(i)<w-18)svg+='<text x="'+x(i)+'" y="'+(h-10)+'" text-anchor="middle">'+label(k)+'</text>';
   svg+='<rect tabindex="0" aria-label="'+label(k)+', '+v[0]+' filed, '+v[1]+' closed" x="'+(x(i)-gap/2)+'" width="'+gap+'" height="'+(h-22)+'" fill="transparent" data-i="'+i+'"/>'
 });
 $('plot').innerHTML=svg+'</svg><div hidden id="tip"></div>';
 for(let el of $('plot').querySelectorAll('rect')){
   el.onpointerenter=el.onfocus=()=>{let i=+el.dataset.i,[k,[f,c]]=pts[i];$('tip').innerHTML='<b>'+label(k)+'</b><br>'+fmt(f)+' filed · '+fmt(c)+' closed';$('tip').style.left=Math.max(0,Math.min(w-175,x(i)+(x(i)>w/2?-175:10)))+'px';$('tip').hidden=false};
   el.onpointerleave=el.onblur=()=>$('tip').hidden=true;
 }
 let yr=end.slice(0,4),f=selected.filter(r=>r.filed.startsWith(yr)).length,c=selected.filter(r=>r.closed?.startsWith(yr)).length;
 $('note').innerHTML='<strong>'+yr+' through '+date(end).slice(0,-5)+'</strong> &nbsp; '+fmt(f)+' filed, '+fmt(c)+' closed. Pending cases '+(f===c?'stayed level.':(f>c?'rose':'fell')+' by <strong>'+fmt(Math.abs(f-c))+'</strong>.')
}

// The register uses the same city and category as the overview.
const PAGE_SIZE = 12;
function matchesStatus(row, status) {
  switch (status) {
    case 'recent': return !row.closed && row.age_days <= 90;
    case 'middle': return row.age_days > 90 && row.age_days <= 365;
    case 'aged': return row.age_days > 365;
    default: return !status || row.status === status;
  }
}

function list() {
  const search = $('search').value.trim().toLowerCase();
  const status = $('status').value;
  const outcome = $('outcome').value;
  results = selected.filter(row =>
    matchesStatus(row, status) &&
    (!outcome || row.outcome === outcome) &&
    row.case_id.toLowerCase().includes(search)
  );
  const n = results.length;
  const start = page * PAGE_SIZE;
  const stop = Math.min(n, start + PAGE_SIZE);
  $('body').innerHTML = results.slice(start, stop).map(row => {
    const cells = [row.case_id, row.city, row.category, row.filed, row.closed,
      row.status, row.outcome, row.resolution_days ?? row.age_days];
    return '<tr>' + cells.map((value, i) => {
      const shade = i === 5 ? (row.closed ? 'teal' : 'orange') : '';
      return '<td class="' + shade + '">' + esc(value) + '</td>';
    }).join('') + '</tr>';
  }).join('') || '<tr><td colspan="8">No matching cases. Change the filters or select Reset.</td></tr>';
  $('prev').disabled = page === 0;
  $('next').disabled = stop >= n;
  $('export').disabled = n === 0;
  $('count').textContent = n
    ? fmt(start + 1) + '–' + fmt(stop) + ' of ' + fmt(n) + ' cases'
    : '0 cases';
}

function refresh() {
  selected = rows.filter(row =>
    ['city', 'category'].every(k => !$(k).value || row[k] === $(k).value)
  );
  page = 0;
  if (detail) list();
  else summarize();
}

function activate(id, active) {
  $(id).classList.toggle('active', active);
  $(id).setAttribute('aria-pressed', String(active));
}

function show(showList) {
  detail = showList;
  $('details').hidden = !detail;
  $('summary').hidden = detail;
  $('title').textContent = detail ? 'Case register' : 'Legal case analytics';
  activate('overview', !detail);
  activate('register', detail);
  refresh();
  window.scrollTo(0, 0);
}

function drillDown(status = '', outcome = '') {
  $('status').value = status;
  $('outcome').value = outcome;
  $('search').value = '';
  show(true);
  $('register').focus({preventScroll: true});
}

function setPeriod(annual) {
  yearly = annual;
  activate('year', annual);
  activate('month', !annual);
}

// One handler covers all chart buttons, including rows rebuilt after filtering.
$('summary').addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  if (button.hasAttribute('data-status')) drillDown(button.dataset.status);
  else if (button.classList.contains('cat')) {
    $('category').value = button.firstElementChild.textContent;
    drillDown();
  } else if (button.classList.contains('out')) {
    drillDown('Completed', button.firstElementChild.textContent);
  }
});

for (const k of ['city','category','status','outcome']) $(k).onchange = refresh;
$('search').oninput = refresh;
$('overview').onclick = () => show(false);
$('register').onclick = () => show(true);
$('old').onclick = () => drillDown('aged');
$('prev').onclick = () => { page--; list(); };
$('next').onclick = () => { page++; list(); };
$('month').onclick = () => { setPeriod(false); plot(); };
$('year').onclick = () => { setPeriod(true); plot(); };
let resetTimer;
$('reset').onclick = () => {
  for (const k of ['city','category','search','status','outcome']) $(k).value = '';
  setPeriod(false);
  refresh();
  $('reset').textContent = 'Reset ✓';
  clearTimeout(resetTimer);
  resetTimer = setTimeout(() => $('reset').textContent = 'Reset', 1200);
};

// Export every matching record, including pages outside the current view.
$('export').onclick = () => {
  const fields = Object.keys(rows[0]);
  const values = [fields, ...results.map(row => fields.map(k => row[k]))];
  const csv = values.map(row =>
    row.map(v => '"' + String(v ?? '').replaceAll('"', '""') + '"').join(',')
  ).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob(['\ufeff' + csv], {type: 'text/csv;charset=utf-8'}));
  link.download = 'case-selection.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
};

window.addEventListener('resize', () => { if (!detail) plot(); });
refresh();
$('startup').hidden = true;
