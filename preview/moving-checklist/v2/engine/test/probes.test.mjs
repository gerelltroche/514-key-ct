// node app/v2/engine/test/probes.test.mjs   A room's reflections are never shown half filled: the missing levels are black, and so was every brass leg in the room.
import assert from 'node:assert/strict'; globalThis.self = globalThis; globalThis.window ||= globalThis;
const { Probes } = await import('../probes.js'); const { V3 } = await import('../util.js');
const P = Object.create(Probes.prototype), room = { id: 'den', pos: new V3(), min: new V3(-5, 0, -5), max: new V3(5, 9, 5), rt: null, epoch: -1, users: [{ envMap: 'fallback' }] };
Object.assign(P, { E: { withCaptureState: f => f(), scene: {} }, pf: { maxLod: 5, capture() {}, filter() {}, target: () => ({ texture: 'den' }) }, list: { den: room }, lanai: { epoch: 0, users: [], pos: new V3(), min: new V3(), max: new V3() }, sky: { texture: 'sky' }, epoch: 0, job: null });
for (let i = 0; i < 9; i++) P.step(new V3()); assert.equal(P.texFor(room), 'sky', 'half done: the fallback'); P.job = null;   // the light changed and the work was dropped
assert.equal(P.texFor(room), 'sky'); let n = 0; while (P.step(new V3()) && n++ < 50); assert.equal(P.texFor(room), 'den'); assert.equal(room.users[0].envMap, 'den'); console.log('probes ok');
