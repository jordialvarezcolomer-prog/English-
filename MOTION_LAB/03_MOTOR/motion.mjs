// MOTION_LAB · motor de movimiento. Sin dependencias. Todas las curvas salen de la medición de la referencia
// (data/camera_moves.json, 65 movimientos de cámara) salvo las marcadas "PROPUESTA" (diseñadas, a calibrar).

/** Bézier cúbico CSS cubic-bezier(x1,y1,x2,y2): devuelve f(t)->valor (t y valor normalizados 0..1). */
export function cubicBezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const X = s => ((ax * s + bx) * s + cx) * s, Y = s => ((ay * s + by) * s + cy) * s;
  const dX = s => (3 * ax * s + 2 * bx) * s + cx;
  return t => {
    if (t <= 0) return 0; if (t >= 1) return 1;
    let s = t;
    for (let i = 0; i < 8; i++) { const e = X(s) - t, d = dX(s); if (Math.abs(e) < 1e-7) return Y(s); if (Math.abs(d) < 1e-6) break; s -= e / d; }
    let lo = 0, hi = 1; s = t;
    for (let i = 0; i < 40; i++) { const e = X(s); if (Math.abs(e - t) < 1e-7) break; e < t ? (lo = s) : (hi = s); s = (lo + hi) / 2; }
    return Y(s);
  };
}

/** CURVAS. Medidas = mediana de los movimientos de cámara de la referencia, por clase de velocidad. */
export const CURVES = {
  ref_camera:  [0.40, 0.17, 0.63, 0.89],   // MEDIDA: mediana global (65 movimientos). Forma casi idéntica en suaves/medios/rápidos.
  ref_soft:    [0.42, 0.21, 0.64, 0.85],   // MEDIDA: tercio más lento (pico ≈0.14 pantalla/s, dur ≈1.7 s)
  ref_medium:  [0.30, 0.14, 0.62, 0.89],   // MEDIDA: tercio medio (pico ≈0.28/s, dur ≈1.4 s)
  ref_fast:    [0.40, 0.16, 0.63, 0.92],   // MEDIDA: tercio más rápido (pico ≈0.59/s, dur ≈1.1 s)
  settle:      [0.16, 0.84, 0.30, 1.00],   // PROPUESTA: salida rápida y frenada larga (aterrizajes de personaje)
  anticipate:  [0.36, 0, 0.66, -0.56],     // PROPUESTA: retroceso previo antes de lanzar (anticipación)
  whip:        [0.55, 0.00, 1.00, 1.00],   // PROPUESTA: whip-pan, acelera hasta el corte (velocidad máxima EN el corte). La salida usa el espejo: 1 - whip(1 - u)
};
export const ease = name => cubicBezier(...CURVES[name]);

/** Muelle amortiguado (overshoot natural para pop-ins, sombreros, brazos). zeta<1 rebota. Devuelve f(t_seg)->0..~1.1 */
export function spring({ freq = 3.2, zeta = 0.55 } = {}) {
  const w = 2 * Math.PI * freq, wd = w * Math.sqrt(1 - zeta * zeta);
  return t => t <= 0 ? 0 : 1 - Math.exp(-zeta * w * t) * (Math.cos(wd * t) + (zeta * w / wd) * Math.sin(wd * t));
}

/** Deriva basal: la cámara de la referencia NUNCA está quieta (mediana 0.035–0.044 pantalla/s; p90 ≈ 0.08).
 *  Suma de senos incommensurables => sin repeticiones perceptibles. Devuelve {x,y,zoom} en fracción de pantalla. */
export function drift(t, seed = 1, amp = 0.04) {
  const p = k => seed * 1.7 + k * 2.3;
  const s = (f, k) => Math.sin(2 * Math.PI * f * t + p(k));
  return { x: amp * 0.5 * (s(0.071, 1) + 0.5 * s(0.133, 2)), y: amp * 0.4 * (s(0.057, 3) + 0.5 * s(0.109, 4)), zoom: amp * 0.25 * s(0.047, 5) };
}

/** Pista de claves con VELOCIDAD CONTINUA (C1). Hermite monótono (Fritsch-Carlson / PCHIP):
 *  nunca se detiene en una clave intermedia ni sobrepasa el valor, a diferencia de 'velocidad 0' en cada clave.
 *  keys: [{t,v,hold?}] ; hold:true fuerza velocidad 0 (reposo real) en esa clave. Extremos: velocidad 0 por defecto (arranque/frenada suaves). */
export function track(keys, { endEase = true } = {}) {
  const n = keys.length, h = [], d = [];
  for (let i = 0; i < n - 1; i++) { h.push(keys[i + 1].t - keys[i].t); d.push((keys[i + 1].v - keys[i].v) / h[i]); }
  const m = new Array(n).fill(0);
  for (let i = 1; i < n - 1; i++) {
    if (keys[i].hold || d[i - 1] * d[i] <= 0) { m[i] = 0; continue; }
    const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1];
    m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]);
  }
  if (!endEase) { m[0] = d[0]; m[n - 1] = d[n - 2]; }
  return t => {
    if (t <= keys[0].t) return keys[0].v; if (t >= keys[n - 1].t) return keys[n - 1].v;
    let i = 0; while (t > keys[i + 1].t) i++;
    const s = (t - keys[i].t) / h[i], s2 = s * s, s3 = s2 * s;
    return (2 * s3 - 3 * s2 + 1) * keys[i].v + (s3 - 2 * s2 + s) * h[i] * m[i] + (-2 * s3 + 3 * s2) * keys[i + 1].v + (s3 - s2) * h[i] * m[i + 1];
  };
}

/** Segmento Bézier estilo After Effects: velocidad (unid/s) e influencia (0..1) a cada lado. Para REPRODUCIR curvas del usuario. */
export function aeSegment(k0, k1, { outInfl, outSpeed = 0 }, { inInfl, inSpeed = 0 }, N = 4000) {
  const T = k1.t - k0.t, X = [k0.t, k0.t + T * outInfl, k1.t - T * inInfl, k1.t];
  const Y = [k0.v, k0.v + outSpeed * outInfl * T, k1.v - inSpeed * inInfl * T, k1.v];
  const xs = new Float64Array(N + 1), ys = new Float64Array(N + 1);
  for (let i = 0; i <= N; i++) { const s = i / N, a = (1 - s) ** 3, b = 3 * (1 - s) ** 2 * s, c = 3 * (1 - s) * s * s, d = s ** 3; xs[i] = a * X[0] + b * X[1] + c * X[2] + d * X[3]; ys[i] = a * Y[0] + b * Y[1] + c * Y[2] + d * Y[3]; }
  return t => { let lo = 0, hi = N; while (hi - lo > 1) { const m = (lo + hi) >> 1; xs[m] <= t ? (lo = m) : (hi = m); } const f = (t - xs[lo]) / (xs[hi] - xs[lo] || 1); return ys[lo] + f * (ys[hi] - ys[lo]); };
}

/** Diagnóstico de fluidez de una función f(t) en [0,T]: pico/medio de velocidad, nº de paradas, % del tiempo casi parado, saltos de aceleración. */
export function diagnose(f, T = 1, fps = 30, N = 2000) {
  const dt = T / N, v = []; for (let i = 0; i < N; i++) v.push(Math.abs(f((i + 1) * dt) - f(i * dt)) / dt);
  const total = Math.abs(f(T) - f(0)), mean = total / T, peak = Math.max(...v);
  let stops = 0, inStop = false; const thr = 0.12 * peak;
  for (let i = Math.floor(N * 0.03); i < N - Math.floor(N * 0.03); i++) { const low = v[i] < thr; if (low && !inStop) stops++; inStop = low; }
  const still = v.filter(x => x < 0.15 * peak).length / N;
  let jerkSpikes = 0; for (let i = 2; i < N; i++) if (Math.abs(v[i] - 2 * v[i - 1] + v[i - 2]) > 0.2 * peak) jerkSpikes++;
  const perFrame = []; for (let k = 0; k < T * fps; k++) perFrame.push(Math.abs(f((k + 1) / fps) - f(k / fps)) / (total || 1));
  return { peakOverMean: peak / mean, interiorStops: stops, stillFraction: still, jerkSpikes, maxFrameStep: Math.max(...perFrame) };
}
