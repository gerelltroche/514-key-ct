// What this browser remembers: one JSON document, version 2 (tools/v2/OWNER.md section 7). Works in node too, for tests.
//
// Two people use this on two phones and swap backups, so every record remembers when each of its fields changed:
//   rec.ts = { field: milliseconds }, rec.by = { field: device }     d.ts['facts:Paint colors'] = milliseconds, for plain maps     d.gone['people:abc'] = when it was deleted
// merge() takes the newer value field by field, adds up lists (log, quotes, photos, dates done), and reports anything both sides changed.
// Change data through the helpers below (setIssue, put, remove, setMap ...). They stamp the time and save.
const KEY = 'kc514.v2owner', OLD = 'kc514.twin', OLDER = 'kc514.v2', PACK = 'kc514.pack', LOCAL = 'kc514.local';
export const LISTS = ['mine', 'people', 'jobs', 'layouts', 'work', 'chores'];
export const MAPS = ['facts', 'found', 'finishes'];
export const blank = () => ({ v: 2, issues: {}, mine: [], people: [], jobs: [], layouts: [], layout: null, dogs: {}, work: [], chores: [], parts: {}, tasks: {}, facts: {}, found: {}, checks: {}, finishes: {}, boxes: [], ts: {}, by: {}, gone: {}, seen: {} });

// ---------- checking what comes in, so a damaged or strange file cannot break the page
const obj = x => !!x && typeof x === 'object' && !Array.isArray(x);
const str = (x, n = 6000) => typeof x === 'string' ? x.slice(0, n) : typeof x === 'number' && isFinite(x) ? String(x) : '';
const num = x => Number.isFinite(x) && Math.abs(x) < 1e15 ? x : null;
// A real day in a year people live in. 2026-13-40 has the right shape and would still break every page that prints it.
export const okDate = x => { if (typeof x !== 'string' || !/^(19|20|21)\d\d-\d\d-\d\d$/.test(x)) return false; const [y, m, d] = x.split('-').map(Number); return m >= 1 && m <= 12 && d >= 1 && d <= new Date(y, m, 0).getDate(); };
const date = x => okDate(x) ? x : '';
const okId = x => typeof x === 'string' && /^[\w.~@-]{1,90}$/.test(x) && !/^__/.test(x);
const id = x => okId(x) ? x : null;
const ids = x => Array.isArray(x) ? [...new Set(x.filter(okId))].slice(0, 400) : [];
const oneOf = L => x => L.includes(x) ? x : null;
const xyz = x => Array.isArray(x) && x.length === 3 && x.every(n => Number.isFinite(n) && Math.abs(n) < 500) ? x.slice() : null;
const bool = x => !!x;
const deep = (x, n = 0) => n > 9 ? null : Array.isArray(x) ? x.slice(0, 4000).map(y => deep(y, n + 1)) : obj(x) ? Object.fromEntries(Object.entries(x).filter(([k]) => !/^__/.test(k)).slice(0, 2000).map(([k, y]) => [k.slice(0, 120), deep(y, n + 1)])) : typeof x === 'string' ? x.slice(0, 6000) : typeof x === 'number' ? (isFinite(x) ? x : null) : typeof x === 'boolean' ? x : null;
const log = x => Array.isArray(x) ? x.filter(obj).map(e => ({ d: date(e.d) || '2000-01-01', t: str(e.t, 3000), ...(num(e.at) ? { at: e.at } : {}) })).filter(e => e.t).slice(-600) : [];
const cost = x => obj(x) && (num(x.lo) != null || num(x.hi) != null) ? { lo: num(x.lo) ?? num(x.hi), hi: num(x.hi) ?? num(x.lo), src: str(x.src, 300), note: str(x.note, 600) } : null;
const sev = x => [1, 2, 3, 4].includes(x) ? x : null;
const quote = { who: str, person: id, amt: num, lo: num, hi: num, d: date, asked: date, chase: date, exp: date, st: oneOf(['asked', 'in', 'yes', 'no']), covers: ids, inc: str, note: str, photos: ids, msg: str };
const quotes = x => Array.isArray(x) ? x.map(q => whole(rec(q, quote), { st: 'asked' })).filter(Boolean).slice(0, 100) : [];
const STATE = { st: str, sev, note: str, due: date, date, paid: num, done: date, who: str, job: x => x === '' ? '' : id(x), log, quotes, photos: ids, at: xyz, t: s => str(s, 200) };
const SHAPES = {
  mine: { t: str, sys: id, c: id, room: id, at: xyz, sev, why: str, do: str, trade: id, diy: bool, safety: bool, cost, made: date },
  people: { n: str, trade: id, phone: s => str(s, 60), email: s => str(s, 120), note: str },
  jobs: { n: str, trade: id, issues: ids, st: str, date, quotes, note: str, paid: num, done: date, who: str, log, photos: ids, group: id },
  layouts: { n: str, style: x => str(x, 40), at: x => Number.isFinite(Date.parse(x)) ? str(x, 40) : null, items: x => Array.isArray(x) ? deep(x).filter(q => q != null) : [], got: x => obj(x) ? deep(x) : null },
  work: { c: id, d: date, t: str, who: str, paid: num, renewed: bool, photos: ids },
  chores: { t: str, every: x => num(x) > 0 && x <= 600 ? x : 12, season: x => x >= 1 && x <= 12 ? x : null, c: id, why: str, where: str }
};
// What a record needs before any page can show it. Filled in when a damaged file leaves it out.
const NEEDS = { mine: { t: 'No title' }, people: { n: 'No name' }, jobs: { n: 'Job', issues: [] }, layouts: { n: 'Layout', items: [] }, work: {}, chores: { t: 'Upkeep', every: 12 } };
const whole = (r, need) => { if (r) for (const k in need) if (r[k] == null || r[k] === '') r[k] = structuredClone(need[k]); return r; };
// Keep the fields we know, checked; keep fields a newer version may have added, cleaned but unread.
function rec(o, shape, keyed) {
  if (!obj(o) || !keyed && !okId(o.id)) return null;
  const r = {}; for (const k in o) if (!/^__/.test(k)) { if (k === 'id' || k === 'ts' || k === 'by') continue; if (shape[k]) { if (o[k] != null) { const v = shape[k](o[k]); if (v != null) r[k] = v; } } else r[k.slice(0, 60)] = deep(o[k]); }
  if (!keyed) r.id = o.id; r.ts = {}; if (obj(o.ts)) for (const k in o.ts) if (num(o.ts[k])) r.ts[k] = o.ts[k]; if (obj(o.by)) { r.by = {}; for (const k in o.by) if (okId(o.by[k])) r.by[k] = o.by[k]; }
  return r;
}
export function clean(o) {
  const d = blank(); if (!obj(o)) return d;
  if (obj(o.issues)) for (const k in o.issues) if (okId(k)) { const r = rec(o.issues[k], STATE, true); if (r) d.issues[k] = r; }
  for (const L of LISTS) if (Array.isArray(o[L])) { const got = new Set(); d[L] = o[L].map(x => whole(rec(x, SHAPES[L]), NEEDS[L])).filter(x => x && !got.has(x.id) && got.add(x.id)); }
  if (obj(o.parts)) for (const k in o.parts) if (okId(k)) { const r = rec(o.parts[k], { yr: num, note: str, photos: ids }, true); if (r) d.parts[k] = r; }
  if (obj(o.tasks)) for (const k in o.tasks) if (okId(k) && Array.isArray(o.tasks[k])) d.tasks[k] = [...new Set(o.tasks[k].filter(date))].sort();
  for (const g of MAPS) if (obj(o[g])) for (const k in o[g]) if (str(o[g][k]) && !/^__/.test(k) && (g !== 'finishes' || /^[\w-]{1,40}(:[\w-]{1,40})?$/.test(k))) d[g][k.slice(0, 80)] = str(o[g][k]);
  if (obj(o.checks)) for (const k in o.checks) if (/^F\d+$/.test(k) && obj(o.checks[k])) d.checks[k] = { s: oneOf(['open', 'asked', 'done'])(o.checks[k].s) || 'open', note: str(o.checks[k].note) };
  if (Array.isArray(o.boxes)) d.boxes = o.boxes.filter(b => obj(b) && [b.w, b.d, b.h, b.X, b.Y].every(n => Number.isFinite(n) && Math.abs(n) < 200)).slice(0, 60)
    .map((b, i) => ({ id: id(b.id) || 'b' + i, name: str(b.name, 60) || 'Item', w: b.w, d: b.d, h: b.h, X: b.X, Y: b.Y, rot: num(b.rot) || 0, on: b.on !== false }));
  if (obj(o.dogs)) d.dogs = deep(o.dogs); d.layout = id(o.layout);
  for (const g of ['ts', 'gone', 'seen']) if (obj(o[g])) for (const k in o[g]) if (num(o[g][k]) && !/^__/.test(k)) d[g][k.slice(0, 200)] = o[g][k];
  if (obj(o.by)) for (const k in o.by) if (okId(o.by[k]) && !/^__/.test(k)) d.by[k.slice(0, 200)] = o.by[k];
  return d;
}

// ---------- version 1 to version 2. Nothing is dropped: the old key is left where it was, and checks stay in the document.
export function migrate(o) {
  const d = clean({ ...o, v: 2 });
  if (obj(o) && o.v !== 2) for (const k in d.checks) { const c = d.checks[k]; if (d.issues[k]) continue; if (c.note || c.s !== 'open') d.issues[k] = { st: c.s === 'done' ? 'done' : 'todo', note: c.note, log: c.s === 'open' ? [] : [{ d: isoDay(), t: c.s === 'done' ? 'Marked answered in the earlier version' : 'Marked asked in the earlier version' }], quotes: [], photos: [], ts: { st: 1, note: 1 } }; }
  return d;
}
const fromOlder = o => { const n = { v: 1, checks: {}, tasks: {}, facts: o.facts }; for (const k in o.checks || {}) n.checks[k] = { s: o.checks[k], note: '' }; for (const k in o.tasks || {}) n.tasks[k] = [str(o.tasks[k]).slice(0, 10)]; return n; };

// ---------- joining two copies
const last = r => Math.max(0, ...Object.values(r.ts || {}));
const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
const empty = v => v == null || v === '' || Array.isArray(v) && !v.length;
export function merge(mine, theirs, myDev = 'me') {
  const A = structuredClone(mine), B = clean(theirs), out = blank(), rep = { added: [], changed: [], removed: [], both: [], dates: 0 };
  Object.assign(out, A);
  for (const k in B.gone) out.gone[k] = Math.max(out.gone[k] || 0, B.gone[k]);
  const dead = (kind, k, r) => (out.gone[kind + ':' + k] || 0) >= Math.max(1, last(r));
  // Did the side holding the winning value already know the losing one? Then it is an ordinary update, not a clash.
  const dev = new Map([[A, myDev], [B, theirs.dev || 'other']]);
  // by = which device wrote the losing value. The winning side knew it if it wrote it itself, or had already taken in that device's data up to then.
  const stale = (win, lose, t, by) => !t || (by || dev.get(lose)) === dev.get(win) || (win.seen[by || dev.get(lose)] || 0) >= t;
  function join(a, b, kind, name) {
    const r = { ...a, ts: { ...a.ts }, by: { ...a.by } }; let ch = false;
    for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
      if (k === 'ts' || k === 'id' || k === 'by') continue; const x = a[k], y = b[k], tx = (a.ts || {})[k] || 0, ty = (b.ts || {})[k] || 0;
      if (k === 'log') { const got = new Set(), L = [...(x || []), ...(y || [])].filter(e => { const s = e.d + '|' + e.t; return !got.has(s) && got.add(s); }).sort((p, q) => p.d.localeCompare(q.d) || (p.at || 0) - (q.at || 0)); if (L.length > (x || []).length) ch = true; r.log = L; continue; }
      if (k === 'photos') { const L = [...new Set([...(x || []), ...(y || [])])].filter(p => !out.gone['photo:' + p]); if (!same(L, x || [])) ch = true; r.photos = L; continue; }
      if (k === 'quotes') { const L = joinList(x || [], y || [], 'quote', q => (q.who || 'Quote') + ', ' + name); if (!same(L, x || [])) ch = true; r.quotes = L; continue; }
      if (kind === 'layouts' && k === 'at') { if (Date.parse(y) > (Date.parse(x) || 0)) { r.at = y; r.ts.at = ty; } continue; }   // only says when it was last touched; never a clash
      if (same(x, y)) { r.ts[k] = Math.max(tx, ty) || undefined; if (!r.ts[k]) delete r.ts[k]; continue; }
      const theirsWins = ty > tx || ty === tx && empty(x) && !empty(y); if (theirsWins) { if (y === undefined) delete r[k]; else r[k] = y; r.ts[k] = ty || Date.now(); if (b.by && b.by[k]) r.by[k] = b.by[k]; else delete r.by[k]; ch = true; }
      const lose = theirsWins ? x : y, lt = theirsWins ? tx : ty, lb = ((theirsWins ? a : b).by || {})[k], clash = !empty(lose) && !(theirsWins ? stale(B, A, lt, lb) : stale(A, B, lt, lb));
      if (clash) {
        if (k === 'note') { const t = 'Earlier note, kept when two copies were joined: ' + lose; if (!String(r.note || '').includes(lose)) { (r.log ||= []); if (!r.log.some(e => e.t === t)) { r.log = [...r.log, { d: isoDay(lt), t, at: lt }]; ch = true; } } }
        else if (k === 'items' && kind === 'layouts') { const c = { ...(theirsWins ? a : b), id: (a.id + '-' + lt.toString(36)).slice(0, 80), n: (a.n || 'Layout') + ' (other copy)', items: lose, ts: { items: lt, n: lt } }; if (!out.layouts.some(q => q.id === c.id) && !extra.some(q => q.id === c.id)) extra.push(c); }
        else if (k === 'got' && kind === 'layouts') { r.got = { ...lose, ...r.got }; ch = true; }   // both of you ticked things off in the shop
        else rep.both.push({ kind, name, field: k, kept: theirsWins ? y : x, other: lose });
      }
    }
    if (ch) rep.changed.push({ kind, name }); return r;
  }
  const extra = [], label = r => r.t || r.n || r.who || '';
  function joinList(a, b, kind, name = label) {
    const L = a.filter(r => { if (dead(kind, r.id, r)) { rep.removed.push({ kind, name: name(r) }); return false; } return true; });
    for (const r of b) { if (dead(kind, r.id, r)) continue; const i = L.findIndex(q => q.id === r.id); if (i < 0) { L.push(r); rep.added.push({ kind, name: name(r) }); } else L[i] = join(L[i], r, kind, name(r)); }
    return L;
  }
  for (const k of new Set([...Object.keys(A.issues), ...Object.keys(B.issues)])) { const a = A.issues[k], b = B.issues[k]; if (!a) { out.issues[k] = b; rep.added.push({ kind: 'issues', id: k, name: b.t || k }); } else if (b) out.issues[k] = join(a, b, 'issues', a.t || b.t || k); }
  for (const k of new Set([...Object.keys(A.parts), ...Object.keys(B.parts)])) { const a = A.parts[k], b = B.parts[k]; if (!a) { out.parts[k] = b; rep.added.push({ kind: 'parts', id: k, name: k }); } else if (b) out.parts[k] = join(a, b, 'parts', k); }
  for (const L of LISTS) out[L] = joinList(A[L], B[L], L);
  out.layouts = [...out.layouts, ...extra]; extra.forEach(l => rep.added.push({ kind: 'layouts', name: l.n }));
  for (const t of new Set([...Object.keys(A.tasks), ...Object.keys(B.tasks)])) { const all = [...new Set([...(A.tasks[t] || []), ...(B.tasks[t] || [])])].filter(x => { const p = 'task:' + t + ':' + x; return !(out.gone[p] > Math.max(A.ts[p] || 0, B.ts[p] || 0)); }).sort(); rep.dates += all.filter(x => !(A.tasks[t] || []).includes(x)).length; out.tasks[t] = all; }
  for (const g of MAPS) { out[g] = { ...A[g] }; for (const k of new Set([...Object.keys(B[g]), ...Object.keys(B.ts).filter(q => q.startsWith(g + ':')).map(q => q.slice(g.length + 1))])) { const p = g + ':' + k, ta = A.ts[p] || 0, tb = B.ts[p] || 0, x = A[g][k], y = B[g][k]; if (x === y) continue;
    const win = tb > ta || tb === ta && x == null; if (win) { y == null ? delete out[g][k] : out[g][k] = y; rep.changed.push({ kind: g, name: k.replace(/@$/, '') }); }
    const lose = win ? x : y; if (lose != null && !(win ? stale(B, A, ta, A.by[p]) : stale(A, B, tb, B.by[p])) && !/@$/.test(k)) rep.both.push({ kind: g, name: k, kept: win ? y : x, other: lose }); } }
  if ((B.ts.dogs || 0) > (A.ts.dogs || 0) || !Object.keys(A.dogs).length && Object.keys(B.dogs).length) { out.dogs = B.dogs; }
  if ((B.ts.layout || 0) > (A.ts.layout || 0) || !A.layout) out.layout = B.layout; if (out.layout && !out.layouts.some(l => l.id === out.layout)) out.layout = null;
  for (const b of B.boxes) if (!A.boxes.some(x => x.id === b.id) && !out.gone['box:' + b.id]) out.boxes = [...out.boxes, b];
  for (const k in B.checks) out.checks[k] ||= B.checks[k];
  for (const k in B.ts) if (B.ts[k] > (out.ts[k] || 0)) { out.ts[k] = B.ts[k]; if (B.by[k]) out.by[k] = B.by[k]; }
  out.seen = { ...A.seen }; for (const k in B.seen) out.seen[k] = Math.max(out.seen[k] || 0, B.seen[k]);
  if (theirs.dev) out.seen[theirs.dev] = Math.max(out.seen[theirs.dev] || 0, num(theirs.at) || Date.parse(theirs.saved) || 0);
  return { d: out, rep };
}

// ---------- reading and writing. Every one can fail (private windows, full storage), so nothing may depend on it.
export const isoDay = (t = Date.now()) => { const d = new Date(t); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
export const newId = (p = '') => p + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const ls = { get(k) { try { return globalThis.localStorage ? localStorage.getItem(k) : null; } catch (e) { return null; } }, set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); return true; } catch (e) { return false; } } };
const parse = s => { try { return JSON.parse(s); } catch (e) { return null; } };
export const store = {
  d: blank(), pack: null, local: {}, ok: true, rev: 0, now: () => Date.now(),
  // Called when the whole document was swapped from outside: a backup, Undo, another tab. f(before) can compare with store.d.
  swaps: [], onSwap(f) { this.swaps.push(f); }, swapped(before) { this.bump(); for (const f of this.swaps) try { f(before); } catch (e) { console.error(e); } },
  subs: [], on(f) { this.subs.push(f); }, bump() { this.rev++; for (const f of this.subs) f(); },
  load() {
    const text = ls.get(KEY), own = parse(text); let o = own; this.text = text; if (text && !own) ls.set(KEY + '.damaged', text); // never write over something that could still be rescued
    if (!o) { o = parse(ls.get(OLD)); if (!o) { const e = parse(ls.get(OLDER)); if (obj(e)) o = fromOlder(e); } }
    this.d = o ? migrate(o) : blank(); this.pack = parse(ls.get(PACK)); this.local = parse(ls.get(LOCAL)) || {}; if (!this.local.dev) { this.local.dev = newId('p'); this.local.first = Date.now(); this.ok = ls.set(LOCAL, JSON.stringify(this.local)); } this.rev++;
  },
  save() { const text = JSON.stringify(this.d); this.ok = ls.set(KEY, text); if (this.ok) this.text = text; this.local.edits = (this.local.edits || 0) + 1; ls.set(LOCAL, JSON.stringify(this.local)); this.bump(); return this.ok; },
  setLocal(p) { Object.assign(this.local, p); return ls.set(LOCAL, JSON.stringify(this.local)); },
  setPack(p) { this.pack = p; const ok = ls.set(PACK, p ? JSON.stringify(p) : null); this.bump(); return ok; },
  replace(d) { const was = this.d; this.d = d; const ok = this.save(); this.swapped(was); return ok; },
  // Take what another tab saved. A tab that slept gets no storage event, so this also runs when the page comes back on screen.
  reread(text = ls.get(KEY)) { if (!text || text === this.text) return false; const o = parse(text); if (!o) return false; const was = this.d; this.text = text; this.d = clean(o); this.swapped(was); return true; },

  // Issues: what the owner said about any issue, whoever found it.
  issue(k) { return this.d.issues[k] || {}; },
  setIssue(k, patch, say) { const r = this.d.issues[k] ||= { log: [], quotes: [], photos: [], ts: {} }; stamp(r, patch, this.now()); if (say) this.log(r, say); return this.save(); },
  log(r, t) { (r.log ||= []).push({ d: isoDay(this.now()), t, at: this.now() }); },
  // Records in a list (people, jobs, mine, layouts, work, chores): add or change
  get(kind, k) { return this.d[kind].find(r => r.id === k); },
  put(kind, o, say) { let r = o.id && this.get(kind, o.id); if (!r) { r = { id: o.id || newId(), ts: {} }; this.d[kind].push(r); delete this.d.gone[kind + ':' + r.id]; } const { id: _, ts: __, by: ___, ...patch } = o; stamp(r, patch, this.now()); if (say) this.log(r, say); this.save(); return r; },
  remove(kind, k) { this.d[kind] = this.d[kind].filter(r => r.id !== k); this.d.gone[kind + ':' + k] = this.now(); return this.save(); },
  setPart(c, patch) { const r = this.d.parts[c] ||= { ts: {} }; stamp(r, patch, this.now()); return this.save(); },
  setMap(g, k, v) { if (v == null || v === '') delete this.d[g][k]; else this.d[g][k] = v; this.d.ts[g + ':' + k] = this.now(); this.d.by[g + ':' + k] = this.local.dev; return this.save(); },
  taskDone(t, day) { const L = this.d.tasks[t] ||= []; if (!L.includes(day)) L.push(day); L.sort(); const p = 'task:' + t + ':' + day; this.d.ts[p] = this.now(); delete this.d.gone[p]; return this.save(); },
  taskUndo(t, day) { this.d.tasks[t] = (this.d.tasks[t] || []).filter(x => x !== day); this.d.gone['task:' + t + ':' + day] = this.now(); return this.save(); },
  // Quotes live on an issue or on a job. `holder` is that record.
  putQuote(holder, q) { const L = holder.quotes ||= []; let r = q.id && L.find(x => x.id === q.id); if (!r) { r = { id: q.id || newId('q'), photos: [], ts: {} }; L.push(r); } const { id: _, ts: __, by: ___, ...patch } = q; stamp(r, patch, this.now()); this.save(); return r; },
  dropQuote(holder, k) { holder.quotes = (holder.quotes || []).filter(q => q.id !== k); this.d.gone['quote:' + k] = this.now(); return this.save(); },
  dropPhoto(holder, k) { holder.photos = (holder.photos || []).filter(p => p !== k); this.d.gone['photo:' + k] = this.now(); return this.save(); },
  // Furniture layouts and dogs, for the Furnish place.
  layouts: {
    list: () => store.d.layouts, get: k => store.get('layouts', k), current: () => store.get('layouts', store.d.layout) || null,
    put: l => store.put('layouts', { at: new Date(store.now()).toISOString(), ...l }),       // { id?, n, style?, items } -> the saved record
    remove(k) { if (store.d.layout === k) store.layouts.setCurrent(null); return store.remove('layouts', k); },
    setCurrent(k) { store.d.layout = k; store.d.ts.layout = store.now(); return store.save(); }
  },
  get dogs() { return this.d.dogs; }, setDogs(p) { this.d.dogs = { ...this.d.dogs, ...p }; this.d.ts.dogs = this.now(); return this.save(); }
};
function stamp(r, patch, t) { r.ts ||= {}; for (const k in patch) { if (same(r[k], patch[k])) continue; if (patch[k] === undefined || patch[k] === null) r[k] = null; else r[k] = patch[k]; r.ts[k] = t; (r.by ||= {})[k] = store.local.dev; } }
store.load();
export const save = () => store.save();
// Another tab of this browser saved: take its version.
if (globalThis.addEventListener && globalThis.document) { addEventListener('storage', e => { if (e.key === KEY) store.reread(e.newValue); if (e.key === PACK) { store.pack = parse(e.newValue); store.swapped(store.d); } });
  addEventListener('pageshow', e => e.persisted && store.reread()); document.addEventListener('visibilitychange', () => document.hidden || store.reread()); }
