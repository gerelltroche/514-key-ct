// Home: what needs you today, the shutoffs, what is coming, money, the house at a glance. The order comes from feed.js.
// Another module can add rows: registerCard({ id, order, items: app => [{ rank, group, mk|icon, t, s, do, cta, late }] })
import { registerPlace, cards } from '../registry.js';
import { H } from '../facts.js';
import { esc, icon, longDay, isoToday, plural, range, short, money } from '../util.js';
import { SEVS, stOf } from '../model.js';
import { season, STORM } from '../feed.js';
import { needsBackup } from '../backup.js';
import { mk, line, list } from '../bits.js';
import { emergencyDone } from './emergency.js';
import { registerPage } from '../registry.js';

const row = o => line(o.do, o.t, esc(o.s), { key: o.id, late: o.late, lead: o.mk ? mk(o.mk) : `<i class="ico">${icon(o.icon || 'clock')}</i>`, end: o.cta ? '' : undefined, cta: o.cta, ctaLabel: o.cta ? `${o.cta[0]}: ${o.t}` : '' });
// The shutoffs look like the tags people hang on valves, because that is what they are for.
const TAGS = [['E2', 'Water', 'water'], ['E3', 'Power', 'power'], ['E6', 'Gas', 'gas']];
const tags = app => `<div class="tags" role="group" aria-label="Shut off in a hurry">${TAGS.map(([id, n, i]) => { const ok = emergencyDone(app, id); return `<button class="vtag ${i}" data-do="emg:${id}" data-key="tag${id}" aria-label="Shut off ${n.toLowerCase()}${ok ? '' : ', place not confirmed'}">${icon(i)}<span><b>${n}</b><small>${ok ? 'Shut off' : 'Find it'}</small></span></button>`; }).join('')}</div>`;
const SETUP = app => [
  { id: 's-pack', ok: !!app.store.pack, t: 'Open your inspection file', s: 'Adds what the inspector found to your list. It stays in this browser.', do: 'open:pack', icon: 'file' },
  { id: 's-water', ok: emergencyDone(app, 'E2'), t: 'Find the main water shutoff', s: 'Nobody has confirmed where it is yet. Look today, not during a leak.', do: 'emg:E2', icon: 'water' },
  { id: 's-people', ok: app.store.d.people.length > 0, t: 'Add a plumber or A/C company you trust', s: 'So the number is here when you need it.', do: 'open:person', icon: 'people' },
  { id: 's-save', ok: !!app.store.local.backup, t: 'Save your first backup', s: 'Everything lives in this browser only. A backup also moves it to a second phone.', do: 'open:backup', icon: 'box' }];
function home(app) { const m = app.model, today = isoToday(), stops = m.stops(), said = new Set(stops.map(i => i.id)), L = [...app.feed(), ...cards.flatMap(c => { try { return c.items(app) || []; } catch (e) { console.error(e); return []; } })].filter(x => !said.has(x.id)).sort((a, b) => a.rank - b.rank), now = L.filter(x => x.group === 'now'), next = L.filter(x => x.group === 'next'), sea = L.filter(x => x.group === 'season'), $ = m.money(), c = m.counts(), s = season(today), todo = SETUP(app).filter(x => !x.ok), fresh = todo.length > 2, urgent = now.filter(x => x.rank < 50).length, n = urgent + stops.length;
  const more = app.st.homeAll ? now : now.filter((x, n) => n < 5 || x.safety);
  const setup = todo.length ? `<h3 class="gh">${fresh ? 'Set up once' : 'Still to set up'}<small>${plural(4 - todo.length, 'of 4', 'of 4')} done</small></h3>` + list(todo.map(row)) : '';
  return `<h1>${n ? `${plural(n, 'thing')} ${n === 1 ? 'needs' : 'need'} you` : !app.store.pack ? 'Set up your house' : c.open ? 'Nothing is urgent' : 'All quiet'}</h1><p class="lead">${longDay(today)}. ${s.page ? `<button class="linkish" data-do="page:storm">${esc(s.n)}</button>` : esc(s.n)}. ${esc(s.s)}</p>` + tags(app) + (stops.length ? `<ul class="stops">${stops.map(i => `<li><button class="stop" data-do="issue:${esc(i.id)}" data-key="stop${esc(i.id)}">${icon('stop')}<span><b>${esc(i.stop)}</b><small>${esc(i.t)}${i.st === 'todo' ? '' : '. ' + esc(stOf(i.st).n)}</small></span></button></li>`).join('')}</ul>` : '')
    + (needsBackup() ? `<p class="notice"><span>${app.store.local.backup ? 'It has been a while since your last backup.' : 'You have not saved a backup yet.'} <button class="linkish" data-do="open:backup">Save one now</button></span></p>` : '')
    + (fresh && !n ? setup : '') + (now.length ? `<h3 class="gh">${urgent ? 'Now' : 'When you have time'}</h3>` + list(more.map(row)) + (now.length > more.length ? `<button class="linkish" data-do="homeall">Show ${now.length - more.length} more</button>` : '') : '')
    + (fresh && n ? setup : '') + (next.length ? '<h3 class="gh">Coming up</h3>' + list(next.map(row)) : '') + (sea.length ? '<h3 class="gh">Good to do this month</h3>' + list(sea.map(row)) : '')
    + `<h3 class="gh">The list<small>${c.open} open</small></h3><div class="counts">${SEVS.map((v, n) => `<button data-do="fixgo:${v.id}" data-key="home${v.id}">${mk(v.id)}<b>${c.sev[n]}</b><small>${v.n}</small></button>`).join('')}</div>`
    + '<h3 class="gh">Money</h3>' + `<dl class="sums"><div><dt>Do first and do soon <small>estimate${$.noEst ? `. ${$.noEst} have no figure` : ''}</small></dt><dd>${$.near ? range($.near, short) : 'No figure yet'}</dd></div>${$.later ? `<div><dt>Later <small>estimate</small></dt><dd>${range($.later, short)}</dd></div>` : ''}${$.quoted ? `<div><dt>Quoted, not decided</dt><dd>${range($.quoted, short)}</dd></div>` : ''}${$.agreed ? `<div><dt>Agreed, not paid</dt><dd>${range($.agreed, short)}</dd></div>` : ''}<div><dt>Paid this year</dt><dd>${money(Math.round($.paidYear))}</dd></div></dl><button class="linkish" data-do="goto:upkeep/years">What wears out in the next 10 years</button>`
    + (m.pack && m.pack.good.length ? `<details class="fold" data-keep="good"><summary><b>In good shape</b><small>${m.pack.good.length}</small></summary><ul class="bul">${m.pack.good.map(g => `<li>${esc(g)}</li>`).join('')}</ul></details>` : '')
    + (m.pack && m.pack.asks.length ? `<details class="fold" data-keep="asks"><summary><b>Still not answered</b><small>${m.pack.asks.length}</small></summary><ul class="bul">${m.pack.asks.map(g => `<li>${esc(typeof g === 'string' ? g : g.t)}${g.who ? ` <small>Ask: ${esc(g.who)}</small>` : ''}</li>`).join('')}</ul></details>` : '')
    + (!fresh ? setup : ''); }
registerPlace({ id: 'home', n: 'Home', icon: 'home', order: 10, render: home, actions: { homeall(_, app) { app.st.homeAll = true; app.render(); } } });
registerPage({ id: 'storm', n: 'Hurricane checklist', hint: () => 'June 1 to November 30', group: 'Use', icon: 'water', order: 30,
  render: app => { const t = app.store.d.found, y = isoToday().slice(0, 4); return `<p class="help">Ticks start fresh each year.</p>` + STORM.map(([h, L], a) => `<h3>${h}</h3>` + L.map((x, b) => { const k = `storm${y}.${a}.${b}@`; return `<label class="tick"><input type="checkbox" data-in="storm" data-id="${k}"${t[k] ? ' checked' : ''}><span>${esc(x)}</span></label>`; }).join('')).join('') + '<p class="help">For evacuation zones and orders, use your county and the National Hurricane Center.</p>'; },
  changes: { storm(v, app, e) { app.store.setMap('found', e.dataset.id, e.checked ? '1' : null); } } });
