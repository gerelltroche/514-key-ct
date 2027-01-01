// Furnish, Shop: browse, look closely, choose a color, type in the size of a real one, put it in the house.
import { esc, icon, sw, niceDate, isoToday } from './util.js';
import { opts, field } from './bits.js';
import { store } from './store.js';
import * as L from './furnish-logic.js';
import { F, st, load, defOf, thumb, slotPick, ic, dollars, roomPick, room, add, favs, items, sizeOf, STYLES } from './furnish-core.js';

// ---------------------------------------------------------------- the shelf
const heart = d => `<button class="fhrt" data-do="furnish.fav:${d.id}" data-key="fav:${d.id}" aria-pressed="${favs().includes(d.id)}" aria-label="${favs().includes(d.id) ? 'Take out of favorites' : 'Keep as a favorite'}: ${esc(d.n)}">${ic('heart')}</button>`;
const card = d => `<li class="fcd"><button data-do="furnish.item:${d.id}" data-key="it:${d.id}">${thumb(d)}<b>${esc(d.n)}</b><small>${L.shortSize(d)}</small><small>${dollars(d.price)}</small></button>${heart(d)}</li>`;
export const grid = Ls => `<ul class="fgrid">${Ls.map(card).join('')}</ul>`;
const rail = (t, ids) => { const X = ids.map(i => F.by.get(i)).filter(Boolean); return X.length ? `<h3>${t}</h3><ul class="frail">${X.map(d => `<li><button data-do="furnish.item:${d.id}" data-key="r:${t[0]}${d.id}">${thumb(d)}<small>${esc(d.n)}</small></button></li>`).join('')}</ul>` : ''; };
const chip = (act, on, t) => `<button data-do="${act}" data-key="${act}" aria-pressed="${on}">${esc(t)}</button>`;
export function found(app) { const s = st(app); return L.browse(F.cat.items, { q: s.q, cat: s.cat, style: s.style, sort: s.sort, fit: s.fit ? room(app) : '', ids: s.only === 'fav' ? favs() : null }); }
function shelf(app) {
  const s = st(app), X = found(app), plain = !s.q && !s.cat && !s.style && !s.only; const clear = s.q || s.cat || s.style || s.fit || s.only;
  return (plain ? rail('Used lately', store.local.fRecent || []) : '') + (X.length ? `<p class="help fcount" role="status">${X.length === 1 ? '1 piece' : X.length + ' pieces'}${s.fit ? ` that fit the ${L.low(L.placeName(room(app)))} when it is empty` : ''}</p>${grid(X)}`
    : `<div class="empty"><p class="do">${s.only === 'fav' ? 'No favorites yet' : 'Nothing matches'}</p><p class="help">${s.only === 'fav' ? 'Tap the heart on a piece to keep it here.' : 'Try fewer words, or take off a filter.'}</p>${clear ? '<div class="acts"><button class="btn" data-do="furnish.clear">Show everything</button></div>' : ''}</div>`);
}
export function shop(app) {
  const s = st(app); if (!F.cat) { load(app); return F.error ? `<div class="empty"><p class="do">${F.error}</p><div class="acts"><button class="btn" data-do="furnish.reload">Try again</button></div></div>` : '<p class="help" role="status">Opening the shop.</p>'; }
  const have = new Set(F.cat.items.map(d => d.cat)), cats = F.cat.cats.filter(c => have.has(c.id));
  return `<div class="fseek"><input type="search" data-in="furnish.q" data-key="fq" value="${esc(s.q)}" placeholder="Sofa, blue rug, round table" aria-label="Search furniture" enterkeyhint="search" autocomplete="off"></div>
    <div class="fchips" role="group" aria-label="Kind">${chip('furnish.cat:', !s.cat && !s.only, 'All')}${chip('furnish.only:fav', s.only === 'fav', 'Favorites')}${cats.map(c => chip('furnish.cat:' + c.id, s.cat === c.id, c.n)).join('')}</div>
    <div class="fopt"><select data-in="furnish.style" data-key="fstyle" aria-label="Style">${opts([['', 'Any style'], ...STYLES().map(x => [x.id, x.n])], s.style)}</select><select data-in="furnish.sort" data-key="fsort" aria-label="Order">${opts([['', 'Best match'], ['small', 'Smallest first'], ['price', 'Lowest price first']], s.sort)}</select></div>
    <div class="fopt froom"><label><span>For the</span>${roomPick('furnish.room', room(app))}</label></div>${sw('furnish.fit', s.fit, 'Only what fits this room')}
    <button class="line freal" data-do="open:freal" data-key="freal"><i class="ico">${icon('ruler')}</i><span><b>Looking at a real one?</b><small>Type its size and see it in the house</small></span>${icon('next')}</button>
    <div id="fshelf">${shelf(app)}</div>${owned(app)}`;
}
/** Boxes kept from the earlier "Will it fit" page, and any made since. */
export function owned(app) { const B = store.d.boxes; return B.length ? `<h3>Things you own</h3><ul class="list">${B.map(b => `<li class="saved"><button class="line" data-do="furnish.box:${b.id}" data-key="bx:${b.id}"><i class="ico">${icon('box')}</i><span><b>${esc(b.name)}</b><small>${L.dims({ w: b.w * 12, d: b.d * 12, h: b.h * 12 })}</small></span><span class="btnish">Put in</span></button><button class="tool" data-do="furnish.unbox:${b.id}" aria-label="Remove ${esc(b.name)}">${icon('close')}</button></li>`).join('')}</ul>` : ''; }

// ---------------------------------------------------------------- one piece, up close
/** The piece in front view beside a person and an ordinary inside door, all at one scale. */
export function scale(d, real) {
  const z = real || d, flat = d.place === 'rug', H0 = flat ? z.d : z.h, up = d.place === 'wall' ? Math.max(0, 58 - H0 / 2) : d.place === 'top' ? 30 : d.place === 'ceiling' ? Math.max(0, 96 - H0) : 0, W = z.w + 96, T = Math.max(86, flat ? 0 : up + H0 + 4), x = 60, k = v => Math.round(v * 10) / 10;
  if (flat) { const m = Math.max(z.w, 72), V = z.d + 14; return `<svg class="fscale" viewBox="-8 -10 ${k(m + 130)} ${k(V + 12)}" role="img" aria-label="From above, next to a three-seat sofa 7 ft wide"><rect class="it" x="0" y="0" width="${k(z.w)}" height="${k(z.d)}"/><g class="ref"><rect x="${k(z.w + 18)}" y="0" width="36" height="84" rx="4"/><path d="M${k(z.w + 26)} 6v72"/></g><text x="${k(z.w / 2)}" y="${k(z.d + 11)}">${L.feet(z.w)} by ${L.feet(z.d)}</text><text x="${k(z.w + 36)}" y="95">7 ft sofa</text></svg>`; }
  return `<svg class="fscale" viewBox="-4 ${k(-T)} ${k(W + 12)} ${k(T + 14)}" role="img" aria-label="Front view next to a person 5 ft 7 in tall and a door 6 ft 8 in high"><path class="fl" d="M-4 0H${k(W + 8)}"/><g class="ref"><path d="M4 0V-80H34V0M30-38v3"/><circle cx="47" cy="-62" r="4.600"/><path d="M47-57c-5 0-7 2-7 6v18h2.500V0h3.500v-28h2V0h3.500v-33H54v-18c0-4-2-6-7-6z"/></g>${d.place === 'top' ? `<path class="fl" d="M${x} -30h${k(z.w + 24)}"/>` : ''}<rect class="it" x="${k(x + (d.place === 'top' ? 12 : 4))}" y="${k(-up - H0)}" width="${k(z.w)}" height="${k(H0)}" rx="1.500"/><text x="${k(x + 4 + z.w / 2)}" y="11">${L.feet(z.w)} wide</text></svg>`;
}
const refs = d => (d.refs || []).filter(r => L.webLink(r.url)).map(r => `<li><a class="line" href="${esc(L.webLink(r.url))}" target="_blank" rel="noopener noreferrer"><span><b>${esc(r.n)}</b><small>${esc([r.store, [r.w && L.inch(r.w) + ' wide', r.d && L.inch(r.d) + ' deep', r.h && L.inch(r.h) + ' high'].filter(Boolean).join(', ') + (r.w || r.d || r.h ? ' in' : '')].filter(Boolean).join('. '))}</small><small>${r.price ? `$${Number(r.price).toLocaleString('en-US')} on ${niceDate(r.seen)}` : `Seen ${niceDate(r.seen)}`}</small></span>${ic('out')}<span class="vh">Opens in a new tab</span></a></li>`).join('');
export function item(id, app) {
  const s = st(app), d = F.by.get(id); if (!F.cat) { load(app); return { title: 'Opening', html: '<p class="help">One moment.</p>' }; } if (!d) return null;
  const pick = (s.slots ||= {})[id] || {}, r = room(app), f = L.fitsRoom(d, r), door = L.throughDoor(d, r), R = refs(d), n = items(app).filter(q => q.item === id).length;
  return { title: d.n, tool: heart(d), html: `<div class="fhero">${thumb(d, 'big')}</div><p class="do">${esc(d.blurb)}</p>${slotPick(d, pick, 'furnish.slot:' + id)}
    <h3>True size</h3>${scale(d)}<dl class="fdim"><div><dt>Wide</dt><dd>${L.inch(d.w)} in<small>${L.feet(d.w)}</small></dd></div><div><dt>${d.place === 'rug' ? 'Long' : 'Deep'}</dt><dd>${L.inch(d.d)} in<small>${L.feet(d.d)}</small></dd></div>${d.place === 'rug' ? '' : `<div><dt>High</dt><dd>${L.inch(d.h)} in<small>${L.feet(d.h)}</small></dd></div>`}</dl>${d.resize ? `<p class="help">Comes in other sizes. Drag its edges in the house: ${[['w', 'wide'], ['d', d.place === 'rug' ? 'long' : 'deep'], ['h', 'high']].filter(k => d.resize[k[0]]).map(k => `${L.feet(d.resize[k[0]][0])} to ${L.feet(d.resize[k[0]][1])} ${k[1]}`).join(', ')}.</p>` : ''}
    <h3>In your house</h3><div class="fopt froom"><label><span>For the</span>${roomPick('furnish.room', r)}</label></div><p class="verdict ${f.ok ? 'good' : 'bad'}">${f.ok ? 'Fits the empty room' + (f.beside != null ? `, with ${L.feet(f.beside)} left along the wall.` : '.') : esc(f.why)}</p>${door ? `<p class="verdict close">${esc(door.t)}</p>` : ''}
    <h3>Price</h3><p class="cost"><b>${dollars(d.price)}</b> <span class="tagword">typical for this kind</span></p>${R ? `<h3>Real ones about this size</h3><ul class="list">${R}</ul><p class="help">Prices change. These were read on the day shown.</p>` : ''}
    <button class="line freal" data-do="open:freal~${id}" data-key="freal"><i class="ico">${icon('ruler')}</i><span><b>Looking at one like this?</b><small>Type its exact size and check it</small></span>${icon('next')}</button>`,
    foot: `<button class="btn main" data-do="furnish.add:${id}" data-key="fadd">${icon('plus')}Add to ${esc(L.placeName(r))}</button>${n ? `<span class="fhas">${n} in the house</span>` : ''}` };
}

// ---------------------------------------------------------------- the exact size of a real one
const CATN = () => (F.cat ? F.cat.cats : []).filter(c => F.cat.items.some(d => d.cat === c.id)).map(c => [c.id, c.n]);
const same = r => !r.s.size && r.s.exact ? 'Same size as the model' : r.s.exact ? 'Stretched to the exact size' : 'Closest shape. An outline shows the true size: ' + [['w', 'wide'], ['d', 'deep'], ['h', 'high']].filter(([k]) => Math.abs(r.s.off[k]) > 1).map(([k, t]) => `${L.inch(Math.abs(r.s.off[k]))} in ${r.s.off[k] > 0 ? 'more' : 'less'} ${t}`).join(', ');
/** The part under the form that changes while typing. */
export function match(app) {
  const s = st(app), f = s.real || {}, got = L.readReal(f), num = k => parseFloat(f[k]) > 0; if (got.error || !num('w') || !num('d') || !num('h')) return '<p class="help">Fill in the three sizes from the product page. Use the outside, widest measurements.</p>';
  const real = got.real, cat = f.cat || 'sofas', X = L.closest(F.cat.items, cat, real), first = f.from && X.find(x => x.d.id === f.from), T = (first ? [first, ...X.filter(x => x !== first)] : X).slice(0, 5), cur = f.model === 'box' || T.some(x => x.d.id === f.model) ? f.model : T.length ? T[0].d.id : 'box'; s.model = cur; const base = { ...(X[0] ? X[0].d : { cat, place: 'floor' }), ...real }, r = room(app), fit = L.fitsRoom({ ...base, resize: null }, r), door = L.throughDoor(base, r);
  return `<p class="verdict ${fit.ok ? 'good' : 'bad'}" role="status">${fit.ok ? `Fits the empty ${esc(L.low(L.placeName(r)))}` + (fit.beside != null ? `, with ${L.feet(fit.beside)} left along the wall.` : '.') : esc(fit.why)}</p>${door ? `<p class="verdict close">${esc(door.t)}</p>` : ''}<h3>Show it as</h3><div class="fas" role="radiogroup" aria-label="Show it as">${T.map(x => `<button type="button" role="radio" aria-checked="${x.d.id === cur}" tabindex="${x.d.id === cur ? 0 : -1}" data-do="furnish.model:${x.d.id}" data-key="fm:${x.d.id}">${thumb(x.d)}<span><b>${esc(x.d.n)}</b><small>${same(x)}</small></span></button>`).join('')}<button type="button" role="radio" aria-checked="${cur === 'box'}" tabindex="${cur === 'box' ? 0 : -1}" data-do="furnish.model:box" data-key="fm:box"><span class="fth">${icon('box')}</span><span><b>A plain box</b><small>Exact size, no detail</small></span></button></div>`;
}
/** arg: nothing, a catalog id to start from, or edit~<piece in the house>. */
export function real(arg, app) {
  if (!F.cat) { load(app); return { title: 'A real one', html: '<p class="help">One moment.</p>' }; } const s = st(app), key = arg || 'new';
  if (s.realKey !== key) { s.realKey = key; const e = /^edit~/.test(key) && app.E ? app.E.items.get(key.slice(5)) : null, d = e ? defOf(e) : F.by.get(arg), z = e ? sizeOf(e) : null; s.real = { cat: d && d.cat !== 'box' ? d.cat : (s.cat && L.CATS[s.cat] ? s.cat : 'sofas'), n: '', ...(e && e.real ? { n: e.real.n, url: e.real.url || '', price: e.real.price || '' } : {}), ...(z ? { w: L.inch(z.w).replace('½', '.5'), d: L.inch(z.d).replace('½', '.5'), h: L.inch(z.h).replace('½', '.5') } : {}), model: d && d.cat !== 'box' ? d.id : '', from: d && d.cat !== 'box' ? d.id : '', iid: e ? e.id : '' }; }
  const f = s.real, num = (k, t) => field(t, `<input name="${k}" data-in="furnish.real" data-f="${k}" data-key="fr:${k}" type="text" inputmode="decimal" autocomplete="off" maxlength="7" value="${esc(f[k] ?? '')}" required>`);
  return { title: f.iid ? 'Exact size' : 'A real one', html: `<form data-form="furnish.real"><p class="help">Type the size from the store page or your tape measure. The checks use this size, whatever the model looks like.</p>
    <label class="f"><span>What is it</span><select name="cat" data-in="furnish.realcat" data-key="fr:cat">${opts(CATN(), f.cat)}</select></label><div class="ftri">${num('w', 'Wide, in')}${num('d', f.cat === 'rugs' ? 'Long, in' : 'Deep, in')}${num('h', f.cat === 'rugs' ? 'Thick, in' : 'High, in')}</div>
    <div id="fmatch">${match(app)}</div>${field('Name', `<input name="n" data-in="furnish.real" data-f="n" data-key="fr:n" maxlength="60" value="${esc(f.n)}" placeholder="Gray sofa from the outlet">`)}<div class="pair">${field('Price', `<span class="usd"><input name="price" data-in="furnish.real" data-f="price" data-key="fr:price" inputmode="decimal" maxlength="10" value="${esc(f.price ?? '')}"></span>`)}${field('Link', `<input name="url" data-in="furnish.real" data-f="url" data-key="fr:url" type="text" inputmode="url" autocapitalize="off" maxlength="1200" value="${esc(f.url ?? '')}" placeholder="Paste it here">`)}</div>
    <p id="frerr" class="verdict bad" role="alert"></p><button class="btn main wide">${f.iid ? 'Use this size' : 'Put it in the ' + esc(L.low(L.placeName(room(app))))}</button></form>` };
}
async function placeReal(app) {
  const s = st(app), f = s.real, got = L.readReal({ ...f, seen: isoToday() }), err = document.querySelector('#frerr'); if (got.error) { if (err) err.textContent = got.error; const e = document.querySelector(`[data-f="${got.field}"]`); if (e) e.focus(); return; }
  const r = got.real, iid = f.iid, m = s.model; let what;
  if (m === 'box' || !F.by.get(m)) { what = { box: { n: r.n, w: r.w / 12, d: r.d / 12, h: r.h / 12 } }; if (!iid) { store.d.boxes.push({ id: 'b' + Date.now().toString(36), name: r.n, w: r.w / 12, d: r.d / 12, h: r.h / 12, X: 28, Y: 38, rot: 0, on: false }); store.save(); } }
  else { const d = F.by.get(m), x = L.stretch(d, r); what = { item: m, real: r, ...(x.size ? { size: x.size } : {}), ...((s.slots || {})[m] ? { slots: { ...s.slots[m] } } : {}) }; }
  s.realKey = null; const E = app.E; if (!iid || !E || !E.items.get(iid)) return add(app, what);
  const q = E.items.get(iid); app.clearStack();
  if (what.item && !q.box) { E.items.update(iid, { item: what.item, size: null, real: null }); E.items.update(iid, { real: what.real, ...(what.size ? { size: what.size } : {}) }); E.items.select(iid); } else { E.items.remove(iid); const n = await E.items.add({ ...what, X: q.X, Y: q.Y, rot: q.rot || 0 }); E.items.select(n); } app.render(); app.toast('Now the true size');
}

// ---------------------------------------------------------------- what the buttons do
const shelfOnly = app => { const e = document.querySelector('#fshelf'); if (e) e.innerHTML = shelf(app); };
let qT = null;
export default {
  actions: {
    'furnish.item'(id, app) { app.open('fitem', id); }, 'furnish.reload'(_, app) { load(app); app.render(); },
    'furnish.cat'(c, app) { const s = st(app); s.cat = c === s.cat ? '' : c; s.only = ''; app.render(); }, 'furnish.only'(k, app) { const s = st(app); s.only = s.only === k ? '' : k; s.cat = ''; app.render(); },
    'furnish.fit'(_, app) { const s = st(app); s.fit = !s.fit; app.render(); }, 'furnish.clear'(_, app) { Object.assign(st(app), { q: '', cat: '', style: '', fit: false, only: '' }); app.render(); },
    'furnish.fav'(id, app) { const f = favs(), on = f.includes(id); store.setLocal({ fFav: on ? f.filter(x => x !== id) : [id, ...f] }); app.render(); app.toast(on ? 'Taken out of favorites' : 'Kept in favorites', 1600); },
    'furnish.slot'(a, app) { const [id, v] = [a.slice(0, a.indexOf(':')), a.slice(a.indexOf(':') + 1)], [k, m] = v.split('~'), s = st(app); ((s.slots ||= {})[id] ||= {})[k] = m; app.render(); },
    'furnish.add'(id, app) { const s = (st(app).slots || {})[id]; return add(app, { item: id, ...(s && Object.keys(s).length ? { slots: { ...s } } : {}) }); },
    'furnish.model'(m, app) { st(app).real.model = m; const e = document.querySelector('#fmatch'); if (e) { e.innerHTML = match(app); const b = e.querySelector('[aria-checked=true]'); if (b) b.focus(); } },
    async 'furnish.box'(id, app) { const b = store.d.boxes.find(x => x.id === id); if (!b) return; const what = { box: { n: b.name, w: b.w, d: b.d, h: b.h } }, r = b.on !== false && app.E && L.placeAt((X, Y) => app.eng('roomAt', X, Y), b.X, b.Y); if (!r) return add(app, what);
      // Saved before Furnish existed: it goes back where it stood.
      const n = await app.E.items.add({ ...what, X: b.X, Y: b.Y, rot: b.rot || 0 }); app.acts['furnish.pick'](n, app); },
    'furnish.unbox'(id, app) { app.undoable('Removed', () => { store.d.boxes = store.d.boxes.filter(b => b.id !== id); store.d.gone['box:' + id] = Date.now(); store.save(); }); app.render(); }
  },
  inputs: { 'furnish.q'(v, app) { st(app).q = v; clearTimeout(qT); qT = setTimeout(() => shelfOnly(app), 140); }, 'furnish.real'(v, app, el) { st(app).real[el.dataset.f] = v; if (/^[wdh]$/.test(el.dataset.f)) { const e = document.querySelector('#fmatch'); if (e) e.innerHTML = match(app); } } },
  changes: { 'furnish.style'(v, app) { st(app).style = v; app.render(); }, 'furnish.sort'(v, app) { st(app).sort = v; app.render(); }, 'furnish.room'(v, app) { st(app).room = v; app.render(); },
    'furnish.realcat'(v, app) { const f = st(app).real; f.cat = v; f.model = ''; f.from = ''; app.render(); } },
  forms: { 'furnish.real'(_, app) { return placeReal(app); } },
  details: { fitem: item, freal: { render: real, onClose: app => { st(app).realKey = null; } } },
  search: () => (F.cat ? F.cat.items : []).map(d => ({ kind: 'Furniture', t: d.n, sub: L.shortSize(d), act: 'furnish.go:' + d.id, body: d.blurb }))
};
