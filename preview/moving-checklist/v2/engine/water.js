// Pool and spa. The surface carries ripples, fresnel reflection and sun glints; the depth tint and caustics are applied to the pool shell under it.
import { T, V3 } from './util.js';
const CAU = `
float cau(vec2 p, float t){ vec2 q = mod(p*.9, 6.2831853) - 250.; vec2 i = q; float c = 1.; for (int n = 0; n < 4; n++) { float s = t*(1. - 3.5/float(n + 1)); i = q + vec2(cos(s - i.x) + sin(s + i.y), sin(s - i.y) + cos(s + i.x)); c += 1./length(vec2(q.x/(sin(i.x + s)/.005), q.y/(cos(i.y + s)/.005))); } c = 1.17 - pow(c/4., 1.4); return pow(abs(c), 8.); }`;
export class Water {
  constructor(E) { this.E = E; this.boxes = [new T.Vector4(1e6, 1e6, -1e6, -1e6), new T.Vector4(1e6, 1e6, -1e6, -1e6)]; this.levels = new T.Vector2(-99, -99); this.meshes = [];
    this.u = { uWBox: { value: this.boxes }, uWLev: { value: this.levels }, uTime: { value: 0 }, uSunK: { value: new V3() }, uSunDir: { value: new V3(0, 1, 0) } }; }
  material() { if (this.m) return this.m; const E = this.E, noise = E.sky.noise;
    this.m = new T.ShaderMaterial({ uniforms: Object.assign({ envMap: { value: E.probes.sky.texture }, noise: { value: noise }, uDeep: { value: new V3(.004, .05, .075) }, uAmb: { value: new V3(1, 1, 1) } }, this.u), transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, toneMapped: false,
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }',
      fragmentShader: `uniform samplerCube envMap; uniform sampler2D noise; uniform float uTime; uniform vec3 uDeep, uAmb, uSunK, uSunDir; uniform vec4 uWBox[2]; varying vec3 vW;
float h(vec2 p, float a){ return texture2D(noise, p*.11 + uTime*vec2(.012, .007)).r*.6 + texture2D(noise, p*.23*mat2(.8, .6, -.6, .8) - uTime*vec2(.011, .019)).g*.4 + a*(texture2D(noise, p*.9 + uTime*vec2(.13, -.09)).r + texture2D(noise, p*.8 - uTime*vec2(.1, .15)).g)*.5; }
void main(){ vec2 p = vW.xz; bool spa = p.x > uWBox[1].x && p.x < uWBox[1].z && p.y > uWBox[1].y && p.y < uWBox[1].w; float a = spa ? 1.1 : .05, e = .12, k = spa ? .55 : .34; vec3 v = cameraPosition - vW; float dist = length(v); v /= dist;
  float c = h(p, a); k *= 1./(1. + dist*.012); vec3 n = normalize(vec3((c - h(p + vec2(e, 0.), a))*k/e, 1., (c - h(p + vec2(0., e), a))*k/e)); if (v.y < 0.) n = -n;
  float nv = max(dot(n, v), 0.), F = .02 + .98*pow(1. - nv, 5.); vec3 r = reflect(-v, n); r.y = abs(r.y); vec3 rf = min(textureLod(envMap, r, .6).rgb, vec3(30.));
  float g = pow(max(dot(r, uSunDir), 0.), 1400.)*130. + pow(max(dot(r, uSunDir), 0.), 160.)*1.4; vec3 col = rf*F + uSunK*g*F; float al = clamp(F + .1, 0., 1.); col += uDeep*uAmb*(1. - F)*.35; if (spa) { float f = smoothstep(.62, .8, texture2D(noise, p*.5 + uTime*.05).r*.5 + texture2D(noise, p*.9 - uTime*.07).g*.5); col += uAmb*.05*f; al += .1*f; }
  gl_FragColor = vec4(col, al); }` }); this.m.name = 'water'; return this.m; }
  /** Adds caustics and absorption to a pool-shell material. */
  under(m) { const u = this.u, prev = m.onBeforeCompile; m.defines.UNDERWATER = 1; m.customProgramCacheKey = () => 'v2w';
    m.onBeforeCompile = sh => { prev(sh); Object.assign(sh.uniforms, u); sh.fragmentShader = sh.fragmentShader.replace('#include <map_pars_fragment>', '#include <map_pars_fragment>\nuniform vec4 uWBox[2]; uniform vec2 uWLev; uniform float uTime; uniform vec3 uSunK;' + CAU)
      .replace('#include <opaque_fragment>', `{ vec3 w = wPos(); for (int i = 0; i < 2; i++) { vec4 b = uWBox[i]; float dz = uWLev[i] - w.y; if (dz > 0. && w.x > b.x - .1 && w.x < b.z + .1 && w.z > b.y - .1 && w.z < b.w + .1) { float path = dz*(1.15 + .9*(1. - abs(normalize(cameraPosition - w).y))); outgoingLight *= exp(-vec3(.165, .034, .022)*path);
        #ifdef USE_LIGHTMAP
          float k = cau(w.xz*.8 + w.y*.35, uTime*.55) - .32; outgoingLight *= 1. + k*1.5*smoothstep(0., .6, dz)*exp(-dz*.09)*uSunK.x; outgoingLight += diffuseColor.rgb*vec3(.02, .16, .2)*lightMapTexel.rgb*.22*(1. - exp(-path*.25));
        #endif
        break; } } }\n#include <opaque_fragment>`); }; m.needsUpdate = true; }
  add(mesh) { const b = new T.Box3().setFromObject(mesh), spa = /spa/i.test(mesh.userData.l || ''), i = spa ? 1 : 0; this.meshes.push(mesh); mesh.renderOrder = 5; const q = this.boxes[i]; q.set(Math.min(q.x, b.min.x), Math.min(q.y, b.min.z), Math.max(q.z, b.max.x), Math.max(q.w, b.max.z)); this.levels.setComponent(i, b.max.y); }
}
