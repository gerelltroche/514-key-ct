// What runs inside the walls, and the list of parts with their ages.
import { registerPage } from '../registry.js';
import { H, C, sysName, pv, life, lifeBar, HEAT } from '../facts.js';
import { esc, sw } from '../util.js';

export const LAYERS = [['plumb', 'Water supply', '#3aa0ff'], ['drain', 'Drains and vents', '#a98bff'], ['elec', 'Electrical', '#ffd23f'], ['hvac', 'Air ducts', '#7fe3ff'], ['fire', 'Chimney flue', '#ff7a3c'], ['struct', 'Framing', '#ffb27a'], ['poolp', 'Pool pipes and gas line', '#25e0c4']];
function walls(app) { const { st } = app;
  return `<p class="notice">${pv('guess')}<span>Every route here is estimated. Nobody has traced the real pipes and wires, so do not drill by it.</span></p>`
    + sw('xray', st.xray, 'See inside the walls')
    + '<div class="layers">' + LAYERS.map(l => `<button class="switch" role="switch" aria-checked="${st.sys.includes(l[0])}" data-do="layer:${l[0]}" data-key="layer:${l[0]}"><span><em style="background:${(app.colors || {})[l[0]] || l[2]}"></em>${l[1]}</span><i aria-hidden="true"></i></button>`).join('') + '</div>'
    + (st.sys.length ? '<button class="btn" data-do="layersoff">Turn all off</button>' : '');
}
function parts(app) { const { st } = app;
  return sw('heat', st.heat, 'Color the house by life left') + (st.heat ? `<ul class="key">${[['ok', 'Years left'], ['due', 'Within its usual end range'], ['past', 'Past typical life'], ['unknown', 'Age unknown']].map(k => `<li><i style="background:${HEAT[k[0]]}"></i>${k[1]}</li>`).join('')}</ul>` : '')
    + H.systems.map(s => `<details${st.openSys === s.id ? ' open' : ''} data-sys="${s.id}"><summary><b>${esc(sysName(s.id))}</b><small>${s.c.length} parts</small></summary><ul class="list">` + s.c.map(id => { const L = life(id);
      return `<li><button class="line part" data-do="comp:${id}" data-key="comp:${id}"><span><b>${esc(C(id).n)}</b><small>${esc(L.short)}</small></span>${lifeBar(id)}</button></li>`; }).join('') + '</ul></details>').join('');
}

const dollIf = st => { if (st.mode === 'outside') { st.mode = 'doll'; st.roof = false; } };
registerPage({ id: 'walls', n: 'Inside the walls', hint: () => 'Pipes, wires, ducts, framing', group: 'Look', icon: 'pipes', order: 42, render: walls,
  actions: { xray(_, app) { const { st } = app; st.xray = !st.xray; if (st.xray && !st.sys.length) st.sys = ['plumb', 'drain', 'elec', 'hvac']; app.scene.keep(); if (st.xray) dollIf(st); app.scene.show(); app.render(); },
    layer(k, app) { const { st } = app; st.sys = st.sys.includes(k) ? st.sys.filter(x => x !== k) : [...st.sys, k]; app.scene.keep(); if (st.sys.length && !st.xray) { st.xray = true; dollIf(st); } app.scene.show(); app.render(); }, layersoff(_, app) { app.st.sys = []; app.st.xray = false; app.scene.show(); app.render(); } } });
registerPage({ id: 'parts', n: 'Parts and ages', hint: () => 'Every system, how old, how long it lasts', group: 'Know', icon: 'tag', order: 20, render: parts, actions: { heat(_, app) { app.st.heat = !app.st.heat; app.scene.heat(); app.render(); } } });
document.addEventListener('toggle', e => { const d = e.target.dataset, app = window.__app; if (d && d.sys && app) { if (e.target.open) app.st.openSys = d.sys; else if (app.st.openSys === d.sys) app.st.openSys = null; } }, true);
