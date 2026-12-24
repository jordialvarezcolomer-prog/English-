import React from 'react';
import {Label3D, Arrow, PassLine, F11Compare} from '../components/TacticalOverlays3D';
import {Scene, at, mv, always, since} from './types';
import {out} from '../lib/math';

// ── 1 · hook: the #10 drives at the camera, three blues lose their heads ──
const POOF = 2.35;
const hide = (t: number) => t >= POOF;
export const s1: Scene = {
  from: 0, to: 4,
  players: {
    r10: mv([[-1.2, 0, -10.5], [0, 0, -7], [4, 0, 9]], {ring: always('red')}),
    b8: mv([[-1, 3.4, -12.5], [0, 2.6, -9.5], [1.2, 1.1, -5.4], [2.35, 3.2, -0.2]], {hide}),
    b9: mv([[-1, -1.8, -13.5], [0, -2.4, -10.5], [1.1, -3, -5.6], [2.35, -1.3, -1.4]], {hide}),
    b6: mv([[-1, -5, -8], [0, -3.6, -6.5], [1.3, -1.5, -5], [2.35, -3.2, 0]], {hide}),
    b2: at(9, 9), b3: at(-7, 15), b4: at(-10, 9), b1: at(0, 23),
    r5: at(-3, -16), r3: at(10, -9), r4: at(-11, -10), r7: at(8, 8), r11: at(-9, 4), r1: at(0, -24),
  },
  ball: [[0, 'r10'], [4, 'r10']],
  chickens: [
    {id: 'b8', num: 8, from: POOF, to: 9, cx: 2.6, cz: 2.6, r: 1.7, w: 4.3, ph: 0.4},
    {id: 'b9', num: 9, from: POOF, to: 9, cx: -2.7, cz: 4.2, r: 1.7, w: -3.8, ph: 2.6},
    {id: 'b6', num: 6, from: POOF, to: 9, cx: 1, cz: 8, r: 1.8, w: 5, ph: 4.4},
  ],
  cam: [
    [0, [1.6, 2.5, 3.6], [0, 2.4, -6], 52],
    [0.5, [2.4, 3.2, 7.5], [0, 2.3, -5], 55],
    [2.3, [1.2, 3.4, 13], [0, 2.3, 0], 55],
    [2.9, [0, 9.5, 21.5], [0, 1.4, 3.5], 54],
    [4, [-4, 11.5, 24], [0, 1.2, 5], 52],
  ],
};

// ── 2 · one man presses alone and two passes take him out ──
export const s2: Scene = {
  from: 4, to: 7,
  players: {
    b9: mv([[4, 2, -8], [5.05, -0.2, -15.6], [5.6, 2.4, -17], [6.1, 3.3, -17.2]], {ring: always('red'), anim: (t) => (t > 6.15 ? 'frustrated' : null)}),
    r5: at(-1, -19.5, {kicks: [[4.95, 9, -19]]}),
    r3: at(9.5, -19, {ring: since(5.35, 'green'), kicks: [[5.75, -10, -18]]}),
    r4: at(-10.5, -18, {ring: since(6.35, 'green')}),
    r1: at(0, -25), r10: at(2, -6), r7: at(9, 1), r11: at(-9, 1),
    b8: at(10, -6), b6: at(-9, -6), b2: at(10, 7), b3: at(0, 8), b4: at(-10, 7), b1: at(0, 23),
  },
  ball: [[4, 'r5'], [4.95, 'r5'], [5.4, 'r3'], [5.75, 'r3'], [6.4, 'r4']],
  cam: [[4, [2, 34, -47], [0, 0, -15], 48], [7, [-3, 40, -48], [-1, 0, -15], 46]],
  overlay: (t) => (
    <>
      <PassLine pts={[[-1, -19.5], [9.5, -19]]} color="green" progress={out((t - 4.95) / 0.4)} time={t} />
      <PassLine pts={[[9.5, -19], [-10.5, -18]]} color="green" progress={out((t - 5.75) / 0.55)} time={t} />
      <Label3D text="1" pos={[4.5, 3.6, -20]} h={3} age={t - 5.15} border="#27ff8c" />
      <Label3D text="2" pos={[-1, 4.8, -19]} h={3} age={t - 6.0} border="#27ff8c" />
      <Arrow pts={[[2, -8], [0.8, -12], [-0.2, -15.4]]} color="red" progress={out((t - 4.05) / 0.7) * (t < 5.6 ? 1 : 0)} time={t} />
    </>
  ),
};

// ── 3 · Fútbol 7 vs Fútbol 11 ──
export const s3: Scene = {
  from: 7, to: 10, open: true,
  players: {
    b9: at(3, -16), r5: at(-1, -19.5), r3: at(9.5, -19), r4: at(-10.5, -18), r1: at(0, -24), r10: at(2, -6), r7: at(9, 1), r11: at(-9, 1),
    b8: at(9, -6), b6: at(-9, -6), b2: at(10, 7), b3: at(0, 8), b4: at(-10, 7), b1: at(0, 23),
  },
  ball: [[7, 'r4']],
  cam: [
    [7, [-3, 40, -48], [-1, 0, -15], 46],
    [8.1, [0, 228, -26], [0, 0, -34], 38],
    [10, [0, 220, -26], [0, 0, -34], 38],
  ],
  overlay: (t) => <F11Compare age={t - 7.55} time={t} />,
};
