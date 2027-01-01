// Search across everything: rooms, shutoffs, issues, quotes, people, parts, upkeep, facts, pages, and whatever a place adds with search().
import { register, searchers, pages } from './registry.js';
import { H, C, ROOMS, sizeText, life, everyText, systemOf } from './facts.js';
import { sevName, stOf, QST } from './model.js';
import { tradeName } from './trades.js';
import { esc } from './util.js';
import { amount } from './work.js';
let IDX = null, rev = -1;
function build(app) { const m = app.model; IDX = []; rev = app.store.rev + '/' + searchers.length + '/' + !!app.store.pack;
  const add = (kind, t, sub, act, body = '', w = 0) => IDX.push({ kind, t, sub, act, w, k: t.toLowerCase(), b: (t + ' ' + sub + ' ' + body).toLowerCase() });
  m.emergency().forEach(e => add('Shutoff', e.t, e.where, 'emg:' + e.id, e.how + ' shutoff shut off main valve breaker ' + (app.store.d.found[e.id] || ''), 7));
  for (const i of m.issues()) add('To fix', i.t, `${sevName(i.sev)}. ${stOf(i.st).n}`, 'issue:' + i.id, [i.why, i.do, i.note, i.trade && tradeName(i.trade), i.room].join(' '), i.open ? 3 : 0);
  for (const j of m.jobs()) add('Job', j.n, stOf(j.st).n, 'job:' + j.id, j.items.map(i => i.t).join(' '), 2); for (const t of m.targets()) for (const q of t.quotes) add('Quote', `${q.who || 'No name'}${q.amt != null || q.lo != null ? ', ' + amount(q) : ''}`, `${QST[q.st]}. ${t.t}`, 'quotes:' + t.key, q.inc + ' ' + q.note, 1);
  for (const p of app.store.d.people) add('Person', p.n, p.trade ? tradeName(p.trade) : p.phone || '', 'open:person~' + p.id, [p.phone, p.email, p.note].join(' '), 4);
  ROOMS.forEach(r => add('Room', r.n, sizeText(r.id), 'room:' + r.id, r.short + ' ' + (app.store.d.facts['room:' + r.id] || ''), 1));
  for (const id in H.C) { const c = C(id); add('Part', c.n, life(id).short, 'comp:' + id, [c.mat, c.yb, c.note, c.cat, (systemOf(id) || {}).n, id, (c.specs || []).map(s => s[1]).join(' '), (app.store.d.parts[id] || {}).note].join(' '), 1); }
  [...H.tasks, ...app.store.d.chores].forEach(t => add('Upkeep', t.t, everyText(t.every), 'task:' + t.id, [t.why, t.where].join(' '))); m.facts().forEach(f => add('Fact', f[0], f[1] || app.store.d.facts[f[0]] || 'Not known yet', 'page:facts')); for (const k in app.store.d.facts) if (!H.facts.some(f => f[0] === k) && !k.startsWith('room:')) add('Fact', k, app.store.d.facts[k], 'page:facts');
  pages.filter(p => !p.when || p.when(app)).forEach(p => add('Page', p.n, p.hint ? p.hint(app) : '', 'page:' + p.id)); add('Page', 'Backup and second phone', 'Save or open a backup', 'open:backup', 'export import restore'); add('Page', 'Your inspection file', '', 'open:pack', 'report');
  for (const f of searchers) try { for (const r of f(app) || []) add(r.kind, r.t, r.sub || '', r.act, r.body, r.w || 0); } catch (e) { console.error(e); } }
export function find(q, app) { if (rev !== app.store.rev + '/' + searchers.length + '/' + !!app.store.pack) build(app); const ws = q.toLowerCase().split(/\s+/).filter(Boolean); if (!ws.length) return [];
  return IDX.map(r => { let s = 0; for (const w of ws) { const i = r.k.indexOf(w); if (i === 0) s += 12; else if (i > 0) s += r.k[i - 1] === ' ' ? 9 : 5; else if (r.b.includes(w)) s += 2; else return null; } return [s + r.w, r]; }).filter(Boolean).sort((a, b) => b[0] - a[0]).slice(0, 30).map(x => x[1]); }
function results(q, app) { const L = find(q, app); if (!q.trim()) return '<p class="help">Try “water”, “roof”, a name, or a room.</p>';
  return L.length ? '<ul class="list">' + L.map((r, i) => `<li><button class="line" data-do="${esc(r.act)}" data-key="res${i}"><span><b>${esc(r.t)}</b><small>${esc([r.kind, r.sub].filter(Boolean).join('. '))}</small></span></button></li>`).join('') + '</ul>' : `<p class="help">Nothing matches “${esc(q)}”. Try a single word.</p>`; }
register({ details: { search: { full: true, focus: true, render: (_, app) => ({ title: 'Search', html: `<input class="q" type="search" data-in="q" data-key="q" value="${esc(app.st.q)}" placeholder="Search the house" aria-label="Search the house" autocomplete="off" enterkeyhint="search"><div id="results">${results(app.st.q, app)}</div>` }) } },
  actions: { search(_, app) { if (app.top() && app.top().v === 'search') return app.back(); app.open('search'); const q = document.querySelector('.q'); if (q) { q.focus(); q.select(); } } }, inputs: { q(v, app) { app.st.q = v; document.querySelector('#results').innerHTML = results(v, app); } } });
