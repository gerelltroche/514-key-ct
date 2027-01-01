// Small helpers shared by every panel.
export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
// Side panel when wide, or when a phone is on its side. Same rule as in style.css.
export const phone = () => !matchMedia('(min-width:860px), (min-width:600px) and (max-height:500px)').matches;
export const money = n => '$' + Number(n).toLocaleString('en-US', Number.isInteger(+n) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
// What someone typed as a price: 1,250 or $1.5k. null when it is not one number, so "1200-1500" is asked about instead of saved as 1200.
export const readPrice = s => { const m = /^\$?(\d+(?:\.\d*)?|\.\d+)(k)?$/i.exec(String(s ?? '').replace(/[,\s]/g, '')); return m ? Math.round(+m[1] * (m[2] ? 1000 : 1) * 100) / 100 : null; };
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

// Save shortly after typing stops, once per key; flushed at once if the page is hidden or closed, so the last words are never lost.
const waiting = new Map();
export function later(key, fn, ms = 350) { const w = waiting.get(key); if (w) clearTimeout(w.t); waiting.set(key, { fn, t: setTimeout(() => { waiting.delete(key); fn(); }, ms) }); }
export function flush() { for (const [k, w] of [...waiting]) { clearTimeout(w.t); waiting.delete(k); w.fn(); } }
if (globalThis.document) { addEventListener('pagehide', flush); document.addEventListener('visibilitychange', () => document.hidden && flush()); }

// Feet as a person says them: 12 ft 3 in
export function ft(v) {
  if (v == null || !isFinite(v)) return 'not known';
  const neg = v < 0; let i = Math.round(Math.abs(v) * 12); const f = Math.floor(i / 12); i -= f * 12;
  return (neg ? '-' : '') + (f ? f + ' ft' + (i ? ' ' + i + ' in' : '') : i + ' in');
}
export const inches = v => Math.round(v * 12) + ' in';
export function clock(h) {
  if (typeof h === 'string') return h;
  if (h instanceof Date) h = h.getHours() + h.getMinutes() / 60;
  if (h == null || !isFinite(h)) return '';
  let m = Math.round(h * 60); m = ((m % 1440) + 1440) % 1440;
  const H = Math.floor(m / 60), M = m % 60;
  return ((H + 11) % 12 + 1) + ':' + String(M).padStart(2, '0') + (H < 12 ? ' am' : ' pm');
}
export const niceDate = iso => { const p = String(iso ?? '').split('-').map(Number); if (!MONTHS[p[1] - 1]) return 'an unknown date'; return MONTHS[p[1] - 1].slice(0, 3) + (p[2] ? ' ' + p[2] + ',' : '') + ' ' + p[0]; };
export const isoToday = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };

// ---------- dates a person would say
export const addDays = (iso, n) => { const d = new Date(iso + 'T12:00'); d.setDate(d.getDate() + n); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
export const daysTo = (iso, from = isoToday()) => Math.round((new Date(iso + 'T12:00') - new Date(from + 'T12:00')) / 864e5);
const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
export const weekday = iso => WD[new Date(iso + 'T12:00').getDay()];
export const longDay = iso => weekday(iso) + ', ' + MONTHS[+iso.slice(5, 7) - 1] + ' ' + +iso.slice(8);
export function relDay(iso, from) { const n = daysTo(iso, from); if (n === 0) return 'today'; if (n === 1) return 'tomorrow'; if (n === -1) return 'yesterday'; if (n > 1 && n < 7) return 'on ' + weekday(iso); if (n >= 7 && n < 21) return `in ${n} days`; if (n < 0 && n > -21) return `${-n} days ago`; return 'on ' + niceDate(iso); }
export const short = n => n >= 1e4 ? '$' + Math.round(n / 1000) + 'k' : n >= 1000 ? '$' + (n / 1000).toFixed(n % 1000 >= 50 ? 1 : 0).replace(/\.0$/, '') + 'k' : '$' + Math.round(n);
export const range = (c, f = money) => !c ? '' : c.lo === c.hi ? f(c.lo) : f(c.lo) + ' to ' + f(c.hi);
export const plural = (n, one, many = one + 's') => n + ' ' + (n === 1 ? one : many);

const P = {
  home: '<path d="M3 11 12 4l9 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-6h4v6"/>',
  fix: '<path d="M14.500 6.500a4 4 0 0 1 5-1.300l-2.700 2.700.4 1.900 1.900.4 2-2.200a4.200 4.200 0 0 1-6 4.300L8 19.500a2.100 2.100 0 0 1-3-3l7.200-7.100a4.200 4.200 0 0 1 2.300-2.900z"/>',
  upkeep: '<path d="M5 5.500h14V20H5z"/><path d="M5 9.500h14M9 3.500v4M15 3.500v4"/><path d="m9 14.500 2.200 2.200L15.200 12.700"/>',
  sofa: '<path d="M4 13v-2.500A2.500 2.500 0 0 1 6.500 8h11a2.500 2.500 0 0 1 2.500 2.500V13"/><path d="M3 13.500h18V18H3z"/><path d="M5.500 18v2M18.500 18v2"/>',
  house: '<path d="M4 4h16v16H4z"/><path d="M4 12h7M11 4v5M11 15v5M15 12h5"/>',
  stop: '<path d="M8.300 3.500h7.400l4.800 4.800v7.400l-4.800 4.800H8.300l-4.800-4.800V8.300z"/><path d="M12 8v5M12 16v.1"/>',
  water: '<path d="M12 3.500s6 6.300 6 10.500a6 6 0 0 1-12 0c0-4.200 6-10.500 6-10.500z"/>', power: '<path d="M13 3 6 13.500h5L10.500 21 18 10.500h-5z"/>',
  gas: '<path d="M12 3c.5 3.500 5.500 5.500 5.500 11a5.500 5.500 0 0 1-11 0c0-2.500 1.300-4 2.500-5 .3 1.500 1 2.300 1.800 2.500C11.300 8.500 10.500 5.500 12 3z"/>',
  phone: '<path d="M6 3.500h3l1.500 4.500-2 1.500a12 12 0 0 0 6 6l1.500-2 4.500 1.500v3a2 2 0 0 1-2.200 2A16.500 16.500 0 0 1 4 5.700 2 2 0 0 1 6 3.500z"/>', text: '<path d="M4 5h16v11H11l-5 4v-4H4z"/>', mail: '<path d="M3.500 6h17v12h-17z"/><path d="m4 6.500 8 6.500 8-6.500"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', photo: '<path d="M4 7.500h4l1.500-2.500h5L16 7.500h4V19H4z"/><circle cx="12" cy="13" r="3.500"/>', file: '<path d="M6.500 3.500h7l4 4V20.500h-11z"/><path d="M13.500 3.500v4h4"/>',
  copy: '<path d="M8.500 8.500h11v11h-11z"/><path d="M15.500 8.500v-4h-11v11h4"/>', share: '<path d="M12 15V4M8 7.500 12 3.500l4 4"/><path d="M6 11H5v9h14v-9h-1"/>', print: '<path d="M7 9V4h10v5M7 17H4V9h16v8h-3"/><path d="M7 14h10v6H7z"/>',
  pin: '<path d="M12 21s6.500-6.200 6.500-11a6.500 6.500 0 0 0-13 0C5.500 14.800 12 21 12 21z"/><circle cx="12" cy="10" r="2.300"/>', check2: '<path d="m5 12.500 4.500 4.500L19 7.500"/>', people: '<circle cx="9" cy="8.500" r="3.200"/><path d="M3 19.500c0-3.500 2.700-5.500 6-5.500s6 2 6 5.500"/><path d="M15.500 5.600a3.200 3.200 0 0 1 0 5.800M17.500 14.300c2.100.7 3.500 2.500 3.500 5.200"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2.500M12 18.500V21M3 12h2.500M18.500 12H21"/>', ruler: '<path d="M3.500 15.500 15.500 3.500l5 5-12 12z"/><path d="m7 12 2 2M10 9l2.500 2.500M13 6l2 2"/>', brush: '<path d="M4.500 4.500h12v5h-12zM16.500 7h3v5h-8v3"/><path d="M10 15h3v5.500h-3z"/>', pipes: '<path d="M4 4v7a3 3 0 0 0 3 3h10a3 3 0 0 1 3 3v3"/><path d="M12 4v4"/><circle cx="12" cy="9.500" r="1.500"/><path d="M4 18v2"/>',
  clock: '<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5.500l3.500 2"/>', tag: '<path d="M4 4h8l8.500 8.500-8 8L4 12z"/><circle cx="8.500" cy="8.500" r="1.300"/>', eye: '<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/><circle cx="12" cy="12" r="2.800"/>', box: '<path d="M4 7.500 12 3.500l8 4v9l-8 4-8-4z"/><path d="m4 7.500 8 4 8-4M12 11.500v9"/>',
  search: '<circle cx="10.500" cy="10.500" r="6"/><path d="m15 15 5.500 5.500"/>',
  more: '<circle cx="5" cy="12" r="1.200"/><circle cx="12" cy="12" r="1.200"/><circle cx="19" cy="12" r="1.200"/>',
  back: '<path d="M15 5 8 12l7 7"/>', next: '<path d="m9 5 7 7-7 7"/>', close: '<path d="m6 6 12 12M18 6 6 18"/>',
  day: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2.500M12 18.500V21M3 12h2.500M18.500 12H21M5.600 5.600l1.800 1.800M16.600 16.600l1.800 1.800M18.400 5.600l-1.800 1.800M7.400 16.600l-1.800 1.800"/>',
  gold: '<path d="M7 16a5 5 0 0 1 10 0"/><path d="M3 16h18M7 20h10M12 5v3M4.800 9l1.900 1.600M19.200 9l-1.900 1.600"/>',
  night: '<path d="M19.500 14.500A8 8 0 0 1 9.500 4.500a8 8 0 1 0 10 10z"/>',
  overcast: '<path d="M7 18h10a4 4 0 0 0 .5-8 5.500 5.500 0 0 0-10.700 1A3.500 3.500 0 0 0 7 18z"/>',
  rotL: '<path d="M5 5v5h5"/><path d="M5.500 10a7.500 7.500 0 1 1-1 5"/>', rotR: '<path d="M19 5v5h-5"/><path d="M18.500 10a7.500 7.500 0 1 0 1 5"/>',
  panel: '<path d="M4 5h16v14H4zM10 5v14"/>'
};
export const icon = n => '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">' + (P[n] || (/^</.test(n) ? n : '')) + '</svg>';

// One switch row; used everywhere something is simply on or off.
export const sw = (act, on, label, hint) => `<button class="switch" role="switch" aria-checked="${!!on}" data-do="${act}" data-key="${act}"><span>${esc(label)}${hint ? `<small>${esc(hint)}</small>` : ''}</span><i aria-hidden="true"></i></button>`;
export const seg = (act, cur, opts, label) => `<div class="seg" role="group" aria-label="${esc(label)}">` + opts.map(o => `<button data-do="${act}:${o[0]}" data-key="${act}:${o[0]}" aria-pressed="${cur === o[0]}">${o[2] ? icon(o[2]) : ''}<span>${esc(o[1])}</span></button>`).join('') + '</div>';
