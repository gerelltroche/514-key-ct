// Furnish: what its pages share. The catalog, swatches, the layout being worked on (saved by itself), and going from a panel to the house and back.
import { esc, icon, phone } from './util.js';
import { store } from './store.js';
import { H, ROOMS } from './facts.js';
import * as L from './furnish-logic.js';
const rel = p => new URL(p, import.meta.url).href;
/** Shared state. `ready`: what is in the house matches the saved layout, so changes may be saved. `quiet` stops saving while a layout is being swapped in; `preview` while one from a link is only being looked at. */
export const F = { app: null, cat: null, by: new Map(), sw: null, looks: null, error: '', quiet: 0, ready: false, preview: null, on: false };
export const st = app => app.st.furnish ||= { room: null, q: '', cat: '', style: '', fit: false, sort: '', only: '', mode: 'replace' };

// ---------------------------------------------------------------- catalog
let loading = null;
export function load(app) {
  return loading ||= (async () => {
    const get = async p => { const r = await fetch(rel(p)); if (!r.ok) throw new Error(p + ' ' + r.status); return r.json(); };
    try { F.cat = await get('../catalog/catalog.json'); F.by = new Map(F.cat.items.map(d => [d.id, d])); F.error = ''; } catch (e) { console.warn('catalog', e); F.error = 'The furniture list could not be loaded. Check the connection and try again.'; loading = null; }
    try { F.sw = await get('../catalog/swatches.json'); } catch (e) { F.sw = { at: {} }; }
    redraw(app, true); return F.cat;
  })();
}
export const STYLES = () => F.cat ? F.cat.styles : [];
/** Catalog entry for a placed thing; things you own get one made up. */
export function defOf(q) { if (!q) return null; if (q.box) return { id: 'box', n: q.box.n, cat: 'box', place: 'floor', w: q.box.w * 12, d: q.box.d * 12, h: q.box.h * 12, slots: [], box: true }; return F.by.get(q.item) || { id: q.item, n: 'Piece no longer in the shop', cat: 'decor', place: 'floor', w: 24, d: 24, h: 24, slots: [], missing: true }; }
export const nameOf = q => !q ? 'piece' : q.box ? q.box.n : q.real ? q.real.n : defOf(q).n;

// ---------------------------------------------------------------- pictures
/** A drawing at true proportions while there is no photo of the model yet. */
const shape = d => { const flat = d.place === 'rug', w = d.w, h = flat ? d.d : d.h, k = 74 / Math.max(w, h), W = w * k, Y = h * k; return `<svg class="ph" viewBox="0 0 100 100" aria-hidden="true"><rect x="${50 - W / 2}" y="${flat ? 50 - Y / 2 : 87 - Y}" width="${W}" height="${Y}" rx="2"/></svg>`; };
export const thumb = (d, cls = '') => `<span class="fth ${cls}">${d.thumb ? `<img src="${rel('../assets/items/' + d.thumb)}${d.hash ? '?v=' + d.hash : ''}" alt="" width="320" height="320" loading="lazy" decoding="async">` : shape(d)}</span>`;
/** Background for one material. */
export function swatch(m) { const s = F.sw, a = s && s.at[m]; if (!a) return 'background:var(--fill)'; const x = a[0] % s.cols, y = Math.floor(a[0] / s.cols); return `background:${a[1]} url(${rel('../catalog/swatches.webp')}) ${s.cols > 1 ? x / (s.cols - 1) * 100 : 0}% ${s.rows > 1 ? y / (s.rows - 1) * 100 : 0}%/${s.cols * 100}% ${s.rows * 100}%`; }
export const slotPick = (d, slots, act) => (d.slots || []).map(s => { const cur = (slots && slots[s.slot]) || s.opts[0][0], n = (s.opts.find(o => o[0] === cur) || s.opts[0])[1]; return `<div class="fsl" role="radiogroup" aria-label="${esc(s.n)}"><p><span>${esc(s.n)}</span> <b>${esc(n)}</b></p><div class="fsw">${s.opts.map(o => `<button type="button" role="radio" aria-checked="${o[0] === cur}" tabindex="${o[0] === cur ? 0 : -1}" aria-label="${esc(o[1])}" title="${esc(o[1])}" data-do="${act}:${s.slot}~${o[0]}" data-key="${act}:${s.slot}~${o[0]}"><i style="${swatch(o[0])}"></i></button>`).join('')}</div></div>`; }).join('');
export const I = {
  heart: '<path d="M12 20S4 15 4 9.200A4.300 4.300 0 0 1 12 7a4.300 4.300 0 0 1 8 2.200C20 15 12 20 12 20z"/>', turn: '<path d="M19.500 11.500a7.700 7.700 0 1 0-2.200 6"/><path d="M20 5v6.500h-6.500"/>', color: '<path d="M12 3.500a8.500 8.500 0 1 0 0 17c1.600 0 2-1 1.500-2.200-.5-1.300.3-2.300 1.700-2.300h2.300c1.800 0 3-1.200 3-3.500 0-5-3.800-9-8.500-9z"/><circle cx="8" cy="10" r="1"/><circle cx="12.500" cy="7.500" r="1"/><circle cx="16.500" cy="10.500" r="1"/>',
  move: '<path d="M12 3v18M3 12h18"/><path d="m9.500 5.500 2.500-2.500 2.500 2.500M9.500 18.500 12 21l2.500-2.500M5.500 9.500 3 12l2.500 2.500M18.500 9.500 21 12l-2.500 2.500"/>', swap: '<path d="M4 8.500h14M14.500 5 18 8.500 14.500 12"/><path d="M20 15.500H6M9.500 12 6 15.500 9.500 19"/>', bin: '<path d="M4.500 7h15M9.500 7V4.500h5V7M6.500 7l1 13h9l1-13"/><path d="M10 10.500v6M14 10.500v6"/>',
  undo: '<path d="M8.500 5 4 9.500 8.500 14"/><path d="M4 9.500h10a5.500 5.500 0 0 1 0 11h-3"/>', redo: '<path d="M15.500 5 20 9.500 15.500 14"/><path d="M20 9.500H10a5.500 5.500 0 0 0 0 11h3"/>', paw: '<ellipse cx="12" cy="16" rx="4.500" ry="3.700"/><ellipse cx="6" cy="10.500" rx="1.700" ry="2.300"/><ellipse cx="10" cy="6.800" rx="1.700" ry="2.400"/><ellipse cx="14" cy="6.800" rx="1.700" ry="2.400"/><ellipse cx="18" cy="10.500" rx="1.700" ry="2.300"/>', up: '<path d="m5 15 7-7 7 7"/>', down: '<path d="m5 9 7 7 7-7"/>', list: '<path d="M8.500 6.500H20M8.500 12H20M8.500 17.500H20M4 6.500h.5M4 12h.5M4 17.500h.5"/>', out: '<path d="M9 5H5v14h14v-4"/><path d="M13 4.500h6.500V11M19 5l-8.500 8.500"/>'
};
export const ic = k => icon(I[k] || k);
export const dollars = (p, f = n => '$' + Math.round(n).toLocaleString('en-US')) => !p ? '' : p[0] === p[1] ? f(p[0]) : f(p[0]) + ' to ' + f(p[1]);

// ---------------------------------------------------------------- the room you are working on
export const roomPick = (act, cur, all) => `<select data-in="${act}" data-key="${act}" aria-label="Room">${all ? `<option value=""${cur ? '' : ' selected'}>${all}</option>` : ''}${L.PLACES.map(r => `<option value="${r.id}"${r.id === cur ? ' selected' : ''}>${esc(r.n)}</option>`).join('')}</select>`;
export function room(app) { const s = st(app), r = s.room || (app.st.room && L.PLACES.find(p => (p.parts || []).includes(app.st.room) || p.id === app.st.room) || {}).id || 'family'; return r; }
export const roomAt = app => (X, Y) => app.eng('roomAt', X, Y) || (app.E ? null : (H.rooms.find(r => X > r[2] && X < r[3] && Y > r[4] && Y < r[5]) || [null])[0]);
/** Bring a room into view without leaving the way of looking someone chose, unless that is from outside. */
export function look(app, id) { const S = app.st, B = L.roomBox(id); if (!app.E || !B) return; st(app).room = id; if (S.mode === 'walk') { if (id !== 'lanai' && S.room !== id) app.scene.stand(id); return; }
  if (id !== 'lanai' && ROOMS.some(r => r.id === id)) app.scene.viewRoom(id); else { if (S.mode === 'outside') app.scene.setMode('doll', false); app.eng('focusPoint', [(B.x0 + B.x1) / 2, (B.y0 + B.y1) / 2 - 1, 1], 11); } above(app); app.chrome(); }
/** Furniture is easier to see and move from higher up and a little closer than the usual dollhouse view. */
export function above(app, k = .86) { const p = app.eng('pose'); if (p && p.m === 'orbit' && Number.isFinite(p.ph)) app.eng('setPose', { ...p, ph: Math.min(p.ph, .56), r: p.r * k }, 1.1); }

// ---------------------------------------------------------------- the layout being worked on
export const items = app => app.E && app.E.items && app.E.items.list ? app.E.items.list() : (store.layouts.current() || { items: [] }).items;
let saveT = null;
const freeName = n => { const all = new Set(store.layouts.list().map(l => l.n)); let k = n, i = 2; while (all.has(k)) k = n + ' ' + i++; return k; };
export function saveNow(app, own = true) {
  clearTimeout(saveT); saveT = null; if (F.preview || F.quiet || !F.ready || !app.E || !app.E.items) return; const list = app.E.items.list(), c = store.layouts.current(); if (!c && !list.length) return;
  const l = store.layouts.put({ ...(c ? { id: c.id, n: c.n } : { n: freeName('Our layout') }), items: list, ...(own ? { mine: true } : {}) }); if (!c) store.layouts.setCurrent(l.id); if (!store.ok) app.toast('This browser is not saving. Share the layout as a file so you do not lose it.', 6000);
}
/** Put a saved layout in the house. The one before is already saved. */
export async function use(app, id) { if (saveT) saveNow(app); const l = store.layouts.get(id); F.preview = null; store.layouts.setCurrent(l ? l.id : null); await show(app, l ? l.items : []); redraw(app); }
/** Swap everything in the house without saving. If it fails nothing is saved until it works, so a layout is never written over with half a house. */
export async function show(app, list) { if (!app.E || !app.E.items) return false; F.quiet++; F.ready = false; try { await app.E.items.set(structuredClone(list)); F.ready = true; } catch (e) { console.warn('layout', e); app.toast('The furniture could not be loaded. Nothing you saved was changed. Reload the page to try again.', 7000); } finally { F.quiet--; } return F.ready; }
export async function newLayout(app, n, list, extra = {}) { if (saveT) saveNow(app); const l = store.layouts.put({ n: freeName(n), items: list, ...extra }); await use(app, l.id); return store.layouts.get(l.id); }
/** One change to the whole list that Undo takes back in a single step. */
export async function replaceAll(app, list) { F.quiet++; try { await (app.E.items.replace ? app.E.items.replace(list) : app.E.items.set(list)); } finally { F.quiet--; } saveNow(app, false); }

/** The saved document was swapped (backup, Undo, another tab): show its layout, so what is in the house is never written over what was just opened. */
store.onSwap(async was => { const app = F.app, cur = d => { const l = (d.layouts || []).find(x => x.id === d.layout); return l ? l.items || [] : []; }; if (!app || !app.E || !app.E.items) return; clearTimeout(saveT); saveT = null; if (F.preview || JSON.stringify(cur(was)) === JSON.stringify(cur(store.d)) && F.ready) return; await load(app); await show(app, cur(store.d)); redraw(app); });

let drawT = null; const LIVE = /^(arrange|layouts)$/;
/** Redraw the panel soon, unless someone is typing in a form. */
export function redraw(app, force) { clearTimeout(drawT); drawT = setTimeout(() => { if (app.st.place !== 'furnish' || document.querySelector('#sheet form[data-form]:not([data-loose])')) return; const t = app.top && app.top(); if (force || t || !F.live || LIVE.test(F.live())) app.render(); }, 120); }
F.live = () => (F.app && F.app.st.sub.furnish) || 'shop';
export function onItems(app, e) { if (F.quiet || F.preview || e && e.why === 'set') return; clearTimeout(saveT); saveT = setTimeout(() => saveNow(app, e.why !== 'undo'), 350); if (!app.top || !app.top()) if (LIVE.test(F.live())) redraw(app); }
if (globalThis.addEventListener) for (const n of ['pagehide', 'visibilitychange']) addEventListener(n, () => { if (saveT && F.app) saveNow(F.app); });

// ---------------------------------------------------------------- putting something new in the house
export const recent = d => { const L0 = (store.local.fRecent || []).filter(x => x !== d); store.setLocal({ fRecent: [d, ...L0].slice(0, 12) }); };
export const favs = () => store.local.fFav || [];
/** what = {item, slots?, size?, real?} or {box}. Goes into placing mode in the room being furnished. */
export async function add(app, what, where) {
  if (!app.E || !app.E.items) return app.toast('The 3D view is not running, so nothing can be placed. You can still browse.'); const r = where || room(app); if (what.item) recent(what.item); app.clearStack(); F.arrange(app, true); look(app, r); app.render();
  if (phone()) app.sheet.set('peek'); let id = null; const slow = setTimeout(() => app.toast('Bringing it in', 15000), 700); try { id = await app.E.items.place(what, { room: r }); } catch (e) { console.warn(e); } clearTimeout(slow); const t = document.querySelector('#toast'); if (/^Bringing/.test(t.textContent)) t.classList.remove('on'); if (!id) return app.toast('That piece could not be loaded. Try another.'); app.E.items.select(id);
  app.tip('placed', matchMedia('(hover: hover) and (pointer: fine)').matches ? 'Move the mouse to where it goes and click.' : 'Drag it where you want it. The ring turns it.'); return id;
}
/** What a piece measures as it stands. */
export const sizeOf = q => { const d = defOf(q); return q.real ? { w: q.real.w, d: q.real.d, h: q.real.h } : { w: d.w, d: d.d, h: d.h, ...q.size }; };
