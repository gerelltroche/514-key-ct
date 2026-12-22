// Owning: emergencies, upkeep, history, reference facts.
import { H, pv, factBasis, nextDue, everyText } from './facts.js';
import { photos } from './look.js';
import { esc, icon, MONTHS, niceDate, isoToday } from './util.js';
// Some parts carry a doubt about the very switch or valve the card sends you to. Say so.
const doubt = e => (H.C[e.c].specs || []).filter(s => /^Main/.test(s[0]) && /not located|none obvious/i.test(s[1]));
const unsure = e => e.conf === 'find', check = e => e.id === 'E3' && doubt(e).length > 0;
const sure = e => unsure(e) ? '<span class="pv pv-unknown">Not confirmed</span>' : pv(e.conf);
export const emergencies = () => '<ul class="list">' + H.emergency.map(e => `<li><button class="line emg" data-do="emg:${e.id}" data-key="emg:${e.id}"><i class="num ${unsure(e) ? 'plan' : 'watch'}">${unsure(e) ? '?' : e.id.slice(1)}</i><span><b>${esc(e.t)}</b><small>${esc(e.where)}${check(e) ? '. Main breaker not confirmed' : ''}</small></span>${sure(e)}</button></li>`).join('') + '</ul><p class="help">Walk the house once and check each of these before you need them.</p>';
export function emergency(app, id) { const e = H.emergency.find(x => x.id === id);
  return { title: e.t, html: (e.conf === 'find' ? '<p class="warn"><b>Location not confirmed.</b> The marker shows a likely spot, not a known one.</p>' : check(e) ? `<p class="warn"><b>The panel is here, but which switch is the main one is not confirmed.</b> ${doubt(e).map(s => esc(s[0]) + ': ' + esc(s[1].charAt(0).toLowerCase() + s[1].slice(1))).join('. ')}. Check it before you need it.</p>` : '')
    + `<p class="do">${esc(e.how)}</p><h3>Where</h3><p>${esc(e.where)} ${sure(e)}</p>
    <label class="note"><span>${e.conf === 'find' ? 'Found it? Write down where' : 'Your note'}</span><textarea rows="2" data-in="found" data-key="found">${esc(app.store.d.found[id] || '')}</textarea></label>
    ${photos(H.photosComp[e.c])}<ul class="list"><li><button class="line go" data-do="comp:${e.c}"><span><b>About this part</b><small>${esc(H.C[e.c].n)}</small></span>${icon('next')}</button></li></ul>` };
}
export const emgPins = () => H.emergency.map(e => ({ id: e.id, at: e.at, label: unsure(e) ? '?' : String(+e.id.slice(1)), title: e.t + (unsure(e) ? ', not confirmed' : ''), tone: unsure(e) ? 'plan' : 'watch' }));

const ym = d => d.getFullYear() * 12 + d.getMonth();
const inMonth = (app, t, m) => { if (t.every <= 1) return true; const d = nextDue(t, app.store.d.tasks[t.id]); if (!d) return false; const a = Math.max(ym(d), ym(new Date())); return m >= a && (m - a) % t.every === 0; };
const last = (app, t) => { const l = app.store.d.tasks[t.id]; return l && l.length ? l[l.length - 1] : null; };
const taskRow = (app, t) => { const l = last(app, t), d = nextDue(t, app.store.d.tasks[t.id]), over = l && d < new Date();
  return `<li class="task"><button class="line" data-do="task:${t.id}" data-key="task:${t.id}"><span><b>${esc(t.t)}</b><small class="${over ? 'over' : ''}">${everyText(t.every)}. ${l ? (over ? 'Was due ' : 'Next ') + niceDate(d.toISOString().slice(0, 10)) : 'Not logged yet'}</small></span></button><button class="btn" data-do="taskdone:${t.id}" data-key="taskdone:${t.id}" aria-label="Mark done today: ${esc(t.t)}">Done today</button></li>`; };
export function upkeep(app) { const now = new Date(), m0 = ym(now), sel = app.st.month ?? m0, often = H.tasks.filter(t => t.every <= 1), rest = H.tasks.filter(t => t.every > 1);
  const here = rest.filter(t => inMonth(app, t, sel)), loose = rest.filter(t => !nextDue(t, app.store.d.tasks[t.id]));
  const name = m => MONTHS[m % 12], block = (h, l) => l.length ? `<h3>${h}</h3><ul class="list">${l.map(t => taskRow(app, t)).join('')}</ul>` : '';
  return '<div class="cal" role="group" aria-label="Choose a month">' + Array.from({ length: 12 }, (_, i) => { const m = m0 + i, n = rest.filter(t => inMonth(app, t, m)).length;
    return `<button data-do="month:${m}" data-key="month:${m}" aria-pressed="${m === sel}" aria-label="${name(m)}, ${n} extra tasks"><b>${name(m).slice(0, 3)}</b><span>${'<i></i>'.repeat(Math.min(n, 5))}</span></button>`; }).join('') + '</div>'
    + (here.length ? block(name(sel), here) : `<h3>${name(sel)}</h3><p class="help">Only the regular jobs below.</p>`) + block('Every week or month', often) + block('Any time: log the first one to start the clock', loose);
}
export function task(app, id) { const t = H.tasks.find(x => x.id === id), l = app.store.d.tasks[id] || [];
  return { title: t.t, html: `<p class="lead">${everyText(t.every)}${t.season ? ', best in ' + MONTHS[t.season - 1] : ''}</p><p>${esc(t.why)}</p><h3>Where</h3><p>${esc(t.where)}</p>
    <form class="own done" data-form="task" data-id="${id}"><label>Done on<input type="date" name="date" required value="${isoToday()}" max="${isoToday()}"></label><button class="btn main">Save date</button></form>
    ${l.length ? '<h3>Done</h3><ul class="list">' + [...l].reverse().map(d => `<li class="saved"><span class="line"><b>${niceDate(d)}</b></span><button class="tool" data-do="undone:${id},${d}" aria-label="Remove ${niceDate(d)}">${icon('close')}</button></li>`).join('') + '</ul>' : ''}
    <ul class="list"><li><button class="line go" data-do="comp:${t.c}"><span><b>About this part</b><small>${esc(H.C[t.c].n)}</small></span>${icon('next')}</button></li></ul>` };
}
// ---- history
const frac = s => { const [y, m] = s.split('-').map(Number); return y + (m - 1) / 12; };
// Asking-price changes are left out: they say nothing about the house.
export const EVENTS = [...H.events].filter(e => !/^(Price cut|Relisted)/.test(e[1])).sort((a, b) => a[0].localeCompare(b[0]));
const BASIS = { official: 'record', aggregator: 'listing', listing: 'listing', you: 'seen', estimate: 'guess' };
const ownerAt = t => H.owners.find(o => t < o.t) || H.owners[H.owners.length - 1];
export const nearest = t => EVENTS.reduce((b, e, i) => Math.abs(frac(e[0]) - t) < Math.abs(frac(EVENTS[b][0]) - t) ? i : b, 0);
export function eventBody(i) { const e = EVENTS[i], o = ownerAt(frac(e[0])), fut = frac(e[0]) > 2027;
  return `<p class="when">${niceDate(e[0])}</p><p>${esc(e[1])} ${e[2] === 'aggregator' ? '<span class="pv pv-listing" title="From a rental listing site">Rental site</span>' : pv(BASIS[e[2]])}</p>` + (fut ? '' : `<h3>Owner then</h3><p><b>${esc(o.who)}</b><br><small>${esc(o.from)} to ${esc(o.to)}, ${esc(o.held)}</small></p>`); }
export function history(app) { const i = app.st.event ?? EVENTS.length - 2, a = 1993, b = 2034, p = t => ((Math.max(a, t) - a) / (b - a) * 100).toFixed(2); let prev = a;
  return `<div class="era" aria-hidden="true"><div class="own8">${H.owners.map((o, k) => { const s = `<i style="left:${p(prev)}%;width:${(p(o.t) - p(prev)).toFixed(2)}%" class="${k % 2 ? 'b' : ''}"></i>`; prev = o.t; return s; }).join('')}</div>${EVENTS.map((e, k) => `<b style="left:${p(frac(e[0]))}%" class="${k === i ? 'on' : ''}"></b>`).join('')}<span>1993</span><span>2034</span></div>
    <label class="slide"><span class="vh">Step through events</span><input type="range" min="1993" max="2034" step="0.05" value="${frac(EVENTS[i][0])}" data-in="event" data-key="event" aria-valuetext="${niceDate(EVENTS[i][0])}"></label>
    <div class="acts"><button class="btn" data-do="eventstep:-1" data-key="ep">Earlier</button><button class="btn" data-do="eventstep:1" data-key="en">Later</button></div>
    <div id="event" aria-live="polite">${eventBody(i)}</div>
    <details><summary><b>All owners</b><small>${H.owners.length}</small></summary><ul class="list">${H.owners.map(o => `<li class="plainrow"><b>${esc(o.who)}</b><small>${esc(o.from)} to ${esc(o.to)}, ${esc(o.held)}</small><small>${esc(o.note)}</small></li>`).join('')}</ul></details>`;
}
export const facts = app => '<dl class="specs ref">' + H.facts.map((f, i) => `<div><dt><label for="fact${i}">${esc(f[0])}</label></dt><dd>${f[1] != null ? esc(f[1]) + ' ' + pv(factBasis(f)) : `<input id="fact${i}" data-in="fact" data-fact="${esc(f[0])}" value="${esc(app.store.d.facts[f[0]] || '')}" placeholder="Not known yet">`}</dd></div>`).join('') + '</dl><p class="help">Fill in the blanks as you find them. They stay on this device.</p>';
