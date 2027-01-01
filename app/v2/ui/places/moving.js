// The way to the moving checklist (../../moving-checklist/) from the house app: a row on Home while you are moving, a page in House, and search.
import { registerCard, registerPage } from '../registry.js';
import { isoToday, daysTo, icon, relDay, esc } from '../util.js';
import { view } from '../moving-list.js';
const look = app => view(app.store.d.found, isoToday()), URL_ = '../moving-checklist/';
const words = v => `${v.todo.n - v.todo.left} of ${v.todo.n} done${v.next[0] ? `. Next: ${v.next[0].t.charAt(0).toLowerCase()}${v.next[0].t.slice(1)}` : ''}`;
// Home keeps the row until everything is ticked, or two months after the move.
registerCard({ id: 'moving', order: 5, items: app => { const v = look(app), m = v.dates.move; return !v.todo.left || m && daysTo(m) < -60 ? [] : [{ id: 'moving', rank: 51, group: 'next', icon: 'box', t: 'Moving checklist', s: words(v), do: 'moving' }]; } });
registerPage({ id: 'moving', n: 'Moving checklist', hint: app => words(look(app)), group: 'Use', icon: 'box', order: 5,
  render: app => { const v = look(app); return `<p class="do">${esc(words(v))}</p><p class="help">${v.dates.move ? `Moving day is ${esc(relDay(v.dates.move))}.` : 'Add your dates there and it works out what is due when.'}</p><div class="acts"><a class="btn main" href="${URL_}">${icon('box')}Open the checklist</a></div>`; },
  actions: { moving() { location.href = URL_; } } });
