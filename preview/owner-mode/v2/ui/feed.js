// What Home shows, in order. Pure: takes the model, the saved data, the date. Each item is
// { id, rank, group:'now'|'next'|'season'|'tidy', mk?:1..4, icon?, t, s, do:'action:arg', cta?:[label,'action:arg'], late? }
// rank: smaller is nearer the top. 0 safety and water, 10 visits, 20 quotes, 30 dated things, 40 upkeep, 50 everything else.
import { nextDue } from './facts.js';
import { sevName, stOf, isoOf, daysTo } from './model.js';
import { tradeName } from './trades.js';
import { relDay, longDay, plural, niceDate, MONTHS } from './util.js';

export function feed({ model, store, tasks, today = model.today }) {
  const out = [], add = o => out.push(o), first = model.open().filter(i => i.sev === 1);
  for (const [n, i] of first.entries()) if (i.st !== 'booked') add({ id: i.id, rank: 0 + n / 100, group: 'now', mk: 1, t: i.t, s: (i.safety ? 'Safety. ' : i.wet ? 'Water. ' : '') + (i.st === 'todo' ? 'Not started' : stOf(i.st).n), safety: i.safety, do: 'issue:' + i.id });
  // Visits
  const seen = new Set();
  for (const x of [...model.jobs().filter(j => j.st === 'booked').map(j => ['job:' + j.id, j]), ...model.issues().filter(i => i.st === 'booked' && !i.job).map(i => ['issue:' + i.id, i])]) { const [go, o] = x; if (seen.has(go)) continue; seen.add(go); const who = o.who ? o.who + '. ' : '';
    if (!o.date) add({ id: 'b' + o.id, rank: 12, group: 'now', icon: 'upkeep', t: o.t, s: who + 'Booked, but no date yet', do: go, cta: ['Set date', 'bookform:' + go.replace(/^(.).*?:/, '$1~')] });
    else { const n = daysTo(o.date, today); add({ id: 'b' + o.id, rank: n < 0 ? 10 : n < 2 ? 11 : 60 + n / 1000, group: n < 2 ? 'now' : 'next', icon: 'upkeep', t: o.t, s: who + (n < 0 ? `Was booked for ${longDay(o.date)}. Did it happen?` : n < 7 ? cap(relDay(o.date, today)) : longDay(o.date)), late: n < 0, do: go, cta: n <= 0 ? ['Mark done', 'doneform:' + go.replace(/^(.).*?:/, '$1~')] : null }); } }
  // Quotes
  for (const t of model.targets()) { if (['done', 'skip', 'watch', 'booked'].includes(t.st)) continue; const L = t.quotes.map(q => ({ q, ...model.quoteFacts(q, today) })), inn = L.filter(x => x.q.st === 'in' && !x.expired), late = L.filter(x => x.late), go = 'quotes:' + t.key;
    for (const x of L) if (x.expiring) add({ id: 'e' + x.q.id, rank: 20, group: 'now', icon: 'tag', t: `${x.q.who}'s quote runs out ${relDay(x.q.exp, today)}`, s: t.t, late: x.exp < 3, do: go });
    if (late.length) add({ id: 'c' + t.key, rank: 21, group: 'now', icon: 'text', t: late.length === 1 ? `No answer yet from ${late[0].q.who}` : `No answer yet from ${late.length} people`, s: `Asked ${relDay(late[0].q.asked, today)}. ${t.t}`, do: go, cta: late.length === 1 ? ['Remind', `chase:${t.key}~${late[0].q.id}`] : null });
    else if (inn.length > 1 && !L.some(x => x.waiting)) add({ id: 'p' + t.key, rank: 22, group: 'now', icon: 'tag', t: `${inn.length} quotes are in. Pick one`, s: t.t, do: go }); }
  // Dates you set
  for (const i of model.open()) if (i.due && i.st !== 'booked' && daysTo(i.due, today) <= 14 && i.sev !== 1) { const n = daysTo(i.due, today); add({ id: 'd' + i.id, rank: n < 0 ? 30 : 31, group: 'now', mk: i.sev, t: i.t, s: n < 0 ? `Was due ${niceDate(i.due)}` : `Due ${relDay(i.due, today)}`, late: n < 0, do: 'issue:' + i.id }); }
  // Upkeep that has slipped, and this month's yearly jobs
  const m = +today.slice(5, 7);
  for (const t of tasks) { const L = store.d.tasks[t.id] || [], l = L[L.length - 1], due = nextDue(t, L); if (l && due && isoOf(due) <= today) add({ id: t.id, rank: 40, group: 'now', icon: 'clock', t: t.t, s: `Was due ${niceDate(isoOf(due))}`, late: daysTo(isoOf(due), today) < -14, do: 'task:' + t.id, cta: ['Done', 'taskdone:' + t.id] });
    else if (!l && t.season === m) add({ id: t.id, rank: 45, group: 'season', icon: 'clock', t: t.t, s: 'Best done in ' + MONTHS[m - 1], do: 'task:' + t.id, cta: ['Done', 'taskdone:' + t.id] }); }
  // Nothing urgent? Then the next most serious thing that has not been started.
  if (!out.some(o => o.group === 'now')) { const i = model.open().find(x => x.st === 'todo'); if (i) add({ id: i.id, rank: 50, group: 'now', mk: i.sev, t: i.t, s: sevName(i.sev) + '. ' + stOf(i.st).n, do: 'issue:' + i.id }); }
  return out.sort((a, b) => a.rank - b.rank);
}
// The first few things to do, when the pile is too big to read. Things that one visit can cover become one line, and anything already asked about or booked is
// left to its own reminder. Returns { pick: rows, rest: rows } from the feed's "now" rows plus the issues behind the red banners.
export function startWith({ model, rows, stops = [], n = 3 }) {
  const all = [...stops.map((i, k) => ({ id: i.id, rank: -1 + k / 1000, group: 'now', mk: i.sev, t: i.t, s: (i.safety ? 'Safety. ' : '') + stOf(i.st).n, safety: i.safety, do: 'issue:' + i.id })), ...rows], pick = [], used = new Set();
  const jobs = new Map(); for (const j of model.jobs()) if (j.open) for (const i of j.items) jobs.set(i.id, j);
  for (const r of all) { if (pick.length >= n) break; if (used.has(r.id)) continue; const i = r.do === 'issue:' + r.id ? model.issue(r.id) : null, j = i && jobs.get(i.id);
    if (!i) { pick.push(r); used.add(r.id); continue; } if ((j || i).st !== 'todo') continue; if (!j) { pick.push(r); used.add(r.id); continue; }
    const L = j.items.filter(x => x.open), top = L.filter(x => x.sev === 1).length; L.forEach(x => used.add(x.id));
    pick.push({ id: 'j' + j.id, rank: r.rank, group: 'now', mk: j.sev, t: j.n, s: [j.trade && j.trade !== 'self' && 'Call: ' + tradeName(j.trade).toLowerCase().replace(/^a\/c/, 'A/C'), top > 1 ? `one visit, ${top} do first` : `one visit, ${plural(L.length, 'thing')}`].filter(Boolean).join('. ').replace(/\. one/, '. One'), do: 'job:' + j.id }); }
  return { pick, rest: rows.filter(r => !used.has(r.id)) };
}
// The order to work in after the inspection file is opened: what to stop using, who to call, what you can do yourself, and how much can wait.
export function firstOrder(model) {
  const open = model.open().filter(i => i.st === 'todo'), soon = open.filter(i => i.sev <= 2), T = {}; for (const i of soon) if (i.trade && i.trade !== 'self') (T[i.trade] ||= []).push(i);
  const jobs = model.jobs().filter(j => j.open), calls = Object.entries(T).map(([trade, L]) => ({ trade, n: L.length, first: L.filter(i => i.sev === 1).length, job: jobs.filter(j => j.items.some(i => L.includes(i))).sort((a, b) => b.items.filter(i => L.includes(i)).length - a.items.filter(i => L.includes(i)).length)[0] || null, issue: L[0] }));
  return { stops: model.stops(), calls: calls.sort((a, b) => b.first - a.first || Math.min(...T[a.trade].map(i => i.sev)) - Math.min(...T[b.trade].map(i => i.sev)) || b.n - a.n), self: soon.filter(i => i.trade === 'self' || !i.trade), wait: open.filter(i => i.sev > 2).length };
}
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

// The year in Central Florida, for the owner. Hurricane season is June 1 to November 30.
export function season(today) { const m = +today.slice(5, 7), days = md => daysTo(today.slice(0, 4) + '-' + md, today);
  if (m >= 6 && m <= 11) return { n: 'Hurricane season', s: m === 11 ? 'Ends November 30.' : 'Runs to November 30.', page: true };
  if (m === 4 || m === 5) return { n: 'Hurricane season is near', s: `Starts June 1, ${plural(days('06-01'), 'day')} from now. Get the roof, gutters and screen checked first.`, page: true };
  if (m === 3) return { n: 'Spring', s: 'Have the A/C serviced before the heat.' };
  return { n: 'Dry season', s: 'A good time for roof, paint and outside work.' };
}
export const STORM = [
  ['Before June 1', ['Take photos of the outside, the roof and each room, for insurance.', 'Clean the gutters and check that water runs away from the house.', 'Check the roof, skylights, chimney cover and pool screen for loose parts.', 'Find the main water shutoff and the main breaker, and make sure both move.', 'Save your insurance policy number and claims phone number under Facts.']],
  ['When a storm is named', ['Bring in everything loose: chairs, pots, toys, the grill.', 'Charge phones and fill the car.', 'Fill clean containers with drinking water.', 'Cover the windows if you have shutters or panels.', 'Turn off the pool pump and heater at their breakers. Leave the water in the pool.']],
  ['After', ['Stay away from hanging wires and standing water near outlets.', 'Photograph damage before you clean up.', 'Look at the ceilings for new stains, then the roof from the ground.', 'Check the pool screen for bent frame and torn panels.', 'Be careful with anyone who knocks and asks you to sign for roof work.']]
];

// ---------- calendar file, so the phone's own calendar can remind you. This page cannot send notifications.
const esc = s => String(s || '').replace(/\\/g, '\\\\').replace(/([,;])/g, '\\$1').replace(/\r?\n|\r/g, '\\n');
export function ics(events, now = new Date()) { const st = now.toISOString().replace(/[-:]|\.\d+/g, ''), d8 = s => s.replace(/-/g, '');
  const next = s => { const d = new Date(s + 'T12:00'); d.setDate(d.getDate() + 1); return isoOf(d); };
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Key Ct//House//EN', ...events.flatMap(e => ['BEGIN:VEVENT', `UID:${e.id}@key-ct`, 'DTSTAMP:' + st, 'DTSTART;VALUE=DATE:' + d8(e.d), 'DTEND;VALUE=DATE:' + d8(next(e.d)), 'SUMMARY:' + esc(e.t), ...(e.note ? ['DESCRIPTION:' + esc(e.note)] : []), ...(e.weeks ? [`RRULE:FREQ=WEEKLY;INTERVAL=${e.weeks}`] : e.months ? [`RRULE:FREQ=MONTHLY;INTERVAL=${e.months}`] : []), 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(e.t), 'TRIGGER:-PT15H', 'END:VALARM', 'END:VEVENT']), 'END:VCALENDAR'].join('\r\n'); }
