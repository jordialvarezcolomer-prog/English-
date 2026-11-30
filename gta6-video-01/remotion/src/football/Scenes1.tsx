import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Player, Pose, KITS, gait} from './Rig';
import {AdBoards, Ball, Crowd, Fan, Goal, Lights, Pitch, Rain, Seat, SignBoard} from './World';
import {Shell} from './Shell';
import {HookRoom} from './Scenes4';
import {Stand} from './Stadium';
import {E, back, c01, camAt, kf, lerp, sm, shotCam} from './events';

const hand = (t: number, a: number, b: number): Pose => ({lSh: [-1.1 - 0.05 * Math.sin(t * 7), 0.15], lEl: 2.25, rSh: [-1.1 - 0.05 * Math.sin(t * 7 + 1), 0.15], rEl: 2.25, lean: 0.18, headNod: 0.3});

/* ---------------- HOOK: exterior push-in, scoreboard glitch, three facepalming fans + banner ---------------- */
const Facade = () => {
  const tx = useMemo(() => labelTex('facade', (c, w, h) => { c.fillStyle = '#7A0F20'; c.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 46) { c.fillStyle = y % 92 ? '#8E1226' : '#6A0C1B'; c.fillRect(0, y, w, 40); } for (let x = 0; x < w; x += 64) for (let y = 30; y < h; y += 92) { c.fillStyle = random(`w${x}${y}`) > 0.35 ? '#FFD98A' : '#2A1A1E'; c.fillRect(x + 10, y, 36, 40); } }, 1024, 512), []);
  return <mesh position={[0, 7, 0]}><boxGeometry args={[64, 14, 12]} /><meshStandardMaterial map={tx} roughness={0.8} /></mesh>;
};
const Scoreboard: React.FC<{t: number}> = ({t}) => {
  const A = useMemo(() => labelTex('sbA', (c, w, h) => { c.fillStyle = '#0A0A10'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFD84A'; c.font = '900 86px Arial Black, DejaVu Sans, sans-serif'; c.textAlign = 'center'; c.fillText('THEATRE OF DREAMS', w / 2, 128); c.strokeStyle = '#C8102E'; c.lineWidth = 10; c.strokeRect(8, 8, w - 16, h - 16); }, 1024, 192), []);
  const B = useMemo(() => labelTex('sbB', (c, w, h) => { c.fillStyle = '#0A0A10'; c.fillRect(0, 0, w, h); c.fillStyle = '#FF4B4B'; c.font = '900 92px Arial Black, DejaVu Sans, sans-serif'; c.textAlign = 'center'; c.fillText('THEATRE OF PAIN', w / 2, 128); c.strokeStyle = '#FF4B4B'; c.lineWidth = 10; c.strokeRect(8, 8, w - 16, h - 16); }, 1024, 192), []);
  const g = t > E.damnGame + 0.45 && t < E.damnGame + 1.1, pain = t > E.damnGame + 0.7, jit = g ? (random(`g${Math.floor(t * 30)}`) - 0.5) * 0.9 : 0;
  return <mesh position={[jit, 17.5, 6.2]}><planeGeometry args={[16 + (g ? random(`gg${Math.floor(t * 30)}`) * 2 : 0), 3]} /><meshBasicMaterial map={g && random(`gf${Math.floor(t * 30)}`) > 0.5 ? A : pain ? B : A} toneMapped={false} /></mesh>;
};
const Pylon: React.FC<{x: number}> = ({x}) => <group position={[x, 0, 4]}><mesh position={[0, 12, 0]}><cylinderGeometry args={[0.35, 0.5, 24, 8]} /><meshStandardMaterial color="#555" /></mesh><mesh position={[0, 24.5, 0]}><boxGeometry args={[4, 2.2, 0.6]} /><meshStandardMaterial color="#fff" emissive="#FFF4D0" emissiveIntensity={3} /></mesh></group>;
export const HookScene: React.FC<{t: number}> = ({t}) => {
  if (t < 3.0) return <HookRoom t={t} />;
  const cam = shotCam(t, [
    {from: 3.0, a: [0, 0.9, 7.5, 0, 2.6, -2, 60], b: [0, 1.6, 6.2, 0, 2.9, -2, 52]},
    {from: 4.3, a: [0.2, 2.0, 8.6, 0, 2.1, 0, 38], b: [0, 1.9, 7.4, 0, 2.0, 0, 38]},
    {from: 5.9, a: [-0.9, 1.45, 3.2, -0.2, 1.5, 0, 36], b: [-0.6, 1.5, 2.6, 0, 1.5, 0, 34]},
    {from: 6.9, a: [1.4, 1.5, 3.4, 0.4, 1.5, 0, 34], b: [1.0, 1.55, 2.8, 0.2, 1.55, 0, 32]},
    {from: 7.6, a: [0, 2.0, 9.2, 0, 2.0, 0, 40], b: [0, 1.9, 7.6, 0, 2.0, 0, 38]},
  ], E.hookEnd);
  const bt = c01((t - 4.4) / 0.55), by = lerp(8, 3.05, back(bt)), shake = t < 4.3 ? Math.sin(t * 70) * 0.05 : 0;
  const cupK = c01((t - 5.0) / 1.3), cupPos: [number, number, number] = [lerp(1.0, -1.8, cupK), 1.9 + 3.2 * cupK - 5.5 * cupK * cupK + 0.5, lerp(0.2, 3.4, cupK)];
  const fansDef = [[-1.0, 'short', '#E6B793'], [0, 'buzz', '#8A5A3A'], [1.0, 'short', '#F0CDB0']] as const;
  const pose = (i: number): Pose => i === 0 ? {lSh: [-1.1, 0.15], rSh: [-1.1 - 0.05 * Math.sin(t * 7), 0.15], lEl: 2.25, rEl: 2.25, lean: 0.18, headNod: 0.3, fistL: 0.2, fistR: 0.2} : i === 1 ? {lSh: [-2.7 + 0.25 * Math.sin(t * 9), 0.35], rSh: [-2.7 - 0.25 * Math.sin(t * 9), 0.35], lEl: 0.2, rEl: 0.2, lean: -0.1 + 0.05 * Math.sin(t * 9), headNod: -0.3, fistL: 1, fistR: 1} : {lSh: [-0.5, 0.2], rSh: [t > 5.0 && t < 5.6 ? -2.9 + 3.2 * c01((t - 5.3) / 0.3) : -0.6, 0.2], lEl: 2.2, rEl: t > 5.0 && t < 5.6 ? 0.3 : 1.6, lean: t > 5.4 ? 0.2 : -0.1, headNod: 0.25, fistL: 0.3, fistR: 1};
  return (
    <Shell cam={[cam[0] + shake, ...cam.slice(1)]} bg="#2C3038" fog={['#2C3038', 10, 44]} bloom={0.55}>
      <Lights amb={0.55} sun={1.6} />
      <Stand w={14} rows={11} position={[0, -0.6, -2.2]} seed="hk" mood="jeer" t={t} thrown={36} />
      {fansDef.map(([x, hair, skin], i) => <Fan key={i} position={[x, 0, 0]} look={{hair: hair as any, skin: skin as string}} face={i === 1 ? {mouth: 0.9, brow: -0.9, eye: 1.1} : {mouth: 0.15 + 0.1 * Math.sin(t * 3 + i), brow: -0.8, eye: 0.55}} pose={pose(i)} />)}
      {fansDef.map(([x], i) => <Seat key={i} position={[x, 0, -0.1]} />)}
      <group position={[0, by, 0.4]} rotation={[0, 0, 0.02 * Math.sin(t * 5)]}>
        <SignBoard id="banner" text={['CAN UNITED WIN', 'A DAMN GAME?']} w={2.5} h={1.0} position={[0, 0, 0]} stick={false} bg="#FFE23A" fg="#DA291C" />
        {[-1.2, 1.2].map((x) => <mesh key={x} position={[x, 1.6, 0]}><cylinderGeometry args={[0.01, 0.01, 3.2, 6]} /><meshBasicMaterial color="#ddd" /></mesh>)}
      </group>
      {t > 5.0 && t < 6.4 && <mesh position={cupPos} rotation={[cupK * 9, cupK * 5, 0]}><cylinderGeometry args={[0.05, 0.036, 0.13, 10]} /><meshStandardMaterial color="#F4F4F4" /></mesh>}
      <Rain t={t} n={120} area={[8, 8, 6]} center={[0, 4, 1]} />
    </Shell>
  );
};

/* ---------------- S1a: balance scale, tiny stadium vs one benchwarmer ---------------- */
const MiniStadium = () => (
  <group>
    <mesh position={[0, 0.06, 0]}><boxGeometry args={[0.9, 0.1, 0.6]} /><meshStandardMaterial color="#2E8B3A" /></mesh>
    {[[-0.5, 0, 0.1], [0.5, 0, 0.1]].map(([x], i) => <mesh key={i} position={[x as number, 0.18, 0]}><boxGeometry args={[0.1, 0.3, 0.6]} /><meshStandardMaterial color="#C8102E" /></mesh>)}
    <mesh position={[0, 0.2, -0.34]}><boxGeometry args={[0.9, 0.3, 0.08]} /><meshStandardMaterial color="#9E0B22" /></mesh>
    <mesh position={[0.4, 0.5, 0.2]}><cylinderGeometry args={[0.012, 0.012, 0.5, 6]} /><meshStandardMaterial color="#ccc" /></mesh>
    <mesh position={[0.46, 0.68, 0.2]}><planeGeometry args={[0.1, 0.07]} /><meshBasicMaterial color="#fff" side={THREE.DoubleSide} /></mesh>
  </group>
);
export const BenchScene: React.FC<{t: number}> = ({t}) => {
  const tilt = kf(t, [[E.dropping, 0], [E.bench - 0.2, 0.0], [E.bench + 0.5, 0.34]]) + 0.02 * Math.sin(t * 4);
  const pan = ({y}: {y: number}) => y;
  const tag = useMemo(() => labelTex('tag', (c, w, h) => { c.fillStyle = '#FFE23A'; c.fillRect(0, 0, w, h); c.fillStyle = '#111'; c.textAlign = 'center'; c.font = '900 120px Arial Black, DejaVu Sans'; c.fillText('£££££', w / 2, 140); }, 512, 200), []);
  const lab = useMemo(() => labelTex('lab', (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.fillStyle = '#C8102E'; c.textAlign = 'center'; c.font = '900 110px Arial Black, DejaVu Sans'; c.fillText('£', w / 2, 140); }, 512, 200), []);
  const cam = shotCam(t, [{from: 8.3, a: [0, 1.8, 5.8, 0, 1.4, 0, 44], b: [0, 1.7, 4.6, 0, 1.4, 0, 42]}, {from: E.dropping + 0.4, a: [-2.4, 1.0, 3.0, -1.2, 1.0, 0, 40], b: [-2.0, 1.0, 2.6, -1.2, 1.0, 0, 38]}, {from: E.stadium, a: [-1.15, 1.25, 3.2, -1.15, 1.0, 0, 38], b: [-1.15, 1.2, 2.5, -1.15, 1.0, 0, 34]}, {from: E.bench - 0.3, a: [1.15, 1.2, 3.2, 1.15, 0.95, 0, 38], b: [1.15, 1.15, 2.3, 1.15, 0.95, 0, 32]}, {from: E.meanwhile - 0.4, a: [0, 1.8, 6.0, 0, 1.4, 0, 44], b: [0, 1.8, 4.6, 0, 1.4, 0, 42]}], 14.7);
  return (
    <Shell cam={cam} bg="#3A4258" fog={['#3A4258', 10, 30]} bloom={0.35}>
      <Lights amb={1.2} sun={3.2} sunPos={[3, 7, 5]} /><pointLight position={[0, 3, 3]} intensity={8} color="#FFF3D8" />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#2C7A38" roughness={0.9} /></mesh>
      <mesh position={[0, 1.2, 0]} castShadow><boxGeometry args={[0.1, 2.4, 0.1]} /><meshStandardMaterial color="#8A8F9B" metalness={0.6} roughness={0.35} /></mesh>
      <group position={[0, 2.4, 0]} rotation={[0, 0, tilt]}>
        <mesh castShadow><boxGeometry args={[2.8, 0.08, 0.1]} /><meshStandardMaterial color="#B8BDC8" metalness={0.7} roughness={0.3} /></mesh>
        <group position={[-1.3, 0, 0]} rotation={[0, 0, -tilt]}>
          <mesh position={[0, -1.1, 0]}><cylinderGeometry args={[0.02, 0.02, 1.1, 6]} /><meshStandardMaterial color="#aaa" /></mesh>
          <mesh position={[0, -1.7, 0]}><cylinderGeometry args={[0.55, 0.55, 0.05, 24]} /><meshStandardMaterial color="#C9CFDA" metalness={0.6} roughness={0.35} /></mesh>
          <group position={[0, -1.66, 0]} scale={0.8}><MiniStadium /><mesh position={[0, 0.85, 0]}><planeGeometry args={[0.6, 0.24]} /><meshBasicMaterial map={lab} /></mesh></group>
        </group>
        <group position={[1.3, 0, 0]} rotation={[0, 0, -tilt]}>
          <mesh position={[0, -1.1, 0]}><cylinderGeometry args={[0.02, 0.02, 1.1, 6]} /><meshStandardMaterial color="#aaa" /></mesh>
          <mesh position={[0, -1.7, 0]}><cylinderGeometry args={[0.55, 0.55, 0.05, 24]} /><meshStandardMaterial color="#C9CFDA" metalness={0.6} roughness={0.35} /></mesh>
          <Fan position={[0, -1.66, 0]} scale={0.42} seated look={{kit: '#1E1E24', hair: 'short', skin: '#E2B089'}} face={{mouth: 0.05, brow: 0.6, eye: 0.55}} pose={{lean: 0.12, headNod: 0.3, hipY: -0.42}} />
          <mesh position={[0, -0.9, 0.5]}><planeGeometry args={[0.7, 0.28]} /><meshBasicMaterial map={tag} /></mesh>
        </group>
      </group>
    </Shell>
  );
};

/* ---------------- S1b: the viral fan: clippers fail, afro grows ---------------- */
export const AfroFan: React.FC<{t: number; grow: number; cry?: boolean; position?: [number, number, number]; sign?: boolean; face?: any; pose?: Pose}> = ({t, grow, cry, position = [0, 0, 0], sign = true, face, pose}) => {
  const R = 0.16 + 0.26 * grow, H = 1.3 + R * 0.55, clumps = useMemo(() => Array.from({length: 46}).map((_, i) => { const u = random(`au${i}`), v = random(`av${i}`), th = u * 6.283, ph = Math.acos(1 - v * 1.7), r = 0.62 + random(`ar${i}`) * 0.42; return {x: Math.sin(ph) * Math.cos(th) * r, y: Math.cos(ph) * r * 1.12, z: Math.sin(ph) * Math.sin(th) * r * 0.9, s: 0.34 + random(`as${i}`) * 0.24}; }), []);
  const dk = ['#1E140E', '#241912', '#2B1E15', '#190F0A'];
  return (
    <group position={position}>
      <Fan position={[0, 0, 0]} look={{hair: 'bald', skin: '#D9A07A', beard: true, hairColor: '#2A1B12', kit: '#C8102E', glasses: true, iris: '#3A2A1A'}} face={face ?? {mouth: 0.2, brow: 0.3, eye: 0.9}} pose={{lSh: [-0.75, 0.42], rSh: [-0.75, 0.42], lEl: 1.5, rEl: 1.5, lean: 0.05, fistL: 0.9, fistR: 0.9, ...pose}} />
      <mesh position={[0, 0.94, 0.12]}><boxGeometry args={[0.46, 0.05, 0.2]} />{/* scarf */}<meshStandardMaterial color="#fff" /></mesh>
      <group position={[0, H, -0.04]}>
        {clumps.map((c, i) => <mesh key={i} position={[c.x * R, c.y * R, c.z * R]} castShadow><sphereGeometry args={[c.s * R, 14, 12]} /><meshStandardMaterial color={dk[i % 4]} roughness={1} /></mesh>)}
        <mesh castShadow><sphereGeometry args={[R * 0.85, 20, 16]} /><meshStandardMaterial color="#1A100B" roughness={1} /></mesh>
        {grow > 0.55 && <group position={[0, R * 1.18, 0]}><mesh position={[0, 0.02, 0]}><cylinderGeometry args={[0.15, 0.11, 0.06, 14]} /><meshStandardMaterial color="#7A5A32" roughness={1} /></mesh>{[0, 1, 2, 3, 4, 5].map((i) => <mesh key={i} position={[Math.cos(i) * 0.1, 0.05, Math.sin(i) * 0.1]} rotation={[0, i, 0.5]}><cylinderGeometry args={[0.006, 0.006, 0.12, 5]} /><meshStandardMaterial color="#8A6A3A" /></mesh>)}<mesh position={[0, 0.1, 0]}><sphereGeometry args={[0.06, 10, 8]} /><meshStandardMaterial color="#F4F4F4" roughness={0.9} /></mesh><group position={[0.03, 0.16 + 0.015 * Math.sin(t * 11), 0]} rotation={[0, 0, Math.sin(t * 11) * 0.2]}><mesh><sphereGeometry args={[0.06, 12, 10]} /><meshStandardMaterial color="#4DA3FF" /></mesh><mesh position={[0.05, 0.01, 0]} rotation={[0, 0, -1.57]}><coneGeometry args={[0.018, 0.05, 6]} /><meshStandardMaterial color="#FFB02E" /></mesh><mesh position={[-0.03, 0, 0.05]} rotation={[0.3, 0, Math.sin(t * 40) * 0.7]}><boxGeometry args={[0.07, 0.01, 0.05]} /><meshStandardMaterial color="#3A7FD0" /></mesh><mesh position={[0.012, 0.02, 0.05]}><sphereGeometry args={[0.008, 6, 6]} /><meshBasicMaterial color="#000" /></mesh></group><mesh position={[-0.13, 0.05, 0.04]}><sphereGeometry args={[0.07, 8, 8]} /><meshStandardMaterial color="#3CB44B" roughness={1} /></mesh><mesh position={[-0.17, 0.12, 0.04]} rotation={[0, 0, 0.4]}><boxGeometry args={[0.02, 0.1, 0.01]} /><meshStandardMaterial color="#5BD65B" /></mesh></group>}
      </group>
      {sign && <SignBoard id="nohaircut" text={['NO HAIRCUT', 'UNTIL 5 WINS']} w={1.3} h={0.82} position={[0, 0.7, 0.5]} rotation={[0, 0, 0.04 * Math.sin(t * 3)]} />}
      {cry && [-1, 1].map((s) => [0, 1, 2].map((k) => { const ph = ((t * 1.6 + k / 3 + (s > 0 ? 0.3 : 0)) % 1); return <mesh key={`${s}${k}`} position={[s * 0.05 + s * ph * 0.03, 1.2 - ph * 0.3, 0.2]} scale={[0.8, 1.4, 0.8]}><sphereGeometry args={[0.016, 8, 8]} /><meshStandardMaterial color="#6FC3FF" emissive="#3FA0FF" emissiveIntensity={0.8} transparent opacity={1 - ph * 0.6} /></mesh>; }))}
    </group>
  );
};
const Clippers: React.FC<{t: number}> = ({t}) => {
  const a = kf(t, [[E.cutHair - 0.6, 0], [E.cutHair + 0.3, 1], [E.cutHair + 1.2, 1], [E.cutHair + 1.6, 0.35]]);
  const buzz = t > E.cutHair + 0.3 && t < E.cutHair + 1.15, die = t > E.cutHair + 1.15;
  const drop = die ? sm(c01((t - E.cutHair - 1.2) / 0.35)) : 0;
  return (
    <group position={[lerp(1.6, 0.34, a) + (buzz ? Math.sin(t * 90) * 0.012 : 0), lerp(1.7, 1.9, a) - drop * 1.1, 0.35]} rotation={[0, 0, lerp(-0.3, -1.1, a) - drop * 0.8]}>
      <mesh castShadow><boxGeometry args={[0.1, 0.3, 0.07]} /><meshStandardMaterial color="#222" metalness={0.5} roughness={0.35} /></mesh>
      <mesh position={[0, -0.18, 0]}><boxGeometry args={[0.1, 0.06, 0.05]} /><meshStandardMaterial color="#C9CFDA" metalness={0.9} roughness={0.2} /></mesh>
      <mesh position={[0, 0.1, 0.04]}><sphereGeometry args={[0.014, 8, 8]} /><meshStandardMaterial color={buzz ? '#3CFF6A' : die ? '#FF3B30' : '#555'} emissive={buzz ? '#3CFF6A' : die ? '#FF3B30' : '#000'} emissiveIntensity={2.5} /></mesh>
      <mesh position={[0, 0.3, 0]}><cylinderGeometry args={[0.008, 0.008, 0.9, 6]} /><meshStandardMaterial color="#222" /></mesh>
      {die && drop < 0.2 && [0, 1, 2, 3].map((i) => <mesh key={i} position={[(i - 1.5) * 0.04, 0.12 + (t * 3 + i) % 0.3, 0.06]}><sphereGeometry args={[0.015, 6, 6]} /><meshBasicMaterial color="#999" transparent opacity={0.6} /></mesh>)}
    </group>
  );
};
export const FanScene: React.FC<{t: number}> = ({t}) => {
  const grow = kf(t, [[E.meanwhile, 0.15], [E.fiveRow, 0.5], [E.eco, 0.9], [E.head, 1]]);
  const cam = shotCam(t, [{from: 14.7, a: [-3, 1.8, 7.0, 0, 1.6, 0, 40], b: [-1.5, 1.7, 5.6, 0, 1.5, 0, 38]}, {from: E.fan, a: [0, 1.55, 3.6, 0, 1.35, 0, 36], b: [0, 1.6, 3.0, 0, 1.45, 0, 34]}, {from: E.cutHair - 0.5, a: [0.25, 1.9, 2.6, 0.2, 2.0, 0, 32], b: [0.25, 2.0, 2.2, 0.2, 2.1, 0, 30]}, {from: E.cutHair + 1.0, a: [0, 1.7, 2.4, 0, 1.5, 0, 36], b: [0, 1.6, 2.0, 0, 1.4, 0, 34]}, {from: E.fiveRow + 0.3, a: [0, 1.9, 4.8, 0, 2.0, 0, 40], b: [0, 2.2, 5.8, 0, 2.2, 0, 42]}, {from: E.eco - 0.2, a: [0.5, 3.0, 3.2, 0, 3.0, 0, 34], b: [0.3, 3.1, 2.8, 0, 3.1, 0, 32]}, {from: E.eco + 1.0, a: [0, 2.6, 8.2, 0, 2.4, 0, 44], b: [0, 2.6, 10.4, 0, 2.4, 0, 46]}], 24.3);
  return (
    <Shell cam={cam} bg="#242831" fog={['#242831', 9, 34]} bloom={0.4}>
      <Lights amb={0.55} sun={1.8} sunPos={[4, 9, 6]} />
      <Stand w={14} rows={8} position={[0, -1.0, -3.3]} seed="f1" mood="jeer" t={t} thrown={20} />
      <Seat position={[0, 0, -0.05]} />
      <AfroFan t={t} grow={grow} face={{mouth: t > E.cutHair + 1.2 && t < E.cutHair + 2.2 ? 0.3 : 0.1, brow: t > E.cutHair + 1.2 ? 1 : 0.2, eye: t > E.cutHair + 1.2 ? 0.7 : 0.9}} />
      {t > E.cutHair - 0.8 && t < E.cutHair + 2.4 && <Clippers t={t} />}
    </Shell>
  );
};
