// Furnish, Arrange: furniture mode. A strip under the header (undo, redo, done), a card for the selected piece, and the page that lists what is in the house and what is in the way.
import { esc, icon, phone, plural } from './util.js';

import * as L from './furnish-logic.js';
import { store } from './store.js';
import { F, st, load, defOf, nameOf, thumb, slotPick, ic, items, room, look, roomAt, sizeOf, saveNow, redraw, above } from './furnish-core.js';
import { owned } from './furnish-shop.js';

const S = { pane: '', step: 6, sel: null, ways: new Map(), v: null }; let app = null, strip = null, bar = null;
const E = () => app && app.E, IT = () => E() && E().items;
const spots = () => L.doorSpots(roomAt(app));

// ---------------------------------------------------------------- checks
/** Doors this one piece makes hard to reach. Looks at the walking grid with and without it. */
function waysOf(iid) {
  const I = IT(), q = I && I.get(iid), k = I && JSON.stringify(I.list()); if (!q || !I.grid || !q.room || !/^(floor|wall)$/.test(q.place)) return []; if (S.wk === k + iid) return S.wv; let out = [];
  try { const f = L.footprint(q, defOf); if (f && f.r.h0 < 6.3 && f.r.h1 > .25) { const was = I.grid(.25, iid), now = was.copy(); now.rect(f.r); out = L.ways(was, now, spots(), q.room); } } catch (e) { console.warn('ways', e); } S.wk = k + iid; return S.wv = out;
}
const nm = i => nameOf(IT().get(i)), df = i => defOf(IT().get(i));
export function judge(iid) { const I = IT(), q = I && I.get(iid); if (!q) return { k: 'ok', t: '' }; const d = defOf(q), s = I.status(iid); if (!s) return { k: 'ok', t: '' }; if (!s.room && !/^(outdoor|plants|kids-pets)$/.test(d.cat) && q.Y > 45) return { k: 'tight', t: 'Outside. Rain and sun will get to it.' }; return L.verdict(s, d, { nameOf: nm, defOf: df, ways: waysOf(iid), clash: i => L.clash({ q, d }, { q: I.get(i), d: df(i) }) }); }
/** Everything worth a look in the whole house: one line per piece, worst first. */
export function problems() {
  const I = IT(); if (!I) return []; const key = JSON.stringify(I.list()); if (S.pk === key) return S.pv; const out = [], pair = new Set();
  for (const q of I.list()) { const v = judge(q.id); if (v.k === 'ok') continue; const s = I.status(q.id), t = (s.touching || [])[0]; if (/^Overlaps/.test(v.t) && t) { const p = [q.id, t].sort().join(); if (pair.has(p)) continue; pair.add(p); } out.push({ iid: q.id, n: nameOf(q), room: L.placeOf(roomAt(app), q, defOf(q)), ...v }); }
  // Two pieces can close a path together that neither closes alone.
  if (I.base && I.grid) try { const was = I.base(.25), now = I.grid(.25), said = new Set(out.map(o => o.t)); for (const r of L.PLACES) for (const w of L.ways(was, now, spots(), r.id)) { const t = L.wayText(w); if (!said.has(t)) { said.add(t); out.push({ iid: null, n: r.n, room: r.id, k: w.width ? 'tight' : 'bad', t }); } } } catch (e) { console.warn('ways', e); }
  S.pk = key; return S.pv = out.sort((a, b) => (b.k === 'bad') - (a.k === 'bad'));
}

// ---------------------------------------------------------------- on and off
export function arrange(a, on) {
  app = a; if (!E() || !E().setArrange) return; if (F.on !== !!on) { F.on = !!on; if (on && a.st.mode === 'outside') { a.scene.setMode('doll', false); a.eng('view', 'doll'); a.chrome(); } a.eng('setArrange', F.on); document.body.classList.toggle('farr', F.on); if (!on) { S.sel = null; S.pane = ''; } } chrome();
}
F.arrange = arrange;
export function start(a) { app = a; strip = document.createElement('div'); strip.id = 'fstrip'; strip.setAttribute('role', 'toolbar'); strip.setAttribute('aria-label', 'Moving furniture'); bar = document.createElement('section'); bar.id = 'fcard'; bar.setAttribute('aria-label', 'Selected piece'); strip.hidden = bar.hidden = true; document.body.append(strip, bar);
  // Keep keyboard and arrow-key radio moves working in the card as in the panel
  bar.addEventListener('keydown', e => { const g = e.target.closest('[role=radiogroup]'); if (g && /^Arrow/.test(e.key)) { const B = [...g.querySelectorAll('[role=radio]')], i = B.indexOf(e.target), n = B[(i + (/Right|Down/.test(e.key) ? 1 : -1) + B.length) % B.length]; e.preventDefault(); e.stopPropagation(); const k = n.dataset.key; n.click(); const m = [...bar.querySelectorAll('[data-key]')].find(x => x.dataset.key === k); if (m) m.focus(); } }); }
/** The strip and the card. Called after every change; cheap. */
export function chrome() {
  if (!strip) return; const I = IT(), on = F.on && !app.tapping, q = on && S.sel && I ? I.get(S.sel) : null; strip.hidden = !on; if (on) { const l = F.preview || store.layouts.current(); const h = `<span><b>Moving furniture</b><small>${esc(l ? l.n : 'Nothing placed yet')}</small></span><button class="tool" data-do="furnish.undo" data-key="fu" aria-label="Undo"${I.canUndo ? '' : ' disabled'}>${ic('undo')}</button><button class="tool" data-do="furnish.redo" data-key="fr" aria-label="Redo"${I.canRedo ? '' : ' disabled'}>${ic('redo')}</button><button class="btn main" data-do="furnish.done" data-key="fd">Done</button>`; put(strip, h); }
  const was = !bar.hidden; bar.hidden = !q; document.body.classList.toggle('fsel', !!q); if (q) put(bar, card(q)); if (was !== !!q || q) insets();
}
function put(el, h) { if (el._h === h) return; el._h = h; const f = document.activeElement, k = el.contains(f) && f.dataset.key, s = el.querySelector('.fswaps'), x = s && s.scrollLeft; el.innerHTML = h; if (x) { const n = el.querySelector('.fswaps'); if (n) n.scrollLeft = x; } if (k) { const n = [...el.querySelectorAll('[data-key]')].find(e => e.dataset.key === k); if (n && !n.disabled) n.focus({ preventScroll: true }); } }
/** Tell the camera how much of the picture the card covers. */
let insT = null; function insets() { clearTimeout(insT); insT = setTimeout(() => { if (!E() || !E().setInsets) return; const p = phone(), d = document.querySelector('#dock'), left = !p && !d.classList.contains('shut') ? d.offsetWidth : 0, sh = p && app.sheet.snap === 'half' ? document.querySelector('#sheet').offsetHeight : 0; const cov = bar.hidden ? (p ? 78 + 64 : 0) + sh : innerHeight - bar.getBoundingClientRect().top; app.eng('setInsets', { left, right: 0, top: p ? 118 : 0, bottom: p ? Math.min(innerHeight * .6, cov) : bar.hidden ? 0 : Math.min(200, cov) }); }, 60); }

// ---------------------------------------------------------------- the card
const act = (k, i, t, o = '') => `<button data-do="furnish.${k}" data-key="c:${k}" ${o}>${ic(i)}<span>${t}</span></button>`;
const tog = (k, i, t) => act('pane:' + k, i, t, `aria-expanded="${S.pane === k}"`);
export const vline = v => `<p class="fv ${v.k}" role="status">${esc(v.t)}</p>`;
function card(q) {
  const d = defOf(q), v = S.v = S.live || judge(q.id), wall = q.place === 'wall';
  return `<header><div><b>${esc(nameOf(q))}</b>${vline(v)}</div><button class="tool" data-do="furnish.unselect" data-key="c:x" aria-label="Close, keep it here">${icon('close')}</button></header>
    <div class="fbtns">${wall ? '' : act('turn:90', 'turn', 'Turn')}${tog('move', 'move', 'Nudge')}${(d.slots || []).length ? tog('color', 'color', 'Color') : ''}${act('copy', 'copy', 'Copy')}${q.box ? '' : tog('swap', 'swap', 'Swap')}${tog('size', 'ruler', 'Details')}${act('remove', 'bin', 'Remove')}</div>${S.pane ? `<div class="fpane">${PANES[S.pane](q, d, v)}</div>` : ''}`;
}
const pad = (k, i, t) => `<button class="btn" data-do="furnish.move:${k}" data-key="m:${k}" aria-label="${t}">${ic(i)}</button>`;
const PANES = {
  color: (q, d) => slotPick(d, q.slots, 'furnish.dye'),
  move: q => { const wall = q.place === 'wall'; return `<div class="fmove"><div class="fpad">${pad('u', 'up', wall ? 'Higher' : 'Away from you')}${pad('l', 'back', 'Left')}${pad('r', 'next', 'Right')}${pad('d', 'down', wall ? 'Lower' : 'Toward you')}</div><div class="fsteps"><div class="seg" role="group" aria-label="How far">${[[1, '1 in'], [6, '6 in'], [12, '1 ft']].map(([n, t]) => `<button data-do="furnish.step:${n}" data-key="s:${n}" aria-pressed="${S.step === n}"><span>${t}</span></button>`).join('')}</div>${wall ? '<button class="btn" data-do="furnish.eye" data-key="m:eye">Hang at eye height</button>' : `<div class="acts"><button class="btn" data-do="furnish.turn:15" data-key="m:tl" aria-label="Turn left 15 degrees">${icon('rotL')}15°</button><button class="btn" data-do="furnish.turn:-15" data-key="m:tr" aria-label="Turn right 15 degrees">${icon('rotR')}15°</button></div>`}<button class="switch" role="switch" aria-checked="${IT().snap !== false}" data-do="furnish.snap" data-key="m:snap"><span>Line up with walls and furniture</span><i aria-hidden="true"></i></button></div></div>`; },
  swap: (q, d) => { const X = L.similar(F.cat ? F.cat.items : [], d); return X.length ? `<ul class="fswaps">${X.map(x => `<li><button data-do="furnish.swap:${x.id}" data-key="w:${x.id}">${thumb(x)}<b>${esc(x.n)}</b><small>${L.shortSize(x)}</small></button></li>`).join('')}</ul>` : '<p class="help">Nothing else like it in the shop yet.</p>'; },
  size: (q, d) => { const s = IT().status(q.id), z = sizeOf(q), f = L.front(s, q.rot), need = d.clear && d.clear.front, w = waysOf(q.id), wall = q.place === 'wall';
    return `<p>${L.dims(z)}${q.real ? '. The size you typed' : ''}.</p>${w.map(x => `<p class="fv ${x.width ? 'tight' : 'bad'}">${esc(L.wayText(x))}</p>`).join('')}${wall ? `<p>Its middle is ${L.feet((q.h || 0) * 12)} from the floor. Pictures look right with the middle at about 58 in.</p>` : s && s.room && q.place === 'floor' ? `<dl class="fclear">${['w', 'e', 'n', 's'].map(k => `<div class="${s.clear[k] < 2.5 && s.clear[k] > .3 ? 'tight' : ''}"><dt>${L.SIDES[k]}</dt><dd>${s.clear[k] < .2 ? 'Against it' : L.feet(s.clear[k] * 12)}</dd></div>`).join('')}</dl>${ahead(q, d, f, need)}<p class="help">You need about 30 in to walk past. Rooms here can be off by up to 1 ft, so measure before you order.</p>` : ''}
      <div class="acts">${q.box ? '' : `<button class="btn" data-do="furnish.page:${q.item}" data-key="z:p">Shop page</button>`}<button class="btn" data-do="furnish.resize" data-key="z:r">Type the exact size</button>${q.real && q.real.url && L.webLink(q.real.url) ? `<a class="btn" href="${esc(L.webLink(q.real.url))}" target="_blank" rel="noopener noreferrer">${ic('out')}Store page</a>` : ''}</div>`; }
};

/** What stands in front of it, in words. A low table belongs in front of a sofa; a sofa bed needs the floor to open. */
function ahead(q, d, f, need) {
  if (f == null || !need) return ''; const I = IT(), near = I.list().filter(o => o.id !== q.id && !o.box).map(o => [o, defOf(o)]).filter(([, t]) => t.place === 'floor' && t.h < 20 && /^(tables|chairs)$/.test(t.cat)).find(([o]) => { const v = L.within(q, o); return Math.abs(v[0]) < q.w / 2 && v[1] < 0 && -v[1] < q.d / 2 + 4; });
  if (near && f < 36) { const t = L.low(nameOf(near[0])), fine = f >= 12 && f <= 22; return `<p class="${fine ? 'help' : 'fv tight'}">The ${esc(t)} is ${L.feet(f)} in front. ${fine ? 'That is an easy reach.' : '14 to 20 in is about right.'}</p>${need > 48 ? `<p class="help">It needs ${L.feet(need)} clear to open into a bed, so the table has to move for guests.</p>` : ''}`; }
  return f < need ? `<p class="fv tight">Only ${L.feet(f)} in front. ${need > 48 ? `It needs ${L.feet(need)} to open into a bed.` : L.feet(need) + ' is comfortable for this.'}</p>` : `<p class="help">${L.feet(f)} in front, enough to use it.</p>`;
}

// ---------------------------------------------------------------- the page: what is in the house
export function page(a) {
  app = a; if (!E()) return '<div class="empty"><p class="do">The 3D view is not running</p><p class="help">Furniture can be moved once the house has loaded. You can browse the shop meanwhile.</p></div>'; if (!F.cat) load(a); const list = items(a), P = problems(), by = new Map(); for (const q of list) { const r = L.placeOf(roomAt(a), q, defOf(q)) || 'other'; if (!by.has(r)) by.set(r, []); by.get(r).push(q); }
  const big = `<button class="btn ${F.on ? '' : 'main'} wide" data-do="${F.on ? 'furnish.done' : 'furnish.start'}" data-key="fgo">${F.on ? 'Stop moving furniture' : ic('move') + 'Move furniture'}</button>`;
  if (!list.length) return `<div class="empty"><p class="do">The house is empty</p><p class="help">Start with one piece from the shop, or put in a ready-made look and change what you like.</p><div class="acts"><button class="btn main" data-do="sub:shop">Open the shop</button><button class="btn" data-do="sub:looks">See the looks</button></div></div>${owned(a)}`;
  return `${big}<p class="help">Tap a piece in the house to select it. Drag to move, use the ring or two fingers to turn. On a computer, arrow keys nudge and R turns.</p>${P.length ? `<h3>Worth a look</h3><ul class="list">${P.slice(0, 12).map(p => `<li><button class="line" data-do="${p.iid ? 'furnish.pick:' + p.iid : 'furnish.see:' + p.room}" data-key="p:${p.iid || p.room + p.t}"><i class="fdot ${p.k}" aria-hidden="true"></i><span><b>${esc(p.n)}</b><small>${esc(p.t)}</small></span>${icon('next')}</button></li>`).join('')}</ul>${P.length > 12 ? `<p class="help">And ${P.length - 12} more.</p>` : ''}` : '<p class="verdict good">Nothing in the way: doors open and there is room to walk.</p>'}
    ${[...by].sort((x, y) => L.PLACES.findIndex(p => p.id === x[0]) - L.PLACES.findIndex(p => p.id === y[0])).map(([r, Q]) => `<details class="fold" data-keep="f-${r}"${r === room(a) ? ' open' : ''}><summary><b>${esc(L.placeName(r))}</b><small>${plural(Q.length, 'piece')}</small></summary><ul class="list">${Q.map(q => `<li><button class="line fin" data-do="furnish.pick:${q.id}" data-key="q:${q.id}">${q.box ? `<span class="fth">${icon('box')}</span>` : thumb(defOf(q))}<span><b>${esc(nameOf(q))}</b><small>${L.shortSize({ ...defOf(q), ...sizeOf(q) })}</small></span></button></li>`).join('')}</ul></details>`).join('')}<button class="linkish danger" data-do="furnish.empty">Take everything out</button>`;
}

// ---------------------------------------------------------------- moving with buttons
/** Screen directions to plan directions, squared to the house, so Left is left as you see it. */
function aim(k) { const R = E().rig, y = R ? (R.mode === 'walk' ? (R.wc || {}).yaw : (R.c || {}).th) || 0 : 0, a = Math.round(y / (Math.PI / 2)) * Math.PI / 2, f = [-Math.sin(a), Math.cos(a)], r = [Math.cos(a), Math.sin(a)]; return { u: f, d: [-f[0], -f[1]], r, l: [-r[0], -r[1]] }[k].map(v => Math.round(v)); }
function swap(id) { const I = IT(), q = I.get(S.sel), a = defOf(q), b = F.by.get(id); if (!b) return; const z = sizeOf(q), back = q.place === 'floor' ? L.footprint(q, defOf) && (b.d - z.d) / 24 : 0, rot = (q.rot || 0) * Math.PI / 180; const p = { item: id, size: null, real: null };
  if (/^(sofas|beds|storage|media|desks)$/.test(a.cat) && back) { p.X = q.X + Math.sin(rot) * back; p.Y = q.Y - Math.cos(rot) * back; } if (q.place === 'ceiling') p.h = q.h; I.update(S.sel, p); }                  // the back stays where it was
/** A copy beside the first one, on whichever side is free. One undo step. */
async function copy() { const I = IT(), q = I.get(S.sel); if (!q) return; if (I.begin) I.begin(); let n; try { n = await I.duplicate(q.id); if (q.place === 'floor' && judge(n).k === 'bad') { const was = I.get(n), k = [[-1, 0, q.w], [0, -1, q.d], [0, 1, q.d]]; let ok = false; for (const [x, y, d] of k) { const v = L.turned(x * (d + .15), y * (d + .15), q.rot || 0); I.update(n, { X: q.X + v[0], Y: q.Y + v[1] }); if (judge(n).k !== 'bad') { ok = true; break; } } if (!ok) I.update(n, { X: was.X, Y: was.Y }); } } finally { if (I.end) I.end('add', n); } I.select(n); app.toast('Copied. Drag it to its place.', 2200); }
export default {
  actions: {
    'furnish.start'(_, a) { arrange(a, true); if (phone()) a.sheet.set('peek'); a.render(); }, 'furnish.done'(_, a) { arrange(a, false); saveNow(a, false); a.render(); if (phone()) a.sheet.open('half'); },
    'furnish.undo'() { if (!IT().undo()) app.toast('Nothing to undo', 1400); chrome(); }, 'furnish.redo'() { if (!IT().redo()) app.toast('Nothing to redo', 1400); chrome(); }, 'furnish.unselect'() { IT().select(null); },
    'furnish.pane'(k) { S.pane = S.pane === k ? '' : k; if (k === 'swap' && !F.cat) load(app); chrome(); }, 'furnish.turn'(n) { IT().rotate(S.sel, +n); }, 'furnish.step'(n) { S.step = +n; chrome(); }, 'furnish.snap'() { IT().snap = IT().snap === false; chrome(); },
    'furnish.move'(k) { const q = IT().get(S.sel), n = S.step / 12; if (!q) return; if (q.place === 'wall') { if (k === 'u' || k === 'd') { IT().update(S.sel, { h: Math.max(q.t / 2, Math.min(14, (q.h || 0) + (k === 'u' ? n : -n))) }); return; } const u = L.along(q.rot || 0), v = aim(k), z = u[0] * v[0] + u[1] * v[1] >= 0 ? 1 : -1; IT().nudge(S.sel, u[0] * n * z, u[1] * n * z); return; } const v = aim(k); IT().nudge(S.sel, v[0] * n, v[1] * n); },
    'furnish.eye'() { IT().update(S.sel, { h: 58 / 12 }); }, 'furnish.dye'(a) { const [k, m] = a.split('~'); IT().update(S.sel, { slots: { [k]: m } }); }, 'furnish.copy': copy, 'furnish.swap': swap,
    'furnish.remove'() { const n = nameOf(IT().get(S.sel)); IT().remove(S.sel); app.toast(n + ' removed', { undo: () => IT().undo() }); }, 'furnish.page'(id, a) { a.open('fitem', id); }, 'furnish.resize'(_, a) { a.open('freal', 'edit~' + S.sel); },
    'furnish.pick'(iid, a) { const q = IT().get(iid); if (!q) return; arrange(a, true); if (phone()) a.sheet.set('peek'); if (a.st.mode === 'walk' && q.room && q.room !== a.st.room) look(a, L.placeAt(roomAt(a), q.X, q.Y)); else if (a.st.mode !== 'walk') { if (a.st.mode === 'doll') { a.st.roof = false; a.scene.show(); } a.eng('focusPoint', [q.X, q.Y, 1.5], Math.max(4.5, Math.hypot(q.w, q.d) * 1.2)); above(a, 1); } IT().select(iid); a.chrome(); },
    'furnish.see'(r, a) { look(a, r); if (phone()) a.sheet.set('half'); }, 'furnish.empty'(_, a) { const n = items(a).length; IT().clear(); saveNow(a); a.render(); a.toast(plural(n, 'piece') + ' taken out', { undo: () => IT().undo() }); }
  }
};
/** Engine events, hooked up once. */
export function listen(a, e) {
  app = a; e.on('itemselect', iid => { S.sel = iid; S.live = null; if (!iid) S.pane = ''; if (iid && phone() && F.on) a.sheet.set('peek'); chrome(); }); e.on('items', () => { S.live = null; chrome(); });
  e.on('itemdrag', p => { if (!p || p.iid !== S.sel) return; const v = p.bad ? { k: 'bad', t: 'Something is in the way here.' } : { k: 'ok', t: 'Room for it here.' }; if (!S.live || S.live.t !== v.t) { S.live = v; const el = bar.querySelector('.fv'); if (el) { el.className = 'fv ' + v.k; el.textContent = v.t; bar._h = ''; } } clearTimeout(S.dT); S.dT = setTimeout(() => { S.live = null; chrome(); }, 500); });
  e.on('select', p => { if (p && !p.taken && p.item && p.group === 'item' && a.st.place === 'furnish' && !F.on && !a.tapping) { arrange(a, true); if (phone()) a.sheet.set('peek'); IT().select(p.item); } }); addEventListener('resize', () => F.on && insets()); redraw(a);
}

