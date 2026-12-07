// Escenarios 3D de la biblioteca (estilo de las referencias: texturas con relieve/suciedad/grano, luz cálida, ≥10 objetos legibles).
// Cada builder devuelve { scene, cam:{p,l,fov}, update(t) }. Los personajes 2D se añaden con sprite().
import * as THREE from 'three';
import { drawCharacter, SIZE } from '../03_MOTOR/character2d.mjs';
import { shaft, dust } from './fx.mjs';

const rnd = (() => { let s = 99173; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; })();
const tex = (w, h, draw, rep) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); } return t; };
const speckle = (g, w, h, n, cols, size = 2, a = .3) => { for (let i = 0; i < n; i++) { g.fillStyle = cols[(rnd() * cols.length) | 0]; g.globalAlpha = .1 + rnd() * a; g.fillRect(rnd() * w, rnd() * h, size * (1 + rnd() * 2), size * (1 + rnd() * 2)); } g.globalAlpha = 1; };
const scratches = (g, w, h, n, col = 'rgba(0,0,0,.25)') => { g.strokeStyle = col; g.lineWidth = 1; for (let i = 0; i < n; i++) { const x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - .5) * 90, y + (rnd() - .5) * 30); g.stroke(); } };
const M = (map, color = 0xffffff, rough = .9, extra = {}) => new THREE.MeshStandardMaterial({ map, color, roughness: rough, metalness: 0, ...extra });
const C = (color, rough = .7, metal = 0, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra });
const box = (w, h, d, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };
const label = (text, w, h, bg, fg, font = 'bold 120px Liberation Sans, Arial') => tex(w, h, (g) => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = fg; g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, w / 2, h / 2); speckle(g, w, h, 600, ['#000', '#fff'], 2, .12); });
const wallTex = (a, b) => tex(512, 512, (g, w, h) => { g.fillStyle = a; g.fillRect(0, 0, w, h); speckle(g, w, h, 6000, [b, '#fff', '#000'], 3, .16); scratches(g, w, h, 40, 'rgba(0,0,0,.12)'); }, [3, 2]);
const base = (bg, fog, near = 14, far = 60) => { const scene = new THREE.Scene(); scene.background = new THREE.Color(bg); scene.fog = new THREE.Fog(fog, near, far); return scene; };
const sunLight = (scene, col, I, pos, sh = 14) => { const l = new THREE.DirectionalLight(col, I); l.position.set(...pos); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); const c = l.shadow.camera; c.left = -sh; c.right = sh; c.top = sh; c.bottom = -sh; c.far = 80; l.shadow.bias = -.0004; l.shadow.normalBias = .04; scene.add(l); return l; };

/** Personaje 2D como billboard (mismo método que la granja). */
export function sprite(scene, opts, pos = [0, 0, 0], W3 = 2.9 * SIZE.W / 512) {
  const cv = document.createElement('canvas'); cv.width = SIZE.W; cv.height = SIZE.H; const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const mat = new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: .02, fog: false }); const H3 = W3 * SIZE.H / SIZE.W;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(W3, H3), mat); m.position.y = H3 * SIZE.GY / SIZE.H - H3 / 2; const grp = new THREE.Group(); grp.add(m);
  const sh = new THREE.Mesh(new THREE.CircleGeometry(1, 24), new THREE.MeshBasicMaterial({ color: 0x120a06, transparent: true, opacity: .38, depthWrite: false })); sh.rotation.x = -Math.PI / 2; sh.scale.set(1.2, .55, 1); sh.position.y = .02; grp.add(sh);
  grp.position.set(...pos); scene.add(grp);
  return { grp, mat, draw: o => { drawCharacter(cv.getContext('2d'), o); t.needsUpdate = true; } };
}

/** Multitud instanciada: cabezas 2D (círculos con contorno) + torsos de colores, con rebote desfasado. n puede ser miles con un solo draw-call. */
export function crowd(scene, { rows = 9, perRow = 42, x0 = -34, z0 = -26, dx = 1.6, dz = 1.55, rise = .95, facing = new THREE.Vector3(0, 0, 1), palette = ['#d83a34', '#f2f2f2', '#2b5fb5', '#f2c230', '#2e9b4a'], skin = ['#f8f3e7', '#f2c1b6', '#d9a98a', '#a8714f'] } = {}) {
  const n = rows * perRow, head = new THREE.InstancedMesh(new THREE.CircleGeometry(.5, 20), new THREE.MeshBasicMaterial({ fog: true }), n), ring = new THREE.InstancedMesh(new THREE.CircleGeometry(.58, 20), new THREE.MeshBasicMaterial({ color: 0x16080d, fog: true }), n), body = new THREE.InstancedMesh(new THREE.CircleGeometry(.62, 16), new THREE.MeshBasicMaterial({ fog: true }), n);
  const d = new THREE.Object3D(), col = new THREE.Color(), base = []; let i = 0;
  for (let r = 0; r < rows; r++) for (let k = 0; k < perRow; k++, i++) { const x = x0 + k * dx + (r % 2) * dx * .5 + (rnd() - .5) * .3, y = r * rise + .6, z = z0 - r * dz; base.push([x, y, z, rnd() * 6.28, .5 + rnd() * 1.4]);
    head.setColorAt(i, col.set(skin[(rnd() * skin.length) | 0])); body.setColorAt(i, col.set(palette[(rnd() * palette.length) | 0])); }
  for (const m of [ring, body, head]) { m.frustumCulled = false; scene.add(m); }
  const update = (t, excite = 0) => { for (let i = 0; i < n; i++) { const [x, y, z, ph, sp] = base[i]; const bob = Math.abs(Math.sin(t * (2 + sp * 2.2) + ph)) * (.06 + .5 * excite);
    d.position.set(x, y - .8 + bob * .5, z + .01); d.scale.set(1, 1, 1); d.updateMatrix(); body.setMatrixAt(i, d.matrix);
    d.position.set(x, y + bob, z + .02); d.updateMatrix(); ring.setMatrixAt(i, d.matrix); d.position.z += .005; d.scale.set(.93, .93, 1); d.updateMatrix(); head.setMatrixAt(i, d.matrix); } for (const m of [ring, body, head]) m.instanceMatrix.needsUpdate = true; if (head.instanceColor) { head.instanceColor.needsUpdate = true; body.instanceColor.needsUpdate = true; } };
  update(0); return { update, count: n };
}

// ------------------------------------------------------------------ ESTADIO (a ras de campo)
export function stadium() {
  const scene = base(0x7fb1de, 0xa9c8e6, 30, 140); scene.add(new THREE.HemisphereLight(0xcfe3ff, 0x4a6a35, 1.6)); sunLight(scene, 0xfff1cf, 2.6, [-14, 26, 18], 26);
  const grass = tex(1024, 1024, (g, w, h) => { for (let i = 0; i < 12; i++) { g.fillStyle = i % 2 ? '#3f8a35' : '#4a9a3c'; g.fillRect(0, i * h / 12, w, h / 12); } speckle(g, w, h, 20000, ['#2f6f2a', '#6bbf55', '#27561f'], 2, .22); g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 8; g.strokeRect(40, 40, w - 80, h - 80); g.beginPath(); g.moveTo(40, h / 2); g.lineTo(w - 40, h / 2); g.stroke(); g.beginPath(); g.arc(w / 2, h / 2, 110, 0, 7); g.stroke(); g.strokeRect(w / 2 - 190, 40, 380, 150); }, null);
  const pitch = new THREE.Mesh(new THREE.PlaneGeometry(60, 90), M(grass)); pitch.rotation.x = -Math.PI / 2; pitch.receiveShadow = true; scene.add(pitch);
  const upd = [];
  // gradas en U: escalones + multitud instanciada delante de cada escalón
  const stepMat = C(0x6f7885, .95);
  for (const [rot, x, z, len] of [[0, 0, -16, 1], [Math.PI / 2, -34, 6, .9], [-Math.PI / 2, 34, 6, .9]]) { const g = new THREE.Group(); const rows = 10, dz = 1.2, rise = .95, per = Math.round(46 * len), dx = 1.6;
    for (let r = 0; r < rows; r++) g.add(box(per * dx + 4, r * rise + .1, dz, stepMat, 0, (r * rise + .1) / 2, -r * dz));
    g.add(box(per * dx + 4, rows * rise + 4, .6, C(0x59616d, 1), 0, (rows * rise + 4) / 2, -rows * dz - .4));
    const cr = crowd(g, { rows, perRow: per, x0: -per * dx / 2, z0: .65, rise, dz, dx }); upd.push(cr.update); g.position.set(x, 0, z); g.rotation.y = rot; scene.add(g); }
  // vallas LED con texto
  ['GOAL!', 'DERBY', 'FINAL', 'GOAL!'].forEach((s, i) => { const b = new THREE.Mesh(new THREE.PlaneGeometry(10, 1.3), new THREE.MeshBasicMaterial({ map: label(s, 512, 66, ['#c4252b', '#1d4fa0', '#e8b923', '#1f8f46'][i], '#fff', 'bold 52px Liberation Sans, Arial') })); b.position.set(-15 + i * 10.2, .65, -15.2); scene.add(b); });
  // focos con haces
  for (const x of [-26, 26]) { const pole = box(.5, 22, .5, C(0x555d66, .5, .6), x, 11, -22); scene.add(pole); const lamp = box(4, 2, .6, C(0xffffe0, .2, 0, { emissive: 0xfff2c0, emissiveIntensity: 2.2 }), x, 22, -21.5); scene.add(lamp); shaft(scene, new THREE.Vector3(x, 22, -21), new THREE.Vector3(x * .15, 0, 4), { r0: .8, r1: 9, intensity: .45 }); }
  // porterías
  for (const z of [-40, 40]) { const goal = new THREE.Group(); for (const x of [-3.6, 3.6]) goal.add(box(.2, 2.4, .2, C(0xf2f2f2, .5), x, 1.2, 0)); goal.add(box(7.4, .2, .2, C(0xf2f2f2, .5), 0, 2.4, 0)); goal.position.z = z; scene.add(goal); }
  const ball = new THREE.Mesh(new THREE.SphereGeometry(.34, 20, 16), M(tex(128, 64, g => { g.fillStyle = '#f4f4f4'; g.fillRect(0, 0, 128, 64); g.fillStyle = '#222'; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(14 + i * 14, 14 + (i % 3) * 18, 7, 0, 7); g.fill(); } }), 0xffffff, .5)); ball.position.set(1.6, .34, 3.2); ball.castShadow = true; scene.add(ball);
  const d = dust(scene, new THREE.Vector3(0, 3, 3), new THREE.Vector3(18, 6, 14), 200); upd.push(t => d.userData.update(t));
  return { scene, cam: { p: [0, 2.0, 14], l: [0, 4.2, -16], fov: 42 }, char: [-.5, 0, 3.0], update: t => upd.forEach(f => f(t)) };
}

// ------------------------------------------------------------------ VESTUARIO
export function lockerRoom() {
  const scene = base(0x2a2a30, 0x2a2a30, 10, 40); scene.add(new THREE.HemisphereLight(0xfff3d9, 0x6a5a46, 1.1)); sunLight(scene, 0xfff0d0, 1.6, [4, 9, 6], 10);
  const tile = tex(512, 512, (g, w, h) => { g.fillStyle = '#e4d3ae'; g.fillRect(0, 0, w, h); g.strokeStyle = '#8f7e5a'; g.lineWidth = 3; for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, h); g.moveTo(0, i * 64); g.lineTo(w, i * 64); g.stroke(); } speckle(g, w, h, 5000, ['#a89368', '#fff6dc', '#7d6c48'], 3, .18); }, [8, 8]);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), M(tile)); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  scene.add(box(24, 7, .4, M(wallTex('#8a6a3c', '#3a2a14')), 0, 3.5, -4.6)); scene.add(box(.4, 7, 24, M(wallTex('#8a6a3c', '#3a2a14')), -8, 3.5, 4)); scene.add(box(24, .3, 24, C(0x6a5a46, 1), 0, 7, 4));
  const wood = tex(256, 512, (g, w, h) => { g.fillStyle = '#9b6a3a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 140; i++) { g.strokeStyle = `rgba(60,34,12,${.08 + rnd() * .18})`; g.lineWidth = 1 + rnd() * 2; g.beginPath(); const x = rnd() * w; g.moveTo(x, 0); g.bezierCurveTo(x + 8, h * .3, x - 8, h * .7, x + 3, h); g.stroke(); } speckle(g, w, h, 1800, ['#4a2d12', '#c89868'], 3, .18); g.strokeStyle = '#2a1608'; g.lineWidth = 6; g.strokeRect(10, 10, w - 20, h - 20); g.fillStyle = '#d7d9dc'; g.fillRect(w * .42, h * .5, w * .16, h * .04); });
  const kit = ['#d83a34', '#f2f2f2', '#2b5fb5', '#f2c230', '#2e9b4a'];
  for (let i = 0; i < 10; i++) { const x = -7.2 + i * 1.5; const l = box(1.4, 5.2, 1.3, M(wood), x, 2.6, -3.8); scene.add(l); const open = i % 2 === 0; if (open) { const jersey = new THREE.Mesh(new THREE.PlaneGeometry(.9, 1.1), new THREE.MeshBasicMaterial({ map: label(String(i + 1), 128, 160, kit[i % 5], i % 5 === 1 ? '#222' : '#fff', 'bold 100px Liberation Sans, Arial'), fog: true })); jersey.position.set(x, 3.2, -3.14); scene.add(jersey); } }
  scene.add(box(14, .22, 1.4, M(wood), 0, 1.0, -1.6)); for (const x of [-6, -2, 2, 6]) scene.add(box(.2, 1, 1.2, C(0x4a4f57, .5, .6), x, .5, -1.6));
  for (let i = 0; i < 5; i++) scene.add(box(.7, .6, .9, C(['#2b5fb5', '#d83a34', '#222', '#f2c230', '#2e9b4a'][i], .8), -5 + i * 2.6, .3, -.6 + (i % 2) * 1.8)); // bolsas
  for (let i = 0; i < 3; i++) { const lamp = box(3, .15, .6, C(0xffffff, .2, 0, { emissive: 0xfff6d6, emissiveIntensity: 2 }), -4 + i * 4, 6.7, -1); scene.add(lamp); shaft(scene, new THREE.Vector3(-4 + i * 4, 6.7, -1), new THREE.Vector3(-4 + i * 4, 0, 1.2), { r0: .5, r1: 2.6, intensity: .25 }); }
  const d = dust(scene, new THREE.Vector3(0, 3, 0), new THREE.Vector3(14, 6, 8), 160);
  return { scene, cam: { p: [0, 2.4, 10.5], l: [0, 2.4, -2], fov: 42 }, char: [0, 0, 2.0], update: t => d.userData.update(t) };
}

// ------------------------------------------------------------------ CELDA (día / noche)
export function cell(night = false) {
  const scene = base(night ? 0x0c1230 : 0x24202a, night ? 0x0c1230 : 0x24202a, 8, 36); scene.add(new THREE.HemisphereLight(night ? 0x5f78c8 : 0xf4ead8, night ? 0x1a1630 : 0x5a4a50, night ? .9 : 1.4));
  const key = sunLight(scene, night ? 0x9fb4ff : 0xfff0c4, night ? 2.2 : 3.2, [-5, 8, 3], 8);
  const wall = M(wallTex(night ? '#3a456d' : '#e8e2d6', night ? '#101830' : '#8a8274'), 0xffffff, .95);
  const fl = tex(512, 512, (g, w, h) => { g.fillStyle = night ? '#4a2430' : '#6e2a34'; g.fillRect(0, 0, w, h); speckle(g, w, h, 9000, ['#2a0c14', '#9a4a58', '#000'], 3, .2); scratches(g, w, h, 90, 'rgba(255,255,255,.14)'); }, [4, 4]);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(8, 8), M(fl)); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  scene.add(box(8, 5, .3, wall, 0, 2.5, -3)); scene.add(box(.3, 5, 8, wall, -4, 2.5, 1)); scene.add(box(.3, 5, 8, wall, 4, 2.5, 1)); scene.add(box(8, .3, 8, C(0x38343e, 1), 0, 5, 1));
  // ventana con barrotes y haz
  const win = box(1.6, 1.2, .35, C(night ? 0x6c88e8 : 0xfff6d8, .3, 0, { emissive: night ? 0x3a54b8 : 0xffe8a8, emissiveIntensity: 2 }), 1.6, 3.9, -2.85); scene.add(win); for (let i = -2; i <= 2; i++) scene.add(box(.1, 1.3, .1, C(0x15161a, .4, .8), 1.6 + i * .3, 3.9, -2.65));
  shaft(scene, new THREE.Vector3(1.6, 3.9, -2.6), new THREE.Vector3(-.4, 0, 1.6), { r0: .5, r1: 2.0, color: night ? 0x9fb4ff : 0xfff0c8, intensity: night ? .55 : .7 });
  // litera metálica de 2 pisos
  const metal = C(0x7f8791, .45, .8); for (const [x, z] of [[-3.5, -2.2], [-1.9, -2.2], [-3.5, -.2], [-1.9, -.2]]) scene.add(box(.12, 3.1, .12, metal, x, 1.55, z)); for (const y of [.8, 2.3]) { scene.add(box(1.8, .12, 2.2, metal, -2.7, y, -1.2)); scene.add(box(1.7, .22, 2.1, C(night ? 0x3a456d : 0x6a7f9a, 1), -2.7, y + .17, -1.2)); }
  scene.add(box(.5, .2, .8, C(0xe6e2d8, .95), -3.2, 2.55, -2)); // almohada
  scene.add(box(.7, 1.6, .7, C(0xc9ccd2, .35, .7), 3.2, .8, -2.2)); // retrete
  const grid = tex(256, 256, g => { g.fillStyle = '#24272d'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#6a6f78'; g.lineWidth = 6; for (let i = 0; i < 8; i++) { g.beginPath(); g.moveTo(i * 32 + 16, 0); g.lineTo(i * 32 + 16, 256); g.stroke(); } }); // reja de la puerta
  scene.add(box(2.4, 3.8, .12, M(grid), 2.2, 1.9, 4.6));
  if (night) { const crack = new THREE.Mesh(new THREE.PlaneGeometry(2.6, .35), new THREE.MeshBasicMaterial({ color: 0xff9a2e })); crack.rotation.x = -Math.PI / 2; crack.position.set(.2, .03, .6); crack.rotation.z = .3; scene.add(crack); shaft(scene, new THREE.Vector3(.2, .05, .6), new THREE.Vector3(.2, 3.4, .6), { r0: 1.1, r1: .3, color: 0xff9a2e, intensity: .5 }); }
  const d = dust(scene, new THREE.Vector3(0, 2.2, 0), new THREE.Vector3(7, 4, 6), 150, { opacity: .55, sizePx: .08 });
  return { scene, cam: { p: [.8, 2.4, 8.4], l: [0, 2.0, -1.2], fov: 46 }, char: [.2, 0, 1.2], update: t => d.userData.update(t) };
}

// ------------------------------------------------------------------ CÁMARA ACORAZADA
export function vault() {
  const scene = base(0x141a1c, 0x141a1c, 8, 34); scene.add(new THREE.HemisphereLight(0xdfeef4, 0x4a4a52, 1.6)); sunLight(scene, 0xe8f2ff, 2.4, [3, 8, 7], 9);
  const conc = M(tex(512, 512, (g, w, h) => { g.fillStyle = '#4b5156'; g.fillRect(0, 0, w, h); speckle(g, w, h, 9000, ['#2a2e32', '#7a8187', '#000'], 3, .2); scratches(g, w, h, 50, 'rgba(255,255,255,.07)'); }, [3, 2]));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), conc); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  scene.add(box(14, 6, .4, conc, 0, 3, -5)); scene.add(box(.4, 6, 14, conc, -7, 3, 0)); scene.add(box(.4, 6, 14, conc, 7, 3, 0)); scene.add(box(14, .4, 14, C(0x2a2e32, 1), 0, 6, 0));
  // puerta circular: anillos, engranajes, volante
  const steel = C(0xaab4bd, .32, .9), gold = C(0xd9a82c, .35, .85), dark = C(0x2d3237, .5, .7); const door = new THREE.Group(); door.position.set(0, 2.6, -4.55);
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, .5, 56), steel); disc.rotation.x = Math.PI / 2; disc.castShadow = true; door.add(disc);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(2.45, .18, 12, 56), gold); ring.position.z = .3; door.add(ring); const ring2 = new THREE.Mesh(new THREE.TorusGeometry(1.4, .12, 12, 48), dark); ring2.position.z = .32; door.add(ring2);
  for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; const b = box(.34, .5, .3, dark, Math.cos(a) * 1.95, Math.sin(a) * 1.95, .3); b.rotation.z = a; door.add(b); }
  const wheel = new THREE.Group(); wheel.position.z = .55; for (let i = 0; i < 4; i++) { const sp = box(2.2, .14, .14, gold); sp.rotation.z = i * Math.PI / 4; wheel.add(sp); } wheel.add(new THREE.Mesh(new THREE.TorusGeometry(1.1, .1, 10, 36), gold)); wheel.add(new THREE.Mesh(new THREE.CylinderGeometry(.28, .28, .3, 20), dark)); wheel.children[wheel.children.length - 1].rotation.x = Math.PI / 2; door.add(wheel); scene.add(door);
  // cajas de seguridad en las paredes
  for (const sx of [-1, 1]) for (let r = 0; r < 5; r++) for (let c = 0; c < 4; c++) { const b = box(.08, .9, 1.0, C(0x9aa5ad, .35, .85), sx * 6.75, .6 + r * 1.0, -1.5 + c * 1.1); scene.add(b); const k = box(.04, .14, .14, gold, sx * 6.68, .6 + r * 1.0, -1.5 + c * 1.1); scene.add(k); }
  // lingotes y sacos de dinero
  for (let i = 0; i < 14; i++) scene.add(box(.8, .28, .4, gold, -3 + (i % 5) * .85, .14 + Math.floor(i / 5) * .28, -2.8)); const sack = C(0xc9a26a, 1); for (let i = 0; i < 4; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(.55, 14, 12), sack); s.scale.y = 1.2; s.position.set(3 + i * .8, .6, -2.8 + (i % 2) * .6); s.castShadow = true; scene.add(s); }
  // lámpara roja de alarma + haz
  const alarm = box(.5, .3, .5, C(0xff2a20, .3, 0, { emissive: 0xff2a20, emissiveIntensity: 2.5 }), 0, 5.7, -3.5); scene.add(alarm); shaft(scene, new THREE.Vector3(0, 5.7, -3.3), new THREE.Vector3(0, 0, 2), { r0: .4, r1: 3.2, color: 0xff5040, intensity: .4 });
  const d = dust(scene, new THREE.Vector3(0, 2.6, 0), new THREE.Vector3(10, 5, 8), 160, { opacity: .4 });
  return { scene, cam: { p: [0, 2.6, 11], l: [0, 2.6, -3], fov: 44 }, char: [-.9, 0, 3.4], update: t => { wheel.rotation.z = -t * .6; alarm.material.emissiveIntensity = 1.2 + 1.6 * Math.abs(Math.sin(t * 5)); d.userData.update(t); } };
}

// ------------------------------------------------------------------ CORTE DEL SUBSUELO (capas + túnel + ciudad encima)
export function underground() {
  const scene = base(0x6aa6d8, 0x9cc4e4, 25, 90); scene.add(new THREE.HemisphereLight(0xe8f2ff, 0x5a4a3a, 1.5)); sunLight(scene, 0xfff0d0, 2.6, [-6, 14, 10], 14);
  const layer = (c1, c2, y, h) => { const m = box(24, h, 5, M(tex(512, 256, (g, w, hh) => { g.fillStyle = c1; g.fillRect(0, 0, w, hh); speckle(g, w, hh, 7000, [c2, '#000', '#fff'], 3, .2); for (let i = 0; i < 40; i++) { g.fillStyle = c2; g.globalAlpha = .6; g.beginPath(); g.ellipse(rnd() * w, rnd() * hh, 4 + rnd() * 10, 3 + rnd() * 6, 0, 0, 7); g.fill(); } g.globalAlpha = 1; }), 0xffffff, 1), 0, y, 0); scene.add(m); return m; };
  layer('#5d8a3a', '#3b6320', 0, .5); layer('#7a5230', '#4a2d14', -1.6, 2.6); layer('#c9a56a', '#8d6f3a', -4.4, 3); layer('#7d8085', '#4a4d52', -7.4, 3);
  scene.add(box(24, .02, 5.01, C(0x000000, 1), 0, -4.6, 0)); // sombra tenue de capa
  // túnel (hueco oscuro) con vigas y bombilla
  const tun = box(14, 1.5, 5.02, C(0x120c08, 1), 0, -4.4, 0); scene.add(tun); for (let i = -3; i <= 3; i++) { scene.add(box(.16, 1.5, 5.1, C(0x8a5a2a, .9), i * 2, -4.4, 0)); } scene.add(box(14, .14, 5.1, C(0x8a5a2a, .9), 0, -3.65, 0));
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(.14, 12, 10), new THREE.MeshBasicMaterial({ color: 0xffe08a })); bulb.position.set(1, -3.9, 2.6); scene.add(bulb); const pl = new THREE.PointLight(0xffd070, 22, 8); pl.position.set(1, -3.9, 3); scene.add(pl);
  // ciudad encima
  const cols = ['#c8b79a', '#a9b6c4', '#d9c7a8', '#9aa8b4', '#e0d0b0']; for (let i = 0; i < 12; i++) { const h = 1.8 + rnd() * 4.2, w = 1.2 + rnd() * .9; const b = box(w, h, 1.6, M(tex(128, 256, g => { g.fillStyle = cols[i % 5]; g.fillRect(0, 0, 128, 256); g.fillStyle = '#34506e'; for (let r = 0; r < 8; r++) for (let c = 0; c < 3; c++) g.fillRect(14 + c * 36, 14 + r * 30, 20, 18); speckle(g, 128, 256, 600, ['#000', '#fff'], 2, .12); }), 0xffffff, 1), -10.5 + i * 1.9, .25 + h / 2, -1.2); scene.add(b); }
  scene.add(box(30, .1, 8, C(0x3c3f46, 1), 0, .27, 4)); // carretera
  const d = dust(scene, new THREE.Vector3(0, -4.2, 2), new THREE.Vector3(10, 1.4, 3), 70, { opacity: .5, sizePx: .07 });
  return { scene, cam: { p: [0, -1.6, 12], l: [0, -2.6, 0], fov: 46 }, char: [1.2, -3.65, 2.4], update: t => { pl.intensity = 20 + Math.sin(t * 9) * 2; d.userData.update(t); } };
}

// ------------------------------------------------------------------ INSERTOS 2D EN PERSPECTIVA
/** Periódico inclinado: cabecera serif, titular, foto, columnas. El mundo se oscurece detrás. */
export function newspaper(headline = 'LOCAL FARMER SAVES THE HARVEST', sub = 'Neighbour lends a hand — and a shove') {
  const scene = base(0x0b0a0d, 0x0b0a0d, 10, 30); scene.add(new THREE.HemisphereLight(0xffffff, 0x333333, 1.1)); sunLight(scene, 0xfff3dc, 2.2, [-3, 6, 7], 6);
  const paper = tex(1024, 1400, (g, w, h) => { g.fillStyle = '#e9e1cc'; g.fillRect(0, 0, w, h); speckle(g, w, h, 14000, ['#b9ac8c', '#fff6dc', '#8a7f62'], 3, .16);
    g.fillStyle = '#16120e'; g.textAlign = 'center'; g.font = 'bold 96px "DejaVu Serif", Georgia, serif'; g.fillText('THE DAILY FURROW', w / 2, 150); g.fillRect(60, 178, w - 120, 6); g.fillRect(60, 192, w - 120, 2);
    g.font = '24px "DejaVu Serif", serif'; g.fillText('LONDON · ' + 'VOL. CLXII · PRICE 2p', w / 2, 226); g.fillRect(60, 244, w - 120, 3);
    g.font = 'bold 88px "DejaVu Serif", serif'; const words = headline.split(' '); let line = '', y = 340; for (const wd of words) { if (g.measureText(line + wd).width > w - 140) { g.fillText(line.trim(), w / 2, y); y += 98; line = ''; } line += wd + ' '; } g.fillText(line.trim(), w / 2, y);
    g.font = 'italic 38px "DejaVu Serif", serif'; g.fillText(sub, w / 2, y + 70); y += 120;
    g.fillStyle = '#9a9488'; g.fillRect(70, y, 520, 400); g.fillStyle = '#6f6a60'; g.fillRect(70, y + 260, 520, 140); g.fillStyle = '#8f8a7e'; g.beginPath(); g.arc(330, y + 150, 80, 0, 7); g.fill(); g.fillStyle = '#16120e'; g.font = '22px "DejaVu Serif", serif'; g.textAlign = 'left'; g.fillText('Photo: staff', 72, y + 424);
    for (let c = 0; c < 2; c++) for (let i = 0; i < 34; i++) { g.fillStyle = 'rgba(30,24,18,.55)'; g.fillRect(620 + c * 0, y + i * 12, 340 - (i % 7) * 18, 6); }
    y += 460; for (let c = 0; c < 3; c++) for (let i = 0; i < 26; i++) { g.fillStyle = 'rgba(30,24,18,.5)'; g.fillRect(60 + c * 320, y + i * 14, 290 - ((i * 7 + c * 3) % 5) * 22, 6); }
    const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, 'rgba(255,255,255,.08)'); gr.addColorStop(1, 'rgba(0,0,0,.25)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
  const pg = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 6.0), new THREE.MeshStandardMaterial({ map: paper, roughness: .95 })); pg.castShadow = pg.receiveShadow = true; pg.rotation.set(-.12, .26, -.09); pg.position.set(0, 3, 0); scene.add(pg);
  const back = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), C(0x15131a, 1)); back.position.z = -3; back.receiveShadow = true; scene.add(back);
  return { scene, cam: { p: [0, 3, 14.5], l: [0, 3, 0], fov: 40 }, char: null, update: t => { pg.rotation.set(-.12 + Math.sin(t * .7) * .015, .26 + Math.sin(t * .5) * .02, -.09 + Math.sin(t * .6) * .01); } };
}
/** Monitor / pantalla CCTV: marco 3D + imagen con scanlines, ruido, REC y marca de tiempo. */
export function screenInsert(title = 'CAM 03 · BARN') {
  const scene = base(0x0a0c10, 0x0a0c10, 10, 30); scene.add(new THREE.HemisphereLight(0x8fa8c8, 0x222222, .9));
  const cv = document.createElement('canvas'); cv.width = 800; cv.height = 600; const g = cv.getContext('2d'); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace;
  const draw = time => { g.fillStyle = '#26332c'; g.fillRect(0, 0, 800, 600); const gr = g.createRadialGradient(400, 300, 60, 400, 300, 420); gr.addColorStop(0, '#5b7f66'); gr.addColorStop(1, '#16221b'); g.fillStyle = gr; g.fillRect(0, 0, 800, 600); g.fillStyle = 'rgba(20,40,28,.9)'; g.fillRect(120, 320, 560, 170); g.fillRect(200, 190, 140, 130); g.fillRect(470, 230, 150, 90);
    for (let i = 0; i < 3000; i++) { g.fillStyle = `rgba(${150 + rnd() * 100 | 0},255,${150 + rnd() * 100 | 0},${rnd() * .12})`; g.fillRect(rnd() * 800, rnd() * 600, 2, 2); } for (let y = 0; y < 600; y += 4) { g.fillStyle = 'rgba(0,0,0,.22)'; g.fillRect(0, y, 800, 2); }
    g.fillStyle = `rgba(255,255,255,.06)`; g.fillRect(0, (time * 120) % 640 - 40, 800, 40);
    g.font = 'bold 34px "DejaVu Sans Mono", monospace'; g.fillStyle = '#e8ffe8'; g.fillText(title, 28, 52); if (Math.floor(time * 2) % 2 === 0) { g.fillStyle = '#ff3b30'; g.beginPath(); g.arc(700, 44, 12, 0, 7); g.fill(); } g.fillStyle = '#e8ffe8'; g.fillText('REC', 718, 54); const s = Math.floor(time); g.fillText('03:12:' + String(40 + s).padStart(2, '0'), 28, 570); t.needsUpdate = true; };
  draw(0);
  const frame = box(5.6, 4.4, .5, C(0x23262b, .5, .5), 0, 2.6, 0); scene.add(frame); const scr = new THREE.Mesh(new THREE.PlaneGeometry(5.0, 3.75), new THREE.MeshBasicMaterial({ map: t })); scr.position.set(0, 2.7, .26); scene.add(scr);
  scene.add(box(1.4, .5, 1, C(0x23262b, .5, .5), 0, .25, 0)); scene.add(box(.5, 1.4, .4, C(0x23262b, .5, .5), 0, .9, -.1)); const desk = box(14, .3, 6, M(wallTex('#5a4630', '#2a1c0c')), 0, -.15, 1.5); scene.add(desk); const glow = new THREE.PointLight(0x9fffc0, 8, 9); glow.position.set(0, 2.7, 2); scene.add(glow);
  return { scene, cam: { p: [.9, 2.7, 13.2], l: [0, 2.6, 0], fov: 38 }, char: null, update: t => { draw(t); glow.intensity = 7 + Math.sin(t * 31) * .8; } };
}
export const SCENES = { stadium, locker_room: lockerRoom, cell_day: () => cell(false), cell_night: () => cell(true), vault, underground, newspaper_insert: () => newspaper(), screen_insert: () => screenInsert() };
