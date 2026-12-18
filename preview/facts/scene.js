/* 514 Key Ct 3D model. Plan feet (X north, Y west, h up) map to three.js (X, h, -Y). */
(function () {
  'use strict';
  const H = window.HOUSE, T = window.THREE, $ = id => document.getElementById(id);
  const P = 5 / 12, NOW = ym(H.TODAY);
  H.events.sort((p, q) => p[0] < q[0] ? -1 : p[0] > q[0] ? 1 : 0);
  function ym(s) { const [y, m] = s.split('-').map(Number); return y + (m - 1) / 12; }
  function ymStr(v) { const y = Math.floor(v + 1e-6), m = Math.round((v - y) * 12) + 1; return y + '-' + String(m).padStart(2, '0'); }
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  function ymNice(v) { const y = Math.floor(v + 1e-6), m = Math.round((v - y) * 12); return MON[m] + ' ' + y; }

  // ---------- state ----------
  const st = { view: '3d', walls: 'solid', heat: false, asOf: NOW, swaps: {}, sel: null,
    sys: { plumb: false, drain: false, elec: false, hvac: false, fire: false, struct: false, poolp: false } };
  const RM = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };

  // ---------- three setup ----------
  const cv = $('cv'), wrap = $('stage');
  const renderer = new T.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true });
  renderer.localClippingEnabled = true; renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
  const CUT = new T.Plane(new T.Vector3(0, -1, 0), 4.2);
  let dirty = true; const touch = () => { dirty = true; };
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const scene = new T.Scene();
  const cam = new T.PerspectiveCamera(42, 1, 0.5, 3000);
  scene.add(new T.HemisphereLight(0xffffff, 0x9aa09a, 0.82));
  const sun = new T.DirectionalLight(0xfff4e2, 0.62); sun.position.set(-30, 95, 70); sun.target.position.set(30, 0, -28); scene.add(sun); scene.add(sun.target);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0015; sun.shadow.normalBias = 0.25; sun.shadow.radius = 3;
  { const c = sun.shadow.camera; c.left = -70; c.right = 70; c.top = 75; c.bottom = -75; c.near = 10; c.far = 260; c.updateProjectionMatrix(); }
  function sceneBg() { const c = getComputedStyle(document.documentElement).getPropertyValue('--scene').trim() || '#dfe6e6'; scene.background = new T.Color(c); touch(); }
  sceneBg();
  try { window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', sceneBg); } catch (e) {}

  const G = {}; // groups by layer
  const ROOT = new T.Group(); ROOT.scale.set(H.scale[0], 1, H.scale[1]); scene.add(ROOT);
  ['shell','roof','ceil','fix','site','plumb','drain','elec','hvac','fire','struct','poolp'].forEach(k => { G[k] = new T.Group(); ROOT.add(G[k]); });
  const picks = [], EDGE = { shell: [], fix: [] }, roomLabels = [];
  const mats = []; // {m, comp, base, slot, shell, op}
  const matIx = {};
  // ---------- procedural detail textures (grayscale; the material colour supplies the hue) ----------
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gray = v => 'rgb(' + v + ',' + v + ',' + v + ')';
  function mkTex(ux, uy, base, draw) { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = gray(base); g.fillRect(0, 0, 256, 256); draw(g); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / ux, 1 / uy); t.anisotropy = 4; return t; }
  const speck = (g, n, lo, hi, s) => { for (let i = 0; i < n; i++) { g.fillStyle = gray(Math.round(lo + rnd() * (hi - lo))); const z = s * (0.5 + rnd()); g.fillRect(rnd() * 256, rnd() * 256, z, z); } };
  const grid = (g, n, v, w) => { g.fillStyle = gray(v); for (let i = 0; i <= n; i++) { g.fillRect(i * 256 / n - w / 2, 0, w, 256); g.fillRect(0, i * 256 / n - w / 2, 256, w); } };
  const TEX = {
    tile: mkTex(4.33, 4.33, 240, g => { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { g.fillStyle = gray(228 + Math.round(rnd() * 22)); g.fillRect(i * 64, j * 64, 64, 64); } speck(g, 700, 212, 255, 2.5); grid(g, 4, 204, 2.5); }),
    bigtile: mkTex(4, 4, 240, g => { for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { g.fillStyle = gray(232 + Math.round(rnd() * 16)); g.fillRect(i * 128, j * 128, 128, 128); } speck(g, 500, 220, 255, 3); grid(g, 2, 175, 2.5); }),
    carpet: mkTex(3, 3, 205, g => speck(g, 11000, 140, 255, 2)),
    stucco: mkTex(5, 5, 238, g => { speck(g, 2800, 208, 255, 4); speck(g, 1500, 222, 250, 2); }),
    paint: mkTex(6, 6, 247, g => speck(g, 1600, 236, 255, 3)),
    popcorn: mkTex(4, 4, 240, g => speck(g, 3800, 214, 255, 3)),
    shingle: mkTex(3.2, 3.2, 200, g => { for (let r = 0; r < 8; r++) { let x = -rnd() * 60; while (x < 256) { const w = 40 + rnd() * 44; g.fillStyle = gray(150 + Math.round(rnd() * 85)); g.fillRect(x, r * 32, w - 1, 32); x += w; } g.fillStyle = gray(92); g.fillRect(0, r * 32 + 28, 256, 4); } speck(g, 2500, 120, 240, 2); }),
    seam: mkTex(1.4, 4, 240, g => { g.fillStyle = gray(150); g.fillRect(0, 0, 7, 256); g.fillStyle = gray(255); g.fillRect(7, 0, 4, 256); }),
    concrete: mkTex(8, 8, 228, g => { speck(g, 2600, 198, 250, 6); speck(g, 1500, 210, 245, 2); grid(g, 1, 165, 4); }),
    deck: mkTex(5, 5, 240, g => speck(g, 4500, 212, 255, 2)),
    grass: mkTex(6, 6, 205, g => speck(g, 10000, 135, 255, 3)),
    water: mkTex(7, 7, 222, g => { g.lineWidth = 3; for (let i = 0; i < 46; i++) { g.strokeStyle = i % 3 ? 'rgba(255,255,255,.55)' : 'rgba(0,0,0,.07)'; g.beginPath(); const x = rnd() * 256, y = rnd() * 256; g.moveTo(x, y); g.quadraticCurveTo(x + 30 - rnd() * 60, y + 30 - rnd() * 60, x + 50 - rnd() * 100, y + 50 - rnd() * 100); g.stroke(); } }),
    quartz: mkTex(6, 6, 250, g => { g.lineWidth = 1.3; for (let i = 0; i < 9; i++) { g.strokeStyle = 'rgba(120,125,130,' + (0.25 + rnd() * 0.4) + ')'; g.beginPath(); let x = rnd() * 256, y = rnd() * 256; g.moveTo(x, y); for (let k = 0; k < 4; k++) { x += 40 - rnd() * 80; y += 20 + rnd() * 50; g.lineTo(x, y); } g.stroke(); } }),
    panel: mkTex(1.5, 3, 242, g => { g.strokeStyle = gray(168); g.lineWidth = 5; g.strokeRect(26, 18, 204, 220); g.strokeStyle = gray(255); g.lineWidth = 2; g.strokeRect(31, 23, 194, 210); g.fillStyle = gray(150); g.fillRect(0, 0, 256, 2); g.fillRect(0, 0, 2, 256); }),
    fence: mkTex(2, 2, 246, g => { g.fillStyle = gray(188); for (let i = 0; i < 4; i++) g.fillRect(i * 64, 0, 3, 256); }),
    gdoor: mkTex(4, 1.75, 244, g => { g.strokeStyle = gray(182); g.lineWidth = 5; g.strokeRect(14, 44, 100, 168); g.strokeRect(142, 44, 100, 168); g.fillStyle = gray(150); g.fillRect(0, 250, 256, 6); }),
    subway: mkTex(1, 0.5, 250, g => { g.fillStyle = gray(178); g.fillRect(0, 0, 256, 5); g.fillRect(0, 126, 256, 5); g.fillRect(0, 0, 4, 128); g.fillRect(126, 128, 4, 128); }),
    plank: mkTex(4, 4, 225, g => { for (let i = 0; i < 8; i++) { let y = -rnd() * 120; while (y < 256) { const l = 90 + rnd() * 120; g.fillStyle = gray(196 + Math.round(rnd() * 50)); g.fillRect(i * 32, y, 31, l - 1); y += l; } } g.fillStyle = gray(150); for (let i = 0; i < 8; i++) g.fillRect(i * 32 + 31, 0, 1.5, 256); speck(g, 900, 185, 245, 1.5); })
  };
  function uvFeet(g, w, h, d, ox, oy) { const uv = g.attributes.uv, dm = [[d, h, 0, 0], [d, h, 0, 0], [w, d, ox, oy], [w, d, ox, oy], [w, h, 0, 0], [w, h, 0, 0]]; for (let f = 0; f < 6; f++) for (let v = 0; v < 4; v++) { const i = f * 4 + v; uv.setXY(i, uv.getX(i) * dm[f][0] + dm[f][2], uv.getY(i) * dm[f][1] + dm[f][3]); } }
  function mat(comp, color, o) {
    o = o || {}; const key = comp + '|' + color + '|' + (o.slot || '') + '|' + (o.shell ? 1 : 0) + '|' + (o.op || 1) + (o.dbl ? 'd' : '') + '|' + (o.tex || '');
    if (matIx[key]) return matIx[key];
    const m = new T.MeshLambertMaterial({ color: color, side: o.dbl ? T.DoubleSide : T.FrontSide });
    const op = o.op || 1; if (op < 1) { m.transparent = true; m.opacity = op; m.depthWrite = false; }
    if (o.tex) m.map = TEX[o.tex];
    mats.push({ m, comp, base: color, slot: o.slot || null, shell: !!o.shell, op, tex: o.tex || null });
    return (matIx[key] = m);
  }
  function reg(mesh, comp, label, grp, extra) {
    mesh.userData = Object.assign({ c: comp, l: label || '', g: grp || 'shell' }, extra || {});
    const g = grp || 'shell'; if (g !== 'ceil' && !(extra && extra.nopick)) mesh.castShadow = true; mesh.receiveShadow = true;
    G[g].add(mesh); picks.push(mesh); return mesh;
  }
  function box(X0, X1, Y0, Y1, h0, h1, m, comp, label, grp, extra) {
    const g = new T.BoxGeometry(Math.abs(X1 - X0), Math.abs(h1 - h0), Math.abs(Y1 - Y0)); uvFeet(g, Math.abs(X1 - X0), Math.abs(h1 - h0), Math.abs(Y1 - Y0), Math.min(X0, X1), Math.min(Y0, Y1));
    const me = new T.Mesh(g, m); me.position.set((X0 + X1) / 2, (h0 + h1) / 2, -(Y0 + Y1) / 2);
    const eg = grp || 'shell'; if ((eg === 'shell' || eg === 'fix') && Math.abs(h1 - h0) > 0.3 && !(extra && extra.noedge)) { const x0 = Math.min(X0, X1), x1 = Math.max(X0, X1), z0 = -Math.max(Y0, Y1), z1 = -Math.min(Y0, Y1), a = Math.min(h0, h1), b = Math.max(h0, h1), E = EDGE[eg];
      [[x0, z0], [x1, z0], [x1, z1], [x0, z1]].forEach((p, i, arr) => { const q = arr[(i + 1) % 4]; E.push(p[0], a, p[1], q[0], a, q[1], p[0], b, p[1], q[0], b, q[1], p[0], a, p[1], p[0], b, p[1]); }); }
    return reg(me, comp, label, grp, extra);
  }
  function cyl(X, Y, h0, h1, r, m, comp, label, grp, extra) {
    const me = new T.Mesh(new T.CylinderGeometry(r, r, h1 - h0, 20), m); me.position.set(X, (h0 + h1) / 2, -Y);
    return reg(me, comp, label, grp, extra);
  }
  function prism(pts, h0, h1, m, comp, label, grp, extra) {
    const sh = new T.Shape(); pts.forEach((p, i) => i ? sh.lineTo(p[0], p[1]) : sh.moveTo(p[0], p[1]));
    const g = new T.ExtrudeGeometry(sh, { depth: h1 - h0, bevelEnabled: false }); g.rotateX(-Math.PI / 2); g.translate(0, h0, 0);
    return reg(new T.Mesh(g, m), comp, label, grp, extra);
  }
  const UP = new T.Vector3(0, 1, 0);
  function tube(pts, r, m, comp, label, grp, extra) {
    for (let i = 0; i < pts.length - 1; i++) {
      const a = new T.Vector3(pts[i][0], pts[i][2], -pts[i][1]), b = new T.Vector3(pts[i + 1][0], pts[i + 1][2], -pts[i + 1][1]);
      const d = new T.Vector3().subVectors(b, a), len = d.length(); if (len < 0.01) continue;
      const me = new T.Mesh(new T.CylinderGeometry(r, r, len + r, 8), m);
      me.position.copy(a).addScaledVector(d, 0.5); me.quaternion.setFromUnitVectors(UP, d.normalize());
      reg(me, comp, label, grp, extra);
    }
  }

  // ---------- roof height function ----------
  function hip(X, Y, x0, x1, y0, y1, base) { return (X < x0 || X > x1 || Y < y0 || Y > y1) ? NaN : base + P * Math.min(X - x0, x1 - X, Y - y0, y1 - Y); }
  function roofH(X, Y) {
    let h = NaN; const f = v => { if (!isNaN(v) && (isNaN(h) || v > h)) h = v; };
    f(hip(X, Y, -1.5, 58, -1.5, 57.5, 9)); f(hip(X, Y, 30, 61.1, 23, 57.5, 9));
    if (X >= -1.5 && X <= 21.5 && Y >= -3.5 && Y <= 16) f(9 + P * Math.min(X + 1.5, 21.5 - X));
    if (X >= 30.5 && X <= 41.1 && Y >= 1.2 && Y <= 18) f(10.6 + P * Math.min(X - 30.5, 41.1 - X));
    return h;
  }

  // ---------- geometry helpers for plan ----------
  const env = H.envelope;
  function inside(X, Y) { let c = false; for (let i = 0, j = env.length - 1; i < env.length; j = i++) { const a = env[i], b = env[j]; if ((a[1] > Y) !== (b[1] > Y) && X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }
  const WALLH = 9;
  const mGlass = mat('window', '#9fc4d6', { op: 0.38 }), mObs = mat('window', '#d9e6ea', { op: 0.7 }), mBlock = mat('gblock', '#cfe4ea', { op: 0.75 });
  const mSlider = mat('slider', '#9fc4d6', { op: 0.35 }), mDoor = mat('idoor', '#f4f3ee', { shell: true }), mEntry = mat('entry', '#f1f0ea', { shell: true }), mGdoor = mat('gdoor', '#f5f5f2', { shell: true, tex: 'gdoor' });
  const mTrim = mat('trim', '#f8f8f4', { shell: true });
  function infill(k) {
    if (k.done) return; k.done = true; const t = 0.07, n = k.n || '';
    const pane = (m, comp, h0, h1, lab) => k.d === 'X' ? box(k.a, k.b, k.c - t, k.c + t, h0, h1, m, comp, lab) : box(k.c - t, k.c + t, k.a, k.b, h0, h1, m, comp, lab);
    if (k.k === 'win') pane(mGlass, 'window', k.h0, k.h1, n);
    else if (k.k === 'obs') pane(mObs, 'window', k.h0, k.h1, n);
    else if (k.k === 'block') pane(mBlock, 'gblock', k.h0, k.h1, n);
    else if (k.k === 'slider') { pane(mSlider, 'slider', k.h0, k.h1, n); const w3 = (k.b - k.a) / 3; [k.a + 0.06, k.a + w3, k.a + 2 * w3, k.b - 0.06].forEach(x => box(x - 0.07, x + 0.07, k.c - 0.12, k.c + 0.12, k.h0, k.h1, mTrim, 'slider', n, 'shell', { noedge: 1 })); box(k.a, k.b, k.c - 0.12, k.c + 0.12, k.h1 - 0.14, k.h1, mTrim, 'slider', n, 'shell', { noedge: 1 }); box(k.a, k.b, k.c - 0.12, k.c + 0.12, 0, 0.1, mTrim, 'slider', n, 'shell', { noedge: 1 }); }
    else if (k.k === 'gdoor') pane(mGdoor, 'gdoor', k.h0, k.h1, n);
    else if (k.k === 'xdoor') pane(mEntry, 'entry', k.h0, k.h1, n);
    else if (k.k === 'entry') { pane(mEntry, 'entry', 0, 6.8, n); pane(mGlass, 'entry', 6.9, k.h1, 'Half-round transom over the front doors');
      const w = k.b - k.a, mo = mat('entry', '#dfe9ec', { dbl: true }); box((k.a + k.b) / 2 - 0.03, (k.a + k.b) / 2 + 0.03, k.c - 0.09, k.c + 0.09, 0, 6.8, mat('entry', '#b9bdbf', { shell: true }), 'entry', n);
      [k.a + w / 4, k.a + 3 * w / 4].forEach(cx => [-0.085, 0.085].forEach(o => { const me = new T.Mesh(new T.CircleGeometry(1, 36), mo); me.scale.set(0.62, 2.35, 1); me.position.set(cx, 3.45, -(k.c + o)); reg(me, 'entry', 'Oval frosted glass in the front door', 'shell'); })); }
    if (k.arch && k.d === 'X') { const cx = (k.a + k.b) / 2, rx = (k.b - k.a) / 2 - 0.12, ry = Math.min(rx, k.h1 - k.arch - 0.12), sh = new T.Shape();
      sh.moveTo(k.a, k.arch); sh.lineTo(k.b, k.arch); sh.lineTo(k.b, k.h1 + 0.02); sh.lineTo(k.a, k.h1 + 0.02); sh.lineTo(k.a, k.arch);
      const hole = new T.Path(); hole.absellipse(cx, k.arch + 0.1, rx, ry, 0, Math.PI, false); hole.lineTo(cx + rx, k.arch + 0.1); sh.holes.push(hole);
      const y1 = k.out < 0 ? k.c + 0.13 : k.c + 0.77, g = new T.ExtrudeGeometry(sh, { depth: 0.9, bevelEnabled: false, curveSegments: 24 }); g.translate(0, 0, -y1);
      reg(new T.Mesh(g, mat('stucco', '#f1f1ed', { shell: true })), 'window', n, 'shell');
      box(k.a, k.b, k.c - 0.14, k.c + 0.14, k.arch - 0.02, k.arch + 0.12, mTrim, 'window', n, 'shell', { noedge: 1 });
      [Math.PI / 4, Math.PI / 2, 3 * Math.PI / 4].forEach(an => { const me = new T.Mesh(new T.BoxGeometry(Math.min(rx, ry) * 0.98, 0.07, 0.08), mTrim); me.position.set(cx + Math.cos(an) * rx * 0.49, k.arch + 0.1 + Math.sin(an) * ry * 0.49, -k.c); me.rotation.z = an; reg(me, 'window', n, 'shell'); }); }
    if (k.k === 'sdoor') { if (k.d === 'X') box(k.a, k.b, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); else box(k.c - 0.06, k.c + 0.06, k.a, k.b, 0, 6.8, mDoor, 'idoor', n); }
    if (k.k === 'win' || k.k === 'obs') { const fr = (p, q, lo, hi, tt) => k.d === 'X' ? box(p, q, k.c - tt, k.c + tt, lo, hi, mTrim, 'window', n, 'shell', { noedge: 1 }) : box(k.c - tt, k.c + tt, p, q, lo, hi, mTrim, 'window', n, 'shell', { noedge: 1 }); fr(k.a, k.a + 0.14, k.h0, k.h1, 0.13); fr(k.b - 0.14, k.b, k.h0, k.h1, 0.13); fr(k.a, k.b, k.h0, k.h0 + 0.14, 0.13); fr(k.a, k.b, k.h1 - 0.14, k.h1, 0.13); if (k.h1 - k.h0 < 6) fr(k.a, k.b, (k.h0 + k.h1) / 2 - 0.06, (k.h0 + k.h1) / 2 + 0.06, 0.11); fr(k.a - 0.1, k.b + 0.1, k.h0 - 0.1, k.h0, 0.62); }
    if (k.k === 'door' || k.k === 'cdoor' || k.k === 'sdoor') { const tr = (p, q, lo, hi) => k.d === 'X' ? box(p, q, k.c - 0.27, k.c + 0.27, lo, hi, mDoor, 'idoor', n, 'shell', { noedge: 1 }) : box(k.c - 0.27, k.c + 0.27, p, q, lo, hi, mDoor, 'idoor', n, 'shell', { noedge: 1 }); tr(k.a - 0.25, k.a, 0, 7.05); tr(k.b, k.b + 0.25, 0, 7.05); tr(k.a - 0.25, k.b + 0.25, 6.8, 7.05); }
    if (k.k === 'cdoor') { const m2 = (k.a + k.b) / 2; if (k.d === 'X') { box(k.a, m2 - 0.02, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); box(m2 + 0.02, k.b, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); } else { box(k.c - 0.06, k.c + 0.06, k.a, m2 - 0.02, 0, 6.8, mDoor, 'idoor', n); box(k.c - 0.06, k.c + 0.06, m2 + 0.02, k.b, 0, 6.8, mDoor, 'idoor', n); } }
    else if (k.k === 'door') { const w = k.b - k.a; if (k.d === 'X') box(k.a, k.a + 0.12, k.c, k.c + w, 0, 6.7, mDoor, 'idoor', n); else box(k.c, k.c + w, k.a, k.a + 0.12, 0, 6.7, mDoor, 'idoor', n); }
  }
  function runWall(d, c, pos, a, b, t, m, comp, label, extra, HW) {
    HW = HW || WALLH; { const cap = (H.wallCap || []).find(w => w.d === d && Math.abs(w.c - c) < 0.9 && a >= w.a - 0.6 && b <= w.b + 0.6); if (cap) HW = Math.min(HW, cap.h); }
    const K = H.cuts.filter(k => k.d === d && Math.abs(k.c - c) < 0.9 && k.b > a + 0.05 && k.a < b - 0.05).sort((p, q) => p.a - q.a);
    const emitB = (p, q, lo, hi, ne) => { if (q - p < 0.03 || hi - lo < 0.03) return; if (lo === 0 && comp === 'ipaint' && hi > 1 && q - p > 0.25) { const bt = t / 2 + 0.05; if (d === 'X') box(p, q, pos - bt, pos + bt, 0.04, 0.36, mTrim, 'trim', 'Baseboard', 'shell', { noedge: 1 }); else box(pos - bt, pos + bt, p, q, 0.04, 0.36, mTrim, 'trim', 'Baseboard', 'shell', { noedge: 1 }); } const ex = ne ? Object.assign({ noedge: 1 }, extra || {}) : extra; if (d === 'X') box(p, q, pos - t / 2, pos + t / 2, lo, hi, m, comp, label, 'shell', ex); else box(pos - t / 2, pos + t / 2, p, q, lo, hi, m, comp, label, 'shell', ex); };
    const solid = (a1, b1, h0, h1) => { if (b1 - a1 < 0.03 || h1 - h0 < 0.03) return; if (HW <= 9.01 || h1 <= 8) { emitB(a1, b1, h0, h1); return; }
      emitB(a1, b1, h0, 8); const lo = Math.max(h0, 8), n = Math.max(1, Math.ceil((b1 - a1) / 2)), top = h1 >= HW - 0.01;
      for (let s = 0; s < n; s++) { const p = a1 + (b1 - a1) * s / n, q = a1 + (b1 - a1) * (s + 1) / n, mid = (p + q) / 2; let hh = h1; if (top) { const rh = d === 'X' ? roofH(mid, pos) : roofH(pos, mid); if (!isNaN(rh)) hh = Math.min(h1, rh - 0.5); } emitB(p, q, lo, hh, true); } };
    let cur = a;
    K.forEach(k => { const ka = Math.max(k.a, a), kb = Math.min(k.b, b); if (ka > cur) solid(cur, ka, 0, HW); if (k.h0 > 0) solid(ka, kb, 0, k.h0); if (k.h1 < HW) solid(ka, kb, k.h1, HW); infill(k); cur = Math.max(cur, kb); });
    solid(cur, b, 0, HW);
  }
  function ceilMesh(x0, x1, y0, y1, ch, label, id) {
    const nx = Math.max(1, Math.round((x1 - x0) / 1.5)), ny = Math.max(1, Math.round((y1 - y0) / 1.5)), pos = [], uv = [], idx = [];
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const X = x0 + (x1 - x0) * i / nx, Y = y0 + (y1 - y0) * j / ny, rh = roofH(X, Y); pos.push(X, isNaN(rh) ? ch : Math.min(ch, rh - 0.9), -Y); uv.push(X, Y); }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, e = c + 1; idx.push(a, b, c, b, e, c); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    const cm = mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn', dbl: true }); cm.emissive.setHex(0x4a4a48);
    return reg(new T.Mesh(g, cm), 'framing', label, 'ceil', { room: id });
  }

  // ---------- build: slab, floors, walls ----------
  const Q = { floor: {}, perim: 0, wallArea: 0 };
  (function buildShell() {
    const sh = new T.Shape(); env.forEach((p, i) => i ? sh.lineTo(p[0], p[1]) : sh.moveTo(p[0], p[1]));
    const sg = new T.ExtrudeGeometry(sh, { depth: 0.33, bevelEnabled: false }); sg.rotateX(-Math.PI / 2); sg.translate(0, -0.34, 0);
    reg(new T.Mesh(sg, mat('slab', '#b9b7b0', { shell: true, tex: 'concrete' })), 'slab', 'Concrete slab', 'shell');
    const floorCol = { tile: '#ece7dc', carpet: '#7d6a58', concrete: '#a9a9a4' }, floorComp = { tile: 'tile', carpet: 'carpet', concrete: 'slab' };
    const mWall = mat('ipaint', '#dbe0dd', { shell: true, slot: 'walls', tex: 'paint' }), floorTex = { tile: 'tile', carpet: 'carpet', concrete: 'concrete' };
    H.rooms.forEach(r => {
      const [id, name, x0, x1, y0, y1, fl, ch, note] = r, area = (x1 - x0) * (y1 - y0);
      const slot = id.indexOf('garage') === 0 ? null : 'floor:' + id;
      box(x0, x1, y0, y1, 0, 0.04, mat(floorComp[fl], floorCol[fl], { shell: true, slot: slot, tex: floorTex[fl] }), floorComp[fl], name + ' floor', 'shell', { room: id, slot: slot, area: area });
      ceilMesh(x0, x1, y0, y1, ch, name + ' ceiling, about ' + ch + ' ft at its highest', id);
      if (id.indexOf('garage') !== 0) { Q.floor[id] = { fl, area }; Q.perim += 2 * (x1 - x0 + y1 - y0); Q.wallArea += 2 * (x1 - x0 + y1 - y0) * Math.min(ch, 9.5); }
      // interior walls on the four sides, skipped where the side is the exterior envelope
      const sides = [['X', y0, -1, x0, x1, (x0 + x1) / 2, y0 - 0.5], ['X', y1, 1, x0, x1, (x0 + x1) / 2, y1 + 0.5], ['Y', x0, -1, y0, y1, x0 - 0.5, (y0 + y1) / 2], ['Y', x1, 1, y0, y1, x1 + 0.5, (y0 + y1) / 2]];
      sides.forEach(s => { if (!inside(s[5], s[6])) return; runWall(s[0], s[1], s[1] + s[2] * 0.2, s[3] - 0.2, s[4] + 0.2, 0.4, mWall, 'ipaint', 'Interior wall', { slot: 'walls' }, Math.max(8, ch)); });
      roomLabels.push({ id, name: name.replace(' (central hall)', '').replace(' (unconfirmed)', '').replace(' (inferred)', '').replace(' (entry side)', '').replace(' (end)', '').replace(' (pool bath)', '').replace(' (2 car)', ''), X: (x0 + x1) / 2, Y: (y0 + y1) / 2, w: x1 - x0, d: y1 - y0, area: area });
    });
    // angled and free-standing walls
    (H.segs || []).forEach(sg => {
      const dx = sg.q[0] - sg.p[0], dy = sg.q[1] - sg.p[1], L = Math.hypot(dx, dy), ang = Math.atan2(dy, dx), ux = dx / L, uy = dy / L, t = 0.4, ex = { slot: 'walls' };
      const piece = (a, b, lo, hi, m, comp, lab, tt, e2) => { if (b - a < 0.03 || hi - lo < 0.03) return; const c = (a + b) / 2; boxR(sg.p[0] + ux * c, sg.p[1] + uy * c, b - a, tt || t, lo, hi, ang, m || mWall, comp || 'ipaint', lab || 'Interior wall (angled)', 'shell', e2 || ex); };
      if (sg.door) { piece(-0.2, sg.door[0] - 0.25, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {}); piece(sg.door[1] + 0.25, L + 0.2, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {}); } else piece(-0.2, L + 0.2, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {});
      if (sg.door) { const [a, b] = sg.door; piece(-0.2, a, 0, sg.h); piece(b, L + 0.2, 0, sg.h); piece(a, b, 6.8, sg.h); piece(a - 0.25, a, 0, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {}); piece(b, b + 0.25, 0, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {}); piece(a - 0.25, b + 0.25, 6.8, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {});
        const leaf = (hinge, len, sw) => { const hx = sg.p[0] + ux * hinge, hy = sg.p[1] + uy * hinge, la = ang + sw; boxR(hx + Math.cos(la) * len / 2, hy + Math.sin(la) * len / 2, len, 0.12, 0, 6.7, la, mDoor, 'idoor', sg.n, 'shell'); };
        if (sg.dbl) { leaf(a, (b - a) / 2, 1.9); leaf(b, (b - a) / 2, Math.PI - 1.9); } else leaf(a, b - a, 1.75); }
      else { piece(-0.2, L + 0.2, 0, sg.h); if (sg.panel) piece(sg.panel[0], sg.panel[1], 0, 6.7, mDoor, 'idoor', sg.n, t + 0.1, {}); }
    });
    (H.patches || []).forEach(p => prism(p.pts, 0.04, 0.062, mat(floorComp[p.fl], floorCol[p.fl], { shell: true, slot: 'floor:' + p.room, tex: floorTex[p.fl] }), floorComp[p.fl], 'Floor', 'shell', { room: p.room, slot: 'floor:' + p.room, nopick: 0 }));
    (H.patches || []).filter(p => p.ceil).forEach(p => prism(p.pts, p.ceil, p.ceil + 0.05, mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn' }), 'framing', 'Ceiling', 'ceil', { room: p.room }));
    (H.solids || []).forEach(q => prism(q.pts, 0, q.h, mWall, 'ipaint', q.n, 'shell', { slot: 'walls' }));
    // exterior walls
    const mEx = mat('stucco', '#f4f4f0', { shell: true, slot: 'exterior', tex: 'stucco' }), mLine = mat('ipaint', '#dbe0dd', { shell: true, slot: 'walls', tex: 'paint' }); let per = 0;
    const norms = [];
    env.forEach((p, i) => {
      const q = env[(i + 1) % env.length], t = 0.75;
      if (Math.abs(p[1] - q[1]) > 1e-6 && Math.abs(p[0] - q[0]) > 1e-6) {
        const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy), ang = Math.atan2(dy, dx), ux = dx / L, uy = dy / L; let nx = -uy, ny = ux; if (inside((p[0] + q[0]) / 2 + nx * 0.3, (p[1] + q[1]) / 2 + ny * 0.3)) { nx = -nx; ny = -ny; }
        norms.push([nx, ny]); per += L; const w = (H.envWin || []).find(v => Math.abs(v.p[0] - p[0]) + Math.abs(v.p[1] - p[1]) < 0.2);
        const pc = (a1, b1, lo, hi, off, th, m, comp, lab, ex) => { if (b1 - a1 < 0.03 || hi - lo < 0.03) return; const c = (a1 + b1) / 2; boxR(p[0] + ux * c + nx * off, p[1] + uy * c + ny * off, b1 - a1, th, lo, hi, ang, m, comp, lab, 'shell', ex); };
        const both = (a1, b1, lo, hi) => { pc(a1 <= 0 ? -0.36 : a1, b1 >= L ? L + 0.36 : b1, lo, hi, 0.375, 0.75, mEx, 'stucco', 'Exterior wall: stucco over block', { slot: 'exterior' }); pc(a1, b1, lo, hi, -0.06, 0.12, mLine, 'ipaint', 'Inside face of the exterior wall', { slot: 'walls' }); if (lo === 0) pc(a1, b1, 0.04, 0.36, -0.1, 0.1, mTrim, 'trim', 'Baseboard', {}); };
        if (w) { both(0, w.a, 0, WALLH); both(w.b, L, 0, WALLH); both(w.a, w.b, 0, w.h0); both(w.a, w.b, w.h1, WALLH); pc(w.a, w.b, w.h0, w.h1, 0.1, 0.1, mGlass, 'window', w.n);
          pc(w.a, w.a + 0.12, w.h0, w.h1, 0.1, 0.26, mTrim, 'window', w.n, {}); pc(w.b - 0.12, w.b, w.h0, w.h1, 0.1, 0.26, mTrim, 'window', w.n, {}); pc(w.a, w.b, w.h0, w.h0 + 0.12, 0.1, 0.26, mTrim, 'window', w.n, {}); pc(w.a, w.b, w.h1 - 0.12, w.h1, 0.1, 0.26, mTrim, 'window', w.n, {}); }
        else both(0, L, 0, WALLH);
        return;
      }
      if (Math.abs(p[1] - q[1]) < 1e-6) { const c = p[1], a = Math.min(p[0], q[0]), b = Math.max(p[0], q[0]), s = inside((a + b) / 2, c - 0.3) ? 1 : -1; norms.push([0, s]); per += b - a; runWall('X', c, c + s * t / 2, a, b, t, mEx, 'stucco', 'Exterior wall: stucco over block', { slot: 'exterior' }); runWall('X', c, c - s * 0.06, a, b, 0.12, mLine, 'ipaint', 'Inside face of the exterior wall', { slot: 'walls', noedge: 1 }, 12.6); }
      else { const c = p[0], a = Math.min(p[1], q[1]), b = Math.max(p[1], q[1]), s = inside(c - 0.3, (a + b) / 2) ? 1 : -1; norms.push([s, 0]); per += b - a; runWall('Y', c, c + s * t / 2, a, b, t, mEx, 'stucco', 'Exterior wall: stucco over block', { slot: 'exterior' }); runWall('Y', c, c - s * 0.06, a, b, 0.12, mLine, 'ipaint', 'Inside face of the exterior wall', { slot: 'walls', noedge: 1 }, 12.6); }
    });
    env.forEach((p, i) => { const n1 = norms[i], n0 = norms[(i + env.length - 1) % env.length], cx = p[0] + (n0[0] + n1[0]) * 0.375, cy = p[1] + (n0[1] + n1[1]) * 0.375; box(cx - 0.375, cx + 0.375, cy - 0.375, cy + 0.375, 0, WALLH, mEx, 'stucco', 'Exterior wall: stucco over block', 'shell', { slot: 'exterior' }); });
    Q.extPerim = per * 0.981; Object.keys(Q.floor).forEach(k => Q.floor[k].area *= H.scale[0] * H.scale[1]); Q.perim *= 0.981; Q.wallArea *= 0.981;
    // gable ends, portico
    const tri = (pts, m, comp, lab, grp) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pts.flatMap(p => [p[0], p[2], -p[1]]), 3)); g.computeVertexNormals(); const mm = m; return reg(new T.Mesh(g, mm), comp, lab, grp); };
    const mExD = mat('stucco', '#f4f4f0', { shell: true, slot: 'exterior', dbl: true });
    tri([[-1.5, -2.7, 9], [21.5, -2.7, 9], [10, -2.7, 13.8]], mExD, 'stucco', 'Garage gable end (framed, stucco on lath, estimated)', 'roof');
    tri([[30.5, 1.9, 10.6], [41.1, 1.9, 10.6], [35.8, 1.9, 12.8]], mExD, 'stucco', 'Entry gable end', 'roof');
    box(32.1, 39.2, 4.25, 5, 9, 10.6, mEx, 'stucco', 'Wall above the entry', 'roof');
    box(32, 39.6, 1.7, 2.6, 9, 10.6, mEx, 'stucco', 'Portico beam', 'roof');
    cyl(33.1, 2.15, 0, 9, 0.5, mat('stucco', '#b9bcbd', { shell: true }), 'stucco', 'Entry column', 'shell');
    cyl(38.7, 2.15, 0, 9, 0.5, mat('stucco', '#b9bcbd', { shell: true }), 'stucco', 'Entry column', 'shell');
  })();

  // ---------- roof ----------
  (function buildRoof() {
    const s = 0.5, x0 = -1.5, y0 = -3.5, nx = Math.round((61.5 - x0) / s), ny = Math.round((57.5 - y0) / s), pos = [], uv = []; let area = 0;
    const va = new T.Vector3(), vb = new T.Vector3(), vc = new T.Vector3();
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const X = x0 + i * s, Y = y0 + j * s, ha = roofH(X, Y), hb = roofH(X + s, Y), hc = roofH(X, Y + s), hd = roofH(X + s, Y + s); if (isNaN(ha) || isNaN(hb) || isNaN(hc) || isNaN(hd)) continue;
      const alongY = Math.abs(hc - ha) + Math.abs(hd - hb) >= Math.abs(hb - ha) + Math.abs(hd - hc), q = [[X, ha, Y], [X + s, hb, Y], [X, hc, Y + s], [X + s, hb, Y], [X + s, hd, Y + s], [X, hc, Y + s]];
      q.forEach(p => { pos.push(p[0], p[1], -p[2]); if (alongY) uv.push(p[0], p[2] * 1.083); else uv.push(p[2], p[0] * 1.083); });
      va.set(X, ha, -Y); vb.set(X + s, hb, -Y); vc.set(X, hc, -Y - s); area += vb.sub(va).cross(vc.sub(va)).length();
    }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.computeVertexNormals();
    reg(new T.Mesh(g, mat('shingle', '#8d9195', { shell: true, slot: 'roof', dbl: true, tex: 'shingle' })), 'shingle', 'Roof: GAF shingles, 2018', 'roof', { slot: 'roof', area: area });
    Q.roof = area;
    [23, 29, 35].forEach(X => { const Y = 42.5, h = roofH(X, Y); const me = new T.Mesh(new T.BoxGeometry(2.2, 0.35, 4), mat('skylight', '#bcd7e4', { shell: true })); me.position.set(X, h + 0.2, -Y); me.rotation.x = -Math.atan(P); reg(me, 'skylight', 'Skylight over the family room', 'roof');
      const well = new T.Mesh(new T.BoxGeometry(2, 0.05, 3.6), new T.MeshBasicMaterial({ color: 0xeaf6ff })); well.position.set(X, Math.min(12.5, h - 0.9) - 0.06, -Y); well.userData = { c: 'skylight', l: 'Skylight, seen from below', g: 'ceil' }; G.ceil.add(well); picks.push(well); });
  })();

  // ---------- fixtures, cabinets, equipment ----------
  function boxR(cx, cy, len, wid, h0, h1, ang, m, comp, label, grp, extra) {
    const g = new T.BoxGeometry(len, h1 - h0, wid); uvFeet(g, len, h1 - h0, wid, 0, 0);
    const me = new T.Mesh(g, m); me.position.set(cx, (h0 + h1) / 2, -cy); me.rotation.y = ang; return reg(me, comp, label, grp, extra);
  }
  (function buildFixtures() {
    const cab = mat('cab', '#b3ab9c', { shell: true, slot: 'cab', tex: 'panel' }), ctr = mat('counter', '#f1f0ec', { shell: true, slot: 'counter', tex: 'quartz' }), ap = mat('appl', '#fbfbf9', { shell: true });
    const f = 'fix', cs = { slot: 'cab' }, ts = { slot: 'counter' };
    // Kitchen, traced from the tour's top-down scan and checked against the video.
    const spl = mat('splash', '#fafafa', { shell: true, tex: 'subway' }), hw = mat('ipaint', '#dbe0dd', { shell: true, slot: 'walls', tex: 'paint' }), ws = { slot: 'walls' };
    // south wall, east to west: pantry, refrigerator, counter, range, counter to the corner
    box(20.1, 22.5, 13.4, 16.3, 0, 8, hw, 'ipaint', 'Pantry closet', f, ws); box(22.5, 22.6, 13.7, 16.1, 0, 6.7, mDoor, 'idoor', 'Pantry door', f);
    box(20.1, 22.9, 16.45, 19.4, 0, 5.8, ap, 'appl', 'Side-by-side refrigerator', f);
    box(20.1, 22.2, 19.45, 21.3, 0, 3, cab, 'cab', 'Base cabinets, south wall', f, cs); box(20.1, 22.2, 23.8, 26.4, 0, 3, cab, 'cab', 'Base cabinets, south wall', f, cs);
    box(20.1, 22.35, 19.45, 21.3, 3, 3.12, ctr, 'counter', 'Kitchen countertop', f, ts);
    box(20.1, 22.3, 21.3, 23.8, 0, 3.06, ap, 'appl', 'Electric range', f); box(20.1, 20.5, 21.3, 23.8, 3.06, 3.5, ap, 'appl', 'Range back panel', f);
    box(20.1, 21.5, 21.3, 23.8, 4.6, 5.9, ap, 'appl', 'Over-range microwave', f);
    box(20.1, 21.2, 19.45, 21.3, 4.6, 7.6, cab, 'cab', 'Upper cabinets', f, cs); box(20.1, 21.2, 23.8, 28.6, 4.6, 7.6, cab, 'cab', 'Upper cabinets', f, cs); box(20.1, 21.2, 21.3, 23.8, 5.9, 7.6, cab, 'cab', 'Upper cabinets', f, cs);
    box(20.1, 20.16, 19.45, 28.9, 3.12, 4.6, spl, 'splash', 'Subway tile backsplash', f);
    // U-shaped run: south-west corner, sink side facing the family room, 45 degree corner, return along the gallery
    const lowC = [[20.1, 23.8], [22.35, 23.8], [22.35, 26.4], [28.6, 26.4], [30, 25], [30, 22.2], [32, 22.2], [32, 25.6], [29.1, 28.5], [20.1, 28.5]];
    const lowB = [[20.1, 26.5], [28.65, 26.5], [30.1, 25.05], [30.1, 22.3], [32, 22.3], [32, 25.6], [29.1, 28.5], [20.1, 28.5]];
    prism(lowB, 0, 3, cab, 'cab', 'Base cabinets, sink run', f, cs); prism(lowC, 3, 3.12, ctr, 'counter', 'Kitchen countertop', f, ts);
    const half = [[20.3, 28.5], [29.1, 28.5], [32, 25.6], [32, 22], [32.5, 22], [32.5, 25.8], [29.3, 29], [20.3, 29]];
    prism(half, 0, 3.55, hw, 'ipaint', 'Half wall behind the counter', f, ws);
    const bar = [[21.6, 28.25], [29, 28.25], [31.75, 25.5], [31.75, 21.8], [33, 21.8], [33, 26], [29.5, 29.5], [21.6, 29.5]];
    prism(bar, 3.55, 3.68, ctr, 'counter', 'Raised breakfast bar', f, ts);
    box(24.1, 26.7, 26.75, 28.1, 3.06, 3.15, mat('ksink', '#5d6266', { shell: true }), 'ksink', 'Double-bowl sink and disposal', f);
    cyl(25.4, 28.25, 3.12, 4.3, 0.06, mat('ksink', '#9a9d9f', { shell: true }), 'ksink', 'Kitchen faucet', f);
    box(26.8, 28.6, 26.42, 26.5, 0.3, 2.95, ap, 'appl', 'Dishwasher', f);
    const van = mat('vanity', '#bdb7ab', { shell: true, tex: 'panel' }), tubm = mat('tub', '#efe6d2', { shell: true }), wc = mat('toilet', '#f4f1e8', { shell: true });
    const V = (a, b, c, d, lab) => { box(a, b, c, d, 0, 2.75, van, 'vanity', lab, f); box(a - 0.05, b + 0.05, c - 0.05, d + 0.05, 2.75, 2.86, ctr, 'counter', lab + ' top', f, ts); };
    V(38.3, 42.4, 27.4, 29.1, 'Bath 3 vanity'); box(42.8, 44.2, 27.5, 29.1, 0, 1.4, wc, 'toilet', 'Bath 3 toilet', f); box(44.6, 47.2, 24.9, 29.1, 0, 1.7, tubm, 'tub', 'Bath 3 tub and shower', f);
    V(17.4, 19.3, 35.3, 38.5, 'Bath 4 vanity'); box(17.7, 19.3, 39, 40.6, 0, 1.4, wc, 'toilet', 'Bath 4 toilet', f); box(17, 19.3, 41.3, 46.2, 0, 1.7, tubm, 'tub', 'Bath 4 tub and shower', f);
    V(57.3, 58.9, 30.3, 34.4, 'Primary tub bath vanity'); prism([[54.6, 24.6], [58.9, 24.6], [58.9, 29.6], [56.6, 29.6], [54.6, 27.4]], 0, 1.75, mat('tub', '#f3efe4', { shell: true }), 'tub', 'Corner garden tub', f); prism([[55.4, 25.2], [58.3, 25.2], [58.3, 28.9], [56.8, 28.9], [55.4, 27.2]], 1.75, 1.78, mat('tub', '#d9d4c6', { shell: true }), 'tub', 'Corner garden tub', f);
    V(50.3, 53.6, 49.2, 50.8, 'Primary shower bath vanity'); box(55.6, 58.9, 47.6, 50.8, 0, 0.3, mat('shower', '#e6e2d8', { shell: true, tex: 'tile' }), 'shower', 'Walk-in shower pan', f);
    box(53.9, 55.3, 49.3, 50.8, 0, 1.4, wc, 'toilet', 'Primary toilet', f);
    const lm = mat('laundry', '#f5f5f3', { shell: true });
    box(17.3, 19.6, 26.5, 28.8, 0, 3, lm, 'laundry', 'Dryer', f); box(17.3, 19.6, 24.1, 26.4, 0, 3, lm, 'laundry', 'Washer', f); box(17.7, 19.6, 21.8, 23.9, 0, 2.8, lm, 'laundry', 'Utility sink', f);
    // garage equipment
    cyl(18.5, 19.6, 0, 5, 0.95, mat('wh', '#7b7f84'), 'wh', 'Water heater (Rheem electric)', f);
    box(10.3, 13.1, 14.8, 17.2, 0, 1.6, mat('duct', '#c7b98f'), 'duct', 'Return plenum platform under the air handler', f);
    box(10.5, 12.9, 15, 17.1, 1.6, 6.6, mat('ah', '#3b3f44'), 'ah', 'Air handler', f);
    box(6.8, 8.6, 17.02, 17.28, 3.5, 6.3, mat('panel', '#8c9196'), 'panel', 'Main electrical panel', f);
    box(19.42, 19.68, 13.6, 15.4, 2.2, 6, mat('manifold', '#8a8f94'), 'manifold', 'Original manifold, cut off and abandoned in the wall', f);
    box(9.4, 10.6, 7, 8.3, 8.1, 8.7, mat('opener', '#4a4d52'), 'opener', 'Garage door opener', f);
    box(-1.35, -0.76, 9.1, 10.3, 3.9, 5.6, mat('service', '#8c9196'), 'service', 'Electric meter', f);
    // lanai (county record: 23 x 10 ft behind the family room plus 17 x 5 ft behind the primary suite)
    const lan = mat('lanai', '#eeeeea', { shell: true, tex: 'paint' }), dk = mat('deck', '#d8d4c8', { shell: true, tex: 'deck' });
    box(13.3, 37.3, 47.05, 56.4, -0.1, 0, dk, 'deck', 'Lanai slab', 'shell'); box(37.3, 53.5, 52.15, 56.4, -0.1, 0, dk, 'deck', 'Lanai slab', 'shell');
    [14, 25.5, 37, 53].forEach(X => box(X - 0.25, X + 0.25, 55.9, 56.4, 0, 9, lan, 'lanai', 'Lanai post', 'shell'));
    box(13.3, 53.5, 47.05, 56.4, 9, 9.06, lan, 'lanai', 'Lanai ceiling with fans', 'ceil');
  })();

  // ---------- built-in details seen in the video ----------
  (function buildDetails() {
    const wht = mat('trim', '#f8f8f4', { shell: true }), mir = mat('trim', '#c9dde4', { shell: true }), lt = mat('lights', '#3b3531', { shell: true }), glow = mat('lights', '#fff3d2', { shell: true }), wire = mat('trim', '#fdfdfb', { op: 0.55 }), f = 'fix';
    const chAt = (X, Y, ch) => { const rh = roofH(X, Y); return isNaN(rh) ? ch : Math.min(ch, rh - 0.9); };
    function fan(X, Y, ch, drop, lab) { const c = chAt(X, Y, ch), hb = c - drop; cyl(X, Y, hb, c, 0.05, lt, 'lights', lab, f); cyl(X, Y, hb - 0.45, hb, 0.4, lt, 'lights', lab, f); cyl(X, Y, hb - 0.75, hb - 0.45, 0.3, glow, 'lights', lab, f);
      for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5; boxR(X + Math.cos(a) * 1.35, Y + Math.sin(a) * 1.35, 1.9, 0.45, hb - 0.25, hb - 0.2, a, lt, 'lights', lab, f); } }
    function pend(X, Y, ch, drop, r, lab) { const c = chAt(X, Y, ch); cyl(X, Y, c - drop, c, 0.03, lt, 'lights', lab, f); cyl(X, Y, c - drop - 0.6, c - drop, r, glow, 'lights', lab, f); }
    fan(28.5, 38, 12.5, 3.2, 'Ceiling fan with lights, family room'); fan(45.3, 38.3, 9.5, 0.6, 'Ceiling fan with lights, primary bedroom');
    function chand(X, Y, ch, drop, lab) { const c = chAt(X, Y, ch), hb = c - drop; cyl(X, Y, hb, c, 0.03, lt, 'lights', lab, f); cyl(X, Y, hb - 0.9, hb, 0.1, lt, 'lights', lab, f);
      for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5 + 0.3, ex = X + Math.cos(a) * 0.95, ey = Y + Math.sin(a) * 0.95; boxR(X + Math.cos(a) * 0.5, Y + Math.sin(a) * 0.5, 1, 0.06, hb - 0.85, hb - 0.78, a, lt, 'lights', lab, f);
        const me = new T.Mesh(new T.CylinderGeometry(0.3, 0.12, 0.38, 14), glow); me.position.set(ex, hb - 0.55, -ey); reg(me, 'lights', lab, f); } }
    function dome(X, Y, ch, drop, lab) { const c = chAt(X, Y, ch), hb = c - drop; cyl(X, Y, hb, c, 0.03, lt, 'lights', lab, f); const me = new T.Mesh(new T.CylinderGeometry(0.1, 0.62, 0.45, 20), mat('lights', '#a9adae', { shell: true })); me.position.set(X, hb - 0.22, -Y); reg(me, 'lights', lab, f); cyl(X, Y, hb - 0.5, hb - 0.4, 0.2, glow, 'lights', lab, f); }
    chand(26, 6.8, 11, 3, 'Dining room chandelier, five arms'); chand(35.8, 8.6, 11, 2.2, 'Foyer chandelier, five arms'); dome(26.8, 16.2, 12.5, 4.6, 'Dome pendant over the nook');
    // plant shelf: the gallery's north wall stops at about 8 ft 6 in.; a ledge runs back to a taller wall behind it
    const pw = mat('ipaint', '#dbe0dd', { shell: true, slot: 'walls', tex: 'paint' });
    box(36.9, 39.05, 18.3, 29.5, 8.3, 8.5, pw, 'ipaint', 'Plant shelf above the gallery doors', 'shell', { slot: 'walls' });
    for (let y = 18.3; y < 29.45; y += 1.6) { const y2 = Math.min(29.5, y + 1.6), rh = roofH(39, (y + y2) / 2), tp = isNaN(rh) ? 12 : Math.min(12.6, rh - 0.5); box(38.9, 39.1, y, y2, 8.5, tp, pw, 'ipaint', 'Wall behind the plant shelf', 'shell', { slot: 'walls', noedge: 1 }); }
    [18.3, 29.5].forEach(y => { const rh = roofH(38, y); box(36.9, 39.1, y - 0.1, y + 0.1, 8.5, isNaN(rh) ? 12 : Math.min(12.6, rh - 0.5), pw, 'ipaint', 'End of the plant shelf recess', 'shell', { slot: 'walls', noedge: 1 }); });
    ceilMesh(36.9, 39, 18.3, 29.5, 12.5, 'Ceiling over the plant shelf', 'gallery');
    // primary shower: tiled walls with an accent band, half wall with glass toward the vanity, framed glass door on the front
    const stile = mat('shower', '#f3f1ea', { shell: true, tex: 'tile' }), band = mat('shower', '#d9c7a6', { shell: true }), chrome = mat('shower', '#b4babe', { shell: true }), sg = mat('shower', '#e3edf0', { op: 0.6 });
    box(58.82, 58.9, 47.6, 50.8, 0.3, 4, stile, 'shower', 'Shower wall tile', f); box(55.6, 58.9, 50.72, 50.8, 0.3, 4, stile, 'shower', 'Shower wall tile', f); box(58.82, 58.9, 47.6, 50.8, 6.6, 7.4, stile, 'shower', 'Shower wall tile', f); box(55.6, 58.9, 50.72, 50.8, 6.6, 7.4, stile, 'shower', 'Shower wall tile', f);
    box(58.8, 58.9, 47.6, 50.8, 3.55, 3.85, band, 'shower', 'Accent tile band', f); box(55.6, 58.9, 50.7, 50.8, 3.55, 3.85, band, 'shower', 'Accent tile band', f);
    box(55.42, 55.72, 47.6, 50.8, 0, 3.4, stile, 'shower', 'Tiled half wall between the vanity and the shower', f); box(55.54, 55.6, 47.6, 50.8, 3.4, 6.6, sg, 'shower', 'Glass above the half wall', f);
    box(55.6, 58.9, 47.57, 47.63, 0.3, 6.6, sg, 'shower', 'Shower door and fixed panel, obscure glass', f);
    [55.55, 57.2, 58.85].forEach(x => box(x - 0.04, x + 0.04, 47.55, 47.65, 0.3, 6.65, chrome, 'shower', 'Shower door frame', f)); box(55.5, 58.9, 47.55, 47.65, 6.6, 6.7, chrome, 'shower', 'Shower door frame', f); box(55.5, 55.64, 47.6, 50.8, 6.6, 6.7, chrome, 'shower', 'Shower door frame', f);
    cyl(58.7, 49.2, 6.2, 6.3, 0.18, chrome, 'shower', 'Shower head', f);
    // mirrors and light bars over the vanities
    box(38.6, 42.1, 29.06, 29.12, 3.2, 6.4, mir, 'trim', 'Bath 3 mirror', f); box(39.2, 41.5, 28.85, 29.1, 6.7, 7, glow, 'lights', 'Bath 3 light bar', f);
    box(19.26, 19.32, 35.6, 38.2, 3.2, 6.4, mir, 'trim', 'Bath 4 mirror', f); box(19.05, 19.3, 36, 37.8, 6.7, 7, glow, 'lights', 'Bath 4 light bar', f);
    box(58.86, 58.92, 30.5, 34.2, 3.2, 6.4, mir, 'trim', 'Primary tub bath mirror', f); box(58.65, 58.9, 31.2, 33.5, 6.7, 7, glow, 'lights', 'Primary tub bath light bar', f);
    box(50.6, 53.3, 50.72, 50.78, 3.2, 6.4, mir, 'trim', 'Primary shower bath mirror', f); box(51, 52.9, 50.5, 50.75, 6.7, 7, glow, 'lights', 'Primary shower bath light bar', f);
    // walk-in closet: wire shelving on both long walls, access panel high on the end wall
    box(52.95, 54.15, 36.4, 43.5, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f); box(57.75, 58.95, 35.4, 43.8, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f);
    [1.5, 3, 4.5, 6].forEach(hh => box(52.95, 54, 35.1, 36.2, hh, hh + 0.05, wire, 'trim', 'Wire shelf tower', f));
    box(53.1, 54.3, 34.98, 35.04, 6.1, 7.4, mat('duct', '#cfc3a6', { shell: true }), 'duct', 'Access panel high on the closet wall (what is behind it is unknown)', f);
    // bedroom closets and the Bedroom 3 wall shelf
    box(0.3, 12.8, 17.8, 19, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f); box(0.3, 11.1, 32.7, 33.9, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f);
    box(0.1, 0.9, 22.3, 25.3, 5.5, 5.57, wht, 'trim', 'Wall shelf, Bedroom 3', f);
    // chair rail in the nook
    box(25.5, 32, 13.55, 13.66, 2.9, 3.08, wht, 'trim', 'Chair rail', f); box(31.94, 32.05, 13.6, 18.5, 2.9, 3.08, wht, 'trim', 'Chair rail', f);
    // tray ceiling in the primary bedroom: lower border around a raised centre
    const tr = mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn' });
    [[38.2, 52.2, 30.3, 32], [38.2, 52.2, 44.5, 46.2], [38.2, 39.9, 32, 44.5], [50.5, 52.2, 32, 44.5]].forEach(q => box(q[0], q[1], q[2], q[3], 8.3, 9.5, tr, 'framing', 'Tray ceiling border, primary bedroom', 'ceil'));
    // high wall grille on the family room south wall
    box(20.32, 20.38, 35.2, 36.5, 9.2, 10, mat('duct', '#ffffff', { shell: true }), 'duct', 'Wall grille high on the family room wall (seen in video)', f);
  })();

  // ---------- fireplace and chimney ----------
  (function buildFire() {
    const fx = 37.5, fy = 39.4, rh = roofH(fx, fy), top = rh + 4.8, ceil = Math.min(12.3, rh - 1);
    const steel = mat('firebox', '#2d2f31'), tilem = mat('firebox', '#ddd6c6', { shell: true, tex: 'tile' }), fr = mat('ipaint', '#dbe0dd', { shell: true, slot: 'walls', tex: 'paint' });
    box(36.5, 38.5, 37.4, 41.4, 0.35, 3.9, steel, 'firebox', 'Firebox: see-through factory-built unit', 'fire');
    box(36.44, 36.5, 37.6, 41.2, 0.6, 2.9, mat('firebox', '#f2a03d', { op: 0.35 }), 'firebox', 'Glass doors, family room side', 'fire');
    box(38.5, 38.56, 37.6, 41.2, 0.6, 2.9, mat('firebox', '#f2a03d', { op: 0.35 }), 'firebox', 'Glass doors, bedroom side', 'fire');
    // family room side: a painted box about 4 ft 4 in. tall with a tiled face, a deep mantel on top, and a shallower chase above it
    const wht = mat('trim', '#f8f8f4', { shell: true });
    box(35.9, 36.45, 36.7, 37.55, 0, 4.3, tilem, 'firebox', 'Tile surround', 'shell'); box(35.9, 36.45, 41.25, 42.1, 0, 4.3, tilem, 'firebox', 'Tile surround', 'shell');
    box(35.9, 36.45, 37.55, 41.25, 0, 0.6, tilem, 'firebox', 'Tile surround', 'shell'); box(35.9, 36.45, 37.55, 41.25, 2.95, 4.3, tilem, 'firebox', 'Tile surround', 'shell');
    box(35.92, 37.3, 36.68, 36.76, 0, 4.3, wht, 'trim', 'Side of the fireplace box', 'shell'); box(35.92, 37.3, 42.04, 42.12, 0, 4.3, wht, 'trim', 'Side of the fireplace box', 'shell');
    box(35.7, 37.3, 36.5, 42.3, 4.05, 4.3, wht, 'trim', 'Mantel, family room side', 'shell'); box(35.45, 37.3, 36.3, 42.5, 4.3, 4.72, wht, 'trim', 'Mantel, family room side', 'shell');
    box(36.85, 37.3, 36.7, 42.1, 4.72, ceil, fr, 'framing', 'Chimney chase above the mantel, family room side', 'shell');
    // built-in shelves between the fireplace and the sliders: two open shelves, front corner clipped toward the fireplace
    const shp = [[35.5, 46.1], [37.3, 46.1], [37.3, 42.14], [36, 42.14], [35.5, 42.7]];
    prism(shp, 2.85, 2.98, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); prism(shp, 1.1, 1.2, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix');
    box(35.5, 37.3, 46.0, 46.1, 0, 2.85, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); box(36, 37.3, 42.14, 42.24, 0, 2.85, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); box(35.7, 37.2, 44.05, 44.15, 0, 1.1, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix');
    box(38.5, 38.95, 36.75, 42.05, 3.85, 4.1, wht, 'trim', 'Mantel, bedroom side', 'shell'); box(38.5, 39.3, 36.55, 42.25, 4.1, 4.5, wht, 'trim', 'Mantel, bedroom side', 'shell');
    box(38.3, 40.1, 36.7, 42.1, 0.04, 0.09, tilem, 'firebox', 'Tile hearth, bedroom side', 'shell');
    box(38.52, 38.8, 36.9, 37.5, 0, 4.1, tilem, 'firebox', 'Tile surround, bedroom side', 'shell'); box(38.52, 38.8, 41.3, 41.9, 0, 4.1, tilem, 'firebox', 'Tile surround, bedroom side', 'shell'); box(38.52, 38.8, 37.5, 41.3, 3.1, 4.1, tilem, 'firebox', 'Tile surround, bedroom side', 'shell'); box(38.52, 38.8, 37.5, 41.3, 0, 0.6, tilem, 'firebox', 'Tile surround, bedroom side', 'shell');
    cyl(fx, fy, 3.9, top + 0.5, 0.54, mat('flue', '#d0d3d6'), 'flue', 'Flue: about 13 in. outside diameter, straight up (estimated)', 'fire');
    box(fx - 0.85, fx + 0.85, fy - 0.85, fy + 0.85, ceil, ceil + 0.06, mat('flue', '#c9722b'), 'flue', 'Firestop spacer at the ceiling (required; presence unconfirmed)', 'fire');
    cyl(fx, fy, ceil + 0.06, ceil + 2.06, 0.72, mat('flue', '#e39a4f', { op: 0.5 }), 'flue', 'Attic insulation shield, 24 in. (required; presence unconfirmed)', 'fire');
    box(fx - 1.25, fx + 1.25, fy - 1.5, fy + 1.5, rh - 0.6, top, mat('chase', '#f4f4f0', { shell: true, tex: 'stucco' }), 'chase', 'Chimney chase above the roof: framed, stucco finish', 'roof');
    box(fx - 1.4, fx + 1.4, fy - 1.65, fy + 1.65, top, top + 0.08, mat('chase', '#7d8388'), 'chase', 'Sheet-metal chase cover', 'fire');
    cyl(fx, fy, top + 0.5, top + 1.2, 0.75, mat('chase', '#5f656a'), 'chase', 'Termination cap', 'fire');
  })();

  // ---------- site ----------
  (function buildSite() {
    const s = 'site', dr = mat('drive', '#c9c6bd', { shell: true, tex: 'concrete' });
    box(-8, 68, -30, 86, -0.42, -0.36, mat('drive', '#9fb38d', { tex: 'grass' }), 'drive', 'Lot (about 8,693 sq ft; outline approximate)', s, { nopick: true });
    { const gd = new T.Mesh(new T.CircleGeometry(1400, 64), new T.MeshLambertMaterial({ color: 0xd3dad6 })); gd.rotation.x = -Math.PI / 2; gd.position.set(30, -0.5, -28); gd.receiveShadow = true; ROOT.add(gd); }
    box(1, 19, -30, -2.8, -0.36, -0.3, dr, 'drive', 'Concrete driveway', s);
    box(19, 38.4, -7, -4, -0.36, -0.3, dr, 'drive', 'Entry walk', s); box(33.5, 38.4, -4, 4.9, -0.36, -0.3, dr, 'drive', 'Entry walk', s);
    const fm = mat('fence', '#fbfbf9', { shell: true, tex: 'fence' }), fb = (a, b, c, d) => box(a, b, c, d, -0.3, 5.8, fm, 'fence', 'Vinyl privacy fence (line approximate)', s);
    fb(-8, -7.8, 8, 86); fb(-8, 68, 85.8, 86); fb(67.8, 68, 12, 86); fb(-8, -0.8, 8, 8.2); fb(56.5, 68, 12, 12.2);
    box(12, 54, 56.4, 73.6, -0.1, -0.02, mat('deck', '#d8d4c8', { shell: true, tex: 'deck' }), 'deck', 'Pool deck', s);
    box(20, 39, 60, 71, -4.5, 0.01, mat('pool', '#3aa7c4', { tex: 'water' }), 'pool', 'Pool, about 250 sq ft by permit', s);
    cyl(43.5, 63.5, -3, 1.2, 3.1, mat('pool', '#d8d4c8', { shell: true }), 'pool', 'Raised spa', s); cyl(43.5, 63.5, 1.2, 1.24, 2.6, mat('pool', '#3aa7c4'), 'pool', 'Spa water', s);
    const cg = mat('cage', '#ffffff', { shell: true }), beam = (p) => tube(p, 0.09, cg, 'cage', 'Screen enclosure frame', s);
    const cx0 = 12, cx1 = 54, cy0 = 56.4, cy1 = 73.6;
    for (let X = cx0; X <= cx1 + 0.1; X += (cx1 - cx0) / 7) { beam([[X, cy1, 0], [X, cy1, 8]]); beam([[X, cy1, 8], [X, cy1 - 3, 10.5], [X, cy0, 10.5]]); }
    for (let Y = cy0; Y <= cy1 + 0.1; Y += (cy1 - cy0) / 3) { beam([[cx0, Y, 0], [cx0, Y, Y > cy1 - 3 ? 8 : 10.5]]); beam([[cx1, Y, 0], [cx1, Y, Y > cy1 - 3 ? 8 : 10.5]]); }
    beam([[cx0, cy1, 8], [cx1, cy1, 8]]); beam([[cx0, cy1 - 3, 10.5], [cx1, cy1 - 3, 10.5]]); beam([[cx0, cy0, 10.5], [cx0, cy1 - 3, 10.5], [cx0, cy1, 8]]); beam([[cx1, cy0, 10.5], [cx1, cy1 - 3, 10.5], [cx1, cy1, 8]]);
    box(2, 5, 49, 52, 0, 3, mat('cond', '#3b3f44'), 'cond', 'A/C condenser', s);
    cyl(8, 49.6, 0, 3.6, 0.75, mat('pump', '#d9cfae'), 'pump', 'Pool cartridge filter', s); box(9.2, 10.8, 48.9, 49.9, 0, 1, mat('pump', '#2e3033'), 'pump', 'Pool pump', s);
    box(1, 3.6, 53, 55.6, 0, 2.4, mat('heater', '#c9a99a'), 'heater', 'Hayward gas pool and spa heater', s);
    cyl(-3.5, 40, 0, 4.2, 1.25, mat('propane', '#eeeeea'), 'propane', 'Propane tank, upright', s); cyl(-3.5, 40, 4.2, 4.7, 0.6, mat('propane', '#dcdcd6'), 'propane', 'Propane tank collar', s); cyl(3.4, 54.6, 0, 2.2, 0.12, mat('pump', '#f0f0ec'), 'pump', 'Spa air blower post', s); cyl(3.4, 54.6, 2.2, 3.2, 0.45, mat('pump', '#4d5257'), 'pump', 'Spa air blower (position approximate)', s);
    box(-7, -5, -27, -25, -0.3, 2, mat('service', '#5d7f63'), 'service', 'Utility transformer (position assumed)', s);
  })();

  // ---------- systems (estimated routes) ----------
  (function buildSystems() {
    const AT = 9.7;
    const cold = mat('pex', '#2f7fd6'), hot = mat('pex', '#d64a3a'), M = [18.9, 19.3];
    // The 2019 PEX re-pipe bypasses the old manifold. Routes are estimates: service to the water heater corner, then up and across the attic.
    tube([[19.2, -28, -1.5], [19.2, -1.6, -1.5], [19.2, -1.6, 1], [19.55, -1.6, 1], [19.55, 19.6, 1], [19.55, 19.6, 6]], 0.07, cold, 'pex', 'Water service from the meter (route estimated; entry point and main shutoff not confirmed)', 'plumb');
    tube([[19.55, 19.6, 6], [18.8, 19.6, 6], [18.8, 19.6, 5]], 0.05, cold, 'pex', 'Cold feed to the water heater', 'plumb');
    tube([[18.2, 19.6, 5], [18.2, 19.6, 6]], 0.05, hot, 'pex', 'Hot out of the water heater', 'plumb');
    const fx = [['Kitchen sink', 25.4, 27.5, 1.5, 3], ['Dishwasher', 27.7, 27, 0.8, 2], ['Refrigerator ice maker', 20.3, 17.8, 1, 1], ['Washer', 19.5, 25.2, 3.5, 3], ['Laundry sink', 19.5, 22.8, 1.5, 3],
      ['Bath 3 vanity', 40.3, 29.05, 1.5, 3], ['Bath 3 toilet', 43.5, 29.05, 0.7, 1], ['Bath 3 tub', 47.15, 27, 2, 3], ['Bath 4 vanity', 19.25, 36.9, 1.5, 3], ['Bath 4 toilet', 19.25, 39.8, 0.7, 1], ['Bath 4 tub', 19.25, 43.7, 2, 3],
      ['Primary tub bath vanity', 58.85, 32.3, 1.5, 3], ['Garden tub', 58.85, 27, 2, 3], ['Primary shower bath vanity', 52, 50.75, 1.5, 3], ['Primary shower', 58.85, 49.2, 4, 3], ['Primary toilet', 54.6, 50.75, 0.7, 1],
      ['Hose bib, south side', 0.15, 5, 1.5, 1], ['Hose bib, north side', 58.85, 31, 1.5, 1], ['Hose bib, rear', 52, 50.75, 1.2, 1]];
    fx.forEach((f, i) => { const o = i * 0.05;
      if (f[4] & 1) tube([[M[0], M[1] + 0.3, 6], [M[0], M[1] + 0.3, AT + o], [f[1], M[1] + 0.3, AT + o], [f[1], f[2], AT + o], [f[1], f[2], f[3]]], 0.035, cold, 'pex', 'Cold PEX to ' + f[0] + ' (route estimated)', 'plumb');
      if (f[4] & 2) tube([[M[0], M[1] - 0.3, 6], [M[0], M[1] - 0.3, AT + 0.3 + o], [f[1] - 0.15, M[1] - 0.3, AT + 0.3 + o], [f[1] - 0.15, f[2], AT + 0.3 + o], [f[1] - 0.15, f[2], f[3]]], 0.035, hot, 'pex', 'Hot PEX to ' + f[0] + ' (route estimated)', 'plumb'); });
    const dw = mat('dwv', '#6d5a8c'), vt = mat('dwv', '#a99bc4'), D = -1.3;
    tube([[34.3, 31.5, D], [34.3, -3, D]], 0.19, dw, 'dwv', 'Main building drain under the slab (route estimated)', 'drain');
    tube([[34.3, -3, D], [34.3, -30, D - 1]], 0.19, dw, 'dwv', 'Sewer lateral to the street (owner maintained; route estimated)', 'drain');
    tube([[34.3, -3, D], [34.3, -3, 0.3]], 0.19, dw, 'dwv', 'Cleanout (location estimated)', 'drain');
    tube([[57, 49.5, D], [57, 27.3, D], [34.3, 27.3, D]], 0.15, dw, 'dwv', 'North branch: primary baths and Bath 3 (estimated)', 'drain');
    tube([[18.4, 43.7, D], [18.4, 31.5, D], [34.3, 31.5, D]], 0.15, dw, 'dwv', 'South branch: Bath 4, laundry, kitchen (estimated)', 'drain');
    [[24.7, 27.5, 1.4, 24.7, 31.5], [18.4, 22.8, 3, 18.4, 31.5], [18.7, 27.6, 1.4, 18.4, 31.5], [40.3, 28.3, 1.4, 40.3, 27.3], [43.5, 28.3, 0, 43.5, 27.3], [45.9, 27, 0, 45.9, 27.3], [18.4, 36.9, 1.4, 18.4, 36.9], [18.5, 39.8, 0, 18.4, 39.8], [18.2, 43.7, 0, 18.4, 43.7],
      [58, 32.3, 1.4, 57, 32.3], [56.6, 27, 0, 57, 27.3], [52, 50, 1.4, 57, 49.5], [57.2, 49.2, 0, 57, 49.2], [54.6, 50, 0, 57, 49.5]].forEach(q => tube([[q[0], q[1], q[2]], [q[0], q[1], D], [q[3], q[1], D], [q[3], q[4], D]], 0.09, dw, 'dwv', 'Fixture drain (estimated)', 'drain'));
    [[19.3, 41, 'Bath 4'], [19.6, 25, 'Laundry'], [20.2, 27.5, 'Kitchen'], [44.2, 29.15, 'Bath 3'], [58.9, 29.8, 'Primary tub bath'], [55.5, 50.85, 'Primary shower bath']].forEach(v => tube([[v[0], v[1], D], [v[0], v[1], roofH(v[0], v[1]) + 1]], 0.07, vt, 'dwv', 'Vent stack through the roof: ' + v[2] + ' (estimated)', 'drain'));
    const sv = mat('service', '#e0a019'), br = mat('wire', '#f0cf3a'), Pn = [7.7, 16.95];
    tube([[-6, -26, -2], [-2, -26, -2], [-2, 9.7, -2], [-1.05, 9.7, -2], [-1.05, 9.7, 4]], 0.08, sv, 'service', 'Underground service lateral to the meter (route estimated)', 'elec');
    tube([[-0.8, 9.7, 5.4], [0.4, 9.7, 5.4], [0.4, 9.7, 9.5], [7.7, 9.7, 9.5], [7.7, 16.95, 9.5], [7.7, 16.95, 6.3]], 0.08, sv, 'service', 'Service feeder from the meter to the panel (route estimated)', 'elec');
    [['Range, 240 V', 20.3, 22.6, 0.6], ['Air handler and heat strips', 11.7, 16.6, 6.6], ['Water heater', 18.5, 20.6, 5], ['Dryer, 240 V', 19.5, 27.6, 3], ['A/C condenser', 3.5, 46.6, 3], ['Pool equipment', 9.5, 46.6, 3], ['Kitchen counter outlets (GFCI)', 24.5, 28.9, 3.9], ['Refrigerator', 20.3, 16.8, 1.2],
      ['Dining and living outlets', 48, 0.2, 1.2], ['Bedroom 2', 48, 23.7, 1.2], ['Primary bedroom', 45, 46.1, 1.2], ['Primary baths (GFCI)', 58.8, 31, 3.6], ['Bedroom 3', 6, 32.1, 1.2], ['Bedroom 4', 6, 46.1, 1.2], ['Bath 3 (GFCI)', 39.6, 29, 3.6], ['Bath 4 (GFCI)', 19.2, 36, 3.6],
      ['Family room fan and lights', 28.5, 38, 12.2], ['Lanai fans', 32, 51.5, 9], ['Garage opener', 10, 7.6, 8.7]].forEach((c, i) => { const o = 10 + i * 0.04, px = Pn[0] + (i % 5) * 0.15 - 0.3; tube([[px, Pn[1], 6.3], [px, Pn[1], o], [px, c[2], o], [c[1], c[2], o], [c[1], c[2], c[3]]], 0.028, br, 'wire', 'Branch circuit: ' + c[0] + ' (representative route)', 'elec'); });
    const dm = mat('duct', '#b9bec2'), fxm = mat('duct', '#d9dde0'), rt = mat('duct', '#8fa3b5');
    box(10.9, 12.5, 15.2, 16.8, 6.6, 11.2, dm, 'duct', 'Supply plenum rising into the attic', 'hvac');
    box(11, 12.6, 15.2, 29.3, 11.2, 12.2, dm, 'duct', 'Supply trunk (ductboard, route estimated)', 'hvac');
    box(11, 57, 27.9, 29.3, 11.2, 12.2, dm, 'duct', 'Supply trunk (ductboard, route estimated)', 'hvac');
    box(34, 35.4, 8, 28, 11.2, 12.2, dm, 'duct', 'Front supply trunk (route estimated)', 'hvac');
    [['Dining', 26, 12, 10.3, 0], ['Living', 48, 12, 10.3, 0], ['Kitchen', 22.5, 23, 9, 1], ['Family room, south wall', 20.6, 38, 10.6, 1, 13], ['Family room', 34, 43, 12.2, 1, 13], ['Primary bedroom', 45, 39, 9.5, 1], ['Primary bedroom', 41, 44.5, 9.5, 1], ['Bedroom 2', 48, 19, 8, 1],
      ['Bath 3', 43, 27, 8, 1], ['Primary tub bath', 56, 28, 8, 1], ['Walk-in closet', 56, 40, 8, 1], ['Primary shower bath', 54, 48.5, 8, 1], ['Laundry', 16, 25, 8, 1], ['Bedroom 3', 6, 27, 8, 1], ['Bedroom 4', 6, 41, 8, 1], ['Bath 4', 16, 42, 8, 1]].forEach(r => {
      const rh = r[5] || 11.7, st0 = r[4] ? [Math.max(11.8, Math.min(56.5, r[1])), 28.6, 11.7] : [34.7, Math.max(8.5, Math.min(27.5, r[2])), 11.7];
      tube([st0, [st0[0], st0[1], rh], [r[1], r[2], rh], [r[1], r[2], r[3] + 0.1]], 0.32, fxm, 'duct', 'Flex branch to ' + r[0] + ' register (route estimated)', 'hvac');
      box(r[1] - 0.5, r[1] + 0.5, r[2] - 0.3, r[2] + 0.3, r[3] - 0.04, r[3] + 0.06, mat('duct', '#ffffff'), 'duct', r[0] + ' supply register', 'hvac'); });
    box(15.6, 17.6, 29.9, 31.9, 7.92, 8.02, mat('duct', '#ffffff'), 'duct', 'Return air grille, south wing hall ceiling (seen in video)', 'hvac');
    tube([[16.6, 30.9, 8.1], [16.6, 30.9, 10.4], [9.6, 30.9, 10.4], [9.6, 16, 10.4], [9.6, 16, 0.8], [10.4, 16, 0.8]], 0.6, rt, 'duct', 'Return duct to the air handler platform (route estimated)', 'hvac');
    tube([[3.5, 49.2, 1.5], [3.5, 46.7, 1.5], [3.5, 46.7, 9.6], [3.5, 16, 9.6], [10.6, 16, 9.6], [10.6, 16, 6.4]], 0.07, mat('cond', '#b87333'), 'cond', 'Refrigerant line set from the condenser to the air handler (route estimated)', 'hvac');
    tube([[10.7, 15.2, 2], [10.7, 15.2, 0.6], [0.3, 15.2, 0.6], [-1, 15.2, 0.6]], 0.04, mat('ah', '#f4f4f4'), 'ah', 'Condensate drain to the outside (route estimated)', 'hvac');
    const cm = mat('block', '#8d8d86'), ft = mat('slab', '#77776f');
    env.forEach((p, i) => { const q = env[(i + 1) % env.length]; const hz = Math.abs(p[1] - q[1]) < 1e-6;
      if (hz) { const a = Math.min(p[0], q[0]), b = Math.max(p[0], q[0]), s = inside((a + b) / 2, p[1] - 0.3) ? 1 : -1; box(a - 0.4, b + 0.4, p[1], p[1] + s * 0.8, 8.3, 9.02, cm, 'block', 'Reinforced tie beam on top of the block wall (estimated)', 'struct'); box(a - 0.6, b + 0.6, p[1] - s * 0.3, p[1] + s * 1.1, -1.5, -0.34, ft, 'slab', 'Thickened slab edge / footing (estimated)', 'struct'); }
      else { const a = Math.min(p[1], q[1]), b = Math.max(p[1], q[1]), s = inside(p[0] - 0.3, (a + b) / 2) ? 1 : -1; box(p[0], p[0] + s * 0.8, a - 0.4, b + 0.4, 8.3, 9.02, cm, 'block', 'Reinforced tie beam on top of the block wall (estimated)', 'struct'); box(p[0] - s * 0.3, p[0] + s * 1.1, a - 0.6, b + 0.6, -1.5, -0.34, ft, 'slab', 'Thickened slab edge / footing (estimated)', 'struct'); } });
    const lp = [];
    for (let X = 0.5; X <= 57.5; X += 2) { lp.push(X, 9.05, 1.5, X, 9.05, -57.5); let prev = null; for (let Y = -1.5; Y <= 57.5; Y += 1) { const h = hip(X, Y, -1.5, 58, -1.5, 57.5, 9) - 0.15; if (prev) lp.push(X, prev[1], -prev[0], X, h, -Y); prev = [Y, h]; } [14, 27.5, 41].forEach(Y => lp.push(X, 9.05, -Y, X, hip(X, Y, -1.5, 58, -1.5, 57.5, 9) - 0.15, -Y)); }
    const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(lp, 3));
    const ln = new T.LineSegments(lg, new T.LineBasicMaterial({ color: 0xa8733a })); ln.userData = { c: 'truss', l: 'Roof trusses at 24 in. (schematic layout)' }; G.struct.add(ln);
    const pp = mat('poolpipe', '#1f9d8f'), gas = mat('propane', '#e6c229');
    tube([[20.5, 60.5, -1], [12.6, 60.5, -1], [12.6, 49.4, -1], [10, 49.4, -1], [10, 49.4, 0.5]], 0.1, pp, 'poolpipe', 'Skimmer suction to the pump (estimated)', 'poolp');
    tube([[29.5, 65.5, -4.5], [29.5, 72.5, -4.5], [29.5, 72.5, -1.2], [11.6, 72.5, -1.2], [11.6, 50.3, -1.2], [10.4, 50.3, -1.2], [10.4, 50.3, 0.5]], 0.1, pp, 'poolpipe', 'Main drain suction (estimated)', 'poolp');
    tube([[2.3, 53, 1], [2.3, 53, -1], [2.3, 58.5, -1], [15, 58.5, -1], [15, 72, -1], [40, 72, -1]], 0.1, pp, 'poolpipe', 'Heated return loop to the wall returns (estimated)', 'poolp');
    tube([[15, 58.5, -1], [43.5, 58.5, -1], [43.5, 60.6, -1]], 0.1, pp, 'poolpipe', 'Spa return and jets line (estimated)', 'poolp');
    tube([[8, 50.4, 1], [8, 52, 1], [3.6, 54, 1]], 0.1, pp, 'poolpipe', 'Filter to heater', 'poolp');
    tube([[-3.5, 40, 0.4], [-3.5, 40, -1], [-3.5, 54.3, -1], [1.2, 54.3, -1], [1.2, 54.3, 0.6]], 0.05, gas, 'propane', 'Gas line from the propane tank to the pool heater (route estimated)', 'poolp');
  })();


  // ---------- edge lines (architectural read) ----------
  const edgeMat = new T.LineBasicMaterial({ color: 0x1c2a32, transparent: true, opacity: 0.22, depthWrite: false });
  const walkAmb = new T.AmbientLight(0xffffff, 0); scene.add(walkAmb);
  const edgeLines = ['shell', 'fix'].map(k => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(EDGE[k], 3)); const l = new T.LineSegments(g, edgeMat); l.renderOrder = 2; G[k].add(l); return l; });

  // ---------- ages and status ----------
  function info(id, at) {
    const c = H.C[id]; at = at == null ? st.asOf : at;
    if (!c || c.y == null) return { age: null, txt: 'Date unknown', status: 'unk', rem: null };
    const age = at - c.y;
    if (age < 0) return { age, txt: 'Not yet installed', status: 'pre', rem: null };
    if (!c.life) return { age, txt: Math.floor(age) + ' yr old', status: 'unk', rem: null };
    const lo = c.life[0], hi = c.life[1];
    const status = age > hi ? 'past' : age >= lo ? 'due' : age >= lo * 0.75 ? 'watch' : 'ok';
    return { age, txt: Math.floor(age) + ' yr old', status, rem: [Math.round(lo - age), Math.round(hi - age)] };
  }
  const STAT = { ok: ['Within expected life', '#3d8f6a'], watch: ['Nearing replacement age', '#b98a12'], due: ['In its replacement window', '#cf6a1c'], past: ['Past typical life', '#bf3b30'], unk: ['Age unknown', '#7d8a92'], pre: ['Not yet installed', '#7d8a92'] };
  function swapFor(slot) { const id = st.swaps[slot]; if (!id || id === 'asis') return null; const kind = slot.split(':')[0]; return (H.swaps[kind] || []).find(o => o.id === id) || null; }

  function refreshMaterials() {
    const fut = st.asOf >= NOW - 0.01, ghost = st.walls === 'ghost', cut = st.walls === 'cut' && st.view !== 'walk';
    mats.forEach(e => {
      let col = e.base; const c = H.C[e.comp];
      if (c && c.prev && st.asOf < c.prev.until) col = c.prev.color;
      const sw = e.slot && fut ? swapFor(e.slot) : null; if (sw) col = sw.color;
      if (st.heat && c) col = STAT[info(e.comp).status][1];
      e.m.color.set(col); const tx = st.heat ? null : (sw && sw.tex) || e.tex, mp = tx ? TEX[tx] : null; if (e.m.map !== mp) e.m.map = mp;
      const g = ghost && e.shell, op = g ? Math.min(e.op, 0.09) : e.op;
      e.m.transparent = op < 1; e.m.opacity = op; e.m.depthWrite = op >= 1;
      e.m.clippingPlanes = cut && e.shell ? [CUT] : null; e.m.needsUpdate = true;
    });
    edgeMat.clippingPlanes = cut ? [CUT] : null; edgeMat.opacity = ghost ? 0.13 : 0.22; edgeMat.needsUpdate = true;
    sun.castShadow = !ghost; renderer.shadowMap.needsUpdate = true; touch();
  }
  function refreshLayers() {
    const walk = st.view === 'walk';
    G.roof.visible = walk || st.walls === 'solid' || st.walls === 'ghost';
    G.ceil.visible = walk; edgeLines.forEach(l => { l.visible = !walk; });
    walkAmb.intensity = walk ? 0.16 : 0;
    Object.keys(st.sys).forEach(k => { G[k].visible = st.sys[k]; });
    renderer.shadowMap.needsUpdate = true; touch(); emit('change');
  }

  // ---------- events ----------
  const subs = {};
  function on(ev, fn) { (subs[ev] = subs[ev] || []).push(fn); }
  function emit(ev, a) { (subs[ev] || []).forEach(f => { try { f(a); } catch (e) { console.error(e); } }); }

  // ---------- camera: goal + damped current ----------
  const SX = H.scale[0], SY = H.scale[1];
  const W = (X, Y, h) => new T.Vector3(X * SX, h, -Y * SY);
  const HOME = { t: W(29, 2, 30), r: 122, th: 0.55, ph: 1.0 };
  const cur = { t: HOME.t.clone(), r: 150, th: 1.2, ph: 0.9 }, goal = { t: HOME.t.clone(), r: HOME.r, th: HOME.th, ph: HOME.ph };
  const wcur = { p: W(35.8, 7, 5.4), yaw: 0, pitch: 0 }, wgoal = { p: W(35.8, 7, 5.4), yaw: 0, pitch: 0 };
  function clampGoal() {
    goal.ph = Math.max(0.02, Math.min(1.48, goal.ph)); goal.r = Math.max(9, Math.min(240, goal.r));
    goal.t.x = Math.max(-20, Math.min(80, goal.t.x)); goal.t.z = Math.max(-100, Math.min(40, goal.t.z)); goal.t.y = Math.max(0, Math.min(16, goal.t.y));
    wgoal.p.x = Math.max(-8, Math.min(66, wgoal.p.x)); wgoal.p.z = Math.max(-84, Math.min(28, wgoal.p.z)); wgoal.pitch = Math.max(-1.2, Math.min(1.2, wgoal.pitch));
  }
  function snapCam() { cur.t.copy(goal.t); cur.r = goal.r; cur.th = goal.th; cur.ph = goal.ph; wcur.p.copy(wgoal.p); wcur.yaw = wgoal.yaw; wcur.pitch = wgoal.pitch; touch(); }
  function moveTo(o, instant) {
    if (o.t) goal.t.copy(o.t); if (o.r != null) goal.r = o.r; if (o.ph != null) goal.ph = o.ph;
    if (o.th != null) { let d = (o.th - cur.th) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; goal.th = cur.th + d; }
    clampGoal(); if (instant || RM()) snapCam(); touch();
  }
  function stepCam(dt) {
    const k = 1 - Math.exp(-dt / 0.16); let moving = false;
    const ap = (o, g, key) => { const d = g[key] - o[key]; if (Math.abs(d) > 1e-4) { o[key] += d * k; moving = true; } else o[key] = g[key]; };
    if (st.view === 'walk') {
      if (wcur.p.distanceTo(wgoal.p) > 0.01) { wcur.p.lerp(wgoal.p, k); moving = true; } ap(wcur, wgoal, 'yaw'); ap(wcur, wgoal, 'pitch');
      cam.position.copy(wcur.p); cam.rotation.order = 'YXZ'; cam.rotation.set(wcur.pitch, wcur.yaw, 0);
    } else {
      if (cur.t.distanceTo(goal.t) > 0.01) { cur.t.lerp(goal.t, k); moving = true; } ap(cur, goal, 'r'); ap(cur, goal, 'th'); ap(cur, goal, 'ph');
      const s = Math.sin(cur.ph); cam.position.set(cur.r * s * Math.sin(cur.th), cur.r * Math.cos(cur.ph), cur.r * s * Math.cos(cur.th)).add(cur.t); cam.up.set(0, 1, 0); cam.lookAt(cur.t);
    }
    return moving;
  }
  function boxOf(objs) { const b = new T.Box3(); objs.forEach(o => b.expandByObject(o)); return b; }
  function fit(objs, o) {
    if (!objs.length) return; const b = boxOf(objs), c = b.getCenter(new T.Vector3()), rad = b.getSize(new T.Vector3()).length() / 2;
    if (st.view === 'walk') { setView('3d'); }
    moveTo(Object.assign({ t: c, r: Math.max(16, Math.min(150, rad * 2.9 + 10)) }, st.view === 'plan' ? {} : { ph: Math.min(goal.ph, 1.15) }, o || {}));
  }

  // ---------- views, walls, systems ----------
  function setView(v) {
    if (v === st.view) return; const prev = st.view; st.view = v;
    if (v === 'plan') { if (st.walls === 'solid') st.walls = 'open'; moveTo({ t: W(30, 0, 30), r: 135, th: 0, ph: 0.02 }); }
    if (v === '3d') { if (prev === 'plan' || prev === 'walk') moveTo({ t: HOME.t, r: 105, th: HOME.th, ph: 0.95 }); }
    if (v === 'walk') { if (st.walls === 'cut') st.walls = 'solid'; cam.fov = 68; } else cam.fov = 42;
    cam.updateProjectionMatrix(); refreshLayers(); refreshMaterials();
  }
  function setWalls(w) { st.walls = w; refreshLayers(); refreshMaterials(); }
  function setSys(k, on) { st.sys[k] = on; refreshLayers(); }
  function solo(keys) { Object.keys(st.sys).forEach(k => { st.sys[k] = keys.indexOf(k) > -1; }); if (keys.length && st.view !== 'walk') st.walls = 'ghost'; refreshLayers(); refreshMaterials(); }
  const VIEWS = {
    home: () => { if (st.view !== '3d') setView('3d'); st.walls = 'solid'; solo([]); moveTo(HOME); },
    front: () => { VIEWS.home(); moveTo({ t: W(30, 4, 22), r: 100, th: 0.25, ph: 1.22 }); },
    rear: () => { VIEWS.home(); moveTo({ t: W(28, 3, 52), r: 95, th: 3.5, ph: 1.12 }); },
    roof: () => { VIEWS.home(); moveTo({ t: W(30, 10, 28), r: 110, th: 2.6, ph: 0.62 }); },
    doll: () => { if (st.view !== '3d') setView('3d'); solo([]); st.walls = 'open'; refreshLayers(); refreshMaterials(); moveTo({ t: W(30, 2, 26), r: 98, th: 0.5, ph: 0.62 }); },
    chimney: () => { if (st.view !== '3d') setView('3d'); solo(['fire']); moveTo({ t: W(37.35, 10, 39.2), r: 34, th: 4.25, ph: 1.22 }); },
    hvac: () => { if (st.view !== '3d') setView('3d'); solo(['hvac']); moveTo({ t: W(26, 6, 28), r: 105, th: 0.75, ph: 0.8 }); },
    plumb: () => { if (st.view !== '3d') setView('3d'); solo(['plumb', 'drain']); moveTo({ t: W(30, 4, 26), r: 105, th: 0.75, ph: 0.8 }); },
    elec: () => { if (st.view !== '3d') setView('3d'); solo(['elec']); moveTo({ t: W(22, 5, 22), r: 100, th: 0.9, ph: 0.8 }); },
    struct: () => { if (st.view !== '3d') setView('3d'); solo(['struct']); moveTo({ t: W(30, 6, 28), r: 112, th: 0.7, ph: 0.85 }); }
  };

  // ---------- input ----------
  const ptr = new Map(); let moved = 0, pinch = 0, lastTap = 0;
  const ray = new T.Raycaster(), ndc = new T.Vector2();
  function setRay(e) { const r = cv.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(ndc, cam); }
  function groundHit(e, y) { setRay(e); const p = new T.Vector3(); return ray.ray.intersectPlane(new T.Plane(new T.Vector3(0, 1, 0), -(y || 0)), p) ? p : null; }
  function pan(dx, dy) { const k = goal.r * 0.0014, right = new T.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), fw = new T.Vector3(-Math.sin(cur.th), 0, -Math.cos(cur.th)); goal.t.addScaledVector(right, -dx * k).addScaledVector(fw, dy * k * (st.view === 'plan' ? 1 : 1.3)); }
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY, e.button, e.shiftKey]); moved = 0; hideTip(); });
  cv.addEventListener('pointermove', e => {
    const p = ptr.get(e.pointerId); if (!p) { hover(e); return; }
    const dx = e.clientX - p[0], dy = e.clientY - p[1]; moved += Math.abs(dx) + Math.abs(dy); p[0] = e.clientX; p[1] = e.clientY;
    if (ptr.size === 2) { const a = [...ptr.values()], d = Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]); if (pinch && st.view !== 'walk') goal.r *= pinch / d; pinch = d; if (st.view !== 'walk') pan(dx / 2, dy / 2); clampGoal(); touch(); return; }
    if (st.view === 'walk') { wgoal.yaw += dx * 0.0045; wgoal.pitch += dy * 0.0045; }
    else if (p[2] === 2 || p[3] || st.view === 'plan') pan(dx, dy);
    else { goal.th -= dx * 0.0058; goal.ph -= dy * 0.0058; }
    clampGoal(); touch();
  });
  const endPtr = e => { const p = ptr.get(e.pointerId); ptr.delete(e.pointerId); pinch = 0; if (p && moved < 6 && e.type === 'pointerup' && p[2] === 0) { const now = performance.now(); if (now - lastTap < 320) dbl(e); else click(e); lastTap = now; } };
  cv.addEventListener('pointerup', endPtr); cv.addEventListener('pointercancel', endPtr);
  cv.addEventListener('pointerleave', hideTip);
  cv.addEventListener('contextmenu', e => e.preventDefault());
  cv.addEventListener('wheel', e => {
    e.preventDefault();
    if (st.view === 'walk') { const f = new T.Vector3(-Math.sin(wgoal.yaw), 0, -Math.cos(wgoal.yaw)); wgoal.p.addScaledVector(f, -e.deltaY * 0.012); }
    else { const f = Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.0022), g = groundHit(e, goal.t.y); if (f < 1 && g && g.distanceTo(goal.t) < goal.r * 1.5) goal.t.lerp(g, 1 - f); goal.r *= f; }
    clampGoal(); touch();
  }, { passive: false });
  const keys = {};
  addEventListener('keydown', e => { if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || e.metaKey || e.ctrlKey) return; const k = e.key.toLowerCase(); keys[k] = 1; touch();
    if (k === 'h') VIEWS.home(); else if (k === '1') setView('3d'); else if (k === '2') setView('plan'); else if (k === '3') setView('walk'); else if (k === 'f' && st.sel) fit(st.sel.meshes); else if (k === 'escape') select(null); else return; emit('change'); });
  addEventListener('keyup', e => { keys[e.key.toLowerCase()] = 0; });
  function stepKeys(dt) {
    let any = false; const K = k => keys[k];
    if (st.view === 'walk') { const sp = 10 * dt, f = new T.Vector3(-Math.sin(wgoal.yaw), 0, -Math.cos(wgoal.yaw)), r = new T.Vector3(Math.cos(wgoal.yaw), 0, -Math.sin(wgoal.yaw));
      if (K('w') || K('arrowup')) { wgoal.p.addScaledVector(f, sp); any = true; } if (K('s') || K('arrowdown')) { wgoal.p.addScaledVector(f, -sp); any = true; }
      if (K('a')) { wgoal.p.addScaledVector(r, -sp); any = true; } if (K('d')) { wgoal.p.addScaledVector(r, sp); any = true; }
      if (K('arrowleft')) { wgoal.yaw += 1.7 * dt; any = true; } if (K('arrowright')) { wgoal.yaw -= 1.7 * dt; any = true; } }
    else { if (K('arrowleft')) { goal.th -= 1.4 * dt; any = true; } if (K('arrowright')) { goal.th += 1.4 * dt; any = true; } if (K('arrowup')) { goal.ph -= 0.9 * dt; any = true; } if (K('arrowdown')) { goal.ph += 0.9 * dt; any = true; }
      if (K('+') || K('=')) { goal.r *= 1 - 0.9 * dt; any = true; } if (K('-')) { goal.r *= 1 + 0.9 * dt; any = true; } }
    if (any) clampGoal(); return any;
  }
  function walkCmd(c) { if (c === 'fwd') { const f = new T.Vector3(-Math.sin(wgoal.yaw), 0, -Math.cos(wgoal.yaw)); wgoal.p.addScaledVector(f, 6); } else if (c === 'back') { const f = new T.Vector3(-Math.sin(wgoal.yaw), 0, -Math.cos(wgoal.yaw)); wgoal.p.addScaledVector(f, -6); } else if (c === 'left') wgoal.yaw += Math.PI / 4; else if (c === 'right') wgoal.yaw -= Math.PI / 4; else if (c === 'turn') wgoal.yaw += Math.PI; clampGoal(); if (RM()) snapCam(); touch(); }
  function walkPose(X, Y, yaw, pitch) { if (st.view !== 'walk') setView('walk'); wgoal.p.copy(W(X, Y, 5.4)); wgoal.yaw = yaw; wgoal.pitch = pitch || 0; snapCam(); }
  function roomAt(X, Y) { const r = H.rooms.find(q => X >= q[2] && X <= q[3] && Y >= q[4] && Y <= q[5]); return r ? r[0] : null; }
  function walkTo(X, Y) { wgoal.p.copy(W(X, Y, 5.4)); clampGoal(); if (RM()) snapCam(); touch(); }

  // ---------- picking, hover, selection ----------
  function visible(o) { let p = o; while (p) { if (!p.visible) return false; p = p.parent; } return true; }
  function isShell(o) { const m = mats.find(q => q.m === o.material); return !m || m.shell; }
  function hitAt(e) {
    setRay(e); const cut = st.walls === 'cut' && st.view !== 'walk';
    const hits = ray.intersectObjects(picks.filter(o => !o.userData.nopick && visible(o)), false).filter(h => !(cut && isShell(h.object) && h.point.y > 4.2));
    if (!hits.length) return null;
    if (st.walls === 'ghost') { const s = hits.find(h => !isShell(h.object)); if (s) return s; }
    return hits[0];
  }
  const tip = $('tip'); let hov = null, hovT = 0;
  function hideTip() { tip.hidden = true; if (hov) { hov = null; setHL(hoverGrp, []); } }
  function hover(e) {
    const now = performance.now(); if (now - hovT < 70 || e.pointerType === 'touch') return; hovT = now;
    const h = hitAt(e), o = h && h.object;
    if (!o) { hideTip(); cv.style.cursor = st.view === 'walk' ? 'crosshair' : 'grab'; return; }
    cv.style.cursor = 'pointer';
    if (o !== hov) { hov = o; setHL(hoverGrp, sameThing(o).slice(0, 80)); }
    const r = wrap.getBoundingClientRect(), c = H.C[o.userData.c];
    tip.textContent = (o.userData.l || (c && c.n) || '').split(':')[0]; tip.hidden = false;
    tip.style.transform = 'translate(' + Math.min(r.width - 220, e.clientX - r.left + 14) + 'px,' + (e.clientY - r.top + 16) + 'px)';
  }
  const hlMat = new T.MeshBasicMaterial({ color: 0xff5a1f, transparent: true, opacity: 0.55, depthTest: false, depthWrite: false });
  const hvMat = new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.28, depthTest: false, depthWrite: false });
  const selGrp = new T.Group(), hoverGrp = new T.Group(); selGrp.renderOrder = 10; scene.add(selGrp); scene.add(hoverGrp);
  function setHL(grp, meshes) {
    while (grp.children.length) grp.remove(grp.children[0]);
    meshes.forEach(o => { if (!o.isMesh) return; const m = new T.Mesh(o.geometry, grp === selGrp ? hlMat : hvMat); o.updateWorldMatrix(true, false); m.matrixAutoUpdate = false; m.matrix.copy(o.matrixWorld); m.renderOrder = 10; grp.add(m); });
    touch();
  }
  function sameThing(o) { const u = o.userData; if (u.room && u.slot) return [o]; return picks.filter(p => p.userData.c === u.c && p.userData.l === u.l); }
  function meshesOf(comp) { return picks.filter(p => p.userData.c === comp && !p.userData.nopick); }
  function select(o, opts) {
    if (!o) { st.sel = null; setHL(selGrp, []); emit('select', null); return; }
    const meshes = o.meshes || sameThing(o), u = o.userData || {};
    st.sel = { comp: o.comp || u.c, label: o.label || u.l, room: u.room || null, slot: u.slot || null, area: u.area || null, meshes };
    setHL(selGrp, meshes.slice(0, 400)); emit('select', st.sel); if (opts && opts.fit) fit(meshes);
  }
  function selectComp(id, doFit) {
    const all = meshesOf(id); const vis = all.filter(m => m.userData.g !== 'ceil');
    select({ comp: id, label: H.C[id] ? H.C[id].n : id, meshes: vis.length ? vis : all, userData: {} }); if (doFit !== false && vis.length) fit(vis);
  }
  function click(e) {
    const h = hitAt(e);
    if (st.view === 'walk') { if (h && h.object.userData.room && Math.abs(h.point.y) < 0.5) { wgoal.p.set(h.point.x, 5.4, h.point.z); if (RM()) snapCam(); touch(); return; } if (!h) return; }
    if (!h) { select(null); return; } select(h.object);
  }
  function dbl(e) { const h = hitAt(e); if (!h) { VIEWS.home(); emit('change'); return; } if (st.view === 'walk') return; select(h.object); fit(sameThing(h.object)); }

  // ---------- HTML overlays: room labels and pins ----------
  const labEl = $('labels'), pinEl = $('pins'); let pins = [], pinCb = null;
  roomLabels.forEach(r => { const b = document.createElement('button'); b.className = 'rl'; b.type = 'button'; b.innerHTML = '<b></b><i></i>'; b.firstChild.textContent = r.name; b.lastChild.textContent = (r.w * SX).toFixed(0) + ' × ' + (r.d * SY).toFixed(0) + ' ft'; b.addEventListener('click', () => focusRoom(r.id)); labEl.appendChild(b); r.el = b; r.p = W(r.X, 0.6, r.Y); });
  function focusRoom(id) { const m = picks.find(p => p.userData.room === id && p.userData.slot !== undefined && p.userData.g === 'shell'); if (!m) return; if (st.walls === 'solid' && st.view !== 'walk') setWalls('open'); select(m); fit([m], { r: Math.max(30, Math.sqrt(m.userData.area || 100) * 3.2) }); emit('change'); }
  function setPins(list, cb) {
    pins = list; pinCb = cb; pinEl.innerHTML = '';
    const used = {};
    list.forEach(p => { const k = p.at.map(v => Math.round(v / 3)).join(','); used[k] = (used[k] || 0) + 1; p.p = W(p.at[0], p.at[2] + (used[k] - 1) * 3.2, p.at[1]);
      const b = document.createElement('button'); b.type = 'button'; b.className = 'pin ' + p.cls; b.textContent = p.label; b.title = p.title; b.setAttribute('aria-label', p.title); b.addEventListener('click', () => pinCb && pinCb(p.id)); pinEl.appendChild(b); p.el = b; });
    touch();
  }
  function anchorOf(comp) { const m = meshesOf(comp).filter(o => o.userData.g !== 'ceil'); if (!m.length) return null; const b = boxOf(m.slice(0, 60)), c = b.getCenter(new T.Vector3()); return [c.x / SX, -c.z / SY, Math.min(b.max.y + 1.2, c.y + 4)]; }
  const v3 = new T.Vector3();
  function project(p, el, show) {
    if (!show) { el.style.display = 'none'; return; }
    v3.copy(p).project(cam); if (v3.z > 1 || Math.abs(v3.x) > 1.05 || Math.abs(v3.y) > 1.05) { el.style.display = 'none'; return; }
    el.style.display = ''; el.style.transform = 'translate(-50%,-50%) translate(' + ((v3.x + 1) / 2 * vw).toFixed(1) + 'px,' + ((1 - v3.y) / 2 * vh).toFixed(1) + 'px)';
  }
  let vw = 1, vh = 1;
  function overlays() {
    const showL = st.view !== 'walk' && (st.walls !== 'solid') && (st.view === 'plan' || cur.ph < 1.25), far = cur.r > 125;
    roomLabels.forEach(r => project(r.p, r.el, showL && !(far && r.area < 90) && !(cur.r > 62 && r.area < 48)));
    labEl.classList.toggle('dim', st.walls === 'ghost');
    pins.forEach(p => project(p.p, p.el, st.view !== 'walk' || true));
  }

  // ---------- minimap (walk mode) ----------
  const mm = $('minimap'), mctx = mm.getContext('2d');
  function drawMini() {
    if (st.view !== 'walk') return; const s = 2.05, ox = 12, oy = 6, wpx = mm.width, hpx = mm.height; mctx.clearRect(0, 0, wpx, hpx);
    const cs = getComputedStyle(document.documentElement), ink = cs.getPropertyValue('--ink').trim() || '#17242c', acc = cs.getPropertyValue('--accent').trim() || '#d9541e';
    const px = X => ox + X * s, py = Y => hpx - oy - (Y + 3) * s;
    mctx.fillStyle = 'rgba(128,140,146,.18)'; mctx.strokeStyle = ink; mctx.lineWidth = 0.8;
    H.rooms.forEach(r => { const x = px(r[2] * SX), y = py(r[5] * SY), w = (r[3] - r[2]) * SX * s, h = (r[5] - r[4]) * SY * s; mctx.fillRect(x, y, w, h); mctx.strokeRect(x, y, w, h); });
    const X = wcur.p.x, Y = -wcur.p.z, cx = px(X), cy = py(Y), a = wcur.yaw;
    mctx.fillStyle = acc; mctx.globalAlpha = 0.3; mctx.beginPath(); mctx.moveTo(cx, cy); for (let i = -1; i <= 1; i += 0.5) { const an = a + i * 0.55; mctx.lineTo(cx - Math.sin(an) * 26, cy - Math.cos(an) * 26 * 1); } mctx.closePath(); mctx.fill();
    mctx.globalAlpha = 1; mctx.beginPath(); mctx.arc(cx, cy, 4, 0, 7); mctx.fill();
  }
  mm.addEventListener('click', e => { const r = mm.getBoundingClientRect(), s = 2.05 * r.width / mm.width, X = (e.clientX - r.left - 12 * r.width / mm.width) / s, Y = (r.height - 6 * r.height / mm.height - (e.clientY - r.top)) / s - 3; wgoal.p.set(X, 5.4, -Y); clampGoal(); if (RM()) snapCam(); touch(); });

  // ---------- loop (render on demand) ----------
  function resize() { const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return; vw = w; vh = h; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); touch(); }
  addEventListener('resize', resize); if (window.ResizeObserver) new ResizeObserver(resize).observe(wrap);
  let last = performance.now(), lastRoom = undefined;
  function frame(t) {
    const dt = Math.min(0.05, (t - last) / 1000); last = t;
    const k = stepKeys(dt), m = stepCam(dt);
    if (dirty || k || m) { dirty = false; renderer.render(scene, cam); overlays(); drawMini(); if (st.view === 'walk') { const rm = roomAt(wcur.p.x, -wcur.p.z); if (rm !== lastRoom) { lastRoom = rm; emit('room', rm); } } }
    requestAnimationFrame(frame);
  }
  function setAsOf(v) { st.asOf = v; refreshMaterials(); }
  function setSwaps(s) { st.swaps = s || {}; refreshMaterials(); }
  function setHeat(b) { st.heat = b; refreshMaterials(); emit('change'); }

  refreshLayers(); refreshMaterials(); resize(); requestAnimationFrame(frame);
  window.TW = { st, H, Q, NOW, STAT, info, swapFor, on, setView, setWalls, setSys, solo, VIEWS, moveTo, fit, select, selectComp, focusRoom, meshesOf, anchorOf, setPins, setAsOf, setSwaps, setHeat, walkCmd, walkTo, walkPose, roomAt, W, touch, ym, ymStr, ymNice, sceneBg,
    focusPoint: (at, r) => { if (st.view === 'walk') setView('3d'); moveTo({ t: W(at[0], at[2], at[1]), r: r || 30, ph: 1.0 }); } };
})();
