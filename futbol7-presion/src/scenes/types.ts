import React from 'react';
import type {Anim, Team} from '../components/Player3D';
import type {RingColor} from '../components/TacticalOverlays3D';
import type {V3} from '../lib/math';

export type P2 = [number, number];
export type Key = [number, number, number]; // t(s), x, z
export type Spec = {
  k: Key[];
  look?: P2 | 'ball';
  anim?: (t: number) => Anim | null | undefined;
  ring?: (t: number) => RingColor | null | undefined;
  kicks?: [number, number, number][]; // impact time, target x, target z
  hide?: (t: number) => boolean;
};
/** ball target: a point on the grass or the id of the player who has it */
export type BallKey = [number, P2 | string, number?]; // t, target, arc height on the way here
export type CamKey = [number, V3, V3, number?]; // t, position, target, fov
export type Chicken = {id: string; num: number; from: number; to: number; cx: number; cz: number; r: number; w: number; ph: number};
export type Scene = {
  from: number; to: number;
  players: Record<string, Spec>;
  ball: BallKey[];
  cam: CamKey[];
  overlay?: (t: number) => React.ReactNode;
  chickens?: Chicken[];
  open?: boolean;
};
export const ROSTER: Record<string, [Team, number]> = {
  b1: ['bluegk', 1], b2: ['blue', 2], b3: ['blue', 3], b4: ['blue', 4], b6: ['blue', 6], b8: ['blue', 8], b9: ['blue', 9],
  r1: ['redgk', 1], r3: ['red', 3], r4: ['red', 4], r5: ['red', 5], r7: ['red', 7], r10: ['red', 10], r11: ['red', 11],
};
/** a player standing still */
export const at = (x: number, z: number, extra: Partial<Spec> = {}): Spec => ({k: [[0, x, z]], look: 'ball', ...extra});
/** a player moving through keys */
export const mv = (k: Key[], extra: Partial<Spec> = {}): Spec => ({k, look: 'ball', ...extra});
export const always = <T,>(v: T) => () => v;
export const since = <T,>(t0: number, v: T) => (t: number) => (t >= t0 ? v : null);
