import * as THREE from 'three';
import {rnd} from './math';

const cache = new Map<string, THREE.CanvasTexture>();
export const canvasTex = (key: string, w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, color = true) => {
  let t = cache.get(key);
  if (!t) {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    draw(c.getContext('2d')!);
    t = new THREE.CanvasTexture(c);
    if (color) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 16;
    cache.set(key, t);
  }
  return t;
};
/** soft radial dot, used for contact shadows, glows, smoke */
export const radial = (key = 'radial') => canvasTex(key, 128, 128, (g) => {
  const gr = g.createRadialGradient(64, 64, 2, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.55, 'rgba(255,255,255,0.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
});
export const speckle = (g: CanvasRenderingContext2D, w: number, h: number, n: number, colors: string[], size: number, seed: number) => {
  for (let i = 0; i < n; i++) {
    g.fillStyle = colors[i % colors.length];
    g.fillRect(rnd(seed + i) * w, rnd(seed + i * 1.37 + 9) * h, size, size * (1 + rnd(i) * 1.5));
  }
};
export const textTex = (text: string, o: {color?: string; bg?: string; border?: string} = {}) => {
  const {color = '#fff', bg = 'rgba(8,12,24,0.88)', border = '#ffc93c'} = o;
  const key = 'txt' + text + color + bg + border;
  const probe = document.createElement('canvas').getContext('2d')!;
  probe.font = '900 92px Montserrat';
  const w = Math.ceil(probe.measureText(text).width) + 90;
  const t = canvasTex(key, w, 160, (g) => {
    g.fillStyle = bg; g.strokeStyle = border; g.lineWidth = 8;
    g.beginPath(); g.roundRect(6, 6, w - 12, 148, 36); g.fill(); g.stroke();
    g.fillStyle = color; g.font = '900 92px Montserrat'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, w / 2, 86);
  });
  return {tex: t, aspect: w / 160};
};
