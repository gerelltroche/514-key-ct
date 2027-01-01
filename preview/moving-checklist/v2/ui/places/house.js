// House: the plan, then every page registered with registerPage(), in groups.
import { registerPlace, registerPage, pages } from '../registry.js';
import { H, pv, factBasis } from '../facts.js';
import { rooms } from './rooms.js';
import './emergency.js';
import '../finishes.js';
import { esc, icon, ft, niceDate, money, later } from '../util.js';
import { EVENTS as WORDS } from '../owner.js';
import { line, list } from '../bits.js';
const GROUPS = ['Use', 'Know', 'Look', 'Try'], TITLE = { Use: 'When you need it', Know: 'Know the house', Look: 'Look at the house', Try: 'Try things' };
registerPlace({ id: 'house', n: 'House', icon: 'house', order: 50,
  render: app => rooms(app) + [...GROUPS, ...new Set(pages.map(p => p.group).filter(g => g && !GROUPS.includes(g)))].map(g => { const L = pages.filter(p => p.group === g && (!p.when || p.when(app))); return L.length ? `<h3 class="gh">${esc(TITLE[g] || g)}</h3>` + list(L.map(p => line('page:' + p.id, p.n, esc(p.hint ? p.hint(app) : ''), { lead: `<i class="ico">${icon(p.icon)}</i>` }))) : ''; }).join('') });

// ---------- measure
const dist = m => typeof m === 'number' ? m : m.feet ?? m.ft ?? m.dist ?? m.d ?? m.length ?? m.len;
registerPage({ id: 'measure', n: 'Measure', hint: () => 'Tap two points, read the distance', group: 'Try', icon: 'ruler', order: 62,
  render: app => { const L = app.st.measures || []; return '<p>Tap two points in the house. The ends snap to corners and edges.</p><p class="help">Good to about 1 ft. Use a tape before you order.</p>' + (L.length ? '<ul class="list meas">' + L.map((m, i) => `<li><span>Measure ${i + 1}</span><b>${ft(dist(m))}</b><button class="tool" data-do="measdel:${i}" aria-label="Remove measure ${i + 1}">${icon('close')}</button></li>`).join('') + '</ul><button class="btn" data-do="measclear">Clear measurements</button>' : '<p class="help">Nothing measured yet.</p>'); },
  onEnter(app) { app.measuring = true; app.eng('setMeasure', true); }, onLeave(app) { app.measuring = false; app.eng('setMeasure', false); }, onEngine(app, E) { if (app.measuring) app.eng('setMeasure', true); E.on('measure', p => { app.st.measures = Array.isArray(p) ? p : p && p.list || []; if (app.measuring) app.render(); }); },
  actions: { measdel(i, app) { app.eng('removeMeasure', +i); }, measclear(_, app) { app.st.measures = []; app.eng('setMeasure', false); app.eng('setMeasure', true); app.render(); } } });

// ---------- history: your work first, then the records
const BASIS = { official: 'record', aggregator: 'listing', listing: 'listing', you: 'seen', estimate: 'guess' }, now = new Date().toISOString().slice(0, 7);
const REC = H.events.map(e => { const w = WORDS.find(x => x[0].test(e[1])); return w ? w[1] && [e[0], w[1], e[2]] : e; }).filter(e => e && e[0] <= now).sort((a, b) => b[0].localeCompare(a[0]));
registerPage({ id: 'history', n: 'History', hint: app => { const n = app.model.history().length; return n ? `${n} logged by you, and the permits` : 'Permits, owners, and the work you do'; }, group: 'Know', icon: 'clock', order: 21,
  render: app => { const L = app.model.history(), $ = app.model.money(); return '<h3 class="gh">Since you moved in' + ($.paidAll ? `<small>${money($.paidAll)} paid</small>` : '') + '</h3>' + (L.length ? list(L.map(h => line(h.open || 'comp:' + h.c[0], h.t, esc([niceDate(h.d), h.who].filter(Boolean).join('. ')), { end: `<b class="amt">${h.paid ? money(h.paid) : ''}</b>` }))) : '<p class="help">Work you finish shows up here with the date and what you paid. It is worth keeping for insurance and for the day you sell.</p>')
    + '<h3 class="gh">Before</h3><ul class="log">' + REC.map(e => `<li><time>${niceDate(e[0])}</time><span>${esc(e[1])} ${pv(BASIS[e[2]])}</span></li>`).join('') + `</ul><details class="fold"><summary><b>Owners before you</b><small>${H.owners.length}</small></summary><ul class="list">${H.owners.map(o => `<li class="plainrow"><b>${esc(o.who)}</b><small>${esc(o.from)}${o.to === 'present' ? '' : ' to ' + esc(o.to)}</small><small>${esc(o.note)}</small></li>`).join('')}</ul></details>`; } });
const EXTRA = ['Insurance company and policy number', 'Insurance claims phone', 'Wi-Fi name', 'Alarm company', 'HOA contact', 'Trash and recycling days'];
registerPage({ id: 'facts', n: 'Facts to look up', hint: () => 'Filter size, paint, policy, parcel', group: 'Know', icon: 'file', order: 22,
  render: app => { const F = app.store.d.facts, blankRow = (k, i) => `<div><dt><label for="fx${i}">${esc(k)}</label></dt><dd><input id="fx${i}" data-in="fact" data-id="${esc(k)}" value="${esc(F[k] || '')}" placeholder="Not known yet"></dd></div>`; return '<dl class="specs ref">' + app.model.facts().filter(f => f[1] == null).map((f, i) => blankRow(f[0], i)).join('') + EXTRA.map((k, i) => blankRow(k, 'e' + i)).join('') + '</dl><p class="help">These stay in this browser. Leave out passwords.</p><h3>On record</h3><dl class="specs ref">' + app.model.facts().filter(f => f[1] != null).map(f => `<div><dt>${esc(f[0])}</dt><dd>${esc(f[1])} ${pv(f[2] === 'pack' ? 'pack' : factBasis(f))}</dd></div>`).join('') + '</dl>'; },
  inputs: { fact(v, app, e) { later('f' + e.dataset.id, () => app.store.setMap('facts', e.dataset.id, v)); } } });
