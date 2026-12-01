import cuesJson from './data/cues_old.json';
import newCuesJson from './data/cues.json';

export const FPS = 60;
export const W = 1080;
export const H = 1920;

export type SceneId = 's1' | 's2' | 's3' | 's4' | 's5' | 's6';
export const ORDER: SceneId[] = ['s1', 's2', 's3', 's4', 's5', 's6'];

type Cue = {text: string; start: number; end: number};
const cues = cuesJson as unknown as Record<SceneId, {dur: number; lines: Cue[]}>;

// lead-in before the voice starts, and tail after it ends (seconds)
const CFG: Record<SceneId, {off: number; tail: number}> = {
  s1: {off: 0.2, tail: 0.3},
  s2: {off: 0.25, tail: 0.35},
  s3: {off: 0.25, tail: 0.4},
  s4: {off: 0.25, tail: 0.4},
  s5: {off: 0.25, tail: 1.1},
  s6: {off: 0.85, tail: 1.65},
};

export interface SceneInfo {
  id: SceneId;
  start: number;
  off: number;
  len: number;
  end: number;
}
export const SC = {} as Record<SceneId, SceneInfo>;
let acc = 0;
for (const id of ORDER) {
  const len = CFG[id].off + cues[id].dur + CFG[id].tail;
  SC[id] = {id, start: acc, off: CFG[id].off, len, end: acc + len};
  acc += len;
}
export const TOTAL = acc;


/** voice line i of a scene, in scene-relative seconds */
export const rc = (id: SceneId, i: number) => ({
  start: CFG[id].off + cues[id].lines[i].start,
  end: CFG[id].off + cues[id].lines[i].end,
  text: cues[id].lines[i].text,
});
/** voice line i of a scene, in global seconds */
export const gc = (id: SceneId, i: number) => {
  const c = rc(id, i);
  return {start: SC[id].start + c.start, end: SC[id].start + c.end, text: c.text};
};
export const voiceStart = (id: SceneId) => SC[id].start + CFG[id].off;
export const LINES = ORDER.flatMap((id) => cues[id].lines.map((_, i) => ({id, i, ...gc(id, i)})));

export const sceneAt = (t: number): SceneId => {
  for (let i = ORDER.length - 1; i >= 0; i--) if (t >= SC[ORDER[i]].start - 1e-6) return ORDER[i];
  return 's1';
};

// ---------- small math helpers ----------
export type V3 = [number, number, number];
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const sstep = (a: number, b: number, x: number) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export const sstepper = (a: number, b: number, x: number) => {
  const t = clamp((x - a) / (b - a));
  return t * t * t * (t * (t * 6 - 15) + 10);
};
export const lerp3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const easeOutBack = (x: number) => {
  const c1 = 1.70158, c3 = c1 + 1;
  const t = clamp(x);
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
};
export const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp(x), 3);

// deterministic RNG
export const mulberry = (seed: number) => {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

// ------------------------------------------------------------------ NEW narration timeline (faster, continuous)
// The choreography keeps its original ("animation") clock above; warp() maps real film time -> animation time so every
// beat stays locked to the same sentence even though the narration is faster and has no pauses.
const ncues = newCuesJson as unknown as Record<SceneId, {dur: number; lines: Cue[]}>;
const NCFG: Record<SceneId, {off: number; tail: number}> = {
  s1: {off: 0.15, tail: 0.15},
  s2: {off: 0.1, tail: 0.15},
  s3: {off: 0.1, tail: 0.15},
  s4: {off: 0.1, tail: 0.15},
  s5: {off: 0.1, tail: 0.9},
  s6: {off: 0.65, tail: 1.5},
};
export const NSC = {} as Record<SceneId, SceneInfo>;
let nacc = 0;
for (const id of ORDER) {
  const len = NCFG[id].off + ncues[id].dur + NCFG[id].tail;
  NSC[id] = {id, start: nacc, off: NCFG[id].off, len, end: nacc + len};
  nacc += len;
}
export const NTOTAL = nacc;
export const DURATION = Math.round(NTOTAL * FPS);
export const nVoiceStart = (id: SceneId) => NSC[id].start + NCFG[id].off;
export const NLINES = ORDER.flatMap((id) =>
  ncues[id].lines.map((l, i) => ({id, i, text: l.text, start: NSC[id].start + NCFG[id].off + l.start, end: NSC[id].start + NCFG[id].off + l.end})),
);
const ANCH: [number, number][] = [];
for (const id of ORDER) {
  ANCH.push([NSC[id].start, SC[id].start]);
  ncues[id].lines.forEach((l, i) => {
    ANCH.push([NSC[id].start + NCFG[id].off + l.start, SC[id].start + CFG[id].off + cues[id].lines[i].start]);
    ANCH.push([NSC[id].start + NCFG[id].off + l.end, SC[id].start + CFG[id].off + cues[id].lines[i].end]);
  });
}
ANCH.push([NTOTAL, TOTAL]);
const mapT = (x: number, from: 0 | 1, to: 0 | 1) => {
  if (x <= ANCH[0][from]) return ANCH[0][to] + (x - ANCH[0][from]);
  for (let i = 1; i < ANCH.length; i++) {
    const a = ANCH[i - 1], b = ANCH[i];
    if (x <= b[from]) {
      const d = b[from] - a[from];
      return d < 1e-9 ? b[to] : a[to] + ((x - a[from]) / d) * (b[to] - a[to]);
    }
  }
  return ANCH[ANCH.length - 1][to] + (x - ANCH[ANCH.length - 1][from]);
};
export const warp = (tNew: number) => mapT(tNew, 0, 1);
export const unwarp = (tOld: number) => mapT(tOld, 1, 0);
