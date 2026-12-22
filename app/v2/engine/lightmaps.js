// Light layers. Each baked layer (sky, day, gold, lamp) is one image; the mix is composited on the GPU into one HDR texture per atlas,
// which every material samples as a stock lightMap. Changing the light only re-runs this pass.
import { T, pass, blit, rt } from './util.js';
const N = 5;
const FRAG = `uniform sampler2D a[${N}]; uniform vec3 w[${N}]; uniform sampler2D ao; uniform float aoK; uniform vec3 add;
vec3 d(vec4 t){ return t.rgb*t.rgb*t.rgb; }
void main(){ vec3 c = add; ${[...Array(N).keys()].map(i => `if (w[${i}].g > 0.) c += d(texture2D(a[${i}], vUv)) * w[${i}];`).join(' ')}
  if (aoK > 0.) { float k = texture2D(ao, vUv).r; c *= mix(1., k, aoK); } gl_FragColor = vec4(c, 1.); }`;

export class Lightmaps {
  constructor(renderer, base, tier) {
    this.r = renderer; this.base = base + 'lm/'; this.tier = tier; this.atlases = {}; this.gain = {}; this.dead = 0;
    const px = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); px.needsUpdate = true; this.black = px;
    this.mat = pass({ a: Array(N).fill(px), w: [...Array(N)].map(() => new T.Vector3()), ao: px, aoK: 0, add: new T.Vector3() }, FRAG);
    const f = renderer.extensions.has('EXT_color_buffer_float');
    this.fmt = f ? { type: T.UnsignedInt101111Type, format: T.RGBFormat } : { type: T.HalfFloatType };
  }
  async init() { if (/[?&]nolm/.test(location.search)) return false; try { const r = await fetch(this.base + 'manifest.json'); if (r.ok) this.man = (await r.json()).atlases; } catch (e) { /* no bake yet */ }
    for (const k in this.man || {}) this.atlases[k] = { name: k, size: 0, src: {}, rt: null, layers: this.man[k].layers, full: this.man[k].size, w: null }; return !!this.man; }
  tex(name) { const a = this.atlases[name]; if (!a) return null; if (!a.rt) { const s = this.half ? a.full / 2 : a.full; a.rt = rt(s, s, this.fmt); a.rt.texture.channel = 1; a.rt.texture.anisotropy = 2; a.rt.texture.name = 'lm_' + name; } return a.rt.texture; }
  get half() { return this.tier === 'low'; }
  file(L) { return this.half ? L.small || L.file.replace(/(\.\w+)$/, '_s$1') : L.file; }
  /** Make sure the source images of these layers are on the GPU. */
  async need(layers, only) {
    const jobs = [];
    for (const a of Object.values(this.atlases)) { if (only && a.name !== only) continue;
      for (const l of layers) { const L = a.layers[l]; if (!L || a.src[l]) continue;
        jobs.push((async () => { let b = L.blob; if (!b) { let r = await fetch(this.base + this.file(L)); if (!r.ok) r = await fetch(this.base + L.file); if (!r.ok) return; b = L.blob = await r.blob(); }
          const im = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), t = new T.Texture(im); t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = T.LinearFilter; t.colorSpace = T.NoColorSpace; t.needsUpdate = true;
          if (a.src[l]) { im.close(); return; } a.src[l] = t; this.r.initTexture(t); im.close && im.close(); })().catch(e => console.warn('lightmap', a.name, l, e.message))); } }
    await Promise.all(jobs);
  }
  /** The bake stores true irradiance, which is what three.js expects of a lightMap. mix: {layer: [r,g,b]} ; gain per atlas; furn: 0..1 how much of the furniture contact shade to use */
  compose(mix, furn, addAll) {
    const u = this.mat.uniforms, old = this.r.getRenderTarget();
    for (const a of Object.values(this.atlases)) { if (!a.rt) continue; const g = this.gain[a.name] ?? 1; let i = 0, ok = false;
      for (const l in a.layers) { if (l === 'furnao') continue; const t = a.src[l], m = mix[l]; if (!m || !(m[0] + m[1] + m[2] > 1e-6)) continue; if (!t) continue; if (i >= N) break; const k = a.layers[l].range * g;
        u.a.value[i] = t; u.w.value[i].set(Math.max(1e-7, m[0] * k), Math.max(1e-7, m[1] * k), Math.max(1e-7, m[2] * k)); i++; ok = true; }
      for (; i < N; i++) { u.a.value[i] = this.black; u.w.value[i].set(0, 0, 0); }
      const f = a.src.furnao; u.ao.value = f || this.black; u.aoK.value = f ? furn : 0; const ad = addAll && addAll[a.name]; u.add.value.set(...(ad || [0, 0, 0]));
      if (ok || !a.w) { blit(this.r, this.mat, a.rt); a.w = 1; } }
    this.r.setRenderTarget(old);
  }
  /** Drop the source images from the GPU; the composited result stays. */
  free() { for (const a of Object.values(this.atlases)) { for (const l in a.src) a.src[l].dispose(); a.src = {}; } }
  /** Keep only these layers (desktop keeps everything). */
  bytes() { let n = 0; for (const a of Object.values(this.atlases)) { const s = this.half ? a.full / 2 : a.full; n += s * s * (4 * Object.keys(a.src).length + (a.rt ? 4 : 0)); } return n; }
}
