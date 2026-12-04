import {BEAT, beatAt, clamp, lerp, lerp3, sstep, V3} from './timeline';
import {PlayerS, SlothS, Cam, FrameState, Hud, CapPart, Impact} from './types';

export const RED = '#ff3b3b', YEL = '#ffd84a', BLUE = '#4aa8ff', GRN = '#8be04e', ORG = '#ff9a2a';
const R = 0.26;
const ROSTER: {kit: 'red' | 'gk' | 'ref'; name: string; num: number}[] = [
  {kit: 'gk', name: 'LAMMENS', num: 1}, {kit: 'red', name: 'DALOT', num: 2}, {kit: 'red', name: 'DE LIGT', num: 4}, {kit: 'red', name: 'MAGUIRE', num: 5},
  {kit: 'red', name: 'SHAW', num: 23}, {kit: 'red', name: 'MBEUMO', num: 19}, {kit: 'red', name: 'MAINOO', num: 37}, {kit: 'red', name: 'FERNANDES', num: 8},
  {kit: 'red', name: 'CUNHA', num: 10}, {kit: 'red', name: 'ZIRKZEE', num: 11}, {kit: 'red', name: 'ŠEŠKO', num: 30}, {kit: 'ref', name: '', num: 0},
];
const BASE = {look: '' as PlayerS['look'], prop: '' as PlayerS['prop'], flat: false, hairA: 0.3, hairT: null as V3 | null, hairGold: false, sandwich: false,
  run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0, jump: 0, bike: -1, lie: 0, gest: 0, head: 0, mood: 0, lookYaw: 0, vis: true, scale: 1};
const mkP = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id, ...ROSTER[id], ...BASE, pos, ry, ...o});
const TH_LOOK = (i: number): PlayerS['look'] => (i === 8 ? 'bald' : i === 9 ? 'hair' : i === 10 ? 'tramp' : 'dutch');
const mkT = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id, kit: 'th', name: 'TEN HAG', num: id + 1, ...BASE, look: TH_LOOK(id), gest: id === 10 ? 0 : 2, lean: id === 10 ? 0.12 : 0, pos, ry, ...o});
const formation = (z0: number): V3[] => [
  [0, 0, z0 - 12], [-12, 0, z0], [-4, 0, z0], [4, 0, z0], [12, 0, z0], [-13, 0, z0 + 9], [-5, 0, z0 + 9], [5, 0, z0 + 9], [13, 0, z0 + 9], [-5, 0, z0 + 18], [5, 0, z0 + 18], [9, 0, z0 + 4],
];
const uni = (z0: number, ry = 0, o: Partial<PlayerS> = {}) => formation(z0).map((p, i) => mkP(i, p, ry, o));
const noSloth = (): SlothS => ({vis: false, mode: 'sit', pos: [0, 0, 0], ry: 0, eyesL: 1, eyesR: 1, head: 0, tilt: 0, chew: 0, yawn: 0, sway: 0, hug: false, smile: 0, wave: 0, scale: 1, medal: false});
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
const toLocal = (p: PlayerS, w: V3): V3 => { const dx = w[0] - p.pos[0], dz = w[2] - p.pos[2], c = Math.cos(p.ry), s = Math.sin(p.ry); return [dx * c - dz * s, w[1] - p.jump, dx * s + dz * c]; };
const face = (a: V3, b: V3) => Math.atan2(b[0] - a[0], b[2] - a[2]);

// ------------------------------------------------------------------ key times
export const GOAL_ON = BEAT.b14.start + 0.1;     // Cunha "scores" (1-0 on the board)
export const GOAL_OFF = BEAT.b17.start + 0.15;   // VAR (Ten Hag): disallowed, back to 0-0
export const GOAL_TH = BEAT.b34.start + 1.9;     // the single hair scores for the Ten Hags (0-1)
export const IMPACTS: Impact[] = [{goal: 'N', u: 0.5, v: 0.5, t0: GOAL_ON, amp: 1.0}, {goal: 'S', u: 0.9, v: 0.6, t0: GOAL_TH, amp: 1.0}];
const matchInfo = (bid: string, t: number): {score: [number, number]; minute: string} => {
  const i = BEAT[bid].idx; const mi = (id: string) => BEAT[id].idx;
  let minute = "0'";
  if (i >= mi('b8')) minute = "3'"; if (i >= mi('b10')) minute = "11'"; if (i >= mi('b13')) minute = "19'"; if (i >= mi('b18')) minute = "35'";
  if (i >= mi('b22')) minute = "60'"; if (i >= mi('b27')) minute = "80'"; if (i >= mi('b31')) minute = "90+1'"; if (i >= mi('b36')) minute = 'FT';
  return {score: [t >= GOAL_ON && t < GOAL_OFF ? 1 : 0, t >= GOAL_TH ? 1 : 0], minute};
};

// ------------------------------------------------------------------ the Ten Hags (defending the +z goal, facing United)
const THP: V3[] = [[0, 0, 50], [-4, 0, 43], [0, 0, 43], [4, 0, 43], [-6, 0, 38], [-2, 0, 38], [2, 0, 38], [6, 0, 38], [-4.4, 0, 32], [0, 0, 32], [4.4, 0, 32]];
// every Ten Hag has his own routine: wanders around his spot, looks around, stretches, scratches his head, bounces…
const lifeT = (i: number, t: number, base: V3): Partial<PlayerS> => {
  const ph = i * 1.7 + 0.5, w = 0.55 + 0.1 * (i % 3), ax = 1.3 + 0.15 * (i % 3), az = 0.85;
  const x = base[0] + Math.sin(t * w * 0.5 + ph) * ax, z = base[2] + Math.cos(t * w * 0.42 + ph * 1.3) * az;
  const vx = Math.cos(t * w * 0.5 + ph) * ax * w * 0.5, vz = -Math.sin(t * w * 0.42 + ph * 1.3) * az * w * 0.42;
  const vl = Math.hypot(vx, vz) + 1e-6; const fx = 0.55 * vx / vl, fz = 0.55 * vz / vl - 0.45;
  const P = 6.5 + (i % 4) * 0.8, c = ((t + ph * 2.3) % P) / P;
  const o: Partial<PlayerS> = {pos: [x, 0, z], ry: Math.atan2(fx, fz), run: 0.34, phase: t * 7 + ph, gest: 0, hairA: 0.3 + 0.2 * Math.sin(t * 2.2 + ph)};
  if (c < 0.3) o.gest = 2;                                                      // hands on hips
  else if (c < 0.5) o.lookYaw = 0.8 * Math.sin((c - 0.3) * 30);                // looks around
  else if (c < 0.72) { o.raise = 0.75 * Math.sin(((c - 0.5) / 0.22) * Math.PI); o.lean = -0.1; }  // stretches
  else if (c < 0.88) { o.arms = 0.85 * Math.sin(((c - 0.72) / 0.16) * Math.PI); o.head = 0.15; }  // scratches his head
  else { o.jump = 0.16 * Math.abs(Math.sin((c - 0.88) * 26)); }                 // little bounce
  if (i === 10) o.lean = 0.12;
  return o;
};
const ths = (t: number, over: Partial<Record<number, Partial<PlayerS>>> = {}, opt: {still?: number[]; gk?: boolean; calm?: boolean} = {}): PlayerS[] =>
  THP.map((p, i) => {
    const ov = over[i];
    const fixed = (opt.still ?? []).includes(i) || (ov && ov.pos) || (i === 0 && !opt.gk) || opt.calm;
    return mkT(i, p, Math.PI, {hairA: 0.35 + 0.12 * Math.sin(t * 1.5), ...(fixed ? {} : lifeT(i, t, p)), ...(ov ?? {})});
  });
const withT = (S: FrameState, ts: PlayerS[]) => { S.players = S.players.concat(ts.map((w) => ({...w, id: w.id + 12}))); };
const teamPhoto = (z0: number): PlayerS[] => {
  const back = [1, 2, 0, 3, 4, 9], front = [5, 6, 7, 8, 10]; const out: PlayerS[] = [];
  back.forEach((id, i) => out.push(mkP(id, [(i - 2.5) * 1.7, 0, z0], 0, {mood: 1})));
  front.forEach((id, i) => out.push(mkP(id, [(i - 2) * 1.7, 0, z0 + 1.9], 0, {mood: 1})));
  return out.sort((a, b) => a.id - b.id).concat([mkP(11, [30, 0, z0], 0, {vis: false})]);
};
const UK: V3[] = [[0, 0, -10], [-6, 0, -6.5], [-2, 0, -6.5], [2, 0, -6.5], [6, 0, -6.5], [-6, 0, -3.5], [-2, 0, -3.5], [2, 0, -3.5], [6, 0, -3.5], [-1.2, 0, -1.2], [1.2, 0, -0.8]];
const TK: V3[] = [[0, 0, 13], [-6, 0, 9.5], [-2, 0, 9.5], [2, 0, 9.5], [6, 0, 9.5], [-6, 0, 6.5], [-2, 0, 6.5], [2, 0, 6.5], [-4.4, 0, 4], [0, 0, 3.5], [4.4, 0, 4]];

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]; glitch?: boolean};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const cap = (...parts: CapPart[]): Cap[] => [{t0: 0, t1: 99, parts}];
const crowd = (S: FrameState, exc: number, slump = 0) => { S.crowd = {exc, slump}; };
const chip = (S: FrameState, text: string, sub: string | undefined, color: string) => { S.hud.chip = {text, sub, color}; };

// ---- HOOK: United in formation → the eleven Ten Hags → the three you must know → kick-off
SHOTS.b1 = ({u, S}) => {
  S.players = teamPhoto(-9); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 2.7, 6], [0, 1.2, -9], 60), C([0, 2.4, 4.2], [0, 1.25, -9], 57), ease(u)); S.focus = [0, 0, -8];
  return cap({s: 'MANCHESTER ', t: 0}, {s: 'UNITED', c: RED, t: 0.55});
};
SHOTS.b2 = ({u, S, t}) => {
  S.players = ths(t, {}, {gk: true}); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 8.5, 17], [0, 1.0, 37.5], 54), C([0, 7.6, 19], [0, 1.0, 37.5], 52), ease(u)); S.focus = [0, 0, 36];
  return cap({s: 'VS ', c: YEL, t: 0}, {s: 'ELEVEN ', t: 0.35}, {s: 'TEN HAGS', box: true, t: 0.9});
};
SHOTS.b3 = ({u, S, t}) => {
  S.players = ths(t, {}, {gk: true, still: [8]}); S.hud.showScore = false; crowd(S, 0.6); chip(S, 'TEN HAG 1', 'BALD', YEL);
  S.cam = C([-4.4, 2.3, 23.2], [-4.4, 1.45, 32], 42); S.focus = [-4.4, 0, 32];
  return cap({s: 'TEN HAG 1: ', t: 0}, {s: 'BALD', c: YEL, t: 0.9});
};
SHOTS.b4 = ({u, S, t}) => {
  S.players = ths(t, {9: {hairA: 0.55 + 0.15 * Math.sin(t * 2)}}, {gk: true, still: [9]}); S.hud.showScore = false; crowd(S, 0.6); chip(S, 'TEN HAG 2', 'ONE LONG HAIR', RED);
  S.cam = C([0, 2.5, 23], [0, 2.2, 32], 46); S.focus = [0, 0, 32];
  return cap({s: 'TEN HAG 2: ', t: 0}, {s: 'ONE HAIR', box: true, t: 1.2});
};
SHOTS.b5 = ({u, S, t}) => {
  S.players = ths(t, {}, {gk: true, still: [10]}); S.hud.showScore = false; crowd(S, 0.6); chip(S, 'TEN HAG 3', 'BRIDGE LIFE', BLUE);
  S.cam = C([4.4, 2.2, 23.2], [4.4, 1.4, 32], 42); S.focus = [4.4, 0, 32];
  return cap({s: 'TEN HAG 3: ', t: 0}, {s: 'UNDER A BRIDGE', c: BLUE, t: 0.8});
};
SHOTS.b6 = ({u, S, t}) => {
  S.players = ths(t, {}, {gk: true}); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([-3, 5.4, 20.5], [-1, 1.2, 40], 54), C([3, 5.4, 20.5], [1, 1.2, 40], 54), ease(u)); S.focus = [0, 0, 38];
  return cap({s: 'THE OTHER 8: ', t: 0}, {s: 'VERY DUTCH', c: ORG, t: 0.7});
};
SHOTS.b7 = ({u, S, t, lt}) => {
  const k = (lt - 0.05) / 0.5;
  S.players = UK.map((p, i) => mkP(i, p, 0, i === 10 ? {kick: k >= 0 && k <= 1 ? k : -1} : {})).concat([mkP(11, [30, 0, 0], 0, {vis: false})]);
  withT(S, TK.map((p, i) => mkT(i, p, Math.PI, lifeT(i, t, p))));
  S.ball = {pos: lt < 0.3 ? [0, R, 0] : lerp3([0, R, 0], [-1, R, -2.5], clamp((lt - 0.3) / 0.4)), rot: [0, 0, 0], vis: true};
  S.hud.whistle = lt < 0.3; crowd(S, 0.9);
  S.cam = C([0, 16, -20], [0, 0, 2], 46); S.focus = [0, 0, 2];
  return cap({s: 'KICK-OFF!', c: YEL});
};

// ---- scene 2
SHOTS.b8 = ({u, S, t, lt}) => {
  const l = lt; const k = (lt - 0.25) / 0.6;
  S.players = uni(8, 0); S.players[11].vis = false;
  S.players[7] = mkP(7, [8.6, 0, 22.4], 0, {kick: k >= 0 && k <= 1 ? k : -1, lean: 0.05, mood: 1});
  withT(S, ths(t, {9: {pos: [0, 0, 40]}}));
  const segs: Seg[] = [{t0: 0, t1: 0.55, a: [8.8, R, 23.3], b: [8.8, R, 23.3], h: 0}, {t0: 0.55, t1: 1.95, a: [8.8, R, 23.3], b: [0.3, 3.4, 39.8], h: 2.4}];
  S.ball = {pos: ballOn(segs, l), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.7);
  S.cam = mixC(C([7, 3.8, 12.5], [-0.5, 2.0, 38], 52), C([5.2, 3.4, 15.5], [-0.5, 2.2, 39], 50), ease(u)); S.focus = [0, 0, 32];
  return cap({s: "3'  ", c: YEL}, {s: 'FERNANDES CROSSES'});
};
SHOTS.b9 = ({u, S, t, lt}) => {
  const l = lt + (BEAT.b9.start - BEAT.b8.start);
  S.players = uni(8, 0); S.players[11].vis = false; S.players[7] = mkP(7, [8.6, 0, 22.4], 0, {mood: 4});
  const segs: Seg[] = [{t0: 0.55, t1: 1.95, a: [8.8, R, 23.3], b: [0.3, 3.4, 39.8], h: 2.4}];
  const bp = ballOn(segs, l); const th = mkT(9, [0, 0, 40], Math.PI, {hairA: 0.5});
  th.hairT = l > 1.55 ? toLocal(th, l >= 1.95 ? [0.3, 3.4, 39.8] : bp) : null; th.mood = l > 1.95 ? 4 : 0;
  withT(S, ths(t, {9: {}}).map((w) => (w.id === 9 ? th : w)));
  S.ball = {pos: bp, rot: [0, 0, 0], vis: true}; S.ball.rot = spin(bp); crowd(S, 0.7);
  S.cam = C([6.0, 3.4, 31.5], [0, 2.8, 40], 46); S.focus = [0, 0, 40];
  return cap({s: 'THE SINGLE HAIR ', t: 0}, {s: 'GRABS IT', box: true, t: 1.0});
};
const SW: V3 = [4.4, 2.5, 40];
const lob = (l: number): V3 => ballOn([{t0: 0.85, t1: BEAT.b12.start - BEAT.b10.start + 0.9, a: [-2, R, 29.4], b: [SW[0], SW[1] + 0.12, SW[2]], h: 12}], l);
SHOTS.b10 = ({u, S, t, lt}) => {
  const k = (lt - 0.5) / 0.6;
  S.players = uni(10, 0); S.players[11].vis = false;
  S.players[5] = mkP(5, [lerp(-4.5, -2, sstep(0, 0.7, lt)), 0, lerp(22, 28.6, sstep(0, 0.7, lt))], 0, {run: lt < 0.7 ? 1 : 0.2, phase: lt * 13, kick: k >= 0 && k <= 1 ? k : -1, lean: 0.1});
  withT(S, ths(t));
  S.ball = {pos: lt < 0.85 ? [-2, R, 29.4] : lob(lt), rot: [0, 0, 0], vis: true}; crowd(S, 0.7);
  S.cam = mixC(C([-7, 2.6, 18], [-1, 4.6, 33], 56), C([-6.5, 3.2, 19.5], [0, 8, 36], 58), ease(u)); S.focus = [-1, 0, 32];
  return cap({s: "11'  ", c: YEL}, {s: 'MBEUMO SHOOTS'});
};
SHOTS.b11 = ({u, S, t, lt}) => {
  const l = lt + (BEAT.b11.start - BEAT.b10.start); const up = sstep(0.1, 0.8, lt);
  S.players = uni(10, 0); S.players[11].vis = false; S.players[5] = mkP(5, [-2, 0, 28.6], 0, {mood: 2});
  withT(S, ths(t, {10: {pos: [4.4, 0, 40], raise: up, gest: 0, mood: 1}, 9: {pos: [-1, 0, 37]}, 6: {pos: [0, 0, 38]}, 7: {pos: [9, 0, 38]}}));
  S.props.sandwich = {pos: [SW[0], lerp(1.2, SW[1], up), SW[2]], ry: 0.2};
  S.ball = {pos: lob(l), rot: [0, 0, 0], vis: true}; crowd(S, 0.7); chip(S, 'A SANDWICH', undefined, YEL);
  S.cam = C([4.4, 2.9, 32.2], [4.4, 2.7, 40], 44); S.focus = [4, 0, 38];
  return cap({s: 'TEN HAG 3 ', t: 0}, {s: 'PULLS OUT A ', t: 0.5}, {s: 'SANDWICH', c: YEL, box: true, t: 1.1});
};
SHOTS.b12 = ({u, S, t, lt}) => {
  const l = lt + (BEAT.b12.start - BEAT.b10.start); const land = BEAT.b12.start - BEAT.b10.start + 0.9;
  S.players = uni(10, 0); S.players[11].vis = false; S.players[5] = mkP(5, [-2, 0, 28.6], 0, {mood: 2});
  withT(S, ths(t, {10: {pos: [4.4, 0, 40], raise: 1, gest: 0, mood: 4, lean: 0.05}, 9: {pos: [-1, 0, 37], mood: 4}, 6: {pos: [0, 0, 38]}, 7: {pos: [9, 0, 38]}}).map((w) => (w.id - 12 >= 0 && w.id - 12 < 8 ? {...w, mood: 4} : w)));
  S.props.sandwich = {pos: [SW[0], SW[1] - (l > land ? 0.08 * Math.exp(-(l - land) * 5) * Math.abs(Math.cos((l - land) * 14)) : 0), SW[2]], ry: 0.2};
  S.ball = {pos: l < land ? lob(l) : [SW[0], SW[1] + 0.1, SW[2]], rot: [0, 0, 0], vis: true}; crowd(S, 0.7);
  S.cam = C([4.4, 2.9, 32.2], [4.4, 2.7, 40], 40); S.focus = [4, 0, 38];
  return cap({s: 'THE BALL LANDS IN THE ', t: 0}, {s: 'SANDWICH', c: YEL, t: 1.3});
};
SHOTS.b13 = ({u, S, t, lt}) => {
  const k = (lt - 0.55) / 0.6;
  S.players = uni(14, 0); S.players[11].vis = false;
  S.players[8] = mkP(8, [lerp(4, 1.4, sstep(0, 0.9, lt)), 0, lerp(23, 34.6, sstep(0, 0.9, lt))], 0, {run: lt < 0.9 ? 1 : 0.2, phase: lt * 14, kick: k >= 0 && k <= 1 ? k : -1, lean: 0.1, mood: 4});
  withT(S, ths(t));
  const t1 = BEAT.b14.start - BEAT.b13.start + 0.1;
  const segs: Seg[] = [{t0: 0, t1: 1.05, a: [lerp(4, 1.4, 1), R, 35.6], b: [1.4, R, 35.6], h: 0}, {t0: 1.05, t1, a: [1.4, R, 35.6], b: [-1.6, 0.7, 52.9], h: 0.3}];
  S.ball = {pos: lt < 0.9 ? [lerp(4, 1.4, sstep(0, 0.9, lt)) + 0.2, R, lerp(23, 34.6, sstep(0, 0.9, lt)) + 1.1] : ballOn(segs, lt), rot: [0, 0, 0], vis: true}; crowd(S, 0.8);
  S.cam = C([5.8, 2.7, 22], [0, 1.4, 40], 48); S.focus = [1, 0, 36];
  return cap({s: "19'  ", c: YEL}, {s: 'CUNHA SCORES!', c: GRN, t: 0.7});
};
SHOTS.b14 = ({u, S, t, lt}) => {
  S.players = uni(14, 0); S.players[11].vis = false;
  S.players[8] = mkP(8, [lerp(1.4, 6, ease(clamp(lt / 1.8))), 0, lerp(36.4, 40, ease(clamp(lt / 1.8)))], 0.8, {raise: 1, mood: 4, run: 0.7, phase: lt * 11});
  [5, 6, 7, 9].forEach((id, i) => { S.players[id] = mkP(id, [lerp(-3 + i * 2, 4 + i, ease(clamp(lt / 2))), 0, lerp(26, 38, ease(clamp(lt / 2)))], 0.3, {raise: 0.8, mood: 4, run: 0.8, phase: lt * 12 + i}); });
  withT(S, ths(t, {0: {lookYaw: 0.5, gest: 0}}));
  S.ball = {pos: [-1.5, 0.45, 53.4], rot: [0, 0, 0], vis: true}; crowd(S, 0.95); S.hud.big = {text: '1-0', color: YEL, t0: 0};
  S.cam = C([8, 3.4, 40], [0.5, 1.5, 49], 52); S.focus = [0, 0, 46];
  return cap({s: 'THE STADIUM ', t: 0}, {s: 'ERUPTS!', c: YEL, t: 0.7});
};
const VAR_P: V3 = [-11.6, 0, 22.1];
SHOTS.b15 = ({u, S, t, lt}) => {
  S.players = uni(14, 0).slice(0, 12); S.players[11].vis = false; S.players[0].vis = false;
  S.props.varBooth = true; crowd(S, 0.5);
  S.players.push(mkT(13, VAR_P, 1.77, {look: 'bald', prop: 'sit', gest: 0, lookYaw: 0, mood: 0}));
  S.players.push(mkP(11, [-6.5, 0, 24.5], -1.3, {vis: true, gest: 1}));
  chip(S, 'VAR CHECK…', 'REVIEWING', BLUE);
  S.cam = C([-3.4, 2.9, 18.6], [-11, 1.5, 22], 48); S.focus = [-9, 0, 22];
  return cap({s: 'BUT WAIT… ', t: 0}, {s: 'VAR CHECKS', c: BLUE, t: 0.7});
};
SHOTS.b16 = ({u, S, t, lt}) => {
  S.players = []; S.props.varBooth = true; crowd(S, 0.5);
  S.players.push(mkT(13, VAR_P, 1.77, {look: 'bald', prop: 'sit', gest: 0, lookYaw: -0.3 * sstep(0.2, 0.8, lt), mood: 3, lean: 0.05}));
  S.players.push(mkP(11, [-6.5, 0, 24.5], -1.3, {gest: 1}));
  S.cam = C([-6.2, 2.1, 19.5], [-11.2, 1.45, 22], 42); S.focus = [-10, 0, 22];
  return cap({s: 'TEN HAG ', t: 0}, {s: 'IS THE ', t: 0.5}, {s: 'VAR', c: RED, box: true, t: 1.0});
};
SHOTS.b17 = ({u, S, t, lt}) => {
  S.players = uni(14, 0); S.players[11].vis = false;
  [5, 6, 7, 9].forEach((id, i) => { S.players[id] = mkP(id, [-3 + i * 2.4, 0, 38 + (i % 2)], Math.PI * 0.1, {arms: 1, mood: 3}); });
  S.players[8] = mkP(8, [1.4, 0, 36.4], 0.3, {kneel: 1, arms: 1, mood: 3, head: 0.3});
  withT(S, ths(t, {0: {gest: 0, lookYaw: 0.4}}));
  S.hud.big = {text: 'NO GOAL', color: RED, t0: 0}; chip(S, 'REASON:', 'LACK OF CONTEXT', YEL); crowd(S, 0.2, 0.6);
  S.cam = C([4.5, 3.2, 28], [0, 1.4, 41], 52); S.focus = [0, 0, 38];
  return [];
};

// ---- scene 3: the process, the walk-off, the miss
const HUDDLE: V3 = [0, 0, 10];
SHOTS.b18 = ({u, S, t, lt}) => {
  S.players = UK.map((p, i) => mkP(i, p, 0, {mood: 1})).concat([mkP(11, [3, 0, 2], 0.8, {gest: 1})]);
  withT(S, TK.map((p, i) => { const a = (i / 11) * Math.PI * 2 + 0.3; const q: V3 = [HUDDLE[0] + Math.sin(a) * 2.6, 0, HUDDLE[2] + Math.cos(a) * 2.6]; return mkT(i, i === 8 ? HUDDLE : q, i === 8 ? Math.PI : face(q, HUDDLE)); }));
  S.hud.whistle = lt < 0.4; crowd(S, 0.4);
  S.cam = C([0, 9, -7], [0, 1, 8], 54); S.focus = [0, 0, 8];
  return cap({s: "35'  ", c: YEL}, {s: 'TIME-OUT'});
};
const meeting = (S: FrameState, t: number, lt: number, boardU: number, mood: number) => {
  S.players = [];
  const others = [0, 1, 2, 3, 4, 5, 6, 7, 9, 10];
  others.forEach((id, k) => { const row = k < 5 ? 0 : 1; const x = (k % 5 - 2) * 1.6 + (row ? 0.8 : 0); S.players.push(mkT(id, [x, 0, 4.6 + row * 1.9], 0, {mood, gest: mood === 3 ? 0 : 2, arms: mood === 3 && id % 2 ? 0.8 : 0, lookYaw: 0.25 * Math.sin(t * 1.4 + id)})); });
  S.players.push(mkT(8, [-1.9, 0, 9.0], Math.PI, {gest: boardU >= 1 ? 1 : 0, mood: mood === 3 ? 3 : 0, head: mood === 3 ? 0.2 : 0, arms: mood === 3 ? 0.9 : 0}));
  S.props.board = {pos: [0.2, 0, 9.6], ry: Math.PI, u: boardU}; crowd(S, 0.3);
};
SHOTS.b19 = ({u, S, t, lt}) => {
  meeting(S, t, lt, sstep(0.3, 2.0, lt), 0);
  S.cam = C([0, 3.6, -2.4], [0, 1.9, 10], 48); S.focus = [0, 0, 9];
  return cap({s: 'TEN HAG ', t: 0}, {s: 'UNROLLS A WHITEBOARD', c: YEL, t: 0.6});
};
SHOTS.b20 = ({u, S, t, lt}) => {
  meeting(S, t, lt, 1, 0);
  S.cam = mixC(C([0, 3.6, -2.4], [0, 1.9, 10], 48), C([0, 3.3, -0.6], [0, 1.9, 10], 44), ease(u)); S.focus = [0, 0, 9];
  return cap({s: 'THE ', t: 0}, {s: 'PROCESS', box: true, t: 0.15});
};
SHOTS.b21 = ({u, S, t, lt}) => {
  meeting(S, t, lt, 1, 3); chip(S, '? ? ?', undefined, YEL);
  S.cam = C([0, 3.3, -0.6], [0, 1.9, 10], 44); S.focus = [0, 0, 9];
  return [{t0: 0, t1: 1.2, parts: [{s: 'NOBODY UNDERSTANDS IT', c: YEL}]}, {t0: 1.2, t1: 99, parts: [{s: 'INCLUDING ', t: 0}, {s: 'TEN HAG', c: RED, t: 0.3}]}];
};
SHOTS.b22 = ({u, S, t, lt}) => {
  S.players = UK.map((p, i) => mkP(i, [p[0], 0, p[2] + 6], 0, {mood: 1})).concat([mkP(11, [3, 0, 8], 0.8, {})]);
  withT(S, TK.map((p, i) => mkT(i, [p[0], 0, p[2] + 6], Math.PI, lifeT(i, t, [p[0], 0, p[2] + 6]))));
  crowd(S, 0.4);
  S.cam = C([0, 16, -14], [0, 0, 8], 46); S.focus = [0, 0, 8];
  return cap({s: "60'", c: YEL});
};
SHOTS.b22b = ({u, S, t, lt}) => {
  S.players = []; withT(S, ths(t, {}, {gk: true}).map((w) => ({...w, id: w.id - 12 + 0}))); S.players = S.players.map((w, i) => ({...w, id: i}));
  S.players.forEach((p) => { p.mood = 1; });
  crowd(S, 0.4); S.cam = C([0, 6.5, 17], [0, 1, 37], 52); S.focus = [0, 0, 36];
  return cap({s: 'ALL ', t: 0}, {s: 'ELEVEN', c: YEL, t: 0.3});
};
const PRESS_X = 16.9;
const pressPos = (i: number): V3 => [PRESS_X, 0, 29.8 + i * 0.84];
SHOTS.b23 = ({u, S, t, lt, dur}) => {
  const k = sstep(0.2, 1.9, lt);
  S.players = uni(0, 0).slice(0, 12); S.players[11].vis = false; S.players.forEach((p) => { p.pos = [p.pos[0] * 0.9, 0, p.pos[2] + 14]; p.mood = 1; });
  S.players.push(...THP.map((p, i) => mkT(i + 12, lerp3(p, pressPos(i), k), k < 0.98 ? -1.2 : -Math.PI / 2, {run: k > 0 && k < 0.98 ? 1 : 0, phase: lt * 14 + i, look: TH_LOOK(i), gest: k >= 0.98 ? 3 : 0, mood: 4})));
  S.props.press = true; crowd(S, 0.5);
  S.cam = C([-3, 5.5, 22], [10, 1.3, 33], 56); S.focus = [10, 0, 34];
  return [{t0: 0, t1: 1.2, parts: [{s: 'ALL WALK OFF', c: YEL}]}, {t0: 1.2, t1: 99, parts: [{s: 'FOR A ', t: 0}, {s: 'PRESS CONFERENCE', c: RED, t: 0.25}]}];
};
const pressRoom = (S: FrameState, t: number, mood = 4) => {
  S.players.push(...THP.map((p, i) => mkT(i + 12, pressPos(i), -Math.PI / 2, {gest: 3, mood, jump: 0, hairA: 0.3 + 0.1 * Math.sin(t * 2)})));
  S.props.press = true;
};
SHOTS.b24 = ({u, S, t, lt}) => {
  S.players = uni(30, 0).slice(0, 12); S.players.forEach((p) => { p.pos = [p.pos[0] * 0.5, 0, 42 + (p.pos[2] - 30) * 0.15 + (p.id % 3)]; p.mood = 1; });
  S.players[9] = mkP(9, [0.5, 0, 50.4], 0, {mood: 1}); S.players[11] = mkP(11, [6.2, 0, 49.4], -2.2, {});
  S.players[0].vis = false;
  pressRoom(S, t); S.props.flagA = 0;
  S.ball = {pos: [0.5, R, 51.2], rot: [0, 0, 0], vis: true}; crowd(S, 0.5);
  S.cam = C([-3.2, 2.6, 43.5], [1.2, 1.2, 51.5], 44); S.focus = [1, 0, 50];
  return [{t0: 0, t1: 1.2, parts: [{s: 'EMPTY ', t: 0}, {s: 'NET', c: YEL, t: 0.3}]}, {t0: 1.2, t1: 99, parts: [{s: 'ONE ', t: 0}, {s: 'METER OUT', c: YEL, t: 0.3}]}];
};
SHOTS.b25 = ({u, S, t, lt}) => {
  S.players = uni(30, 0).slice(0, 12); S.players.forEach((p) => { p.pos = [p.pos[0] * 0.5, 0, 42 + (p.pos[2] - 30) * 0.15 + (p.id % 3)]; p.mood = 1; });
  const kk = (lt - 0.0) / 0.5; S.players[0].vis = false;
  const segs: Seg[] = [{t0: 0.28, t1: 0.65, a: [0.5, R, 51.3], b: [3.66, 0.35, 52.5], h: 0.1}, {t0: 0.65, t1: 1.3, a: [3.66, 0.35, 52.5], b: [6.0, 1.15, 49.6], h: 0.8}, {t0: 1.3, t1: 2.2, a: [6.0, 1.15, 49.6], b: [9.1, 0.6, 52.0], h: 0.7}, {t0: 2.2, t1: 99, a: [9.1, 0.6, 52.0], b: [11.5, R, 53.0], h: 0.2}];
  S.players[9] = mkP(9, [0.5, 0, 50.4], 0, {kick: kk >= 0 && kk <= 1 ? kk : -1, mood: 4, lean: 0.1});
  const hit = lt > 1.3 ? clamp((lt - 1.3) / 0.3) : 0;
  S.players[11] = mkP(11, [6.2, 0, 49.4], -2.2, {head: -0.5 * hit, lean: -0.4 * hit, mood: hit > 0 ? 2 : 0, lie: 0});
  pressRoom(S, t, 4);
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  S.props.flagA = lt > 2.2 ? 0.45 * Math.exp(-(lt - 2.2) * 2.5) * Math.cos((lt - 2.2) * 16) : 0; crowd(S, 0.3, 0.4);
  S.cam = C([3, 3.2, 41.5], [4.8, 1.2, 51], 50); S.focus = [4, 0, 50];
  return [{t0: 0, t1: 0.5, parts: [{s: 'MISSES!', c: RED}]}, {t0: 0.5, t1: 1.2, parts: [{s: 'POST!', c: YEL}]}, {t0: 1.2, t1: 2.1, parts: [{s: 'REFEREE!', c: BLUE}]}, {t0: 2.1, t1: 99, parts: [{s: 'CORNER FLAG!', c: GRN}]}];
};
SHOTS.b26 = ({u, S, t, lt}) => {
  S.players = []; pressRoom(S, t, 4); S.players.forEach((p, i) => { if (i === 8) p.gest = 3; p.hairA = 0.4; });
  S.hud.flash = Math.max(0, Math.sin(t * 37) * Math.sin(t * 13)) > 0.8 ? 0.5 : 0; crowd(S, 0.2);
  S.cam = C([8.6, 2.9, 32.4], [16.9, 1.5, 34.2], 50); S.focus = [16, 0, 34];
  return cap({s: 'IT’S ABOUT ', t: 0}, {s: 'CONTEXT', box: true, t: 0.35});
};

// ---- scene 4
const defence = (): PlayerS[] => { const f = uni(-20, 0); f[0] = mkP(0, [0, 0, -51.2], 0, {mood: 2}); f[3] = mkP(3, [0.4, 0, -41.4], 0, {mood: 1}); f[11].vis = false; return f; };
const centreScene = (S: FrameState, t: number, lt: number) => {
  S.players = [mkP(9, [-1.7, 0, 6.6], Math.PI / 2, {gest: 0}), mkT(8, [1.7, 0, 6.6], -Math.PI / 2, {gest: 1, mood: 1})];
  crowd(S, 0.3);
};
SHOTS.b27 = ({u, S, t, lt}) => {
  centreScene(S, t, lt); S.props.cover = {pos: [0, 0, 7.2], u: 0};
  S.cam = C([-10.5, 3.2, -1.5], [0, 1.4, 7], 50); S.focus = [0, 0, 7];
  return cap({s: "80'  ", c: YEL}, {s: 'TEN HAG SELLS A STRIKER'});
};
SHOTS.b28 = ({u, S, t, lt}) => {
  centreScene(S, t, lt); S.props.cover = {pos: [0, 0, 7.2], u: 0}; S.players[1].gest = 1;
  S.hud.big = {text: '£80M', color: YEL, t0: 0};
  S.cam = C([10.5, 3.2, -1.5], [0, 1.4, 7], 50); S.focus = [0, 0, 7];
  return cap({s: 'A NEW STRIKER: ', t: 0}, {s: '80 MILLION', c: YEL, t: 0.8});
};
const cutout = (): PlayerS => mkT(13, [0, 0, 7.2], Math.PI, {look: 'cut', flat: true, gest: 0, mood: 1});
SHOTS.b29 = ({u, S, t, lt}) => {
  centreScene(S, t, lt); S.props.cover = {pos: [0, 0, 7.2], u: sstep(0.1, 0.5, lt)};
  if (lt > 0.2) S.players.push(cutout());
  S.cam = C([0, 2.5, -3.2], [0, 1.4, 7.2], 44); S.focus = [0, 0, 7];
  return cap({s: 'IT’S A ', t: 0}, {s: 'CARDBOARD CUTOUT', box: true, t: 0.35});
};
SHOTS.b30 = ({u, S, t, lt}) => {
  S.players = [cutout(), mkP(9, [-2.2, 0, 6.2], 0.4, {raise: 0.9, mood: 4, jump: 0.15 * Math.abs(Math.sin(t * 9))}), mkP(7, [2.2, 0, 6.2], -0.4, {raise: 0.9, mood: 4, jump: 0.15 * Math.abs(Math.sin(t * 9 + 1))}), mkP(8, [-1.2, 0, 4.6], 0.2, {raise: 0.9, mood: 4, jump: 0.12 * Math.abs(Math.sin(t * 8))}), mkP(5, [1.2, 0, 4.6], -0.2, {raise: 0.9, mood: 4, jump: 0.12 * Math.abs(Math.sin(t * 8 + 2))})];
  crowd(S, 0.6); chip(S, 'SIGNED', '£80M', GRN);
  S.cam = C([0, 2.9, -3.4], [0, 1.4, 6.6], 48); S.focus = [0, 0, 7];
  return cap({s: 'UNITED ', c: RED}, {s: 'SIGN HIM'});
};
const attackTH = (t: number, over: Partial<Record<number, Partial<PlayerS>>> = {}): PlayerS[] => THP.map((p, i) => {
  const base: V3 = [p[0], 0, -p[2] + 8]; const ov = over[i]; const life = ov && ov.pos ? {} : lifeT(i, t, base);
  return mkT(i + 12, base, Math.PI, {hairA: 0.35 + 0.12 * Math.sin(t * 1.5), ...life, ...(ov ?? {})});
});
SHOTS.b31 = ({u, S, t, lt}) => {
  S.players = defence(); S.players.push(...attackTH(t, {}));
  crowd(S, 0.5);
  S.cam = C([0, 7.5, -7], [0, 1, -38], 54); S.focus = [0, 0, -38];
  return cap({s: "90+1'  ", c: YEL}, {s: 'LAST MINUTE'});
};
SHOTS.b32 = ({u, S, t, lt, dur}) => {
  const k = (lt - 0.4) / 0.5;
  S.players = defence(); S.players.push(...attackTH(t, {9: {pos: [0.4, 0, -46.6]}, 4: {pos: [33.1, 0, -51.7], ry: -Math.PI / 2, kick: k >= 0 && k <= 1 ? k : -1}}));
  const t1 = dur + 0.7;
  const segs: Seg[] = [{t0: 0, t1: 0.6, a: [33.7, R, -52.1], b: [33.7, R, -52.1], h: 0}, {t0: 0.6, t1, a: [33.7, R, -52.1], b: [0.5, 2.7, -47.0], h: 3.0}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.5);
  S.cam = C([26.5, 2.9, -44], [33.2, 1.0, -51.8], 44); S.focus = [30, 0, -50];
  return cap({s: 'CORNER FOR THE ', t: 0}, {s: 'TEN HAGS', c: YEL, box: true, t: 0.6});
};
const hairGoal = (S: FrameState, t: number, lt: number, l: number) => {
  // l = time since b33 start. The hair holds the ball, winds up and whips it so that it hits the net exactly at GOAL_TH
  const goalAt = GOAL_TH - BEAT.b33.start, rel = goalAt - 0.35;
  const jumpU = clamp((l - 0.35) / 1.1); const jump = 1.0 * Math.sin(Math.PI * jumpU);
  S.players = defence(); S.players[0] = mkP(0, [0, 0, -51.4], 0, {mood: 2, arms: sstep(rel - 1.0, rel - 0.6, l), jump: l > rel - 1.0 ? 0.4 * Math.sin(Math.PI * clamp((l - rel + 1.0) / 0.9)) : 0});
  const whip = sstep(rel - 0.1, rel + 0.1, l);
  const th = mkT(9, [0.4, 0, -46.6], Math.PI, {jump, mood: 4, hairA: l < rel - 0.1 ? lerp(0.5, -1.2, sstep(1.0, rel - 0.1, l)) : lerp(-1.2, 2.3, whip)});
  if (l >= 0.7 && l < rel) th.hairT = toLocal(th, [0.5, 2.55 + jump, -47.0]);
  S.players.push(th, ...attackTH(t, {9: {pos: [0.4, 0, -46.6]}}).filter((w) => w.id !== 21));
  S.ball = {pos: l < 0.7 ? ballOn([{t0: -0.7, t1: 0.7, a: [33.7, R, -52.1], b: [0.5, 2.7, -47], h: 3.0}], l) : l < rel ? [0.5, 2.55 + jump, -47.0] : l < goalAt ? ballOn([{t0: rel, t1: goalAt, a: [0.5, 2.9, -47.2], b: [0.9, 0.7, -53.0], h: 0}], l) : [0.9, R, -53.2], rot: [0, 0, 0], vis: true};
  S.ball.rot = spin(S.ball.pos); crowd(S, 0.5, 0);
};
SHOTS.b33 = ({u, S, t, lt}) => {
  hairGoal(S, t, lt, lt);
  S.players = S.players.filter((p) => p.id !== 16 || true);
  S.cam = C([6.8, 3.0, -41.5], [0.4, 1.9, -49.5], 50); S.focus = [0, 0, -46];
  return cap({s: 'TEN HAG 2 ', t: 0}, {s: 'JUMPS', c: RED, t: 0.6});
};
SHOTS.b34 = ({u, S, t, lt}) => {
  hairGoal(S, t, lt, lt + (BEAT.b34.start - BEAT.b33.start));
  S.cam = C([6.8, 3.0, -41.5], [0.4, 1.9, -49.5], 50); S.focus = [0, 0, -46];
  return [{t0: 0, t1: 1.5, parts: [{s: 'THE LONG HAIR ', t: 0}, {s: 'WHIPS IT', c: YEL, t: 0.9}]}, {t0: 1.5, t1: 99, parts: [{s: 'STRAIGHT INTO THE ', t: 0}, {s: 'NET!', c: RED, box: true, t: 0.4}]}];
};
SHOTS.b35 = ({u, S, t, lt}) => {
  hairGoal(S, t, lt, lt + (BEAT.b35.start - BEAT.b33.start));
  S.players.forEach((p) => { if (p.kit === 'th') { p.raise = 0.9; p.mood = 4; p.jump = 0.15 * Math.abs(Math.sin(t * 8 + p.id)); } });
  S.hud.big = {text: '0-1', color: RED, t0: 0}; crowd(S, 0.2, 1);
  S.cam = C([6.8, 3.0, -41.5], [0.4, 1.7, -49.5], 52); S.focus = [0, 0, -48];
  return cap({s: 'NIL-ONE', c: RED});
};

// ---- scene 5: full time
const celebrate = (S: FrameState, t: number) => {
  const ang = (i: number) => (i / 11) * Math.PI * 2 + 0.3;
  S.players = uni(0, 0).slice(0, 11).map((p, i) => { const a = ang(i), rad = 4.6 + (i % 3) * 0.9; return mkP(i, [Math.sin(a) * rad, 0, Math.cos(a) * rad], a + Math.PI * (i % 2), {lie: i % 2 ? 1 : -1, mood: 3}); });
  S.players.push(...THP.map((p, i) => { const a = (i / 11) * Math.PI * 2, rad = 1.5; return mkT(i + 12, [Math.sin(a) * rad, 0, Math.cos(a) * rad], Math.PI + a * 0.5, {raise: 0.9, gest: 0, mood: 4, jump: 0.14 * Math.abs(Math.sin(t * 6 + i)), hairA: 0.3 + 0.2 * Math.sin(t * 3)}); }));
  crowd(S, 0.1, 1);
};
SHOTS.b36 = ({u, S, t, lt}) => {
  celebrate(S, t); S.hud.whistle = lt < 0.5; const a = lerp(-0.2, 0.5, ease(u));
  S.cam = C([Math.sin(a) * 10.5, 9, -Math.cos(a) * 10.5], [0, 0.4, 0], 50); S.focus = [0, 0, 0];
  return cap({s: 'FULL TIME', c: YEL, t: 0}, {s: ' • TEN HAGS 1', t: 0.9});
};
SHOTS.b37 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(0.5, 1.0, ease(u));
  S.cam = C([Math.sin(a) * 8.5, 5.6, -Math.cos(a) * 8.5], [0, 0.6, 0], 50); S.focus = [0, 0, 0]; S.hud.big = {text: '0-1', color: RED, t0: lt};
  return cap({s: 'MANCHESTER UNITED: ', c: RED, t: 0}, {s: '0', t: 0.9});
};
const statsRows = [{label: 'POSSESSION', a: 99, b: 1, pa: 0.99, t: 0.3}, {label: 'SHOTS', a: 27, b: 0, pa: 1, t: 2.4}, {label: 'CONTEXT', a: '0', b: '∞', pa: 0.02, t: 4.95}];
SHOTS.b38 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(1.0, 1.6, ease(u));
  S.cam = C([Math.sin(a) * 8.6, 4.3, -Math.cos(a) * 8.6], [0, 1.0, 0], 48); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = lt; S.hud.stats = {rows: statsRows};
  return [];
};
SHOTS.b39 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(1.6, 1.9, ease(u)); const l = lt + (BEAT.b39.start - BEAT.b38.start);
  S.cam = C([Math.sin(a) * 8.6, 4.3, -Math.cos(a) * 8.6], [0, 1.0, 0], 48); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = l; S.hud.stats = {rows: statsRows};
  return [];
};
SHOTS.b40 = ({u, S, t, lt}) => {
  celebrate(S, t); S.players = S.players.map((p) => (p.id === 21 ? {...p, pos: [0, 0, 0.3] as V3, ry: Math.PI, hairGold: true, raise: 1, jump: 0.1 * Math.abs(Math.sin(t * 8)), hairA: 0.2} : p));
  S.cam = C([0, 3.2, -6.2], [0, 2.3, 0], 44); S.focus = [0, 0, 0]; S.hud.card = 'motm'; S.hud.cardU = lt; chip(S, 'THE SINGLE HAIR', undefined, YEL);
  return [];
};
SHOTS.b41 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(1.9, 3.0, ease(u));
  S.cam = C([Math.sin(a) * lerp(8, 15, u), lerp(4.5, 16, u), -Math.cos(a) * lerp(8, 15, u)], [0, 0.4, 0], 50); S.focus = [0, 0, 0];
  return [{t0: 0, t1: 1.5, parts: [{s: 'WHO LOSES '}, {s: 'NEXT?', c: YEL}]}, {t0: 1.5, t1: 99, parts: [{s: 'MANCHESTER UNITED', c: RED}]}];
};

// ------------------------------------------------------------------ public
export function frameState(t: number): FrameState {
  const b = beatAt(t); const lt = Math.max(0, t - b.start); const dur = b.dur;
  const hud: Hud = {score: [0, 0], minute: "0'", caption: null, big: null, timer: null, chip: null, card: null, cardU: 0, flash: 0, whistle: false, showScore: true};
  const S: FrameState = {
    t, bid: b.id, lt, dur, players: [], sloth: noSloth(), ball: {pos: [0, R, 0], rot: [0, 0, 0], vis: false},
    cam: C([0, 6, -30], [0, 1, 0], 50), focus: [0, 0, 0], hud, shakeN: 0, shakeS: 0, crowd: {exc: 0.3, slump: 0}, ring: null, tall: false, tree: false, props: {},
  };
  const caps = SHOTS[b.id]?.({lt, dur, u: clamp(lt / dur), t, S});
  const mi = matchInfo(b.id, t); hud.score = mi.score; hud.minute = mi.minute;
  if (caps) { const c = caps.find((x) => lt >= x.t0 && lt < x.t1); hud.caption = c ? {parts: c.parts, glitch: c.glitch} : null; hud.capT = c ? lt - c.t0 : 0; }
  if (hud.big) hud.big.t0 = lt;
  const pulse = (t0: number, d: number) => sstep(t0 - 0.15, t0 + 0.2, t) * (1 - sstep(t0 + d - 0.8, t0 + d, t));
  const cheer = Math.max(pulse(GOAL_ON, GOAL_OFF - GOAL_ON + 0.2), pulse(BEAT.b30.start, 1.6) * 0.8);
  const groan = Math.max(pulse(GOAL_OFF, 3.0), pulse(GOAL_TH, 4), pulse(BEAT.b36.start, 12) * 0.8);
  S.crowd = {exc: Math.max(S.crowd.exc, 0.18 + 0.8 * cheer) * (1 - groan), slump: Math.max(S.crowd.slump, groan)};
  S.shakeN = t - IMPACTS[0].t0; S.shakeS = t - IMPACTS[1].t0;
  if (S.shakeN < 0 || S.shakeN > 0.6) S.shakeN = 0; if (S.shakeS < 0 || S.shakeS > 0.6) S.shakeS = 0;
  return S;
}
