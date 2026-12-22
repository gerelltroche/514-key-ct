// The house on screen: modes, light, finishes, what is highlighted, where the camera goes. Panels never call the engine directly; they go through here or app.eng().
import { H, INSIDE, BROAD, systemOf, life, HEAT, raw, roomOf, roomSize } from './facts.js';
import { reduced, clamp } from './util.js';
import * as Finish from './finishes.js';

export const MODES = [['outside', 'Outside'], ['doll', 'Dollhouse'], ['plan', 'Floor plan'], ['walk', 'Walk']];
export const LIGHTS = { day: 'Day', gold: 'Golden hour', night: 'Night', overcast: 'Overcast' };
export function makeScene(app) {
  const { st, store } = app; let before = null, quiet = 0;
  // engine calls never take the page down
  const eng = app.eng = (name, ...a) => { try { return app.E && typeof app.E[name] === 'function' ? app.E[name](...a) : undefined; } catch (e) { console.warn('engine.' + name, e); } };
  const hush = fn => { quiet++; try { fn(); } finally { setTimeout(() => quiet--, 0); } };
  // Where a part is, or null. The engine measures parts lazily, so have it measure this one first.
  const spot = id => { const E = app.E; if (E && E.compMeshes && E.boxOf) try { E.boxOf(E.compMeshes(id)); } catch (e) { /* anchor() will say */ } return eng('anchor', id) || null; };
  const inside = at => !!(at && (eng('roomAt', at[0], at[1]) || H.rooms.some(r => at[0] > r[2] && at[0] < r[3] && at[1] > r[4] && at[1] < r[5])));

  function engMode() { hush(() => eng('setMode', st.mode === 'walk' ? 'walk' : st.mode === 'plan' ? 'plan' : 'orbit')); }
  function show() { eng('setRoof', st.roof); eng('setCut', st.cut); eng('setXray', st.xray); eng('setSystems', st.xray ? st.sys : []); }
  function setMode(m, cam = true) { st.mode = m; st.cut = null; st.roof = m === 'outside' || m === 'walk'; engMode(); show();
    if (cam) { hush(() => { if (m === 'outside') eng('goHome'); if (m === 'doll') eng('view', 'doll'); if (m === 'walk') { st.room = st.room || 'gallery'; eng('goRoom', st.room, { fly: !reduced() }); app.tip('walk', 'Drag to look around. Tap the floor to move.'); } }); show(); } }
  function orbitFor(isIn) { const was = st.mode; st.mode = isIn ? 'doll' : 'outside'; if (was === 'walk' || was === 'plan') engMode(); st.roof = !isIn; st.cut = null; }

  // Opening something may change the view; leaving it puts the view back.
  const borrow = () => { if (!before) before = { mode: st.mode, roof: st.roof, cut: st.cut, xray: st.xray, sys: [...st.sys], pose: eng('pose') }; };
  function giveBack() { if (!before) return; const b = before; before = null; Object.assign(st, { mode: b.mode, roof: b.roof, cut: b.cut, xray: b.xray, sys: b.sys }); if (b.pose) hush(() => eng('setPose', b.pose, reduced() ? 0 : 1.2)); else engMode(); show(); }
  const keep = () => { before = null; };
  const layersOf = L => (L || []).filter(Boolean).flatMap(x => x === 'plumb' ? ['plumb', 'drain'] : [x]);
  const pick = (id, o) => { hush(() => eng('select', id || null, o)); st.sel = id || null; };

  function atComp(id) { borrow(); const s = systemOf(id), isIn = INSIDE.has(id); orbitFor(isIn); st.xray = !!(s && s.layer && isIn); st.sys = st.xray ? layersOf([s.layer]) : []; show(); if (BROAD.has(id) || !spot(id)) { if (s) eng('view', s.view); } else { if (!isIn && s) eng('view', s.id === 'hvac' ? 'rear' : s.view); /* start from the side it is on, so nothing stands in the way */ eng('fitComponent', id); } show(); pick(id); }
  function atPoint(at, r = 5) { borrow(); orbitFor(inside(at)); st.xray = false; st.sys = []; show(); eng('focusPoint', at, r); show(); }
  function atRoom(id) { const r = raw(id), z = roomSize(id); borrow(); orbitFor(true); st.xray = false; st.sys = []; show(); eng('focusPoint', [(r[2] + r[3]) / 2, (r[4] + r[5]) / 2, 1], Math.max(z.w, z.d) * .6); show(); }
  // Fly to an issue: its exact spot, else its part, else its room, else the view for its system.
  function atIssue(i) { const s = H.systems.find(x => x.id === i.sys);
    if (i.at) { atPoint(i.at, i.atSure === 'seen' ? 4 : 7); pick(i.c); }
    else if (i.c && !(BROAD.has(i.c) && i.room)) { atComp(i.c); if (i.layers) { st.sys = layersOf(i.layers); st.xray = st.sys.length > 0 && INSIDE.has(i.c); show(); } }
    else if (i.room && raw(i.room)) { atRoom(i.room); pick(null); } else if (s) { borrow(); orbitFor(s.view === 'doll'); show(); eng('view', s.view); show(); pick(null); } }
  // Where to pin an issue, or null when nobody knows.
  function pinAt(i) { if (i.at) return i.at; if (i.c) { const p = spot(i.c); if (p) return p; } const r = i.room && raw(i.room); return r ? [(r[2] + r[3]) / 2, (r[4] + r[5]) / 2, 3] : null; }

  function setLight() { eng('setSunStudy', null); st.sun = null; st.sunInfo = null; eng('setLight', { ...st.light }); }
  function setSun() { eng('setLight', { ...st.light }); st.sunInfo = eng('setSunStudy', { ...st.sun }) || null; st.lastSun = { ...st.sun }; }
  function heat() { if (!st.heat) return eng('setStatus', null); const m = {}; Object.keys(H.C).forEach(id => m[id] = HEAT[life(id).s]); eng('setStatus', m); }
  function viewRoom(id) { const r = raw(id), z = roomSize(id); if (st.mode === 'walk' || st.mode === 'outside') setMode('doll', false); eng('focusPoint', [(r[2] + r[3]) / 2, (r[4] + r[5]) / 2, 1], Math.max(z.w, z.d) * .6); if (st.mode === 'doll') st.roof = false; show(); }
  function stand(id) { keep(); st.room = id; if (st.mode !== 'walk') { st.mode = 'walk'; st.roof = true; st.cut = null; engMode(); show(); } eng('goRoom', id, { fly: !reduced() }); if (app.chrome) app.chrome(); app.tip('walk', 'Drag to look around. Tap the floor to move.'); }
  function setFinish(k, id) { if (!id || id === 'asis') { delete st.finishes[k]; store.setMap('finishes', k, null); } else { st.finishes[k] = id; store.setMap('finishes', k, id); } eng('setFinish', k, Finish.optOf(k, st.finishes[k]) || null); applied = Object.keys(st.finishes); }
  let applied = [];
  /** st.finishes was replaced: put back what is gone, show the rest. */
  function setFinishes() { for (const k of applied) if (!st.finishes[k]) eng('setFinish', k, null); applied = Object.keys(st.finishes); applied.forEach(k => eng('setFinish', k, Finish.optOf(k, st.finishes[k]))); }
  function applyAll(link) { engMode(); show(); eng('setFurniture', st.furn); st.sun ? setSun() : setLight(); setFinishes();
    if (link && link.pose && typeof link.pose === 'object') hush(() => eng('setPose', link.pose)); else if (link && st.mode === 'walk') eng('goRoom', st.room || 'gallery', { fly: false }); show(); }
  return { hush, get quiet() { return quiet > 0; }, spot, inside, engMode, show, setMode, borrow, giveBack, keep, pick, atComp, atPoint, atRoom, atIssue, pinAt, setLight, setSun, heat, viewRoom, stand, setFinish, setFinishes, applyAll, roomOf, clamp };
}
