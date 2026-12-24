import React from 'react';
import {Arrow, BlockX, PassLine, Shockwave, WallDefenders, Zone, DistanceArc, Label3D} from '../components/TacticalOverlays3D';
import {Scene, at, mv, always, since} from './types';
import {out, sm} from '../lib/math';

const TRAP = {r1: [0, -24], r5: [-1, -20], r3: [11, -18], r4: [-11, -17.5], r10: [2.5, -9]} as const;

// ── 4 · the trap ──
export const s4: Scene = {
  from: 10, to: 16,
  players: {
    b9: mv([[10, 1.5, -9], [11.2, 1.2, -10.5], [13.2, -0.6, -16.4]], {ring: always('cyan')}),
    r1: at(0, -24), r5: at(-1, -20, {ring: since(13, 'red')}), r3: at(11, -18, {ring: since(14.4, 'green'), anim: (t) => (t > 14.8 ? 'ask' : null)}), r4: at(-11, -17.5),
    r10: at(2.5, -9), r7: at(9, 1), r11: at(-9, 1),
    b8: at(9, -7), b6: at(-7, -7), b2: at(9, 6), b3: at(0, 7), b4: at(-9, 6), b1: at(0, 23),
  },
  ball: [[10, 'r1']],
  cam: [
    [10, [4.5, 6.5, 2], [0, 1.5, -18], 46],
    [11.8, [3, 9, 1], [0, 1, -20], 48],
    [13.2, [0, 27, 16], [0, 0, -17], 50],
    [16, [0, 25, 17], [1, 0, -17], 50],
  ],
  overlay: (t) => (
    <>
      <PassLine pts={[[0, -23.4], [-0.8, -20.5]]} color="red" progress={out((t - 13.1) / 0.4)} time={t} />
      <Zone z0={-19.6} z1={-16.9} color="red" opacity={0} time={t} />
      <BlockX x={-0.9} z={-18.3} age={t - 13.35} time={t} />
      <PassLine pts={[[-0.6, -23.8], [-10.6, -17.9]]} color="red" progress={out((t - 13.8) / 0.5)} time={t} />
      <BlockX x={-6} z={-20.6} age={t - 14.15} time={t} />
      <PassLine pts={[[0.6, -23.8], [10.4, -18.3]]} color="green" progress={out((t - 14.4) / 0.7)} time={t} width={0.3} />
    </>
  ),
};

// ── 5 · the trigger: everybody jumps together ──
const GO = 17.0;
export const s5: Scene = {
  from: 16, to: 19,
  players: {
    r1: at(0, -24, {kicks: [[16.2, 17, -16]]}),
    r3: mv([[16, 11, -18], [16.3, 11, -18], [17.0, 17, -16]], {ring: (t) => (t < 16.95 ? 'green' : 'red')}),
    r5: at(-1, -20), r4: at(-11, -17.5), r10: at(2.5, -9), r7: at(9, 1), r11: at(-9, 1),
    b9: mv([[GO, -0.6, -16.4], [19, 2.6, -18.3]], {ring: always('cyan')}),
    b8: mv([[GO, 9, -7], [19, 10.8, -11.3]], {ring: always('cyan')}),
    b6: mv([[GO, -7, -7], [19, -0.5, -8.6]], {ring: always('cyan')}),
    b2: mv([[GO, 9, 6], [19, 9, 3.5]], {ring: always('cyan')}),
    b3: mv([[GO, 0, 7], [19, 0, 4.5]], {ring: always('cyan')}),
    b4: mv([[GO, -9, 6], [19, -9, 3.5]], {ring: always('cyan')}),
    b1: at(0, 23),
  },
  ball: [[16, 'r1'], [16.2, 'r1'], [17.0, 'r3']],
  cam: [[16, [2, 42, 34], [1, 0, -9], 48], [17, [2, 40, 32], [1, 0, -9], 48], [19, [3, 37, 27], [2, 0, -10], 48]],
  overlay: (t) => {
    const p = out((t - GO) / 0.45);
    return (
      <>
        <PassLine pts={[[0, -23.5], [17, -16.2]]} color="green" progress={out((t - 16.2) / 0.7)} time={t} />
        <Shockwave x={17} z={-16} age={t - GO} />
        <Arrow pts={[[-0.6, -16.4], [1, -17.9], [3.2, -18.8]]} progress={p} time={t} />
        <Arrow pts={[[9, -7], [10.3, -10], [12.5, -13.6]]} progress={p} time={t} />
        <Arrow pts={[[-7, -7], [-3.5, -8], [0.6, -9]]} progress={p} time={t} />
        {[-9, 0, 9].map((x) => <Arrow key={x} pts={[[x, x ? 6 : 7], [x, x ? 1.2 : 2.2]]} progress={p} time={t} />)}
        <Label3D text="¡SALTA!" pos={[7, 7, -14]} h={3.2} age={t - GO} border="#24e6ff" color="#24e6ff" />
      </>
    );
  },
};

// ── 6 · curved press from the near-side midfielder ──
const J: [number, number][] = [[10.8, -11.3], [11.8, -13.6], [13.6, -15], [15.6, -15.3]];
export const s6: Scene = {
  from: 19, to: 23,
  players: {
    b8: mv([[19, 10.8, -11.3], [20.3, 11.8, -13.6], [21.3, 13.6, -15], [22.3, 15.6, -15.3]], {ring: always('cyan')}),
    r3: mv([[19, 17, -16], [21, 17.3, -16.3], [23, 17.8, -16.2]], {ring: always('red')}),
    b9: mv([[19, 2.6, -18.3], [23, 4.5, -18.8]], {ring: always('cyan')}),
    r10: at(3, -9.5), b6: mv([[19, -0.5, -8.6], [23, 3, -9]]), r1: at(0, -24), r5: at(-1, -20), r7: at(9, -1), r4: at(-12, -17.5),
    b2: at(9, 3), b3: at(0, 4), b4: at(-9, 3), b1: at(0, 23), r11: at(-9, -1),
  },
  ball: [[19, 'r3']],
  cam: [[19, [5, 26, 12], [8, 0, -12], 46], [20, [7, 17, 1], [13.5, 0.5, -14], 46], [23, [10, 15, -1], [14.5, 0.5, -15], 44]],
  overlay: (t) => (
    <>
      <Arrow pts={J} progress={sm(t, 19.15, 22.2)} time={t} width={0.34} />
      <PassLine pts={[[16.8, -15.6], [9, -12.5], [3.6, -9.8]]} color="red" progress={out((t - 21.4) / 0.6)} time={t} />
      <BlockX x={11.6} z={-13} age={t - 21.9} time={t} y={1.6} size={0.65} />
      <Label3D text="EN CURVA" pos={[12.4, 2.8, -13]} h={0.75} age={t - 20.6} border="#24e6ff" color="#24e6ff" />
    </>
  ),
};

// ── 7 · the wall is one more defender ──
export const s7: Scene = {
  from: 23, to: 27,
  players: {
    r3: mv([[23, 17.8, -16.2], [24.5, 18.7, -16.7]], {look: [8, -12], ring: always('red'), anim: (t) => (t > 25.4 ? 'frustrated' : null)}),
    b8: mv([[23, 15.6, -15.3], [24.4, 16.5, -14.7]], {ring: always('cyan'), anim: (t) => (t > 24.4 ? 'shuffle' : null)}),
    b9: at(5, -19), r10: at(3, -9.5), b6: at(4.2, -10), r1: at(0, -24), r5: at(-1, -20), r7: at(9, -1), r4: at(-12, -17.5),
    b2: at(9, 3), b3: at(0, 4), b4: at(-9, 3), b1: at(0, 23), r11: at(-9, -1),
  },
  ball: [[23, 'r3']],
  cam: [[23, [7, 8.5, -5], [18.2, 1.4, -15.8], 50], [25, [4.5, 7, -10], [19, 1.6, -15.8], 50], [27, [6, 8, -21], [19, 1.6, -15.5], 52]],
  overlay: (t) => (
    <>
      <WallDefenders age={t - 23.7} time={t} x={20.3} z={-15.8} />
      <Label3D text="+1 DEFENSA" pos={[18.8, 3.9, -15.8]} h={0.8} age={t - 24.6} border="#24e6ff" color="#24e6ff" />
    </>
  ),
};

// ── 8 · the other two close the nearby options ──
export const s8: Scene = {
  from: 27, to: 31,
  players: {
    r3: at(18.7, -16.7, {look: [8, -12], ring: always('red')}), b8: at(16.5, -14.7, {ring: always('cyan')}),
    r1: at(0, -24), r10: mv([[27, 3, -9.5], [28.6, 4.2, -10.6]], {ring: since(29.2, 'red')}),
    b9: mv([[27, 5, -19], [28.2, 8.6, -20.2]], {ring: always('cyan'), anim: (t) => (t > 28.2 ? 'shuffle' : null)}),
    b6: mv([[27, 1.5, -8], [28.8, 2.8, -10.9], [29.6, 5.4, -11.6]], {ring: always('cyan')}),
    r5: at(-1, -20), r7: at(9, -1), r4: at(-13, -17.5), r11: at(-9, -1),
    b2: at(9, 3), b3: at(0, 4), b4: at(-9, 3), b1: at(0, 23),
  },
  ball: [[27, 'r3']],
  cam: [[27, [7, 42, 16], [8, 0, -16], 46], [31, [4, 40, 18], [7, 0, -15], 46]],
  overlay: (t) => (
    <>
      <PassLine pts={[[18.3, -17.3], [9.5, -20.8], [0.8, -23.8]]} color="red" progress={out((t - 27.7) / 0.6)} time={t} />
      <BlockX x={11} z={-20.4} age={t - 28.3} time={t} />
      <PassLine pts={[[18, -16.4], [11, -13.5], [4.8, -10.8]]} color="red" progress={out((t - 29.3) / 0.5)} time={t} />
      <BlockX x={10} z={-13.1} age={t - 29.8} time={t} />
    </>
  ),
};

// ── 9 · the three defenders step up ──
const step = (t: number) => sm(t, 32.1, 33.6);
export const s9: Scene = {
  from: 31, to: 35,
  players: {
    b2: mv([[32.1, 9, 6], [33.6, 9, -0.2]], {ring: always('cyan')}),
    b3: mv([[32.1, 0, 7], [33.6, 0, 0.2]], {ring: always('cyan')}),
    b4: mv([[32.1, -9, 6], [33.6, -9, -0.2]], {ring: always('cyan')}),
    r7: at(9, -3), r11: at(-9, -3), r10: at(4.2, -10.6),
    r3: at(18.7, -16.7, {ring: always('red')}), b8: at(16.5, -14.7, {ring: always('cyan')}), b9: at(8.6, -20.2), b6: at(5.4, -11.6), r1: at(0, -24), r5: at(-1, -20), r4: at(-15, -17.5), b1: at(0, 23),
  },
  ball: [[31, 'r3']],
  cam: [[31, [4, 42, 22], [5, 0, -11], 48], [32, [0, 44, 34], [0, 0, -2], 50], [35, [0, 40, 30], [0, 0, -3], 50]],
  overlay: (t) => {
    const z = 6.3 - step(t) * 6.6;
    return (
      <>
        <Zone z0={-3} z1={z - 1.2} color="red" opacity={0.3 * (1 - sm(t, 33.4, 34))} time={t} />
        <PassLine pts={[[-9, z], [0, z + 0.8 * (1 - step(t)) + 0.2], [9, z]]} color="cyan" progress={out((t - 31.4) / 0.6)} time={t} dashed={false} width={0.22} />
        {[-9, 0, 9].map((x) => <Arrow key={x} pts={[[x + 1.8, 7], [x + 1.8, 0.6]]} progress={out((t - 32) / 1.2) * (t < 34 ? 1 : 0)} time={t} width={0.2} />)}
        <Label3D text="SIN HUECOS" pos={[0, 5, -4]} h={2.6} age={t - 33.7} border="#24e6ff" />
      </>
    );
  },
};

// ── 10 · leave the far full back free: 34 metres away ──
export const s10: Scene = {
  from: 35, to: 39,
  players: {
    r4: at(-17, -17, {ring: always('gold'), anim: always('ask' as const)}),
    r3: at(17, -16.5, {ring: always('red')}), b8: at(15.2, -14.8, {ring: always('cyan')}), b9: at(8.6, -20.2), b6: at(5.4, -11.6), r10: at(4.2, -10.6),
    r1: at(0, -24), r5: at(-1, -20), r7: at(9, -3), r11: at(-9, -3), b2: at(9, -0.2), b3: at(0, 0.2), b4: at(-9, -0.2), b1: at(0, 23),
  },
  ball: [[35, 'r3']],
  cam: [[35, [9, 36, 12], [10, 0, -15], 46], [36, [-13, 24, 9], [-13, 0, -17], 46], [37.4, [0, 72, 42], [0, 0, -13], 46], [39, [0, 66, 40], [0, 0, -13], 46]],
  overlay: (t) => <DistanceArc a={[17, -16.5]} b={[-17, -17]} progress={out((t - 36.9) / 0.9)} age={t - 37.6} time={t} label="34 metros" />,
};
