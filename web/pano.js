// 360 degree views: an equirect image (render/panos.py) on the inside of a sphere with its own scene and
// look-around controls. The image already carries Blender's tone curve, so it is drawn untouched. No classes.
import * as THREE from 'three';

export function createPanoView({ canvas, loadTexture, urls }) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(75, 1, 0.1, 100);
  const geometry = new THREE.SphereGeometry(10, 64, 32).scale(-1, 1, 1);   // seen from inside, not mirrored
  const material = new THREE.MeshBasicMaterial({ toneMapped: false });
  const sphere = new THREE.Mesh(geometry, material);
  sphere.rotation.y = -Math.PI / 2;      // image centre (north, Blender +Y) -> three -Z
  scene.add(sphere);
  const s = { id: null, yaw: 0, pitch: 0, fov: 75, busy: false };
  let drag = null;

  // yaw is a compass bearing in radians (0 north, clockwise)
  function apply() {
    s.pitch = Math.max(-1.45, Math.min(1.45, s.pitch));
    camera.fov = s.fov;
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    camera.lookAt(Math.sin(s.yaw) * Math.cos(s.pitch), Math.sin(s.pitch), -Math.cos(s.yaw) * Math.cos(s.pitch));
  }
  function turn(dx, dy) { const k = s.fov / innerHeight * Math.PI / 180; s.yaw -= dx * k; s.pitch += dy * k; apply(); }
  function zoom(f) { s.fov = Math.max(30, Math.min(95, s.fov * f)); apply(); }

  canvas.addEventListener('pointerdown', (e) => { if (s.id) { drag = { x: e.clientX, y: e.clientY, id: e.pointerId }; canvas.setPointerCapture(e.pointerId); } });
  canvas.addEventListener('pointermove', (e) => {
    if (!s.id || !drag || drag.id !== e.pointerId) return;
    turn(e.clientX - drag.x, e.clientY - drag.y);
    drag.x = e.clientX; drag.y = e.clientY;
  });
  for (const ev of ['pointerup', 'pointercancel']) canvas.addEventListener(ev, () => { drag = null; });
  canvas.addEventListener('wheel', (e) => { if (s.id) { e.preventDefault(); zoom(e.deltaY > 0 ? 1.08 : 0.92); } }, { passive: false });
  addEventListener('keydown', (e) => {
    const step = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] }[e.code];
    if (s.id && step) { e.preventDefault(); turn(...step); }
  });

  return {
    state: s, scene, camera, sphere,
    has: (id) => Boolean(urls[id]),
    async open(id, bearing) {
      s.busy = true;
      try {
        const tex = await loadTexture(urls[id]);
        tex.colorSpace = THREE.SRGBColorSpace;
        if (material.map) material.map.dispose();
        material.map = tex;
        material.needsUpdate = true;
        Object.assign(s, { id, yaw: bearing, pitch: -0.05, fov: innerWidth < innerHeight ? 85 : 75 });
        apply();
      } finally { s.busy = false; }
    },
    close() { s.id = null; drag = null; },
    resize: apply,
  };
}

// Compass bearing (radians) from one Blender-axis point to another.
export const bearingTo = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1]);
