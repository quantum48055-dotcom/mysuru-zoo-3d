// Vendors the three.js files the viewer imports into web/vendor/three, minified one by one (same module
// layout, so the import map keeps working). Run after changing the three version: node scripts/vendor_three.mjs
import { build } from 'esbuild';
import { copyFileSync, mkdirSync, rmSync } from 'node:fs';
import path from 'node:path';

const SRC = 'node_modules/three', DST = 'web/vendor/three';
const FILES = {
  'build/three.core.js': 'three.core.js',
  'build/three.module.js': 'three.module.js',
  'examples/jsm/controls/OrbitControls.js': 'addons/controls/OrbitControls.js',
  'examples/jsm/loaders/GLTFLoader.js': 'addons/loaders/GLTFLoader.js',
  'examples/jsm/utils/BufferGeometryUtils.js': 'addons/utils/BufferGeometryUtils.js',
  'examples/jsm/utils/SkeletonUtils.js': 'addons/utils/SkeletonUtils.js',
  'examples/jsm/libs/meshopt_decoder.module.js': 'addons/libs/meshopt_decoder.module.js',
};
rmSync(DST, { recursive: true, force: true });
for (const [from, to] of Object.entries(FILES)) {
  mkdirSync(path.dirname(path.join(DST, to)), { recursive: true });
  await build({ entryPoints: [path.join(SRC, from)], outfile: path.join(DST, to), minify: true, bundle: false,
    format: 'esm', target: 'es2022', legalComments: 'inline', logLevel: 'error' });
}
copyFileSync(path.join(SRC, 'LICENSE'), path.join(DST, 'LICENSE'));
console.log('VENDORED three.js into ' + DST);
