// Functional smoke test of the viewer without a browser: jsdom for the page, a stub WebGL2 context for
// three.js, files read from web/. Runs the real web/index.html + main.js + vendored three.js, clicks the
// real controls and reads renderer.info, so tour/hotspot/LOD logic, draw calls and triangles are tested.
// It cannot see pixels, shader compile errors or real load time: those still need a browser.
// Usage: node eval/smoke.mjs   -> one JSON line {ok, errors[], checks{}, views[]}
import { readFileSync, existsSync } from 'node:fs';
import { registerHooks } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { JSDOM, VirtualConsole } from 'jsdom';
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { installStubGL, shaders } from './stub_gl.mjs';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'web');
const query = process.argv[2] || '';
const out = { ok: false, errors: [], checks: {}, views: [], query };
const html = readFileSync(path.join(WEB, 'index.html'), 'utf8');
const imports = JSON.parse(html.match(/<script type="importmap">([\s\S]*?)<\/script>/)[1]).imports;

registerHooks({   // resolve bare imports through the page's own import map -> vendored files
  resolve(spec, ctx, next) {
    for (const [k, v] of Object.entries(imports)) {
      if (spec === k || (k.endsWith('/') && spec.startsWith(k))) {
        const file = path.join(WEB, v + spec.slice(k.length));
        if (!existsSync(file)) out.errors.push(`import map target missing: ${file}`);
        return { url: pathToFileURL(file).href, format: 'module', shortCircuit: true };
      }
    }
    const r = next(spec, ctx);
    return r.url.includes('/web/') || r.url.includes('/eval/') ? { ...r, format: 'module' } : r;
  },
});

const vc = new VirtualConsole();
vc.on('jsdomError', (e) => out.errors.push(`page: ${e.message}`));
const dom = new JSDOM(html, { url: `http://localhost/web/index.html?probe${query ? '&' + query : ''}`, pretendToBeVisual: true, virtualConsole: vc });
const { window } = dom;
installStubGL(window);
window.HTMLElement.prototype.setPointerCapture = window.HTMLElement.prototype.releasePointerCapture = () => {};   // no real pointers here

// images: jsdom does not decode them, so report load/error from whether the file exists
Object.defineProperty(window.HTMLImageElement.prototype, 'src', { configurable: true, set(url) {
  const file = path.join(WEB, '..', new URL(url, window.location.href).pathname);
  const ok = /^(blob|data):/.test(url) || existsSync(file);
  if (!ok) out.errors.push(`404 image ${url}`);
  setTimeout(() => this.dispatchEvent(new window.Event(ok ? 'load' : 'error')), 0);
} });
let rafQueue = [];
let clock = 1000;
const g = globalThis;
const define = (k, v) => Object.defineProperty(g, k, { value: v, configurable: true, writable: true });
for (const k of ['document', 'location', 'HTMLElement', 'HTMLCanvasElement', 'Image', 'Event', 'KeyboardEvent', 'ImageData', 'ProgressEvent', 'CustomEvent']) if (window[k]) define(k, window[k]);
define('window', window); define('self', g); define('navigator', window.navigator);
define('innerWidth', query.includes('phone') ? 390 : 1280); define('innerHeight', query.includes('phone') ? 844 : 720); define('devicePixelRatio', 1);
define('addEventListener', window.addEventListener.bind(window)); define('removeEventListener', window.removeEventListener.bind(window));
define('matchMedia', (q) => ({ matches: query.includes('phone') && /coarse|max-width/.test(q), addEventListener() {} }));
define('requestAnimationFrame', (f) => { rafQueue.push(f); return rafQueue.length; }); define('cancelAnimationFrame', () => {});
window.requestAnimationFrame = g.requestAnimationFrame; window.innerWidth = g.innerWidth; window.innerHeight = g.innerHeight;
performance.now = () => clock;
define('createImageBitmap', async () => ({ width: 4, height: 4, close() {} }));
const nativeFetch = g.fetch;
define('fetch', async (req) => {
  const url = new URL(typeof req === 'string' ? req : req.url, 'http://localhost/web/');
  if (url.protocol === 'blob:' || url.protocol === 'data:') return nativeFetch(req);
  const file = path.join(WEB, '..', decodeURIComponent(url.pathname));
  if (!existsSync(file)) { out.errors.push(`404 ${url.pathname}`); return new Response('', { status: 404 }); }
  loaded.push([url.pathname, readFileSync(file).length]);
  return new Response(readFileSync(file), { status: 200 });
});
const loaded = [];
const NativeRequest = g.Request;
define('Request', function (u, o) { return new NativeRequest(new URL(u, 'http://localhost/web/'), o); });
for (const m of ['error', 'warn']) {
  const orig = console[m];
  console[m] = (...a) => { (m === 'error' ? out.errors : (out.warnings ||= [])).push(a.map(String).join(' ').slice(0, 300)); if (process.env.DEBUG) orig(...a); };
}
process.on('unhandledRejection', (e) => out.errors.push(`unhandled: ${e.stack || e}`.slice(0, 500)));

function frames(n, ms = 16.7) {
  for (let i = 0; i < n; i++) { clock += ms; const q = rafQueue; rafQueue = []; q.forEach((f) => f(clock)); }
}
const settle = () => new Promise((r) => setTimeout(r, 0));
async function until(cond, what, tries = 4000) {
  for (let i = 0; i < tries; i++) { if (cond()) return true; await settle(); if (i % 5 === 0) frames(1); }
  out.errors.push(`timeout: ${what}`);
  return false;
}
const $ = (id) => window.document.getElementById(id);
const click = (el) => el.dispatchEvent(new window.MouseEvent('click', { bubbles: true, cancelable: true }));
const check = (name, ok, info) => { out.checks[name] = Boolean(ok); if (!ok) out.errors.push(`check failed: ${name}${info === undefined ? '' : ' ' + JSON.stringify(info)}`); };

try {
  await import(pathToFileURL(path.join(WEB, 'main.js')).href);
  if (await until(() => window.__metrics && window.__metrics.ready, 'viewer ready')) {
    const v = window.__viewer;
    const { default: tests } = await import('./smoke_checks.mjs');
    await tests({ v, window, $, click, check, frames, settle, until, out, query });
  }
} catch (e) { out.errors.push(String(e.stack || e).slice(0, 800)); }
// compile every shader three.js generated with the Khronos reference compiler, when it is installed
if (spawnSync('glslangValidator', ['--version']).status === 0) {
  const dir = path.join(WEB, '..', 'out', `shaders_${query || 'full'}`);
  mkdirSync(dir, { recursive: true });
  const files = [...shaders].map(([src, stage], i) => { const f = path.join(dir, `${i}.${stage}`); writeFileSync(f, src.replace(/\baverage\b/g, 'average_')); /* glslang reserves average() */ return f; });
  const r = spawnSync('glslangValidator', files, { encoding: 'utf8' });
  const bad = r.stdout.split('\n').filter((l) => /^ERROR/.test(l));
  out.shaders = { compiled: files.length, errors: bad.length };
  if (bad.length) out.errors.push(...bad.slice(0, 5));
} else out.shaders = { compiled: 0, note: 'glslangValidator not installed' };
out.loaded_mb = +(loaded.reduce((a, [, n]) => a + n, 0) / 1e6).toFixed(3);
out.ok = out.errors.length === 0;
console.log(JSON.stringify(out));
process.exit(out.ok ? 0 : 1);
