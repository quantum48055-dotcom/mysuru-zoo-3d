// Mysuru Zoo 3D viewer. Data-driven: web/config.json + data/*.json, same files Blender reads.
// Plain functions, no classes. ?probe loads eval/probe.js and exposes window.__metrics.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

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
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.body.appendChild(renderer.domElement);
  return renderer;
}

function addLights(scene, lighting) {
  const p = lighting.presets[lighting.default];
  const elev = THREE.MathUtils.degToRad(p.sun_elevation_deg);
  const azim = THREE.MathUtils.degToRad(p.sun_azimuth_deg);
  const sun = new THREE.DirectionalLight(new THREE.Color(...p.sun_color), p.sun_strength);
  sun.position.copy(toThree([Math.cos(elev) * Math.sin(azim), Math.cos(elev) * Math.cos(azim), Math.sin(elev)]).multiplyScalar(1000));
  const skyCol = new THREE.Color(...(p.web_sky_color || [0.75, 0.84, 1.0]));
  const groundCol = new THREE.Color(...(p.web_ground_color || [0.23, 0.23, 0.16]));
  scene.add(sun, new THREE.HemisphereLight(skyCol, groundCol, p.sky_strength * 5));
  scene.background = new THREE.Color(...(p.web_background || [0.56, 0.66, 0.77]));
  return p;
}

function setCamera(camera, controls, cam) {
  camera.position.copy(toThree(cam.position));
  camera.fov = cam.fov_deg;
  camera.updateProjectionMatrix();
  controls.target.copy(toThree(cam.target));
  controls.update();
}

async function main() {
  const config = await loadJSON('./config.json');
  const [tour, lighting] = await Promise.all([loadJSON(config.data.tour), loadJSON(config.data.lighting)]);
  document.getElementById('credits').textContent = config.credits;

  const renderer = makeRenderer();
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.5, 40000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  const preset = addLights(scene, lighting);
  renderer.toneMappingExposure = Math.pow(2, preset.exposure || 0);  // same exposure as Blender's view transform
  setCamera(camera, controls, tour.eval_cameras[0]);

  const gltf = await new GLTFLoader().loadAsync(config.scene.glb);
  scene.add(gltf.scene);
  document.getElementById('loader').classList.add('done');

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  let probe = null;
  if (params.has('probe')) {
    probe = await import('../eval/probe.js');
    probe.installProbe({ renderer, scene, camera, t0,
      setEvalCamera: (i) => setCamera(camera, controls, tour.eval_cameras[i]) });
  }
  renderer.setAnimationLoop(() => {
    controls.update();
    renderer.info.reset();
    renderer.render(scene, camera);
    if (probe) probe.onFrame(renderer);
  });
}

main().catch((err) => { console.error(err); document.getElementById('loader').textContent = 'Failed to load: ' + err.message; });
