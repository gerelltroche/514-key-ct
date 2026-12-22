// Boot, state, navigation and every action. Panels only return HTML; actions live here.
import { $, $$, esc, icon, phone, reduced, clamp, ft, clock, isoToday } from './util.js';
import { H, ROOMS, roomOf, roomName, sizeText, roomSize, raw, life, HEAT, pinComp, BROAD, INSIDE, systemOf, PV_KEY } from './facts.js';
import { store, save, exportJSON, importJSON } from './store.js';
import { loaderSVG, placeHere } from './plan.js';
import { makeSheet } from './sheet.js';
import * as Look from './look.js';
import * as Try from './try.js';
import * as Check from './check.js';
import * as Sys from './systems.js';
import * as Own from './own.js';
import * as More from './more.js';

const now = new Date();
const st = { mode: 'outside', tab: 'look', sub: { look: 'rooms', check: 'list', try: 'fit', systems: 'walls', own: 'emergency' }, stack: [], room: null, roof: true, cut: null, furn: true, xray: false, sys: [], heat: false,
  light: { preset: 'day', lamps: .5 }, sun: null, lastSun: { month: now.getMonth() + 1, day: now.getDate(), hour: 17 }, sunInfo: null, finishes: { ...store.d.finishes }, fin: 'floor', finRoom: 'family', fitRoom: 'family', box: null, measures: [], q: '', quality: 'auto', theme: 'auto', sel: null };
const app = { st, store };
const TABS = [['look', 'Look'], ['check', 'Weak spots'], ['try', 'Try'], ['systems', 'Systems'], ['own', 'Owning']];
const SUBS = { look: [['rooms', 'Rooms', Look.rooms], ['light', 'Light', Look.light], ['sun', 'Sun', Look.sun], ['show', 'Show', Look.show]], check: [['list', 'Weak spots', Check.list]],
  try: [['fit', 'Will it fit', Try.fit], ['measure', 'Measure', Try.measure], ['finishes', 'Finishes', Try.finishes]], systems: [['walls', 'In the walls', Sys.walls], ['parts', 'All parts', Sys.parts]],
  own: [['emergency', 'Emergency', Own.emergencies], ['upkeep', 'Upkeep', Own.upkeep], ['history', 'History', Own.history], ['facts', 'Facts', Own.facts]] };
const DETAIL = { room: a => Look.room(app, a), find: a => Check.finding(app, a), comp: (a, l) => Sys.part(app, a, l), emg: a => Own.emergency(app, a), task: a => Own.task(app, a), search: () => More.search(app), menu: () => More.menu(app) };
const MODES = [['outside', 'Outside'], ['doll', 'Dollhouse'], ['plan', 'Floor plan'], ['walk', 'Walk']];
const LIGHTS = { day: 'Day', gold: 'Golden hour', night: 'Night', overcast: 'Overcast' };

// ---------- engine calls never take the page down
let E = null;
function eng(name, ...a) { try { return E && typeof E[name] === 'function' ? E[name](...a) : undefined; } catch (e) { console.warn('engine.' + name, e); } }
// Where a part is, or null. The engine measures parts lazily, so have it measure this one first.
function spot(id) { if (E && E.compMeshes && E.boxOf) try { E.boxOf(E.compMeshes(id)); } catch (e) { /* anchor() will say */ } return eng('anchor', id) || null; }
let quiet = 0; const hush = fn => { quiet++; try { fn(); } finally { setTimeout(() => quiet--, 0); } };
const fly = () => ({ fly: !reduced() });

// ---------- drawing the interface
const body = $('#sheet'), dock = $('#dock'); const scrolls = {};
const top = () => st.stack[st.stack.length - 1];
const viewKey = () => top() ? top().v + ':' + top().a : st.tab + '/' + st.sub[st.tab];
let shown = '';
function render() {
  const key = viewKey(), f = document.activeElement, fk = body.contains(f) && f.dataset.key, caret = fk && f.selectionStart;
  if (shown) scrolls[shown] = body.scrollTop;
  let h;
  if (top()) { const d = DETAIL[top().v](top().a, top().l); h = `<header class="dh"><button class="tool" data-do="back" data-key="back" aria-label="Back">${icon('back')}</button><h2 tabindex="-1">${esc(d.title)}</h2></header><div class="pad">${d.html}</div>`; }
  else { const S = SUBS[st.tab], cur = S.find(s => s[0] === st.sub[st.tab]) || S[0];
    h = (S.length > 1 ? `<div class="subs" role="tablist" aria-label="${esc(TABS.find(t => t[0] === st.tab)[1])}">${S.map(s => `<button role="tab" aria-selected="${s === cur}" tabindex="${s === cur ? 0 : -1}" data-do="sub:${s[0]}" data-key="sub:${s[0]}">${s[1]}</button>`).join('')}</div>` : '') + `<div class="pad${S.length > 1 ? '' : ' solo'}">${cur[2](app)}</div>`; }
  body.innerHTML = h;
  const pk = $('#pvkey'); if (pk) pk.innerHTML = PV_KEY;
  if (fk) { const n = $$('[data-key]', body).find(e => e.dataset.key === fk); if (n) { n.focus({ preventScroll: true }); try { if (caret != null) n.setSelectionRange(caret, caret); } catch (e) { /* not a text field */ } } }
  body.scrollTop = scrolls[key] && (key === shown || app.backing) ? scrolls[key] : 0; shown = key;
  $$('#tabs button').forEach(b => { const on = b.dataset.tab === st.tab && !['search', 'menu'].includes((top() || {}).v); b.setAttribute('aria-selected', on); b.tabIndex = b.dataset.tab === st.tab ? 0 : -1; });
  here(lastPose); chrome(); pins();
}
function chrome() {
  $('#modes').innerHTML || ($('#modes').innerHTML = MODES.map(m => `<button data-do="mode:${m[0]}" data-m="${m[0]}">${m[1]}</button>`).join(''));
  $$('#modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === st.mode));
  const r = st.mode === 'walk' && st.room, z = r && roomOf(r);
  $('#whereline').textContent = z ? `${z.n}, ${sizeText(z.id)}` : r ? roomName(r) : MODES.find(m => m[0] === st.mode)[1];
  const L = st.sun ? 'day' : st.light.preset, nx = { day: 'gold', gold: 'night', night: 'day', overcast: 'day' }[L];
  $('#lightbtn').innerHTML = icon(L); $('#lightbtn').setAttribute('aria-label', `Light: ${LIGHTS[L]}. Switch to ${LIGHTS[nx]}.`); $('#lightbtn').dataset.next = nx;
  const down = st.sun && st.sunInfo && st.sunInfo.el < -2;
  const dark = st.theme === 'dark' || (st.theme === 'auto' && (matchMedia('(prefers-color-scheme: dark)').matches || (!st.sun && st.light.preset === 'night') || down));
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'; $('meta[name=theme-color]').content = dark ? '#1a242b' : '#f6f8f8';
}
let pinSig = '';
function pins() {
  const v = top(), w = v ? v.v : st.tab === 'check' ? 'check' : st.tab === 'own' && st.sub.own === 'emergency' ? 'emgs' : '';
  let L = []; if (w === 'check') L = Check.pins(); else if (w === 'find') L = Check.pins().filter(p => p.id === v.a); else if (w === 'emgs') L = Own.emgPins(); else if (w === 'emg') L = Own.emgPins().filter(p => p.id === v.a);
  L = L.map(p => p.at ? p : { ...p, at: spot(p.comp) }).filter(p => p.at); // a part the model does not have yet gets no pin
  const sig = L.map(p => p.id).join(); if (sig === pinSig) return; pinSig = sig;
  eng('setPins', L, p => { const id = typeof p === 'string' ? p : p && p.id; if (id) id[0] === 'E' ? acts.emg(id) : acts.find(id); });
}
let toastT; function toast(m, ms = 3200) { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), ms); }

// ---------- moving between panels. Opening a finding may change the scene; leaving puts it back.
let before = null;
const sceneNow = () => ({ mode: st.mode, roof: st.roof, cut: st.cut, xray: st.xray, sys: [...st.sys], pose: eng('pose') });
function borrow() { if (!before) before = sceneNow(); }
function giveBack() { if (!before) return; const b = before; before = null; Object.assign(st, { mode: b.mode, roof: b.roof, cut: b.cut, xray: b.xray, sys: b.sys }); if (b.pose) hush(() => eng('setPose', b.pose, reduced() ? 0 : 1.2)); else engMode(); show3d(); }
function open(v, a, l) {
  const t = top(); if (t && t.v === v && t.a === a) return;
  if (t && ((t.v === v && (v === 'find' || v === 'emg' || v === 'comp')) || t.v === 'menu')) st.stack.pop();
  st.stack.push({ v, a, l }); const home = { find: 'check', comp: 'systems', emg: 'own', task: 'own', room: 'look' }[v]; if (home && (st.stack.length === 1 || st.stack[0].v === 'search')) st.tab = home; tools(); render(); sheet.open();
}
function back() { const was = st.stack.pop(); tools(); if (was) hush(() => eng('select', null)); st.sel = null;
  const t = top(); if (!t || !['find', 'emg', 'comp'].includes(t.v)) giveBack(); else if (t.v === 'find') lookAtFinding(t.a);
  app.backing = true; render(); app.backing = false; const h = $('.dh h2'); if (h) h.focus({ preventScroll: true }); }
function clearStack() { if (st.stack.length) { st.stack = []; hush(() => eng('select', null)); st.sel = null; } giveBack(); }
function tools() { const m = st.tab === 'try' && st.sub.try === 'measure' && !top(); if (m !== app.measuring) { app.measuring = m; eng('setMeasure', m); } const f = st.tab === 'try' && st.sub.try === 'fit' && !top(); if (E && f !== app.fitting) { app.fitting = f; dims(f && st.box || '-'); if (f && cur()) putBox(cur()); } }

// ---------- pushing state into the scene
function engMode() { hush(() => eng('setMode', st.mode === 'walk' ? 'walk' : st.mode === 'plan' ? 'plan' : 'orbit')); }
function show3d() { eng('setRoof', st.roof); eng('setCut', st.cut); eng('setXray', st.xray); eng('setSystems', st.xray ? st.sys : []); }
function setMode(m, cam = true) {
  st.mode = m; st.cut = null; st.roof = m === 'outside' || m === 'walk'; engMode(); show3d();
  if (cam) { hush(() => { if (m === 'outside') eng('goHome'); if (m === 'doll') eng('view', 'doll'); if (m === 'walk') { st.room = st.room || 'gallery'; eng('goRoom', st.room, fly()); tip('walk', 'Drag to look around. Tap the floor to move.'); } }); show3d(); }
}
const unpick = () => { $('#pick').hidden = true; };
const tips = {}; function tip(k, m) { if (!tips[k]) { tips[k] = 1; toast(m, 5000); } }
function orbitFor(inside) { if (st.mode === 'walk' || st.mode === 'plan') { st.mode = inside ? 'doll' : 'outside'; engMode(); } st.mode = inside ? 'doll' : 'outside'; st.roof = !inside; st.cut = null; }
function lookAtComp(id) { borrow(); const s = systemOf(id), inside = INSIDE.has(id); orbitFor(inside); st.xray = !!(s && s.layer && inside); st.sys = st.xray ? sysLayers([s.layer]) : []; show3d();
  if (BROAD.has(id) || !spot(id)) { if (s) eng('view', s.view); } else eng('fitComponent', id); show3d(); hush(() => eng('select', id)); st.sel = id; }
const sysLayers = L => L.flatMap(x => x === 'plumb' ? ['plumb', 'drain'] : [x]);
function lookAtFinding(id) { const f = H.findings.find(x => x.id === id), c = pinComp[id]; borrow(); const inside = !!c && INSIDE.has(c);
  orbitFor(inside); st.sys = sysLayers(f.layers); st.xray = f.layers.length > 0; show3d();
  if (!c || BROAD.has(c) || !spot(c)) eng('view', f.view); else eng('fitComponent', c); show3d(); hush(() => eng('select', c || null)); st.sel = c; }
function lookAtEmergency(id) { const e = H.emergency.find(x => x.id === id); borrow(); const inside = eng('roomAt', e.at[0], e.at[1]) || INSIDE.has(e.c); orbitFor(!!inside); st.xray = false; st.sys = []; show3d(); eng('focusPoint', e.at, 5); show3d(); hush(() => eng('select', e.conf === 'find' ? null : e.c)); st.sel = e.c; }
function setLight() { eng('setSunStudy', null); st.sun = null; st.sunInfo = null; eng('setLight', { ...st.light }); }
function setSun() { eng('setLight', { ...st.light }); st.sunInfo = eng('setSunStudy', { ...st.sun }) || null; st.lastSun = { ...st.sun }; }
function setFinish(k, id) { if (!id || id === 'asis') delete st.finishes[k]; else st.finishes[k] = id; eng('setFinish', k, Try.optOf(k, st.finishes[k]) || null); store.d.finishes = { ...st.finishes }; save(); }
function heat() { if (!st.heat) return eng('setStatus', null); const m = {}; Object.keys(H.C).forEach(id => m[id] = HEAT[life(id).s]); eng('setStatus', m); }
const PLURAL = { cab: 'kitchen', counter: 'kitchen' };
function showFinish() { const s = st.fin; if (s === 'roof' || s === 'exterior') { if (st.mode !== 'outside') setMode('outside', false); eng('view', s === 'roof' ? 'roof' : 'front'); show3d(); } else { const r = PLURAL[s] || (st.finRoom === 'all' ? st.room || 'family' : st.finRoom); acts.stand(r); } }

// ---------- boxes for "will it fit"
const RUG = .2, boxes = () => store.d.boxes, cur = () => boxes().find(b => b.id === st.box);
const COL = ['#4f7d95', '#8f7a4f', '#6f8a67', '#94697a'];
function dims(id) { if (!E || !('activeBox' in E) || E.activeBox === id) return; const old = boxes().find(b => b.id === E.activeBox); E.activeBox = id; if (old) putBox(old); }
function putBox(b) { hush(() => eng('placeBox', { id: b.id, name: b.name, w: b.w, d: b.d, h: Math.max(RUG / 4, b.h), color: COL[Math.max(0, boxes().indexOf(b)) % COL.length], X: b.X, Y: b.Y, rot: b.rot })); }
function addBox(name, w, d, h) { const r = raw(st.fitRoom), b = { id: 'b' + Date.now().toString(36), name, w: w / 12, d: d / 12, h: h / 12, X: (r[2] + r[3]) / 2, Y: (r[4] + r[5]) / 2, rot: 0, on: true, room: st.fitRoom };
  boxes().push(b); st.box = b.id; if (st.furn) { st.furn = false; eng('setFurniture', false); toast('Staged furniture hidden to make room'); } dims(b.id); viewRoom(st.fitRoom); putBox(b); save(); render(); body.scrollTop = 0; }
function viewRoom(id) { const r = raw(id), z = roomSize(id); if (st.mode === 'walk' || st.mode === 'outside') setMode('doll', false); eng('focusPoint', [(r[2] + r[3]) / 2, (r[4] + r[5]) / 2, 1], Math.max(z.w, z.d) * .6); if (st.mode === 'doll') st.roof = false; show3d(); }
function onPlace(p) { const b = p && boxes().find(x => x.id === p.id); if (!b) return; for (const k of ['X', 'Y', 'rot']) if (Number.isFinite(p[k])) b[k] = p[k]; b.room = p.room || b.room; b.clear = p.clear; b.hit = p.hit; const swap = st.box !== b.id; st.box = b.id;
  clearTimeout(onPlace.t); onPlace.t = setTimeout(save, 300); if (st.tab === 'try' && st.sub.try === 'fit' && !top()) { const c = $('#clear'); if (c && !swap) c.innerHTML = Try.clearance(b); else render(); } }

// ---------- share link
const r3 = v => Array.isArray(v) ? v.map(r3) : typeof v === 'number' ? +v.toFixed(3) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, r3(x)])) : v;
function toHash() { const p = new URLSearchParams(); p.set('v', st.mode); const pose = eng('pose'); if (pose) p.set('p', JSON.stringify(r3(pose))); if (st.room) p.set('r', st.room);
  p.set('l', st.light.preset + ',' + st.light.lamps); if (st.sun) p.set('s', [st.sun.month, st.sun.day, st.sun.hour].join()); p.set('o', [+st.roof, +st.furn, +st.xray, st.cut ?? ''].join()); if (st.sys.length) p.set('y', st.sys.join());
  const f = Object.entries(st.finishes); if (f.length) p.set('f', f.map(x => x.join('~')).join()); const t = [...st.stack].reverse().find(x => x.v !== 'search' && x.v !== 'menu'); if (t) p.set('i', t.v + ':' + t.a); else p.set('t', st.tab + ':' + st.sub[st.tab]); return p.toString(); }
function fromHash() { if (location.hash.length < 3) return false; try { const p = new URLSearchParams(location.hash.slice(1)), g = k => p.get(k) || '';
  if (MODES.some(m => m[0] === g('v'))) st.mode = g('v'); if (raw(g('r'))) st.room = g('r');
  const l = g('l').split(','); if (LIGHTS[l[0]]) st.light = { preset: l[0], lamps: clamp(+l[1] || 0, 0, 1) };
  const s = g('s').split(',').map(Number); st.sun = s.length === 3 && s[0] >= 1 && s[0] <= 12 && s[1] >= 1 && s[1] <= 31 && s[2] >= 0 && s[2] < 24 ? { month: s[0], day: s[1], hour: s[2] } : null;
  if (p.has('o')) { const o = g('o').split(','); st.roof = o[0] === '1'; st.furn = o[1] !== '0'; st.xray = o[2] === '1'; st.cut = o[3] ? clamp(+o[3] || 14, 1, 14) : null; }
  st.sys = g('y').split(',').filter(k => Sys.LAYERS.some(x => x[0] === k)); st.finishes = {}; g('f').split(',').forEach(x => { const [k, id] = x.split('~'); if (k && Object.hasOwn(H.swaps, k.split(':')[0]) && (!k.includes(':') || raw(k.split(':')[1])) && Try.optOf(k, id)) st.finishes[k] = id; });
  const [tb, su] = g('t').split(':'); if (Object.hasOwn(SUBS, tb)) { st.tab = tb; if (SUBS[tb].some(x => x[0] === su)) st.sub[tb] = su; }
  const [v, a] = g('i').split(':'); const ok = { find: H.findings.some(f => f.id === a), comp: Object.hasOwn(H.C, a || ''), emg: H.emergency.some(e => e.id === a), task: H.tasks.some(t => t.id === a), room: !!roomOf(a) }; st.stack = ok[v] === true ? [{ v, a }] : [];
  if (st.stack.length) { st.tab = { find: 'check', comp: 'systems', emg: 'own', task: 'own', room: 'look' }[v]; } 
  let pose = null; try { pose = JSON.parse(g('p')); } catch (e) { /* no camera in the link */ } return { pose }; } catch (e) { return false; } }
function applyAll(h) { engMode(); show3d(); eng('setFurniture', st.furn); st.sun ? setSun() : setLight(); for (const k of appliedFin) if (!st.finishes[k]) eng('setFinish', k, null); appliedFin = Object.keys(st.finishes); appliedFin.forEach(k => eng('setFinish', k, Try.optOf(k, st.finishes[k])));
  boxes().forEach(putBox); const t = top(); if (t && H.C[t.v === 'find' ? pinComp[t.a] : t.a]) hush(() => eng('select', t.v === 'find' ? pinComp[t.a] : t.a));
  if (h && h.pose && typeof h.pose === 'object') hush(() => eng('setPose', h.pose)); else if (h && st.mode === 'walk') eng('goRoom', st.room || 'gallery', { fly: false }); show3d(); }
let appliedFin = [];
function saveFile(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }

// ---------- actions (data-do="name:argument")
const acts = {
  tab(t) { $('#toast').classList.remove('on'); const same = st.tab === t && !top(); clearStack(); st.tab = t; if (same && phone() && sheet.snap !== 'peek') sheet.set('peek'); else sheet.open(); tools(); render(); },
  sub(s) { clearStack(); st.sub[st.tab] = s; tools(); render(); if (s === 'finishes' && st.tab === 'try') { if (st.mode === 'walk' && roomOf(st.room)) st.finRoom = roomOf(st.room).id; render(); } if (s === 'fit' && st.mode === 'walk' && roomOf(st.room)) { st.fitRoom = roomOf(st.room).id; render(); } },
  back, where() { clearStack(); st.tab = 'look'; st.sub.look = 'rooms'; tools(); render(); sheet.open(); },
  mode(m) { $('#toast').classList.remove('on'); before = null; if (phone() && !top() && (st.tab === 'look' || st.tab === 'check')) sheet.set('peek'); setMode(m); render(); },
  stand(id) { before = null; st.room = id; if (st.mode !== 'walk') { st.mode = 'walk'; st.roof = true; st.cut = null; engMode(); show3d(); } eng('goRoom', id, fly()); chrome(); tip('walk', 'Drag to look around. Tap the floor to move.'); },
  room(id) { if (top() && top().v === 'search') st.stack = []; if (st.mode === 'plan') { st.room = id; viewRoom(id); } else acts.stand(id); if (!top()) { st.tab = 'look'; st.sub.look = 'rooms'; } tools(); render(); if (sheet.snap === 'full') sheet.set('half'); },
  roominfo(id) { open('room', id); },
  fitroom(id) { clearStack(); st.fitRoom = id; st.tab = 'try'; st.sub.try = 'fit'; viewRoom(id); tools(); render(); },
  finroom(id) { clearStack(); st.finRoom = id; st.fin = 'floor'; st.tab = 'try'; st.sub.try = 'finishes'; tools(); render(); showFinish(); },
  light(p) { st.light = { preset: p, lamps: { day: .5, gold: .35, night: 1, overcast: .2 }[p] }; setLight(); render(); },
  cyclelight() { acts.light($('#lightbtn').dataset.next); toast(LIGHTS[st.light.preset], 1400); },
  sunon() { if (st.sun) setLight(); else { st.sun = { ...st.lastSun }; setSun(); } render(); },
  sunat(k) { const [month, day, hour] = k.split(',').map(Number); st.sun = { month, day, hour }; setSun(); render(); },
  furn() { st.furn = !st.furn; eng('setFurniture', st.furn); render(); },
  roof() { st.roof = !st.roof; if (st.mode === 'outside' && !st.roof) st.mode = 'doll'; else if (st.mode === 'doll' && st.roof) st.mode = 'outside'; show3d(); render(); },
  view(v) { if (st.mode !== 'outside') setMode('outside', false); eng('view', v); st.roof = true; show3d(); render(); },
  photo(f) { const p = Object.values({ ...H.photosRoom, a: Object.values(H.photosComp).flat() }).flat().find(x => x.f === f), d = $('#photo'); $('img', d).src = '../' + f; $('img', d).alt = p ? p.cap : ''; $('p', d).textContent = p ? p.cap + '. ' + p.when.replace(/^Your video/, 'Video') : ''; d.showModal(); },
  closephoto() { $('#photo').close(); },
  find(id) { open('find', id); lookAtFinding(id); render(); }, findto(id) { acts.find(id); body.scrollTop = 0; },
  comp(id) { open('comp', id); lookAtComp(id); render(); }, emg(id) { open('emg', id); lookAtEmergency(id); render(); },
  chk(s) { const id = top().a, c = store.d.checks[id] || { note: '' }; store.d.checks[id] = { ...c, s }; saved(); render(); },
  boxadd(i) { const p = Try.PRESETS[i]; addBox(p[0], p[1], p[2], p[3]); }, boxpick(id) { st.box = id; dims(id); const b = cur(); putBox(b); viewRoom((roomOf(b.room) || { id: st.fitRoom }).id); render(); body.scrollTop = 0; },
  boxdel(id) { store.d.boxes = boxes().filter(b => b.id !== id); eng('removeBox', id); if (st.box === id) st.box = null; save(); render(); },
  boxrot(d) { const b = cur(); b.rot = (((b.rot || 0) + +d) % 360 + 360) % 360; putBox(b); save(); }, boxmove(k) { const b = cur(); b[k === 'n' || k === 's' ? 'X' : 'Y'] += k === 'n' || k === 'w' ? .5 : -.5; putBox(b); save(); },
  measdel(i) { eng('removeMeasure', +i); }, finslot(s) { const [k, r] = s.split('~'); clearStack(); st.fin = k; if (r) st.finRoom = r; st.tab = 'try'; st.sub.try = 'finishes'; tools(); render(); sheet.open(); }, picked() { const p = app.pick; unpick(); acts.fromScene(p); }, fromScene(p) { open('comp', p.comp, p); if (top().l !== p) { top().l = p; render(); } },
  measclear() { st.measures = []; eng('setMeasure', false); eng('setMeasure', true); render(); },
  finset(id) { setFinish(Try.finKey(st), id); appliedFin = Object.keys(st.finishes); render(); }, finundo(k) { setFinish(k.replace('~', ':'), null); render(); }, finreset() { Object.keys(st.finishes).forEach(k => setFinish(k, null)); render(); },
  fingo(k) { const [s, r] = k.split('~'); st.fin = s; if (r) st.finRoom = r; else if (s === 'walls') st.finRoom = 'all'; render(); showFinish(); },
  xray() { st.xray = !st.xray; if (st.xray && !st.sys.length) st.sys = ['plumb', 'drain', 'elec', 'hvac']; before = null; if (st.xray && st.mode === 'outside') { st.mode = 'doll'; st.roof = false; } show3d(); render(); },
  layer(k) { st.sys = st.sys.includes(k) ? st.sys.filter(x => x !== k) : [...st.sys, k]; before = null; if (st.sys.length && !st.xray) { st.xray = true; if (st.mode === 'outside') { st.mode = 'doll'; st.roof = false; } } show3d(); render(); }, layersoff() { st.sys = []; st.xray = false; show3d(); render(); },
  heat() { st.heat = !st.heat; heat(); render(); },
  month(m) { st.month = +m; render(); }, task(id) { open('task', id); },
  taskdone(id) { logDone(id, isoToday()); toast('Saved: done today'); render(); }, undone(a) { const [id, d] = a.split(','); store.d.tasks[id] = (store.d.tasks[id] || []).filter(x => x !== d); saved(); render(); },
  eventstep(d) { st.event = clamp((st.event ?? Own.EVENTS.length - 2) + +d, 0, Own.EVENTS.length - 1); render(); },
  factsgo() { clearStack(); st.tab = 'own'; st.sub.own = 'facts'; render(); },
  search() { if (top() && top().v === 'search') return back(); open('search'); if (phone()) sheet.set('full'); const q = $('.q'); if (q) q.focus(); }, menu() { top() && top().v === 'menu' ? back() : open('menu'); },
  async share() { const url = location.href.split('#')[0] + '#' + toHash(); try { history.replaceState(null, '', url); } catch (e) { /* file: pages */ } try { await navigator.clipboard.writeText(url); toast('Link copied'); } catch (e) { toast('The link is in the address bar. Copy it from there.'); } },
  async snap() { try { const b = await E.snapshot({ w: 1920, h: phone() ? 2560 : 1080 }); saveFile(b, '514-key-ct.png'); toast('Picture saved'); } catch (e) { toast('The picture could not be made. Try again once the house has loaded.'); } },
  export() { saveFile(new Blob([exportJSON()], { type: 'application/json' }), '514-key-ct-notes.json'); toast('Notes exported'); }, import() { $('#importfile').click(); },
  quality(q) { st.quality = q; eng('setQuality', q); render(); }, theme(t) { st.theme = t; render(); },
  edge() { const s = dock.classList.toggle('shut'); document.body.classList.toggle('panel-off', s); $('#edge').setAttribute('aria-label', s ? 'Show panel' : 'Hide panel'); sheet.set(sheet.snap); }
};
const saved = () => { if (!save()) toast('This browser is not saving. Export your notes from the menu before you leave.', 5000); };
function logDone(id, d) { const l = store.d.tasks[id] = store.d.tasks[id] || []; if (!l.includes(d)) l.push(d); l.sort(); saved(); }

// ---------- inputs
const ins = {
  lamps(v) { st.light.lamps = v / 100; eng('setLight', { ...st.light }); if (st.sun) setSun(); }, cut(v) { st.cut = +v >= 14 ? null : +v; if (st.mode === 'walk') setMode('doll'); if (st.cut != null && st.mode === 'outside') st.mode = 'doll'; eng('setCut', +v >= 14 ? null : +v); st.cut = +v >= 14 ? null : +v; $('#cutout').textContent = st.cut == null ? 'Off' : ft(st.cut); chrome(); },
  sunhour(v, e) { st.sun.hour = +v; sunLive(e); }, sunday(v, e) { Object.assign(st.sun, Look.fromDoy(+v)); sunLive(e); },
  event(v) { st.event = Own.nearest(+v); $('#event').innerHTML = Own.eventBody(st.event); $$('.era>b').forEach((b, i) => b.classList.toggle('on', i === st.event)); },
  q(v) { st.q = v; $('#results').innerHTML = More.results(v); },
  chknote(v) { const id = top().a, c = store.d.checks[id] || { s: 'open' }; store.d.checks[id] = { ...c, note: v }; later(); }, found(v) { store.d.found[top().a] = v; later(); }, fact(v, e) { store.d.facts[e.dataset.fact] = v; later(); }
};
let lt; const later = () => { clearTimeout(lt); lt = setTimeout(saved, 350); };
function sunLive(e) { setSun(); $('#sunread').innerHTML = Look.sunRead(app); $('#sundate').textContent = Look.dayText(st.sun); const i = st.sunInfo; if (i && i.sunrise != null) $('#sunends').innerHTML = `<span>Sunrise ${clock(i.sunrise)}</span><span>Sunset ${clock(i.sunset)}</span>`; $('.sunbar').style.cssText = Look.sunTrack(app); e.setAttribute('aria-valuetext', e.dataset.in === 'sunhour' ? clock(st.sun.hour) : Look.dayText(st.sun)); chrome(); }
const picks = { fitroom(v) { st.fitRoom = v; viewRoom(v); render(); }, finroom(v) { st.finRoom = v; render(); showFinish(); }, finslot(v) { st.fin = v; if (v === 'floor' && st.finRoom === 'all') st.finRoom = 'family'; render(); showFinish(); } };

document.addEventListener('click', e => { const b = e.target.closest('[data-do]'); if (!b) return; const i = b.dataset.do.indexOf(':'), n = i < 0 ? b.dataset.do : b.dataset.do.slice(0, i), a = i < 0 ? undefined : b.dataset.do.slice(i + 1); if (acts[n]) acts[n](a); });
document.addEventListener('input', e => { const n = e.target.dataset && e.target.dataset.in; if (ins[n]) ins[n](e.target.value, e.target); });
document.addEventListener('change', e => { const n = e.target.dataset && e.target.dataset.in; if (picks[n]) picks[n](e.target.value); if (n === 'lamps') render(); });
document.addEventListener('submit', e => { const f = e.target.closest('[data-form]'); if (!f) return; e.preventDefault(); const d = new FormData(f); if (f.dataset.form === 'box') addBox(String(d.get('name')).trim() || 'Our item', +d.get('w'), +d.get('d'), +d.get('h')); else { logDone(f.dataset.id, d.get('date')); toast('Saved'); render(); } });
document.addEventListener('toggle', e => { if (e.target.dataset && e.target.dataset.sys) { if (e.target.open) st.openSys = e.target.dataset.sys; else if (st.openSys === e.target.dataset.sys) st.openSys = null; } }, true);
document.addEventListener('keydown', e => { const b = e.target.closest && e.target.closest('g[data-do]'); if (b && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); b.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
  const tl = e.target.closest && e.target.closest('[role=tablist],[role=radiogroup]'); if (tl && /^Arrow|Home|End/.test(e.key)) { const L = $$('[role=tab],[role=radio]', tl), i = L.indexOf(e.target), n = e.key === 'Home' ? 0 : e.key === 'End' ? L.length - 1 : (i + (/Right|Down/.test(e.key) ? 1 : -1) + L.length) % L.length; e.preventDefault(); const k = L[n].dataset.key, t = L[n].dataset.tab; L[n].click(); (t ? $(`#tabs [data-tab=${t}]`) : $$('[data-key]', body).find(x => x.dataset.key === k)).focus(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || $('#photo').open) return; const typing = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName);
  if (e.key === 'Escape') { if (top()) back(); else if (phone()) sheet.set('peek'); return; } if (typing) return;
  if (e.key === '/') { e.preventDefault(); acts.search(); } else if (e.key === '\\' && !phone()) acts.edge(); else if ('1234'.includes(e.key)) acts.mode(MODES[e.key - 1][0]); });
// hold to compare
const hold = on => { if (app.held === on) return; app.held = on; Object.entries(st.finishes).forEach(([k, id]) => eng('setFinish', k, on ? null : Try.optOf(k, id))); const c = $('#compare'); if (c) { c.classList.toggle('held', on); c.textContent = on ? 'As it is now' : 'Hold to see it as it is now'; } };
document.addEventListener('pointerdown', e => { if (e.target.id === 'compare') { e.target.setPointerCapture(e.pointerId); hold(true); } }); for (const n of ['pointerup', 'pointercancel', 'blur']) addEventListener(n, () => app.held && hold(false));
document.addEventListener('keydown', e => { if (e.target.id === 'compare' && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); hold(true); } }); document.addEventListener('keyup', () => app.held && hold(false));
document.addEventListener('contextmenu', e => { if (e.target.id === 'compare') e.preventDefault(); });
$('#photo').addEventListener('click', e => { if (e.target === e.currentTarget) e.currentTarget.close(); });
$('#importfile').addEventListener('change', async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const old = boxes().map(b => b.id), ok = importJSON(await f.text()); old.forEach(id => eng('removeBox', id)); st.box = null; st.finishes = { ...store.d.finishes }; applyAll(); render(); toast(ok ? 'Notes imported' : 'Imported, but this browser is not saving them'); } catch (x) { toast('That file is not a notes export from this page.'); } });
addEventListener('hashchange', () => { const h = fromHash(); if (h) { before = null; pinSig = 'x'; applyAll(h); render(); } });
addEventListener('keydown', e => e.key === 'Tab' && document.body.classList.add('kb'), true); addEventListener('pointerdown', () => document.body.classList.remove('kb'), true);
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', chrome);

// ---------- where you are standing
let lastPose = null;
function here(p) { if (!p) return; const e = p.eye || p.pos || p; const X = e.X ?? (Array.isArray(e) ? e[0] : undefined), Y = e.Y ?? (Array.isArray(e) ? e[1] : undefined); placeHere($('.fplan'), st.mode === 'walk' ? X : null, Y, -(p.yaw || 0) * 180 / Math.PI); }

// ---------- start
$('#tabs').innerHTML = TABS.map(t => `<button role="tab" aria-controls="sheet" data-tab="${t[0]}" data-do="tab:${t[0]}">${icon(t[0])}<span>${t[1]}</span></button>`).join('');
$('#searchbtn').innerHTML = icon('search'); $('#menubtn').innerHTML = icon('more'); $('#photo .tool').innerHTML = icon('close'); $('#edge').innerHTML = icon('back');
$('#loadplan').innerHTML = loaderSVG();
const sheet = makeSheet(dock, (s, h) => { if (s !== 'peek') unpick(); const p = phone(), left = !p && !dock.classList.contains('shut') ? dock.offsetWidth : 0, b = p && s !== 'full' ? h : 0, bars = p && s !== 'full' ? 78 + 64 : 0;
  if (E && E.setInsets) { $('#stage').style.transform = ''; eng('setInsets', { left, right: 0, top: p ? 64 : 0, bottom: b + bars }); } else $('#stage').style.transform = left || b ? `translate(${left / 2}px,${-b / 2}px)` : ''; });
app.colors = {};
const linked = fromHash(); render(); sheet.set(!phone() || linked && top() ? 'half' : 'peek');
const prog = (f, l) => { $('#load').style.setProperty('--f', clamp(f || 0, 0, 1)); if (l) $('#loadmsg').textContent = l; };
async function boot() {
  try {
    const stub = new URLSearchParams(location.search).has('stub'), m = await import(stub ? './stub.js' : '../engine/engine.js');
    E = await m.createEngine($('#cv'), { house: H, base: './assets/', onProgress: prog });
  } catch (err) { console.error(err); $('#load').remove(); document.body.classList.add('no3d'); toast('The 3D view could not start in this browser. Everything in the panels still works.', 9000); sheet.open(); return; }
  E.on('select', p => { if (quiet || app.measuring) return; if (!p) return unpick(); if (p.group === 'door') return; const id = p.comp; if (!id || !H.C[id]) { if (p.label) toast(p.label, 1800); return; } st.sel = id;
    if (sheet.snap === 'peek' && phone()) { app.pick = p; $('#pick').innerHTML = `<span><b>${esc(p.label || H.C[id].n)}</b><small>${esc(life(id).short)}</small></span>${icon('next')}`; $('#pick').hidden = false; } else acts.fromScene(p); });
  E.on('room', p => { const id = typeof p === 'string' ? p : p && (p.id || p.room); if (!id || id === st.room || !raw(id)) return; st.room = id; if (st.tab === 'look' && st.sub.look === 'rooms' && !top() && st.mode === 'walk') render(); else chrome(); });
  E.on('mode', m => { m = m && m.mode || m; if (quiet || !['orbit', 'walk', 'plan'].includes(m)) return; const mine = st.mode === 'walk' || st.mode === 'plan' ? st.mode : 'orbit'; if (m !== mine) { st.mode = m === 'orbit' ? (st.roof ? 'outside' : 'doll') : m; chrome(); } });
  E.on('camera', p => { lastPose = p && (p.eye || p.pos || p.X != null) ? p : eng('pose'); here(lastPose); });
  E.on('measure', p => { st.measures = Array.isArray(p) ? p : p && p.list || []; if (st.sub.try === 'measure' && st.tab === 'try') render(); });
  E.on('place', onPlace);
  window.__app = { app, acts, get E() { return E; } };
  pinSig = 'x'; app.measuring = false; tools(); applyAll(linked); if (!linked) { eng('goHome'); show3d(); } render(); sheet.set(sheet.snap); prog(1);
  $('#load').classList.add('gone'); setTimeout(() => $('#load') && $('#load').remove(), 700);
}
boot();
