// Everything derived from window.HOUSE: where a fact comes from, age, life left, due dates. No new facts here.
import { esc, money } from './util.js';
export const H = window.HOUSE;
// Parts come through here so that what the owner or the inspection file knows wins over the public data. main.js plugs in the model.
let source = id => H.C[id]; export const setPartSource = f => { source = f; }; export const C = id => source(id);
export const NOW = (() => { const d = new Date(); return d.getFullYear() + d.getMonth() / 12 + d.getDate() / 372; })();

const PV = {
  record: ['Record', 'From a public record such as a permit, deed or tax bill'],
  seen: ['Seen', 'Visible in the walkthrough video or listing photos'],
  own: ['You', 'You wrote it down here'],
  pack: ['Report', 'From the inspection file you opened'],
  reported: ['Reported', 'Something you were told; not checked'],
  listing: ['Listing', 'From the 2026 listing; not a public record'],
  guess: ['Guess', 'An estimate: typical for the era or inferred from how it looks'],
  unknown: ['Unknown', 'Nothing found yet']
};
export const pv = k => { const p = PV[k] || PV.unknown; return `<span class="pv pv-${k}" title="${p[1]}">${p[0]}</span>`; };
export const PV_KEY = Object.keys(PV).filter(k => k !== 'unknown').map(k => `<li>${pv(k)}<span>${PV[k][1]}</span></li>`).join('');

export function dateBasis(c) {
  if (c.basis) return c.basis;
  const b = c.yb || '';
  if (c.y == null && !/^Conflict/.test(b)) return 'unknown';
  if (/^Conflict/.test(b)) return 'reported';
  if (/^(Permit|County record|Original, permit)/.test(b)) return 'record';
  if (/^Listing says/.test(b)) return 'listing';
  return 'guess';
}
export function whatBasis(c) {
  if (c.conf === 'seen') return 'seen';
  if (c.conf === 'est') return 'guess';
  return dateBasis(c) === 'record' ? 'record' : 'listing';
}
export function life(id) {
  const c = C(id);
  if (!c) return null;
  if (c.y == null || !c.life) return { s: 'unknown', short: c.y == null ? 'Age unknown' : 'No life figure', c };
  const age = Math.max(0, Math.round(NOW - c.y)), a = Math.round(c.y + c.life[0] - NOW), b = Math.round(c.y + c.life[1] - NOW);
  const s = b < 0 ? 'past' : a <= 0 ? 'due' : 'ok';
  const short = s === 'past' ? 'Past typical life' : s === 'due' ? (b <= 0 ? 'At the end of typical life' : `Up to ${b} years left`) : a === b ? `About ${a} years left` : `${a} to ${b} years left`;
  return { s, short, age, a, b, c };
}
export const HEAT = { ok: '#4f8f6b', due: '#d19a2a', past: '#c04a3a', unknown: '#9aa5ab' };
export const lifeRange = l => !l ? '' : l[0] === l[1] ? `about ${l[0]} years` : `${l[0]} to ${l[1]} years`;
export function lifeBar(id) {
  const L = life(id); if (!L || L.s === 'unknown') return '';
  const c = L.c, max = Math.max(c.life[1], L.age) * 1.06, p = v => (v / max * 100).toFixed(1);
  return `<div class="life ${L.s}" role="img" aria-label="${L.age} years old, typical life ${lifeRange(c.life)}"><i class="rng" style="left:${p(c.life[0])}%;width:${Math.max(1.5, p(c.life[1]) - p(c.life[0]))}%"></i><i class="age" style="width:${p(L.age)}%"></i></div>`;
}
export const factBasis = f => /listing/i.test(f[1]) ? 'listing' : 'record'; // reference facts: house/property.md marks the rest as Record
const SRC = { permit: ['record', "Based on the 2018 permit for this house"], national: ['guess', 'Published national range'], rough: ['guess', 'Rough trade estimate, not sourced'] };
export function costLine(id) {
  const k = id && H.cost[id]; if (!k) return '';
  return `<p class="cost"><b>${money(k.lo)} to ${money(k.hi)}</b></p><p class="basis">${SRC[k.src][1]}. ${esc(k.note || '')}</p>`;
}
export const costShort = id => { const k = id && H.cost[id]; if (!k) return ''; const f = n => n >= 1000 ? (n / 1000).toFixed(n % 1000 ? 1 : 0) + 'k' : n; return `$${f(k.lo)} to $${f(k.hi)}`; };

// Split "Verified: a. Observed: b." into separately marked lines.
const EV = { Verified: 'record', Observed: 'seen', Reported: 'reported', Estimated: 'guess', Assumed: 'guess' };
export function evidence(t) {
  const parts = t.split(/(?=\b(?:Verified|Observed|Reported|Estimated|Assumed)\b(?::| from| in| original| by))/).map(s => s.trim()).filter(Boolean);
  return parts.map(s => {
    const m = s.match(/^(Verified|Observed|Reported|Estimated|Assumed)(?: by you)?(:?)\s*/); if (!m) return '<li><span></span><span>' + esc(s) + '</span></li>';
    let r = m[2] ? s.slice(m[0].length) : s; r = r.charAt(0).toUpperCase() + r.slice(1);
    return `<li>${pv(EV[m[1]])}<span>${esc(r)}</span></li>`;
  }).join('');
}

// Rooms people think in, each made of one or more data rooms.
export const ROOMS = [
  ['foyer', 'Foyer', 'Foyer', ['foyer', 'foyer2']], ['living', 'Living room', 'Living', ['living']], ['dining', 'Dining room', 'Dining', ['dining']],
  ['kitchen', 'Kitchen and nook', 'Kitchen', ['kitchen']], ['gallery', 'Gallery', 'Gallery', ['gallery']], ['family', 'Family room', 'Family', ['family']],
  ['primary', 'Primary bedroom', 'Primary', ['primary', 'bay']], ['showerA', 'Primary shower bath', 'Shower', ['showerA', 'showerB']],
  ['wic', 'Primary walk-in closet', 'Closet', ['wic']], ['tubbathA', 'Primary tub bath', 'Tub', ['tubbathA', 'tubbathB']],
  ['bed2', 'Bedroom 2', 'Bed 2', ['bed2']], ['bath3', 'Bath 3', 'Bath 3', ['bath3']], ['bed3', 'Bedroom 3', 'Bed 3', ['bed3']],
  ['bed4', 'Bedroom 4', 'Bed 4', ['bed4']], ['bath4', 'Bath 4 (pool bath)', 'Bath 4', ['bath4']], ['hall', 'South wing hall', 'Hall', ['hall', 'hall2']],
  ['laundry', 'Laundry', 'Laundry', ['laundry']], ['garage', 'Garage', 'Garage', ['garage', 'garage2']]
].map(([id, n, short, parts]) => ({ id, n, short, parts }));
export const raw = id => H.rooms.find(r => r[0] === id);
export const roomOf = id => ROOMS.find(r => r.id === id || r.parts.includes(id));
export const roomName = id => { const r = roomOf(id); if (r) return r.n; const q = raw(id); return q ? q[1] : ''; };
export function roomSize(id) { const r = raw(roomOf(id) ? roomOf(id).id : id); if (!r) return null; return { w: r[3] - r[2], d: r[5] - r[4], h: r[7], floor: r[6], note: r[8] || '' }; }
export const sizeText = id => { const z = roomSize(id); return z ? `${Math.round(z.w)} by ${Math.round(z.d)} ft` : ''; };

// Plainer names than the data uses.
const SYSN = { site: 'Yard, fence and driveway', ext: 'Outside of the house', int: 'Rooms and finishes', struct: 'Slab, walls and framing' };
export const sysName = id => SYSN[id] || (H.systems.find(s => s.id === id) || {}).n || '';
export const systemOf = id => H.systems.find(s => s.c.includes(id));
// Parts spread over the whole house: show the whole view rather than zooming to one spot.
export const BROAD = new Set(['shingle', 'truss', 'soffit', 'stucco', 'xpaint', 'window', 'duct', 'pex', 'dwv', 'wire', 'slab', 'block', 'framing', 'tile', 'carpet', 'ipaint', 'idoor', 'trim', 'lights', 'fence', 'drive', 'toilet', 'vanity', 'poolpipe', 'deck', 'cage', 'lanai', 'alarm']);
export const INSIDE = new Set(['ah', 'wh', 'panel', 'manifold', 'firebox', 'opener', 'duct', 'pex', 'dwv', 'wire', 'alarm', 'framing', ...H.systems.find(s => s.id === 'int').c]);

export function nextDue(t, done) {
  const last = done && done.length ? done[done.length - 1] : null;
  if (last) { const d = new Date(last + 'T12:00'); if (t.every < 1) d.setDate(d.getDate() + Math.round(t.every * 28)); else { const day = d.getDate(); d.setDate(1); d.setMonth(d.getMonth() + t.every); d.setDate(Math.min(day, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate())); } return d; }   // done January 31, monthly: due February 28, not March 3
  if (t.season) { const n = new Date(), d = new Date(n.getFullYear(), t.season - 1, 1, 12); if (d.getMonth() < n.getMonth()) d.setFullYear(d.getFullYear() + 1); return d; }
  return null;
}
export const everyText = m => m < 1 ? 'Every week' : m === 1 ? 'Every month' : m < 12 ? `Every ${m} months` : m === 12 ? 'Once a year' : `Every ${m / 12} years`;
