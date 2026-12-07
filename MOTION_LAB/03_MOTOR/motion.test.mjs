import assert from 'node:assert/strict';
import { cubicBezier, ease, CURVES, spring, track, aeSegment, diagnose, drift } from './motion.mjs';
const near = (a, b, e = 1e-3, m = '') => assert.ok(Math.abs(a - b) < e, `${m} ${a} vs ${b}`);
// 1 bezier: extremos y monotonía de la curva de referencia
const f = ease('ref_camera'); near(f(0), 0); near(f(1), 1); let prev = -1; for (let i = 0; i <= 100; i++) { const y = f(i / 100); assert.ok(y >= prev - 1e-9); prev = y; }
near(cubicBezier(0.25, 0.1, 0.25, 1)(0.5), 0.8025, 2e-3, 'CSS ease@0.5');
// 2 reproducir la curva del usuario: pico ≈615 %/s en t≈0.83 s
const keys = [{ t: 0, v: 0 }, { t: 1 / 3, v: 33.333 }, { t: 2 / 3, v: 66.667 }, { t: 1, v: 100 }];
const segs = [0, 1, 2].map(i => aeSegment(keys[i], keys[i + 1], { outInfl: .825 }, { inInfl: .85 }));
const user = t => { const i = Math.min(2, Math.floor(t * 3 - 1e-9)); return segs[Math.max(0, i)](t); };
const du = diagnose(user); console.log('curva del usuario     ', du);
near(du.peakOverMean, 6.15, 0.15, 'pico/medio usuario'); assert.ok(du.interiorStops >= 2, 'debe parar en las claves intermedias');
// 3 solución A: dos claves con curva de referencia
const A = t => 100 * ease('ref_camera')(t); const dA = diagnose(A); console.log('2 claves, ref_camera  ', dA);
assert.ok(dA.peakOverMean < 2.0 && dA.interiorStops === 0);
// 4 solución B: 4 claves conservando las intermedias, velocidad continua (PCHIP)
const B = track(keys); const dB = diagnose(B); console.log('4 claves, velocidad C1', dB);
assert.ok(dB.interiorStops === 0, 'sin paradas interiores'); assert.ok(dB.peakOverMean < 2.0);
// 5 muelle: rebasa y asienta
const sp = spring({ freq: 3, zeta: .5 }); let mx = 0; for (let t = 0; t < 2; t += .01) mx = Math.max(mx, sp(t)); assert.ok(mx > 1.05 && mx < 1.3); near(sp(3), 1, 0.01);
// 6 deriva: nunca quieta pero pequeña (<~0.08/s)
let vmax = 0, vmin = 9; for (let t = 0; t < 60; t += 1 / 30) { const a = drift(t), b = drift(t + 1 / 30); const v = Math.hypot(b.x - a.x, b.y - a.y) * 30; vmax = Math.max(vmax, v); }
console.log('deriva: velocidad máxima %', (vmax).toFixed(3), 'pantalla/s'); assert.ok(vmax < 0.08);
console.log('OK · todas las pruebas pasan');
