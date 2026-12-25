// Viewer behaviour checks used by eval/smoke.mjs. Each feature loop adds its own block.
const dist = (a, b) => Math.hypot(a.x - b[0], a.y - b[2], a.z + b[1]);   // three vector vs Blender array

export default async function checks({ v, window, $, click, check, frames, until, out, query }) {
  // loading screen filled up from real progress, then left; About panel opens from the credit line
  const lod = v.config.lod[v.quality], bar = $('loader').querySelector('progress');
  check('loader finishes', $('loader').classList.contains('done') && bar.value === 1);
  check('loader saw real download progress', /MB|trees/.test($('loader').querySelector('.note').textContent), $('loader').querySelector('.note').textContent);
  check('loader knows the scene size', lod.bytes > 1e5, lod.bytes);
  const { createLoader } = await import('../web/loader.js');
  const broken = $('loader').cloneNode(true);
  createLoader(broken, 1e6).fail(new Error('Error creating WebGL context.'));
  check('loader failure says what to do', /WebGL/.test(broken.textContent) && !broken.querySelector('button').hidden && broken.querySelector('progress').hidden);
  click($('credits'));
  check('about panel opens with the map credit', $('about').hasAttribute('open') && /OpenStreetMap contributors/.test($('about').textContent) && !/undefined/.test($('about').textContent));
  click($('about').querySelector('.close'));
  check('about panel closes', !$('about').hasAttribute('open'));

  // fixed eval cameras: real draw calls and triangles after frustum culling
  v.tour.eval_cameras.forEach((cam, i) => {
    window.__setEvalCamera(i); frames(2);
    out.views.push({ id: cam.id, calls: window.__metrics.calls, triangles: window.__metrics.triangles });
  });

  // guided tour
  const keys = v.tour.spline, end = keys[keys.length - 1].t;
  click($('tour-play')); frames(1);
  check('tour starts at the first key', dist(v.camera.position, keys[0].pos) < 1, v.camera.position);
  frames(Math.round(keys[4].t * 1000 / 50), 50);
  check('tour follows the spline', dist(v.camera.position, keys[4].pos) < 3, v.camera.position);
  check('tour caption shows the stop', $('caption').textContent === keys[4].label, $('caption').textContent);
  v.renderer.domElement.dispatchEvent(new window.Event('pointerdown')); frames(2);
  const held = v.camera.position.clone(); frames(20);
  check('dragging pauses the tour', !v.guided.state.playing && v.camera.position.distanceTo(held) < 0.01 && v.controls.enabled);
  click($('tour-play')); frames(Math.ceil(end * 1000 / 50), 50);
  check('tour ends at the last key', !v.guided.state.playing && dist(v.camera.position, keys[keys.length - 1].pos) < 1);
  click($('tour-stop')); frames(140);
  check('ending the tour returns to the overview', dist(v.camera.position, v.tour.eval_cameras[0].position) < 1 && $('tour-bar').hidden);

  // hotspots: one marker per item, a card with real text, and a camera flight to the stop view
  const pins = [...window.document.querySelectorAll('.pin')];
  const enclosures = v.layout.enclosures.map((e) => e.id);
  check('hotspot marker for every enclosure', enclosures.every((id) => pins.some((p) => p.dataset.id === id)), pins.length);
  check('hotspot markers are on screen in the overview', pins.filter((p) => !p.hidden).length >= 12, pins.filter((p) => !p.hidden).length);
  for (const pin of pins) {
    click(pin); frames(130);
    const item = v.spots.items.find((i) => i.id === pin.dataset.id);
    const text = $('card').textContent;
    check(`hotspot ${item.id} opens a card and flies there`, !$('card').hidden && text.includes(item.title) && !/undefined|null/.test(text)
      && text.length > 80 && item.view && dist(v.camera.position, item.view.position) < 1, text.slice(0, 80));
  }
  click($('card').querySelector('.close')); frames(2);
  check('hotspot card closes', $('card').hidden);

  // LOD: phones get the light scene, everything else the full one, and slow frames lower the resolution
  const phone = query === 'phone';
  check(`LOD picks the ${phone ? 'phone' : 'full'} scene`, v.quality === (phone ? 'phone' : 'full'), v.quality);
  if (phone) check('LOD phone scene stays under 400k triangles', out.views.every((x) => x.triangles <= 400000), out.views);
  const before = v.governor.ratio();
  frames(200, 60);
  check(`LOD governor lowers resolution on slow frames (${phone ? 'phone' : 'full'})`, v.governor.ratio() < before, v.governor.ratio());
  frames(800, 12);
  check(`LOD governor restores resolution on fast frames (${phone ? 'phone' : 'full'})`, v.governor.ratio() > 0.95, v.governor.ratio());

  // time of day: toggle switches sun, sky, exposure and redraws the shadow map once; sky glow and lamp agree
  const { sunDirection, SKY_TURN } = await import('../web/daylight.js');
  const day = v.daylight, first = day.state.preset;
  for (let i = 0; i < day.state.names.length; i++) {
    const want = day.next();
    click($('time'));
    await until(() => day.state.preset === want && !$('time').disabled, `time of day ${want}`);
    const p = v.lighting.presets[want], d = sunDirection(p);
    const local = d.clone().applyEuler(new v.THREE.Euler(0, -SKY_TURN, 0));   // what the sky lookup sees
    const az = (Math.atan2(local.z, local.x) / (2 * Math.PI) + 0.5 - 0.5) * 360;
    const err = Math.abs(((az - p.sun_azimuth_deg + 540) % 360) - 180);
    check(`time of day ${want}: light, exposure and shadows follow`, Math.abs(day.sun.intensity - p.sun_strength) < 1e-6
      && Math.abs(v.renderer.toneMappingExposure - 2 ** p.exposure) < 1e-6 && v.scene.environment
      && day.sun.position.clone().sub(day.sun.target.position).normalize().dot(d) > 0.9999);
    check(`time of day ${want}: sky glow sits behind the sun lamp`, err < 1, { az, want: p.sun_azimuth_deg });
    frames(3);
    check(`time of day ${want}: shadow map is drawn once`, Boolean(day.sun.shadow.map) && !v.renderer.shadowMap.needsUpdate && !v.renderer.shadowMap.autoUpdate);
  }
  check('time of day returns to the first preset', day.state.preset === first);

  // 360 views: every pano in config opens from its card, faces its subject, looks around, and Escape returns
  const ids = Object.keys(v.config.panos).filter((k) => !k.startsWith('_'));
  if (ids.length) check('pano exists for every enclosure', enclosures.every((id) => ids.includes(id)), ids.length);
  const ray = new v.THREE.Raycaster();
  for (const id of ids) {
    const item = v.spots.items.find((i) => i.id === id);
    v.spots.open(id); frames(2);
    const btn = [...$('card').querySelectorAll('.actions button')].find((b) => /360/.test(b.textContent));
    if (btn) click(btn);
    await until(() => v.pano.state.id === id, `pano ${id}`);
    frames(2); v.pano.scene.updateMatrixWorld(true); v.pano.camera.updateMatrixWorld(true);
    // the image column under the view centre must be the subject's compass bearing (centre column = north)
    ray.set(new v.THREE.Vector3(), v.pano.camera.getWorldDirection(new v.THREE.Vector3()));
    v.pano.sphere.material.side = v.THREE.DoubleSide;
    const hit = ray.intersectObject(v.pano.sphere)[0];
    const want = ((Math.atan2(item.pos[0] - item.eye[0], item.pos[1] - item.eye[1]) / (2 * Math.PI) + 0.5) % 1 + 1) % 1;
    const err = hit ? Math.abs(((hit.uv.x - want + 1.5) % 1) - 0.5) : 1;
    check(`pano ${id} opens facing its subject`, btn && err < 0.004 && window.document.body.classList.contains('pano') && !$('panobar').hidden, { err });
    const yaw = v.pano.state.yaw;
    window.dispatchEvent(new window.KeyboardEvent('keydown', { code: 'ArrowRight' }));
    check(`pano ${id} looks around`, v.pano.state.yaw > yaw);
    window.document.body.dispatchEvent(new window.KeyboardEvent('keydown', { code: 'Escape', bubbles: true })); frames(2);
    check(`pano ${id} returns to the zoo`, !v.pano.state.id && $('panobar').hidden && !$('card').hidden && v.controls.enabled);
  }
}
