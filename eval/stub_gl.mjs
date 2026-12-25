// Stub WebGL2 context: enough for three.js r187 WebGLRenderer to initialise and "draw".
// Every unknown method is a no-op; shader and program queries report success.
export function installStubGL(window) {
  const proto = window.HTMLCanvasElement.prototype;
  proto.getContext = function (kind) {
    if (kind === '2d') return stub2d(this);
    if (kind !== 'webgl2') return null;
    this.__gl ||= makeGL(this);
    return this.__gl;
  };
  proto.toDataURL = () => 'data:image/png;base64,';
}

function stub2d(canvas) {
  return new Proxy({ canvas }, { get: (t, k) => {
    if (k in t) return t[k];
    if (k === 'measureText') return () => ({ width: 10 });
    if (k === 'getImageData' || k === 'createImageData') return (a, b, w, h) => ({ width: w || a, height: h || b, data: new Uint8ClampedArray(4 * (w || a) * (h || b)) });
    if (/Gradient$/.test(k)) return () => ({ addColorStop() {} });
    return () => {};
  }, set: (t, k, v) => { t[k] = v; return true; } });
}

export const shaders = new Map();   // every shader three.js would compile: source -> stage

function makeGL(canvas) {
  const ids = new Map();
  let next = 0x9000;
  const uniforms = new WeakMap();
  const over = {
    canvas, drawingBufferWidth: 1280, drawingBufferHeight: 720, drawingBufferColorSpace: 'srgb',
    getExtension: (n) => (/anisotropic|color_buffer|texture_float|parallel/.test(n) && !/parallel/.test(n) ? {} : null),
    getContextAttributes: () => ({ alpha: false, antialias: true, depth: true, stencil: false }),
    getParameter: (p) => (p === over.VERSION ? 'WebGL 2.0 (stub)' : p === over.SHADING_LANGUAGE_VERSION ? 'WebGL GLSL ES 3.00'
      : p === over.SCISSOR_BOX || p === over.VIEWPORT ? [0, 0, 1280, 720] : 4096),
    createShader: (type) => ({ type }), shaderSource: (sh, src) => shaders.set(src, sh.type === over.VERTEX_SHADER ? 'vert' : 'frag'),
    getShaderPrecisionFormat: () => ({ precision: 23, rangeMin: 127, rangeMax: 127 }),
    getShaderParameter: () => true, getShaderInfoLog: () => '', getProgramInfoLog: () => '',
    getProgramParameter: () => 0, getError: () => 0, isContextLost: () => false,
    getActiveUniform: () => ({ name: 'u', size: 1, type: 0x1406 }), getActiveAttrib: () => ({ name: 'a', size: 1, type: 0x1406 }),
    getUniformLocation: (p, n) => { let m = uniforms.get(p); if (!m) uniforms.set(p, (m = {})); return (m[n] ||= {}); },
    getAttribLocation: () => 0, checkFramebufferStatus: () => over.FRAMEBUFFER_COMPLETE, fenceSync: () => ({}), clientWaitSync: () => 0x911a,
  };
  for (const k of ['VERSION', 'SHADING_LANGUAGE_VERSION', 'SCISSOR_BOX', 'VIEWPORT', 'VERTEX_SHADER', 'FRAMEBUFFER_COMPLETE']) { over[k] = next; ids.set(k, next++); }
  return new Proxy(over, { get: (t, k) => {
    if (k in t) return t[k];
    if (typeof k !== 'string') return undefined;
    if (/^[A-Z0-9_]+$/.test(k)) { if (!ids.has(k)) ids.set(k, next++); return ids.get(k); }
    if (/^create/.test(k)) return () => ({});
    return () => {};
  } });
}
