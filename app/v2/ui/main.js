// Boot, navigation, events. What the app shows lives in places/*.js and registers itself (registry.js explains how); what it saves is in store.js.
import { $, $$, esc, icon, phone, reduced, clamp, flush } from './util.js';
import { H, C, roomOf, roomName, sizeText, raw, life, PV_KEY, setPartSource } from './facts.js';
import { store } from './store.js';
import { makeModel, isoOf } from './model.js';
import { places, placeOf, pageOf, tables, hooks, register, watchRegistry, loadOptional } from './registry.js';
import { loaderSVG, placeHere } from './plan.js';
import { makeSheet } from './sheet.js';
import { makeScene, MODES, LIGHTS } from './scene.js';
import { toHash, fromHash } from './link.js';
import { fileURL, sweep } from './files.js';
import { feed } from './feed.js';
import './places/home.js';
import './places/fix.js';
import './places/quotes.js';
import './places/people.js';
import './places/upkeep.js';
import './places/house.js';
import './places/part.js';
import './places/systems.js';
import './places/data.js';
import './places/print.js';
import './places/moving.js';
import './search.js';
import * as Offline from './offline.js';

const now = new Date();
const st = { mode: 'outside', place: 'home', sub: {}, stack: [], room: null, roof: true, cut: null, furn: false, xray: false, sys: [], heat: false, light: { preset: 'day', lamps: .5 }, sun: null, lastSun: { month: now.getMonth() + 1, day: now.getDate(), hour: 17 }, sunInfo: null,
  finishes: { ...store.d.finishes }, fin: 'floor', finRoom: 'family', measures: [], q: '', quality: store.local.quality || 'auto', theme: store.local.theme || 'auto', sel: null };
const model = makeModel(() => ({ H, d: store.d, pack: store.pack, rev: store.rev, today: isoOf(new Date()) }));
setPartSource(model.comp);
const app = window.__app = { st, store, model, H, E: null, phone, saved, render, open, back, go, toast, tip, undoable, tapHouse, setFurn, enter, get acts() { return tables.actions; } };
app.feed = () => feed({ model, store, tasks: [...H.tasks, ...store.d.chores] });
const scene = app.scene = makeScene(app); app.setMode = (m, cam) => { scene.setMode(m, cam); render(); };

// ---------- which page is showing
const body = $('#sheet'), dock = $('#dock'), scrolls = {}, folds = {}; let shown = '', backing = false, inPlace = null, inPage = null;
const top = app.top = () => st.stack[st.stack.length - 1];
const P = () => placeOf(st.place) || places[0];
const subs = p => (p.subs || []).filter(s => !s.when || s.when(app));
const subOf = p => { const L = subs(p); return L.find(s => s.id === st.sub[p.id]) || L[0]; };
const detail = v => { const d = tables.details[v]; return typeof d === 'function' ? { render: d } : d; };
const viewKey = () => top() ? top().v + ':' + top().a : st.place + '/' + (st.sub[st.place] || '');
const formOpen = () => !!$('form[data-form]:not([data-loose])', body);

// Tell places and House pages when they come and go.
function enter() {
  const p = P(), pg = top() && top().v === 'page' ? pageOf(top().a) : null;
  if (inPage && inPage !== pg) { inPage.onLeave && inPage.onLeave(app); inPage = null; } if (inPlace !== p) { if (inPlace && inPlace.onLeave) inPlace.onLeave(app); inPlace = p; p.onEnter && p.onEnter(app); }
  if (pg && pg !== inPage) { inPage = pg; pg.onEnter && pg.onEnter(app); }
}
function render() {
  flush();
  const key = viewKey(), f = document.activeElement, fk = body.contains(f) && f.dataset.key, caret = fk && f.selectionStart;
  if (shown) scrolls[shown] = body.scrollTop;
  // What is typed but not saved yet survives a redraw of the same page.
  const typed = key === shown ? $$('form[data-form] [name]', body).map(e => [e.closest('form').dataset.form, e.name, e.value, e.checked, e.type]) : [];
  let h; const t = top();
  try { if (t) { const d = detail(t.v).render(t.a, app, t.l) || { title: 'Not here any more', html: '<p class="help">This was removed.</p>' };
    h = `<header class="dh"><button class="tool" data-do="back" data-key="back" aria-label="Back">${icon('back')}</button><h2 tabindex="-1">${esc(d.title)}</h2>${d.tool || ''}</header><div class="pad">${d.html}</div>${d.foot ? `<div class="foot">${d.foot}</div>` : ''}`; }
  else { const p = P(), L = subs(p), cur = subOf(p);
    h = (L.length > 1 ? `<div class="subs" role="tablist" aria-label="${esc(p.n)}">${L.map(s => `<button role="tab" aria-selected="${s === cur}" tabindex="${s === cur ? 0 : -1}" data-do="sub:${s.id}" data-key="sub:${s.id}">${esc(typeof s.n === 'function' ? s.n(app) : s.n)}</button>`).join('')}</div>` : '') + `<div class="pad${L.length > 1 ? '' : ' solo'}">${cur ? cur.render(app) : p.render(app)}</div>`; }
  // One bad record must not lock someone out of everything else, least of all out of saving a backup.
  } catch (e) { console.error(e); h = `<div class="pad solo"><h2>This page could not be shown</h2><p>Something saved here could not be read. The rest of the app still works.</p><div class="acts">${t ? '<button class="btn" data-do="back">Back</button>' : ''}<button class="btn" data-do="open:backup">Save a backup</button></div></div>`; }
  if (!store.ok) h = h.replace(/(<div class="pad[^>]*>)/, '$1<p class="notice" role="alert"><span>This browser is not keeping what you add. <button class="linkish" data-do="open:backup">Save a backup</button> before you leave.</span></p>');
  body.innerHTML = h; $$('details[data-keep]', body).forEach(d => { const o = folds[key + '|' + d.dataset.keep]; if (o !== undefined) d.open = o; });
  for (const [form, name, value, checked, type] of typed) { const L = $$(`form[data-form="${form}"] [name="${CSS.escape(name)}"]`, body); for (const e of L) { if (type === 'checkbox' || type === 'radio') { if (e.value === value) e.checked = checked; } else if (type !== 'file') e.value = value; } }
  const pk = $('#pvkey', body); if (pk) pk.innerHTML = PV_KEY; hydrate(body);
  if (fk) { const n = $$('[data-key]', body).find(e => e.dataset.key === fk); if (n) { n.focus({ preventScroll: true }); try { if (caret != null) n.setSelectionRange(caret, caret); } catch (e) { /* not a text field */ } } }
  body.scrollTop = scrolls[key] && (key === shown || backing) ? scrolls[key] : 0; shown = key;
  tabs(); here(lastPose); chrome(); pins();
}
// Photos and files kept in this browser: <img data-img="key">, <a data-file="key">
function hydrate(root) { $$('[data-img],[data-file]', root).forEach(async e => { const u = await fileURL(e.dataset.img || e.dataset.file); if (!u) { e.classList.add('lost'); return; } if (e.dataset.img) { if (u.pdf) e.replaceWith(Object.assign(document.createElement('span'), { className: 'pdf', textContent: u.n })); else e.src = u.url; } else { e.href = u.url; e.target = '_blank'; e.rel = 'noopener'; } }); }
app.hydrate = hydrate;
let tabSig = '';
function tabs() {
  const sig = places.map(p => p.id).join(); if (sig !== tabSig) { tabSig = sig; $('#tabs').innerHTML = places.map(p => `<button role="tab" aria-controls="sheet" data-tab="${p.id}" data-do="tab:${p.id}">${icon(p.icon)}<span>${esc(p.n)}</span><b class="badge" hidden></b></button>`).join(''); }
  $$('#tabs button').forEach(b => { const on = b.dataset.tab === st.place && !['search', 'menu'].includes((top() || {}).v); b.setAttribute('aria-selected', on); b.tabIndex = b.dataset.tab === st.place ? 0 : -1;
    const p = placeOf(b.dataset.tab), n = p.badge ? p.badge(app) : 0, g = $('.badge', b); g.hidden = !n; g.textContent = n || ''; b.setAttribute('aria-label', p.n + (n ? `, ${n} ${p.badgeWord || 'waiting'}` : '')); });
}
function chrome() {
  $('#modes').innerHTML || ($('#modes').innerHTML = MODES.map(m => `<button data-do="mode:${m[0]}" data-m="${m[0]}">${m[1]}</button>`).join(''));
  $$('#modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === st.mode));
  const r = st.mode === 'walk' && st.room, z = r && roomOf(r); $('#whereline').textContent = z ? `${z.n}, ${sizeText(z.id)}` : r ? roomName(r) : MODES.find(m => m[0] === st.mode)[1];
  const L = st.sun ? 'day' : st.light.preset, nx = { day: 'gold', gold: 'night', night: 'day', overcast: 'day' }[L]; $('#lightbtn').innerHTML = icon(L); $('#lightbtn').setAttribute('aria-label', `Light: ${LIGHTS[L]}. Switch to ${LIGHTS[nx]}.`); $('#lightbtn').dataset.next = nx;
  const down = st.sun && st.sunInfo && st.sunInfo.el < -2, dark = st.theme === 'dark' || (st.theme === 'auto' && (matchMedia('(prefers-color-scheme: dark)').matches || (!st.sun && st.light.preset === 'night') || down));
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'; $('meta[name=theme-color]').content = dark ? '#1c2328' : '#f8f8f6';
}
app.chrome = chrome;

// ---------- pins. The page on top decides; otherwise the place.
let pinSig = '';
function pins() {
  const t = top(), pg = t && t.v === 'page' ? pageOf(t.a) : null, d = t && !pg ? detail(t.v) : null, src = pg || d || (() => { const p = P(), s = subOf(p); return s && s.pins ? s : p; })();
  let L = src.pins ? src.pins(app, t && t.a) || [] : []; L = L.map(p => p.at ? p : { ...p, at: scene.spot(p.comp) }).filter(p => p.at);
  const sig = L.map(p => [p.id, p.label, p.tone, p.at.map(Math.round)].join('/')).join(); if (sig === pinSig) return; pinSig = sig;
  app.eng('setPins', L, p => { const id = typeof p === 'string' ? p : p && p.id; if (id && src.onPin) src.onPin(id, app); });
}
app.pins = pins;

// ---------- moving between pages
function open(v, a, l) {
  if (!tables.details[v]) return console.warn('No page called ' + v); const t = top(); if (t && t.v === v && t.a === a) { t.l = l; return render(); }
  if (t && (t.v === v && ['comp', 'emg', 'issue'].includes(v) || t.v === 'menu')) st.stack.pop();
  st.stack.push({ v, a, l }); guard(); enter(); const d = detail(v); if (d.look) d.look(a, app); render(); sheet.open(d.full && phone() ? 'full' : undefined); const h = $('.dh h2'); if (h && !d.focus) h.focus({ preventScroll: true });
}
function back() {
  const was = st.stack.pop(); if (!was) return; const d = detail(was.v); if (d && d.onClose) d.onClose(app, was.a); if (d && d.look) scene.pick(null);
  const t = top(), n = t && detail(t.v); if (n && n.look) n.look(t.a, app); else scene.giveBack();
  enter(); backing = true; render(); backing = false; const h = $('.dh h2'); if (h) h.focus({ preventScroll: true });
}
function clearStack() { while (st.stack.length) { const w = st.stack.pop(), d = detail(w.v); if (d && d.onClose) d.onClose(app, w.a); } scene.pick(null); scene.giveBack(); }
app.clearStack = clearStack;
function go(id, sub) { clearStack(); st.place = id; if (sub !== undefined) st.sub[id] = sub; enter(); render(); sheet.open(); }
// The phone's own Back button (and the swipe) goes back a page here before it leaves the app.
const guard = () => { try { if (!history.state || !history.state.kc) history.pushState({ kc: 1 }, ''); } catch (e) { /* file: pages */ } };
addEventListener('popstate', () => { if ($('#photo').open) { $('#photo').close(); return guard(); } if (top()) { back(); if (top()) guard(); } else if (st.place !== 'home' && !location.hash) go('home'); });

// ---------- messages
let toastT; function toast(m, o = {}) { if (!store.ok && /^(Saved|Quote saved|Added|Kept|Noted|Booked|Marked|Renamed|Job made)/.test(m)) return broken(); const t = $('#toast'), ms = typeof o === 'number' ? o : o.ms || (o.undo ? 7000 : 3200); t.innerHTML = `<span>${esc(m)}</span>` + (o.undo ? `<button data-do="undo">${esc(o.label || 'Undo')}</button>` : ''); app.undo = o.undo || null; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => { t.classList.remove('on'); app.undo = null; }, ms); }
const tips = {}; function tip(k, m) { if (!tips[k]) { tips[k] = 1; toast(m, 5000); } }
function saved() { if (!store.save()) broken(); }
const broken = () => toast('This browser is not saving. Save a backup from the menu before you leave.', 6000);
store.on(() => { if (!store.ok) broken(); });
// Everything saved was replaced: a backup was opened, something was undone, or another tab saved. Show the new version, but never pull a form out from under someone.
store.onSwap(() => { const f = store.d.finishes; if (JSON.stringify(f) !== JSON.stringify(st.finishes) && !location.hash) { st.finishes = { ...f }; if (app.E) scene.setFinishes(); } if (shown && !formOpen()) render(); });
// Do something that can be taken back for a few seconds. Used instead of "are you sure".
function undoable(text, fn) { const d = structuredClone(store.d); fn(); toast(text, { undo: () => { store.replace(d); render(); toast('Undone'); } }); }

// ---------- one tap in the house, for placing things
function tapHouse({ prompt }) {
  if (!app.E) return Promise.resolve(null); if (st.mode === 'walk') scene.setMode('doll', false); const was = sheet.snap; if (phone()) sheet.set('peek');
  $('#askbar').innerHTML = `<span>${esc(prompt)}</span><button class="btn" data-do="tapcancel">Cancel</button>`; $('#askbar').hidden = false; pins();
  return new Promise(r => { app.tapping = v => { app.tapping = null; $('#askbar').hidden = true; if (phone()) sheet.set(was === 'peek' ? 'half' : was); scene.pick(null); r(v); }; });
}
function setFurn(b) { st.furn = !!b; app.eng('setFurniture', st.furn); }

// ---------- things you can do from anywhere
register({
  actions: {
    tab(t) { $('#toast').classList.remove('on'); const again = st.place === t && !top(); clearStack(); st.place = t; if (again && phone() && sheet.snap !== 'peek') sheet.set('peek'); else sheet.open(); enter(); render(); },
    sub(s) { clearStack(); st.sub[st.place] = s; enter(); const p = P(); if (p.onSub) p.onSub(app, s); render(); },
    back, undo() { const f = app.undo; $('#toast').classList.remove('on'); app.undo = null; if (f) f(); }, tapcancel() { if (app.tapping) app.tapping(null); },
    page: id => open('page', id), goto(a) { const [p, s] = a.split('/'); go(p, s); },
    where() { open('page', 'rooms'); }, mode(m) { $('#toast').classList.remove('on'); scene.keep(); if (phone() && !top() && st.place !== 'furnish' && sheet.snap === 'full') sheet.set('half'); scene.setMode(m); render(); },
    light(p) { st.light = { preset: p, lamps: { day: .5, gold: .35, night: 1, overcast: .2 }[p] }; scene.setLight(); render(); },
    cyclelight() { tables.actions.light($('#lightbtn').dataset.next); toast(LIGHTS[st.light.preset], 1400); },
    photo(f) { const p = Object.values({ ...H.photosRoom, a: Object.values(H.photosComp).flat() }).flat().find(x => x.f === f); bigPhoto('../' + f, p ? p.cap + '. ' + p.when.replace(/^Your video/, 'Video') : ''); },
    closephoto() { $('#photo').close(); },
    picked() { const p = app.pick; unpick(); tables.actions.fromScene(p, app); }, fromScene(p) { open('comp', p.comp, p); },
    edge() { const s = dock.classList.toggle('shut'); document.body.classList.toggle('panel-off', s); $('#edge').setAttribute('aria-label', s ? 'Show panel' : 'Hide panel'); sheet.set(sheet.snap); }
  },
  details: { page: { render: id => { const p = pageOf(id); return p && { title: p.n, html: p.render(app) }; } } }
});
const bigPhoto = (src, cap) => { const d = $('#photo'); $('img', d).src = src; $('img', d).alt = cap; $('p', d).textContent = cap; d.showModal(); };
const unpick = () => { $('#pick').hidden = true; };

// ---------- events. data-do="name:arg" on anything you can press, data-in on inputs, data-form on forms.
register({ actions: Offline.actions }); Offline.start(app);
const { actions, inputs, changes, forms } = tables;
document.addEventListener('click', e => { const b = e.target.closest('[data-do]'); if (!b) return; const i = b.dataset.do.indexOf(':'), n = i < 0 ? b.dataset.do : b.dataset.do.slice(0, i), a = i < 0 ? undefined : b.dataset.do.slice(i + 1); if (b.type === 'button' || b.closest('form')) e.preventDefault(); if (actions[n]) actions[n](a, app, b); else console.warn('No action called ' + n); });
document.addEventListener('input', e => { const n = e.target.dataset && e.target.dataset.in; if (n && inputs[n]) inputs[n](e.target.value, app, e.target); });
document.addEventListener('change', e => { const n = e.target.dataset && e.target.dataset.in; if (n && changes[n]) changes[n](e.target.type === 'file' ? [...e.target.files] : e.target.value, app, e.target); });
body.addEventListener('toggle', e => { const d = e.target; if (d.dataset && d.dataset.keep && d.isConnected) folds[viewKey() + '|' + d.dataset.keep] = d.open; }, true);
document.addEventListener('submit', e => { const f = e.target.closest('[data-form]'); if (!f) return; e.preventDefault(); if (forms[f.dataset.form]) forms[f.dataset.form](new FormData(f), app, f); });
// Files people attached. A photo opens over the page, which also works from a Home Screen icon; a PDF opens in its own tab.
body.addEventListener('click', e => { const a = e.target.closest('a[data-file]'); if (!a) return; if (!/^blob:/.test(a.href)) { e.preventDefault(); toast('That file is not on this device. Open a backup from the phone that has it.', 5000); } else if ($('img', a)) { e.preventDefault(); bigPhoto(a.href, ''); } });
// Typing on a phone needs the room.
body.addEventListener('focusin', e => { if (phone() && e.target.matches('input:not([type=range]):not([type=checkbox]):not([type=radio]):not([type=file]),textarea') && sheet.snap === 'half') { sheet.set('full'); setTimeout(() => e.target.scrollIntoView({ block: 'center' }), 340); } });
document.addEventListener('keydown', e => { const b = e.target.closest && e.target.closest('g[data-do]'); if (b && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); b.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
  const tl = e.target.closest && e.target.closest('[role=tablist],[role=radiogroup]'); if (tl && /^Arrow|Home|End/.test(e.key) && e.target.matches('[role=tab],[role=radio]')) { const L = $$('[role=tab],[role=radio]', tl), i = L.indexOf(e.target), n = e.key === 'Home' ? 0 : e.key === 'End' ? L.length - 1 : (i + (/Right|Down/.test(e.key) ? 1 : -1) + L.length) % L.length; e.preventDefault(); const k = L[n].dataset.key, t = L[n].dataset.tab; L[n].click(); const f = t ? $(`#tabs [data-tab=${t}]`) : $$('[data-key]', body).find(x => x.dataset.key === k); if (f) f.focus(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || $('#photo').open) return; const typing = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName);
  if (e.key === 'Escape') { if (app.tapping) app.tapping(null); else if (top()) back(); else if (phone()) sheet.set('peek'); return; } if (typing) return;
  if (e.key === '/') { e.preventDefault(); actions.search(undefined, app); } else if (e.key === '\\' && !phone()) actions.edge(undefined, app); else if (/^[1-4]$/.test(e.key)) actions.mode(MODES[e.key - 1][0], app); });
$('#photo').addEventListener('click', e => { if (e.target === e.currentTarget) e.currentTarget.close(); });
addEventListener('hashchange', () => { const h = fromHash(app); if (h) { scene.keep(); pinSig = 'x'; enter(); scene.applyAll(h); render(); } });
addEventListener('keydown', e => e.key === 'Tab' && document.body.classList.add('kb'), true); addEventListener('pointerdown', () => document.body.classList.remove('kb'), true);
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', chrome);
addEventListener('visibilitychange', () => { if (!document.hidden && !formOpen()) render(); }); // a new day may have started

// ---------- where you are standing
let lastPose = null;
function here(p) { if (!p) return; const e = p.eye || p.pos || p; const X = e.X ?? (Array.isArray(e) ? e[0] : undefined), Y = e.Y ?? (Array.isArray(e) ? e[1] : undefined); placeHere($('.fplan'), st.mode === 'walk' ? X : null, Y, -(p.yaw || 0) * 180 / Math.PI); }

// ---------- start
$('#searchbtn').innerHTML = icon('search'); $('#menubtn').innerHTML = icon('more'); $('#photo .tool').innerHTML = icon('close'); $('#edge').innerHTML = icon('back'); $('#loadplan').innerHTML = loaderSVG();
const sheet = app.sheet = makeSheet(dock, (s, h) => { if (s !== 'peek') unpick(); const p = phone(), left = !p && !dock.classList.contains('shut') ? dock.offsetWidth : 0, b = p && s !== 'full' ? h : 0, bars = p && s !== 'full' ? 78 + 64 : 0;
  if (app.E && app.E.setInsets) { $('#stage').style.transform = ''; app.eng('setInsets', { left, right: 0, top: p ? 64 : 0, bottom: b + bars }); } else $('#stage').style.transform = left || b ? `translate(${left / 2}px,${-b / 2}px)` : ''; });
const linked = fromHash(app); app.link = () => toHash(app); enter(); render(); sheet.set('half'); document.body.classList.add('up');
let regT; watchRegistry(() => { clearTimeout(regT); regT = setTimeout(() => { if (!formOpen()) render(); }, 0); });
const optional = loadOptional().then(() => { if (!places.some(p => p.id === st.place)) st.place = 'home'; });
const prog = (f, l) => { if (!$('#load')) return; $('#load').style.setProperty('--f', clamp(f || 0, 0, 1)); if (l) $('#loadmsg').textContent = l; };
async function boot() {
  let E; try { const stub = new URLSearchParams(location.search).has('stub'), m = await import(stub ? './stub.js' : '../engine/engine.js'); E = app.E = await m.createEngine($('#cv'), { house: H, base: './assets/', onProgress: prog }); }
  catch (err) { console.error(err); $('#load').remove(); document.body.classList.add('no3d'); const off = await Offline.unreachable(); toast(off ? 'No internet, and the 3D house is not saved on this device. The list, shutoffs, quotes and upkeep still work.' : 'The 3D view could not start in this browser. Everything in the panels still works.', 9000); sheet.open();
    if (off) addEventListener('online', () => toast('You are back online.', { ms: 12000, undo: () => { if (!formOpen()) location.reload(); }, label: 'Load the 3D house' }), { once: true }); return; }
  await optional;
  E.on('select', p => { if (scene.quiet || app.measuring) return; if (app.tapping) { if (p && p.at) p.taken = true; /* answered a question; other listeners leave it alone */ if (p && p.at) app.tapping({ at: p.at, room: p.at[2] > 12 ? null : p.room || app.eng('roomAt', p.at[0], p.at[1]) || null, comp: p.comp && H.C[p.comp] ? p.comp : null }); return; }
    if (!p) return unpick(); if (p.group === 'door' || p.group === 'item' && st.place === 'furnish' || formOpen()) return; const id = p.comp; if (!id || !H.C[id]) { if (p.label) toast(p.label, 1800); return; } st.sel = id;
    if (sheet.snap === 'peek' && phone()) { app.pick = p; $('#pick').innerHTML = `<span><b>${esc(p.label || C(id).n)}</b><small>${esc(life(id).short)}</small></span>${icon('next')}`; $('#pick').hidden = false; } else actions.fromScene(p); });
  E.on('room', p => { const id = typeof p === 'string' ? p : p && (p.id || p.room); if (!id || id === st.room || !raw(id)) return; st.room = id; if (top() && top().v === 'page' && top().a === 'rooms' && st.mode === 'walk') render(); else chrome(); });
  E.on('mode', m => { m = m && m.mode || m; if (scene.quiet || !['orbit', 'walk', 'plan'].includes(m)) return; const mine = st.mode === 'walk' || st.mode === 'plan' ? st.mode : 'orbit'; if (m !== mine) { st.mode = m === 'orbit' ? (st.roof ? 'outside' : 'doll') : m; chrome(); } });
  E.on('camera', p => { lastPose = p && (p.eye || p.pos || p.X != null) ? p : app.eng('pose'); here(lastPose); });
  for (const f of hooks) try { f(app, E); } catch (e) { console.error(e); }
  pinSig = 'x'; app.eng('setQuality', st.quality); scene.applyAll(linked); const t = top(); if (!linked && st.mode === 'outside' && !(t && detail(t.v).look)) { app.eng('goHome'); scene.show(); } if (t && detail(t.v).look && !(linked && linked.pose)) detail(t.v).look(t.a, app); render(); sheet.set(sheet.snap); prog(1);
  $('#load').classList.add('gone'); setTimeout(() => $('#load') && $('#load').remove(), reduced() ? 0 : 700); setTimeout(() => sweep(store.d).catch(() => {}), 15000); setTimeout(() => Offline.keepUsed().catch(() => {}), 6000);
}
boot();
