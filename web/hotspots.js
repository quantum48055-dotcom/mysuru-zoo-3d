// Hotspots: one HTML marker per layout.json item with a "hotspot" block, plus an info card.
// Text comes from data/species.json ("card") or the hotspot block; the close-up view is the pose of the
// guided-tour stop with the same id. Plain functions, no classes.

const NEAR_LABEL_M = 320;      // labels show on markers nearer than this (always on hover or focus)

export function hotspotItems(layout, species, tour) {
  const byId = new Map(species.species.map((s) => [s.id, s]));
  const stops = new Map(tour.spline.filter((k) => k.stop).map((k) => [k.stop, k]));
  return [...layout.enclosures, ...layout.landmarks].filter((e) => e.hotspot).map((e) => {
    const animals = (e.species || []).map((id) => byId.get(id)).filter(Boolean);
    const stop = stops.get(e.id);
    return {
      id: e.id,
      anchor: e.hotspot.anchor,
      title: e.hotspot.title || animals.map((a) => a.name).join(' and '),
      text: e.hotspot.text || '',
      pos: e.pos,
      eye: e.hotspot.pano || null,
      animals: animals.map((a) => ({ name: a.name, ...a.card })),
      view: stop ? { position: stop.pos, target: stop.look, fov_deg: tour.tour_fov_deg } : null,
    };
  });
}

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text) n.textContent = text;
  return n;
}

function fillCard(card, item, actions) {
  const body = card.querySelector('.body');
  body.replaceChildren();
  card.querySelector('h2').textContent = item.title;
  if (item.text) body.append(el('p', '', item.text));
  for (const a of item.animals) {
    const sec = el('section');
    if (item.animals.length > 1) sec.append(el('h3', '', a.name));
    const meta = el('p', 'meta');
    meta.append(el('i', '', a.scientific), el('span', 'status', a.iucn));
    sec.append(meta, el('p', '', a.text), el('p', '', a.fact));
    body.append(sec);
  }
  const row = el('div', 'actions');
  for (const a of actions(item)) {
    const b = el('button', a.cls || '', a.label);
    b.type = 'button';
    b.addEventListener('click', () => a.run(b));
    row.append(b);
  }
  if (row.children.length) body.append(row);
}

// project(anchor) -> {x, y, visible, dist} in CSS pixels; onOpen(item) flies the camera there.
export function createHotspots({ items, layer, card, project, onOpen, onClose, actions = () => [] }) {
  const state = { open: null };
  const pins = items.map((item) => {
    const b = el('button', 'pin');
    b.type = 'button';
    b.dataset.id = item.id;
    b.setAttribute('aria-label', `Show ${item.title}`);
    b.append(el('span', 'dot'), el('span', 'name', item.title));
    b.addEventListener('click', () => open(item.id));
    layer.append(b);
    return { item, node: b, shown: '' };
  });
  function open(id) {
    const item = items.find((i) => i.id === id);
    if (!item) return;
    state.open = id;
    fillCard(card, item, actions);
    card.hidden = false;
    onOpen(item);
    card.querySelector('.close').focus({ preventScroll: true });
  }
  function close() {
    if (!state.open) return;
    const pin = pins.find((p) => p.item.id === state.open);
    state.open = null;
    card.hidden = true;
    if (onClose) onClose();
    pin.node.focus({ preventScroll: true });
  }
  card.querySelector('.close').addEventListener('click', close);
  function update() {   // every frame: move pins, touch the DOM only when something changed
    for (const p of pins) {
      const s = project(p.item.anchor);
      const next = s.visible ? `${s.x.toFixed(1)},${s.y.toFixed(1)},${s.dist < NEAR_LABEL_M}` : 'off';
      if (next === p.shown) continue;
      p.shown = next;
      p.node.hidden = !s.visible;
      if (!s.visible) continue;
      p.node.style.transform = `translate(${s.x.toFixed(1)}px, ${s.y.toFixed(1)}px)`;
      p.node.classList.toggle('near', s.dist < NEAR_LABEL_M);
    }
  }
  return { state, open, close, update, items };
}
