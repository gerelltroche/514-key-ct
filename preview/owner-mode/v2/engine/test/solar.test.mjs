// node app/v2/engine/test/solar.test.mjs
import assert from 'node:assert/strict';
import { solar, isDST, sunDir } from '../solar.js';
const near = (a, b, tol, m) => assert.ok(Math.abs(a - b) <= tol, `${m}: ${a} vs ${b}`), hm = (h, m) => h + m / 60;
// Noon elevation must equal 90 - latitude + declination; rise and set are checked against published Orlando times.
const at = (month, day, hour, year = 2026) => solar({ month, day, hour, year });
let q = at(6, 21, 12); near(at(6, 21, q.noon).el, 90 - 28.544 + 23.436, .05, 'June noon'); near(at(6, 21, q.noon).az, 180, .5, 'June noon az');
q = at(12, 21, 12); near(at(12, 21, q.noon).el, 90 - 28.544 - 23.436, .06, 'December noon'); near(at(12, 21, q.noon).az, 180, .1, 'Dec noon az');
q = at(3, 20, 12); near(at(3, 20, q.noon).el, 90 - 28.544, .25, 'equinox noon'); near(at(3, 20, q.sunrise).az, 90, 1, 'equinox sunrise due east');
// Published Orlando almanac times (28.54 N, 81.38 W, so up to 1 min later than here).
q = at(6, 21, 12); near(q.sunrise, hm(6, 28), .05, 'Jun rise'); near(q.sunset, hm(20, 26), .05, 'Jun set');
q = at(12, 21, 12); near(q.sunrise, hm(7, 14), .05, 'Dec rise'); near(q.sunset, hm(17, 33), .05, 'Dec set');
near(at(6, 21, at(6, 21, 12).sunset).el, -.27, .35, 'sun on the horizon at sunset');
assert.ok(isDST(2026, 3, 8) && !isDST(2026, 3, 7) && isDST(2026, 10, 31) && !isDST(2026, 11, 1));
const m = at(9, 1, 9), d = sunDir(m.az, m.el); assert.ok(d[2] > .5, 'morning sun is east (+z), on the front door'); assert.ok(sunDir(at(9, 1, 18).az, at(9, 1, 18).el)[2] < -.5, 'evening sun is west, on the pool side');
near(Math.hypot(...d), 1, 1e-9, 'unit');
console.log('solar ok', at(12, 21, 9), at(6, 21, 19));
