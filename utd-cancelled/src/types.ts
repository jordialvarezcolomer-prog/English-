import {V3} from './timeline';
export interface PlayerS {
  id: number; kit: 'red' | 'gk' | 'ref' | 'th' | 'pc' | 'sw'; aux: number; look: '' | 'bald' | 'hair' | 'tramp' | 'dutch' | 'cut' | 'poch' | 'press' | 'mate' | 'cab' | 'torch' | 'radio' | 'ticket' | 'stew'; prop: '' | 'chair' | 'pogo' | 'sleep' | 'sit'; flat: boolean; hairA: number; hairT: V3 | null; hairGold: boolean; sandwich: boolean; name: string; num: number; pos: V3; ry: number;
  run: number; phase: number; kick: number; lean: number; kneel: number; arms: number; raise: number; jump: number;
  bike: number; lie: number; gest: number; head: number; mood: number; lookYaw: number; vis: boolean; scale: number;
}
export interface SlothS {
  vis: boolean; mode: 'lie' | 'sit' | 'hang'; pos: V3; ry: number; eyesL: number; eyesR: number; head: number; tilt: number;
  hangH?: number; chew: number; yawn: number; sway: number; hug: boolean; smile: number; wave: number; scale: number; medal: boolean;
}
export interface Cam {p: V3; l: V3; fov: number}
export interface CapPart {s: string; c?: string; box?: boolean; t?: number; nl?: boolean}
export interface Hud {
  score: [number, number]; minute: string;
  caption: {parts: CapPart[]; glitch?: boolean} | null;
  big: {text: string; color: string; t0: number} | null;   // giant score flash
  timer: number | null;      // "0:08" style counter
  chip: {text: string; sub?: string; color: string} | null;
  card: 'stats' | 'motm' | 'end' | null; cardU: number;
  flash: number; whistle: boolean; capT?: number; showScore: boolean; news?: string; stats?: {rows: {label: string; a: string | number; b: string | number; pa: number; t: number}[]};
}
export interface FrameState {
  t: number; bid: string; lt: number; dur: number;
  players: PlayerS[]; sloth: SlothS; ball: {pos: V3; rot: V3; vis: boolean};
  cam: Cam; focus: V3; hud: Hud; shakeN: number; shakeS: number;
  crowd: {exc: number; slump: number}; ring: {x: number; z: number; r: number; a: number} | null; tall: boolean; tree: boolean;
  props: {board?: {pos: V3; ry: number; u: number}; sandwich?: {pos: V3; ry: number}; varBooth?: boolean; press?: boolean; flagA?: number | null; cover?: {pos: V3; u: number}; cards?: {pos: V3}; sign?: {pos: V3; ry: number; text: string; color: string}; frame?: {pos: V3; ry: number}; outside?: boolean; banners?: {pos: V3; ry: number; text: string; bg: string; fg: string; w: number; sway: number}[]; cup?: {pos: V3; kind: 'cup' | 'plate'; ry: number}; flag?: {a: number; pos: V3}};
}
export interface Impact {goal: 'N' | 'S'; u: number; v: number; t0: number; amp: number}
