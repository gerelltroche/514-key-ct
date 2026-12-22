// raw Blender GLB -> meshopt GLB. Keeps node names, extras and material names; pivots of doors and other moving nodes stay on the hinge.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshGPUInstancing, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, prune, weld, quantize, reorder, meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';
const [, , src, dst] = process.argv;
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(src), root = doc.getRoot(), scene = root.listScenes()[0];
const STD = new Set(['c', 'l', 'g', 'room', 'slot', 'lm', 'inst']);
await doc.transform(dedup({ propertyTypes: ['Accessor', 'Mesh', 'Material'], keepUniqueNames: true }), prune({ keepAttributes: true, keepExtras: true }));
// instancing: nodes marked by bake.py that share a mesh and a tag become one InstancedMesh
const groups = new Map();
for (const n of root.listNodes()) {
  const e = n.getExtras(); if (!e.inst || !n.getMesh()) continue;
  const k = root.listMeshes().indexOf(n.getMesh()) + JSON.stringify([e.g, e.c, e.l, e.room, e.slot]);
  (groups.get(k) || groups.set(k, []).get(k)).push(n);
}
const inst = doc.createExtension(EXTMeshGPUInstancing).setRequired(true); let batches = 0;
for (const g of groups.values()) {
  if (g.length < 2) continue;
  const T = new Float32Array(g.length * 3), R = new Float32Array(g.length * 4), S = new Float32Array(g.length * 3), buf = root.listBuffers()[0];
  g.forEach((n, i) => { T.set(n.getWorldTranslation(), i * 3); R.set(n.getWorldRotation(), i * 4); S.set(n.getWorldScale(), i * 3); });
  const acc = (t, a) => doc.createAccessor().setType(t).setArray(a).setBuffer(buf);
  const b = inst.createInstancedMesh().setAttribute('TRANSLATION', acc('VEC3', T)).setAttribute('ROTATION', acc('VEC4', R)).setAttribute('SCALE', acc('VEC3', S));
  scene.addChild(doc.createNode(g[0].getName()).setMesh(g[0].getMesh()).setExtras(g[0].getExtras()).setExtension('EXT_mesh_gpu_instancing', b)); batches++;
  for (const n of g) n.dispose();
}
if (!batches) inst.dispose();
// moving parts: name, extras and pivot stay on the outer node, the mesh goes to a child so quantization cannot move the pivot
for (const n of root.listNodes()) {
  const e = n.getExtras(); if (!n.getMesh() || n.getExtension('EXT_mesh_gpu_instancing')) continue;
  if (e.g === 'door' || Object.keys(e).some(k => !STD.has(k))) { n.addChild(doc.createNode('').setMesh(n.getMesh())); n.setMesh(null); }
}
// UV0 in feet: snapped to 1/256 ft; zeroed (compresses away) where neither the material nor a finish swap has a texture
const MJ = JSON.parse(fs.readFileSync(new URL('../../../app/v2/assets/materials.json', import.meta.url)));
const slotted = new Set(); for (const n of root.listNodes()) if (n.getMesh() && (n.getExtras().slot || n.getParentNode()?.getExtras().slot)) slotted.add(n.getMesh());
const uv0 = new Map();   // accessors can be shared by several primitives
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) {
  const a = p.getAttribute('TEXCOORD_0'); if (a) uv0.set(a, uv0.get(a) || slotted.has(m) || !!MJ[p.getMaterial()?.getName()]?.tex);
}
for (const [a, keep] of uv0) { const v = a.getArray(); for (let i = 0; i < v.length; i++) v[i] = keep ? Math.round(v[i] * 256) / 256 : 0; a.setArray(v); }
await doc.transform(weld(), prune({ keepAttributes: true, keepExtras: true }));
await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizationVolume: 'mesh', pattern: /^(POSITION|NORMAL|TEXCOORD_1)$/ }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(dst, doc);
// ---- stats
let draws = 0, tris = 0, itris = 0; const by = {}, big = [];
for (const n of root.listNodes()) {
  const m = n.getMesh(); if (!m) continue; const par = n.getExtras().g ? n : n.getParentNode() || n, e = par.getExtras(), x = n.getExtension('EXT_mesh_gpu_instancing'), k = x ? x.getAttribute('TRANSLATION').getCount() : 1;
  const P = m.listPrimitives(), t = P.reduce((s, p) => s + p.getIndices().getCount() / 3, 0); draws += P.length; tris += t; itris += t * k;
  const b = by[e.g] ||= { nodes: 0, draws: 0, tris: 0 }; b.nodes++; b.draws += P.length; b.tris += t * k; big.push([P.length, t * k, par.getName()]);
}
const mb = f => (fs.statSync(f).size / 1e6).toFixed(2) + ' MB';
console.log(`house.glb ${mb(dst)} (raw ${mb(src)}), ${root.listNodes().length} nodes, ${draws} draw calls, ${Math.round(tris)} unique triangles, ${Math.round(itris)} drawn, ${batches} instanced batches`);
console.table(by); console.log('most draw calls:', big.sort((a, b) => b[0] - a[0]).slice(0, 8).map(b => `${b[2]} ${b[0]}`).join(', ')); console.log('most triangles:', big.sort((a, b) => b[1] - a[1]).slice(0, 8).map(b => `${b[2]} ${b[1]}`).join(', '));
if (draws > 450) console.log('WARNING: more than 450 draw calls'); if (fs.statSync(dst).size > 12e6) console.log('WARNING: house.glb is over 12 MB');
