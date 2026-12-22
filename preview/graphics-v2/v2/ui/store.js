// What this browser remembers. Every read and write can fail (private mode), so nothing depends on it.
const KEY = 'kc514.twin';
const blank = () => ({ v: 1, checks: {}, tasks: {}, facts: {}, found: {}, boxes: [], finishes: {} });
const obj = x => x && typeof x === 'object' && !Array.isArray(x);
const str = (x, n = 4000) => typeof x === 'string' ? x.slice(0, n) : '';
// Accept only the shapes we write, so a wrong or damaged file cannot break the page.
function clean(o) {
  const d = blank(); if (!obj(o)) return d;
  if (obj(o.checks)) for (const k in o.checks) { const c = o.checks[k]; if (/^F\d+$/.test(k) && obj(c)) d.checks[k] = { s: ['open', 'asked', 'done'].includes(c.s) ? c.s : 'open', note: str(c.note) }; }
  if (obj(o.tasks)) for (const k in o.tasks) if (/^T\d+$/.test(k) && Array.isArray(o.tasks[k])) d.tasks[k] = o.tasks[k].filter(x => /^\d{4}-\d\d-\d\d$/.test(x)).sort();
  for (const g of ['facts', 'found', 'finishes']) if (obj(o[g])) for (const k in o[g]) if (str(o[g][k])) d[g][str(k, 80)] = str(o[g][k]);
  if (Array.isArray(o.boxes)) d.boxes = o.boxes.filter(b => obj(b) && [b.w, b.d, b.h, b.X, b.Y].every(n => Number.isFinite(n) && Math.abs(n) < 200)).slice(0, 60)
    .map(b => ({ id: str(b.id, 40) || 'b' + Math.random().toString(36).slice(2, 7), name: str(b.name, 60) || 'Item', w: b.w, d: b.d, h: b.h, X: b.X, Y: b.Y, rot: Number.isFinite(b.rot) ? b.rot : 0, on: b.on !== false }));
  return d;
}
export const store = { d: blank(), ok: true };
try {
  const s = localStorage.getItem(KEY);
  if (s) store.d = clean(JSON.parse(s));
  else { // first visit: carry over what was ticked in the earlier version
    const o = JSON.parse(localStorage.getItem('kc514.v2') || 'null');
    if (obj(o)) {
      const n = { checks: {}, tasks: {}, facts: o.facts };
      for (const k in o.checks || {}) n.checks[k] = { s: o.checks[k], note: '' };
      for (const k in o.tasks || {}) n.tasks[k] = [str(o.tasks[k]).slice(0, 10)];
      store.d = clean(n);
    }
  }
} catch (e) { store.ok = false; }
export function save() { try { localStorage.setItem(KEY, JSON.stringify(store.d)); store.ok = true; } catch (e) { store.ok = false; } return store.ok; }
export const exportJSON = () => JSON.stringify({ app: '514-key-ct', saved: new Date().toISOString(), ...store.d }, null, 2);
export function importJSON(text) { const o = JSON.parse(text); if (!obj(o) || o.app !== '514-key-ct') throw new Error('not ours'); store.d = clean(o); return save(); }
