// Moving work along: ask, enter a quote, accept, book, finish. Each step writes to the store and to the issue's log.
// t is a target from model.target(key). Everything that changes more than one record is here, so the rules are in one place and tested.
import { store } from './store.js';
import { span, addDays, CHASE_DAYS } from './model.js';
import { money, niceDate } from './util.js';

export const amount = q => { const p = span(q); return !p ? 'no price' : p.lo === p.hi ? money(p.lo) : money(p.lo) + ' to ' + money(p.hi); };
// The stored record behind a target. A suggested job becomes a real one the first time you act on it.
export function holder(t) {
  if (!t.job) { store.setIssue(t.id, snap(t.items[0])); return store.d.issues[t.id]; }
  return store.get('jobs', t.id) || store.put('jobs', { id: t.id, n: t.job.n, trade: t.trade || null, issues: t.items.map(i => i.id), st: 'todo', quotes: [], log: [], photos: [] });
}
// Remember an inspection item's title with the owner's own notes, in case a newer file leaves it out.
const snap = i => i && i.src === 'report' ? { t: i.t } : {};
export const holderOf = (id, i) => { store.setIssue(id, snap(i)); return store.d.issues[id]; };
function status(t, st, patch = {}, say) {
  if (t.job) store.put('jobs', { id: holder(t).id, st, ...patch }, say);
  for (const i of t.items) if (i.st !== 'done' || st !== 'booked') store.setIssue(i.id, { ...snap(i), st, ...(t.job ? { date: patch.date } : patch) }, t.job ? undefined : say);
}
export function asked(t, { who, person = null, msg = '' }) {
  const h = holder(t), today = day(); const q = store.putQuote(h, { who, person, st: 'asked', asked: today, d: today, chase: addDays(today, CHASE_DAYS), covers: t.items.map(i => i.id), msg });
  status(t, t.st === 'booked' || t.st === 'done' ? t.st : 'quotes', {}, `Asked ${who} for a quote`); return q;
}
export function chased(t, qid) { const h = holder(t), q = h.quotes.find(x => x.id === qid); store.putQuote(h, { id: qid, chase: addDays(day(), CHASE_DAYS) }); store.log(h, `Reminded ${q.who}`); store.save(); }
export function gotQuote(t, q) {
  const h = holder(t), old = q.id && (h.quotes || []).find(x => x.id === q.id), was = old && old.st; const r = store.putQuote(h, { ...q, st: was === 'yes' || was === 'no' ? was : 'in', d: q.d || day() });
  if (was !== 'yes' && was !== 'no') status(t, t.st === 'booked' || t.st === 'done' ? t.st : 'quotes', {}, `${was === 'in' ? 'Changed the' : 'Got a'} quote from ${r.who}: ${amount(r)}`); return r;
}
// Accept one: the others are marked no. Issues the quote leaves out go back to To do on their own, so they cannot get lost.
export function accept(t, qid) {
  const h = holder(t), q = h.quotes.find(x => x.id === qid); for (const o of h.quotes) if (o.id !== qid && (o.st === 'in' || o.st === 'asked')) store.putQuote(h, { id: o.id, st: 'no' }); store.putQuote(h, { id: qid, st: 'yes' });
  const covers = q.covers && q.covers.length ? q.covers : t.items.map(i => i.id), out = t.items.filter(i => !covers.includes(i.id));
  if (t.job && out.length) { store.put('jobs', { id: h.id, issues: covers }); for (const i of out) store.setIssue(i.id, { st: 'todo', date: null }, `Left out of the quote from ${q.who}, so back to To do`); }
  status({ ...t, items: t.items.filter(i => covers.includes(i.id)) }, 'booked', {}, `Accepted ${q.who}: ${amount(q)}`); if (t.job) for (const i of t.items) if (covers.includes(i.id)) store.setIssue(i.id, { who: q.who });
  if (t.job) store.put('jobs', { id: h.id, who: q.who }); else store.setIssue(t.id, { who: q.who });
  return { left: out };
}
export function unaccept(t, qid) { const h = holder(t), q = h.quotes.find(x => x.id === qid); for (const o of h.quotes) if (o.id === qid || o.st === 'no') store.putQuote(h, { id: o.id, st: span(o) ? 'in' : 'asked' }); status(t, 'quotes', { date: null }, `Changed your mind about ${q.who}`); }
export function book(t, date, who) { status(t, 'booked', { date, ...(who ? { who } : {}) }, date ? `Visit booked for ${niceDate(date)}` : 'Booked, no date yet'); }
export function finish(t, { date, paid = null, who = '', renewed = [] }) {
  status(t, 'done', { done: date, date: null, paid: paid, who }, 'Done' + (who ? ' by ' + who : '') + (paid ? ', paid ' + money(paid) : ''));
  if (t.job) for (const i of t.items) store.setIssue(i.id, { done: date, who, paid: null }, 'Done in the job “' + t.job.n + '”');
  for (const c of renewed) store.put('work', { c, d: date, who, t: 'Replaced (' + t.t + ')', renewed: true, paid: null });
}
export function reopen(t) { status(t, t.quotes.length ? 'quotes' : 'todo', { done: null, date: null }, 'Opened again'); }
export function setStatus(t, st) { const say = { todo: 'Back to To do', quotes: 'Getting quotes', booked: 'Booked', done: 'Done', watch: 'Watching it', skip: 'Decided not to do it' }[st] || st; status(t, st, st === 'done' ? { done: day() } : st === 'booked' ? {} : { date: null, done: null }, say); }
// Jobs
export function makeJob(n, trade, issues) { for (const j of store.d.jobs) if ((j.issues || []).some(i => issues.includes(i))) store.put('jobs', { id: j.id, issues: j.issues.filter(i => !issues.includes(i)) }); return store.put('jobs', { n, trade, issues, st: 'todo', quotes: [], log: [], photos: [] }, 'Job made'); }
export function splitJob(t) { const h = holder(t); for (const i of t.items) if (i.st !== 'done') store.setIssue(i.id, { st: 'todo', date: null }, 'Taken out of the job “' + t.job.n + '”'); store.remove('jobs', h.id); }
const day = () => { const d = new Date(store.now()); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
