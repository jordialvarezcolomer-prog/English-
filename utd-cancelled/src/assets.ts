import * as THREE from 'three';
import {staticFile} from 'remotion';
import {mulberry} from './timeline';

export const mkCanvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
export const tex = (c: HTMLCanvasElement, srgb = true) => { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; };

// ---------------------------------------------------------------- pitch (bright, striped)
const PX = 24, PX0 = 44, PZ0 = 62.5;
export function makePitchTexture() {
  const c = mkCanvas(88 * PX, 125 * PX);
  const g = c.getContext('2d')!;
  const stripe = 7.5;
  for (let i = 0; i * stripe < 125; i++) { g.fillStyle = i % 2 ? '#45b955' : '#3ca94c'; g.fillRect(0, i * stripe * PX, c.width, stripe * PX + 1); }
  const r = mulberry(5);
  for (let i = 0; i < 26; i++) { const x = r() * c.width, y = r() * c.height, rad = 90 + r() * 260; const gr = g.createRadialGradient(x, y, 0, x, y, rad); const dark = r() < 0.5; gr.addColorStop(0, dark ? 'rgba(10,60,20,0.16)' : 'rgba(210,255,170,0.12)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(x - rad, y - rad, rad * 2, rad * 2); }
  for (let i = 0; i < 160000; i++) { const k = r(); g.fillStyle = k < 0.35 ? 'rgba(255,255,255,0.07)' : k < 0.7 ? 'rgba(0,40,0,0.12)' : 'rgba(150,230,100,0.10)'; g.fillRect(r() * c.width, r() * c.height, 1 + r() * 1.6, 4 + r() * 10); }
  const X = (x: number) => (x + PX0) * PX, Z = (z: number) => (z + PZ0) * PX;
  g.strokeStyle = '#f4faf4'; g.lineWidth = 0.15 * PX;
  const rect = (x0: number, z0: number, x1: number, z1: number) => g.strokeRect(X(x0), Z(z0), (x1 - x0) * PX, (z1 - z0) * PX);
  rect(-34, -52.5, 34, 52.5);
  g.beginPath(); g.moveTo(X(-34), Z(0)); g.lineTo(X(34), Z(0)); g.stroke();
  g.beginPath(); g.arc(X(0), Z(0), 9.15 * PX, 0, 7); g.stroke();
  g.fillStyle = '#f4faf4'; g.beginPath(); g.arc(X(0), Z(0), 0.3 * PX, 0, 7); g.fill();
  for (const d of [-1, 1]) {
    const zl = d * 52.5;
    rect(-20.16, d > 0 ? zl - 16.5 : zl, 20.16, d > 0 ? zl : zl + 16.5);
    rect(-9.16, d > 0 ? zl - 5.5 : zl, 9.16, d > 0 ? zl : zl + 5.5);
    const sp = zl - d * 11; g.beginPath(); g.arc(X(0), Z(sp), 0.3 * PX, 0, 7); g.fill();
    const ang = Math.acos(5.5 / 9.15); g.beginPath();
    if (d > 0) g.arc(X(0), Z(sp), 9.15 * PX, -Math.PI / 2 - ang, -Math.PI / 2 + ang); else g.arc(X(0), Z(sp), 9.15 * PX, Math.PI / 2 - ang, Math.PI / 2 + ang);
    g.stroke();
  }
  return tex(c);
}

// ---------------------------------------------------------------- crowd of little fans (red / white), bright like the references
export function makeCrowdTexture() {
  const c = mkCanvas(1024, 512);
  const g = c.getContext('2d')!;
  g.fillStyle = '#7c1518'; g.fillRect(0, 0, 1024, 512);
  const r = mulberry(21);
  const bodies = ['#d2141f', '#d2141f', '#d2141f', '#e8202a', '#f2f2f2', '#f2f2f2', '#c9a227', '#161616', '#b01018'];
  const skins = ['#f1c27d', '#e0ac69', '#c68642', '#8d5524', '#ffdbac', '#f5d0b0'];
  for (let row = 0; row < 24; row++) {
    const y = row * 21 + 6;
    g.fillStyle = row % 2 ? '#8c1a1e' : '#751316'; g.fillRect(0, y + 8, 1024, 16);
    for (let i = 0; i < 64; i++) {
      const x = i * 16 + (row % 2) * 8 + (r() - 0.5) * 2;
      g.fillStyle = bodies[(r() * bodies.length) | 0]; g.fillRect(x, y + 8, 12, 12);
      g.fillStyle = skins[(r() * skins.length) | 0]; g.beginPath(); g.arc(x + 6, y + 5, 4.6, 0, 7); g.fill();
      if (r() < 0.12) { g.fillStyle = '#f2f2f2'; g.fillRect(x + 1, y - 3, 3, 8); } // raised arm / scarf
    }
  }
  const t = tex(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
export function makeBoardTexture() {
  const c = mkCanvas(1024, 64);
  const g = c.getContext('2d')!;
  g.fillStyle = '#0d0d12'; g.fillRect(0, 0, 1024, 64); g.fillStyle = '#e11d28'; g.fillRect(0, 0, 1024, 5);
  g.font = '800 36px "Barlow Condensed", "DejaVu Sans", sans-serif'; g.textBaseline = 'middle';
  const words = ['OLD TRAFFORD', 'THEATRE OF DREAMS', 'OFFICIAL LEAF PARTNER', 'PLEASE DO NOT WAKE', 'PREMIER LEAGUE', 'MANCHESTER UNITED', 'SLOTH FC'];
  let x = 14, i = 0;
  while (x < 1024) { g.fillStyle = i % 3 === 1 ? '#ffd84a' : i % 3 === 2 ? '#ff4b55' : '#ffffff'; const w = words[i % words.length]; g.fillText(w, x, 34); x += g.measureText(w).width + 46; g.fillStyle = '#000'; g.fillRect(x - 28, 28, 8, 8); i++; }
  const t = tex(c); t.wrapS = THREE.RepeatWrapping; return t;
}
export function makeNetTexture() {
  const c = mkCanvas(64, 64); const g = c.getContext('2d')!;
  g.strokeStyle = 'rgba(245,250,245,0.95)'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, 0); g.lineTo(64, 0); g.moveTo(0, 0); g.lineTo(0, 64); g.moveTo(0, 0); g.lineTo(64, 64); g.stroke();
  const t = tex(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
export function makeBallTexture() {
  const c = mkCanvas(256, 128); const g = c.getContext('2d')!;
  g.fillStyle = '#fafaf6'; g.fillRect(0, 0, 256, 128); g.fillStyle = '#17181c';
  for (const [x, y] of [[32, 40], [96, 24], [160, 56], [224, 30], [64, 96], [128, 100], [192, 90], [20, 110], [240, 100], [128, 10]]) {
    g.beginPath(); for (let k = 0; k < 5; k++) { const a = (k / 5) * Math.PI * 2 - Math.PI / 2; const px = x + Math.cos(a) * 15, py = y + Math.sin(a) * 15; k ? g.lineTo(px, py) : g.moveTo(px, py); } g.closePath(); g.fill();
  }
  return tex(c);
}
export function radialTex() {
  const c = mkCanvas(128, 128); const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return tex(c);
}

// shirt back print (name over big number)
const BACK = new Map<string, THREE.CanvasTexture>();
export function backTex(name: string, num: number, color = '#ffffff') {
  const key = name + num + color; let t = BACK.get(key); if (t) return t;
  const c = mkCanvas(256, 320); const g = c.getContext('2d')!;
  g.clearRect(0, 0, 256, 320); g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
  let size = 56; g.font = `800 ${size}px "Barlow Condensed", "DejaVu Sans", sans-serif`;
  while (g.measureText(name).width > 236 && size > 24) { size -= 3; g.font = `800 ${size}px "Barlow Condensed", "DejaVu Sans", sans-serif`; }
  g.fillText(name, 128, 40);
  g.font = '800 230px "Barlow Condensed", "DejaVu Sans", sans-serif'; g.fillText(String(num), 128, 190);
  t = tex(c); BACK.set(key, t); return t;
}

let CHEST_IMG: HTMLImageElement | null = null;
export const loadAssets = () => Promise.all([document.fonts.load('800 96px "Barlow Condensed"').catch(() => null), document.fonts.load('700 38px "Barlow Condensed"').catch(() => null)]).then(() => new Promise<void>((resolve) => {
  const im = new Image(); im.onload = () => { CHEST_IMG = im; resolve(); }; im.onerror = () => resolve(); im.src = staticFile('chest.png');
}));
let CHEST_T: THREE.Texture | null = null;
export const chestTex = () => { if (!CHEST_T && CHEST_IMG) { CHEST_T = new THREE.Texture(CHEST_IMG); CHEST_T.colorSpace = THREE.SRGBColorSpace; CHEST_T.anisotropy = 8; CHEST_T.needsUpdate = true; } return CHEST_T; };

// fine grass micro-detail (used as bump map, tiled many times over the pitch)
export function makeMicroTexture() {
  const c = mkCanvas(256, 256); const g = c.getContext('2d')!;
  g.fillStyle = '#808080'; g.fillRect(0, 0, 256, 256);
  const r = mulberry(77);
  for (let i = 0; i < 5200; i++) { const v = 90 + ((r() * 150) | 0); g.strokeStyle = `rgb(${v},${v},${v})`; g.lineWidth = 1 + r() * 1.4; const x = r() * 256, y = r() * 256, a = (r() - 0.5) * 1.2 - Math.PI / 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * (6 + r() * 12), y + Math.sin(a) * (6 + r() * 12)); g.stroke(); }
  return tex(c, false);
}

export function lampTex() {
  const c = mkCanvas(128, 96); const g = c.getContext('2d')!;
  g.fillStyle = '#20242b'; g.fillRect(0, 0, 128, 96);
  for (let y = 0; y < 6; y++) for (let x = 0; x < 8; x++) { g.fillStyle = '#fffbe8'; g.beginPath(); g.arc(8 + x * 16, 8 + y * 16, 6, 0, 7); g.fill(); }
  return tex(c);
}

const LAB = new Map<string, THREE.CanvasTexture>();
export function labelTex(text: string, color: string) {
  const k = text + color; let t = LAB.get(k); if (t) return t;
  const c = mkCanvas(256, 150); const g = c.getContext('2d')!; g.fillStyle = color; g.fillRect(0, 0, 256, 150); g.strokeStyle = '#fff'; g.lineWidth = 8; g.strokeRect(6, 6, 244, 138);
  g.fillStyle = '#fff'; let fs = 100; g.font = `800 ${fs}px "Barlow Condensed", "DejaVu Sans", sans-serif`; while (g.measureText(text).width > 228 && fs > 24) { fs -= 4; g.font = `800 ${fs}px "Barlow Condensed", "DejaVu Sans", sans-serif`; } g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 80);
  t = tex(c); LAB.set(k, t); return t;
}

export function stripeTex() {
  const c = mkCanvas(96, 8); const g = c.getContext('2d')!;
  for (let i = 0; i < 12; i++) { g.fillStyle = i % 2 ? '#f6f9fc' : '#7cc4f2'; g.fillRect(i * 8, 0, 8, 8); }
  const t = tex(c); t.wrapS = THREE.RepeatWrapping; return t;
}
let PLATE_T: THREE.CanvasTexture | null = null;
export function plateTex() {
  if (PLATE_T) return PLATE_T;
  const c = mkCanvas(256, 256); const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(100, 100, 10, 128, 128, 124); gr.addColorStop(0, '#f4f6fa'); gr.addColorStop(1, '#8e97a6');
  g.fillStyle = gr; g.beginPath(); g.arc(128, 128, 122, 0, 7); g.fill(); g.strokeStyle = '#5c6575'; g.lineWidth = 8; g.stroke();
  g.fillStyle = '#273244'; g.textAlign = 'center'; g.font = '800 54px "Barlow Condensed", "DejaVu Sans", sans-serif'; g.fillText('RUNNERS-', 128, 120); g.fillText('UP', 128, 172);
  PLATE_T = tex(c); return PLATE_T;
}

const BAN = new Map<string, THREE.CanvasTexture>();
export function bannerTex(text: string, bg: string, fg: string) {
  const k = text + bg + fg; let t = BAN.get(k); if (t) return t;
  const c = mkCanvas(512, 256); const g = c.getContext('2d')!;
  g.fillStyle = bg; g.fillRect(0, 0, 512, 256); g.strokeStyle = fg; g.lineWidth = 10; g.strokeRect(10, 10, 492, 236);
  const words = text.split(' '); const lines = words.length > 2 ? [words.slice(0, Math.ceil(words.length / 2)).join(' '), words.slice(Math.ceil(words.length / 2)).join(' ')] : [text];
  g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  let fs = lines.length > 1 ? 104 : 120; const fit = () => g.font = `800 ${fs}px "Barlow Condensed", "DejaVu Sans", sans-serif`; fit();
  while (Math.max(...lines.map((l) => g.measureText(l).width)) > 456 && fs > 30) { fs -= 4; fit(); }
  lines.forEach((l, i) => g.fillText(l, 256, 128 + (i - (lines.length - 1) / 2) * fs * 1.0));
  t = tex(c); BAN.set(k, t); return t;
}
