// Loading screen (real download progress, retry on failure) and the About panel. Plain functions, no classes.

const mb = (bytes) => (bytes / 1e6).toFixed(1);

// expected = GLB size from config.json, used when the server sends no Content-Length (compressed transfer).
export function createLoader(root, expected) {
  const bar = root.querySelector('progress'), note = root.querySelector('.note'), retry = root.querySelector('button');
  retry.addEventListener('click', () => location.reload());
  return {
    progress(e) {
      const total = e.lengthComputable && e.total ? e.total : expected;
      if (!total) return;
      const part = Math.min(e.loaded / total, 1);
      bar.value = part * 0.95;              // the last step is unpacking on the graphics card
      note.textContent = part < 1 ? `${mb(e.loaded)} of ${mb(total)} MB` : 'Planting trees…';
    },
    done() { bar.value = 1; root.classList.add('done'); },
    fail(err) {
      root.classList.add('failed');
      bar.hidden = true; retry.hidden = false;
      note.textContent = /webgl/i.test(err.message)
        ? 'This browser has 3D graphics (WebGL 2) turned off or missing. Try a current Chrome, Edge, Firefox or Safari.'
        : 'The zoo could not load. Check the connection and try again.';
    },
  };
}

// The credits line opens the panel; Escape, the close button or a click outside shuts it (native dialog).
export function bindAbout(button, dialog) {
  const open = () => (dialog.showModal ? dialog.showModal() : dialog.setAttribute('open', ''));
  const close = () => (dialog.close ? dialog.close() : dialog.removeAttribute('open'));
  button.addEventListener('click', open);
  dialog.querySelector('.close').addEventListener('click', close);
  dialog.addEventListener('click', (e) => { if (e.target === dialog) close(); });
}
