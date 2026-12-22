// node app/v2/engine/test/layout.test.mjs   Pure layout and walking logic.
import assert from 'node:assert/strict';
import { rect, overlap, snapMove, snapRot, toWall, clearance, doorHits, clean, repair, riders, carry, History, facing, spin, turn, norm, tucked, clash, inSight } from '../layout.js';
import { Grid, mergeLines, sliceTri, cutsOff } from '../nav.js';
const near = (a, b, t, m) => assert.ok(Math.abs(a - b) <= t, `${m}: ${a} vs ${b}`);
const R = (X, Y, w, d, rot = 0, t = 3, h = 0, place = 'floor') => rect({ X, Y, w, d, t, h, rot }, place);
const wall = (x0, y0, x1, y1, nx, ny, id, h0 = 0, h1 = 8) => ({ x0, y0, x1, y1, nx, ny, id, h0, h1 });
// directions: the front looks along (0,-1) at rot 0
near(facing(0, -1), 0, 1e-9, 'front'); near(facing(1, 0), 90, 1e-9, 'front north at 90'); for (const a of [0, 30, 135, 270]) { const f = spin(0, -1, a); near(norm(facing(...f) - a + 180) - 180, 0, 1e-6, 'facing inverts spin'); } near(turn(350, 10), 20, 1e-9, 'turn');
// a wall item hangs from its back edge
{ const r = R(5, 0, 2, .2, 180, 3, 5, 'wall'); near(r.Y, .1, 1e-9, 'wall item sits in front of the wall'); near(r.h0, 3.5, 1e-9, 'centred height'); }
assert.ok(overlap(R(0, 0, 4, 4), R(3.5, 0, 4, 4)) && !overlap(R(0, 0, 4, 4), R(4, 0, 4, 4)) && !overlap(R(0, 0, 4, 4, 0, 1), R(0, 0, 4, 4, 0, 1, 2)), 'overlap in plan and height'); assert.ok(!overlap(R(0, 0, 4, 4, 45), R(3.6, 3.6, 2, 2, 45)), 'diagonal pieces');
// room 12 x 10, walls facing in
const room = [wall(0, 0, 12, 0, 0, 1, 'e'), wall(0, 10, 12, 10, 0, -1, 'w'), wall(0, 0, 0, 10, 1, 0, 's'), wall(12, 0, 12, 10, -1, 0, 'n')];
{ const st = {}, a = snapMove(R(5, 10 - 1.5 - .2, 7, 3), room, [], st, { grab: .3 }); near(a.dy, .18, .001, 'pulled to the wall, small gap left'); assert.equal(a.dx, 0); assert.equal(a.keys.length, 1);
  assert.equal(snapMove(R(5, 10 - 1.5 - .42, 7, 3), room, [], {}, { grab: .3 }).keys.length, 0, 'too far to grab'); assert.equal(snapMove(R(5, 10 - 1.5 - .42, 7, 3), room, [], st, { grab: .3 }).keys.length, 1, 'but it holds on once stuck'); assert.equal(snapMove(R(5, 10 - 1.5 - .6, 7, 3), room, [], st, { grab: .3 }).keys.length, 0, 'and lets go'); }
{ const a = snapMove(R(3.6, 8.4, 7, 3), room, [], {}, { grab: .3 }); assert.equal(a.keys.length, 2, 'corner takes both walls'); near(3.6 + a.dx, 3.52, .001, 'corner x'); }
{ const base = wall(0, 9.95, 12, 9.95, 0, -1, 'b', 0, .6), a = snapMove(R(5, 8.4, 7, 3), [...room, base], [], {}, { grab: .3 }); near(8.4 + a.dy + 1.5, 9.93, .001, 'baseboard stops it before the wall face'); }
{ const s = R(5, 8.5, 7, 3), a = snapMove(R(5.15, 5, 4, 2), [], [{ r: s, id: 'sofa' }], {}, { grab: .3 }); near(5.15 + a.dx, 5, .001, 'table centres on the sofa'); }
{ const a = snapMove(R(6, 5.2, 7, 3, 0), room, [], {}, { grab: .3 }); assert.deepEqual(a.keys, [], 'nothing near, nothing moves'); }
{ const w = toWall(3, 8, 7, 3, room, { reach: 4 }); near(w.Y, 8.48, .001, 'back to wall'); near(w.rot, 0, .001, 'front looks into the room'); near(w.X, 3.5, .001, 'kept inside the wall ends'); const n = toWall(11, 5, 2, 1, room, { reach: 4 }); near(n.rot, 270, .001, 'north wall: faces south'); }
{ const st = {}; let r = snapRot(17, st); assert.ok(r.snapped && r.rot === 15 && r.fresh); r = snapRot(20.5, st); assert.ok(r.snapped && !r.fresh, 'holds'); r = snapRot(22, st); assert.ok(!r.snapped && r.rot === 22); assert.equal(snapRot(-3, {}).rot, 0); }
{ const c = clearance(R(6, 8.5, 6, 3), room, [{ r: R(6, 4, 4, 2), id: 't' }]); near(c.w, 0, .01, 'west'); near(c.e, 2, .01, 'table in front'); near(c.n, 3, .01, 'north'); near(c.s, 3, .01, 'south'); }
{ const sw = [{ id: 'd', n: 'Bedroom door', x: 12, y: 2, w: 2.6, a0: Math.PI / 2, a1: Math.PI }]; assert.deepEqual(doorHits(R(10.8, 3.4, 1.5, 1.5), sw), ['Bedroom door']); assert.deepEqual(doorHits(R(5, 5, 2, 2), sw), []); assert.deepEqual(doorHits(R(10.8, 3.4, 1.5, 1.5, 0, .04), sw), [], 'a door clears a rug'); }
// saved form
{ const l = repair([{ id: 'a', item: 'x', X: 1.23456, Y: 2, rot: -90, junk: 1, slots: { f: 'm', g: null } }, { id: 'a', item: 'y', X: 1, Y: 1, on: 'a' }, { item: 'z', X: 'q', Y: 1 }, null, { box: { n: 'Piano', w: 5, d: 2, h: 4 }, X: 3, Y: 3 }]); assert.equal(l.length, 3); assert.deepEqual(l[0], { id: 'a', item: 'x', X: 1.235, Y: 2, rot: 270, slots: { f: 'm' } }); assert.notEqual(l[1].id, 'a'); assert.equal(l[1].on, 'a'); assert.deepEqual(clean(JSON.parse(JSON.stringify(l[2]))), l[2], 'round trip'); const loop = repair([{ id: 'p', item: 'x', X: 0, Y: 0, on: 'q' }, { id: 'q', item: 'x', X: 0, Y: 0, on: 'p' }]); assert.ok(!loop[0].on || !loop[1].on, 'loops are cut'); }
{ const l = [{ id: 't' }, { id: 'l', on: 't' }, { id: 'k', on: 'l' }, { id: 'z' }]; assert.deepEqual(riders(l, 't').map(q => q.id), ['l', 'k']); const c = carry({ X: 6, Y: 5, h: 2, rot: 0 }, { X: 5, Y: 5, h: 0, rot: 0 }, { X: 8, Y: 1, h: .5, rot: 90 }); near(c.X, 8, 1e-6, 'x'); near(c.Y, 2, 1e-6, 'y'); near(c.h, 2.5, 1e-6, 'h'); near(c.rot, 90, 1e-6, 'rot'); }
{ const h = new History(3); let s = []; const act = v => { h.begin(s); h.begin(s); s = [...s, v]; h.end(s); h.end(s); }; act(1); act(2); h.begin(s); h.end(s); assert.deepEqual(h.undo(s), [1], 'grouped, and an empty step is not kept'); s = [1]; assert.deepEqual(h.redo(s), [1, 2]); s = [1, 2]; act(3); act(4); act(5); assert.equal(h.past.length, 3); assert.ok(!h.canRedo); }
// slices and lines
{ const segs = []; for (const t of [[0, 0, 0, 4, 0, 0, 4, 0, 8], [0, 0, 0, 4, 0, 8, 0, 0, 8], [4, 0, 0, 6, 0, 0, 6, 0, 8], [4, 0, 0, 6, 0, 8, 4, 0, 8]]) sliceTri(t, [1, 3], segs, 'm'); const l = mergeLines(segs); assert.equal(l.length, 1); near(Math.abs(l[0].x1 - l[0].x0), 6, .01, 'joined'); near(Math.abs(l[0].ny), 1, 1e-6, 'normal'); }
// walking: two rooms joined by a 3 ft doorway
{ const g = new Grid(0, 0, 20, 10, .25); g.line(0, 0, 20, 0); g.line(0, 10, 20, 10); g.line(0, 0, 0, 10); g.line(20, 0, 20, 10); g.line(10, 0, 10, 3.5); g.line(10, 6.6, 10, 10); const f = g.grow(.6), p = f.path([2, 9], [18, 9]); assert.ok(p && p.length >= 3, 'path through the door'); for (let i = 1; i < p.length; i++) assert.ok(f.clear(p[i - 1], p[i]), 'straight legs are clear'); near(g.distance()[g.ix(5, 5)], 4.9, .3, 'distance');
  assert.equal(cutsOff(g, R(5, 8, 6, 3)), 0, 'a sofa by the wall is fine'); assert.ok(cutsOff(g, R(8.6, 5, 2, 2)) > 40, 'a chair in the doorway cuts the room off'); const b = g.copy(); b.rect(R(10, 5, 1, 3.4)); assert.equal(b.grow(.6).path([2, 5], [18, 5]), null, 'blocked'); }


{ const t = R(5, 5, 6, 3), T = { cat: 'tables', id: 't' }, C = { cat: 'chairs', id: 'c' }; assert.ok(tucked(R(5, 3.2, 1.6, 1.7), C, t, T), 'tucked in'); assert.ok(!tucked(R(5, 5, 1.6, 1.7), C, t, T), 'in the middle of the table is not'); assert.ok(!tucked(R(5, 3.2, 1.6, 1.7), { cat: 'plants', id: 'p' }, t, T)); assert.deepEqual(clean({ item: 'x', X: 1, Y: 1, real: { n: 'A', w: 84, d: '37', bad: 1 } }).real, { w: 84, d: 37, n: 'A' }); }
{ const L = { id: 'sectional-right', w: 104, d: 64, cat: 'sofas' }, C = { id: 'c', w: 36, d: 24, cat: 'tables' }, sofa = R(10, 10, 104 / 12, 64 / 12); assert.ok(!clash(sofa, L, R(8.6, 8.3, 3, 1.7), C), 'coffee table in the open corner of an L'); assert.ok(clash(sofa, L, R(12.5, 8.3, 3, 1.7), C), 'but not in the chaise'); assert.ok(clash(sofa, { ...L, id: 'x' }, R(8.6, 8.3, 3, 1.7), C)); }
{ const a = snapMove(R(5, 9.6, 7, 3), room, [], {}, { grab: .3, solid: true }); near(9.6 + a.dy, 8.48, .001, 'a wall pushes back'); }
{ const door = [wall(10, 0, 10, 4, 1, 0, 'a'), wall(10, 7, 10, 12, 1, 0, 'b')]; assert.ok(inSight(5, 5.5, R(15, 5.5, 2, 2), door) && !inSight(5, 5.5, R(12, 1.5, 2, 2), door) && inSight(5, 2, R(5.5, 2, 2, 2), door), 'seen through the doorway only'); }
console.log('layout ok');
// ids from a file go into page markup: anything odd gets a new one, and an odd item name is dropped
{ const l = repair([{ id: '"><img>', item: 'sofa', X: 1, Y: 1 }, { item: 'sofa', X: 1, Y: 1 }, { id: 'a', item: '../x"', X: 1, Y: 1 }, { id: 'b', box: { n: 'B', w: 1, d: 1, h: 1 }, X: 1, Y: 1 }]); assert.equal(l.length, 3); assert.ok(l.every(q => /^[\w-]+$/.test(q.id))); }
