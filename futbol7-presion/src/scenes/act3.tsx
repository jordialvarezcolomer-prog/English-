import React from 'react';
import {Arrow, BlockX, PassLine, Confetti, Spotlight, Label3D} from '../components/TacticalOverlays3D';
import {Scene, at, mv, always, since, Spec} from './types';
import {out} from '../lib/math';

// ── 11 · win it, one pass, goal ──
export const s11: Scene = {
  from: 39, to: 44,
  players: {
    r3: mv([[39, 17.8, -16.5], [39.9, 17.9, -16.4], [40.4, 18.6, -17.4]], {ring: (t) => (t < 39.95 ? 'red' : null), anim: (t) => (t > 40.4 ? 'frustrated' : null)}),
    b8: mv([[39, 15.2, -14.8], [39.55, 15.8, -15.2], [39.95, 17.1, -16], [40.6, 16.2, -15.4]], {ring: (t) => (t < 39.95 ? 'cyan' : 'green'), kicks: [[41.05, 2.5, -19.5]]}),
    b9: mv([[39, 8.6, -20.2], [40.4, 6, -19], [41.55, 2.4, -19.3], [42.6, 1.8, -20], [43.2, 3.5, -16]], {ring: always('cyan'), kicks: [[42.05, -2.2, -27]], anim: (t) => (t > 43.1 ? 'celebrate' : null)}),
    r1: mv([[39, 0, -24.6], [42.1, 0.7, -24.6], [42.6, 2.2, -24.6]], {anim: (t) => (t > 42.1 ? 'dive' : null)}),
    b6: mv([[42.6, 5.4, -11.6], [44, 4, -14]], {anim: (t) => (t > 42.8 ? 'celebrate' : null)}),
    r10: at(4.2, -10.6), r5: at(-3, -19), r4: at(-17, -17), r7: at(9, -3), r11: at(-9, -3), b2: at(9, -0.2), b3: at(0, 0.2), b4: at(-9, -0.2), b1: at(0, 23),
  },
  ball: [[39, 'r3'], [39.85, 'r3'], [40.0, 'b8'], [41.05, 'b8'], [41.65, 'b9'], [42.05, 'b9'], [42.5, [-2.2, -27.1], 1.1], [43, [-2.5, -26.6]], [44, [-2.5, -26.6]]],
  cam: [
    [39, [7, 8, -6], [16.5, 1.3, -15.8], 48],
    [40.5, [8.5, 6, -9], [16.5, 1.3, -15.8], 46],
    [41.4, [11, 9, -3], [4, 1, -20], 52],
    [42.1, [7, 6.5, -8], [0, 1.2, -23], 50],
    [42.7, [3.5, 5, -13], [-0.5, 1.5, -25], 52],
    [44, [8, 8, -8], [0, 1.6, -21], 52],
  ],
  overlay: (t) => (
    <>
      {t < 39.95 && <>
        <PassLine pts={[[17.6, -16.1], [10.5, -13], [5, -10.9]]} color="red" progress={out((t - 39.0) / 0.3)} time={t} />
        <PassLine pts={[[17.6, -16.9], [9, -21], [0.8, -24]]} color="red" progress={out((t - 39.15) / 0.3)} time={t} />
        <BlockX x={13} z={-14} age={t - 39.2} time={t} size={0.55} />
        <BlockX x={13} z={-19.2} age={t - 39.4} time={t} size={0.55} />
      </>}
      <PassLine pts={[[16.6, -16], [2.8, -19.4]]} color="green" progress={out((t - 41.05) / 0.45) * (t < 42.1 ? 1 : 0)} time={t} />
      <Label3D text="¡ROBO!" pos={[16.6, 3.6, -15.8]} h={0.8} age={t < 41.2 ? t - 40.05 : 0} border="#27ff8c" color="#27ff8c" />
      <Label3D text="¡GOOOL!" pos={[0, 4.4, -24]} h={1.05} age={t - 42.5} border="#ffc93c" color="#ffc93c" />
      <Confetti x={-1} z={-23} age={t - 42.5} />
    </>
  ),
};

// ── 12 · plan B: they escape, we all drop back ──
export const REWIND = [44, 45] as const;
const BLOCK: Record<string, [number, number]> = {b9: [0, 2], b8: [8, 8], b6: [-8, 8], b2: [10, 16], b3: [0, 17], b4: [-10, 16], b1: [0, 23]};
const drop = (x: number, z: number, id: string): Spec => mv([[46.1, x, z], [48.5, ...BLOCK[id]]], {ring: always('cyan')});
export const s12: Scene = {
  from: 44, to: 49,
  players: {
    b9: drop(3, -19, 'b9'), b8: drop(16.3, -14.9, 'b8'), b6: drop(5.4, -11.6, 'b6'), b2: drop(9, -0.2, 'b2'), b3: drop(0, 0.2, 'b3'), b4: drop(-9, -0.2, 'b4'), b1: at(0, 23),
    r3: at(17.8, -16.5, {kicks: [[45.45, 4.2, -10.6]]}),
    r10: mv([[45.4, 4.2, -10.6], [46.1, 3.2, -9], [49, 0, -5]]),
    r7: mv([[46, 9, -3], [49, 12, 2]]), r11: mv([[46, -9, -3], [49, -12, 2]]), r4: mv([[46, -17, -17], [49, -13, -8]]), r5: mv([[46, -3, -19], [49, -2, -13]]), r1: at(0, -24),
  },
  ball: [[44, 'r10'], [44.9, 'r3'], [45.45, 'r3'], [46.1, 'r10'], [49, 'r10']],
  cam: [[44, [4, 56, 40], [4, 0, -9], 50], [46, [2, 60, 44], [1, 0, -6], 50], [49, [0, 58, 52], [0, 0, 3], 50]],
  overlay: (t) => (
    <>
      <PassLine pts={[[17.4, -16.1], [4.6, -10.8]]} color="green" progress={out((t - 45.45) / 0.6) * (t < 46.8 ? 1 : 0)} time={t} />
      {Object.entries(BLOCK).filter(([id]) => id !== 'b1').map(([id, p]) => {
        const s = s12.players[id].k[0];
        return <Arrow key={id} pts={[[s[1], s[2]], [(s[1] + p[0]) / 2, (s[2] + p[1]) / 2], p]} progress={out((t - 46.1) / 1.6) * (t < 48.3 ? 1 : 0)} time={t} width={0.22} />;
      })}
      <PassLine pts={[[-8, 8], [0, 2], [8, 8], [-8, 8]]} color="cyan" progress={out((t - 48.3) / 0.6)} time={t} dashed={false} width={0.2} />
      <PassLine pts={[[-10, 16], [0, 17], [10, 16]]} color="cyan" progress={out((t - 48.4) / 0.5)} time={t} dashed={false} width={0.2} />
      <PassLine pts={[[-10, 16], [-8, 8]]} color="cyan" progress={out((t - 48.5) / 0.4)} time={t} dashed={false} width={0.2} />
      <PassLine pts={[[10, 16], [8, 8]]} color="cyan" progress={out((t - 48.5) / 0.4)} time={t} dashed={false} width={0.2} />
    </>
  ),
};

// ── 13 · summary ──
const TOGETHER = 51.5;
const up = (id: string, extra: Partial<Spec> = {}): Spec => mv([[TOGETHER + 0.2, ...BLOCK[id]], [53.8, BLOCK[id][0], BLOCK[id][1] - 9]], {ring: since(TOGETHER, 'cyan'), ...extra});
const gone = (t: number) => t >= 49.35 && t < TOGETHER;
export const s13: Scene = {
  from: 49, to: 54,
  players: {
    b9: up('b9'), b8: up('b8', {hide: gone}), b6: up('b6', {hide: gone}), b2: up('b2'), b3: up('b3'), b4: up('b4'), b1: at(0, 23),
    r10: at(0, -5), r7: at(12, 2), r11: at(-12, 2), r4: at(-13, -10), r5: at(-2, -14), r3: at(14, -13), r1: at(0, -24),
  },
  ball: [[49, 'r10']],
  chickens: [
    {id: 'b8', num: 8, from: 49.35, to: TOGETHER, cx: 8, cz: 8, r: 3.2, w: 4.4, ph: 0},
    {id: 'b6', num: 6, from: 49.35, to: TOGETHER, cx: -8, cz: 8, r: 3.2, w: -4.1, ph: 2},
  ],
  cam: [[49, [0, 46, 46], [0, 0, 5], 50], [51.5, [0, 38, 40], [0, 0, 6], 50], [54, [0, 46, 40], [0, 0, 1], 50]],
  overlay: (t) => {
    const k = out((t - TOGETHER - 0.2) / 1.9);
    const z = (id: string): [number, number] => [BLOCK[id][0], BLOCK[id][1] - 9 * Math.max(0, Math.min(1, (t - 51.7) / 2.1))];
    return t < TOGETHER ? null : (
      <>
        <PassLine pts={[z('b6'), z('b9'), z('b8'), z('b6')]} color="cyan" progress={out((t - TOGETHER) / 0.4)} time={t} dashed={false} width={0.22} />
        <PassLine pts={[z('b4'), z('b3'), z('b2')]} color="cyan" progress={out((t - TOGETHER) / 0.4)} time={t} dashed={false} width={0.22} />
        <PassLine pts={[z('b4'), z('b6')]} color="cyan" progress={1} time={t} dashed={false} width={0.22} />
        <PassLine pts={[z('b2'), z('b8')]} color="cyan" progress={1} time={t} dashed={false} width={0.22} />
        {k < 1 && ['b9', 'b8', 'b6', 'b3'].map((id) => <Arrow key={id} pts={[[BLOCK[id][0] + 1.8, BLOCK[id][1]], [BLOCK[id][0] + 1.8, BLOCK[id][1] - 9]]} progress={k} time={t} width={0.22} />)}
      </>
    );
  },
};

// ── 14 · the striker is the key ──
export const s14: Scene = {
  from: 54, to: 58,
  players: {
    b9: at(0, -17.5, {look: [0, -24], ring: always('gold'), anim: (t) => (t > 55.9 ? 'frozen' : null)}),
    r1: at(0, -24.5),
    b8: at(9, -6, {anim: always('frozen' as const)}), b6: at(-9, -6, {anim: always('frozen' as const)}), b2: at(10, 5, {anim: always('frozen' as const)}), b3: at(0, 6, {anim: always('frozen' as const)}), b4: at(-10, 5, {anim: always('frozen' as const)}), b1: at(0, 23, {anim: always('frozen' as const)}),
    r5: at(-7, -21), r3: at(12, -18), r4: at(-13, -18), r10: at(5, -10), r7: at(12, -1), r11: at(-12, -1),
  },
  ball: [[54, 'r1']],
  cam: [
    [54, [3.4, 2.2, -23], [0, 2.3, -17.5], 50],
    [55.8, [1.4, 3.1, -23.2], [0, 2.3, -17.5], 46],
    [57.2, [0, 30, -48], [0, 0, -4], 46],
    [58, [0, 33, -50], [0, 0, -3], 46],
  ],
  overlay: (t) => (
    <>
      <Spotlight x={0} z={-17.5} o={out((t - 54.1) / 0.6)} />
      <Label3D text="LA CLAVE" pos={[0, 4.25, -17.5]} h={0.34} age={t < 55.8 ? t - 54.6 : 0} />
    </>
  ),
};

// ── 15 · final shape ──
const F: Record<string, [number, number]> = {b1: [0, 22], b4: [-11, 13], b3: [0, 14], b2: [11, 13], b6: [-7.5, 3], b8: [7.5, 3], b9: [0, -7]};
export const s15: Scene = {
  from: 58, to: 61,
  players: {
    ...Object.fromEntries(Object.entries(F).map(([id, p]) => [id, at(p[0], p[1], {look: [p[0] * 0.8, 60], ring: always(id === 'b9' ? 'gold' : 'cyan'), anim: always('idle' as const)})])),
    r1: at(0, -24), r5: at(-2, -19), r3: at(12, -17), r4: at(-12, -17), r10: at(4, -13), r7: at(10, -14), r11: at(-9, -13),
  },
  ball: [[58, [0, -9]]],
  cam: [[58, [0, 66, 58], [0, 0, 3], 46], [61, [0, 60, 62], [0, 0, 4], 46]],
  overlay: (t) => (
    <>
      <PassLine pts={[F.b6, F.b9, F.b8, F.b6]} color="cyan" progress={out((t - 58.1) / 0.6)} time={t} dashed={false} width={0.2} />
      <PassLine pts={[F.b4, F.b3, F.b2]} color="cyan" progress={out((t - 58.1) / 0.6)} time={t} dashed={false} width={0.2} />
      <Label3D text="PORTERO" pos={[0, 6.4, 22]} h={2.9} age={t - 58.25} />
      <Label3D text="DEFENSA ×3" pos={[0, 6.4, 13.6]} h={2.9} age={t - 58.55} />
      <Label3D text="MEDIO ×2" pos={[0, 6.4, 3]} h={2.9} age={t - 58.85} />
      <Label3D text="DELANTERO" pos={[0, 6.4, -7]} h={2.9} age={t - 59.15} />
    </>
  ),
};
