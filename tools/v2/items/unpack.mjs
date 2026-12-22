// meshopt item GLBs -> plain float GLBs that snap.py can read.   node unpack.mjs src dst [src dst ...]
import { createRequire } from 'node:module';
const req = createRequire(new URL('../pack/package.json', import.meta.url));
const { NodeIO } = req('@gltf-transform/core'), { ALL_EXTENSIONS } = req('@gltf-transform/extensions'), { dequantize } = req('@gltf-transform/functions'), { MeshoptDecoder } = req('meshoptimizer');
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), a = process.argv.slice(2);
for (let i = 0; i < a.length; i += 2) { const d = await io.read(a[i]); await d.transform(dequantize({ pattern: /^(POSITION|NORMAL|TEXCOORD_0)$/ })); for (const e of d.getRoot().listExtensionsUsed()) e.dispose(); await io.write(a[i + 1], d); }
