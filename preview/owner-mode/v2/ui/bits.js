// Pieces of page used by more than one place. All return HTML strings; anything a person typed goes through esc().
import { esc, icon, range, short, plural, niceDate, relDay } from './util.js';
import { H, roomName, sysName } from './facts.js';
import { SEVS, sevName, stOf } from './model.js';
import { tradeName } from './trades.js';

// Severity mark: colour, shape and number or word together. 1 square, 2 drop, 3 circle, 4 ring. The pins in the house use the same shapes.
export const mk = (sev, label = '') => `<i class="mk s${sev}"${label ? '' : ' data-bare'} aria-hidden="true">${esc(label)}</i>`;
export const sevLine = s => `<span class="sevword s${s}">${sevName(s)}</span>`;
export const estimate = c => c ? `<p class="cost"><b>${range(c)}</b> <span class="tagword">estimate</span></p>` + (c.src || c.note ? `<p class="basis">${esc([c.src, c.note].filter(Boolean).map(s => s.replace(/\.$/, '')).join('. '))}. Not a quote.</p>` : '') : '';
export const estShort = c => c ? `Est. ${c.lo === c.hi ? short(c.lo) : short(c.lo) + ' to ' + short(c.hi)}` : '';
export const line = (act, title, sub, o = {}) => `<li><button class="line ${o.cls || ''}" data-do="${esc(act)}" data-key="${esc(o.key || act)}">${o.lead || ''}<span><b>${esc(title)}</b>${sub ? `<small class="${o.late ? 'over' : ''}">${sub}</small>` : ''}</span>${o.end ?? icon('next')}</button>${o.cta ? `<button class="btn" data-do="${esc(o.cta[1])}" data-key="${esc(o.cta[1])}"${o.ctaLabel ? ` aria-label="${esc(o.ctaLabel)}"` : ''}>${esc(o.cta[0])}</button>` : ''}</li>`;
export const list = rows => rows.length ? `<ul class="list">${rows.join('')}</ul>` : '';
export const empty = (t, s, btn = '') => `<div class="empty"><p class="do">${t}</p><p class="help">${s}</p>${btn ? `<div class="acts">${btn}</div>` : ''}</div>`;
export const field = (label, input, help = '') => `<label class="f"><span>${label}</span>${input}${help ? `<small>${help}</small>` : ''}</label>`;
export const opts = (L, cur) => L.map(([v, n]) => `<option value="${esc(v)}"${String(v) === String(cur ?? '') ? ' selected' : ''}>${esc(n)}</option>`).join('');
export const where = i => [i.room && roomName(i.room), i.c && H.C[i.c] && H.C[i.c].n, !i.room && !i.c && i.sys && sysName(i.sys)].filter(Boolean).join(', ');
export const issueSub = (i, o = {}) => esc([i.st !== 'todo' && !o.plain && stWord(i), i.safety && i.open && 'Safety', i.due && i.open && i.st !== 'booked' && `Due ${relDay(i.due)}`, i.st !== 'done' && estShort(i.cost), i.st === 'done' && i.done && niceDate(i.done), i.trade && i.open && i.trade !== 'self' && tradeName(i.trade), i.trade === 'self' && i.open && 'You can do this'].filter(Boolean).slice(0, 3).join('. '));
export const stWord = i => i.st === 'quotes' ? quoteWord(i) : i.st === 'booked' && i.date ? 'Booked ' + relDay(i.date) : stOf(i.st).n;
export const quoteWord = i => { const n = i.quotes.filter(q => q.st === 'in').length, w = i.quotes.filter(q => q.st === 'asked').length; return n ? `${plural(n, 'quote')} in` + (w ? `, ${w} to come` : '') : w ? `Asked ${w}` : 'Getting quotes'; };
export const issueRow = (i, n, o = {}) => line('issue:' + i.id, i.t, issueSub(i, o), { lead: mk(i.sev, n ? String(n) : ''), cls: 'iss ' + (i.open ? '' : 'off'), end: `<span class="vh">${sevName(i.sev)}</span>` });
// Photos and PDFs on a record. kind:id says where a new one goes (data.js, "attach").
export const files = (keys, kind, o = {}) => `<div class="files">${(keys || []).map(k => `<span class="shot"><a data-file="${esc(k)}" href="#" aria-label="Open file"><img data-img="${esc(k)}" alt=""></a><button data-do="dropfile:${esc(kind)}~${esc(k)}" aria-label="Remove this file">${icon('close')}</button></span>`).join('')}<label class="addshot">${icon('photo')}<span>${o.label || 'Add photo or PDF'}</span><input type="file" class="vh" accept="image/*,application/pdf" multiple data-in="attach" data-kind="${esc(kind)}" data-key="attach:${esc(kind)}"></label></div>`;
export const logList = L => L && L.length ? `<details class="fold"><summary><b>What happened</b><small>${L.length}</small></summary><ul class="log">${[...L].reverse().map(e => `<li><time>${niceDate(e.d)}</time><span>${esc(e.t)}</span></li>`).join('')}</ul></details>` : '';
export const sevPick = (act, cur) => `<div class="sevpick" role="radiogroup" aria-label="How serious">${SEVS.map(s => `<button type="button" role="radio" aria-checked="${s.id === cur}" tabindex="${s.id === cur ? 0 : -1}" data-do="${act}:${s.id}" data-key="${act}:${s.id}">${mk(s.id)}<span><b>${s.n}</b><small>${s.hint}</small></span></button>`).join('')}</div>`;
export const tick = (name, value, on, label, sub = '', lead = '') => `<label class="tick"><input type="checkbox" name="${name}" value="${esc(value)}"${on ? ' checked' : ''}>${lead}<span>${esc(label)}${sub ? `<small>${sub}</small>` : ''}</span></label>`;
