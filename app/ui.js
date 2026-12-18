/* 514 Key Ct: panels, lists, search and saved records. Talks to the 3D scene through window.TW. */
(function () {
  'use strict';
  const TW = window.TW, H = TW.H, st = TW.st, $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = n => n >= 1000 ? '$' + (n / 1000).toFixed(n % 1000 ? 1 : 0).replace(/\.0$/, '') + 'k' : '$' + n;
  const range = c => money(c.lo) + ' to ' + money(c.hi);
  const today = () => new Date().toISOString().slice(0, 10);
  const ui = { mode: 'buy', sec: 'overview', q: '', ffilter: 'all', sysOpen: null, card: null, back: null, hsub: 'timeline' };
  const PHONE = matchMedia('(max-width:900px)');

  // ---------- saved records: this artifact's database when available, this browser otherwise ----------
  const Store = { d: { checks: {}, tasks: {}, facts: {}, swaps: {}, log: {} }, db: null, ready: false, dirty: {}, chain: {} };
  const KEYS = ['checks', 'tasks', 'facts', 'swaps'];
  try { const l = JSON.parse(localStorage.getItem('kc514.v2') || 'null'); if (l && typeof l === 'object') Object.keys(Store.d).forEach(k => { if (l[k] && typeof l[k] === 'object') Store.d[k] = l[k]; });
    const old = JSON.parse(localStorage.getItem('kc514.swaps') || 'null'); if (old && !Object.keys(Store.d.swaps).length) Store.d.swaps = old; } catch (e) {}
  function cache() { try { localStorage.setItem('kc514.v2', JSON.stringify(Store.d)); } catch (e) {} }
  function saveState(msg) { const el = $('savestate'); if (el) { el.textContent = msg; el.dataset.s = Store.ready ? 'db' : 'local'; } }
  function push(key) {
    cache(); if (!Store.ready) { Store.dirty[key] = 1; return; }
    const body = JSON.parse(JSON.stringify(Store.d[key]));
    Store.chain[key] = (Store.chain[key] || Promise.resolve()).then(() => Store.db.doc('state/' + key).set(body)).then(() => saveState('Saved'), () => saveState('Could not save; kept in this browser'));
  }
  function pushLog(id, del) { cache(); if (!Store.ready) { Store.dirty['log:' + id] = del ? 'del' : 'set'; return; } const ref = Store.db.doc('log/' + id); (del ? ref.delete() : ref.set(JSON.parse(JSON.stringify(Store.d.log[id])))).then(() => saveState('Saved'), () => saveState('Could not save; kept in this browser')); }
  async function connect() {
    try {
      if (!window.claude || !window.claude.use) { saveState('Saved in this browser only'); return; }
      const db = await window.claude.use('db'); if (!db) { saveState('Saved in this browser only'); return; }
      const timer = new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 10000));
      const snaps = await Promise.race([Promise.all(KEYS.map(k => db.doc('state/' + k).get()).concat([db.collection('log').get()])), timer]);
      KEYS.forEach((k, i) => { const s = snaps[i]; if (s.exists && !Store.dirty[k]) Store.d[k] = JSON.parse(JSON.stringify(s.data())); else if (s.exists) Store.d[k] = Object.assign(JSON.parse(JSON.stringify(s.data())), Store.d[k]); });
      const remote = {}; snaps[KEYS.length].docs.forEach(dc => { remote[dc.id] = JSON.parse(JSON.stringify(dc.data())); });
      Object.keys(Store.dirty).filter(k => k.indexOf('log:') === 0).forEach(k => { const id = k.slice(4); if (Store.dirty[k] === 'del') delete remote[id]; else remote[id] = Store.d.log[id]; });
      Store.d.log = remote; Store.db = db; Store.ready = true; const dirty = Store.dirty; Store.dirty = {};
      Object.keys(dirty).forEach(k => { if (k.indexOf('log:') === 0) pushLog(k.slice(4), dirty[k] === 'del'); else push(k); });
      cache(); saveState('Saved to this page'); TW.setSwaps(Store.d.swaps); render();
    } catch (e) { saveState('Saved in this browser only'); }
  }

  // ---------- derived data ----------
  const SEV = { now: ['Act now', 'now'], plan: ['Plan for it', 'plan'], watch: ['Keep an eye on it', 'watch'] };
  const CHK = { open: 'Open', asked: 'Asked', done: 'Resolved' };
  const chk = id => Store.d.checks[id] || 'open';
  function prov(c) { const y = c.yb || '';
    if (/^Permit|County record|^Original, permit/.test(y)) return ['Verified', 'v', 'County record or permit'];
    if (c.y == null) return ['Unknown', 'u', 'No date found yet'];
    if (/report you shared|Listing says/.test(y)) return ['Reported', 'r', 'Stated by the seller side, not checked'];
    if (c.conf === 'est') return ['Estimated', 'e', 'Typical for a 1995 house; not seen'];
    return ['Observed', 'o', 'Seen in photos or video; date assumed']; }
  function windowOf(id) { const c = H.C[id]; return c && c.y != null && c.life ? [c.y + c.life[0], c.y + c.life[1]] : null; }
  const OPT = { window: 1, carpet: 1, xpaint: 1, firebox: 1 };
  function forecast(years) {
    const end = st.asOf + years, dated = [], undated = [], opt = [];
    Object.keys(H.cost).forEach(id => { const c = H.C[id], k = H.cost[id], w = windowOf(id); const row = { id, n: c.n, lo: k.lo, hi: k.hi, w };
      if (!w) undated.push(row); else if (w[0] <= end) (OPT[id] ? opt : dated).push(row); });
    const sum = a => ({ lo: a.reduce((s, r) => s + r.lo, 0), hi: a.reduce((s, r) => s + r.hi, 0) });
    return { dated, undated, opt, d: sum(dated), u: sum(undated), o: sum(opt) };
  }
  function sysStatus(s) {
    const f = H.findings.filter(x => x.sys === s.id && chk(x.id) !== 'done'); const order = ['now', 'plan', 'watch'];
    for (const o of order) { const m = f.filter(x => x.sev === o); if (m.length) return { sev: o, n: m.length, t: m[0].t }; }
    const unk = s.c.filter(id => H.C[id].y == null).length; return { sev: null, n: 0, t: unk ? unk + ' of ' + s.c.length + ' parts have no date yet' : 'No concerns found in the records' };
  }
  function taskState(t) { const last = Store.d.tasks[t.id]; if (!last) return { last: null, due: null, over: false, txt: 'Not logged yet' };
    const d = new Date(last + 'T00:00:00'), nx = new Date(d); nx.setDate(nx.getDate() + Math.round(t.every * 30.44)); const days = Math.round((nx - new Date()) / 864e5);
    return { last, due: nx, over: days < 0, days, txt: days < 0 ? 'Overdue by ' + (-days) + ' days' : days === 0 ? 'Due today' : 'Due in ' + days + ' days' }; }
  const every = m => m < 1 ? 'Weekly' : m === 1 ? 'Monthly' : m === 3 ? 'Every 3 months' : m === 6 ? 'Twice a year' : m === 12 ? 'Yearly' : m % 12 === 0 ? 'Every ' + m / 12 + ' years' : 'Every ' + m + ' months';
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  // ---------- small render helpers ----------
  const sevTag = s => '<span class="sev ' + SEV[s][1] + '">' + SEV[s][0] + '</span>';
  const pvTag = c => { const p = prov(c); return '<span class="pv ' + p[1] + '" title="' + esc(p[2]) + '">' + p[0] + '</span>'; };
  function lifeBar(id) { const c = H.C[id], i = TW.info(id); if (c.y == null || !c.life) return '<div class="lb unk"><span>' + (c.y == null ? 'Install date unknown' : 'No life figure') + '</span></div>';
    const hi = c.life[1], span = Math.max(hi * 1.25, i.age * 1.05, 1), pa = Math.min(100, Math.max(0, i.age / span * 100)), plo = c.life[0] / span * 100, phi = hi / span * 100;
    return '<div class="lb" title="' + esc(TW.STAT[i.status][0]) + '"><div class="win" style="left:' + plo.toFixed(1) + '%;width:' + (phi - plo).toFixed(1) + '%"></div><div class="age ' + i.status + '" style="width:' + pa.toFixed(1) + '%"></div></div>'; }
  function compRow(id) { const c = H.C[id], i = TW.info(id), w = windowOf(id), k = H.cost[id];
    return '<li><button class="row comp" data-comp="' + id + '"><span class="rt">' + esc(c.n) + '</span><span class="rm">' + (c.y ? c.y : 'No date') + ' · ' + pvTag(c) + (w ? ' · replace ' + Math.round(w[0]) + ' to ' + Math.round(w[1]) : '') + (k ? ' · ' + range(k) : '') + '</span>' + lifeBar(id) + '</button></li>'; }
  function findRow(f, i) { const k = f.cost && H.cost[f.cost], s = chk(f.id);
    return '<li><button class="row find ' + (s === 'done' ? 'done' : '') + '" data-find="' + f.id + '"><span class="num ' + f.sev + '">' + f.id.slice(1) + '</span><span class="rt">' + esc(f.t) + '</span><span class="rm">' + sevTag(f.sev) + (f.ins ? '<span class="tag">Insurance</span>' : '') + (k ? '<span class="cost">' + range(k) + '</span>' : '') + (s !== 'open' ? '<span class="tag st">' + CHK[s] + '</span>' : '') + '</span></button></li>'; }
  const sectionHead = (t, sub) => '<h2>' + esc(t) + '</h2>' + (sub ? '<p class="sub">' + sub + '</p>' : '');

  // ---------- sections ----------
  const NAV = { buy: [['overview', 'Overview'], ['findings', 'Findings'], ['systems', 'Systems'], ['history', 'History'], ['unknowns', 'Unknowns']],
    own: [['overview', 'Home'], ['upkeep', 'Upkeep'], ['systems', 'Systems'], ['plan', 'Plan'], ['emergency', 'Emergency'], ['records', 'Records'], ['history', 'History']] };
  const R = {};
  R.overview = () => ui.mode === 'buy' ? buyOverview() : ownOverview();
  function tiles(a) { return '<div class="tiles">' + a.map(t => '<button class="tile" data-go="' + t[3] + '"><b>' + t[0] + '</b><span>' + esc(t[1]) + '</span><small>' + esc(t[2]) + '</small></button>').join('') + '</div>'; }
  function coverage() { const n = { v: 0, r: 0, o: 0, e: 0, u: 0 }; Object.values(H.C).forEach(c => n[prov(c)[1]]++); const tot = Object.keys(H.C).length;
    return '<div class="cov"><div class="covbar">' + ['v', 'r', 'o', 'e', 'u'].map(k => '<i class="' + k + '" style="flex:' + n[k] + '"></i>').join('') + '</div><p>Of ' + tot + ' parts tracked: <b>' + n.v + '</b> dated by county record, <b>' + n.r + '</b> reported, <b>' + n.o + '</b> seen with an assumed date, <b>' + n.e + '</b> estimated, <b>' + n.u + '</b> unknown.</p></div>'; }
  function sysRows() { return '<ul class="list sys">' + H.systems.map(s => { const z = sysStatus(s); return '<li><button class="row sysrow" data-sys="' + s.id + '"><span class="rt">' + esc(s.n) + '</span><span class="rm">' + (z.sev ? sevTag(z.sev) + (z.n > 1 ? '<span class="tag">' + z.n + ' items</span>' : '') : '') + '<span class="one">' + esc(z.t) + '</span></span></button></li>'; }).join('') + '</ul>'; }
  function buyOverview() {
    const open = H.findings.filter(f => chk(f.id) !== 'done'), now = open.filter(f => f.sev === 'now'), ins = open.filter(f => f.ins), fc = forecast(5), unk = Object.values(H.C).filter(c => c.y == null).length;
    let h = '<p class="verdict">The big-ticket work has permits behind it: a new roof in 2018 and a full re-pipe in 2019. <b>' + now.length + ' questions</b> still need answers before your inspection period ends, and <b>' + ins.length + '</b> of the open items can affect insurance.</p>';
    h += tiles([[now.length, 'to act on now', 'before the inspection period ends', 'findings:now'], [range(fc.d), 'likely in 5 years', 'plus up to ' + money(fc.u.hi) + ' if undated items are old', 'plan'], [ins.length, 'insurance items', 'things a 4-point inspection looks at', 'findings:ins'], [unk, 'parts with no date', 'ages still to confirm', 'unknowns']]);
    h += '<h3>Start here</h3><ul class="list">' + now.slice(0, 5).map(findRow).join('') + '</ul><button class="more" data-go="findings">See all ' + H.findings.length + ' findings</button>';
    h += '<h3>By system</h3>' + sysRows() + '<h3>How much of this is confirmed</h3>' + coverage();
    return h;
  }
  function ownOverview() {
    const tasks = H.tasks.map(t => ({ t, s: taskState(t) })), over = tasks.filter(x => x.s.over), unlogged = tasks.filter(x => !x.s.last), soon = tasks.filter(x => x.s.last && !x.s.over).sort((a, b) => a.s.days - b.s.days).slice(0, 3);
    const open = H.findings.filter(f => chk(f.id) !== 'done' && f.sev === 'now'), fc = forecast(5), missing = H.facts.filter(f => f[1] == null && !Store.d.facts[f[0]]).length;
    let h = '<p class="verdict">Everything about the house in one place. Start with the emergency card, then log each upkeep task once so reminders have a starting date.</p>';
    h += '<h3>If something goes wrong</h3><div class="quick">' + H.emergency.slice(0, 4).map(e => '<button class="chipbtn" data-emg="' + e.id + '">' + esc(e.t) + '</button>').join('') + '<button class="chipbtn ghost" data-go="emergency">All 8</button></div>';
    h += tiles([[over.length, 'upkeep tasks overdue', unlogged.length + ' not logged yet', 'upkeep'], [range(fc.d), 'replacements in 5 years', 'about ' + money(Math.round(fc.d.hi / 5 / 100) * 100) + ' a year at the high end', 'plan'], [open.length, 'open items from purchase', 'carried over from the buying review', 'findings:now'], [missing, 'facts to fill in', 'filter size, paint colors, panel', 'records']]);
    h += '<h3>Coming up</h3>' + (soon.length || over.length ? '<ul class="list">' + over.concat(soon).map(x => taskRow(x.t)).join('') + '</ul>' : '<p class="empty">Nothing is scheduled yet. Open Upkeep and mark when each task was last done.</p>') + '<button class="more" data-go="upkeep">Open the upkeep schedule</button>';
    h += '<h3>By system</h3>' + sysRows();
    return h;
  }
  R.findings = () => {
    const f = ui.ffilter, list = H.findings.filter(x => f === 'all' || (f === 'ins' && x.ins) || (f === 'open' && chk(x.id) !== 'done') || x.sev === f);
    let h = sectionHead('Findings', 'Weak spots found in the records, photos and your videos, most urgent first. Numbers match the pins on the model.');
    h += '<div class="chips" role="group" aria-label="Filter">' + [['all', 'All ' + H.findings.length], ['now', 'Act now'], ['plan', 'Plan for it'], ['watch', 'Keep an eye on it'], ['ins', 'Insurance'], ['open', 'Still open']].map(c => '<button class="chip" data-ff="' + c[0] + '" aria-pressed="' + (f === c[0]) + '">' + c[1] + '</button>').join('') + '</div>';
    ['now', 'plan', 'watch'].forEach(s => { const g = list.filter(x => x.sev === s); if (g.length) h += '<h3>' + SEV[s][0] + ' <span class="count">' + g.length + '</span></h3><ul class="list">' + g.map(findRow).join('') + '</ul>'; });
    if (!list.length) h += '<p class="empty">Nothing matches this filter.</p>';
    return h;
  };
  R.systems = () => {
    const q = ui.q.trim().toLowerCase();
    let h = sectionHead('Systems', 'Every tracked part of the house, grouped by system. The bar shows age against expected life; the shaded band is the usual replacement window.') + '<input id="sysq" class="field" type="search" placeholder="Filter parts, for example roof or 1995" value="' + esc(ui.q) + '" aria-label="Filter parts">';
    H.systems.forEach(s => { const ids = s.c.filter(id => !q || (H.C[id].n + ' ' + H.C[id].mat + ' ' + (H.C[id].y || '')).toLowerCase().indexOf(q) > -1); if (!ids.length) return; const z = sysStatus(s);
      h += '<section class="sysg"><div class="sysh"><h3>' + esc(s.n) + ' <span class="count">' + ids.length + '</span></h3>' + (s.layer || s.view ? '<button class="mini" data-showsys="' + s.id + '">Show in model</button>' : '') + '</div>' + (z.sev ? '<p class="sysnote">' + sevTag(z.sev) + ' ' + esc(z.t) + '</p>' : '') + '<ul class="list">' + ids.map(compRow).join('') + '</ul></section>'; });
    return h;
  };
  R.history = () => {
    let h = sectionHead('History', 'Who owned the house, what the county has on file and what changed when.') + '<div class="chips">' + [['timeline', 'Timeline'], ['owners', 'Owners'], ['permits', 'Permits'], ['taxes', 'Taxes']].map(c => '<button class="chip" data-hsub="' + c[0] + '" aria-pressed="' + (ui.hsub === c[0]) + '">' + c[1] + '</button>').join('') + '</div>';
    const BAS = { official: ['Verified', 'v'], aggregator: ['Reported', 'r'], listing: ['Reported', 'r'], you: ['From you', 'o'], estimate: ['Estimated', 'e'] };
    if (ui.hsub === 'timeline') h += '<ol class="tl">' + H.events.map(e => { const v = TW.ym(e[0]), past = v <= st.asOf + 0.01, on = Math.abs(v - st.asOf) < 0.01; return '<li class="' + (past ? 'past' : 'future') + (on ? ' on' : '') + '"><button class="lnk" data-date="' + e[0] + '">' + TW.ymNice(v) + '</button><span>' + esc(e[1]) + '</span><em><span class="pv ' + BAS[e[2]][1] + '">' + BAS[e[2]][0] + '</span></em></li>'; }).join('') + '</ol><p class="fine">Click a date to set the model and all ages to that moment.</p>';
    if (ui.hsub === 'owners') { const cur = H.owners.findIndex(o => st.asOf < o.t); h += '<ol class="own">' + H.owners.map((o, i) => '<li class="' + (i === cur ? 'on' : '') + '"><strong>' + esc(o.who) + '</strong><span class="mono">' + esc(o.from) + ' to ' + esc(o.to) + ' · ' + esc(o.held) + '</span><p>' + esc(o.note) + '</p></li>').join('') + '<li class="' + (cur < 0 ? 'on' : '') + '"><strong>You</strong><span class="mono">if the sale closes</span><p>Under contract.</p></li></ol><p class="fine">From the Orange County Property Appraiser sales history.</p>'; }
    if (ui.hsub === 'permits') h += '<div class="tw"><table><thead><tr><th>Permit</th><th>Date</th><th>Work</th><th>Status</th></tr></thead><tbody>' + H.permits.map(p => '<tr><td class="mono">' + p[0] + '</td><td class="mono">' + p[1] + '</td><td>' + esc(p[2]) + '</td><td>' + (p[3] === 'Expired' ? '<span class="sev now">Expired</span>' : 'Complete') + '</td></tr>').join('') + '</tbody></table></div><p class="fine">Orange County permit search, 15 records. No permit exists for the water heater, pool heater, gas line or any A/C work after 2009.</p>';
    if (ui.hsub === 'taxes') h += '<div class="bars">' + H.tax.map(t => '<div><i style="height:' + Math.round(t[1] / 90) + 'px"></i><b>' + String(t[0]).slice(2) + '</b></div>').join('') + '</div><p class="fine">Property tax bills, 2017 to 2026: $5,082 to $8,757, with no homestead exemption in any year. The assessment resets after a sale.</p>';
    return h;
  };
  R.unknowns = () => {
    const unk = Object.keys(H.C).filter(id => H.C[id].y == null);
    return sectionHead('Unknowns', 'What the records could not answer, and how to find out. Each answer turns an estimate in the model into a fact.') + '<ul class="open">' + H.openItems.map(o => '<li><strong>' + esc(o[0]) + '</strong><p>' + esc(o[1]) + '</p></li>').join('') + '</ul><h3>Parts with no install date <span class="count">' + unk.length + '</span></h3><ul class="list">' + unk.map(compRow).join('') + '</ul>';
  };
  function taskRow(t) { const s = taskState(t); return '<li class="task ' + (s.over ? 'over' : '') + '"><div class="tk"><button class="lnk" data-comp="' + t.c + '">' + esc(t.t) + '</button><span class="rm">' + every(t.every) + (t.season ? ' · best in ' + MON[t.season - 1] : '') + ' · <span class="' + (s.over ? 'overtxt' : '') + '">' + s.txt + '</span>' + (s.last ? ' · last ' + esc(s.last) : '') + '</span><p>' + esc(t.why) + ' <span class="where">' + esc(t.where) + '.</span></p></div><button class="mini" data-task="' + t.id + '">Done today</button></li>'; }
  R.upkeep = () => {
    const rows = H.tasks.map(t => ({ t, s: taskState(t) })).sort((a, b) => (a.s.last ? a.s.days : 1e6 + a.t.every) - (b.s.last ? b.s.days : 1e6 + b.t.every));
    return sectionHead('Upkeep', 'A schedule fitted to this house: block walls, shingle roof, pool, screen enclosure and a wood-burning fireplace in Central Florida. Press Done today when you finish one and the next date is worked out for you.') + '<ul class="list tasks">' + rows.map(x => taskRow(x.t)).join('') + '</ul>';
  };
  R.plan = () => {
    const f5 = forecast(5), f10 = forecast(10), y0 = Math.floor(st.asOf), span = 20;
    let h = sectionHead('Plan', 'When the expensive parts are likely to need replacing, counted from ' + TW.ymNice(st.asOf) + '. Costs are ranges in today\'s dollars.');
    h += '<div class="tiles two"><div class="tile flat"><b>' + range(f5.d) + '</b><span>next 5 years</span><small>parts with a known date</small></div><div class="tile flat"><b>' + range(f10.d) + '</b><span>next 10 years</span><small>parts with a known date</small></div></div>';
    h += '<p class="fine">Not counted above: ' + range(f5.u) + ' for parts with no date yet (A/C, water heater, appliances, pool equipment, garage door), and ' + range(f5.o) + ' for optional work (windows, carpet, repainting, fireplace). A common savings rule is 1% of the home\'s value a year, about $5,600 here.</p>';
    h += '<div class="gantt"><div class="gax"><span>' + y0 + '</span><span>' + (y0 + 5) + '</span><span>' + (y0 + 10) + '</span><span>' + (y0 + 15) + '</span><span>' + (y0 + 20) + '</span></div>';
    Object.keys(H.cost).map(id => ({ id, w: windowOf(id) })).sort((a, b) => (a.w ? a.w[0] : 9999) - (b.w ? b.w[0] : 9999)).forEach(r => { const c = H.C[r.id], k = H.cost[r.id];
      let bar = '<span class="gunk">date unknown</span>';
      if (r.w) { const a = Math.max(0, (r.w[0] - st.asOf) / span * 100), b = Math.min(100, (r.w[1] - st.asOf) / span * 100); bar = b <= 0 ? '<i class="gb past" style="left:0;width:3%"></i><span class="gunk">past its window</span>' : a >= 100 ? '<span class="gunk">after ' + (y0 + 20) + '</span>' : '<i class="gb" style="left:' + a.toFixed(1) + '%;width:' + Math.max(2, b - a).toFixed(1) + '%"></i>'; }
      h += '<button class="grow" data-comp="' + r.id + '"><span class="gn">' + esc(c.n) + '<small>' + range(k) + (k.src === 'rough' ? ' · rough' : k.src === 'permit' ? ' · from permit' : ' · national range') + '</small></span><span class="gt">' + bar + '</span></button>'; });
    return h + '</div><p class="fine">The bar is the usual replacement window from Florida home-inspector life tables. "Rough" costs are rules of thumb, not quotes.</p>';
  };
  R.emergency = () => sectionHead('Emergency', 'Where to go and what to do. Click one to fly to it in the model.') + '<ul class="list emg">' + H.emergency.map(e => '<li><button class="row" data-emg="' + e.id + '"><span class="rt">' + esc(e.t) + '</span><span class="rm">' + (e.conf === 'find' ? '<span class="sev now">Not located yet</span>' : '<span class="pv o">Seen in video</span>') + '<span class="one">' + esc(e.where) + '</span></span><p>' + esc(e.how) + '</p></button></li>').join('') + '</ul><p class="fine">Walk the house once and confirm each of these. The main water shutoff is the one still to find.</p>';
  R.records = () => {
    const log = Object.keys(Store.d.log).map(id => Object.assign({ id }, Store.d.log[id])).sort((a, b) => (b.date || '').localeCompare(a.date || '')), sw = Object.keys(Store.d.swaps).filter(k => TW.swapFor(k));
    let h = sectionHead('Records', 'Reference facts, your service log and finish ideas. Fill in the blanks as you learn them.');
    h += '<h3>Reference facts</h3><div class="facts">' + H.facts.map((f, i) => '<label for="fact' + i + '">' + esc(f[0]) + '</label>' + (f[1] != null ? '<span>' + esc(f[1]) + '</span>' : '<input id="fact' + i + '" class="field" data-fact="' + esc(f[0]) + '" value="' + esc(Store.d.facts[f[0]] || '') + '" placeholder="Add">')).join('') + '</div>';
    h += '<h3>Service log <span class="count">' + log.length + '</span></h3>' + (log.length ? '<ul class="list log">' + log.map(l => '<li><div><b>' + esc(l.date) + '</b> · ' + esc(H.C[l.comp] ? H.C[l.comp].n : 'House') + (l.cost ? ' · $' + esc(l.cost) : '') + '<p>' + esc(l.text) + '</p></div><button class="mini" data-dellog="' + esc(l.id) + '">Remove</button></li>').join('') + '</ul>' : '<p class="empty">No entries yet. Open any part and use Add a note to record a repair, a service visit or a receipt.</p>');
    h += '<h3>Finish ideas</h3>' + (sw.length ? '<ul class="list log">' + sw.map(k => '<li><div>' + esc(slotName(k)) + ' → ' + esc(TW.swapFor(k).n) + '</div><button class="mini" data-undo="' + esc(k) + '">Undo</button></li>').join('') + '</ul>' : '<p class="empty">Click a floor, wall, roof, cabinet or countertop in the model to try a different finish.</p>');
    h += '<h3>Share</h3><button class="mini" id="copyrep">Copy a text summary</button> <span class="fine" id="copymsg"></span>';
    return h;
  };
  function slotName(slot) { const p = slot.split(':'); if (p[0] === 'floor') { const r = H.rooms.find(q => q[0] === p[1]); return (r ? r[1] : p[1]) + ' floor'; } return { walls: 'Interior walls', counter: 'Countertops', cab: 'Kitchen cabinets', roof: 'Roof', exterior: 'Exterior walls' }[p[0]] || p[0]; }

  // ---------- video stills ----------
  function photoStrip(list) { if (!list || !list.length) return ''; return '<h4>From your video</h4><div class="phs">' + list.map(p => '<button class="ph" data-photo="' + esc(p.f) + '" data-cap="' + esc(p.cap + ' · ' + p.when) + '"><img loading="lazy" src="' + esc(p.f) + '" alt="' + esc(p.cap) + '"></button>').join('') + '</div>'; }
  function lightbox(f, cap) { $('lbimg').src = f; $('lbimg').alt = cap; $('lbcap').textContent = cap; $('lightbox').hidden = false; }
  const pip = { room: null, i: 0 };
  function drawPip() { const el = $('pip'); if (st.view !== 'walk') { el.hidden = true; return; } el.hidden = false; const r = H.rooms.find(q => q[0] === pip.room), list = (pip.room && H.photosRoom[pip.room]) || [];
    $('piproom').textContent = r ? r[1] : 'Outside'; const p = list[pip.i % Math.max(1, list.length)];
    $('pipbtn').hidden = !p; $('pipn').parentNode.hidden = list.length < 2; if (p) { $('pipimg').src = p.f; $('pipimg').alt = p.cap; $('pipcap').textContent = p.cap + '. ' + p.when + '.'; $('pipn').textContent = (pip.i % list.length + 1) + ' of ' + list.length; } else $('pipcap').textContent = r ? 'No video still for this room.' : 'Click the floor to walk inside.'; }
  TW.on('room', id => { pip.room = id; pip.i = 0; drawPip(); });

  // ---------- detail card ----------
  function cardComp(id, sel) {
    const c = H.C[id], i = TW.info(id), p = prov(c), w = windowOf(id), k = H.cost[id], rel = H.findings.filter(f => f.c.indexOf(id) > -1), sys = H.systems.find(s => s.c.indexOf(id) > -1), tasks = H.tasks.filter(t => t.c === id);
    let h = '<p class="crumb">' + esc(sys ? sys.n : '') + (sel && sel.label && sel.label !== c.n ? ' › ' + esc(sel.label) : '') + '</p><h3>' + esc(c.n) + '</h3><p class="mat">' + esc(c.mat) + '</p>';
    if (sel && sel.room) { const r = H.rooms.find(q => q[0] === sel.room); if (r) h += '<p class="room"><b>' + esc(r[1]) + '</b> · ' + ((r[3] - r[2]) * H.scale[0]).toFixed(1) + ' × ' + ((r[5] - r[4]) * H.scale[1]).toFixed(1) + ' ft · ceiling about ' + r[7] + ' ft<br><small>' + esc(r[8]) + '</small></p>'; }
    h += photoStrip(sel && sel.room ? H.photosRoom[sel.room] : H.photosComp[id]);
    h += lifeBar(id) + '<dl><dt>Installed</dt><dd>' + (c.y ? c.y : 'Unknown') + ' <span class="pv ' + p[1] + '">' + p[0] + '</span><small>' + esc(c.yb) + '</small></dd>';
    h += '<dt>Age</dt><dd>' + i.txt + ' as of ' + TW.ymNice(st.asOf) + '<small>' + TW.STAT[i.status][0] + '</small></dd>';
    h += '<dt>Typical life here</dt><dd>' + (c.life ? (c.life[0] === c.life[1] ? c.life[0] + (c.life[0] >= 100 ? '+' : '') : c.life[0] + ' to ' + c.life[1]) + ' years' : 'No figure') + (w ? '<small>Usual replacement window: ' + Math.round(w[0]) + ' to ' + Math.round(w[1]) + '</small>' : '') + '</dd>';
    if (k) h += '<dt>Cost to replace</dt><dd>' + range(k) + '<small>' + (k.src === 'rough' ? 'Rough rule of thumb, not a quote' : k.src === 'permit' ? 'Based on this house\'s permit' : 'Published national range') + (k.note ? '. ' + esc(k.note) : '') + '</small></dd>';
    h += '</dl>'; if (c.specs) { const SB = { seen: ['Seen', 'In your video'], record: ['Record', 'County record'], guess: ['Guess', 'Educated guess, not read off the unit'] }; h += '<h4>Make and specifications</h4><table class="specs"><tbody>' + c.specs.map(s => '<tr><th>' + esc(s[0]) + '</th><td>' + esc(s[1]) + '</td><td><span class="sb ' + s[2] + '" title="' + SB[s[2]][1] + '">' + SB[s[2]][0] + '</span></td></tr>').join('') + '</tbody></table><p class="specnote">Guess means an estimate from the look of the unit, the permits and what is typical for it. Confirm against the data plate.</p>'; }
    if (c.note) h += '<p class="note">' + esc(c.note) + '</p>';
    if (rel.length) h += '<h4>Findings about this</h4><ul class="list">' + rel.map(findRow).join('') + '</ul>';
    if (tasks.length) h += '<h4>Upkeep</h4><ul class="plain">' + tasks.map(t => '<li>' + esc(t.t) + ' · ' + every(t.every).toLowerCase() + '</li>').join('') + '</ul>';
    if (sel && sel.slot) { const kind = sel.slot.split(':')[0], curv = Store.d.swaps[sel.slot] || 'asis';
      h += '<h4>Try a different finish</h4><select id="swapsel" class="field" aria-label="Finish">' + H.swaps[kind].map(s => '<option value="' + s.id + '"' + (s.id === curv ? ' selected' : '') + '>' + esc(s.n) + (s.life ? ' · lasts ' + (s.life[0] === s.life[1] ? s.life[0] : s.life[0] + ' to ' + s.life[1]) + ' yr' : '') + '</option>').join('') + '</select>' + (sel.area ? '<small>About ' + Math.round(sel.area * H.scale[0] * H.scale[1]) + ' sq ft in the model</small>' : '');
      const sw = TW.swapFor(sel.slot); if (sw && sw.warn) h += '<p class="note warn">' + esc(sw.warn) + '</p>'; }
    const notes = Object.keys(Store.d.log).filter(x => Store.d.log[x].comp === id).map(x => Store.d.log[x]).sort((a, b) => (b.date || '').localeCompare(a.date || ''));
    h += '<h4>Your notes and service history</h4>' + (notes.length ? '<ul class="plain">' + notes.map(n => '<li><b>' + esc(n.date) + '</b> ' + esc(n.text) + (n.cost ? ' ($' + esc(n.cost) + ')' : '') + '</li>').join('') + '</ul>' : '') + '<form id="noteform" class="noteform"><input id="notedate" class="field" type="date" value="' + today() + '" aria-label="Date"><input id="notecost" class="field" inputmode="decimal" placeholder="Cost" aria-label="Cost"><input id="notetext" class="field wide" placeholder="What was done, or what you learned" aria-label="Note" required><button class="mini">Add a note</button></form>';
    return h;
  }
  function cardFind(f) {
    const k = f.cost && H.cost[f.cost], s = chk(f.id);
    let h = '<p class="crumb">Finding ' + f.id.slice(1) + ' of ' + H.findings.length + '</p><h3>' + esc(f.t) + '</h3><p class="tags">' + sevTag(f.sev) + (f.ins ? '<span class="tag">Insurance</span>' : '') + '</p>';
    h += '<h4>Why it matters</h4><p>' + esc(f.why) + '</p><h4>What to do</h4><p>' + esc(f.act) + '</p>' + (f.who ? '<p class="who">Who to call: ' + esc(f.who) + '</p>' : '');
    if (k) h += '<h4>If it needs replacing</h4><p><b>' + range(k) + '</b> <small>' + (k.src === 'rough' ? 'Rough rule of thumb, not a quote' : k.src === 'permit' ? 'Based on this house\'s permit' : 'Published national range') + '</small></p>';
    h += '<h4>What we know</h4><p class="ev">' + esc(f.ev).replace(/(Verified|Reported|Observed|Estimated):/g, '<b>$1:</b>') + '</p>';
    h += '<h4>Status</h4><div class="seg" role="group" aria-label="Status">' + Object.keys(CHK).map(x => '<button data-chk="' + f.id + ':' + x + '" aria-pressed="' + (s === x) + '">' + CHK[x] + '</button>').join('') + '</div>';
    if (f.c.length) h += '<h4>Parts involved</h4><ul class="list">' + f.c.map(compRow).join('') + '</ul>';
    const ix = H.findings.indexOf(f); h += '<div class="step"><button class="mini" data-find="' + H.findings[(ix + H.findings.length - 1) % H.findings.length].id + '">Previous</button><button class="mini" data-find="' + H.findings[(ix + 1) % H.findings.length].id + '">Next finding</button></div>';
    return h;
  }
  function cardEmg(e) { return '<p class="crumb">Emergency</p><h3>' + esc(e.t) + '</h3><p class="tags">' + (e.conf === 'find' ? '<span class="sev now">Not located yet</span>' : '<span class="pv o">Seen in video</span>') + '</p><h4>Where</h4><p>' + esc(e.where) + '</p><h4>What to do</h4><p>' + esc(e.how) + '</p><h4>Related part</h4><ul class="list">' + compRow(e.c) + '</ul>'; }
  function placeCard() { const home = PHONE.matches ? document.querySelector('aside') : $('stage'); if ($('card').parentNode !== home) home.appendChild($('card')); }
  function showCard(c) { const el = $('card'), body = $('cardbody');
    // a part opened from a finding or an emergency card goes back to that card, not to the list
    if (c && c !== ui.card) { if (c.type === 'comp' && ui.card && ui.card.type !== 'comp') ui.back = ui.card; else if (c.type !== 'comp') ui.back = null; }
    if (!c) ui.back = null;
    ui.card = c; placeCard(); $('stage').classList.toggle('focus', !!c);
    $('cardclose').querySelector('.bk').textContent = c && c.type === 'comp' && ui.back ? '‹ Back to ' + (ui.back.type === 'find' ? 'finding ' + ui.back.f.id.slice(1) : 'the emergency card') : '‹ Back to the list';
    if (!c) { el.hidden = true; return; }
    body.innerHTML = c.type === 'find' ? cardFind(c.f) : c.type === 'emg' ? cardEmg(c.e) : cardComp(c.id, c.sel); el.hidden = false; body.scrollTop = 0; }

  // ---------- actions ----------
  function openFind(id, noCam) { const f = H.findings.find(x => x.id === id); if (!f) return;
    if (!noCam) { if (f.layers.length) TW.solo(f.layers); else if (st.walls === 'ghost') { TW.solo([]); TW.setWalls('solid'); }
      const meshes = f.c.reduce((a, c) => a.concat(TW.meshesOf(c).filter(m => m.userData.g !== 'ceil')), []);
      if (meshes.length) { TW.select({ comp: f.c[0], label: f.t, meshes, userData: {} }); if (f.view && TW.VIEWS[f.view] && f.c.length > 1) { const keep = f.layers.slice(); TW.VIEWS[f.view](); if (keep.length) TW.solo(keep); TW.select({ comp: f.c[0], label: f.t, meshes, userData: {} }); } else TW.fit(meshes.slice(0, 200)); }
      else if (f.view && TW.VIEWS[f.view]) TW.VIEWS[f.view](); }
    showCard({ type: 'find', f }); setPins(); syncBar(); }
  function openComp(id) { TW.selectComp(id); }
  function openEmg(id) { const e = H.emergency.find(x => x.id === id); if (!e) return; if (st.walls === 'solid') TW.setWalls('ghost'); TW.selectComp(e.c, false); TW.focusPoint(e.at, 32); showCard({ type: 'emg', e }); setPins(); syncBar(); }
  function go(target) { const p = target.split(':'); if (p[0] === 'findings' && ui.mode === 'own') ui.mode = 'buy'; ui.sec = p[0]; if (p[1]) ui.ffilter = p[1]; render(); }
  function setAsOf(v) { const T0 = 1994, T1 = 2045; v = Math.max(T0, Math.min(T1 + 11 / 12, Math.round(v * 12) / 12)); TW.setAsOf(v); $('date').value = Math.round((v - T0) * 12); $('month').value = TW.ymStr(v);
    const oi = H.owners.findIndex(o => v < o.t), o = oi < 0 ? 'You, if the sale closes' : H.owners[oi].who, age = v - 1995.04;
    $('datelabel').innerHTML = '<strong>' + TW.ymNice(v) + '</strong><span>' + (age < 0 ? 'Before the first sale' : 'House is ' + Math.floor(age) + ' years old') + '</span><span>Owner: ' + esc(o) + '</span>' + (v > TW.NOW + 0.01 ? '<span class="fut">Projection</span>' : v < TW.NOW - 0.01 ? '<span class="fut">Looking back</span>' : '');
    const off = Math.abs(v - TW.NOW) > 0.01, tc = $('timechip'); tc.textContent = TW.ymNice(v) + (off ? ' ↺' : ''); tc.classList.toggle('off', off); tc.setAttribute('aria-label', 'Showing ' + TW.ymNice(v) + '. Change the date');
    render(); if (ui.card) showCard(ui.card); }
  // Pins follow the panel: one pin while a card is open, otherwise the same items the list is showing.
  function setPins() {
    const E = e => ({ id: e.id, label: '!', cls: e.conf === 'find' ? 'now' : 'emg', title: e.t, at: e.at });
    const F = f => { const a = f.c.length && TW.anchorOf(f.c[0]); return a && { id: f.id, label: f.id.slice(1), cls: f.sev, title: SEV[f.sev][0] + ': ' + f.t, at: a }; };
    if (ui.card && ui.card.type === 'emg') { TW.setPins([E(ui.card.e)], openEmg); return; }
    if (ui.card && ui.card.type === 'find') { TW.setPins([F(ui.card.f)].filter(Boolean), id => openFind(id)); return; }
    if (ui.sec === 'emergency') { TW.setPins(H.emergency.map(E), openEmg); return; }
    const show = ui.mode === 'buy' || ui.sec === 'findings', ff = ui.sec === 'findings' ? ui.ffilter : ui.sec === 'overview' ? 'now' : 'all';
    const list = !show ? [] : H.findings.filter(f => chk(f.id) !== 'done' && (ff === 'all' || ff === 'open' || (ff === 'ins' ? f.ins : f.sev === ff)));
    TW.setPins(list.map(F).filter(Boolean), id => openFind(id));
  }

  // ---------- render ----------
  function render() {
    document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === ui.mode));
    if (!NAV[ui.mode].some(n => n[0] === ui.sec)) ui.sec = 'overview';
    const nav = $('secnav'); nav.innerHTML = NAV[ui.mode].map(n => '<button role="tab" data-sec="' + n[0] + '" aria-selected="' + (n[0] === ui.sec) + '">' + n[1] + '</button>').join('');
    const cur = nav.querySelector('[aria-selected="true"]'); if (cur) nav.scrollLeft = Math.max(0, cur.offsetLeft - (nav.clientWidth - cur.offsetWidth) / 2);
    const pane = $('pane'), keep = document.activeElement && document.activeElement.id === 'sysq', pos = keep ? document.activeElement.selectionStart : 0, sc = pane.dataset.sec === ui.sec ? pane.scrollTop : 0;
    pane.innerHTML = R[ui.sec](); pane.dataset.sec = ui.sec; pane.scrollTop = sc;
    if (keep && $('sysq')) { $('sysq').focus(); try { $('sysq').setSelectionRange(pos, pos); } catch (e) {} }
    setPins();
  }
  function syncBar() {
    document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === st.view));
    document.querySelectorAll('[data-walls]').forEach(b => { b.setAttribute('aria-pressed', b.dataset.walls === st.walls); b.disabled = st.view === 'walk' && b.dataset.walls === 'cut'; });
    document.querySelectorAll('[data-sysk]').forEach(b => b.setAttribute('aria-pressed', !!st.sys[b.dataset.sysk]));
    const n = Object.keys(st.sys).filter(k => st.sys[k]).length; $('sysbtn').textContent = n ? 'Inside the walls · ' + n : 'Inside the walls'; $('sysbtn').setAttribute('aria-pressed', n > 0);
    $('b-heat').setAttribute('aria-pressed', st.heat); $('heatkey').hidden = !st.heat; $('walkui').hidden = st.view !== 'walk'; $('legend').hidden = !n;
    $('viewbtn').textContent = 'View: ' + { '3d': '3D', plan: 'Floor plan', walk: 'Walk' }[st.view] + (st.walls !== 'solid' ? ' · ' + { open: 'roof off', cut: 'cutaway', ghost: 'see-through' }[st.walls] : '') + (n && st.walls !== 'ghost' ? ' · ' + n + ' inside' : '');
    document.querySelectorAll('#legend [data-k]').forEach(s => { s.hidden = !st.sys[s.dataset.k]; });
    $('stage').classList.toggle('haspins', st.view === '3d' && !!document.querySelector('#pins .pin'));
    drawPip();
    $('hint').textContent = st.view === 'walk' ? 'Click the floor to walk there. Drag to look around. Your video still for each room shows on the left.' : st.view === 'plan' ? 'Drag to move, scroll to zoom. Click a room or a pin.' : 'Drag to turn, scroll to zoom, right-drag to move. Double-click to zoom to something.';
  }

  // ---------- events ----------
  document.addEventListener('click', e => {
    const t = e.target.closest('button,[data-go]'); if (!t) { if (!e.target.closest('#syspop,#sysbtn')) $('syspop').hidden = true; if (!e.target.closest('#search')) $('results').hidden = true; return; }
    const d = t.dataset;
    if (d.mode) { ui.mode = d.mode; ui.sec = 'overview'; showCard(null); TW.select(null); TW.solo([]); if (st.walls === 'ghost') TW.setWalls('solid'); render(); syncBar(); }
    else if (d.sec) { ui.sec = d.sec; render(); }
    else if (d.go) go(d.go);
    else if (d.find) openFind(d.find);
    else if (d.comp) openComp(d.comp);
    else if (d.sys) { ui.sec = 'systems'; ui.q = ''; render(); const s = H.systems.find(x => x.id === d.sys); showSys(s); const el = $('pane').querySelector('[data-showsys="' + d.sys + '"]'); if (el) el.scrollIntoView({ block: 'start' }); }
    else if (d.showsys) showSys(H.systems.find(x => x.id === d.showsys));
    else if (d.emg) openEmg(d.emg);
    else if (d.ff) { ui.ffilter = d.ff; render(); }
    else if (d.hsub) { ui.hsub = d.hsub; render(); }
    else if (d.date) setAsOf(TW.ym(d.date));
    else if (d.task) { Store.d.tasks[d.task] = today(); push('tasks'); render(); }
    else if (d.chk) { const p = d.chk.split(':'); Store.d.checks[p[0]] = p[1]; push('checks'); render(); if (ui.card) showCard(ui.card); }
    else if (d.undo) { delete Store.d.swaps[d.undo]; push('swaps'); TW.setSwaps(Store.d.swaps); render(); }
    else if (d.dellog) { delete Store.d.log[d.dellog]; pushLog(d.dellog, true); render(); if (ui.card) showCard(ui.card); }
    else if (d.photo) lightbox(d.photo, d.cap || '');
    else if (d.pip) { const n = ((H.photosRoom[pip.room] || []).length) || 1; pip.i = (pip.i + (+d.pip) + n) % n; drawPip(); }
    else if (t.id === 'pipbtn') { const p = (H.photosRoom[pip.room] || [])[pip.i]; if (p) lightbox(p.f, p.cap + ' · ' + p.when); }
    else if (t.id === 'lbclose') $('lightbox').hidden = true;
    else if (d.view) { TW.setView(d.view); syncBar(); }
    else if (d.walls) { TW.setWalls(d.walls); syncBar(); }
    else if (d.sysk) { const k = d.sysk, on = !st.sys[k]; TW.setSys(k, on); if (on && st.walls === 'solid' && st.view !== 'walk') TW.setWalls('ghost'); syncBar(); }
    else if (d.walk) TW.walkCmd(d.walk);
    else if (t.id === 'sysbtn') { $('syspop').hidden = !$('syspop').hidden; }
    else if (t.id === 'b-home') { TW.VIEWS.home(); syncBar(); }
    else if (t.id === 'b-heat') { TW.setHeat(!st.heat); syncBar(); }
    else if (t.id === 'cardclose') { const b = ui.back; if (b) { ui.back = null; if (b.type === 'find') openFind(b.f.id); else openEmg(b.e.id); } else { const x = ui.card && ui.card.type !== 'comp'; showCard(null); TW.select(null); if (x) { TW.solo([]); if (st.walls === 'ghost') TW.setWalls('solid'); } setPins(); syncBar(); } }
    else if (t.id === 'viewbtn') { const on = $('stage').classList.toggle('baropen'); t.setAttribute('aria-expanded', on); }
    else if (t.id === 'sizebtn') { const on = document.body.classList.toggle('bigstage'); t.setAttribute('aria-pressed', on); t.textContent = on ? 'Smaller' : 'Bigger'; }
    else if (t.id === 'timechip') { const on = document.body.classList.toggle('timeopen'); t.setAttribute('aria-expanded', on); }
    else if (t.id === 'today') setAsOf(TW.NOW);
    else if (t.id === 'copyrep') copyReport();
    else if (d.res) pickResult(d.res);
    if (!e.target.closest('#syspop,#sysbtn')) $('syspop').hidden = true;
    if (!e.target.closest('#bar,#mbar,#syspop')) { $('stage').classList.remove('baropen'); $('viewbtn').setAttribute('aria-expanded', false); }
  });
  function showSys(s) { if (!s) return; if (s.view && TW.VIEWS[s.view]) TW.VIEWS[s.view](); syncBar(); }
  document.addEventListener('input', e => { const t = e.target;
    if (t.id === 'sysq') { ui.q = t.value; render(); }
    else if (t.id === 'date') setAsOf(1994 + t.value / 12);
    else if (t.id === 'q') search(t.value); });
  document.addEventListener('change', e => { const t = e.target;
    if (t.id === 'month' && t.value) setAsOf(TW.ym(t.value));
    else if (t.dataset.fact) { Store.d.facts[t.dataset.fact] = t.value; push('facts'); }
    else if (t.id === 'swapsel' && ui.card && ui.card.sel) { const slot = ui.card.sel.slot; if (t.value === 'asis') delete Store.d.swaps[slot]; else Store.d.swaps[slot] = t.value; push('swaps'); TW.setSwaps(Store.d.swaps); showCard(ui.card); if (ui.sec === 'records') render(); } });
  document.addEventListener('submit', e => { e.preventDefault(); if (e.target.id === 'noteform' && ui.card && ui.card.id) { const text = $('notetext').value.trim(); if (!text) return; const id = 'n' + Date.now().toString(36); Store.d.log[id] = { comp: ui.card.id, date: $('notedate').value || today(), text: text.slice(0, 600), cost: $('notecost').value.replace(/[^0-9.]/g, '').slice(0, 9) }; pushLog(id); showCard(ui.card); if (ui.sec === 'records') render(); } });
  TW.on('select', sel => { if (!sel) { if (ui.card && ui.card.type === 'comp') showCard(null); return; } if (ui.card && ui.card.type === 'find' && sel.label === ui.card.f.t) return; if (ui.card && ui.card.type === 'emg' && sel.comp === ui.card.e.c) return; if (H.C[sel.comp]) showCard({ type: 'comp', id: sel.comp, sel }); });
  TW.on('change', syncBar);

  // ---------- search ----------
  let IDX = null, results = [];
  function buildIdx() { IDX = [];
    H.findings.forEach(f => IDX.push({ k: 'Finding', t: f.t, s: (f.t + ' ' + f.why + ' ' + f.act).toLowerCase(), a: 'find:' + f.id }));
    Object.keys(H.C).forEach(id => IDX.push({ k: 'Part', t: H.C[id].n, s: (H.C[id].n + ' ' + H.C[id].mat + ' ' + (H.C[id].y || '')).toLowerCase(), a: 'comp:' + id }));
    H.rooms.forEach(r => IDX.push({ k: 'Room', t: r[1], s: r[1].toLowerCase(), a: 'room:' + r[0] }));
    H.emergency.forEach(e => IDX.push({ k: 'Emergency', t: e.t, s: (e.t + ' ' + e.where + ' ' + e.how + ' shutoff shut off').toLowerCase(), a: 'emg:' + e.id }));
    H.tasks.forEach(t => IDX.push({ k: 'Upkeep', t: t.t, s: (t.t + ' ' + t.why).toLowerCase(), a: 'task:' + t.id }));
    H.permits.forEach(p => IDX.push({ k: 'Permit', t: p[0] + ' · ' + p[2], s: (p[0] + ' ' + p[2] + ' permit').toLowerCase(), a: 'permit:' + p[0] }));
    H.owners.forEach(o => IDX.push({ k: 'Owner', t: o.who, s: o.who.toLowerCase() + ' owner', a: 'owner:' })); }
  function search(q) { if (!IDX) buildIdx(); const el = $('results'); q = q.trim().toLowerCase(); if (q.length < 2) { el.hidden = true; return; }
    const words = q.split(/\s+/); results = IDX.filter(x => words.every(w => x.s.indexOf(w) > -1)).sort((a, b) => (b.t.toLowerCase().indexOf(q) > -1) - (a.t.toLowerCase().indexOf(q) > -1)).slice(0, 9);
    el.innerHTML = results.length ? results.map((r, i) => '<button role="option" data-res="' + i + '"><small>' + r.k + '</small>' + esc(r.t) + '</button>').join('') : '<p class="empty">Nothing found. Try a part, a room or a year.</p>'; el.hidden = false; }
  function pickResult(i) { const r = results[+i]; if (!r) return; const p = r.a.split(':'); $('results').hidden = true; $('q').value = '';
    if (p[0] === 'find') { ui.mode = 'buy'; ui.sec = 'findings'; ui.ffilter = 'all'; render(); openFind(p[1]); }
    else if (p[0] === 'comp') openComp(p[1]); else if (p[0] === 'room') { TW.focusRoom(p[1]); syncBar(); } else if (p[0] === 'emg') { ui.mode = 'own'; ui.sec = 'emergency'; render(); openEmg(p[1]); }
    else if (p[0] === 'task') { ui.mode = 'own'; ui.sec = 'upkeep'; render(); } else if (p[0] === 'permit') { ui.sec = 'history'; ui.hsub = 'permits'; render(); } else { ui.sec = 'history'; ui.hsub = 'owners'; render(); } }
  $('q').addEventListener('keydown', e => { if (e.key === 'Enter' && results.length) pickResult(0); if (e.key === 'Escape') { $('results').hidden = true; e.target.blur(); } });
  addEventListener('keydown', e => { if (e.key === 'Escape') $('lightbox').hidden = true; });
  addEventListener('keydown', e => { if (e.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) { e.preventDefault(); $('q').focus(); } });

  // ---------- report ----------
  function reportText() { const fc = forecast(5), L = ['514 Key Ct, Orlando FL 32828', 'Built 1995 by Centex. 2,455 sq ft. Roof 2018 (permit). Re-pipe 2019 (permit). Pool 1996.', '', 'FINDINGS'];
    ['now', 'plan', 'watch'].forEach(s => { L.push(SEV[s][0].toUpperCase()); H.findings.filter(f => f.sev === s).forEach(f => { const k = f.cost && H.cost[f.cost]; L.push('- ' + f.t + (k ? ' (' + range(k) + ')' : '') + ' [' + CHK[chk(f.id)] + ']'); L.push('  Do: ' + f.act); }); });
    L.push('', 'LIKELY REPLACEMENTS IN 5 YEARS: ' + range(fc.d) + ', plus ' + range(fc.u) + ' if undated parts are old.'); return L.join('\n'); }
  function copyReport() { const t = reportText(); (navigator.clipboard && navigator.clipboard.writeText ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { $('copymsg').textContent = 'Copied.'; }, () => { $('copymsg').textContent = 'Copy is blocked here. Use the page menu to export.'; }); }
  addEventListener('claude:export', e => { try { e.detail.setRows('#pane', Object.keys(H.C).map(id => { const c = H.C[id], i = TW.info(id), k = H.cost[id]; return { Part: c.n, Material: c.mat, Installed: c.y || 'Unknown', 'How we know': prov(c)[0], 'Age (years)': i.age == null ? '' : Math.floor(i.age), 'Typical life': c.life ? c.life.join(' to ') : '', 'Replacement cost': k ? range(k) : '' }; })); } catch (x) {} });

  // ---------- boot ----------
  H.permits = [['P19013868', '12/16/2019', 'Plumbing: whole-house re-pipe, final passed 12/17/2019', 'Complete'], ['T18022791', '09/10/2018', 'Re-roof: 46 squares GAF shingle, $16,380, final passed 10/06/2018', 'Complete'], ['F18011786', '06/06/2018', 'Fence', 'Complete'], ['H09003425', '09/24/2009', 'A/C change-out: 5 ton, 15 SEER, no ductwork. No inspection.', 'Expired'], ['E96003901', '03/21/1996', 'Electrical for the pool', 'Expired'], ['B96003833', '03/21/1996', 'Pool: about 250 sq ft, final 05/31/1996', 'Complete'], ['P96002309', '03/21/1996', 'Plumbing for the pool', 'Complete'], ['B95000476', '01/13/1995', 'Wood fence, 46 ft x 6 ft. No inspection.', 'Expired'], ['E94017329', '12/06/1994', 'Electrical (new house)', 'Complete'], ['T94005842', '11/22/1994', 'Roof (original)', 'Complete'], ['H94007217', '11/10/1994', 'A/C and ducts (original)', 'Complete'], ['E94917882', '10/28/1994', 'Electrical (new house)', 'Complete'], ['P94009145', '09/22/1994', 'Plumbing (original)', 'Complete'], ['E94013662', '09/16/1994', 'Electrical (new house)', 'Complete'], ['B94014479', '08/29/1994', 'New house', 'Complete']];
  const hot = window.claude && window.claude.hot;
  function start(saved) { saved = saved || {}; if (saved.mode) ui.mode = saved.mode; if (saved.sec) ui.sec = saved.sec; TW.setSwaps(Store.d.swaps); saveState('Saved in this browser only'); setAsOf(saved.asOf || TW.NOW); syncBar(); connect(); }
  try { if (hot && hot.snapshot) hot.snapshot(() => ({ mode: ui.mode, sec: ui.sec, asOf: st.asOf })); } catch (e) {}
  if (hot && hot.ready) hot.ready(start); else start(hot && hot.data);
  function fitPhone() { placeCard(); $('q').placeholder = PHONE.matches ? 'Search' : 'Search the house: roof, water shutoff, 2018…  ( / )'; }
  PHONE.addEventListener('change', fitPhone); fitPhone();
  window.__ui = { ui, Store, openFind, openEmg, go, render, setAsOf };
})();
