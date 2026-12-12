// Loaded by web/main.js only with ?probe. Exposes window.__metrics for eval/run_eval.py.
// renderer.info.autoReset is turned off so calls/triangles describe exactly one frame.
let frames = 0;
let last = 0;
const frameMs = [];

export function installProbe({ renderer, scene, camera, t0, setEvalCamera }) {
  renderer.info.autoReset = false;
  window.__metrics = { ready: false, load_ms: Math.round(performance.now() - t0) };
  window.__setEvalCamera = (i) => { setEvalCamera(i); return true; };
  window.__sceneStats = () => {
    let meshes = 0;
    scene.traverse((o) => { if (o.isMesh) meshes += 1; });
    return { meshes };
  };
}

export function onFrame(renderer) {
  const now = performance.now();
  if (last) frameMs.push(now - last);
  last = now;
  frames += 1;
  const m = window.__metrics;
  m.calls = renderer.info.render.calls;
  m.triangles = renderer.info.render.triangles;
  m.textures = renderer.info.memory.textures;
  m.geometries = renderer.info.memory.geometries;
  m.frames = frames;
  const recent = frameMs.slice(-60);
  m.frame_ms = recent.length ? +(recent.reduce((a, b) => a + b, 0) / recent.length).toFixed(2) : null;
  if (frames >= 5) m.ready = true;
}
