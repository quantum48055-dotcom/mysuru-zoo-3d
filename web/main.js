// Mysuru Zoo 3D viewer. Data-driven: web/config.json + data/*.json, same files Blender reads.
// Plain functions, no classes. ?probe loads eval/probe.js and exposes window.__metrics.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { createTour } from './tour.js';
import { installAgX } from './agx.js';
import { createDaylight, enableShadows } from './daylight.js';
import { createResolutionGovernor, pickQuality } from './quality.js';
import { bearingTo, createPanoView } from './pano.js';
import { bindAbout, createLoader } from './loader.js';
import { createHotspots, hotspotItems } from './hotspots.js';

const t0 = performance.now();
const params = new URLSearchParams(location.search);

async function loadJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`fetch ${url}: ${r.status}`);
  return r.json();
}

// Blender is +Z up, glTF/three is +Y up: (x, y, z)_blender -> (x, z, -y)_three
function toThree([x, y, z]) { return new THREE.Vector3(x, z, -y); }

function makeRenderer() {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = installAgX(THREE.AgXToneMapping);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.body.appendChild(renderer.domElement);
  return renderer;
}

// Portrait screens: widen the vertical field of view so at least 45 degrees stay visible sideways.
function fitFov(fov, aspect) {
  const need = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(22.5)) / aspect);
  return Math.min(Math.max(fov, THREE.MathUtils.radToDeg(need)), 90);
}

function setCamera(camera, controls, cam) {
  camera.position.copy(toThree(cam.position));
  camera.fov = fitFov(cam.fov_deg, camera.aspect);
  camera.updateProjectionMatrix();
  controls.target.copy(toThree(cam.target));
  camera.lookAt(controls.target);
  controls.update();
}

// Screen position of a Blender-axis point for the HTML markers.
const projected = new THREE.Vector3();
function projectTo(camera) {
  return ([x, y, z]) => {
    projected.set(x, z, -y);
    const dist = projected.distanceTo(camera.position);
    projected.project(camera);
    return { x: (projected.x + 1) / 2 * innerWidth, y: (1 - projected.y) / 2 * innerHeight, dist,
      visible: projected.z < 1 && Math.abs(projected.x) < 1.02 && Math.abs(projected.y) < 1.02 };
  };
}

// Eased camera move to a {position, target, fov_deg} view; returns {update(dt), cancel(), active()}.
function createFlight(camera, controls) {
  let f = null;
  return {
    to(view, seconds = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0.01 : 1.8) {
      f = { t: 0, seconds, p0: camera.position.clone(), q0: controls.target.clone(), v0: camera.fov,
        p1: toThree(view.position), q1: toThree(view.target), v1: fitFov(view.fov_deg, camera.aspect) };
    },
    cancel() { f = null; },
    active: () => Boolean(f),
    update(dt) {
      if (!f) return;
      f.t = Math.min(f.t + Math.min(dt, 0.1) / f.seconds, 1);
      const e = f.t * f.t * (3 - 2 * f.t);
      camera.position.lerpVectors(f.p0, f.p1, e);
      camera.position.y += Math.sin(Math.PI * e) * f.p0.distanceTo(f.p1) * 0.12;   // slight arc over the trees
      controls.target.lerpVectors(f.q0, f.q1, e);
      camera.fov = f.v0 + (f.v1 - f.v0) * e;
      camera.updateProjectionMatrix();
      camera.lookAt(controls.target);
      if (f.t >= 1) f = null;
    },
  };
}

// Tour bar: play/pause, stop, scrubber and caption. Dragging or zooming the view pauses the tour.
function bindTourUI(tour, controls, canvas, goHome, onEscape) {
  const $ = (id) => document.getElementById(id);
  const play = $('tour-play'), stop = $('tour-stop'), bar = $('tour-bar'), cap = $('caption');
  bar.max = tour.state.end;
  play.addEventListener('click', () => (tour.state.playing ? tour.pause() : tour.play()));
  const end = () => { if (tour.state.active) { tour.stop(); goHome(); } };
  stop.addEventListener('click', end);
  bar.addEventListener('input', () => { tour.pause(); tour.seek(Number(bar.value)); });
  for (const ev of ['pointerdown', 'wheel']) {
    // capture: hand the camera back before OrbitControls sees the same event
    canvas.addEventListener(ev, () => { if (document.body.classList.contains('pano')) return; tour.pause(); controls.enabled = true; }, { passive: true, capture: true });
  }
  addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('button, input') && e.code !== 'Escape') return;
    if (document.getElementById('about').open) return;
    if (document.body.classList.contains('pano') && e.code !== 'Escape') return;
    if (e.code === 'Space') { e.preventDefault(); play.click(); }
    if (e.code === 'Escape') { onEscape(); end(); }
  });
  return () => {   // called every frame
    const s = tour.state;
    if (!document.body.classList.contains('pano')) controls.enabled = !s.playing;
    play.textContent = s.playing ? 'Pause' : (s.active ? 'Resume tour' : 'Start guided tour');
    stop.hidden = bar.hidden = !s.active;
    if (s.active && document.activeElement !== bar) bar.value = s.t;
    const text = tour.caption();
    if (cap.textContent !== text) cap.textContent = text;
    cap.classList.toggle('on', Boolean(text));
  };
}

// One button cycles the lighting presets; its label names the light you switch to. Key: T.
function bindTimeUI(daylight) {
  const b = document.getElementById('time');
  const label = () => { b.textContent = daylight.next().replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()); };
  b.addEventListener('click', async () => {
    b.disabled = true;
    try { await daylight.set(daylight.next()); } finally { b.disabled = false; label(); }
  });
  addEventListener('keydown', (e) => { if (e.code === 'KeyT' && !e.ctrlKey && !e.metaKey && !b.disabled) b.click(); });
  label();
}

let loader = null;
async function main() {
  const config = await loadJSON('./config.json');
  const [tour, lighting, layout, species, skies] = await Promise.all(
    ['tour', 'lighting', 'layout', 'species', 'sky'].map((k) => loadJSON(config.data[k])));
  document.getElementById('credits').textContent = config.credits;
  document.getElementById('map-credit').textContent = config.map_credit;
  bindAbout(document.getElementById('credits'), document.getElementById('about'));

  const quality = pickQuality(params, config.lod);
  const lod = config.lod[quality];
  loader = createLoader(document.getElementById('loader'), lod.bytes);
  const renderer = makeRenderer();
  const governor = createResolutionGovernor(renderer, { maxRatio: lod.max_pixel_ratio, minRatio: lod.min_pixel_ratio });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.5, 40000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  const loadTexture = (url) => new THREE.TextureLoader().loadAsync(/^https?:/.test(url) ? url : './' + url);
  const daylight = createDaylight({ renderer, scene, lighting, skies, shadowSize: lod.shadow_map, shadowRect: config.shadow_rect, loadTexture });
  const pano = createPanoView({ canvas: renderer.domElement, loadTexture, urls: config.panos });
  setCamera(camera, controls, tour.eval_cameras[0]);

  const [gltf] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(lod.glb, loader.progress),
    daylight.set(params.get('time') in lighting.presets ? params.get('time') : lighting.default)]);
  enableShadows(gltf.scene);
  scene.add(gltf.scene);
  loader.done();

  const guided = createTour({ keys: tour.spline, fov: tour.tour_fov_deg,
    applyPose: (position, target, fov_deg) => setCamera(camera, controls, { position, target, fov_deg }),
    onChange: (s) => { if (s.playing) { flight.cancel(); spots.close(); } document.body.classList.toggle('touring', s.playing); } });
  const flight = createFlight(camera, controls);
  const spots = createHotspots({ items: hotspotItems(layout, species, tour), layer: document.getElementById('pins'),
    card: document.getElementById('card'), project: projectTo(camera),
    onOpen: (item) => { guided.pause(); controls.enabled = true; if (item.view) flight.to(item.view); },
    actions: (item) => (item.eye && pano.has(item.id) ? [{ label: 'Look around in 360°', run: (b) => enterPano(item, b) }] : []) });
  const enterPano = async (item, button) => {
    button.disabled = true;
    button.textContent = 'Loading 360° view…';
    try {
      await pano.open(item.id, bearingTo(item.eye, item.pos));
      controls.enabled = false;
      document.getElementById('pano-title').textContent = item.title;
      document.getElementById('panobar').hidden = false;
      document.body.classList.add('pano');
      document.getElementById('pano-close').focus({ preventScroll: true });
      button.textContent = 'Look around in 360°';
    } catch (err) { console.warn('360 view failed', err); button.textContent = '360° view could not load. Try again'; }
    button.disabled = false;
  };
  const leavePano = () => {
    if (!pano.state.id) return false;
    pano.close();
    controls.enabled = true;
    document.body.classList.remove('pano');
    document.getElementById('panobar').hidden = true;
    return true;
  };
  document.getElementById('pano-close').addEventListener('click', leavePano);
  const refreshTourUI = bindTourUI(guided, controls, renderer.domElement, () => flight.to(tour.eval_cameras[0]), () => leavePano() || spots.close());
  bindTimeUI(daylight);
  for (const ev of ['pointerdown', 'wheel']) renderer.domElement.addEventListener(ev, () => flight.cancel(), { passive: true, capture: true });

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    if (pano.state.id) pano.resize();
    renderer.setSize(innerWidth, innerHeight);
  });

  let probe = null;
  if (params.has('probe')) {
    probe = await import('../eval/probe.js');
    probe.installProbe({ renderer, scene, camera, t0,
      setEvalCamera: (i) => setCamera(camera, controls, tour.eval_cameras[i]) });
  }
  if (params.has('probe')) window.__viewer = { THREE, renderer, scene, camera, controls, guided, spots, flight, pano, governor, quality, daylight, config, tour, layout, lighting };
  let last = performance.now();
  renderer.setAnimationLoop(() => {
    const now = performance.now();
    const dt = (now - last) / 1000;
    last = now;
    governor.frame(dt * 1000);
    guided.update(dt);
    flight.update(dt);
    refreshTourUI();
    if (!guided.state.playing && !flight.active() && !pano.state.id) controls.update();
    camera.updateMatrixWorld();
    spots.update();
    renderer.info.reset();
    renderer.render(pano.state.id ? pano.scene : scene, pano.state.id ? pano.camera : camera);
    if (probe) probe.onFrame(renderer);
  });
}

main().catch((err) => { console.error(err); (loader || createLoader(document.getElementById('loader'))).fail(err); });
