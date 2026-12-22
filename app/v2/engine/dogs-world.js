// The house as a dog sees it: where it can walk, what is soft, what has a view. Built on E.items (contract section 6); no drawing.
import { TRAITS } from './dogs-mind.js';
import { nearest } from './dogs-mind.js';
import { corners } from './layout.js';
/** How often a stroll ends in each room. Closets, the garage and wet rooms are left out. */
const LIKES = { family: 5, kitchen: 4, gallery: 2, living: 3, dining: 2, primary: 3, bay: 2, foyer: 2, hall: 1, bed2: 1, bed3: 1, bed4: 1 };
export function makeWorld(E) {
  /** Pillows, throws, trays on a seat: [from, to] along it and [from, to] toward its front, in feet from its middle. */
  const things = s => { const a = s.rot * Math.PI / 180, c = Math.cos(a), n = Math.sin(a), out = []; for (const e of (E.items.map ? E.items.map.values() : [])) { if (e.id === s.iid || !e.r || e.r.h1 < s.h + .05 || e.r.h0 > s.h + 1.6 || !/^top$/.test(e.place)) continue; const u = [], v = []; for (const p of corners(e.r)) { const x = p[0] - s.X, z = -(p[1] - s.Y); u.push(x * c - z * n); v.push(x * n + z * c); } const q = [Math.min(...u), Math.max(...u), Math.min(...v), Math.max(...v)]; if (q[0] < s.w / 2 && q[1] > -s.w / 2 && q[2] < s.d / 2 && q[3] > -s.d / 2) out.push(q); } return out; };
  const W = { others: [], eye: null, version: 0, grids: {}, rooms: E.H.rooms.filter(r => LIKES[r[0]]).map(r => [r[0], r[2], r[3], r[4], r[5], LIKES[r[0]]]), bump() { W.version++; },
    grid(id) { const c = W.grids[id]; if (c && c.version === W.version) return c.g; const g = E.items.occupancy(.25, TRAITS[id].r); W.grids[id] = { version: W.version, g }; return g; },
    /** Like grid, with room for the head too: where it is comfortable to stop. */
    wide(id) { const k = id + '+', c = W.grids[k]; if (c && c.version === W.version) return c.g; const g = E.items.occupancy(.25, TRAITS[id].r + TRAITS[id].head); W.grids[k] = { version: W.version, g }; return g; },
    seats() { if (W.sv === W.version && W.sl) return W.sl; const n = {}; W.sv = W.version; return W.sl = E.items.seats().map(s => ({ ...s, key: s.iid + ':' + (n[s.iid] = (n[s.iid] || 0) + 1), things: things(s) })); },
    /** Wide windows count twice, so both dogs can look out side by side. */
    windows() { return W.wl ||= E.items.windows().filter(w => LIKES[w.room] && w.k !== 'entry').flatMap(w => { if (w.w < 5) return [w]; const k = w.w / 4, a = w.rot * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [1, -1].map(d => ({ ...w, X: w.X + c * k * d, Y: w.Y + s * k * d })); }); }, floor() { return 0; },
    /** Where a dog appears: in front of someone standing in a room, else the middle of the great room; never on top of the other dog. */
    start(id, others = {}, eng) { const g = W.grid(id), o = Object.values(others).find(m => m.id !== id); let c = id === 'mud' ? [30, -33] : [33, -31]; if (eng && eng.rig && eng.rig.mode === 'walk' && eng.rig.wc) { const p = eng.rig.wc.p, y = eng.rig.wc.yaw + (id === 'mud' ? .3 : -.3); const q = nearest(g, p.x - Math.sin(y) * 7, p.z - Math.cos(y) * 7, 5); if (q && eng.inside(q[0], -q[1])) c = q; }
      let p = nearest(g, c[0], c[1], 8) || [34.5, -20]; if (o && Math.hypot(p[0] - o.root.x, p[1] - o.root.z) < 1.8) p = nearest(g, o.root.x + 2.2, o.root.z + .5, 4) || p; return [p[0], -p[1], 0]; } };
  return W; }
