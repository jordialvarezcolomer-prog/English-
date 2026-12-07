import * as THREE from 'three';
import { drawCharacter, SIZE } from '../03_MOTOR/character2d.mjs';
import { ease, track, spring, drift, CURVES } from '../03_MOTOR/motion.mjs';

// ---------- utilidades de textura procedural (relieve + grano, regla de la biblia: nada de colores planos en el 3D) ----------
const rnd = (() => { let s = 1234567; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; })();
function canvasTex(w, h, draw, repeat) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); } return t; }
function speckle(g, w, h, n, cols, size = 2) { for (let i = 0; i < n; i++) { g.fillStyle = cols[(rnd() * cols.length) | 0]; g.globalAlpha = .12 + rnd() * .25; g.fillRect(rnd() * w, rnd() * h, size * (1 + rnd() * 2), size * (1 + rnd() * 2)); } g.globalAlpha = 1; }
const fieldTex = canvasTex(1024, 1024, (g, w, h) => { for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? '#6b4a2b' : '#7d5a37'; g.fillRect(i * w / 16, 0, w / 16, h); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(i * w / 16, 0, 5, h); } speckle(g, w, h, 9000, ['#4a301b', '#a07a4a', '#3a2514'], 3); }, [14, 14]);
const grassTex = canvasTex(512, 512, (g, w, h) => { g.fillStyle = '#6f9c3a'; g.fillRect(0, 0, w, h); speckle(g, w, h, 7000, ['#4f7d2a', '#98c24f', '#3b6320'], 3); }, [30, 30]);
const dirtTex = canvasTex(512, 512, (g, w, h) => { g.fillStyle = '#b89968'; g.fillRect(0, 0, w, h); speckle(g, w, h, 5000, ['#8d6f43', '#d3b784', '#6e5330'], 3); }, [6, 6]);
const plankTex = (base, dark) => canvasTex(512, 512, (g, w, h) => { g.fillStyle = base; g.fillRect(0, 0, w, h); for (let i = 0; i < 16; i++) { g.fillStyle = dark; g.globalAlpha = .55; g.fillRect(i * w / 16, 0, 4, h); g.globalAlpha = 1; } for (let i = 0; i < 400; i++) { g.strokeStyle = 'rgba(0,0,0,.10)'; g.lineWidth = 1; const x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - .5) * 6, y + 30 + rnd() * 80); g.stroke(); } speckle(g, w, h, 4000, [dark, '#ffffff'], 2); }, [2, 1]);
const hayTex = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#d9b650'; g.fillRect(0, 0, w, h); for (let i = 0; i < 700; i++) { g.strokeStyle = rnd() > .5 ? '#b8932f' : '#f0d27a'; g.lineWidth = 1.5; const x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); g.lineTo(x + 14 + rnd() * 30, y + (rnd() - .5) * 6); g.stroke(); } }, [1, 1]);
const skyTex = canvasTex(32, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#4f8fd8'); gr.addColorStop(.55, '#a9d3f2'); gr.addColorStop(.8, '#ffd9a0'); gr.addColorStop(1, '#ffb878'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
const M = (map, color = 0xffffff, rough = .9) => new THREE.MeshStandardMaterial({ map, color, roughness: rough, metalness: 0 });
const C = (color, rough = .7, metal = 0) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal });
const box = (w, h, d, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };
const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };
const cyl = (r, h, mat, seg = 24) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, seg), mat); m.castShadow = m.receiveShadow = true; return m; };

export function buildWorld() {
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xf0c89a, 38, 120);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 24, 24), new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, fog: false })); scene.add(sky);
  scene.add(new THREE.HemisphereLight(0xbcd6ff, 0x8a6a46, 1.5));
  const sun = new THREE.DirectionalLight(0xffd29a, 3.1); sun.position.set(-18, 22, 14); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); const sc = sun.shadow.camera; sc.left = -30; sc.right = 30; sc.top = 30; sc.bottom = -30; sc.far = 90; sun.shadow.bias = -0.0004; sun.shadow.normalBias = .04; scene.add(sun);
  // suelo: campo arado (fondo) + hierba + camino de tierra
  const field = new THREE.Mesh(new THREE.PlaneGeometry(120, 80), M(fieldTex)); field.rotation.x = -Math.PI / 2; field.position.set(0, 0, -30); field.receiveShadow = true; scene.add(field);
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(260, 80), M(grassTex)); grass.rotation.x = -Math.PI / 2; grass.position.set(0, -.01, 40); grass.receiveShadow = true; scene.add(grass);
  const path = new THREE.Mesh(new THREE.PlaneGeometry(14, 60), M(dirtTex)); path.rotation.x = -Math.PI / 2; path.position.set(2, .01, 12); path.receiveShadow = true; scene.add(path);
  // cultivo en relieve (instanciado)
  const tuft = new THREE.InstancedMesh(new THREE.ConeGeometry(.16, .7, 5), C(0xcfae3e, .9), 1800), d = new THREE.Object3D();
  for (let i = 0; i < 1800; i++) { const row = (i % 24) - 12; d.position.set(row * 2.35 + (rnd() - .5) * .3, .3, -8 - rnd() * 40); d.scale.setScalar(.8 + rnd() * .7); d.rotation.y = rnd() * 6; d.updateMatrix(); tuft.setMatrixAt(i, d.matrix); } tuft.castShadow = true; scene.add(tuft);
  // granero
  const barn = new THREE.Group(), wood = M(plankTex('#a8322a', '#6e1b16')), trim = C(0xf1ead8, .8);
  barn.add(box(12, 6.2, 9, wood, 0, 3.1, 0));
  for (const s of [-1, 1]) { const r = box(7.6, .35, 9.8, C(0x8a5a4a, .9), s * 3.05, 7.6 - .0, 0); r.rotation.z = -s * 0.62; r.position.y = 7.0; r.position.x = s * 3.1; barn.add(r); }
  barn.add(box(12.2, .3, .3, trim, 0, 6.25, 4.55)); barn.add(box(3.6, 4.2, .2, M(plankTex('#7a2018', '#431110')), 0, 2.1, 4.58));
  for (const a of [.78, -.78]) { const x = box(4.7, .22, .12, trim, 0, 2.1, 4.72); x.rotation.z = a; barn.add(x); } barn.add(box(3.9, .25, .2, trim, 0, 4.3, 4.72)); barn.add(box(.25, 4.3, .2, trim, -1.85, 2.1, 4.72)); barn.add(box(.25, 4.3, .2, trim, 1.85, 2.1, 4.72));
  barn.position.set(-6, 0, -4); barn.rotation.y = .35; scene.add(barn);
  // silo
  const silo = new THREE.Group(); const sb = cyl(2.1, 11, C(0xc9ced4, .55, .35)); sb.position.y = 5.5; const sd = new THREE.Mesh(new THREE.SphereGeometry(2.1, 20, 12, 0, 7, 0, 1.6), C(0x8d949b, .5, .4)); sd.position.y = 11; sd.castShadow = true; silo.add(sb, sd); silo.position.set(-14, 0, -8); scene.add(silo);
  // valla
  for (let i = 0; i < 26; i++) { const x = -20 + i * 1.7; scene.add(box(.22, 1.5, .22, C(0x7a5a38), x, .75, 1.5)); } scene.add(box(44, .16, .14, C(0x9b7a52), 2, 1.25, 1.5), box(44, .16, .14, C(0x9b7a52), 2, .7, 1.5));
  // árboles de fondo
  for (let i = 0; i < 14; i++) { const t = new THREE.Group(); t.add(at(cyl(.35, 3, C(0x5a3d25)), 0, 1.5, 0)); const crown = new THREE.Mesh(new THREE.IcosahedronGeometry(2.2 + rnd(), 1), C(i % 3 ? 0x4c8a37 : 0x6aa13f, .85)); crown.position.y = 4.4; crown.castShadow = true; t.add(crown); t.position.set(-36 + i * 6 + rnd() * 3, 0, -52 - rnd() * 8); scene.add(t); }
  // balas de heno
  const hay = M(hayTex); for (let i = 0; i < 12; i++) { const b = cyl(.85, 1.3, hay, 18); b.rotation.z = Math.PI / 2; b.rotation.y = rnd() * 3; b.position.set(7 + (i % 4) * 1.9 + rnd() * .3, .85 + (i > 7 ? 1.7 : 0), -3 - Math.floor(i / 4) * 1.6); if (i > 7) b.position.x -= 1.0; scene.add(b); }
  // barril + cubos + cajas (atrezo ≥10 objetos)
  for (let i = 0; i < 4; i++) scene.add(at(cyl(.45, .9, C(0x3b6fb0, .5, .2)), -1.6 + i * .9, .45, -1.2));
  for (let i = 0; i < 3; i++) scene.add(box(.9, .9, .9, M(plankTex('#b08a52', '#6b5230')), -9 + i * 1.0, .45, 3.6));
  // tractor genérico (verde)
  const tractor = new THREE.Group(), green = C(0x2f9446, .45, .1), dark = C(0x15191c, .8), yel = C(0xe8b923, .5, .2);
  const body = box(3.6, 1.1, 1.7, green, 0, 1.55, 0); const hood = box(1.7, 1.0, 1.4, green, 1.7, 1.75, 0); const cab = box(1.5, 1.6, 1.5, C(0x9fd2e8, .15, .1), -.7, 2.9, 0);
  const roof = box(1.9, .12, 1.9, green, -.7, 3.75, 0); tractor.add(body, hood, cab, roof);
  for (const [x, z] of [[-1.2, 0.8], [-1.2, -.8]]) tractor.add(box(.1, 1.5, .1, green, x - .55, 3.0, z * 1.05));
  const ex = cyl(.11, 1.3, dark); ex.position.set(2.1, 2.9, .4); tractor.add(ex);
  const wheels = []; for (const [x, r, z] of [[-1.3, 1.1, 1.05], [-1.3, 1.1, -1.05], [2.1, .65, .95], [2.1, .65, -.95]]) { const w = new THREE.Group(); const tire = cyl(r, .55, dark, 28); tire.rotation.x = Math.PI / 2; const hub = cyl(r * .45, .6, yel, 16); hub.rotation.x = Math.PI / 2; const lug = box(r * 1.9, .12, .58, C(0x23282c), 0, 0, 0); w.add(tire, hub, lug, box(.12, r * 1.9, .58, C(0x23282c), 0, 0, 0)); w.position.set(x, r, z); tractor.add(w); wheels.push({ g: w, r }); }
  tractor.position.set(2.4, 0, 3.4); tractor.rotation.y = -.5; scene.add(tractor);
  // bocanadas de humo (deterministas)
  const puffs = []; for (let i = 0; i < 14; i++) { const p = new THREE.Mesh(new THREE.SphereGeometry(.4, 10, 8), new THREE.MeshBasicMaterial({ color: 0x555555, transparent: true, opacity: 0, depthWrite: false })); scene.add(p); puffs.push(p); }
  // personajes 2D como "billboards" con textura viva
  function char2D(opts) {
    const cv = document.createElement('canvas'); cv.width = SIZE.W; cv.height = SIZE.H; const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: .02, fog: false, color: 0xffffff }); const W3 = 2.9 * SIZE.W / 512, H3 = W3 * SIZE.H / SIZE.W;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(W3, H3), mat); const grp = new THREE.Group();
    m.position.y = H3 * SIZE.GY / SIZE.H - H3 / 2;                    // la línea de suelo del dibujo queda en y = 0 del mundo
    grp.add(m);
    const shadow = new THREE.Mesh(new THREE.CircleGeometry(1.0, 24), new THREE.MeshBasicMaterial({ color: 0x1a1008, transparent: true, opacity: .38, depthWrite: false })); shadow.rotation.x = -Math.PI / 2; shadow.scale.set(1.2, .55, 1); shadow.position.y = .02; grp.add(shadow);
    scene.add(grp); return { grp, mat, tex, cv, ctx: cv.getContext('2d'), opts, draw(extra) { drawCharacter(this.ctx, { ...opts, ...extra }); tex.needsUpdate = true; } };
  }
  return { scene, sun, tractor, wheels, puffs, char2D };
}
