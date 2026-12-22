// The link to a view: camera, mode, light, finishes and the open page. Never notes, quotes or anything from the private file.
import { H, raw, roomOf } from './facts.js';
import { clamp } from './util.js';
import { MODES, LIGHTS } from './scene.js';
import { LAYERS } from './places/systems.js';
import { optOf } from './finishes.js';
import { placeOf, pageOf } from './registry.js';
const r3 = v => Array.isArray(v) ? v.map(r3) : typeof v === 'number' ? +v.toFixed(3) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, r3(x)])) : v;
const SAFE = { room: a => !!roomOf(a), comp: a => Object.hasOwn(H.C, a || ''), emg: a => H.emergency.some(e => e.id === a), task: a => H.tasks.some(t => t.id === a), issue: a => H.findings.some(f => f.id === a), page: a => !!pageOf(a) };
export function toHash(app) { const { st } = app, p = new URLSearchParams(); p.set('v', st.mode); const pose = app.eng('pose'); if (pose) p.set('p', JSON.stringify(r3(pose))); if (st.room) p.set('r', st.room);
  p.set('l', st.light.preset + ',' + st.light.lamps); if (st.sun) p.set('s', [st.sun.month, st.sun.day, st.sun.hour].join()); p.set('o', [+st.roof, +st.furn, +st.xray, st.cut ?? ''].join()); if (st.sys.length) p.set('y', st.sys.join());
  const f = Object.entries(st.finishes); if (f.length) p.set('f', f.map(x => x.join('~')).join()); const t = [...st.stack].reverse().find(x => SAFE[x.v] && SAFE[x.v](x.a)); if (t) p.set('i', t.v + ':' + t.a); p.set('t', st.place + ':' + (st.sub[st.place] || '')); return p.toString(); }
export function fromHash(app) { if (location.hash.length < 3 || location.hash.startsWith('#fl=')) return false; /* #fl= is a shared furniture layout; furnish.js reads it */ const { st } = app; try { const p = new URLSearchParams(location.hash.slice(1)), g = k => p.get(k) || '';
  if (MODES.some(m => m[0] === g('v'))) st.mode = g('v'); if (raw(g('r'))) st.room = g('r'); const l = g('l').split(','); if (LIGHTS[l[0]]) st.light = { preset: l[0], lamps: clamp(+l[1] || 0, 0, 1) };
  const s = g('s').split(',').map(Number); st.sun = s.length === 3 && s[0] >= 1 && s[0] <= 12 && s[1] >= 1 && s[1] <= 31 && s[2] >= 0 && s[2] < 24 ? { month: s[0], day: s[1], hour: s[2] } : null;
  if (p.has('o')) { const o = g('o').split(','); st.roof = o[0] === '1'; st.furn = o[1] !== '0'; st.xray = o[2] === '1'; st.cut = o[3] ? clamp(+o[3] || 14, 1, 14) : null; } st.sys = g('y').split(',').filter(k => LAYERS.some(x => x[0] === k));
  st.finishes = {}; g('f').split(',').forEach(x => { const [k, id] = x.split('~'); if (k && Object.hasOwn(H.swaps, k.split(':')[0]) && (!k.includes(':') || raw(k.split(':')[1])) && optOf(k, id)) st.finishes[k] = id; });
  const [pl, su] = g('t').split(':'), P = placeOf(pl); if (P) { st.place = pl; if (su && ((P.subs || []).some(x => x.id === su))) st.sub[pl] = su; }
  const [v, a] = g('i').split(':'); st.stack = SAFE[v] && SAFE[v](a) ? [{ v, a }] : []; let pose = null; try { pose = JSON.parse(g('p')); } catch (e) { /* no camera in the link */ } return { pose }; } catch (e) { return false; } }
