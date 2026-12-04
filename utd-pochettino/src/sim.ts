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
// the Pochettinos: sky-blue stripes, slicked hair, stubble. 11 starters + subs (i >= 11)
const PC_LOOK: PlayerS['look'][] = ['poch', 'poch', 'poch', 'poch', 'poch', 'poch', 'cab', 'poch', 'poch', 'press', 'mate'];
const mkC = (i: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id: 12 + i, kit: 'pc', name: 'POCHETTINO', num: i + 1, ...BASE, look: PC_LOOK[i] ?? 'poch', mood: 1, pos, ry, ...o});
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
export const GOAL_ON = BEAT.b13b.start + 0.05;
export const GOAL_OFF = BEAT.b16.start + 0.15;
export const GOAL_PC = BEAT.b22b.start + 0.5;
export const IMPACTS: Impact[] = [{goal: 'N', u: 0.4, v: 0.5, t0: GOAL_ON, amp: 1.0}, {goal: 'S', u: 0.5, v: 0.4, t0: GOAL_PC, amp: 1.0}];
const matchInfo = (bid: string, t: number): {score: [number, number]; minute: string} => {
  const i = BEAT[bid].idx; const mi = (id: string) => BEAT[id].idx;
  let minute = "0'";
  if (i >= mi('b8b')) minute = "2'"; if (i >= mi('b10')) minute = "6'"; if (i >= mi('b13')) minute = "14'"; if (i >= mi('b17')) minute = "35'";
  if (i >= mi('b20')) minute = "60'"; if (i >= mi('b24')) minute = "70'"; if (i >= mi('b29')) minute = "90'"; if (i >= mi('b34')) minute = 'FT';
  return {score: [t >= GOAL_ON && t < GOAL_OFF ? 1 : 0, t >= GOAL_PC ? 1 : 0], minute};
};

// ------------------------------------------------------------------ the Pochettino team: a real 4-4-2 that moves with the ball
const PCB: [number, number][] = [[0, 50], [-12, 42], [-4, 42], [4, 42], [12, 42], [-13, 36], [-5, 36], [5, 36], [13, 36], [-4, 30], [4, 30]];
type PosFn = (i: number, t: number) => V3;
const warmFn = (k = 1, r = 1): PosFn => (i, t) => [PCB[i][0] * 0.8 + Math.sin(t * 1.1 * k + i * 1.3) * 1.9 * r, 0, PCB[i][1] + Math.cos(t * 0.9 * k + i * 0.7) * 1.3 * r];
const playFn = (ball: V3): PosFn => (i, t) => {
  const sh = clamp((ball[2] - 25) * 0.7, -50, 4);
  let x = PCB[i][0] * 0.85 + 0.25 * ball[0] + Math.sin(t * 0.9 + i * 1.7) * 1.1;
  let z = PCB[i][1] + (i === 0 ? sh * 0.3 : sh) + Math.cos(t * 0.8 + i * 0.9) * 0.8;
  if (i === 9) { x = lerp(x, ball[0], 0.55); z = lerp(z, ball[2] + 2, 0.55); }
  return [x, 0, z];
};
const stillAt = (i: number): V3 => [PCB[i][0] * 0.8, 0, PCB[i][1]];
const pcTeamFn = (t: number, fn: PosFn, ball: V3, over: Record<number, Partial<PlayerS>> = {}, hide: number[] = []): PlayerS[] =>
  PCB.map((_, i) => {
    const p0 = fn(i, t), p1 = fn(i, t - 0.08); const vx = (p0[0] - p1[0]) / 0.08, vz = (p0[2] - p1[2]) / 0.08; const sp = Math.hypot(vx, vz);
    const ry = sp > 0.6 ? Math.atan2(vx, vz) : face(p0, ball);
    const base = mkC(i, p0, ry, {run: clamp(sp / 3.4, 0, 1), phase: t * (8 + sp * 0.9) + i, aux: i === 10 ? 0.5 + 0.5 * Math.sin(t * 1.2 + 1) : 0, hairA: 0.3, vis: !hide.includes(i)});
    return {...base, ...(over[i] ?? {})};
  });
const pcStill = (i: number, o: Partial<PlayerS> = {}): Partial<PlayerS> => ({pos: stillAt(i), ry: Math.PI, run: 0, mood: 1, ...o});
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
const ballBoy = (pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({...mkP(0, pos, ry, {name: '', scale: 0.66, mood: 1, ...o}), id: 60, kit: 'gk'});
const REF = (pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => mkP(11, pos, ry, o);

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]; glitch?: boolean};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const cap = (...parts: CapPart[]): Cap[] => [{t0: 0, t1: 99, parts}];
const crowd = (S: FrameState, exc: number, slump = 0) => { S.crowd = {exc, slump}; };
const chip = (S: FrameState, text: string, sub: string | undefined, color: string) => { S.hud.chip = {text, sub, color}; };
const setBall = (S: FrameState, p: V3, vis = true) => { S.ball = {pos: p, rot: spin(p), vis}; };
const KO = (): PlayerS[] => { const u = uni(-6, 0); u[11].vis = false; return u; };

// ---- HOOK
SHOTS.b1 = ({u, S}) => {
  S.players = teamPhoto(-9); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 2.7, 6], [0, 1.2, -9], 60), C([0, 2.4, 4.2], [0, 1.25, -9], 57), ease(u)); S.focus = [0, 0, -8];
  return cap({s: 'MANCHESTER ', t: 0}, {s: 'UNITED', c: RED, t: 0.5});
};
SHOTS.b2 = ({u, S, t}) => {
  S.players = pcTeamFn(t, warmFn(1.3), [0, 0, 0]); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 8.5, 17], [0, 1.0, 37.5], 54), C([0, 7.6, 19], [0, 1.0, 37.5], 52), ease(u)); S.focus = [0, 0, 36];
  return cap({s: 'VS ', c: YEL, t: 0}, {s: 'ELEVEN ', t: 0.35}, {s: 'POCHETTINOS', box: true, t: 0.9});
};
SHOTS.b3 = ({u, S, t}) => {
  S.players = pcTeamFn(t, warmFn(1.3), [0, 0, 0], {9: pcStill(9, {mood: 4})}); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'POCHETTINO 1', 'PRESSES EVERYTHING', RED);
  S.cam = mixC(C([-3.2, 2.3, 21.4], [-3.2, 1.45, 30], 42), C([-3.2, 2.2, 22.4], [-3.2, 1.45, 30], 38), ease(u)); S.focus = [-3, 0, 30];
  return cap({s: 'POCHETTINO 1: ', t: 0}, {s: 'PRESSES EVERYTHING', c: RED, t: 0.9});
};
SHOTS.b3b = ({u, S, t, lt}) => {
  const k = sstep(0.05, 0.7, lt); const rp: V3 = [-1.6, 0, 26.2];
  S.players = pcTeamFn(t, warmFn(1.3), [0, 0, 0], {9: {pos: lerp3(stillAt(9), [-1.6, 0, 27.4], k), ry: Math.atan2(2, -3.5) * 0 + 0.25, run: k > 0 && k < 1 ? 1 : 0, phase: lt * 16, mood: 4}});
  S.players.push(REF(rp, Math.PI, {mood: 2, arms: sstep(0.6, 0.9, lt), jump: lt > 0.7 ? 0.12 : 0})); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = C([-6.2, 2.4, 20.5], [-2.2, 1.3, 27.5], 44); S.focus = [-2, 0, 27];
  return cap({s: 'EVEN ', t: 0}, {s: 'THE REFEREE', c: YEL, t: 0.3});
};
SHOTS.b4 = ({u, S, t, lt}) => {
  S.players = pcTeamFn(t, warmFn(1.3), [0, 0, 0], {10: pcStill(10, {aux: 0.5 + 0.5 * Math.sin(lt * 2.6), mood: 1})}); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'POCHETTINO 2', 'NEVER LETS GO OF HIS MATE', YEL);
  S.cam = mixC(C([3.2, 2.2, 21.6], [3.2, 1.4, 30], 42), C([3.6, 1.9, 24.0], [3.2, 1.5, 30], 34), ease(u)); S.focus = [3, 0, 30];
  return cap({s: 'POCHETTINO 2: ', t: 0}, {s: 'MATE', c: YEL, box: true, t: 1.3});
};
SHOTS.b5 = ({u, S, t, lt}) => {
  S.players = pcTeamFn(t, warmFn(1.3), [0, 0, 0], {6: pcStill(6)}); S.hud.showScore = false; crowd(S, 0.6);
  chip(S, 'POCHETTINO 3', 'EMPTY TROPHY CABINET', BLUE);
  S.cam = mixC(C([-4, 2.3, 27.4], [-4, 1.5, 36], 40), C([-4, 2.3, 26.4], [-4, 1.3, 36.5], 46), ease(sstep(0.35, 0.9, u))); S.focus = [-4, 0, 36];
  return cap({s: 'POCHETTINO 3: ', t: 0}, {s: 'EMPTY CABINET', c: BLUE, box: true, t: 1.9});
};
SHOTS.b6 = ({u, S, t}) => {
  S.players = pcTeamFn(t, warmFn(2.4, 1.6), [0, 0, 0]); S.hud.showScore = false; crowd(S, 0.7);
  S.cam = C([0, 6.8, 17.5], [0, 1, 36], 52); S.focus = [0, 0, 34];
  return cap({s: 'THE OTHER 8: ', t: 0}, {s: 'INTENSITY', c: RED, t: 0.7});
};
SHOTS.b7 = ({u, S, t, lt}) => {
  const k = (lt - 0.05) / 0.5;
  S.players = KO().map((p, i) => (i === 10 ? mkP(10, [1, 0, -0.7], 0, {kick: k >= 0 && k <= 1 ? k : -1}) : p)); S.players[9].pos = [-1.5, 0, -0.6];
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0]));
  setBall(S, lt < 0.3 ? [0, R, 0] : lerp3([0, R, 0], [-1, R, -2.5], clamp((lt - 0.3) / 0.4)));
  S.hud.whistle = lt < 0.3; crowd(S, 0.9);
  S.cam = C([0, 16, -22], [0, 0, 4], 48); S.focus = [0, 0, 4];
  return cap({s: 'KICK-OFF!', c: YEL});
};

// ---- scene 2
SHOTS.b8 = ({u, S, t, lt}) => {
  const fall = sstep(1.0, 1.4, lt); const run = clamp((lt - 0.1) / 0.9);
  S.players = uni(8, 0); S.players[11].vis = false; jog(S.players, t, 0.8, [7, 5, 9]);
  S.players[7] = mkP(7, [lerp(3, 2.2, run), 0, lerp(9, 14.5, run)], 0.1, {run: lt < 1.0 ? 1 : 0, phase: lt * 14, lie: fall, mood: fall > 0.3 ? 3 : 1, lean: 0.1});
  const cx = lerp(-4.5, -2.4, run), cz = lerp(8, 14.8, run);
  S.players[5] = mkP(5, [cx, 0, cz], 0.2, {run: lt < 1.05 ? 1 : 0, phase: lt * 13, lie: -sstep(1.05, 1.45, lt), mood: lt > 1.1 ? 3 : 1});
  S.players[9] = mkP(9, [-0.4, 0, lerp(8, 14.6, run)], -0.2, {run: lt < 1.1 ? 1 : 0, phase: lt * 12, lie: sstep(1.1, 1.5, lt), mood: lt > 1.2 ? 3 : 1});
  S.players.push(...pcTeamFn(t, playFn([2, 0, 15]), [2, 0, 15], {}, []).map((p) => ({...p, mood: 4})));
  setBall(S, lt < 1.0 ? [lerp(3, 2.2, run) + 0.2, R, lerp(9, 14.5, run) + 1.1] : lerp3([2.4, R, 15.6], [4.4, R, 19], clamp((lt - 1.0) / 1.2)));
  crowd(S, 0.5, 0.2); S.hud.chip = {text: 'HAHAHA', color: YEL};
  S.cam = C([7, 2.9, 5], [0, 1.1, 14.5], 50); S.focus = [0, 0, 13];
  return cap({s: 'HOW CAN THEY BE ', t: 0}, {s: 'SO BAD?', c: RED, box: true, t: 0.9});
};
SHOTS.b8b = ({u, S, t, lt}) => {
  const z = lerp(15.5, 24, u), x = lerp(3, 0.5, u);
  S.players = uni(12, 0); S.players[11].vis = false; jog(S.players, t, 0.9, [7]);
  S.players[7] = mkP(7, [x, 0, z], 0.05, {run: 1, phase: t * 13, lean: 0.14, mood: 1});
  setBall(S, [x + 0.2, R, z + 1.1 + 0.25 * Math.sin(t * 13)]);
  S.players.push(...pcTeamFn(t, playFn([x, 0, z]), [x, 0, z])); crowd(S, 0.6);
  S.cam = C([x + 5.5, 2.6, z - 7], [x - 0.6, 1.2, z + 4], 46); S.focus = [x, 0, z];
  return cap({s: "2'  ", c: YEL}, {s: 'FERNANDES GETS THE BALL'});
};
const BB: V3 = [-33.2, 0, 20];
SHOTS.b9 = ({u, S, t, lt}) => {
  const k = sstep(0.0, 1.0, lt); const pp: V3 = lerp3([-25, 0, 20.8], [-31.5, 0, 20.4], k);
  S.players = uni(12, 0); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([-30, 0, 20]), [-30, 0, 20], {9: {pos: pp, ry: -Math.PI / 2, run: k < 1 ? 1 : 0, phase: lt * 16, mood: 4}}));
  S.players.push(ballBoy(BB, Math.PI / 2, {mood: lt > 1.0 ? 2 : 1, jump: lt > 1.0 ? 0.18 : 0, arms: lt > 1.0 ? 0.8 : 0}));
  setBall(S, [-33.0, 0.7, 20.5], lt < 1.2); crowd(S, 0.6);
  S.cam = C([-32.4, 2.0, 13.8], [-32.4, 1.25, 20.4], 42); S.focus = [-32, 0, 20];
  return cap({s: 'POCHETTINO 1 ', t: 0}, {s: 'PRESSES THE BALL BOY', c: RED, t: 0.5});
};
SHOTS.b9b = ({u, S, t, lt}) => {
  const a = sstep(0.0, 0.5, lt), b = sstep(0.6, 1.2, lt);
  const pp: V3 = lt < 0.6 ? lerp3([-31.5, 0, 20.4], [-29.5, 0, 17.5], a) : lerp3([-29.5, 0, 17.5], [-33.0, 0, 12.6], b);
  S.players = uni(12, 0); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([-30, 0, 17]), [-30, 0, 17], {9: {pos: pp, ry: lt < 0.6 ? -2.0 : -2.9, run: 1, phase: lt * 16, mood: 4, lean: lt < 0.6 ? 0.7 : 0.2, kneel: lt < 0.5 ? 0.35 : 0}}));
  S.players.push(ballBoy(BB, Math.PI / 2, {mood: 2, arms: 0.9}));
  setBall(S, lt < 0.5 ? lerp3([-33.0, R, 20.5], [-29.0, R, 16.2], a) : [-29.0, R, 16.2]);
  S.props.flag = {a: lt > 1.15 ? 0.7 * Math.exp(-(lt - 1.15) * 3) * Math.cos((lt - 1.15) * 20) : 0, pos: [-33.8, 0, 12]}; crowd(S, 0.6);
  S.cam = C([-17.5, 3.4, 16.5], [-31.2, 1.1, 16.5], 58); S.focus = [-31, 0, 16];
  return cap({s: 'THEN THE BALL. THEN THE ', t: 0}, {s: 'CORNER FLAG', c: YEL, t: 0.9});
};
const MATE_P: V3 = [3.2, 0, 48.4];
const mateOver = (o: Partial<PlayerS>): Record<number, Partial<PlayerS>> => ({10: {pos: MATE_P, ry: Math.PI, run: 0, ...o}});
SHOTS.b10 = ({u, S, t, lt}) => {
  const k = (lt - 0.15) / 0.55;
  S.players = uni(10, 0); S.players[11].vis = false; S.players[5] = mkP(5, [-4.6, 0, 33.2], 0.1, {kick: k >= 0 && k <= 1 ? k : -1, lean: 0.05, mood: 1});
  S.players.push(...pcTeamFn(t, playFn([-2, 0, 34]), [-2, 0, 34], mateOver({aux: 0.2}), [2, 3, 4, 8])); crowd(S, 0.6);
  setBall(S, lt < 0.4 ? [-2.8, R, 34.2] : lerp3([-2.8, R, 34.2], [3.3, 17, 44], clamp((lt - 0.4) / 1.0)));
  S.cam = C([-10, 2.4, 25], [-1, 2.4, 38], 50); S.focus = [-1, 0, 36];
  return cap({s: "6'  ", c: YEL}, {s: 'MBEUMO SHOOTS'});
};
const T_HIT = () => BEAT.b12.start + 0.35;
const T_FALL = () => BEAT.b11.start + 2.3;
const THERMOS: V3 = [3.55, 1.3, 47.95];
const fallBall = (t: number): V3 => { const u = clamp((t - T_FALL()) / (T_HIT() - T_FALL())); return [THERMOS[0], THERMOS[1] + 0.12 + 13 * (1 - u * u), THERMOS[2]]; };
SHOTS.b11 = ({u, S, t, lt}) => {
  S.players = uni(10, 0); S.players[11].vis = false; jog(S.players, t, 0.8);
  S.players.push(...pcTeamFn(t, playFn([3, 0, 40]), [3, 0, 40], mateOver({aux: 0.5 + 0.5 * Math.sin(lt * 3.1), mood: 1}), [2, 3, 4, 8])); crowd(S, 0.5);
  setBall(S, fallBall(t), t > T_FALL());
  chip(S, 'POCHETTINO 2', 'SIPS HIS MATE', YEL);
  S.cam = mixC(C([8.4, 2.0, 46.6], [3.3, 1.4, 48.4], 40), C([7.2, 1.9, 46.4], [3.5, 1.5, 48.2], 34), ease(u)); S.focus = [3, 0, 47];
  return cap({s: 'POCHETTINO 2 ', t: 0}, {s: 'SIPS HIS MATE', c: YEL, t: 0.6});
};
SHOTS.b12 = ({u, S, t, lt}) => {
  const hit = t >= T_HIT(); const after = clamp((t - T_HIT()) / 0.6);
  S.players = uni(10, 0); S.players[11].vis = false; jog(S.players, t, 0.8);
  S.players.push(...pcTeamFn(t, playFn([3, 0, 40]), [3, 0, 40], mateOver({aux: 1, mood: hit ? 2 : 1, lean: hit ? -0.12 : 0}), [2, 3, 4, 8])); crowd(S, 0.5);
  setBall(S, hit ? lerp3(THERMOS, [3.9, R, 47.3], after) : fallBall(t));
  S.cam = C([7.2, 1.9, 46.4], [3.5, 1.5, 48.2], 34); S.focus = [3, 0, 47];
  return cap({s: 'STRAIGHT INTO HIS ', t: 0}, {s: 'THERMOS', c: YEL, box: true, t: 0.5});
};
SHOTS.b12b = ({u, S, t, lt}) => {
  S.players = []; S.players.push(...pcTeamFn(t, playFn([3, 0, 40]), [3, 0, 40], mateOver({aux: 1, mood: 2, lookYaw: 0.5 * Math.sin(lt * 4)}), [2, 3, 4, 8])); S.players.push(mkP(0, [-30, 0, -40], 0, {vis: false}));
  setBall(S, [3.9, R, 47.3]); crowd(S, 0.4); chip(S, 'SAVED BY A FLASK', undefined, BLUE);
  S.cam = mixC(C([5.8, 1.9, 45.6], [3.4, 1.3, 48.2], 36), C([5.2, 1.8, 46.2], [3.4, 1.3, 48.2], 28), ease(u)); S.focus = [3, 0, 47];
  return cap({s: 'SAVED. ', t: 0}, {s: 'BY A FLASK', c: BLUE, t: 0.4});
};
SHOTS.b13 = ({u, S, t, lt}) => {
  const run = sstep(0, 0.9, lt); const cx = lerp(3.5, 1.6, run), cz = lerp(24, 36, run); const k = (lt - 0.7) / 0.55;
  S.players = uni(14, 0); S.players[11].vis = false; jog(S.players, t, 0.8, [8]);
  S.players[8] = mkP(8, [cx, 0, cz], 0, {run: lt < 0.95 ? 1 : 0, phase: lt * 14, kick: k >= 0 && k <= 1 ? k : -1, lean: 0.1, mood: 4});
  S.players.push(...pcTeamFn(t, playFn([cx, 0, cz]), [cx, 0, cz], {0: {pos: [lt > 1.0 ? lerp(0, 2.6, sstep(1.0, 1.4, lt)) : 0, 0, 50.5], ry: Math.PI, mood: 2, lean: lt > 1.0 ? 0.6 : 0, jump: lt > 1.0 ? 0.3 * Math.sin(Math.PI * clamp((lt - 1.0) / 0.6)) : 0, arms: lt > 1.0 ? 0.6 : 0}}));
  setBall(S, lt < 0.95 ? [cx + 0.2, R, cz + 1.1] : lerp3([cx + 0.2, R, 36.4], [-1.5, 0.7, 53.1], clamp((lt - 0.95) / 0.5))); crowd(S, 0.8);
  S.cam = C([7.2, 2.8, 24], [0, 1.4, 42], 48); S.focus = [1, 0, 38];
  return cap({s: "14'  ", c: YEL}, {s: 'CUNHA SCORES!', c: GRN, t: 0.7});
};
SHOTS.b13b = ({u, S, t, lt}) => {
  S.players = uni(14, 0); S.players[11].vis = false;
  [5, 6, 7, 9, 10].forEach((id, i) => { S.players[id] = mkP(id, [lerp(-3 + i * 2, 4 + i, ease(clamp(lt / 2))), 0, lerp(26, 38, ease(clamp(lt / 2)))], 0.3, {raise: 0.8, mood: 4, run: 0.8, phase: lt * 12 + i}); });
  S.players[8] = mkP(8, [lerp(1.6, 6, ease(clamp(lt / 1.8))), 0, lerp(36.4, 39, ease(clamp(lt / 1.8)))], 0.8, {raise: 1, mood: 4, run: 0.7, phase: lt * 11});
  S.players.push(...pcTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {}).map((p, i) => ({...p, mood: 3, run: 0, arms: i % 2 ? 0.8 : 0, head: 0.2})));
  S.players[12].pos = [0, 0, 50.5]; S.players[12].kneel = 1; S.players[12].arms = 1;
  setBall(S, [-1.5, 0.45, 53.4]); crowd(S, 0.95); S.hud.big = {text: '1-0', color: YEL, t0: 0};
  S.cam = C([8, 3.4, 40], [0.5, 1.5, 49], 52); S.focus = [0, 0, 46];
  return cap({s: 'ONE-NIL UNITED! ', t: 0}, {s: 'THE STADIUM ERUPTS', c: YEL, t: 0.8});
};
const REFP: V3 = [-5.8, 0, 40];
const vscene = (S: FrameState, t: number) => {
  S.players = uni(20, 0).slice(0, 12); S.players[11].vis = false; S.players.forEach((p) => { if (p.id < 11) { p.raise = 0.5; p.mood = 4; } });
  S.players.forEach((p) => { p.pos = [p.pos[0] * 0.7, 0, p.pos[2] + 14]; });
};
SHOTS.b14 = ({u, S, t, lt}) => {
  vscene(S, t); S.players.push(...pcTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {}, [6, 3, 2]).map((p, i) => ({...p, mood: 3, run: 0})));
  S.players.push(REF(REFP, 0.3, {gest: 5, mood: 3, lookYaw: 0.3 * Math.sin(lt * 3)})); crowd(S, 0.5);
  chip(S, 'VAR CHECK…', 'REVIEWING', BLUE);
  S.cam = C([-0.8, 2.6, 33.6], [-5.6, 1.4, 40], 46); S.focus = [-5, 0, 40];
  return cap({s: 'BUT WAIT… ', t: 0}, {s: 'VAR CHECKS', c: BLUE, t: 0.7});
};
const hugShot = (S: FrameState, t: number, lt: number, hugU: number, solo = false) => {
  vscene(S, t);
  const pp: V3 = lerp3([-1.5, 0, 36], [REFP[0], 0, REFP[2] - 1.0], hugU);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 45]), [0, 0, 45], {9: {pos: pp, ry: hugU < 1 ? Math.atan2(REFP[0] - pp[0], REFP[2] - pp[2]) : 0, run: hugU > 0 && hugU < 1 ? 1 : 0, phase: lt * 16, gest: hugU >= 1 ? 4 : 0, mood: 4, lean: 0.08}}, solo ? [0, 1, 2, 3, 4, 5, 6, 7, 8, 10] : [6, 3, 2]).map((p, i) => (i === 9 ? p : {...p, mood: 3, run: 0})));
  S.players.push(REF(REFP, Math.PI, {mood: hugU >= 1 ? 2 : 0, lean: hugU >= 1 ? -0.12 + 0.06 * Math.sin(t * 16) : 0, jump: hugU >= 1 ? 0.08 * Math.abs(Math.sin(t * 9)) : 0}));
};
SHOTS.b15 = ({u, S, t, lt}) => {
  hugShot(S, t, lt, sstep(0.1, 0.95, lt)); crowd(S, 0.4);
  S.cam = C([-0.8, 2.6, 33.4], [-5.2, 1.3, 39], 46); S.focus = [-5, 0, 39];
  return cap({s: 'POCHETTINO ', t: 0}, {s: 'HUGS THE REFEREE', c: RED, t: 0.5});
};
SHOTS.b15b = ({u, S, t, lt}) => {
  hugShot(S, t, lt, 1, true); crowd(S, 0.4);
  S.cam = C([-2.6, 2.2, 36.2], [-5.8, 1.4, 39.6], 36); S.focus = [-5, 0, 39];
  return cap({s: 'AND WON’T ', t: 0}, {s: 'LET GO', c: YEL, t: 0.3});
};
SHOTS.b16 = ({u, S, t, lt}) => {
  hugShot(S, t, lt, 1); crowd(S, 0.2, 0.5);
  S.hud.big = {text: 'NO GOAL', color: RED, t0: 0}; chip(S, 'REASON:', 'TOO MUCH INTENSITY', YEL);
  S.cam = C([1.6, 3.1, 32.4], [-4.4, 1.3, 39.5], 50); S.focus = [-4, 0, 39];
  return [];
};

// ---- scene 3
const HUD_C: V3 = [0, 0, 9];
const huddleFn: PosFn = (i, t) => { const a = (i / 11) * Math.PI * 2 + 0.3; return [HUD_C[0] + Math.sin(a) * 2.5, 0, HUD_C[2] + Math.cos(a) * 2.5]; };
const huddleTeam = (t: number, over: Record<number, Partial<PlayerS>> = {}, hide: number[] = [5]) => pcTeamFn(t, huddleFn, HUD_C, Object.fromEntries(PCB.map((_, i) => [i, {run: 0, ry: face(huddleFn(i, t), HUD_C), mood: 1, ...(over[i] ?? {})}])), hide);
SHOTS.b17 = ({u, S, t, lt}) => {
  S.players = uni(-4, 0).map((p) => ({...p, pos: [p.pos[0] * 0.8, 0, p.pos[2] - 6] as V3, mood: 1})); S.players[11].vis = false;
  const k = sstep(0.0, 1.3, lt);
  S.players.push(...pcTeamFn(t, (i, tt) => lerp3(playFn([0, 0, 25])(i, tt), huddleFn(i, tt), k), HUD_C));
  S.hud.whistle = lt < 0.4; crowd(S, 0.4);
  S.cam = C([0, 8, -7], [0, 1, 8], 54); S.focus = [0, 0, 8];
  return cap({s: "35'  ", c: YEL}, {s: 'TIME-OUT'});
};
const cabCam = (u: number, d0: number, d1: number, h: number): Cam => ({p: [0.4, h, lerp(9 - d0, 9 - d1, u)], l: [0, 1.0, 9], fov: 40});
SHOTS.b18 = ({u, S, t, lt}) => {
  S.players = huddleTeam(t, {6: {pos: [0, 0, 8.4], ry: Math.PI, aux: sstep(0.4, 2.2, lt), mood: 1}});
  S.players.push(mkP(11, [30, 0, 0], 0, {vis: false})); crowd(S, 0.4);
  S.cam = mixC(C([0.8, 1.7, 4.0], [0, 1.1, 8.4], 42), C([0.5, 1.5, 5.6], [0, 1.1, 8.4], 36), ease(u)); S.focus = [0, 0, 8];
  return cap({s: 'POCHETTINO 3 ', t: 0}, {s: 'OPENS THE CABINET', c: BLUE, t: 0.6});
};
SHOTS.b19 = ({u, S, t, lt}) => {
  S.players = huddleTeam(t, {6: {pos: [0, 0, 8.4], ry: Math.PI, aux: 1, mood: 2}}); crowd(S, 0.3);
  chip(S, 'EMPTY', undefined, RED);
  S.cam = C([0.5, 1.4, 5.4], [0, 1.15, 8.4], 34); S.focus = [0, 0, 8];
  return cap({s: 'EMPTY', c: RED, box: true});
};
SHOTS.b19b = ({u, S, t, lt}) => {
  S.players = huddleTeam(t, {6: {pos: [0, 0, 8.4], ry: Math.PI, aux: 1, mood: 3, head: 0.3, lean: 0.1}}); crowd(S, 0.3, 0.3);
  if (lt > 1.4) S.hud.big = {text: '0', color: RED, t0: lt - 1.4};
  chip(S, 'TROPHIES', undefined, YEL);
  S.cam = mixC(C([0.5, 2.0, 4.0], [0, 1.2, 8.4], 42), C([0.3, 2.9, 1.2], [0, 1.1, 8.4], 46), ease(u)); S.focus = [0, 0, 8];
  return [{t0: 0, t1: 1.5, parts: [{s: 'EIGHT YEARS', c: YEL}]}, {t0: 1.5, t1: 99, parts: [{s: 'ZERO ', t: 0}, {s: 'TROPHIES', c: RED, t: 0.3}]}];
};
SHOTS.b19c = ({u, S, t, lt}) => {
  S.players = huddleTeam(t, {6: {pos: [0, 0, 8.4], ry: Math.PI, aux: 1, mood: 1, gest: 0, lean: -0.15, jump: 0.1 * Math.abs(Math.sin(t * 8))}}); crowd(S, 0.5);
  S.cam = C([0.3, 2.9, 1.2], [0, 1.2, 8.4], 46); S.focus = [0, 0, 8];
  return cap({s: 'VERY ', t: 0}, {s: 'PROUD', c: YEL, t: 0.3});
};
const uniBack = (): PlayerS[] => { const f = uni(-40, 0); f[0] = mkP(0, [0, 0, -51.2], 0, {mood: 2}); f[11].vis = false; return f; };
const DAL: V3 = [-10.5, 0, -44];
SHOTS.b20 = ({u, S, t, lt}) => {
  S.players = uniBack(); jog(S.players, t, 0.5, [0, 1]);
  S.players[1] = mkP(1, DAL, 0.2, {mood: 1});
  S.players.push(...pcTeamFn(t, playFn([0, 0, -46]), [0, 0, -46]));
  setBall(S, [0.3, R, -50.2]); crowd(S, 0.4);
  S.cam = mixC(C([-16, 3.6, -40], [0, 1.4, -34], 56), C([-15, 3.8, -38], [0, 1.4, -33], 56), ease(u)); S.focus = [0, 0, -36];
  return cap({s: "60'  ", c: YEL}, {s: 'LAMMENS PLAYS IT OUT'});
};
const pressFn = (u: number, ball: V3): PosFn => (i, t) => {
  const a = playFn([0, 0, -46])(i, t); const off = i === 0 ? 22 : i <= 4 ? 12 : i <= 8 ? 8.5 : 3.5;
  const tgt: V3 = [PCB[i][0] * 0.55 + ball[0] * 0.2 + Math.sin(t * 2 + i) * 0.6, 0, ball[2] + off];
  return lerp3(a, tgt, u);
};
SHOTS.b21 = ({u, S, t, lt}) => {
  const k = sstep(0.1, 3.0, lt);
  S.players = uniBack(); jog(S.players, t, 0.5, [0, 1]); S.players[1] = mkP(1, DAL, 0.2, {mood: 2});
  S.players.push(...pcTeamFn(t, pressFn(k, [0, 0, -46]), [0, 0, -46]).map((p) => ({...p, mood: 4, run: Math.max(p.run, k > 0.02 && k < 0.98 ? 1 : p.run)})));
  setBall(S, [0.3, R, -50.2]); crowd(S, 0.6);
  S.cam = C([-17, 3.7, -27], [0, 1.4, -36], 58); S.focus = [0, 0, -36];
  return cap({s: 'ALL ELEVEN ', t: 0}, {s: 'SPRINT FORWARD', c: RED, t: 0.7});
};
SHOTS.b22 = ({u, S, t, lt}) => {
  const fin = pressFn(1, [0, 0, -46]);
  const dk = sstep(0.55, 1.0, lt); const lamP: V3 = [0, 0, -51.2];
  S.players = uniBack(); jog(S.players, t, 0.4, [0, 1]);
  S.players[0] = mkP(0, lamP, 0, {mood: lt > 1.4 ? 2 : 1, kick: (lt - 2.0) / 0.4 >= 0 && (lt - 2.0) / 0.4 <= 1 ? (lt - 2.0) / 0.4 : -1});
  S.players[1] = mkP(1, DAL, 0.2, {mood: lt > 0.8 ? 3 : 1, kick: (lt - 0.1) / 0.5 >= 0 && (lt - 0.1) / 0.5 <= 1 ? (lt - 0.1) / 0.5 : (lt - 1.05) / 0.45 >= 0 && (lt - 1.05) / 0.45 <= 1 ? (lt - 1.05) / 0.45 : -1});
  const presser: V3 = lt < 1.2 ? lerp3(fin(9, t), [DAL[0] + 1.2, 0, DAL[2] - 0.2], dk) : lerp3([DAL[0] + 1.2, 0, DAL[2] - 0.2], [0.9, 0, -48.8], sstep(1.3, 2.1, lt));
  S.players.push(...pcTeamFn(t, (i, tt) => { const p = fin(i, tt); return i === 9 ? presser : [p[0], 0, p[2] + 2 * Math.sin(tt * 3 + i) * 0.2]; }, [0, 0, -46], {9: {run: 1, mood: 4, phase: lt * 17}}).map((p) => ({...p, mood: 4})));
  const segs: Seg[] = [{t0: 0, t1: 0.2, a: [0.3, R, -50.2], b: [0.3, R, -50.2], h: 0}, {t0: 0.2, t1: 0.75, a: [0.3, R, -50.2], b: [DAL[0], R, DAL[2]], h: 0}, {t0: 0.75, t1: 1.2, a: [DAL[0], R, DAL[2]], b: [DAL[0], R, DAL[2]], h: 0}, {t0: 1.2, t1: 1.75, a: [DAL[0], R, DAL[2]], b: [0.2, R, -50.4], h: 0}, {t0: 1.75, t1: 2.35, a: [0.2, R, -50.4], b: [0.2, R, -50.4], h: 0}, {t0: 2.35, t1: 3.3, a: [0.6, 0.8, -48.2], b: [1.2, 0.3, -52.9], h: 0.4}];
  setBall(S, ballOn(segs, lt)); crowd(S, 0.5);
  S.hud.chip = lt > 0.8 && lt < 1.3 ? {text: 'PRESSED!', color: RED} : lt > 1.8 && lt < 2.4 ? {text: 'PRESSED!', color: RED} : null;
  S.cam = C([-12, 3.6, -36], [0, 1.2, -47], 52); S.focus = [0, 0, -46];
  return cap({s: 'PRESSED! ', c: RED, t: 0}, {s: 'BACK TO LAMMENS', t: 0.1});
};
SHOTS.b22b = ({u, S, t, lt}) => {
  const fin = pressFn(1, [0, 0, -46]);
  S.players = uniBack(); jog(S.players, t, 0.4, [0, 1]); S.players[1] = mkP(1, DAL, 0.2, {mood: 3});
  S.players[0] = mkP(0, [0, 0, -51.2], 0, {mood: 3, kneel: sstep(0.5, 0.9, lt), arms: sstep(0.6, 1.0, lt), head: 0.3});
  S.players.push(...pcTeamFn(t, (i, tt) => (i === 9 ? [0.9, 0, -48.8] : fin(i, tt)), [0, 0, -46], {9: {run: 0, mood: 4, ry: Math.PI + 0.3, raise: sstep(0.5, 0.9, lt)}}).map((p, i) => ({...p, mood: 4, raise: i === 9 ? p.raise : sstep(0.5, 0.9, lt) * 0.8})));
  setBall(S, lt < 0.5 ? lerp3([1.0, 0.4, -52.0], [1.2, 0.3, -52.9], 0.3 + lt) : [1.2, R, -53.3]); crowd(S, 0.2, 0.8);
  if (lt > 0.5) S.hud.big = {text: '0-1', color: RED, t0: lt - 0.5};
  S.cam = C([6.6, 3.0, -42.4], [0.6, 1.5, -50], 50); S.focus = [0, 0, -48];
  return cap({s: 'INTO HIS ', t: 0}, {s: 'OWN NET!', c: RED, box: true, t: 0.4});
};
SHOTS.b23 = ({u, S, t, lt}) => {
  const fin = pressFn(1, [0, 0, -46]);
  S.players = uniBack(); jog(S.players, t, 0.3, [0, 1]); S.players[1] = mkP(1, DAL, 0.2, {mood: 3}); S.players[0] = mkP(0, [0, 0, -51.2], 0, {mood: 3, kneel: 1, arms: 1, head: 0.3});
  S.players.push(...pcTeamFn(t, (i, tt) => (i === 9 ? [0.9, 0, -48.8] : fin(i, tt)), [0, 0, -46], {}).map((p) => ({...p, mood: 4, raise: 0.9, jump: 0.14 * Math.abs(Math.sin(t * 9 + p.id))})));
  setBall(S, [1.2, R, -53.3]); crowd(S, 0.2, 1); S.hud.big = {text: '0-1', color: RED, t0: 1};
  S.cam = C([6.6, 3.0, -42.4], [0.6, 1.5, -50], 50); S.focus = [0, 0, -48];
  return cap({s: 'NIL-ONE', c: RED});
};

// ---- scene 4: the substitutions
const SUBS_N = 20;
const subPlayer = (k: number, t: number): PlayerS | null => {
  const t0 = BEAT.b24.start + 1.5 + k * 0.14; if (t < t0) return null;
  const tgt: V3 = k === SUBS_N - 1 ? [-6, 0, -6] : [(hf(k, 1) - 0.5) * 42, 0, -26 + hf(k, 2) * 44];
  const st: V3 = [36, 0, -8 + (k % 6) * 3.2]; const u = sstep(t0, t0 + 2.3, t);
  const pos = lerp3(st, tgt, u); const moving = u > 0 && u < 1;
  const jx = u >= 1 ? Math.sin(t * 1.3 + k) * 0.6 : 0, jz = u >= 1 ? Math.cos(t * 1.1 + k * 2) * 0.6 : 0;
  return mkC(11 + k, [pos[0] + jx, 0, pos[2] + jz], moving ? Math.atan2(tgt[0] - st[0], tgt[2] - st[2]) : Math.PI * (0.3 + hf(k, 3)), {run: moving ? 1 : 0.3, phase: t * 11 + k, num: k === SUBS_N - 1 ? 40 : 12 + k, mood: 1, raise: u >= 1 && k % 3 === 0 ? 0.5 : 0});
};
const allSubs = (S: FrameState, t: number) => { for (let k = 0; k < SUBS_N; k++) { const p = subPlayer(k, t); if (p) S.players.push(p); } };
SHOTS.b24 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 1})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0])); allSubs(S, t);
  S.players.push(mkC(40, [36.4, 0, -10], -Math.PI / 2, {gest: 0, mood: 1, num: 12}));
  crowd(S, 0.5);
  S.cam = C([17, 3.0, -8], [36, 1.5, -8], 54); S.focus = [30, 0, -8];
  return cap({s: "70'  ", c: YEL}, {s: 'POCHETTINO SUBSTITUTION'});
};
SHOTS.b25 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 3})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0])); allSubs(S, t); crowd(S, 0.6);
  chip(S, `SUBS: ${Math.min(39, Math.floor(1 + u * 38))}`, undefined, RED);
  S.cam = C([22, 6.5, -18], [0, 0.8, 0], 60); S.focus = [0, 0, -4];
  return cap({s: 'THEN ', t: 0}, {s: 'ANOTHER', c: YEL, t: 0.3}, {s: '. THEN ', t: 0.7}, {s: 'ANOTHER', c: YEL, t: 1.0});
};
SHOTS.b26 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 3})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([4, 0, 20]), [4, 0, 20], {3: {pos: [4, 0, 19], ry: Math.PI, run: 0, raise: 0.85 * Math.abs(Math.sin(t * 3)), mood: 4}})); allSubs(S, t); crowd(S, 0.6);
  S.cam = C([4.4, 2.1, 12.6], [4, 1.55, 19], 40); S.focus = [4, 0, 19];
  return cap({s: 'POCHETTINO ', t: 0}, {s: '4', c: YEL, box: true, t: 0.5}, {s: ' IS ON', t: 0.8});
};
SHOTS.b27 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 3})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0])); allSubs(S, t);
  const p40 = subPlayer(SUBS_N - 1, t); if (p40) { p40.raise = 0.9 * Math.abs(Math.sin(t * 3)); p40.mood = 4; p40.run = 0; p40.ry = Math.PI; }
  crowd(S, 0.6);
  S.cam = C([-6, 2.2, -12.8], [-6, 1.6, -6], 40); S.focus = [-6, 0, -6];
  return cap({s: 'POCHETTINO ', t: 0}, {s: '40', c: YEL, box: true, t: 0.5}, {s: ' IS ON', t: 0.8});
};
SHOTS.b28 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 3})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0]).map((p) => ({...p, pos: [p.pos[0] + (p.pos[0] > 0 ? 6 : -6), 0, p.pos[2] + 6] as V3}))); allSubs(S, t);
  S.players.push(REF([0, 0, 6], Math.PI, {mood: 2, arms: 0.8, jump: 0.06 * Math.abs(Math.sin(t * 6))}));
  S.props.cards = {pos: [0, 0, 6]}; crowd(S, 0.5); chip(S, 'CARDS LEFT', '0', RED);
  S.cam = C([0, 2.4, -2.4], [0, 1.9, 6], 46); S.focus = [0, 0, 6];
  return cap({s: 'THE REFEREE ', t: 0}, {s: 'RAN OUT OF CARDS', c: RED, t: 0.5});
};
SHOTS.b29 = ({u, S, t, lt}) => {
  S.players = uni(-6, 0).map((p) => ({...p, mood: 3})); S.players[11].vis = false; jog(S.players, t, 0.9);
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0])); allSubs(S, t); crowd(S, 0.7);
  S.cam = C([0, 16, -24], [0, 0, 4], 52); S.focus = [0, 0, 4];
  return cap({s: "90'", c: YEL});
};
SHOTS.b30 = ({u, S, t, lt}) => {
  const z = lerp(40, 49.6, ease(clamp(lt / 2.0))), x = lerp(-1, 0.4, u);
  S.players = uni(0, 0).slice(0, 12); S.players[11].vis = false; S.players.forEach((p) => { if (p.id !== 9) p.pos = [p.pos[0] * 0.8, 0, p.pos[2] - 20] as V3; p.mood = 1; });
  S.players[9] = mkP(9, [x, 0, z], 0, {run: lt < 2.0 ? 1 : 0, phase: lt * 11, lean: 0.1, mood: 1});
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0], {10: {pos: [3.5, 0, 51.6], ry: Math.PI, run: 0, aux: 0.7}}, [0]).map((p, i) => (i === 10 ? p : {...p, pos: [p.pos[0], 0, Math.min(p.pos[2], 10)] as V3})));
  allSubs(S, t);
  setBall(S, [x + 0.1, R, z + 1.0 + 0.2 * Math.sin(lt * 11)]); crowd(S, 0.5);
  S.cam = mixC(C([-5.5, 2.4, 38], [0.5, 1.2, 50], 48), C([-4, 2.0, 43], [0.5, 1.2, 52], 44), ease(u)); S.focus = [0, 0, 48];
  return [{t0: 0, t1: 1.1, parts: [{s: 'ZIRKZEE, ', t: 0}, {s: 'ALONE', c: YEL, t: 0.4}]}, {t0: 1.1, t1: 99, parts: [{s: 'ONE METER ', t: 0}, {s: 'OUT', c: YEL, t: 0.4}]}];
};
const T_BAR = () => BEAT.b31.start + 0.75;
const T_THERMOS = () => BEAT.b32.start + 0.7;
const ballRebound = (t: number): V3 => ballOn([
  {t0: T_BAR() - 0.45, t1: T_BAR(), a: [0.6, R, 51.5], b: [0.2, 2.44, 52.4], h: 0.1},
  {t0: T_BAR(), t1: T_THERMOS(), a: [0.2, 2.44, 52.4], b: [3.5, 1.55, 48.0], h: 1.6},
  {t0: T_THERMOS(), t1: T_THERMOS() + 1.1, a: [3.5, 1.55, 48.0], b: [7.5, R, 44.5], h: 1.6},
], t);
const zirk = (S: FrameState, t: number, lt: number) => {
  S.players = uni(0, 0).slice(0, 12); S.players[11].vis = false; S.players.forEach((p) => { p.pos = [p.pos[0] * 0.8, 0, p.pos[2] - 20] as V3; p.mood = 1; });
  const kk = (t - (T_BAR() - 0.6)) / 0.5;
  S.players[9] = mkP(9, [0.5, 0, 50.3], 0, {kick: kk >= 0 && kk <= 1 ? kk : -1, lean: 0.08, mood: 4, kneel: t > T_THERMOS() + 0.2 ? clamp((t - T_THERMOS() - 0.2) / 0.5) : 0, arms: t > T_THERMOS() + 0.2 ? clamp((t - T_THERMOS() - 0.2) / 0.5) : 0});
  const hit = t > T_THERMOS();
  S.players.push(...pcTeamFn(t, playFn([0, 0, 0]), [0, 0, 0], {10: {pos: [3.5, 0, 49.0], ry: Math.PI, run: 0, aux: 1, mood: hit ? 2 : 1, lean: hit ? -0.12 : 0}}, [0]).map((p, i) => (i === 10 ? p : {...p, pos: [p.pos[0], 0, Math.min(p.pos[2], 10)] as V3})));
  allSubs(S, t); setBall(S, t < T_BAR() - 0.45 ? [0.6, R, 51.5] : ballRebound(t)); crowd(S, 0.5);
};
SHOTS.b31 = ({u, S, t, lt}) => {
  zirk(S, t, lt);
  S.cam = C([6.8, 2.0, 46.8], [0.5, 1.9, 52.2], 46); S.focus = [0, 0, 50];
  return cap({s: 'HITS THE ', t: 0}, {s: 'CROSSBAR!', c: RED, box: true, t: 0.4});
};
SHOTS.b32 = ({u, S, t, lt}) => {
  zirk(S, t, lt);
  S.cam = mixC(C([6.8, 2.0, 46.8], [0.5, 1.9, 52.2], 46), C([6.4, 2.4, 43.6], [3.5, 1.5, 48.4], 42), ease(clamp(lt / 0.6))); S.focus = [2, 0, 49];
  return cap({s: 'IT BOUNCES OFF A ', t: 0}, {s: 'THERMOS', c: YEL, box: true, t: 0.8});
};
SHOTS.b33 = ({u, S, t, lt}) => {
  zirk(S, t, lt); chip(S, 'NOTHING', undefined, RED);
  S.cam = C([3.0, 2.0, 45.2], [0.5, 1.0, 50.3], 40); S.focus = [0.5, 0, 50];
  return cap({s: 'NOTHING', c: RED});
};

// ---- scene 5: full time
const celebrate = (S: FrameState, t: number, hugs = false) => {
  S.players = uni(0, 0).slice(0, 11).map((p, i) => { const a = (i / 11) * Math.PI * 2 + 0.6, rad = 5.0 + (i % 3) * 0.8; return mkP(i, [Math.sin(a) * rad, 0, Math.cos(a) * rad], a + Math.PI * (i % 2), {lie: i % 2 ? 1 : -1, mood: 3}); });
  const cel = (i: number, tt: number): V3 => { const a = (i / 11) * Math.PI * 2, rad = 2.0 + (i % 2) * 0.35; return [Math.sin(a) * rad, 0, Math.cos(a) * rad]; };
  S.players.push(...pcTeamFn(t, cel, [0, 0, 0], Object.fromEntries(PCB.map((_, i) => [i, {run: 0, mood: 4, ry: face(cel(i, t), [0, 0, 0]) + (hugs && i % 2 ? 0.0 : 0), raise: hugs ? 0 : 0.9, gest: hugs ? 4 : 0, jump: 0.14 * Math.abs(Math.sin(t * 6 + i)), lean: hugs ? 0.1 : 0}])).valueOf() as Record<number, Partial<PlayerS>>));
  crowd(S, 0.1, 1);
};
const statsRows = () => [{label: 'POSSESSION', a: 2, b: 98, pa: 0.02, t: 0.3}, {label: 'HUGS', a: 0, b: 11, pa: 0.0, t: BEAT.b37.start - BEAT.b36.start + 0.15}, {label: 'TROPHIES', a: 0, b: 0, pa: 0.5, t: BEAT.b38.start - BEAT.b36.start + 0.15}];
SHOTS.b34 = ({u, S, t, lt}) => {
  celebrate(S, t); S.hud.whistle = lt < 0.5; const a = lerp(-0.3, 0.4, ease(u));
  S.cam = C([Math.sin(a) * 11, 9, -Math.cos(a) * 11], [0, 0.4, 0], 50); S.focus = [0, 0, 0];
  return cap({s: 'FULL TIME', c: YEL});
};
SHOTS.b35 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(0.4, 1.0, ease(u));
  S.cam = C([Math.sin(a) * 8.6, 5.4, -Math.cos(a) * 8.6], [0, 0.7, 0], 50); S.focus = [0, 0, 0]; S.hud.big = {text: '0-1', color: RED, t0: lt};
  return cap({s: 'POCHETTINOS ', c: SKY, t: 0}, {s: '1', t: 0.4}, {s: '  UNITED ', c: RED, t: 0.9}, {s: '0', t: 1.2});
};
SHOTS.b36 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(1.0, 1.4, ease(u));
  S.cam = C([Math.sin(a) * 8.8, 4.2, -Math.cos(a) * 8.8], [0, 1.0, 0], 48); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = lt; S.hud.stats = {rows: statsRows()};
  return [];
};
SHOTS.b37 = ({u, S, t, lt}) => {
  celebrate(S, t, true); const a = lerp(1.4, 1.7, ease(u)); const l = lt + (BEAT.b37.start - BEAT.b36.start);
  S.cam = C([Math.sin(a) * 7.6, 3.6, -Math.cos(a) * 7.6], [0, 1.1, 0], 46); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = l; S.hud.stats = {rows: statsRows()};
  return [];
};
SHOTS.b38 = ({u, S, t, lt}) => {
  celebrate(S, t, true); const a = lerp(1.7, 2.0, ease(u)); const l = lt + (BEAT.b38.start - BEAT.b36.start);
  S.cam = C([Math.sin(a) * 8.6, 4.0, -Math.cos(a) * 8.6], [0, 1.0, 0], 48); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = l; S.hud.stats = {rows: statsRows()};
  return [];
};
const capt = (S: FrameState, t: number, kind: 'cup' | 'plate', ry: number) => {
  celebrate(S, t); S.players = S.players.map((p) => (p.id === 21 ? {...p, pos: [0, 0, 0] as V3, ry: Math.PI, raise: 1, gest: 0, run: 0, mood: 4, jump: 0.1 * Math.abs(Math.sin(t * 8))} : p));
  S.props.cup = {pos: [0, 2.75, 0.1], kind, ry};
};
SHOTS.b39 = ({u, S, t, lt}) => {
  capt(S, t, 'cup', 0); S.cam = mixC(C([0, 2.4, -6.2], [0, 2.1, 0.2], 40), C([0, 2.5, -5.0], [0, 2.3, 0.2], 36), ease(u)); S.focus = [0, 0, 0];
  return cap({s: 'THEY LIFT ', t: 0}, {s: 'THE CUP', c: YEL, t: 0.4});
};
SHOTS.b40 = ({u, S, t, lt}) => {
  capt(S, t, lt > 0.3 ? 'plate' : 'cup', lt > 0.3 ? Math.PI : 0); S.cam = C([0, 2.5, -5.0], [0, 2.3, 0.2], 36); S.focus = [0, 0, 0];
  if (lt > 0.3) chip(S, 'RUNNERS-UP', 'PLATE', YEL);
  return cap({s: 'IT’S THE ', t: 0}, {s: 'RUNNERS-UP PLATE', c: YEL, t: 0.4});
};
SHOTS.b41 = ({u, S, t, lt}) => {
  celebrate(S, t); const a = lerp(2.0, 3.2, ease(u));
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
  const cheer = Math.max(pulse(GOAL_ON, GOAL_OFF - GOAL_ON + 0.2), pulse(BEAT.b8.start, 2.4) * 0.3);
  const groan = Math.max(pulse(GOAL_OFF, 3.0), pulse(GOAL_PC, 5), pulse(BEAT.b34.start, 14) * 0.8);
  S.crowd = {exc: Math.max(S.crowd.exc, 0.18 + 0.8 * cheer) * (1 - groan), slump: Math.max(S.crowd.slump, groan)};
  S.shakeN = t - IMPACTS[0].t0; S.shakeS = t - IMPACTS[1].t0;
  if (S.shakeN < 0 || S.shakeN > 0.6) S.shakeN = 0; if (S.shakeS < 0 || S.shakeS > 0.6) S.shakeS = 0;
  return S;
}
