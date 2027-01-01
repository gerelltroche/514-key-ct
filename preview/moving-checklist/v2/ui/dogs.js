// The dogs' page: on or off, coat, what they do, and where their favorite place is. The dogs themselves are engine/dogs.js; this only asks.
import { esc, icon, sw, phone } from './util.js';
import { store } from './store.js';
import { COATS, DEFCOAT, NAME } from '../engine/dogs-coats.js';
import { roomName } from './facts.js';
import { F, ic, redraw } from './furnish-core.js';
import { low } from './furnish-logic.js';
const IDS = ['mud', 'risa'], KIND = { mud: 'Shih tzu', risa: 'Poodle' }, doing = {};
const MODES = [['walk', 'Walk around', 'Up and about in the rooms they can reach'], ['couch', 'On the furniture', 'Lies on a sofa, chair or bed'], ['spot', 'Favorite spot', 'Looks out from the place you choose'], ['mix', 'A bit of everything', 'Naps, wanders and window time through the day']];
const cfg = id => { const c = { on: false, mode: 'walk', coat: DEFCOAT[id], spot: null, ...(store.dogs[id] || {}) }; if (!COATS[id][c.coat]) c.coat = DEFCOAT[id]; return c; };
const soft = app => app.E && app.E.dogs && app.E.dogs.spots;
const spots = app => { try { return soft(app) ? app.E.dogs.spots() : []; } catch (e) { return []; } };
const at = (s, p) => s && Math.hypot(s.X - p.X, s.Y - p.Y) < .6;
function save(app, id, patch) { const c = { ...cfg(id), ...patch }; store.setDogs({ [id]: c }); if (!app.E || !app.E.dogs) return Promise.resolve(); return Promise.resolve(app.E.dogs.set({ [id]: c })).catch(e => { console.warn('dogs', e); app.toast(NAME[id] + ' could not be loaded. Check the connection and try again.', 5000); }); }
function one(id, app) {
  const c = cfg(id), S = c.on ? spots(app) : [], mine = c.spot && !S.some(p => at(c.spot, p)), seats = c.on && app.E && app.E.items && app.E.items.seats ? app.E.items.seats().length : 1;
  return `<section class="fdog"><h3>${esc(NAME[id])}</h3>${sw('dogs.on:' + id, c.on, c.on ? 'In the house' : 'Not in the house', KIND[id])}${c.on ? `<p class="help fdoing" id="doing-${id}" role="status">${esc(say(id))}</p><div class="acts"><button class="btn" data-do="dogs.find:${id}" data-key="df:${id}">${icon('eye')}Find</button><button class="btn" data-do="dogs.call:${id}" data-key="dc:${id}">${ic('paw')}Call here</button></div>
    <div class="fmodes" role="radiogroup" aria-label="What ${esc(NAME[id])} does">${MODES.map(([k, n, h]) => `<button role="radio" aria-checked="${c.mode === k}" tabindex="${c.mode === k ? 0 : -1}" data-do="dogs.mode:${id}~${k}" data-key="dm:${id}${k}"><span><b>${n}</b><small>${h}</small></span></button>`).join('')}</div>
    ${c.mode === 'couch' && !seats ? `<p class="notice"><span>There is nothing soft in the house yet, so ${esc(NAME[id])} uses the floor. Add a sofa, chair or bed.</span></p>` : ''}
    <div class="fsl" role="radiogroup" aria-label="Coat"><p><span>Coat</span> <b>${esc((COATS[id][c.coat] || COATS[id][DEFCOAT[id]]).n)}</b></p><div class="fsw">${Object.entries(COATS[id]).map(([k, o]) => `<button role="radio" aria-checked="${c.coat === k}" tabindex="${c.coat === k ? 0 : -1}" aria-label="${esc(o.n)}" title="${esc(o.n)}" data-do="dogs.coat:${id}~${k}" data-key="dk:${id}${k}"><i style="background:${o.patch ? `linear-gradient(115deg,${o.base} 52%,${o.white} 52%)` : o.base}"></i></button>`).join('')}</div></div>
    <label class="f"><span>Favorite spot</span><select data-in="dogs.spot" data-id="${id}" data-key="ds:${id}"><option value="">${esc(NAME[id])} chooses</option>${mine ? '<option value="mine" selected>The place you tapped</option>' : ''}${S.map(p => `<option value="${esc(p.id)}"${at(c.spot, p) ? ' selected' : ''}>${esc(p.n)}${p.room && !new RegExp(roomName(p.room).split(' ')[0], 'i').test(p.n) ? ', ' + esc(low(roomName(p.room))) : ''}</option>`).join('')}</select></label><button class="btn wide" data-do="dogs.pick:${id}" data-key="dp:${id}">${icon('pin')}Tap a place in the house</button>` : ''}</section>`;
}
const say = id => { const d = doing[id]; return !d ? 'On the way.' : d.charAt(0).toUpperCase() + d.slice(1) + '.'; };
export const page = app => (app.E && !app.E.dogs ? '<p class="help">The dogs need the 3D view.</p>' : '') + IDS.map(i => one(i, app)).join('') + '<p class="help">They walk around the furniture and only go where there is room. This browser remembers what you chose.</p>';
const inside = app => { if (app.st.mode === 'outside') app.setMode('doll'); };
export default {
  actions: {
    'dogs.on'(id, app) { const on = !cfg(id).on; delete doing[id]; if (on) inside(app); save(app, id, { on }).then(() => on && redraw(app, true)); app.render(); }, 'dogs.mode'(a, app) { const [id, mode] = a.split('~'); save(app, id, { mode }); app.render(); }, 'dogs.coat'(a, app) { const [id, coat] = a.split('~'); save(app, id, { coat }); app.render(); },
    'dogs.find'(id, app) { if (app.st.mode === 'outside') app.scene.setMode('doll', false); if (app.st.mode === 'doll') { app.st.roof = false; app.scene.show(); } if (app.E.dogs.find(id) === false) app.toast(NAME[id] + ' is still on the way.'); if (phone()) app.sheet.set('peek'); app.chrome(); },
    'dogs.call'(id, app) { inside(app); if (app.E.dogs.call(id) === false) return app.toast(NAME[id] + ' is still on the way.'); app.toast(app.st.mode === 'walk' ? NAME[id] + ' is coming to you' : NAME[id] + ' is coming to the middle of the view'); if (phone()) app.sheet.set('peek'); },
    async 'dogs.pick'(id, app) { const t = await app.tapHouse({ prompt: `Tap the floor where ${NAME[id]} likes to be` }); if (!t) return; await save(app, id, { mode: 'spot', spot: { X: Math.round(t.at[0] * 100) / 100, Y: Math.round(t.at[1] * 100) / 100 } }); app.render(); app.toast(`${NAME[id]} has a new favorite spot`); }
  },
  changes: { 'dogs.spot'(v, app, el) { const id = el.dataset.id, p = spots(app).find(x => x.id === v); if (v === 'mine') return; save(app, id, p ? { mode: 'spot', spot: { X: p.X, Y: p.Y, ...(p.rot != null ? { rot: p.rot } : {}) } } : { spot: null }); app.render(); } }
};
store.onSwap(was => { const D = F.app && F.app.E && F.app.E.dogs; if (D && JSON.stringify(was.dogs || {}) !== JSON.stringify(store.d.dogs)) Promise.resolve(D.set(Object.fromEntries(IDS.map(i => [i, cfg(i)])))).catch(e => console.warn('dogs', e)); });
export function listen(app, E) { E.on('dog', p => { if (!p || !p.id) return; doing[p.id] = p.doing; const e = document.querySelector('#doing-' + p.id); if (e) e.textContent = say(p.id); }); const on = IDS.filter(i => cfg(i).on); if (on.length && E.dogs) Promise.resolve(E.dogs.set(Object.fromEntries(on.map(i => [i, cfg(i)])))).catch(e => console.warn('dogs', e)); }
