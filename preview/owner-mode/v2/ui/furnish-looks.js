// Furnish, Looks and Layouts: ready-made rooms, saved layouts, comparing two, sharing one, and the shopping list.
import { esc, icon, phone, plural, seg, niceDate, isoToday } from './util.js';
import { list, line } from './bits.js';
import { store } from './store.js';
import * as L from './furnish-logic.js';
import { saveFile, shareText } from './places/data.js';
import { F, st, load, defOf, thumb, ic, dollars, items, look as view, roomAt, use, newLayout, replaceAll, saveNow, redraw, show } from './furnish-core.js';
const IDS = ['minimal', 'maximal', 'midcentury', 'coastal', 'retrofuture'], rel = p => new URL(p, import.meta.url).href;

// ---------------------------------------------------------------- looks
/** catalog/layouts/<id>.json: {id, n, blurb, why, rooms:{<room>:{note, items}}}. Pictures sit beside them as <id>.webp. */
export function looks(app) { return F.lookP ||= Promise.all([...IDS].map(i => fetch(rel(`../catalog/layouts/${i}.json`)).then(r => r.ok ? r.json() : null).catch(() => null))).then(a => { F.looks = a.filter(Boolean); if (!F.looks.length) F.lookP = null; redraw(app, true); return F.looks; }); }
const all = k => Object.values(k.rooms).flatMap(r => r.items), cost = Q => { let lo = 0, hi = 0; for (const q of Q) { const d = F.by.get(q.item); if (d && d.price) { lo += d.price[0]; hi += d.price[1]; } } return [Math.round(lo / 100) * 100, Math.round(hi / 100) * 100]; };
const about = p => p[1] ? 'about ' + dollars(p) : '';
const shot = (k, cls = '') => k.shot === false ? '' : `<img class="${cls}" src="${rel(`../catalog/layouts/${k.id}.webp`)}" alt="" width="800" height="500" loading="lazy" onerror="this.remove()">`;
export function page(app) {
  if (!F.cat) load(app); if (!F.looks) { looks(app); return '<p class="help" role="status">Opening the looks.</p>'; } if (!F.looks.length) return '<div class="empty"><p class="do">The looks could not be loaded</p><p class="help">Check the connection and open this page again.</p></div>';
  return `<p class="lead">Whole-house looks to start from. Each one is a new layout, so what you have made stays as it is.</p><ul class="flooks">${F.looks.map(k => `<li><button data-do="furnish.look:${k.id}" data-key="lk:${k.id}">${shot(k)}<b>${esc(k.n)}</b><small>${esc(k.blurb)}</small><small>${plural(all(k).length, 'piece')}${F.cat ? ', ' + about(cost(all(k))) : ''}</small></button></li>`).join('')}</ul>`;
}
function lookPage(id, app) {
  const k = (F.looks || []).find(x => x.id === id), s = st(app); if (!k) { if (!F.looks) { looks(app); return { title: 'Opening', html: '<p class="help">One moment.</p>' }; } return null; }
  const any = items(app).length; return { title: k.n, html: `${shot(k, 'fbig')}<p class="do">${esc(k.why || k.blurb)}</p><h3>Room by room</h3>${any ? seg('furnish.mode', s.mode, [['replace', 'Clear the room first'], ['add', 'Keep what is there']], 'What to do with what is in the room') : ''}<ul class="list frooms">${Object.entries(k.rooms).map(([r, o]) => `<li><span class="plainrow"><b>${esc(L.placeName(r))}</b><small>${esc(o.note)}</small><small>${plural(o.items.length, 'piece')}${F.cat ? ', ' + about(cost(o.items)) : ''}</small></span><button class="btn" data-do="furnish.apply:${id}~${r}" data-key="ap:${r}" aria-label="Try it in the ${esc(L.low(L.placeName(r)))}">Try it</button></li>`).join('')}</ul><p class="help">Prices are typical for each kind of piece, added up. They are not quotes.</p>`,
    foot: `<button class="btn main" data-do="furnish.apply:${id}" data-key="apall">Put it in the whole house</button>` };
}
async function apply(a, app) {
  const [id, r] = a.split('~'), k = F.looks.find(x => x.id === id), s = st(app); if (!app.E || !app.E.items) return app.toast('The 3D view is not running, so the look cannot be shown.'); if (s.busy) return; s.busy = true;
  try { await load(app); await app.E.items.ready(); const old = store.layouts.current(), before = app.E.items.list(), prev = old && old.id; saveNow(app, false);
    const res = L.applyLook(before, k, r ? [r] : null, { mode: r && s.mode === 'add' ? 'add' : 'replace', roomAt: roomAt(app), defOf }), name = r ? L.placeName(r) : 'House';
    // A look goes into a layout of its own. Trying more rooms keeps working on that one until someone changes it by hand.
    const go = !r || !old || old.mine || !old.from; let made = null; app.toast('Bringing in the furniture', 20000);
    if (go) { made = await newLayout(app, r ? (old && before.length ? `${old.n}, ${L.low(name)} ${L.low(k.n)}` : `${k.n} ${L.low(name)}`).slice(0, 60) : k.n, before, { from: id, style: id, mine: false }); await replaceAll(app, r ? res.list : L.applyLook([], k, null, { mode: 'replace', roomAt: roomAt(app), defOf }).list); store.layouts.put({ id: made.id, n: made.n, mine: false }); } else await replaceAll(app, res.list);
    view(app, r || (app.st.mode === 'walk' ? L.placeAt(roomAt(app), 28, 38) : 'family')); if (!r && app.st.mode !== 'walk') app.eng('view', 'doll'); if (phone()) app.sheet.set('peek'); app.render();
    app.toast(`${k.n}: ${plural(res.added, 'piece')}${res.left ? `. ${res.left} left out, no room` : ''}${made ? '. Saved as a new layout' : ''}`, { undo: async () => { if (made) { await use(app, prev); store.layouts.remove(made.id); } else await replaceAll(app, before); app.render(); app.toast('Back as it was'); }, ms: 9000 });
  } catch (e) { console.error(e); app.toast('That did not work. Your layout was not changed.', 5000); } finally { s.busy = false; }
}

// ---------------------------------------------------------------- saved layouts
const day = at => at ? niceDate(String(at).slice(0, 10)) : '';
export function layouts(app) {
  if (!F.cat) load(app); const A = store.layouts.list(), cur = store.d.layout, now = store.layouts.current();
  return `${now ? `<section class="fnow"><p class="help">In the house now</p><h3>${esc(now.n)}</h3><p class="help">${plural(items(app).length, 'piece')}. Saves by itself.</p><div class="acts"><button class="btn main" data-do="open:flist~${now.id}" data-key="ll">${ic('list')}Shopping list</button><button class="btn" data-do="open:flay~${now.id}" data-key="lo">Name, copy, share</button></div></section>` : `<div class="empty"><p class="do">No furniture in the house</p><p class="help">Pick a layout below, or add a first piece and one is made for you.</p></div>`}
    ${A.length ? `<h3>Your layouts</h3><ul class="list">${[...A].sort((a, b) => String(b.at).localeCompare(String(a.at))).map(l => `<li class="saved"><button class="line" data-do="furnish.use:${l.id}" data-key="u:${l.id}" aria-pressed="${l.id === cur}"><i class="frad" aria-hidden="true"></i><span><b>${esc(l.n)}</b><small>${plural(l.items.length, 'piece')}${l.at ? ', changed ' + day(l.at) : ''}</small></span></button><button class="tool" data-do="open:flay~${l.id}" data-key="m:${l.id}" aria-label="More about ${esc(l.n)}">${icon('more')}</button></li>`).join('')}</ul>` : ''}
    <div class="acts">${A.length > 1 ? `<button class="btn" data-do="furnish.compare" data-key="cmp">${ic('swap')}Compare two</button>` : ''}<button class="btn" data-do="furnish.blank" data-key="blk">${icon('plus')}Start an empty one</button></div><label class="btn wide">${icon('file')}Open a layout file<input type="file" class="vh" accept=".json,application/json" data-in="furnish.file" data-key="ffile"></label>`;
}
function layPage(id, app) {
  const l = store.layouts.get(id); if (!l) return null; return { title: l.n, html: `<form data-form="furnish.name" data-loose><input type="hidden" name="id" value="${esc(id)}"><div class="row"><label class="f"><span>Name</span><input name="n" maxlength="60" value="${esc(l.n)}" required></label><button class="btn">Rename</button></div></form>${list([
    line('open:flist~' + id, 'Shopping list', 'Every piece, room by room, with typical prices'), ...(id === store.d.layout ? [] : [line('furnish.use:' + id, 'Put this one in the house', plural(l.items.length, 'piece'), { end: '' })]), line('furnish.dup:' + id, 'Make a copy', 'Change the copy and keep this one', { end: '' }), line('furnish.link:' + id, 'Copy a link to it', 'Opens the same furniture on another phone. No prices you typed.', { end: '' }), line('furnish.save:' + id, 'Save it as a file', 'To keep, or to send', { end: '' })])}<button class="linkish danger" data-do="furnish.drop:${id}">Delete this layout</button>` };
}

// ---------------------------------------------------------------- compare
function compare(_, app) {
  const s = st(app), A = store.layouts.list(), [a, b] = s.pair || []; const x = store.layouts.get(a), y = store.layouts.get(b); if (!x || !y) return null; const o = (cur, not) => A.map(l => `<option value="${l.id}"${l.id === cur ? ' selected' : ''}${l.id === not ? ' disabled' : ''}>${esc(l.n)}</option>`).join('');
  const D = L.difference(x.items, y.items, defOf), sum = l => { const t = L.shopping(l.items, defOf, roomAt(app)); return dollars([t.lo, t.hi]); }, col = (l, d) => `<div><h3>${esc(l.n)}</h3><p>${plural(l.items.length, 'piece')}</p><p class="help">${sum(l)} typical</p><p class="help">${d.length ? 'Only here' : 'Nothing only here'}</p><ul class="bul">${d.slice(0, 30).map(([n, c]) => `<li>${esc(n)}${c > 1 ? ` (${c})` : ''}</li>`).join('')}</ul></div>`, on = store.d.layout;
  return { title: 'Compare two', html: `<div class="pair"><label class="f"><span>First</span><select data-in="furnish.pa" data-key="pa">${o(a, b)}</select></label><label class="f"><span>Second</span><select data-in="furnish.pb" data-key="pb">${o(b, a)}</select></label></div><p class="help">Switch with the buttons below. The view stays where it is.</p><div class="fcmp">${col(x, D.a)}${col(y, D.b)}</div>`, foot: [x, y].map(l => `<button class="btn" data-do="furnish.flip:${l.id}" data-key="fl:${l.id}" aria-pressed="${l.id === on}">${esc(l.n)}</button>`).join('') };
}

// ---------------------------------------------------------------- shopping list
const row = (r, l, app) => { const got = (l.got || {})[r.key], s = r.size; return `<li class="fbuy${got ? ' got' : ''}"><button role="checkbox" aria-checked="${!!got}" data-do="furnish.got:${esc(l.id + '~' + r.key)}" data-key="g:${esc(r.key)}" aria-label="Got it: ${esc(r.n)}"><i aria-hidden="true"></i></button><span><b>${esc(r.n)}${r.count > 1 ? ` <span class="tagword">× ${r.count}</span>` : ''}</b><small>${[s && (r.d && r.d.place === 'rug' ? L.feet(s.w) + ' by ' + L.feet(s.d) : L.dims(s)), L.finishOf(r, r.d)].filter(Boolean).map(esc).join('. ')}</small>${r.real && L.webLink(r.real.url) ? `<a class="linkish" href="${esc(L.webLink(r.real.url))}" target="_blank" rel="noopener noreferrer">Store page</a>` : r.d && (r.d.refs || []).length ? `<button class="linkish" data-do="open:fitem~${r.item}">Real ones about this size</button>` : ''}</span><span class="amt">${r.own ? 'Yours' : r.price ? dollars([r.price[0] * r.count, r.price[1] * r.count]) : ''}</span></li>`; };
const left = (T, l) => { let lo = 0, hi = 0, n = 0; for (const g of T.rooms) for (const r of g.rows) if (!r.own && !(l.got || {})[r.key]) { n += r.count; if (r.price) { lo += r.price[0] * r.count; hi += r.price[1] * r.count; } } return { lo, hi, n }; };
const live = (l, app) => l.id === store.d.layout && app.E ? { ...l, items: items(app) } : l;
function listPage(id, app) {
  const l0 = store.layouts.get(id); if (!l0) return null; if (!F.cat) { load(app); return { title: 'Shopping list', html: '<p class="help">One moment.</p>' }; } const l = live(l0, app), T = L.shopping(l.items, defOf, roomAt(app)), R = left(T, l); if (!T.n) return { title: 'Shopping list', html: '<div class="empty"><p class="do">Nothing on it yet</p><p class="help">Pieces you put in this layout are listed here, room by room.</p></div>' };
  return { title: 'Shopping list', html: `<p class="help">${esc(l.n)}. ${plural(T.n, 'piece')}.</p><p class="cost"><b>${dollars([R.lo, R.hi])}</b> <span class="tagword">${R.n < T.n ? 'still to buy' : 'for everything'}</span></p><p class="help">Typical prices for each kind of piece${T.rooms.some(g => g.rows.some(r => r.real && r.real.price)) ? ', and the prices you typed' : ''}. Not quotes. Delivery and tax are extra.</p>${T.rooms.map(g => `<section><div class="gh fgh"><h3>${esc(L.placeName(g.room))}</h3><span class="amt">${g.know ? dollars([g.lo, g.hi]) : ''}</span></div><ul class="list">${g.rows.map(r => row(r, l, app)).join('')}</ul></section>`).join('')}`,
    foot: `<button class="btn main" data-do="furnish.print:${id}">${icon('print')}Print</button><button class="btn" data-do="furnish.text:${id}">${icon('share')}Send as text</button>` };
}
const textOf = (l, app) => { const T = L.shopping(l.items, defOf, roomAt(app)); return `${l.n}: shopping list\n` + T.rooms.map(g => `\n${L.placeName(g.room)}${g.know ? ` (${dollars([g.lo, g.hi])} typical)` : ''}\n` + g.rows.map(r => `- ${r.count > 1 ? r.count + ' x ' : ''}${r.n}${r.size ? ', ' + L.dims(r.size) : ''}${L.finishOf(r, r.d) ? ', ' + L.finishOf(r, r.d) : ''}${r.real && r.real.url ? '\n  ' + r.real.url : ''}`).join('\n')).join('\n') + `\n\nAll together: ${dollars([T.lo, T.hi])}. Typical prices, not quotes.`; };
function printList(l, app) {
  const T = L.shopping(l.items, defOf, roomAt(app)), p = document.querySelector('#print') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'print' }));
  p.innerHTML = `<header><h1>${esc(l.n)}</h1><p>Shopping list, ${niceDate(isoToday())}. ${plural(T.n, 'piece')}, ${dollars([T.lo, T.hi])}. Typical prices, not quotes.</p></header>` + T.rooms.map(g => `<section><h2>${esc(L.placeName(g.room))}${g.know ? `, ${dollars([g.lo, g.hi])}` : ''}</h2><table class="fprint">${g.rows.map(r => `<tr><td>${(l.got || {})[r.key] ? '☑' : '☐'}</td><td><b>${esc(r.n)}</b>${r.count > 1 ? ' × ' + r.count : ''}<br>${esc([r.size && L.dims(r.size), L.finishOf(r, r.d)].filter(Boolean).join('. '))}</td><td>${r.own ? 'Yours' : r.price ? dollars([r.price[0] * r.count, r.price[1] * r.count]) : ''}</td></tr>`).join('')}</table></section>`).join('');
  print();
}

// ---------------------------------------------------------------- sharing
const known = i => F.by.has(i);
async function linkTo(l) { return location.href.split('#')[0] + '#fl=' + await L.pack(l); }
/** A layout that came in a link or a file: shown in the house, kept only if asked. */
async function incoming(app, o) { if (!o.items.length) return app.toast('There is no furniture in it.', 5000); if (app.E) saveNow(app, false); F.preview = { n: o.n, items: o.items, dropped: o.dropped }; app.go('furnish', 'layouts'); app.open('fshared'); if (await show(app, o.items) && app.st.mode === 'outside') app.setMode('doll'); }
export async function fromLink(app) { const m = /^#fl=(.+)$/.exec(location.hash); if (!m) return; history.replaceState(history.state, '', location.pathname + location.search); try { await load(app); await incoming(app, await L.unpack(m[1], F.cat ? known : null)); } catch (e) { console.warn(e); app.toast('That link is not a complete layout. Ask for it again, or send a file.', 6000); } }
const shared = (_, app) => { const p = F.preview; if (!p) return null; const T = F.cat ? L.shopping(p.items, defOf, roomAt(app)) : null; return { title: p.n, html: `<p class="do">This layout was sent to you. You are looking at it now; your own is untouched.</p><p class="help">${plural(p.items.length, 'piece')}${T && T.know ? ', ' + about([T.lo, T.hi]) : ''}.${p.dropped ? ` ${p.dropped} could not be read.` : ''}</p>${T ? `<ul class="bul">${T.rooms.map(g => `<li>${esc(L.placeName(g.room))}: ${plural(g.n, 'piece')}</li>`).join('')}</ul>` : ''}`, foot: '<button class="btn main" data-do="furnish.keep">Keep it</button><button class="btn" data-do="back">No thanks</button>' }; };

export default {
  actions: {
    'furnish.look'(id, app) { app.open('flook', id); }, 'furnish.mode'(m, app) { st(app).mode = m; app.render(); }, 'furnish.apply': apply,
    async 'furnish.use'(id, app) { if (id === store.d.layout) return; await use(app, id); if (app.st.mode === 'outside') app.setMode('doll'); app.render(); app.toast(store.layouts.get(id).n, 1600); },
    'furnish.blank'(_, app) { return newLayout(app, 'New layout', []).then(l => { app.render(); app.toast(`${l.n} is empty. The other one is saved.`); }); },
    async 'furnish.dup'(id, app) { if (app.E) saveNow(app, false); const l = store.layouts.get(id); app.clearStack(); await newLayout(app, l.n + ' copy', structuredClone(l.items), { mine: true, ...(l.style ? { style: l.style } : {}) }); app.render(); app.toast('Copied. You are now working on the copy.'); },
    async 'furnish.drop'(id, app) { const was = store.d.layout, d = structuredClone(store.d), n = store.layouts.get(id).n; app.clearStack(); if (was === id) { saveNow(app, false); await use(app, null); } store.layouts.remove(id); app.render(); app.toast(n + ' deleted', { undo: async () => { store.replace(d); await use(app, was); app.render(); app.toast('It is back'); } }); },
    async 'furnish.link'(id, app) { if (app.E) saveNow(app, false); try { const u = await linkTo(store.layouts.get(id)); if (u.length > 30000) return app.toast('This layout is too big for a link. Save it as a file instead.', 5000); if (phone() && navigator.share) try { await navigator.share({ title: store.layouts.get(id).n, url: u }); return; } catch (e) { if (e.name === 'AbortError') return; } await navigator.clipboard.writeText(u); app.toast('Link copied'); } catch (e) { app.toast('The link could not be copied. Save it as a file instead.', 5000); } },
    'furnish.save'(id, app) { if (app.E) saveNow(app, false); const l = store.layouts.get(id), o = { app: '514-key-ct', kind: 'layout', v: 1, n: l.n, items: l.items }; saveFile(new Blob([JSON.stringify(o, null, 1)], { type: 'application/json' }), 'layout-' + (l.n.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'house') + '.json'); app.toast('Saved as a file'); },
    'furnish.compare'(_, app) { if (app.E) saveNow(app, false); const A = store.layouts.list(), c = store.layouts.current() || A[0], s = st(app); if (!s.pair || !s.pair.every(i => store.layouts.get(i)) || !s.pair.includes(c.id)) s.pair = [c.id, A.filter(l => l !== c).sort((a, b) => String(b.at).localeCompare(String(a.at)))[0].id]; app.open('fcompare'); if (app.st.mode === 'outside') app.setMode('doll'); },
    async 'furnish.flip'(id, app) { if (id !== store.d.layout) await use(app, id); app.render(); },
    'furnish.got'(a, app) { const i = a.indexOf('~'), id = a.slice(0, i), k = a.slice(i + 1), l = store.layouts.get(id), g = { ...(l.got || {}) }; g[k] ? delete g[k] : g[k] = isoToday(); store.layouts.put({ id, got: g }); app.render(); },
    'furnish.text'(id, app) { return shareText(app, textOf(live(store.layouts.get(id), app), app)); }, 'furnish.print'(id, app) { printList(live(store.layouts.get(id), app), app); },
    async 'furnish.keep'(_, app) { const p = F.preview; F.preview = null; F.kept = true; app.clearStack(); const own = app.E ? app.E.items.list() : p.items; await newLayout(app, p.n, own.length ? own : p.items, { mine: true }); app.go('furnish', 'arrange'); app.toast('Kept with your layouts'); }
  },
  changes: { 'furnish.pa'(v, app) { st(app).pair[0] = v; app.render(); }, 'furnish.pb'(v, app) { st(app).pair[1] = v; app.render(); },
    async 'furnish.file'(files, app, el) { const f = files[0]; el.value = ''; if (!f) return; try { if (f.size > 4e6) throw new Error('big'); const o = JSON.parse(await f.text()); if (o.kind !== 'layout') throw new Error('kind'); await load(app); await incoming(app, L.safeLayout(o, F.cat ? known : null)); } catch (e) { app.toast('That file is not a furniture layout.', 5000); } } },
  forms: { 'furnish.name'(d, app) { const n = String(d.get('n')).trim(), id = String(d.get('id')); if (n) store.layouts.put({ id, n }); app.render(); app.toast('Renamed', 1600); } },
  details: { flook: lookPage, flay: layPage, flist: { render: listPage, full: true }, fcompare: compare, fshared: { render: shared, onClose(app) { if (F.preview) { F.preview = null; use(app, store.d.layout); } } } }
};
