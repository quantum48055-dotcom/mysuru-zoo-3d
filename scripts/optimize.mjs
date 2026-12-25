// out/zoo_raw.glb -> web GLB: dedup, prune, weld, vertex-cache reorder, 16-bit positions, 10-bit normals,
// 12-bit colours, EXT_meshopt_compression. Node names stay. Usage: node scripts/optimize.mjs <src> <dst> [ratio]
// With a ratio the big organic meshes (trees, lake grounds, hills) are also simplified to about that share of
// their triangles (PLAIN=1 skips compression so Blender can open the result): the phone version (web/config.json "lod").
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, prune, quantize, reorder, simplifyPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const [src, dst, ratio] = process.argv.slice(2);
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(src);
await doc.transform(dedup(), prune(), weld());
if (ratio) {
  const heavy = /^(flora_|ground_z|lm_.*_trees$|lm_chamundi)/;
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getMesh() || !heavy.test(node.getName())) continue;
    for (const prim of node.getMesh().listPrimitives()) {
      simplifyPrimitive(prim, { simplifier: MeshoptSimplifier, ratio: Number(ratio), error: 0.004 });
    }
  }
  await doc.transform(prune());
}
await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
  quantize({ quantizePosition: 16, quantizeNormal: 10, quantizeColor: 12, quantizationVolume: 'mesh' }),
);
if (!process.env.PLAIN) doc.createExtension(EXTMeshoptCompression).setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(dst, doc);
console.log('OPTIMIZED ' + dst);
