// Placing furniture the way a person says it: "sofa against the west wall, middle at 49.6". Used by looks/<style>.mjs, run by ../layouts.mjs --build.
// Compass: n = north (X up), s = garage side, w = pool side (Y up), e = street. A facing is where the FRONT looks: E 0, N 90, W 180, S 270 degrees.
import { rect, spin, norm } from '../../../../app/v2/engine/layout.js';
export const E = 0, N = 90, W = 180, S = 270;
const WALL = { n: [-1, 0, S], s: [1, 0, N], w: [0, -1, E], e: [0, 1, W] };        // normal into the room, and which way a back-to-the-wall piece faces
export function studio(I, defs) {
  const world = I.world(), r3 = v => Math.round(v * 1000) / 1000; let L = null, n = 0, box = null;
  const def = id => { const d = defs.get(id); if (!d) throw new Error('no such item: ' + id); return d; };
  /** Wall face nearest the room's box on one side at `along`, where the piece is. */
  function face(side, along, h0, h1) { const [nx, ny] = WALL[side], at = { n: box[1], s: box[0], w: box[3], e: box[2] }[side]; let best = null, bd = 1.6; for (const l of world.lines) { if (l.nx * nx + l.ny * ny < .99 || l.h1 < h0 + .05 || l.h0 > h1 - .05) continue; const a = nx ? [l.y0, l.y1] : [l.x0, l.x1], c = nx ? l.x0 : l.y0; if (along < Math.min(...a) - .05 || along > Math.max(...a) + .05) continue; const d = Math.abs(c - at); if (d < bd) { bd = d; best = c; } } if (best == null) throw new Error(`no ${side} wall at ${along}`); return best; }
  const push = (q, o = {}) => { const { n: _, ...rest } = o; const e = { id: L.key + ++n, ...q }; for (const k of ['slots', 'size', 'on']) if (rest[k]) e[k] = rest[k]; for (const k of ['X', 'Y', 'h', 'rot']) if (e[k] != null) e[k] = r3(e[k]); if (!e.rot) delete e.rot; if (!e.h) delete e.h; L.items.push(e); return e; };
  const z = (d, o) => ({ w: d.w, d: d.d, h: d.h, ...(o.size || {}) }), split = o => { const { size, gap, h, rot, dx, dy, surf, ...slots } = o; return { slots: Object.keys(slots).length ? slots : null, size: size || null }; };
  const K = {
    /** Free-standing: middle at X, Y, front looking toward `face`. Extra keys are finishes: { fabric: 'vel_plum' }. */
    at(id, X, Y, f = 0, o = {}) { const d = def(id), h = d.place === 'floor' || d.place === 'rug' ? I.floorH(X, Y) : 0; return push({ item: id, X, Y, h, rot: norm(f) }, split(o)); },
    /** Back against a wall of this room; `along` is the plan coordinate that runs along it. gap in feet. */
    wall(id, side, along, o = {}) { const d = def(id), s = z(d, o), c = face(side, along, .1, Math.min(6, s.h / 12)), [nx, ny, rot] = WALL[side], off = s.d / 24 + (o.gap ?? .06), X = nx ? c + nx * off : along, Y = nx ? along : c + ny * off; return push({ item: id, X, Y, h: I.floorH(X, Y), rot }, split(o)); },
    /** On the wall, middle at h feet (4.85 = 58 in, eye height). */
    hang(id, side, along, h = 4.85, o = {}) { const d = def(id), s = z(d, o), c = face(side, along, h - s.h / 24, h + s.h / 24), [nx, ny, rot] = WALL[side], X = nx ? c + nx * .01 : along, Y = nx ? along : c + ny * .01; return push({ item: id, X, Y, h, rot }, split(o)); },
    /** Standing on another piece: dx to its left/right, dy toward its front (-) or back (+), in feet from its middle. surf = which surface, highest unless given. */
    on(host, id, dx = 0, dy = 0, o = {}) { const H = def(host.item), hs = z(H, host), T = [...(H.tops || [])].sort((a, b) => b.h - a.h), t = o.surf != null ? H.tops[o.surf] : T.find(t => Math.abs(dx - t.x) < t.w / 2 && Math.abs(dy - t.y) < t.d / 2) || T[0]; if (!t) throw new Error(host.item + ' has no top'); const kh = hs.h / H.h, v = spin(dx, dy, host.rot || 0); return push({ item: id, X: host.X + v[0], Y: host.Y + v[1], h: (host.h || 0) + t.h * kh, rot: norm((host.rot || 0) + (o.rot || 0)) }, { ...split(o), on: host.id }); },
    /** On a seat or a bed. i = which seat; dx, dy from the middle of that seat. */
    soft(host, id, dx = 0, dy = 0, o = {}) { const H = def(host.item), s = H.seats[o.surf || 0], v = spin(s.x + dx, s.y + dy, host.rot || 0); return push({ item: id, X: host.X + v[0], Y: host.Y + v[1], h: (host.h || 0) + s.h, rot: norm((host.rot || 0) + (o.rot || 0)) }, { ...split(o), on: host.id }); },
    /** On something built in (counter, mantel, shelf) at a height read off the model. */
    built(id, X, Y, h, rot = 0, o = {}) { return push({ item: id, X, Y, h, rot }, split(o)); },
    /** Hanging from the ceiling. */
    ceil(id, X, Y, o = {}) { return push({ item: id, X, Y, h: I.ceiling(X, Y), rot: 0 }, split(o)); },
    /** Chairs round a table: each entry is [side of the table in its own frame: 'f' front 'b' back 'l' left 'r' right, how far along]. tuck in feet. */
    chairs(t, id, spots, o = {}) { const d = def(t.item), s = z(d, t), c = def(id), tuck = o.tuck ?? .5; delete o.tuck; return spots.map(([k, a = 0]) => { const g = c.d / 24 - tuck, [x, y, r] = { f: [a, -s.d / 24 - g, W], b: [a, s.d / 24 + g, E], l: [-s.w / 24 - g, a, N], r: [s.w / 24 + g, a, S] }[k], v = spin(x, y, t.rot || 0); return K.at(id, t.X + v[0], t.Y + v[1], (t.rot || 0) + r, { ...o }); }); },
    /** Chairs round a round table at given degrees (0 = its front). */
    round(t, id, degs, o = {}) { const s = z(def(t.item), t), c = def(id), R = s.w / 24 + c.d / 24 - (o.tuck ?? .45); delete o.tuck; return degs.map(a => { const v = spin(0, -R, a); return K.at(id, t.X + v[0], t.Y + v[1], a + W, { ...o }); }); }
  };
  /** Collect one look. rooms = { living(k) { k.note('...'); k.wall(...); } } */
  return { K, build(style) { const out = { id: style.id, v: 1, n: style.n, blurb: style.blurb, why: style.why, rooms: {} }; for (const r in style.rooms) { n = 0; const H = I.E.H.rooms.find(q => q[0] === r); box = r === 'lanai' ? [15, 50, 46.6, 57] : [H[2], H[3], H[4], H[5]]; L = { key: r.slice(0, 1) + r.slice(-1), note: '', items: [] }; style.rooms[r]({ ...K, note: t => { L.note = t; }, box: b => { box = b; } }); out.rooms[r] = { note: L.note, items: L.items }; } return out; } };
}
