// Light for things that are not in the bake: furniture the owner adds, and the dogs. Everything here is plan-view textures plus a small shader addition.
//   fld   irradiance on the baked floor, blurred inside each room, without the sun patches: items and actors take their brightness and warmth from it
//   grd   which way that light grows: the side of a sofa toward the window is brighter
//   sunM  where the baked sun lands on the floor. A point is in the sun when the spot its sun ray reaches on the floor is
//   occ   what items do to the house: contact shade on floors and tops, sun shadows, and how tall things are (shade on the wall behind them)
//   pol   one row per lit lamp: how far its light gets in each direction before a wall
// Contact shade is multiplied into the baked light in the shader, so it follows rugs, tiles and boards without decals and cannot z-fight.
import { T, V3, pass, blit, rt, clamp } from './util.js';
const REG = { x: -5, y: -9, w: 70, d: 90 }, NL = 8;   // the part of the plan that is covered: house, lanai, pool deck
export const LAMPS = NL;

export function patchItemShaders(C, rep) {
  C.envmap_common_pars_fragment += `
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
	uniform sampler2D uOcc, uFld, uPol, uSunM; uniform vec4 uReg, uIt, uSunD, uLP[ ${NL} ], uLC[ ${NL} ]; uniform vec3 uSunE; uniform vec4 uCmp;
	#ifdef ITEM
		varying float vAO; varying vec3 vFld; varying vec2 vGrd;
	#endif
	#ifdef SHEEN
		uniform vec3 uSheen;   // velvet: light caught by the nap at glancing angles
	#endif
	vec2 pUv( vec3 p ){ return ( vec2( p.x, - p.z ) - uReg.xy ) * uReg.zw; }
	vec3 lmCurve( vec3 c ){ float L = dot( c, vec3( .2126, .7152, .0722 ) ); c *= uCmp.x * pow( L + 1e-3, uCmp.y - 1. ); L = dot( c, vec3( .2126, .7152, .0722 ) ); c /= 1. + L * .12; return mix( c, vec3( dot( c, vec3( .2126, .7152, .0722 ) ) ), .42 ); }
	// Item lamps: a shade that glows at the sides and throws light up and down, stopped by walls, plus a little light off the walls of the room.
	vec3 lampE( vec3 p, vec3 n ){
		vec3 c = vec3( 0. ); int N = int( uIt.z );
		for ( int i = 0; i < ${NL}; i ++ ) { if ( i >= N ) break; vec3 v = uLP[ i ].xyz - p; float d2 = dot( v, v ), hd = length( v.xz ); if ( d2 > 900. ) continue;
			float w = textureLod( uPol, vec2( atan( v.z, - v.x ) * .15915494 + .5, ( float( i ) + .5 ) / ${NL}. ), 0. ).r, vis = 1. - smoothstep( .16, .4, hd - w ); if ( vis <= 0. ) continue;
			float d = sqrt( d2 ), nl = max( 0., dot( n, v ) / d ), e = abs( v.y ) / d, sh = uLC[ i ].w < 0. ? .03 + 1.7 * smoothstep( .35, .8, v.y / d ) : mix( mix( .36, 1.25, smoothstep( .5, .86, e ) ), 1., uLC[ i ].w );
			c += uLC[ i ].rgb * vis * ( sh * nl / ( d2 + uLP[ i ].w ) + .0055 / ( 1. + d2 * .012 ) ); }
		return c / ( 1. + .3 * dot( c, vec3( .3, .5, .2 ) ) ); }
	// Baked surfaces under and around items. T: baked irradiance, p and n in world space.
	vec3 itemShade( vec3 T, vec3 p, vec3 n ){
		vec2 q = pUv( p ); if ( q != clamp( q, 0., 1. ) ) return T;
		if ( n.y > .5 ) { if ( p.y > 7. ) return T; vec4 o = textureLod( uOcc, q, 0. ); if ( p.y < .35 ) { vec4 f = textureLod( uFld, q, 0. ); if ( uIt.y > 0. ) T = mix( T, min( T, f.rgb ), ( 1. - o.b ) * f.a ); return T * mix( 1., o.r, .3 + .7 * f.a ); } return T * o.g; }
		if ( n.y > - .5 && p.y < 9. ) { vec2 k = vec2( n.x, - n.z ) * uReg.zw; float v = 1.; for ( int i = 0; i < 3; i ++ ) { float t = i == 0 ? .22 : i == 1 ? .6 : 1.3, h = textureLod( uOcc, q + k * t, 0. ).a * 12., r = h - p.y; v = min( v, 1. - .5 * ( 1. + r / sqrt( r * r + t * t * 1.4 + .02 ) ) * smoothstep( .15, .8, h ) ); } T *= mix( 1., v, .72 ); }
		return T; }
#endif`;
  rep('envmap_physical_pars_fragment', `
	#ifdef USE_LIGHTMAP
		return vec3( 0.0 );
	#endif
`, `
	#ifdef USE_LIGHTMAP
		return vec3( 0.0 );
	#endif
	#ifdef ITEM
		{ const vec3 L = vec3( .3, .5, .2 ); vec3 N = transformNormalByInverseViewMatrix( normal, viewMatrix ), up = PI * textureLod( envMap, vec3( 0., 1., 0. ), ENVMAP_MAX_LOD ).rgb + .004;
		vec3 k = mix( vec3( dot( vFld, L ) / dot( up, L ) ), vFld / up, .45 ); k = clamp( k, .08, 5. ) * ( 1. + clamp( dot( vec2( N.x, - N.z ), vGrd ), - .42, .75 ) );
		return envDiff( normal ) * k * vAO; }
	#endif
`);
  rep('lights_fragment_maps', 'irradiance += lightMapIrradiance;', `
		#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
			if ( uIt.x + uIt.z > 0. ) { vec3 iP = wPos(), iN = transformNormalByInverseViewMatrix( normal, viewMatrix ); if ( uIt.x > 0. ) { float l0 = dot( lightMapIrradiance, vec3( .3, .5, .2 ) ) + 1e-4; lightMapIrradiance = itemShade( lightMapIrradiance, iP, iN ); lmOcc *= clamp( dot( lightMapIrradiance, vec3( .3, .5, .2 ) ) / l0, 0., 1. ); } if ( uIt.z > 0. ) lightMapIrradiance += lampE( iP, iN ); }
		#endif
		irradiance += lightMapIrradiance;`);
  rep('lights_fragment_maps', 'radiance += iblRadiance * lmOcc;', `
	#ifdef ITEM
		{ vec3 iP = wPos(), iN = transformNormalByInverseViewMatrix( normal, viewMatrix ); const vec3 L = vec3( .3, .5, .2 ); float eU = PI * dot( textureLod( envMap, vec3( 0., 1., 0. ), ENVMAP_MAX_LOD ).rgb, L ) + .004, own = 1.; vec2 q = pUv( iP );
		#if ITEM == 1
			if ( uIt.x > 0. && iN.y > .5 && iP.y < 7. && iP.y > .3 ) own = textureLod( uOcc, q, 0. ).g;
		#elif ITEM == 2
			if ( uIt.x > 0. && iN.y > .3 ) { vec4 o = textureLod( uOcc, q, 0. ); own = o.r; }
		#endif
		vec3 dir = vec3( 0. );
		if ( uSunD.w > 0. ) { float nl = dot( iN, uSunD.xyz ); if ( nl > 0. ) { vec2 g = pUv( iP - uSunD.xyz * ( max( iP.y, 0. ) / uSunD.y ) ); float m = textureLod( uSunM, g, 0. ).r;
			#if ITEM == 2
				m *= textureLod( uOcc, q, 0. ).b;
			#endif
			if ( m > 0. ) {
			#ifdef OUTDOOR
				dir = uSunE * nl * m * uCmp.z;
			#else
				dir = ( lmCurve( uSunE * nl + .25 ) - lmCurve( vec3( .25 ) ) ) * m;
			#endif
			} } }
		if ( uIt.z > 0. ) dir += lampE( iP, iN );
		irradiance = irradiance * own + dir * mix( 1., vAO, .5 ) * mix( 1., own, .6 ); lmOcc = clamp( dot( vFld, L ) / eU * 1.3, .1, 1. ) * mix( 1., vAO * own, .8 );
		#ifdef SHEEN
			{ float fz = 1. - saturate( dot( geometryNormal, geometryViewDir ) ); reflectedLight.indirectDiffuse += uSheen * irradiance * RECIPROCAL_PI * fz * fz * fz * 1.2; }
		#endif
		}
	#endif
	radiance += iblRadiance * lmOcc;`);
  C.clipping_planes_pars_vertex += `
#ifdef ITEM
	#ifdef ITEM_AO
		attribute vec4 aAO;
	#endif
	uniform sampler2D uFld, uGrd; uniform vec4 uReg; varying float vAO; varying vec3 vFld; varying vec2 vGrd;
#endif
`;
  rep('project_vertex', 'mvPosition = modelViewMatrix * mvPosition;', `
#ifdef ITEM
	{ vec4 wp = modelMatrix * mvPosition; vec2 q = clamp( ( vec2( wp.x, - wp.z ) - uReg.xy ) * uReg.zw, .002, .998 ); vFld = textureLod( uFld, q, 0. ).rgb; vGrd = textureLod( uGrd, q, 0. ).rg; vAO = 1.;
	#ifdef ITEM_AO
		vAO = aAO.r;
	#endif
	}
#endif
mvPosition = modelViewMatrix * mvPosition;`);
}

const PV = `uniform vec4 uReg; vec4 plan(vec3 w, float z){ return vec4((vec2(w.x, -w.z) - uReg.xy)*uReg.zw*2. - 1., z, 1.); }`;
const uReg = { value: new T.Vector4(REG.x, REG.y, 1 / REG.w, 1 / REG.d) };
/** Uniforms every material shares; harmless zeros until the first item arrives. */
export function itemUniforms() { const px = (r, g, b, a) => { const t = new T.DataTexture(new Uint8Array([r, g, b, a]), 1, 1); t.needsUpdate = true; return t; }, w = px(255, 255, 255, 0), k = px(0, 0, 0, 0), v4 = () => Array.from({ length: NL }, () => new T.Vector4()); return { uOcc: { value: w }, uFld: { value: w }, uGrd: { value: k }, uPol: { value: k }, uSunM: { value: k }, uReg, uIt: { value: new T.Vector4() }, uSunD: { value: new T.Vector4(0, 1, 0, 0) }, uSunE: { value: new V3() }, uCmp: { value: new T.Vector4(1.9, .66, 1, 0) }, uLP: { value: v4() }, uLC: { value: v4() } }; }

export class ItemLight {
  constructor(E) {
    this.E = E; this.u = E.mats.shared; const lo = E.asset === 'low', k = lo ? 8 : 12, sz = s => [Math.round(REG.w * s), Math.round(REG.d * s)]; const b8 = { type: T.UnsignedByteType };
    this.occ = rt(...sz(k), b8); this.still = rt(...sz(k), b8); this.sun = rt(...sz(lo ? 6 : 10), b8); this.raw = rt(...sz(4), { depthBuffer: true }); this.fa = rt(...sz(2)); this.fb = rt(...sz(2)); this.grd = rt(...sz(2)); this.cam = new T.Camera();
    this.scene = new T.Scene(); this.scene.matrixWorldAutoUpdate = false; this.sprites = new Map(); this.blobs = new Set(); this.casters = new Set();
    const c = document.createElement('canvas'); [c.width, c.height] = sz(4); const g = c.getContext('2d', { willReadFrequently: false }), X = x => (x - REG.x) * 4, Y = y => c.height - (y - REG.y) * 4, ids = {}; g.imageSmoothingEnabled = false; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); let n = 1; const id = r => { const p = E.probes.byRoom[r], q = p ? p.id : r; return ids[q] ||= n++; }, col = i => `rgb(${i * 9},0,0)`;
    for (const r of E.H.rooms) { g.fillStyle = col(id(r[0])); g.fillRect(X(r[2] - .2), Y(r[5] + .2), (r[3] - r[2] + .4) * 4, (r[5] - r[4] + .4) * 4); } for (const p of E.H.patches || []) { g.fillStyle = col(id(p.room)); g.beginPath(); p.pts.forEach((q, i) => i ? g.lineTo(X(q[0]), Y(q[1])) : g.moveTo(X(q[0]), Y(q[1]))); g.fill(); }
    this.ids = new T.CanvasTexture(c); this.ids.colorSpace = T.NoColorSpace; this.ids.generateMipmaps = false; this.ids.minFilter = this.ids.magFilter = T.NearestFilter;
    // Floor light, read off the composited lightmap of the floor itself.
    const fl = (frag, u) => new T.ShaderMaterial({ side: T.DoubleSide, blending: T.NoBlending, toneMapped: false, uniforms: { uReg, ...u }, vertexShader: PV + 'attribute vec2 uv1; varying vec2 vL; varying float vH, vN; void main(){ vL = uv1; vec4 w = modelMatrix*vec4(position, 1.); vH = w.y; vN = normalize(mat3(modelMatrix)*normal).y; gl_Position = plan(w.xyz, .5 - w.y*.1); }', fragmentShader: 'varying vec2 vL; varying float vH, vN; ' + frag });
    const cut = 'if (vH > .5 || vH < -.8 || vN < .6) discard; '; this.mF = {}; this.mS = {}; this.mk = a => { this.mF[a] ||= fl(`uniform sampler2D t; void main(){ ${cut} gl_FragColor = vec4(texture2D(t, vL).rgb, 1.); }`, { t: { value: null } }); this.mS[a] ||= fl(`uniform sampler2D a, b; uniform vec2 k; void main(){ ${cut} vec3 d = vec3(0.); if (k.x > 0.) { vec4 q = texture2D(a, vL); vec3 e = q.rgb*q.a; d += e*e*e*k.x; } if (k.y > 0.) { vec4 q = texture2D(b, vL); vec3 e = q.rgb*q.a; d += e*e*e*k.y; } gl_FragColor = vec4(vec3(smoothstep(.16, .6, dot(d, vec3(.2126, .7152, .0722)))), 1.); }`, { a: { value: null }, b: { value: null }, k: { value: new T.Vector2() } }); };
    this.blur = pass({ t: null, raw: this.raw.texture, ids: this.ids, s: null, d: new T.Vector2(), first: 0 }, `uniform sampler2D t, ids, s, raw; uniform vec2 d; uniform float first; void main(){ float id = texture2D(ids, vUv).r; vec4 c = vec4(0.); float far = 1.; for (int i = -8; i <= 8; i++) { vec2 u = vUv + d*float(i); vec4 q = texture2D(t, u); float w = exp(-float(i*i)*.03)*q.a; if (first > 0.) w *= 1. - .97*texture2D(s, u).r; if (abs(texture2D(ids, u).r - id) > .01) w *= .0001; c += vec4(q.rgb, 1.)*w; } float on = 1.; if (first < .5) { on = 0.; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) on = max(on, texture2D(raw, vUv + vec2(x, y)*vec2(${.25 / REG.w}, ${.25 / REG.d})).a); } gl_FragColor = c.a > 1e-7 ? vec4(c.rgb/c.a, on) : vec4(0.); }   // alpha: there is a baked floor here`);
    this.slope = pass({ t: null, ids: this.ids, d: new T.Vector2() }, `uniform sampler2D t, ids; uniform vec2 d; float L(vec2 u, float c, float id){ vec4 q = texture2D(t, u); return q.a < .5 || abs(texture2D(ids, u).r - id) > .01 ? c : dot(q.rgb, vec3(.3, .5, .2)); } void main(){ float id = texture2D(ids, vUv).r, c = dot(texture2D(t, vUv).rgb, vec3(.3, .5, .2)); vec2 g = vec2(L(vUv + vec2(d.x, 0.), c, id) - L(vUv - vec2(d.x, 0.), c, id), L(vUv + vec2(0., d.y), c, id) - L(vUv - vec2(0., d.y), c, id))/(c + .02)*.55; gl_FragColor = vec4(g, 0., 1.); }`);
    // Heights of a model seen from above and below, then the share of open sky left on the floor around it.
    this.hts = new T.ShaderMaterial({ side: T.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false, blending: T.CustomBlending, blendEquation: T.MinEquation, blendEquationAlpha: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneFactor, uniforms: { half2: { value: new T.Vector2() }, lift: { value: 0 } }, vertexShader: 'uniform vec2 half2; uniform float lift; varying float h; void main(){ vec4 w = modelMatrix*vec4(position, 1.); h = w.y + lift; gl_Position = vec4(w.x/half2.x, -w.z/half2.y, 0., 1.); }', fragmentShader: 'varying float h; void main(){ gl_FragColor = vec4(h, h, h, h); }' });
    this.sky = pass({ t: null, ft: new T.Vector2(), px: new T.Vector2(), k: .93 }, `uniform sampler2D t; uniform vec2 ft, px; uniform float k; uint span(float a, float b){ int i = int(floor(clamp(a, 0., 1.)*24. + .5)), j = int(floor(clamp(b, 0., 1.)*24. + .5)); if (j <= i) return 0u; return ((1u << uint(j - i)) - 1u) << uint(i); }
      void main(){ float seen = 0.; float jit = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec4 c = texture2D(t, vUv); for (int a = 0; a < 20; a++) { float an = (float(a) + jit)*.3141593; vec2 dir = vec2(cos(an), sin(an)); uint bits = 0u; for (int s = 0; s < 14; s++) { float q = (float(s) + .3 + .5*jit)/14., d = .03 + 3.2*q*q; vec4 h = texture2D(t, vUv + dir*d/ft); if (h.a < 0.) continue; float lo = max(h.r, 0.), hi = h.a; bits |= span(lo*lo/(lo*lo + d*d), hi*hi/(hi*hi + d*d)); } uint n = 0u; for (int b = 0; b < 24; b++) n += (bits >> uint(b)) & 1u; seen += 1. - float(n)/24.; }
        float v = pow(seen/20., 1.45);   // a little deeper than an even sky: much of the light in a room comes in low, from windows, and is blocked first
        if (c.a >= 0. && c.r < .06) v = min(v, .12); float hh = 0.; for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) hh += max(0., texture2D(t, vUv + vec2(x, y)*.17/ft).a); vec2 e = min(vUv, 1. - vUv)*ft; float ed = smoothstep(0., .5, min(e.x, e.y)); gl_FragColor = vec4(mix(1., mix(1., v, k), ed), 0., 0., hh/25./12.); }`);
    const spr = (frag, u) => new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: T.DoubleSide, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.ZeroFactor, blendDst: T.SrcColorFactor, blendEquationAlpha: T.MaxEquation, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneFactor, uniforms: { uReg, ...u }, vertexShader: PV + 'varying vec2 vUv; void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position, 1.); gl_Position = plan(w.xyz, 0.); }', fragmentShader: 'varying vec2 vUv; ' + frag });
    this.sprM = up => spr(`uniform sampler2D t; uniform float a; void main(){ vec4 q = texture2D(t, vUv); gl_FragColor = vec4(${up ? '1., q.r, 1.' : 'q.r, 1., 1.'}, ${up ? '0.' : 'q.a*a'}); }`, { t: { value: null }, a: { value: 1 } }); this.blobM = () => spr('uniform float k, up; void main(){ vec2 q = vUv*2. - 1.; float r = length(q), v = 1. - k*exp(-r*r*3.4)*smoothstep(1., .6, r); gl_FragColor = vec4(up > .5 ? vec3(1., v, 1.) : vec3(v, 1., 1.), 0.); }', { k: { value: .6 }, up: { value: 0 } });
    this.flat = new T.ShaderMaterial({ side: T.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.ZeroFactor, blendDst: T.SrcColorFactor, blendEquationAlpha: T.MaxEquation, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneFactor, uniforms: { uReg, S: { value: new V3(0, 1, 0) } }, vertexShader: '#include <common>\n#include <skinning_pars_vertex>\n' + PV + 'uniform vec3 S; void main(){\n#include <skinbase_vertex>\n#include <begin_vertex>\n#include <skinning_vertex>\n vec4 w = modelMatrix*vec4(transformed, 1.); w.xyz -= S*max(w.y, 0.)/S.y; gl_Position = plan(w.xyz, 0.); }', fragmentShader: 'void main(){ gl_FragColor = vec4(1., 1., 0., 0.); }' });
    this.quad = new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); this.pol = new T.DataTexture(new Float32Array(512 * NL), 512, NL, T.RedFormat, T.FloatType); this.pol.wrapS = T.RepeatWrapping; this.lin = !!E.renderer.extensions.has('OES_texture_float_linear'); this.pol.minFilter = this.pol.magFilter = this.lin ? T.LinearFilter : T.NearestFilter; this.pol.generateMipmaps = false; this.pol.needsUpdate = true;
    Object.assign(this.u.uOcc, { value: this.occ.texture }); this.u.uFld.value = this.fb.texture; this.u.uGrd.value = this.grd.texture; this.u.uSunM.value = this.sun.texture; this.u.uPol.value = this.pol; this.stale = true;
  }
  floors() { return this.fl ||= this.E.meshes.filter(m => { const u = m.userData; return u.lm && this.E.lm.atlases[u.lm] && !u.clear && m.geometry.attributes.uv1 && !m.isInstancedMesh && u.box.min.y < .45 && u.box.max.y > -.8 && (/^floor/.test(u.slot || '') || /^(deck|patio|lanai|slab|pool)$/.test(u.c)) && u.box.max.x > REG.x && u.box.min.x < REG.x + REG.w && u.box.min.z > -REG.y - REG.d - 30; }); }
  /** Draw meshes with a stand-in material into a target, leaving them as they were. */
  draw(list, mat, target, clear) { const r = this.E.renderer, s = this.scene; r.setRenderTarget(target); if (clear) { r.setClearColor(clear[0], clear[1]); r.clear(); } r.autoClear = false; const old = []; for (const m of list) { old.push([m, m.material, m.parent, m.visible, m.frustumCulled]); m.material = typeof mat === 'function' ? mat(m) : mat; m.parent = s; m.visible = true; m.frustumCulled = false; s.children.push(m); } r.render(s, this.cam); s.children.length = 0; for (const [m, a, p, v, f] of old) { m.material = a; m.parent = p; m.visible = v; m.frustumCulled = f; } r.autoClear = true; }
  /** The light in the house changed: read the floor again. mix and inn are what the lightmaps were composited with. */
  field() { const E = this.E, r = E.renderer, was = r.getRenderTarget(), C = r.getClearColor(new T.Color()).clone(), ca = r.getClearAlpha(), L = E.L, fl = this.floors(); if (!fl.length) return; this.stale = false; for (const a in E.lm.atlases) this.mk(a);
    const day = Math.max(...L.day), gold = Math.max(...L.gold), S = E.sky.u.uSun.value, ok = Object.values(E.lm.atlases).some(a => day > 0 && a.src.day || gold > 0 && a.src.gold), on = !L.live && day + gold > .02 && S.y > .1; if (on && ok) { for (const a in this.mS) { const u = this.mS[a].uniforms, A = E.lm.atlases[a], g = l => A.src[l] || E.lm.black, k = l => A.src[l] ? A.layers[l].range / (4.5 * .8 * (l === 'day' ? Math.sin(52 * Math.PI / 180) : Math.sin(17 * Math.PI / 180))) : 0; u.a.value = g('day'); u.b.value = g('gold'); u.k.value.set(day > .02 ? k('day') : 0, gold > .02 ? k('gold') : 0); } this.draw(fl, m => this.mS[m.userData.lm], this.sun, [0, 1]); this.hasSun = true; } else if (!on) { r.setRenderTarget(this.sun); r.setClearColor(0, 1); r.clear(); this.hasSun = false; }
    this.sunOn = on && this.hasSun; for (const a in this.mF) this.mF[a].uniforms.t.value = E.lm.atlases[a].rt ? E.lm.atlases[a].rt.texture : E.lm.black; this.draw(fl, m => this.mF[m.userData.lm], this.raw, [0, 0]);
    const b = this.blur.uniforms; b.s.value = this.sun.texture; b.first.value = 1; b.t.value = this.raw.texture; b.d.value.set(.28 / REG.w, 0); blit(r, this.blur, this.fa); b.first.value = 0; b.t.value = this.fa.texture; b.d.value.set(0, .28 / REG.d); blit(r, this.blur, this.fb); const s = this.slope.uniforms; s.t.value = this.fb.texture; s.d.value.set(1.6 / REG.w, 1.6 / REG.d); blit(r, this.slope, this.grd);
    const inn = E.inn || {}, dm = (inn.day || 4.5) * (1 - .75 * (E.openK || 0)), w = L.gold[0] > L.day[0] ? L.gold : L.day, k = Math.max(...w); this.u.uSunD.value.set(S.x, S.y, S.z, this.sunOn ? 1 : 0); this.u.uSunE.value.set(...L.sun.map(v => v * dm * k)); this.u.uCmp.value.set(inn.k || 1.9, inn.pow || .66, 1 / dm, 0); r.setRenderTarget(was); r.setClearColor(C, ca); this.occStale = true; }

  /** Contact shade picture of a model (or a plain box), made once per shape. */
  sprite(key, meshes, w, d, lift = 0, k = .93) { let s = this.sprites.get(key); if (s) return s; const m = 2.2, W = w + m * 2, D = d + m * 2, n = this.E.asset === 'low' ? 96 : 160, q = n / Math.max(W, D), a = Math.max(24, Math.round(W * q)), b = Math.max(24, Math.round(D * q)), r = this.E.renderer, was = r.getRenderTarget(), C = r.getClearColor(new T.Color()).clone(), ca = r.getClearAlpha();
    const h = rt(a, b, { wrapS: T.ClampToEdgeWrapping, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); this.hts.uniforms.half2.value.set(W / 2, D / 2); this.hts.uniforms.lift.value = lift; const clr = pass({}, 'void main(){ gl_FragColor = vec4(60., 60., 60., -1.); }'); blit(r, clr, h); this.draw(meshes, this.hts, h); clr.dispose();
    s = { t: rt(a, b, { type: T.UnsignedByteType }), W, D }; const u = this.sky.uniforms; u.t.value = h.texture; u.ft.value.set(W, D); u.k.value = k; blit(r, this.sky, s.t); h.dispose(); r.setRenderTarget(was); r.setClearColor(C, ca); this.sprites.set(key, s); return s; }
  drop(key) { const s = this.sprites.get(key); if (s) { s.t.dispose(); this.sprites.delete(key); } }
  /** things: [{spr, X, Y, rot, up, meshes, sx, sy}] ; those with live set are redrawn over a kept picture of the rest while they move. */
  occlude(things) { const E = this.E, r = E.renderer, was = r.getRenderTarget(), C = r.getClearColor(new T.Color()).clone(), ca = r.getClearAlpha(); const moving = things.filter(t => t.live), rest = things.filter(t => !t.live), sig = rest.map(t => t.id).join() + '|' + moving.length; this.pool ||= []; let n = 0; const sunny = this.sunOn, S = this.u.uSunD.value; this.flat.uniforms.S.value.set(S.x, S.y, S.z);
    const put = (list, target) => { const q = []; for (const t of list) { if (!t.spr) continue; const m = this.pool[n] ||= [0, 1].map(up => { const z = new T.Mesh(this.quad, this.sprM(up)); z.matrixAutoUpdate = false; return z; }); n++; const z = m[t.up ? 1 : 0]; z.material.uniforms.t.value = t.spr.t.texture; z.matrixWorld.compose(new V3(t.X, 0, -t.Y), new T.Quaternion().setFromAxisAngle(new V3(0, 1, 0), t.rot * Math.PI / 180), new V3(t.spr.W, 1, t.spr.D)); q.push(z); } if (q.length) this.draw(q, m => m.material, target); if (sunny) { const c = list.flatMap(t => t.meshes || []).filter(m => !m.userData.clear); if (c.length) this.draw(c, this.flat, target); } };
    this.wp ||= pass({}, 'void main(){ gl_FragColor = vec4(1., 1., 1., 0.); }'); const wipe = t => blit(r, this.wp, t);   // not clear(): that premultiplies the colour by its zero alpha
    if (moving.length) { if (this.stillSig !== sig || this.occStale) { wipe(this.still); put(rest, this.still); this.stillSig = sig; } this.cp ||= pass({ t: null }, 'uniform sampler2D t; void main(){ gl_FragColor = texture2D(t, vUv); }'); this.cp.uniforms.t.value = this.still.texture; blit(r, this.cp, this.occ); put(moving, this.occ); } else { this.stillSig = null; wipe(this.occ); put(rest, this.occ); }
    const bl = [...this.blobs].filter(b => b.on); if (bl.length) this.draw(bl.map(b => b.mesh), m => m.material, this.occ); if (sunny && this.casters.size) { const l = [...this.casters].filter(m => m.visible); if (l.length) this.draw(l, this.flat, this.occ); }
    this.occStale = false; const any = things.length || bl.length || this.casters.size; this.u.uIt.value.x = any ? 1 : 0; this.u.uIt.value.y = any && sunny ? 1 : 0; r.setRenderTarget(was); r.setClearColor(C, ca); }
  blob(w, d) { const mesh = new T.Mesh(this.quad, this.blobM()), b = { mesh, on: false }; mesh.matrixAutoUpdate = false; this.blobs.add(b); const L = this; return { set(X, Y, h = 0, rot = 0, k = .6, sw = w, sd = d) { b.on = k > .001; mesh.material.uniforms.k.value = clamp(k, 0, 1); mesh.material.uniforms.up.value = h > .3 ? 1 : 0; mesh.matrixWorld.compose(new V3(X, 0, -Y), new T.Quaternion().setFromAxisAngle(new V3(0, 1, 0), rot * Math.PI / 180), new V3(sw * 1.7, 1, sd * 1.7)); L.occStale = true; L.E.touch(); }, dispose() { L.blobs.delete(b); mesh.material.dispose(); L.occStale = true; L.E.touch(); } }; }

  /** lamps: [{p:[X,Y,h], lm, rgb, bare: no shade, down: shade lets light out below only}], segs: wall outlines at lamp height. The nearest ones to the camera get a row each. */
  lamps(list, segs, level) { const u = this.u, max = this.E.asset === 'low' ? 5 : NL, c = this.E.rig.cam.position; const l = list.length > max ? list.map(q => ({ q, d: Math.hypot(q.p[0] - c.x, q.p[1] + c.z) })).sort((a, b) => a.d - b.d).slice(0, max).map(z => z.q) : list; const D = this.pol.image.data; let dirty = false;
    l.forEach((q, i) => { u.uLP.value[i].set(q.p[0], q.p[2], -q.p[1], q.bare ? .25 : .5); const k = q.lm / 800 * 46 * level; u.uLC.value[i].set(q.rgb[0] * k, q.rgb[1] * k, q.rgb[2] * k, q.down ? -1 : q.bare ? 1 : 0); const key = q.p.map(v => v.toFixed(2)).join() + '|' + segs.length; if ((this.polK ||= [])[i] !== key) { this.polK[i] = key; reach(q.p[0], q.p[1], segs, D, i * 512); dirty = true; } }); if (dirty) this.pol.needsUpdate = true; u.uIt.value.z = level > 0 ? l.length : 0; }
}
/** Distance to the first wall in 512 directions from a point, written into out. Direction i: angle (i + .5) / 512 turns, minus half a turn, counterclockwise from north. */
export function reach(X, Y, segs, out, o = 0, n = 512) { out.fill(60, o, o + n); const TAU = Math.PI * 2; for (const s of segs) { const ax = s.x0 - X, ay = s.y0 - Y, bx = s.x1 - X, by = s.y1 - Y; const nx = by - ay, ny = ax - bx, c = ax * nx + ay * ny; if (Math.abs(c) < 1e-6) continue; let a0 = Math.atan2(ay, ax), d = Math.atan2(by, bx) - a0; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; if (d < 0) { a0 += d; d = -d; } const i0 = Math.ceil((a0 / TAU + .5) * n - .5 - 1e-6), i1 = Math.floor(((a0 + d) / TAU + .5) * n - .5 + 1e-6); for (let i = i0; i <= i1; i++) { const a = ((i + .5) / n - .5) * TAU, q = Math.cos(a) * nx + Math.sin(a) * ny; const t = c / q; const k = o + ((i % n) + n) % n; if (t > .05 && t < out[k]) out[k] = t; } } return out; }
