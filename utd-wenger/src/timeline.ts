import cuesJson from './data/cues.json';

export const FPS = 60;
export const W = 1080;
export const H = 1920;
export type V3 = [number, number, number];
export type SceneId = 's1' | 's2' | 's3' | 's4' | 's5';
export const ORDER: SceneId[] = ['s1', 's2', 's3', 's4', 's5'];
const cues = cuesJson as unknown as Record<SceneId, {dur: number; beats: {id: string; start: number}[]}>;
const CFG: Record<SceneId, {off: number; tail: number}> = {
  s1: {off: 0.05, tail: 0.05}, s2: {off: 0.05, tail: 0.05}, s3: {off: 0.05, tail: 0.05}, s4: {off: 0.05, tail: 0.05}, s5: {off: 0.05, tail: 1.3},
};
export const SCENE = {} as Record<SceneId, {start: number; voice: number; end: number}>;
export interface Beat {id: string; scene: SceneId; start: number; end: number; dur: number; idx: number}
export const BEATS: Beat[] = [];
let acc = 0;
for (const sid of ORDER) {
  const c = cues[sid];
  const voice = acc + CFG[sid].off;
  const end = voice + c.dur + CFG[sid].tail;
  SCENE[sid] = {start: acc, voice, end};
  c.beats.forEach((b, i) => {
    const s = i === 0 ? acc : voice + b.start;
    const nxt = i + 1 < c.beats.length ? voice + c.beats[i + 1].start : end;
    BEATS.push({id: b.id, scene: sid, start: s, end: nxt, dur: nxt - s, idx: BEATS.length});
  });
  acc = end;
}
export const TOTAL = acc;
export const DURATION = Math.round(TOTAL * FPS);
export const BEAT: Record<string, Beat> = Object.fromEntries(BEATS.map((b) => [b.id, b]));
export const voiceStart = (sid: SceneId) => SCENE[sid].voice;
export const beatAt = (t: number): Beat => {
  for (let i = BEATS.length - 1; i >= 0; i--) if (t >= BEATS[i].start - 1e-6) return BEATS[i];
  return BEATS[0];
};

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const sstep = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lerp3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const easeOutBack = (x: number) => { const c1 = 1.70158, c3 = c1 + 1; const t = clamp(x); return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
export const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp(x), 3);
export const mulberry = (seed: number) => { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
