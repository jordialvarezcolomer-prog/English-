// DEMO "Farmer Dave" — prueba de método con tema agrícola (guion de ficción cómica, NO hechos reales).
// Personajes 2D (character2d.mjs) como billboards dentro de un escenario 3D (three.js) + cámara con curvas de la referencia.
import * as THREE from 'three';
import { buildWorld } from './farm_scene.mjs';
import { ease, track, drift, CURVES, cubicBezier } from '../03_MOTOR/motion.mjs';
import { DOF, shaft, dust, hblur } from './fx.mjs';

const FPS = 30, W = 576, H = 1024, TOTAL = Math.round(11.2 * FPS);
const webgl = document.createElement('canvas'); webgl.width = W; webgl.height = H;
const renderer = new THREE.WebGLRenderer({ canvas: webgl, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace;
const world = buildWorld(); const cam = new THREE.PerspectiveCamera(40, W / H, .1, 400);
const dave = world.char2D({ outfit: '#2d6fb5', outfit2: null, hair: 'side', hairColor: '#4a2d1a', hat: 'cap', hatColor: '#2f7d32' });
const mabel = world.char2D({ outfit: '#c9486b', outfit2: '#f4e3ea', hair: 'bun', hairColor: '#8a8f94', hat: 'straw' });
dave.grp.position.set(0.2, 0, 6.4); mabel.grp.position.set(-.9, 0, 2.3);
// luz volumétrica: haces del sol (dirección real de la luz del mundo) + polvo flotando (dentro de la escena => el DoF también los desenfoca)
const sunDir = world.sun.position.clone().normalize();
[[-3, 0, 1], [3, 0, -3], [-9, 0, -6], [8, 0, 5]].forEach(([x, y, z], i) => { const to = new THREE.Vector3(x, 0, z), from = to.clone().addScaledVector(sunDir, 26); shaft(world.scene, from, to, { r0: .6, r1: 2.2 + i * .3, intensity: .6 }); });
const motes = [dust(world.scene, new THREE.Vector3(0, 2.2, 3.5), new THREE.Vector3(14, 5, 14), 260, { opacity: .6, sizePx: .1 }), dust(world.scene, new THREE.Vector3(2, 1.8, 0), new THREE.Vector3(12, 4, 8), 140, { opacity: .5, sizePx: .16 })];
const out = document.createElement('canvas'); out.width = W; out.height = H; document.body.appendChild(out); const g2 = out.getContext('2d');
const noise = document.createElement('canvas'); noise.width = noise.height = 256; { const n = noise.getContext('2d'), im = n.createImageData(256, 256); let s = 99; for (let i = 0; i < im.data.length; i += 4) { s = (s * 1664525 + 1013904223) >>> 0; const v = s >>> 24; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } n.putImageData(im, 0, 0); }

// ---------- PLANOS (cámara con curvas medidas de la referencia + deriva basal) ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const SHOTS = [
  { t0: 0.0, t1: 2.8, curve: 'ref_soft',   from: { p: V(-16, 8.5, 24), l: V(0, 2.5, 1), fov: 44 }, to: { p: V(-8.5, 4.0, 17), l: V(1.4, 2.0, 3.2), fov: 38 } },
  { t0: 2.8, t1: 5.2, curve: 'ref_medium', from: { p: V(-1.6, 2.7, 17.0), l: V(.5, 2.1, 6.4), fov: 34 }, to: { p: V(-.4, 2.4, 14.6), l: V(.4, 2.2, 6.4), fov: 31 } },
  { t0: 5.2, t1: 7.76, curve: 'ref_medium', from: { p: V(-7.5, 2.4, 11.5), l: V(1.2, 1.9, 2.6), fov: 38 }, to: { p: V(-4.6, 2.1, 10.2), l: V(2.6, 1.9, 3.2), fov: 35 } },
  { t0: 7.76, t1: 11.2, curve: 'ref_soft',  from: { p: V(2.0, .9, 17.5), l: V(1.8, 2.4, 5.4), fov: 46 }, to: { p: V(2.6, 1.2, 15.2), l: V(1.9, 2.5, 5.4), fov: 42 } },
];
// Transición 2→3 = CORTE DURO + desenfoque horizontal (MEDIDO en la referencia A 9.57 s: perfil blur_cut_sym, L a 288 px de ancho = 3,6,8 | corte | 5,3; data/blur_calibration.json). A 576 px: ×2.
const BLUR_CUT = { '-3': 3, '-2': 6, '-1': 8, '0': 5, '1': 3 };
function camState(t, sub = 0) {
  let i = SHOTS.findIndex(s => t < s.t1); if (i < 0) i = SHOTS.length - 1; const s = SHOTS[i];
  const u = Math.min(1, Math.max(0, (t - s.t0) / (s.t1 - s.t0))), k = ease(s.curve)(u);
  const p = s.from.p.clone().lerp(s.to.p, k), l = s.from.l.clone().lerp(s.to.l, k), fov = s.from.fov + (s.to.fov - s.from.fov) * k;
  const d = drift(t, i + 1, .035); p.x += d.x * 2; p.y += d.y * 1.2; const fovD = fov * (1 - d.zoom * .6);
  return { p, l, fov: fovD, shot: i, whip: false };
}

// ---------- ANIMACIÓN DE PERSONAJES (expresión = cambio duro; pose = pista de velocidad continua) ----------
const kick = (t, t0, A = 1, f = 3, dec = 5) => t < t0 ? 0 : A * Math.exp(-dec * (t - t0)) * Math.sin(2 * Math.PI * f * (t - t0));
const exprAt = (list, t) => { let e = list[0][1]; for (const [ts, x] of list) if (t >= ts) e = x; return e; };
const blink = t => (t * 1.0 % 3.1) < .08;
const DAVE_EXPR = [[0, 'flat'], [1.55, 'angry'], [4.3, 'shock'], [4.95, 'worry'], [8.0, 'joy'], [10.0, 'wink']];
const MAB_EXPR = [[0, 'neutral'], [5.2, 'worry'], [6.9, 'grin'], [7.9, 'joy']];
const daveArmR = track([{ t: 0, v: .15 }, { t: 1.5, v: .2 }, { t: 2.0, v: .95 }, { t: 3.4, v: .88 }, { t: 4.3, v: 1.0 }, { t: 5.0, v: .5 }, { t: 8.0, v: .5 }, { t: 8.6, v: 1.05 }, { t: 11.2, v: 1.0 }]);
const daveArmL = track([{ t: 0, v: .15 }, { t: 4.2, v: .15 }, { t: 4.55, v: 1.0 }, { t: 5.2, v: .55 }, { t: 8.0, v: .5 }, { t: 8.6, v: 1.05 }, { t: 11.2, v: 1.0 }]);
const mabLean = track([{ t: 5.1, v: 0 }, { t: 5.5, v: .38 }, { t: 7.4, v: .36 }, { t: 7.9, v: 0 }, { t: 11.2, v: 0 }]);
const tractorDist = t => 3.4 * ease('ref_camera')(Math.min(1, Math.max(0, (t - 5.4) / 2.5))) + Math.max(0, t - 7.9) * .25;
function animate(t) {
  motes.forEach(m => m.userData.update(t));
  const hop = t > 8.0 ? Math.abs(Math.sin(2 * Math.PI * 1.7 * (t - 8.0))) * 26 : 0;
  dave.draw({ expr: blink(t) && exprAt(DAVE_EXPR, t) === 'flat' ? 'blink' : exprAt(DAVE_EXPR, t), pose: { armR: daveArmR(t), armL: daveArmL(t), bendR: .25, bendL: .25, bob: Math.sin(t * 6.2) * 2.5 + hop, legs: .16, head: 1 + kick(t, 4.3, .09, 2.2, 4), tilt: kick(t, 1.55, .05, 2.6, 5), squash: 1 + kick(t, 4.3, .04, 2.2, 5) } });
  // puesta en escena: Dave se aparta del plano de Mabel durante el whip (el corte lo oculta)
  if (t < 5.2) dave.grp.position.set(.5, 0, 6.4); else if (t < 7.76) dave.grp.position.set(7.2, 0, 4.6); else dave.grp.position.set(.9, 0, 6.8);
  const push = t > 5.4 && t < 7.9, lean = mabLean(t);
  mabel.draw({ expr: exprAt(MAB_EXPR, t), pose: { lean, bob: push ? Math.sin(2 * Math.PI * 2.4 * t) * 9 : hop, armL: push ? .5 : (t > 8.0 ? 1.05 : .12), armR: push ? .5 : (t > 8.0 ? 1.05 : .12), bendL: push ? .4 : .1, bendR: push ? .4 : .1, legs: push ? .3 : .17, head: 1 + kick(t, 6.9, .07, 2.4, 5), tilt: push ? Math.sin(2 * Math.PI * 2.4 * t) * .04 : 0 } });
  // tractor rueda sobre su rumbo (+x local = adelante)
  const s = tractorDist(t), h = world.tractor.rotation.y; world.tractor.position.set(2.4 + Math.cos(h) * s, 0, 3.4 - Math.sin(h) * s);
  for (const w of world.wheels) w.g.rotation.z = -s / w.r;
  mabel.grp.position.set(-.9 + Math.cos(h) * s, 0, 2.3 - Math.sin(h) * s);
  world.puffs.forEach((p, i) => { const age = t - (7.8 + i * .17); if (age < 0 || age > 1.6) { p.material.opacity = 0; return; } const o = world.tractor.localToWorld(V(2.1, 3.6, .4)); p.position.set(o.x - age * .4, o.y + age * 1.6, o.z); p.scale.setScalar(.6 + age * 1.5); p.material.opacity = .55 * (1 - age / 1.6); });
}
const SUBS = [[0.0, 1.44, 'FARMER DAVE\'S TRACTOR', null], [1.44, 2.8, 'WOULDN\'T START.', 'START.'], [2.8, 3.84, 'HARVEST WAS DUE', null], [3.84, 5.2, 'BY SUNRISE.', 'SUNRISE.'], [5.2, 6.4, 'SO NEIGHBOUR MABEL', null], [6.4, 7.76, 'GAVE IT A SHOVE.', 'SHOVE.'], [7.76, 9.12, 'ENGINE ROARED.', 'ROARED.'], [9.12, 11.1, 'HARVEST SAVED.', 'SAVED.']];  // tiempos = marcas de palabra de la voz (05_AUDIO/voice_farm.words.json)
function drawSubs(t) {
  const s = SUBS.find(x => t >= x[0] && t < x[1]); if (!s) return; g2.save(); g2.textBaseline = 'middle'; g2.lineJoin = 'round';
  const words = s[2].split(' '); let size = 50, ws, tot, gap; do { g2.font = `900 ${size}px "Liberation Sans","DejaVu Sans",Arial,sans-serif`; gap = size * .28; ws = words.map(w => g2.measureText(w).width); tot = ws.reduce((a, b) => a + b, 0) + gap * (words.length - 1); size -= 2; } while (tot > W * .88 && size > 24);
  let x = (W - tot) / 2; const y = H * 0.646; for (let i = 0; i < words.length; i++) { g2.lineWidth = size * .26; g2.strokeStyle = '#000'; g2.strokeText(words[i], x, y); g2.fillStyle = s[3] && words[i] === s[3] ? '#ffd23f' : '#fff'; g2.fillText(words[i], x, y); x += ws[i] + gap; } g2.restore();
}
const layer = document.createElement('canvas'); layer.width = W; layer.height = H; const gl2 = layer.getContext('2d');
const DOF_K = [0, 140, 120, 90];                                      // apertura por plano (px·m); 0 = todo nítido
const dof = new DOF(renderer, W, H);
const chars = [dave, mabel], everything = world.scene.children.slice();
function renderOnce(t) {
  const c = camState(t); cam.position.copy(c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(c.l);
  for (const ch of chars) { ch.grp.rotation.y = Math.atan2(cam.position.x - ch.grp.position.x, cam.position.z - ch.grp.position.z); ch.mat.toneMapped = false; ch.mat.color.setHex(c.shot === 2 ? 0xf2f2ff : 0xfff3e2); }
  gl2.clearRect(0, 0, W, H); const k = c.whip ? 0 : DOF_K[c.shot];
  if (k > 0) {
    chars.forEach(x => x.grp.visible = false); renderer.setClearColor(0x000000, 1); renderer.render(world.scene, cam);
    const focusChar = c.shot === 2 ? mabel : dave, focus = cam.position.distanceTo(focusChar.grp.position);
    dof.apply(world.scene, cam, webgl, gl2, { focus, k, maxCoC: 22 });
    chars.forEach(x => x.grp.visible = true); everything.forEach(o => { o._v = o.visible; if (!chars.some(x => x.grp === o)) o.visible = false; });
    renderer.setClearColor(0x000000, 0); renderer.render(world.scene, cam); everything.forEach(o => o.visible = o._v); gl2.drawImage(webgl, 0, 0);
  } else { renderer.setClearColor(0x000000, 1); renderer.render(world.scene, cam); gl2.drawImage(webgl, 0, 0); }
  return c;
}
window.TOTAL = TOTAL; window.FPS = FPS;
window.renderFrame = f => {
  const t = f / FPS; animate(t); const probe = camState(t);
  const nSub = 1, shutter = 1.0 / FPS;
  g2.globalAlpha = 1; g2.clearRect(0, 0, W, H);
  for (let i = 0; i < nSub; i++) { let ts = nSub === 1 ? t : t + ((i + .5) / nSub - .5) * shutter; const cutT = SHOTS[2].t0; ts = t >= cutT - 1e-6 ? Math.max(ts, cutT + 1e-4) : Math.min(ts, cutT - 1e-4); /* el obturador no cruza el corte */ renderOnce(Math.max(0, ts)); g2.globalAlpha = 1 / (i + 1); g2.drawImage(layer, 0, 0); }
  g2.globalAlpha = 1;
  { const L = (BLUR_CUT[String(f - Math.round(SHOTS[2].t0 * FPS))] || 0) * (W / 288); if (L) { const tmp = document.createElement('canvas'); tmp.width = W; tmp.height = H; tmp.getContext('2d').drawImage(out, 0, 0); hblur(g2, tmp, L, W, H, 21); } }
  const vg = g2.createRadialGradient(W / 2, H / 2, H * .35, W / 2, H / 2, H * .75); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(10,5,20,.34)'); g2.fillStyle = vg; g2.fillRect(0, 0, W, H);
  g2.globalAlpha = .07; g2.globalCompositeOperation = 'overlay'; g2.drawImage(noise, (f * 37) % 200, (f * 91) % 200, 256, 256, 0, 0, W, H); g2.globalCompositeOperation = 'source-over'; g2.globalAlpha = 1;
  drawSubs(t); return out.toDataURL('image/png');
};
window.ready = true;
