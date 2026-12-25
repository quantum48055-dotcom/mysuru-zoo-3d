// Guided tour along data/tour.json "spline". Same sampler as render/tour_path.py (cubic Hermite in
// time, Catmull-Rom tangents, zero velocity at both ends). Plain functions, no classes.

function tangent(keys, i, field) {
  if (i === 0 || i === keys.length - 1) return [0, 0, 0];
  const a = keys[i - 1], b = keys[i + 1];
  return a[field].map((p, k) => (b[field][k] - p) / (b.t - a.t));
}

export function sampleSpline(keys, time, field) {
  const t = Math.min(Math.max(time, keys[0].t), keys[keys.length - 1].t);
  let i = 0;
  while (i < keys.length - 2 && t > keys[i + 1].t) i += 1;
  const a = keys[i], b = keys[i + 1];
  const h = b.t - a.t, u = (t - a.t) / h;
  const ma = tangent(keys, i, field), mb = tangent(keys, i + 1, field);
  const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u;
  const h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2;
  return a[field].map((p, k) => h00 * p + h10 * h * ma[k] + h01 * b[field][k] + h11 * h * mb[k]);
}

// The caption shows while the camera is nearer (in time) to a labelled key than to any other key.
export function captionAt(keys, t) {
  let best = keys[0];
  for (const k of keys) if (Math.abs(k.t - t) < Math.abs(best.t - t)) best = k;
  return best.label || '';
}

// Tour state machine. applyPose(pos, look) receives Blender-axis arrays; onChange fires on play/pause/stop.
export function createTour({ keys, fov, applyPose, onChange }) {
  const end = keys[keys.length - 1].t;
  const s = { playing: false, active: false, t: 0, end };
  const pose = () => applyPose(sampleSpline(keys, s.t, 'pos'), sampleSpline(keys, s.t, 'look'), fov);
  const emit = () => onChange && onChange(s);
  return {
    state: s,
    play() { if (s.t >= end) s.t = 0; s.playing = true; s.active = true; pose(); emit(); },
    pause() { if (s.playing) { s.playing = false; emit(); } },
    stop() { s.playing = false; s.active = false; s.t = 0; emit(); },
    seek(t) { s.t = Math.min(Math.max(t, 0), end); s.active = true; pose(); emit(); },
    update(dt) {   // dt in seconds; long frames (hidden tab) are capped so the camera never jumps
      if (!s.playing) return;
      s.t += Math.min(dt, 0.1);
      if (s.t >= end) { s.t = end; s.playing = false; pose(); emit(); return; }
      pose();
    },
    caption: () => (s.active ? captionAt(keys, s.t) : ''),
  };
}
