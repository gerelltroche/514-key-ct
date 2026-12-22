import * as T from '../vendor/three/three.module.js';
export { T };
export const V3 = T.Vector3;
/** Plan feet (X north, Y west, h up) to three.js space. */
export const W = (X, Y, h = 0) => new V3(X, h, -Y);
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = t => t * t * (3 - 2 * t);
export const ease = t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
export const damp = (a, b, tau, dt) => lerp(a, b, 1 - Math.exp(-dt / tau));
/** Feet and whole inches. Room geometry is only good to about a foot, so labels never claim more. */
export const ftIn = f => { const i = Math.round(f * 12), ft = Math.floor(i / 12), n = i % 12; return (ft ? ft + '\u2032' + (n ? ' ' : '') : '') + (n || !ft ? n + '\u2033' : ''); };
export const lum = c => c.r * .2126 + c.g * .7152 + c.b * .0722;
export const el = (tag, cls, parent) => { const e = document.createElement(tag); if (cls) e.className = cls; if (parent) parent.appendChild(e); return e; };

// One full-screen triangle for every image pass.
const tri = new T.BufferGeometry(); tri.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); tri.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
const fsCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), fsScene = new T.Scene(), fsMesh = new T.Mesh(tri); fsMesh.frustumCulled = false; fsScene.add(fsMesh); fsScene.matrixWorldAutoUpdate = false;
export const VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export function pass(uniforms, frag, opt = {}) {
  const u = {}; for (const k in uniforms) u[k] = { value: uniforms[k] };
  return new T.ShaderMaterial(Object.assign({ uniforms: u, vertexShader: VERT, fragmentShader: 'varying vec2 vUv;\n' + frag, depthTest: false, depthWrite: false, blending: T.NoBlending, toneMapped: false }, opt));
}
export function blit(renderer, mat, target, face, mip) { fsMesh.material = mat; renderer.setRenderTarget(target, face, mip); renderer.render(fsScene, fsCam); }
export function rt(w, h, o = {}) { return new T.WebGLRenderTarget(w, h, Object.assign({ type: T.HalfFloatType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false }, o)); }
