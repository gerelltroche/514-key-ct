// Reflection probes: a cube captured at each room centre, prefiltered for roughness, one face per frame. Every probe has the same size so all materials share programs.
import { T, W, V3 } from './util.js';
const faces = [[[1, 0, 0], [0, -1, 0]], [[-1, 0, 0], [0, -1, 0]], [[0, 1, 0], [0, 0, 1]], [[0, -1, 0], [0, 0, -1]], [[0, 0, 1], [0, -1, 0]], [[0, 0, -1], [0, -1, 0]]];
const FILTER = `uniform samplerCube src; uniform float rough, lodB, texel, lim; varying vec3 vDir;
float rad(uint b){ b=(b<<16u)|(b>>16u); b=((b&0x55555555u)<<1u)|((b&0xAAAAAAAAu)>>1u); b=((b&0x33333333u)<<2u)|((b&0xCCCCCCCCu)>>2u); b=((b&0x0F0F0F0Fu)<<4u)|((b&0xF0F0F0F0u)>>4u); b=((b&0x00FF00FFu)<<8u)|((b&0xFF00FF00u)>>8u); return float(b)*2.3283064365386963e-10; }
void main(){ vec3 N = normalize(vDir); if (rough < .001) { gl_FragColor = vec4(min(textureLod(src, N, 0.).rgb, vec3(lim)), 1.); return; }
  vec3 up = abs(N.y) < .9 ? vec3(0., 1., 0.) : vec3(1., 0., 0.), X = normalize(cross(up, N)), Y = cross(N, X); vec3 c = vec3(0.); float w = 0.;
#ifdef COS
  for (uint i = 0u; i < 96u; i++) { float u = (float(i)+.5)/96., v = rad(i)*6.2831853, s = sqrt(u); vec3 L = X*(s*cos(v)) + Y*(s*sin(v)) + N*sqrt(1. - u); c += min(textureLod(src, L, lodB).rgb, vec3(lim)); w += 1.; }
#else
  float a = rough*rough; for (uint i = 0u; i < 48u; i++) { float u = (float(i)+.5)/48., v = rad(i)*6.2831853, ct = sqrt((1. - u)/(1. + (a*a - 1.)*u)), st = sqrt(1. - ct*ct); vec3 H = X*(st*cos(v)) + Y*(st*sin(v)) + N*ct, L = reflect(-N, H); float nl = dot(N, L); if (nl <= 0.) continue;
    float d = ct*ct*(a*a - 1.) + 1., pdf = a*a/(3.14159265*d*d)*.25; float sa = 1./(48.*pdf + 1e-4); float lod = max(0., .5*log2(sa/texel) + .6); c += min(textureLod(src, L, lod).rgb, vec3(lim))*nl; w += nl; }
#endif
  gl_FragColor = vec4(c/max(w, 1e-4), 1.); }`;

export class Prefilter {
  constructor(renderer, size) { this.r = renderer; this.size = size; this.maxLod = Math.log2(size) - 3; this.src = new T.WebGLCubeRenderTarget(size, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, depthBuffer: true }); this.src.texture.mipmapsAutoUpdate = false;
    const mk = cos => new T.ShaderMaterial({ uniforms: { src: { value: this.src.texture }, rough: { value: 0 }, lodB: { value: 0 }, lim: { value: 60 }, texel: { value: 12.566 / (6 * size * size) }, face: { value: new T.Matrix3() } }, defines: cos ? { COS: 1 } : {}, depthTest: false, depthWrite: false, blending: T.NoBlending, side: T.DoubleSide,
      vertexShader: 'uniform mat3 face; varying vec3 vDir; void main(){ vDir = face*vec3(position.xy, 1.); gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: FILTER });
    this.ggx = mk(false); this.cos = mk(true); const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); this.mesh = new T.Mesh(g, this.ggx); this.mesh.frustumCulled = false; this.cam = new T.Camera(); this.scene = new T.Scene(); this.scene.add(this.mesh);
    this.mats = faces.map(([f, u]) => { const F = new V3(...f), U = new V3(...u), R = new V3().crossVectors(F, U); return new T.Matrix3().set(R.x, U.x, F.x, R.y, U.y, F.y, R.z, U.z, F.z); });
    this.face = new T.PerspectiveCamera(-90, 1, .1, 900); }
  target() { const t = new T.WebGLCubeRenderTarget(this.size, { type: T.HalfFloatType, generateMipmaps: false, minFilter: T.LinearMipmapLinearFilter, depthBuffer: false }); for (let l = 0; l <= this.maxLod; l++) t.texture.mipmaps.push({ width: this.size >> l, height: this.size >> l }); t.texture.isPMREMTexture = true; t.texture.name = 'probe'; return t; }
  capture(scene, pos, i, near = .1) { const c = this.face, [f, u] = faces[i]; // a negative fov turns the image half a turn, which gives the cube-face orientation without flipping triangle winding
    c.near = near; c.fov = -90; c.position.copy(pos); c.up.set(-u[0], -u[1], -u[2]); c.lookAt(pos.x + f[0], pos.y + f[1], pos.z + f[2]); c.updateProjectionMatrix(); c.updateMatrixWorld(true);
    if (i === 5) this.src.texture.mipmapsAutoUpdate = true; this.r.setRenderTarget(this.src, i); this.r.clear(); this.r.render(scene, c); this.src.texture.mipmapsAutoUpdate = false; }
  filter(dst, lod) { const cos = lod === this.maxLod, m = cos ? this.cos : this.ggx, r = 1 - Math.sqrt(1 - lod / this.maxLod); this.mesh.material = m; m.uniforms.rough.value = r; m.uniforms.lodB.value = Math.max(0, Math.log2(this.size) - 4); const s = this.size >> lod;
    for (let f = 0; f < 6; f++) { m.uniforms.face.value.copy(this.mats[f]); dst.viewport.set(0, 0, s, s); this.r.setRenderTarget(dst, f, lod); this.r.render(this.scene, this.cam); } dst.viewport.set(0, 0, this.size, this.size); }
}

export class Probes {
  constructor(E, size) { this.E = E; this.pf = new Prefilter(E.renderer, size); this.list = {}; this.queue = []; this.job = null; this.sky = this.pf.target(); this.epoch = 0;
    const H = E.H, R = id => H.rooms.find(r => r[0] === id);
    const add = (id, ids, at, pad = .15) => { const rs = ids.map(R).filter(Boolean); if (!rs.length) return; const x0 = Math.min(...rs.map(r => r[2])) - pad, x1 = Math.max(...rs.map(r => r[3])) + pad, y0 = Math.min(...rs.map(r => r[4])) - pad, y1 = Math.max(...rs.map(r => r[5])) + pad, h = Math.max(...rs.map(r => r[7]));
      const c = at || [(x0 + x1) / 2, (y0 + y1) / 2, 4.6]; const p = { id, rooms: ids, min: new V3(x0, -.02, -y1), max: new V3(x1, h, -y0), pos: W(...c), rt: null, epoch: -1, users: [] }; this.list[id] = p; for (const i of ids) this.byRoom[i] = p; };
    this.byRoom = {};
    add('great', ['kitchen', 'gallery', 'family'], [31.5, 30, 5]); add('foyer', ['foyer', 'foyer2'], [36.5, 9.5, 5]); add('primary', ['primary', 'bay'], [45, 39, 4.8]); add('tub', ['tubbathA', 'tubbathB'], [55.2, 30, 5]); add('showerb', ['showerA', 'showerB'], [56, 47.6, 5]); add('halls', ['hall', 'hall2'], [15.5, 31.2, 5]); add('garage', ['garage', 'garage2'], [10, 6, 5]);
    for (const r of H.rooms) if (!this.byRoom[r[0]]) add(r[0], [r[0]]);
    this.lanai = { id: 'lanai', rooms: [], min: new V3(-3, -.4, -76), max: new V3(48, 9.5, -46.5), pos: W(30, 57, 4.5), rt: null, epoch: -1, users: [], out: true };
  }
  /** Best picture available now: the room's own, else the big room's (never the sky indoors once anything is captured). */
  texFor(p) { const g = this.list.great; return p && p.rt ? p.rt.texture : p && !p.out && g && g.rt ? g.rt.texture : this.sky.texture; }
  /** Re-capture just these. */
  again(list) { for (const p of list) p.epoch = -1; if (this.job && list.includes(this.job.p)) this.job = null; }
  /** Re-capture everything; the nearest rooms go first. */
  dirty() { this.epoch++; this.job = null; }
  next(cam, wide) { let best = null, bd = 1e9; for (const p of [...Object.values(this.list), this.lanai]) { if (p.epoch === this.epoch || !p.users.length) continue; const inB = cam.x > p.min.x - 1 && cam.x < p.max.x + 1 && cam.z > p.min.z - 1 && cam.z < p.max.z + 1; const d = inB ? 0 : cam.distanceTo(p.pos); if (p.id === 'great' && !p.rt) return p; if (!wide && d > 32) continue; if (d < bd) { bd = d; best = p; } } return best; }
  /** One unit of work; returns true while there is more. */
  step(cam, wide) {
    if (!this.job) { const p = this.next(cam, wide); if (!p) return false; this.job = { p, i: 0, epoch: this.epoch }; }
    const j = this.job, E = this.E; if (j.i < 6) { E.withCaptureState(() => this.pf.capture(E.scene, j.p.pos, j.i)); j.i++; return true; }
    // The first picture of a room is filled in out of sight. Shown half done its rough levels are still black, and brass and dark wood flashed black with it.
    const rt = j.p.rt || (j.p.wip ||= this.pf.target()); this.pf.filter(rt, j.i - 6); j.i++;
    if (j.i > 6 + this.pf.maxLod) { j.p.rt = rt; j.p.wip = null; j.p.epoch = j.epoch; for (const m of j.p.users) m.envMap = j.p.rt.texture; if (j.p.id === 'great') for (const q of Object.values(this.list)) if (!q.rt) for (const m of q.users) m.envMap = j.p.rt.texture; this.job = null; } return true; }
  captureSky() { this.pf.ggx.uniforms.lim.value = this.pf.cos.uniforms.lim.value = 900; const E = this.E, s = E.sky, u = s.u, d = u.uDisc.value; u.uDisc.value = 0; u.uEnv.value = d * (E.envSun || 0); s.scene.add(s.mesh); for (let i = 0; i < 6; i++) this.pf.capture(s.scene, new V3(), i); for (let l = 0; l <= this.pf.maxLod; l++) this.pf.filter(this.sky, l); E.scene.add(s.mesh); u.uDisc.value = d; u.uEnv.value = 0; this.job = null; this.pf.ggx.uniforms.lim.value = this.pf.cos.uniforms.lim.value = 60; }
}
