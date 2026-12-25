// Picks the scene version (config.json "lod") and keeps the frame rate up. Plain functions, no classes.

// ?quality=full|phone wins; otherwise small touch screens and low-memory devices get the light scene.
export function pickQuality(params, lod) {
  const asked = params.get('quality');
  if (asked && lod[asked]) return asked;
  const smallTouch = matchMedia('(pointer: coarse)').matches && Math.min(innerWidth, innerHeight) < 820;
  const lowMemory = navigator.deviceMemory !== undefined && navigator.deviceMemory <= 4;
  return smallTouch || lowMemory ? 'phone' : 'full';
}

// Adaptive resolution: average 45 frames; slower than ~30 fps -> fewer pixels, faster than ~55 fps -> more.
export function createResolutionGovernor(renderer, { maxRatio, minRatio }) {
  let ratio = Math.min(devicePixelRatio, maxRatio), sum = 0, n = 0;
  renderer.setPixelRatio(ratio);
  return {
    ratio: () => ratio,
    frame(ms) {
      if (ms > 250) return;            // tab was hidden or something loaded
      sum += ms; n += 1;
      if (n < 45) return;
      const avg = sum / n;
      sum = 0; n = 0;
      const top = Math.min(devicePixelRatio, maxRatio);
      const next = avg > 34 ? Math.max(minRatio, ratio * 0.8) : avg < 18 ? Math.min(top, ratio * 1.1) : ratio;
      if (Math.abs(next - ratio) < 0.02) return;
      ratio = next;
      renderer.setPixelRatio(ratio);
    },
  };
}
