// Shutoffs and emergencies: where to go, what to turn. The owner can confirm each one and mark its real spot in the house.
import { registerPage, register } from '../registry.js';
import { H, C, pv } from '../facts.js';
import { photos } from './rooms.js';
import { esc, icon, later } from '../util.js';
// Some parts carry a doubt about the very switch or valve the card sends you to. Say so.
const doubt = e => (C(e.c).specs || []).filter(s => /^Main/.test(s[0]) && /not located|none obvious/i.test(s[1]));
const confirmed = (app, id) => !!(app.store.d.found[id + '@'] || app.store.d.found['ok' + id + '@']);
const unsure = (app, e) => !confirmed(app, e.id) && (e.conf === 'find' || e.id === 'E3' && !e.fixed && doubt(e).length > 0);
export const emergencyDone = (app, id) => !unsure(app, app.model.emergency().find(e => e.id === id));
const spotOf = (app, e) => { const s = app.store.d.found[e.id + '@']; const p = s && s.split(',').map(Number); return p && p.length === 3 && p.every(Number.isFinite) ? p : e.at; };
const tag = (app, e) => confirmed(app, e.id) ? pv('own') : unsure(app, e) ? '<span class="pv pv-unknown">Not confirmed</span>' : pv(e.fixed ? 'pack' : e.conf);
const pins = (app, only) => app.model.emergency().filter(e => !only || e.id === only).map(e => ({ id: e.id, at: spotOf(app, e), label: unsure(app, e) ? '?' : e.id.slice(1), title: e.t + (unsure(app, e) ? ', not confirmed' : ''), tone: unsure(app, e) ? 'soon' : 'plan' }));
const place = e => e.where.replace(/^Not confirmed: (.)/, (m, c) => c.toUpperCase());
const what = { E6: 'Leave first. ' };
function card(id, app) { const e = app.model.emergency().find(x => x.id === id), un = unsure(app, e), note = app.store.d.found[id] || '', ok = confirmed(app, id), ppl = app.store.d.people.filter(p => p.phone && p.trade === { E1: 'plumb', E2: 'plumb', E3: 'elec', E4: 'plumb', E5: 'hvac', E6: 'gas', E7: 'pool', E8: 'chimney' }[id]);
  return { title: e.t, html: (un ? `<p class="warn"><b>${e.conf === 'find' ? 'Nobody has confirmed where this is.' : 'The panel is here, but which switch is the main one is not confirmed.'}</b> ${e.conf === 'find' ? 'The marker is only a likely spot.' : 'It may be in the box by the meter outside.'} Go and look before you need it.</p>` : '')
    + `<p class="do">${what[id] || ''}${esc(e.how)}</p>${note ? `<h3>Your note</h3><p class="do">${esc(note)}</p>` : ''}<h3>Where</h3><p>${esc(place(e))} ${tag(app, e)}</p>${id === 'E6' ? '<p class="warn">If you smell gas indoors, do not touch switches. Get everyone out, then call 911 from outside.</p>' : ''}
    ${ppl.length ? '<h3>Who to call</h3>' + `<div class="acts">${ppl.map(p => `<a class="btn" href="tel:${esc(p.phone.replace(/[^\d+]/g, ''))}">${icon('phone')}${esc(p.n)}</a>`).join('')}</div>` : ''}
    ${photos(e.fixed ? [] : id === 'E2' ? H.photosComp.gblock.slice(0, 1) : id === 'E3' ? [] : H.photosComp[e.c])}
    <h3>${un ? 'Found it?' : 'Make it easy to find'}</h3><label class="f"><span>What it looks like and which way it turns</span><textarea rows="2" data-in="found" data-id="${id}" data-key="found">${esc(note)}</textarea></label>
    <div class="acts">${app.E ? `<button class="btn${un ? ' main' : ''}" data-do="markemg:${id}">${icon('pin')}${ok ? 'Move the marker' : 'Mark the spot'}</button>` : ''}${un ? `<button class="btn" data-do="okemg:${id}">I found it, the marker is right</button>` : ''}<button class="btn" data-do="comp:${e.c}">About this part</button></div>` }; }
function look(id, app) { const e = app.model.emergency().find(x => x.id === id), { st, scene } = app; scene.atPoint(spotOf(app, e), 5); if (!unsure(app, e)) scene.pick(e.c); st.sel = e.c; }
const onPin = (id, app) => app.open('emg', id);
registerPage({ id: 'emergency', n: 'Shutoffs and emergencies', hint: () => 'Water, power, gas, leaks, smoke', group: 'Use', icon: 'water', order: 10, pins: app => pins(app), onPin,
  render: app => `<ul class="list">${app.model.emergency().map(e => `<li><button class="line" data-do="emg:${e.id}" data-key="emg:${e.id}">${`<i class="mk ${unsure(app, e) ? 's2' : 's3'}" aria-hidden="true">${unsure(app, e) ? '?' : e.id.slice(1)}</i>`}<span><b>${esc(e.t)}</b><small>${esc(place(e))}</small></span>${tag(app, e)}</button></li>`).join('')}</ul><p class="help">Walk the house once and check each of these before you need them. Show everyone who lives here.</p>` });
register({ details: { emg: { render: card, look, pins: (app, id) => pins(app, id) } },
  actions: { emg(id, app) { app.open('emg', id); }, okemg(id, app) { app.undoable('Confirmed', () => app.store.setMap('found', 'ok' + id + '@', '1')); app.render(); },
    async markemg(id, app) { const p = await app.tapHouse({ prompt: 'Tap the valve or switch' }); if (p) { app.store.setMap('found', id + '@', p.at.map(v => +v.toFixed(2)).join()); app.toast('Marked. It shows here from now on.'); look(id, app); } app.render(); } },
  inputs: { found(v, app, e) { later('e' + e.dataset.id, () => app.store.setMap('found', e.dataset.id, v)); } } });
