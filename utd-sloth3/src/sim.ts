import {BEAT, BEATS, beatAt, clamp, lerp, lerp3, sstep, V3, FPS} from './timeline';
import {PlayerS, SlothS, Cam, FrameState, Hud, CapPart, Impact} from './types';

export const RED = '#ff3b3b', YEL = '#ffd84a', BLUE = '#4aa8ff', GRN = '#8be04e', WHITE = '#ffffff';
const R = 0.26;
const ROSTER: {kit: 'red' | 'gk' | 'ref'; name: string; num: number}[] = [
  {kit: 'gk', name: 'LAMMENS', num: 1}, {kit: 'red', name: 'DALOT', num: 2}, {kit: 'red', name: 'DE LIGT', num: 4}, {kit: 'red', name: 'MAGUIRE', num: 5},
  {kit: 'red', name: 'SHAW', num: 23}, {kit: 'red', name: 'MBEUMO', num: 19}, {kit: 'red', name: 'MAINOO', num: 37}, {kit: 'red', name: 'FERNANDES', num: 8},
  {kit: 'red', name: 'CUNHA', num: 10}, {kit: 'red', name: 'ZIRKZEE', num: 11}, {kit: 'red', name: 'ŠEŠKO', num: 30}, {kit: 'ref', name: '', num: 0},
];
const mkP = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({
  id, ...ROSTER[id], pos, ry, run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0, jump: 0, bike: -1, lie: 0, gest: 0, head: 0, mood: 0, lookYaw: 0, vis: true, scale: 1, ...o,
});
const formation = (z0: number): V3[] => [
  [0, 0, z0 - 12], [-12, 0, z0], [-4, 0, z0], [4, 0, z0], [12, 0, z0], [-13, 0, z0 + 9], [-5, 0, z0 + 9], [5, 0, z0 + 9], [13, 0, z0 + 9], [-5, 0, z0 + 18], [5, 0, z0 + 18], [9, 0, z0 + 4],
];
const face = (a: V3, b: V3) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const C = (p: V3, l: V3, fov: number): Cam => ({p, l, fov});
const mixC = (a: Cam, b: Cam, u: number): Cam => ({p: lerp3(a.p, b.p, u), l: lerp3(a.l, b.l, u), fov: lerp(a.fov, b.fov, u)});
const ease = (u: number) => u * u * (3 - 2 * u);
interface Seg {t0: number; t1: number; a: V3; b: V3; h: number}
const ballOn = (segs: Seg[], t: number): V3 => {
  if (t <= segs[0].t0) return segs[0].a;
  for (const s of segs) if (t >= s.t0 && t < s.t1) { const u = (t - s.t0) / (s.t1 - s.t0); return [lerp(s.a[0], s.b[0], u), lerp(s.a[1], s.b[1], u) + 4 * s.h * u * (1 - u), lerp(s.a[2], s.b[2], u)]; }
  return segs[segs.length - 1].b;
};
const spin = (p: V3): V3 => [p[2] / R, 0.4, -p[0] / R];
const slothBase = (): SlothS => ({vis: true, mode: 'sit', pos: [0, 0, 0], ry: Math.PI, eyesL: 1, eyesR: 1, head: 0, tilt: 0, chew: 0, yawn: 0, sway: 0.4, hug: false, smile: 0.5, wave: 0, scale: 1.25, medal: false});

// ------------------------------------------------------------------ key times (used by scoring, nets and sound)
export const GOAL1 = BEAT.b12.start + 4.55;   // own goal 0-1
export const GOAL2 = BEAT.b17.start + 1.65;   // own goal 0-2
export const GOAL3 = BEAT.b19.start + 1.95;   // United score 1-2
export const IMPACTS: Impact[] = [
  {goal: 'S', u: 0.5, v: 0.4, t0: GOAL1, amp: 0.9}, {goal: 'S', u: 0.5, v: 0.4, t0: GOAL2, amp: 1.0}, {goal: 'N', u: 0.3, v: 0.5, t0: GOAL3, amp: 1.0},
];
const matchInfo = (bid: string, t: number): {score: [number, number]; minute: string} => {
  const i = BEAT[bid].idx; const mi = (id: string) => BEAT[id].idx;
  let minute = "0'";
  if (i >= mi('b5')) minute = "1'"; if (i >= mi('b7')) minute = "5'"; if (i >= mi('b9')) minute = "14'"; if (i >= mi('b11')) minute = "25'";
  if (i >= mi('b14')) minute = 'HT'; if (i >= mi('b15')) minute = "61'"; if (i >= mi('b19')) minute = "78'"; if (i >= mi('b22')) minute = "90'"; if (i >= mi('b25')) minute = 'FT';
  let a = 0, b = 0;
  if (t >= GOAL1) b = 1; if (t >= GOAL2) b = 2; if (t >= GOAL3) a = 1;
  return {score: [a, b], minute};
};

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]; glitch?: boolean};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const SLO: V3 = [0.2, 0, -37.2];  // where the sloth ends up after crawling to United's box

const LYING = (o: Partial<SlothS> = {}): SlothS => ({...slothBase(), mode: 'lie', pos: [0, 0, 0.2], ry: -0.6, wave: 1, sway: 0.25, smile: 0.4, ...o});
const runner = (id: number, x0: number, x1: number, z: number, lt: number, dur: number, o: Partial<PlayerS> = {}) =>
  mkP(id, [lerp(x0, x1, clamp(lt / dur)), 0, z], Math.PI / 2, {run: 1, phase: lt * 13 + id, mood: 1, ...o});
// HOOK, modelled on the pigeon video: ground-level camera in long grass, sloth belly-up, players jogging past in the background
SHOTS.b1 = ({lt, u, dur, S}) => {
  S.sloth = LYING({eyesL: 0.9, eyesR: 0.9});
  S.players = formation(-30).map((p, i) => mkP(i, p, 0));
  S.players[9] = runner(9, -9, 8, 5.2, lt + 0.3, 2.9); S.players[10] = runner(10, -13, 5, 7.6, lt + 0.1, 3.2); S.players[7] = runner(7, -17, 2, 9.4, lt, 3.4);
  S.cam = mixC(C([-4.0, 0.36, -2.9], [0.0, 0.5, 0.25], 46), C([-3.2, 0.38, -2.3], [0.0, 0.5, 0.25], 41), ease(u));
  S.focus = [0, 0, 1]; S.tall = true; S.hud.showScore = false; S.crowd = {exc: 0.3, slump: 0};
  return [{t0: 0, t1: 9, parts: [{s: 'MANCHESTER', t: 0.1}, {s: ' UNITED', c: YEL, t: 0.68}, {s: 'AGAINST ', nl: true, t: 1.2}, {s: 'A ', t: 1.68}, {s: 'SLOTH', box: true, t: 1.84}]}];
};
SHOTS.b2 = ({lt, u, dur, S}) => {
  S.sloth = LYING({eyesL: 0.9, eyesR: 0.9, wave: 1});
  S.players = formation(-30).map((p, i) => mkP(i, p, 0));
  S.players[9] = runner(9, -5, 9, 8.5, lt + 3.2, 4.5); S.players[8] = runner(8, -9, 6, 11, lt + 3.4, 4.5);
  S.focus = [0, 0, 0.5]; S.tall = true; S.hud.showScore = false; S.crowd = {exc: 0.3, slump: 0};
  if (lt < 1.45) S.cam = mixC(C([3.7, 0.5, 2.6], [0.0, 0.5, 0.25], 42), C([3.0, 0.5, 2.2], [0.0, 0.5, 0.25], 37), ease(lt / 1.45));
  else { S.cam = mixC(C([-5.2, 1.3, -4.6], [0, 0.35, 0.2], 46), C([-3.2, 0.7, -2.6], [0, 0.4, 0.2], 40), ease((lt - 1.45) / (dur - 1.45))); S.ring = {x: 0, z: 0.2, r: 1.7, a: sstep(1.45, 1.8, lt)}; }
  return [{t0: 0, t1: 0.62, parts: [{s: 'A ', t: 0.0}, {s: 'REAL ', t: 0.1}, {s: 'ONE', c: YEL, t: 0.4}]},
          {t0: 0.62, t1: 1.9, parts: [{s: 'ITS ENTIRE', t: 0.65}, {s: 'GAME PLAN:', nl: true, t: 1.2}]},
          {t0: 1.9, t1: 9, parts: [{s: 'DO ABSOLUTELY', t: 1.95}, {s: 'NOTHING', box: true, nl: true, t: 3.0}]}];
};
SHOTS.b3 = ({lt, u, S}) => {
  S.players = formation(-11).map((p, i) => mkP(i, i === 11 ? [5, 0, 1] : p, 0, {mood: 1, run: i % 3 === 0 ? 0.25 : 0, phase: lt * 5 + i}));
  S.sloth = LYING({pos: [0, 0, 3]});
  const a = lerp(0.2, 0.75, ease(u));
  S.cam = C([Math.sin(a) * 36, lerp(30, 22, ease(u)), -Math.cos(a) * 36 - 6], [0, 0, 0], lerp(50, 44, ease(u)));
  S.focus = [0, 0, -4]; S.crowd = {exc: 0.85, slump: 0}; S.hud.showScore = lt > 0.5;
  return [{t0: 0, t1: 0.62, parts: [{s: 'OLD TRAFFORD', c: RED, t: 0}], glitch: true}, {t0: 0.62, t1: 1.55, parts: [{s: '11 ', t: 0.65}, {s: 'PLAYERS', t: 0.9}]},
          {t0: 1.55, t1: 2.95, parts: [{s: '70,000 ', c: YEL, t: 1.6}, {s: 'FANS', t: 2.15}]}, {t0: 2.95, t1: 9, parts: [{s: '90 ', t: 3.0}, {s: 'MINUTES', t: 3.35}]}];
};
SHOTS.b4 = ({lt, u, dur, S}) => {
  S.players = formation(-30).map((p, i) => mkP(i, p, 0));
  const ref = mkP(11, [1.5, 0, -0.9], face([1.5, 0, -0.9], [0, 0, 0.2]), {kneel: 0.75, lean: 1.0, gest: 3, head: 0.3, mood: 0});
  S.players[11] = ref;
  S.sloth = LYING({eyesL: lt > dur - 0.7 ? clamp(0.9 - (lt - (dur - 0.7)) * -1.2) : 0.9, wave: 0.4});
  S.cam = mixC(C([-3.6, 1.05, 2.5], [0.3, 0.7, -0.2], 46), C([-3.0, 1.0, 2.1], [0.3, 0.7, -0.2], 42), ease(u));
  S.focus = [0.5, 0, 0.3]; S.tall = true; S.crowd = {exc: 0.3, slump: 0};
  return [{t0: 0, t1: 0.8, parts: [{s: 'WHAT COULD', t: 0.0}]}, {t0: 0, t1: 9, parts: [{s: 'WHAT COULD', t: 0.0}, {s: 'GO WRONG?', c: YEL, nl: true, t: 0.8}]}].slice(1);
};
const hangSloth = (x = 0): SlothS => ({...slothBase(), mode: 'hang', pos: [x, 0, 52.4], sway: 1});
SHOTS.b5 = ({lt, u, S, dur}) => {
  S.sloth = hangSloth();
  S.cam = mixC(C([-4.4, 1.3, 47.8], [0, 1.6, 52.4], 40), C([-2.6, 1.4, 48.8], [0, 1.6, 52.4], 34), ease(u));
  S.focus = [0, 0, 50];
  return [{t0: 0, t1: 1.5, parts: [{s: '1ST MINUTE', c: YEL}]}, {t0: 1.5, t1: 9, parts: [{s: 'HANGING FROM THE '}, {s: 'CROSSBAR', c: RED}]}];
};
SHOTS.b6 = ({lt, u, S}) => {
  S.sloth = {...hangSloth(), sway: 0.3};
  S.cam = mixC(C([1.3, 2.75, 50.4], [0.45, 2.45, 52.4], 34), C([1.0, 2.65, 51.0], [0.47, 2.45, 52.4], 26), ease(u));
  S.focus = [0, 0, 51];
  S.hud.chip = {text: 'MOVED: 2 CM', color: BLUE};
  return [{t0: 0, t1: 9, parts: [{s: "IT'S MOVING... "}, {s: 'POSSIBLY', c: BLUE}]}];
};
SHOTS.b7 = ({lt, u, S, t}) => {
  const k = (lt - 0.7) / 0.6; const runz = lerp(26.5, 31, sstep(0, 1.0, lt));
  S.players = formation(14).map((p, i) => mkP(i, p, 0));
  S.players[5] = mkP(5, [0, 0, runz], 0, {run: lt < 1.0 ? 1 : clamp(1 - (lt - 1) * 3), phase: lt * 13, kick: k >= 0 && k <= 1 ? k : -1, lean: 0.1});
  const segs: Seg[] = [{t0: 0, t1: 1.0, a: [0.15, R, 32.4], b: [0.15, R, 32.4], h: 0}, {t0: 1.0, t1: 1.85, a: [0.15, R, 32.4], b: [0.1, 1.0, 51.8], h: 0.6}, {t0: 1.85, t1: 2.6, a: [0.1, 1.0, 51.8], b: [0.8, R, 48.5], h: 1.2}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.sloth = {...hangSloth(), sway: 1 + (lt > 1.85 ? 4 * Math.exp(-(lt - 1.85) * 4) : 0)};
  const camA = C([-3.0, 1.9, 24.0], [0, 1.4, 46], 46), camB = C([-2.2, 1.7, 40.5], [0, 1.1, 51], 40);
  S.cam = mixC(camA, camB, ease(clamp((lt - 0.5) / 1.9)));
  S.focus = [0, 0, 40];
  return [{t0: 0, t1: 9, parts: [{s: "5'  ", c: YEL}, {s: 'MBEUMO SHOOTS'}]}];
};
SHOTS.b8 = ({lt, u, S, dur}) => {
  S.sloth = {...hangSloth(), sway: 0.25, eyesR: 1 - sstep(0.25, dur - 0.1, lt), smile: 0.7};
  S.ball = {pos: [0.5, R, 51.2], rot: [0, 0, 0], vis: true};
  S.cam = mixC(C([0.7, 1.95, 49.3], [0, 1.85, 52.45], 34), C([0.45, 1.92, 49.9], [0, 1.85, 52.45], 28), ease(u));
  S.focus = [0, 0, 51];
  S.hud.timer = u * 8;
  return [{t0: 0, t1: 9, parts: [{s: 'ONE EYE CLOSES'}]}];
};
SHOTS.b9 = ({lt, u, S, dur}) => {
  const run = sstep(1.3, 3.35, lt); const z = lerp(-6, 36, run); const x = lerp(-2, 0, run);
  S.players = formation(-30).map((p, i) => mkP(i, p, 0));
  const kk = (lt - 3.05) / 0.6;
  if (lt < 1.3) {
    S.players[7] = mkP(7, [-2, 0, -8], 0, {gest: 1, mood: 4, lookYaw: 0});
    S.cam = mixC(C([-1.0, 2.0, -5.2], [-2, 1.9, -8], 34), C([-1.4, 2.0, -5.8], [-2, 1.9, -8], 28), ease(lt / 1.3));
    S.focus = [-2, 0, -8];
  } else {
    S.players[7] = mkP(7, [x, 0, z], 0, {run: lt < 3.35 ? 1 : clamp(1 - (lt - 3.35) * 3), phase: lt * 14, kick: kk >= 0 && kk <= 1 ? kk : -1, lean: 0.1, mood: 1});
    const cz = z - 9;
    S.cam = C([x - 3.6, 2.0, Math.min(cz, 28)], [x, 1.3, Math.min(z + 4, 40)], 46);
    if (lt > 3.4) S.cam = mixC(C([x - 3.6, 2.0, Math.min(cz, 28)], [x, 1.3, 40], 46), C([-1.6, 1.8, 40], [0, 1.0, 51], 40), ease(clamp((lt - 3.4) / 1.0)));
    S.focus = [x, 0, z];
  }
  S.sloth = {...hangSloth(), sway: 0.6};
  const segs: Seg[] = [{t0: 0, t1: 3.2, a: [lerp(-2, 0, 1), R, 36.5], b: [0, R, 36.5], h: 0}, {t0: 3.2, t1: 3.2, a: [0, R, 36.5], b: [0, R, 36.5], h: 0}, {t0: 3.4, t1: dur, a: [0, R, 36.5], b: [0, 0.95, 51.8], h: 0.15}];
  S.ball = {pos: lt < 1.3 ? [-2, R, -7] : lt < 3.4 ? [x + 0.2, R, z + 1.0] : ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  return [{t0: 0, t1: 1.3, parts: [{s: "14'  ", c: YEL}, {s: 'FERNANDES DEMANDS IT'}]}, {t0: 1.3, t1: 9, parts: [{s: 'PASS TO '}, {s: 'THE SLOTH', c: RED}]}];
};
SHOTS.b10 = ({lt, u, S}) => {
  S.sloth = {...hangSloth(), hug: true, smile: 1, eyesL: 0.3, eyesR: 0.3, sway: 0.5};
  S.ball = {pos: [0.15, 0.95, 52.0], rot: [0.3, 0.2, 0], vis: true};
  S.cam = mixC(C([1.7, 1.7, 48.6], [0, 1.3, 52.3], 40), C([1.0, 1.6, 49.3], [0, 1.25, 52.3], 36), ease(u));
  S.focus = [0, 0, 51];
  S.hud.chip = {text: 'POSSESSION', sub: 'SLOTH 100%', color: YEL};
  return [{t0: 0, t1: 9, parts: [{s: 'BEST '}, {s: 'POSSESSION', c: YEL}]}];
};
// ---- scene 3 (the sloth has crawled to United's box)
const slothBox = (o: Partial<SlothS> = {}): SlothS => ({...slothBase(), mode: 'sit', pos: SLO, ry: Math.PI, ...o});
SHOTS.b11 = ({lt, u, S}) => {
  const k = (lt - 1.45) / 0.6;
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  S.players[0] = mkP(0, [0, 0, -51.2], 0, {mood: 2}); S.players[3] = mkP(3, [0.4, 0, -41.4], 0, {kick: k >= 0 && k <= 1 ? k : -1, lean: 0.05, mood: 4});
  S.sloth = slothBox({sway: 0.4});
  S.ball = {pos: [0.4, R, -40.2], rot: [0, 0, 0], vis: true};
  if (lt > 1.75) S.ball.pos = lerp3([0.4, R, -40.2], [0.25, 0.7, -38.0], sstep(1.75, 2.1, lt));
  S.cam = mixC(C([-3.6, 1.95, -47.0], [0.3, 1.2, -39], 42), C([-2.6, 1.85, -45.0], [0.3, 1.2, -39], 36), ease(u));
  S.focus = [0, 0, -42];
  return [{t0: 0, t1: 9, parts: [{s: "25'  ", c: YEL}, {s: 'MAGUIRE TRIES TO CLEAR'}]}];
};
SHOTS.b12 = ({lt, u, S, dur}) => {
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  S.players[3] = mkP(3, [0.4, 0, -41.4], 0, {mood: 2, lean: -0.1, head: -0.3, kick: lt < 0.5 ? clamp((lt + 0.9) / 0.6) : -1});
  const lam = lt < 2.6 ? 0 : sstep(2.6, 3.6, lt);
  S.players[0] = mkP(0, [lerp(0, 0.5, lam), 0, lerp(-51.2, -50.0, lam)], 0, {run: lam > 0 && lt < 3.7 ? 0.8 : 0, phase: lt * 11, mood: 2, lean: lt > 3.6 ? 1.0 : 0, jump: lt > 3.6 ? 0.35 * Math.sin(Math.PI * clamp((lt - 3.6) / 0.8)) : 0, arms: lt > 4.7 ? clamp((lt - 4.7) / 0.4) : 0, kneel: lt > 4.7 ? clamp((lt - 4.7) / 0.5) : 0});
  S.sloth = slothBox({sway: 0.4 + 3 * Math.exp(-Math.max(0, lt - 0.15) * 5) * (lt > 0.1 ? 1 : 0)});
  const segs: Seg[] = [
    {t0: 0, t1: 0.15, a: [0.25, 0.7, -38.0], b: [0.25, 0.7, -38.0], h: 0}, {t0: 0.15, t1: 1.45, a: [0.25, 0.7, -38.0], b: [0.6, R, -46.5], h: 4.2},
    {t0: 1.45, t1: 4.2, a: [0.6, R, -46.5], b: [0.5, R, -52.4], h: 0.06}, {t0: 4.2, t1: 4.55, a: [0.5, R, -52.4], b: [0.5, R, -54.0], h: 0.05}, {t0: 4.55, t1: 99, a: [0.5, R, -54.0], b: [0.55, R, -53.4], h: 0},
  ];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.cam = mixC(C([1.2, 2.3, -33.0], [0.3, 0.7, -50], 44), C([0.9, 1.9, -41.0], [0.4, 0.5, -51], 40), ease(u));
  if (lt > 3.9) S.cam = mixC(S.cam, C([2.2, 1.8, -47.5], [0.5, 0.6, -52.8], 38), ease(clamp((lt - 3.9) / 0.9)));
  S.focus = [0, 0, -44];
  return [{t0: 0, t1: 2.3, parts: [{s: 'BOUNCES OFF ITS '}, {s: 'FUR', c: YEL}]}, {t0: 2.3, t1: 9, parts: [{s: 'INTO ITS '}, {s: 'OWN NET', c: RED}]}];
};
SHOTS.b13 = ({lt, u, S}) => {
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  S.players[0] = mkP(0, [0, 0, -51.5], 0, {mood: 3, arms: 1, head: 0.25});
  S.ball = {pos: [0.55, R, -53.4], rot: [0, 0, 0], vis: true};
  S.cam = mixC(C([0.3, 1.9, -47.6], [0, 1.65, -51.5], 32), C([0.2, 1.95, -48.6], [0, 1.65, -51.5], 26), ease(u));
  S.focus = [0, 0, -50]; S.hud.big = {text: '0-1', color: RED, t0: 0};
  return [{t0: 0, t1: 9, parts: [{s: 'NIL-ONE', c: RED}]}];
};
SHOTS.b13b = ({lt, u, S}) => {
  S.sloth = slothBox({ry: 0, sway: 0.15, eyesL: 1, eyesR: 1, smile: 0.5});
  S.cam = mixC(C([0.2, 1.75, -34.1], [0.2, 1.6, -37.2], 24), C([0.2, 1.68, -35.4], [0.2, 1.6, -37.2], 17), ease(u));
  S.focus = [0, 0, -37];
  return [{t0: 0, t1: 9, parts: [{s: 'NOT EVEN '}, {s: 'BLINKED', c: BLUE}]}];
};
SHOTS.b14 = ({lt, u, S}) => {
  const f = formation(-8);
  S.players = f.map((p, i) => mkP(i, [lerp(p[0] - 14, p[0] + 10, u) + (i % 3), 0, p[2] + (i % 2) * 2], Math.PI / 2, {run: 0.5, phase: lt * 6 + i, mood: 3, head: 0.2}));
  S.players[11] = mkP(11, [-2, 0, -3], Math.PI / 2, {run: 0.5, phase: lt * 5});
  S.sloth = {...slothBase(), mode: 'sit', pos: [4, 0, 5], ry: Math.PI * 0.7, sway: 0.5};
  S.cam = mixC(C([-19, 6.5, -14], [0, 1.2, -2], 52), C([-16, 5.5, -10], [2, 1.2, 0], 48), ease(u));
  S.focus = [0, 0, -4]; S.hud.chip = {text: 'SHOTS  20 — 0', color: YEL}; S.hud.whistle = lt < 0.5;
  return [{t0: 0, t1: 9, parts: [{s: 'HALF-TIME', c: YEL}]}];
};
// ---- scene 4
SHOTS.b15 = ({lt, u, S}) => {
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  const sw = sstep(0.7, 1.2, lt);
  S.players[0] = mkP(0, [0, 0, -50.6], 0, {lean: 0.35 * sw, gest: lt > 0.7 ? 0 : 0, mood: 1, armR: 0} as any);
  S.players[0].arms = 0;
  S.ball = {pos: lt < 1.0 ? [0.32, 0.95, -49.7] : lerp3([0.32, 0.4, -49.7], [0.4, R, -43.6], clamp((lt - 1.0) / 1.2)), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.sloth = slothBox({sway: 0.4});
  S.cam = mixC(C([5.0, 1.4, -48.4], [0, 0.9, -45], 42), C([3.4, 1.3, -47.4], [0, 0.8, -45], 38), ease(u));
  S.focus = [0, 0, -46];
  return [{t0: 0, t1: 9, parts: [{s: "61'  ", c: YEL}, {s: 'LAMMENS ROLLS IT OUT'}]}];
};
SHOTS.b16 = ({lt, u, S, dur}) => {
  S.sloth = slothBox({ry: 0, head: lerp(1.15, 0, ease(clamp(lt / (dur - 0.15)))), sway: 0.2, smile: 0.4});
  S.cam = mixC(C([-1.9, 1.7, -34.3], [0.2, 1.55, -37.2], 28), C([-1.3, 1.65, -34.9], [0.2, 1.55, -37.2], 20), ease(u));
  S.focus = [0, 0, -37];
  return [{t0: 0, t1: 9, parts: [{s: 'TURNS ITS HEAD '}, {s: 'VERY SLOWLY', c: BLUE}]}];
};
SHOTS.b17 = ({lt, u, S, dur}) => {
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  S.players[0] = mkP(0, [0.2, 0, -51.4], 0, {mood: 2, arms: lt > 1.7 ? clamp((lt - 1.7) / 0.2) : 0, kneel: lt > 1.7 ? clamp((lt - 1.7) / 0.3) : 0});
  S.sloth = slothBox({sway: 0.4 + (lt > 0.45 ? 3 * Math.exp(-(lt - 0.45) * 5) : 0)});
  const segs: Seg[] = [{t0: 0, t1: 0.45, a: [0.4, R, -43.6], b: [0.25, 0.5, -38.4], h: 0}, {t0: 0.45, t1: 1.45, a: [0.25, 0.5, -38.4], b: [0.5, R, -52.4], h: 0.5}, {t0: 1.45, t1: 1.7, a: [0.5, R, -52.4], b: [0.5, R, -54.0], h: 0}, {t0: 1.7, t1: 99, a: [0.5, R, -54.0], b: [0.55, R, -53.4], h: 0}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.cam = mixC(C([1.2, 2.3, -33.0], [0.3, 0.7, -50], 44), C([0.9, 1.9, -39.5], [0.4, 0.5, -51], 40), ease(u));
  S.focus = [0, 0, -44];
  return [{t0: 0, t1: 9, parts: [{s: 'THE BALL HITS IT '}, {s: 'AGAIN', c: RED}]}];
};
SHOTS.b18 = ({lt, u, S}) => {
  S.players = formation(-20).map((p, i) => mkP(i, p, 0));
  S.players[0] = mkP(0, [0, 0, -51.4], 0, {mood: 3, arms: 1, kneel: 1, head: 0.3});
  S.cam = C([0.3, 1.5, -48.4], [0, 1.2, -51.4], 30); S.focus = [0, 0, -50];
  S.hud.big = {text: '0-2', color: RED, t0: 0};
  return [{t0: 0, t1: 9, parts: [{s: 'NIL-TWO', c: RED}]}];
};
SHOTS.b19 = ({lt, u, S, dur}) => {
  const k = (lt - 0.85) / 0.6; const dz = lerp(34, 37.2, sstep(0, 1.0, lt));
  S.players = formation(14).map((p, i) => mkP(i, p, 0));
  const cel = clamp((lt - 2.0) / 0.5);
  S.players[8] = mkP(8, [lerp(3, 1.5, sstep(0, 1, lt)), 0, lt < 2.0 ? dz : lerp(dz, 40, sstep(2.0, 2.7, lt))], lt < 2.0 ? 0 : Math.PI, {run: lt < 1.0 ? 1 : lt < 2.0 ? clamp(1 - (lt - 1) * 3) : 0.9, phase: lt * 13, kick: k >= 0 && k <= 1 ? k : -1, raise: cel, mood: cel > 0 ? 4 : 0});
  const segs: Seg[] = [{t0: 0, t1: 1.15, a: [1.5, R, 38.6], b: [1.5, R, 38.6], h: 0}, {t0: 1.15, t1: 1.95, a: [1.5, R, 38.6], b: [0.4, 0.45, 52.9], h: 0.5}, {t0: 1.95, t1: 99, a: [0.4, 0.45, 52.9], b: [0.5, R, 54.0], h: 0.1}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.sloth = {...slothBase(), vis: false};
  const cx = S.players[8].pos[0], cz = Math.min(S.players[8].pos[2], 38);
  S.cam = mixC(C([cx + 1.4, 1.9, cz - 5.6], [cx - 0.4, 1.2, 50], 46), C([cx + 1.2, 1.8, 41.0], [0.4, 1.0, 52], 40), ease(clamp((lt - 0.6) / 1.4)));
  S.focus = [0, 0, 44];
  return [{t0: 0, t1: 1.6, parts: [{s: "78'  ", c: YEL}, {s: 'FINALLY'}]}, {t0: 1.6, t1: 9, parts: [{s: 'UNITED '}, {s: 'SCORE', c: GRN}]}];
};
SHOTS.b20 = ({lt, u, S}) => {
  S.players = formation(14).map((p, i) => mkP(i, p, 0));
  S.players[8] = mkP(8, [1.5, 0, 41], Math.PI, {raise: 1, mood: 4, run: 0.4, phase: lt * 12});
  S.cam = mixC(C([1.2, 1.9, 37.8], [1.5, 1.8, 41], 34), C([1.3, 1.9, 38.6], [1.5, 1.8, 41], 28), u);
  S.focus = [1.5, 0, 41]; S.hud.big = {text: '1-2', color: YEL, t0: 0};
  return [{t0: 0, t1: 9, parts: [{s: 'ONE-TWO', c: YEL}]}];
};
SHOTS.b21 = ({lt, u, S}) => {
  S.sloth = slothBox({ry: 0, chew: 1, eyesL: 0.55, eyesR: 0.55, smile: 0.8, sway: 0.3});
  S.cam = mixC(C([1.2, 1.5, -34.5], [0.2, 1.5, -37.2], 30), C([0.8, 1.5, -35.2], [0.2, 1.5, -37.2], 22), ease(u));
  S.focus = [0, 0, -37];
  return [{t0: 0, t1: 9, parts: [{s: 'STILL CHEWING THE '}, {s: 'SAME LEAF', c: GRN}]}];
};
SHOTS.b22 = ({lt, u, S, dur}) => {
  const f = formation(0);
  S.players = f.map((p, i) => {
    const z = lerp(-12 - (i % 4) * 1.4 - Math.floor(i / 5) * 2.0, -3.5 - (i % 4) * 0.9 - Math.floor(i / 5) * 2.0, ease(u));
    return mkP(i, [p[0] * 0.8 + (i === 0 ? 0 : 0), 0, z + (i === 0 ? 4 : 0)], 0, {run: 1, phase: lt * 14 + i * 1.3, mood: 4, lean: 0.1});
  });
  S.players[11] = mkP(11, [10, 0, -16], 0, {vis: false});
  S.sloth = slothBox({sway: 0.3});
  S.cam = mixC(C([0, 1.5, 1.2], [0, 1.4, -22], 66), C([0, 1.2, 2.6], [0, 1.3, -22], 62), ease(u));
  S.focus = [0, 0, -14];
  return [{t0: 0, t1: 9, parts: [{s: "90'  ", c: YEL}, {s: 'EVERYONE GOES FORWARD'}]}];
};
SHOTS.b23 = ({lt, u, S, dur}) => {
  const y = sstep(0.1, 0.55, lt);
  S.sloth = slothBox({ry: 0, yawn: y, tilt: 0.0, eyesL: 1 - 0.85 * y, eyesR: 1 - 0.85 * y, smile: 0, sway: 0.1});
  S.cam = mixC(C([0.4, 1.8, -34.3], [0.2, 1.7, -37.2], 24), C([0.3, 1.75, -35.2], [0.2, 1.7, -37.2], 16), ease(u));
  S.focus = [0, 0, -37];
  return [{t0: 0, t1: 9, parts: [{s: 'THE SLOTH '}, {s: 'YAWNS', c: BLUE}]}];
};
SHOTS.b24 = ({lt, u, S}) => {
  const ring = [-1.9, -1.4, -0.9, -0.4, 0.1, 0.6, 1.1, 1.6, -2.4, 2.1];
  S.players = formation(0).map((p, i) => {
    if (i === 11) return mkP(11, [8, 0, -33], Math.PI, {mood: 2});
    const a = ring[(i) % ring.length]; const rad = 7 + (i % 3) * 1.6; const pos: V3 = [SLO[0] + Math.sin(a) * rad, 0, SLO[2] + 4 + Math.cos(a) * rad * 0.7];
    return mkP(i, pos, face(pos, SLO), {mood: 2, lean: 0.1});
  });
  S.sloth = slothBox({ry: 0, yawn: 0.1, sway: 0.2, eyesL: 0.7, eyesR: 0.7});
  S.cam = mixC(C([0, 3.2, -22], [0, 1.4, -37], 56), C([0, 5.5, -17], [0, 1.4, -37], 60), ease(u));
  S.focus = [0, 0, -34];
  return [{t0: 0, t1: 9, parts: [{s: 'THE WHOLE STADIUM '}, {s: 'WAITS', c: YEL}]}];
};
// ---- scene 5
const lyingRing = (S: FrameState, lt: number) => {
  const ang = (i: number) => (i / 11) * Math.PI * 2 + 0.3;
  S.players = formation(0).map((p, i) => {
    if (i === 11) return mkP(11, [5.5, 0, -3.5], Math.PI * 0.8, {gest: 1, mood: 1});
    const a = ang(i); const rad = 4.2 + (i % 3) * 0.9; const pos: V3 = [Math.sin(a) * rad, 0, Math.cos(a) * rad];
    return mkP(i, pos, a + Math.PI * (i % 2), {lie: i % 2 ? 1 : -1, mood: 3, scale: 1});
  });
};
SHOTS.b25 = ({lt, u, S}) => {
  lyingRing(S, lt);
  S.sloth = {...slothBase(), mode: 'sit', pos: [0, 0, 0], ry: Math.PI * 1.1, smile: 1, eyesL: 0.7, eyesR: 0.7, medal: false};
  const a = lerp(-0.2, 0.6, ease(u));
  S.cam = C([Math.sin(a) * 9.5, 8.0, -Math.cos(a) * 9.5], [0, 0.3, 0], 50);
  S.focus = [0, 0, 0]; S.hud.whistle = lt < 0.5;
  return [{t0: 0, t1: 9, parts: [{s: 'THE SLOTH '}, {s: 'WINS 2-1', c: RED}]}];
};
SHOTS.b26 = ({lt, u, S, dur}) => {
  lyingRing(S, lt);
  S.sloth = {...slothBase(), mode: 'sit', pos: [0, 0, 0], ry: Math.PI * 1.1, smile: 1, eyesL: 0.4, eyesR: 0.4};
  S.cam = mixC(C([-3.6, 2.4, -5.6], [0, 1.2, 0], 40), C([-3.0, 2.2, -4.8], [0, 1.2, 0], 36), ease(u));
  S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = lt;
  return [];
};
SHOTS.b27 = ({lt, u, S}) => {
  S.sloth = {...slothBase(), mode: 'sit', pos: [0, 0, 0], ry: Math.PI * 1.1, smile: 1, eyesL: 0.5, eyesR: 0.5, medal: true, sway: 0.2};
  S.cam = mixC(C([-1.9, 1.5, -2.4], [0, 2.0, 0], 36), C([-1.2, 1.45, -1.9], [0, 1.95, 0], 32), ease(u));
  S.focus = [0, 0, 0]; S.hud.card = 'motm'; S.hud.cardU = lt;
  return [];
};
SHOTS.b28 = ({lt, u, S}) => {
  S.sloth = {...slothBase(), mode: 'sit', pos: [0, 0, 0], ry: Math.PI * 1.1, smile: 1, eyesL: 0.05, eyesR: 0.05, medal: true, sway: 0.15, tilt: 0.25};
  S.cam = mixC(C([-1.5, 1.5, -2.2], [0, 1.4, 0], 32), C([-2.6, 1.9, -3.6], [0, 1.3, 0], 40), ease(u));
  S.focus = [0, 0, 0]; S.hud.chip = {text: 'ZZZ', color: BLUE};
  return [{t0: 0, t1: 9, parts: [{s: 'NOT TOLD '}, {s: 'YET', c: BLUE}]}];
};
SHOTS.b29 = ({lt, u, S}) => {
  lyingRing(S, lt);
  S.sloth = {...slothBase(), mode: 'sit', pos: [0, 0, 0], ry: Math.PI * 1.1, smile: 1, eyesL: 0.05, eyesR: 0.05, medal: true, sway: 0.15, tilt: 0.25};
  const a = lerp(0.5, 1.4, ease(u));
  S.cam = C([Math.sin(a) * 8, lerp(4.5, 9.5, ease(u)), -Math.cos(a) * 8], [0, 0.3, 0], 50);
  S.focus = [0, 0, 0];
  return [{t0: 0, t1: 9, parts: [{s: 'MANCHESTER UNITED', c: RED}]}, {t0: 1.4, t1: 99, parts: [{s: 'WHO LOSES '}, {s: 'NEXT?', c: YEL}]}];
};

// ------------------------------------------------------------------ public
export function frameState(t: number): FrameState {
  const b = beatAt(t); const lt = Math.max(0, t - b.start); const dur = b.dur;
  const hud: Hud = {score: [0, 0], minute: "0'", caption: null, big: null, timer: null, chip: null, card: null, cardU: 0, flash: 0, whistle: false, showScore: true};
  const S: FrameState = {
    t, bid: b.id, lt, dur,
    players: formation(-14).map((p, i) => mkP(i, p, 0)),
    sloth: slothBase(), ball: {pos: [0, R, 0], rot: [0, 0, 0], vis: false},
    cam: C([0, 6, -30], [0, 1, 0], 50), focus: [0, 0, 0], hud, shakeN: 0, shakeS: 0,
    crowd: {exc: 0.18, slump: 0}, ring: null, tall: false,
  };
  const caps = SHOTS[b.id]?.({lt, dur, u: clamp(lt / dur), t, S});
  const pulse = (t0: number, d: number) => sstep(t0 - 0.15, t0 + 0.2, t) * (1 - sstep(t0 + d - 0.8, t0 + d, t));
  const cheer = Math.max(pulse(GOAL3, 4.2), pulse(BEAT.b20.start - 0.1, 3.2), pulse(BEAT.b22.start, 2.4) * 0.6, pulse(BEAT.b27.start, 1.6) * 0.7);
  const groan = Math.max(pulse(GOAL1, 3.6), pulse(GOAL2, 3.4), pulse(BEAT.b25.start, 7) * 0.7);
  if (b.id !== 'b3') S.crowd = {exc: Math.max(S.crowd.exc, 0.18 + 0.8 * cheer) * (1 - groan), slump: Math.max(S.crowd.slump, groan)};
  const mi = matchInfo(b.id, t); hud.score = mi.score; hud.minute = mi.minute;
  if (caps) { const c = caps.find((x) => lt >= x.t0 && lt < x.t1); hud.caption = c ? {parts: c.parts, glitch: (c as any).glitch} : null; hud.capT = c ? lt - c.t0 : 0; }
  if (hud.big) hud.big.t0 = lt;
  S.shakeN = t - IMPACTS[2].t0; S.shakeS = Math.min(Math.abs(t - IMPACTS[0].t0) < 1 ? t - IMPACTS[0].t0 : 99, Math.abs(t - IMPACTS[1].t0) < 1 ? t - IMPACTS[1].t0 : 99);
  if (S.shakeN < 0 || S.shakeN > 0.6) S.shakeN = 0; if (S.shakeS < 0 || S.shakeS > 0.6) S.shakeS = 0;
  return S;
}
void BEATS; void FPS;
