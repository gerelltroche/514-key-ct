// Things that move by themselves (the dogs): a per-frame hook, materials lit like furniture, soft contact shade, tappable proxies.
export function installActors(E) {
  E.actors = new Set(); E.picks = new Set();
  /** a: { update(dt) -> true to keep frames coming, dispose() }. Returns a function that removes it. */
  E.addActor = a => { E.actors.add(a); E.touch(); return () => { if (E.actors.delete(a) && a.dispose) a.dispose(); E.touch(); }; };
  E.stepActors = dt => { let busy = false; const d = Math.min(dt, .1); for (const a of [...E.actors]) try { if (a.update(d)) busy = true; } catch (x) { console.error(x); E.actors.delete(a); } return busy; };
  /** def: a materials.json name or an entry like one. opts: {patch(shader), ao: geometry has aAO}. Follow with actorLight as it moves. */
  E.actorMaterial = (def, opts = {}) => { E.items.wake(); const M = E.mats, name = typeof def === 'string' ? def : '_actor' + (E.actorN = (E.actorN || 0) + 1); if (typeof def !== 'string') M.defs[name] = { rough: .8, ...def }; const m = M.get(name, { item: 3, ao: !!opts.ao, probe: E.probes.list.great, clip: true, solo: E.actorN = (E.actorN || 0) + 1 }); if (opts.patch) { const f = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { f(s, r); opts.patch(s, r); }; const n = E.actorN; m.customProgramCacheKey = () => 'actor' + n; } M.load().then(() => E.touch()); return m; };
  /** Re-point a material at the room it is in now. */
  E.actorLight = (m, X, Y) => { const P = E.probes, r = E.roomAt(X, Y), p = r && P.byRoom[r] || (E.inside(X, Y) ? P.list.great : P.lanai), o = m.userData.opt; if (o.probe === p) return; const i = o.probe.users.indexOf(m); if (i >= 0) o.probe.users.splice(i, 1); p.users.push(m); o.probe = p; m.envMap = P.texFor(p); const b = m.userData.box; if (b) { b.uBoxMin.value = p.min; b.uBoxMax.value = p.max; b.uBoxPos.value = p.pos; } };
  E.shadowBlob = (w, d) => { E.items.wake(); return E.items.light.blob(w, d); };
  /** Let a mesh throw a sun shadow on the baked floor in the day and evening presets. */
  E.sunCaster = m => { E.items.wake(); E.items.light.casters.add(m); return () => E.items.light.casters.delete(m); };
  /** Invisible stand-ins that can be tapped: mesh.userData.onTap(hit). */
  E.addPick = m => { m.userData.proxy = true; E.picks.add(m); return () => E.picks.delete(m); };
}
