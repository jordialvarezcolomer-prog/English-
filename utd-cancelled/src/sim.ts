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
const SW_LOOK: PlayerS['look'][] = [];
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

// ------------------------------------------------------------------ helpers
export const IMPACTS: Impact[] = [];
export const GOAL_ON = 9999;
const teamPhoto = (z0: number): PlayerS[] => {
  const back = [1, 2, 0, 3, 4, 9], front = [5, 6, 7, 8, 10]; const out: PlayerS[] = [];
  back.forEach((id, i) => out.push(mkP(id, [(i - 2.5) * 1.7, 0, z0], 0, {mood: 1})));
  front.forEach((id, i) => out.push(mkP(id, [(i - 2) * 1.7, 0, z0 + 1.9], 0, {mood: 1})));
  return out.sort((a, b) => a.id - b.id).concat([mkP(11, [30, 0, z0], 0, {vis: false})]);
};
const mkF = (i: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id: 100 + i, kit: 'red', name: '', num: 0, ...BASE, mood: 4, pos, ry, ...o});
const coach = (k: number, pos: V3, ry: number, o: Partial<PlayerS> = {}): PlayerS => ({id: 200 + k, kit: 'th', name: '', num: 0, ...BASE, look: 'bald', gest: 0, pos, ry, ...o});
const BAN_TXT: {text: string; bg: string; fg: string}[] = [
  {text: 'WE WANT CHANGE', bg: '#14171f', fg: '#ffd84a'}, {text: 'ENOUGH IS ENOUGH', bg: '#c4161c', fg: '#ffffff'}, {text: 'FANS FIRST', bg: '#ffffff', fg: '#c4161c'},
  {text: 'OUR CLUB', bg: '#1d6b3a', fg: '#ffd84a'}, {text: 'LISTEN TO US', bg: '#14171f', fg: '#ffffff'},
];
// a crowd of protesting fans (3 rows x 10) around `c`, facing +z; some hold banners
const fanCrowd = (t: number, lt: number, c: V3, o: {gather?: number; banners?: number[]; calm?: boolean; n?: number} = {}) => {
  const g = o.gather ?? 1; const players: PlayerS[] = []; const banners: NonNullable<FrameState['props']['banners']> = [];
  const bi = o.banners ?? [1, 3, 5, 7, 9];
  const N = o.n ?? 30;
  for (let i = 0; i < N; i++) {
    const r = Math.floor(i / 10), cc = i % 10;
    const fx = (cc - 4.5) * 1.55 + (hf(i, 1) - 0.5) * 0.5, fz = c[2] - r * 1.5 + (hf(i, 2) - 0.5) * 0.4;
    const sx = (cc < 5 ? -1 : 1) * (22 + hf(i, 3) * 6) + c[0], sz = fz + (hf(i, 4) - 0.5) * 8;
    const u = ease(clamp(g)); const moving = u > 0.02 && u < 0.98;
    const pos: V3 = [lerp(sx, c[0] + fx, u), 0, lerp(sz, fz, u)];
    const front = r === 0 && bi.includes(cc);
    const chant = o.calm ? 0 : 1;
    players.push(mkF(i, pos, moving ? Math.atan2(c[0] + fx - sx, fz - sz) : 0, {
      run: moving ? 1 : 0, phase: t * 12 + i, mood: o.calm ? 3 : 4, raise: front ? 0.95 : 0.55 * chant * (0.5 + 0.5 * Math.sin(t * 4 + i * 1.3)), jump: moving ? 0 : chant * 0.12 * Math.max(0, Math.sin(t * 7 + i * 2)), head: 0,
    }));
    if (front && g >= 0.6) { const b = BAN_TXT[Math.min(4, Math.floor(cc / 2))]; banners.push({pos: [pos[0], 2.25, pos[2] - 0.15], ry: 0, text: b.text, bg: b.bg, fg: b.fg, w: 2.9, sway: 0.03 * chant}); }
  }
  return {players, banners};
};
const outsideShot = (S: FrameState, t: number, lt: number, c: V3, gather = 1, calm = false) => {
  const f = fanCrowd(t, lt, c, {gather, calm}); S.players = f.players; S.props.banners = f.banners; S.props.outside = true; S.hud.showScore = false; crowd(S, 0.2);
};
const crowd = (S: FrameState, exc: number, slump = 0) => { S.crowd = {exc, slump}; };
const FC: V3 = [0, 0, -112];

// ------------------------------------------------------------------ storyboard
type Ctx = {lt: number; dur: number; u: number; t: number; S: FrameState};
type Cap = {t0: number; t1: number; parts: CapPart[]};
const SHOTS: Record<string, (c: Ctx) => Cap[] | void> = {};
const cap = (...parts: CapPart[]): Cap[] => [{t0: 0, t1: 99, parts}];
const chip = (S: FrameState, text: string, sub: string | undefined, color: string) => { S.hud.chip = {text, sub, color}; };
const big = (S: FrameState, text: string, color: string, lt: number, from = 0) => { if (lt >= from) S.hud.big = {text, color, t0: lt - from}; };
const empty = (S: FrameState, exc = 0.3) => { S.players = []; S.hud.showScore = false; crowd(S, exc); };
const dejected = (S: FrameState, t: number, lie = false) => { S.players = uni(0, 0).slice(0, 11).map((p, i) => { const a = (i / 11) * Math.PI * 2, rad = 4.2 + (i % 3) * 0.7; return mkP(i, [Math.sin(a) * rad, 0, Math.cos(a) * rad], a + Math.PI, {lie: lie ? (i % 2 ? 1 : -1) : 0, kneel: lie ? 0 : 0.6 * (i % 2), arms: 0.8, head: 0.4, mood: 3}); }); S.hud.showScore = false; crowd(S, 0.1, 1); };
const MGR = ['MOYES', 'VAN GAAL', 'MOURINHO', 'SOLSKJAER', 'RANGNICK', 'TEN HAG', 'AMORIM'];
const mgrPos = (k: number): V3 => [(k - 3) * 1.85, 0, 6];

// ---- scene 1: the protest outside
SHOTS.b1 = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC); S.hud.news = 'MATCH CALLED OFF';
  S.cam = mixC(C([0, 2.4, -97.0], [0, 2.4, -114], 62), C([0, 2.3, -99.0], [0, 2.4, -114], 58), ease(u)); S.focus = [0, 0, -112];
  return cap({s: 'CALLED OFF', c: RED, box: true, t: 0});
};
SHOTS.b2 = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC); S.hud.news = 'MAN UTD v COVENTRY';
  S.cam = mixC(C([0, 2.3, -99.0], [0, 2.4, -114], 58), C([0, 2.2, -101.4], [0, 2.5, -114], 52), ease(u)); S.focus = [0, 0, -112];
  return cap({s: 'MANCHESTER ', t: 0}, {s: 'UNITED', c: RED, t: 0.3}, {s: ' V ', t: 0.9, c: YEL}, {s: 'COVENTRY', c: SKY, t: 1.1});
};
SHOTS.b3 = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC); S.hud.news = 'NOT GOING AHEAD'; chip(S, 'MATCH CALLED OFF', undefined, RED);
  S.cam = mixC(C([-2.4, 2.6, -100], [-2.2, 3.0, -113], 52), C([-0.8, 2.6, -101], [-0.6, 3.0, -113], 48), ease(u)); S.focus = [0, 0, -112];
  return cap({s: 'WILL NOT ', t: 0}, {s: 'GO AHEAD', c: RED, box: true, t: 0.4});
};
SHOTS.b4 = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC, clamp(lt / 1.8)); S.hud.news = 'SUPPORTERS GATHER OUTSIDE';
  S.cam = mixC(C([0, 4.6, -140], [0, 8.0, -100], 60), C([0, 6.4, -134], [0, 7.0, -102], 60), ease(u)); S.focus = [0, 0, -110];
  return cap({s: 'OUTSIDE THE GROUND', t: 0}, {s: ' · BANNERS RAISED', c: YEL, t: 1.0});
};
SHOTS.b4b = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC); chip(S, 'PROTEST AGAINST THE OWNERS', undefined, YEL);
  S.cam = mixC(C([-3.4, 1.8, -99], [-3.1, 3.2, -113], 48), C([3.4, 1.8, -99], [3.1, 3.2, -113], 48), ease(u)); S.focus = [0, 0, -112];
  return cap({s: 'A PROTEST ', t: 0}, {s: 'AGAINST THE OWNERS', c: YEL, t: 0.4});
};
SHOTS.b5 = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC); S.hud.news = 'HOW DID IT COME TO THIS?';
  S.cam = C([0, lerp(2.4, 14, ease(u)), lerp(-102, -122, ease(u))], [0, 2.4, -113], 56); S.focus = [0, 0, -112];
  return cap({s: 'BUT HOW DID ', t: 0}, {s: 'MAN UNITED', c: RED, t: 0.4}, {s: ' GET HERE?', t: 0.8});
};
SHOTS.b5b = ({u, S, t, lt}) => {
  outsideShot(S, t, lt, FC, 1, true); S.hud.flash = Math.max(0, 1 - lt * 1.5) * 0.6;
  S.cam = C([0, 14, -122], [0, 2.4, -113], 56); S.focus = [0, 0, -112];
  return cap({s: 'LET’S GO ', t: 0}, {s: 'BACK', c: YEL, t: 0.3});
};
// ---- scene 2: the timeline
const stage = (S: FrameState, exc = 0.4) => { S.players = []; S.hud.showScore = false; crowd(S, exc); };
SHOTS.b6 = ({u, S, t, lt}) => {
  stage(S); const a = lerp(0.2, 1.0, ease(u)); S.cam = C([Math.sin(a) * 20, 9, -Math.cos(a) * 20], [0, 0.5, 0], 52); S.focus = [0, 0, 0];
  big(S, '2005', YEL, lt, 0.1);
  return cap({s: 'THE GLAZER FAMILY ', t: 0}, {s: 'TAKES OVER', c: RED, t: 0.7});
};
SHOTS.b6b = ({u, S, t, lt}) => {
  stage(S); const f = fanCrowd(t, lt, [0, 0, 9], {banners: [2, 5, 8]}); S.players = f.players.slice(0, 20); S.props.banners = f.banners.map((b) => ({...b, text: 'NOT FOR SALE', bg: '#14171f', fg: '#ffd84a'}));
  S.cam = C([0, 2.6, -2.5], [0, 2.2, 9], 54); S.focus = [0, 0, 9]; crowd(S, 0.6);
  return cap({s: 'PROTESTS BEGIN', c: YEL, t: 0}, {s: ' · ALMOST IMMEDIATELY', t: 0.7});
};
SHOTS.b7 = ({u, S, t, lt}) => {
  stage(S); S.props.cup = {pos: [0, 1.55, 0], kind: 'cup', ry: 0}; S.cam = mixC(C([0, 1.9, -6.5], [0, 1.4, 0], 40), C([0, 1.8, -4.8], [0, 1.5, 0], 36), ease(u)); S.focus = [0, 0, 0];
  big(S, '2013', YEL, lt, 0.1); chip(S, 'SIR ALEX FERGUSON RETIRES', undefined, RED);
  return cap({s: 'FERGUSON ', t: 0}, {s: 'RETIRES', c: RED, t: 0.5});
};
SHOTS.b7b = ({u, S, t, lt}) => {
  stage(S, 0.2); S.props.cup = {pos: [0, 1.55, 0], kind: 'cup', ry: 0}; S.cam = mixC(C([0, 1.8, -4.8], [0, 1.5, 0], 36), C([0, 1.7, -3.4], [0, 1.5, 0], 30), ease(u)); S.focus = [0, 0, 0];
  big(S, '13 YEARS', RED, lt, 0.5); chip(S, 'LAST LEAGUE TITLE', undefined, YEL);
  return cap({s: 'THE LAST ', t: 0}, {s: 'LEAGUE TITLE', c: YEL, t: 0.4});
};
const mgrOne = (S: FrameState, t: number, lt: number, k: number) => {
  const pop = easeB(clamp(lt / 0.25)); S.players = [coach(k, [0, 0, 6], Math.PI, {mood: 1, gest: 0, lookYaw: 0.2 * Math.sin(t * 2 + k), scale: 0.6 + 0.4 * pop})];
  S.hud.showScore = false; crowd(S, 0.3); S.cam = C([0, 1.9, -0.2], [0, 1.4, 6], 46); S.focus = [0, 0, 6];
};
const easeB = (x: number) => { const c1 = 1.70158, c3 = c1 + 1; const t = clamp(x); return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
SHOTS.b8 = ({u, S, t, lt}) => { S.players = []; S.hud.showScore = false; crowd(S, 0.3); S.cam = C([0, 2.2, -3.6], [0, 1.4, 6], 56); S.focus = [0, 0, 6]; return cap({s: 'SINCE THEN…', c: YEL}); };
const mgrBeat = (k: number): ((c: Ctx) => Cap[]) => ({S, t, lt}) => { mgrOne(S, t, lt, k); chip(S, MGR[k], `MANAGER ${k + 1}`, k % 2 ? YEL : RED); return cap({s: MGR[k], c: k % 2 ? YEL : RED, box: true, t: 0}); };
SHOTS.b8a = mgrBeat(0); SHOTS.b8b = mgrBeat(1); SHOTS.b8c = mgrBeat(2); SHOTS.b8d = mgrBeat(3); SHOTS.b8e = mgrBeat(4); SHOTS.b8f = mgrBeat(5); SHOTS.b8g = mgrBeat(6);
SHOTS.b9 = ({u, S, t, lt}) => {
  S.players = []; for (let k = 0; k < 7; k++) { const r = k < 4 ? 0 : 1; const x = r ? (k - 5) * 1.3 : (k - 1.5) * 1.3; S.players.push(coach(k, [x, 0, 6 + r * 1.4], Math.PI, {mood: 2, gest: 2, lookYaw: 0.3 * Math.sin(t * 2 + k)})); }
  S.hud.showScore = false; crowd(S, 0.3); S.cam = mixC(C([0, 2.6, -5], [0, 1.4, 6.6], 52), C([0, 2.4, -3.6], [0, 1.4, 6.6], 50), ease(u)); S.focus = [0, 0, 6];
  chip(S, 'DIFFERENT FACES', 'SAME QUESTIONS', RED); return cap({s: 'SAME ', t: 0}, {s: 'QUESTIONS', c: RED, box: true, t: 0.4});
};
// ---- scene 3
SHOTS.b10 = ({u, S, t, lt}) => {
  S.players = []; S.hud.showScore = false; const g = sstep(0.2, 2.4, lt); const f = fanCrowd(t, lt, [0, 0, 6], {gather: g, banners: [2, 6]}); S.players = f.players.slice(0, 24); S.props.banners = f.banners; crowd(S, 0.7);
  S.cam = C([14, 5, -12], [0, 1.5, 8], 56); S.focus = [0, 0, 6]; big(S, '2021', YEL, lt, 0.1);
  return cap({s: 'FANS ENTER THE ', t: 0}, {s: 'PITCH', c: RED, t: 0.6}, {s: ' AT OLD TRAFFORD', t: 0.9});
};
SHOTS.b10b = ({u, S, t, lt}) => {
  S.hud.showScore = false; const f = fanCrowd(t, lt, [0, 0, 6], {banners: [2, 6]}); S.players = f.players.slice(0, 24); S.props.banners = f.banners; crowd(S, 0.7);
  S.cam = C([6, 4, -8], [0, 1.6, 8], 56); S.focus = [0, 0, 6]; big(S, 'POSTPONED', RED, lt, 0.1); chip(S, 'MAN UTD v LIVERPOOL', undefined, YEL);
  return cap({s: 'LIVERPOOL MATCH ', t: 0}, {s: 'POSTPONED', c: RED, t: 0.5});
};
SHOTS.b10c = ({u, S, t, lt}) => {
  S.hud.showScore = false; const f = fanCrowd(t, lt, [0, 0, 6], {banners: [2, 6]}); S.players = f.players.slice(0, 24); S.props.banners = f.banners; crowd(S, 0.7);
  S.cam = C([-8, 4.5, -6], [0, 1.6, 8], 56); S.focus = [0, 0, 6]; chip(S, 'A FIRST FOR THE PREMIER LEAGUE', undefined, YEL);
  return cap({s: 'A ', t: 0}, {s: 'FIRST', c: YEL, box: true, t: 0.2}, {s: ' FOR THE PREMIER LEAGUE', t: 0.5});
};
SHOTS.b11 = ({u, S, t, lt}) => { dejected(S, t); S.cam = C([0, 8, -12], [0, 0.6, 0], 52); S.focus = [0, 0, 0]; big(S, '2023', YEL, lt, 0.1); return cap({s: 'ANFIELD', c: RED}); };
SHOTS.b11b = ({u, S, t, lt}) => { dejected(S, t, true); S.cam = C([0, 7, -10], [0, 0.4, 0], 52); S.focus = [0, 0, 0]; big(S, '0-7', RED, lt, 0.05); return cap({s: 'SEVEN-NIL', c: RED}); };
SHOTS.b12 = ({u, S, t, lt}) => { dejected(S, t, true); S.cam = C([0, 7, -10], [0, 0.4, 0], 52); S.focus = [0, 0, 0]; big(S, '2025', YEL, lt, 0.1); return cap({s: 'TWO THOUSAND AND TWENTY-FIVE', c: YEL}); };
SHOTS.b12b = ({u, S, t, lt}) => { dejected(S, t); S.cam = C([0, 6, -9], [0, 0.8, 0], 52); S.focus = [0, 0, 0]; big(S, '15TH', RED, lt, 0.1); return cap({s: 'FIFTEENTH ', t: 0}, {s: 'IN THE LEAGUE', c: RED, t: 0.4}); };
SHOTS.b12c = ({u, S, t, lt}) => { dejected(S, t); S.cam = C([0, 5, -8], [0, 0.8, 0], 54); S.focus = [0, 0, 0]; chip(S, 'LOWEST FINISH', 'IN MORE THAN 50 YEARS', RED); return cap({s: 'THE LOWEST FINISH IN ', t: 0}, {s: '50+ YEARS', c: RED, t: 1.2}); };
SHOTS.b13 = ({u, S, t, lt}) => { stage(S, 0.3); S.props.cup = {pos: [0, 1.6, 0], kind: lt > 0.4 ? 'plate' : 'cup', ry: lt > 0.4 ? Math.PI : 0}; S.cam = C([0, 1.8, -4.6], [0, 1.6, 0], 38); S.focus = [0, 0, 0]; chip(S, 'EUROPA LEAGUE FINAL', undefined, YEL); return cap({s: 'THE EUROPA LEAGUE FINAL', c: YEL}); };
SHOTS.b13b = ({u, S, t, lt}) => { stage(S, 0.2); S.props.cup = {pos: [0, 1.6, 0], kind: 'plate', ry: Math.PI}; S.cam = C([0, 1.8, -4.6], [0, 1.6, 0], 38); S.focus = [0, 0, 0]; chip(S, 'LOST TO TOTTENHAM', undefined, RED); return cap({s: 'LOST TO ', t: 0}, {s: 'TOTTENHAM', c: RED, t: 0.3}); };
SHOTS.b13c = ({u, S, t, lt}) => { stage(S, 0.2); S.props.cup = {pos: [0, 1.6, 0], kind: 'plate', ry: Math.PI}; S.cam = C([0, 1.8, -4.6], [0, 1.6, 0], 38); S.focus = [0, 0, 0]; big(S, '17TH', RED, lt, 0.05); chip(S, 'TOTTENHAM IN THE LEAGUE', undefined, YEL); return cap({s: 'WHO FINISHED ', t: 0}, {s: '17TH', c: RED, t: 0.5}); };
// ---- scene 4
SHOTS.b14 = ({u, S, t, lt}) => { S.players = teamPhoto(-4); S.hud.showScore = false; crowd(S, 0.4); S.cam = mixC(C([0, 2.6, 11], [0, 1.2, -4], 58), C([0, 2.4, 9.4], [0, 1.25, -4], 54), ease(u)); S.focus = [0, 0, -4]; big(S, '£1BN+', YEL, lt, 0.2); return cap({s: 'SPENT ON ', t: 0}, {s: 'NEW PLAYERS', c: YEL, t: 0.4}); };
SHOTS.b14b = ({u, S, t, lt}) => { S.players = []; for (let k = 0; k < 3; k++) S.players.push(coach(k, [(k - 1) * 2.2, 0, lerp(24, 6, ease(clamp((lt - k * 0.12) / 0.7)))], Math.PI, {run: 1, phase: t * 10 + k, mood: 1})); S.hud.showScore = false; crowd(S, 0.4); S.cam = C([0, 2.4, -3], [0, 1.4, 8], 62); S.focus = [0, 0, 8]; chip(S, 'MANAGERS HIRED', undefined, GRN); return cap({s: 'MANAGERS ', t: 0}, {s: 'HIRED', c: GRN, box: true, t: 0.3}); };
SHOTS.b14c = ({u, S, t, lt}) => { S.players = []; for (let k = 0; k < 3; k++) S.players.push(coach(k, [(k - 1) * 2.2, 0, lerp(6, 28, ease(clamp((lt - k * 0.15) / 1.0)))], 0, {run: 1, phase: t * 10 + k, mood: 3})); S.hud.showScore = false; crowd(S, 0.3, 0.3); S.cam = C([0, 2.4, -3], [0, 1.4, 12], 62); S.focus = [0, 0, 10]; chip(S, 'MANAGERS DISMISSED', undefined, RED); return cap({s: 'MANAGERS ', t: 0}, {s: 'DISMISSED', c: RED, box: true, t: 0.3}); };
SHOTS.b14d = ({u, S, t, lt}) => { S.players = []; for (let k = 0; k < 4; k++) S.players.push(coach(k, [(k - 1.5) * 1.8 + 8 * ease(clamp(lt / 1.1)), 0, 8 + 0.4 * k], Math.PI / 2, {run: 0.8, phase: t * 9 + k, mood: 3})); S.hud.showScore = false; crowd(S, 0.3, 0.3); S.cam = C([4, 2.4, -2], [6, 1.4, 9], 60); S.focus = [4, 0, 8]; chip(S, 'DIRECTORS LEAVING', undefined, YEL); return cap({s: 'DIRECTORS ', t: 0}, {s: 'LEAVING', c: YEL, box: true, t: 0.3}); };
SHOTS.b14e = ({u, S, t, lt}) => { S.players = [coach(0, [lerp(0, 9, ease(u)), 0, 8], Math.PI / 2, {run: 0.9, phase: t * 9, mood: 3})]; S.hud.showScore = false; crowd(S, 0.2, 0.5); S.cam = C([-2, 2.4, -2], [3, 1.4, 8], 60); S.focus = [2, 0, 8]; S.hud.news = 'ANOTHER DEPARTURE AT THE TOP'; return cap({s: 'THIS WEEK: ', t: 0}, {s: 'ANOTHER DEPARTURE', c: RED, t: 0.5}); };
SHOTS.b15 = ({u, S, t, lt}) => { outsideShot(S, t, lt, FC); S.hud.news = 'SUPPORTERS SAY ENOUGH'; S.cam = mixC(C([0, 2.3, -101], [0, 2.4, -114], 56), C([0, 2.2, -102.6], [0, 2.4, -114], 50), ease(u)); S.focus = [0, 0, -112]; return cap({s: 'TODAY: ', t: 0}, {s: 'ENOUGH', c: RED, box: true, t: 0.4}); };
SHOTS.b15b = ({u, S, t, lt}) => { outsideShot(S, t, lt, FC); chip(S, 'THEY WANT CHANGE', 'IN HOW THE CLUB IS RUN', YEL); S.cam = mixC(C([-3.4, 1.8, -99], [-3.1, 3.2, -113], 48), C([3.4, 1.8, -99], [3.1, 3.2, -113], 48), ease(u)); S.focus = [0, 0, -112]; return cap({s: 'THEY WANT ', t: 0}, {s: 'CHANGE', c: YEL, box: true, t: 0.4}); };
// ---- scene 5
SHOTS.b16 = ({u, S, t, lt}) => { S.players = []; S.hud.showScore = true; S.hud.minute = 'PPD'; crowd(S, 0.2); S.cam = C([0, 11, -17], [0, 0, 2], 52); S.focus = [0, 0, 2];
  const k = lt < 0.8 ? 'NO MATCH' : lt < 1.5 ? 'NO GOALS' : 'NO RESULT'; return cap({s: k, c: YEL}); };
SHOTS.b16b = ({u, S, t, lt}) => { S.players = uni(0, 0).slice(0, 11).map((p, i) => mkP(i, [p.pos[0] * 0.6, 0, p.pos[2] * 0.5 - 4], 0, {mood: 1, arms: 0, gest: 0})); S.hud.showScore = true; S.hud.minute = 'PPD'; crowd(S, 0.3); S.cam = C([0, 3, 10], [0, 1.2, -5], 56); S.focus = [0, 0, -4]; chip(S, 'FOR ONCE', 'NO DEFEAT EITHER', YEL); return cap({s: 'FOR ONCE, ', t: 0}, {s: 'NO DEFEAT', c: YEL, box: true, t: 0.5}); };
SHOTS.b17 = ({u, S, t, lt}) => { outsideShot(S, t, lt, FC, 1, true); S.hud.news = 'MORE UPDATES TO FOLLOW'; S.cam = C([0, 5, -126], [0, 6, -100], 56); S.focus = [0, 0, -112]; return cap({s: 'MORE UPDATES ', t: 0}, {s: 'WILL FOLLOW', c: YEL, t: 0.5}); };
SHOTS.b18 = ({u, S, t, lt}) => { outsideShot(S, t, lt, FC, 1, true); S.cam = mixC(C([0, 4, -124], [0, 5, -100], 56), C([0, 8, -138], [0, 6, -100], 56), ease(u)); S.focus = [0, 0, -112]; return [{t0: 0, t1: 99, parts: [{s: 'FOLLOW FOR THE ', t: 0}, {s: 'NEXT UPDATE', c: YEL, t: 0.4}]}]; };

// ------------------------------------------------------------------ public
export function frameState(t: number): FrameState {
  const b = beatAt(t); const lt = Math.max(0, t - b.start); const dur = b.dur;
  const hud: Hud = {score: [0, 0], minute: "0'", caption: null, big: null, timer: null, chip: null, card: null, cardU: 0, flash: 0, whistle: false, showScore: false};
  const S: FrameState = {
    t, bid: b.id, lt, dur, players: [], sloth: noSloth(), ball: {pos: [0, R, 0], rot: [0, 0, 0], vis: false},
    cam: C([0, 6, -30], [0, 1, 0], 50), focus: [0, 0, 0], hud, shakeN: 0, shakeS: 0, crowd: {exc: 0.3, slump: 0}, ring: null, tall: false, tree: false, props: {},
  };
  const caps = SHOTS[b.id]?.({lt, dur, u: clamp(lt / dur), t, S});
  if (caps) { const c = caps.find((x) => lt >= x.t0 && lt < x.t1); hud.caption = c ? {parts: c.parts} : null; hud.capT = c ? lt - c.t0 : 0; }
  if (hud.big) hud.big.t0 = Math.min(hud.big.t0 || lt, lt);
  return S;
}
