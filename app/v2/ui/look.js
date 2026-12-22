// Look: rooms, light, sun on a date, what is shown. Also the page for one room.
import { H, roomOf, roomSize, sizeText, raw } from './facts.js';
import { planSVG } from './plan.js';
import { esc, seg, sw, ft, clock, MONTHS, icon } from './util.js';

export const photos = list => !list || !list.length ? '' : '<h3>Photos</h3><div class="photos">' + list.map(p =>
  `<button data-do="photo:${esc(p.f)}" aria-label="Open photo: ${esc(p.cap)}"><img loading="lazy" src="../${esc(p.f)}" alt=""><span>${esc(p.cap)}</span><small>${esc(p.when.replace(/^Your video/, 'Video'))}</small></button>`).join('') + '</div>';

export function rooms(app) { const { st } = app, cur = st.room;
  const z = cur && roomOf(cur);
  return planSVG(z && z.id) + (z
    ? `<button class="line go" data-do="roominfo:${z.id}" data-key="roominfo"><span><b>${esc(z.n)}</b><small>${sizeText(z.id)}, ceiling ${ft(roomSize(z.id).h)}</small></span>${icon('next')}</button>`
    : '<p class="help">Tap a room to stand inside it. The street is at the bottom, the pool at the top.</p>')
    + '<p class="help">Sizes come from the listing tour scan and are good to about 1 ft either way.</p>';
}
const FLOOR = { tile: 'Tile', carpet: 'Carpet', concrete: 'Concrete' };
export function room(app, id) { const R = roomOf(id), z = roomSize(R.id), list = [...new Set(R.parts.flatMap(p => H.photosRoom[p] || []))];
  return { title: R.n, html: `<dl class="facts"><div><dt>Size</dt><dd>${sizeText(R.id)}</dd></div><div><dt>Ceiling</dt><dd>${ft(z.h)}</dd></div><div><dt>Floor</dt><dd>${FLOOR[z.floor] || esc(z.floor)}</dd></div></dl>
    <p class="help">Good to about 1 ft. Measure before ordering anything.</p>
    <div class="acts"><button class="btn" data-do="room:${R.id}">Stand here</button><button class="btn" data-do="fitroom:${R.id}">Try furniture</button><button class="btn" data-do="finroom:${R.id}">Try finishes</button></div>
    ${photos(list)}<h3>Notes on this room</h3>${R.parts.map(p => raw(p)[8]).filter(Boolean).map(t => `<p>${esc(t)}</p>`).join('')}` };
}
export function light(app) { const { st } = app;
  return seg('light', st.sun ? '' : st.light.preset, [['day', 'Day', 'day'], ['gold', 'Golden hour', 'gold'], ['night', 'Night', 'night'], ['overcast', 'Overcast', 'overcast']], 'Time of day')
    + `<label class="slide"><span>Lamps <output>${Math.round(st.light.lamps * 100)}%</output></span><input type="range" min="0" max="100" step="5" value="${Math.round(st.light.lamps * 100)}" data-in="lamps" data-key="lamps"></label>`
    + `<button class="line go" data-do="sub:sun"><span><b>Sun on a date</b><small>${st.sun ? 'On now: ' + dayText(st.sun) + ', ' + clock(st.sun.hour) : 'See where sunlight falls at a real date and time'}</small></span>${icon('next')}</button>`;
}
const DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
export const toDoy = (m, d) => DAYS.slice(0, m - 1).reduce((a, b) => a + b, 0) + d;
export function fromDoy(n) { let m = 0; while (n > DAYS[m]) n -= DAYS[m++]; return { month: m + 1, day: n }; }
export const dayText = s => MONTHS[s.month - 1] + ' ' + s.day;
const COMPASS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
export const SHORTS = [['7,15,17', 'Summer, 5 pm'], ['7,15,8', 'Summer, 8 am'], ['12,21,9', 'Winter, 9 am'], ['12,21,16', 'Winter, 4 pm'], ['3,20,12', 'Spring, noon'], ['10,15,18', 'Fall, 6 pm']];
const num = v => typeof v === 'number' ? v : v instanceof Date ? v.getHours() + v.getMinutes() / 60 : NaN;
export function sunRead(app) { const { st } = app, i = st.sunInfo, s = st.sun; if (!s) return '';
  if (!i || i.el == null) return `<p class="read"><b>${clock(s.hour)}</b> ${dayText(s)}</p>`;
  const up = i.el > 0; return `<p class="read"><b>${clock(s.hour)}</b> ${up ? `Sun in the ${COMPASS[Math.round(i.az / 45) % 8]}, ${Math.round(i.el)} degrees up` : 'The sun is down'}</p>`;
}
export function sunTrack(app) { const i = app.st.sunInfo; if (!i || !isFinite(num(i.sunrise))) return '';
  const p = v => ((num(v) - 5) / 17 * 100).toFixed(1) + '%'; return `--up:${p(i.sunrise)};--dn:${p(i.sunset)}`; }
export function sun(app) { const s = app.st.sun || app.st.lastSun, i = app.st.sunInfo;
  return sw('sunon', !!app.st.sun, 'Follow the real sun', 'For this address, in local time')
    + (app.st.sun ? `<div id="sunread">${sunRead(app)}</div>
    <label class="slide"><span>Time of day</span><input type="range" class="sunbar" style="${sunTrack(app)}" min="5" max="22" step="0.25" value="${s.hour}" data-in="sunhour" data-key="sunhour" aria-valuetext="${clock(s.hour)}"></label>
    <p class="ends" id="sunends">${i && i.sunrise != null ? `<span>Sunrise ${clock(i.sunrise)}</span><span>Sunset ${clock(i.sunset)}</span>` : ''}</p>
    <label class="slide"><span>Date <output id="sundate">${dayText(s)}</output></span><input type="range" min="1" max="365" value="${toDoy(s.month, s.day)}" data-in="sunday" data-key="sunday" aria-valuetext="${dayText(s)}"></label>` : '')
    + '<h3>Jump to</h3><div class="grid2">' + SHORTS.map(([k, n]) => `<button class="btn" data-do="sunat:${k}" data-key="sunat:${k}" aria-pressed="${!!app.st.sun && k === [s.month, s.day, s.hour].join()}">${n}</button>`).join('') + '</div>';
}
const VIEWS = [['aerial', 'From above'], ['front', 'Front'], ['street', 'From the street'], ['rear', 'Back'], ['pool', 'Pool'], ['roof', 'Roof'], ['chimney', 'Chimney']];
export function show(app) { const { st } = app;
  return sw('furn', st.furn, 'Furniture', 'Staging only; none of it comes with the house') + sw('roof', st.roof, 'Roof')
    + `<label class="slide"><span>Slice the house at <output id="cutout">${st.cut == null ? 'Off' : ft(st.cut)}</output></span><input type="range" min="1" max="14" step="0.25" value="${st.cut == null ? 14 : st.cut}" data-in="cut" data-key="cut" aria-valuetext="${st.cut == null ? 'Off' : ft(st.cut)}"></label>`
    + '<h3>Outside views</h3><div class="grid2">' + VIEWS.map(v => `<button class="btn" data-do="view:${v[0]}">${v[1]}</button>`).join('') + '</div>';
}
