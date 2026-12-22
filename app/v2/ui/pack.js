// The private file: checked, summed up, kept in this browser. Its contents are never written to any file of this app.
import { store } from './store.js';
import { TRADES } from './trades.js';
import { SEVS } from './model.js';
const obj = x => !!x && typeof x === 'object' && !Array.isArray(x), str = (x, n = 3000) => typeof x === 'string' ? x.slice(0, n) : '', okId = x => typeof x === 'string' && /^[\w.-]{1,90}$/.test(x) && !/^__/.test(x);
const date = x => /^\d{4}-\d\d-\d\d$/.test(x) ? x : '', arr = x => Array.isArray(x) ? x : [], n = x => Number.isFinite(x) ? x : null;
export const isPack = o => obj(o) && o.app === '514-key-ct' && o.kind === 'private-pack';
// Returns { pack, skipped } or throws with a sentence the owner can act on.
export function readPack(o, H) {
  if (!isPack(o)) throw new Error('This is not an inspection file for this house.');
  if (o.v > 1) throw new Error('This file is newer than the app. Reload the page and try again.');
  let skipped = 0; const got = new Set(), sys = new Set(H.systems.map(s => s.id));
  const issues = arr(o.issues).map(i => { if (!obj(i) || !okId(i.id) || !str(i.t) || got.has(i.id)) { skipped++; return null; } got.add(i.id); const c = obj(i.cost) && (n(i.cost.lo) != null || n(i.cost.hi) != null) ? { lo: n(i.cost.lo) ?? n(i.cost.hi), hi: n(i.cost.hi) ?? n(i.cost.lo), src: str(i.cost.src, 300), note: str(i.cost.note, 600) } : null;
    const refs = [...arr(i.refs), i.ref].map(x => str(x, 200)).filter(Boolean);
    return { id: /^i-/.test(i.id) ? i.id : 'i-' + i.id, refs: [...new Set(refs)], t: str(i.t, 200), sys: sys.has(i.sys) ? i.sys : null, c: Object.hasOwn(H.C, i.c || '') ? i.c : null, room: H.rooms.some(r => r[0] === i.room) ? i.room : null, at: Array.isArray(i.at) && i.at.length === 3 && i.at.every(Number.isFinite) ? i.at : null, atSure: ['seen', 'likely', 'unknown'].includes(i.atSure) ? i.atSure : 'unknown',
      sev: SEVS.some(s => s.id === i.sev) ? i.sev : 3, why: str(i.why), do: str(i.do), trade: TRADES[i.trade] ? i.trade : null, diy: !!i.diy, safety: !!i.safety, cost: c, group: okId(i.group) ? i.group : null, links: arr(i.links).filter(x => /^F\d+$/.test(x)), photo: str(i.photo, 400), say: str(i.say, 300), scope: str(i.scope, 600), costNote: str(i.costNote, 600), stop: str(i.stop, 300), ask: arr(i.ask).map(x => str(x, 300)).filter(Boolean) }; }).filter(Boolean);
  const comps = {}; if (obj(o.comps)) for (const k in o.comps) if (Object.hasOwn(H.C, k) && obj(o.comps[k])) comps[k] = { specs: arr(o.comps[k].specs).filter(Array.isArray).map(s => [str(s[0], 80), str(s[1], 400), str(s[2], 60)]).filter(s => s[0]), yr: n(o.comps[k].yr) };
  const pairs = x => arr(x).filter(Array.isArray).map(s => [str(s[0], 80), str(s[1], 400), str(s[2], 60)]).filter(s => s[0] && s[1]);
  const emergency = {}; if (obj(o.emergency)) for (const e of H.emergency) { const x = o.emergency[e.id]; if (obj(x)) emergency[e.id] = { ...(str(x.where) ? { where: str(x.where, 400) } : {}), ...(str(x.how) ? { how: str(x.how, 800) } : {}), ...(Array.isArray(x.at) && x.at.length === 3 && x.at.every(Number.isFinite) ? { at: x.at } : {}), ...(['seen', 'est', 'find'].includes(x.conf) ? { conf: x.conf } : {}) }; }
  const list = x => arr(x).map(y => typeof y === 'string' ? y.slice(0, 600) : obj(y) ? { who: str(y.who, 80), t: str(y.t, 600) } : null).filter(Boolean);
  return { skipped, pack: { app: o.app, kind: o.kind, v: 1, made: date(o.made), sources: arr(o.sources).filter(obj).map(s => ({ id: str(s.id, 40), n: str(s.n, 200), d: date(s.d), by: str(s.by, 200) })), issues, comps, emergency, facts: pairs(o.facts), jobs: arr(o.jobs).filter(j => obj(j) && okId(j.id)).map(j => ({ id: j.id, n: str(j.n, 100), trade: TRADES[j.trade] ? j.trade : null, why: str(j.why, 600) })),
    answers: arr(o.answers).filter(a => obj(a) && /^F\d+$/.test(a.f)).map(a => ({ f: a.f, st: ['settled', 'worse', 'same'].includes(a.st) ? a.st : 'same', t: str(a.t, 1000) })), good: list(o.good).filter(x => typeof x === 'string'), watch: list(o.watch), asks: list(o.asks) } };
}
export function packSummary(p) { return { made: p.made, sources: p.sources, issues: p.issues.length, sev: SEVS.map(s => p.issues.filter(i => i.sev === s.id).length), safety: p.issues.filter(i => i.safety).length, parts: Object.keys(p.comps).length, answers: p.answers.length, good: p.good.length, asks: p.asks.length, stops: p.issues.filter(i => i.stop).length, emergency: Object.keys(p.emergency || {}).length }; }
export const sourceName = (p, ref) => { const s = p && p.sources.find(x => ref && (ref === x.id || ref.startsWith(x.id + ' ') || ref.startsWith(x.id + ':') || ref.startsWith(x.id + '#') || ref.startsWith(x.id + '-') || ref.startsWith(x.id + '/'))); return s ? { n: s.n || s.id, d: s.d, by: s.by, item: ref.slice(s.id.length).replace(/^[\s:#/-]+/, '') } : ref ? { n: ref, item: '' } : null; };
export const usePack = p => store.setPack(p);
