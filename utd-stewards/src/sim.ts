import {BEAT, beatAt, clamp, lerp, lerp3, sstep, V3} from './timeline';
import {PlayerS, SlothS, Cam, FrameState, Hud, CapPart, Impact} from './types';

export const RED = '#ff3b3b', YEL = '#ffd84a', BLUE = '#4aa8ff', GRN = '#8be04e', SKY = '#7cc4f2';
const R = 0.26;
const ROSTER: {kit: 'red' | 'gk' | 'ref'; name: string; num: number}[] = [
  {kit: 'gk', name: 'LAMMENS', num: 1}, {kit: 'red', name: 'DALOT', num: 2}, {kit: 'red', name: 'DE LIGT', num: 4}, {kit: 'red', name: 'MAGUIRE', num: 5},
  {kit: 'red', name: 'SHAW', num: 23}, {kit: 'red', name: 'MBEUMO', num: 19}, {kit: 'red', name: 'MAINOO', num: 37}, {kit: 'red', name: 'FERNANDES', num: 8},
  {kit: 'red', name: 'CUNHA', num: 10}, {kit: 'red', name: 'ZIRKZEE', num: 11}, {kit: 'red', name: 'ŠEŠKO', num: 30}, {kit: 'ref', name: '', num: 0},
];
const BASE = {look: '' as PlayerS['look'], prop: '' as PlayerS['prop'], flat: false, hairA: 0.3, hairT: null as V3 | null, hairGold: false, sandwich: false, aux: 0,
  run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0, jump: 0, bike: -1, lie: 0, gest: 0, head: 0, mood: 0, lookYaw: 0, vis: true, scale: 1};
const mkP = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id, ...ROSTER[id], ...BASE, pos, ry, ...o});
// the stewards: hi-vis vest, cap. 11 starters; 9 = torch, 10 = radio, 7 = ticket checker
const SW_LOOK: PlayerS['look'][] = ['stew', 'stew', 'stew', 'stew', 'stew', 'stew', 'stew', 'ticket', 'stew', 'torch', 'radio'];
const mkC = (i: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id: 12 + i, kit: 'sw', name: 'STEWARD', num: i + 1, ...BASE, look: SW_LOOK[i] ?? 'stew', mood: 1, pos, ry, ...o});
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
const face = (a: V3, b: V3) => Math.atan2(b[0] - a[0], b[2] - a[2]);
const hf = (a: number, b: number) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };

// ------------------------------------------------------------------ key times
export const GOAL_ON = BEAT.b10b.start + 0.12;
export const GOAL_OFF = BEAT.b12.start + 0.1;
export const GOAL_ST = BEAT.b18e.start + 0.2;
export const IMPACTS: Impact[] = [{goal: 'N', u: 0.4, v: 0.5, t0: GOAL_ON, amp: 1.0}, {goal: 'S', u: 0.5, v: 0.4, t0: GOAL_ST, amp: 1.0}];
const matchInfo = (bid: string, t: number): {score: [number, number]; minute: string} => {
  const i = BEAT[bid].idx; const mi = (id: string) => BEAT[id].idx;
  let minute = "0'";
  if (i >= mi('b7b')) minute = "2'"; if (i >= mi('b9')) minute = "5'"; if (i >= mi('b10')) minute = "9'"; if (i >= mi('b13')) minute = "25'";
  if (i >= mi('b14')) minute = "35'"; if (i >= mi('b15')) minute = "40'"; if (i >= mi('b16')) minute = "70'"; if (i >= mi('b17')) minute = "80'"; if (i >= mi('b18')) minute = "90'"; if (i >= mi('b20')) minute = 'FT';
  return {score: [t >= GOAL_ON && t < GOAL_OFF ? 1 : 0, t >= GOAL_ST ? 1 : 0], minute};
};

// ------------------------------------------------------------------ the stewards: a 4-4-2 that moves with the ball
const PCB: [number, number][] = [[0, 50], [-12, 42], [-4, 42], [4, 42], [12, 42], [-13, 36], [-5, 36], [5, 36], [13, 36], [-4, 30], [4, 30]];
type PosFn = (i: number, t: number) => V3;
const warmFn = (k = 1, r = 1): PosFn => (i, t) => [PCB[i][0] * 0.8 + Math.sin(t * 1.1 * k + i * 1.3) * 1.9 * r, 0, PCB[i][1] + Math.cos(t * 0.9 * k + i * 0.7) * 1.3 * r];
const playFn = (ball: V3): PosFn => (i, t) => {
  const sh = clamp((ball[2] - 25) * 0.7, -50, 4);
  let x = PCB[i][0] * 0.85 + 0.25 * ball[0] + Math.sin(t * 0.9 + i * 1.7) * 1.1;
  let z = PCB[i][1] + (i === 0 ? sh * 0.3 : sh) + Math.cos(t * 0.8 + i * 0.9) * 0.8;
  if (i === 9) { x = lerp(x, ball[0], 0.45); z = lerp(z, ball[2] + 2, 0.45); }
  return [x, 0, z];
};
const swTeamFn = (t: number, fn: PosFn, ball: V3, over: Record<number, Partial<PlayerS>> = {}, hide: number[] = []): PlayerS[] =>
  PCB.map((_, i) => {
    const p0 = fn(i, t), p1 = fn(i, t - 0.08); const vx = (p0[0] - p1[0]) / 0.08, vz = (p0[2] - p1[2]) / 0.08; const sp = Math.hypot(vx, vz);
    const ry = sp > 0.6 ? Math.atan2(vx, vz) : face(p0, ball);
    const base = mkC(i, p0, ry, {run: clamp(sp / 3.4, 0, 1), phase: t * (8 + sp * 0.9) + i, vis: !hide.includes(i)});
    return {...base, ...(over[i] ?? {})};
  });
const jog = (ps: PlayerS[], t: number, amp = 1.2, skip: number[] = []) => ps.forEach((p) => {
  if (p.id > 10 || skip.includes(p.id)) return; const w = 0.8 + 0.1 * (p.id % 3), a = t * w + p.id;
  const dx = Math.cos(a) * amp, dz = -0.8 * Math.sin(a * 0.8) * amp; p.pos = [p.pos[0] + Math.sin(a) * amp, 0, p.pos[2] + Math.cos(a * 0.8) * amp]; p.ry = Math.atan2(dx, dz); p.run = 0.35; p.phase = t * 8 + p.id;
});
const teamPhoto = (z0: number): PlayerS[] => {
  const back = [1, 2, 0, 3, 4, 9], front = [5, 6, 7, 8, 10]; const out: PlayerS[] = [];
  back.forEach((id, i) => out.push(mkP(id, [(i - 2.5) * 1.7, 0, z0], 0, {mood: 1})));
  front.forEach((id, i) => out.push(mkP(id, [(i - 2) * 1.7, 0, z0 + 1.9], 0, {mood: 1})));
  return out.sort((a, b) => a.id - b.id).concat([mkP(11, [30, 0, z0], 0, {vis: false})]);
};
const REF = (pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => mkP(11, pos, ry, o);
const U = (z0: number, mood = 1): PlayerS[] => { const u = uni(z0, 0).map((p) => ({...p, mood})); u[11].vis = false; return u; };
// hook line-up: steward 1 (torch) in front, the other ten in a row behind, all still
const LINE_ORDER = [0, 1, 2, 10, 3, 4, 5, 6, 7, 8];
const linePos = (i: number): V3 => (i === 9 ? [-1.4, 0, 25.5] : [-9.9 + 2.2 * LINE_ORDER.indexOf(i), 0, 33.5]);
const lineTeam = (): PlayerS[] => PCB.map((_, i) => mkC(i, linePos(i), Math.PI, {gest: SW_LOOK[i] === 'stew' ? 2 : 0, mood: 1, aux: i === 9 ? 1 : 0}));

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]; glitch?: boolean};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const cap = (...parts: CapPart[]): Cap[] => [{t0: 0, t1: 99, parts}];
const crowd = (S: FrameState, exc: number, slump = 0) => { S.crowd = {exc, slump}; };
const chip = (S: FrameState, text: string, sub: string | undefined, color: string) => { S.hud.chip = {text, sub, color}; };
const setBall = (S: FrameState, p: V3, vis = true) => { S.ball = {pos: p, rot: spin(p), vis}; };
const kick = (lt: number, t0: number, d = 0.55) => { const k = (lt - t0) / d; return k >= 0 && k <= 1 ? k : -1; };

// ---- HOOK
SHOTS.b1 = ({u, S}) => {
  S.players = teamPhoto(-9); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 2.7, 6], [0, 1.2, -9], 60), C([0, 2.4, 4.2], [0, 1.25, -9], 57), ease(u)); S.focus = [0, 0, -8];
  return cap({s: 'MANCHESTER ', t: 0}, {s: 'UNITED', c: RED, t: 0.5});
};
SHOTS.b2 = ({u, S}) => {
  S.players = lineTeam(); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 3.4, 17], [0, 1.4, 33], 52), C([0, 3.0, 18.4], [0, 1.4, 33], 50), ease(u)); S.focus = [0, 0, 30];
  return cap({s: 'VS ', c: YEL, t: 0}, {s: 'ELEVEN ', t: 0.3}, {s: 'STEWARDS', box: true, t: 0.7});
};
SHOTS.b3 = ({u, S}) => {
  S.players = lineTeam(); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'STEWARD 1', 'THE TORCH', YEL);
  S.cam = mixC(C([0.2, 2.0, 18.6], [-1.4, 1.4, 25.5], 40), C([0.0, 1.9, 19.8], [-1.4, 1.35, 25.5], 36), ease(u)); S.focus = [-1, 0, 25];
  return cap({s: 'STEWARD 1: ', t: 0}, {s: 'TORCH', c: YEL, box: true, t: 0.5}, {s: ' POINTS AT EVERYONE', t: 1.1});
};
SHOTS.b4 = ({u, S, lt}) => {
  S.players = lineTeam(); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'STEWARD 2', 'THE RADIO', BLUE);
  S.cam = mixC(C([-3.3, 2.0, 27.0], [-3.3, 1.5, 33.5], 40), C([-3.3, 1.9, 28.6], [-3.3, 1.55, 33.5], 34), ease(u)); S.focus = [-3, 0, 33];
  return cap({s: 'STEWARD 2: ', t: 0}, {s: 'RADIO', c: BLUE, box: true, t: 0.5}, {s: ' · BACKUP', t: 2.0});
};
SHOTS.b5 = ({u, S}) => {
  S.players = lineTeam(); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'STEWARD 3', 'CHECKS TICKETS', GRN);
  S.cam = mixC(C([7.7, 2.0, 27.0], [7.7, 1.5, 33.5], 40), C([7.7, 1.9, 28.4], [7.7, 1.5, 33.5], 36), ease(u)); S.focus = [7, 0, 33];
  return cap({s: 'STEWARD 3: ', t: 0}, {s: 'TICKETS', c: GRN, box: true, t: 0.5});
};
SHOTS.b5b = ({u, S, lt}) => {
  S.players = lineTeam(); S.hud.showScore = false; crowd(S, 0.6);
  S.players[7] = mkC(7, [7.7, 0, 30.6], Math.PI, {mood: 1});
  S.players.push(mkP(7, [7.7, 0, 28.7], 0, {mood: 1, arms: 0, gest: 0}));
  S.cam = C([12.8, 2.0, 29.65], [7.7, 1.4, 29.65], 48); S.focus = [7, 0, 30];
  return cap({s: 'EVEN ', t: 0}, {s: 'THE PLAYERS', c: YEL, t: 0.4});
};
SHOTS.b6 = ({u, S, t, lt}) => {
  const k = (lt - 0.05) / 0.45;
  S.players = KO(); S.players[10] = mkP(10, [1, 0, -0.7], 0, {kick: k >= 0 && k <= 1 ? k : -1}); S.players[9].pos = [-1.5, 0, -0.6];
  S.players.push(...swTeamFn(t, playFn([0, 0, 0]), [0, 0, 0]));
  setBall(S, lt < 0.25 ? [0, R, 0] : lerp3([0, R, 0], [-1, R, -2.5], clamp((lt - 0.25) / 0.3)));
  S.hud.whistle = lt < 0.3; crowd(S, 0.9);
  S.cam = C([0, 16, -22], [0, 0, 4], 48); S.focus = [0, 0, 4];
  return cap({s: 'KICK-OFF!', c: YEL});
};
const KO = (): PlayerS[] => { const u = uni(-6, 0); u[11].vis = false; return u; };

// ---- scene 2
SHOTS.b7 = ({u, S, t, lt}) => {
  const fall = sstep(1.0, 1.4, lt); const run = clamp((lt - 0.1) / 0.9);
  S.players = uni(8, 0); S.players[11].vis = false; jog(S.players, t, 0.8, [7, 5, 9]);
  S.players[7] = mkP(7, [lerp(3, 2.2, run), 0, lerp(9, 14.5, run)], 0.1, {run: lt < 1.0 ? 1 : 0, phase: lt * 14, lie: fall, mood: fall > 0.3 ? 3 : 1, lean: 0.1});
  S.players[5] = mkP(5, [lerp(-4.5, -2.4, run), 0, lerp(8, 14.8, run)], 0.2, {run: lt < 1.05 ? 1 : 0, phase: lt * 13, lie: -sstep(1.05, 1.45, lt), mood: lt > 1.1 ? 3 : 1});
  S.players[9] = mkP(9, [-0.4, 0, lerp(8, 14.6, run)], -0.2, {run: lt < 1.1 ? 1 : 0, phase: lt * 12, lie: sstep(1.1, 1.5, lt), mood: lt > 1.2 ? 3 : 1});
  S.players.push(...swTeamFn(t, playFn([2, 0, 15]), [2, 0, 15]).map((p) => ({...p, mood: 4})));
  setBall(S, lt < 1.0 ? [lerp(3, 2.2, run) + 0.2, R, lerp(9, 14.5, run) + 1.1] : lerp3([2.4, R, 15.6], [4.4, R, 19], clamp((lt - 1.0) / 1.2)));
  crowd(S, 0.5, 0.2); S.hud.chip = {text: 'HAHAHA', color: YEL};
  S.cam = C([7, 2.9, 5], [0, 1.1, 14.5], 50); S.focus = [0, 0, 13];
  return cap({s: 'HOW CAN THEY BE ', t: 0}, {s: 'SO BAD?', c: RED, box: true, t: 0.9});
};
SHOTS.b7b = ({u, S, t, lt}) => {
  const z = lerp(10, 24, u), x = 1.0 + 1.1 * Math.cos(u * 5);
  S.players = uni(12, 0); S.players[11].vis = false; jog(S.players, t, 0.9, [7]);
  S.players[7] = mkP(7, [x, 0, z], 0.05, {run: 1, phase: t * 13, lean: 0.14, mood: 1});
  setBall(S, [x + 0.2, R, z + 1.1 + 0.25 * Math.sin(t * 13)]);
  const lunge = (t0: number) => sstep(t0, t0 + 0.35, lt);
  S.players.push(...swTeamFn(t, playFn([x, 0, z]), [x, 0, z], {5: {pos: [-1.6, 0, 17], ry: 0.3, run: 0, lean: 0.8 * lunge(0.85), lie: -sstep(1.0, 1.3, lt), mood: 2}, 6: {pos: [2.9, 0, 20.5], ry: -0.3, run: 0, lean: 0.8 * lunge(1.5), lie: -sstep(1.65, 1.95, lt), mood: 2}}, [7])); crowd(S, 0.6);
  S.cam = C([x + 5.5, 2.6, z - 7], [x - 0.6, 1.2, z + 4], 46); S.focus = [x, 0, z];
  return cap({s: "2'  ", c: YEL}, {s: 'FERNANDES DRIBBLES PAST TWO'});
};
const FP: V3 = [1.2, 0, 24.2];
const tcPose = (S: FrameState, t: number, swPos: V3, o: Partial<PlayerS> = {}, fo: Partial<PlayerS> = {}) => {
  S.players = U(12); S.players[7] = mkP(7, FP, 0, {mood: 1, ...fo});
  S.players.push(...swTeamFn(t, playFn([1, 0, 26]), [1, 0, 26], {7: {pos: swPos, ry: face(swPos, FP), run: 0, mood: 1, ...o}}, [])); crowd(S, 0.5);
};
SHOTS.b8 = ({u, S, t, lt}) => {
  const p: V3 = lerp3([6, 0, 29], [1.4, 0, 26.4], ease(u));
  tcPose(S, t, p, {run: u < 0.95 ? 1 : 0, phase: t * 12}); setBall(S, [1.2, R, 25.0]);
  S.cam = C([-9.2, 2.0, 25.3], [1.3, 1.3, 25.3], 60); S.focus = [1, 0, 25];
  return cap({s: 'STEWARD 3 ', t: 0}, {s: 'STEPS IN', c: GRN, t: 0.4});
};
SHOTS.b8b = ({u, S, t, lt}) => {
  tcPose(S, t, [1.4, 0, 26.4]); setBall(S, [1.2, R, 25.0]); chip(S, 'TICKET, PLEASE', undefined, GRN);
  S.cam = C([-9.2, 2.0, 25.3], [1.3, 1.3, 25.3], 60); S.focus = [1, 0, 25];
  return cap({s: 'TICKET, ', t: 0}, {s: 'PLEASE', c: GRN, box: true, t: 0.4});
};
SHOTS.b8c = ({u, S, t, lt}) => {
  tcPose(S, t, [1.4, 0, 26.4], {}, {mood: 2, lookYaw: 0.7 * Math.sin(lt * 7), gest: 2, lean: 0.06}); setBall(S, [1.2, R, 25.0]); chip(S, 'NO TICKET', undefined, RED);
  S.cam = C([-4.2, 1.95, 25.2], [1.3, 1.4, 25.2], 38); S.focus = [1, 0, 25];
  return cap({s: 'FERNANDES HAS ', t: 0}, {s: 'NO TICKET', c: RED, box: true, t: 0.6});
};
SHOTS.b8d = ({u, S, t, lt}) => {
  const p: V3 = lerp3([1.4, 0, 26.4], [5.6, 0, 27.4], ease(sstep(0.3, 1.3, lt)));
  tcPose(S, t, p, {run: lt > 0.3 && lt < 1.3 ? 0.6 : 0, phase: t * 8, raise: 0}, {mood: 3, arms: 0.7 * sstep(0.4, 0.8, lt)});
  setBall(S, lt < 0.3 ? [1.2, R, 25.0] : [p[0] - 0.1, 0.95, p[2] - 0.25]); chip(S, 'CONFISCATED', undefined, YEL);
  S.cam = C([-9.2, 2.0, 25.3], [1.3, 1.3, 25.3], 60); S.focus = [2, 0, 26];
  return cap({s: 'BALL ', t: 0}, {s: 'CONFISCATED', c: YEL, box: true, t: 0.4});
};
const MB: V3 = [-4.6, 0, 33.4];
const T_WIDE = () => BEAT.b9b.start + 0.3;
const ballWide = (t: number): V3 => ballOn([{t0: T_WIDE(), t1: BEAT.b9c.start + 1.5, a: [-4.0, R, 34.3], b: [-24, 7, 59], h: 3}], t);
SHOTS.b9 = ({u, S, t, lt}) => {
  S.players = U(10); jog(S.players, t, 0.8, [5]);
  S.players[5] = mkP(5, lerp3([-8.5, 0, 25], MB, ease(sstep(0, 1.7, lt))), 0.15, {run: lt < 1.7 ? 1 : 0, phase: lt * 13, lean: 0.08});
  S.players.push(...swTeamFn(t, playFn([-4, 0, 34]), [-4, 0, 34]));
  setBall(S, [-4.0, R, 34.3]); crowd(S, 0.6);
  S.cam = C([-11.5, 2.4, 25.5], [-3, 1.5, 36], 48); S.focus = [-4, 0, 34];
  return cap({s: "5'  ", c: YEL}, {s: 'MBEUMO SHOOTS'});
};
SHOTS.b9b = ({u, S, t, lt}) => {
  S.players = U(10); jog(S.players, t, 0.8, [5]);
  S.players[5] = mkP(5, MB, 0.15, {kick: kick(lt, 0.0, 0.5), arms: 0.85, mood: 3, lean: -0.15, head: -0.3});
  const sp: V3 = [-3.4, 0, 37.0];
  S.players.push(...swTeamFn(t, playFn([-4, 0, 34]), [-4, 0, 34], {9: {pos: sp, ry: face(sp, MB), run: 0, mood: 4, aux: 1}}));
  setBall(S, t < T_WIDE() ? [-4.0, R, 34.3] : ballWide(t)); crowd(S, 0.6); chip(S, 'BLINDED', undefined, YEL);
  S.cam = C([-14.0, 2.4, 35.2], [-4.0, 1.3, 35.2], 62); S.focus = [-4, 0, 35];
  return cap({s: 'STEWARD 1 ', t: 0}, {s: 'BLINDS HIM', c: YEL, box: true, t: 0.6});
};
SHOTS.b9c = ({u, S, t, lt}) => {
  S.players = U(10); jog(S.players, t, 0.8, [5]); S.players[5] = mkP(5, MB, 0.15, {arms: 0.85, mood: 3, head: -0.2});
  S.players.push(...swTeamFn(t, playFn([-6, 0, 40]), [-6, 0, 40], {9: {pos: [-3.4, 0, 37.0], ry: face([-3.4, 0, 37], MB), run: 0}}));
  setBall(S, ballWide(t)); crowd(S, 0.4, 0.3); chip(S, '10 M WIDE', undefined, RED);
  S.cam = C([4.5, 2.8, 46.5], [-12, 5, 57], 60); S.focus = [-6, 0, 50];
  return cap({s: 'WIDE BY ', t: 0}, {s: '10 METERS', c: RED, t: 0.4});
};
SHOTS.b10 = ({u, S, t, lt}) => {
  const run = sstep(0, 0.85, lt); const cx = lerp(3.6, 1.6, run), cz = lerp(24, 34.6, run);
  S.players = uni(14, 0); S.players[11].vis = false; jog(S.players, t, 0.8, [8]);
  S.players[8] = mkP(8, [cx, 0, cz], 0, {run: lt < 0.85 ? 1 : 0, phase: lt * 14, kick: kick(lt, 0.5, 0.5), lean: 0.1, mood: 4});
  S.players.push(...swTeamFn(t, playFn([cx, 0, cz]), [cx, 0, cz], {0: {pos: [lt > 1.0 ? lerp(0, 2.6, sstep(1.0, 1.2, lt)) : 0, 0, 50.5], ry: Math.PI, mood: 2, lean: lt > 1.0 ? 0.6 : 0, jump: lt > 1.0 ? 0.3 * Math.sin(Math.PI * clamp((lt - 1.0) / 0.4)) : 0, arms: lt > 1.0 ? 0.6 : 0}}));
  setBall(S, lt < 0.8 ? [cx + 0.2, R, cz + 1.1] : lerp3([cx + 0.2, R, 36.2], [-1.5, 0.7, 53.1], clamp((lt - 0.8) / ((BEAT.b10b.start + 0.12 - BEAT.b10.start) - 0.8)))); crowd(S, 0.8);
  S.cam = C([7.2, 2.8, 24], [0, 1.4, 42], 48); S.focus = [1, 0, 38];
  return cap({s: "9'  ", c: YEL}, {s: 'CUNHA', t: 0.2});
};
SHOTS.b10b = ({u, S, t, lt}) => {
  S.players = uni(14, 0); S.players[11].vis = false;
  S.players[8] = mkP(8, [lerp(1.6, 4, ease(clamp(lt / 0.8))), 0, lerp(36.4, 37.4, ease(clamp(lt / 0.8)))], 0.6, {raise: 1, mood: 4, run: 0.7, phase: lt * 11});
  S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {0: {pos: [2.6, 0, 50.5], ry: Math.PI, mood: 3, kneel: 1, arms: 1}}).map((p, i) => (i === 0 ? p : {...p, mood: 3, run: 0})));
  setBall(S, [-1.5, 0.45, 53.4]); crowd(S, 0.95);
  S.cam = C([8, 3.4, 40], [0.5, 1.5, 49], 52); S.focus = [0, 0, 46];
  return cap({s: 'SCORES!', c: GRN});
};
SHOTS.b10c = ({u, S, t, lt}) => {
  S.players = uni(14, 0); S.players[11].vis = false;
  [5, 6, 7, 9, 10].forEach((id, i) => { S.players[id] = mkP(id, [lerp(-3 + i * 2, 4 + i, ease(clamp(lt / 2))), 0, lerp(26, 38, ease(clamp(lt / 2)))], 0.3, {raise: 0.8, mood: 4, run: 0.8, phase: lt * 12 + i}); });
  S.players[8] = mkP(8, [4.4, 0, 37.5], 0.8, {raise: 1, mood: 4, run: 0.4, phase: lt * 11, jump: 0.1 * Math.abs(Math.sin(t * 7))});
  S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {0: {pos: [2.6, 0, 50.5], ry: Math.PI, mood: 3, kneel: 1, arms: 1}}).map((p, i) => (i === 0 ? p : {...p, mood: 3, run: 0, arms: i % 2 ? 0.8 : 0})));
  setBall(S, [-1.5, 0.45, 53.4]); crowd(S, 0.95); S.hud.big = {text: '1-0', color: YEL, t0: 0};
  S.cam = C([8, 3.4, 40], [0.5, 1.5, 49], 52); S.focus = [0, 0, 46];
  return cap({s: 'ONE-NIL UNITED! ', t: 0}, {s: 'THE STADIUM ERUPTS', c: YEL, t: 0.8});
};
const S2P: V3 = [2.4, 0, 41.2], REFP: V3 = [-0.4, 0, 38.4];
const vscene = (S: FrameState, t: number) => {
  S.players = U(20).slice(0, 12); S.players.forEach((p) => { if (p.id < 11) { p.raise = 0.5; p.mood = 4; p.pos = [p.pos[0] * 0.7, 0, p.pos[2] + 14] as V3; } });
};
SHOTS.b11 = ({u, S, t, lt}) => {
  vscene(S, t); S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {10: {pos: S2P, ry: -2.0, run: 0}}).map((p) => (p.id === 22 ? p : {...p, mood: 2, run: 0})));
  S.players.push(REF(REFP, 0.6, {mood: 3})); crowd(S, 0.3);
  S.cam = C([-3, 2.5, 34], [1.2, 1.4, 40], 46); S.focus = [1, 0, 40];
  return cap({s: 'BUT ', t: 0}, {s: 'WAIT…', c: YEL, t: 0.3});
};
SHOTS.b11b = ({u, S, t, lt}) => {
  vscene(S, t); S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {10: {pos: S2P, ry: -2.0, run: 0, aux: 1}}).map((p) => (p.id === 22 ? p : {...p, mood: 2, run: 0})));
  S.players.push(REF(REFP, 0.6, {gest: 5, mood: 3, lookYaw: 0.3 * Math.sin(lt * 3)})); crowd(S, 0.3);
  chip(S, 'RADIO', 'CALLING THE REFEREE', BLUE);
  S.cam = C([5.0, 2.2, 36.4], [0.9, 1.4, 39.8], 40); S.focus = [1, 0, 40];
  return cap({s: 'STEWARD 2 ', t: 0}, {s: 'RADIOS THE REFEREE', c: BLUE, t: 0.7});
};
SHOTS.b12 = ({u, S, t, lt}) => {
  vscene(S, t); S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {10: {pos: S2P, ry: -2.0, run: 0, aux: 1}}).map((p) => (p.id === 22 ? p : {...p, mood: 2, run: 0})));
  S.players.push(REF(REFP, 0.6, {gest: 5, mood: 0})); crowd(S, 0.2, 0.5); S.hud.big = {text: 'NO GOAL', color: RED, t0: 0};
  S.cam = C([4.4, 3.0, 33.4], [0.9, 1.4, 40], 50); S.focus = [1, 0, 40];
  return [];
};
SHOTS.b12b = ({u, S, t, lt}) => {
  vscene(S, t); S.players.push(...swTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {7: {pos: [3.6, 0, 40.4], ry: Math.PI, run: 0, mood: 0, aux: 0}}).map((p) => (p.id === 19 ? p : {...p, mood: 2, run: 0})));
  S.players.push(REF([-4, 0, 36], 0.6, {mood: 0}));
  S.props.frame = {pos: [1.2, 0.22, 38.9], ry: 0.3}; setBall(S, [2.7, R, 38.5]); crowd(S, 0.2, 0.5);
  chip(S, 'BAG SIZE: EXCEEDED', undefined, YEL);
  S.cam = mixC(C([4.6, 2.5, 33.0], [2.2, 0.8, 38.8], 50), C([4.0, 2.1, 34.4], [2.2, 0.6, 38.8], 44), ease(u)); S.focus = [2, 0, 38];
  return cap({s: 'REASON: ', c: YEL, t: 0}, {s: 'THE BALL EXCEEDS THE BAG SIZE', t: 0.5});
};

// ---- scene 3
const GATE: V3 = [36.0, 0, -9.5];
SHOTS.b13 = ({u, S, t, lt}) => {
  const run = clamp(lt / 2.45); const mx = lerp(12, 33.5, ease(run)); const mp: V3 = [mx, 0, -8.5 + 0.3 * Math.sin(run * 6)];
  S.players = U(-4); jog(S.players, t, 0.9, [3]);
  S.players[3] = mkP(3, mp, Math.PI / 2, {run: 1, phase: lt * 14, raise: 1, mood: 4});
  const a = sstep(1.3, 2.4, lt);
  S.players.push(...swTeamFn(t, playFn([0, 0, -6]), [0, 0, -6], {5: {pos: lerp3([30, 0, -17], [33.9, 0, -9.4], a), ry: 0.9, run: a < 1 ? 1 : 0, phase: lt * 14}, 6: {pos: lerp3([30, 0, 2], [33.9, 0, -7.6], a), ry: 2.2, run: a < 1 ? 1 : 0, phase: lt * 14}}));
  crowd(S, 0.8); S.cam = mixC(C([8, 3.6, -17], [20, 1.2, -8.5], 58), C([18, 3.4, -17], [31, 1.2, -8.5], 56), ease(u)); S.focus = [28, 0, -8];
  return cap({s: "25'  ", c: YEL}, {s: 'MAGUIRE CELEBRATES WITH THE FANS'});
};
const carry = (S: FrameState, t: number, k: number, ground: number) => {
  const cp: V3 = lerp3([33.6, 0, -8.5], GATE, ease(k));
  S.players = U(-4); jog(S.players, t, 0.9, [3]);
  S.players[3] = mkP(3, cp, 1.4, {lie: ground, jump: k > 0 ? 0.42 : 0, run: k > 0 ? 1 : 0, phase: t * 18, arms: k > 0 ? 0.8 : 0, mood: 3});
  const side = (sgn: number): V3 => [cp[0] - 0.1, 0, cp[2] + sgn * 0.75];
  S.players.push(...swTeamFn(t, playFn([0, 0, -6]), [0, 0, -6], {5: {pos: side(-1), ry: 1.4, run: k > 0 ? 0.6 : 0, phase: t * 10, lean: ground > 0.5 && k === 0 ? 0.9 : 0.2, arms: 0.4, mood: 4}, 6: {pos: side(1), ry: 1.4, run: k > 0 ? 0.6 : 0, phase: t * 10, lean: ground > 0.5 && k === 0 ? 0.9 : 0.2, arms: 0.4, mood: 4}}));
  crowd(S, 0.5, 0.3);
};
SHOTS.b13b = ({u, S, t, lt}) => {
  carry(S, t, 0, sstep(0.0, 0.4, lt));
  S.cam = C([27.0, 2.0, -8.6], [33.6, 0.9, -8.6], 42); S.focus = [33, 0, -8];
  return cap({s: 'TWO STEWARDS ', t: 0}, {s: 'TACKLE HIM', c: RED, t: 0.5});
};
SHOTS.b13c = ({u, S, t, lt}) => {
  carry(S, t, u, 0); chip(S, 'EJECTED', 'PITCH INVADER', RED);
  S.cam = C([27.5, 2.3, -4.6], [34.4, 1.2, -9], 44); S.focus = [34, 0, -9];
  return cap({s: 'PITCH INVADER: ', t: 0}, {s: 'EJECTED', c: RED, box: true, t: 0.7});
};
SHOTS.b13d = ({u, S, t, lt}) => {
  S.players = U(-4); jog(S.players, t, 0.9, [3]);
  S.players[3] = mkP(3, [GATE[0] + 0.2, 0, GATE[2]], 1.4, {raise: 0.9, mood: 3, run: 0});
  S.players.push(...swTeamFn(t, playFn([0, 0, -6]), [0, 0, -6], {5: {pos: [GATE[0] - 1.0, 0, GATE[2] - 0.9], ry: 1.4, run: 0, gest: 2}, 6: {pos: [GATE[0] - 1.0, 0, GATE[2] + 0.9], ry: 1.4, run: 0, gest: 2}}));
  crowd(S, 0.4, 0.3); chip(S, 'HE PLAYS FOR UNITED', undefined, YEL);
  S.cam = C([29.5, 2.2, -4.4], [35.4, 1.3, -9.6], 40); S.focus = [34, 0, -9];
  return cap({s: 'HE PLAYS FOR ', t: 0}, {s: 'UNITED', c: RED, box: true, t: 0.6});
};
const ST_Z = -5.5;
const T_PASS = () => BEAT.b14.start + 1.3;
const ballPass = (t: number): V3 => ballOn([
  {t0: BEAT.b14.start, t1: T_PASS(), a: [-9, R, ST_Z], b: [-9, R, ST_Z], h: 0},
  {t0: T_PASS(), t1: BEAT.b14b.start + 0.35, a: [-9, R, ST_Z], b: [-0.5, R, ST_Z], h: 0},
  {t0: BEAT.b14b.start + 0.35, t1: BEAT.b14b.start + 0.55, a: [-0.5, R, ST_Z], b: [-0.5, R, ST_Z], h: 0},
  {t0: BEAT.b14b.start + 0.55, t1: BEAT.b14b.start + 0.95, a: [-0.5, R, ST_Z], b: [4.2, R, ST_Z], h: 0},
  {t0: BEAT.b14b.start + 0.95, t1: BEAT.b14b.start + 1.15, a: [4.2, R, ST_Z], b: [4.2, R, ST_Z], h: 0},
  {t0: BEAT.b14b.start + 1.15, t1: BEAT.b14b.start + 1.55, a: [4.2, R, ST_Z], b: [8.4, R, ST_Z], h: 0},
  {t0: BEAT.b14b.start + 1.55, t1: 999, a: [8.4, R, ST_Z], b: [8.4, R, ST_Z], h: 0},
], t);
const interceptors = (t: number, lt: number, l14b: number): Record<number, Partial<PlayerS>> => ({
  5: {pos: lerp3([-0.5, 0, -10], [-0.5, 0, ST_Z - 0.9], sstep(0, 0.3, l14b)), ry: 0, run: 0, mood: 4, kick: kick(l14b, 0.5, 0.35)},
  6: {pos: lerp3([4.2, 0, -10], [4.2, 0, ST_Z - 0.9], sstep(0.6, 0.9, l14b)), ry: 0, run: 0, mood: 4, kick: kick(l14b, 1.05, 0.35)},
  8: {pos: lerp3([8.4, 0, -10], [8.4, 0, ST_Z - 0.9], sstep(1.1, 1.4, l14b)), ry: 0, run: 0, mood: 4},
});
const passScene = (S: FrameState, t: number, lt: number, l14b: number) => {
  S.players = U(-12); jog(S.players, t, 0.5, [6, 1]);
  S.players[6] = mkP(6, [-10, 0, ST_Z], 0, {kick: kick(t - BEAT.b14.start, 1.3, 0.45), mood: 1, lean: 0.05});
  S.players[1] = mkP(1, [10.4, 0, ST_Z], Math.PI, {mood: l14b > 1.5 ? 3 : 1});
  S.players.push(...swTeamFn(t, playFn([0, 0, ST_Z]), [0, 0, ST_Z], interceptors(t, lt, l14b), [0]));
  setBall(S, ballPass(t)); crowd(S, 0.5);
};
SHOTS.b14 = ({u, S, t, lt}) => {
  passScene(S, t, lt, -1); S.cam = C([-15, 3.2, -14], [1, 1.2, ST_Z], 52); S.focus = [0, 0, ST_Z];
  return cap({s: "35'  ", c: YEL}, {s: 'MAINOO PASSES TO DALOT'});
};
SHOTS.b14b = ({u, S, t, lt}) => {
  passScene(S, t, lt, lt); S.cam = C([-10, 3.4, -15], [3, 1.1, ST_Z], 54); S.focus = [2, 0, ST_Z];
  chip(S, 'INTERCEPTED ×3', undefined, RED);
  return cap({s: 'INTERCEPTED! ', c: RED, t: 0}, {s: 'ANOTHER! ', t: 0.7}, {s: 'ANOTHER!', t: 1.2});
};
SHOTS.b14c = ({u, S, t, lt}) => {
  S.players = U(-16); jog(S.players, t, 0.5);
  S.players.forEach((p) => { if (p.id < 11) { p.mood = 2; p.run = 0; p.ry = 0; } });
  const wall = sstep(0.0, 0.8, lt);
  S.players.push(...swTeamFn(t, (i) => [lerp(PCB[i][0] * 1.0, -15 + 3.0 * i, wall), 0, lerp(PCB[i][1] * 0.2 - 12, -6, wall)], [0, 0, -6], Object.fromEntries(PCB.map((_, i) => [i, {gest: wall > 0.95 ? 6 : 0, run: wall > 0.02 && wall < 0.98 ? 1 : 0, ry: 0, mood: 4}]))));
  setBall(S, [0, R, -10]); crowd(S, 0.5);
  S.cam = C([0, 5.8, -22], [0, 1.2, -5], 56); S.focus = [0, 0, -6];
  return cap({s: 'A HUMAN ', t: 0}, {s: 'WALL', c: YEL, box: true, t: 0.4});
};
const RESTR: V3 = [27.4, 0, -20];
SHOTS.b15 = ({u, S, t, lt}) => {
  S.players = U(-8); jog(S.players, t, 0.7);
  const a = sstep(0.8, 2.2, lt);
  S.players.push(...swTeamFn(t, playFn([0, 0, -8]), [0, 0, -8], {5: {pos: lerp3([20, 0, -13], [25.7, 0, -18.4], a), ry: 1.0, run: a < 1 ? 1 : 0, phase: t * 12}, 6: {pos: lerp3([20, 0, -27], [25.7, 0, -21.6], a), ry: 2.2, run: a < 1 ? 1 : 0, phase: t * 12}}));
  S.players.push(REF(RESTR, -1.57, {mood: 2, lookYaw: 0.6 * Math.sin(lt * 3)}));
  S.props.sign = {pos: [29.6, 0, -17.6], ry: -Math.PI / 2, text: 'RESTRICTED AREA', color: '#c01820'}; crowd(S, 0.4);
  S.cam = C([19.5, 2.8, -11.5], [28.0, 1.3, -19.2], 58); S.focus = [27, 0, -20];
  return cap({s: "40'  ", c: YEL}, {s: 'REFEREE IN A ', t: 0.1}, {s: 'RESTRICTED AREA', c: RED, t: 0.6});
};
SHOTS.b15b = ({u, S, t, lt}) => {
  const k = ease(u); const rp: V3 = lerp3(RESTR, [35.0, 0, -26], k);
  S.players = U(-8); jog(S.players, t, 0.7);
  const side = (sg: number): V3 => [rp[0] - 0.3, 0, rp[2] + sg * 0.85];
  S.players.push(...swTeamFn(t, playFn([0, 0, -8]), [0, 0, -8], {5: {pos: side(1), ry: 1.0, run: 0.7, phase: t * 12, arms: 0.3, mood: 4}, 6: {pos: side(-1), ry: 1.0, run: 0.7, phase: t * 12, arms: 0.3, mood: 4}}));
  S.players.push(REF(rp, 1.0, {run: 0.7, phase: t * 12, mood: 2, arms: 0.4}));
  S.props.sign = {pos: [29.6, 0, -17.6], ry: -Math.PI / 2, text: 'RESTRICTED AREA', color: '#c01820'}; crowd(S, 0.4); chip(S, 'TO THE TUNNEL', undefined, YEL);
  S.cam = C([24, 2.6, -13.5], [30.5, 1.2, -22.5], 48); S.focus = [30, 0, -22];
  return cap({s: 'ESCORTED TO ', t: 0}, {s: 'THE TUNNEL', c: YEL, t: 0.5});
};
SHOTS.b15c = ({u, S, t, lt}) => {
  S.players = U(-8); jog(S.players, t, 1.0); S.players.forEach((p) => { if (p.id < 11) p.mood = 4; });
  S.players.push(...swTeamFn(t, playFn([0, 0, -6]), [0, 0, -6])); crowd(S, 0.5);
  chip(S, 'NO REFEREE', undefined, RED); setBall(S, [lerp(-3, 3, u), R, -6]);
  S.cam = C([0, 13, -26], [0, 0, -6], 52); S.focus = [0, 0, -6];
  return cap({s: 'MATCH CONTINUES. ', t: 0}, {s: 'NO REFEREE', c: RED, box: true, t: 0.8});
};

// ---- scene 4
const frozen = (S: FrameState, ball: V3) => { S.players = U(-8, 2); S.players.forEach((p) => { if (p.id < 11) { p.run = 0; p.ry = Math.PI / 2; p.arms = 0; } }); S.players.push(...swTeamFn(0, playFn(ball), ball, {}, []).map((p) => ({...p, run: 0, mood: 2, ry: face(p.pos, [0, 0, 0]), jump: 0}))); };
SHOTS.b16 = ({u, S, t, lt}) => {
  S.players = U(-8); jog(S.players, t, 1.0); S.players.push(...swTeamFn(t, playFn([0, 0, -4]), [0, 0, -4])); setBall(S, [lerp(-3, 3, u), R, -4]); crowd(S, 0.5);
  S.cam = C([0, 13, -26], [0, 0, -6], 52); S.focus = [0, 0, -6];
  return cap({s: "70'", c: YEL});
};
SHOTS.b16b = ({u, S, t, lt}) => {
  frozen(S, [0, 0, 0]); S.players.push(mkC(20, [0, 0, 1.4], Math.PI, {gest: 5, mood: 4, lean: 0.05}));
  S.players = S.players.filter((p) => !(p.kit === 'sw' && p.id === 21)); crowd(S, 0.2); chip(S, 'EVERYBODY OBEYS', undefined, YEL);
  S.cam = C([0, 2.6, -7], [0, 1.5, 2], 50); S.focus = [0, 0, 1];
  return cap({s: 'A STEWARD BLOWS THE WHISTLE', t: 0});
};
SHOTS.b17 = ({u, S, t, lt}) => {
  S.players = U(-8); jog(S.players, t, 1.0); S.players.push(...swTeamFn(t, playFn([0, 0, 20]), [0, 0, 20])); crowd(S, 0.5);
  S.cam = C([0, 13, -10], [0, 0, 12], 52); S.focus = [0, 0, 10];
  return cap({s: "80'", c: YEL});
};
const zirk = (S: FrameState, t: number, zk: V3, o: Partial<PlayerS> = {}) => {
  S.players = U(0).slice(0, 12); S.players.forEach((p) => { if (p.id !== 9) { p.pos = [p.pos[0] * 0.8, 0, p.pos[2] - 20] as V3; p.mood = 1; } });
  S.players[9] = mkP(9, zk, 0, {mood: 1, ...o});
  S.players.push(...swTeamFn(t, playFn([0, 0, 0]), [0, 0, 0], {}, [0, 9]).map((p) => ({...p, pos: [p.pos[0], 0, Math.min(p.pos[2], 10)] as V3})));
};
SHOTS.b17b = ({u, S, t, lt}) => {
  const z = lerp(40, 50.3, ease(u)); const x = lerp(-1, 0.5, u);
  zirk(S, t, [x, 0, z], {run: 1, phase: lt * 11, lean: 0.1}); S.players.push(mkC(9, [3.0, 0, 51.9], -1.42, {mood: 4, gest: 0, aux: 1}));
  setBall(S, [x + 0.1, R, z + 1.0 + 0.2 * Math.sin(lt * 11)]); crowd(S, 0.5);
  S.cam = mixC(C([-5.5, 2.4, 38], [0.5, 1.2, 50], 48), C([-4, 2.0, 43], [0.5, 1.2, 52], 44), ease(u)); S.focus = [0, 0, 48];
  return [{t0: 0, t1: 1.0, parts: [{s: 'ZIRKZEE, ', t: 0}, {s: 'ALONE', c: YEL, t: 0.4}]}, {t0: 1.0, t1: 99, parts: [{s: 'ONE METER ', t: 0}, {s: 'OUT', c: YEL, t: 0.4}]}];
};
const T_ZK = () => BEAT.b17c.start + 0.15;
const ballZ = (t: number): V3 => ballOn([{t0: T_ZK(), t1: BEAT.b17d.start + 0.15, a: [0.6, R, 51.3], b: [0.3, 1.1, 52.2], h: 0.1}], t);
SHOTS.b17c = ({u, S, t, lt}) => {
  zirk(S, t, [0.5, 0, 50.3], {kick: kick(lt, 0.0, 0.5), lean: 0.08, mood: 4}); S.players.push(mkC(9, [3.0, 0, 51.9], -1.42, {mood: 4, gest: 0, aux: 1}));
  setBall(S, t < T_ZK() ? [0.6, R, 51.3] : ballZ(t)); crowd(S, 0.5);
  S.cam = C([-3.2, 1.8, 47.3], [0.5, 1.1, 52.2], 42); S.focus = [0, 0, 50];
  return cap({s: 'SHOOTS!', c: YEL});
};
SHOTS.b17d = ({u, S, t, lt}) => {
  zirk(S, t, [0.5, 0, 50.3], {lean: 0.08, mood: 2, arms: 0.5}); S.players.push(mkC(9, [3.0, 0, 51.9], -1.42, {mood: 4, gest: 0, aux: 1}));
  const hover = Math.sin(lt * 7) * 0.05; setBall(S, lt < 0.15 ? ballZ(t) : [0.3, 1.1 + hover, 52.2], lt < 1.0); crowd(S, 0.5);
  chip(S, 'VANISHED', undefined, YEL);
  S.cam = C([-1.6, 2.0, 44.6], [1.5, 1.1, 51.6], 50); S.focus = [0, 0, 50];
  return cap({s: 'STEWARD 1 ', t: 0}, {s: 'SHINES THE TORCH', c: YEL, t: 0.5}, {s: ' · THE BALL VANISHES', t: 1.2, nl: true});
};
SHOTS.b17e = ({u, S, t, lt}) => {
  zirk(S, t, [0.5, 0, 50.3], {lean: 0.08, mood: 3, arms: 0.8, kneel: sstep(0.2, 0.7, lt)}); S.players.push(mkC(9, [3.0, 0, 51.9], -1.42, {mood: 4, gest: 0, aux: 1}));
  S.props.sign = {pos: [2.3, 0, 49.6], ry: -0.5, text: 'PROHIBITED ITEM', color: '#c01820'}; crowd(S, 0.4, 0.3);
  S.cam = C([-3.0, 2.0, 46.0], [1.2, 1.5, 51], 46); S.focus = [1, 0, 50];
  return cap({s: 'PROHIBITED ', c: RED, t: 0}, {s: 'ITEM', t: 0.5});
};
const T_CR = () => BEAT.b18c.start + 0.3, T_HEAD = () => BEAT.b18d.start + 0.2;
const ballAtk = (t: number): V3 => ballOn([
  {t0: BEAT.b18.start - 1, t1: T_CR(), a: [24.2, R, -23], b: [27.6, R, -42.4], h: 0},
  {t0: T_CR(), t1: T_HEAD(), a: [27.6, R, -42.4], b: [1.4, 2.5, -49.0], h: 5},
  {t0: T_HEAD(), t1: GOAL_ST, a: [1.4, 2.5, -49.0], b: [0.5, 0.9, -53.0], h: 0.2},
  {t0: GOAL_ST, t1: GOAL_ST + 1.0, a: [0.5, 0.9, -53.0], b: [0.6, R, -53.5], h: 0.2},
], t);
const atk = (S: FrameState, t: number, lt: number) => {
  const p = clamp((t - BEAT.b18.start) / 2.7);
  S.players = U(-40).map((q) => ({...q, mood: 2})); S.players[0] = mkP(0, [0, 0, -51.2], 0, {mood: lt > 0 && t > T_HEAD() ? 3 : 2, arms: t > T_HEAD() ? 0.8 : 0, kneel: t > GOAL_ST ? sstep(GOAL_ST, GOAL_ST + 0.4, t) : 0, jump: 0});
  S.players.forEach((q) => { if (q.id > 0 && q.id < 11) { q.pos = [q.pos[0] * 0.8, 0, q.pos[2]] as V3; q.run = 0; q.ry = 0; } });
  const z = lerp(-20, -38, ease(p));
  const over: Record<number, Partial<PlayerS>> = {7: {pos: [lerp(24, 27.6, ease(p)), 0, lerp(-24, -42.4, ease(p))], ry: Math.PI, run: p < 0.99 ? 1 : 0, phase: t * 13, kick: kick(t - BEAT.b18c.start, 0.0, 0.5), mood: 4}, 10: {pos: [1.2, 0, -49.2], ry: 0, run: 0, jump: t > T_HEAD() - 0.45 && t < T_HEAD() + 0.45 ? 0.9 * Math.sin(Math.PI * clamp((t - T_HEAD() + 0.45) / 0.9)) : 0, mood: 4, lean: t > T_HEAD() - 0.1 ? 0.3 : 0}};
  S.players.push(...swTeamFn(t, (i) => [PCB[i][0] * 0.55 + 3 * Math.sin(t * 2 + i), 0, z - 3 + (i === 0 ? 14 : i <= 4 ? 7 : i <= 8 ? 3 : -1) + 1.5 * Math.cos(t * 3 + i)], [0, 0, -40], over, [0]).map((q) => ({...q, run: Math.max(q.run, p < 0.99 ? 1 : 0)})));
  setBall(S, ballAtk(t)); crowd(S, 0.5, t > GOAL_ST ? 1 : 0);
};
SHOTS.b18 = ({u, S, t, lt}) => {
  atk(S, t, lt); S.cam = C([-18, 6, -24], [3, 1, -36], 56); S.focus = [0, 0, -36];
  return cap({s: "90'  ", c: YEL}, {s: 'THE STEWARDS ATTACK!', c: RED, t: 0.7});
};
SHOTS.b18c = ({u, S, t, lt}) => {
  atk(S, t, lt); S.cam = C([9, 3.6, -29], [21, 1.6, -44], 62); S.focus = [14, 0, -44];
  return cap({s: 'STEWARD 3 ', t: 0}, {s: 'CROSSES', c: GRN, t: 0.4});
};
SHOTS.b18d = ({u, S, t, lt}) => {
  atk(S, t, lt); S.cam = C([8.4, 2.6, -41.5], [1.4, 2.0, -49], 46); S.focus = [2, 0, -48];
  return cap({s: 'STEWARD 2 ', t: 0}, {s: 'HEADS', c: BLUE, t: 0.3});
};
SHOTS.b18e = ({u, S, t, lt}) => {
  atk(S, t, lt); S.cam = C([6.0, 2.4, -45], [0.5, 1.0, -52.5], 42); S.focus = [0, 0, -50];
  if (lt > 0.2) S.hud.big = {text: '0-1', color: RED, t0: lt - 0.2};
  return cap({s: 'IN!', c: RED, box: true});
};
SHOTS.b19 = ({u, S, t, lt}) => {
  atk(S, t, lt); S.cam = C([6.0, 2.4, -45], [0.5, 1.0, -52.5], 42); S.focus = [0, 0, -50]; S.hud.big = {text: '0-1', color: RED, t0: 1};
  return cap({s: 'NIL-ONE', c: RED});
};

// ---- scene 5
const celebrate = (S: FrameState, t: number, hugs = false) => {
  S.players = uni(0, 0).slice(0, 11).map((p, i) => { const a = (i / 11) * Math.PI * 2 + 0.6, rad = 5.0 + (i % 3) * 0.8; return mkP(i, [Math.sin(a) * rad, 0, Math.cos(a) * rad], a + Math.PI * (i % 2), {lie: i % 2 ? 1 : -1, mood: 3}); });
  const cel = (i: number): V3 => { const a = (i / 11) * Math.PI * 2, rad = 2.0 + (i % 2) * 0.35; return [Math.sin(a) * rad, 0, Math.cos(a) * rad]; };
  S.players.push(...swTeamFn(t, (i) => cel(i), [0, 0, 0], Object.fromEntries(PCB.map((_, i) => [i, {run: 0, mood: 4, ry: face(cel(i), [0, 0, 0]), raise: 0.9, jump: 0.14 * Math.abs(Math.sin(t * 6 + i))}]))));
  crowd(S, 0.1, 1);
};
SHOTS.b20 = ({u, S, t, lt}) => {
  celebrate(S, t); S.hud.whistle = lt < 0.5; S.cam = C([Math.sin(-0.3) * 11, 9, -Math.cos(-0.3) * 11], [0, 0.4, 0], 50); S.focus = [0, 0, 0];
  return cap({s: 'FULL TIME', c: YEL});
};
SHOTS.b20b = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(-0.3, 0.6, ease(u));
  S.cam = C([Math.sin(a) * 9, 5.6, -Math.cos(a) * 9], [0, 0.7, 0], 50); S.focus = [0, 0, 0]; S.hud.big = {text: '0-1', color: RED, t0: lt};
  return cap({s: 'STEWARDS ', c: YEL, t: 0}, {s: '1', t: 0.3}, {s: '  UNITED ', c: RED, t: 0.9}, {s: '0', t: 1.2});
};
const statsRows = () => [{label: 'POSSESSION', a: 10, b: 90, pa: 0.1, t: 0.3}, {label: 'TICKETS CHECKED', a: 0, b: 22, pa: 0.0, t: BEAT.b21b.start - BEAT.b21.start + 0.15}, {label: 'EJECTED', a: 11, b: 0, pa: 1, t: BEAT.b21c.start - BEAT.b21.start + 0.15}];
const statsShot = (S: FrameState, t: number, lt: number, ang: number, hug = false) => {
  celebrate(S, t, hug); S.cam = C([Math.sin(ang) * 8.8, 4.2, -Math.cos(ang) * 8.8], [0, 1.0, 0], 48); S.focus = [0, 0, 0];
  S.hud.card = 'stats'; S.hud.cardU = t - BEAT.b21.start; S.hud.stats = {rows: statsRows()};
};
SHOTS.b21 = ({u, S, t, lt}) => { statsShot(S, t, lt, lerp(0.8, 1.1, ease(u))); return []; };
SHOTS.b21b = ({u, S, t, lt}) => { statsShot(S, t, lt, lerp(1.1, 1.4, ease(u))); return []; };
SHOTS.b21c = ({u, S, t, lt}) => { statsShot(S, t, lt, lerp(1.4, 1.7, ease(u))); return []; };
const T_ESC = () => BEAT.b22.start;
SHOTS.b22 = ({u, S, t, lt}) => {
  const x = Math.min(33.0, 14 + (t - T_ESC()) * 6.2);
  S.players = []; for (let k = 0; k < 10; k++) { const z = -7 + k * 1.55; S.players.push(mkP(k, [x - 0.6 * (k % 2), 0, z], Math.PI / 2, {run: 0.7, phase: t * 12 + k, mood: 3, head: 0.2})); }
  S.players.push(mkP(10, [x - 0.4, 0, 8.6], Math.PI / 2, {run: 0.7, phase: t * 12, mood: 3}));
  for (let k = 0; k < 11; k++) S.players.push(mkC(k, [x - 0.6 * (k % 2) + 0.2, 0, -7 + k * 1.55 - 0.78], Math.PI / 2, {run: 0.7, phase: t * 12 + k + 1, mood: 1, arms: 0.3}));
  crowd(S, 0.1, 1); S.cam = C([x - 10, 3.0, 0.5], [x + 3, 1.2, 1], 54); S.focus = [x, 0, 1];
  return cap({s: 'UNITED ARE ', t: 0}, {s: 'ESCORTED OUT', c: RED, t: 0.4});
};
SHOTS.b22b = ({u, S, t, lt}) => {
  const x = Math.min(33.0, 14 + (t - T_ESC()) * 6.2) + 0.2 * lt;
  S.players = []; for (let k = 0; k < 10; k++) { const z = -7 + k * 1.55; S.players.push(mkP(k, [x - 0.6 * (k % 2), 0, z], Math.PI / 2, {run: 0.7, phase: t * 12 + k, mood: 3, head: 0.2})); }
  for (let k = 0; k < 11; k++) S.players.push(mkC(k, [x - 0.6 * (k % 2) + 0.2, 0, -7 + k * 1.55 - 0.78], Math.PI / 2, {run: 0.7, phase: t * 12 + k + 1, mood: 1, arms: 0.3}));
  S.props.sign = {pos: [35.2, 0, 1.0], ry: -Math.PI / 2, text: 'EXIT B', color: '#d9a400'}; crowd(S, 0.1, 1);
  S.cam = C([24, 3.0, -14], [33, 1.4, 0], 56); S.focus = [33, 0, 1];
  return cap({s: 'THROUGH ', t: 0}, {s: 'EXIT B', c: YEL, box: true, t: 0.3});
};
SHOTS.b23 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(1.9, 3.3, ease(u)); S.players = S.players.filter((p) => p.kit === 'sw');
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
  if (hud.big) hud.big.t0 = Math.min(hud.big.t0 || lt, lt);
  const pulse = (t0: number, d: number) => sstep(t0 - 0.15, t0 + 0.2, t) * (1 - sstep(t0 + d - 0.8, t0 + d, t));
  const cheer = Math.max(pulse(GOAL_ON, GOAL_OFF - GOAL_ON + 0.2), pulse(BEAT.b7.start, 2.4) * 0.3);
  const groan = Math.max(pulse(GOAL_OFF, 3.0), pulse(GOAL_ST, 5), pulse(BEAT.b20.start, 14) * 0.8);
  S.crowd = {exc: Math.max(S.crowd.exc, 0.18 + 0.8 * cheer) * (1 - groan), slump: Math.max(S.crowd.slump, groan)};
  S.shakeN = t - IMPACTS[0].t0; S.shakeS = t - IMPACTS[1].t0;
  if (S.shakeN < 0 || S.shakeN > 0.6) S.shakeN = 0; if (S.shakeS < 0 || S.shakeS > 0.6) S.shakeS = 0;
  return S;
}
