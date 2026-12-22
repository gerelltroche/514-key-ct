// node app/v2/engine/test/house.test.mjs   Furniture rules against the real house model.
import assert from 'node:assert/strict'; import { house } from './house.mjs'; import { reach } from '../itemlight.js'; import { snapMove } from '../layout.js';
const E = await house(), I = E.items, ms = async (n, f) => { const t = performance.now(), r = await f(); console.log(n.padEnd(34), (performance.now() - t).toFixed(1) + ' ms'); return r; };
const w = await ms('outlines of the house', () => I.world()); console.log('segments', w.segs.length, 'lines', w.lines.length, 'tall', w.tall.length, 'swings', w.swings.map(s => s.n + ' ' + s.w.toFixed(1)).join('; '));
const far = (X, Y, deg) => reach(X, Y, w.tall, new Float32Array(512))[Math.floor(((deg + 180) % 360) / 360 * 512)];
// lamp light: living room
console.log('living lamp reach n e s w', [0, -90, 180, 90].map(a => far(47, 6, a).toFixed(1)).join(' '));
const g = await ms('occupancy .25 ft', () => I.occupancy(.25, .6)); await ms('occupancy again', () => I.occupancy(.25, .6));
for (const r of E.H.rooms) { const c = g.near((r[2] + r[3]) / 2, (r[4] + r[5]) / 2, 3), p = c && g.path([34, 20], c); console.log(r[0].padEnd(10), c ? 'free' : 'none', p ? p.length + ' legs' : 'no path'); }
assert.ok(g.path([34, 20], [48, 40]) && g.path([34, 20], [47, 6]) && g.path([34, 20], [28, 38]), 'main rooms are joined'); assert.ok(g.free(28, 60) && !g.free(30, 67), 'pool is not floor');
const id = await I.add({ item: 'demo-sofa', X: 28, Y: 38 }), id2 = await I.add({ item: 'demo-table', X: 28, Y: 34.5 }), lamp = await I.add({ item: 'demo-tlamp', X: 28.5, Y: 34.5 }); assert.equal(I.get(lamp).on, id2, 'lamp stands on the table'); assert.ok(Math.abs(I.get(lamp).h - 1.417) < .01);
const s = await ms('status', () => I.status(id)); console.log(s); await ms('status again, moved', () => { I.nudge(id, .5, 0); return I.status(id); }); assert.ok(!s.hit && !s.tight && s.room === 'family');
I.update(id2, { X: 30, rot: 90 }); assert.ok(Math.abs(I.get(lamp).X - 30) < .01 && Math.abs(I.get(lamp).Y - 35) < .01, 'lamp goes with the table'); I.undo(); assert.equal(I.get(id2).rot || 0, 0); I.redo(); assert.equal(I.get(id2).rot, 90);
I.update(id, { X: 20.6, Y: 38 }); assert.ok(I.status(id).hit, 'inside a wall'); I.update(id, { X: 34.5, Y: 20, rot: 0 }); const t = I.status(id); console.log('sofa across the gallery', t.tight, t.cutOff, t.clear);
I.update(id, { X: 35.8, Y: 31.9, rot: 0 }); console.log('by the bedroom door', I.status(id).blocksDoor);
{ const e = I.map.get(id); let n = 0; await ms('100 drag steps (snap + checks)', () => { for (let i = 0; i < 100; i++) { I.patch(e, { X: 22 + i * .1, Y: 44.2 }); n += snapMove(e.r, w.lines, I.others(e), {}, {}).keys.length; I.touchWalls(e); I.space(e); } }); console.log('snaps', n); }
console.log(I.windows().map(q => [q.id, q.room, q.X, q.Y, q.rot].join(' ')).join('\n')); assert.ok(I.windows().every(q => q.room && E.inside(q.X, q.Y)), 'windows are looked at from inside'); console.log(I.seats());
I.remove(id2); assert.ok(!I.get(lamp).on && !I.get(lamp).h, 'lamp drops to the floor when the table goes'); I.undo(); assert.equal(I.get(lamp).on, id2);
I.update(id, { real: { n: 'Real one', w: 100, d: 40, h: 33 } }); assert.ok(Math.abs(I.get(id).w - 100 / 12) < 1e-6 && I.map.get(id).off, 'true size drives the footprint'); I.update(id, { real: null }); assert.ok(!I.list().find(q => q.id === id).real && Math.abs(I.get(id).w - 7) < 1e-6);
const l = I.list(); I.clear(); assert.equal(I.list().length, 0); I.undo(); assert.deepEqual(I.list(), l, 'undo of clear'); await I.set(l.slice(0, 1)); assert.equal(I.list().length, 1); assert.ok(!I.canUndo);
{ await I.set(Array.from({ length: 60 }, (_, i) => ({ id: 'n' + i, item: ['demo-sofa', 'demo-chair', 'demo-table', 'demo-rug', 'demo-plant'][i % 5], X: 2 + i % 10 * 5.4, Y: 6 + (i / 10 | 0) * 7 }))); const e = I.map.get('n21'); await ms('60 items: 100 drag steps', () => { for (let i = 0; i < 100; i++) { I.patch(e, { X: 22 + i * .1, Y: 40 }); snapMove(e.r, w.lines, I.others(e), {}, {}); I.touchWalls(e); I.space(e); } }); await ms('60 items: full check on drop', () => I.status('n21')); await ms('60 items: occupancy', () => I.occupancy(.25, .6)); }
console.log('ceilings', [[28, 38], [47, 6], [45, 38], [48, 18]].map(p => I.ceiling(...p).toFixed(1)).join(' '), 'counter', I.topAt(22, 24), I.topAt(26, 14)); console.log('house ok');
