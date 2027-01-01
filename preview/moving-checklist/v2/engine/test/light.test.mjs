// node app/v2/engine/test/light.test.mjs   How far lamp light reaches before a wall.
import assert from 'node:assert/strict'; import { reach } from '../itemlight.js';
const box = [[0, 0, 10, 0], [10, 0, 10, 8], [10, 8, 0, 8], [0, 8, 0, 0]].map(([x0, y0, x1, y1]) => ({ x0, y0, x1, y1 })), D = reach(4, 3, box, new Float32Array(512)), at = deg => D[Math.floor((((deg + 180) % 360 + 360) % 360) / 360 * 512)];
const near = (a, b) => assert.ok(Math.abs(a - b) < .06, a + ' vs ' + b); near(at(.2), 6); near(at(90.2), 5); near(at(179.9), 4); near(at(-89.8), 3); near(at(45), 5 * Math.SQRT2); assert.ok([...D].every(v => v < 60), 'closed room, no gaps at the corners');
const door = reach(4, 3, [...box.slice(0, 1), { x0: 10, y0: 0, x1: 10, y1: 2 }, { x0: 10, y0: 5, x1: 10, y1: 8 }, ...box.slice(2)], new Float32Array(512)); assert.equal(door[Math.floor(.5 * 512) + 1], 60, 'light goes out through the doorway'); console.log('light ok');
