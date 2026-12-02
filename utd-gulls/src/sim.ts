import {SC, rc, sceneAt, clamp, lerp, lerp3, sstep, sstepper, mulberry, V3, SceneId, TOTAL} from './timeline';

// ------------------------------------------------------------------ types
export interface PlayerS {
  id: number;
  kit: 'red' | 'gk' | 'cut';
  pos: V3;
  ry: number;
  run: number;
  phase: number;
  kick: number; // -1 none, else 0..1 progress (impact at ~0.5)
  lean: number;
  kneel: number;
  arms: number; // hands on head
  raise: number; // arms overhead
  jump: number;
  bike: number; // -1 none else 0..1
  gest: number; // 1 point, 2 hips
  head: number; // head pitch
  vis: boolean;
}
export interface BinS {
  id: number;
  pos: V3;
  ry: number;
  tx: number;
  tz: number;
  hero: boolean;
  lift: number;
  flap: number;
  vis: boolean;
}
export interface Cam {
  p: V3;
  l: V3;
  fov: number;
}
export interface Impact {
  goal: 'N' | 'S';
  plane: 'back' | 'left' | 'right';
  u: number; // horizontal coord in plane (m, from plane centre)
  v: number; // height (m)
  t0: number;
  amp: number;
  sign: number;
}
export interface Trail {
  a: V3;
  b: V3;
  h: number;
  t0: number; // scene-relative
  dur: number;
  color: number; // 0 red 1 yellow
}
export interface Ring {x: number; z: number; r: number; a: number; c: string}
export interface Seg {a: V3; b: V3; p: number; c: string; w: number; a_: number; curtain: number}
export interface FrameState {
  t: number;
  sid: SceneId;
  st: number;
  players: PlayerS[];
  bins: BinS[];
  ball: {pos: V3; rot: V3; vis: boolean};
  cam: Cam;
  focus: V3;
  light: {dir: number; hemi: number; spot: number; spotAt: V3};
  rings: Ring[];
  segs: Seg[];
  trails: Trail[];
  trailT: number;
  shake: {N: number; S: number; cam: number};
  gkBinShake: number;
  flash: number;
  rewind: number;
  ghost: boolean;
}

// ------------------------------------------------------------------ formation helpers
export const FX = [-6.9, -2.3, 2.3, 6.9];
export const unitedForm = (zb: number): V3[] => [
  [0, 0, zb - 8],
  ...FX.map((x) => [x, 0, zb] as V3),
  ...FX.map((x) => [x, 0, zb + 5] as V3),
  [-2.6, 0, zb + 10],
  [2.6, 0, zb + 10],
];
export const binsForm = (zb: number): V3[] => [
  [0, 0, zb + 8],
  ...FX.map((x) => [x, 0, zb] as V3),
  ...FX.map((x) => [x, 0, zb - 5] as V3),
  [-2.6, 0, zb - 10],
  [2.6, 0, zb - 10],
];
export const HERO_BIN = 3;
export const BIN_SCALE = 1.35;
export const PL_SCALE = 1.12;
export const BALL_R = 0.24;

const face = (a: V3, b: V3) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const mk = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({
  id, kit: id === 0 ? 'gk' : 'red', pos, ry, run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0,
  jump: 0, bike: -1, gest: 0, head: 0, vis: true, ...o,
});
const mkBin = (id: number, pos: V3, ry: number): BinS => ({id, pos, ry, tx: 0, tz: 0, hero: id === HERO_BIN, lift: 0, flap: 0, vis: true});
/** seagull leaves its spot and flies away; returns the beak position (where a stolen ball is carried), or null before take-off. */
function gullFly(b: BinS, st: number, t0: number, dur: number, to: V3, restore = 999): V3 | null {
  if (st < t0) return null;
  const home: V3 = [...b.pos] as V3;
  const dx = to[0] - home[0], dz = to[2] - home[2];
  const L = Math.hypot(dx, dz) || 1;
  const d: [number, number] = [dx / L, dz / L];
  if (st >= restore) return null;
  if (st >= t0 + dur) { b.vis = false; return [to[0] + d[0] * 0.95, to[1] + 1.3, to[2] + d[1] * 0.95]; }
  const u = (st - t0) / dur;
  const e = u * u * (3 - 2 * u);
  const p: V3 = [lerp(home[0], to[0], e), lerp(home[1], to[1], e) + 0.0, lerp(home[2], to[2], e)];
  b.pos = p;
  b.ry = Math.atan2(dx, dz);
  b.flap = 1;
  return [p[0] + d[0] * 0.95, p[1] + 1.3, p[2] + d[1] * 0.95];
}
function gullHop(b: BinS, st: number, t0: number, dur: number, h = 1.1) {
  if (st < t0 || st > t0 + dur) return;
  const u = (st - t0) / dur;
  b.lift = h * Math.sin(Math.PI * u);
  b.flap = 1;
}

// ------------------------------------------------------------------ camera
const cr = (p0: number, p1: number, p2: number, p3: number, t: number) =>
  0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);
const camVec = (c: Cam) => [...c.p, ...c.l, c.fov];
export const camPath = (keys: Cam[], u: number): Cam => {
  const n = keys.length;
  if (n === 1) return keys[0];
  const f = clamp(u) * (n - 1);
  const i = Math.min(n - 2, Math.floor(f));
  const t = f - i;
  const A = camVec(keys[Math.max(0, i - 1)]);
  const B = camVec(keys[i]);
  const C = camVec(keys[i + 1]);
  const D = camVec(keys[Math.min(n - 1, i + 2)]);
  const o = B.map((_, k) => cr(A[k], B[k], C[k], D[k], t));
  return {p: [o[0], o[1], o[2]], l: [o[3], o[4], o[5]], fov: o[6]};
};
const C = (p: V3, l: V3, fov: number): Cam => ({p, l, fov});
/** scene-relative cut: returns cam if st in [t0,t1) */
const inRange = (st: number, t0: number, t1: number) => st >= t0 && st < t1;
const ush = (st: number, t0: number, t1: number, ease = 0.6) => {
  const u = clamp((st - t0) / (t1 - t0));
  return lerp(u, sstepper(0, 1, u), ease);
};

// ------------------------------------------------------------------ ball
interface BSeg {t0: number; t1: number; a: V3; b: V3; h: number}
export const ballOn = (segs: BSeg[], st: number): V3 => {
  if (st <= segs[0].t0) return segs[0].a;
  for (const s of segs) {
    if (st >= s.t0 && st < s.t1) {
      const u = (st - s.t0) / (s.t1 - s.t0);
      return [lerp(s.a[0], s.b[0], u), lerp(s.a[1], s.b[1], u) + 4 * s.h * u * (1 - u), lerp(s.a[2], s.b[2], u)];
    }
  }
  return segs[segs.length - 1].b;
};
const spin = (p: V3): V3 => [p[2] / BALL_R, 0.4, -p[0] / BALL_R];

// ------------------------------------------------------------------ key times (scene-relative seconds) shared with audio
export const T3 = {ko: 0.6, k1: 3.45, h1: 4.15, k2: 5.1, h2: 5.85, kc3: 6.0, k3: 6.55, kc4: 7.35, k4: 7.85, kc5: 8.85, k5: 9.35, spray0: 10.5, spraySpacing: 0.096};
export const binsGoal = (): V3[] => [[0, 0, 51], ...FX.map((x) => [x, 0, 47.5] as V3), ...FX.map((x) => [x, 0, 44] as V3), [-2.6, 0, 40.5], [2.6, 0, 40.5]];

// 30 shots for S3 --------------------------------------------------
const mkTrails = (): Trail[] => {
  const T: Trail[] = [
    {a: [0.1, 0.24, 31.7], b: [0.1, 0.9, 50.2], h: 0.5, t0: T3.k1, dur: T3.h1 - T3.k1, color: 0},
    {a: [4.5, 0.24, 31.8], b: [3.66, 1.25, 52.5], h: 0.5, t0: T3.k2, dur: T3.h2 - T3.k2, color: 0},
    {a: [-9.8, 1.15, 40.5], b: [-6.9, 2.35, 47.1], h: 0.4, t0: T3.k3, dur: 0.5, color: 0},
    {a: [9.8, 1.85, 41.5], b: [6.95, 1.0, 43.5], h: 0.2, t0: T3.k4, dur: 0.3, color: 0},
    {a: [0.2, 2.0, 36.5], b: [-2.3, 2.45, 47.2], h: 1.0, t0: T3.k5, dur: 0.6, color: 0},
  ];
  const r = mulberry(7);
  for (let i = 0; i < 25; i++) {
    const ax = (r() - 0.5) * 26;
    const az = 27 + r() * 11;
    const kind = r();
    let b: V3;
    let h = 0.4 + r() * 1.5;
    if (kind < 0.36) b = [(r() - 0.5) * 12, 5 + r() * 8, 57 + r() * 7]; // over
    else if (kind < 0.7) { // wide
      const s = r() < 0.5 ? -1 : 1;
      b = [s * (5.2 + r() * 11), 0.6 + r() * 3, 53 + r() * 6];
      h = 0.2 + r();
    } else if (kind < 0.85) { b = [(r() - 0.5) * 0.8, 0.9, 50.2]; h = 0.3; } // bin
    else { const s = r() < 0.5 ? -1 : 1; b = [s * 3.66, 1.2, 52.5]; h = 0.3; } // post
    const dur = 0.5 + r() * 0.35;
    T.push({a: [ax, 0.24, az], b, h, t0: T3.spray0 + i * T3.spraySpacing, dur, color: 0});
  }
  return T;
};
export const TRAILS = mkTrails();

// ------------------------------------------------------------------ audio / event list (global seconds)
export interface Ev {t: number; k: string; g?: number}
export const EVENTS: Ev[] = [];
{
  const g = (id: SceneId, st: number) => SC[id].start + st;
  const E = (id: SceneId, st: number, k: string, gn = 1) => EVENTS.push({t: g(id, st), k, g: gn});
  // S1
  E('s1', 0.0, 'whoosh', 0.8);
  E('s1', 4.9, 'whoosh', 0.7);
  E('s1', 6.85, 'whoosh', 0.9);
  E('s1', 7.84, 'whoosh', 0.7);
  E('s1', rc('s1', 4).start + 0.55, 'pop', 0.7);
  E('s1', rc('s1', 4).start + 1.35, 'pop', 0.7);
  E('s1', rc('s1', 4).start + 2.3, 'pop', 0.7);
  // S2
  E('s2', 0.3, 'whoosh', 1.0);
  E('s2', 0.32, 'stinger', 0.9);
  E('s2', 2.9, 'whoosh', 0.8);
  E('s2', 3.7, 'ring', 0.9);
  E('s2', 4.15, 'pop', 0.8);
  // S3
  E('s3', 0, 'whoosh', 0.6);
  E('s3', T3.ko, 'kick', 0.7);
  E('s3', 1.05, 'whoosh', 0.5);
  E('s3', 2.75, 'whoosh', 0.5);
  E('s3', T3.k1, 'kick', 1);
  E('s3', T3.h1, 'squawk', 1);
  E('s3', T3.h1 + 0.05, 'flap', 0.9);
  E('s3', T3.h1 + 0.45, 'groan', 0.5);
  E('s3', 4.45, 'whoosh', 0.5);
  E('s3', T3.k2, 'kick', 1);
  E('s3', T3.h2, 'post', 1);
  E('s3', T3.h2 + 0.05, 'squawk', 0.9);
  E('s3', T3.h2 + 0.35, 'groan', 0.5);
  E('s3', 6.15, 'whoosh', 0.5);
  E('s3', T3.k3, 'kick', 1);
  E('s3', T3.k3 + 0.5, 'squawk', 0.9);
  E('s3', T3.k3 + 0.55, 'flap', 0.9);
  E('s3', T3.k3 + 0.95, 'groan', 0.5);
  E('s3', 7.45, 'whoosh', 0.5);
  E('s3', T3.k4, 'header', 1);
  E('s3', T3.k4 + 0.3, 'squawk', 0.8);
  E('s3', T3.k4 + 0.6, 'groan', 0.5);
  E('s3', 8.55, 'whoosh', 0.5);
  E('s3', T3.k5, 'kick', 1.1);
  E('s3', T3.k5 + 0.6, 'squawk', 1.0);
  E('s3', T3.k5 + 0.65, 'flap', 1.0);
  E('s3', T3.k5 + 1.3, 'groan', 0.7);
  E('s3', T3.spray0 - 0.1, 'whoosh', 0.9);
  TRAILS.slice(5).forEach((tr, i) => {
    E('s3', tr.t0, 'kick', 0.32);
    if (Math.abs(tr.b[2] - 50.2) < 0.01 && i % 2 === 0) E('s3', tr.t0 + tr.dur, 'squawk', 0.35);
    else if (Math.abs(tr.b[0]) === 3.66) E('s3', tr.t0 + tr.dur, 'post', 0.4);
    if (i % 3 === 0) E('s3', tr.t0 + 0.05, 'tick', 0.5);
  });
  E('s3', 12.9, 'groan', 1.0);
  E('s3', 13.2, 'pop', 0.8);
  // S4
  E('s4', 0, 'whoosh', 0.7);
  E('s4', 1.3, 'linedraw', 0.8);
  E('s4', 2.9, 'pop', 0.8);
  E('s4', 4.75, 'whoosh', 0.9);
  E('s4', 5.2, 'linedraw', 0.8);
  E('s4', 7.7, 'pop', 0.8);
  E('s4', 8.9, 'linedraw', 0.8);
  E('s4', 9.7, 'pop', 0.9);
  // S5
  E('s5', 0, 'whoosh', 0.7);
  E('s5', 0.3, 'riser', 1.0);
  E('s5', 2.45, 'whoosh', 0.7);
  E('s5', 3.4, 'kick', 0.45);
  E('s5', 4.9, 'whoosh', 0.6);
  E('s5', 5.7, 'flap', 1.0);
  E('s5', 5.78, 'squawk', 1.0);
  E('s5', 7.0, 'kick', 1.35);
  E('s5', 7.06, 'squawk', 1.3);
  E('s5', 7.1, 'flap', 1.0);
  E('s5', 7.3, 'slowmo', 1.0);
  E('s5', 9.45, 'net', 1.1);
  E('s5', 9.7, 'groan', 1.1);
  E('s5', 9.95, 'stinger', 0.9);
  E('s5', 10.0, 'pop', 0.9);
  // S6
  E('s6', 0.0, 'whistle', 1.0);
  E('s6', 0.9, 'groan', 0.8);
  E('s6', rc('s6', 1).start + 0.1, 'stinger', 0.9);
  E('s6', rc('s6', 1).start + 0.12, 'pop', 0.8);
  E('s6', SC.s6.len - 1.0, 'rewind', 1.0);
  EVENTS.sort((a, b) => a.t - b.t);
}

// ------------------------------------------------------------------ net impacts
export const IMPACTS: Impact[] = [];
{
  const sN = SC.s3.start;
  // side-netting hit by the 'wide' header (right side of the N goal, ball comes from the pitch side)
  void sN;
  const s5 = SC.s5.start;
  IMPACTS.push({goal: 'S', plane: 'back', u: 0.0, v: 0.3, t0: s5 + 9.45, amp: 1.0, sign: 1});
}

// score-line timeline for the HUD
export const OWN_GOAL_T = SC.s5.start + 9.45;

// ------------------------------------------------------------------ shared defaults
const baseState = (t: number, sid: SceneId): FrameState => ({
  t, sid, st: t - SC[sid].start,
  players: unitedForm(-16).map((p, i) => mk(i, p, 0)),
  bins: binsForm(16).map((p, i) => mkBin(i, p, Math.PI)),
  ball: {pos: [0, BALL_R, 0], rot: [0, 0, 0], vis: true},
  cam: C([0, 10, -30], [0, 1, 0], 50),
  focus: [0, 0, 0],
  light: {dir: 1, hemi: 1, spot: 0, spotAt: [0, 0, 0]},
  rings: [], segs: [], trails: [], trailT: 0,
  shake: {N: 0, S: 0, cam: 0}, gkBinShake: 0, flash: 0, rewind: 0, ghost: false,
});

const idleSway = (p: PlayerS, st: number): PlayerS => p; // sway is applied in the renderer from time

// ------------------------------------------------------------------ S1
function s1(t: number, st: number): FrameState {
  const S = baseState(t, 's1');
  const U = unitedForm(-16);
  const B = binsForm(16);
  S.players = U.map((p, i) => mk(i, p, 0));
  S.bins = B.map((p, i) => mkBin(i, p, Math.PI));
  S.ball.pos = [0, BALL_R, 0];
  S.focus = [0, 0, 0];
  const heroB = 10;
  const t_c2 = 4.9, t_c2b = rc('s1', 3).start - 0.1, t_c3 = rc('s1', 4).start - 0.35;
  if (st < t_c2) {
    S.cam = camPath([
      C([-23, 15, -37], [0, 1, 4], 52),
      C([-9, 11, -33], [0, 1, 2], 50),
      C([8, 8.5, -27.5], [0, 1.4, 4], 46),
      C([17, 6.5, -21], [0, 1.4, 6], 44),
    ], ush(st, 0, t_c2, 0.5));
  } else if (st < t_c2b) {
    const u = ush(st, t_c2, t_c2b, 0.2);
    S.cam = C([lerp(-3, 2, u), lerp(31, 27, u), -30], [0, 0.5, -14.5], 50);
  } else if (st < t_c3) {
    const u = ush(st, t_c2b, t_c3, 0.2);
    S.cam = C([lerp(3, -2, u), lerp(31, 27, u), 30], [0, 0.5, 14.5], 50);
  } else {
    S.cam = camPath([
      C([-1.0, 4.4, -2.8], [2.6, 0.9, 6], 46),
      C([4.9, 2.0, 0.2], [2.6, 1.15, 6], 41),
    ], ush(st, t_c3, SC.s1.len, 0.8));
  }
  S.focus = st < t_c3 ? [0, 0, 2] : [2.6, 0, 6];
  void heroB;
  return S;
}

// ------------------------------------------------------------------ S2
function s2(t: number, st: number): FrameState {
  const S = baseState(t, 's2');
  const tc = 2.9;
  S.focus = [0, 0, 4];
  if (st < tc) {
    S.cam = camPath([C([-4.2, 1.9, 1.5], [0.6, 1.5, -9.0], 46), C([-2.2, 2.0, 0.2], [0.8, 1.5, -9.0], 44)], ush(st, 0, tc, 0.5));
  } else {
    S.cam = camPath([
      C([9, 6.5, 1.5], [2.3, 1.0, 14], 46),
      C([6.2, 3.2, 6.3], [2.3, 0.95, 15], 40),
      C([4.5, 1.9, 9.0], [2.3, 1.0, 16], 34),
    ], ush(st, tc, SC.s2.len, 0.7));
    S.focus = [2.3, 0, 12];
  }
  const ringA = sstep(3.55, 4.1, st);
  if (ringA > 0) {
    const pul = 1 + 0.06 * Math.sin(st * 6);
    S.rings.push({x: 2.3, z: 16, r: 1.25 * pul * (0.6 + 0.4 * ringA), a: ringA, c: '#2f8bff'});
  }
  return S;
}

// ------------------------------------------------------------------ S3
const S3_IDLE: V3[] = [
  [0, 0, -30], [-9, 0, 26], [-3.5, 0, 23.5], [3.5, 0, 23.5], [9, 0, 26], [-12, 0, 31], [-7.5, 0, 29],
  [7.5, 0, 29], [12, 0, 31], [-1.5, 0, 26.5], [6.8, 0, 26],
];
function runUp(st: number, kt: number, from: V3, to: V3, dur = 0.65) {
  const u = sstep(kt - dur, kt - 0.06, st);
  const pos = lerp3(from, to, u);
  const run = st < kt - 0.06 ? 1 : clamp(1 - (st - (kt - 0.06)) * 2.5);
  const k = (st - (kt - 0.3)) / 0.6;
  return {pos, run, kick: k >= 0 && k <= 1 ? k : -1};
}
function s3(t: number, st: number): FrameState {
  const S = baseState(t, 's3');
  S.bins = binsGoal().map((p, i) => mkBin(i, p, Math.PI));
  const G = (p: V3) => face(p, [0, 0, 52.5]);
  S.players = S3_IDLE.map((p, i) => mk(i, p, G(p)));
  S.focus = [0, 0, 36];
  const balls: BSeg[] = [];
  const R = BALL_R;
  S.trails = TRAILS;
  S.trailT = st;
  S.shake.N = st - T3.h2;
  S.gkBinShake = st - T3.h1;

  if (st < 2.75) {
    // ---- kick-off and run up the pitch
    const KO = unitedForm(-12);
    const adv = st > T3.ko ? (st - T3.ko) * 8 : 0;
    S.players = KO.map((p, i) => {
      let q: V3 = [p[0], 0, p[2] + adv];
      if (i === 9) q = [-0.7, 0, -0.9 + adv];
      if (i === 10) q = [1.0, 0, -0.7 + adv * 0.8];
      return mk(i, q, 0, {run: st > T3.ko ? 1 : 0, phase: st * 13 + i * 1.7});
    });
    S.players[0] = mk(0, [0, 0, -22], 0);
    const p9 = S.players[9];
    const p10 = S.players[10];
    const k = (st - (T3.ko - 0.3)) / 0.6;
    if (k >= 0 && k <= 1) { p10.kick = k; p10.run = 0; p10.pos = [1.0, 0, -0.7]; p10.ry = face(p10.pos, [0, 0, 0]); }
    balls.push({t0: 0, t1: T3.ko, a: [0, R, 0], b: [0, R, 0], h: 0});
    balls.push({t0: T3.ko, t1: T3.ko + 0.35, a: [0, R, 0], b: [-0.6, R, -0.2], h: 0});
    S.ball.pos = ballOn(balls, st);
    if (st >= T3.ko + 0.35) S.ball.pos = [p9.pos[0] + 0.1 + 0.1 * Math.sin(st * 13), R, p9.pos[2] + 1.0 + 0.3 * Math.sin(st * 13)];
    S.focus = [0, 0, 6 + adv * 0.5];
    if (st < 1.05) S.cam = C(lerp3([-8.5, 1.9, -6.5], [-7, 1.6, -5.2], st / 1.05), [0, 0.9, 0.5], 46);
    else {
      const z9 = -0.9 + 8 * (st - T3.ko);
      const u = ush(st, 1.05, 2.75, 0.2);
      S.cam = C([lerp(-5.5, -3.5, u), lerp(2.1, 1.8, u), z9 - 7.5], [0.4, 1.0, z9 + 3.5], 48);
    }
    S.ball.rot = spin(S.ball.pos);
    return S;
  }

  // ---- shooters
  const sh1 = runUp(st, T3.k1, [-1.5, 0, 26.5], [0.0, 0, 30.5]);
  S.players[9] = mk(9, sh1.pos, 0, {run: sh1.run, kick: sh1.kick, phase: st * 12, lean: 0.12});
  if (st > T3.k1 + 0.5) S.players[9].run = 0;
  const sh2 = runUp(st, T3.k2, [6.8, 0, 26], [4.6, 0, 30.5]);
  S.players[10] = mk(10, sh2.pos, 0, {run: sh2.run, kick: sh2.kick, phase: st * 12, lean: 0.12});
  // volleyer (P5, wide left)
  const vk = (st - (T3.k3 - 0.28)) / 0.5;
  S.players[5] = mk(5, [-9.8, 0, 40.5], face([-9.8, 0, 40.5], [0, 0, 52]), {
    kick: vk >= 0 && vk <= 1 ? vk : -1, lean: vk >= 0 && vk <= 1 ? -0.3 : 0,
    jump: 0.3 * Math.sin(Math.PI * clamp((st - (T3.k3 - 0.4)) / 0.8)),
  });
  // header (P8, wide right)
  const hu = clamp((st - (T3.k4 - 0.35)) / 0.7);
  S.players[8] = mk(8, [9.8, 0, 41.5], face([9.8, 0, 41.5], [4.6, 0, 53]), {
    jump: 0.55 * Math.sin(Math.PI * hu), lean: -0.2 + 0.55 * sstep(0.35, 0.55, hu) * (1 - sstep(0.6, 1, hu)), head: 0.4 * sstep(0.4, 0.55, hu),
  });
  // bicycle (P10 reused after beat 2)
  if (st > 8.3) {
    const bu = clamp((st - 8.95) / 0.8);
    S.players[10] = mk(10, [0.2, 0, 35.5], 0, {bike: st > 8.95 ? bu : -1});
  }
  // facing for runners
  S.players[9].ry = face(S.players[9].pos, [0.1, 0, 50.5]);
  if (st < 8.3) S.players[10].ry = face(S.players[10].pos, [3.66, 0, 52.5]);

  // ---- ball path
  balls.push({t0: 2.75, t1: T3.k1, a: [0.1, R, 31.7], b: [0.1, R, 31.7], h: 0});
  balls.push({t0: T3.k1, t1: T3.h1, a: [0.1, R, 31.7], b: [0.1, 0.9, 50.2], h: 0.5});
  balls.push({t0: T3.h1, t1: T3.k2, a: [4.5, R, 31.8], b: [4.5, R, 31.8], h: 0});
  balls.push({t0: T3.k2, t1: T3.h2, a: [4.5, R, 31.8], b: [3.66, 1.25, 52.5], h: 0.5});
  balls.push({t0: T3.h2, t1: 6.15, a: [3.66, 1.25, 52.5], b: [8.6, 1.6, 47.5], h: 0.4});
  balls.push({t0: 6.15, t1: T3.k3, a: [3.0, 2.8, 37.5], b: [-9.8, 1.15, 40.5], h: 0.3});
  balls.push({t0: T3.k3, t1: T3.k3 + 0.5, a: [-9.8, 1.15, 40.5], b: [-6.9, 2.35, 47.1], h: 0.4});
  balls.push({t0: T3.k3 + 0.5, t1: 7.45, a: [-6.9, 2.35, 47.1], b: [-6.9, 2.35, 47.1], h: 0});
  balls.push({t0: 7.45, t1: T3.k4, a: [-1.0, 3.2, 38.5], b: [9.8, 1.85, 41.5], h: 0.3});
  balls.push({t0: T3.k4, t1: T3.k4 + 0.3, a: [9.8, 1.85, 41.5], b: [6.95, 1.0, 43.5], h: 0.2});
  balls.push({t0: T3.k4 + 0.3, t1: T3.k4 + 0.7, a: [6.95, 1.0, 43.5], b: [6.4, R, 42.2], h: 0.35});
  balls.push({t0: T3.k4 + 0.7, t1: 8.55, a: [6.4, R, 42.2], b: [6.4, R, 42.2], h: 0});
  balls.push({t0: 8.55, t1: T3.k5, a: [-7.0, 3.0, 34.0], b: [0.2, 2.0, 36.5], h: 0.3});
  balls.push({t0: T3.k5, t1: T3.k5 + 0.6, a: [0.2, 2.0, 36.5], b: [-2.3, 2.45, 47.2], h: 1.0});
  balls.push({t0: T3.k5 + 0.6, t1: 99, a: [-2.3, 2.45, 47.2], b: [-2.3, 2.45, 47.2], h: 0});
  S.ball.pos = ballOn(balls, st);
  // ---- seagull business: steal / peck / catch / carry away
  const bn = S.bins;
  const c1 = gullFly(bn[0], st, T3.h1 - 0.02, 0.55, [-3, 8, 63], 4.65);          // GK gull steals shot 1 mid-air
  if (c1 && st >= T3.h1 && st < 4.65) S.ball.pos = c1;
  gullHop(bn[4], st, T3.h2 - 0.05, 0.55);                                        // pecks shot 2 off the line
  const c3 = gullFly(bn[1], st, T3.k3 + 0.4, 0.9, [-14, 9, 62], 7.45);           // catches the volley in its beak
  if (c3 && st >= T3.k3 + 0.5 && st < 7.45) S.ball.pos = c3;
  gullHop(bn[8], st, T3.k4 + 0.25, 0.5, 0.9);                                    // "already there" for the header
  const c5 = gullFly(bn[2], st, T3.k5 + 0.5, 1.1, [-3, 11, 66]);                 // carries the bicycle kick into row Z
  if (c5 && st >= T3.k5 + 0.6) S.ball.pos = c5;
  S.ball.rot = spin(S.ball.pos);
  if (st >= T3.spray0 && !(c5 && st < T3.k5 + 1.7)) S.ball.vis = false;

  // ---- cameras
  if (inRange(st, 2.75, 3.65)) {
    S.cam = C(lerp3([-4.8, 2.3, 14.0], [-3.8, 2.1, 15.5], (st - 2.75) / 0.9), [0.2, 1.0, 36.0], 44);
    S.focus = [0, 0, 32];
  } else if (inRange(st, 3.65, 4.65)) {
    S.cam = C([1.7, 1.15, 35.0], [0.1, 1.0, 50.8], 38);
    S.focus = [0, 0, 44];
  } else if (inRange(st, 4.65, 5.55)) {
    S.cam = C(lerp3([9.0, 2.4, 16.0], [8.2, 2.2, 17.5], (st - 4.65) / 0.9), [4.4, 1.1, 36], 44);
    S.focus = [3, 0, 36];
  } else if (inRange(st, 5.55, 6.15)) {
    S.cam = C([10.6, 1.9, 48.8], [3.66, 1.35, 52.4], 42);
    S.focus = [4, 0, 46];
  } else if (inRange(st, 6.15, 7.45)) {
    const u = sstep(6.7, 7.4, st);
    S.cam = C(lerp3([-14.5, 1.9, 35.5], [-13.0, 2.6, 38.0], u), lerp3([-9.8, 1.4, 40.5], [-2.0, 4.5, 52.0], u), lerp(44, 50, u));
    S.focus = [-6, 0, 42];
  } else if (inRange(st, 7.45, 8.55)) {
    const u = sstep(8.0, 8.45, st);
    S.cam = C([14.8, 1.9, 37.5], lerp3([9.8, 1.9, 41.5], [4.3, 1.5, 52.8], u), 46);
    S.focus = [8, 0, 44];
  } else if (inRange(st, 8.55, 10.5)) {
    const u = sstep(T3.k5 + 0.05, T3.k5 + 0.9, st);
    S.cam = C(lerp3([5.2, 0.8, 29.2], [4.4, 0.9, 30.0], (st - 8.55) / 1.95), lerp3([0.3, 2.0, 36.5], [-0.4, 5.5, 44], u), 55);
    S.focus = [0, 0, 36];
  } else {
    // aerial pull-back with the 30 trails
    const u = ush(st, 10.5, SC.s3.len, 0.8);
    S.cam = C(lerp3([5, 20, 22], [0, 66, 22], u), lerp3([0, 1, 46], [0, 0, 43], u), lerp(55, 48, u));
    S.focus = [0, 0, 40];
    S.players = S3_IDLE.map((p, i) => mk(i, [p[0] * 0.9, 0, 27 + (p[2] - 24) * 0.9 + (i === 0 ? 70 : 0)], 0, {kick: i > 0 && i < 9 ? ((st * 1.7 + i * 0.37) % 1) : -1}));
    S.players.forEach((p) => { p.ry = face(p.pos, [0, 0, 52.5]); });
    S.players[9].pos = [-4, 0, 30]; S.players[10].pos = [4, 0, 30];
  }
  return S;
}

// ------------------------------------------------------------------ S4
export const U4: V3[] = [
  [-7.6, 0, -9.4], [-2.9, 0, -14.0], [2.4, 0, -11.4], [7.9, 0, -16.4],
];
function s4(t: number, st: number): FrameState {
  const S = baseState(t, 's4');
  S.bins = binsGoal().map((p, i) => mkBin(i, p, Math.PI));
  const tc = 4.75;
  const uf = unitedForm(-12);
  S.players = uf.map((p, i) => mk(i, [p[0], 0, p[2] - 6 - (i > 4 ? 0 : 0)], 0));
  U4.forEach((p, i) => {
    S.players[i + 1] = mk(i + 1, p, [0.9, -0.5, 0.35, -0.9][i], {gest: [2, 1, 0, 2][i], raise: [0, 0, 0.55, 0][i]});
  });
  S.ball.vis = false;
  if (st < tc) {
    S.cam = camPath([C([-19, 15.5, 25.5], [2.2, 0.6, 47.5], 62), C([-15.5, 13, 28.5], [2.0, 0.6, 47.5], 60)], ush(st, 0, tc, 0.5));
    S.focus = [0, 0, 45];
    const p = sstepper(1.3, 2.7, st);
    S.segs.push({a: [-9.4, 0.06, 47.5], b: [9.4, 0.06, 47.5], p, c: '#2f8bff', w: 0.5, a_: 1, curtain: 1.0});
  } else {
    const u = ush(st, tc, SC.s4.len, 0.6);
    S.cam = camPath([C([-9.5, 18, 11.5], [2.8, 0.6, -12.8], 66), C([-7.5, 15.5, 9.5], [2.8, 0.6, -12.8], 64)], u);
    S.focus = [0, 0, -12];
    // jagged red line
    const pr = sstepper(5.2, 6.7, st) * 3;
    for (let i = 0; i < 3; i++) {
      const p = clamp(pr - i);
      S.segs.push({a: U4[i], b: U4[i + 1], p, c: '#ff2a2a', w: 0.42, a_: 1, curtain: 0.7});
    }
    // reference blue line (front-most defender) then yellow bracket
    const refP = sstepper(8.5, 9.4, st);
    S.segs.push({a: [-10.5, 0.06, -9.4], b: [12.5, 0.06, -9.4], p: refP, c: '#2f8bff', w: 0.3, a_: 0.85, curtain: 0.6});
    const bp = sstepper(9.0, 9.8, st);
    S.segs.push({a: [11, 0.08, -9.4], b: [11, 0.08, -16.4], p: bp, c: '#ffe62e', w: 0.32, a_: 1, curtain: 0.0});
    S.segs.push({a: [10.2, 0.08, -9.4], b: [11.8, 0.08, -9.4], p: bp, c: '#ffe62e', w: 0.32, a_: 1, curtain: 0.0});
    S.segs.push({a: [10.2, 0.08, -16.4], b: [11.8, 0.08, -16.4], p: bp, c: '#ffe62e', w: 0.32, a_: 1, curtain: 0.0});
  }
  return S;
}

// ------------------------------------------------------------------ S5 (own goal) + S6 (full time)
export const BIN5: V3 = [0.4, 0, -34.0];
export const T5 = {pass: 3.4, arrive: 4.35, land: 5.75, wind: 6.45, kick: 7.0, clang: 7.05, apex: 7.95, ground: 8.95, net: 9.45};
const BALL5: V3 = [0.25, BALL_R, -45.4];
const GK5: V3 = [0.1, 0, -47.8];
function s5(t: number, st: number): FrameState {
  const S = baseState(t, 's5');
  const R = BALL_R;
  S.bins = binsForm(16).map((p, i) => mkBin(i, [p[0] + 30, 0, p[2] + 60], Math.PI)); // park others off-view
  S.bins[10] = mkBin(10, BIN5, Math.PI);
  // players
  const defs: V3[] = [GK5, [-4.5, 0, -40.5], [5.5, 0, -41.5], [-1.5, 0, -40.2], [-9, 0, -42.5], [9.5, 0, -33.5], [-8.5, 0, -30.5], [3.5, 0, -28], [-3.5, 0, -27], [7.5, 0, -22], [-6, 0, -21]];
  S.players = defs.map((p, i) => mk(i, p, i === 0 ? 0 : face(p, BIN5)));
  S.players[3].pos = [-1.5, 0, -40.2];
  S.players[3].ry = face([-1.5, 0, -40.2], GK5);
  S.focus = [0, 0, -42];
  // keeper movement
  const gk = S.players[0];
  const stepU = sstep(T5.arrive, T5.wind, st);
  gk.pos = [0.1 + 0.15 * stepU, 0, -47.8 + 1.6 * stepU];
  gk.run = st > T5.arrive && st < T5.wind + 0.1 ? 0.5 : 0;
  gk.phase = st * 9;
  const kk = (st - (T5.kick - 0.5)) / 0.9;
  gk.kick = kk >= 0 && kk <= 1 ? kk : -1;
  gk.lean = 0.1;
  // reaction
  const turn = sstep(T5.clang + 0.9, T5.apex + 0.6, st);
  if (st > T5.kick + 0.8) {
    gk.pos = [0.25, 0, -46.2];
    gk.ry = turn * Math.PI;
    const jumpU = clamp((st - (T5.apex - 0.2)) / 0.85);
    gk.jump = 1.0 * Math.sin(Math.PI * jumpU);
    gk.raise = sstep(T5.apex - 0.5, T5.apex, st) * (1 - sstep(T5.apex + 0.8, T5.apex + 1.2, st));
    const dk = sstep(T5.ground + 0.3, T5.ground + 0.9, st);
    gk.kneel = dk;
    gk.arms = sstep(T5.net + 0.1, T5.net + 0.7, st);
    gk.head = 0.5 * dk;
    gk.pos = [0.25, 0, lerp(-46.2, -47.4, dk)];
    gk.ry = lerp(0, Math.PI, turn);
  }
  // back-pass defender (id 3)
  const pass = (st - (T5.pass - 0.3)) / 0.6;
  S.players[3].kick = pass >= 0 && pass <= 1 ? pass : -1;
  // other defenders react after goal
  const sad = sstep(T5.net + 0.2, T5.net + 0.9, st);
  for (const i of [1, 2, 3, 4]) { S.players[i].arms = sad; S.players[i].head = 0.35 * sad; }
  // ball
  const b: BSeg[] = [
    {t0: 0, t1: T5.pass, a: [-1.1, R, -40.9], b: [-1.1, R, -40.9], h: 0},
    {t0: T5.pass, t1: T5.arrive, a: [-1.1, R, -40.9], b: BALL5, h: 0},
    {t0: T5.arrive, t1: T5.clang, a: BALL5, b: BALL5, h: 0},
    {t0: T5.clang, t1: T5.ground, a: [0.25, 0.6, -45.4], b: [0.05, R, -51.0], h: 4.9},
    {t0: T5.ground, t1: T5.net, a: [0.05, R, -51.0], b: [0.0, R, -54.1], h: 0.12},
    {t0: T5.net, t1: T5.net + 0.9, a: [0.0, R, -54.1], b: [0.05, R, -53.4], h: 0.25},
  ];
  S.ball.pos = ballOn(b, st);
  S.ball.rot = spin(S.ball.pos);
  {
    const g10 = S.bins[10];
    if (st >= 5.05 && st < T5.land) {
      const u = (st - 5.05) / (T5.land - 5.05);
      const e = u * u * (3 - 2 * u);
      g10.pos = [lerp(BIN5[0], 0.25, e), lerp(0, 0.5, e) + 2.6 * Math.sin(Math.PI * u), lerp(BIN5[2], -45.4, e)];
      g10.ry = Math.atan2(0.25 - BIN5[0], -45.4 - BIN5[2]);
      g10.flap = 1;
    } else if (st >= T5.land && st < T5.clang) {
      g10.pos = [0.25, 0.46, -45.4];
      g10.ry = Math.PI; // faces the keeper
    } else if (st >= T5.clang) {
      g10.pos = [0.25, 0.46, -45.4];
      g10.ry = Math.PI;
      gullFly(g10, st, T5.clang, 0.8, [5, 6.5, -33]);
      if (st >= T5.clang + 0.8) g10.vis = false;
    }
    if (st >= T5.land && st < T5.clang) S.ball.vis = true;
  }
  // bin wobble
  S.gkBinShake = st - T5.clang;
  // cameras
  const SL = SC.s5.len;
  if (st < 2.45) {
    S.cam = C(lerp3([2.8, 1.75, -42.2], [1.2, 1.62, -43.9], ush(st, 0, 2.45, 0.7)), [0, 1.5, -47.6], 36);
  } else if (st < 4.9) {
    S.cam = C(lerp3([-1.4, 4.1, -54.4], [-1.0, 4.0, -53.6], ush(st, 2.45, 4.9, 0.5)), [0.3, 0.9, -40], 45);
  } else if (st < 7.25) {
    S.cam = C(lerp3([4.8, 1.3, -42.2], [3.8, 1.2, -42.8], ush(st, 4.9, 7.25, 0.3)), [0.2, 0.85, -45.7], 38);
  } else if (st < 7.25) {
    S.cam = C([-5.6, 1.1, -37.6], [0.35, 1.0, -34.6], 40);
    S.focus = [0, 0, -36];
  } else if (st < 10.3) {
    const u = ush(st, 7.25, 10.3, 0.5);
    S.cam = camPath([C([-5.5, 5.4, -58.5], [0.1, 1.9, -45.5], 50), C([-3.2, 4.2, -57.2], [0.1, 1.6, -49.0], 46), C([-1.8, 3.0, -57.6], [0.05, 0.8, -52.5], 42)], u);
    S.focus = [0, 0, -48];
  } else {
    S.cam = C(lerp3([4.6, 1.6, -43.5], [3.6, 1.5, -44.5], ush(st, 10.3, SL, 0.5)), [0.1, 0.8, -52.6], 40);
    S.focus = [0, 0, -50];
  }
  S.shake.S = st - T5.net;
  S.flash = Math.max(0, 1 - Math.abs(st - T5.clang) * 12) * 0.5;
  return S;
}

function s6(t: number, st: number): FrameState {
  const S = baseState(t, 's6');
  const R = BALL_R;
  S.bins = binsForm(16).map((p, i) => mkBin(i, [p[0] + 30, 0, p[2] + 60], Math.PI));
  S.bins[10] = mkBin(10, BIN5, Math.PI);
  // players kneel in an arc around the bin
  const ang = [-0.72, -0.42, -0.14, 0.14, 0.42, 0.72, -0.56, -0.02, 0.56, 0.0];
  S.players = [mk(0, [0.2, 0, -50.4], 0)];
  for (let i = 1; i <= 10; i++) {
    const a = ang[i - 1];
    const rad = i > 6 ? 8.8 + (i % 2) * 0.8 : 4.8 + (i % 3) * 0.9;
    const p: V3 = [BIN5[0] + Math.sin(a) * rad, 0, BIN5[2] + Math.cos(a) * rad + 1.5];
    const dly = 0.08 + (i * 0.137) % 1.1;
    const k = sstep(dly, dly + 0.55, st);
    const mode = i % 3;
    S.players.push(mk(i, p, face(p, BIN5), {
      kneel: k, arms: mode === 0 ? k : 0, raise: mode === 1 ? k * 0.9 : 0, head: 0.45 * k, lean: 0.1 * k,
      gest: 0,
    }));
  }
  const g = S.players[0];
  g.kneel = sstep(0.3, 1.0, st); g.arms = g.kneel; g.head = 0.5 * g.kneel; g.pos = [0.3, 0, -51.2];
  S.ball.pos = [0.05, R, -53.4];
  S.ball.rot = spin(S.ball.pos);
  S.ball.vis = true;
  const u1 = ush(st, 0, 2.3, 0.5);
  if (st < 2.3) S.cam = C(lerp3([2.8, 0.7, -28.8], [2.0, 1.0, -29.6], u1), [0.3, 1.15, -34.0], 44);
  else {
    S.cam = camPath([C([2.0, 1.0, -29.6], [0.3, 1.15, -34.0], 44), C([4.2, 3.0, -23.8], [0.3, 1.0, -33.5], 52), C([5.6, 5.4, -20.5], [0.3, 0.8, -33.0], 54)], ush(st, 2.3, SC.s6.len - 0.6, 0.55));
  }
  S.light = {dir: lerp(1, 0.42, sstep(0, 1.1, st)), hemi: lerp(1, 0.5, sstep(0, 1.1, st)), spot: sstep(0.05, 1.0, st) , spotAt: [BIN5[0], 0, BIN5[2]]};
  S.focus = [0.3, 0, -36];
  S.rings.push({x: BIN5[0], z: BIN5[2], r: 1.6 + 0.08 * Math.sin(st * 3), a: sstep(0.1, 0.9, st) * 0.45, c: '#ffe9a0'});
  // rewind: last 0.9s of the film
  const tl = SC.s6.len - st;
  S.rewind = clamp(1 - tl / 0.9);
  return S;
}

// ------------------------------------------------------------------ public
export function frameState(t: number): FrameState {
  const tt = clamp(t, 0, TOTAL - 1e-4);
  const sid = sceneAt(tt);
  const st = tt - SC[sid].start;
  let S: FrameState;
  switch (sid) {
    case 's1': S = s1(tt, st); break;
    case 's2': S = s2(tt, st); break;
    case 's3': S = s3(tt, st); break;
    case 's4': S = s4(tt, st); break;
    case 's5': S = s5(tt, st); break;
    default: S = s6(tt, st);
  }
  // loop transition: world swaps back to the kick-off line-up under the rewind glitch
  if (sid === 's6' && S.rewind > 0.55) {
    const L = s1(tt, 0);
    L.rewind = S.rewind;
    L.ghost = true;
    return L;
  }
  return S;
}

export const SHOT_COUNT_AT = (st: number) => TRAILS.reduce((n, tr) => n + (st >= tr.t0 ? 1 : 0), 0);
void idleSway;
