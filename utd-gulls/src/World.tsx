import React, {useMemo} from 'react';
import * as THREE from 'three';
import {useThree} from '@react-three/fiber';
import {staticFile} from 'remotion';
import {
  FrameState, PlayerS, BinS, Trail, IMPACTS, EVENTS, TRAILS, BIN_SCALE, PL_SCALE, BALL_R, T3,
} from './sim';
import {clamp, lerp, sstep, V3} from './timeline';

// ---------------------------------------------------------------- textures
const mkCanvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
};
const tex = (c: HTMLCanvasElement, srgb = true) => {
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
};

const PX = 24; // pixels per metre on the pitch texture
const PX0 = 44;
const PZ0 = 62.5;
function makePitchTexture() {
  const c = mkCanvas(88 * PX, 125 * PX);
  const g = c.getContext('2d')!;
  // mowing stripes across the length
  const stripe = 7.5;
  for (let i = 0; i * stripe < 125; i++) {
    g.fillStyle = i % 2 ? '#35a64a' : '#2c923f';
    g.fillRect(0, i * stripe * PX, c.width, stripe * PX + 1);
  }
  // fine grass noise
  let s = 12345;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < 60000; i++) {
    g.fillStyle = rnd() < 0.5 ? 'rgba(255,255,255,0.04)' : 'rgba(0,30,0,0.07)';
    g.fillRect(rnd() * c.width, rnd() * c.height, 2 + rnd() * 3, 6 + rnd() * 14);
  }
  // pitch lines
  const X = (x: number) => (x + PX0) * PX;
  const Z = (z: number) => (z + PZ0) * PX;
  g.strokeStyle = '#eef5ef';
  g.lineWidth = 0.14 * PX;
  g.lineCap = 'butt';
  const rect = (x0: number, z0: number, x1: number, z1: number) => g.strokeRect(X(x0), Z(z0), (x1 - x0) * PX, (z1 - z0) * PX);
  rect(-34, -52.5, 34, 52.5);
  g.beginPath(); g.moveTo(X(-34), Z(0)); g.lineTo(X(34), Z(0)); g.stroke();
  const circ = (x: number, z: number, r: number, a0 = 0, a1 = Math.PI * 2) => { g.beginPath(); g.arc(X(x), Z(z), r * PX, a0, a1); g.stroke(); };
  circ(0, 0, 9.15);
  g.fillStyle = '#eef5ef';
  g.beginPath(); g.arc(X(0), Z(0), 0.28 * PX, 0, 7); g.fill();
  for (const d of [-1, 1]) {
    const zl = d * 52.5;
    rect(-20.16, d > 0 ? zl - 16.5 : zl, 20.16, d > 0 ? zl : zl + 16.5);
    rect(-9.16, d > 0 ? zl - 5.5 : zl, 9.16, d > 0 ? zl : zl + 5.5);
    const sp = zl - d * 11;
    g.beginPath(); g.arc(X(0), Z(sp), 0.28 * PX, 0, 7); g.fill();
    const ang = Math.acos(5.5 / 9.15);
    // penalty arc (outside the box)
    g.beginPath();
    if (d > 0) g.arc(X(0), Z(sp), 9.15 * PX, -Math.PI / 2 - ang, -Math.PI / 2 + ang);
    else g.arc(X(0), Z(sp), 9.15 * PX, Math.PI / 2 - ang, Math.PI / 2 + ang);
    g.stroke();
  }
  // corner arcs
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const a0 = sx < 0 ? (sz < 0 ? 0 : Math.PI * 1.5) : sz < 0 ? Math.PI / 2 : Math.PI;
    g.beginPath();
    g.arc(X(sx * 34), Z(sz * 52.5), 1 * PX, a0, a0 + Math.PI / 2);
    g.stroke();
  }
  const t = tex(c);
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  return t;
}

function makeCrowdTexture() {
  const c = mkCanvas(512, 256);
  const g = c.getContext('2d')!;
  g.fillStyle = '#0a0d14';
  g.fillRect(0, 0, 512, 256);
  let s = 99;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const pal = ['#7a1b1b', '#9b9b9b', '#26324d', '#4a2323', '#b9b09a', '#1c2a3d', '#6e1414', '#d0d0d0'];
  for (let row = 0; row < 32; row++) {
    for (let i = 0; i < 128; i++) {
      g.fillStyle = pal[(rnd() * pal.length) | 0];
      g.globalAlpha = 0.35 + rnd() * 0.45;
      g.fillRect(i * 4 + rnd(), row * 8 + 1 + rnd() * 2, 3, 5);
    }
  }
  g.globalAlpha = 1;
  for (let i = 0; i < 160; i++) { // phone screens / flashes
    g.fillStyle = rnd() < 0.7 ? '#cfe4ff' : '#fff6d0';
    g.fillRect(rnd() * 512, rnd() * 256, 2, 2);
  }
  const t = tex(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
function makeCrowdEmissive() {
  const c = mkCanvas(512, 256);
  const g = c.getContext('2d')!;
  g.fillStyle = '#000';
  g.fillRect(0, 0, 512, 256);
  let s = 99;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < 700; i++) {
    const v = 40 + rnd() * 110;
    g.fillStyle = rnd() < 0.2 ? `rgb(${v},${v * 0.9},${v * 0.6})` : `rgb(${v * 0.5},${v * 0.65},${v})`;
    g.fillRect(rnd() * 512, rnd() * 256, 2, 2);
  }
  const t = tex(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
function makeBoardTexture() {
  const c = mkCanvas(1024, 64);
  const g = c.getContext('2d')!;
  g.fillStyle = '#050a10';
  g.fillRect(0, 0, 1024, 64);
  g.font = '700 34px "DejaVu Sans", Arial, sans-serif';
  g.textBaseline = 'middle';
  const words = ['THE SIMULATION', 'SEAGULL LEAGUE', 'CHIP SHOP FC', 'SEASIDE ARENA', 'NO BIRDS WERE HARMED'];
  let x = 10;
  let i = 0;
  while (x < 1024) {
    g.fillStyle = i % 2 ? '#ffe62e' : '#e8f1ff';
    const w = words[i % words.length];
    g.fillText(w, x, 34);
    x += g.measureText(w).width + 46;
    g.fillStyle = '#2f8bff';
    g.fillRect(x - 28, 26, 8, 8);
    i++;
  }
  const t = tex(c);
  t.wrapS = THREE.RepeatWrapping;
  return t;
}
function makeNetTexture() {
  const c = mkCanvas(64, 64);
  const g = c.getContext('2d')!;
  g.clearRect(0, 0, 64, 64);
  g.strokeStyle = 'rgba(240,248,240,0.9)';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(0, 0); g.lineTo(64, 0); g.moveTo(0, 0); g.lineTo(0, 64);
  g.moveTo(0, 0); g.lineTo(64, 64);
  g.stroke();
  const t = tex(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
function makeBallTexture() {
  const c = mkCanvas(256, 128);
  const g = c.getContext('2d')!;
  g.fillStyle = '#f4f4f0';
  g.fillRect(0, 0, 256, 128);
  g.fillStyle = '#16181c';
  const pts = [[32, 40], [96, 24], [160, 56], [224, 30], [64, 96], [128, 100], [192, 90], [20, 110], [240, 100], [128, 10]];
  for (const [x, y] of pts) {
    g.beginPath();
    for (let k = 0; k < 5; k++) {
      const a = (k / 5) * Math.PI * 2 - Math.PI / 2;
      const px = x + Math.cos(a) * 15, py = y + Math.sin(a) * 15;
      k ? g.lineTo(px, py) : g.moveTo(px, py);
    }
    g.closePath();
    g.fill();
  }
  return tex(c);
}
function radialTex(inner = 'rgba(255,255,255,1)', outer = 'rgba(255,255,255,0)') {
  const c = mkCanvas(128, 128);
  const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, inner);
  gr.addColorStop(0.35, 'rgba(255,255,255,0.35)');
  gr.addColorStop(1, outer);
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
  return tex(c);
}
function gradTex(horizontal: boolean, fadeTop = false) {
  const c = mkCanvas(64, 64);
  const g = c.getContext('2d')!;
  const gr = horizontal ? g.createLinearGradient(0, 0, 64, 0) : g.createLinearGradient(0, 64, 0, 0);
  if (horizontal) {
    gr.addColorStop(0, 'rgba(255,255,255,0)');
    gr.addColorStop(0.5, 'rgba(255,255,255,1)');
    gr.addColorStop(1, 'rgba(255,255,255,0)');
  } else {
    gr.addColorStop(0, 'rgba(255,255,255,1)');
    gr.addColorStop(1, fadeTop ? 'rgba(255,255,255,0)' : 'rgba(255,255,255,0.15)');
  }
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  return tex(c);
}
function lampTex() {
  const c = mkCanvas(128, 96);
  const g = c.getContext('2d')!;
  g.fillStyle = '#20242b';
  g.fillRect(0, 0, 128, 96);
  for (let y = 0; y < 6; y++) for (let x = 0; x < 8; x++) {
    g.fillStyle = '#fffbe8';
    g.beginPath(); g.arc(8 + x * 16, 8 + y * 16, 6, 0, 7); g.fill();
  }
  return tex(c);
}

// ---------------------------------------------------------------- names, prices, real-shirt decal
export const UNITED_NAMES = ['LAMMENS', 'DALOT', 'DE LIGT', 'MARTÍNEZ', 'SHAW', 'MBEUMO', 'MAINOO', 'FERNANDES', 'CUNHA', 'ŠEŠKO', 'AMAD'];
export const CUT_NAMES: [string, number][] = [
  ['ONANA', 47], ['WAN-BISSAKA', 50], ['CASEMIRO', 60], ['MAGUIRE', 80], ['MOUNT', 55], ['POGBA', 89],
  ['DI MARÍA', 59], ['SANCHO', 73], ['ANTONY', 82], ['LUKAKU', 75], ['HØJLUND', 64],
];
let CHEST_IMG: HTMLImageElement | null = null;
export const loadAssets = () =>
  Promise.all([document.fonts.load('800 96px "Barlow Condensed"').catch(() => null), document.fonts.load('700 38px "Barlow Condensed"').catch(() => null)]).then(() => new Promise<void>((resolve) => {
    const im = new Image();
    im.onload = () => { CHEST_IMG = im; resolve(); };
    im.onerror = () => resolve();
    im.src = staticFile('chest.png');
  }));
const TEXT_TEX = new Map<string, THREE.CanvasTexture>();
function textTex(text: string, kind: 'name' | 'price') {
  const key = kind + text;
  let tx = TEXT_TEX.get(key);
  if (tx) return tx;
  const c = mkCanvas(512, kind === 'name' ? 128 : 192);
  const g = c.getContext('2d')!;
  g.clearRect(0, 0, c.width, c.height);
  g.fillStyle = '#ffffff';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  if (kind === 'name') {
    let size = 96;
    g.font = `800 ${size}px "Barlow Condensed", "DejaVu Sans", sans-serif`;
    while (g.measureText(text).width > 480 && size > 30) { size -= 4; g.font = `800 ${size}px "Barlow Condensed", "DejaVu Sans", sans-serif`; }
    g.fillText(text, 256, 68);
  } else {
    g.font = '800 120px "Barlow Condensed", "DejaVu Sans", sans-serif';
    g.fillText(text, 256, 78);
    g.font = '700 38px "Barlow Condensed", "DejaVu Sans", sans-serif';
    g.fillStyle = '#ffe62e';
    g.fillText('TRANSFER FEE', 256, 158);
  }
  tx = tex(c);
  TEXT_TEX.set(key, tx);
  return tx;
}
let CHEST_T: THREE.Texture | null = null;
const chestTex = () => {
  if (!CHEST_T && CHEST_IMG) { CHEST_T = new THREE.Texture(CHEST_IMG); CHEST_T.colorSpace = THREE.SRGBColorSpace; CHEST_T.anisotropy = 8; CHEST_T.needsUpdate = true; }
  return CHEST_T;
};

// shared resources (lazy)
let R: ReturnType<typeof buildResources> | null = null;
function buildResources() {
  const std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial(o);
  const crowdT = makeCrowdTexture();
  const crowdE = makeCrowdEmissive();
  const boardT = makeBoardTexture();
  const netT = makeNetTexture();
  return {
    pitchT: makePitchTexture(),
    crowdT, crowdE, boardT, netT,
    ballT: makeBallTexture(),
    glow: radialTex(),
    gradH: gradTex(true),
    gradV: gradTex(false),
    gradVFade: gradTex(false, true),
    lamp: lampTex(),
    mat: {
      pitch: new THREE.MeshStandardMaterial({map: null, roughness: 0.95, metalness: 0, emissive: '#1d6a2e', emissiveIntensity: 0.4}),
      red: std({color: '#c8102e', roughness: 0.6, emissive: '#3a0305', emissiveIntensity: 0.8}),
      cutShirt: std({color: '#262b33', roughness: 0.9}),
      cutTan: std({color: '#b08d57', roughness: 0.95}),
      cutSkin: std({color: '#c8a46c', roughness: 0.95}),
      chest: new THREE.MeshStandardMaterial({color: '#ffffff', roughness: 0.6, emissive: '#3a0305', emissiveIntensity: 0.8}),
      decal: new THREE.MeshBasicMaterial({transparent: true, toneMapped: false, depthWrite: false}),
      white2: new THREE.MeshBasicMaterial({color: '#f4f4f0', toneMapped: false}),
      gWhite: std({color: '#f3f5f6', roughness: 0.8}),
      gGrey: std({color: '#8d98a3', roughness: 0.85}),
      gBlack: std({color: '#15171b', roughness: 0.8}),
      gYellow: std({color: '#f5c518', roughness: 0.5}),
      gRed: std({color: '#d4261c', roughness: 0.6}),
      gOrange: std({color: '#ee8a1c', roughness: 0.7}),
      gEye: new THREE.MeshBasicMaterial({color: '#0a0a0a'}),
      chipYellow: std({color: '#f7c948', roughness: 0.7, emissive: '#6b4a00', emissiveIntensity: 0.5}),
      paper: std({color: '#e9e4d6', roughness: 0.9}),
      gkShirt: std({color: '#1c5fe8', roughness: 0.6, emissive: '#06173d', emissiveIntensity: 0.8}),
      white: std({color: '#ecebe6', roughness: 0.7}),
      navy: std({color: '#0b1430', roughness: 0.7}),
      sock: std({color: '#0d0d10', roughness: 0.8}),
      boot: std({color: '#09090b', roughness: 0.4}),
      glove: std({color: '#d7ff3d', roughness: 0.6}),
      hair: std({color: '#1a1410', roughness: 0.9}),
      binBody: std({color: '#3f5249', roughness: 0.32, metalness: 0.05}),
      binLid: std({color: '#34443c', roughness: 0.3}),
      binDark: std({color: '#0e1210', roughness: 0.6}),
      post: std({color: '#f2f2f2', roughness: 0.35, metalness: 0.2}),
      stand: new THREE.MeshLambertMaterial({color: '#6a7390', map: crowdT, emissive: '#ffffff', emissiveMap: crowdE, emissiveIntensity: 0.7, side: THREE.DoubleSide}),
      roof: new THREE.MeshLambertMaterial({color: '#0b0e14'}),
      board: new THREE.MeshBasicMaterial({map: boardT, toneMapped: false, color: '#b8c4d8'}),
      boardBack: new THREE.MeshLambertMaterial({color: '#0b0f16'}),
      net: new THREE.MeshBasicMaterial({map: netT, transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false, color: '#e8f0e8'}),
      ball: std({map: null, roughness: 0.45}),
      skin: [0xf1c27d, 0xc68642, 0x8d5524, 0xe0ac69, 0x5c3a21, 0xffdbac].map((c) => std({color: c, roughness: 0.75})),
    },
    skinTone: (i: number) => i,
  };
}
const res = () => {
  if (!R) {
    R = buildResources();
    R.mat.pitch.map = R.pitchT;
    R.mat.pitch.emissiveMap = R.pitchT;
    R.mat.ball.map = R.ballT;
    R.crowdT.repeat.set(10, 3);
    R.crowdE.repeat.set(10, 3);
  }
  return R;
};

// shared geometries
const GEO = {
  cap: (r: number, l: number) => new THREE.CapsuleGeometry(r, l, 3, 8),
};
let G: Record<string, THREE.BufferGeometry> | null = null;
const geo = () => {
  if (!G) {
    G = {
      torso: new THREE.CapsuleGeometry(0.16, 0.36, 3, 8),
      head: new THREE.SphereGeometry(0.125, 12, 10),
      hair: new THREE.SphereGeometry(0.13, 10, 6, 0, Math.PI * 2, 0, Math.PI * 0.55),
      thigh: GEO.cap(0.09, 0.3),
      shin: GEO.cap(0.07, 0.34),
      boot: new THREE.BoxGeometry(0.11, 0.08, 0.27),
      uarm: GEO.cap(0.058, 0.2),
      farm: GEO.cap(0.05, 0.2),
      hand: new THREE.SphereGeometry(0.058, 8, 6),
      shorts: new THREE.BoxGeometry(0.36, 0.2, 0.25),
      ball: new THREE.SphereGeometry(BALL_R, 20, 14),
      binBody: new THREE.CylinderGeometry(0.36, 0.29, 1.0, 4, 1),
      binLid: new THREE.BoxGeometry(0.8, 0.07, 0.68),
      wheel: new THREE.CylinderGeometry(0.1, 0.1, 0.07, 12),
      box: new THREE.BoxGeometry(1, 1, 1),
      plane: new THREE.PlaneGeometry(1, 1),
      dot: new THREE.SphereGeometry(0.12, 6, 5),
      cyl: new THREE.CylinderGeometry(1, 1, 1, 10),
    };
  }
  return G;
};

// ---------------------------------------------------------------- player
const SKIN_OF = [0, 3, 1, 5, 2, 0, 3, 4, 1, 5, 2];
const Player: React.FC<{p: PlayerS; t: number; name?: string; price?: number}> = ({p, t, name, price}) => {
  const M = res().mat;
  const g = geo();
  const gk = p.kit === 'gk';
  const cut = p.kit === 'cut';
  const shirt = gk ? M.gkShirt : cut ? M.cutShirt : M.red;
  const shorts = gk ? M.navy : cut ? M.cutTan : M.white;
  const skin = cut ? M.cutSkin : M.skin[SKIN_OF[p.id % 11]];
  const sockM = cut ? M.cutTan : M.sock;
  const hairM = cut ? M.cutTan : M.hair;
  const chestT = !gk && !cut ? chestTex() : null;
  const nameT = name ? textTex(name, 'name') : null;
  const priceT = cut && price ? textTex('£' + price + 'M', 'price') : null;
  const run = p.run;
  const ph = p.phase;
  const br = Math.sin(t * 2.0 + p.id * 1.7);
  const sway = (1 - clamp(run * 3)) * 1;
  let hipL = -Math.sin(ph) * 0.95 * run + 0.03 * br * sway;
  let hipR = Math.sin(ph) * 0.95 * run - 0.03 * br * sway;
  let kneeL = clamp(run * 0.6 * (1 + Math.sin(ph - 1.0)), 0, 1.6) + 0.04;
  let kneeR = clamp(run * 0.6 * (1 + Math.sin(ph + Math.PI - 1.0)), 0, 1.6) + 0.04;
  let armL = Math.sin(ph) * 0.85 * run;
  let armR = -Math.sin(ph) * 0.85 * run;
  let elbL = -(0.25 + 0.9 * run);
  let elbR = -(0.25 + 0.9 * run);
  let spreadL = 0.1, spreadR = 0.1;
  let lean = p.lean + run * 0.18;
  let pelvisY = 0.93;
  let tilt = 0;
  let headP = p.head;

  // kick (right leg)
  if (p.kick >= 0) {
    const k = p.kick;
    const back = sstep(0, 0.42, k);
    const fwd = sstep(0.42, 0.58, k);
    const ret = sstep(0.64, 1, k);
    hipR = (0.95 * back * (1 - fwd) + -1.35 * fwd * (1 - ret)) * 1;
    kneeR = 1.5 * back * (1 - fwd) + 0.12 * fwd + 0.25 * ret * 0;
    hipL = 0.05;
    kneeL = 0.2 + 0.1 * Math.sin(k * 3);
    lean = p.lean + 0.08 + 0.3 * fwd * (1 - ret);
    armL = -0.9 * fwd + 0.6 * back * (1 - fwd);
    armR = 0.9 * fwd - 0.4 * back;
    spreadL = 0.5; spreadR = 0.5;
    elbL = -0.5; elbR = -0.5;
  }
  // bicycle kick
  if (p.bike >= 0) {
    const u = p.bike;
    tilt = -1.5 * sstep(0.05, 0.45, u) * (1 - sstep(0.62, 0.98, u));
    pelvisY = 0.93 + 1.25 * Math.sin(Math.PI * clamp(u));
    const up = sstep(0.32, 0.5, u) * (1 - sstep(0.52, 0.8, u));
    hipR = -2.5 * up;
    kneeR = 0.3;
    hipL = -0.5 * sstep(0.1, 0.4, u) * (1 - sstep(0.6, 0.95, u));
    kneeL = 1.3 * sstep(0.1, 0.4, u) * (1 - sstep(0.6, 0.95, u));
    armL = -0.8; armR = -0.8;
    spreadL = 0.9; spreadR = 0.9;
    elbL = -0.3; elbR = -0.3;
    lean = 0.2;
  }
  // kneel
  if (p.kneel > 0) {
    const k = p.kneel;
    hipL = lerp(hipL, 0.1, k); hipR = lerp(hipR, 0.1, k);
    kneeL = lerp(kneeL, 1.65, k); kneeR = lerp(kneeR, 1.65, k);
    pelvisY = lerp(pelvisY, 0.5, k);
    lean += 0.22 * k;
  }
  // arms: hands on head / raised / gestures
  if (p.arms > 0) {
    const a = p.arms;
    armL = lerp(armL, -2.55, a); armR = lerp(armR, -2.55, a);
    elbL = lerp(elbL, -2.35, a); elbR = lerp(elbR, -2.35, a);
    spreadL = lerp(spreadL, 0.45, a); spreadR = lerp(spreadR, 0.45, a);
  }
  if (p.raise > 0) {
    const a = p.raise;
    armL = lerp(armL, -3.05, a); armR = lerp(armR, -3.05, a);
    elbL = lerp(elbL, -0.15, a); elbR = lerp(elbR, -0.15, a);
    spreadL = lerp(spreadL, 0.3, a); spreadR = lerp(spreadR, 0.3, a);
  }
  if (p.gest === 1) { armR = -1.5; elbR = -0.05; spreadR = -0.15; armL = 0.05 + 0.03 * br; }
  if (p.gest === 2) { armL = 0.35; armR = 0.35; elbL = -1.5; elbR = -1.5; spreadL = 0.62; spreadR = 0.62; }
  const idleA = sway * 0.05 * br;
  const handsSkin = gk ? M.glove : skin;

  return (
    <group position={[p.pos[0], p.jump, p.pos[2]]} rotation-y={p.ry} scale={PL_SCALE}>
      <group position-y={pelvisY} rotation-x={tilt}>
        <mesh geometry={g.shorts} material={shorts} castShadow position-y={-0.03} />
        <group rotation-x={lean + idleA} position-y={0.0}>
          <mesh geometry={g.torso} material={shirt} castShadow position={[0, 0.34, 0]} scale={[1.28, 1, 0.8]} />
          {nameT ? (
            <mesh position={[0, 0.5, -0.137]} rotation-y={Math.PI} geometry={g.plane} scale={[0.36, 0.09, 1]}>
              <meshBasicMaterial map={nameT} transparent toneMapped={false} depthWrite={false} />
            </mesh>
          ) : null}
          {chestT ? (
            <mesh position={[0, 0.355, 0.1285]} geometry={g.plane} scale={[0.355, 0.305, 1]}>
              <meshStandardMaterial map={chestT} roughness={0.6} emissive="#3a0305" emissiveIntensity={0.8} />
            </mesh>
          ) : null}
          {priceT ? (
            <mesh position={[0, 0.36, 0.1285]} geometry={g.plane} scale={[0.3, 0.3 * 0.375, 1]}>
              <meshBasicMaterial map={priceT} transparent toneMapped={false} depthWrite={false} />
            </mesh>
          ) : null}
          {!gk && !cut ? (
            <>
              <mesh geometry={g.box} material={M.white2} position={[0.2, 0.585, 0]} scale={[0.17, 0.035, 0.17]} rotation-z={-0.35} />
              <mesh geometry={g.box} material={M.white2} position={[-0.2, 0.585, 0]} scale={[0.17, 0.035, 0.17]} rotation-z={0.35} />
            </>
          ) : null}
          <mesh geometry={g.head} material={skin} castShadow position={[0, 0.84, 0.0]} rotation-x={headP} />
          <mesh geometry={g.hair} material={hairM} position={[0, 0.85, -0.005]} rotation-x={headP} />
          {/* arms */}
          <group position={[0.27, 0.58, 0]} rotation={[armL, 0, spreadL]}>
            <mesh geometry={g.uarm} material={shirt} castShadow position-y={-0.15} />
            <group position-y={-0.3} rotation-x={elbL}>
              <mesh geometry={g.farm} material={skin} castShadow position-y={-0.14} />
              <mesh geometry={g.hand} material={handsSkin} position-y={-0.3} />
            </group>
          </group>
          <group position={[-0.27, 0.58, 0]} rotation={[armR, 0, -spreadR]}>
            <mesh geometry={g.uarm} material={shirt} castShadow position-y={-0.15} />
            <group position-y={-0.3} rotation-x={elbR}>
              <mesh geometry={g.farm} material={skin} castShadow position-y={-0.14} />
              <mesh geometry={g.hand} material={handsSkin} position-y={-0.3} />
            </group>
          </group>
        </group>
        {/* legs */}
        <group position={[0.1, 0, 0]} rotation-x={hipL}>
          <mesh geometry={g.thigh} material={shorts} castShadow position-y={-0.22} />
          <group position-y={-0.43} rotation-x={kneeL}>
            <mesh geometry={g.shin} material={sockM} castShadow position-y={-0.21} />
            <mesh geometry={g.boot} material={M.boot} castShadow position={[0, -0.41, 0.06]} />
          </group>
        </group>
        <group position={[-0.1, 0, 0]} rotation-x={hipR}>
          <mesh geometry={g.thigh} material={shorts} castShadow position-y={-0.22} />
          <group position-y={-0.43} rotation-x={kneeR}>
            <mesh geometry={g.shin} material={sockM} castShadow position-y={-0.21} />
            <mesh geometry={g.boot} material={M.boot} castShadow position={[0, -0.41, 0.06]} />
          </group>
        </group>
      </group>
    </group>
  );
};

// ---------------------------------------------------------------- bin
// ---------------------------------------------------------------- seagull (replaces the bins)
const GS = 2.7; // seagulls are comically oversized so they read in a portrait frame
const Bin: React.FC<{b: BinS; wob: number; t: number}> = ({b, t}) => {
  const M = res().mat;
  const g = geo();
  if (!b.vis) return null;
  const idle = b.flap > 0 ? 0 : 1;
  const bob = idle * Math.sin(t * 2.6 + b.id * 1.9) * 0.012;
  const look = idle * Math.sin(t * 1.3 + b.id * 2.3) * 0.5;
  const peck = idle * Math.max(0, Math.sin(t * 0.9 + b.id * 3.1)) ** 12 * 0.5;
  const fl = b.flap;
  const wa = fl > 0 ? 0.35 + 0.95 * Math.sin(t * 30 + b.id) : 0;      // wing flap roll
  const fold = (1 - fl) * 1.45;                                         // wings tucked against the body
  const tuck = fl > 0 ? -0.9 : 0;                                       // legs tucked when airborne
  return (
    <group position={[b.pos[0], b.pos[1] + b.lift, b.pos[2]]} rotation-y={b.ry}>
      <group scale={GS} rotation={[b.tx, 0, b.tz]}>
        <group position-y={bob}>
          {/* body, breast, tail */}
          <mesh geometry={g.dot} material={M.gWhite} castShadow position={[0, 0.34, 0]} scale={[1.2, 1.1, 2.7]} />
          <mesh geometry={g.dot} material={M.gWhite} castShadow position={[0, 0.38, 0.17]} scale={[0.95, 0.95, 1.1]} />
          <mesh geometry={g.box} material={M.gWhite} castShadow position={[0, 0.34, -0.3]} rotation-x={0.25} scale={[0.1, 0.025, 0.17]} />
          {/* neck + head */}
          <group position={[0, 0.5, 0.2]} rotation-x={peck} >
            <mesh geometry={g.dot} material={M.gWhite} castShadow position={[0, 0.0, 0.0]} scale={[0.55, 1.1, 0.7]} />
            <group position={[0, 0.07, 0.07]} rotation-y={look}>
              <mesh geometry={g.dot} material={M.gWhite} castShadow scale={[0.72, 0.68, 0.78]} position={[0, 0.0, 0.0]} />
              <mesh geometry={g.box} material={M.gYellow} castShadow position={[0, -0.01, 0.1]} scale={[0.026, 0.02, 0.12]} />
              <mesh geometry={g.box} material={M.gRed} position={[0, -0.022, 0.13]} scale={[0.01, 0.006, 0.01]} />
              <mesh geometry={g.dot} material={M.gEye} position={[0.038, 0.015, 0.05]} scale={[0.14, 0.14, 0.14]} />
              <mesh geometry={g.dot} material={M.gEye} position={[-0.038, 0.015, 0.05]} scale={[0.14, 0.14, 0.14]} />
            </group>
          </group>
          {/* wings: folded along the body, or spread and flapping */}
          {[1, -1].map((sd) => (
            <group key={sd} position={[sd * 0.13, 0.38, -0.02]} rotation={[0, -sd * fold, sd * wa]}>
              <mesh geometry={g.dot} material={M.gGrey} castShadow position={[sd * 0.2, 0, 0]} scale={[1.9, 0.12, 1.15]} />
              <mesh geometry={g.dot} material={M.gBlack} position={[sd * 0.39, 0, -0.03]} scale={[0.5, 0.1, 0.8]} />
            </group>
          ))}
        </group>
        {/* legs */}
        {[1, -1].map((sd) => (
          <group key={'l' + sd} position={[sd * 0.05, 0.2, 0.02]} rotation-x={tuck}>
            <mesh geometry={g.cyl} material={M.gOrange} castShadow position={[0, -0.1, 0]} scale={[0.009, 0.2, 0.009]} />
            <mesh geometry={g.box} material={M.gOrange} position={[0, -0.2, 0.025]} scale={[0.055, 0.008, 0.07]} />
          </group>
        ))}
      </group>
    </group>
  );
};

// chip shop fries left on the touchline (S2)
const Fries: React.FC<{at: V3}> = ({at}) => {
  const M = res().mat;
  const g = geo();
  return (
    <group position={[at[0], 0, at[2]]}>
      <mesh geometry={g.cyl} material={M.paper} castShadow position={[0, 0.2, 0]} scale={[0.22, 0.4, 0.22]} />
      {[-0.1, -0.05, 0, 0.05, 0.1, 0.07, -0.07].map((x, i) => (
        <mesh key={i} geometry={g.box} material={M.chipYellow} castShadow position={[x, 0.46 + (i % 3) * 0.03, (i % 2) * 0.04 - 0.02]} rotation-z={(i - 3) * 0.12} scale={[0.035, 0.2, 0.035]} />
      ))}
    </group>
  );
};

// ---------------------------------------------------------------- goal + net
const NET = {W: 7.32, Hh: 2.44, D: 2.0};
interface NetPlane {
  key: string;
  w: number;
  h: number;
  segX: number;
  segY: number;
  pos: V3;
  rot: V3;
  normal: V3; // local outward normal (in goal-local space, +z = away from pitch)
  coord: (lx: number, ly: number) => [number, number]; // plane vertex -> (u,v) impact coords
  plane: 'back' | 'left' | 'right' | 'roof';
}
const PLANES: NetPlane[] = [
  {key: 'back', w: NET.W, h: NET.Hh, segX: 26, segY: 12, pos: [0, NET.Hh / 2, NET.D], rot: [0, 0, 0], normal: [0, 0, 1], coord: (x, y) => [x, y + NET.Hh / 2], plane: 'back'},
  {key: 'right', w: NET.D, h: NET.Hh, segX: 8, segY: 12, pos: [NET.W / 2, NET.Hh / 2, NET.D / 2], rot: [0, -Math.PI / 2, 0], normal: [1, 0, 0], coord: (x, y) => [x, y + NET.Hh / 2], plane: 'right'},
  {key: 'left', w: NET.D, h: NET.Hh, segX: 8, segY: 12, pos: [-NET.W / 2, NET.Hh / 2, NET.D / 2], rot: [0, Math.PI / 2, 0], normal: [-1, 0, 0], coord: (x, y) => [x, y + NET.Hh / 2], plane: 'left'},
];
let ROOF: THREE.PlaneGeometry | null = null;
const roofGeo = () => {
  if (!ROOF) {
    ROOF = new THREE.PlaneGeometry(NET.W, NET.D);
    const uv = ROOF.attributes.uv as THREE.BufferAttribute;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * NET.W) / 0.2, (uv.getY(i) * NET.D) / 0.2);
  }
  return ROOF;
};
const NetMesh: React.FC<{pl: NetPlane; goal: 'N' | 'S'; t: number}> = ({pl, goal, t}) => {
  const M = res().mat;
  const geom = useMemo(() => {
    const gm = new THREE.PlaneGeometry(pl.w, pl.h, pl.segX, pl.segY);
    const uv = gm.attributes.uv as THREE.BufferAttribute;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * pl.w) / 0.2, (uv.getY(i) * pl.h) / 0.2);
    gm.userData.base = Float32Array.from(gm.attributes.position.array as Float32Array);
    return gm;
  }, [pl]);
  const base = geom.userData.base as Float32Array;
  const pos = geom.attributes.position as THREE.BufferAttribute;
  const imps = IMPACTS.filter((i) => i.goal === goal && (i.plane === pl.plane || (i.plane === 'back' && pl.plane === 'back')));
  const arr = pos.array as Float32Array;
  for (let i = 0; i < pos.count; i++) {
    const x = base[i * 3], y = base[i * 3 + 1];
    let d = 0;
    for (const im of imps) {
      const dt = t - im.t0;
      if (dt < 0 || dt > 3) continue;
      const [a, b] = pl.coord(x, y);
      const r = Math.hypot(a - im.u, b - im.v);
      const pocket = Math.exp(-(r * r) / 1.6) * Math.exp(-dt * 2.6) * (0.65 + 0.35 * Math.cos(dt * 13));
      const wave = 0.3 * Math.exp(-dt * 2.2) * Math.exp(-r * 0.45) * Math.cos(dt * 17 - r * 3.4);
      d += im.sign * im.amp * (pocket + wave) * (dt < 0.03 ? dt / 0.03 : 1);
    }
    arr[i * 3 + 2] = d; // displacement along plane normal (local z)
  }
  pos.needsUpdate = true;
  return (
    <mesh geometry={geom} material={M.net} position={pl.pos} rotation={pl.rot} />
  );
};
const Goal: React.FC<{goal: 'N' | 'S'; t: number; shake: number}> = ({goal, t, shake}) => {
  const M = res().mat;
  const g = geo();
  const d = goal === 'N' ? 1 : -1;
  const r = 0.07;
  const rattle = shake > 0 && shake < 1.5 ? 0.012 * Math.exp(-shake * 5) * Math.sin(shake * 52) : 0;
  return (
    <group position={[0, 0, d * 52.5]} rotation-y={goal === 'N' ? Math.PI : 0}>
      {/* local: +z points away from the pitch interior (we rotate N goal so +z is towards -z...) */}
      <group rotation-x={rattle}>
        <mesh material={M.post} castShadow position={[-NET.W / 2, NET.Hh / 2, 0]} scale={[r, NET.Hh, r]} geometry={g.cyl} />
        <mesh material={M.post} castShadow position={[NET.W / 2, NET.Hh / 2, 0]} scale={[r, NET.Hh, r]} geometry={g.cyl} />
        <mesh material={M.post} castShadow position={[0, NET.Hh, 0]} rotation-z={Math.PI / 2} scale={[r, NET.W + 0.14, r]} geometry={g.cyl} />
        {/* back stanchions */}
        <mesh material={M.post} position={[-NET.W / 2, NET.Hh / 2, NET.D]} scale={[0.04, NET.Hh, 0.04]} geometry={g.cyl} />
        <mesh material={M.post} position={[NET.W / 2, NET.Hh / 2, NET.D]} scale={[0.04, NET.Hh, 0.04]} geometry={g.cyl} />
        <mesh material={M.post} position={[0, NET.Hh, NET.D]} rotation-z={Math.PI / 2} scale={[0.03, NET.W, 0.03]} geometry={g.cyl} />
        {PLANES.map((pl) => (
          <NetMesh key={pl.key} pl={pl} goal={goal} t={t} />
        ))}
        {/* roof net (static) */}
        <mesh material={M.net} geometry={roofGeo()} position={[0, NET.Hh, NET.D / 2]} rotation-x={-Math.PI / 2} />
      </group>
    </group>
  );
};

// ---------------------------------------------------------------- stadium
const Stadium: React.FC = () => {
  const r = res();
  const M = r.mat;
  const g = geo();
  const stands = [
    {ry: 0, d: 60, w: 120},
    {ry: Math.PI, d: 60, w: 120},
    {ry: Math.PI / 2, d: 40, w: 160},
    {ry: -Math.PI / 2, d: 40, w: 160},
  ];
  return (
    <group>
      {stands.map((s, i) => (
        <group key={i} rotation-y={s.ry}>
          {/* sloped crowd (tiers) */}
          <mesh geometry={g.plane} material={M.stand} position={[0, 13, s.d + 13]} rotation-x={Math.PI / 4} scale={[s.w, 36, 1]} />
          <mesh geometry={g.box} material={M.boardBack} position={[0, 0.9, s.d]} scale={[s.w, 1.8, 0.4]} />
          {/* roof canopy and back wall */}
          <mesh geometry={g.box} material={M.roof} position={[0, 27.5, s.d + 16]} rotation-x={-0.1} scale={[s.w, 0.9, 26]} />
          <mesh geometry={g.box} material={M.roof} position={[0, 15, s.d + 30]} scale={[s.w, 32, 1]} />
          {/* roof-edge light bar */}
          <mesh geometry={g.box} position={[0, 26.6, s.d + 3.2]} scale={[s.w * 0.9, 0.35, 0.3]}>
            <meshBasicMaterial color="#dfe9ff" toneMapped={false} />
          </mesh>
        </group>
      ))}
      {/* advertising boards */}
      {[-1, 1].map((d) => (
        <mesh key={'bz' + d} geometry={g.plane} material={M.board} position={[0, 0.5, d * 57.5]} rotation-y={d > 0 ? Math.PI : 0} scale={[76, 1.0, 1]} />
      ))}
      {[-1, 1].map((d) => (
        <mesh key={'bx' + d} geometry={g.plane} material={M.board} position={[d * 37.5, 0.5, 0]} rotation-y={d > 0 ? -Math.PI / 2 : Math.PI / 2} scale={[116, 1.0, 1]} />
      ))}
      {/* floodlight towers */}
      {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([sx, sz], i) => {
        const x = sx * 62, z = sz * 78;
        const yaw = Math.atan2(-x, -z);
        return (
          <group key={i} position={[x, 0, z]}>
            <mesh geometry={g.cyl} material={M.roof} position-y={22} scale={[0.7, 44, 0.7]} />
            <group position-y={45} rotation-y={yaw}>
              <mesh geometry={g.box} scale={[11, 7, 0.8]}>
                <meshBasicMaterial map={r.lamp} toneMapped={false} color="#ffffff" />
              </mesh>
              <sprite scale={[46, 46, 1]} position={[0, 0, 1.5]}>
                <spriteMaterial map={r.glow} color="#fff2cc" blending={THREE.AdditiveBlending} depthWrite={false} transparent opacity={0.85} toneMapped={false} />
              </sprite>
            </group>
          </group>
        );
      })}
    </group>
  );
};

// ---------------------------------------------------------------- overlays
const Ring: React.FC<{x: number; z: number; r: number; a: number; c: string}> = ({x, z, r, a, c}) => {
  const rs = res();
  const g = geo();
  return (
    <group position={[x, 0.07, z]}>
      <mesh rotation-x={-Math.PI / 2}>
        <ringGeometry args={[r * 0.93, r, 64]} />
        <meshBasicMaterial color={c} transparent opacity={a} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} geometry={g.plane} scale={[r * 2.15, r * 2.15, 1]}>
        <meshBasicMaterial map={rs.glow} color={c} transparent opacity={a * 0.85} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh position-y={1.9}>
        <cylinderGeometry args={[r * 0.8, r * 0.95, 3.8, 32, 1, true]} />
        <meshBasicMaterial map={rs.gradV} color={c} transparent opacity={a * 0.45} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} />
      </mesh>
    </group>
  );
};

const SegLine: React.FC<{s: FrameState['segs'][number]}> = ({s}) => {
  const rs = res();
  const g = geo();
  const dx = s.b[0] - s.a[0], dz = s.b[2] - s.a[2];
  const L = Math.hypot(dx, dz) * s.p;
  if (L < 0.02) return null;
  const yaw = Math.atan2(dx, dz);
  const mx = s.a[0] + (dx * s.p) / 2, mz = s.a[2] + (dz * s.p) / 2;
  const col = s.c;
  return (
    <group position={[mx, s.a[1], mz]} rotation-y={yaw}>
      <mesh geometry={g.box} scale={[s.w * 0.28, 0.05, L]}>
        <meshBasicMaterial color={'#ffffff'} toneMapped={false} />
      </mesh>
      <mesh geometry={g.plane} rotation-x={-Math.PI / 2} position-y={0.01} scale={[s.w * 2.4, L, 1]}>
        <meshBasicMaterial map={rs.gradH} color={col} transparent opacity={0.95 * s.a_} depthWrite={false} toneMapped={false} />
      </mesh>
      {s.curtain > 0 ? (
        <mesh position-y={0.7}>
          <boxGeometry args={[0.03, 1.4, L]} />
          <meshBasicMaterial map={rs.gradV} color={col} transparent opacity={0.35 * s.curtain} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} />
        </mesh>
      ) : null}
      {/* head node */}
      <mesh position={[0, 0.05, L / 2]} geometry={g.dot} scale={[s.w * 1.4, s.w * 1.4, s.w * 1.4]}>
        <meshBasicMaterial color={col} toneMapped={false} />
      </mesh>
    </group>
  );
};

const arc = (tr: Trail, u: number): V3 => [
  lerp(tr.a[0], tr.b[0], u),
  lerp(tr.a[1], tr.b[1], u) + 4 * tr.h * u * (1 - u),
  lerp(tr.a[2], tr.b[2], u),
];
const DOTS_PER = 44;
const TrailDots: React.FC<{st: number; ghost?: boolean}> = ({st}) => {
  const ref = React.useRef<THREE.InstancedMesh>(null!);
  const headRef = React.useRef<THREE.InstancedMesh>(null!);
  const m4 = useMemo(() => new THREE.Matrix4(), []);
  const q = useMemo(() => new THREE.Quaternion(), []);
  const pos = useMemo(() => new THREE.Vector3(), []);
  const scl = useMemo(() => new THREE.Vector3(), []);
  const dotK = st < 10.5 ? 0.42 : 0.42 + clamp((st - 10.5) / 2.2) * 0.75;
  React.useLayoutEffect(() => {
    if (!ref.current) return;
    let n = 0;
    TRAILS.forEach((tr, i) => {
      for (let j = 0; j < DOTS_PER; j++) {
        const u = j / (DOTS_PER - 1);
        const tt = tr.t0 + u * tr.dur;
        const vis = st >= tt;
        const p = arc(tr, u);
        const fade = clamp((st - tt) * 8);
        const sc = vis ? dotK * fade + 0.01 : 0;
        scl.set(sc, sc, sc);
        pos.set(p[0], p[1], p[2]);
        m4.compose(pos, q, scl);
        ref.current.setMatrixAt(n++, m4);
      }
      // bright head
      const uh = (st - tr.t0) / tr.dur;
      const hv = uh > 0 && uh < 1 && st >= 10.5 ? 1 : 0;
      const hp = arc(tr, clamp(uh));
      scl.set(hv * dotK * 2, hv * dotK * 2, hv * dotK * 2);
      pos.set(hp[0], hp[1], hp[2]);
      m4.compose(pos, q, scl);
      headRef.current.setMatrixAt(i, m4);
    });
    ref.current.instanceMatrix.needsUpdate = true;
    headRef.current.instanceMatrix.needsUpdate = true;
  });
  const g = geo();
  return (
    <>
      <instancedMesh ref={ref} args={[g.dot, undefined, TRAILS.length * DOTS_PER]} frustumCulled={false}>
        <meshBasicMaterial color="#ff2a2a" toneMapped={false} />
      </instancedMesh>
      <instancedMesh ref={headRef} args={[g.dot, undefined, TRAILS.length]} frustumCulled={false}>
        <meshBasicMaterial color="#ffd6d6" toneMapped={false} />
      </instancedMesh>
    </>
  );
};

const Spot: React.FC<{at: V3; a: number}> = ({at, a}) => {
  const rs = res();
  return (
    <group position={[at[0], 0, at[2]]}>
      <mesh position-y={9}>
        <cylinderGeometry args={[0.35, 3.8, 18, 40, 1, true]} />
        <meshBasicMaterial map={rs.gradVFade} color="#fff4dc" transparent opacity={0.09 * a} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} position-y={0.05}>
        <circleGeometry args={[4.2, 48]} />
        <meshBasicMaterial map={rs.glow} color="#fff0c8" transparent opacity={0.32 * a} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
};

// ---------------------------------------------------------------- lights
const Rig: React.FC<{S: FrameState; shake: V3}> = ({S, shake}) => {
  const camera = useThree((st) => st.camera) as THREE.PerspectiveCamera;
  camera.position.set(S.cam.p[0] + shake[0], S.cam.p[1] + shake[1], S.cam.p[2] + shake[2]);
  camera.fov = S.cam.fov;
  camera.near = 0.2;
  camera.far = 400;
  camera.lookAt(S.cam.l[0], S.cam.l[1], S.cam.l[2]);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
  return null;
};

const Lights: React.FC<{S: FrameState}> = ({S}) => {
  const tgt = useMemo(() => new THREE.Object3D(), []);
  const stgt = useMemo(() => new THREE.Object3D(), []);
  const ctgt = useMemo(() => new THREE.Object3D(), []);
  ctgt.position.set(S.cam.l[0], S.cam.l[1], S.cam.l[2]);
  ctgt.updateMatrixWorld();
  tgt.position.set(S.focus[0], 0, S.focus[2]);
  tgt.updateMatrixWorld();
  stgt.position.set(S.light.spotAt[0], 0, S.light.spotAt[2]);
  stgt.updateMatrixWorld();
  const sx = S.focus[0] - 24, sy = 27, sz = S.focus[2] - 17;
  return (
    <>
      <hemisphereLight args={['#9db8e6', '#123a22', 1.05 * S.light.hemi]} />
      <directionalLight position={[S.cam.p[0], S.cam.p[1] + 4, S.cam.p[2]]} target={ctgt} intensity={0.85 * Math.max(S.light.hemi, 0.95)} color="#cfdcff" />
      <primitive object={ctgt} />
      <directionalLight
        castShadow
        position={[sx, sy, sz]}
        target={tgt}
        intensity={3.9 * S.light.dir}
        color="#fff1da"
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-23}
        shadow-camera-right={23}
        shadow-camera-top={23}
        shadow-camera-bottom={-23}
        shadow-camera-near={5}
        shadow-camera-far={90}
        shadow-bias={-0.0004}
        shadow-normalBias={0.04}
      />
      <primitive object={tgt} />
      <primitive object={stgt} />
      {S.light.spot > 0 ? (
        <spotLight position={[S.light.spotAt[0], 17, S.light.spotAt[2]]} target={stgt} angle={0.34} penumbra={0.7} intensity={650 * S.light.spot} distance={50} decay={2} color="#fff0cf" />
      ) : null}
    </>
  );
};

// ---------------------------------------------------------------- scene
export const World: React.FC<{S: FrameState}> = ({S}) => {
  const r = res();
  const g = geo();
  // camera shake from impacts
  let amp = 0;
  for (const e of EVENTS) {
    if (e.k !== 'clang' && e.k !== 'post' && e.k !== 'net') continue;
    const dt = S.t - e.t;
    if (dt >= 0 && dt < 0.5) amp = Math.max(amp, (e.g ?? 1) * 0.11 * Math.exp(-dt * 9));
  }
  const sh: V3 = amp > 0 ? [Math.sin(S.t * 91) * amp, Math.sin(S.t * 77 + 1) * amp, Math.cos(S.t * 83) * amp] : [0, 0, 0];

  // bin wobble helper
  const wobFor = (b: BinS) => {
    let w = 0;
    const dt = S.gkBinShake;
    const isGk = S.sid === 's3' && b.id === 0;
    const isStr = S.sid === 's5' && b.id === 10;
    if (isGk || isStr) {
      if (dt > 0 && dt < 1.6) w = (isStr ? -0.2 : -0.16) * Math.exp(-dt * 4.2) * Math.cos(dt * 30);
    }
    // other bins hit during spray (cosmetic)
    return w;
  };
  const showTrails = S.sid === 's3' && S.st > T3.k1 - 0.1;
  return (
    <>
      <color attach="background" args={['#02060a']} />
      <fogExp2 attach="fog" args={['#050d12', 0.0052]} />
      <Rig S={S} shake={sh} />
      <Lights S={S} />
      {/* pitch */}
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={r.mat.pitch}>
        <planeGeometry args={[88, 125]} />
      </mesh>
      {/* dark run-off ground */}
      <mesh rotation-x={-Math.PI / 2} position-y={-0.02}>
        <planeGeometry args={[400, 400]} />
        <meshBasicMaterial color="#040a07" />
      </mesh>
      <Stadium />
      <Goal goal="N" t={S.t} shake={S.sid === 's3' ? S.shake.N : 0} />
      <Goal goal="S" t={S.t} shake={0} />
      {S.bins.map((b) => (
        <Bin key={'b' + b.id} b={b} wob={0} t={S.t} />
      ))}
      {S.sid === 's2' ? <Fries at={[2.3, 0, 13.4]} /> : null}
      {S.players.map((p) => (p.vis ? <Player key={'p' + p.id} p={p} t={S.t} name={UNITED_NAMES[p.id % 11]} /> : null))}
      {S.ball.vis ? (
        <mesh geometry={g.ball} material={r.mat.ball} castShadow position={S.ball.pos} rotation={S.ball.rot} />
      ) : null}
      {S.rings.map((rg, i) => (
        <Ring key={'r' + i} {...rg} />
      ))}
      {S.segs.map((s, i) => (
        <SegLine key={'s' + i} s={s} />
      ))}
      {showTrails ? <TrailDots st={S.st} /> : null}
      {S.light.spot > 0 ? <Spot at={S.light.spotAt} a={S.light.spot} /> : null}
    </>
  );
};

export {res};
