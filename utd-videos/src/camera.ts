import * as THREE from 'three';
import {Cam, Scene, Tone} from './types';
import {easeInOut, lerp, lerp3} from './util';

const toneShake: Partial<Record<Tone, number>> = {shout: 0.07, excited: 0.035};

function preset(c: Cam, p: number): {pos: number[]; look: number[]; posTo: number[]; lookTo: number[]} {
  const f = c.focus ?? [0, 0];
  const g = c.focusTo ?? f;
  switch (c.preset ?? 'wide') {
    case 'mid':
      return {pos: [f[0], 5, f[1] + 10], look: [f[0], 1.2, f[1]], posTo: [g[0] + 1.5, 4.4, g[1] + 8.2], lookTo: [g[0], 1.2, g[1]]};
    case 'close':
      return {pos: [f[0], 2.4, f[1] + 4.6], look: [f[0], 1.6, f[1]], posTo: [g[0], 2.1, g[1] + 3.5], lookTo: [g[0], 1.6, g[1]]};
    case 'top':
      return {pos: [f[0], 19, f[1] + 3], look: [f[0], 0, f[1]], posTo: [g[0], 16, g[1] + 2.5], lookTo: [g[0], 0, g[1]]};
    case 'low':
      return {pos: [f[0] + 1.2, 0.9, f[1] + 7], look: [f[0], 1.5, f[1]], posTo: [g[0] - 0.6, 1.1, g[1] + 5.5], lookTo: [g[0], 1.5, g[1]]};
    case 'side':
      return {pos: [f[0] + 9, 3, f[1] + 6], look: [f[0], 1.3, f[1]], posTo: [g[0] + 7, 2.6, g[1] + 7.5], lookTo: [g[0], 1.3, g[1]]};
    case 'orbit': {
      const a0 = 0.2, a1 = 1.4;
      return {
        pos: [f[0] + Math.sin(a0) * 9, 5, f[1] + Math.cos(a0) * 9], look: [f[0], 1.3, f[1]],
        posTo: [g[0] + Math.sin(a1) * 9, 4.2, g[1] + Math.cos(a1) * 9], lookTo: [g[0], 1.3, g[1]],
      };
    }
    default:
      return {pos: [f[0], 8.5, f[1] + 14], look: [f[0], 1, f[1] - 2], posTo: [g[0], 7.5, g[1] + 11], lookTo: [g[0], 1, g[1] - 2]};
  }
}

export function cameraAt(scene: Scene, p: number, tSec: number) {
  const c = scene.cam ?? {};
  const base = preset(c, p);
  const pos0 = c.pos ?? base.pos, look0 = c.look ?? base.look;
  const pos1 = c.posTo ?? (c.pos ? c.pos : base.posTo), look1 = c.lookTo ?? (c.look ? c.look : base.lookTo);
  const e = easeInOut(Math.min(1, Math.max(0, p)));
  const pos = lerp3(pos0, pos1, e);
  const look = lerp3(look0, look1, e);
  const sh = (c.shake ?? 0) + (toneShake[scene.tone ?? 'normal'] ?? 0);
  if (sh) {
    pos[0] += Math.sin(tSec * 53) * sh;
    pos[1] += Math.sin(tSec * 61 + 1) * sh;
  }
  const roll = scene.tone === 'laugh' ? Math.sin(tSec * 9) * 0.012 : 0;
  return {pos, look, fov: c.fov ?? 56, roll};
}

export function makeCamera(scene: Scene, p: number, tSec: number, aspect: number) {
  const {pos, look, fov, roll} = cameraAt(scene, p, tSec);
  const cam = new THREE.PerspectiveCamera(fov, aspect, 0.1, 400);
  cam.position.set(...pos);
  cam.lookAt(new THREE.Vector3(...look));
  cam.rotateZ(roll);
  cam.updateMatrixWorld();
  return cam;
}
export {lerp};
