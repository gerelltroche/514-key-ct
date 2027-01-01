// To fix: every issue in order of severity, one issue, jobs (one visit for several), adding your own.
import { registerPlace } from '../registry.js';
import { H, ROOMS, roomName, sysName, evidence } from '../facts.js';
import { esc, icon, seg, isoToday, niceDate, longDay, plural, range, later } from '../util.js';
import { SEVS, STATUS, TONE, sevName, stOf } from '../model.js';
import { TRADES, tradeName, questionsFor } from '../trades.js';
import { photos } from './rooms.js';
import { sourceName } from '../pack.js';
import * as W from '../work.js';
import { mk, line, list, empty, field, opts, where, issueRow, files, logList, sevPick, tick, estimate, estShort, stWord } from '../bits.js';
import { quotesTab, quoteBlock } from './quotes.js';
import { peopleTab } from './people.js';

const F = app => app.st.fix ||= { show: 'open', group: 'sev', by: '', sev: 0 };
export const ranks = app => Object.fromEntries(app.model.open().map((i, n) => [i.id, n + 1]));
const GROUPS = [['sev', 'By severity'], ['job', 'By job'], ['room', 'By room'], ['sys', 'By system'], ['trade', 'By who does it']];
function shown(app) { const f = F(app), [k, v] = f.by.split(':');
  return app.model.issues().filter(i => (f.show === 'open' ? i.open : f.show === 'all' || i.st === f.show) && (!f.sev || i.sev === f.sev) && (!k || (k === 'room' ? i.room === v : i[k] === v))); }
const groupsOf = (app, L, g) => { const m = new Map(), put = (k, n, i, extra) => { if (!m.has(k)) m.set(k, { k, n, L: [], ...extra }); m.get(k).L.push(i); };
  for (const i of L) { if (g === 'sev') put(i.sev, sevName(i.sev), i, { sev: i.sev }); else if (g === 'room') put(i.room || '', i.room ? roomName(i.room) : 'Outside or whole house', i); else if (g === 'sys') put(i.sys || '', sysName(i.sys) || 'Other', i); else if (g === 'trade') put(i.trade || '', i.trade ? tradeName(i.trade) : 'Not decided', i);
    else { const j = app.model.jobs().find(x => x.items.some(y => y.id === i.id)); put(j ? j.id : '', j ? j.n : 'On their own', i, { job: j }); } }
  const A = [...m.values()]; return g === 'sev' ? A.sort((a, b) => a.k - b.k) : A.sort((a, b) => !a.k - !b.k || Math.min(...a.L.map(i => i.sev)) - Math.min(...b.L.map(i => i.sev)) || b.L.length - a.L.length); };

function listTab(app) { const f = F(app), m = app.model, c = m.counts(), all = m.issues(), L = shown(app), R = ranks(app);
  const used = k => new Set(all.map(i => i[k]).filter(Boolean)), rooms = used('room'), sys = used('sys'), tr = used('trade');
  const head = `<div class="counts" role="group" aria-label="Show one level">${SEVS.map((s, n) => `<button data-do="fixsev:${s.id}" data-key="fixsev:${s.id}" aria-pressed="${f.sev === s.id}">${mk(s.id)}<b>${c.sev[n]}</b><small>${s.n}</small></button>`).join('')}</div>
    <div class="filters"><select data-in="fixshow" data-key="fixshow" aria-label="Which ones">${opts([['open', `Open (${c.open})`], ...STATUS.map(s => [s.id, `${s.n} (${c.st[s.id]})`]), ['all', `Everything (${all.length})`]], f.show)}</select><select data-in="fixgroup" data-key="fixgroup" aria-label="Group them">${opts(GROUPS, f.group)}</select>
    <select data-in="fixby" data-key="fixby" aria-label="Only some">${`<option value="">All kinds</option><optgroup label="Who does it">${opts([...tr].map(t => ['trade:' + t, tradeName(t)]), f.by)}</optgroup><optgroup label="System">${opts(H.systems.filter(s => sys.has(s.id)).map(s => ['sys:' + s.id, sysName(s.id)]), f.by)}</optgroup>` + (rooms.size ? `<optgroup label="Room">${opts([...rooms].map(r => ['room:' + r, roomName(r)]), f.by)}</optgroup>` : '')}</select></div>`;
  const G = groupsOf(app, L, f.group), rest = f.show === 'open' && !f.sev && !f.by ? ['watch', 'skip', 'done'].map(s => [s, all.filter(i => i.st === s)]).filter(x => x[1].length) : [];
  return head + `<div class="acts two"><button class="btn" data-do="newissue" data-key="newissue">${icon('plus')}Add something</button><button class="btn" data-do="open:pick" data-key="pick">Select several</button></div>`
    + (L.length ? (L.length > 60 ? `<p class="help">The 60 most serious are marked in the house.</p>` : '') + G.map((g, n) => `<details class="grp" data-keep="g${f.group}${esc(g.k)}"${L.length <= 30 || G.length === 1 || f.group === 'sev' && g.k <= 2 ? ' open' : ''}><summary><span class="gn">${g.sev ? `<b class="sevword s${g.sev}">${esc(g.n)}</b><small>${SEVS[g.sev - 1].hint}</small>` : `<b>${esc(g.n)}</b>${g.job && !g.job.idea ? `<small>${esc(stOf(g.job.st).n)}</small>` : ''}`}</span>${g.sev ? '' : mk(Math.min(...g.L.map(i => i.sev)))}<small class="n">${g.L.length}</small></summary>${g.job ? `<button class="btn wide" data-do="job:${esc(g.job.id)}">Open this job${icon('next')}</button>` : ''}${list(g.L.map(i => issueRow(i, R[i.id])))}</details>`).join('')
      : f.show === 'open' && !f.sev && !f.by ? empty('Nothing left to fix.', 'When you notice something, add it here so it does not get forgotten.') : empty('Nothing matches.', 'Try another choice above.', '<button class="btn" data-do="fixclear">Show everything open</button>'))
    + rest.map(([s, A]) => `<details class="fold" data-keep="${s}"><summary><b>${stOf(s).n}</b><small>${A.length}</small></summary>${list(A.map(i => issueRow(i, '', { plain: true })))}</details>`).join('')
    + (m.pack ? '' : `<p class="help">Have an inspection report file for this house? <button class="linkish" data-do="open:pack">Open it</button> and its items join this list.</p>`);
}
// Pins for what the list shows, most serious first. The engine gathers those that touch, up to about 60.
const listPins = app => shown(app).slice(0, 60).map(i => ({ id: i.id, at: app.scene.pinAt(i), label: String(ranks(app)[i.id] || '·'), title: `${i.t}. ${sevName(i.sev)}`, tone: TONE[i.sev] })).filter(p => p.at);
const onPin = (id, app) => app.open('issue', id);

// ---------- one issue
const target = (app, i) => app.model.target(app.model.keyFor(i));
function issuePage(id, app) { const m = app.model, i = m.issue(id); if (!i) return null; const j = i.job && m.job(i.job), idea = !j && i.open && m.jobs().find(x => x.idea && x.items.some(y => y.id === id)), t = target(app, i), src = i.src === 'report' ? (i.refs || []).map(r => sourceName(m.pack, r)).filter(Boolean) : [], ph = [...new Set((i.cs || (i.c ? [i.c] : [])).flatMap(k => H.photosComp[k] || []))].slice(0, 5), at = app.scene.pinAt(i), ask = questionsFor(i.trade, i.ask || []);
  const flow = STATUS.filter(s => s.flow);
  const html = `<p class="top">${mk(i.sev)}<button class="linkish" data-do="open:sev~${esc(id)}" data-key="sev">${sevName(i.sev)}</button>${i.safety ? '<span class="chip">Safety</span>' : ''}${i.ins ? '<span class="chip">Insurance</span>' : ''}</p>`
    + (j ? `<p class="notice"><span>Part of the job <button class="linkish" data-do="job:${esc(j.id)}">${esc(j.n)}</button>. ${esc(stWord(j))}.</span></p>` : `<div class="seg flow" role="group" aria-label="Where this stands">${flow.map(s => `<button data-do="setst:${esc(id)}~${s.id}" data-key="setst:${s.id}" aria-pressed="${i.st === s.id}"><span>${s.n}</span></button>`).join('')}</div><p class="alt">${STATUS.filter(s => !s.flow).map(s => `<button class="linkish" aria-pressed="${i.st === s.id}" data-do="setst:${esc(id)}~${s.id}">${i.st === s.id ? icon('check2') : ''}${s.n}</button>`).join('')}</p>`)
    + (i.st === 'booked' && !j ? `<p class="big">${i.date ? esc(longDay(i.date)) : 'No date yet'}${i.who ? ', ' + esc(i.who) : ''}</p>` : '') + (i.st === 'done' ? `<p class="big">${i.done ? 'Done ' + niceDate(i.done) : 'Done'}${i.who ? ' by ' + esc(i.who) : ''}${i.paid ? `, paid ${range({ lo: i.paid, hi: i.paid })}` : ''}</p>` : '')
    + (i.stop && i.st !== 'done' ? `<p class="stop">${icon('stop')}<span>${esc(i.stop)}</span></p>` : '') + (i.answer ? `<h3>What the inspection found</h3><p>${esc(i.answer)}</p>` : '') + (i.do ? `<h3>First step</h3><p class="do">${esc(i.do)}</p>` : '')
    + (idea ? `<p class="notice"><span>This could be done in one visit with ${plural(idea.items.length - 1, 'other thing')}. <button class="linkish" data-do="job:${esc(idea.id)}">See the job</button></span></p>` : '')
    + (!j && i.quotes.length ? '<h3>Quotes</h3>' + quoteBlock(app, t) : '')
    + `<h3>Where</h3><p>${esc(where(i)) || 'Not placed yet'}${at && i.atSure === 'likely' ? '. The marker is a good guess, not exact.' : at && i.atSure === 'unknown' && i.src === 'report' ? '. The exact spot is not known; the marker is only near it.' : ''}</p><div class="acts">${app.E && (at || i.sys) ? `<button class="btn" data-do="lookissue:${esc(id)}">${icon('eye')}Show me</button>` : ''}${app.E ? `<button class="btn" data-do="placeissue:${esc(id)}">${icon('pin')}${at ? 'Move the marker' : 'Mark the spot'}</button>` : ''}${i.c ? `<button class="btn" data-do="comp:${i.c}">About the part</button>` : ''}</div>`
    + (i.why ? `<h3>Why it matters</h3><p>${esc(i.why)}</p>` : '')
    + (i.cost ? '<h3>What it might cost</h3>' + estimate(i.cost) : i.costNote ? `<h3>What it might cost</h3><p>${esc(i.costNote)}</p>` : i.later && H.cost[i.later] ? `<h3>If it needs replacing</h3>` + estimate({ ...H.cost[i.later], src: H.cost[i.later].src === 'permit' ? 'Based on the 2018 permit' : H.cost[i.later].src === 'national' ? 'Published national range' : 'Rough trade estimate' }) : '')
    + (ask.length && i.open ? `<details class="fold" data-keep="ask"><summary><b>Questions to ask</b><small>${i.trade && i.trade !== 'self' ? esc(tradeName(i.trade)) : ''}</small></summary><ul class="bul">${ask.map(q => `<li>${esc(q)}</li>`).join('')}</ul></details>` : '')
    + `<h3>Your notes</h3><textarea rows="3" data-in="issuenote" data-id="${esc(id)}" data-key="issuenote" aria-label="Your notes" placeholder="What you saw, what people told you">${esc(i.note)}</textarea>${files(i.photos, 'issue:' + id)}
    <div class="pair">${field('Get it done by', `<input type="date" data-in="issuedue" data-id="${esc(id)}" value="${esc(i.due || '')}">`)}${i.src === 'mine' ? `<button class="btn" data-do="open:editissue~${esc(id)}">Edit</button>` : ''}</div>`
    + photos(ph) + logList(i.log)
    + `<details class="fold" data-keep="src"><summary><b>Where this comes from</b></summary>${i.src === 'mine' ? '<p>You added it' + (i.made ? ' on ' + niceDate(i.made) : '') + '.</p>' : i.src === 'report' ? `<p>${src.length ? src.map(x => esc(x.n) + (x.item ? ', item ' + esc(x.item) : '') + (x.d ? ', ' + niceDate(x.d) : '')).join('. ') : 'Your inspection file'}.${i.photo ? ' Look at ' + esc(i.photo) + ' in the report.' : ''} Kept only in this browser.</p>` : i.src === 'old' ? '<p>From an earlier inspection file. The one you have open now does not list it.</p>' : `<ul class="ev">${evidence(i.ev.replace(/from the report you shared/g, 'from an earlier report').replace(/Reported by you/g, 'Reported').replace(/your video/g, 'the video'))}</ul>`}</details>`
    + (i.src === 'mine' ? `<button class="linkish danger" data-do="delissue:${esc(id)}">Delete this</button>` : '');
  const k = m.keyFor(i), B = (act, n, main) => `<button class="btn${main ? ' main' : ''}" data-do="${esc(act)}" data-key="${esc(act)}">${n}</button>`;
  const foot = j ? B('job:' + j.id, 'Open the job', 1) : i.st === 'todo' && (i.diy || i.trade === 'self') ? B('open:doneform~' + k, 'Mark done', 1) + (i.trade !== 'self' ? B('open:ask~' + k, 'Ask for quotes') : '') : i.st === 'quotes' ? B('open:quote~' + k, 'Enter a quote', 1) + B('open:ask~' + k, 'Ask someone') : i.st === 'booked' ? B('open:doneform~' + k, 'Mark done', 1) + B('open:bookform~' + k, i.date ? 'Change date' : 'Set date') : i.st === 'done' ? B('reopen:' + k, 'Open it again') : i.st === 'todo' ? B('open:ask~' + k, 'Ask for quotes', 1) + B('open:quote~' + k, 'Enter a quote') : B('setst:' + id + '~todo', 'Put it back on the list', 1);
  return { title: i.t, html, foot }; }

// ---------- a job
function jobPage(id, app) { const m = app.model, j = m.job(id); if (!j) return null; const k = 'j~' + id, t = m.target(k), R = ranks(app), B = (act, n, main) => `<button class="btn${main ? ' main' : ''}" data-do="${esc(act)}" data-key="${esc(act)}">${n}</button>`;
  return { title: j.n, html: `<p class="top">${mk(j.sev)}<span>${j.idea ? 'Suggested from your inspection file' : esc(stWord(j))}</span>${j.trade ? `<span class="chip">${esc(tradeName(j.trade))}</span>` : ''}</p>`
    + (j.st === 'booked' ? `<p class="big">${j.date ? esc(longDay(j.date)) : 'No date yet'}${j.who ? ', ' + esc(j.who) : ''}</p>` : j.st === 'done' ? `<p class="big">Done ${j.done ? niceDate(j.done) : ''}${j.who ? ' by ' + esc(j.who) : ''}${j.paid ? ', paid ' + range({ lo: j.paid, hi: j.paid }) : ''}</p>` : `<p class="help">${j.why ? esc(j.why) : 'One visit usually costs less than several. Ask for one price that covers everything here.'}</p>`)
    + `<h3>${plural(j.items.length, 'thing')} in this job</h3>` + list(j.items.map(i => issueRow(i, R[i.id])))
    + (j.cost ? '<h3>All of it, roughly</h3>' + estimate({ ...j.cost, src: j.items.some(i => !i.cost) ? `Adds up the ${plural(j.items.filter(i => i.cost).length, 'item')} that have an estimate` : 'Adds up the estimates above' }) : '')
    + (j.quotes.length ? '<h3>Quotes</h3>' + quoteBlock(app, t) : '')
    + `<h3>Your notes</h3><textarea rows="2" data-in="jobnote" data-id="${esc(id)}" data-key="jobnote" aria-label="Your notes" placeholder="Gate code, parking, what they said">${esc(j.note || '')}</textarea>${files(j.photos, 'job:' + id)}`
    + `<h3>Change the job</h3><form data-form="jobname" data-id="${esc(id)}" class="row"><input name="n" value="${esc(j.n)}" maxlength="80" aria-label="Name of the job" required><button class="btn">Rename</button></form><div class="acts"><button class="btn" data-do="open:pick~${esc(id)}">Add or remove things</button><button class="btn" data-do="splitjob:${esc(id)}">${j.idea ? 'Do not group these' : 'Split it up'}</button></div>` + logList(j.log),
    foot: j.st === 'booked' ? B('open:doneform~' + k, 'Mark done', 1) + B('open:bookform~' + k, j.date ? 'Change date' : 'Set date') : j.st === 'done' ? B('reopen:' + k, 'Open it again') : j.quotes.length ? B('open:quote~' + k, 'Enter a quote', 1) + B('open:ask~' + k, 'Ask someone') : B('open:ask~' + k, 'Ask for quotes', 1) + B('open:quote~' + k, 'Enter a quote') }; }

// ---------- choosing several: make a job, or print and send
function pickPage(id, app) { const j = id && app.model.job(id), J = id === 'print', L = app.model.issues().filter(i => i.open || J && i.st === 'done' || j && j.items.some(x => x.id === i.id)), R = ranks(app);
  return { title: j ? 'What is in this job' : 'Select several', html: `<form data-form="pick" data-id="${esc(id || '')}"><p class="help">${j ? 'Tick everything the same visit should cover.' : 'Put them in one job, or make a clean page for a contractor or your insurer.'}</p>${groupsOf(app, L, 'trade').map(g => `<details class="grp" data-keep="pk${esc(g.k)}"${L.length <= 30 || j && g.L.some(i => j.items.some(x => x.id === i.id)) ? ' open' : ''}><summary><b class="gn">${esc(g.n)}</b><small class="n">${g.L.length}</small></summary>${g.L.map(i => tick('i', i.id, j && j.items.some(x => x.id === i.id), i.t, esc([i.job && !j ? 'In a job already' : '', estShort(i.cost)].filter(Boolean).join('. ')), mk(i.sev, String(R[i.id] || '')))).join('')}</details>`).join('')}</form>`,
    foot: j ? '<button class="btn main" data-do="pickjob">Save</button>' : `<button class="btn main" data-do="pickjob">Make a job</button><button class="btn" data-do="pickprint">Print or send</button>` }; }
const picked = () => [...document.querySelectorAll('form[data-form=pick] input[name=i]:checked')].map(e => e.value);

// ---------- adding or changing your own
const SYS = () => [['', 'Not sure'], ...H.systems.map(s => [s.id, sysName(s.id)])];
function editPage(id, app) { const old = id ? app.model.issue(id) : null, d = app.st.draft ||= old ? { ...old } : { sev: 2 };
  return { title: old ? 'Edit' : 'Add something to fix', html: `<form data-form="issue" data-id="${esc(id || '')}">
    ${field('What is wrong', `<input name="t" required maxlength="120" value="${esc(d.t || '')}" placeholder="In a few words" data-in="draft.t">`)}
    <div class="f"><span>Where</span><div class="acts">${app.E ? `<button type="button" class="btn" data-do="placedraft">${icon('pin')}${d.at ? 'Placed. Move it' : 'Tap the spot in the house'}</button>` : ''}<select name="room" aria-label="Room">${opts([['', 'Outside or not sure'], ...ROOMS.map(r => [r.id, r.n])], d.room)}</select></div>${H.C[d.c] ? `<small>On: ${esc(H.C[d.c].n)}</small>` : ''}</div>
    <div class="f"><span>How serious</span>${sevPick('draftsev', d.sev)}</div>
    ${field('Who does this kind of work', `<select name="trade">${opts([['', 'Not sure yet'], ...Object.entries(TRADES).map(([k, t]) => [k, t.n])], d.trade)}</select>`)}
    ${field('Anything else', `<textarea name="why" rows="3" placeholder="When it started, what makes it worse">${esc(d.why || '')}</textarea>`)}
    ${old ? field('System', `<select name="sys">${opts(SYS(), d.sys)}</select>`) : ''}
    <label class="tick"><input type="checkbox" name="safety"${d.safety ? ' checked' : ''}><span>Someone could get hurt</span></label>
    <button class="btn main wide">${old ? 'Save changes' : 'Add it'}</button></form>${old ? '' : '<p class="help">You can add photos after you save.</p>'}` }; }

const act = {
  issue(id, app) { app.open('issue', id); }, job(id, app) { app.open('job', id); },
  open(a, app) { const i = a.indexOf('~'); app.open(i < 0 ? a : a.slice(0, i), i < 0 ? undefined : a.slice(i + 1)); },
  fixsev(s, app) { const f = F(app); f.sev = f.sev === +s ? 0 : +s; app.render(); }, fixclear(_, app) { app.st.fix = null; app.render(); },
  fixgo(s, app) { app.st.fix = { show: 'open', group: 'sev', by: '', sev: +s }; app.go('fix', 'list'); },
  lookissue(id, app) { app.scene.atIssue(app.model.issue(id)); if (app.phone()) app.sheet.set('half'); app.pins(); },
  async placeissue(id, app) { const i = app.model.issue(id), p = await app.tapHouse({ prompt: `Tap where it is: ${i.t}` }); if (p) { app.store.setIssue(id, { at: p.at }); if (i.src === 'mine') app.store.put('mine', { id, at: p.at, room: p.room, ...(p.comp ? { c: p.comp } : {}) }); app.toast('Marked'); } app.render(); },
  setst(a, app) { const n = a.lastIndexOf('~'), id = a.slice(0, n), s = a.slice(n + 1), i = app.model.issue(id), k = app.model.keyFor(i); if (i.st === s) return; if (s === 'booked') return app.open('bookform', k); if (s === 'done') return app.open('doneform', k); app.undoable(stOf(s).n, () => W.setStatus(target(app, i), s)); app.render(); },
  reopen(k, app) { app.undoable('Opened again', () => W.reopen(app.model.target(k))); app.render(); },
  setsev(a, app) { const [s] = a.split('~'), id = app.top().a; app.undoable(sevName(+s), () => W.holderOf(id, app.model.issue(id)) && app.store.setIssue(id, { sev: +s }, 'Changed to: ' + sevName(+s))); app.back(); },
  newissue(_, app) { app.st.draft = { sev: 2 }; app.open('editissue'); }, draftsev(s, app) { app.st.draft.sev = +s; app.render(); },
  async placedraft(_, app) { const p = await app.tapHouse({ prompt: 'Tap where it is' }); if (p) { const d = app.st.draft; d.at = p.at; d.room = p.room && (ROOMS.find(r => r.parts.includes(p.room)) || {}).id || null; d.c = p.comp; const s = document.querySelector('form[data-form=issue] [name=room]'); if (s) s.value = d.room || ''; } app.render(); if (app.phone()) app.sheet.set('full'); },
  delissue(id, app) { const t = app.model.issue(id).t; app.back(); app.undoable(`Deleted “${t}”`, () => app.store.remove('mine', id)); app.render(); },
  splitjob(id, app) { const j = app.model.job(id); app.back(); app.undoable('Split up. Each thing is on its own again.', () => { if (j.idea) { app.store.d.gone['jobs:' + id] = Date.now(); app.store.save(); } else W.splitJob(app.model.target('j~' + id)); }); app.render(); },
  pickjob(_, app) { const L = picked(), id = app.top().a; if (L.length < (id ? 1 : 2)) return app.toast(id ? 'Tick at least one.' : 'Tick two or more to make a job.'); if (id) { const h = W.holder(app.model.target('j~' + id)); app.store.put('jobs', { id: h.id, issues: L }); return app.back(); }
    const items = L.map(app.model.issue), tr = items[0].trade; const j = W.makeJob(items.every(i => i.trade === tr) && tr ? tradeName(tr) + ' visit' : 'One visit', tr, L); app.back(); app.open('job', j.id); app.toast('Job made. Rename it if you like.'); },
  pickprint(_, app) { const L = picked(); if (!L.length) return app.toast('Tick what should be on the page.'); app.st.sheetIds = L; app.open('sheet'); }
};
const pinOne = (app, id) => { const i = app.model.issue(id), at = i && app.scene.pinAt(i); return at ? [{ id, at, label: String(ranks(app)[id] || '·'), title: i.t, tone: TONE[i.sev] }] : []; };
registerPlace({ id: 'fix', n: 'To fix', icon: 'fix', order: 20, badge: app => app.model.counts().sev[0], badgeWord: 'to do first',
  subs: [{ id: 'list', n: 'List', render: listTab, pins: listPins, onPin }, { id: 'quotes', n: 'Quotes', render: quotesTab }, { id: 'people', n: 'People', render: peopleTab }], pins: listPins, onPin,
  // From above every marker can be seen; from the street the house hides most of them. Once per visit, and only if the view was left alone.
  onEnter(app) { if (!app.st.fixView && app.st.mode === 'outside' && app.E) { app.st.fixView = 1; app.eng('view', 'aerial'); app.scene.show(); } },
  actions: act,
  inputs: { issuenote(v, app, e) { const id = e.dataset.id; later('i' + id, () => { W.holderOf(id, app.model.issue(id)); app.store.setIssue(id, { note: v }); }); }, jobnote(v, app, e) { const id = e.dataset.id; later('j' + id, () => { const h = W.holder(app.model.target('j~' + id)); app.store.put('jobs', { id: h.id, note: v }); }); }, 'draft.t'(v, app) { app.st.draft.t = v; } },
  changes: { fixshow(v, app) { F(app).show = v; app.render(); }, fixgroup(v, app) { F(app).group = v; app.render(); }, fixby(v, app) { F(app).by = v; app.render(); }, issuedue(v, app, e) { W.holderOf(e.dataset.id, app.model.issue(e.dataset.id)); app.store.setIssue(e.dataset.id, { due: v || null }, v ? 'Due ' + niceDate(v) : 'No due date'); app.toast('Saved'); } },
  forms: { jobname(d, app, f) { const h = W.holder(app.model.target('j~' + f.dataset.id)); app.store.put('jobs', { id: h.id, n: String(d.get('n')).trim() }); app.toast('Renamed'); app.render(); }, pick() {},
    issue(d, app, f) { const s = app.st.draft || {}, id = f.dataset.id, o = { t: String(d.get('t')).trim(), room: d.get('room') || null, trade: d.get('trade') || null, why: String(d.get('why')).trim(), safety: !!d.get('safety'), sev: s.sev, at: s.at || null, c: s.c || null, sys: d.get('sys') || (s.c && (H.systems.find(x => x.c.includes(s.c)) || {}).id) || s.sys || null };
      if (!o.t) return; const r = app.store.put('mine', id ? { id, ...o } : { id: 'm-' + Date.now().toString(36), made: isoToday(), do: '', ...o }); if (id && s.sev) app.store.setIssue(id, { sev: s.sev }); app.st.draft = null; app.st.stack.pop(); if (id) app.render(); else { app.open('issue', r.id); app.toast('Added'); } } },
  details: { issue: { render: issuePage, look: (id, app) => { const i = app.model.issue(id); if (i) app.scene.atIssue(i); }, pins: pinOne }, job: { render: jobPage, pins: (app, id) => (app.model.job(id) || { items: [] }).items.flatMap(i => pinOne(app, i.id)), onPin }, pick: { render: pickPage, full: true }, editissue: { render: editPage, full: true, onClose: app => { app.st.draft = null; }, pins: app => app.st.draft && app.st.draft.at ? [{ id: 'draft', at: app.st.draft.at, label: '·', tone: TONE[app.st.draft.sev] }] : [] },
    sev: { render: (id, app) => ({ title: 'How serious is it?', html: `<p class="help">${esc(app.model.issue(id).t)}</p>` + sevPick('setsev', app.model.issue(id).sev) }) } } });
