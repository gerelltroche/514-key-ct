// Search, and the share / save / settings page.
import { H, ROOMS, sizeText, SEV, fnum, life, everyText, systemOf } from './facts.js';
import { esc, sw, seg, icon } from './util.js';
let IDX = null;
function build() { IDX = [];
  const add = (kind, t, sub, act, body, w = 0) => IDX.push({ kind, t, sub, act, w, k: t.toLowerCase(), b: (t + ' ' + sub + ' ' + body).toLowerCase() });
  ROOMS.forEach(r => add('Room', r.n, sizeText(r.id), 'room:' + r.id, r.short));
  H.emergency.forEach(e => add('Emergency', e.t, e.where, 'emg:' + e.id, e.how + ' shutoff shut off', 6));
  H.findings.forEach(f => add('Weak spot', f.t, SEV[f.sev], 'find:' + f.id, f.why + f.act + f.ev + ' ' + fnum(f), 1));
  Object.keys(H.C).forEach(id => { const c = H.C[id]; add('Part', c.n, life(id).short, 'comp:' + id, [c.mat, c.yb, c.note, c.cat, (systemOf(id) || {}).n, id].join(' '), 1); });
  H.tasks.forEach(t => add('Upkeep', t.t, everyText(t.every), 'task:' + t.id, t.why + t.where));
  H.facts.forEach(f => add('Fact', f[0], f[1] || 'Not known yet', 'factsgo', ''));
}
export function find(q) { if (!IDX) build(); const ws = q.toLowerCase().split(/\s+/).filter(Boolean); if (!ws.length) return [];
  return IDX.map(r => { let s = 0; for (const w of ws) { const i = r.k.indexOf(w); if (i === 0) s += 12; else if (i > 0) s += r.k[i - 1] === ' ' ? 9 : 5; else if (r.b.includes(w)) s += 2; else return null; } return [s + r.w, r]; }).filter(Boolean).sort((a, b) => b[0] - a[0]).slice(0, 24).map(x => x[1]);
}
export function results(q) { const L = find(q);
  if (!q.trim()) return '<p class="help">Rooms, parts, weak spots, emergencies and upkeep. Try “water”, “roof” or “bedroom”.</p>';
  return L.length ? '<ul class="list">' + L.map((r, i) => `<li><button class="line" data-do="${r.act}" data-key="res${i}"><span><b>${esc(r.t)}</b><small>${r.kind}. ${esc(r.sub)}</small></span></button></li>`).join('') + '</ul>' : `<p class="help">Nothing matches “${esc(q)}”. Try a single word.</p>`;
}
export const search = app => ({ title: 'Search', html: `<input class="q" type="search" data-in="q" data-key="q" value="${esc(app.st.q)}" placeholder="Search the house" aria-label="Search the house" autocomplete="off" enterkeyhint="search"><div id="results">${results(app.st.q)}</div>` });
export const menu = app => ({ title: 'Share and settings', html: `<ul class="list acts-list">
    <li><button class="line go" data-do="share"><span><b>Copy a link to this view</b><small>Same angle, light, finishes and selection. Your notes are not in the link.</small></span></button></li>
    <li><button class="line go" data-do="snap"><span><b>Save a picture</b><small>The house as you see it now</small></span></button></li>
    <li><a class="line go" href="../"><span><b>Go to the earlier version</b><small>The first 3D model and its reports</small></span>${icon('next')}</a></li></ul>
  <h3>Your notes</h3><p class="help">${app.store.ok ? 'Notes, done dates and saved furniture stay in this browser. Export them to move to another device.' : 'This browser is not letting the page save. Export your notes before you leave.'}</p>
  <div class="acts"><button class="btn" data-do="export">Export notes</button><button class="btn" data-do="import">Import notes</button></div>
  <h3>Picture quality</h3>${seg('quality', app.st.quality, [['auto', 'Auto'], ['high', 'High'], ['low', 'Fast']], 'Picture quality')}
  <h3>Appearance</h3>${seg('theme', app.st.theme, [['auto', 'Auto'], ['light', 'Light'], ['dark', 'Dark']], 'Appearance')}
  <h3>Where facts come from</h3><ul class="ev" id="pvkey"></ul>
  <div class="desk"><h3>Keys</h3><dl class="specs"><div><dt>1 2 3 4</dt><dd>Outside, dollhouse, floor plan, walk</dd></div><div><dt>/</dt><dd>Search</dd></div><div><dt>Esc</dt><dd>Back</dd></div><div><dt>\\</dt><dd>Hide or show the panel</dd></div></dl></div>` });
