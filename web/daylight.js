// Time of day from data/lighting.json: sun light with a one-off shadow map, and the preset's Blender sky
// (render/sky.py -> web/data/sky.json) as background, reflections and fill light. No classes.
import * as THREE from 'three';

// Compass azimuth from +Y toward +X, Blender axes, returned in three.js axes (+Y up).
export function sunDirection(p) {
  const el = THREE.MathUtils.degToRad(p.sun_elevation_deg), az = THREE.MathUtils.degToRad(p.sun_azimuth_deg);
  return new THREE.Vector3(Math.cos(el) * Math.sin(az), Math.sin(el), -Math.cos(el) * Math.cos(az));
}

// Fit the sun's orthographic shadow camera around a ground rectangle [x0, y0, x1, y1] (Blender axes).
export function fitShadow(sun, dir, rect, height = 30) {
  const [x0, y0, x1, y1] = rect;
  const centre = new THREE.Vector3((x0 + x1) / 2, 0, -(y0 + y1) / 2);
  sun.target.position.copy(centre);
  sun.position.copy(centre).addScaledVector(dir, 2000);
  const view = new THREE.Matrix4().lookAt(sun.position, centre, new THREE.Vector3(0, 1, 0)).setPosition(sun.position).invert();
  const box = new THREE.Box3();
  for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [0, height]) box.expandByPoint(new THREE.Vector3(x, z, -y).applyMatrix4(view));
  const c = sun.shadow.camera;
  Object.assign(c, { left: box.min.x, right: box.max.x, bottom: box.min.y, top: box.max.y, near: Math.max(1, -box.max.z - 50), far: -box.min.z + 50 });
  c.updateProjectionMatrix();
}

const NO_CAST = /^(ground_|lm_karanji_lake$|lm_chamundi|floor_)/;   // flat or huge: they only receive

export function enableShadows(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    let named = o;
    while (named.parent && named.parent !== root && !named.name.match(/^(ground_|lm_|en_|floor_|flora_|props_|fauna_|paths_|plaza)/)) named = named.parent;
    o.receiveShadow = true;
    o.castShadow = !NO_CAST.test(named.name) && !o.material.transparent && !/^grass_/.test(named.name);   // grass shadows cost more than they show
  });
}

export function createDaylight({ renderer, scene, lighting, skies, shadowSize, shadowRect, loadTexture }) {
  const sun = new THREE.DirectionalLight(0xffffff, 1);
  scene.add(sun, sun.target);
  if (shadowSize) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = false;      // static scene: drawn once per preset, not every frame
    sun.castShadow = true;
    sun.shadow.mapSize.set(shadowSize, shadowSize);
    sun.shadow.normalBias = 0.6;
    sun.shadow.bias = -0.0002;
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  const cache = new Map();
  const state = { preset: null, names: Object.keys(lighting.presets) };

  async function sky(name) {
    if (!cache.has(name)) {
      const tex = await loadTexture(skies[name].url);
      tex.mapping = THREE.EquirectangularReflectionMapping;
      tex.colorSpace = THREE.SRGBColorSpace;
      // render/sky.py: centre column looks along +Y (three -Z); three's equirect centre looks along +X
      cache.set(name, { background: tex, environment: pmrem.fromEquirectangular(tex).texture });
    }
    return cache.get(name);
  }

  async function set(name) {
    const p = lighting.presets[name];
    const s = await sky(name);
    const dir = sunDirection(p);
    sun.color.setRGB(...p.sun_color);
    sun.intensity = p.sun_strength;             // W/m2 in Blender = three's directional intensity
    fitShadow(sun, dir, shadowRect);
    scene.background = s.background;
    scene.environment = s.environment;
    scene.backgroundIntensity = scene.environmentIntensity = skies[name].scale;
    scene.backgroundRotation.set(0, SKY_TURN, 0);
    scene.environmentRotation.set(0, SKY_TURN, 0);
    renderer.toneMappingExposure = Math.pow(2, p.exposure || 0);
    renderer.shadowMap.needsUpdate = Boolean(shadowSize);
    state.preset = name;
  }
  return { state, set, sun, next: () => state.names[(state.names.indexOf(state.preset) + 1) % state.names.length] };
}

// three's equirect lookup: u = atan(dir.z, dir.x) / 2pi + 0.5, so the centre column (u = 0.5) is +X.
// Our centre column is -Z (Blender +Y). See eval/smoke_checks.mjs for the numeric check.
export const SKY_TURN = Math.PI / 2;
