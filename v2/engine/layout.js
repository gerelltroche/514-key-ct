// Furniture layout logic: footprints, snapping, clearances, saved form, undo. No three.js and no DOM, so node can test it (test/layout.test.mjs).
// Plan feet: X north, Y west, h up. rot is degrees counterclockwise from above; at rot 0 the front faces -Y and the back faces +Y.
const R = Math.PI / 180, r2 = v => Math.round(v * 1000) / 1000;
export const norm = a => ((a % 360) + 360) % 360, turn = (a, b) => { const d = norm(b - a); return d > 180 ? d - 360 : d; };   // turn: shortest way from a to b
/** Local plan vector to world. */
export const spin = (x, y, rot) => { const c = Math.cos(rot * R), s = Math.sin(rot * R); return [x * c - y * s, x * s + y * c]; };
/** World point into the item's frame. */
export const local = (q, X, Y) => spin(X - q.X, Y - q.Y, -q.rot);
/** Facing angle of an item whose front looks along (nx, ny). */
export const facing = (nx, ny) => norm(Math.atan2(nx, -ny) / R);
/** The rectangle an item covers. Wall items hang from their back edge, so their centre sits half a depth in front of it. */
export function rect(q, place = q.place) { const off = place === 'wall' ? spin(0, -q.d / 2, q.rot) : [0, 0]; const h = q.h || 0, h0 = place === 'wall' ? h - q.t / 2 : place === 'ceiling' ? h - q.t : h; return { X: q.X + off[0], Y: q.Y + off[1], w: q.w, d: q.d, rot: q.rot, h0, h1: h0 + q.t }; }
export const corners = r => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => { const v = spin(i * r.w / 2, j * r.d / 2, r.rot); return [r.X + v[0], r.Y + v[1]]; });
/** Four sides: outward direction, half extent, half width of the side. front (-y), right (+x), back (+y), left (-x) */
export const sides = r => [[0, -1, r.d / 2, r.w / 2], [1, 0, r.w / 2, r.d / 2], [0, 1, r.d / 2, r.w / 2], [-1, 0, r.w / 2, r.d / 2]].map(([x, y, e, l], i) => { const u = spin(x, y, r.rot); return { u, e, l, i }; });
export function inRect(r, X, Y, pad = 0) { const v = spin(X - r.X, Y - r.Y, -r.rot); return Math.abs(v[0]) <= r.w / 2 + pad && Math.abs(v[1]) <= r.d / 2 + pad; }
/** Do two rectangles overlap by more than eps, in plan and in height? */
export function overlap(a, b, eps = .04) { if (a.h1 - eps <= b.h0 || b.h1 - eps <= a.h0) return false; const A = corners(a), B = corners(b); for (const r of [a, b]) for (const v of [spin(1, 0, r.rot), spin(0, 1, r.rot)]) { const p = Q => { let lo = 1e9, hi = -1e9; for (const c of Q) { const t = c[0] * v[0] + c[1] * v[1]; if (t < lo) lo = t; if (t > hi) hi = t; } return [lo, hi]; }, [a0, a1] = p(A), [b0, b1] = p(B); if (a1 - eps <= b0 || b1 - eps <= a0) return false; } return true; }

/** The solid rectangles of a piece. Catalog field foot: [{x,y,w,d}] in feet for shapes with an open corner, like an L-shaped sofa; else the whole rectangle. */
export function solids(r, def) { let f = def && def.foot; const W = def ? def.w / 12 : r.w, D = def ? def.d / 12 : r.d; if (!f) { const m = def && /^sectional-(left|right)/.exec(def.id || ''); if (!m) return [r]; const s = m[1] === 'right' ? 1 : -1, c = W * .32, b = D * .6; f = [{ x: 0, y: (D - b) / 2, w: W, d: b }, { x: s * (W - c) / 2, y: 0, w: c, d: D }]; } const a = r.w / W, b = r.d / D; return f.map(q => { const v = spin(q.x * a, q.y * b, r.rot); return { ...r, X: r.X + v[0], Y: r.Y + v[1], w: q.w * a, d: q.d * b }; }); }
/** Do two pieces really run into each other? Leaves out pairs that belong together. */
export function clash(a, da, b, db, eps = .06) { if (!overlap(a, b, eps) || tucked(a, da, b, db)) return false; const A = solids(a, da), B = solids(b, db); return A.length + B.length === 2 || A.some(p => B.some(q => overlap(p, q, eps))); }

/** Wall lines: {x0,y0,x1,y1,nx,ny,hs:[heights where it exists]} with the normal into free space. */
export const edgeLines = (r, id) => sides(r).map(s => { const cx = r.X + s.u[0] * s.e, cy = r.Y + s.u[1] * s.e, t = [-s.u[1], s.u[0]]; return { x0: cx - t[0] * s.l, y0: cy - t[1] * s.l, x1: cx + t[0] * s.l, y1: cy + t[1] * s.l, nx: s.u[0], ny: s.u[1], h0: r.h0, h1: r.h1, id: id + ':' + s.i, item: id }; });
const live = (l, r) => l.h1 > r.h0 + .05 && l.h0 < r.h1 - .05;
/** Overlap of a line with the band of a side, measured along the side. */
function lateral(l, r, t, half) { const a = (l.x0 - r.X) * t[0] + (l.y0 - r.Y) * t[1], b = (l.x1 - r.X) * t[0] + (l.y1 - r.Y) * t[1], lo = Math.min(a, b), hi = Math.max(a, b); return { lo, hi, over: Math.min(hi, half) - Math.max(lo, -half) }; }

/**
 * Pull a dragged footprint gently onto walls and neighbours. state carries what it is stuck to, so it lets go later than it grabs (hysteresis).
 * @param r rectangle at the finger; walls lines; others [{r, id}]; o {grab, hold, margin, centre, mid, solid: walls push back however far it is pressed in}
 * @returns {{dx:number, dy:number, guides:number[][], keys:string[]}}
 */
export function snapMove(r, walls, others, state = {}, o = {}) {
  const grab = o.grab ?? .3, hold = o.hold ?? grab * 1.7, m = o.margin ?? .02, out = { dx: 0, dy: 0, guides: [], keys: [] }, S = sides(r), cand = [[], []];   // [local x axis, local y axis]
  const lines = []; for (const l of walls) if (live(l, r)) lines.push(l); const near = others.filter(q => Math.hypot(q.r.X - r.X, q.r.Y - r.Y) < (r.w + r.d + q.r.w + q.r.d) / 2 + 5);
  const edges = near.flatMap(q => edgeLines(q.r, q.id));
  for (const s of S) { const ax = s.i % 2 ? 0 : 1, t = [-s.u[1], s.u[0]]; const face = (l, k, pri, deep = 0) => { const c = l.nx * s.u[0] + l.ny * s.u[1]; if (c > -.995) return; const gap = (l.x0 - r.X) * s.u[0] + (l.y0 - r.Y) * s.u[1] - s.e - m; if (gap > hold || gap < -Math.max(hold, deep)) return; const L = lateral(l, r, t, s.l); if (L.over < Math.min(.35, s.l * .4)) return; cand[ax].push({ key: k, s, d: gap, pri, l, L, deep: gap < -grab }); };
    for (const l of lines) face(l, 'w' + s.i + ':' + l.id, 1, o.solid ? s.e * .95 : 0); for (const l of edges) if (live(l, r)) face(l, 'e' + s.i + ':' + l.id, 1.1);
    for (const l of edges) { const c = l.nx * s.u[0] + l.ny * s.u[1]; if (c < .995) continue; const d = (l.x0 - r.X) * s.u[0] + (l.y0 - r.Y) * s.u[1] - s.e; if (Math.abs(d) > hold) continue; const L = lateral(l, r, t, s.l), apart = Math.max(-L.over, 0); if (apart > 4) continue; cand[ax].push({ key: 'f' + s.i + ':' + l.id, s, d, pri: 1.5, l, L }); } }
  if (o.centre !== false) for (const q of near) { const ca = Math.abs(Math.cos((q.r.rot - r.rot) * R)); if (ca > .02 && ca < .9998) continue; const v = spin(q.r.X - r.X, q.r.Y - r.Y, -r.rot); for (const ax of [0, 1]) { if (Math.abs(v[ax]) > hold || Math.abs(v[1 - ax]) > 9) continue; const u = spin(ax ? 0 : 1, ax ? 1 : 0, r.rot); cand[ax].push({ key: 'c' + ax + ':' + q.id, s: { u }, d: v[ax], pri: 1.25, mid: q }); } }
  // Middle of the wall it stands against
  if (o.mid) for (const ax of [0, 1]) { const b = cand[1 - ax].filter(c => c.key[0] === 'w' && Math.abs(c.d) < grab).sort((a, c) => Math.abs(a.d) - Math.abs(c.d))[0]; if (!b || b.l.x0 === undefined) continue; const len = Math.hypot(b.l.x1 - b.l.x0, b.l.y1 - b.l.y0); if (len < 5) continue; const u = spin(ax ? 0 : 1, ax ? 1 : 0, r.rot), d = ((b.l.x0 + b.l.x1) / 2 - r.X) * u[0] + ((b.l.y0 + b.l.y1) / 2 - r.Y) * u[1]; if (Math.abs(d) < hold) cand[ax].push({ key: 'm' + ax + ':' + b.l.id, s: { u }, d, pri: 1.4, wallMid: b.l }); }
  const was = state.keys || []; for (const ax of [0, 1]) { let best = null, bs = 1e9; for (const c of cand[ax]) { const stuck = was.includes(c.key); if (!stuck && !c.deep && Math.abs(c.d) > grab) continue; const sc = (c.deep ? .001 : 0) + Math.abs(c.d) * c.pri * (stuck ? .45 : 1) * (c.deep ? .1 : 1) + (stuck ? 0 : .01);   // walls push back when pressed into
      if (sc < bs) { bs = sc; best = c; } } if (!best) continue;
    let d = best.d; if (best.l) for (const c of cand[ax]) if (c !== best && c.l && c.s === best.s && /[we]/.test(c.key[0]) && c.d < d && d - c.d < .2) d = c.d;   // a baseboard in front of the wall face stops it first
    out.dx += best.s.u[0] * d; out.dy += best.s.u[1] * d; out.keys.push(best.key); out.guides.push({ key: best.key, u: best.s.u, c: best }); }
  out.lines = out.guides.map(g => guide(g, { ...r, X: r.X + out.dx, Y: r.Y + out.dy })); state.keys = out.keys; return out;
}
/** The line to show for a snap, long enough to see what it lines up with. */
function guide(g, r) { const c = g.c, u = g.u, t = [-u[1], u[0]], half = Math.abs(t[0] * Math.cos(r.rot * R) + t[1] * Math.sin(r.rot * R)) > .7 ? r.w / 2 : r.d / 2; let lo = -half, hi = half, base = [r.X, r.Y]; if (c.l) { base = [r.X + u[0] * c.s.e, r.Y + u[1] * c.s.e]; if (c.key[0] === 'w') { lo -= .4; hi += .4; } else { lo = Math.min(lo, c.L.lo); hi = Math.max(hi, c.L.hi); } } else if (c.mid) { const v = (c.mid.r.X - r.X) * t[0] + (c.mid.r.Y - r.Y) * t[1]; lo = Math.min(lo, v - .8); hi = Math.max(hi, v + .8); } return [base[0] + t[0] * lo, base[1] + t[1] * lo, base[0] + t[0] * hi, base[1] + t[1] * hi]; }

/** Nearest wall that a w-wide back can stand against. Returns {X,Y,rot,d,l} for an item of depth dep (0 for wall items), or null. */
export function toWall(X, Y, w, dep, walls, o = {}) { let best = null, bd = o.reach ?? 3; for (const l of walls) { if (l.h1 < (o.h0 ?? .3) || l.h0 > (o.h1 ?? 4)) continue; const len = Math.hypot(l.x1 - l.x0, l.y1 - l.y0); if (len < Math.min(w * .7, 2)) continue; const dist = (X - l.x0) * l.nx + (Y - l.y0) * l.ny; if (dist < -.6 || dist > bd) continue; const tx = (l.x1 - l.x0) / len, ty = (l.y1 - l.y0) / len; let a = (X - l.x0) * tx + (Y - l.y0) * ty; if (a < -.5 || a > len + .5) continue; const h = Math.min(w / 2, len / 2); a = Math.max(h, Math.min(len - h, a)); const sc = Math.abs(dist) + (o.prefer && o.prefer === l.id ? -.4 : 0); if (sc < bd) { bd = sc; const off = dep / 2 + (o.margin ?? .02); best = { X: l.x0 + tx * a + l.nx * off, Y: l.y0 + ty * a + l.ny * off, rot: facing(l.nx, l.ny), d: dist, l }; } } return best; }

/** Rotation with a soft stop every step degrees. */
export function snapRot(raw, state = {}, step = 15, grab = 4, hold = 6.5) { const n = Math.round(raw / step) * step, d = Math.abs(raw - n); if (d <= (state.at === norm(n) ? hold : grab)) { const fresh = state.at !== norm(n); state.at = norm(n); return { rot: norm(n), snapped: true, fresh }; } state.at = null; return { rot: norm(raw), snapped: false, fresh: false }; }

/** Can any part of a footprint be seen from (x, y) past these wall outlines? Looks at the centre, corners and side middles of a slightly larger rectangle, so it errs toward yes. */
export function inSight(x, y, r, segs) { if (inRect(r, x, y, 1)) return true; const q = { ...r, w: r.w + .5, d: r.d + .5 }, C = corners(q), P = [[r.X, r.Y], ...C, ...C.map((c, i) => [(c[0] + C[(i + 1) % 4][0]) / 2, (c[1] + C[(i + 1) % 4][1]) / 2])]; for (const [px, py] of P) { const dx = px - x, dy = py - y; let hit = false; for (const s of segs) { const ex = s.x1 - s.x0, ey = s.y1 - s.y0, k = dx * ey - dy * ex; if (Math.abs(k) < 1e-9) continue; const ax = s.x0 - x, ay = s.y0 - y, t = (ax * ey - ay * ex) / k, u = (ax * dy - ay * dx) / k; if (t > 0 && t < .985 && u >= 0 && u <= 1) { hit = true; break; } } if (!hit) return true; } return false; }

/** Free distance to the nearest thing north, south, east and west (feet, up to far). */
export function clearance(r, walls, others, far = 40) { const C = corners(r), out = {}, D = { n: [1, 0], s: [-1, 0], w: [0, 1], e: [0, -1] }; const segs = walls.concat(others.flatMap(q => edgeLines(q.r, q.id))); for (const k in D) { const [dx, dy] = D[k], p = c => c[0] * dx + c[1] * dy, q = c => c[0] * dy + c[1] * dx; const e = Math.max(...C.map(p)); let lo = Math.min(...C.map(q)) + .06, hi = Math.max(...C.map(q)) - .06, best = far; for (const l of segs) { if (!live(l, r)) continue; let a0 = p([l.x0, l.y0]), a1 = p([l.x1, l.y1]), b0 = q([l.x0, l.y0]), b1 = q([l.x1, l.y1]); if (b0 > b1) { [b0, b1] = [b1, b0]; [a0, a1] = [a1, a0]; } if (b1 < lo || b0 > hi) continue; const at = b => b1 - b0 < 1e-6 ? Math.min(a0, a1) : a0 + (a1 - a0) * (Math.max(b0, Math.min(b1, b)) - b0) / (b1 - b0); const g = Math.min(at(lo), at(hi)) - e; if (g > -.1 && g < best) best = Math.max(0, g); } out[k] = Math.round(best * 100) / 100; } return out; }

/** Which door leaves would hit this footprint? swings: [{id, n, x, y, w, a0, a1}] angles in radians, plan. */
export function doorHits(r, swings) { if (r.h1 < .09 || r.h0 > 6.6) return []; const out = []; for (const s of swings) { if (Math.hypot(s.x - r.X, s.y - r.Y) > s.w + Math.hypot(r.w, r.d) / 2) continue; let hit = false; for (let i = 0; i <= 14 && !hit; i++) { const a = s.a0 + (s.a1 - s.a0) * i / 14; for (let j = 1; j <= 10; j++) { const d = s.w * j / 10 - .03; if (inRect(r, s.x + Math.cos(a) * d, s.y + Math.sin(a) * d, -.03)) { hit = true; break; } } } if (hit) out.push(s.n); } return [...new Set(out)]; }

// ---------------------------------------------------------------- saved form
const FIELDS = ['id', 'item', 'X', 'Y', 'h', 'rot', 'slots', 'size', 'on', 'box', 'real', 'note'];
/** The JSON kept in a layout: only known fields, rounded, defaults left out. */
export function clean(q) { const o = {}; for (const k of FIELDS) { let v = q[k]; if (v == null) continue; if (typeof v === 'number') { if (!Number.isFinite(v)) continue; v = r2(v); } if (k === 'h' && !v || k === 'rot' && !v) continue; if (k === 'slots' || k === 'size') { v = Object.fromEntries(Object.entries(v).filter(([, z]) => z != null)); if (!Object.keys(v).length) continue; } if (k === 'real') { const z = {}; for (const f of ['w', 'd', 'h', 'price']) if (+v[f] > 0) z[f] = +v[f]; for (const f of ['n', 'url', 'seen']) if (v[f]) z[f] = String(v[f]).slice(0, 400); v = z; if (!Object.keys(v).length) continue; } if (k === 'box') v = { n: String(v.n || 'Box').slice(0, 60), w: +v.w || 2, d: +v.d || 2, h: +v.h || 2, ...(v.color ? { color: v.color } : {}) }; o[k] = v; } return o; }
const WORD = /^[\w-]{1,60}$/;   // ids go into page markup and file names
/** Check a list from a file or link: drops what cannot be placed, repairs ids and links between items. */
export function repair(list) { const ids = new Set(), out = []; for (const q of Array.isArray(list) ? list : []) { if (!q || typeof q !== 'object' || !(typeof q.item === 'string' || q.box && typeof q.box === 'object') || !Number.isFinite(+q.X) || !Number.isFinite(+q.Y)) continue; if (!q.box && !WORD.test(q.item)) continue; const c = clean({ ...q, X: +q.X, Y: +q.Y, h: +q.h || 0, rot: norm(+q.rot || 0) }); if (typeof c.id !== 'string' || !WORD.test(c.id) || ids.has(c.id)) c.id = newId(ids); ids.add(c.id); out.push(c); if (out.length >= 400) break; } const by = new Map(out.map(q => [q.id, q])); for (const q of out) { let p = q, n = 0; while (p && p.on && n++ < 12) p = by.get(p.on); if (q.on && (!by.has(q.on) || n >= 12)) delete q.on; } return out; }
export const newId = used => { let id; do id = 'f' + Math.random().toString(36).slice(2, 8); while (used && used.has(id)); return id; };
/** Overlaps that are how the pieces are meant to be used: a chair pushed under a table or desk, a lamp that arches over a sofa. */
export function tucked(a, da, b, db) { const c = da.cat === 'chairs' ? [a, b, db] : db.cat === 'chairs' ? [b, a, da] : null; if (da.over || db.over || /arc/.test(da.id) && da.light || /arc/.test(db.id) && db.light) return true; if (!c || !/^(tables|desks)$/.test(c[2].cat) && !c[2].bar) return false; const [ch, tb] = c, v = spin(ch.X - tb.X, ch.Y - tb.Y, -tb.rot), h = Math.max(ch.w, ch.d) / 2, inX = tb.w / 2 + h - Math.abs(v[0]), inY = tb.d / 2 + h - Math.abs(v[1]); return Math.min(inX, inY) <= 1.4; }
/** Everything that stands on an item, all the way up. */
export function riders(list, id) { const out = [], seen = new Set([id]); for (let grew = true; grew;) { grew = false; for (const q of list) if (q.on && seen.has(q.on) && !seen.has(q.id)) { seen.add(q.id); out.push(q); grew = true; } } return out; }
/** Move riders with their host: before and after are {X,Y,h,rot} of the host. */
export function carry(q, a, b) { const v = spin(q.X - a.X, q.Y - a.Y, b.rot - a.rot); return { X: b.X + v[0], Y: b.Y + v[1], h: (q.h || 0) + (b.h || 0) - (a.h || 0), rot: norm((q.rot || 0) + b.rot - a.rot) }; }

/** Undo by whole-layout snapshots (they are small). begin/end group a drag into one step. */
export class History { constructor(max = 120) { this.max = max; this.past = []; this.next = []; this.depth = 0; }
  begin(now) { if (!this.depth++) this.mark = JSON.stringify(now); }
  end(now) { if (this.depth && !--this.depth) { const s = JSON.stringify(now); if (s !== this.mark) { this.past.push(this.mark); if (this.past.length > this.max) this.past.shift(); this.next.length = 0; return true; } } return false; }
  undo(now) { if (!this.past.length) return null; this.next.push(JSON.stringify(now)); return JSON.parse(this.past.pop()); }
  redo(now) { if (!this.next.length) return null; this.past.push(JSON.stringify(now)); return JSON.parse(this.next.pop()); }
  clear() { this.past.length = this.next.length = 0; this.depth = 0; }
  get canUndo() { return this.past.length > 0; } get canRedo() { return this.next.length > 0; } }
