// Sky: single-scattering atmosphere baked to a small table when the sun moves, then a dome shader adds the sun disc, soft clouds, stars and moonlight.
import { T, pass, blit, rt, clamp, lerp, smooth } from './util.js';

const ATM = `
const float RE = 6360e3, RA = 6420e3; const vec3 BR = vec3(5.8e-6, 13.5e-6, 33.1e-6); const vec3 BO = vec3(.65e-6, 1.88e-6, .085e-6);
uniform float uMie;
vec2 rs(vec3 o, vec3 d, float r){ float b = dot(o, d), c = dot(o, o) - r*r, h = b*b - c; if (h < 0.) return vec2(1e9, -1e9); h = sqrt(h); return vec2(-b - h, -b + h); }
vec3 dens(float h){ return vec3(exp(-h/8000.), exp(-h/1200.), max(0., 1. - abs(h - 25000.)/15000.)); }
vec3 ext(vec3 od){ return exp(-(BR*od.x + uMie*1.1*od.y + BO*od.z)); }
vec3 od(vec3 p, vec3 d){ float L = rs(p, d, RA).y, s = L/6.; vec3 o = vec3(0.); for (int i = 0; i < 6; i++) o += dens(length(p + d*(float(i)+.5)*s) - RE)*s; return o; }
`;
const LUT = ATM + `uniform vec3 uSun; varying vec2 vUvx;
void main(){ float az = vUv.x*6.2831853, v = vUv.y*2. - 1., el = sign(v)*v*v*1.5707963; vec3 d = vec3(cos(el)*cos(az), sin(el), cos(el)*sin(az));
  d.y = max(d.y, .002); d = normalize(d); vec3 o = vec3(0., RE + 200., 0.); float L = rs(o, d, RA).y, s = L/20.; float mu = dot(d, uSun);
  float pr = .0596831*(1. + mu*mu), g = .76, pm = .1193662*((1.-g*g)*(1.+mu*mu))/((2.+g*g)*pow(1.+g*g-2.*g*mu, 1.5));
  vec3 acc = vec3(0.), r = vec3(0.), m = vec3(0.), ms = vec3(0.);
  for (int i = 0; i < 20; i++){ float t0 = float(i)/20., t1 = float(i+1)/20.; float a = t0*t0*L, b = t1*t1*L, ds = b - a; vec3 p = o + d*(a+b)*.5; vec3 q = dens(length(p) - RE)*ds; acc += q; vec3 T1 = ext(acc);
    vec2 e = rs(p, uSun, RE); vec3 tl = ext(od(p, uSun)); float vis = e.x > 0. && e.y > 0. && e.x < 1e8 ? 0. : 1.; r += q.x*T1*tl*vis; m += q.y*T1*tl*vis;
    ms += (q.x*BR + q.y*uMie)*T1*ext(od(p, normalize(uSun + vec3(0., .35, 0.))))*.055; }
  vec3 c = 22.*(r*BR*pr + m*uMie*pm + ms*smoothstep(-.14, .12, uSun.y)); gl_FragColor = vec4(c, 1.); }`;
const DOME = `
uniform sampler2D lut, noise; uniform vec3 uSun, uSunCol, uTint, uGround, uMoonDir; uniform float uK, uCov, uTime, uStars, uDisc, uGrey, uEnv; varying vec3 vDir;
vec3 sky(vec3 d){ float az = atan(d.z, d.x)/6.2831853, e = asin(clamp(d.y, -1., 1.))/1.5707963; return texture2D(lut, vec2(fract(az + 1.), .5 + .5*sign(e)*sqrt(abs(e)))).rgb; }
float fb(vec2 p){ return texture2D(noise, p).r*.55 + texture2D(noise, p*2.7 + .31).g*.3 + texture2D(noise, p*7.1 + .77).r*.15; }
void main(){ vec3 d = normalize(vDir); vec3 dd = vec3(d.x, max(d.y, .012), d.z); vec3 c = sky(normalize(dd))*uK; float up = max(d.y, 0.);
  c = mix(c, vec3(dot(c, vec3(.3, .5, .2))*(.75 + .6*up)), uGrey);
  c += uStars*mix(vec3(.034, .036, .046), vec3(.007, .012, .026), sqrt(up)); // airglow and town light
  float mu = dot(d, uSun);
  if (uStars > 0. && d.y > 0.) { vec3 q = d*190.; vec3 i = floor(q); float h = fract(sin(dot(i, vec3(12.9898, 78.233, 37.719)))*43758.5453); if (h > .9972) { float s = length(fract(q) - .5); c += uStars*vec3(.9, .95, 1.)*smoothstep(.42, .0, s)*(h - .9972)*360.*smoothstep(.0, .25, d.y); }
    c += uStars*vec3(.7, .75, .85)*8.*smoothstep(.99985, .99992, dot(d, uMoonDir)); c += uStars*vec3(.05, .06, .08)*pow(max(dot(d, uMoonDir), 0.), 60.); }
  if (uCov > 0. && d.y > -.02) { vec2 p = d.xz/(up + .16)*.085 + uTime*.0006; float n = fb(p), cov = 1. - uCov; float a = smoothstep(cov*.62 + .18, cov*.62 + .42, n)*smoothstep(-.02, .14, d.y);
    vec2 sd = normalize(uSun.xz + 1e-4)*.022; float n2 = fb(p + sd*(1. - .6*uSun.y)); float lit = clamp(.62 + (n - n2)*2.6, 0., 1.); vec3 amb = sky(normalize(vec3(d.x*.3, .7, d.z*.3)))*uK;
    amb += uStars*vec3(.02, .024, .036); vec3 cl = mix(amb*.85 + uSunCol*.07, amb*.35 + uSunCol*(.2 + .3*pow(max(mu, 0.), 12.)*(1. - a)), lit); cl = mix(cl, vec3(dot(cl, vec3(.33))), .35 + .6*uGrey); a *= mix(.86, .96, uGrey); a *= mix(.35, 1., smoothstep(0., .22, d.y)); c = mix(c, cl, a); }
  float sd = uDisc*smoothstep(.99992, .99997, mu); c += uSunCol*sd*22.; c += uSunCol*uDisc*(.05*pow(max(mu, 0.), 900.) + .012*pow(max(mu, 0.), 60.));
  if (uEnv > 0.) c += uSunCol*uEnv*pow(max(mu, 0.), 340.);
  // a hazy band of trees on the horizon, then mottled ground running out to it
  float az = atan(d.z, d.x)/6.2831853, tr = .003 + .007*texture2D(noise, vec2(az*5., .37)).r + .012*pow(texture2D(noise, vec2(az*31., .71)).r, 1.4) + .006*texture2D(noise, vec2(az*140., .11)).g;
  vec3 hz = sky(normalize(vec3(d.x, .03, d.z)))*uK; hz = mix(hz, vec3(dot(hz, vec3(.33))), uGrey); vec3 tc = mix(uGround*vec3(.62, .72, .6)*(.55 + .9*texture2D(noise, vec2(az*80., d.y*30.)).r), hz, .16);
  if (uEnv <= 0. && d.y < tr + .004) { float gd = smoothstep(.0, -.03, d.y); vec2 gp = d.xz/max(-d.y, .004)*.05; vec3 gc = mix(tc, uGround*(.7 + .6*texture2D(noise, gp).r), gd); c = mix(c, d.y > 0. ? tc : gc, smoothstep(tr + .0022, tr - .0006, d.y)); }
  if (uEnv > 0.) c = mix(c, uGround, smoothstep(.02, -.03, d.y));
  gl_FragColor = vec4(c*uTint, 1.); }`;

function noiseTex() { // tileable value-noise fbm in two channels
  const n = 256, d = new Uint8Array(n * n * 4); let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let ch = 0; ch < 2; ch++) { const f = new Float32Array(n * n); let am = 1, tot = 0;
    for (let o = 3; o < 8; o++) { const c = 1 << o, g = new Float32Array(c * c).map(rnd), st = n / c; for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const gx = x / st, gy = y / st, x0 = gx | 0, y0 = gy | 0, fx = smooth(gx - x0), fy = smooth(gy - y0), x1 = (x0 + 1) % c, y1 = (y0 + 1) % c; f[y * n + x] += am * lerp(lerp(g[y0 * c + x0], g[y0 * c + x1], fx), lerp(g[y1 * c + x0], g[y1 * c + x1], fx), fy); } tot += am; am *= .55; }
    for (let i = 0; i < n * n; i++) d[i * 4 + ch] = clamp((f[i] / tot - .5) * 1.7 + .5, 0, 1) * 255; }
  for (let i = 0; i < n * n; i++) d[i * 4 + 3] = 255;
  const t = new T.DataTexture(d, n, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
/** Sun colour through the atmosphere, linear rgb, 1 at zenith-ish. */
export function sunColor(el, mie = 4e-6) { const e = Math.max(el, -1), am = 1 / (Math.sin(e * Math.PI / 180) + .50572 * Math.pow(e + 6.07995, -1.6364)), B = [5.8e-6, 13.5e-6, 33.1e-6], O = [.65e-6, 1.88e-6, .085e-6], f = smooth(clamp((el + .8) / 1.6, 0, 1)); return B.map((b, i) => f * Math.exp(-am * (b * 8000 + mie * 1.1 * 1200 + O[i] * 15000))); }

export class Sky {
  constructor(renderer) {
    this.r = renderer; this.noise = noiseTex(); this.lut = rt(192, 96); this.lut.texture.wrapS = T.RepeatWrapping;
    this.lutMat = pass({ uSun: new T.Vector3(0, 1, 0), uMie: 4e-6 }, LUT);
    const u = this.u = { lut: { value: this.lut.texture }, noise: { value: this.noise }, uSun: this.lutMat.uniforms.uSun, uSunCol: { value: new T.Vector3(1, 1, 1) }, uTint: { value: new T.Vector3(1, 1, 1) }, uGround: { value: new T.Vector3(.1, .1, .08) }, uMoonDir: { value: new T.Vector3(-.5, .6, .4).normalize() },
      uK: { value: 1 }, uCov: { value: .4 }, uTime: { value: 0 }, uStars: { value: 0 }, uDisc: { value: 1 }, uGrey: { value: 0 }, uEnv: { value: 0 } };
    const mat = new T.ShaderMaterial({ uniforms: u, side: T.BackSide, depthWrite: false, toneMapped: false, fragmentShader: DOME,
      vertexShader: 'varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix*vec4(mat3(viewMatrix)*position, 1.); gl_Position = p.xyww; gl_Position.z = p.w*.999999; }' });
    this.mesh = new T.Mesh(new T.SphereGeometry(10, 32, 20), mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 900; this.mesh.name = 'sky'; this.mesh.userData.nopick = true; this.scene = new T.Scene(); this.key = '';
  }
  /** Recompute the scattering table when the sun direction or haze changes. */
  update() { const s = this.u.uSun.value, k = [s.x, s.y, s.z].map(v => v.toFixed(4)).join() + this.lutMat.uniforms.uMie.value; if (k === this.key) return; this.key = k; const o = this.r.getRenderTarget(); blit(this.r, this.lutMat, this.lut); this.r.setRenderTarget(o); }
}
// Mean radiance of the upper hemisphere against sun elevation (cosine weighted), measured from the table above. Scales the baked sky layer in the sun study.
const MEAN = [[-18, .0005, .0007, .0015], [-6, .01, .013, .028], [0, .1, .1, .15], [10, .25, .3, .42], [30, .34, .48, .72], [52, .4, .58, .85], [90, .43, .63, .92]];
export function skyMean(el) { let i = 0; while (i < MEAN.length - 2 && el > MEAN[i + 1][0]) i++; const a = MEAN[i], b = MEAN[i + 1], t = clamp((el - a[0]) / (b[0] - a[0]), 0, 1); return [1, 2, 3].map(k => Math.exp(lerp(Math.log(a[k]), Math.log(b[k]), t))); }
