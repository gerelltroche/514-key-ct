// Small helpers shared by every panel.
export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
// Side panel when wide, or when a phone is on its side. Same rule as in style.css.
export const phone = () => !matchMedia('(min-width:860px), (min-width:600px) and (max-height:500px)').matches;
export const money = n => '$' + Number(n).toLocaleString('en-US');
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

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
export const niceDate = iso => { const p = String(iso).split('-').map(Number); return MONTHS[p[1] - 1].slice(0, 3) + (p[2] ? ' ' + p[2] + ',' : '') + ' ' + p[0]; };
export const isoToday = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };

const P = {
  look: '<path d="M3 11 12 4l9 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-6h4v6"/>',
  check: '<path d="M12 3.5 21.5 20h-19z"/><path d="M12 10v4.5"/><path d="M12 17.2v.1"/>',
  try: '<path d="M4 13v-2.5A2.5 2.5 0 0 1 6.500 8h11a2.500 2.500 0 0 1 2.500 2.500V13"/><path d="M3 13.500h18V18H3z"/><path d="M5.500 18v2M18.500 18v2"/>',
  systems: '<path d="M4 4v7a3 3 0 0 0 3 3h10a3 3 0 0 1 3 3v3"/><path d="M12 4v4"/><circle cx="12" cy="9.500" r="1.500"/><path d="M4 18v2"/>',
  own: '<path d="M5 5.500h14V20H5z"/><path d="M5 9.500h14M9 3.500v4M15 3.500v4"/><path d="m9 14.500 2.200 2.200L15.200 12.700"/>',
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
export const icon = n => '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">' + (P[n] || '') + '</svg>';

// One switch row; used everywhere something is simply on or off.
export const sw = (act, on, label, hint) => `<button class="switch" role="switch" aria-checked="${!!on}" data-do="${act}" data-key="${act}"><span>${esc(label)}${hint ? `<small>${esc(hint)}</small>` : ''}</span><i aria-hidden="true"></i></button>`;
export const seg = (act, cur, opts, label) => `<div class="seg" role="group" aria-label="${esc(label)}">` + opts.map(o => `<button data-do="${act}:${o[0]}" data-key="${act}:${o[0]}" aria-pressed="${cur === o[0]}">${o[2] ? icon(o[2]) : ''}<span>${esc(o[1])}</span></button>`).join('') + '</div>';
