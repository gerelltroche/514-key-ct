// Skeleton, poses and gait. No drawing here, so it runs in node. Frame: x = the dog's left, y = up, z = forward; feet; angles in the pose tables are degrees, "pitch" up is positive.
import { T, V3, clamp, lerp, smooth } from './util.js';
const Q = T.Quaternion, D = Math.PI / 180, X = new V3(1, 0, 0), LEGS = ['HL', 'FL', 'HR', 'FR'];
/** One pose is one list of numbers, so any two can be mixed. */
export const KEYS = ['hx', 'hy', 'hz', 'hp', 'hw', 'hr', 'sp', 'sw', 'sr', 'np', 'nw', 'lp', 'lw', 'lr', 'tp', 'tc', 'ts', 'jaw', 'lid', 'ear', 'arch', 'tl', ...LEGS.flatMap(l => ['x', 'y', 'z', 'pit', 'hk', 'ab', 'yaw'].map(k => l + k))], K = Object.fromEntries(KEYS.map((k, i) => [k, i]));
/* hips x y z, pitch, yaw, roll | spine pitch, yaw, roll spread over three joints | neck pitch, yaw | where the head looks: pitch, yaw, roll in the root's frame | tail lift, curl, side |
   jaw, lids, ear flop | arch of the back | tl: feet roll with a body lying on its side | per leg: paw x y z, paw pitch, pastern or hock pitch, how far the leg turns out, toe direction */
const eul = (p, w, r, o = new Q()) => o.setFromEuler(new T.Euler(-p, w, r, 'YXZ'));

export class Rig {
  constructor(id, meta) {
    this.id = id; this.meta = meta; this.at = {}; this.par = {}; meta.joints.forEach(([n, p, a]) => { this.at[n] = new V3(...a); this.par[n] = p < 0 ? null : meta.joints[p][0]; }); this.names = meta.joints.map(j => j[0]); this.q = {}; this.w = {}; this.p = {}; for (const n of this.names) { this.q[n] = new Q(); this.w[n] = new Q(); this.p[n] = this.at[n].clone(); }
    this.off = {}; for (const n of this.names) this.off[n] = this.par[n] ? this.at[n].clone().sub(this.at[this.par[n]]) : new V3(); this.pose = null; this.err = 0; this.slide = { L: new V3(), R: new V3() };
    const a = this.at, P = new Float64Array(KEYS.length), s = (k, v) => { P[K[k]] = v; }; s('hy', a.hips.y); s('hz', a.hips.z); for (const l of LEGS) { const q = a['paw' + l]; s(l + 'x', q.x); s(l + 'y', q.y); s(l + 'z', q.z); } this.rest = P; this.poses = makePoses(this);
  }
  /** World turn and place of a joint from its parent, given its own turn. */
  set(n, q) { const p = this.par[n]; this.w[n].copy(p ? this.w[p] : new Q()).multiply(q); this.q[n].copy(q); this.place(n); }
  setW(n, w) { const p = this.par[n]; this.w[n].copy(w); this.q[n].copy(this.w[p]).invert().multiply(w); this.place(n); }
  place(n) { const p = this.par[n]; this.p[n].copy(this.off[n]); const sd = n[3]; if (n.startsWith('arm')) this.p[n].add(this.slide[sd]); if (p) this.p[n].applyQuaternion(this.w[p]).add(this.p[p]); }
  /** Pose numbers to joints. x: live extras {breath, wag, wag2, ears:{L:[p,r],R:[p,r]}} in radians. */
  solve(P, x = {}) {
    const g = k => P[K[k]], d = k => P[K[k]] * D, t = this._q ||= new Q(); this.err = 0; this.set('root', t.identity()); this.w.hips.copy(eul(d('hp'), d('hw'), d('hr'))); this.q.hips.copy(this.w.hips); this.p.hips.set(g('hx'), g('hy'), g('hz'));
    const sp = d('sp') / 3, ar = d('arch'), sw = d('sw') / 3, sr = d('sr') / 3; this.set('spine1', eul(sp + ar, sw, sr, t)); this.set('spine2', eul(sp, sw, sr, t)); this.set('chest', eul(sp - ar + (x.breath || 0) * .3, sw, sr, t));
    const np = d('np') / 2, nw = d('nw') / 2; this.set('neck1', eul(np, nw, 0, t)); this.set('neck2', eul(np, nw, 0, t));
    this.setW('head', eul(d('lp'), d('lw'), d('lr'), t).clone()); this.set('jaw', eul(-d('jaw'), 0, 0, t));
    const tw = (x.wag || 0), ts = d('ts'), tp = d('tp'), tc = d('tc'); this.set('tail1', eul(-tp, ts * .3 + tw * .3, tw * .55, t)); this.set('tail2', eul(-tc, ts * .35 + tw * .15, ts * .4 + tw * .5, t)); this.set('tail3', eul(-tc, ts * .4, ts * .5 + tw * .5, t)); this.set('tail4', eul(-tc, ts * .4, ts * .5 + tw * .4, t));
    // ears hang: turn them back toward straight down as the head tips, but never into the skull
    const up = this._v ||= new V3(); for (const s of ['L', 'R']) { const k = s === 'L' ? 1 : -1, ex = (x.ears && x.ears[s]) || [0, 0]; up.set(0, -1, 0).applyQuaternion(t.copy(this.w.head).invert()); const pit = clamp(Math.atan2(-up.z, -up.y), -1.25, 1.25) * .8, rol = clamp(Math.atan2(up.x * k, -up.y), -.12, 1.3) * .8; this.set('ear' + s + '1', eul(pit * .75 + ex[0], 0, k * (rol * .7 + ex[1] + d('ear')), new Q())); this.set('ear' + s + '2', eul(pit * .3 + ex[0] * .8, 0, k * (rol * .35 + ex[1] * .8), new Q())); }
    for (const l of LEGS) this.leg(l, g, d); this.pose = P; return this; }
  leg(l, g, d) {
    const F = l[0] === 'F', s = l[1], [A, B, C, E] = F ? ['arm' + s, 'fore' + s, 'hand' + s, 'pawF' + s] : ['thigh' + s, 'shin' + s, 'hock' + s, 'pawH' + s], body = F ? 'chest' : 'hips', a = this.at, side = s === 'L' ? 1 : -1; const T0 = this._t ||= new V3(), dir = this._d ||= new V3(), h = this._h ||= new V3(), b = this._b ||= new V3(), kn = this._k ||= new V3(), qq = this._r ||= new Q();
    const paw = new V3(g(l + 'x'), g(l + 'y'), g(l + 'z')), yaw = d(l + 'yaw'), pasW = eul(d(l + 'hk'), yaw, 0), lift = eul(d(l + 'pit'), yaw, 0); const tl = d('tl'); if (tl) { const z = eul(0, 0, tl); pasW.premultiply(z); lift.premultiply(z); }
    if (F) { // the shoulder blade glides with the leg
      const sl = this.slide[s]; sl.set(0, 0, 0); this.place(A); const dz = clamp((paw.z - this.p[A].z - (a[E].z - a[A].z)) * .3, -.11 * a.hips.y, .11 * a.hips.y); sl.set(0, 0, dz); }
    this.place(A); const top = this.p[A]; T0.copy(a[C]).sub(a[E]).applyQuaternion(pasW).add(paw);
    const l1 = a[A].distanceTo(a[B]), l2 = a[B].distanceTo(a[C]); dir.copy(T0).sub(top); let L = dir.length(); const max = (l1 + l2) * .998, min = Math.abs(l1 - l2) + .02; if (L > max || L < min) { this.err = Math.max(this.err, L > max ? L - max : min - L); L = clamp(L, min, max); } dir.normalize(); T0.copy(top).addScaledVector(dir, L);
    h.copy(X).applyQuaternion(this.w[body]); const ab = d(l + 'ab') * side; if (ab) h.applyAxisAngle(dir, ab * (F ? 1 : -1)); h.addScaledVector(dir, -h.dot(dir)).normalize(); const u = (l1 * l1 + L * L - l2 * l2) / (2 * L), v = Math.sqrt(Math.max(0, l1 * l1 - u * u)); b.crossVectors(h, dir).multiplyScalar(F ? 1 : -1); kn.copy(top).addScaledVector(dir, u).addScaledVector(b, v);
    const turn = (n, from, to, r0) => { const f = r0.clone().normalize(), t = to.clone().sub(from).normalize(), hx = X.clone().addScaledVector(f, -f.x).normalize(), M = new T.Matrix4().makeBasis(h, t, new V3().crossVectors(h, t)), N = new T.Matrix4().makeBasis(hx, f, new V3().crossVectors(hx, f)).transpose(); return new Q().setFromRotationMatrix(M.multiply(N)); };
    this.setW(A, turn(A, top, kn, a[B].clone().sub(a[A]))); this.setW(B, turn(B, kn, T0, a[C].clone().sub(a[B]))); this.setW(C, pasW); this.setW(E, lift); }
}
export const mixPose = (a, b, t, o = new Float64Array(a.length)) => { for (let i = 0; i < a.length; i++) o[i] = a[i] + (b[i] - a[i]) * t; return o; };

/** Held poses. `front: dz` puts the front paws that far ahead of the shoulders once the body is placed. */
function makePoses(R) {
  const big = R.id === 'risa', a = R.at, S = a.hips.y, out = {}, rest = R.rest, tail = big ? { tp: -4, tc: -3, ts: 0 } : { tp: 16, tc: 44, ts: 26 }, neck = big ? { np: 6, lp: -6 } : { np: 4, lp: 2 };
  const mk = (name, o, base) => { const P = Float64Array.from(base || rest); for (const k in o) { if (k in K) P[K[k]] = o[k]; else if (k === 'F' || k === 'H') for (const s of 'LR') for (const q in o[k]) P[K[k + s + q]] = o[k][q] * (q === 'x' || q === 'yaw' ? (s === 'L' ? 1 : -1) : 1); }
    if (o.tall) { let a0 = 10, a1 = 88; for (let i = 0; i < 24; i++) { P[K.hp] = (a0 + a1) / 2; R.solve(P); if (R.p.armL.y < R.at.armL.y * o.tall) a0 = P[K.hp]; else a1 = P[K.hp]; } }   // sit up until the front legs are straight
    if (o.front != null) { R.solve(P); const z0 = o.keep != null ? P[K.hz] : 0; for (const s of 'LR') P[K['F' + s + 'z']] = R.at['arm' + s].z * 0 + R.p['arm' + s].z + o.front; if (o.keep) { const dz = rest[K.FLz] + o.keep - P[K.FLz]; P[K.hz] += dz; for (const l of LEGS) P[K[l + 'z']] += dz; } } return out[name] = P; };
  // turn the neck until the head joint sits at a point
  const aim = (P, x, y, z) => { let bp = P[K.np], bw = P[K.nw]; const f = (a, b) => { P[K.np] = a; P[K.nw] = b; R.solve(P); const h = R.p.head; return (h.x - x) ** 2 + (h.y - y) ** 2 + (h.z - z) ** 2 + (a * a + b * b) * 1e-7; }; let e = f(bp, bw); for (let s = 32; s > .5; s /= 2) for (let k = 0, go = true; go && k < 12; k++) { go = false; for (const [a, b] of [[s, 0], [-s, 0], [0, s], [0, -s]]) { const p = clamp(bp + a, -150, 60), w = clamp(bw + b, -120, 120), q = f(p, w); if (q < e) { e = q; bp = p; bw = w; go = true; } } } P[K.np] = bp; P[K.nw] = bw; R.solve(P); P.miss = Math.sqrt(e); return P; };
  mk('stand', { ...tail, ...neck });
  if (big) {
    mk('sit', { ...neck, tp: -38, tc: -8, hy: .43, hz: -.36, hp: 70, sp: -36, np: -10, tall: .985, front: -.16, keep: .0001, H: { x: .235, y: .10, z: .14, hk: 78, ab: 16, yaw: 14 }, F: { x: .17 } });
    mk('sphinx', { tp: -86, tc: -8, ts: 24, hy: .36, hz: -.40, hp: 6, hr: -20, sp: 6, sr: 18, np: 2, lp: -4, front: .66, F: { x: .20, y: .10, hk: 80, ab: 4 }, H: { x: .28, y: .10, z: -.36, hk: 84, ab: 75, yaw: 24 }, HRab: 28 });
    mk('rest', { np: -112, lp: -5, sp: -2, F: { x: .20 } }, out.sphinx);   // chin down on the paws
    mk('bow', { tp: -10, tc: -6, hy: 1.50, hz: -.50, hp: -33, sp: 12, np: 44, lp: 8, front: .52, F: { y: .07, hk: 62, x: .2 }, H: { z: -.86 } });
    mk('hindstretch', { hz: -.30, hy: 1.50, hp: 4, sp: 8, np: 12, lp: 14, HLz: -1.20, HLy: .15, HLhk: -52, HLpit: -60 }, out.stand);
    mk('sniff', { np: -82, lp: -52, sp: -10, hp: -2, tp: 4 }, out.stand);
  } else {
    mk('sit', { ...tail, ts: 20, ...neck, hy: .225, hz: -.17, hp: 40, sp: -16, np: -6, tall: .97, front: -.07, keep: .0001, H: { x: .165, y: .05, z: .09, hk: 72, ab: 22, yaw: 20 }, F: { x: .115 } });
    mk('sphinx', { tp: 34, tc: 40, ts: 40, hy: .215, hz: -.24, hp: 5, sp: 4, np: 6, lp: 0, front: .20, F: { x: .135, y: .048, hk: 66, ab: 6 }, H: { x: .205, y: .048, z: -.10, hk: 78, ab: 26, yaw: 18 } });
    mk('rest', { np: -66, lp: -4, sp: -4, F: { x: .155 } }, out.sphinx);
    mk('bow', { tp: 0, tc: 30, hy: .50, hz: -.27, hp: -26, sp: 10, np: 36, lp: 8, front: .19, F: { y: .047, hk: 58 }, H: { z: -.38 } });
    mk('hindstretch', { hz: -.17, hy: .48, np: 10, lp: 12, HLz: -.52, HLy: .07, HLhk: -46, HLpit: -50 }, out.stand);
    mk('sniff', { np: -58, lp: -46, sp: -8, tp: 24 }, out.stand);
  }
  const w = big ? { r: .235, fx: -.92, hx: -.98, fz: .52, hzz: -.80, hp: 78 } : { r: .195, fx: -.33, hx: -.36, fz: .27, hzz: -.42, hp: 78 }, wx = big ? .06 : .03;
  // flat out on the left side: the roll carries the legs with it
  const sideUp = big ? .36 : .17; mk('side', { tp: big ? -70 : 20, tc: big ? -8 : 24, ts: 0, hx: wx, hy: w.r, hz: -.36 * (big ? 1 : .6), hp: 0, hr: -82, sp: 0, sr: 0, np: big ? -66 : -16, nw: 0, lp: 0, lw: 0, lr: -84, tl: -82 });
  { const P = out.side; const z0 = P[K.hz]; for (const [l, x, y, z] of [['FL', w.fx, big ? .13 : .07, w.fz], ['FR', w.fx * .93, sideUp * .62, w.fz + .10 * S], ['HL', w.hx, big ? .12 : .07, z0 - .28 * S], ['HR', w.hx * .93, sideUp * .62, z0 - .12 * S]]) { P[K[l + 'x']] = x; P[K[l + 'y']] = y; P[K[l + 'z']] = z; } }
  // curled up: over on one hip, back bent round, chin on her own paws with the nose toward the tail
  mk('curl', big ? { tp: -84, tc: 0, ts: -58, hx: .16, hy: .35, hz: -.34, hp: 2, hw: 38, hr: -20, sp: -10, sw: -88, sr: 18, np: -112, nw: -20, lp: -4, lw: -104, lr: 0, lid: 1, HLx: .20, HLy: .10, HLz: -.06, HLhk: 84, HLab: -14, HLyaw: 4, HRx: -.24, HRy: .10, HRz: -.10, HRhk: 84, HRab: 26, HRyaw: -16 } : { tp: -20, tc: 30, ts: -70, hx: .05, hy: .20, hz: -.20, hp: 3, hw: 30, hr: -16, sp: -2, sw: -56, sr: 14, np: -60, nw: -30, lp: -3, lw: -88, lr: 0, lid: 1, HLx: .10, HLy: .05, HLz: -.02, HLhk: 78, HLab: 20, HLyaw: -10, HRx: -.17, HRy: .05, HRz: -.10, HRhk: 78, HRab: 24, HRyaw: -30 });
  { const P = out.curl, c = (P[K.hw] + P[K.sw]) * D, f = [Math.sin(c), Math.cos(c)], n = big ? .62 : .17; R.solve(P); const at = []; for (const s of 'LR') { const a = R.p['arm' + s], x = a.x + f[0] * n, z = a.z + f[1] * n; P[K['F' + s + 'x']] = x; P[K['F' + s + 'y']] = big ? .10 : .048; P[K['F' + s + 'z']] = z; P[K['F' + s + 'yaw']] = c / D; P[K['F' + s + 'hk']] = big ? 80 : 66; at.push(x, z); } const k = big ? .16 : .06; aim(P, (at[0] + at[2]) / 2 - f[0] * k + .1 * (big ? 1 : .3), big ? .33 : .24, (at[1] + at[3]) / 2 - f[1] * k); }
  aim(out.rest, ...(big ? [0, .33, 1.20] : [0, .245, .56]));
  out.scratch = Float64Array.from(out.sit); { const P = out.scratch, q = (k, v) => { P[K[k]] = v; }; q('hr', big ? -9 : -7); q('hw', 8); q('lr', big ? -26 : -20); q('lw', -16); q('np', big ? -26 : -16); q('HRx', -(big ? .30 : .17)); q('HRy', big ? .98 : .36); q('HRz', big ? .30 : .12); q('HRhk', 20); q('HRpit', 10); q('HRab', 30); }
  // a foot asked to go further than the leg allows goes as far as it can
  for (const n in out) for (let i = 0; i < 4; i++) { R.solve(out[n]); if (R.err < 1e-4) break; for (const l of LEGS) { const p = R.p['paw' + l]; out[n][K[l + 'x']] = p.x; out[n][K[l + 'y']] = Math.max(p.y, big ? .095 : .046); out[n][K[l + 'z']] = p.z; } }
  // the same rests on the other side
  for (const n of ['side', 'curl']) { const a = out[n], b = out[n + '2'] = Float64Array.from(a); for (const k of ['hx', 'hw', 'hr', 'sw', 'sr', 'nw', 'lw', 'lr', 'ts', 'tl']) b[K[k]] = -a[K[k]]; for (const l of LEGS) for (const k of ['x', 'y', 'z', 'pit', 'hk', 'ab', 'yaw']) b[K[l + k]] = a[K[l[0] + (l[1] === 'L' ? 'R' : 'L') + k]] * (k === 'x' || k === 'yaw' ? -1 : 1); }
  return out; }

/** Footfalls. Feet are planted in the world and only move while lifted, so they cannot slide. Order of a walk: left hind, left front, right hind, right front. */
export const GAIT = { mud: { walk: 1.05, slow: .6, trot: 2.3, len: [.38, .13], lift: .055, turn: 1.45, bob: .008, r: .33, far: .205 }, risa: { walk: 2.5, slow: 1.4, trot: 4.4, len: [1.0, .30], lift: .13, turn: 1.9, bob: .014, r: .62, far: .58 } };
export class Gait {
  constructor(id, rig) { this.g = GAIT[id]; this.rig = rig; this.ph = 0; this.k = 0; this.amp = 0; this.feet = LEGS.map((l, i) => ({ l, home: rig.at['paw' + l], x: 0, z: 0, h: 0, up: false, t: 0, fx: 0, fz: 0, o: [0, .25, .5, .75][i], o2: [0, .5, .5, 1][i] })); }
  world(r, h) { const c = Math.cos(r.a), s = Math.sin(r.a); return [r.x + h.x * c + h.z * s, r.z - h.x * s + h.z * c]; }
  plant(r) { for (const f of this.feet) { [f.x, f.z] = this.world(r, f.home); f.h = 0; f.up = false; } this.k = 0; this.amp = 0; }
  /** r: root {x,z,a}, v: forward speed, w: turn rate. Returns true while any foot still has to move. */
  step(dt, r, v, w) {
    const G = this.g, sp = Math.abs(v) + Math.abs(w) * G.r * .8, moving = sp > .02, trot = clamp((v - G.walk * 1.15) / (G.trot - G.walk * 1.15), 0, 1), stride = G.len[0] + G.len[1] * Math.min(v, G.trot), duty = lerp(.66, .44, trot); let T1 = clamp(stride / Math.max(sp, .05), .3, G.r > .5 ? 1.05 : .72); const rate = moving ? 1 / T1 : this.k ? this.k : 1 / T1; this.k = rate; this.trot = trot; this.duty = duty;
    const far = this.feet.map(f => { const [x, z] = this.world(r, f.home); return Math.hypot(x - f.x, z - f.z); }), eps = G.r * .06, busy = moving || this.feet.some(f => f.up) || far.some(q => q > eps); this.amp += ((moving ? 1 : 0) - this.amp) * Math.min(1, dt * 5); if (!busy) return this.amp > .01; this.ph = (this.ph + dt * rate) % 1;
    this.feet.forEach((f, i) => { const u = (this.ph + 1 - lerp(f.o, f.o2, trot) + 1) % 1, sw = u >= duty; if (!f.up && (far[i] > G.far || sw && u - duty < (1 - duty) * .5 && !f.done && (moving || far[i] > eps))) { f.up = true; f.t = 0; f.fx = f.x; f.fz = f.z; } if (!sw) f.done = false;
      if (f.up) { const t = f.t = Math.min(1, f.t + dt * rate / (1 - duty)); const left = (1 - t) * (1 - duty) / rate, ahead = moving ? left + duty / rate * .5 : left, a = r.a + w * ahead, am = r.a + w * ahead * .5, q = { x: r.x + Math.sin(am) * v * ahead, z: r.z + Math.cos(am) * v * ahead, a }, [tx, tz] = this.world(q, { x: f.home.x * (1 - .22 * trot), z: f.home.z }), e = smooth(t); f.x = lerp(f.fx, tx, e); f.z = lerp(f.fz, tz, e); const dist = Math.hypot(tx - f.fx, tz - f.fz); f.h = Math.sin(Math.PI * Math.pow(t, .8)) * G.lift * clamp(dist / (G.r * .5), .25, 1) * (1 + trot * .5); if (t >= 1) { f.up = false; f.done = sw; f.h = 0; } } }); return true; }
  /** Write the feet and the body's sway into a standing pose. */
  apply(P, r, v, w, bend) {
    const c = Math.cos(r.a), s = Math.sin(r.a), G = this.g, S = this.rig.at.hips.y, p2 = this.ph * Math.PI * 2, A = this.amp, tr = this.trot || 0; let mx = 0, mz = 0;
    for (const f of this.feet) { const dx = f.x - r.x, dz = f.z - r.z, x = dx * c - dz * s, z = dx * s + dz * c, sw = f.up ? Math.sin(Math.PI * f.t) : 0, k = Math.min(1, f.h / (G.lift * .6 + 1e-6)); P[K[f.l + 'x']] = x; P[K[f.l + 'y']] = f.home.y + f.h; P[K[f.l + 'z']] = z; const back = (f.home.z - z) / S, F = f.l[0] === 'F'; mx += x - f.home.x; mz += z - f.home.z;
      const push = f.up ? 0 : clamp(back * 1.6 - .12, 0, .8), roll = f.up && f.t < .35 ? (1 - f.t / .35) * .5 : 0; P[K[f.l + 'hk']] = F ? -clamp(back, -.4, .6) * 34 - 62 * sw * k : -clamp(back, -.4, .6) * 30 - 26 * sw * k; P[K[f.l + 'pit']] = -(push + roll) * (F ? 34 : 30) - 48 * sw * k * (F ? 1 : .8) + (f.up && f.t > .7 ? (f.t - .7) * 40 : 0); P[K[f.l + 'y']] += (push + roll) * .035 * S; }
    P[K.hx] += mx / 4 * .5; P[K.hz] += clamp(mz / 4, -.05, .05) * .4; P[K.hy] -= A * (.018 + .008 * tr) * S - A * lerp(G.bob, G.bob * 2.4, tr) * Math.cos(p2 * 2 + (tr > .5 ? 1.2 : 0)) * 1; P[K.hr] += A * 2.4 * Math.sin(p2) * (1 - tr * .5); P[K.hw] += A * 3 * Math.cos(p2) * (1 - tr * .5) - bend * 10; P[K.sw] += bend * 30 - A * 5 * Math.cos(p2) * (1 - tr * .5); P[K.sr] -= A * 4 * Math.sin(p2 + .6) * (1 - tr * .5); P[K.nw] += bend * 26; P[K.lw] += bend * 52; P[K.np] += A * (2.2 * Math.sin(p2 * 2 + .6) * (1 - tr)) + tr * A * 4; P[K.lp] += A * 1.2 * Math.sin(p2 * 2 + 1.1); return P; }
}
