// Systems: what runs inside the walls, and the page for one part.
import { H, pv, dateBasis, whatBasis, life, lifeBar, lifeRange, costLine, HEAT, SEV, fnum, everyText } from './facts.js';
import { photos } from './look.js';
import { esc, sw, icon } from './util.js';
export const LAYERS = [['plumb', 'Water supply', '#3aa0ff'], ['drain', 'Drains and vents', '#a98bff'], ['elec', 'Electrical', '#ffd23f'], ['hvac', 'Air ducts', '#7fe3ff'], ['fire', 'Chimney flue', '#ff7a3c'], ['struct', 'Framing', '#ffb27a'], ['poolp', 'Pool pipes and gas line', '#25e0c4']];
export function walls(app) { const { st } = app;
  return `<p class="notice">${pv('guess')}<span>Every route here is estimated. Nobody has traced the real pipes and wires, so do not drill by it.</span></p>`
    + sw('xray', st.xray, 'See inside the walls')
    + '<div class="layers">' + LAYERS.map(l => `<button class="switch" role="switch" aria-checked="${st.sys.includes(l[0])}" data-do="layer:${l[0]}" data-key="layer:${l[0]}"><span><em style="background:${(app.colors || {})[l[0]] || l[2]}"></em>${l[1]}</span><i aria-hidden="true"></i></button>`).join('') + '</div>'
    + (st.sys.length ? '<button class="btn" data-do="layersoff">Turn all off</button>' : '');
}
export function parts(app) { const { st } = app;
  return sw('heat', st.heat, 'Color the house by life left') + (st.heat ? `<ul class="key">${[['ok', 'Years left'], ['due', 'Within its usual end range'], ['past', 'Past typical life'], ['unknown', 'Age unknown']].map(k => `<li><i style="background:${HEAT[k[0]]}"></i>${k[1]}</li>`).join('')}</ul>` : '')
    + H.systems.map(s => `<details${st.openSys === s.id ? ' open' : ''} data-sys="${s.id}"><summary><b>${esc(s.n)}</b><small>${s.c.length} parts</small></summary><ul class="list">` + s.c.map(id => { const L = life(id);
      return `<li><button class="line part" data-do="comp:${id}" data-key="comp:${id}"><span><b>${esc(H.C[id].n)}</b><small>${esc(L.short)}</small></span>${lifeBar(id)}</button></li>`; }).join('') + '</ul></details>').join('');
}
export function part(app, id, hit) { const label = hit && hit.label, slot = hit && hit.slot; const c = H.C[id], L = life(id), fs = H.findings.filter(f => f.c.includes(id)), ts = H.tasks.filter(t => t.c === id), k = H.cost[id];
  const permits = [...new Set((JSON.stringify([c.yb, c.note]) + '').match(/\b[A-Z]{1,2}\d{8}\b/g) || [])];
  return { title: c.n, html: (label && label.toLowerCase() !== c.n.toLowerCase() ? `<p class="lead">${esc(label)}</p>` : '')
    + `<p>${esc(c.mat)} ${pv(whatBasis(c))}</p>
    ${slot && H.swaps[slot.split(':')[0]] ? `<button class="btn" data-do="finslot:${esc(slot.replace(':', '~'))}">Try another finish</button>` : ''}
    <h3>Age and life left</h3><p class="cost"><b>${esc(L.short)}</b></p>${lifeBar(id)}
    <p class="basis">${c.y != null ? 'Dated ' + c.y + '. ' : ''}${c.life ? 'Typical life here ' + lifeRange(c.life) + '. ' : ''}${c.lifeSrc ? 'Life figure: ' + esc(c.lifeSrc) + '.' : ''}</p>
    <ul class="ev"><li>${pv(dateBasis(c))}<span>${esc(c.yb)}</span></li></ul>
    ${permits.length ? `<h3>Permit</h3><p>${permits.join(', ')} ${pv('record')}</p>` : ''}
    ${fs.length ? '<h3>Weak spots</h3><ul class="list">' + fs.map(f => `<li><button class="line find" data-do="find:${f.id}"><i class="num ${f.sev}">${fnum(f)}</i><span><b>${esc(f.t)}</b><small>${SEV[f.sev]}</small></span></button></li>`).join('') + '</ul>' : ''}
    ${k ? '<h3>Cost to replace</h3>' + costLine(id) : ''}
    ${c.note ? `<h3>Good to know</h3><p>${esc(c.note)}</p>` : ''}
    ${c.specs ? '<h3>Details</h3><dl class="specs">' + c.specs.map(s => `<div><dt>${esc(s[0])}</dt><dd>${esc(s[1])} ${pv(s[2])}</dd></div>`).join('') + '</dl>' : ''}
    ${photos(H.photosComp[id])}
    ${ts.length ? '<h3>Upkeep</h3><ul class="list">' + ts.map(t => `<li><button class="line go" data-do="task:${t.id}"><span><b>${esc(t.t)}</b><small>${everyText(t.every)}</small></span>${icon('next')}</button></li>`).join('') + '</ul>' : ''}` };
}
