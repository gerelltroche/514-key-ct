// Furnish: everything that can be worked out without a screen. No DOM, no three.js, so node tests it (test/furnish.test.mjs) and the layout checker uses it.
// Sizes in the catalog and in `real` are inches; places in the house are plan feet (X north, Y west to the pool, rot counterclockwise, front to the street at 0).
import { H, ROOMS, roomOf } from './facts.js';
import { rect, overlap, spin, norm, clean, repair, newId, riders } from '../engine/layout.js';

export const CATS = { sofas: 'Sofas', chairs: 'Chairs and stools', tables: 'Tables', beds: 'Beds', storage: 'Storage', desks: 'Desks', lighting: 'Lamps', rugs: 'Rugs', decor: 'Art and decor', plants: 'Plants', media: 'TV and media', outdoor: 'Outdoor', 'kids-pets': 'Kids and pets' };
export const WALK = 30;                                                   // inches a person needs to walk past comfortably

// ---------------------------------------------------------------- sizes in words
const half = v => Math.round(v * 2) / 2;
/** 34.5 -> "34½" */
export const inch = v => { const h = half(v), n = Math.floor(h); return (n || h === n ? n : '') + (h > n ? '½' : ''); };
/** 90 in -> "7 ft 6 in" */
export function feet(v) { let i = Math.round(v), f = Math.floor(i / 12); i -= f * 12; return f ? f + ' ft' + (i ? ' ' + i + ' in' : '') : i + ' in'; }
export const dims = d => `${inch(d.w)} × ${inch(d.d)} × ${inch(d.h)} in`;
/** The sizes people ask about first, by kind of thing. */
export function shortSize(d) { return d.place === 'rug' ? `${feet(d.w)} by ${feet(d.d)}` : d.place === 'wall' ? `${inch(d.w)} in wide, ${inch(d.h)} high` : d.place === 'top' || d.place === 'ceiling' || /^(lighting|plants)$/.test(d.cat) ? `${inch(d.h)} in tall` : `${inch(d.w)} in wide, ${inch(d.d)} deep`; }

// ---------------------------------------------------------------- browsing
const ALSO = { sofas: 'couch settee loveseat', chairs: 'seat armchair stool', tables: 'side end coffee dining nightstand', storage: 'dresser bookcase shelf cabinet closet wardrobe', media: 'television tv speaker music', lighting: 'light lamp', rugs: 'carpet mat', decor: 'picture painting mirror art', 'kids-pets': 'baby dog puppy', outdoor: 'patio lanai pool garden', beds: 'mattress' };
const words = d => [d.n, d.blurb, CATS[d.cat], (d.styles || []).join(' '), ALSO[d.cat], (d.slots || []).flatMap(s => s.opts.map(o => o[1])).join(' ')].join(' ').toLowerCase();
/** Items that match every word typed, the category, the style and the room, best first. */
export function browse(items, o = {}) {
  const q = String(o.q || '').toLowerCase().split(/\s+/).filter(Boolean), out = [];
  for (const d of items) {
    if (o.cat && d.cat !== o.cat || o.style && !(d.styles || []).includes(o.style) || o.ids && !o.ids.includes(d.id)) continue;
    let s = 0; if (q.length) { const n = d.n.toLowerCase(), w = d._w ||= words(d); if (!q.every(t => w.includes(t) || t.length > 3 && t.endsWith('s') && w.includes(t.slice(0, -1)))) continue; for (const t of q) s += n.startsWith(t) ? 3 : n.includes(t) ? 2 : 0; }
    if (o.fit && !fitsRoom(d, o.fit).ok) continue;
    out.push([d, s, out.length]);
  }
  const by = { small: (a, b) => a[0].w * a[0].d - b[0].w * b[0].d, price: (a, b) => (a[0].price || [9e9])[0] - (b[0].price || [9e9])[0] }[o.sort];
  return out.sort(by || ((a, b) => b[1] - a[1] || a[2] - b[2])).map(x => x[0]);
}
/** Other pieces for the same job: same kind, same way of standing, nearest in size, matching style first. */
export function similar(items, d, n = 14) {
  const job = x => (x.place + '|' + x.cat + '|' + (x.cat === 'chairs' ? (/stool/.test(x.id) ? 's' : /^dining|office/.test(x.id) ? 'd' : /bench|ottoman|pouf/.test(x.id) ? 'o' : 'l') : x.cat === 'tables' ? (/^night|^side/.test(x.id) ? 's' : /coffee/.test(x.id) ? 'c' : /console/.test(x.id) ? 'k' : 'd') : x.cat === 'media' ? (/^tv/.test(x.id) ? 't' : /^media/.test(x.id) ? 'm' : 'x') : ''));
  const st = new Set(d.styles || []); return items.filter(x => x.id !== d.id && job(x) === job(d)).map(x => [x, Math.abs(x.w - d.w) / d.w + Math.abs(x.d - d.d) / d.d + ((x.styles || []).some(s => st.has(s)) ? 0 : .25)]).sort((a, b) => a[1] - b[1]).slice(0, n).map(x => x[0]);
}

// ---------------------------------------------------------------- rooms
/** Rooms people furnish, with the covered patio. */
export const PLACES = [...ROOMS.filter(r => !/^(garage|laundry|wic|bath3|bath4|showerA|tubbathA|hall)$/.test(r.id)), { id: 'lanai', n: 'Lanai', short: 'Lanai', parts: ['lanai'] }];
export const placeName = id => id === 'lanai' ? 'Lanai' : id === 'other' ? 'Elsewhere' : (roomOf(id) || { n: 'The house' }).n;
export const LANAI = [16, 49.5, 46.6, 57.2];                              // under the roof
export function roomBox(id) { if (id === 'lanai') return { x0: LANAI[0], x1: LANAI[1], y0: LANAI[2], y1: LANAI[3], h: 8 }; const r = H.rooms.find(q => q[0] === id); return r ? { x0: r[2], x1: r[3], y0: r[4], y1: r[5], h: r[7] } : null; }
/** Which of those a point is in. roomAt is the engine's. */
export function placeAt(roomAt, X, Y) { const r = roomAt(X, Y); if (r) { const o = roomOf(r); return o ? o.id : r; } return Y > 45 ? 'lanai' : null; }
/** The room a placed piece belongs to. Things on a wall are looked up a little in front of it. */
export function placeOf(roomAt, q, d) { const v = d && d.place === 'wall' ? spin(0, -.4, q.rot || 0) : [0, 0]; return placeAt(roomAt, q.X + v[0], q.Y + v[1]); }
/** Can it stand in the empty room at all, turned either way, with the space it needs in front? */
export function fitsRoom(d, id) {
  const R = roomBox(id); if (!R) return { ok: false, why: '' };
  if ((d.cat === 'outdoor') !== (id === 'lanai') && !/^(plants|kids-pets)$/.test(d.cat)) return { ok: false, why: d.cat === 'outdoor' ? 'Made for outside.' : 'Not made for outside.' };
  const W = (R.x1 - R.x0) * 12, D = (R.y1 - R.y0) * 12, front = (d.clear && d.clear.front) || 0;
  if (d.place === 'floor' && d.h > R.h * 12 - 1) return { ok: false, why: `Taller than the ceiling (${feet(R.h * 12)}).` };
  if (d.place === 'wall') return { ok: d.w <= Math.max(W, D) - 6 }; if (d.place === 'top' || d.place === 'ceiling') return { ok: true };
  const a = [W - d.w, D - d.d - front], b = [D - d.w, W - d.d - front], good = v => v[0] >= 0 && v[1] >= 0, best = good(a) && good(b) ? (Math.min(...a) > Math.min(...b) ? a : b) : good(a) ? a : good(b) ? b : null;
  return best ? { ok: true, beside: best[0], ahead: best[1] + front } : { ok: false, why: 'Too big for this room once you leave space to walk.' };
}
// Clear width of the way in, inches: scaled from photos, so give or take 2 in.
const DOOR = { bed2: 40, bed3: 29, bed4: 29, primary: 31 };
/** Big single pieces have to come through a door. Things that come in boxes (beds, tables, desks) are left out. */
export function throughDoor(d, id) {
  if (!/^(sofas|chairs|storage|media)$/.test(d.cat) || d.place !== 'floor') return null;
  const door = DOOR[id] || 56, need = Math.min(d.w, d.d, d.h); if (need <= door - 1.5) return null;
  return { door, need, t: `It is ${inch(need)} in at its narrowest and the door is about ${door} in. Ask if the legs or back come off.` };
}

// ---------------------------------------------------------------- "I'm looking at a real one"
/** How far the model may be stretched toward a real size. exact: the model ends up the real size. */
export function stretch(d, real) {
  const size = {}, off = {}; let exact = true;
  for (const k of ['w', 'd', 'h']) { const want = real[k], z = d.resize && d.resize[k], got = z ? Math.max(z[0], Math.min(z[1], want)) : d[k]; if (Math.abs(got - d[k]) > .24) size[k] = half(got); off[k] = half(want - got); if (Math.abs(want - got) > 1) exact = false; }
  return { size: Object.keys(size).length ? size : null, exact, off };
}
/** Models of a kind, nearest in size first. */
export function closest(items, cat, real) {
  return items.filter(d => d.cat === cat).map(d => { const s = stretch(d, real), e = k => Math.abs(s.off[k]) / Math.max(12, real[k]); return { d, s, miss: e('w') * 1.2 + e('d') + e('h') * .5 + (s.size ? .01 : 0) }; }).sort((a, b) => a.miss - b.miss);
}
/** Check what was typed. {real} or {error, field}. */
export function readReal(f) {
  const n = k => parseFloat(String(f[k] ?? '').replace(',', '.')), o = { n: String(f.n || '').trim().slice(0, 60) || 'The one we are looking at', w: n('w'), d: n('d'), h: n('h') };
  for (const [k, t, max] of [['w', 'width', 400], ['d', 'depth', 400], ['h', 'height', 150]]) if (!(o[k] >= .1 && o[k] <= max)) return { error: `Type the ${t} in inches, up to ${max}.`, field: k };
  const u = webLink(f.url); if (u) o.url = u; const p = parseFloat(String(f.price || '').replace(/[$,\s]/g, '')); if (p > 0 && p < 1e6) o.price = Math.round(p * 100) / 100; if (f.seen) o.seen = String(f.seen).slice(0, 10); return { real: o };
}
/** Only ordinary web addresses. Anything else typed or sent in a link is dropped. */
export function webLink(s) { s = String(s || '').trim(); if (!s) return null; if (!/^[a-z][a-z0-9+.-]*:/i.test(s)) s = 'https://' + s; try { const u = new URL(s); return /^https?:$/.test(u.protocol) && /\./.test(u.hostname) && u.href.length < 1200 ? u.href : null; } catch (e) { return null; } }

// ---------------------------------------------------------------- what a check means, in plain words
/** Meant to overlap: a chair pushed under a table, a lamp that leans over a sofa, a parasol over anything, leaves in front of a picture. a and b are catalog entries. */
export function belongs(a, b) { return [[a, b], [b, a]].some(([p, q]) => p.cat === 'chairs' && /^(tables|desks)$/.test(q.cat) && q.h > 24 || (p.over || /arc|umbrella/.test(p.id)) && q.place === 'floor' || (p.cat === 'plants' || /^vase-branches/.test(p.id)) && q.place === 'wall'); }
/** The floor a piece really covers, as rectangles in its own frame, feet. An L-shaped sofa leaves its inner corner free. */
export function solid(d, w = d.w / 12, dp = d.d / 12) { if (d.foot) { const a = w * 12 / d.w, b = dp * 12 / d.d; return d.foot.map(f => ({ x: f.x * a, y: f.y * b, w: f.w * a, d: f.d * b })); } const m = /^sectional-(left|right)/.exec(d.id || ''); if (!m) return [{ x: 0, y: 0, w, d: dp }]; const s = m[1] === 'right' ? 1 : -1, c = w * .32, b = dp * .6; return [{ x: 0, y: (dp - b) / 2, w, d: b }, { x: s * (w - c) / 2, y: 0, w: c, d: dp }]; }
/** Do two placed pieces really run into each other? a and b: {q, d} with q placed and d its catalog entry. */
export function clash(a, b, eps = .06) { const R = ({ q, d }) => { const f = footprint(q, () => d); if (!f) return []; return solid(d, f.r.w, f.r.d).map(p => { const v = spin(p.x, p.y, f.r.rot); return { ...f.r, X: f.r.X + v[0], Y: f.r.Y + v[1], w: p.w, d: p.d }; }); }; return R(a).some(p => R(b).some(q => overlap(p, q, eps))); }
export const SIDES = { w: 'Toward the pool', e: 'Toward the street', n: 'North side', s: 'Garage side' };
export const low = s => /^(TV|A\/C)/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1);
export const wayText = w => w.width ? `The way to the ${low(w.n)} is only about ${Math.round(w.width * 12)} in wide.` : `Blocks the way to the ${low(w.n)}.`;
/** One line and a mood for a piece. s = E.items.status(), o = {nameOf(iid), defOf(iid), ways}. k: ok, tight or bad. */
export function verdict(s, def, o = {}) {
  if (!s) return { k: 'ok', t: '' }; const name = o.nameOf || (() => 'something');
  if (s.hit) return { k: 'bad', t: def.place === 'wall' ? 'Runs into something on this wall.' : 'Goes into a wall or something built in.' };
  if (s.blocksDoor && s.blocksDoor.length) return { k: 'bad', t: `In the way of the ${low(s.blocksDoor[0])}.` };
  const T = (s.touching || []).filter(i => (!o.defOf || !belongs(def, o.defOf(i))) && (!o.clash || o.clash(i))); if (T.length) return { k: 'bad', t: `Overlaps the ${low(name(T[0]))}.` };
  if (o.ways && o.ways.length) return { k: o.ways[0].width ? 'tight' : 'bad', t: wayText(o.ways[0]) }; if (s.tight) return { k: 'tight', t: `Leaves less than ${WALK} in to walk past.` };
  if (def.place === 'wall') return { k: 'ok', t: 'Hangs fine here.' }; if (def.place !== 'floor' || !s.clear) return { k: 'ok', t: 'Fits here.' };
  const m = Object.entries(s.clear).filter(([, v]) => v > .3 && v < 30).sort((a, b) => a[1] - b[1])[0]; return { k: 'ok', t: m ? `Fits. Nearest gap: ${feet(m[1] * 12)}, ${low(SIDES[m[0]])}.` : 'Fits here.' };
}
/** Free inches in front of it, or null when it is turned at an angle. */
export function front(s, rot) { const a = norm(rot || 0), q = Math.round(a / 90); if (!s || !s.clear || Math.abs(a - q * 90) > 8) return null; return Math.round(s.clear[['e', 'n', 'w', 's'][q % 4]] * 12); }

// ---------------------------------------------------------------- doors and the way to them
const OPEN = /^(door|xdoor|sdoor|cdoor|slider|entry|open)$/;
/** Every door and opening from each side, with the spots 1.6 ft in where a person could stand; a wide one has several and needs only one free. */
export function doorSpots(roomAt) {
  return doorSpots.c ||= H.cuts.filter(c => OPEN.test(c.k) && c.b - c.a > 1.8).flatMap(c => { const at = (m, s) => c.d === 'X' ? [m, c.c + s] : [c.c + s, m], L = c.b - c.a, k = Math.max(1, Math.round(L / 2.4)), M = Array.from({ length: k }, (_, i) => c.a + L * (i + .5) / k), mid = (c.a + c.b) / 2;
    return [-1.6, 1.6].map(s => { const room = roomAt(...at(mid, s)), to = roomAt(...at(mid, -s)), a = room && roomOf(room), b = to && roomOf(to); return { pts: M.map(m => at(m, s)), room, Y: at(mid, s)[1], k: c.k, n: c.n || 'opening to the ' + low((b || { n: 'next room' }).n), skip: c.k === 'open' && (!a || !b || a === b) }; }).filter(p => !p.skip && (p.room || p.Y > 45)); });
}
const kin = (a, b) => a === b || !!a && !!b && !!roomOf(a) && roomOf(a) === roomOf(b);
/** Doors whose way in from the rest of the room is narrower than 30 in because of what is in `now` but not in `was` (two walking grids from nav.js). */
export function ways(was, now, spots, room) {
  const L = spots.filter(p => kin(p.room, room)), out = [], b = H.rooms.find(q => q[0] === room); if (!L.length || !b) return out;
  const cache = new Map(), reg = (g, w) => { const k = (g === was ? 'a' : 'b') + w; let r = cache.get(k); if (!r) { const q = g.grow(w / 2 - g.cell * .4); cache.set(k, r = { q, ...q.regions() }); } return r; };
  const main = (g, w) => { const r = reg(g, w); if (r.main != null) return r.main; const c = new Map(); for (let X = b[2] + .5; X < b[3]; X += .5) for (let Y = b[4] + .5; Y < b[5]; Y += .5) { const k = r.q.ix(X, Y), i = k < 0 ? -1 : r.id[k]; if (i >= 0) c.set(i, (c.get(i) || 0) + 1); } let m = -1, n = 0; for (const [i, q] of c) if (q > n) { n = q; m = i; } return r.main = m; };
  const joined = (g, w, p) => { const r = reg(g, w), m = main(g, w); return m >= 0 && p.pts.some(q => { const n = r.q.near(q[0], q[1], 1.3); return n && r.id[r.q.ix(...n)] === m; }); };
  for (const p of L) { if (!joined(was, 2.5, p) || joined(now, 2.5, p) || out.some(o => o.n === p.n)) continue; out.push({ n: p.n, width: [2, 1.5].find(t => joined(now, t, p)) || 0 }); }
  return out.sort((a, b) => a.width - b.width);
}

// ---------------------------------------------------------------- ready-made rooms
export function footprint(q, defOf) { const d = q.box ? { w: q.box.w * 12, d: q.box.d * 12, h: q.box.h * 12, place: q.box.h < .12 ? 'rug' : 'floor' } : defOf && defOf(q); if (!d) return null; const s = q.real || { w: d.w, d: d.d, h: d.h, ...q.size }, place = d.place || 'floor'; return { place, r: rect({ X: q.X, Y: q.Y, h: q.h || 0, rot: q.rot || 0, w: s.w / 12, d: s.d / 12, t: s.h / 12 }, place) }; }
/** Put a look's rooms into a list. look = catalog/layouts/<style>.json. mode 'replace' clears those rooms first; 'add' keeps what is there and leaves out anything that would land on it. */
export function applyLook(list, look, rooms, o = {}) {
  const ids = new Set(list.map(q => q.id)), want = rooms || Object.keys(look.rooms), at = q => placeOf(o.roomAt, q, o.defOf && !q.box ? o.defOf(q) : null); let keep = list, gone = 0, left = 0;
  if (o.mode !== 'add') { const out = new Set(list.filter(q => want.includes(at(q))).map(q => q.id)); for (const id of [...out]) for (const r of riders(list, id)) out.add(r.id); gone = out.size; keep = list.filter(q => !out.has(q.id)); }
  const have = keep.map(q => footprint(q, o.defOf)).filter(Boolean), flat = r => ({ ...r, h0: 0, h1: 1 }), add = [];
  for (const room of want) { const L = look.rooms[room]; if (!L) continue; const map = new Map();
    for (const q of L.items) {
      if (q.on && !map.has(q.on)) { left++; continue; }
      if (o.mode === 'add' && !q.on) { const b = footprint(q, o.defOf); if (b && have.some(z => (z.place === 'rug') === (b.place === 'rug') && overlap(b.place === 'rug' ? flat(b.r) : b.r, b.place === 'rug' ? flat(z.r) : z.r, .08))) { left++; continue; } }
      const n = clean({ ...q, id: newId(ids), on: q.on && map.get(q.on) }); ids.add(n.id); map.set(q.id, n.id); add.push(n);
    } }
  return { list: [...keep, ...add], removed: gone, added: add.length, left };
}

// ---------------------------------------------------------------- shopping list
/** Rooms with their pieces, the same thing counted once, typical prices added up. A price typed in for a real one counts as itself. */
export function shopping(list, defOf, roomAt) {
  const R = new Map(), order = [...PLACES.map(p => p.id), 'other'], place = i => { const n = order.indexOf(i); return n < 0 ? 98 : n; };
  for (const q of list) {
    const d = q.box ? null : defOf(q), room = placeOf(roomAt, q, d) || 'other', real = q.real; if (!R.has(room)) R.set(room, { room, rows: new Map(), lo: 0, hi: 0, n: 0, know: 0 });
    const g = R.get(room), key = q.box ? 'box:' + [q.box.n, q.box.w, q.box.d, q.box.h] : q.item + JSON.stringify([q.slots || 0, q.size || 0, real || 0]); let r = g.rows.get(key);
    if (!r) g.rows.set(key, r = { key, iid: q.id, item: q.item, n: q.box ? q.box.n : real ? real.n : d ? d.n : q.item, real, own: !!q.box, slots: q.slots, d, size: real || (q.box ? { w: q.box.w * 12, d: q.box.d * 12, h: q.box.h * 12 } : d ? { w: d.w, d: d.d, h: d.h, ...q.size } : null), price: real && real.price ? [real.price, real.price] : q.box || !d ? null : d.price, count: 0 }); r.count++;
  }
  const all = { lo: 0, hi: 0, n: 0, know: 0 }, rooms = [...R.values()].sort((a, b) => place(a.room) - place(b.room));
  for (const g of rooms) { g.rows = [...g.rows.values()].sort((a, b) => (b.price ? b.price[1] : 0) - (a.price ? a.price[1] : 0)); for (const r of g.rows) { g.n += r.count; if (r.price) { g.lo += r.price[0] * r.count; g.hi += r.price[1] * r.count; g.know += r.count; } } for (const k in all) all[k] += g[k]; }
  return { rooms, ...all };
}
export const finishOf = (q, d) => (d && d.slots || []).map(s => (s.opts.find(o => o[0] === (q.slots && q.slots[s.slot])) || s.opts[0])[1]).slice(0, 2).join(', ');

// ---------------------------------------------------------------- a layout in a link or a file
const b64 = b => { let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); };
const un64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
async function pipe(b, S, max = 3e6) { const r = new Blob([b]).stream().pipeThrough(S).getReader(), out = []; let n = 0; for (;;) { const { done, value } = await r.read(); if (done) break; n += value.length; if (n > max) throw new Error('too big'); out.push(value); } const a = new Uint8Array(n); let k = 0; for (const v of out) { a.set(v, k); k += v.length; } return a; }
const cm = v => Math.round(v * 100) / 100;
/** Rows of [item, X, Y, rot, h, host row + 1, slots, size, {box}|{real}]. A price someone typed stays at home. */
export async function pack(l) {
  const at = new Map(l.items.map((q, i) => [q.id, i])), rows = l.items.map(q => { const { price, ...real } = q.real || {}; const r = [q.item || 0, cm(q.X), cm(q.Y), Math.round(q.rot || 0), cm(q.h || 0), q.on ? (at.get(q.on) ?? -1) + 1 : 0, q.slots || 0, q.size || 0, q.box ? { box: q.box } : q.real ? { real } : 0]; while (r.length > 3 && !r[r.length - 1]) r.pop(); return r; });
  const s = new TextEncoder().encode(JSON.stringify([1, l.n || '', rows])); return typeof CompressionStream === 'function' ? 'z' + b64(await pipe(s, new CompressionStream('deflate-raw'))) : 'j' + b64(s);
}
export async function unpack(s, known) {
  if (!/^[zj][\w-]+$/.test(s)) throw new Error('not a layout'); let b = un64(s.slice(1)); if (s[0] === 'z') b = await pipe(b, new DecompressionStream('deflate-raw')); const o = JSON.parse(new TextDecoder().decode(b)); if (!Array.isArray(o) || o[0] !== 1 || !Array.isArray(o[2])) throw new Error('not a layout');
  return safeLayout({ n: o[1], items: o[2].filter(Array.isArray).map((r, i) => ({ ...(r[8] && typeof r[8] === 'object' ? { box: r[8].box, real: r[8].real } : {}), id: 's' + i, item: r[0] || undefined, X: r[1], Y: r[2], rot: r[3], h: r[4], on: r[5] ? 's' + (r[5] - 1) : undefined, slots: r[6] || undefined, size: r[7] || undefined })) }, known);
}
/** Clean a layout from outside: known pieces only, plain numbers, no odd links. Returns {n, items, dropped}. */
export function safeLayout(o, known) {
  const word = /^[\w-]{1,60}$/, pos = (v, max) => +v > 0 && +v <= max, raw = Array.isArray(o && o.items) ? o.items.filter(q => q && typeof q === 'object').slice(0, 400) : [];
  const L = raw.filter(q => (q.box && typeof q.box === 'object' || typeof q.item === 'string' && word.test(q.item) && (!known || known(q.item))) && +q.X > -10 && +q.X < 70 && +q.Y > -12 && +q.Y < 85).map((q, i) => {
    const n = { id: typeof q.id === 'string' && word.test(q.id) ? q.id : 'q' + i, X: +q.X, Y: +q.Y, h: Math.max(-1, Math.min(16, +q.h || 0)), rot: +q.rot || 0 }; if (typeof q.on === 'string') n.on = q.on;
    if (q.box) n.box = { n: String(q.box.n || 'Our item').slice(0, 60), w: pos(q.box.w, 34) ? +q.box.w : 2, d: pos(q.box.d, 34) ? +q.box.d : 2, h: pos(q.box.h, 13) ? +q.box.h : 2 }; else n.item = q.item;
    if (q.slots && typeof q.slots === 'object') { n.slots = {}; for (const k in q.slots) if (word.test(k) && word.test(q.slots[k])) n.slots[k] = q.slots[k]; }
    if (q.size && typeof q.size === 'object') { n.size = {}; for (const k of ['w', 'd', 'h']) if (pos(q.size[k], 400)) n.size[k] = +q.size[k]; } if (q.real && typeof q.real === 'object') { const r = readReal(q.real); if (r.real) n.real = r.real; } return n; });
  const items = repair(L); return { n: String(o && o.n || 'Shared layout').slice(0, 60), items, dropped: raw.length - items.length };
}
/** Pieces in one layout and not the other, for the compare view. */
export function difference(a, b, defOf) { const c = L => { const m = new Map(); for (const q of L) { const k = q.box ? q.box.n : q.real ? q.real.n : (defOf(q) || { n: q.item }).n; m.set(k, (m.get(k) || 0) + 1); } return m; }, A = c(a), B = c(b), only = (p, q) => [...p].map(([k, n]) => [k, n - (q.get(k) || 0)]).filter(x => x[1] > 0); return { a: only(A, B), b: only(B, A) }; }
/** Unit vector along the wall a wall piece hangs on. */
export const along = rot => spin(1, 0, rot);
/** A local offset turned into plan feet. */
export const turned = (x, y, rot) => spin(x, y, rot);
/** Where one placed piece is, seen from another: right (+) and back (+), feet. */
export const within = (q, o) => spin(o.X - q.X, o.Y - q.Y, -(q.rot || 0));
