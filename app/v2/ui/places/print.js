// A clean page of the things you choose, for a contractor or an insurer. Printed, saved as PDF from the print window, or shared as text.
// Costs, quotes, your address and your notes are left out unless you turn them on.
import { register } from '../registry.js';
import { esc, icon, sw, niceDate, isoToday, plural, range } from '../util.js';
import { sevName, stOf } from '../model.js';
import { where } from '../bits.js';
import { sourceName } from '../pack.js';
import { getFile } from '../files.js';
import { shareText } from './data.js';
const O = app => app.st.sheetOpt ||= { who: 'contractor', address: false, photos: true, notes: false, costs: false, done: true };
const items = app => (app.st.sheetIds || []).map(app.model.issue).filter(Boolean);
const pageHTML = app => { const o = O(app), L = items(app), ins = o.who === 'insurer';
  return `<header><h1>${ins ? 'Condition and repairs' : 'Work to look at'}</h1><p>${niceDate(isoToday())}. ${plural(L.length, 'item')}${o.address ? '. ' + esc(o.addr || '514 Key Ct') : ''}</p></header>` + L.map((i, n) => `<section><h2>${n + 1}. ${esc(i.t)}</h2><p>${esc(where(i))}${ins ? `. ${i.st === 'done' ? `Done${i.done ? ' ' + niceDate(i.done) : ''}${i.who ? ' by ' + esc(i.who) : ''}` : `${sevName(i.sev)}. ${stOf(i.st).n}`}` : ''}</p>${!ins && i.do && i.trade !== 'self' ? `<p>${esc(i.do)}</p>` : ''}${ins && i.src === 'report' && i.refs && i.refs.length ? `<p><small>${esc([...new Set(i.refs.map(r => sourceName(app.model.pack, r).n))].join(', '))}</small></p>` : ''}${o.notes && i.note ? `<p>${esc(i.note)}</p>` : ''}${o.costs && (i.paid || i.cost) ? `<p>${i.paid ? 'Paid ' + range({ lo: i.paid, hi: i.paid }) : 'Our estimate ' + range(i.cost)}</p>` : ''}${o.photos ? `<div class="ph">${i.photos.map(k => `<img data-img="${esc(k)}" alt="">`).join('')}</div>` : ''}</section>`).join(''); };
const text = app => { const o = O(app), L = items(app); return L.map(i => `${i.t}\n${[where(i), o.who === 'insurer' ? (i.st === 'done' ? 'Done ' + (i.done ? niceDate(i.done) : '') : stOf(i.st).n) : '', o.notes ? i.note : ''].filter(Boolean).join('. ')}`).join('\n\n'); };
register({ details: { sheet: { full: true, render: (_, app) => { const o = O(app); if (!items(app).length) return null; return { title: 'A page to send', html: `<div class="seg" role="group" aria-label="Who is it for">${[['contractor', 'Contractor'], ['insurer', 'Insurer']].map(([k, n]) => `<button data-do="sheetopt:who~${k}" data-key="who${k}" aria-pressed="${o.who === k}"><span>${n}</span></button>`).join('')}</div>
    ${sw('sheetopt:photos', o.photos, 'Photos')}${sw('sheetopt:notes', o.notes, 'Your notes')}${sw('sheetopt:costs', o.costs, o.who === 'insurer' ? 'What you paid' : 'Your estimates', o.who === 'contractor' ? 'Better left off, so the price is theirs' : '')}${sw('sheetopt:address', o.address, 'The address')}<h3>What they will see</h3><div class="paper">${pageHTML(app)}</div>`,
    foot: `<button class="btn main" data-do="printsheet">${icon('print')}Print or PDF</button><button class="btn" data-do="sharesheet">${icon('share')}Send as text</button>` }; } } },
  actions: { sheetopt(a, app) { const o = O(app), [k, v] = a.split('~'); o[k] = v || !o[k]; app.render(); }, sharesheet(_, app) { shareText(app, text(app)); },
    async printsheet(_, app) { const p = document.querySelector('#print') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'print' })); p.innerHTML = pageHTML(app); await Promise.all([...p.querySelectorAll('[data-img]')].map(async e => { const r = await getFile(e.dataset.img); if (!r || r.blob.type === 'application/pdf') return e.remove(); e.src = URL.createObjectURL(r.blob); await e.decode().catch(() => {}); })); window.print(); } } });
