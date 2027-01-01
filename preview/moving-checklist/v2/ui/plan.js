// The little floor plan: room picker, loading drawing and "you are here". Street side at the bottom, north to the right.
import { H, ROOMS, raw, sizeText } from './facts.js';
import { esc } from './util.js';
const sx = X => +(X + 1.5).toFixed(2), sy = Y => +(53.2 - Y).toFixed(2);
const pt = p => sx(p[0]) + ' ' + sy(p[1]);
const wallD = 'M' + H.envelope.map(pt).join('L') + 'Z';
const cutD = kinds => H.cuts.filter(c => kinds.includes(c.k)).map(c => c.d === 'X' ? `M${sx(c.a)} ${sy(c.c)}H${sx(c.b)}` : `M${sx(c.c)} ${sy(c.a)}V${sy(c.b)}`).join('');
const segD = H.segs.map(s => 'M' + pt(s.p) + 'L' + pt(s.q)).join('');
const rect = r => `<rect x="${sx(r[2])}" y="${sy(r[5])}" width="${(r[3] - r[2]).toFixed(2)}" height="${(r[5] - r[4]).toFixed(2)}"/>`;
const LABEL_AT = { foyer: [36, 10], gallery: [34.6, 21], hall: [16.7, 31], garage: [9.8, 8], showerA: [54.6, 47.6], tubbathA: [56.2, 28], primary: [45.2, 38.5] };

// n: { roomId: number of things to fix there }
export function planSVG(current, n = {}) {
  let g = '';
  for (const R of ROOMS) {
    const r = raw(R.id), [x, y] = LABEL_AT[R.id] || [(r[2] + r[3]) / 2, (r[4] + r[5]) / 2];
    const narrow = R.id === 'gallery', tight = r[3] - r[2] < 7 && !narrow;
    g += `<g class="rm${R.id === current ? ' on' : ''}" role="button" tabindex="0" data-do="room:${R.id}" data-key="room:${R.id}" aria-label="${esc(R.n)}, ${sizeText(R.id)}${n[R.id] ? `, ${n[R.id]} to fix` : ''}"${R.id === current ? ' aria-current="location"' : ''}>`
      + R.parts.map(p => rect(raw(p))).join('')
      + `<text${tight ? ' class="t"' : ''} x="${sx(x)}" y="${sy(y) + .7}"${narrow ? ` transform="rotate(-90 ${sx(x)} ${sy(y)})"` : ''}>${esc(R.short)}</text>${n[R.id] ? `<g class="todo"><circle cx="${sx(r[2]) + 1.9}" cy="${sy(r[5]) + 1.9}" r="1.45"/><text class="t" x="${sx(r[2]) + 1.9}" y="${sy(r[5]) + 2.55}">${n[R.id]}</text></g>` : ''}</g>`;
  }
  return `<svg class="fplan" viewBox="0 0 62 56.4" role="group" aria-label="Floor plan. Choose a room.">
    <g class="shut">${['closet3', 'hallcl', 'closets'].map(i => rect(raw(i))).join('')}</g>${g}
    <path class="gap" d="${cutD(['open', 'door', 'sdoor', 'cdoor', 'fire'])}"/><path class="inner" d="${segD}"/>
    <path class="wall" d="${wallD}"/><path class="glass" d="${cutD(['win', 'slider', 'obs', 'block', 'entry', 'xdoor', 'gdoor'])}"/>
    <path class="here" d="M0-1.500 1.100 1.200 0 .6-1.100 1.200z" hidden/></svg>`;
}
export const loaderSVG = () => `<svg class="draw" viewBox="0 0 62 56.4" aria-hidden="true"><path pathLength="1" d="${wallD}"/><path pathLength="1" class="thin" d="${H.rooms.map(r => `M${sx(r[2])} ${sy(r[4])}H${sx(r[3])}V${sy(r[5])}H${sx(r[2])}Z`).join('')}"/></svg>`;
export function placeHere(svg, X, Y, yaw) {
  const e = svg && svg.querySelector('.here'); if (!e) return;
  if (X == null || X < -1.5 || X > 60.5 || Y < -3 || Y > 53) { e.setAttribute('hidden', ''); return; }
  e.removeAttribute('hidden'); e.setAttribute('transform', `translate(${sx(X)} ${sy(Y)}) rotate(${yaw})`);
}
