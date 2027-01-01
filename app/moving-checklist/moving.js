// The moving checklist page. What is on the list, and when, is in ../v2/ui/moving-list.js. What people tick is saved by ../v2/ui/store.js with the rest of the house app.
import { $, $$, esc, icon, isoToday, relDay, daysTo, niceDate, plural, clamp } from '../v2/ui/util.js';
import { store, merge, newId } from '../v2/ui/store.js';
import { loaderSVG } from '../v2/ui/plan.js';
import { ANCHORS, view, k, pack, unpack } from '../v2/ui/moving-list.js';

const st = { tab: 'todo', edit: false, hide: false, open: null, dates: null, incoming: null, undo: null };
const keep = (m, v) => { try { if (v === undefined) return JSON.parse(sessionStorage.getItem('kc-moving.' + m)); sessionStorage.setItem('kc-moving.' + m, JSON.stringify(v)); } catch (e) { /* only a convenience */ } return null; };
st.open = keep('open'); st.tab = keep('tab') === 'shop' ? 'shop' : 'todo';

// ---------- pieces
const when = i => { if (!i.due || i.done) return ''; const n = daysTo(i.due), w = i.at && i.at[0] === 'homestead' ? 'File by ' + niceDate(i.due) : n < 0 ? 'Was due ' + relDay(i.due) : 'By ' + relDay(i.due).replace(/^on /, ''); return `<span class="due${i.late ? ' late' : n <= 2 ? ' soon' : ''}">${esc(w)}</span>`; };
const item = (i, where = '') => { const out = i.href && /^https?:/.test(i.href); return `<div class="item${i.done ? ' done' : ''}${i.off ? ' off' : ''}">`
  + (i.off ? `<span class="tick"><span><b>${esc(i.t)}</b></span></span>` : `<label class="tick"><input type="checkbox" data-tick="${esc(i.id)}" data-key="${where}t${esc(i.id)}"${i.done ? ' checked' : ''}><span><b>${esc(i.t)}</b>${i.s && !where ? `<small>${esc(i.s)}</small>` : ''}${when(i)}</span></label>`)
  + (st.edit && !where ? `<button class="btn" data-do="${i.own ? 'del' : i.off ? 'on' : 'off'}:${esc(i.id)}" data-key="e${esc(i.id)}" aria-label="${i.own ? 'Delete' : i.off ? 'Put back' : 'Remove'}: ${esc(i.t)}">${i.own ? 'Delete' : i.off ? 'Put back' : 'Remove'}</button>` : i.href && !i.off ? `<a class="go" href="${esc(i.href)}"${out ? ' target="_blank" rel="noopener noreferrer"' : ''}>${esc(i.n)}</a>` : '') + '</div>'; };
const group = g => { const L = g.items.filter(i => (st.edit || !i.off) && !(st.hide && i.done)), open = st.open.includes(g.id);
  return `<details data-group="${g.id}"${open ? ' open' : ''}><summary data-key="g${g.id}"><span><b>${esc(g.n)}</b></span><span class="n${g.left ? '' : ' ok'}">${!g.total ? 'None' : g.left ? `${g.left} left` : 'Done'}</span></summary>${g.s ? `<p class="help">${esc(g.s)}</p>` : ''}${L.map(i => item(i)).join('') || (g.items.length ? '<p class="help">Everything here is ticked.</p>' : '')}
    <form class="add" data-group="${g.id}"><div class="row"><input name="t" maxlength="160" required placeholder="Add your own" aria-label="Add your own to ${esc(g.n)}" autocomplete="off" enterkeyhint="done" data-key="a${g.id}"><button class="btn">Add</button></div></form></details>`; };
const datesBox = v => { const set = Object.values(v.dates).filter(Boolean).length, open = st.dates ?? !set; return `<details class="dates" data-dates${open ? ' open' : ''}><summary data-key="dates"><b>Your dates</b><small>${set ? Object.keys(ANCHORS).filter(a => v.dates[a]).map(a => niceDate(v.dates[a]).replace(/, \d+$/, '')).join(', ') : 'Not set'}</small></summary><div class="row3">${Object.entries(ANCHORS).map(([a, n]) => `<label class="f"><span>${n}</span><input type="date" data-date="${a}" data-key="d${a}" value="${v.dates[a]}" min="2026-01-01" max="2099-12-31"></label>`).join('')}</div><p class="help">These work out when each thing is due. They stay on this device and are never on the website.</p></details>`; };

// ---------- drawing the page
function render() {
  const v = view(store.d.found, isoToday()), T = v.tabs[st.tab], c = v[st.tab], f = document.activeElement, fk = f && f.dataset && f.dataset.key, typed = $$('form.add input').map(e => [e.dataset.key, e.value]), y = scrollY;
  if (!st.open) { const first = v.tabs.todo.find(g => g.left) || v.tabs.todo[0]; st.open = [first.id, v.tabs.shop[0].id]; }
  const did = c.n - c.left, words = st.tab === 'todo' ? 'done' : 'bought';
  $('#head').innerHTML = `<a class="home" href="../v2/">${icon('back')}514 Key Ct</a><div class="hero"><div><h1>Moving checklist</h1><p class="count" id="count"><b>${did} of ${c.n}</b> ${words}</p></div>${loaderSVG().replace('<path', '<path class="ghost" d=""/><path')}</div>`
    + (store.ok ? '' : '<p class="notice" role="alert"><span>This browser is not saving what you tick. Private windows do that. Open the page in a normal window.</span></p>') + (st.incoming ? `<section class="incoming"><h2>Checklist from another device</h2><p>${plural(st.incoming.n, 'change')} to add. Where both of you changed the same thing, the newest wins.</p><div class="acts"><button class="btn" data-do="take">Add to this device</button><button class="btn no" data-do="leave">Not now</button></div></section>` : '') + datesBox(v);
  const draw = $('.hero .draw'), paths = $$('path', draw); paths[0].setAttribute('d', paths[1].getAttribute('d')); draw.style.setProperty('--f', clamp(c.n ? did / c.n : 0, 0, 1));
  const N = v.next.slice(0, 6), dated = Object.values(v.dates).some(Boolean);
  $('#list').innerHTML = `<div class="tabbar"><div class="seg" role="group" aria-label="Which list">${[['todo', 'To do', v.todo.left], ['shop', 'Shopping', v.shop.left]].map(([id, n, left]) => `<button data-do="tab:${id}" data-key="tab${id}" aria-pressed="${st.tab === id}"><span>${n}${left ? ` (${left})` : ''}</span></button>`).join('')}</div></div>`
    + (st.tab === 'todo' && dated ? `<section class="next"><h2>${N.length ? 'Due this week' : 'Nothing due this week'}</h2>${N.map(i => item(i, 'n')).join('')}${v.next.length > N.length ? `<p class="help">And ${v.next.length - N.length} more below.</p>` : !N.length && v.later ? `<p class="help">Next: ${esc(v.later.t)}, by ${esc(relDay(v.later.due).replace(/^on /, ''))}.</p>` : ''}</section>` : '')
    + T.map(group).join('')
    + `<div class="tools2"><button class="btn main" data-do="send">${icon('share')}Send to another phone</button><button class="btn" data-do="print">${icon('print')}Print</button><button class="btn" data-do="hide" data-key="hide" aria-pressed="${st.hide}">Hide done</button><button class="btn" data-do="edit" data-key="edit" aria-pressed="${st.edit}">${st.edit ? 'Done editing' : 'Edit list'}</button></div>
      <p class="help last">What you tick is saved in this browser only. To match a second phone, send it over and have them do the same back. Box counts are estimates.</p>`;
  for (const [key, val] of typed) { const e = $$('form.add input').find(x => x.dataset.key === key); if (e) e.value = val; }
  if (fk) { const e = $$('[data-key]').find(x => x.dataset.key === fk) || (fk.startsWith('nt') && $('.next [data-key]')); if (e) e.focus({ preventScroll: true }); }
  scrollTo(0, y); theme();
}
const dark = matchMedia('(prefers-color-scheme: dark)');
function theme() { const t = store.local.theme, d = t === 'dark' || t !== 'light' && dark.matches; document.documentElement.dataset.theme = d ? 'dark' : 'light'; $('meta[name=theme-color]').content = d ? '#1c2328' : '#f8f8f6'; }
dark.addEventListener('change', theme);

let timer; function toast(m, undo) { st.undo = undo || null; $('#toast').innerHTML = `<span>${esc(m)}</span>${undo ? '<button data-do="undo">Undo</button>' : ''}`; $('#toast').classList.add('on'); clearTimeout(timer); timer = setTimeout(() => { $('#toast').classList.remove('on'); st.undo = null; }, undo ? 7000 : 3500); }
// Put one saved value back to what it was. Goes through setMap, so the other phone hears about it too.
const set = (key, v, say) => { const was = store.d.found[key] ?? null; store.setMap('found', key, v); render(); if (say) toast(say, () => { store.setMap('found', key, was); render(); }); };

// ---------- what the buttons do
const acts = {
  tab(t) { st.tab = t; keep('tab', t); render(); scrollTo(0, Math.min(scrollY, $('#list').offsetTop)); },
  edit() { st.edit = !st.edit; render(); }, hide() { st.hide = !st.hide; render(); },
  off(id) { set(k.tick(id), 'x', 'Removed'); }, on(id) { set(k.tick(id), null); }, del(id) { set(k.own(id), null, 'Deleted'); },
  undo() { const f = st.undo; $('#toast').classList.remove('on'); st.undo = null; if (f) f(); },
  async send() { const url = location.origin + location.pathname + '#add=' + await pack(store.d); try { if (navigator.share) await navigator.share({ title: 'Moving checklist', url }); else { await navigator.clipboard.writeText(url); toast('Link copied. Open it on the other phone.'); } } catch (e) { if (e.name !== 'AbortError') prompt('Copy this link and open it on the other phone.', url); } },
  take() { const x = st.incoming; st.incoming = null; store.reread(); const was = structuredClone(store.d); store.replace(merge(store.d, x.raw, store.local.dev).d); render(); toast('Added', () => { store.replace(was); render(); }); }, leave() { st.incoming = null; render(); },
  print() { paper(); window.print(); }
};
function paper() { const v = view(store.d.found, isoToday()); $('#print').innerHTML = `<h1>${st.tab === 'todo' ? 'Moving checklist' : 'Moving shopping list'}</h1>` + v.tabs[st.tab].filter(g => g.left).map(g => `<h2>${esc(g.n)}</h2><ul>${g.items.filter(i => !i.done && !i.off).map(i => `<li><b>${esc(i.t)}</b>${i.due ? ` (${esc(niceDate(i.due))})` : ''}${i.s ? '. ' + esc(i.s) : ''}</li>`).join('')}</ul>`).join(''); }
addEventListener('beforeprint', paper);
document.addEventListener('click', e => { const b = e.target.closest('[data-do]'); if (!b) return; const [n, a] = b.dataset.do.split(':'); if (acts[n]) acts[n](a); });
document.addEventListener('change', e => { const d = e.target.dataset; if (d.tick) { set(k.tick(d.tick), e.target.checked ? '1' : null); } });
// A date box fires while someone is still typing the year, so wait until they leave it or pick a day.
const dated = e => { const a = e.target.dataset && e.target.dataset.date; if (!a) return; const v = e.target.value; if (v === (store.d.found[k.date(a)] || '') || v && (v < '2026' || v > '2100')) return; st.dates = true; set(k.date(a), v || null); };
document.addEventListener('change', dated);
document.addEventListener('submit', e => { const f = e.target.closest('form.add'); if (!f) return; e.preventDefault(); const t = f.elements.t.value.trim(); if (!t) return; f.elements.t.value = ''; const id = newId('o'); set(k.own(id), JSON.stringify({ t, g: f.dataset.group }), 'Added'); });
document.addEventListener('toggle', e => { const d = e.target; if (d.dataset.group) { st.open = st.open.filter(x => x !== d.dataset.group); if (d.open) st.open.push(d.dataset.group); keep('open', st.open); } else if (d.matches('[data-dates]')) st.dates = d.open; }, true);

// A list someone sent. Ask before adding it, and take it out of the address so a reload does not ask again.
async function incoming() {
  if (!location.hash.startsWith('#add=')) return; const raw = await unpack(location.hash.slice(5)); history.replaceState(null, '', location.pathname + location.search);
  if (!raw) return toast('That link is damaged. Ask for it again.'); const n = merge(store.d, raw, store.local.dev).rep.changed.length; if (!n) return toast('This device already has everything in that link.'); st.incoming = { raw, n }; render(); scrollTo(0, 0);
}
addEventListener('hashchange', incoming); store.onSwap(render); document.addEventListener('visibilitychange', () => { if (!document.hidden && !document.activeElement.matches('input:not([type=checkbox])')) render(); });
render(); incoming();
