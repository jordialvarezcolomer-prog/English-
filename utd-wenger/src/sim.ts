import {BEAT, beatAt, clamp, lerp, lerp3, sstep, V3} from './timeline';
import {PlayerS, SlothS, Cam, FrameState, Hud, CapPart, Impact} from './types';

export const RED = '#ff3b3b', YEL = '#ffd84a', BLUE = '#4aa8ff', GRN = '#8be04e';
const R = 0.26;
const ROSTER: {kit: 'red' | 'gk' | 'ref'; name: string; num: number}[] = [
  {kit: 'gk', name: 'LAMMENS', num: 1}, {kit: 'red', name: 'DALOT', num: 2}, {kit: 'red', name: 'DE LIGT', num: 4}, {kit: 'red', name: 'MAGUIRE', num: 5},
  {kit: 'red', name: 'SHAW', num: 23}, {kit: 'red', name: 'MBEUMO', num: 19}, {kit: 'red', name: 'MAINOO', num: 37}, {kit: 'red', name: 'FERNANDES', num: 8},
  {kit: 'red', name: 'CUNHA', num: 10}, {kit: 'red', name: 'ZIRKZEE', num: 11}, {kit: 'red', name: 'ŠEŠKO', num: 30}, {kit: 'ref', name: '', num: 0},
];
const mkP = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({
  id, ...ROSTER[id], prop: '', pos, ry, run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0, jump: 0, bike: -1, lie: 0, gest: 0, head: 0, mood: 0, lookYaw: 0, vis: true, scale: 1, ...o,
});
const mkW = (id: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({
  id, kit: 'wg', name: 'WENGER', num: id + 1, prop: '', pos, ry, run: 0, phase: 0, kick: -1, lean: 0, kneel: 0, arms: 0, raise: 0, jump: 0, bike: -1, lie: 0, gest: 2, head: 0, mood: 0, lookYaw: 0, vis: true, scale: 1, ...o,
});
const formation = (z0: number): V3[] => [
  [0, 0, z0 - 12], [-12, 0, z0], [-4, 0, z0], [4, 0, z0], [12, 0, z0], [-13, 0, z0 + 9], [-5, 0, z0 + 9], [5, 0, z0 + 9], [13, 0, z0 + 9], [-5, 0, z0 + 18], [5, 0, z0 + 18], [9, 0, z0 + 4],
];
const uni = (z0: number, ry = 0, o: Partial<PlayerS> = {}) => formation(z0).map((p, i) => mkP(i, p, ry, o));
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
const noSloth = (): SlothS => ({vis: false, mode: 'sit', pos: [0, 0, 0], ry: 0, eyesL: 1, eyesR: 1, head: 0, tilt: 0, chew: 0, yawn: 0, sway: 0, hug: false, smile: 0, wave: 0, scale: 1, medal: false});

// ------------------------------------------------------------------ key times
export const GOAL1 = BEAT.b23.start + 0.95;   // runner Wenger dribbles it into United's net (0-1)
export const GOAL2 = BEAT.b29.start + 0.55;   // wheelchair Wenger (0-2)
export const GOAL3 = BEAT.b32.start + 1.3;    // Cunha (1-2)
export const IMPACTS: Impact[] = [
  {goal: 'S', u: 0.6, v: 0.4, t0: GOAL1, amp: 1.0}, {goal: 'S', u: 0.5, v: 0.4, t0: GOAL2, amp: 1.0}, {goal: 'N', u: 0.4, v: 0.5, t0: GOAL3, amp: 1.0},
];
const matchInfo = (bid: string, t: number): {score: [number, number]; minute: string} => {
  const i = BEAT[bid].idx; const mi = (id: string) => BEAT[id].idx;
  let minute = "0'";
  if (i >= mi('b10')) minute = "1'"; if (i >= mi('b16')) minute = "5'"; if (i >= mi('b18')) minute = "14'"; if (i >= mi('b21')) minute = "25'";
  if (i >= mi('b26')) minute = 'HT'; if (i >= mi('b27')) minute = "61'"; if (i >= mi('b31')) minute = "78'"; if (i >= mi('b34')) minute = "90'"; if (i >= mi('b37')) minute = 'FT';
  let a = 0, b = 0;
  if (t >= GOAL1) b = 1; if (t >= GOAL2) b = 2; if (t >= GOAL3) a = 1;
  return {score: [a, b], minute};
};

// ------------------------------------------------------------------ the Wengers (everyone faces United, -z)
const WGP: V3[] = [[0, 0, 50], [-6, 0, 44], [-2, 0, 44], [2, 0, 44], [6, 0, 44], [-6.5, 0, 38], [-2.2, 0, 38], [2.2, 0, 38], [6.5, 0, 38], [-2.2, 0, 32], [2.2, 0, 32]];
export const pogoJ = (t: number) => 0.55 * Math.abs(Math.sin(t * 5.5));
const runnerIdle = (t: number): {pos: V3; ry: number} => {
  const a = t * 1.3, r = 1.5;
  return {pos: [WGP[3][0] + Math.sin(a) * r * 1.2, 0, WGP[3][2] + Math.cos(a) * r], ry: Math.atan2(Math.cos(a) * 1.2, -Math.sin(a))};
};
const wengers = (t: number, over: Partial<Record<number, Partial<PlayerS>>> = {}): PlayerS[] => {
  const ru = runnerIdle(t);
  const out = WGP.map((p, i) => {
    let o: Partial<PlayerS> = {};
    if (i === 1) o = {prop: 'chair', gest: 0, phase: 0};
    if (i === 2) o = {prop: 'pogo', gest: 0, jump: pogoJ(t)};
    if (i === 3) o = {run: 1, phase: t * 13, gest: 0, mood: 1};
    if (i === 4) o = {prop: 'sleep', gest: 0};
    const pos = i === 3 ? ru.pos : p; const ry = i === 3 ? ru.ry : Math.PI;
    return mkW(i, pos, ry, {...o, ...(over[i] ?? {})});
  });
  return out;
};
const teamPhoto = (z0: number): PlayerS[] => {
  const back = [1, 2, 0, 3, 4, 9], front = [5, 6, 7, 8, 10];
  const out: PlayerS[] = [];
  back.forEach((id, i) => out.push(mkP(id, [(i - 2.5) * 1.7, 0, z0], 0, {mood: 1})));
  front.forEach((id, i) => out.push(mkP(id, [(i - 2) * 1.7, 0, z0 + 1.9], 0, {mood: 1})));
  return out.sort((a, b) => a.id - b.id).concat([mkP(11, [30, 0, z0], 0, {vis: false})]);
};
const SP = (S: FrameState, ...ps: PlayerS[]) => { ps.forEach((p) => { S.players[p.id] = p; }); };

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]; glitch?: boolean};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const cap = (...parts: CapPart[]): Cap[] => [{t0: 0, t1: 99, parts}];
const crowd = (S: FrameState, exc: number, slump = 0) => { S.crowd = {exc, slump}; };

// ---- HOOK: Wengers from above (shot 1), United visible right away (shot 2), then close-ups of the Wengers
SHOTS.b1 = ({u, S, t}) => {
  S.players = wengers(t); S.hud.showScore = false; crowd(S, 0.5);
  S.cam = mixC(C([0, 25, 16], [0, 0, 39], 46), C([0, 20, 20], [0, 0, 40], 42), ease(u)); S.focus = [0, 0, 38];
  return cap({s: 'MANCHESTER'});
};
SHOTS.b2 = ({u, S, t}) => {
  S.players = teamPhoto(-9); S.hud.showScore = false; crowd(S, 0.6);
  S.cam = mixC(C([0, 2.7, 6], [0, 1.2, -9], 60), C([0, 2.3, 3.5], [0, 1.25, -9], 56), ease(u)); S.focus = [0, 0, -8];
  return cap({s: 'UNITED ', c: RED}, {s: 'AGAINST'});
};
SHOTS.b3 = ({u, S, t}) => {
  S.players = wengers(t); S.hud.showScore = false; crowd(S, 0.5);
  S.cam = mixC(C([-9, 1.7, 29], [-4, 1.5, 40], 52), C([9, 1.7, 29], [4, 1.5, 40], 52), ease(u)); S.focus = [0, 0, 38];
  return cap({s: 'ELEVEN ', c: YEL}, {s: 'WENGERS', box: true});
};
SHOTS.b4 = ({u, S, t}) => {
  S.players = wengers(t); crowd(S, 0.5);
  S.cam = mixC(C([-1.4, 1.45, 34.2], [-2.2, 1.25, 38], 34), C([-2.0, 1.4, 35.2], [-2.2, 1.25, 38], 28), ease(u)); S.focus = [-2.2, 0, 38];
  return cap({s: 'SAME '}, {s: 'PUFFER COAT', c: YEL});
};
SHOTS.b5 = ({u, S, t}) => {
  S.players = wengers(t); crowd(S, 0.5);
  S.cam = mixC(C([2.9, 1.8, 35.4], [2.2, 1.75, 38], 24), C([2.5, 1.78, 36.2], [2.2, 1.76, 38], 17), ease(u)); S.focus = [2.2, 0, 38];
  return cap({s: 'SAME '}, {s: 'STARE', c: RED});
};
SHOTS.b6 = ({u, S, t}) => {
  S.players = wengers(t); crowd(S, 0.5);
  S.cam = mixC(C([0, 7.5, 15.5], [0, 1.0, 40], 58), C([0, 6.0, 18.5], [0, 1.0, 40], 54), ease(u)); S.focus = [0, 0, 40];
  return cap({s: 'NOT FIT ', c: YEL}, {s: 'TO PLAY'});
};
SHOTS.b7 = ({u, S, t, lt}) => {
  S.players = uni(-14, 0, {mood: 1}); S.players[7].mood = 4; S.players[11].vis = false; crowd(S, 0.7);
  S.cam = mixC(C([4.0, 1.9, -1.4], [5, 1.7, -5], 28), C([4.6, 1.85, -2.6], [5, 1.7, -5], 22), ease(u)); S.focus = [5, 0, -5];
  return cap({s: '11 ', c: RED}, {s: 'UNITED PLAYERS'});
};
SHOTS.b8 = ({u, S, t, lt}) => {
  S.players = wengers(t, {}); crowd(S, 0.95);
  S.cam = mixC(C([0, 2.4, 26], [0, 8, 62], 62), C([0, 3.4, 29], [0, 9, 62], 58), ease(u)); S.focus = [0, 0, 40];
  return [{t0: 0, t1: 1.3, parts: [{s: '70,000 ', c: YEL}, {s: 'FANS'}]}, {t0: 1.3, t1: 99, parts: [{s: '90 ', c: YEL}, {s: 'MINUTES'}]}];
};
SHOTS.b9 = ({u, S, t}) => {
  S.players = wengers(t); S.players[7] = mkW(7, WGP[7], Math.PI, {gest: 2, mood: 3}); crowd(S, 0.5);
  S.cam = mixC(C([2.25, 1.78, 36.4], [2.2, 1.76, 38], 17), C([2.2, 1.77, 36.9], [2.2, 1.76, 38], 11), ease(u)); S.focus = [2.2, 0, 38];
  return cap({s: 'WHAT COULD '}, {s: 'GO WRONG?', c: YEL, nl: true});
};

// ---- scene 2
const withW = (S: FrameState, ws: PlayerS[]) => { S.players = S.players.concat(ws.map((w) => ({...w, id: w.id + 12}))); };
SHOTS.b10 = ({u, S, t}) => {
  S.players = wengers(t); crowd(S, 0.5);
  S.cam = mixC(C([0, 17, 20], [0, 0, 41], 48), C([0, 12, 24], [0, 0, 41], 44), ease(u)); S.focus = [0, 0, 40];
  return cap({s: "1'  ", c: YEL}, {s: 'MEET THE DEFENCE'});
};
SHOTS.b11 = ({u, S, t}) => {
  S.players = wengers(t); crowd(S, 0.5); S.hud.chip = {text: 'WENGER 1', sub: 'WHEELCHAIR', color: BLUE};
  S.cam = mixC(C([-3.5, 1.6, 40.2], [-6, 0.95, 44], 36), C([-4.2, 1.5, 41], [-6, 0.95, 44], 30), ease(u)); S.focus = [-6, 0, 44];
  return cap({s: 'WENGER 1', c: BLUE});
};
SHOTS.b12 = ({u, S, t, lt}) => {
  const z = lerp(44, 38.8, ease(u)); S.players = wengers(t, {1: {pos: [-6, 0, z], phase: (z - 44) / 0.3}}); crowd(S, 0.5);
  S.cam = C([-1.4, 1.3, z + 3.4], [-6, 0.8, z], 38); S.focus = [-6, 0, z];
  return cap({s: 'ROLLING GENTLY '}, {s: 'DOWNHILL', c: BLUE});
};
SHOTS.b13 = ({u, S, t, lt}) => {
  S.players = wengers(t); crowd(S, 0.5); S.hud.chip = {text: 'WENGER 2', sub: 'POGO STICK', color: RED};
  S.cam = mixC(C([1.0, 1.2, 39.8], [-2, 1.0, 44], 38), C([0.4, 1.3, 40.6], [-2, 1.1, 44], 32), ease(u)); S.focus = [-2, 0, 44];
  return cap({s: 'WENGER 2', c: RED});
};
SHOTS.b14 = ({u, S, t, lt}) => {
  const ru = runnerIdle(t); S.players = wengers(t); crowd(S, 0.5);
  S.cam = C([9.2, 2.1, 39.5], [lerp(3, ru.pos[0], 0.7), 1.0, lerp(44, ru.pos[2], 0.7)], 40); S.focus = [2, 0, 44];
  return [{t0: 0, t1: 1.3, parts: [{s: 'NEVER STOPS ', c: YEL}, {s: 'RUNNING'}]}, {t0: 1.3, t1: 99, parts: [{s: 'WRONG ', c: RED}, {s: 'DIRECTION'}]}];
};
SHOTS.b15 = ({u, S, t, lt}) => {
  S.players = wengers(t); crowd(S, 0.5); if (lt > 0.9) S.hud.chip = {text: 'ZZZ', color: BLUE};
  S.cam = mixC(C([3.3, 1.7, 40.4], [6, 1.5, 44], 32), C([4.0, 1.65, 41.4], [6, 1.5, 44], 25), ease(u)); S.focus = [6, 0, 44];
  return cap({s: 'WENGER 4 • '}, {s: 'ASLEEP', c: BLUE});
};
SHOTS.b16 = ({u, S, t, lt, dur}) => {
  S.players = uni(8, 0); S.players[11].vis = false;
  const k = (lt - 0.35) / 0.6;
  S.players[5] = mkP(5, [lerp(-5.5, -2.6, sstep(0, 0.9, lt)), 0, lerp(21, 30.4, sstep(0, 0.9, lt))], 0, {run: lt < 0.9 ? 1 : 0.3, phase: lt * 13, kick: k >= 0 && k <= 1 ? k : -1, lean: 0.1});
  withW(S, wengers(t));
  const segs: Seg[] = [{t0: 0, t1: 0.7, a: [-2.6, R, 31.5], b: [-2.6, R, 31.5], h: 0}, {t0: 0.7, t1: dur, a: [-2.6, R, 31.6], b: [-2, 1.1, 43.3], h: 0.4}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.7);
  S.cam = mixC(C([-6.0, 1.9, 23], [-2.3, 1.3, 38], 46), C([-5.2, 1.8, 27], [-2.1, 1.2, 40], 42), ease(u)); S.focus = [-3, 0, 34];
  return cap({s: "5'  ", c: YEL}, {s: 'MBEUMO SHOOTS'});
};
SHOTS.b17 = ({u, S, t, lt, dur}) => {
  S.players = uni(8, 0); S.players[11].vis = false; S.players[5] = mkP(5, [-2.6, 0, 30.8], 0, {mood: 2});
  withW(S, wengers(t).map((w) => ({...w, jump: w.prop === 'pogo' ? 0.9 * Math.sin(Math.PI * clamp(lt / 0.9)) : w.jump})));
  const segs: Seg[] = [{t0: 0, t1: 0.35, a: [-2, 1.1, 43.3], b: [-2, 1.5, 44.0], h: 0}, {t0: 0.35, t1: 1.1, a: [-2, 1.5, 44.0], b: [-8, R, 48.5], h: 3.4}, {t0: 1.1, t1: 99, a: [-8, R, 48.5], b: [-10.5, R, 50], h: 0.3}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.6);
  S.cam = mixC(C([-5.8, 2.2, 38.2], [-2, 1.6, 44.5], 40), C([-5.2, 2.4, 39], [-3, 2.0, 45], 36), ease(u)); S.focus = [-2, 0, 44];
  return cap({s: 'BOUNCES IT ', c: YEL}, {s: 'AWAY'});
};
SHOTS.b18 = ({u, S, t, lt, dur}) => {
  const x = lerp(1, -4.3, ease(u)) + 2.0 * Math.sin(u * 9) * (1 - u), z = lerp(8, 35.5, u);
  S.players = uni(0, 0); S.players[11].vis = false;
  S.players[7] = mkP(7, [x, 0, z], -0.3 * Math.cos(u * 9), {run: 1, phase: lt * 14, lean: 0.15, mood: 1});
  S.ball = {pos: [x + 0.2, R, z + 1.1 + 0.25 * Math.sin(lt * 14)], rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  withW(S, wengers(t)); crowd(S, 0.7);
  S.cam = C([x + 2.4, 2.0, z - 5.6], [x - 0.6, 1.3, z + 5], 44); S.focus = [x, 0, z];
  return cap({s: "14'  ", c: YEL}, {s: 'FERNANDES DRIBBLES'});
};
SHOTS.b19 = ({u, S, t, lt, dur}) => {
  const hit = 1.0; const k = clamp(lt / hit); const cz = lerp(42, 37.0, k), cx = lerp(-5.8, -4.6, k);
  const falling = clamp((lt - hit) / 0.5);
  S.players = uni(0, 0); S.players[11].vis = false;
  S.players[7] = mkP(7, [-4.3, 0, 35.5 - 0.9 * falling], 0, {lie: falling, mood: lt > hit ? 3 : 4, lean: 0.1});
  withW(S, wengers(t, {1: {pos: [cx, 0, cz], phase: (cz - 42) / 0.3, gest: 0}}));
  S.ball = {pos: lt < hit ? [-4.3, R, 36.7] : lerp3([-4.3, R, 36.7], [-1.5, R, 31], clamp((lt - hit) / 0.6)), rot: [0, 0, 0], vis: true};
  crowd(S, 0.6, 0.2);
  S.cam = mixC(C([0.6, 1.7, 37.2], [-4.6, 0.9, 36.6], 42), C([-0.4, 1.5, 37], [-4.7, 0.9, 36.4], 36), ease(u)); S.focus = [-4.5, 0, 36];
  return cap({s: 'ROLLS STRAIGHT ', c: RED}, {s: 'INTO HIM', nl: true});
};
SHOTS.b20 = ({u, S, t, lt}) => {
  S.players = uni(0, 0); S.players[11].vis = false;
  S.players[7] = mkP(7, [-4.3, 0, 34.6], 0, {lie: 1, mood: 3});
  withW(S, wengers(t, {1: {pos: [-4.6, 0, 37.0], phase: 0, gest: 0}, 0: {raise: 0.9, gest: 0}}));
  crowd(S, 0.3, 0.4); S.hud.chip = {text: 'FOUL', sub: 'FREE KICK: WENGERS', color: RED};
  S.cam = mixC(C([2.5, 3.4, 29.5], [-4.5, 0.8, 36], 46), C([1.2, 2.8, 31], [-4.5, 0.8, 36], 42), ease(u)); S.focus = [-4, 0, 36];
  return cap({s: 'FREE KICK ', c: YEL}, {s: 'WENGERS', box: true});
};

// ---- scene 3: United's goal is at -z
const runnerZ = (lt: number) => Math.max(-54.2, -23 - 5 * lt);
const defence = (): PlayerS[] => { const f = uni(-20, 0); f[0] = mkP(0, [0, 0, -51.2], 0, {mood: 2}); f[3] = mkP(3, [0.4, 0, -41.4], 0, {mood: 4}); f[11].vis = false; return f; };
SHOTS.b21 = ({u, S, t, lt}) => {
  S.players = defence(); const kk = (lt - 1.6) / 0.6;
  S.players[3] = mkP(3, [0.4, 0, -41.4], 0, {kick: kk >= 0 && kk <= 1 ? kk : -1, lean: 0.05, mood: 4});
  S.players.push(mkW(3, [0.5, 0, runnerZ(lt)], 0, {run: 1, phase: lt * 13, gest: 0, mood: 1}));
  const segs: Seg[] = [{t0: 0, t1: 1.9, a: [0.4, R, -40.2], b: [0.4, R, -40.2], h: 0}, {t0: 1.9, t1: 2.88, a: [0.4, R, -40.2], b: [0.5, 1.6, -37.4], h: 1.8}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.5);
  S.cam = mixC(C([-4.4, 1.9, -47], [0.5, 1.3, -37], 42), C([-3.6, 1.8, -45.5], [0.5, 1.3, -36], 38), ease(u)); S.focus = [0, 0, -40];
  return cap({s: "25'  ", c: YEL}, {s: 'MAGUIRE TRIES TO CLEAR'});
};
const b3ball = (llt: number): V3 => { // llt = scene-3 time since b21 start
  if (llt < 1.9) return [0.4, R, -40.2];
  if (llt < 2.88) return ballOn([{t0: 1.9, t1: 2.88, a: [0.4, R, -40.2], b: [0.5, 1.6, -37.4], h: 1.8}], llt);
  const rz = runnerZ(llt); return [0.5, R + 0.12 * Math.abs(Math.sin(llt * 14)), rz - 1.05];
};
SHOTS.b22 = ({u, S, t, lt}) => {
  const llt = lt + (BEAT.b22.start - BEAT.b21.start); S.players = defence(); const rz = runnerZ(llt);
  S.players[3] = mkP(3, [0.4, 0, -41.4], 0, {mood: 2, lean: -0.1, head: -0.3});
  S.players.push(mkW(3, [0.5, 0, rz], 0, {run: 1, phase: llt * 13, gest: 0, mood: 1, lookYaw: 0}));
  S.ball = {pos: b3ball(llt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.5);
  S.cam = C([-4.2, 1.9, rz + 6.5], [0.5, 1.2, rz - 1], 44); S.focus = [0, 0, rz];
  return cap({s: 'HITS THE ', c: RED}, {s: 'RUNNING WENGER'});
};
SHOTS.b23 = ({u, S, t, lt}) => {
  const llt = lt + (BEAT.b23.start - BEAT.b21.start); S.players = defence(); const rz = runnerZ(llt);
  S.players[0] = mkP(0, [0, 0, -51.2], 0, {mood: 3, arms: sstep(0.7, 1.1, lt)});
  S.players.push(mkW(3, [0.5, 0, rz], 0, {run: rz > -54.1 ? 1 : 0, phase: llt * 13, gest: 0, mood: 1}));
  S.ball = {pos: b3ball(llt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.5, 0.2);
  S.cam = mixC(C([3.2, 2.3, -41.5], [0.5, 0.9, -49], 44), C([2.4, 1.9, -46.5], [0.5, 0.7, -52.8], 38), ease(u)); S.focus = [0, 0, -48];
  return cap({s: 'INTO UNITED’S ', c: RED}, {s: 'OWN NET'});
};
SHOTS.b24 = ({u, S, t, lt}) => {
  S.players = defence(); S.players[0] = mkP(0, [0, 0, -51.4], 0, {mood: 3, arms: 1, kneel: 0.8, head: 0.3});
  S.players.push(mkW(3, [0.5, 0, -54.0], 0, {gest: 2, mood: 0, lookYaw: 0.2}));
  S.ball = {pos: [0.4, R, -53.4], rot: [0, 0, 0], vis: true}; crowd(S, 0.2, 1);
  S.cam = C([0.3, 1.9, -47.6], [0, 1.6, -51.5], 32); S.focus = [0, 0, -50]; S.hud.big = {text: '0-1', color: RED, t0: 0};
  return cap({s: 'NIL-ONE', c: RED});
};
SHOTS.b25 = ({u, S, t, lt}) => {
  S.players = defence(); S.players[0] = mkP(0, [-2.2, 0, -51.4], 0, {mood: 3, arms: 1, kneel: 0.8, head: 0.3});
  S.players.push(mkW(3, [0.5, 0, -54.0], Math.PI, {gest: 2, mood: 0, lookYaw: 0.5 * Math.sin(lt * 2)}));
  S.ball = {pos: [0.8, R, -53.0], rot: [0, 0, 0], vis: true}; crowd(S, 0.2, 1); S.hud.chip = {text: '“I DIDN’T SEE IT”', color: YEL};
  S.cam = mixC(C([1.6, 1.9, -50.2], [0.5, 1.6, -54], 30), C([1.2, 1.8, -50.6], [0.5, 1.6, -54], 24), ease(u)); S.focus = [0.5, 0, -53];
  return cap({s: 'THEY DIDN’T ', c: YEL}, {s: 'SEE IT'});
};
SHOTS.b26 = ({u, S, t, lt}) => {
  S.players = uni(-8, Math.PI / 2, {mood: 3, run: 0.5, head: 0.2}).map((p, i) => ({...p, phase: lt * 6 + i, pos: [lerp(p.pos[0] - 14, p.pos[0] + 10, u), 0, p.pos[2] + (i % 2) * 2] as V3}));
  S.players[11].vis = false;
  S.players.push(mkW(0, [4, 0, 5], Math.PI * 0.7, {gest: 2}), mkW(1, [-3, 0, -4], Math.PI * 0.8, {prop: 'chair', gest: 0}));
  crowd(S, 0.3, 0.5); S.hud.whistle = lt < 0.5; S.hud.chip = {text: 'SHOTS  20 — 0', color: YEL};
  S.cam = mixC(C([-19, 6.5, -14], [0, 1.2, -2], 52), C([-16, 5.5, -10], [2, 1.2, 0], 48), ease(u)); S.focus = [0, 0, -4];
  return cap({s: 'HALF-TIME', c: YEL});
};

// ---- scene 4
const CH_FROM: V3 = [-6, 0, -30], CH_TO: V3 = [-0.4, 0, -42.6];
const chairAt = (lt4: number): {pos: V3; ph: number} => { const u = clamp(lt4 / 3.76); const e = ease(u); const p = lerp3(CH_FROM, CH_TO, e); return {pos: p, ph: (p[2] - CH_FROM[2]) / 0.3}; };
SHOTS.b27 = ({u, S, t, lt}) => {
  S.players = defence(); S.players[3] = mkP(3, [4.5, 0, -41.4], 0); const ch = chairAt(lt);
  S.players[0] = mkP(0, [0, 0, -50.6], 0, {lean: 0.35 * sstep(0.7, 1.2, lt), mood: 1});
  S.players.push(mkW(1, ch.pos, face(ch.pos, [0, 0, -43.6]), {prop: 'chair', gest: 0, phase: ch.ph}));
  S.ball = {pos: lt < 1.0 ? [0.32, 0.95, -49.7] : lerp3([0.32, 0.4, -49.7], [0, R, -43.6], clamp((lt - 1.0) / 1.2)), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos);
  crowd(S, 0.4, 0.4);
  S.cam = mixC(C([5.0, 1.4, -48.4], [0, 0.9, -45], 42), C([3.4, 1.3, -47.4], [0, 0.8, -45], 38), ease(u)); S.focus = [0, 0, -46];
  return cap({s: "61'  ", c: YEL}, {s: 'LAMMENS ROLLS IT OUT'});
};
SHOTS.b28 = ({u, S, t, lt}) => {
  const l4 = lt + (BEAT.b28.start - BEAT.b27.start); S.players = defence(); S.players[3] = mkP(3, [4.5, 0, -41.4], 0); S.players[0] = mkP(0, [0, 0, -50.6], 0, {mood: 1});
  const ch = chairAt(l4);
  S.players.push(mkW(1, ch.pos, face(ch.pos, [0, 0, -43.6]), {prop: 'chair', gest: 0, phase: ch.ph}));
  S.ball = {pos: [0, R, -43.6], rot: [0, 0, 0], vis: true}; crowd(S, 0.4, 0.3); S.hud.chip = {text: 'ARRIVING…', sub: 'EVENTUALLY', color: BLUE};
  S.cam = C([-7.2, 1.5, ch.pos[2] + 4.6], [ch.pos[0], 0.8, ch.pos[2] - 1.5], 42); S.focus = [ch.pos[0], 0, ch.pos[2]];
  return cap({s: 'ARRIVES ', c: BLUE}, {s: 'EVENTUALLY'});
};
SHOTS.b29 = ({u, S, t, lt, dur}) => {
  S.players = defence(); S.players[3] = mkP(3, [4.5, 0, -41.4], 0);
  const dive = clamp((lt - 0.3) / 0.5);
  S.players[0] = mkP(0, [lerp(0, 2.2, dive), 0, -50.6], 0, {mood: 3, arms: dive, jump: 0.5 * Math.sin(Math.PI * dive), lean: 0.8 * dive});
  S.players.push(mkW(1, CH_TO, face(CH_TO, [0.5, 0, -53]), {prop: 'chair', gest: 0, phase: 0, kick: -1}));
  const segs: Seg[] = [{t0: 0, t1: 0.1, a: [0, R, -43.6], b: [0, R, -43.6], h: 0}, {t0: 0.1, t1: 0.6, a: [0, R, -43.6], b: [-0.5, 0.5, -52.8], h: 0.2}, {t0: 0.6, t1: 1.0, a: [-0.5, 0.5, -52.8], b: [-0.3, R, -54.0], h: 0}, {t0: 1.0, t1: 99, a: [-0.3, R, -54.0], b: [-0.2, R, -53.4], h: 0}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.4, 0.7);
  S.cam = mixC(C([1.2, 2.3, -33.5], [0.3, 0.7, -50], 44), C([0.9, 1.9, -38], [0.4, 0.5, -51], 40), ease(u)); S.focus = [0, 0, -44];
  return cap({s: 'HE ', c: YEL}, {s: 'SCORES', c: RED});
};
SHOTS.b30 = ({u, S, t, lt}) => {
  S.players = defence(); S.players[0] = mkP(0, [0, 0, -51.4], 0, {mood: 3, arms: 1, kneel: 1, head: 0.3});
  S.players.push(mkW(1, CH_TO, Math.PI * 0.5, {prop: 'chair', gest: 0}));
  S.ball = {pos: [-0.2, R, -53.4], rot: [0, 0, 0], vis: true}; crowd(S, 0.2, 1);
  S.cam = C([0.3, 1.5, -48.4], [0, 1.2, -51.4], 30); S.focus = [0, 0, -50]; S.hud.big = {text: '0-2', color: RED, t0: 0};
  return cap({s: 'NIL-TWO', c: RED});
};
SHOTS.b31 = ({u, S, t, lt}) => {
  const z = lerp(8, 24, u); S.players = uni(-4, 0); S.players[11].vis = false;
  S.players[8] = mkP(8, [lerp(2, 1.5, u), 0, z], 0, {run: 1, phase: lt * 14, lean: 0.15, mood: 4});
  S.ball = {pos: [1.8, R, z + 1.1], rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.6, 0.1);
  S.cam = C([3.8, 1.8, z - 5], [1.2, 1.2, z + 5], 46); S.focus = [1.5, 0, z];
  return cap({s: "78'", c: YEL});
};
SHOTS.b32 = ({u, S, t, lt, dur}) => {
  const k = (lt - 0.45) / 0.6; const cel = clamp((lt - 1.5) / 0.4); const dz = lerp(28, 38.6, sstep(0, 0.6, lt));
  S.players = uni(14, 0); S.players[11].vis = false;
  S.players[8] = mkP(8, [1.5, 0, dz], 0, {run: lt < 0.6 ? 1 : 0, phase: lt * 13, kick: k >= 0 && k <= 1 ? k : -1, raise: cel, mood: cel > 0 ? 4 : 0});
  S.players.push(mkW(0, [0, 0, 50.4], Math.PI, {gest: 2, mood: 1, lookYaw: 0.4 * Math.sin(lt * 3)}));
  const segs: Seg[] = [{t0: 0, t1: 0.65, a: [1.7, R, dz + 1], b: [1.5, R, 39.6], h: 0}, {t0: 0.65, t1: 1.3, a: [1.5, R, 39.6], b: [0.4, 0.45, 52.9], h: 0.5}, {t0: 1.3, t1: 99, a: [0.4, 0.45, 52.9], b: [0.5, R, 54.0], h: 0.1}];
  S.ball = {pos: ballOn(segs, lt), rot: [0, 0, 0], vis: true}; S.ball.rot = spin(S.ball.pos); crowd(S, 0.5);
  S.cam = mixC(C([3.4, 1.9, 31.5], [1.2, 1.3, 48], 46), C([2.6, 1.8, 41.0], [0.4, 1.0, 52], 40), ease(clamp(lt / 1.6))); S.focus = [0, 0, 44];
  return [{t0: 0, t1: 1.2, parts: [{s: 'FINALLY'}]}, {t0: 1.2, t1: 99, parts: [{s: 'UNITED ', c: GRN}, {s: 'SCORE', c: GRN}]}];
};
SHOTS.b33 = ({u, S, t, lt}) => {
  S.players = wengers(t); crowd(S, 0.3); S.hud.chip = {text: 'ZZZ', color: BLUE};
  S.cam = mixC(C([3.3, 1.7, 40.4], [6, 1.5, 44], 30), C([4.0, 1.65, 41.6], [6, 1.5, 44], 22), ease(u)); S.focus = [10, 0, 41];
  return cap({s: 'THE SLEEPING WENGER ', c: BLUE}, {s: 'DOES NOT WAKE UP', nl: true});
};
SHOTS.b34 = ({u, S, t, lt}) => {
  S.players = uni(0, 0).map((p, i) => mkP(i, [p.pos[0] * 0.8, 0, lerp(-24 - (i % 4) * 2 - Math.floor(i / 5) * 2.4, 14 - (i % 4) * 1.4 - Math.floor(i / 5) * 2.2, ease(u))], 0, {run: 1, phase: lt * 14 + i * 1.3, mood: 4, lean: 0.1}));
  S.players[11].vis = false; S.players = S.players.concat(wengers(t).map((w) => ({...w, id: w.id + 12}))); crowd(S, 0.9);
  S.cam = mixC(C([0, 1.5, -1.0], [0, 1.4, 20], 66), C([0, 1.3, 11], [0, 1.4, 40], 62), ease(u)); S.focus = [0, 0, 20];
  return cap({s: "90'  ", c: YEL}, {s: 'EVERYONE GOES FORWARD'});
};
SHOTS.b35 = ({u, S, t, lt, dur}) => {
  const j = 0.9 + 46 * Math.pow(u, 2.6); S.players = wengers(t, {2: {jump: j, pos: [-2, 0, 44]}}); crowd(S, 0.7);
  S.cam = C([0.4, 1.5, 36.5], [-2, 1.2 + j * 0.55, 44], 50); S.focus = [-2, 0, 44];
  return cap({s: 'POGO WENGER ', c: RED}, {s: 'LEAVES THE STADIUM', nl: true});
};
SHOTS.b36 = ({u, S, t, lt}) => {
  S.players = uni(-4, 0, {mood: 2}).slice(0, 12).map((p) => ({...p, pos: [p.pos[0], 0, p.pos[2] + 14] as V3})); S.players[11].vis = false; crowd(S, 0.05, 0);
  S.players = S.players.concat(wengers(t, {2: {jump: 0}}).map((w) => ({...w, id: w.id + 12})));
  S.cam = mixC(C([0, 1.4, 9], [0, 3.2, 60], 64), C([0, 1.3, 12.5], [0, 3.0, 60], 56), ease(u)); S.focus = [0, 0, 30];
  return cap({s: 'THE WHOLE STADIUM ', c: YEL}, {s: 'WAITS', nl: true});
};

// ---- scene 5: full time
const celebrate = (t: number, lt: number, S: FrameState) => {
  const ang = (i: number) => (i / 11) * Math.PI * 2 + 0.3;
  S.players = uni(0, 0).slice(0, 11).map((p, i) => { const a = ang(i), rad = 4.4 + (i % 3) * 0.9; const pos: V3 = [Math.sin(a) * rad, 0, Math.cos(a) * rad]; return mkP(i, pos, a + Math.PI * (i % 2), {lie: i % 2 ? 1 : -1, mood: 3}); });
  const ws = wengers(t, {}).map((w, i) => { const a = (i / 11) * Math.PI * 2, rad = 1.4; const pos: V3 = [Math.sin(a) * rad, 0, Math.cos(a) * rad]; return {...w, id: w.id + 12, pos, ry: Math.PI + a * 0.5, raise: 0.9, gest: 0, run: 0, jump: w.prop === 'pogo' ? pogoJ(t) : 0.14 * Math.abs(Math.sin(t * 6 + i)), mood: 4, prop: w.prop === 'sleep' ? '' : w.prop} as PlayerS; });
  S.players = S.players.concat(ws); crowd(S, 0.1, 1);
};
SHOTS.b37 = ({u, S, t, lt}) => {
  celebrate(t, lt, S); S.hud.whistle = lt < 0.5; const a = lerp(-0.2, 0.5, ease(u));
  S.cam = C([Math.sin(a) * 9.5, 8.2, -Math.cos(a) * 9.5], [0, 0.3, 0], 50); S.focus = [0, 0, 0];
  return cap({s: 'FULL TIME', c: YEL});
};
SHOTS.b37b = ({u, S, t, lt}) => {
  celebrate(t, lt, S); const a = lerp(0.5, 1.0, ease(u));
  S.cam = C([Math.sin(a) * 7.5, 5.6, -Math.cos(a) * 7.5], [0, 0.6, 0], 50); S.focus = [0, 0, 0]; S.hud.big = {text: '1-2', color: YEL, t0: lt};
  return cap({s: 'THE WENGERS ', c: RED}, {s: 'WIN 2-1'});
};
SHOTS.b38 = ({u, S, t, lt}) => {
  celebrate(t, lt, S); const a = lerp(1.0, 1.7, ease(u));
  S.cam = C([Math.sin(a) * 7.8, 4.0, -Math.cos(a) * 7.8], [0, 1.0, 0], 46); S.focus = [0, 0, 0]; S.hud.card = 'stats'; S.hud.cardU = lt;
  return [];
};
SHOTS.b39 = ({u, S, t, lt}) => {
  celebrate(t, lt, S); S.players[12] = mkW(0, [0, 0, 0.4], Math.PI, {raise: 1, mood: 4, gest: 0, jump: 0.1 * Math.abs(Math.sin(t * 8))});
  S.cam = mixC(C([0, 1.75, -4.6], [0, 1.75, 0.4], 34), C([0.2, 1.75, -3.2], [0, 1.75, 0.4], 26), ease(u)); S.focus = [0, 0, 0]; S.hud.card = 'motm'; S.hud.cardU = lt;
  return [];
};
SHOTS.b40 = ({u, S, t, lt}) => {
  celebrate(t, lt, S); S.players[12] = mkW(0, [0, 0, 0.4], Math.PI, {gest: 0, armLShrug: 1, mood: 0, lookYaw: 0.6 * Math.sin(lt * 4), raise: 0} as any);
  S.hud.chip = {text: '“I DIDN’T SEE IT”', color: YEL};
  S.cam = mixC(C([-0.5, 1.85, -3.6], [0, 1.75, 0.4], 28), C([-0.3, 1.8, -2.6], [0, 1.75, 0.4], 20), ease(u)); S.focus = [0, 0, 0];
  return cap({s: 'HE SAYS ', c: YEL}, {s: 'HE DIDN’T SEE IT'});
};
SHOTS.b41 = ({u, S, t, lt}) => {
  celebrate(t, lt, S); const a = lerp(1.7, 2.9, ease(u));
  S.cam = C([Math.sin(a) * lerp(7, 15, u), lerp(4, 16, u), -Math.cos(a) * lerp(7, 15, u)], [0, 0.4, 0], 50); S.focus = [0, 0, 0];
  return [{t0: 0, t1: 1.4, parts: [{s: 'WHO LOSES '}, {s: 'NEXT?', c: YEL}]}, {t0: 1.4, t1: 99, parts: [{s: 'MANCHESTER UNITED', c: RED}]}];
};

// ------------------------------------------------------------------ public
export function frameState(t: number): FrameState {
  const b = beatAt(t); const lt = Math.max(0, t - b.start); const dur = b.dur;
  const hud: Hud = {score: [0, 0], minute: "0'", caption: null, big: null, timer: null, chip: null, card: null, cardU: 0, flash: 0, whistle: false, showScore: true};
  const S: FrameState = {
    t, bid: b.id, lt, dur, players: [], sloth: noSloth(), ball: {pos: [0, R, 0], rot: [0, 0, 0], vis: false},
    cam: C([0, 6, -30], [0, 1, 0], 50), focus: [0, 0, 0], hud, shakeN: 0, shakeS: 0, crowd: {exc: 0.3, slump: 0}, ring: null, tall: false, tree: false,
  };
  const caps = SHOTS[b.id]?.({lt, dur, u: clamp(lt / dur), t, S});
  const mi = matchInfo(b.id, t); hud.score = mi.score; hud.minute = mi.minute;
  if (caps) { const c = caps.find((x) => lt >= x.t0 && lt < x.t1); hud.caption = c ? {parts: c.parts, glitch: c.glitch} : null; hud.capT = c ? lt - c.t0 : 0; }
  if (hud.big) hud.big.t0 = lt;
  const pulse = (t0: number, d: number) => sstep(t0 - 0.15, t0 + 0.2, t) * (1 - sstep(t0 + d - 0.8, t0 + d, t));
  const cheer = Math.max(pulse(GOAL3, 4.2), pulse(BEAT.b34.start, 2.2) * 0.7);
  const groan = Math.max(pulse(GOAL1, 3.4), pulse(GOAL2, 3.4), pulse(BEAT.b37.start, 8) * 0.7, pulse(BEAT.b19.start + 1, 2.0) * 0.4);
  S.crowd = {exc: Math.max(S.crowd.exc, 0.18 + 0.8 * cheer) * (1 - groan), slump: Math.max(S.crowd.slump, groan)};
  S.shakeN = t - IMPACTS[2].t0; S.shakeS = Math.min(Math.abs(t - IMPACTS[0].t0) < 1 ? t - IMPACTS[0].t0 : 99, Math.abs(t - IMPACTS[1].t0) < 1 ? t - IMPACTS[1].t0 : 99);
  if (S.shakeN < 0 || S.shakeN > 0.6) S.shakeN = 0; if (S.shakeS < 0 || S.shakeS > 0.6) S.shakeS = 0;
  return S;
}
