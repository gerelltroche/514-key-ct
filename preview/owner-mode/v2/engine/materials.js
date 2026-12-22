// Materials are built from materials.json by name. One instance per (name, atlas, probe, flags) so each can carry its own light atlas and
// reflection probe; the GPU programs are shared because all differences are uniforms.
import { T, V3 } from './util.js';
import { patchItemShaders, itemUniforms } from './itemlight.js';
const C = T.ShaderChunk; let patched = false;
const rep = (chunk, a, b) => { if (!C[chunk].includes(a)) { console.warn('shader patch missed', chunk, a.slice(0, 40)); return; } C[chunk] = C[chunk].replace(a, b); };

/** Global shader edits, each guarded by a define so stock materials are unaffected. */
export function patchShaders() {
  if (patched) return; patched = true;
  C.common += `
#ifdef MACRO
float mh(vec2 p){ p = fract(p*vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y)*p.x); }
float mn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f); return mix(mix(mh(i), mh(i + vec2(1., 0.)), f.x), mix(mh(i + vec2(0., 1.)), mh(i + vec2(1., 1.)), f.x), f.y); }
#endif`;
  C.envmap_common_pars_fragment = C.envmap_common_pars_fragment.replace('uniform samplerCube envMap;', `uniform samplerCube envMap;
	#ifdef BOXPROJ
		uniform vec3 uBoxMin, uBoxMax, uBoxPos;
	#endif`);
  rep('envmap_physical_pars_fragment', 'vec3 getIBLIrradiance( const in vec3 normal ) {', `
	vec3 wPos(){ return ( ( vec4( - vViewPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz; }
	vec3 envDir( vec3 d ){
	#ifdef BOXPROJ
		vec3 p = clamp( wPos(), uBoxMin, uBoxMax ), a = ( uBoxMax - p ) / d, b = ( uBoxMin - p ) / d, m = max( a, b ); return p + d * min( min( m.x, m.y ), m.z ) - uBoxPos;
	#else
		return d;
	#endif
	}
	vec3 envDiff( vec3 n ){ return PI * textureLod( envMap, envMapRotation * transformNormalByInverseViewMatrix( n, viewMatrix ), ENVMAP_MAX_LOD ).rgb; }
	vec3 getIBLIrradiance( const in vec3 normal ) {
	#ifdef USE_LIGHTMAP
		return vec3( 0.0 );
	#endif
`);
  rep('envmap_physical_pars_fragment', 'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', 'reflectVec = envDir( transformDirectionByInverseViewMatrix( reflectVec, viewMatrix ) );');
  // Baked light: normal-map relief is recovered from the probe's directional irradiance, and reflections fade where the bake says no light arrives.
  rep('lights_fragment_maps', 'irradiance += lightMapIrradiance;', `
		#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
			float eN = dot( envDiff( normal ), vec3( .3, .5, .2 ) );
			#ifdef USE_NORMALMAP
				lightMapIrradiance *= clamp( ( eN + .02 ) / ( dot( envDiff( nonPerturbedNormal ), vec3( .3, .5, .2 ) ) + .02 ), .45, 1.7 );
			#endif
			lmOcc = clamp( dot( lightMapIrradiance, vec3( .3, .5, .2 ) ) / ( eN * envMapIntensity + 1e-4 ) * 1.25, 0., 1. ); lmOcc = mix( mix( 1., lmOcc, .35 ), lmOcc, smoothstep( .05, .5, material.roughness ) );
		#endif
		#ifdef LEAF
			lightMapIrradiance *= vec3( 1.25, 1.18, .8 );
		#endif
		irradiance += lightMapIrradiance;`);
  C.lights_fragment_maps = 'float lmOcc = 1.;\n' + C.lights_fragment_maps.replace('radiance += iblRadiance;', 'radiance += iblRadiance * lmOcc;') + `
#if defined( LEAF ) && ! defined( USE_LIGHTMAP ) && defined( ENVMAP_TYPE_PMREM )
	irradiance += envDiff( - normal ) * envMapIntensity * vec3( .55, .58, .2 );
#endif`;
  // One material draws every untextured part: its colour, roughness and metalness come from the batch's per-part colour.
  C.color_fragment = `#ifdef PLAIN
	diffuseColor.rgb *= vColor.rgb; float plA = vColor.a + .004;
	#ifdef LEAF
		diffuseColor.rgb *= vec3( 1.32, 1.06, .72 );
	#endif
#else
` + C.color_fragment + '\n#endif';
  C.roughnessmap_fragment += '\n#ifdef PLAIN\n	roughnessFactor = floor( plA ) * .01;\n#endif'; C.metalnessmap_fragment += '\n#ifdef PLAIN\n	metalnessFactor = clamp( ( fract( plA ) - .004 ) * 1.031, 0., 1. );\n#endif';
  C.normal_fragment_begin = C.normal_fragment_begin.replace('normal *= faceDirection;', `
		#ifndef LEAF
			normal *= faceDirection;
		#endif`);
  rep('map_fragment', 'diffuseColor *= sampledDiffuseColor;', `
	#ifdef MACRO
	{ vec2 ft = vMapUv * uTile;
		#if MACRO > 1
			vec3 s2 = texture2D( map, mat2( .8, .6, -.6, .8 ) * vMapUv * .43 + .37 ).rgb; float k = smoothstep( .35, .65, mn( ft * .31 ) * .65 + mn( ft * 1.3 + 7. ) * .35 );
			sampledDiffuseColor.rgb = mix( sampledDiffuseColor.rgb, s2, k * .75 );
		#endif
		sampledDiffuseColor.rgb *= 1. + uMacro * ( mn( ft * .11 ) * .5 + mn( ft * .43 + 3. ) * .3 + mn( ft * .021 + 9. ) * .5 - .65 );
	}
	#endif
	diffuseColor *= sampledDiffuseColor;`);
  C.map_pars_fragment += '\n#ifdef MACRO\nuniform vec2 uTile; uniform float uMacro;\n#endif\n';
  // Section cut: whatever faces away from the viewer behind the cut plane is the inside of something solid.
  rep('opaque_fragment', 'gl_FragColor = vec4( outgoingLight, diffuseColor.a );', `
#ifdef GLASS
	{ float fr = pow( 1. - saturate( abs( dot( normal, geometryViewDir ) ) ), 5. ); float al = diffuse.r < .2 ? .72 : uGlass; vec3 sp = totalSpecular * ( 1. + 1.2 * fr ); al = clamp( al + .55 * fr, 0., 1. ); gl_FragColor = vec4( sp + diffuse * uGlow * al * .12, al ); }
#elif defined( FROST )
	{ vec3 wp = wPos(), V = transformDirectionByInverseViewMatrix( - geometryViewDir, viewMatrix ), N = transformNormalByInverseViewMatrix( normal, viewMatrix );
	#if FROST == 2
		vec3 r = vec3( sin( wp.y * 31. + sin( wp.x * 23. + wp.z * 19. ) * 2. ), sin( ( wp.x + wp.z ) * 37. + sin( wp.y * 29. ) * 2. ), sin( wp.y * 17. + wp.x * 41. ) ) * .018;
		vec3 seen = textureLod( envMap, envMapRotation * envDir( normalize( V + r - N * dot( V, N ) * .1 ) ), ENVMAP_MAX_LOD * .56 ).rgb * envMapIntensity; gl_FragColor = vec4( ( seen * diffuse * .92 + vec3( .012 ) ) * .8 + totalSpecular, .8 );
	#else
		vec2 e = fract( vec2( abs( N.x ) > .6 ? wp.z : wp.x, wp.y ) * FCELL ) - .5; vec3 r = N * .35 + vec3( e.x, e.y, e.x ) * FBEND + vec3( sin( wp.y * 19. ), sin( ( wp.x + wp.z ) * 23. ), 0. ) * .06; vec3 q = normalize( V + r );
		vec3 seen = mix( uGlow * vec3( .5, .56, .42 ), uGlow, smoothstep( -.35, .4, q.y + .25 * sin( q.x * 7. + q.z * 5. ) ) ); float edge = 1. - .32 * smoothstep( .3, .5, max( abs( e.x ), abs( e.y ) ) ) * step( .01, FBEND ); gl_FragColor = vec4( seen * diffuseColor.rgb * edge * ( .8 + .2 * abs( dot( normal, geometryViewDir ) ) ) + totalSpecular, .96 );
	#endif
	}
#else
	gl_FragColor = vec4( outgoingLight, diffuseColor.a );
#endif
#ifdef CUTCAP
	if ( ! gl_FrontFacing ) gl_FragColor = vec4( uCap, 1. );
#endif
#ifdef GRAZE
	gl_FragColor.a = 1. - pow( 1. - gl_FragColor.a, min( 5., 1. / max( .12, abs( dot( normal, geometryViewDir ) ) ) ) );
#endif`);
  C.clipping_planes_pars_fragment += '\nuniform vec3 uCap;\n#if defined( GLASS ) || defined( FROST )\nuniform vec3 uGlow; uniform float uGlass;\n#endif\n#ifdef PLANAR\nuniform sampler2D uPlanar; uniform mat4 uPlanarM;\n#endif\n';
  C.project_vertex = C.project_vertex.replace('mvPosition = modelViewMatrix * mvPosition;', `
#ifdef SWAY
	{ vec4 wp = modelMatrix * mvPosition; float a = smoothstep( 2., 16., wp.y ), t = uTime * 1.1 + wp.x * .13 + wp.z * .17; mvPosition.xyz += ( vec3( sin( t ), .35 * sin( t * 1.7 + 1. ), cos( t * .8 ) ) * .14 + vec3( sin( t * 3.1 + wp.y * 1.7 ), sin( t * 3.7 + wp.x * 2.3 ), 0. ) * .03 ) * a; }
#endif
mvPosition = modelViewMatrix * mvPosition;`);
  C.clipping_planes_pars_vertex += '\n#ifdef SWAY\nuniform float uTime;\n#endif\n'; patchItemShaders(C, rep);
}

const LARGE = { lawn: [2, .34], carpet_brown: [2, .1], driveway: [2, .3], pool_deck: [2, .18], asphalt: [2, .3], mulch: [2, .25], garage_slab: [2, .2], stucco_white: [2, .06], stucco_gray: [2, .08], shingle: [1, .34], ceiling: [2, .02], wall_paint: [2, .02], fence_vinyl: [0, 0], neighbor_roof: [1, .3], neighbor_wall: [1, .1], pool_plaster: [2, .12], swap_roof_charcoal: [1, .3], swap_roof_tile: [1, .22], swap_floor_carpet: [2, .1], swap_floor_concrete: [1, .12] };
// Average colours shown until a texture arrives.
const MEAN = { grass: [90, 112, 55], shingle: [95, 95, 98], asphalt: [80, 80, 82], carpet: [120, 95, 78], concrete: [165, 163, 158], mulch: [90, 55, 40], oak: [170, 130, 90], walnut: [90, 62, 45], darkwood: [60, 42, 32] };
const DOUBLE = /leaf|frond|hedge|curtain|lamp_shade|screen_mesh|glass|lawn_blade|fabric|bedding|rug|art_|label|cardboard|water|mirror/;

export class Materials {
  constructor(E) { this.E = E; this.defs = {}; this.texs = {}; this.cache = new Map(); this.pending = []; this.shared = { uCap: { value: new V3(.1, .11, .12) }, uGlow: { value: new V3(1, 1, 1) }, uGlass: { value: .05 }, uTime: { value: 0 }, ...itemUniforms() }; this.cut = null; }
  async init(base) { this.base = base; this.defs = await (await fetch(base + 'materials.json')).json(); }
  tex(name, kind, d) {
    const key = name + '_' + kind + '|' + d.tile; if (this.texs[key]) return this.texs[key]; const srcKey = name + '_' + kind; const px = kind === 'n' ? [128, 128, 255, 255] : kind === 'r' ? Array(3).fill(Math.round((d.rough ?? .6) * 255)).concat(255) : [...(MEAN[name] || [205, 200, 192]), 255];
    const t = new T.DataTexture(new Uint8Array(px), 1, 1); t.colorSpace = kind === 'a' ? T.SRGBColorSpace : T.NoColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(1 / d.tile[0], 1 / d.tile[1]); t.offset.y = 1 - 1 / d.tile[1]; t.magFilter = T.LinearFilter; t.minFilter = T.LinearFilter; t.needsUpdate = true; this.texs[key] = t;
    this.pending.push({ key, srcKey, t, kind, dir: d.texBase || 'tex/' }); return t; }
  /** Stream the texture images; small ones first is not needed, colour first is. */
  async load(onProgress) {
    const q = this.pending.splice(0).sort((a, b) => 'arn'.indexOf(a.kind) - 'arn'.indexOf(b.kind)); let n = 0; const max = this.E.tier === 'low' ? 512 : 1024, aniso = this.E.tier === 'low' ? 4 : 8; const imgs = {};
    const one = async p => { try { if (!imgs[p.srcKey]) imgs[p.srcKey] = (async () => { const r = await fetch(this.base + p.dir + p.srcKey + '.webp'); if (!r.ok) return null; const b = await r.blob(), o = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }; let im = await createImageBitmap(b, o);
        if (im.width > max) { const k = max / im.width, im2 = await createImageBitmap(im, { resizeWidth: max, resizeHeight: Math.max(1, Math.round(im.height * k)), resizeQuality: 'high', ...o }); im.close(); im = im2; } return im; })();
        const im = await imgs[p.srcKey]; if (im) { this.swap(p.t, im, aniso); if (p.srcKey === 'grass_a') this.E.grassDirty = true; } } catch (e) { console.warn('texture', p.srcKey, e.message); } n++; onProgress && onProgress(n / (q.length || 1)); };
    const w = Array.from({ length: 6 }, async () => { while (q.length) await one(q.shift()); }); await Promise.all(w);
  }
  swap(t, im, aniso) { t.dispose(); t.isDataTexture = false; t.source = new T.TextureSource(im); t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.anisotropy = aniso; t.flipY = false; t.needsUpdate = true; this.E.touch(); }
  has(name) { return !!this.defs[name]; }

  /** opt: atlas, probe, clip, over:{color,tex,tile,rough}, item: 1 furniture, 2 rug, 3 small things, dogs (see itemlight.js), ao: geometry has aAO, solo: own instance */
  get(name, opt = {}) {
    const o = opt.over, key = [name, opt.atlas || '', opt.probe ? opt.probe.id : '', opt.clip ? 1 : 0, opt.batch ? 'b' : '', opt.rough ? 'r' : '', opt.inner ? 'i' : '', opt.item ? 'f' + opt.item + (opt.ao ? 'a' : '') : '', opt.solo || '', o ? JSON.stringify(o) : ''].join('|'); let m = this.cache.get(key); if (m) return m;
    const E = this.E, d0 = this.defs[name] || { color: '#b9b9b5', rough: .6 }, d = Object.assign({ tile: [1, 1] }, d0, o || {});
    if (name === 'water') return this.water(key, opt);
    const p = { name, color: d.color || '#ffffff', roughness: d.rough ?? .6, metalness: d.metal || 0 }; m = new T.MeshStandardMaterial(p); const def = m.defines; 
    if (d.tex) { m.map = this.tex(d.tex, 'a', d); m.normalMap = this.tex(d.tex, 'n', d); m.normalScale.setScalar(d.normalScale ?? 1); m.roughnessMap = this.tex(d.tex, 'r', d); m.roughness = 1; const L = LARGE[name]; if (L && L[0]) { def.MACRO = L[0]; m.userData.macro = { uTile: { value: new T.Vector2(...d.tile) }, uMacro: { value: L[1] } }; } }
    if (d.doubleSided || DOUBLE.test(name)) m.side = T.DoubleSide;
    const lm = opt.atlas && E.lm.tex(opt.atlas); if (lm) { m.lightMap = lm; m.lightMapIntensity = 1; }
    if (/^glass_(clear|smoke|dome)/.test(name)) { def.GLASS = 1; m.lightMap = null; m.roughness = Math.max(.02, d.rough || 0); m.transparent = true; m.blending = T.CustomBlending; m.blendSrc = T.OneFactor; m.blendDst = T.OneMinusSrcAlphaFactor; m.depthWrite = false; m.side = T.DoubleSide; m.userData.clear = true; }
    else if (/^glass_(obscure|block)/.test(name)) { def.FROST = opt.inner ? 2 : 1; def.FCELL = name === 'glass_block' ? '1.55' : '14.'; def.FBEND = name === 'glass_block' ? '.5' : '0.'; m.lightMap = null; m.transparent = true; m.blending = T.CustomBlending; m.blendSrc = T.OneFactor; m.blendDst = T.OneMinusSrcAlphaFactor; m.depthWrite = false; m.side = T.DoubleSide; m.userData.clear = true; }
    else if ((d.opacity ?? 1) < 1) { m.transparent = true; m.opacity = d.opacity; m.depthWrite = false; if (name === 'screen_mesh') { def.GRAZE = 1; m.opacity = d.opacity * .8; } }
    if (d.emissive || name === 'bulb_glow' || name === 'lamp_shade') { m.emissive.set(d.emissive || '#ffdcb0'); const lamp = /bulb|lamp|_lit/.test(name); m.userData.em = d.emissiveStrength ?? (name === 'lamp_shade' ? 1.2 : 6); m.userData.lamp = lamp; m.emissiveIntensity = lamp ? m.userData.em * E.lampLevel : m.userData.em; }
    if (/palm_frond|leaf_|^hedge/.test(name) && !opt.item) def.SWAY = 1; if (opt.item) { def.ITEM = opt.item; if (opt.ao) def.ITEM_AO = 1; if (opt.probe && opt.probe.out) def.OUTDOOR = 1; if (d.sheen) { def.SHEEN = 1; const c = new T.Color(d.sheenColor || d.color || '#ffffff'); (m.userData.macro ||= {}).uSheen = { value: new V3(c.r, c.g, c.b).multiplyScalar(d.sheen) }; } }
    m.envMap = E.probes.texFor(opt.probe); m.envMapIntensity = 1;
    if (opt.probe) { opt.probe.users.push(m); if (!opt.probe.out && !opt.rough) { def.BOXPROJ = 1; } }
    const S = this.shared, box = opt.probe && { uBoxMin: { value: opt.probe.min }, uBoxMax: { value: opt.probe.max }, uBoxPos: { value: opt.probe.pos } }; m.userData.box = box;
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, S, box || {}, m.userData.macro || {}); m.userData.sh = sh; }; m.customProgramCacheKey = () => 'v2';
    m.userData.key = key; m.userData.opt = opt; m.userData.base = name; m.userData.side0 = m.side; if (opt.clip) this.applyCut(m); this.cache.set(key, m); if (/^pool_(plaster|tile)$/.test(name)) E.water.under(m); return m;
  }
  isDouble(name) { return DOUBLE.test(name); }
  plain(kind, opt) { const key = ['plain', kind, opt.atlas || '', opt.probe ? opt.probe.id : '', opt.clip ? 1 : 0, opt.rough ? 1 : 0].join('|'); let m = this.cache.get(key); if (m) return m; const E = this.E; m = new T.MeshStandardMaterial({ name: 'plain', color: '#ffffff', roughness: .6 }); const def = m.defines; def.PLAIN = 1; if (kind !== 'P1') m.side = T.DoubleSide; if (kind === 'L') { def.LEAF = 1; def.SWAY = 1; } const lm = opt.atlas && E.lm.tex(opt.atlas); if (lm) m.lightMap = lm;
    m.envMap = E.probes.texFor(opt.probe); if (opt.probe) { opt.probe.users.push(m); if (!opt.probe.out && !opt.rough) def.BOXPROJ = 1; } const S = this.shared, box = opt.probe && { uBoxMin: { value: opt.probe.min }, uBoxMax: { value: opt.probe.max }, uBoxPos: { value: opt.probe.pos } }; m.onBeforeCompile = sh => { Object.assign(sh.uniforms, S, box || {}); }; m.customProgramCacheKey = () => 'v2'; m.userData.opt = opt; m.userData.base = 'plain'; m.userData.side0 = m.side; if (opt.clip) this.applyCut(m); this.cache.set(key, m); return m; }
  water(key, opt) { const m = this.E.water.material(); m.userData.base = 'water'; this.cache.set(key, m); return m; }
  /** Section plane on every house material. */
  setCut(plane) { if (this.cut === plane) return; this.cut = plane; for (const m of this.cache.values()) if (m.userData.opt && m.userData.opt.clip) this.applyCut(m); }
  applyCut(m) { const on = !!this.cut, solid = !m.transparent && m.userData.side0 === T.FrontSide; m.clippingPlanes = on ? [this.cut] : null; if (solid) { m.side = on ? T.DoubleSide : T.FrontSide; if (on) m.defines.CUTCAP = 1; else delete m.defines.CUTCAP; } m.needsUpdate = true; }
  lamps(v) { for (const m of this.cache.values()) if (m.userData.lamp) m.emissiveIntensity = m.userData.em * v; }
}
