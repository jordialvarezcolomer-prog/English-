import {Easing, interpolate} from 'remotion';
export type V3 = [number, number, number];
export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const ease = (v: number) => Easing.inOut(Easing.cubic)(clamp01(v));
export const out = (v: number) => Easing.out(Easing.cubic)(clamp01(v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
/** 0..1 progress of t between a and b */
export const sm = (t: number, a: number, b: number) => ease((t - a) / (b - a));
export const back = (t: number, a: number, d = 0.35) => interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.back(2.2))});
/** deterministic pseudo random in [0,1) */
export const rnd = (seed: number) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
};
