// raw item GLBs -> meshopt GLBs.   node pack_items.mjs src dst [src dst ...]     Keeps one node per (slot, material) with its extras.
import { createRequire } from 'node:module'; import fs from 'node:fs';
const req = createRequire(new URL('../pack/package.json', import.meta.url));
const { NodeIO } = req('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression } = req('@gltf-transform/extensions'), { reorder, quantize } = req('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = req('meshoptimizer');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), a = process.argv.slice(2);
for (let i = 0; i < a.length; i += 2) {
  const doc = await io.read(a[i]);
  await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizationVolume: 'mesh', pattern: /^(POSITION|NORMAL)$/ }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(a[i + 1], doc); console.log(a[i + 1], fs.statSync(a[i + 1]).size);
}
