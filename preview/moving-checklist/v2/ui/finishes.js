// Finishes: try another floor, wall color, counter, roof. Also the choices for each surface.
import { H, ROOMS, C, roomName, lifeRange } from './facts.js';
import { esc, icon } from './util.js';
import { registerPage } from './registry.js';
const roomPick = (act, cur, extra = '') => `<label class="pick"><span>Room</span><select data-in="${act}" data-key="${act}">${extra}${ROOMS.map(r => `<option value="${r.id}"${r.id === cur ? ' selected' : ''}>${esc(r.n)}</option>`).join('')}</select></label>`;
export const SLOTS = [['floor', 'Floors'], ['walls', 'Walls'], ['counter', 'Counters'], ['cab', 'Kitchen cabinets'], ['roof', 'Roof'], ['exterior', 'Outside walls']];
const NOWCOMP = { counter: 'counter', cab: 'cab', roof: 'shingle', exterior: 'xpaint', walls: 'ipaint' };
export const finKey = st => st.fin === 'floor' ? 'floor:' + st.finRoom : st.fin === 'walls' ? (st.finRoom === 'all' ? 'walls' : 'walls:' + st.finRoom) : st.fin;
export const optOf = (key, id) => (H.swaps[key.split(':')[0]] || []).find(o => o.id === id);
export function finName(key) { const [s, r] = key.split(':'); return (SLOTS.find(x => x[0] === s) || [0, 'Finish'])[1] + (r ? ', ' + roomName(r) : s === 'walls' ? ', every room' : ''); }
function finishes(app) { const { st } = app, key = finKey(st), cur = st.finishes[key] || 'asis', all = Object.keys(st.finishes);
  const per = st.fin === 'floor' || st.fin === 'walls';
  const nowComp = st.fin === 'floor' ? ({ tile: 'tile', carpet: 'carpet' })[(H.rooms.find(r => r[0] === st.finRoom) || [])[6]] : NOWCOMP[st.fin];
  const o = optOf(key, cur);
  return `<label class="pick"><span>Change</span><select data-in="finslot" data-key="finslot">${SLOTS.map(s => `<option value="${s[0]}"${s[0] === st.fin ? ' selected' : ''}>${s[1]}</option>`).join('')}</select></label>`
    + (per ? roomPick('finroom', st.finRoom, st.fin === 'walls' ? `<option value="all"${st.finRoom === 'all' ? ' selected' : ''}>Every room</option>` : '') : '')
    + '<div class="swatches" role="radiogroup" aria-label="' + esc(finName(key)) + '">' + H.swaps[st.fin].map(x => { const lf = x.life || (nowComp && C(nowComp).life);
      return `<button role="radio" aria-checked="${x.id === cur}" data-do="finset:${x.id}" data-key="finset:${x.id}"><i class="${x.color ? '' : 'asis'} t-${x.tex || 'flat'}" style="${x.color ? '--c:' + x.color : ''}"></i><span><b>${esc(x.n)}</b><small>${lf ? 'Typically lasts ' + lifeRange(lf) : ''}</small></span></button>`; }).join('') + '</div>'
    + (o && o.warn ? `<p class="warn">${esc(o.warn)}</p>` : '')
    + (all.length ? `<div class="stick"><button class="btn main" id="compare" aria-label="Hold to see the house as it is now">Hold to see it as it is now</button></div>
      <h3>Changed so far</h3><ul class="list">${all.map(k => `<li class="saved"><button class="line" data-do="fingo:${esc(k.replace(':', '~'))}"><span><b>${esc(finName(k))}</b><small>${esc((optOf(k, st.finishes[k]) || {}).n)}</small></span></button><button class="tool" data-do="finundo:${esc(k.replace(':', '~'))}" aria-label="Undo ${esc(finName(k))}">${icon('close')}</button></li>`).join('')}</ul>${all.length > 1 ? '<button class="btn" data-do="finreset">Put everything back</button>' : ''}` : '')
    + '<p class="help">Colors on a screen are a guide. Order samples before you decide.</p>';
}

const SOLO = { cab: 'kitchen', counter: 'kitchen' };
function show(app) { const { st, scene } = app, s = st.fin; if (s === 'roof' || s === 'exterior') { if (st.mode !== 'outside') scene.setMode('outside', false); app.eng('view', s === 'roof' ? 'roof' : 'front'); scene.show(); } else scene.stand(SOLO[s] || (st.finRoom === 'all' ? st.room || 'family' : st.finRoom)); }
const hold = (app, on) => { if (app.held === on) return; app.held = on; Object.entries(app.st.finishes).forEach(([k, id]) => app.eng('setFinish', k, on ? null : optOf(k, id))); const c = document.querySelector('#compare'); if (c) { c.classList.toggle('held', on); c.textContent = on ? 'As it is now' : 'Hold to see it as it is now'; } };
registerPage({ id: 'finishes', n: 'Try finishes', hint: app => { const n = Object.keys(app.st.finishes).length; return n ? n + ' changed' : 'Floors, walls, counters, cabinets, roof'; }, group: 'Try', icon: 'brush', order: 61, render: finishes,
  actions: { finset(id, app) { app.scene.setFinish(finKey(app.st), id); app.render(); }, finundo(k, app) { app.scene.setFinish(k.replace('~', ':'), null); app.render(); }, finreset(_, app) { Object.keys(app.st.finishes).forEach(k => app.scene.setFinish(k, null)); app.render(); },
    fingo(k, app) { const [s, r] = k.split('~'), { st } = app; st.fin = s; if (r) st.finRoom = r; else if (s === 'walls') st.finRoom = 'all'; app.render(); show(app); }, finroom(id, app) { app.st.finRoom = id; app.st.fin = 'floor'; app.open('page', 'finishes'); show(app); app.render(); }, finslot(s, app) { const [k, r] = s.split('~'); app.st.fin = k; if (r) app.st.finRoom = r; app.open('page', 'finishes'); } },
  changes: { finroom(v, app) { app.st.finRoom = v; app.render(); show(app); }, finslot(v, app) { app.st.fin = v; if (v === 'floor' && app.st.finRoom === 'all') app.st.finRoom = 'family'; app.render(); show(app); } },
  onEngine(app) { const is = e => e.target.id === 'compare'; document.addEventListener('pointerdown', e => { if (is(e)) { e.target.setPointerCapture(e.pointerId); hold(app, true); } }); for (const n of ['pointerup', 'pointercancel', 'blur']) addEventListener(n, () => app.held && hold(app, false));
    document.addEventListener('keydown', e => { if (is(e) && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); hold(app, true); } }); document.addEventListener('keyup', () => app.held && hold(app, false)); document.addEventListener('contextmenu', e => { if (is(e)) e.preventDefault(); }); } });
