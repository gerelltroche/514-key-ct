// What the app knows, worked out from three places: the public house data (H), the private file the owner opened (store.pack) and what they saved (store.d).
// Pure functions of those three, so node can test them. Nothing here touches the page.
import { FINDINGS, PARTS } from './owner.js';
import { tradeName } from './trades.js';

// Severity: 1 is most serious. Colour always comes with a shape and a word (style.css .mk.s1 to .s4, and the same on pins).
export const SEVS = [{ id: 1, n: 'Do first', hint: 'Safety, or water or damage getting worse' }, { id: 2, n: 'Do soon', hint: 'In the next few months' }, { id: 3, n: 'Plan for it', hint: 'Budget and choose a time' }, { id: 4, n: 'Keep an eye on it', hint: 'Fine for now' }];
// The engine's names for the same four levels: it draws serious pins bigger, on top, and gathers the rest under them.
export const TONE = [, 'now', 'soon', 'plan', 'watch'];
export const sevName = s => (SEVS.find(x => x.id === s) || SEVS[3]).n;
// Statuses. open: counts as work still to do. flow: shown in the main row of buttons. Add one here and it appears everywhere.
export const STATUS = [{ id: 'todo', n: 'To do', open: true, flow: true }, { id: 'quotes', n: 'Getting quotes', open: true, flow: true }, { id: 'booked', n: 'Booked', open: true, flow: true }, { id: 'done', n: 'Done', flow: true },
  { id: 'watch', n: 'Watching', hint: 'Leave it, but look again now and then' }, { id: 'skip', n: 'Not doing', hint: 'You decided against it' }];
export const stOf = id => STATUS.find(s => s.id === id) || STATUS[0];
export const QST = { asked: 'Waiting', in: 'Quote in', yes: 'Accepted', no: 'Said no' };
export const CHASE_DAYS = 4;

// ---------- dates as YYYY-MM-DD, compared at noon so time zones and clock changes cannot shift a day
const at = iso => new Date(iso + 'T12:00'), pad = n => String(n).padStart(2, '0');
export const isoOf = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
export const addDays = (iso, n) => { const d = at(iso); d.setDate(d.getDate() + n); return isoOf(d); };
export const daysTo = (iso, today) => Math.round((at(iso) - at(today)) / 864e5);
export const nextYearly = (md, today) => { const y = +today.slice(0, 4), d = y + '-' + md; return d >= today ? d : y + 1 + '-' + md; };

const WET = /\b(leak|water|moist|damp|drip|wet|flood|rot)/i;
const mid = c => (c.lo + c.hi) / 2;
export const addCost = (a, c) => c ? { lo: (a ? a.lo : 0) + c.lo, hi: (a ? a.hi : 0) + c.hi } : a;
export const span = q => q.amt != null ? { lo: q.amt, hi: q.amt } : q.lo != null || q.hi != null ? { lo: q.lo ?? q.hi, hi: q.hi ?? q.lo } : null;

export function makeModel(get) {
  let key, cache = {};
  const S = () => { const s = get(), k = [s.rev, s.pack, s.today].join() + (s.pack ? s.pack.made : ''); if (k !== key) { key = k; cache = {}; } return s; };
  const memo = (n, f) => { const s = S(); return cache[n] ??= f(s); };

  // ---------- issues
  const state = (k, s) => s.d.issues[k] || {};
  function dress(base, s) { const o = state(base.id, s), i = { ...base, sev0: base.sev };
    i.st = STATUS.some(x => x.id === o.st) ? o.st : o.st ? 'todo' : base.st || 'todo'; i.sev = o.sev || base.sev || 3; i.note = o.note || ''; i.due = o.due || base.due || null; i.date = o.date || null; i.done = o.done || null; i.paid = o.paid ?? null; i.who = o.who || '';
    i.quotes = o.quotes || []; i.log = o.log || []; i.photos = o.photos || []; if (o.at) { i.at = o.at; i.atSure = 'seen'; i.moved = true; }
    i.wet = WET.test(i.t) || ['roof', 'plumb', 'gutter', 'mold'].includes(i.trade) && WET.test(i.why); i.open = !!stOf(i.st).open; return i; }
  const issues = () => memo('issues', s => {
    const out = [], pack = s.pack, linked = new Set(), ans = {};
    if (pack) { for (const a of pack.answers || []) ans[a.f] = a; for (const p of pack.issues) { (p.links || []).forEach(f => linked.add(f)); out.push(dress({ ...p, src: 'report' }, s)); } }
    for (const f of s.H.findings) { const o = FINDINGS[f.id]; if (!o) continue; const a = ans[f.id], touched = s.d.issues[f.id];
      const settled = a && a.st === 'settled', replaced = linked.has(f.id); if ((settled || replaced) && !(touched && (touched.note || (touched.quotes || []).length || touched.st && touched.st !== 'todo'))) continue;
      out.push(dress({ id: f.id, t: o.t, sev: o.sev, safety: !!o.safety, sys: f.sys, c: f.c[0] || null, cs: f.c, room: null, at: null, why: o.why, do: o.do, trade: o.trade, diy: !!o.diy, say: o.say, ask: o.ask || [], ev: f.ev, ins: f.ins, view: f.view, layers: f.layers, later: o.later,
        cost: !o.later && f.cost && s.H.cost[f.cost] ? { lo: s.H.cost[f.cost].lo, hi: s.H.cost[f.cost].hi, src: s.H.cost[f.cost].src === 'rough' ? 'Rough trade estimate' : 'Published national range', note: s.H.cost[f.cost].note || '' } : null,
        due: o.yearly && +s.today.slice(5, 7) <= 3 ? nextYearly(o.yearly, s.today) : null, answer: a ? a.t : '', st: settled ? 'done' : undefined, src: 'house' }, s)); }
    for (const m of s.d.mine) out.push(dress({ ...m, src: 'mine' }, s));
    // A newer inspection file may drop an item the owner had already worked on. Keep their quotes and notes in view.
    if (pack) for (const k in s.d.issues) { const o = s.d.issues[k]; if (/^i-/.test(k) && o.t && !out.some(i => i.id === k) && ((o.quotes || []).length || o.note || (o.photos || []).length || o.done)) out.push(dress({ id: k, t: o.t, sev: 4, why: '', do: '', trade: null, src: 'old' }, s)); }
    const J = {}; for (const j of s.d.jobs) for (const i of j.issues || []) J[i] = j.id; for (const i of out) i.job = J[i.id] || null;
    return out.sort(cmp);
  });
  // Order of severity: level, then safety, then water, then anything with a date, then what has been started least, then money.
  function cmp(a, b) { const d = i => i.st === 'done' ? 2 : i.open ? 0 : 1; return d(a) - d(b) || a.sev - b.sev || !!b.stop - !!a.stop || !!b.safety - !!a.safety || b.wet - a.wet || (a.due || '9').localeCompare(b.due || '9') || STATUS.findIndex(s => s.id === a.st) - STATUS.findIndex(s => s.id === b.st) || (b.cost ? b.cost.hi : 0) - (a.cost ? a.cost.hi : 0) || a.t.localeCompare(b.t); }
  const issue = k => memo('byId', () => Object.fromEntries(issues().map(i => [i.id, i])))[k] || null;
  const open = () => issues().filter(i => i.open);
  const counts = () => memo('counts', () => { const o = open(); return { open: o.length, sev: SEVS.map(s => o.filter(i => i.sev === s.id).length), st: Object.fromEntries(STATUS.map(s => [s.id, issues().filter(i => i.st === s.id).length])) }; });

  // ---------- jobs: one visit that covers several issues. The inspection file suggests some; they turn real when you use them.
  const jobs = () => memo('jobs', s => {
    const real = s.d.jobs.map(j => ({ quotes: [], log: [], photos: [], ...j, st: j.st || 'todo', items: (j.issues || []).map(issue).filter(Boolean) }));
    const g = {}; for (const i of issues()) if (i.group && i.open && !i.job) (g[i.group] ||= []).push(i);
    const named = Object.fromEntries((s.pack && s.pack.jobs || []).map(j => [j.id, j]));
    const idea = Object.entries(g).filter(([k, L]) => L.length > 1 && !s.d.gone['jobs:g-' + k]).map(([k, L]) => ({ id: 'g-' + k, n: named[k] && named[k].n || groupName(k, L), why: named[k] ? named[k].why : '', trade: named[k] && named[k].trade || L[0].trade, issues: L.map(i => i.id), items: L, st: 'todo', quotes: [], log: [], photos: [], idea: true }));
    return [...real, ...idea].map(j => ({ ...j, open: !!stOf(j.st).open, cost: j.items.reduce((a, i) => addCost(a, i.cost), null), sev: Math.min(4, ...j.items.map(i => i.sev)), t: j.n, why: j.why || (named[(j.id || '').replace(/^g-/, '')] || {}).why || '' })).sort((a, b) => a.sev - b.sev || b.items.length - a.items.length);
  });
  const groupName = (k, L) => { const p = s => s.replace(/^(g|job|grp|group)[-_]/, '').replace(/[-_]+/g, ' ').trim(), n = p(k); return n.length > 3 && !/^\d+$/.test(n) ? n.charAt(0).toUpperCase() + n.slice(1) : 'One visit: ' + tradeName(L[0].trade).toLowerCase(); };
  const job = k => jobs().find(j => j.id === k) || null;

  // ---------- quotes. A target is what is being quoted: 'i~<issue id>' or 'j~<job id>'.
  const keyFor = i => i.job ? 'j~' + i.job : 'i~' + i.id;
  function target(k) { const j = k[0] === 'j', o = j ? job(k.slice(2)) : issue(k.slice(2)); if (!o) return null; const items = j ? o.items : [o];
    return { key: k, job: j ? o : null, id: o.id, t: o.t, trade: o.trade, items, st: o.st, sev: o.sev, date: o.date, note: o.note, cost: items.reduce((a, i) => addCost(a, i.cost), null), quotes: (o.quotes || []).map(q => ({ ...q, covers: q.covers && q.covers.length ? q.covers.filter(c => items.some(i => i.id === c)) : items.map(i => i.id) })), rec: o }; }
  const targets = () => memo('targets', () => [...jobs().filter(j => j.quotes.length || j.open && !j.idea).map(j => 'j~' + j.id), ...issues().filter(i => !i.job && i.quotes.length).map(i => 'i~' + i.id)].map(target));
  function quoteFacts(q, today) { const exp = q.exp ? daysTo(q.exp, today) : null, waiting = q.st === 'asked', chase = waiting ? q.chase || (q.asked ? addDays(q.asked, CHASE_DAYS) : null) : null;
    return { waiting, chase, late: !!chase && chase <= today, exp, expired: q.st === 'in' && exp != null && exp < 0, expiring: q.st === 'in' && exp != null && exp >= 0 && exp <= 7 }; }
  // Side by side. "lowest" is only given between quotes that cover the same things, because a cheaper quote that leaves work out is not cheaper.
  function compare(t) { const s = S(), L = t.quotes.filter(q => q.st !== 'asked' && span(q)), full = L.filter(q => q.covers.length === t.items.length);
    const est = L2 => L2.reduce((a, i) => addCost(a, i.cost), null), hiMax = Math.max(1, ...L.map(q => span(q).hi), t.cost ? t.cost.hi : 0);
    const low = full.length > 1 ? full.reduce((a, b) => mid(span(b)) < mid(span(a)) ? b : a) : null;
    return { max: hiMax, est: t.cost, rows: L.map(q => { const p = span(q), items = t.items.filter(i => q.covers.includes(i.id)), e = est(items), missing = t.items.filter(i => !q.covers.includes(i.id)), partial = items.some(i => !i.cost);
      return { q, ...p, e: partial ? null : e, vs: !e || partial ? null : p.lo > e.hi ? 'above' : p.hi < e.lo ? 'below' : 'within', missing, lowest: low === q, ...quoteFacts(q, s.today) }; }).sort((a, b) => a.lo + a.hi - b.lo - b.hi) }; }

  // ---------- money. Estimates, quotes and what was paid are never added together.
  const money = () => memo('money', s => { const m = { near: null, later: null, noEst: 0, quoted: null, waiting: 0, agreed: null, paidYear: 0, paidAll: 0 }, yr = s.today.slice(0, 4);
    for (const i of open()) { const t = target(keyFor(i)); if (t && t.quotes.some(q => q.st === 'yes')) continue; if (!i.cost) m.noEst++; else i.sev <= 2 ? m.near = addCost(m.near, i.cost) : m.later = addCost(m.later, i.cost); }
    for (const t of targets()) { if (t.st === 'done') continue; const yes = t.quotes.find(q => q.st === 'yes'), L = t.quotes.filter(q => q.st === 'in' && span(q)).map(span); m.waiting += t.quotes.filter(q => q.st === 'asked').length;
      if (yes) { if (span(yes)) m.agreed = addCost(m.agreed, span(yes)); } else if (L.length) m.quoted = addCost(m.quoted, { lo: Math.min(...L.map(q => q.lo)), hi: Math.max(...L.map(q => q.hi)) }); }
    for (const p of history()) if (p.paid) { m.paidAll += p.paid; if (p.d.startsWith(yr)) m.paidYear += p.paid; } return m; });

  // ---------- parts, with what the private file and the owner know laid over the public data
  const comp = k => memo('c:' + k, s => { const c = s.H.C[k]; if (!c) return null; const p = s.pack && s.pack.comps && s.pack.comps[k], w = PARTS[k] || {}, own = s.d.parts[k] || {}, r = { ...c, ...w }, renew = s.d.work.filter(x => x.c === k && x.renewed && x.d).sort((a, b) => b.d.localeCompare(a.d))[0];
    if (p) { if (p.yr) Object.assign(r, { y: p.yr, yb: 'From your inspection file', basis: 'seen' }); if (p.specs) r.specs = [...p.specs.map(x => [x[0], x[1], 'pack']), ...(c.specs || []).filter(x => !p.specs.some(y => y[0].toLowerCase() === x[0].toLowerCase()))]; }
    if (own.yr) Object.assign(r, { y: own.yr, yb: 'You wrote this down', basis: 'own' });
    if (renew && +renew.d.slice(0, 4) >= (r.y || 0)) Object.assign(r, { y: +renew.d.slice(0, 4), yb: 'Replaced' + (renew.who ? ' by ' + renew.who : '') + '. You logged it.', basis: 'own' });
    return r; });
  // Work done: finished issues and jobs, plus anything logged straight on a part. A job is one payment, listed once.
  const history = () => memo('history', s => { const L = [];
    for (const j of jobs()) if (j.st === 'done' && !j.idea) L.push({ id: j.id, open: 'job:' + j.id, d: j.done || '', t: j.n, who: j.who || '', paid: j.paid || 0, c: j.items.flatMap(i => i.cs || (i.c ? [i.c] : [])), n: j.items.length });
    for (const i of issues()) if (i.st === 'done' && !(i.job && job(i.job).st === 'done') && i.done) L.push({ id: i.id, open: 'issue:' + i.id, d: i.done, t: i.t, who: i.who, paid: i.paid || 0, c: i.cs || (i.c ? [i.c] : []) });
    for (const w of s.d.work) L.push({ id: w.id, work: true, d: w.d || '', t: w.t || (w.renewed ? 'Replaced' : 'Work done'), who: w.who || '', paid: w.paid || 0, c: [w.c], renewed: w.renewed, photos: w.photos });
    return L.sort((a, b) => b.d.localeCompare(a.d)); });

  // Shutoffs, corrected by the inspection file where it knows better.
  // A wrong picture or place is worse than none here: a corrected card shows no older photo, and the power card covers both places a main switch can be.
  const SAFER = { E3: { where: 'Not confirmed: the panel in the garage, or a gray box outside beside the electric meter', how: 'Switch off the largest breaker, marked main or 200. If the panel in the garage has no such switch at the top, it is in the box outside beside the electric meter.', conf: 'find' } };
  const emergency = () => memo('emergency', s => s.H.emergency.map(e => { e = { ...e, ...SAFER[e.id] }; const x = s.pack && s.pack.emergency && s.pack.emergency[e.id]; return x ? { ...e, ...x, fixed: true } : e; }));
  const facts = () => memo('facts', s => { const P = (s.pack && s.pack.facts || []).map(f => [f[0], f[1], 'pack']), has = n => P.some(p => p[0].toLowerCase() === n.toLowerCase()); return [...P, ...s.H.facts.filter(f => !(f[1] == null && has(f[0])))]; });
  // "Until this is fixed, do not ...": stays up until the issue is done, whatever else was decided about it.
  const stops = () => issues().filter(i => i.stop && i.st !== 'done');

  // ---------- replacing things over the next ten years. Costs are estimates in today's dollars.
  const outlook = (years = 10) => memo('outlook' + years, s => { const y0 = +s.today.slice(0, 4), rows = [];
    for (const k in s.H.cost) { const c = comp(k), q = s.H.cost[k]; if (!c || !c.life) continue; const life = (c.life[0] + c.life[1]) / 2; if (c.y == null) { rows.push({ k, n: c.n, lo: q.lo, hi: q.hi, y: null, note: q.note, src: q.src, in: life < years * 2 }); continue; }
      const a = Math.max(y0, Math.round(c.y + c.life[0])), b = Math.max(y0, Math.round(c.y + c.life[1])), y = Math.max(y0, Math.round(c.y + life)); rows.push({ k, n: c.n, lo: q.lo, hi: q.hi, y, a, b, past: c.y + c.life[1] < y0, note: q.note, src: q.src, in: y < y0 + years }); }
    const L = rows.filter(r => r.in), tot = L.reduce((t, r) => addCost(t, r), null) || { lo: 0, hi: 0 };
    return { rows: rows.sort((p, q) => (p.y ?? 9998) - (q.y ?? 9998)), total: tot, year: Math.round(mid(tot) / years / 100) * 100, month: Math.round(mid(tot) / years / 12 / 10) * 10, from: y0, to: y0 + years - 1 }; });

  return { issues, issue, open, counts, jobs, job, target, targets, keyFor, quoteFacts, compare, money, comp, history, outlook, emergency, facts, stops, get today() { return S().today; }, get H() { return S().H; }, get pack() { return S().pack; } };
}
