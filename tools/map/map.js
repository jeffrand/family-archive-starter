// Ancestor map for the family website. Uses the page's own globals: P, T, DATA, VIEWER, esc, relText, view.
// Data files: map/basemap.js (outlines) and map/places.js (coordinates). Entry point: drawAncestorMap(id, q).
(() => {
'use strict';

/* ---------- place names to coordinates ---------- */
const nm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/ł/g,'l')
  .replace(/\bsaint\b/g,'st').replace(/\bmount\b/g,'mt').replace(/\bfort\b/g,'ft').replace(/[.'’]/g,'').trim();
const STATES = {alabama:'AL',alaska:'AK',arizona:'AZ',arkansas:'AR',california:'CA',colorado:'CO',connecticut:'CT',delaware:'DE','district of columbia':'DC',florida:'FL',georgia:'GA',idaho:'ID',illinois:'IL',indiana:'IN',iowa:'IA',kansas:'KS',kentucky:'KY',louisiana:'LA',maine:'ME',maryland:'MD',massachusetts:'MA',michigan:'MI',minnesota:'MN',mississippi:'MS',missouri:'MO',montana:'MT',nebraska:'NE',nevada:'NV','new hampshire':'NH','new jersey':'NJ','new mexico':'NM','new york':'NY','north carolina':'NC','north dakota':'ND',ohio:'OH',oklahoma:'OK',oregon:'OR',pennsylvania:'PA','rhode island':'RI','south carolina':'SC','south dakota':'SD',tennessee:'TN',texas:'TX',utah:'UT',vermont:'VT',virginia:'VA',washington:'WA','west virginia':'WV',wisconsin:'WI',wyoming:'WY','massachusetts bay':'MA','plymouth colony':'MA','new netherland':'NY','new amsterdam':'NY'};
const ABBR = new Set(Object.values(STATES));
const LANDS = {england:'GB',wales:'GB',scotland:'GB','united kingdom':'GB',uk:'GB','great britain':'GB',ireland:'IE','northern ireland':'IE',ulster:'IE',
  ontario:'CA_',quebec:'CA_','nova scotia':'CA_','new brunswick':'CA_','upper canada':'CA_','lower canada':'CA_',manitoba:'CA_',saskatchewan:'CA_',alberta:'CA_','british columbia':'CA_',newfoundland:'CA_','the bahamas':'BS_',europe:'EU'};
// Historic European regions that can stand where a country would. Country names come from places.js (built by map_source/build.js).
const EU = ['prussia','east prussia','west prussia','kingdom of prussia','russian empire','austria-hungary','austrian empire','hesse','baden','palatinate','hanover','westphalia','bavaria','wurttemberg','saxony','silesia','pomerania','posen','bohemia','moravia','galicia','transylvania','alsace','lorraine','normandy','brittany','picardy','sicily','sardinia'];
const US = /^(usa|us|united states|united states of america|america|british america|colonial america|new england)$/;
const FAMOUS = {boston:'MA','new york city':'NY',manhattan:'NY',brooklyn:'NY',bronx:'NY','the bronx':'NY',philadelphia:'PA',pittsburgh:'PA',milwaukee:'WI',buffalo:'NY',chicago:'IL',london:'GB',berlin:'EU'};
let GZ = null, STATE_AT = null;
function loadPlaces(){
  if(GZ) return;
  GZ = {}; STATE_AT = window.FA_PLACES.states;
  const unpack = s => new Map(s ? s.split('\n').map(l => { const a = l.split('|'); return [a[0], [+a[1], +a[2]]]; }) : []);
  for(const r in window.FA_PLACES.g){ const [t, a] = window.FA_PLACES.g[r]; GZ[r] = {towns:unpack(t), areas:unpack(a)}; }
}
const regionOf = tok => {
  let t = nm(tok).replace(/\s+/g,' ');
  if(ABBR.has(tok.replace(/\./g,'').trim())) return tok.replace(/\./g,'').trim();
  if(t === 'dc' || t === 'washington dc') return 'DC';
  t = t.replace(/^(province|colony|state|kingdom|commonwealth) of /,'').replace(/ (colony|province|bay colony)$/, m => m === ' bay colony' ? ' bay' : '');
  if(nm(tok) === 'plymouth colony') return 'MA';
  return STATES[t] || LANDS[t] || window.FA_PLACES.lands[t] || (EU.includes(t) ? 'EU' : null);
};
const clean = t => nm(t).replace(/\?/g,'').replace(/^(probably|prob|possibly|perhaps|likely|near|nr|about|at|in|of|the town of|town of|city of|village of|parish of|rural|old|now|later|then|modern|present-day)\s+/,'')
  .replace(/^(probably|near|of|in)\s+/,'').replace(/\s+(township|twp|borough|boro|village|parish|town|city proper|precinct|manor district|patent|area)$/,'').replace(/\s+/g,' ').trim();
const isCounty = t => /\b(county|co|province|district|region)$/.test(t) || /^(county|co) /.test(t);
const bare = t => t.replace(/\s+(county|co|province|district|region)$/,'').replace(/^(county|co)\s+/,'');
const km = (a, b) => { const r = Math.PI/180, x = (b[1]-a[1])*r*Math.cos((a[0]+b[0])*r/2), y = (b[0]-a[0])*r; return Math.hypot(x, y)*6371; };
const cache = new Map();
// Returns {at:[lat,lon], prec:'town'|'county'|'region', rough:bool} or null
function locate(text){
  if(!text) return null;
  if(cache.has(text)) return cache.get(text);
  const r = locate0(text);
  cache.set(text, r);
  return r;
}
function locate0(text){
  const unsure = /\b(probably|possibly|perhaps|likely|near|or)\b|\?|\/|;/i.test(text);
  const outer = text.replace(/\([^)]*\)/g,' '), inner = [...text.matchAll(/\(([^)]*)\)/g)].map(m => m[1]).join(', ');
  const split = s => s.split(/[,;\/]|\s+or\s+|\s+and\s+/i).map(x => x.trim()).filter(x => /[a-z]/i.test(x) && !US.test(nm(x)));
  const A = split(outer), B = split(inner);
  let region = null, ri = -1, toks = A;
  for(let i = A.length-1; i >= 0; i--){ region = regionOf(A[i]); if(region){ ri = i; break; } }
  if(!region) for(let i = B.length-1; i >= 0; i--){ region = regionOf(B[i]); if(region){ ri = A.length; toks = [...A]; break; } }
  let guessed = false;
  if(!region){
    for(const t of A){ const c = clean(t); if(FAMOUS[c]){ region = FAMOUS[c]; break; } }
    if(!region) for(const t of [...A, ...B]){      // no state or country written: accept only a name found in exactly one region
      const c = bare(clean(t)), hit = Object.keys(GZ).filter(r => GZ[r].towns.has(c) || GZ[r].areas.has(c));
      if(hit.length === 1){ region = hit[0]; break; }
    }
    if(!region) return null;
    guessed = !A.some(t => FAMOUS[clean(t)]);
    ri = A.length;
  }
  const g = GZ[region] || {towns:new Map(), areas:new Map()};
  const look = list => {
    let town = null, area = null, label = '';
    for(const raw of list){
      const c = clean(raw), forms = [c];
      const m = c.match(/\b(?:in|near|at|of)\s+(.+)$/); if(m) forms.push(m[1]);
      if(c.includes('-')) forms.push(c.replace(/-/g,' '));
      for(const f of forms){
        if(!town && !isCounty(f) && g.towns.has(f)){ town = g.towns.get(f); label = raw; }
        if(!area && g.areas.has(bare(f)) && (isCounty(f) || !g.towns.has(f))) area = g.areas.get(bare(f));
        if(!area && isCounty(f) && g.towns.has(bare(f)) && !g.areas.has(bare(f))) area = g.towns.get(bare(f));
      }
    }
    return {town, area, label};
  };
  const before = toks.slice(0, ri), a = look(before);
  if(!a.town){ const b = look(B); if(b.town){ a.town = b.town; a.label = b.label; } if(!a.area) a.area = b.area; }
  const ctown = a.town && a.area && region !== 'EU' && km(a.town, a.area) > 90 ? null : a.town;   // same name, wrong county
  if(ctown) return {at:ctown, prec:'town', rough:unsure || guessed, label:a.label};
  if(a.area) return {at:a.area, prec:'county', rough:true};
  if(ri < A.length){
    const own = bare(clean(A[ri]));
    if(g.areas.has(own)) return {at:g.areas.get(own), prec:'region', rough:true};
  }
  if(STATE_AT[region]) return {at:STATE_AT[region], prec:'region', rough:true};
  const land = [...A, ...B].map(t => bare(clean(t))).find(t => g.areas.has(t));
  return land ? {at:g.areas.get(land), prec:'region', rough:true} : null;
}

/* ---------- people to journeys ---------- */
const plain = html => { const t = document.createElement('template'); t.innerHTML = html; return t.content.textContent.replace(/\s+/g,' ').trim(); };
function placeIn(html){                      // "1629-11-21<br>Ridgewell, Essex, England <span…"
  if(!html) return '';
  const parts = String(html).split(/<br\s*\/?>/i);
  const seg = parts.length > 1 ? parts[1] : (/^\s*[^<]*\d{4}/.test(parts[0]) ? '' : parts[0]);
  const s = plain(seg.replace(/<(span|sup)[\s\S]*$/i,''));
  return /^[-–—?]?$|^unknown$/i.test(s) ? '' : s;
}
const yearOf = s => { const m = String(s || '').replace(/<[\s\S]*$/,'').match(/\b(1[0-9]{3}|20[0-9]{2})\b/); return m ? +m[1] : null; };
function facts(id){
  const p = P[id] || {}, t = T[id] || {}, span = String(t.d || '').split(/[–-]/);
  const bp = placeIn(p.birth) || (/[a-z]/i.test(t.bp || '') ? t.bp : ''), dp = placeIn(p.death), up = placeIn(p.burial);
  return {id, name:t.n || p.name || id, sex:t.s,
    by: yearOf(p.birth) || +p.by || yearOf(span[0]), dy: yearOf(p.death) || (span.length > 1 ? yearOf(span[1]) : null) || yearOf(p.ddate),
    bp, dp: dp || up, buried: !dp && !!up, living: !!p.living};
}
const MOVES = /\b(resid|census|lived|living at|immigra|emigra|arriv|passenger|naturali|moved|settle|removal|marriage|married|farm|homestead|draft)/i;
const NOTSELF = /\b(son|daughter|child|children|brother|sister|father|mother|parent|wife|husband|widow|grand|obituar)/i;
function recorded(id){                        // dated, placed rows of the person's own timeline table
  const html = (P[id] || {}).body; if(!html || !html.includes('timeline')) return [];
  const t = document.createElement('template'); t.innerHTML = html;
  const tab = t.content.querySelector('table.timeline'); if(!tab) return [];
  const head = [...tab.querySelectorAll('th')].map(h => h.textContent.trim().toLowerCase());
  const ci = n => head.findIndex(h => h.startsWith(n)), di = Math.max(0, ci('date')), ei = ci('event') < 0 ? 1 : ci('event'), pi = ci('place') < 0 ? 2 : ci('place');
  const out = [];
  tab.querySelectorAll('tr').forEach(tr => {
    const c = tr.querySelectorAll('td'); if(c.length <= pi) return;
    const what = c[ei].textContent.trim(), y = yearOf(c[di].textContent), where = c[pi].textContent.replace(/\[[^\]]*\]/g,'').trim();
    if(y && where && MOVES.test(what) && !NOTSELF.test(what)) out.push({y, where, what});
  });
  return out.sort((a, b) => a.y - b.y);
}
function lineage(root, maxGen){
  const L = new Map([[root, {d:0, child:null, br:-1}]]);
  let row = [root];
  const gps = [];
  for(const par of (T[root].p || [])) for(const g of ((T[par] || {}).p || [])) gps.push(g);
  for(let d = 1; row.length && d <= maxGen; d++){
    const next = [];
    for(const c of row) for(const par of ((T[c] || {}).p || [])){
      if(!T[par] || L.has(par)) continue;
      L.set(par, {d, child:c, br: d === 1 ? -1 : d === 2 ? gps.indexOf(par) : L.get(c).br});
      next.push(par);
    }
    row = next;
  }
  return {L, gps};
}
const nth = n => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th','st','nd','rd'][n % 10] || 'th');
function rel(d, sex){
  const w = sex === 'M' ? 'father' : sex === 'F' ? 'mother' : 'parent';
  return d === 0 ? '' : d === 1 ? w : d === 2 ? 'grand' + w : d === 3 ? 'great-grand' + w : nth(d-2) + ' great-grand' + w;
}
function journeys(root, maxGen, moves){
  const {L, gps} = lineage(root, maxGen), F = new Map(), list = [], off = [];
  for(const id of L.keys()) F.set(id, facts(id));
  for(const [id, l] of L){                    // children come first, so a missing birth year can lean on the child's
    const f = F.get(id), kid = l.child && F.get(l.child);
    f.y0 = f.by || (kid ? kid.y0 - 28 : (f.dy ? f.dy - 60 : 1900));
  }
  for(const [id, l] of L){
    const f = F.get(id), kid = l.child && F.get(l.child), stops = [];
    const add = (kind, where, y, known, extra) => { const g = locate(where); if(g) stops.push({kind, where, y, known, ...g, ...extra}); };
    add('born', f.bp, f.y0, !!f.by);
    if(moves) for(const m of recorded(id)) add('rec', m.where, m.y, true, {what:m.what});
    if(kid && kid.bp){
      const g = locate(kid.bp);
      // a county or state centre tells us nothing new about the parent if a better point is already there
      if(g && g.prec !== 'region') add('kid', kid.bp, Math.max(kid.y0, f.y0 + 1), !!kid.by, {kid:l.child});
      else if(g && !stops.length) add('kid', kid.bp, Math.max(kid.y0, f.y0 + 1), !!kid.by, {kid:l.child});
    }
    const lastY = stops.length ? stops[stops.length-1].y : f.y0;
    if(f.dp) add('died', f.dp, f.dy || Math.max(lastY + 1, f.y0 + 60), !!f.dy, {buried:f.buried});
    const rank = {born:0, rec:1, kid:1, died:2};
    stops.sort((a, b) => rank[a.kind] - rank[b.kind] || a.y - b.y);
    const o = {id, ...l, f, stops, segs:[]};
    // being known only through a child's birthplace is not a place for this person
    (stops.some(s => s.kind !== 'kid') ? list : off).push(o);
    // a line for each change of place; vague points already covered by a nearby better one are not a move
    let prev = null;
    for(const s of stops){
      if(prev){
        const dist = km(prev.at, s.at);
        const vague = s.prec === 'region' || prev.prec === 'region';
        const same = dist < 1.5 || (vague && dist < 330 && sameLand(prev, s)) || ((s.prec === 'county' || prev.prec === 'county') && dist < 40);
        if(same){ if(prev.prec === 'region' && s.prec !== 'region' && !o.segs.length) { prev = {...s, y:prev.y}; o.start = s; } else prev = {...prev, y:s.y}; continue; }
        o.segs.push({a:prev, b:s, y0:prev.y, y1:Math.max(s.y, prev.y + 1), km:dist, rough:prev.rough || s.rough, o});
      }
      prev = s;
    }
  }
  return {list, off, gps, L, F};
}
const sameLand = (a, b) => (a.at[1] < -30) === (b.at[1] < -30);

/* ---------- view ---------- */
const INK = '#202122', COLORS = ['#1f5fd0','#e8590c','#00a38c','#a3247f'], OWN = '#54595d';
const mercY = lat => -Math.log(Math.tan(Math.PI/4 + lat*Math.PI/360)) * 180/Math.PI;
const css = `
.amap{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;margin-top:10px}
.amap .stage{position:relative;height:calc(100vh - 290px);min-height:430px;border:1px solid var(--line);background:#e9f0f5;overflow:hidden}
.amap canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}
.amap canvas.drag{cursor:grabbing} .amap canvas.hit{cursor:pointer}
.amap canvas:focus-visible{outline:2px solid var(--link);outline-offset:-2px}
.amap .tip{position:absolute;z-index:3;pointer-events:none;background:#fff;border:1px solid var(--line);box-shadow:0 2px 8px rgba(0,0,0,.15);padding:7px 10px;font-size:13px;line-height:1.4;max-width:270px;display:none}
.amap .views{position:absolute;right:10px;top:10px;display:flex;gap:4px;z-index:2}
.amap .views .btn{background:#fff}
.amap aside{height:calc(100vh - 290px);min-height:430px;overflow:auto;border:1px solid var(--line);padding:10px 13px;font-size:14px;line-height:1.45;background:#fff}
.amap aside h3{margin:0 0 6px;font-size:16px} .amap aside h4{margin:14px 0 4px;font-size:14px}
.amap aside ol,.amap aside ul{margin:0;padding-left:18px} .amap aside li{margin:0 0 7px}
.amap .lk{background:none;border:0;padding:0;font:inherit;color:var(--link);cursor:pointer;text-align:left} .amap .lk:hover{text-decoration:underline}
.amkey{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 0}
.amkey button{display:inline-flex;align-items:center;gap:7px}
.amkey i{width:18px;height:4px;border-radius:2px;display:inline-block;flex:none}
.amtime{display:flex;align-items:center;gap:10px;margin-top:10px}
.amtime input{flex:1;min-width:0} .amtime output{min-width:7.5em;font-variant-numeric:tabular-nums;font-weight:600}
.amtime .btn{min-width:68px}
.amtab{max-height:420px;overflow:auto} .amtab table{font-size:13px;width:100%}
@media(max-width:900px){.amap{grid-template-columns:minmax(0,1fr)} .amap .stage{height:62vh;min-height:340px} .amap aside{height:auto;min-height:0;max-height:60vh}}`;

let stop = null;                              // tears down the previous map's listeners and animation
window.drawAncestorMap = function(root, q){
  if(stop) stop();
  loadPlaces();
  if(!document.getElementById('amap-css')){ const s = document.createElement('style'); s.id = 'amap-css'; s.textContent = css; document.head.append(s); }
  const gens = q.get('g') && q.get('g') !== 'all' ? +q.get('g') : Infinity, moves = q.get('moves') === '1';
  const J = journeys(root, gens, moves), {list, off, gps, L, F} = J;
  const byId = new Map(list.map(o => [o.id, o])), me = T[root].n, you = root === VIEWER;
  const go = (id, g = gens, m = moves) => { location.hash = `#/map/${id}?g=${g === Infinity ? 'all' : g}${m ? '&moves=1' : ''}`; };
  const col = br => br < 0 ? OWN : COLORS[br];
  const lab = (id, extra='') => `<button class="lk" data-who="${id}">${esc(F.get(id).name)}</button>${extra}`;
  const y = v => v == null ? '' : v;
  const nAnc = list.length + off.length - 1;
  const nBr = gps.map((_, i) => list.filter(o => o.br === i).length);

  view.innerHTML = `<h1 class="title">Ancestor map of ${esc(me)}</h1>
    <div class="subtitle">Each line is one ancestor's journey: from where they were born, to where the child who leads to ${esc(me)} was born, to where they died.</div>
    <div class="treebar">
      <label>Generations <select id="am-g">${[2,3,4,5,6,8,10,12].map(n => `<option ${n===gens?'selected':''}>${n}</option>`).join('')}<option value="all" ${gens===Infinity?'selected':''}>All</option></select></label>
      <label title="Adds homes, census entries, marriages and arrivals from each person's timeline"><input type="checkbox" id="am-m" ${moves?'checked':''}> Show stops along the way</label>
      <span class="sep"></span>
      ${VIEWER && !you ? `<a class="btn" href="#/map/${VIEWER}">Me</a>` : ''}
      <input id="am-j" class="filter" style="width:220px;margin:0" placeholder="Map another person…" aria-label="Map another person" list="am-l">
      <datalist id="am-l">${Object.entries(T).filter(([i]) => P[i]).map(([i, t]) => `<option value="${esc(t.n)} (${i})">`).join('')}</datalist>
    </div>
    <div class="amkey" role="group" aria-label="Family branches">${gps.map((g, i) => L.has(g) ? `<button class="btn" data-br="${i}" aria-pressed="false" title="Show only this branch"><i style="background:${COLORS[i]}"></i>${esc(T[g].n)}'s side <span class="muted">${nBr[i]}</span></button>` : '').join('')}</div>
    <div class="amap">
      <div>
        <div class="stage"><canvas tabindex="0" role="img" aria-label="Map of ancestors' journeys. The same journeys are listed in the table below the map."></canvas>
          <div class="views"><button class="btn" data-v="all">Everyone</button><button class="btn" data-v="am">Americas</button><button class="btn" data-v="eu">Europe and east</button><button class="btn" data-v="+" aria-label="Zoom in">+</button><button class="btn" data-v="-" aria-label="Zoom out">−</button></div>
          <div class="tip"></div></div>
        <div class="amtime"><button class="btn" id="am-p">▶ Play</button><input type="range" id="am-y" step="1" aria-label="Year"><output id="am-o"></output></div>
      </div>
      <aside aria-live="polite"></aside>
    </div>
    <p class="muted" style="font-size:13px;margin:8px 0 14px">Dashed lines and hollow dots are approximate: the record names only a county, state or country, or the place is uncertain. The dates of the moves themselves are rarely recorded, so a line fills in between the two dates it connects.</p>
    <details><summary>All journeys as a table (${list.length})</summary><div class="amtab"></div></details>
    ${off.length ? `<details><summary>Not on the map: ${off.length} ${off.length===1?'ancestor':'ancestors'} with no usable place yet</summary><ul>${off.map(o => `<li><a href="#/person/${o.id}">${esc(o.f.name)}</a> <span class="muted">${esc((T[o.id]||{}).d||'')} · ${rel(o.d, o.f.sex)}${[o.f.bp, o.f.dp].filter(Boolean).length ? ' · recorded as “' + esc([o.f.bp, o.f.dp].filter(Boolean).join('”, “')) + '”' : ''}</span></li>`).join('')}</ul></details>` : ''}`;

  const stage = view.querySelector('.stage'), cv = stage.querySelector('canvas'), ctx = cv.getContext('2d'), tip = stage.querySelector('.tip'), side = view.querySelector('aside');
  const sl = view.querySelector('#am-y'), outp = view.querySelector('#am-o'), playB = view.querySelector('#am-p');
  view.querySelector('#am-g').onchange = e => go(root, e.target.value === 'all' ? Infinity : +e.target.value);
  view.querySelector('#am-m').onchange = e => go(root, gens, e.target.checked);
  view.querySelector('#am-j').onchange = e => { const m = e.target.value.match(/\(([A-Z]\d{4}(?:-\d+)?)\)$/); if(m) go(m[1]); };

  /* geometry */
  const xy = at => [at[1], mercY(at[0])];
  const segs = list.flatMap(o => o.segs);
  const hash = s => { let h = 7; for(const c of s) h = (h*31 + c.charCodeAt(0)) | 0; return ((h >>> 0) % 1000)/1000 - .5; };
  segs.forEach(s => { s.p = xy(s.a.at); s.r = xy(s.b.at); s.j = hash(s.o.id); });
  const dots = new Map();
  for(const o of list) for(const s of o.stops){
    const k = s.at.join();
    if(!dots.has(k)) dots.set(k, {at:s.at, p:xy(s.at), here:[], rough:true, y:Infinity, name:'', names:{}});
    const d = dots.get(k); d.here.push({o, s}); d.y = Math.min(d.y, s.y);
    if(s.prec === 'town') d.rough = false;
    const n = (s.label || s.where.replace(/\([^)]*\)/g,'').split(/[,;\/]/)[0]).replace(/^\s*(probably|near|possibly)\s+/i,'').trim(); d.names[n] = (d.names[n]||0) + 1;
  }
  for(const d of dots.values()){ d.name = Object.entries(d.names).sort((a, b) => b[1]-a[1])[0][0]; d.n = new Set(d.here.map(h => h.o.id)).size; }
  const D = [...dots.values()].sort((a, b) => b.n - a.n);
  let lo = Infinity, hi = -Infinity;
  for(const o of list) for(const s of o.stops){ lo = Math.min(lo, s.y); hi = Math.max(hi, s.y); }
  if(!list.length){ lo = 1900; hi = 2000; }
  lo = Math.floor(lo/10)*10; hi = Math.max(hi + 1, lo + 10);
  sl.min = lo; sl.max = hi; sl.value = hi;
  let year = hi, sel = null, only = null, hover = null, dotSel = null, raf = 0, playing = false;

  const base = window.FA_BASEMAP, mk = rs => { const p = new Path2D(); for(const r of rs){ for(let i = 0; i < r.length; i += 2){ const X = r[i]/100, Y = mercY(Math.max(-84, Math.min(84, r[i+1]/100))); i ? p.lineTo(X, Y) : p.moveTo(X, Y); } p.closePath(); } return p; };
  const land = base.path || (base.path = mk(base.world)), states = base.sp || (base.sp = mk(base.us));
  let k = 5, tx = 0, ty = 0, W = 0, H = 0;
  const S = p => [p[0]*k + tx, p[1]*k + ty];
  const fitTo = pts => {
    if(!pts.length) pts = [[-125, mercY(50)], [30, mercY(25)]];
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...ys), d = Math.max(...ys);
    const top = 52, pad = 44;
    k = Math.min((W - 2*pad)/Math.max(b - a, .6), (H - top - pad)/Math.max(d - c, .6), 400);
    tx = W/2 - (a + b)/2*k; ty = top + (H - top - pad)/2 - (c + d)/2*k; draw();
  };
  const shown = o => only == null || o.br === only || o.br < 0;
  const ptsOf = f => D.filter(d => d.here.some(h => shown(h.o)) && f(d)).map(d => d.p);
  const views = {all:() => fitTo(ptsOf(() => true)), am:() => fitTo(ptsOf(d => d.at[1] < -30)), eu:() => fitTo(ptsOf(d => d.at[1] >= -30))};
  if(!D.some(d => d.at[1] >= -30)) view.querySelector('[data-v=eu]').remove();
  if(!D.some(d => d.at[1] < -30)) view.querySelector('[data-v=am]').remove();

  const chainOf = id => { const c = []; for(let i = id; i; i = L.get(i).child) c.push(i); return c; };
  const size = br => br < 0 ? 0 : nBr[br], busy = nBr.map(n => n > 120);   // thin out crowded branches and keep small ones on top
  const inSel = o => !sel || sel.has(o.id);

  /* drawing */
  const ctrl = s => {                          // bow each line a little, spread by person so shared routes fan out
    const [ax, ay] = S(s.p), [bx, by] = S(s.r), dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy) || 1;
    const up = dx >= 0 ? 1 : -1, off = len*(.14 + s.j*.16) + s.j*Math.min(26, len*.4);
    return [ax, ay, (ax + bx)/2 + dy/len*off*up, (ay + by)/2 - dx/len*off*up, bx, by, len];
  };
  function text(str, x, yy, font, color){ ctx.font = font; ctx.lineWidth = 3.5; ctx.strokeStyle = 'rgba(255,255,255,.92)'; ctx.lineJoin = 'round'; ctx.strokeText(str, x, yy); ctx.fillStyle = color; ctx.fillText(str, x, yy); }
  const LANDN = [['England',52.9,-1.5],['Wales',52.4,-3.8],['Scotland',56.8,-4.2],['Ireland',53.2,-7.9],['France',46.6,2.4],['Germany',51.2,10.2],['Italy',43.2,12.2],['Poland',52,19.3],['Slovakia',48.75,19.4],['Hungary',47.1,19.3],['Switzerland',46.8,8.2],['Netherlands',52.4,5.7],['Belarus',53.4,28],['Spain',40,-3.7],['Canada',50,-85],['Bahamas',24.6,-76.4]];
  const SN = Object.fromEntries(Object.entries(STATES).filter(([n]) => !/colony|bay|nether|amster/.test(n)).map(([n, a]) => [a, n.replace(/\b[a-z]/g, c => c.toUpperCase()).replace(' Of ',' of ')]));
  function draw(){ if(!raf) raf = requestAnimationFrame(paint); }
  function paint(){
    raf = 0;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    ctx.save(); ctx.translate(tx, ty); ctx.scale(k, k);
    ctx.fillStyle = '#fbfaf6'; ctx.strokeStyle = '#c4c9cc'; ctx.lineWidth = .8/k; ctx.lineJoin = 'round';
    ctx.fill(land); ctx.stroke(land); ctx.fill(states); ctx.stroke(states); ctx.restore();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const placed = [], free = (x, yy, w, h) => { const r = [x - w/2 - 2, yy - h/2 - 1, x + w/2 + 2, yy + h/2 + 1]; if(r[0] < 0 || r[2] > W || r[1] < 0 || r[3] > H || placed.some(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1])) return false; placed.push(r); return true; };
    const all = year >= hi;
    const order = segs.slice().sort((a, b) => (inSel(a.o) - inSel(b.o)) || (a.o === hover) - (b.o === hover) || size(b.o.br) - size(a.o.br));
    const heads = [];
    for(const s of order){
      if(!shown(s.o) || s.y0 >= year && !all) continue;
      const on = inSel(s.o), hot = s.o === hover;
      if(!on && !hot && sel) ctx.globalAlpha = .09; else ctx.globalAlpha = sel || hot ? 1 : s.o.br >= 0 && busy[s.o.br] ? .3 : .75;
      let [ax, ay, cx, cy, bx, by, len] = ctrl(s); s.scr = [ax, ay, cx, cy, bx, by];
      const t = all ? 1 : Math.min(1, (year - s.y0)/(s.y1 - s.y0));
      if(t < 1){ const qx = ax + (cx - ax)*t, qy = ay + (cy - ay)*t, rx = cx + (bx - cx)*t, ry = cy + (by - cy)*t; cx = qx; cy = qy; bx = qx + (rx - qx)*t; by = qy + (ry - qy)*t; }
      ctx.strokeStyle = ctx.fillStyle = col(s.o.br); ctx.lineWidth = hot || (sel && on) ? (sel && sel.size > 40 ? 1.8 : 3) : s.o.br >= 0 && busy[s.o.br] ? 1.1 : 1.8;
      ctx.setLineDash(s.rough ? [5, 4] : []);
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.quadraticCurveTo(cx, cy, bx, by); ctx.stroke(); ctx.setLineDash([]);
      if(t < 1) heads.push([bx, by, col(s.o.br), on]);
      else if(len > 46){                       // arrowhead part way along shows direction
        const u = .56, v = 1-u, mx = v*v*ax + 2*v*u*cx + u*u*bx, my = v*v*ay + 2*v*u*cy + u*u*by, an = Math.atan2(v*(cy - ay) + u*(by - cy), v*(cx - ax) + u*(bx - cx)), z = hot || (sel && on) ? 7 : 5;
        ctx.save(); ctx.translate(mx, my); ctx.rotate(an); ctx.beginPath(); ctx.moveTo(z, 0); ctx.lineTo(-z*.8, z*.75); ctx.lineTo(-z*.8, -z*.75); ctx.fill(); ctx.restore();
      }
    }
    ctx.globalAlpha = 1;
    for(const [x, yy, c, on] of heads){ ctx.globalAlpha = on ? 1 : .15; ctx.beginPath(); ctx.arc(x, yy, 4, 0, 7); ctx.fillStyle = c; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = '#fff'; ctx.stroke(); }
    const vis = [];
    for(const d of D){
      const h = d.here.filter(h => shown(h.o) && (all || h.s.y <= year)); if(!h.length) { d.scr = null; continue; }
      const lit = h.some(h => inSel(h.o)), n = new Set(h.map(q => q.o.id)).size, [x, yy] = S(d.p), r = Math.min(11, 3.2 + Math.sqrt(n)*1.15);
      d.scr = [x, yy, r]; if(x < -20 || x > W + 20 || yy < -20 || yy > H + 20) continue;
      const brs = new Set(h.map(q => q.o.br)), c = brs.size === 1 ? col([...brs][0]) : INK;
      ctx.globalAlpha = lit ? 1 : .18; ctx.beginPath(); ctx.arc(x, yy, r, 0, 7);
      if(d.rough){ ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = c; ctx.stroke(); }
      else { ctx.fillStyle = c; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#fff'; ctx.stroke(); }
      if(d === dotSel){ ctx.beginPath(); ctx.arc(x, yy, r + 4, 0, 7); ctx.lineWidth = 2; ctx.strokeStyle = INK; ctx.stroke(); }
      if(lit) vis.push([d, x, yy, r, n]);
    }
    ctx.globalAlpha = 1;
    const mine = byId.get(root), home = mine && (mine.start || mine.stops[0]);
    if(home && (all || home.y <= year)){       // the person everyone leads to
      const [x, yy] = S(xy(home.at)); ctx.beginPath(); for(let i = 0; i < 10; i++){ const a = -Math.PI/2 + i*Math.PI/5, r = i % 2 ? 5 : 12; ctx.lineTo(x + r*Math.cos(a), yy + r*Math.sin(a)); } ctx.closePath();
      ctx.fillStyle = '#ffd43b'; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = INK; ctx.lineJoin = 'round'; ctx.stroke();
      ctx.textAlign = 'left'; ctx.font = 'bold 13px sans-serif'; const w = ctx.measureText(me).width;
      const left = x + 16 + w > W; placed.push([left ? x - 16 - w : x - 12, yy - 10, left ? x + 12 : x + 16 + w, yy + 10]);
      text(me, left ? x - 16 - w : x + 16, yy, 'bold 13px sans-serif', INK);
    }
    ctx.textAlign = 'center';
    const lf = '12px sans-serif'; ctx.font = lf;
    let left = sel ? 40 : Math.max(10, Math.round(W*H/14000));
    for(const [d, x, yy, r] of vis){ if(left <= 0) break; ctx.font = lf; const w = ctx.measureText(d.name).width; for(const [cx, cy] of [[x, yy + r + 9], [x, yy - r - 9], [x + r + 5 + w/2, yy], [x - r - 5 - w/2, yy]]) if(free(cx, cy, w, 13)){ text(d.name, cx, cy, lf, INK); left--; break; } }
    // country and state names, quiet, wherever there is room left
    const gf = '11px sans-serif', names = [];
    if(k > 4) for(const [n, la, ln] of LANDN) names.push([n, la, ln]);
    if(k > 17) for(const a in STATE_AT) if(SN[a]) names.push([SN[a], ...STATE_AT[a]]);
    ctx.font = gf; ctx.fillStyle = '#8b9196';
    for(const [n, la, ln] of names){ const [x, yy] = S([ln, mercY(la)]); if(free(x, yy, ctx.measureText(n).width, 11)) ctx.fillText(n, x, yy); }
  }

  /* side panel */
  const say = s => ({born:'Born', kid:s.kid ? `${esc(F.get(s.kid).name)} born` : '', died:s.buried ? 'Buried' : 'Died', rec:esc(s.what || '')})[s.kind];
  const step = s => `${say(s)} ${s.known ? s.y : ''}${s.known ? ', ' : ' '}${esc(s.where)}`;
  const ATL = list.filter(o => o.segs.some(s => s.a.at[1] >= -30 && s.b.at[1] < -30)).map(o => ({o, s:o.segs.find(s => s.a.at[1] >= -30 && s.b.at[1] < -30)})).sort((a, b) => a.s.y1 - b.s.y1);
  const landOf = s => { const w = s.where.replace(/\([^)]*\)/g,'').split(/[,;\/]/).map(x => x.trim()).filter(x => x && !US.test(nm(x))); const l = w[w.length-1] || s.where; const r = regionOf(l); return SN[r] || l.replace(/^(probably|near)\s+/i,''); };
  function overview(more){
    const born = {}; for(const o of list) if(o.d && shown(o)){ const s = o.stops.find(s => s.kind === 'born'); if(s){ const l = landOf(s); (born[l] = born[l] || []).push(o); } }
    const top = Object.entries(born).sort((a, b) => b[1].length - a[1].length), X = ATL.filter(x => shown(x.o));
    side.innerHTML = `<h3>${only == null ? `${list.length - (byId.has(root) ? 1 : 0)} of ${nAnc} known ancestors` : esc(T[gps[only]].n) + "'s side"}</h3>
      <p style="margin:0 0 4px">Click a line to follow that ancestor down to ${esc(me)}, or click a dot to see who was there.</p>
      ${X.length ? `<h4>Crossed the Atlantic (${X.length})</h4><ul>${(more ? X : X.slice(0, 12)).map(({o, s}) => `<li>${lab(o.id)}<br><span class="muted">${s.a.known && s.b.known ? `between ${s.y0} and ${s.y1}` : s.b.known ? `by ${s.y1}` : 'date unknown'}, ${esc(landOf(s.a))} to ${esc(landOf(s.b))}</span></li>`).join('')}</ul>${!more && X.length > 12 ? `<button class="btn" data-more>Show all ${X.length}</button>` : ''}` : ''}
      ${top.length ? `<h4>Where they were born</h4><ul>${top.map(([l, a]) => `<li><button class="lk" data-land="${esc(l)}">${esc(l)}</button> <span class="muted">${a.length}</span></li>`).join('')}</ul>` : ''}`;
    side.scrollTop = 0; overview.born = born;
  }
  function person(id){
    const c = chainOf(id), o = L.get(id);
    sel = new Set(c); dotSel = null;
    side.innerHTML = `<button class="btn" data-clear>Show everyone</button>
      <h3 style="margin-top:10px">${esc(F.get(id).name)}</h3><div class="muted">${o.d ? `${you ? 'Your' : esc(me) + "'s"} ${rel(o.d, F.get(id).sex)}` : ''}</div>
      <h4>${o.d ? `The way to ${esc(me)}` : 'Places'}</h4>
      <ol>${c.map(i => { const x = byId.get(i); return `<li><a href="#/person/${i}">${esc(F.get(i).name)}</a> <span class="muted">${esc(T[i].d || '')}</span>${x ? x.stops.filter(s => s.kind !== 'kid' || i === id).map(s => `<br>${step(s)}`).join('') : '<br><span class="muted">No place recorded</span>'}</li>`; }).join('')}</ol>`;
    side.scrollTop = 0; if(!playing && year < hi) setYear(hi); draw();
  }
  function people(title, rows){
    side.innerHTML = `<button class="btn" data-clear>Show everyone</button><h3 style="margin-top:10px">${esc(title)}</h3><ul>${rows.map(([o, note]) => `<li>${lab(o.id)} <span class="muted">${rel(o.d, o.f.sex)}</span><br>${note}</li>`).join('')}</ul>`;
    side.scrollTop = 0; draw();
  }
  function dot(d){
    const m = new Map(); for(const {o, s} of d.here) if(shown(o)){ if(!m.has(o)) m.set(o, []); m.get(o).push(step(s)); }
    dotSel = d; sel = new Set([...m.keys()].map(o => o.id));
    people(d.name + (d.rough ? ' (approximate)' : ''), [...m].sort((a, b) => a[0].f.y0 - b[0].f.y0).map(([o, n]) => [o, [...new Set(n)].join('<br>')]));
  }
  const clear = () => { sel = dotSel = null; overview(); draw(); };
  side.onclick = e => {
    const w = e.target.closest('[data-who]'), l = e.target.closest('[data-land]');
    if(w){ person(w.dataset.who); const p = [...sel].flatMap(i => byId.has(i) ? byId.get(i).stops.map(s => xy(s.at)) : []); if(p.length) fitTo(p); }
    else if(l){ const a = overview.born[l.dataset.land]; sel = new Set(a.map(o => o.id)); people('Born in ' + l.dataset.land, a.sort((p, r) => p.f.y0 - r.f.y0).map(o => [o, step(o.stops.find(s => s.kind === 'born'))])); }
    else if(e.target.closest('[data-more]')){ const y0 = side.scrollTop; overview(true); side.scrollTop = y0; }
    else if(e.target.closest('[data-clear]')) clear();
  };
  view.querySelectorAll('[data-br]').forEach(b => b.onclick = () => {
    const i = +b.dataset.br; only = only === i ? null : i;
    view.querySelectorAll('[data-br]').forEach(x => { const on = +x.dataset.br === only; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
    clear(); views.all();
  });
  view.querySelector('.amtab').innerHTML = `<table class="wikitable"><tr><th>Person</th><th>Relation</th><th>Born</th><th>Child in the line born</th><th>Died</th></tr>${list.slice().sort((a, b) => a.d - b.d || a.f.y0 - b.f.y0).map(o => { const g = kd => { const s = o.stops.find(s => s.kind === kd); return s ? `${s.known ? s.y + ', ' : ''}${esc(s.where)}` : ''; }; return `<tr><td><a href="#/person/${o.id}">${esc(o.f.name)}</a></td><td>${rel(o.d, o.f.sex)}</td><td>${g('born')}</td><td>${g('kid')}</td><td>${g('died')}</td></tr>`; }).join('')}</table>`;

  /* time */
  const setYear = v => { year = v; sl.value = v; const n = list.filter(o => shown(o) && o.f.y0 <= v && (o.f.dy || (o.f.living ? 9999 : o.f.y0 + 75)) >= v).length; outp.textContent = v >= hi ? 'All years' : `${Math.round(v)} · about ${n} alive`; sl.setAttribute('aria-valuetext', outp.textContent); draw(); };
  const pause = () => { playing = false; playB.textContent = '▶ Play'; };
  sl.oninput = () => { pause(); setYear(+sl.value); };
  let last = 0;
  const tick = t => { if(!playing) return; const dt = Math.min(100, t - last || 16); last = t; const v = year + dt*(hi - lo)/26000; if(v >= hi){ pause(); setYear(hi); return; } setYear(v); requestAnimationFrame(tick); };
  playB.onclick = () => { if(playing) return pause(); if(year >= hi) setYear(lo); playing = true; last = 0; playB.textContent = '❚❚ Pause'; requestAnimationFrame(t => { last = t; tick(t); }); };

  /* pointer */
  const zoomAt = (f, x, yy) => { const n = Math.max(1.5, Math.min(2500, k*f)); tx = x - (x - tx)*n/k; ty = yy - (yy - ty)*n/k; k = n; draw(); };
  view.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { const v = b.dataset.v; v === '+' ? zoomAt(1.6, W/2, H/2) : v === '-' ? zoomAt(.625, W/2, H/2) : views[v](); });
  const at = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  function pick(x, yy, slack){
    let best = null, bd = 1e9;
    for(const d of D) if(d.scr){ const q = Math.hypot(d.scr[0] - x, d.scr[1] - yy) - d.scr[2]; if(q < slack && q < bd){ bd = q; best = {dot:d}; } }
    if(best) return best;
    for(const s of segs){ if(!shown(s.o) || !s.scr || (year < hi && s.y0 >= year) || !inSel(s.o)) continue;
      const [ax, ay, cx, cy, bx, by] = s.scr; let px = ax, py = ay;
      if(Math.max(ax, bx, cx) < x - 9 || Math.min(ax, bx, cx) > x + 9 || Math.max(ay, by, cy) < yy - 9 || Math.min(ay, by, cy) > yy + 9) continue;
      for(let i = 1; i <= 24; i++){ const u = i/24, v = 1-u, nx = v*v*ax + 2*v*u*cx + u*u*bx, ny = v*v*ay + 2*v*u*cy + u*u*by, dx = nx - px, dy = ny - py, t = Math.max(0, Math.min(1, ((x - px)*dx + (yy - py)*dy)/(dx*dx + dy*dy || 1))), q = Math.hypot(px + dx*t - x, py + dy*t - yy); if(q < slack && q < bd){ bd = q; best = {seg:s}; } px = nx; py = ny; } }
    return best;
  }
  const pts = new Map(); let moved = false, pinch = 0;
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, at(e)); if(pts.size === 1) moved = false; else { moved = true; const [a, b] = [...pts.values()]; pinch = Math.hypot(a[0]-b[0], a[1]-b[1]); } tip.style.display = 'none'; });
  cv.addEventListener('pointermove', e => {
    const p = at(e);
    if(!pts.has(e.pointerId)){
      if(e.pointerType === 'touch') return;
      const h = pick(p[0], p[1], 7), was = hover; hover = h && h.seg ? h.seg.o : null; if(hover !== was) draw();
      cv.classList.toggle('hit', !!h);
      if(!h){ tip.style.display = 'none'; return; }
      if(h.dot){ const here = h.dot.here.filter(q => shown(q.o)), c = kd => here.filter(q => q.s.kind === kd).length, bits = [[c('born'), 'born'], [c('died'), 'died']].filter(q => q[0]).map(q => q.join(' ')); tip.innerHTML = `<b>${esc(h.dot.name)}</b>${h.dot.rough ? ' <span class="muted">approximate</span>' : ''}<br>${new Set(here.map(q => q.o.id)).size} ancestor${here.length > 1 ? 's' : ''}${bits.length ? ' (' + bits.join(', ') + ')' : ''}`; }
      else { const s = h.seg; tip.innerHTML = `<b>${esc(s.o.f.name)}</b> <span class="muted">${esc(T[s.o.id].d || '')}</span><br><span class="muted">${rel(s.o.d, s.o.f.sex)}</span><br>${step(s.a)}<br>${step(s.b)}<br><span class="muted">about ${Math.round(s.km*.621).toLocaleString()} miles</span>`; }
      tip.style.display = 'block'; const w = tip.offsetWidth, hh = tip.offsetHeight;
      tip.style.left = Math.max(4, Math.min(W - w - 4, p[0] + 14)) + 'px'; tip.style.top = (p[1] + 14 + hh > H ? Math.max(4, p[1] - hh - 12) : p[1] + 14) + 'px';
      return;
    }
    const o = pts.get(e.pointerId);
    if(pts.size === 1){ const dx = p[0]-o[0], dy = p[1]-o[1]; if(!moved && Math.hypot(dx, dy) < 5) return; moved = true; cv.classList.add('drag'); tx += dx; ty += dy; pts.set(e.pointerId, p); draw(); }
    else { pts.set(e.pointerId, p); const [a, b] = [...pts.values()], q = Math.hypot(a[0]-b[0], a[1]-b[1]); if(pinch) zoomAt(q/pinch, (a[0]+b[0])/2, (a[1]+b[1])/2); pinch = q; }
  });
  const up = e => { if(!pts.delete(e.pointerId)) return; cv.classList.remove('drag'); if(moved || e.type === 'pointercancel') return; const [x, yy] = at(e), h = pick(x, yy, e.pointerType === 'touch' ? 14 : 7); if(!h){ if(sel) clear(); } else if(h.dot) dot(h.dot); else person(h.seg.o.id); };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('pointerleave', () => { tip.style.display = 'none'; if(hover){ hover = null; draw(); } });
  cv.addEventListener('wheel', e => { e.preventDefault(); const [x, yy] = at(e); tip.style.display = 'none'; zoomAt(Math.exp(-e.deltaY*.0015), x, yy); }, {passive:false});
  cv.addEventListener('keydown', e => { const m = {ArrowLeft:[50,0], ArrowRight:[-50,0], ArrowUp:[0,50], ArrowDown:[0,-50]}[e.key]; if(m){ tx += m[0]; ty += m[1]; draw(); } else if(e.key === '+' || e.key === '=') zoomAt(1.4, W/2, H/2); else if(e.key === '-') zoomAt(.7, W/2, H/2); else if(e.key === 'Escape') clear(); else return; e.preventDefault(); });
  let first = true;
  const ro = new ResizeObserver(() => { const r = stage.getBoundingClientRect(); if(!r.width) return; const dx = r.width - W, dy = r.height - H; W = stage.clientWidth; H = stage.clientHeight; const dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = W*dpr; cv.height = H*dpr; if(first){ first = false; views.all(); } else { tx += dx/2; ty += dy/2; draw(); } });
  ro.observe(stage);
  stop = () => { playing = false; ro.disconnect(); if(raf) cancelAnimationFrame(raf); raf = 0; stop = null; };
  overview(); setYear(hi);
};
window.ancestorMapLocate = t => { loadPlaces(); return locate(t); };   // for checking a place name by hand
})();
