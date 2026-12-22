// Weak spots: the short list, and one finding at a time.
import { H, SEV, fnum, costLine, costShort, evidence, pinComp } from './facts.js';
import { photos } from './look.js';
import { esc, seg, icon } from './util.js';
export const CHK = { open: 'To ask', asked: 'Asked', done: 'Answered' };
export const order = ['now', 'plan', 'watch'].flatMap(s => H.findings.filter(f => f.sev === s));
const chk = (app, id) => (app.store.d.checks[id] || {}).s || 'open';
export function list(app) { const done = order.filter(f => chk(app, f.id) === 'done').length, asked = order.filter(f => chk(app, f.id) === 'asked').length;
  return `<p class="lead">${order.length} things to know about this house. ${asked || done ? `${asked} asked, ${done} answered.` : 'Tap one to see where it is.'}</p>`
    + ['now', 'plan', 'watch'].map(s => `<h3 class="sev ${s}">${SEV[s]}</h3><ul class="list">` + order.filter(f => f.sev === s).map(f => { const c = chk(app, f.id);
      return `<li><button class="line find ${c}" data-do="find:${f.id}" data-key="find:${f.id}"><i class="num ${s}">${fnum(f)}</i><span><b>${esc(f.t)}</b><small>${[c !== 'open' && CHK[c], costShort(f.cost), f.ins && 'Can affect insurance'].filter(Boolean).join('. ') || esc(f.who || '')}</small></span></button></li>`; }).join('') + '</ul>').join('');
}
export function finding(app, id) { const f = order.find(x => x.id === id), i = order.indexOf(f), c = app.store.d.checks[id] || {}, next = order[(i + 1) % order.length], prev = order[(i + order.length - 1) % order.length];
  const ph = [...new Set(f.c.flatMap(k => H.photosComp[k] || []))].slice(0, 5);
  return { title: f.t, html: `<p class="sevline ${f.sev}"><i class="num ${f.sev}">${fnum(f)}</i>${SEV[f.sev]}${f.ins ? '. Can affect insurance' : ''}</p>
    <h3>What to do</h3><p class="do">${esc(f.act)}</p>${f.who ? `<p class="help">Who: ${esc(f.who)}</p>` : ''}
    ${f.cost && H.cost[f.cost] ? '<h3>Likely cost</h3>' + costLine(f.cost) : ''}
    <div class="ask">${seg('chk', c.s || 'open', [['open', CHK.open], ['asked', CHK.asked], ['done', CHK.done]], 'Where this stands')}
    <label class="note"><span>Your note</span><textarea rows="2" data-in="chknote" data-key="chknote" placeholder="What you asked, what they said">${esc(c.note || '')}</textarea></label></div>
    <h3>Why it matters</h3><p>${esc(f.why)}</p>
    ${photos(ph)}
    <h3>How we know</h3><ul class="ev">${evidence(f.ev)}</ul>
    ${f.c.length ? '<h3>Parts involved</h3><ul class="list">' + f.c.map(k => `<li><button class="line go" data-do="comp:${k}"><span><b>${esc(H.C[k].n)}</b></span>${icon('next')}</button></li>`).join('') + '</ul>' : ''}
    <div class="pager"><button class="btn" data-do="findto:${prev.id}" data-key="prev">Previous</button><button class="btn" data-do="findto:${next.id}" data-key="next">Next weak spot</button></div>` };
}
export const pins = () => order.filter(f => pinComp[f.id]).map(f => ({ id: f.id, comp: pinComp[f.id], label: String(fnum(f)), title: f.t, tone: f.sev }));
