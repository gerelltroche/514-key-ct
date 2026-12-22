// Try: will it fit, tape measure, finishes.
import { H, ROOMS, roomOf, roomName, lifeRange, sizeText } from './facts.js';
import { esc, ft, icon, sw } from './util.js';

const WARN = '<p class="warn">Room sizes here come from the listing tour scan and can be off by about 1 ft. Measure the real room before you order.</p>';
// name, width, depth, height in inches. Common sizes to start from.
export const PRESETS = [['Sofa', 84, 36, 34], ['Sectional', 112, 84, 34], ['King bed', 76, 80, 25], ['Queen bed', 60, 80, 25], ['Dining table', 72, 40, 30], ['Desk', 60, 30, 30], ['Crib', 54, 30, 40], ['Upright piano', 60, 25, 48], ['65 in TV', 57, 12, 33], ['Fridge', 36, 30, 70], ['Dresser', 60, 20, 34], ['Rug 8 by 10', 120, 96, 1]];
const foot = (w, d) => { const k = .3; return `<svg class="foot" width="40" height="32" viewBox="0 0 40 32" aria-hidden="true"><rect x="${20 - w * k / 2}" y="${16 - d * k / 2}" width="${w * k}" height="${d * k}"/></svg>`; };
const roomPick = (act, cur, extra = '') => `<label class="pick"><span>Room</span><select data-in="${act}" data-key="${act}">${extra}${ROOMS.map(r => `<option value="${r.id}"${r.id === cur ? ' selected' : ''}>${esc(r.n)}</option>`).join('')}</select></label>`;

export const SIDES = { w: 'Toward the pool', e: 'Toward the street', n: 'North side', s: 'South side, by the garage' };
export function clearance(b) { if (!b) return ''; const c = b.clear, least = c ? Math.min(...Object.values(c).filter(isFinite)) : 9, close = !b.hit && least < 1;
  return `<p class="verdict ${b.hit ? 'bad' : close ? 'close' : 'good'}">${b.hit ? 'Does not fit here: it touches a wall, a fixed part or another item.' : close ? 'Too close to call: under 1 ft on one side, and room sizes here are only good to about 1 ft.' : least < 2.5 ? 'Fits, but one side has less than 2 ft 6 in.' : 'Fits here.'}</p>`
    + (c ? '<dl class="clear">' + ['w', 'e', 'n', 's'].map(k => `<div class="${c[k] < 2.5 ? 'tight' : ''}"><dt>${SIDES[k]}</dt><dd>${ft(c[k])}</dd></div>`).join('') + '</dl>' : '');
}
export function fit(app) { const { st, store } = app, L = store.d.boxes, b = L.find(x => x.id === st.box);
  const size = x => `${Math.round(x.w * 12)} by ${Math.round(x.d * 12)} in`;
  return (b ? `<section class="held"><h3>${esc(b.name)}</h3><p class="help">${size(b)}, ${Math.round(b.h * 12)} in tall${b.room ? ', in ' + esc(roomName(b.room)) : ''}. Drag it on the floor to move it.</p>
      <div id="clear">${clearance(b)}</div>
      <div class="acts"><button class="btn" data-do="boxrot:-15" data-key="rl" aria-label="Turn left 15 degrees">${icon('rotL')}15</button><button class="btn" data-do="boxrot:90" data-key="r9">Quarter turn</button><button class="btn" data-do="boxrot:15" data-key="rr" aria-label="Turn right 15 degrees">${icon('rotR')}15</button><button class="btn" data-do="boxdel:${b.id}">Remove</button></div>
      <div class="acts nudge" role="group" aria-label="Move by 6 inches"><button class="btn" data-do="boxmove:w" data-key="mw">To pool</button><button class="btn" data-do="boxmove:e" data-key="me">To street</button><button class="btn" data-do="boxmove:s" data-key="ms">South</button><button class="btn" data-do="boxmove:n" data-key="mn">North</button></div></section>` : '') + WARN
    + roomPick('fitroom', st.fitRoom) + sw('furn', st.furn, 'Show the staged furniture')
    + '<div class="items">' + PRESETS.map((p, i) => `<button data-do="boxadd:${i}" data-key="boxadd:${i}">${foot(p[1], p[2])}<b>${esc(p[0])}</b><small>${p[1]} by ${p[2]} in</small></button>`).join('') + '</div>'
    + `<h3>Your own size, in inches</h3><form class="own" data-form="box"><label>Name<input name="name" maxlength="40" value="" placeholder="Our sofa"></label><label>Width<input name="w" type="number" inputmode="decimal" min="1" max="400" required></label><label>Depth<input name="d" type="number" inputmode="decimal" min="1" max="400" required></label><label>Height<input name="h" type="number" inputmode="decimal" min="1" max="150" required></label><button class="btn main">Place it</button></form>`
    + (L.length ? '<h3>Saved on this device</h3><ul class="list">' + L.map(x => `<li class="saved"><button class="line" data-do="boxpick:${x.id}" data-key="boxpick:${x.id}" aria-pressed="${x.id === st.box}"><span><b>${esc(x.name)}</b><small>${size(x)}${x.room ? ', ' + esc(roomName(x.room)) : ''}</small></span></button><button class="tool" data-do="boxdel:${x.id}" aria-label="Remove ${esc(x.name)}">${icon('close')}</button></li>`).join('') + '</ul>' : '');
}
const dist = m => typeof m === 'number' ? m : m.feet ?? m.ft ?? m.dist ?? m.d ?? m.length ?? m.len;
export function measure(app) { const L = app.st.measures || [];
  return `<p>Tap two points in the house. The ends snap to corners and edges.</p>` + WARN
    + (L.length ? '<ul class="list meas">' + L.map((m, i) => `<li><span>Measure ${i + 1}</span><b>${ft(dist(m))}</b><button class="tool" data-do="measdel:${i}" aria-label="Remove measure ${i + 1}">${icon('close')}</button></li>`).join('') + '</ul><button class="btn" data-do="measclear">Clear measurements</button>' : '<p class="help">Nothing measured yet.</p>');
}
export const SLOTS = [['floor', 'Floors'], ['walls', 'Walls'], ['counter', 'Counters'], ['cab', 'Kitchen cabinets'], ['roof', 'Roof'], ['exterior', 'Outside walls']];
const NOWCOMP = { counter: 'counter', cab: 'cab', roof: 'shingle', exterior: 'xpaint', walls: 'ipaint' };
export const finKey = st => st.fin === 'floor' ? 'floor:' + st.finRoom : st.fin === 'walls' ? (st.finRoom === 'all' ? 'walls' : 'walls:' + st.finRoom) : st.fin;
export const optOf = (key, id) => (H.swaps[key.split(':')[0]] || []).find(o => o.id === id);
export function finName(key) { const [s, r] = key.split(':'); return SLOTS.find(x => x[0] === s)[1] + (r ? ', ' + roomName(r) : s === 'walls' ? ', every room' : ''); }
export function finishes(app) { const { st } = app, key = finKey(st), cur = st.finishes[key] || 'asis', all = Object.keys(st.finishes);
  const per = st.fin === 'floor' || st.fin === 'walls';
  const nowComp = st.fin === 'floor' ? ({ tile: 'tile', carpet: 'carpet' })[(H.rooms.find(r => r[0] === st.finRoom) || [])[6]] : NOWCOMP[st.fin];
  const o = optOf(key, cur);
  return `<label class="pick"><span>Change</span><select data-in="finslot" data-key="finslot">${SLOTS.map(s => `<option value="${s[0]}"${s[0] === st.fin ? ' selected' : ''}>${s[1]}</option>`).join('')}</select></label>`
    + (per ? roomPick('finroom', st.finRoom, st.fin === 'walls' ? `<option value="all"${st.finRoom === 'all' ? ' selected' : ''}>Every room</option>` : '') : '')
    + '<div class="swatches" role="radiogroup" aria-label="' + esc(finName(key)) + '">' + H.swaps[st.fin].map(x => { const lf = x.life || (nowComp && H.C[nowComp].life);
      return `<button role="radio" aria-checked="${x.id === cur}" data-do="finset:${x.id}" data-key="finset:${x.id}"><i class="${x.color ? '' : 'asis'} t-${x.tex || 'flat'}" style="${x.color ? '--c:' + x.color : ''}"></i><span><b>${esc(x.n)}</b><small>${lf ? 'Typically lasts ' + lifeRange(lf) : ''}</small></span></button>`; }).join('') + '</div>'
    + (o && o.warn ? `<p class="warn">${esc(o.warn)}</p>` : '')
    + (all.length ? `<div class="stick"><button class="btn main" id="compare" aria-label="Hold to see the house as it is now">Hold to see it as it is now</button></div>
      <h3>Changed so far</h3><ul class="list">${all.map(k => `<li class="saved"><button class="line" data-do="fingo:${k.replace(':', '~')}"><span><b>${esc(finName(k))}</b><small>${esc((optOf(k, st.finishes[k]) || {}).n)}</small></span></button><button class="tool" data-do="finundo:${k.replace(':', '~')}" aria-label="Undo ${esc(finName(k))}">${icon('close')}</button></li>`).join('')}</ul>${all.length > 1 ? '<button class="btn" data-do="finreset">Put everything back</button>' : ''}` : '')
    + '<p class="help">Colors on a screen are a guide. Order samples before you decide.</p>';
}
