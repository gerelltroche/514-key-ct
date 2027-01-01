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
  const LOW = (() => { try { return matchMedia('(pointer: coarse)').matches; } catch (e) { return false; } })();
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, LOW ? 1.5 : 2));
  renderer.outputEncoding = T.sRGBEncoding; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.78;
  const lin = c => new T.Color(c).convertSRGBToLinear();
  const scene = new T.Scene();
  const cam = new T.PerspectiveCamera(42, 1, 0.6, 2400);
  const hemi = new T.HemisphereLight(lin(0xcfdcf5), lin(0x9a9384), 0.5); scene.add(hemi);
  const sun = new T.DirectionalLight(lin(0xfff1dc), 2.1); sun.position.set(-30, 95, 70); sun.target.position.set(30, 0, -28); scene.add(sun); scene.add(sun.target);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.06;
  { const c = sun.shadow.camera; c.left = -70; c.right = 70; c.top = 75; c.bottom = -75; c.near = 10; c.far = 260; c.updateProjectionMatrix(); }
  function sceneBg() { const c = getComputedStyle(document.documentElement).getPropertyValue('--scene').trim() || '#dfe6e6'; scene.background = new T.Color(c); touch(); }
  sceneBg();
  // sky dome and a small image-based light built from the same gradient
  let dome;
  (function buildSky() {
    const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256);
    [[0, '#4c84cf'], [0.3, '#8bb8e8'], [0.46, '#dbe8f1'], [0.5, '#eef2f2'], [0.53, '#d3d9d6'], [1, '#bcc4c0']].forEach(s => gr.addColorStop(s[0], s[1]));
    g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
    const tx = new T.CanvasTexture(c); tx.encoding = T.sRGBEncoding;
    dome = new T.Mesh(new T.SphereGeometry(1500, 24, 16), new T.MeshBasicMaterial({ map: tx, side: T.BackSide, depthWrite: false, toneMapped: false, fog: false }));
    dome.material.userData.lin = 1; dome.renderOrder = -1; scene.add(dome);
    try { const es = new T.Scene(), sm = new T.MeshBasicMaterial({ map: tx, side: T.BackSide }); sm.color.setScalar(1.35);
      es.add(new T.Mesh(new T.SphereGeometry(40, 24, 16), sm));
      const disc = new T.Mesh(new T.SphereGeometry(2.5, 12, 8), new T.MeshBasicMaterial({ color: 0xffffff })); disc.material.color.setScalar(50);
      disc.position.copy(sun.position).sub(sun.target.position).setLength(35); es.add(disc);
      const pm = new T.PMREMGenerator(renderer); scene.environment = pm.fromScene(es, 0.03).texture; pm.dispose(); } catch (e) { console.warn('env', e); }
  })();
  try { window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', sceneBg); } catch (e) {}

  const G = {}; // groups by layer
  const ROOT = new T.Group(); ROOT.scale.set(H.scale[0], 1, H.scale[1]); scene.add(ROOT);
  ['shell','roof','ceil','fix','site','plumb','drain','elec','hvac','fire','struct','poolp'].forEach(k => { G[k] = new T.Group(); ROOT.add(G[k]); });
  const picks = [], EDGE = { shell: [], fix: [] }, roomLabels = [];
  const mats = []; // {m, comp, base, slot, shell, op}
  const matIx = {};
  // ---------- procedural detail textures (grayscale; the material colour supplies the hue) ----------
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gray = v => 'rgb(' + v + ',' + v + ',' + v + ')';
  function mkTex(ux, uy, base, draw) { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = gray(base); g.fillRect(0, 0, 256, 256); draw(g); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / ux, 1 / uy); t.anisotropy = 8; t.encoding = T.sRGBEncoding; return t; }
  const speck = (g, n, lo, hi, s) => { for (let i = 0; i < n; i++) { g.fillStyle = gray(Math.round(lo + rnd() * (hi - lo))); const z = s * (0.5 + rnd()); g.fillRect(rnd() * 256, rnd() * 256, z, z); } };
  const grid = (g, n, v, w) => { g.fillStyle = gray(v); for (let i = 0; i <= n; i++) { g.fillRect(i * 256 / n - w / 2, 0, w, 256); g.fillRect(0, i * 256 / n - w / 2, 256, w); } };
  // ================= procedural PBR textures (paste in place of the old TEX block; keep rnd/gray/mkTex/speck/grid) =================
  // Tileable fractal value noise. Lattice of cx*cy cells wraps, so the w*h field is seamless. Returns Float32Array in 0..1.
  function fbm(w, h, cx, cy, oct, gain, value) {         // value=true: blocky value noise (use for 1-3 px grit); default: smooth gradient noise
    const out = new Float32Array(w * h); let amp = 1; gain = gain || 0.5;
    for (let o = 0; o < oct && cx <= w / 2 && cy <= h / 2; o++, cx *= 2, cy *= 2, amp *= gain) {
      const N = cx * cy, GX = new Float32Array(N), GY = new Float32Array(N);
      for (let i = 0; i < N; i++) { const r = rnd(); if (value) GX[i] = r; else { GX[i] = Math.cos(r * 6.2832); GY[i] = Math.sin(r * 6.2832); } }
      const xa = new Int32Array(w), xb = new Int32Array(w), xf = new Float32Array(w), xs = new Float32Array(w);
      for (let x = 0; x < w; x++) { const u = x * cx / w, i = Math.floor(u), f = u - i; xa[x] = i; xb[x] = (i + 1) % cx; xf[x] = f; xs[x] = f * f * f * (f * (f * 6 - 15) + 10); }
      for (let y = 0, p = 0; y < h; y++) {
        const v = y * cy / h, j = Math.floor(v), fy = v - j, sy = fy * fy * fy * (fy * (fy * 6 - 15) + 10), r0 = j * cx, r1 = ((j + 1) % cy) * cx;
        for (let x = 0; x < w; x++, p++) { const A = r0 + xa[x], B = r0 + xb[x], C = r1 + xa[x], D = r1 + xb[x], fx = xf[x], s = xs[x]; let a, b, c, d;
          if (value) { a = GX[A]; b = GX[B]; c = GX[C]; d = GX[D]; }
          else { a = GX[A] * fx + GY[A] * fy; b = GX[B] * (fx - 1) + GY[B] * fy; c = GX[C] * fx + GY[C] * (fy - 1); d = GX[D] * (fx - 1) + GY[D] * (fy - 1); }
          const t = a + (b - a) * s; out[p] += amp * (t + (c + (d - c) * s - t) * sy); }
      }
    }
    let lo = Infinity, hi = -Infinity; for (let i = 0; i < out.length; i++) { const v = out[i]; if (v < lo) lo = v; if (v > hi) hi = v; }
    const k = 1 / (hi - lo || 1); for (let i = 0; i < out.length; i++) out[i] = (out[i] - lo) * k; return out;
  }
  const sstep = (a, b, x) => { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); };
  const ridge = v => 1 - Math.abs(2 * v - 1);            // 1 on the 0.5 contour of a noise field: veins, caustics, trowel marks
  // Each generator returns { a: albedo 0..1, b: height 0..1 | 'same' | null }  ('same' = reuse the albedo canvas as bumpMap, no extra memory)
  const GEN = {
    // 16 in. glazed ceramic laid square to the walls (measured from the walkthrough: 4.45 tiles across the 6 ft front door unit, 3.65 across the gallery).
    // 4x4 tiles per 5.417 ft (16-1/4 in. module), 128 px per tile, ~1/4 in. gray-taupe grout. One even tone: only a faint cloud that runs across tiles.
    tile(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), P = w / 4, mot = fbm(w, h, 3, 3, 3, 0.5), cl = fbm(w, h, 20, 20, 2, 0.5), fine = fbm(w, h, 128, 128, 1, 0.5, 1), tone = [];
      for (let i = 0; i < 16; i++) tone.push(0.952 + rnd() * 0.012);
      for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p++) {
        const tx = x % P, ty = y % P, k = ((y / P) | 0) * 4 + ((x / P) | 0), d = Math.min(tx, P - 1 - tx, ty, P - 1 - ty), e = sstep(0.2, 1.5, d), pil = sstep(1, 6, d);
        a[p] = (0.55 + 0.07 * fine[p]) * (1 - e) + e * (tone[k] + 0.030 * (mot[p] - 0.5) + 0.022 * (cl[p] - 0.5) + 0.012 * (fine[p] - 0.5) - 0.02 * (1 - pil));
        b[p] = (0.20 + 0.10 * fine[p]) * (1 - e) + e * (0.62 + 0.36 * pil + 0.02 * cl[p]);
      }
      return { a, b };
    },
    // fireplace surround: matte beige stone-look ceramic, 2x2 tiles of 128 px, wide (3/8 in.) light sanded grout, cloudy travertine-like mottling
    ftile(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), P = w / 2, mot = fbm(w, h, 5, 5, 4, 0.6), str = fbm(w, h, 4, 24, 2, 0.5), fine = fbm(w, h, 128, 128, 1, 0.5, 1), tone = [0, 1, 2, 3].map(() => 0.865 + rnd() * 0.03);
      for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p++) {
        const tx = x % P, ty = y % P, k = ((y / P) | 0) * 2 + ((x / P) | 0), d = Math.min(tx, P - 1 - tx, ty, P - 1 - ty), e = sstep(1.2, 2.8, d), pil = sstep(2, 7, d);
        a[p] = (0.93 + 0.05 * fine[p]) * (1 - e) + e * (tone[k] + 0.085 * (mot[p] - 0.5) + 0.035 * (str[p] - 0.5) + 0.03 * (fine[p] - 0.5) - 0.03 * (1 - pil));
        b[p] = (0.25 + 0.10 * fine[p]) * (1 - e) + e * (0.60 + 0.34 * pil + 0.06 * mot[p]);
      }
      return { a, b };
    },
    // cut pile: salt-and-pepper fibre tips plus soft vacuum/footfall shading
    carpet(w, h) {
      const a = new Float32Array(w * h), tip = fbm(w, h, 128, 128, 1, 0.5, 1), tuft = fbm(w, h, 40, 40, 2), lay = fbm(w, h, 3, 3, 3);
      for (let p = 0; p < a.length; p++) a[p] = 0.50 + 0.26 * tip[p] + 0.14 * tuft[p] + 0.14 * lay[p];
      return { a, b: 'same' };
    },
    // orange-peel wall: colour is almost flat, the relief lives in the bump map
    paint(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), peel = fbm(w, h, 40, 40, 2, 0.45), roll = fbm(w, h, 2, 4, 3);
      for (let p = 0; p < a.length; p++) { const q = peel[p]; a[p] = 0.955 + 0.025 * q + 0.02 * roll[p]; b[p] = q; }
      return { a, b };
    },
    // popcorn / heavy-texture ceiling: lumpy blobs with dark crevices
    popcorn(w, h) {
      const a = new Float32Array(w * h), n = fbm(w, h, 36, 36, 3, 0.6), g = fbm(w, h, 128, 128, 1, 0.5, 1);
      for (let p = 0; p < a.length; p++) { const q = sstep(0.38, 0.58, n[p]); a[p] = 0.80 + 0.17 * q + 0.03 * g[p]; }
      return { a, b: 'same' };
    },
    // sand/skip-trowel stucco: grit + trowel ridges + faint weather staining
    stucco(w, h) {
      const a = new Float32Array(w * h), grit = fbm(w, h, 96, 96, 2, 0.6, 1), trow = fbm(w, h, 10, 10, 4, 0.5), stain = fbm(w, h, 2, 3, 3);
      for (let p = 0; p < a.length; p++) { const r = ridge(trow[p]); a[p] = 0.80 + 0.09 * grit[p] + 0.07 * r * r + 0.04 * stain[p]; }
      return { a, b: 'same' };
    },
    // architectural (laminated) shingle: 8 courses of 5-5/8 in. exposure, random-width tabs, raised "dragon teeth", granules.
    // canvas y runs DOWN the slope: the butt (thick lower) edge of a course is at the bottom of its band.
    shingle(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), R = 8, rh = h / R, gran = fbm(w, h, 256, 256, 1, 0.5, 1), blend = fbm(w, h, 5, 4, 3), rows = [];
      for (let r = 0; r < R; r++) { const ws = []; let s = 0; while (s < w) { const t = 30 + rnd() * 44; ws.push(t); s += t; } if (ws.length % 2) { s += 40; ws.push(40); }
        const off = Math.floor(rnd() * w), id = new Uint8Array(w), ed = new Float32Array(w), tn = ws.map(() => 0.60 + rnd() * rnd() * 0.36); let x0 = 0;
        ws.forEach((t, i) => { const x1 = x0 + t * w / s; for (let x = Math.round(x0); x < Math.round(x1); x++) { const q = (x + off) % w; id[q] = i; ed[q] = Math.min(x - x0, x1 - 1 - x); } x0 = x1; });
        rows.push({ id, ed, tn });
      }
      for (let y = 0, p = 0; y < h; y++) { const r = (y / rh) | 0, ly = y - r * rh, row = rows[r], up = rows[(r + R - 1) % R];
        for (let x = 0; x < w; x++, p++) { const i = row.id[x], tooth = i & 1, e = row.ed[x], upT = up.id[x] & 1;
          let v = row.tn[i] * (0.82 + 0.18 * blend[p]) + 0.22 * (gran[p] - 0.5) + (tooth ? 0.05 : -0.03);
          v *= 0.50 + 0.50 * sstep(0, upT ? 9 : 4, ly);                 // shadow cast by the course above (deeper under a tooth)
          if (tooth) v *= 0.80 + 0.20 * sstep(0, 2, e);                 // tooth side edges
          else v *= 0.86 + 0.14 * sstep(0, 5, e);                       // recessed tab shaded by its raised neighbours
          if (ly > rh - 1.5) v *= 0.82;                                 // butt edge
          a[p] = v; b[p] = 0.15 + 0.45 * ly / rh + (tooth ? 0.3 * sstep(0, 2, e) : 0) + 0.10 * gran[p];
        } }
      return { a, b };
    },
    // broom-finished slab: fine parallel striations (along v), cloudy mottling, pinholes, tooled joint on the 8 ft tile edge
    concrete(w, h) {
      const a = new Float32Array(w * h), broom = fbm(w, h, 256, 3, 1, 0.5, 1), br2 = fbm(w, h, 128, 6, 1, 0.5, 1), mot = fbm(w, h, 4, 4, 5, 0.55), pit = fbm(w, h, 128, 128, 1, 0.5, 1);
      for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p++) {
        const d = Math.min(x, w - 1 - x, y, h - 1 - y), j = sstep(0.5, 4, d);
        a[p] = (0.74 + 0.13 * mot[p] + 0.07 * broom[p] + 0.05 * br2[p] - 0.14 * sstep(0.955, 0.99, pit[p])) * (0.62 + 0.38 * j);
      }
      return { a, b: 'same' };
    },
    // sprayed knockdown ("Kool Deck") pool deck: flattened plateaus over a gritty low coat
    deck(w, h) {
      const a = new Float32Array(w * h), n = fbm(w, h, 34, 34, 3, 0.55), g = fbm(w, h, 128, 128, 2, 0.5, 1), st = fbm(w, h, 3, 3, 3);
      for (let p = 0; p < a.length; p++) { const q = sstep(0.46, 0.54, n[p]); a[p] = 0.80 + 0.12 * q + 0.05 * g[p] * (1 - q) + 0.03 * st[p]; }
      return { a, b: 'same' };
    },
    // St. Augustine: broad short blades in every direction over clumpy thatch, baked large-scale patchiness
    grass(w, h) {
      const a = new Float32Array(w * h), patch = fbm(w, h, 4, 4, 4, 0.55), clump = fbm(w, h, 36, 36, 3, 0.6);
      for (let p = 0; p < a.length; p++) a[p] = 0.40 + 0.22 * patch[p] + 0.22 * clump[p];
      for (let i = 0; i < 14000; i++) { let x = rnd() * w, y = rnd() * h; const an = rnd() * 6.2832, dx = Math.cos(an), dy = Math.sin(an), len = 7 + rnd() * 12, v = 0.50 + rnd() * 0.50, cv = (rnd() - 0.5) * 0.12;
        for (let s = 0; s < len; s++) { const t = s / len, sh = v * (0.75 + 0.25 * t), X = Math.floor(x), Y = Math.floor(y);
          for (let k = 0; k < 2; k++) { const q = (((Y + (k && Math.abs(dx) > 0.7 ? 1 : 0)) % h + h) % h) * w + ((X + (k && Math.abs(dx) <= 0.7 ? 1 : 0)) % w + w) % w; a[q] += (sh - a[q]) * 0.7; }
          x += dx + cv * s * -dy; y += dy + cv * s * dx; } }
      return { a, b: 'same' };
    },
    // polished white quartz (Calacatta look): a few long, soft gray veins that fade in and out, a faint halo, rare hairlines; no fleck (it read as dirt)
    quartz(w, h) {
      const a = new Float32Array(w * h), f1 = fbm(w, h, 2, 2, 3, 0.42), f2 = fbm(w, h, 3, 3, 3, 0.5), m1 = fbm(w, h, 2, 2, 2), m2 = fbm(w, h, 3, 3, 2), cl = fbm(w, h, 4, 4, 3);
      // distance to a contour in pixels (field value over gradient length), so a vein keeps one width instead of pooling where the field is flat
      const dist = (f, c, x, y, p) => { const gx = f[y * w + (x + 1) % w] - f[y * w + (x + w - 1) % w], gy = f[((y + 1) % h) * w + x] - f[((y + h - 1) % h) * w + x]; const g = 0.5 * Math.sqrt(gx * gx + gy * gy); return g < 0.0015 ? 99 : Math.abs(f[p] - c) / g; };
      for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p++) {
        const d1 = dist(f1, 0.5, x, y, p), d2 = dist(f2, 0.46, x, y, p), v1 = Math.max(0, 1 - d1 / 1.6), halo = Math.max(0, 1 - d1 / 9), v2 = Math.max(0, 1 - d2 / 1.1);
        const k1 = sstep(0.30, 0.55, m1[p]), k2 = sstep(0.45, 0.70, m2[p]);
        a[p] = 0.975 - 0.30 * v1 * k1 - 0.045 * halo * halo * k1 - 0.13 * v2 * k2 - 0.02 * cl[p];
      }
      return { a, b: null };
    },
    // shaker door, 1.5 x 3 ft (256 x 512): 2-1/4 in. stiles and rails, recessed flat panel, 1/8 in. reveal on the tile edge
    panel(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), br = fbm(w, h, 64, 8, 2, 0.5, 1), F = 32;
      for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p++) {
        const de = Math.min(x, w - 1 - x, y, h - 1 - y), ix = Math.min(x - F, w - 1 - F - x), iy = Math.min(y - F, h - 1 - F - y), inn = Math.min(ix, iy);
        let v = 0.955 + 0.03 * br[p], z = 1;
        if (inn >= 0) { z = 0.30 + 0.70 * (1 - sstep(0, 4, inn)); v -= 0.03;
          v *= 0.72 + 0.28 * sstep(0, 9, y - F);                         // shadow under the top rail
          v *= 0.84 + 0.16 * sstep(0, 6, x - F);                         // and beside the left stile
          if (w - 1 - F - x < 2 || h - 1 - F - y < 2) v += 0.04;          // lit lower/right bevel
        } else if ((y < F || y >= h - F) && (Math.abs(x - F) < 1 || Math.abs(x - (w - F)) < 1)) v -= 0.05; // rail-to-stile joint
        const gap = sstep(0.5, 2.5, de); v *= 0.45 + 0.55 * gap; z *= gap;
        a[p] = v; b[p] = z;
      }
      return { a, b };
    },
    // 3x6 in. glazed subway, running bond: 1 ft x 0.5 ft tile = 2 x 2 tiles of 128 px; 1/8 in. grout; glaze wobble in the bump
    subway(w, h) {
      const a = new Float32Array(w * h), b = new Float32Array(w * h), wob = fbm(w, h, 4, 4, 3), gn = fbm(w, h, 64, 64, 1, 0.5, 1), TW = w / 2, TH = h / 2, tone = [0, 1, 2, 3].map(() => 0.95 + rnd() * 0.04);
      for (let y = 0, p = 0; y < h; y++) { const r = (y / TH) | 0, ty = y - r * TH;
        for (let x = 0; x < w; x++, p++) { const xs = (x + r * TW / 2) % w, c = (xs / TW) | 0, tx = xs - c * TW;
          const dx = Math.min(tx, TW - 1 - tx) / (w / 12), dy = Math.min(ty, TH - 1 - ty) / (h / 6), d = Math.min(dx, dy), e = sstep(0.05, 0.11, d), pil = sstep(0.06, 0.30, d);   // d in inches
          a[p] = (0.74 + 0.06 * gn[p]) * (1 - e) + e * (tone[r * 2 + c] - 0.05 * (1 - pil));
          b[p] = 0.1 * (1 - e) + e * (0.45 + 0.40 * pil + 0.15 * wob[p]);
        } }
      return { a, b };
    },
    // pool water seen from above: bright caustic net over soft swell
    water(w, h) {
      const a = new Float32Array(w * h), c1 = fbm(w, h, 7, 7, 3, 0.45), c2 = fbm(w, h, 11, 11, 2, 0.5), sw = fbm(w, h, 3, 3, 2);
      for (let p = 0; p < a.length; p++) { const r1 = ridge(c1[p]), r2 = ridge(c2[p]); a[p] = 0.66 + 0.10 * sw[p] + 0.24 * Math.pow(r1, 6) + 0.12 * Math.pow(r2, 8); }
      return { a, b: null };
    },
    // shared low-frequency "macro" field used to break up repetition (see deRepeat)
    macro(w, h) { const a = fbm(w, h, 4, 4, 5, 0.6); for (let p = 0; p < a.length; p++) a[p] = sstep(0.2, 0.8, a[p]); return { a, b: null }; }
  };

  // ---- canvas + texture plumbing ----
  const MAXANI = renderer.capabilities.getMaxAnisotropy();
  function cvs(arr, w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), im = g.createImageData(w, h), d = im.data;
    for (let i = 0, j = 0; i < arr.length; i++, j += 4) { d[j] = d[j + 1] = d[j + 2] = arr[i] * 255; d[j + 3] = 255; } g.putImageData(im, 0, 0); return c; }
  function ctex(c, ux, uy, ani) { const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / ux, 1 / uy); t.anisotropy = Math.min(ani || 4, MAXANI); return t; }   // POT canvas: mipmaps + trilinear are the defaults
  // o: { rough, bs: bumpScale in FEET of relief, ani, macro: strength of the anti-repetition modulation }
  function mkPBR(name, ux, uy, w, h, o) { const r = GEN[name](w, h), t = ctex(cvs(r.a, w, h), ux, uy, o.ani); t.encoding = T.sRGBEncoding;
    t.pbr = { rough: o.rough, bump: r.b === 'same' ? t : r.b ? ctex(cvs(r.b, w, h), ux, uy, o.ani) : null, bs: o.bs || 0, macro: o.macro || 0 }; return t; }
  const MACRO = ctex(cvs(GEN.macro(256, 256).a, 256, 256), 1, 1, 1);
  // multiplies the albedo by two rotated, incommensurate samples of MACRO; needs no uv2 and works on Lambert, Phong and Standard
  function deRepeat(m) { const u = m.userData.uMacro = { value: new T.Vector2(0.173, 0) };
    m.onBeforeCompile = sh => { sh.uniforms.tMacro = { value: MACRO }; sh.uniforms.uMacro = u;
      sh.fragmentShader = 'uniform sampler2D tMacro;\nuniform vec2 uMacro;\n' + sh.fragmentShader.replace('#include <map_fragment>',
        '#include <map_fragment>\n#ifdef USE_UV\n vec2 mU = vUv * uMacro.x;\n float mN = texture2D( tMacro, mU ).g * 0.6 + texture2D( tMacro, vec2( mU.y, -mU.x ) * 2.71 + 0.37 ).g * 0.4;\n diffuseColor.rgb *= 1.0 + uMacro.y * ( mN * 2.0 - 1.0 );\n#endif'); };
    m.customProgramCacheKey = () => 'macro'; }
  // single place that binds a TEX entry to a material (use it in mat() and in the heat/swatch swap in scene_tail.js)
  function applyTex(m, name) { const t = name ? TEX[name] : null, p = (t && t.pbr) || null, was = (m.map ? 1 : 0) + (m.bumpMap ? 2 : 0);
    m.map = t; m.bumpMap = p ? p.bump : null; m.bumpScale = p ? p.bs : 1; m.roughness = p ? p.rough : (m.userData.r0 != null ? m.userData.r0 : 0.85); if (m.userData.uMacro) m.userData.uMacro.value.y = p ? p.macro : 0;
    if (was !== (m.map ? 1 : 0) + (m.bumpMap ? 2 : 0)) m.needsUpdate = true; }
  const TEX = {
    //                 name       ft/tile u, v   px w, h   roughness   relief(ft)  anisotropy  anti-repeat
    tile:     mkPBR('tile',     5.4167, 5.4167, 512, 512, { rough: 0.27, bs: 0.012, ani: 8, macro: 0.02 }),
    ftile:    mkPBR('ftile',    2.4,   2.4,   256, 256, { rough: 0.55, bs: 0.012, ani: 8 }),
    carpet:   mkPBR('carpet',   2.5,   2.5,   256, 256, { rough: 0.97, bs: 0.012, ani: 8, macro: 0.10 }),
    paint:    mkPBR('paint',    2,     2,     256, 256, { rough: 0.88, bs: 0.004, ani: 4, macro: 0.03 }),
    popcorn:  mkPBR('popcorn',  2.5,   2.5,   256, 256, { rough: 1.00, bs: 0.020, ani: 4 }),
    stucco:   mkPBR('stucco',   6,     6,     512, 512, { rough: 0.95, bs: 0.025, ani: 4, macro: 0.06 }),
    shingle:  mkPBR('shingle',  8,     3.75,  512, 512, { rough: 0.93, bs: 0.050, ani: 8, macro: 0.12 }),
    concrete: mkPBR('concrete', 8,     8,     512, 512, { rough: 0.90, bs: 0.010, ani: 8, macro: 0.08 }),
    deck:     mkPBR('deck',     5,     5,     512, 512, { rough: 0.85, bs: 0.012, ani: 8, macro: 0.05 }),
    grass:    mkPBR('grass',    8,     8,     512, 512, { rough: 1.00, bs: 0.030, ani: 8, macro: 0.22 }),
    quartz:   mkPBR('quartz',   8,     8,     512, 512, { rough: 0.11, ani: 4 }),
    panel:    mkPBR('panel',    1.5,   3,     256, 512, { rough: 0.50, bs: 0.030, ani: 4 }),
    subway:   mkPBR('subway',   1,     0.5,   256, 256, { rough: 0.12, bs: 0.008, ani: 4 }),
    water:    mkPBR('water',    7,     7,     256, 256, { rough: 0.06, ani: 4 }),
    bigtile: mkTex(4, 4, 240, g => { for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { g.fillStyle = gray(232 + Math.round(rnd() * 16)); g.fillRect(i * 128, j * 128, 128, 128); } speck(g, 500, 220, 255, 3); grid(g, 2, 175, 2.5); }),
    seam: mkTex(1.4, 4, 240, g => { g.fillStyle = gray(150); g.fillRect(0, 0, 7, 256); g.fillStyle = gray(255); g.fillRect(7, 0, 4, 256); }),
    fence: mkTex(2, 2, 246, g => { g.fillStyle = gray(188); for (let i = 0; i < 4; i++) g.fillRect(i * 64, 0, 3, 256); }),
    gdoor: mkTex(4, 1.75, 244, g => { g.strokeStyle = gray(182); g.lineWidth = 5; g.strokeRect(14, 44, 100, 168); g.strokeRect(142, 44, 100, 168); g.fillStyle = gray(150); g.fillRect(0, 250, 256, 6); }),
    plank: mkTex(4, 4, 225, g => { for (let i = 0; i < 8; i++) { let y = -rnd() * 120; while (y < 256) { const l = 90 + rnd() * 120; g.fillStyle = gray(196 + Math.round(rnd() * 50)); g.fillRect(i * 32, y, 31, l - 1); y += l; } } g.fillStyle = gray(150); for (let i = 0; i < 8; i++) g.fillRect(i * 32 + 31, 0, 1.5, 256); speck(g, 900, 185, 245, 1.5); }),
  };
  TEX.tile.offset.set(0.0015, 0.0215); if (TEX.tile.pbr.bump) TEX.tile.pbr.bump.offset.copy(TEX.tile.offset);   // phase: grout lines at X = 35.2 + n*1.354 (full tile off the gallery's north wall) and Y = 5.3 + n*1.354 (front threshold)
  // wa: anchor every face to plan coordinates (u = X or Y, v = height or Y) so that two boxes of one material that share a plane sample the same texels
  function uvFeet(g, w, h, d, ox, oy, wa, oh) { const uv = g.attributes.uv, dm = [[d, h, oy, 0], [d, h, oy, 0], [w, d, ox, oy], [w, d, ox, oy], [w, h, ox, 0], [w, h, ox, 0]]; for (let f = 0; f < 6; f++) for (let v = 0; v < 4; v++) { const i = f * 4 + v; let a = uv.getX(i), b = uv.getY(i); if (wa) { if (f === 1 || f === 5) a = 1 - a; if (f === 3) b = 1 - b; } uv.setXY(i, a * dm[f][0] + dm[f][2], b * dm[f][1] + dm[f][3] + (wa && f !== 2 && f !== 3 ? oh : 0)); } }
  const worldUV = m => !!m.map && (m.map === TEX.paint || m.map === TEX.stucco || m.map === TEX.popcorn);
  const ROUGH = { tile: 0.38, bigtile: 0.32, quartz: 0.22, subway: 0.25, plank: 0.5, panel: 0.6, gdoor: 0.6, seam: 0.45, water: 0.06 };
  const ROUGHC = { appl: 0.4, ksink: 0.3, tub: 0.3, toilet: 0.3, lights: 0.5, trim: 0.65, idoor: 0.6, entry: 0.55, vanity: 0.6, cab: 0.6 };
  function mat(comp, color, o) {
    o = o || {}; const key = comp + '|' + color + '|' + (o.slot || '') + '|' + (o.shell ? 1 : 0) + '|' + (o.op || 1) + (o.dbl ? 'd' : '') + '|' + (o.tex || '') + (o.po ? '|po' + o.po : '');
    if (matIx[key]) return matIx[key];
    const op0 = o.op || 1, glassy = op0 < 1 && /window|slider|gblock|entry|shower/.test(comp);
    const rough = o.r != null ? o.r : glassy ? 0.08 : (ROUGH[o.tex] || ROUGHC[comp] || 0.9);
    const m = new T.MeshStandardMaterial({ color: lin(color), side: o.dbl ? T.DoubleSide : T.FrontSide, roughness: rough, metalness: o.mt != null ? o.mt : glassy ? 0.8 : 0 });
    if (op0 >= 1) { m.polygonOffset = true; m.polygonOffsetFactor = 1; m.polygonOffsetUnits = 1; if (o.po) { m.polygonOffsetFactor = 1 - o.po; m.polygonOffsetUnits = 1 - 2 * o.po; } }   // same step for every opaque surface (keeps the edge lines clean) and switched off in walk mode, see refreshLayers; po: wins the depth test over a coplanar face, and stays on in walk mode
    const rr = o.tex && TEX[o.tex] && TEX[o.tex].pbr ? TEX[o.tex].pbr.rough : rough, envI = glassy ? 1.5 : rr < 0.5 ? 0.7 : 0.32; m.envMapIntensity = envI;
    const op = o.op || 1; if (op < 1) { m.transparent = true; m.opacity = op; m.depthWrite = false; }
    m.userData.r0 = rough; deRepeat(m); if (o.tex) applyTex(m, o.tex);
    mats.push({ m, comp, base: color, slot: o.slot || null, shell: !!o.shell, op, tex: o.tex || null, env: envI, po: o.po || 0 });
    return (matIx[key] = m);
  }
  function reg(mesh, comp, label, grp, extra) {
    mesh.userData = Object.assign({ c: comp, l: label || '', g: grp || 'shell' }, extra || {});
    const g = grp || 'shell'; if (g !== 'ceil' && !(extra && extra.nopick)) mesh.castShadow = true; mesh.receiveShadow = true;
    if (mesh.material && mesh.material.transparent) mesh.castShadow = false;
    G[g].add(mesh); picks.push(mesh); return mesh;
  }
  function box(X0, X1, Y0, Y1, h0, h1, m, comp, label, grp, extra) {
    const g = new T.BoxGeometry(Math.abs(X1 - X0), Math.abs(h1 - h0), Math.abs(Y1 - Y0)); uvFeet(g, Math.abs(X1 - X0), Math.abs(h1 - h0), Math.abs(Y1 - Y0), Math.min(X0, X1), Math.min(Y0, Y1), worldUV(m), Math.min(h0, h1));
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
    else if (k.k === 'slider') { pane(mSlider, 'slider', k.h0, k.h1, n); const w3 = (k.b - k.a) / 3; [k.a + 0.06, k.a + w3, k.a + 2 * w3, k.b - 0.06].forEach(x => box(x - 0.07, x + 0.07, k.c - 0.14, k.c + 0.14, k.h0, k.h1, mTrim, 'slider', n, 'shell', { noedge: 1 })); box(k.a, k.b, k.c - 0.14, k.c + 0.14, k.h1 - 0.14, k.h1, mTrim, 'slider', n, 'shell', { noedge: 1 }); box(k.a, k.b, k.c - 0.14, k.c + 0.14, 0, 0.1, mTrim, 'slider', n, 'shell', { noedge: 1 }); }
    else if (k.k === 'gdoor') pane(mGdoor, 'gdoor', k.h0, k.h1, n);
    else if (k.k === 'xdoor') pane(mEntry, 'entry', k.h0, k.h1, n);
    else if (k.k === 'entry') { pane(mEntry, 'entry', 0, 6.8, n); pane(mGlass, 'entry', 6.9, k.h1, 'Half-round transom over the front doors');
      const w = k.b - k.a, mo = mat('entry', '#dfe9ec', { dbl: true }); box((k.a + k.b) / 2 - 0.03, (k.a + k.b) / 2 + 0.03, k.c - 0.09, k.c + 0.09, 0, 6.8, mat('entry', '#b9bdbf', { shell: true }), 'entry', n);
      [k.a + w / 4, k.a + 3 * w / 4].forEach(cx => [-0.085, 0.085].forEach(o => { const me = new T.Mesh(new T.CircleGeometry(1, 36), mo); me.scale.set(0.62, 2.35, 1); me.position.set(cx, 3.45, -(k.c + o * 1.25)); reg(me, 'entry', 'Oval frosted glass in the front door', 'shell'); })); }
    if (k.arch && k.d === 'X') { const cx = (k.a + k.b) / 2, rx = (k.b - k.a) / 2 - 0.12, ry = Math.min(rx, k.h1 - k.arch - 0.12), sh = new T.Shape();
      sh.moveTo(k.a, k.arch); sh.lineTo(k.b, k.arch); sh.lineTo(k.b, k.h1 + 0.02); sh.lineTo(k.a, k.h1 + 0.02); sh.lineTo(k.a, k.arch);
      const hole = new T.Path(); hole.absellipse(cx, k.arch + 0.1, rx, ry, 0, Math.PI, false); hole.lineTo(cx + rx, k.arch + 0.1); sh.holes.push(hole);
      const y1 = k.out < 0 ? k.c + 0.10 : k.c + 0.77, g = new T.ExtrudeGeometry(sh, { depth: 0.9, bevelEnabled: false, curveSegments: 24 }); g.translate(0, 0, -y1);
      reg(new T.Mesh(g, mat('stucco', '#f1f1ed', { shell: true })), 'window', n, 'shell');
      box(k.a, k.b, k.c - 0.14, k.c + 0.14, k.arch - 0.02, k.arch + 0.12, mTrim, 'window', n, 'shell', { noedge: 1 });
      [Math.PI / 4, Math.PI / 2, 3 * Math.PI / 4].forEach(an => { const me = new T.Mesh(new T.BoxGeometry(Math.min(rx, ry) * 0.98, 0.07, 0.08), mTrim); me.position.set(cx + Math.cos(an) * rx * 0.49, k.arch + 0.1 + Math.sin(an) * ry * 0.49, -k.c); me.rotation.z = an; reg(me, 'window', n, 'shell'); }); }
    if (k.k === 'sdoor') { if (k.d === 'X') box(k.a, k.b, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); else box(k.c - 0.06, k.c + 0.06, k.a, k.b, 0, 6.8, mDoor, 'idoor', n); }
    if (k.k === 'win' || k.k === 'obs') { const fr = (p, q, lo, hi, tt) => k.d === 'X' ? box(p, q, k.c - tt, k.c + tt, lo, hi, mTrim, 'window', n, 'shell', { noedge: 1 }) : box(k.c - tt, k.c + tt, p, q, lo, hi, mTrim, 'window', n, 'shell', { noedge: 1 }); fr(k.a, k.a + 0.14, k.h0, k.h1, 0.13); fr(k.b - 0.14, k.b, k.h0, k.h1, 0.13); fr(k.a, k.b, k.h0, k.h0 + 0.14, 0.13); fr(k.a, k.b, k.h1 - 0.14, k.h1, 0.13); if (k.h1 - k.h0 < 6) fr(k.a, k.b, (k.h0 + k.h1) / 2 - 0.06, (k.h0 + k.h1) / 2 + 0.06, 0.11); fr(k.a - 0.1, k.b + 0.1, k.h0 - 0.1, k.h0 + 0.02, 0.62); }
    if (k.k === 'door' || k.k === 'cdoor' || k.k === 'sdoor') { const tr = (p, q, lo, hi) => k.d === 'X' ? box(p, q, k.c - 0.27, k.c + 0.27, lo, hi, mDoor, 'idoor', n, 'shell', { noedge: 1 }) : box(k.c - 0.27, k.c + 0.27, p, q, lo, hi, mDoor, 'idoor', n, 'shell', { noedge: 1 }); tr(k.a - 0.25, k.a + 0.02, 0, 7.05); tr(k.b - 0.02, k.b + 0.25, 0, 7.05); tr(k.a - 0.25, k.b + 0.25, 6.78, 7.05); }
    if (k.k === 'cdoor') { const m2 = (k.a + k.b) / 2; if (k.d === 'X') { box(k.a, m2 - 0.02, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); box(m2 + 0.02, k.b, k.c - 0.06, k.c + 0.06, 0, 6.8, mDoor, 'idoor', n); } else { box(k.c - 0.06, k.c + 0.06, k.a, m2 - 0.02, 0, 6.8, mDoor, 'idoor', n); box(k.c - 0.06, k.c + 0.06, m2 + 0.02, k.b, 0, 6.8, mDoor, 'idoor', n); } }
    else if (k.k === 'door') { // leaf drawn open at 90 degrees: hinged at a (or at b with hinge:'b'), swinging toward +c (or -c with swing:-1)
      const w = k.b - k.a, hp = k.hinge === 'b' ? k.b - 0.12 : k.a, c0 = k.swing === -1 ? k.c - w : k.c; if (k.d === 'X') box(hp, hp + 0.12, c0, c0 + w, 0, 6.7, mDoor, 'idoor', n); else box(c0, c0 + w, hp, hp + 0.12, 0, 6.7, mDoor, 'idoor', n); }
  }
  const AOS = [];
  // the part of a tall wall above 8 ft, as one seamless mesh whose top follows the roof slope
  function upperWall(d, pos, t, a1, b1, lo, h1, top, m, comp, label, extra) {
    const n = Math.max(1, Math.ceil((b1 - a1) / 1)), P = [], U = [], I = [], e0 = pos - t / 2, e1 = pos + t / 2;
    const hAt = u => { let hh = h1; if (top) { const rh = d === 'X' ? roofH(u, pos) : roofH(pos, u); if (!isNaN(rh)) hh = Math.min(h1, rh - 0.5); } return Math.max(lo + 0.02, hh); };
    // q: four corners [along, across, height, u, v] in loop order; nrm: outward direction as [along, across, up]
    const F = (q, nrm) => { const v = q.map(c => d === 'X' ? [c[0], c[2], -c[1]] : [c[1], c[2], -c[0]]), nn = d === 'X' ? [nrm[0], nrm[2], -nrm[1]] : [nrm[1], nrm[2], -nrm[0]], k = P.length / 3;
      v.forEach((c, i) => { P.push(c[0], c[1], c[2]); U.push(q[i][3], q[i][4]); });
      const ax = v[1][0] - v[0][0], ay = v[1][1] - v[0][1], az = v[1][2] - v[0][2], bx = v[2][0] - v[0][0], by = v[2][1] - v[0][1], bz = v[2][2] - v[0][2];
      if ((ay * bz - az * by) * nn[0] + (az * bx - ax * bz) * nn[1] + (ax * by - ay * bx) * nn[2] > 0) I.push(k, k + 1, k + 2, k, k + 2, k + 3); else I.push(k, k + 2, k + 1, k, k + 3, k + 2); };
    const pu = (u, e) => d === 'X' ? [u, e] : [e, u];   // plan (X, Y) of a point, for the caps
    for (let i = 0; i < n; i++) { const u0 = a1 + (b1 - a1) * i / n, u1 = a1 + (b1 - a1) * (i + 1) / n, g0 = hAt(u0), g1 = hAt(u1);
      [[e0, -1], [e1, 1]].forEach(s => F([[u0, s[0], lo, u0, lo], [u1, s[0], lo, u1, lo], [u1, s[0], g1, u1, g1], [u0, s[0], g0, u0, g0]], [0, s[1], 0]));
      F([[u0, e0, g0].concat(pu(u0, e0)), [u1, e0, g1].concat(pu(u1, e0)), [u1, e1, g1].concat(pu(u1, e1)), [u0, e1, g0].concat(pu(u0, e1))], [0, 0, 1]); }
    F([[a1, e0, lo].concat(pu(a1, e0)), [b1, e0, lo].concat(pu(b1, e0)), [b1, e1, lo].concat(pu(b1, e1)), [a1, e1, lo].concat(pu(a1, e1))], [0, 0, -1]);
    [[a1, -1], [b1, 1]].forEach(s => { const g = hAt(s[0]); F([[s[0], e0, lo, e0, lo], [s[0], e1, lo, e1, lo], [s[0], e1, g, e1, g], [s[0], e0, g, e0, g]], [s[1], 0, 0]); });
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals();
    return reg(new T.Mesh(g, m), comp, label, 'shell', Object.assign({ noedge: 1 }, extra || {}));
  }
  function runWall(d, c, pos, a, b, t, m, comp, label, extra, HW) {
    HW = HW || WALLH; { const cap = (H.wallCap || []).find(w => w.d === d && Math.abs(w.c - c) < 0.9 && a >= w.a - 0.6 && b <= w.b + 0.6); if (cap) HW = Math.min(HW, cap.h); }
    const K = H.cuts.filter(k => k.d === d && Math.abs(k.c - c) < 0.9 && k.b > a + 0.05 && k.a < b - 0.05).sort((p, q) => p.a - q.a);
    const emitB = (p, q, lo, hi, ne) => { if (q - p < 0.03 || hi - lo < 0.03) return; if (lo === 0 && hi > 1 && comp === 'ipaint' && q - p > 0.45) AOS.push([d, pos, p, q, t]);   /* no contact shading for the stub ends of a wall beside an opening: it drew a dark band across the threshold */ if (lo === 0 && comp === 'ipaint' && hi > 1 && q - p > 0.25) { const bt = t / 2 + 0.05; if (d === 'X') box(p + 0.03, q - 0.03, pos - bt, pos + bt, 0.04, 0.36, mTrim, 'trim', 'Baseboard', 'shell', { noedge: 1 }); else box(pos - bt, pos + bt, p + 0.03, q - 0.03, 0.04, 0.36, mTrim, 'trim', 'Baseboard', 'shell', { noedge: 1 }); } const ex = ne ? Object.assign({ noedge: 1 }, extra || {}) : extra; if (d === 'X') box(p, q, pos - t / 2, pos + t / 2, lo, hi, m, comp, label, 'shell', ex); else box(pos - t / 2, pos + t / 2, p, q, lo, hi, m, comp, label, 'shell', ex); };
    const solid = (a1, b1, h0, h1) => { if (b1 - a1 < 0.03 || h1 - h0 < 0.03) return; if (HW <= 9.01 || h1 <= 8) { emitB(a1, b1, h0, h1); return; }
      emitB(a1, b1, h0, 8); upperWall(d, pos, t, a1, b1, h0 < 8 ? 7.95 : h0 - 0.02, h1, h1 >= HW - 0.01, m, comp, label, extra); };   // laps 0.05 ft onto the box below (same plane, material and texels, so no seam at 8 ft); a header over an opening hangs 0.02 ft below it, clear of a ceiling at the opening height
    let cur = a;
    K.forEach(k => { const ka = Math.max(k.a, a), kb = Math.min(k.b, b); if (ka > cur) solid(cur, ka, 0, HW); if (k.h0 > 0) solid(ka, kb, 0, k.h0); if (k.h1 < HW) solid(ka, kb, k.h1, HW); infill(k); cur = Math.max(cur, kb); });
    solid(cur, b, 0, HW);
  }
  function ceilMesh(x0, x1, y0, y1, ch, label, id) {
    const nx = Math.max(1, Math.round((x1 - x0) / 1.5)), ny = Math.max(1, Math.round((y1 - y0) / 1.5)), pos = [], uv = [], idx = [];
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const X = x0 + (x1 - x0) * i / nx, Y = y0 + (y1 - y0) * j / ny, rh = roofH(X, Y); pos.push(X, isNaN(rh) ? ch : Math.min(ch, rh - 0.9), -Y); uv.push(X, Y); }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, e = c + 1; idx.push(a, b, c, b, e, c); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    const cm = mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn', dbl: true }); cm.emissive.setHex(0x2a2a29).convertSRGBToLinear();
    return reg(new T.Mesh(g, cm), 'framing', label, 'ceil', { room: id });
  }

  // ---------- build: slab, floors, walls ----------
  const Q = { floor: {}, perim: 0, wallArea: 0 };
  (function buildShell() {
    const sh = new T.Shape(); env.forEach((p, i) => i ? sh.lineTo(p[0], p[1]) : sh.moveTo(p[0], p[1]));
    const sg = new T.ExtrudeGeometry(sh, { depth: 0.33, bevelEnabled: false }); sg.rotateX(-Math.PI / 2); sg.translate(0, -0.34, 0);
    reg(new T.Mesh(sg, mat('slab', '#b9b7b0', { shell: true, tex: 'concrete' })), 'slab', 'Concrete slab', 'shell');
    const floorCol = { tile: '#eaddca', carpet: '#7d6a58', concrete: '#a9a9a4' }, floorComp = { tile: 'tile', carpet: 'carpet', concrete: 'slab' };
    const mWall = mat('ipaint', '#cdd6d6', { shell: true, slot: 'walls', tex: 'paint' }), floorTex = { tile: 'tile', carpet: 'carpet', concrete: 'concrete' };
    const WREQ = [];
    // Every finished floor is one plane at FLT. Rectangles never overlap: a later piece is cut back to what earlier ones left free
    // (tile rooms claim first), so there are no coplanar duplicates, no steps and no bare slab between adjoining rooms.
    const FLT = 0.04, FLR = [];
    const freeOf = rc => { let out = [rc]; FLR.forEach(c => { out = out.reduce((acc, q) => { if (c[0] >= q[1] - 1e-4 || c[1] <= q[0] + 1e-4 || c[2] >= q[3] - 1e-4 || c[3] <= q[2] + 1e-4) { acc.push(q); return acc; }
      const a = Math.max(q[0], c[0]), b = Math.min(q[1], c[1]); if (c[0] > q[0] + 1e-4) acc.push([q[0], c[0], q[2], q[3]]); if (c[1] < q[1] - 1e-4) acc.push([c[1], q[1], q[2], q[3]]); if (c[2] > q[2] + 1e-4) acc.push([a, b, q[2], c[2]]); if (c[3] < q[3] - 1e-4) acc.push([a, b, c[3], q[3]]); return acc; }, []); });
      out = out.filter(q => q[1] - q[0] > 0.004 && q[3] - q[2] > 0.004).sort((p, q) => (q[1] - q[0]) * (q[3] - q[2]) - (p[1] - p[0]) * (p[3] - p[2])); out.forEach(q => FLR.push(q)); return out; };
    const flPieces = {}; H.rooms.filter(r => r[6] === 'tile').concat(H.rooms.filter(r => r[6] !== 'tile')).forEach(r => { flPieces[r[0]] = freeOf([r[2], r[3], r[4], r[5]]); });
    // floor under interior door and wall openings, so no bare slab shows in the thickness of the wall: the part of a strip no room already covers
    const flDoor = []; { const rmAt = (X, Y) => H.rooms.find(q => X >= q[2] && X <= q[3] && Y >= q[4] && Y <= q[5] && q[0].indexOf('garage') !== 0) || null;
      H.cuts.filter(k => k.h0 === 0 && /^(door|cdoor|sdoor|open)$/.test(k.k)).forEach(k => { const mid = (k.a + k.b) / 2, A = k.d === 'X' ? rmAt(mid, k.c - 0.75) : rmAt(k.c - 0.75, mid), B = k.d === 'X' ? rmAt(mid, k.c + 0.75) : rmAt(k.c + 0.75, mid);
        const r = (A && A[6] === 'tile') ? A : (B && B[6] === 'tile') ? B : (A || B); if (r) flDoor.push([r, freeOf(k.d === 'X' ? [k.a, k.b, k.c - 0.62, k.c + 0.62] : [k.c - 0.62, k.c + 0.62, k.a, k.b])]); }); }
    // One flat rectangle of floor. Its vertices fall on every plan line any floor rectangle uses, so neighbours share vertices exactly
    // and no pinholes open along the joints. UVs are plan feet, so the tile grid runs through from room to room.
    const flX = [], flY = []; FLR.forEach(q => { flX.push(q[0], q[1]); flY.push(q[2], q[3]); });
    const flAx = (arr, a, b) => arr.filter(v => v > a + 1e-4 && v < b - 1e-4).concat([a, b]).sort((p, q) => p - q).filter((v, i, s) => !i || v - s[i - 1] > 1e-4);
    function floorRect(q, m, comp, label, extra) { const xs = flAx(flX, q[0], q[1]), ys = flAx(flY, q[2], q[3]), nx = xs.length, P = [], U = [], N = [], I = [];
      ys.forEach(y => xs.forEach(x => { P.push(x, FLT, -y); U.push(x, y); N.push(0, 1, 0); }));
      for (let j = 0; j < ys.length - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; I.push(a, b, c, b, d, c); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setIndex(I);
      const me = reg(new T.Mesh(g, m), comp, label, 'shell', extra); me.castShadow = false; return me; }
    H.rooms.forEach(r => {
      const [id, name, x0, x1, y0, y1, fl, ch, note] = r, area = (x1 - x0) * (y1 - y0);
      const slot = id.indexOf('garage') === 0 ? null : 'floor:' + id;
      flPieces[id].forEach(q => floorRect(q, mat(floorComp[fl], floorCol[fl], { shell: true, slot: slot, tex: floorTex[fl] }), floorComp[fl], name + ' floor', { room: id, slot: slot, area: area }));
      if (id.indexOf('garage') !== 0) { Q.floor[id] = { fl, area }; Q.perim += 2 * (x1 - x0 + y1 - y0); Q.wallArea += 2 * (x1 - x0 + y1 - y0) * Math.min(ch, 9.5); }
      // interior walls on the four sides, skipped where the side is the exterior envelope
      const sides = [['X', y0, -1, x0, x1, (x0 + x1) / 2, y0 - 0.5], ['X', y1, 1, x0, x1, (x0 + x1) / 2, y1 + 0.5], ['Y', x0, -1, y0, y1, x0 - 0.5, (y0 + y1) / 2], ['Y', x1, 1, y0, y1, x1 + 0.5, (y0 + y1) / 2]];
      // the ceiling runs 0.2 ft past the rectangle on interior sides, into the wall line, so no slot is left open to the attic over an opening; not where a taller room starts within that strip
      const cx = sides.map(s => { if (!inside(s[5], s[6])) return 0; const lo = s[2] < 0 ? s[1] - 0.2 : s[1], hi = lo + 0.2;
        return H.rooms.some(q => q !== r && q[7] > ch + 0.01 && (s[0] === 'X' ? q[4] < hi && q[5] > lo && q[2] < s[4] && q[3] > s[3] : q[2] < hi && q[3] > lo && q[4] < s[4] && q[5] > s[3])) ? 0 : 0.2; });
      ceilMesh(x0 - cx[2], x1 + cx[3], y0 - cx[0], y1 + cx[1], ch, name + ' ceiling, about ' + ch + ' ft at its highest', id);
      sides.forEach(s => { if (!inside(s[5], s[6])) return; const pos = s[1] + s[2] * 0.2, at = u => s[0] === 'X' ? inside(u, pos) : inside(pos, u);   // the 0.2 ft run-on at each end stops at the envelope
        WREQ.push([s[0], s[1], pos, at(s[3] - 0.1) ? s[3] - 0.2 : s[3], at(s[4] + 0.1) ? s[4] + 0.2 : s[4], Math.max(8, ch)]); });
      roomLabels.push({ id, name: name.replace(' (central hall)', '').replace(' (unconfirmed)', '').replace(' (inferred)', '').replace(' (entry side)', '').replace(' (end)', '').replace(' (pool bath)', '').replace(' (2 car)', ''), X: (x0 + x1) / 2, Y: (y0 + y1) / 2, w: x1 - x0, d: y1 - y0, area: area });
    });
    // one plain ceiling-coloured surface 0.6 ft under the roof, inside the envelope (walk mode only): any gap left between two rooms' ceilings shows this instead of the underside of the shingles
    { const pos = [], uv = [], idx = []; let n = 0;
      for (let X = -1; X < 60; X++) for (let Y = -3; Y < 53; Y++) { if (!inside(X + 0.5, Y + 0.5)) continue; const c = [[X, Y], [X + 1, Y], [X + 1, Y + 1], [X, Y + 1]], hs = c.map(q => roofH(q[0], q[1])); if (hs.some(isNaN)) continue;
        c.forEach((q, i) => { pos.push(q[0], hs[i] - 0.6, -q[1]); uv.push(q[0], q[1]); }); idx.push(n, n + 1, n + 2, n, n + 2, n + 3); n += 4; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
      reg(new T.Mesh(g, mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn', dbl: true })), 'framing', 'Attic side of the ceilings', 'ceil', { nopick: true }); }
    // interior walls: tallest first, and a wall that another room already drew in the same place is skipped
    { const done = []; WREQ.sort((p, q) => q[5] - p[5]).forEach(w => { if (done.some(e => e[0] === w[0] && Math.abs(e[2] - w[2]) < 0.06 && e[3] <= w[3] + 0.45 && e[4] >= w[4] - 0.45)) return; done.push(w); runWall(w[0], w[1], w[2], w[3], w[4], 0.4, mWall, 'ipaint', 'Interior wall', { slot: 'walls' }, w[5]); }); }
    // angled and free-standing walls
    (H.segs || []).forEach(sg => {
      const dx = sg.q[0] - sg.p[0], dy = sg.q[1] - sg.p[1], L = Math.hypot(dx, dy), ang = Math.atan2(dy, dx), ux = dx / L, uy = dy / L, t = 0.4, ex = { slot: 'walls' };
      const piece = (a, b, lo, hi, m, comp, lab, tt, e2) => { if (b - a < 0.03 || hi - lo < 0.03) return; const c = (a + b) / 2, hw = (tt || t) / 2;
        if (Math.abs(ux) < 1e-9 || Math.abs(uy) < 1e-9) { const xa = sg.p[0] + ux * a, xb = sg.p[0] + ux * b, ya = sg.p[1] + uy * a, yb = sg.p[1] + uy * b, px = Math.abs(uy) * hw, py = Math.abs(ux) * hw; box(Math.min(xa, xb) - px, Math.max(xa, xb) + px, Math.min(ya, yb) - py, Math.max(ya, yb) + py, lo, hi, m || mWall, comp || 'ipaint', lab || 'Interior wall (angled)', 'shell', Object.assign({ noedge: 1 }, e2 || ex)); return; }
        boxR(sg.p[0] + ux * c, sg.p[1] + uy * c, b - a, tt || t, lo, hi, ang, m || mWall, comp || 'ipaint', lab || 'Interior wall (angled)', 'shell', e2 || ex); };
      if (sg.door) { piece(-0.17, sg.door[0] - 0.25, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {}); piece(sg.door[1] + 0.25, L + 0.17, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {}); } else piece(-0.17, L + 0.17, 0.04, 0.36, mTrim, 'trim', 'Baseboard', t + 0.1, {});
      if (sg.door) { const [a, b] = sg.door; piece(-0.2, a, 0, sg.h); piece(b, L + 0.2, 0, sg.h); piece(a, b, 6.8, sg.h); piece(a - 0.25, a + 0.02, 0, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {}); piece(b - 0.02, b + 0.25, 0, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {}); piece(a - 0.25, b + 0.25, 6.78, 7.05, mDoor, 'idoor', sg.n, t + 0.14, {});
        const leaf = (hinge, len, sw) => { const hx = sg.p[0] + ux * hinge, hy = sg.p[1] + uy * hinge, la = ang + sw; boxR(hx + Math.cos(la) * len / 2, hy + Math.sin(la) * len / 2, len, 0.12, 0, 6.7, la, mDoor, 'idoor', sg.n, 'shell'); };
        if (sg.dbl) { leaf(a, (b - a) / 2, 1.9); leaf(b, (b - a) / 2, Math.PI - 1.9); } else leaf(a, b - a, 1.75); }
      else { piece(-0.2, L + 0.2, 0, sg.h); if (sg.panel) piece(sg.panel[0], sg.panel[1], 0, 6.7, mDoor, 'idoor', sg.n, t + 0.16, {}); }
    });
    // angled floor patches lie in the same plane as the room floors (their top-face UVs are plan feet, like the boxes) and win the depth test where they cover one
    (H.patches || []).forEach((p, i) => prism(p.pts, 0, FLT, mat(floorComp[p.fl], floorCol[p.fl], { shell: true, slot: 'floor:' + p.room, tex: floorTex[p.fl], po: 1 + i % 2 }), floorComp[p.fl], 'Floor', 'shell', { room: p.room, slot: 'floor:' + p.room, nopick: 0 }));
    (H.patches || []).filter(p => p.ceil).forEach(p => prism(p.pts, p.ceil + 0.012, p.ceil + 0.06, mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn', dbl: true }), 'framing', 'Ceiling', 'ceil', { room: p.room }));
    flDoor.forEach(([r, ps]) => { const fl = r[6], sl = 'floor:' + r[0], m = mat(floorComp[fl], floorCol[fl], { shell: true, slot: sl, tex: floorTex[fl] }); ps.forEach(q => floorRect(q, m, floorComp[fl], 'Floor at the doorway', { room: r[0], slot: sl, noedge: 1 })); });
    (H.solids || []).forEach(q => prism(q.pts, 0, q.h, mWall, 'ipaint', q.n, 'shell', { slot: 'walls' }));
    // the family room wall (X 36.9 to 37.3) and the primary bedroom wall (X 37.7 to 38.1) leave a 0.4 ft dead space that was open toward the bay: close its end
    box(37.3, 37.7, 46.1, 46.3, 0, 9.5, mWall, 'ipaint', 'Interior wall', 'shell', { slot: 'walls', noedge: 1 });
    // exterior walls
    const mEx = mat('stucco', '#f4f4f0', { shell: true, slot: 'exterior', tex: 'stucco' }), mLine = mat('ipaint', '#cdd6d6', { shell: true, slot: 'walls', tex: 'paint' }); let per = 0;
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
      const sgn = alongY ? (hc + hd >= ha + hb ? 1 : -1) : (hb + hd >= ha + hc ? 1 : -1);
      q.forEach(p => { pos.push(p[0], p[1], -p[2]); if (alongY) uv.push(p[0], sgn * p[2] * 1.083); else uv.push(p[2], sgn * p[0] * 1.083); });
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
    const spl = mat('splash', '#fafafa', { shell: true, tex: 'subway' }), hw = mat('ipaint', '#cdd6d6', { shell: true, slot: 'walls', tex: 'paint' }), ws = { slot: 'walls' };
    // Detail kit: small parts are merged into one mesh per material and object, so the kitchen stays a few dozen meshes.
    const kit = () => { const by = new Map(), K = {
      g(m, geo) { const n = geo.index ? geo.toNonIndexed() : geo; if (!by.has(m)) by.set(m, []); by.get(m).push(n); return K; },
      b(m, X0, X1, Y0, Y1, h0, h1) { const g = new T.BoxGeometry(Math.abs(X1 - X0), Math.abs(h1 - h0), Math.abs(Y1 - Y0)); g.translate((X0 + X1) / 2, (h0 + h1) / 2, -(Y0 + Y1) / 2); return K.g(m, g); },
      // vertical cylinder
      v(m, X, Y, h0, h1, r, seg) { const g = new T.CylinderGeometry(r, r, h1 - h0, seg || 14); g.translate(X, (h0 + h1) / 2, -Y); return K.g(m, g); },
      done(comp, label, extra) { by.forEach((list, m) => { const geo = new T.BufferGeometry();
        ['position', 'normal', 'uv'].forEach(a => { const n = list.reduce((s, g) => s + g.attributes[a].array.length, 0), arr = new Float32Array(n); let o = 0; list.forEach(g => { arr.set(g.attributes[a].array, o); o += g.attributes[a].array.length; }); geo.setAttribute(a, new T.BufferAttribute(arr, a === 'uv' ? 2 : 3)); });
        reg(new T.Mesh(geo, m), comp, label, f, typeof extra === 'function' ? extra(m) : extra); }); by.clear(); } }; return K; };
    // A front: the plane X = c or Y = c with outward direction s. p() adds a plate from d0 to d1 proud of it, k() a round knob or pin.
    const front = (K, ax, c, s) => ({
      p(m, a, b, h0, h1, d0, d1) { return ax === 'X' ? K.b(m, c + s * d0, c + s * d1, a, b, h0, h1) : K.b(m, a, b, c + s * d0, c + s * d1, h0, h1); },
      k(m, u, h, r, d0, len, seg) { const g = new T.CylinderGeometry(r, r, len, seg || 10), q = c + s * (d0 + len / 2); if (ax === 'X') { g.rotateZ(Math.PI / 2); g.translate(q, h, -u); } else { g.rotateX(Math.PI / 2); g.translate(u, h, -q); } K.g(m, g); } });
    const prismH = (pts, holes, h0, h1, m, comp, label, extra) => { const sh = new T.Shape(); pts.forEach((p, i) => i ? sh.lineTo(p[0], p[1]) : sh.moveTo(p[0], p[1])); holes.forEach(hp => sh.holes.push(hp));
      const g = new T.ExtrudeGeometry(sh, { depth: h1 - h0, bevelEnabled: false, curveSegments: 6 }); g.rotateX(-Math.PI / 2); g.translate(0, h0, 0); return reg(new T.Mesh(g, m), comp, label, f, extra); };
    const rrect = (x0, x1, y0, y1, r) => { const p = new T.Path(); p.moveTo(x0 + r, y0); p.lineTo(x1 - r, y0); p.quadraticCurveTo(x1, y0, x1, y0 + r); p.lineTo(x1, y1 - r); p.quadraticCurveTo(x1, y1, x1 - r, y1); p.lineTo(x0 + r, y1); p.quadraticCurveTo(x0, y1, x0, y1 - r); p.lineTo(x0, y0 + r); p.quadraticCurveTo(x0, y0, x0 + r, y0); return p; };
    // materials: painted cabinet (swappable slot), shadowed toe kick, hardware, appliance white / dark glass / greys, stainless
    const cabM = mat('cab', '#b3ab9c', { shell: true, slot: 'cab' }), toeM = mat('cab', '#5f5b54', { shell: true }), shadeM = mat('cab', '#7a7469', { shell: true }), knobM = mat('cab', '#c4c5c3', { shell: true, r: 0.3, mt: 0.65 });
    const glassM = mat('appl', '#131517', { shell: true, r: 0.12, mt: 0.2 }), darkM = mat('appl', '#3b3e41', { shell: true, r: 0.5 }), hndM = mat('appl', '#e3e4e1', { shell: true, r: 0.35 }), greyM = mat('appl', '#c3c6c6', { shell: true, r: 0.45 }), burnM = mat('appl', '#2b2d30', { shell: true, r: 0.3 });
    const basinM = mat('ksink', '#70757a', { shell: true, r: 0.34, mt: 0.55 }), drainM = mat('ksink', '#3f4347', { shell: true, r: 0.4, mt: 0.5 }), faucM = mat('ksink', '#c2c5c5', { shell: true, r: 0.3, mt: 0.3 });
    const cabX = m => m === cabM ? cs : null;
    // shaker door: recessed flat panel inside 2 in. stiles and rails; kn = [u, h] of the knob
    const DW = 0.17, DD = 0.065;
    const RV = 0.025;   // shadow reveal drawn round every front and inside every door frame, so the fronts read at any cabinet colour
    const door = (F, a, b, h0, h1, kn) => { F.p(shadeM, a - RV, b + RV, h0 - RV, h1 + RV, 0, 0.02); F.p(cabM, a + DW + RV, b - DW - RV, h0 + DW + RV, h1 - DW - RV, 0.02, 0.04); F.p(cabM, a, a + DW, h0, h1, 0, DD); F.p(cabM, b - DW, b, h0, h1, 0, DD); F.p(cabM, a + DW, b - DW, h0, h0 + DW, 0, DD); F.p(cabM, a + DW, b - DW, h1 - DW, h1, 0, DD);
      if (kn) { F.k(knobM, kn[0], kn[1], 0.022, DD, 0.05, 8); F.k(knobM, kn[0], kn[1], 0.055, DD + 0.05, 0.035, 12); } };
    const drawer = (F, a, b, h0, h1) => { F.p(shadeM, a - RV, b + RV, h0 - RV, h1 + RV, 0, 0.02); F.p(cabM, a, b, h0, h1, 0, DD); F.p(cabM, a + 0.07, b - 0.07, h0 + 0.07, h1 - 0.07, DD, DD + 0.02); const u = (a + b) / 2, h = (h0 + h1) / 2; F.k(knobM, u, h, 0.022, DD + 0.02, 0.05, 8); F.k(knobM, u, h, 0.055, DD + 0.07, 0.035, 12); };
    const TOE = 0.33, DR0 = 2.33, DR1 = 2.87, D0 = 0.45, D1 = 2.22;   // toe kick height, drawer-front band, door band
    const unit = (F, a, b, side) => { drawer(F, a, b, DR0, DR1); door(F, a, b, D0, D1, [side > 0 ? b - 0.09 : a + 0.09, D1 - 0.12]); };

    // south wall, east to west: pantry, refrigerator, counter, range, counter to the corner
    box(20.1, 22.5, 13.4, 16.3, 0, 8, hw, 'ipaint', 'Pantry closet', f, ws);
    (function pantryDoor() { // two-panel moulded door (arched top panel) in a cased opening, lever handle on the refrigerator side
      const K = kit(), F = front(K, 'X', 22.5, 1), a = 13.7, b = 16.1, lev = mat('trim', '#8f8b80', { shell: true, r: 0.35, mt: 0.6 });
      const ext = (sh, d0, d1) => { const g = new T.ExtrudeGeometry(sh, { depth: d1 - d0, bevelEnabled: false, curveSegments: 10 }); g.rotateY(Math.PI / 2); g.translate(22.5 + d0, 0, 0); K.g(mDoor, g); };
      const rect = (C, y0, y1, h0, h1) => { const p = new C(); p.moveTo(y0, h0); p.lineTo(y1, h0); p.lineTo(y1, h1); p.lineTo(y0, h1); p.lineTo(y0, h0); return p; };
      const arch = (C, y0, y1, h0, h1, rise) => { const p = new C(); p.moveTo(y0, h0); p.lineTo(y1, h0); p.lineTo(y1, h1); p.quadraticCurveTo((y0 + y1) / 2, h1 + 2 * rise, y0, h1); p.lineTo(y0, h0); return p; };
      const st = 0.4, lo = [0.85, 2.75], up = [3.3, 5.7], rise = 0.5, gv = 0.09;
      F.p(mDoor, a + 0.02, b - 0.02, 0.04, 6.68, 0, 0.025);                                   // slab seen in the panel grooves
      const fr = rect(T.Shape, a + 0.02, b - 0.02, 0.04, 6.68); fr.holes.push(rect(T.Path, a + st, b - st, lo[0], lo[1]), arch(T.Path, a + st, b - st, up[0], up[1], rise)); ext(fr, 0, 0.07);
      ext(rect(T.Shape, a + st + gv, b - st - gv, lo[0] + gv, lo[1] - gv), 0, 0.06); ext(arch(T.Shape, a + st + gv, b - st - gv, up[0] + gv, up[1] - gv * 0.6, rise - 0.06), 0, 0.06);
      F.p(mDoor, a - 0.26, a, 0, 6.72, 0, 0.1); F.p(mDoor, b, b + 0.2, 0, 6.72, 0, 0.1); F.p(mDoor, a - 0.26, b + 0.2, 6.72, 7, 0, 0.1);   // casing
      F.p(toeM, a, a + 0.02, 0, 6.72, 0, 0.02); F.p(toeM, b - 0.02, b, 0, 6.72, 0, 0.02); F.p(toeM, a, b, 6.68, 6.72, 0, 0.02); F.p(toeM, a, b, 0, 0.04, 0, 0.02);   // shadow gap round the leaf
      const hy = b - 0.24, hh = 3.0; F.k(lev, hy, hh, 0.11, 0.07, 0.035, 16); F.k(lev, hy, hh, 0.04, 0.105, 0.13, 10); F.p(lev, hy - 0.42, hy + 0.045, hh - 0.035, hh + 0.035, 0.2, 0.25);
      [0.6, 3.4, 6.1].forEach(h => F.p(lev, a - 0.03, a + 0.03, h - 0.14, h + 0.14, 0.07, 0.1));   // hinge knuckles
      K.done('idoor', 'Pantry door');
    })();
    (function fridge() { // white side-by-side: freezer door with dispenser on the left, handles at the seam, grille below
      box(20.1, 22.5, 16.45, 19.4, 0, 5.8, ap, 'appl', 'Side-by-side refrigerator', f);
      const K = kit(), F = front(K, 'X', 22.5, 1), y0 = 16.45, ym = 17.78, y1 = 19.4;
      F.p(glassM, y0 + 0.02, y1 - 0.02, 0.02, 5.78, 0, 0.03);                                // dark behind the door gaps
      F.p(ap, y0 + 0.01, ym - 0.02, 0.38, 5.79, 0, 0.4); F.p(ap, ym + 0.02, y1 - 0.01, 0.38, 5.79, 0, 0.4);
      F.p(greyM, y0 + 0.03, y1 - 0.03, 0.04, 0.34, 0, 0.3); for (let i = 0; i < 5; i++) F.p(darkM, y0 + 0.12, y1 - 0.12, 0.08 + i * 0.05, 0.1 + i * 0.05, 0.3, 0.32);
      [[ym - 0.2, ym - 0.08], [ym + 0.08, ym + 0.2]].forEach(q => { F.p(hndM, q[0], q[1], 2.0, 5.1, 0.5, 0.58); F.p(hndM, q[0] + 0.01, q[1] - 0.01, 2.0, 2.16, 0.4, 0.5); F.p(hndM, q[0] + 0.01, q[1] - 0.01, 4.94, 5.1, 0.4, 0.5); });
      const da = y0 + 0.3, db = ym - 0.34;                                                    // ice and water dispenser
      F.p(greyM, da - 0.04, db + 0.04, 3.16, 4.5, 0.4, 0.42); F.p(glassM, da, db, 3.2, 4.08, 0.42, 0.44); F.p(darkM, da, db, 4.12, 4.46, 0.42, 0.45);
      F.p(greyM, da + 0.06, da + 0.26, 3.5, 3.95, 0.44, 0.47); F.p(greyM, db - 0.26, db - 0.06, 3.5, 3.95, 0.44, 0.47); F.p(greyM, da - 0.02, db + 0.02, 3.16, 3.24, 0.42, 0.5);
      [0, 1, 2].forEach(i => F.p(greyM, da + 0.07 + i * 0.19, da + 0.2 + i * 0.19, 4.24, 4.34, 0.45, 0.47));
      K.done('appl', 'Side-by-side refrigerator');
    })();
    // base cabinets: plain painted carcass above a recessed toe kick, fronts built from geometry
    const baseBox = (X1, Y0, Y1, lab) => { box(20.1, X1, Y0, Y1, TOE, 3, cabM, 'cab', lab, f, cs); box(20.1, X1 - 0.25, Y0 + 0.02, Y1 - 0.02, 0, TOE, toeM, 'cab', lab, f, { noedge: 1 }); };
    baseBox(22.2, 19.45, 21.3, 'Base cabinets, south wall'); baseBox(22.2, 23.8, 26.5, 'Base cabinets, south wall');
    (function southFronts() { const K = kit(), F = front(K, 'X', 22.2, 1);
      unit(F, 19.55, 21.2, 1); unit(F, 23.9, 25.4, -1); door(F, 25.52, 26.36, D0, DR1, [25.61, DR1 - 0.12]);
      K.done('cab', 'Base cabinets, south wall', cabX); })();
    box(20.1, 22.35, 19.45, 21.3, 3, 3.12, ctr, 'counter', 'Kitchen countertop', f, ts);
    (function range() { // white freestanding smooth-top range: glass cooktop, back control panel, oven door with window, storage drawer
      box(20.1, 22.3, 21.3, 23.8, 0, 3, ap, 'appl', 'Electric range', f); box(20.1, 20.5, 21.3, 23.8, 3, 3.78, ap, 'appl', 'Range back panel', f);
      const K = kit(), F = front(K, 'X', 22.3, 1), B = front(K, 'X', 20.5, 1), a = 21.3, b = 23.8;
      K.b(glassM, 20.52, 22.27, a + 0.04, b - 0.04, 3, 3.06); K.b(ap, 22.27, 22.38, a, b, 2.74, 3.07); K.b(ap, 20.5, 22.27, a, a + 0.04, 3, 3.07); K.b(ap, 20.5, 22.27, b - 0.04, b, 3, 3.07);
      [[21.85, 21.92, 0.38], [21.85, 23.2, 0.29], [20.98, 21.92, 0.29], [20.98, 23.2, 0.38]].forEach(q => { K.v(burnM, q[0], q[1], 3.06, 3.082, q[2], 28); K.v(glassM, q[0], q[1], 3.082, 3.104, q[2] - 0.05, 28); });
      B.p(glassM, a + 0.1, b - 0.1, 3.2, 3.68, 0, 0.025); B.p(darkM, 22.2, 22.9, 3.38, 3.56, 0.025, 0.045);
      [a + 0.3, a + 0.62, b - 0.62, b - 0.3].forEach(u => { B.k(greyM, u, 3.44, 0.085, 0.025, 0.07, 14); B.p(darkM, u - 0.012, u + 0.012, 3.44, 3.52, 0.095, 0.115); });
      F.p(glassM, a + 0.02, b - 0.02, 0.02, 2.74, 0, 0.02);                                  // dark in the gaps
      F.p(ap, a + 0.01, b - 0.01, 0.92, 2.7, 0, 0.08); F.p(glassM, a + 0.42, b - 0.42, 1.38, 2.22, 0.08, 0.1);
      F.p(greyM, a + 0.2, b - 0.2, 2.44, 2.53, 0.19, 0.26); F.p(greyM, a + 0.24, a + 0.34, 2.45, 2.52, 0.08, 0.19); F.p(greyM, b - 0.34, b - 0.24, 2.45, 2.52, 0.08, 0.19);
      F.p(ap, a + 0.01, b - 0.01, 0.16, 0.86, 0, 0.08); F.p(ap, a + 0.3, b - 0.3, 0.68, 0.76, 0.08, 0.12);
      K.done('appl', 'Electric range');
    })();
    (function microwave() { // over-the-range microwave: vent grille, dark glass door, handle, control panel on the right
      box(20.1, 21.45, 21.3, 23.8, 4.6, 5.9, ap, 'appl', 'Over-range microwave', f);
      const K = kit(), F = front(K, 'X', 21.45, 1), a = 21.3, b = 23.8, cp = 23.12;
      F.p(glassM, a + 0.02, b - 0.02, 4.62, 5.88, 0, 0.02);
      F.p(ap, a, b, 5.68, 5.9, 0, 0.07); [0, 1, 2].forEach(i => F.p(darkM, a + 0.12, b - 0.12, 5.725 + i * 0.05, 5.75 + i * 0.05, 0.07, 0.09));
      F.p(ap, a + 0.01, cp - 0.02, 4.61, 5.65, 0, 0.07); F.p(glassM, a + 0.16, cp - 0.2, 4.76, 5.5, 0.07, 0.09);
      F.p(greyM, cp - 0.14, cp - 0.07, 4.74, 5.52, 0.14, 0.2); F.p(greyM, cp - 0.13, cp - 0.08, 4.74, 4.84, 0.07, 0.14); F.p(greyM, cp - 0.13, cp - 0.08, 5.42, 5.52, 0.07, 0.14);
      F.p(ap, cp + 0.01, b - 0.01, 4.61, 5.65, 0, 0.07); F.p(glassM, cp + 0.07, b - 0.07, 5.38, 5.56, 0.07, 0.09);
      for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) F.p(greyM, cp + 0.08 + c * 0.175, cp + 0.21 + c * 0.175, 4.72 + r * 0.155, 4.83 + r * 0.155, 0.07, 0.09);
      K.done('appl', 'Over-range microwave');
    })();
    (function uppers() { // wall cabinets: tall doors either side, two short doors with a centre seam over the microwave
      box(20.1, 21.2, 19.45, 21.3, 4.6, 7.6, cabM, 'cab', 'Upper cabinets', f, cs); box(20.1, 21.2, 23.8, 28.6, 4.6, 7.6, cabM, 'cab', 'Upper cabinets', f, cs); box(20.1, 21.2, 21.3, 23.8, 5.9, 7.6, cabM, 'cab', 'Upper cabinets over the microwave', f, cs);
      const K = kit(), F = front(K, 'X', 21.2, 1), lo = 4.68, hi = 7.52, kh = lo + 0.14;
      door(F, 19.53, 20.33, lo, hi, [20.24, kh]); door(F, 20.42, 21.22, lo, hi, [20.51, kh]);
      door(F, 21.38, 22.5, 5.98, hi, [22.41, 6.1]); door(F, 22.6, 23.72, 5.98, hi, [22.69, 6.1]); F.p(toeM, 22.53, 22.57, 5.93, 7.57, 0, 0.02);
      door(F, 23.88, 25.38, lo, hi, [25.29, kh]); door(F, 25.47, 26.97, lo, hi, [25.56, kh]); door(F, 27.06, 28.52, lo, hi, [28.43, kh]);
      K.done('cab', 'Upper cabinets', cabX);
    })();
    box(20.1, 20.16, 19.45, 28.9, 3.12, 4.6, spl, 'splash', 'Subway tile backsplash', f);
    // U-shaped run: south-west corner, sink side facing the family room, 45 degree corner, return along the gallery
    const lowC = [[20.1, 23.8], [22.35, 23.8], [22.35, 26.4], [28.6, 26.4], [30, 25], [30, 22.2], [32, 22.2], [32, 25.6], [29.1, 28.5], [20.1, 28.5]];
    const lowB = [[20.1, 26.5], [28.65, 26.5], [30.1, 25.05], [30.1, 22.3], [32, 22.3], [32, 25.6], [29.1, 28.5], [20.1, 28.5]];
    const lowT = [[20.1, 26.75], [28.75, 26.75], [30.35, 25.15], [30.35, 22.33], [31.98, 22.33], [31.98, 25.6], [29.1, 28.48], [20.1, 28.48]];
    const SK = { x0: 24.1, x1: 26.7, xm: 25.5, y0: 26.8, y1: 27.98 };   // double-bowl undermount sink, larger bowl on the south
    prismH(lowB, [rrect(SK.x0 + 0.02, SK.x1 - 0.02, SK.y0 + 0.02, SK.y1 - 0.02, 0.02)], TOE, 3, cabM, 'cab', 'Base cabinets, sink run', cs); prism(lowT, 0, TOE, toeM, 'cab', 'Base cabinets, sink run', f);
    prismH(lowC, [rrect(SK.x0 + 0.06, SK.xm - 0.05, SK.y0 + 0.06, SK.y1 - 0.06, 0.13), rrect(SK.xm + 0.05, SK.x1 - 0.06, SK.y0 + 0.06, SK.y1 - 0.06, 0.13)], 3, 3.12, ctr, 'counter', 'Kitchen countertop', ts);
    (function sinkRunFronts() { const K = kit(), W = front(K, 'Y', 26.5, -1), R = front(K, 'X', 30.1, -1);
      door(W, 22.3, 23, D0, DR1, [22.91, DR1 - 0.12]);                                                      // corner filler door
      drawer(W, 23.1, 23.95, DR0, DR1); drawer(W, 23.1, 23.95, 1.43, D1); drawer(W, 23.1, 23.95, D0, 1.32);   // drawer stack
      drawer(W, 24.05, 25.33, DR0, DR1); drawer(W, 25.42, 26.7, DR0, DR1); door(W, 24.05, 25.33, D0, D1, [25.24, D1 - 0.12]); door(W, 25.42, 26.7, D0, D1, [25.51, D1 - 0.12]);   // sink base
      unit(R, 22.42, 23.66, 1); unit(R, 23.76, 24.98, -1);                                                    // peninsula return
      K.done('cab', 'Base cabinets, sink run', cabX); })();
    const half = [[20.3, 28.5], [29.1, 28.5], [32, 25.6], [32, 22], [32.5, 22], [32.5, 25.8], [29.3, 29], [20.3, 29]];
    prism(half, 0, 3.55, hw, 'ipaint', 'Half wall behind the counter', f, ws);
    const bar = [[21.6, 28.25], [29, 28.25], [31.75, 25.5], [31.75, 21.8], [33, 21.8], [33, 26], [29.5, 29.5], [21.6, 29.5]];
    prism(bar, 3.55, 3.68, ctr, 'counter', 'Raised breakfast bar', f, ts);
    (function sink() { // recessed stainless bowls under the counter cut-outs, drains, divider
      const K = kit(), t = 0.05, bot = 2.38;
      K.b(basinM, SK.x0, SK.x1, SK.y0, SK.y1, bot - 0.05, bot);
      K.b(basinM, SK.x0, SK.x1, SK.y0, SK.y0 + t, bot, 3); K.b(basinM, SK.x0, SK.x1, SK.y1 - t, SK.y1, bot, 3); K.b(basinM, SK.x0, SK.x0 + t, SK.y0 + t, SK.y1 - t, bot, 3); K.b(basinM, SK.x1 - t, SK.x1, SK.y0 + t, SK.y1 - t, bot, 3);
      K.b(basinM, SK.xm - 0.04, SK.xm + 0.04, SK.y0 + t, SK.y1 - t, bot, 2.96);
      [(SK.x0 + SK.xm) / 2, (SK.xm + SK.x1) / 2].forEach(X => { K.v(faucM, X, 27.5, bot, bot + 0.02, 0.15, 20); K.v(drainM, X, 27.5, bot + 0.02, bot + 0.04, 0.1, 20); });
      K.done('ksink', 'Double-bowl sink and disposal');
    })();
    (function faucet() { // high-arc pull-down faucet with side lever, plus a soap dispenser
      const K = kit(), X = 25.5, Y = 28.13, R = 0.3, top = 4.15;
      K.v(faucM, X, Y, 3.12, 3.16, 0.11, 20); K.v(faucM, X, Y, 3.16, 3.5, 0.065, 16); K.v(faucM, X, Y, 3.5, top, 0.045, 14);
      const arc = new T.TorusGeometry(R, 0.045, 10, 20, Math.PI); arc.rotateY(Math.PI / 2); arc.translate(X, top, -(Y - R)); K.g(faucM, arc);
      K.v(faucM, X, Y - 2 * R, top - 0.2, top, 0.045, 14); K.v(faucM, X, Y - 2 * R, top - 0.52, top - 0.2, 0.06, 14); K.v(drainM, X, Y - 2 * R, top - 0.54, top - 0.52, 0.045, 14);
      K.b(faucM, X + 0.06, X + 0.16, Y - 0.03, Y + 0.03, 3.3, 3.36); K.b(faucM, X + 0.13, X + 0.18, Y - 0.025, Y + 0.025, 3.3, 3.62);
      const sx = 26.15; K.v(faucM, sx, Y, 3.12, 3.15, 0.07, 16); K.v(faucM, sx, Y, 3.15, 3.42, 0.04, 12); K.b(faucM, sx - 0.03, sx + 0.03, Y - 0.22, Y + 0.03, 3.42, 3.47);
      K.done('ksink', 'Kitchen faucet');
    })();
    (function dishwasher() { // white door, control strip with pocket handle above it, kick plate
      const K = kit(), F = front(K, 'Y', 26.5, -1), a = 26.8, b = 28.6;
      F.p(glassM, a, b, TOE + 0.01, 2.97, 0, 0.02);
      F.p(ap, a + 0.03, b - 0.03, TOE + 0.05, 2.4, 0, 0.085); F.p(ap, a + 0.03, b - 0.03, 2.46, 2.95, 0, 0.095); F.p(darkM, a + 0.05, b - 0.05, 2.4, 2.46, 0, 0.05);
      F.p(darkM, b - 0.75, b - 0.15, 2.66, 2.76, 0.095, 0.115); [0, 1, 2, 3].forEach(i => F.p(greyM, a + 0.16 + i * 0.17, a + 0.27 + i * 0.17, 2.67, 2.75, 0.095, 0.115));
      K.b(darkM, a + 0.03, b - 0.03, 26.6, 26.74, 0.02, TOE);
      K.done('appl', 'Dishwasher');
    })();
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
    const wht = mat('trim', '#f8f8f4', { shell: true }), mir = mat('trim', '#c9dde4', { shell: true }), lt = mat('lights', '#3b3531', { shell: true }), glow = (() => { const g2 = mat('lights', '#fff3d2', { shell: true }); g2.emissive.set('#ffe9bd').convertSRGBToLinear(); g2.emissiveIntensity = 0.9; return g2; })(), wire = mat('trim', '#fdfdfb', { op: 0.55 }), f = 'fix';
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
    const pw = mat('ipaint', '#cdd6d6', { shell: true, slot: 'walls', tex: 'paint' });
    box(36.92, 39.05, 18.3, 29.5, 8.3, 8.5, pw, 'ipaint', 'Plant shelf above the gallery doors', 'shell', { slot: 'walls' });
    for (let y = 18.3; y < 29.45; y += 1.6) { const y2 = Math.min(29.5, y + 1.6), rh = roofH(39, (y + y2) / 2), tp = isNaN(rh) ? 12 : Math.min(12.6, rh - 0.5); box(38.9, 39.1, y, y2, 8.5, tp, pw, 'ipaint', 'Wall behind the plant shelf', 'shell', { slot: 'walls', noedge: 1 }); }
    [18.3, 29.5].forEach(y => { const rh = roofH(38, y); box(36.92, 39.1, y - 0.1, y + 0.1, 8.5, isNaN(rh) ? 12 : Math.min(12.6, rh - 0.5), pw, 'ipaint', 'End of the plant shelf recess', 'shell', { slot: 'walls', noedge: 1 }); });
    ceilMesh(36.9, 39, 18.3, 29.5, 12.5, 'Ceiling over the plant shelf', 'gallery');
    // primary shower: tiled walls with an accent band, half wall with glass toward the vanity, framed glass door on the front
    const stile = mat('shower', '#f3f1ea', { shell: true, tex: 'tile' }), band = mat('shower', '#d9c7a6', { shell: true }), chrome = mat('shower', '#b4babe', { shell: true }), sg = mat('shower', '#e3edf0', { op: 0.6 });
    box(58.79, 58.9, 47.6, 50.8, 0.3, 4, stile, 'shower', 'Shower wall tile', f); box(55.6, 58.9, 50.69, 50.8, 0.3, 4, stile, 'shower', 'Shower wall tile', f); box(58.79, 58.9, 47.6, 50.8, 6.6, 7.4, stile, 'shower', 'Shower wall tile', f); box(55.6, 58.9, 50.69, 50.8, 6.6, 7.4, stile, 'shower', 'Shower wall tile', f);
    box(58.76, 58.9, 47.6, 50.8, 3.55, 3.85, band, 'shower', 'Accent tile band', f); box(55.6, 58.9, 50.66, 50.8, 3.55, 3.85, band, 'shower', 'Accent tile band', f);
    box(55.42, 55.72, 47.6, 50.8, 0, 3.4, stile, 'shower', 'Tiled half wall between the vanity and the shower', f); box(55.54, 55.6, 47.6, 50.8, 3.4, 6.6, sg, 'shower', 'Glass above the half wall', f);
    box(55.6, 58.9, 47.57, 47.63, 0.3, 6.6, sg, 'shower', 'Shower door and fixed panel, obscure glass', f);
    [55.55, 57.2, 58.85].forEach(x => box(x - 0.04, x + 0.04, 47.55, 47.65, 0.3, 6.65, chrome, 'shower', 'Shower door frame', f)); box(55.5, 58.9, 47.55, 47.65, 6.6, 6.7, chrome, 'shower', 'Shower door frame', f); box(55.5, 55.64, 47.6, 50.8, 6.6, 6.7, chrome, 'shower', 'Shower door frame', f);
    cyl(58.7, 49.2, 6.2, 6.3, 0.18, chrome, 'shower', 'Shower head', f);
    // mirrors and light bars over the vanities
    box(38.6, 42.1, 29.12, 29.22, 3.2, 6.4, mir, 'trim', 'Bath 3 mirror', f); box(39.2, 41.5, 28.85, 29.1, 6.7, 7, glow, 'lights', 'Bath 3 light bar', f);
    box(19.26, 19.32, 35.6, 38.2, 3.2, 6.4, mir, 'trim', 'Bath 4 mirror', f); box(19.05, 19.3, 36, 37.8, 6.7, 7, glow, 'lights', 'Bath 4 light bar', f);
    box(58.8, 58.9, 30.5, 34.2, 3.2, 6.4, mir, 'trim', 'Primary tub bath mirror', f); box(58.65, 58.9, 31.2, 33.5, 6.7, 7, glow, 'lights', 'Primary tub bath light bar', f);
    box(50.6, 53.3, 50.72, 50.78, 3.2, 6.4, mir, 'trim', 'Primary shower bath mirror', f); box(51, 52.9, 50.5, 50.75, 6.7, 7, glow, 'lights', 'Primary shower bath light bar', f);
    // walk-in closet: wire shelving on both long walls, access panel high on the end wall
    box(52.95, 54.15, 36.4, 43.5, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f); box(57.75, 58.95, 35.4, 43.8, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f);
    [1.5, 3, 4.5, 6].forEach(hh => box(52.95, 54, 35.1, 36.2, hh, hh + 0.05, wire, 'trim', 'Wire shelf tower', f));
    box(53.1, 54.3, 34.98, 35.04, 6.1, 7.4, mat('duct', '#cfc3a6', { shell: true }), 'duct', 'Access panel high on the closet wall (what is behind it is unknown)', f);
    // bedroom closets and the Bedroom 3 wall shelf
    box(0.3, 12.8, 17.8, 19, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f); box(0.3, 11.1, 32.7, 33.9, 5.6, 5.66, wire, 'trim', 'Wire closet shelving', f);
    box(0.1, 0.9, 22.3, 25.3, 5.5, 5.57, wht, 'trim', 'Wall shelf, Bedroom 3', f);
    // chair rail in the nook
    box(25.5, 32.2, 13.38, 13.48, 2.9, 3.08, wht, 'trim', 'Chair rail', f); box(32.12, 32.22, 13.4, 18.5, 2.9, 3.08, wht, 'trim', 'Chair rail', f);
    // tray ceiling in the primary bedroom: lower border around a raised centre
    const tr = mat('framing', '#f2f2ee', { shell: true, tex: 'popcorn' });
    [[38.2, 52.2, 30.3, 32], [38.2, 52.2, 44.5, 46.2], [38.2, 39.9, 32, 44.5], [50.5, 52.2, 32, 44.5]].forEach(q => box(q[0], q[1], q[2], q[3], 8.3, 9.5, tr, 'framing', 'Tray ceiling border, primary bedroom', 'ceil'));
    // high wall grille on the family room south wall
    box(20.32, 20.38, 35.2, 36.5, 9.2, 10, mat('duct', '#ffffff', { shell: true }), 'duct', 'Wall grille high on the family room wall (seen in video)', f);
  })();

  // ---------- glossy surfaces: polished quartz and glazed floor tile keep more of the sky reflection in walk mode ----------
  // (envW replaces the 0.3 walk-mode multiplier in refreshMaterials/refreshLayers; the counter also gets a slightly warm white)
  mats.forEach(e => { if (e.tex === 'quartz') { e.envW = 0.85; if (e.comp === 'counter' && e.base === '#f1f0ec') { e.base = '#f4f1e9'; e.m.color.set(e.base).convertSRGBToLinear(); } } else if (e.tex === 'tile' && e.comp === 'tile') e.envW = 0.55; });

  // ---------- fireplace and chimney ----------
  (function buildFire() {
    const fx = 37.5, fy = 39.4, rh = roofH(fx, fy), top = rh + 4.8, ceil = Math.min(12.3, rh - 1);
    const steel = mat('firebox', '#2d2f31'), tilem = mat('firebox', '#ddd1be', { shell: true, tex: 'ftile' }), fr = mat('ipaint', '#cdd6d6', { shell: true, slot: 'walls', tex: 'paint' });
    // see-through opening: Y 37.6-41.2, h 0.6-2.95, from the family room face (X 35.9) to the bedroom face (X 38.8)
    const Y0 = 37.6, Y1 = 41.2, H0 = 0.6, H1 = 2.95, FB = 'Firebox: see-through factory-built unit';
    // the unit's steel shell (fire layer) is hollow so the opening stays see-through when that layer is on
    box(36.5, 38.5, 37.4, 41.4, 0.35, 0.5, steel, 'firebox', FB, 'fire'); box(36.5, 38.5, 37.4, 41.4, 3.05, 3.9, steel, 'firebox', FB, 'fire');
    box(36.5, 38.5, 37.4, 37.5, 0.5, 3.05, steel, 'firebox', FB, 'fire'); box(36.5, 38.5, 41.3, 41.4, 0.5, 3.05, steel, 'firebox', FB, 'fire');
    // dark refractory lining of the tunnel, always visible
    const brick = mat('firebox', '#5d5954', { r: 0.95 }), iron = mat('firebox', '#131415', { r: 0.6, mt: 0.5 }), NE = { noedge: 1 };
    box(36.0, 38.7, Y0, Y1, 0.5, H0 + 0.02, brick, 'firebox', FB, 'shell', NE); box(36.0, 38.7, Y0, Y1, H1 - 0.02, 3.05, brick, 'firebox', FB, 'shell', NE);
    box(36.0, 38.7, Y0 - 0.1, Y0 + 0.02, 0.5, 3.05, brick, 'firebox', FB, 'shell', NE); box(36.0, 38.7, Y1 - 0.02, Y1 + 0.1, 0.5, 3.05, brick, 'firebox', FB, 'shell', NE);
    // log grate in the middle: two rails, six cross bars with upturned ends, four feet
    const GR = 'Log grate', gx0 = 36.98, gx1 = 37.72;
    [37.14, 37.56].forEach(x => { box(x - 0.025, x + 0.025, 38.3, 40.5, 0.80, 0.85, iron, 'firebox', GR, 'shell', NE); [38.4, 40.4].forEach(y => box(x - 0.025, x + 0.025, y - 0.025, y + 0.025, H0 + 0.02, 0.80, iron, 'firebox', GR, 'shell', NE)); });
    for (let i = 0; i < 6; i++) { const y = 38.42 + i * 0.392; box(gx0, gx1, y - 0.02, y + 0.02, 0.85, 0.89, iron, 'firebox', GR, 'shell', NE);
      box(gx0, gx0 + 0.04, y - 0.02, y + 0.02, 0.89, 1.22, iron, 'firebox', GR, 'shell', NE); box(gx1 - 0.04, gx1, y - 0.02, y + 0.02, 0.89, 1.22, iron, 'firebox', GR, 'shell', NE); }
    // glass door set on each face: black frame, thin brass strips inside it top and bottom, smoked glass split in the middle, vent band and two brass pulls below
    const frame = mat('firebox', '#17181a', { r: 0.42, mt: 0.6 }), brass = mat('firebox', '#b8913f', { r: 0.3, mt: 0.9 }), glass = mat('firebox', '#22262a', { op: 0.3, r: 0.05, mt: 0.2 });
    [[35.9, -1, 'family room side'], [38.8, 1, 'bedroom side']].forEach(([xf, s, side]) => {
      const L = 'Glass doors, ' + side, fb = (d0, d1, y0, y1, h0, h1, m, l) => box(xf + s * d0, xf + s * d1, y0, y1, h0, h1, m, 'firebox', l || L, 'shell', NE), ym = (Y0 + Y1) / 2;
      fb(-0.05, 0.04, Y0, Y0 + 0.09, H0, H1, frame); fb(-0.05, 0.04, Y1 - 0.09, Y1, H0, H1, frame);                       // stiles
      fb(-0.05, 0.04, Y0 + 0.09, Y1 - 0.09, H1 - 0.09, H1, frame); fb(-0.05, 0.04, Y0 + 0.09, Y1 - 0.09, H0, H0 + 0.24, frame);   // top rail, vent band
      fb(-0.05, 0.05, Y0 + 0.09, Y1 - 0.09, H1 - 0.13, H1 - 0.09, brass, 'Brass trim, ' + side); fb(-0.05, 0.05, Y0 + 0.09, Y1 - 0.09, H0 + 0.24, H0 + 0.28, brass, 'Brass trim, ' + side);
      fb(-0.02, 0.035, ym - 0.018, ym + 0.018, H0 + 0.28, H1 - 0.13, frame);                                              // meeting stiles of the two doors
      fb(0.0, 0.02, Y0 + 0.09, Y1 - 0.09, H0 + 0.28, H1 - 0.13, glass);
      [-0.16, 0.16].forEach(o => fb(0.04, 0.075, ym + o - 0.07, ym + o + 0.07, H0 + 0.13, H0 + 0.17, brass, 'Door pulls, ' + side));
    });
    // tile: 12 in. tiles in the house, three across the opening and two up each side; the model's opening is larger, so the module is 1.2 ft and the grid is anchored to the opening
    const KV = 1.2 / ((H1 - H0) / 2);
    function tb(X0, X1, y0, y1, h0, h1, label, x0, kx) { const me = box(X0, X1, y0, y1, h0, h1, tilem, 'firebox', label, 'shell'), g = me.geometry, P = g.attributes.position, N = g.attributes.normal, uv = g.attributes.uv;
      for (let i = 0; i < P.count; i++) { const X = P.getX(i) + me.position.x, hh = P.getY(i) + me.position.y, Y = -(P.getZ(i) + me.position.z);
        if (Math.abs(N.getY(i)) > 0.5) uv.setXY(i, (X - (x0 || 0)) * (kx || 1), Y - Y0); else if (Math.abs(N.getX(i)) > 0.5) uv.setXY(i, Y - Y0, (hh - H0) * KV); else uv.setXY(i, X - (x0 || 0), (hh - H0) * KV); }
      uv.needsUpdate = true; return me; }
    // family room side: a painted box about 4 ft 4 in. tall with a tiled face, a deep mantel on top, and a shallower chase above it
    const wht = mat('trim', '#f8f8f4', { shell: true }), TS = 'Tile surround', MF = 'Mantel, family room side', MB = 'Mantel, bedroom side';
    tb(35.9, 36.45, 36.7, Y0, 0, 4.3, TS, 35.9); tb(35.9, 36.45, Y1, 42.1, 0, 4.3, TS, 35.9); tb(35.9, 36.45, Y0, Y1, 0, H0, TS, 35.9); tb(35.9, 36.45, Y0, Y1, H1, 4.3, TS, 35.9);
    box(35.92, 37.3, 36.64, 36.76, 0, 4.3, wht, 'trim', 'Side of the fireplace box', 'shell'); box(35.92, 37.3, 42.04, 42.16, 0, 4.3, wht, 'trim', 'Side of the fireplace box', 'shell');
    // mantel: three-step crown under a flat shelf
    box(35.82, 37.3, 36.58, 42.22, 3.90, 4.03, wht, 'trim', MF, 'shell'); box(35.70, 37.3, 36.47, 42.33, 4.03, 4.17, wht, 'trim', MF, 'shell'); box(35.57, 37.3, 36.38, 42.42, 4.17, 4.30, wht, 'trim', MF, 'shell');
    box(35.45, 37.3, 36.3, 42.5, 4.3, 4.72, wht, 'trim', MF, 'shell');
    box(36.5, 37.28, 36.7, 42.1, 4.72, ceil, fr, 'framing', 'Chimney chase above the mantel, family room side', 'shell');
    // built-in shelves between the fireplace and the sliders: two open shelves, front corner clipped toward the fireplace
    const shp = [[35.5, 46.1], [37.28, 46.1], [37.28, 42.14], [36, 42.14], [35.5, 42.7]];
    prism(shp, 2.85, 2.98, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); prism(shp, 1.1, 1.2, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix');
    box(35.5, 37.28, 46.0, 46.1, 0, 2.85, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); box(36, 37.28, 42.14, 42.24, 0, 2.85, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix'); box(35.7, 37.2, 44.05, 44.15, 0, 1.1, wht, 'trim', 'Built-in shelves beside the fireplace', 'fix');
    // bedroom side: tile face and floor hearth, smaller mantel with the same stepped crown
    box(38.5, 38.88, 36.83, 41.97, 3.85, 3.96, wht, 'trim', MB, 'shell'); box(38.5, 38.98, 36.74, 42.06, 3.96, 4.08, wht, 'trim', MB, 'shell'); box(38.5, 39.12, 36.64, 42.16, 4.08, 4.20, wht, 'trim', MB, 'shell');
    box(38.5, 39.3, 36.55, 42.25, 4.20, 4.5, wht, 'trim', MB, 'shell');
    tb(38.3, 40.1, 36.7, 42.1, 0.04, 0.09, 'Tile hearth, bedroom side', 38.8, 1.2 / 1.3);
    const TB = 'Tile surround, bedroom side';
    tb(38.52, 38.8, 36.9, Y0, 0, 4.1, TB, 38.8); tb(38.52, 38.8, Y1, 41.9, 0, 4.1, TB, 38.8); tb(38.52, 38.8, Y0, Y1, H1, 4.1, TB, 38.8); tb(38.52, 38.8, Y0, Y1, 0, H0, TB, 38.8);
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
  const ROUTES = [];
  (function buildSystems() {
    const AT = 9.7;
    // ---- Routing rules for the estimated pipes and wires (research/in-wall-routing.md) ----
    // 1. Nothing runs through open room air, glass, a door or a window. 2. Long runs go through the attic, lying on the ceiling framing,
    // so they climb over the vaulted rooms. 3. Drops come down inside interior stud walls behind the fixture; a fixture on an outside block
    // wall is reached from the nearest interior wall through its cabinet, or in the furring space when there is no other way.
    const PLANT = [36.6, 39.3, 18, 29.8];
    const ceilAt = (x, y) => { let h = 0; H.rooms.forEach(r => { if (x >= r[2] - 0.6 && x <= r[3] + 0.6 && y >= r[4] - 0.6 && y <= r[5] + 0.6) h = Math.max(h, r[7]); });
      if (x >= PLANT[0] && x <= PLANT[1] && y >= PLANT[2] && y <= PLANT[3]) h = Math.max(h, 12.5); if (!h) h = inside(x, y) ? 8 : 9; const rh = roofH(x, y); return isNaN(rh) ? h : Math.min(h, rh - 0.9); };
    function over(a, b, off) { // attic run from a to b in plan, stepping up and down with the ceiling below
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(L / 0.4)), pts = [];
      for (let i = 0; i <= n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, y = a[1] + (b[1] - a[1]) * i / n, q = [x, y, ceilAt(x, y) + off], p = pts[pts.length - 1];
        if (p && q[2] - p[2] > 0.25) pts.push([p[0], p[1], q[2]]); else if (p && p[2] - q[2] > 0.25) pts.push([q[0], q[1], p[2]]); pts.push(q); }
      return pts; }
    function path(nodes, off) { // a node is [x, y] for a point in the attic or [x, y, h] for an exact point
      let out = [];
      nodes.forEach((nd, i) => { const pv = nodes[i - 1]; if (nd.length === 2 && pv && pv.length === 2) out = out.concat(over(pv, nd, off).slice(1)); else out.push(nd.length === 2 ? [nd[0], nd[1], ceilAt(nd[0], nd[1]) + off] : nd); });
      return out.filter((q, i) => { const p = out[i - 1], n = out[i + 1]; if (!p || !n) return true; const u = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], v = [n[0] - q[0], n[1] - q[1], n[2] - q[2]], lu = Math.hypot(u[0], u[1], u[2]), lv = Math.hypot(v[0], v[1], v[2]); return lu < 1e-6 || lv < 1e-6 ? lu > 1e-6 : (u[0] * v[0] + u[1] * v[1] + u[2] * v[2]) / lu / lv < 0.9995; }); }
    function run(nodes, off, r, m, comp, label, grp) { const pts = path(nodes, off); ROUTES.push({ l: label, g: grp, p: pts }); tube(pts, r, m, comp, label, grp); }
    const cold = mat('pex', '#2f7fd6'), hot = mat('pex', '#d64a3a'), WX = 19.9, WB = 19.75, NW = 58.97, RW = 50.97;
    const pipe = (nodes, m, r, label) => run(nodes, m === hot ? 0.42 : 0.28, r, m, 'pex', label, 'plumb');
    // The 2019 re-pipe: tie in where the old slab main came up at the abandoned manifold, go up that wall, then trunks across the attic.
    pipe([[WX, -28, -1.5], [WX, 14.5, -1.5], [WX, 14.5]], cold, 0.07, 'Water service under the slab to the old manifold riser, then up inside the wall to the attic (route estimated; main shutoff not located)');
    pipe([[WX, 14.5], [19.3, 14.5], [19.3, 44]], cold, 0.05, 'Cold trunk in the attic over the south wing (estimated)');
    pipe([[19.3, 29.7], [58.3, 29.7], [58.3, 46.4]], cold, 0.05, 'Cold trunk in the attic to the north wing, over the vaulted family room (estimated)');
    pipe([[19.3, 19.85], [WX, 19.85], [WX, 19.85, 5.7], [18.8, 19.6, 5.7], [18.8, 19.6, 5]], cold, 0.05, 'Cold feed to the water heater');
    pipe([[18.2, 19.6, 5], [18.2, 19.6, 5.7], [WX, 19.35, 5.7], [WX, 19.35], [19.55, 19.35], [19.55, 44]], hot, 0.05, 'Hot from the water heater, up the wall and along the attic over the south wing (estimated)');
    pipe([[19.55, 29.95], [58.05, 29.95], [58.05, 46.65]], hot, 0.05, 'Hot trunk in the attic to the north wing (estimated)');
    pipe([[WX, 14.5], [0.5, 14.5], [0.5, 5], [-0.03, 5], [-0.03, 5, 1.5], [-0.9, 5, 1.5]], cold, 0.035, 'Cold PEX to the south hose bib, down the garage wall (route estimated)');
    // each fixture: name, cold route, hot route (or null). Routes start at a trunk, cross the attic to the wall, then drop inside it.
    const sw = (n, y, h, wx, sx, hotToo) => [n, [[19.3, y], [wx, y], [wx, y, h], [sx, y, h]], hotToo ? [[19.55, y + 0.2], [wx, y + 0.2], [wx, y + 0.2, h], [sx, y + 0.2, h]] : null];
    const b3 = (n, x, h, hotToo) => [n, [[x, 29.7], [x, 29.7, h], [x, 29.3, h]], hotToo ? [[x + 0.2, 29.95], [x + 0.2, 29.95, h], [x + 0.2, 29.3, h]] : null];
    [sw('the refrigerator ice maker', 17.9, 1.2, WX, 20.25), sw('the laundry sink', 22.8, 1.6, WX, 19.55, 1), sw('the washer box', 25.2, 3.5, WX, 19.62, 1),
      ['the kitchen sink, down the laundry wall and through the base cabinets', [[19.3, 28.2], [WX, 28.2], [WX, 28.2, 0.5], [25.3, 28.2, 0.5], [25.3, 28.2, 1.6]], [[19.55, 28.37], [WX, 28.37], [WX, 28.37, 0.5], [25.5, 28.37, 0.5], [25.5, 28.37, 1.6]]],
      ['the dishwasher, through the base cabinets', null, [[25.5, 28.37, 0.5], [27.7, 28.37, 0.5], [27.7, 26.7, 0.5]]],
      sw('the Bath 4 vanity', 36.9, 1.6, WB, 19.35, 1), sw('the Bath 4 toilet', 39.8, 0.7, WB, 19.35), sw('the Bath 4 tub and shower valve', 43.7, 3, WB, 19.45, 1),
      b3('the Bath 3 vanity', 40.3, 1.6, 1), b3('the Bath 3 toilet', 43.5, 0.7), b3('the Bath 3 tub and shower valve', 45.9, 3.5, 1),
      ['the toilet room off the tub bath (fixture position not confirmed)', [[49, 29.7], [49, 29.45], [49, 29.45, 0.7]], null],
      ['the primary tub bath vanity, down the closet wall and behind the cabinet', [[58.3, 34.7], [58.3, 34.7, 0.6], [NW, 34.7, 0.6], [NW, 32.3, 0.6], [NW, 32.3, 1.6]], [[58.05, 34.7], [58.05, 34.7, 0.8], [NW, 34.7, 0.8], [NW, 32.6, 0.8], [NW, 32.6, 1.6]]],
      ['the garden tub filler, along the wall and under the tub deck', [[NW, 32.3, 0.6], [NW, 29.4, 0.6], [58.3, 29.3, 0.6], [58.3, 29.3, 1.9]], [[NW, 32.6, 0.8], [NW, 29.2, 0.8], [58.05, 29.1, 0.8], [58.05, 29.1, 1.9]]],
      ['the north hose bib, through the block wall', [[NW, 31, 0.6], [NW, 31, 1.5], [59.9, 31, 1.5]], null],
      ['the primary shower valve, in the wall beside the windows', [[58.3, 46.4], [58.3, 46.4, 4]], [[58.05, 46.4], [58.05, 46.4, 4]]],
      ['the primary toilet, down the rear wall in the furring space (least certain)', [[58.3, 46.4], [54.6, 46.4], [54.6, RW], [54.6, RW, 0.7]], null],
      ['the primary shower bath vanity, down the rear wall in the furring space (least certain)', [[54.6, 46.4], [52, 46.4], [52, RW], [52, RW, 1.6]], [[58.05, 46.65], [52.2, 46.65], [52.2, RW], [52.2, RW, 1.6]]],
      ['the rear hose bib, through the block wall', [[52, RW, 1.2], [52, 51.9, 1.2]], null]
    ].forEach(f => { if (f[1]) pipe(f[1], cold, 0.035, 'Cold PEX to ' + f[0] + ' (route estimated)'); if (f[2]) pipe(f[2], hot, 0.035, 'Hot PEX to ' + f[0] + ' (route estimated)'); });
    const dw = mat('dwv', '#6d5a8c'), vt = mat('dwv', '#a99bc4'), D = -1.3;
    tube([[34.3, 31.5, D], [34.3, -3, D]], 0.19, dw, 'dwv', 'Main building drain under the slab (route estimated)', 'drain');
    tube([[34.3, -3, D], [34.3, -30, D - 1]], 0.19, dw, 'dwv', 'Sewer lateral to the street (owner maintained; route estimated)', 'drain');
    tube([[34.3, -3, D], [34.3, -3, 0.3]], 0.19, dw, 'dwv', 'Cleanout (location estimated)', 'drain');
    tube([[57, 49.5, D], [57, 27.3, D], [34.3, 27.3, D]], 0.15, dw, 'dwv', 'North branch: primary baths and Bath 3 (estimated)', 'drain');
    tube([[18.4, 43.7, D], [18.4, 31.5, D], [34.3, 31.5, D]], 0.15, dw, 'dwv', 'South branch: Bath 4, laundry, kitchen (estimated)', 'drain');
    [[24.7, 27.5, 1.4, 24.7, 31.5], [18.4, 22.8, 3, 18.4, 31.5], [18.7, 27.6, 1.4, 18.4, 31.5], [40.3, 28.3, 1.4, 40.3, 27.3], [43.5, 28.3, 0, 43.5, 27.3], [45.9, 27, 0, 45.9, 27.3], [18.4, 36.9, 1.4, 18.4, 36.9], [18.5, 39.8, 0, 18.4, 39.8], [18.2, 43.7, 0, 18.4, 43.7],
      [58, 32.3, 1.4, 57, 32.3], [56.6, 27, 0, 57, 27.3], [52, 50, 1.4, 57, 49.5], [57.2, 49.2, 0, 57, 49.2], [54.6, 50, 0, 57, 49.5]].forEach(q => tube([[q[0], q[1], q[2]], [q[0], q[1], D], [q[3], q[1], D], [q[3], q[4], D]], 0.09, dw, 'dwv', 'Fixture drain (estimated)', 'drain'));
    [[19.75, 41, 'Bath 4'], [20, 24.6, 'Laundry'], [20, 27.7, 'Kitchen'], [44.2, 29.45, 'Bath 3'], [58.6, 34.7, 'Primary tub bath'], [55.3, 51.25, 'Primary shower bath']].forEach(v => tube([[v[0], v[1], D], [v[0], v[1], roofH(v[0], v[1]) + 1]], 0.07, vt, 'dwv', 'Vent stack through the roof: ' + v[2] + ' (estimated)', 'drain'));
    const sv = mat('service', '#e0a019'), br = mat('wire', '#f0cf3a'), PY = 17.35, FW = -0.02, BW = 46.27;
    tube([[-6, -26, -2], [-2, -26, -2], [-2, 9.7, -2], [-1.05, 9.7, -2], [-1.05, 9.7, 4]], 0.08, sv, 'service', 'Underground service lateral to the meter (route estimated)', 'elec');
    run([[-0.8, 9.7, 5.4], [-0.03, 9.7, 5.4], [-0.03, 9.7], [7.7, 9.7], [7.7, PY], [7.7, PY, 6.3]], 0.6, 0.08, sv, 'service', 'Service feeder from the meter, up the wall, over the garage ceiling and down to the panel (route estimated)', 'elec');
    // Branch circuits leave the top of the panel inside the garage back wall, cross the attic, and drop inside a wall beside the first box.
    [['Range, 240 V', [['p', 22.3], [20, 22.3], [20, 22.3, 0.6]]], ['Air handler and heat strips', [[11.7, PY], [11.7, PY, 6.9], [11.7, 17.1, 6.9]]], ['Water heater', [['p', 21.1], [18.5, 21.1], [18.5, 21.1, 5.2], [18.5, 20.5, 5.2]]],
      ['Dryer, 240 V', [['p', 27.2], [20, 27.2], [20, 27.2, 3], [19.62, 27.2, 3]]], ['A/C condenser, to the disconnect outside', [[3.5, PY], [3.5, BW], [3.5, BW, 4], [3.5, 47.3, 4]]],
      ['Pool equipment, in conduit down the outside wall (1996 work, never inspected)', [[12.4, PY], [12.4, BW], [12.4, 47.25, 8.3], [12.4, 47.25, 3.5]]],
      ['Kitchen counter outlets (GFCI), through the half wall behind the sink', [['p', 28.75], [20, 28.75], [20, 28.75, 3.3], [24.5, 28.75, 3.3]]], ['Refrigerator', [['p', 16.9], [20, 16.9], [20, 16.9, 3], [20.2, 16.9, 3]]],
      ['Dining and living outlets, below the front window sill', [['p', 12.8], [53.5, 12.8], [53.5, FW], [53.5, FW, 1.2], [45, FW, 1.2]]], ['Bedroom 2', [['p', 13.05], [48, 13.05], [48, 24.25], [48, 24.25, 1.2]]],
      ['Primary bedroom', [['p', 31.2], [48.5, 31.2], [48.5, BW], [48.5, BW, 1.2]]], ['Primary baths (GFCI)', [['p', 31.45], [NW, 31.45], [NW, 31.45, 3.6]]], ['Bedroom 3', [[6, PY], [6, 32.45], [6, 32.45, 1.2]]], ['Bedroom 4', [[4.8, PY], [4.8, BW], [4.8, BW, 1.2]]],
      ['Bath 3 (GFCI)', [['p', 30.95], [39.6, 30.95], [39.6, 29.5], [39.6, 29.5, 3.6]]], ['Bath 4 (GFCI)', [['p', 36], [WB, 36], [WB, 36, 3.6]]],
      ['Family room fan and lights', [['p', 38], [28.5, 38], [28.5, 38, ceilAt(28.5, 38)]]], ['Lanai fans', [['p', 45.4], [32, 45.4], [32, 51.5], [32, 51.5, 9.06]]], ['Garage opener', [['p', 7.6], [10, 7.6], [10, 7.6, 8.75]]]
    ].forEach((c, i) => { const px = 7 + (i % 7) * 0.2; run([[px, PY, 6.3], [px, PY]].concat(c[1].map(n => n[0] === 'p' ? [px, n[1]] : n)), 0.5 + i * 0.03, 0.028, br, 'wire', 'Branch circuit: ' + c[0] + ' (representative route)', 'elec'); });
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
  edgeMat.toneMapped = false; edgeMat.userData.lin = 1; edgeMat.color.convertSRGBToLinear();
  // contact shading where interior walls meet the floor: one merged mesh of soft dark strips
  const contact = (function buildContact() {
    const c = document.createElement('canvas'); c.width = 4; c.height = 64; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 64, 0, 0);
    gr.addColorStop(0, 'rgba(0,0,0,.42)'); gr.addColorStop(0.35, 'rgba(0,0,0,.13)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 4, 64);
    const P = [], U = [], I = []; let n = 0; const w = 0.95, hh = 0.11;   // 0.07 ft above the floors, 0.03 ft above the floor patches, 0.02 ft above the bedroom hearth
    // walls drawn by two rooms on one line would stack two strips: merge the runs first
    const runs = {}; AOS.forEach(([d, pos, p, q, t]) => { const k = d + '|' + pos.toFixed(2) + '|' + t; (runs[k] = runs[k] || { d, pos, t, iv: [] }).iv.push([p, q]); });
    const AO = []; Object.keys(runs).forEach(k => { const r = runs[k]; let c = null; r.iv.sort((x, y) => x[0] - y[0]).forEach(v => { if (c && v[0] <= c[1] + 1e-6) c[1] = Math.max(c[1], v[1]); else { c = [v[0], v[1]]; AO.push([r.d, r.pos, c, r.t]); } }); });
    AO.forEach(([d, pos, iv, t]) => [-1, 1].forEach(s => { const p = iv[0], q = iv[1]; const e0 = pos + s * t / 2, e1 = e0 + s * w, mid = (p + q) / 2;
      if (!(d === 'X' ? inside(mid, e1) : inside(e1, mid))) return;
      (d === 'X' ? [[p, e0], [q, e0], [q, e1], [p, e1]] : [[e0, p], [e0, q], [e1, q], [e1, p]]).forEach((v, i) => { P.push(v[0], hh, -v[1]); U.push(0.5, i < 2 ? 0 : 1); });
      I.push(n, n + 1, n + 2, n, n + 2, n + 3); n += 4; }));
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(P, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); geo.setIndex(I);
    const me = new T.Mesh(geo, new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), color: 0x000000, transparent: true, depthWrite: false, side: T.DoubleSide, toneMapped: false }));
    me.material.userData.lin = 1; me.renderOrder = 1; G.shell.add(me); return me;
  })();
  // warm lights at the fixtures for walk mode; a small pool that follows the camera to the nearest fixtures
  const FIXL = [[28.5, 38, 8.4, 2.1, 22], [45.3, 38.3, 8.0, 1.7, 18], [26, 6.8, 7.6, 1.7, 18], [35.8, 8.6, 8.4, 1.6, 18], [26.8, 16.2, 7.5, 1.4, 14], [24, 24, 9, 1.5, 16], [34.5, 22, 9, 1.3, 16],
    [40.35, 28.4, 6.6, 1.0, 10], [18.6, 36.9, 6.6, 1.0, 10], [58.2, 32.35, 6.6, 1.0, 10], [51.95, 50.1, 6.6, 1.0, 10], [6.5, 26.8, 7.4, 1.3, 15], [6.9, 40.6, 7.4, 1.3, 15], [48.7, 18.6, 7.4, 1.3, 15], [48, 6, 9, 1.4, 18], [16.5, 25, 7.4, 1.1, 11], [10, 8, 8.2, 1.3, 20], [56, 39.5, 7.4, 1.0, 11], [15.5, 31, 7.4, 1.0, 11]];
  const walkL = new T.Group(); walkL.visible = false; scene.add(walkL);
  const lpool = []; for (let i = 0; i < (LOW ? 3 : 6); i++) { const p = new T.PointLight(lin(0xfff0dc), 0, 18, 2); lpool.push(p); walkL.add(p); }
  const skyL = new T.SpotLight(lin(0xdcebff), 1.8, 18, 0.95, 1, 1); skyL.position.set(29, 12, -42.5); skyL.target.position.set(29, 0, -42.5); walkL.add(skyL); walkL.add(skyL.target);
  const winL = new T.PointLight(lin(0xe6f0ff), 1.1, 17, 2); winL.position.set(29, 5, -43.5); walkL.add(winL);
  function aimLights() { const c = cam.position;
    FIXL.map(f => [f, (f[0] - c.x) * (f[0] - c.x) + (f[1] + c.z) * (f[1] + c.z)]).sort((a, b) => a[1] - b[1]).slice(0, lpool.length)
      .forEach((q, i) => { const f = q[0]; lpool[i].position.set(f[0], f[2], -f[1]); lpool[i].intensity = f[3] * 0.8; lpool[i].distance = f[4]; }); }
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
      e.m.color.set(col).convertSRGBToLinear(); e.m.envMapIntensity = e.env * (st.view === 'walk' ? (e.envW || 0.3) : 1); const tx = st.heat ? null : (sw && sw.tex) || e.tex; if ((e.m.map || null) !== (tx ? TEX[tx] : null)) applyTex(e.m, tx);
      const g = ghost && e.shell, op = g ? Math.min(e.op, 0.09) : e.op;
      e.m.transparent = op < 1; e.m.opacity = op; e.m.depthWrite = op >= 1;
      e.m.clippingPlanes = cut && e.shell ? [CUT] : null; e.m.needsUpdate = true;
    });
    edgeMat.clippingPlanes = cut ? [CUT] : null; edgeMat.opacity = ghost ? 0.13 : 0.22; edgeMat.needsUpdate = true;
    renderer.toneMapping = st.heat ? T.NoToneMapping : T.ACESFilmicToneMapping; if (contact) contact.visible = !ghost && !st.heat;
    sun.castShadow = !ghost; renderer.shadowMap.needsUpdate = true; touch();
  }
  function refreshLayers() {
    const walk = st.view === 'walk';
    G.roof.visible = walk || st.walls === 'solid' || st.walls === 'ghost';
    G.ceil.visible = walk; edgeLines.forEach(l => { l.visible = !walk; });
    cam.near = walk ? 0.3 : 1.5; cam.updateProjectionMatrix();
    walkAmb.intensity = walk ? 0.1 : 0; walkL.visible = walk; hemi.intensity = walk ? 0.24 : 0.5; renderer.toneMappingExposure = walk ? 0.7 : 0.78; if (dome) dome.visible = st.view !== 'plan'; if (walk) aimLights();
    mats.forEach(e => { e.m.envMapIntensity = e.env * (walk ? (e.envW || 0.3) : 1); e.m.polygonOffset = e.op >= 1 && (!walk || !!e.po); });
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
  function sameThing(o) { const u = o.userData; if (u.room && u.slot) return picks.filter(p => p.userData.room === u.room && p.userData.slot === u.slot && p.userData.l === u.l); return picks.filter(p => p.userData.c === u.c && p.userData.l === u.l); }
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
  roomLabels.forEach(r => { const b = document.createElement('button'); b.className = 'rl'; b.type = 'button'; b.innerHTML = '<b></b><i></i>'; b.firstChild.textContent = r.name; b.lastChild.textContent = (r.w * SX).toFixed(0) + ' × ' + (r.d * SY).toFixed(0) + ' ft'; b.addEventListener('click', () => focusRoom(r.id)); labEl.appendChild(b); r.el = b; r.p = W(r.X, r.Y, 0.6); });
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
    if (typeof chipDoor !== 'undefined' && chipDoor && chipDoor.p) { v3.copy(chipDoor.p).project(cam); if (v3.z > 1) doorChip.style.display = 'none'; else { const cx = Math.max(-0.8, Math.min(0.8, v3.x)), cy = Math.max(-0.7, Math.min(0.75, v3.y)); doorChip.style.display = ''; doorChip.style.transform = 'translate(-50%,-50%) translate(' + ((cx + 1) / 2 * vw).toFixed(1) + 'px,' + ((1 - cy) / 2 * vh).toFixed(1) + 'px)'; } }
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
    if (dirty || k || m) { dirty = false; if (st.view === 'walk') aimLights(); renderer.render(scene, cam); overlays(); drawMini(); if (st.view === 'walk') { const rm = roomAt(wcur.p.x, -wcur.p.z); if (rm !== lastRoom) { lastRoom = rm; emit('room', rm); } } }
    requestAnimationFrame(frame);
  }
  function setAsOf(v) { st.asOf = v; refreshMaterials(); }
  function setSwaps(s) { st.swaps = s || {}; refreshMaterials(); }
  function setHeat(b) { st.heat = b; refreshMaterials(); emit('change'); }

  refreshLayers(); refreshMaterials(); resize(); requestAnimationFrame(frame);
  // one-off: colours of materials not made by mat() move to linear space; flat UI materials skip tone mapping
  { const own = new Set(mats.map(e => e.m)); scene.traverse(o => { const m = o.material; if (!m || own.has(m) || m.userData.lin) return; m.userData.lin = 1; if (m.color) m.color.convertSRGBToLinear(); if (m.isMeshBasicMaterial || m.isLineBasicMaterial) m.toneMapped = false; }); hlMat.toneMapped = false; hvMat.toneMapped = false; }
  (function fitSun() { const c = sun.shadow.camera, v = new T.Vector3(), b = new T.Box3(); c.position.copy(sun.position); c.lookAt(sun.target.position); c.updateMatrixWorld();
    const inv = new T.Matrix4().copy(c.matrixWorld).invert();
    [-10, 68].forEach(X => [-34, 80].forEach(Y => [-5, 18].forEach(hh => b.expandByPoint(v.set(X, hh, -Y).applyMatrix4(inv)))));
    c.left = b.min.x; c.right = b.max.x; c.bottom = b.min.y; c.top = b.max.y; c.near = Math.max(1, -b.max.z - 4); c.far = -b.min.z + 4; c.updateProjectionMatrix(); renderer.shadowMap.needsUpdate = true; })();
  // ---------- closet and pantry doors that can be opened ----------
  // "Open" hides the door panels and leaves an invisible stand-in in the opening, so the spot can still be clicked to close it again.
  const doors = {};
  picks.forEach(o => { const u = o.userData; if (u.c !== 'idoor' || u.noedge || !/closet door|pantry door|toilet room door/i.test(u.l || '') || /^Closet door \(/.test(u.l)) return; (doors[u.l] = doors[u.l] || { id: u.l, meshes: [], open: false }).meshes.push(o); u.door = u.l; });
  const doorChip = document.createElement('button'); doorChip.type = 'button';
  doorChip.style.cssText = 'position:absolute;left:0;top:0;z-index:6;display:none;font:600 13px/1 system-ui,sans-serif;padding:8px 12px;border-radius:16px;border:1px solid rgba(0,0,0,.25);background:#fff;color:#14242c;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer;white-space:nowrap';
  wrap.appendChild(doorChip); let chipDoor = null;
  function doorBox(d) { return boxOf(d.meshes); }
  function setDoor(id, open) { const d = doors[id]; if (!d || d.open === !!open) return; d.open = !!open;
    d.meshes.forEach(m => { m.visible = !d.open; });
    if (d.open && !d.proxy) { const b = doorBox(d), sz = b.getSize(new T.Vector3()), c = b.getCenter(new T.Vector3());
      d.proxy = new T.Mesh(new T.BoxGeometry(Math.max(sz.x, 0.1), sz.y, Math.max(sz.z, 0.1)), new T.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })); d.proxy.position.copy(c);
      d.proxy.userData = { c: 'idoor', l: id, g: 'shell', door: id }; d.proxy.material.userData.lin = 1; G.shell.add(d.proxy); }
    if (d.proxy) { d.proxy.visible = d.open; const i = picks.indexOf(d.proxy); if (d.open && i < 0) picks.push(d.proxy); if (!d.open && i > -1) picks.splice(i, 1); }
    renderer.shadowMap.needsUpdate = true; if (st.sel && st.sel.label === id) select(d.open ? d.proxy : d.meshes[0]); touch(); emit('door', { id, open: d.open }); }
  function toggleDoor(id) { const d = doors[id]; if (d) setDoor(id, !d.open); }
  function doorChipUpdate() { const u = st.sel && st.sel.meshes && st.sel.meshes[0] && st.sel.meshes[0].userData, d = u && u.door && doors[u.door]; chipDoor = d || null;
    if (!d) { doorChip.style.display = 'none'; return; } doorChip.textContent = d.open ? 'Close door' : 'Open door'; const b = doorBox(d), c = b.getCenter(new T.Vector3()); d.p = new T.Vector3(c.x, c.y + 0.6, c.z); touch(); }
  doorChip.addEventListener('click', e => { e.stopPropagation(); if (chipDoor) toggleDoor(chipDoor.id); });
  on('select', doorChipUpdate);
  window.TW = { routes: ROUTES, doors, setDoor, toggleDoor, st, H, Q, NOW, STAT, info, swapFor, on, setView, setWalls, setSys, solo, VIEWS, moveTo, fit, select, selectComp, focusRoom, meshesOf, anchorOf, setPins, setAsOf, setSwaps, setHeat, walkCmd, walkTo, walkPose, roomAt, W, touch, ym, ymStr, ymNice, sceneBg,
    focusPoint: (at, r) => { if (st.view === 'walk') setView('3d'); moveTo({ t: W(at[0], at[2], at[1]), r: r || 30, ph: 1.0 }); } };
})();
