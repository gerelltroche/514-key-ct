// Working without internet: what is saved, and the button that saves the 3D house. The saving itself is done by ../sw.js; index.html registers it.
import { esc, icon, plural } from './util.js';
const S = globalThis.navigator && navigator.serviceWorker, mb = b => b < 1e6 ? 'less than 1 MB' : Math.round(b / 1e6) + ' MB', WANT = 'kc514.3d';
let app = null, state = null, busy = null;
// One question to the worker, one answer. Null when there is no worker or it does not answer.
function ask(m, ms = 60000) { return new Promise(ok => { const w = S && S.controller; if (!w) return ok(null); const c = new MessageChannel(), t = setTimeout(() => ok(null), ms); c.port1.onmessage = e => { clearTimeout(t); ok(e.data && !e.data.error ? e.data : null); }; w.postMessage(m, [c.port2]); }); }
// The engine loads small or large lightmaps; save the ones this device uses.
const tier = () => app && app.E && app.E.tier || (app && app.st.quality === 'high' ? 'high' : 'low');
export const offlineHint = () => !state ? '' : state.house ? 'Works without internet, 3D house too' : state.app ? 'Works without internet. 3D not saved yet' : '';
export async function refresh() { state = await ask({ do: 'state', tier: tier() }); paint(); return state; }

// The words for each situation. Pure, so it can be tested.
export function words(s, o = {}) {
  if (!o.can) return { t: 'This browser cannot keep the app for use without internet.' };
  if (!s) return { t: o.off ? 'Not kept for offline use here.' : 'Not ready yet. Leave this page open for a moment while you have internet.' };
  const a = s.app ? 'The list, shutoffs, quotes and upkeep: ready.' : 'The list and shutoffs: not ready yet. Leave this page open for a moment while you have internet.';
  if (s.house) return { t: a, h: 'The 3D house: saved on this device.' };
  return { t: a, h: `The 3D house: not saved yet, ${mb(s.leftBytes)} to go.` + (s.full ? ' This browser ran out of room.' : ''), save: `Save the 3D house (${mb(s.leftBytes)})` };
}
const inner = () => { const w = words(state, { can: !!S, off: !!window.kcNoWorker }); return `<p>${esc(w.t)}</p>${w.h ? `<p>${esc(w.h)}</p>` : ''}${busy ? `<p role="status"><b>Saving, ${busy.done} of ${busy.all} files</b></p><button class="btn" data-do="offstop">Stop</button>` : w.save && navigator.onLine ? `<button class="btn" data-do="offsave">${icon('house')}${esc(w.save)}</button>` : ''}${window.kcWaiting ? '<p>A newer version of the app is ready. It opens the next time you do.</p><button class="btn" data-do="offnew">Use it now</button>' : ''}`; };
export const offlineBlock = () => `<h3>Without internet</h3><div id="offline">${inner()}</div>`;
function paint() { const e = document.querySelector('#offline'); if (e) { const f = document.activeElement, k = e.contains(f) && f.dataset.do; e.innerHTML = inner(); const n = k && e.querySelector(`[data-do=${k}]`) || k && e.querySelector('button'); if (n) n.focus(); } const h = document.querySelector('#offhint'); if (h) h.textContent = offlineHint(); }

// Can the site be reached at all? navigator.onLine is often wrong, so ask for a file the worker never answers itself.
export const unreachable = async () => { if (!navigator.onLine) return true; try { await fetch('sw.js', { method: 'HEAD', cache: 'no-store' }); return false; } catch (e) { return true; } };

async function save() {
  const s = await refresh(); if (!s || busy) return; const L = [...s.left]; busy = { done: 0, all: L.length }; paint(); let bad = 0, full = false;
  // A few files at a time, so it can be stopped and carries on where it left off.
  while (L.length && busy) { const r = await ask({ do: 'keep', files: L.splice(0, 6) }); if (!r) { bad++; break; } bad += r.bad; if (r.full) { full = true; break; } if (busy) busy.done = busy.all - L.length; paint(); }
  const stopped = !busy; busy = null; await refresh(); if (state && state.house) try { localStorage.setItem(WANT, '1'); } catch (e) { /* it is saved all the same */ }
  app.toast(full ? 'This device is out of room, so not all of it was saved. The list and shutoffs still work without internet.' : stopped ? 'Stopped. What was saved stays.' : bad ? `${plural(bad, 'file')} did not arrive. Try again on a better connection.` : 'The 3D house is saved on this device', { ms: 6000 });
}
export const actions = { offsave: () => save(), offstop() { busy = null; paint(); }, async offnew() { const go = window.kcGo && await window.kcGo(); if (!go) app.toast('Close the other tabs with this house first, then try again.', 5000); } };

// Once the house is on screen, keep what this visit already downloaded, and the photos on the shutoff pages. Skipped when the phone asks to save data.
export function start(a) { app = a; if (!S) return; const again = () => refresh().then(() => a.top() && a.top().v === 'menu' && paint()); again(); S.addEventListener('controllerchange', again); addEventListener('kcwaiting', paint); addEventListener('online', paint); addEventListener('offline', paint); }
export async function keepUsed() {
  if (!S || navigator.connection && navigator.connection.saveData) return; const s = await refresh(); if (!s) return;
  const used = performance.getEntriesByType('resource').map(e => e.name.split('#')[0]).filter(u => u.startsWith(location.origin)); await ask({ do: 'keep', files: used, how: 'force-cache' }); await ask({ do: 'keep', files: s.left.filter(f => f.startsWith('../photos/')) }); await refresh();
  // Someone who asked for the 3D house keeps it after an update, as long as little has changed. A big new model waits for the button.
  let want = 0; try { want = localStorage.getItem(WANT); } catch (e) { /* no */ } if (want && state && !state.house && state.leftBytes < 10e6) { await ask({ do: 'keep', files: state.left }, 300000); await refresh(); }
}
