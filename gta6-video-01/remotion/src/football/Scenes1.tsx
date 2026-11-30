import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Player, Pose, KITS, gait} from './Rig';
import {AdBoards, Ball, Crowd, Fan, Goal, Lights, Pitch, Rain, Seat, SignBoard} from './World';
import {Shell} from './Shell';
import {E, back, c01, camAt, kf, lerp, sm} from './events';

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
  const ext = t < 3.1;
  const cam = ext ? camAt(t, [[0, [0, 6.5, 62, 0, 14, 0, 38]], [3.1, [0, 13, 32, 0, 16.5, 6, 30]]]) : camAt(t, [[3.1, [0, 2.1, 8.4, 0, 2.5, 0, 38]], [E.hookEnd, [0, 2.0, 7.2, 0, 2.45, 0, 38]]]);
  const bt = c01((t - 4.1) / 0.55), by = lerp(8, 3.05, back(bt));
  const fans = [[-1.0, 'short', '#E6B793'], [0, 'buzz', '#8A5A3A'], [1.0, 'short', '#F0CDB0']] as const;
  return (
    <Shell cam={cam} bg={ext ? '#59606B' : '#2C3038'} fog={ext ? ['#5C636E', 40, 120] : ['#2C3038', 10, 40]} bloom={0.5}>
      <Lights amb={ext ? 0.55 : 0.5} sun={ext ? 1.2 : 1.6} shadow={!ext} />
      {ext ? (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[300, 300]} /><meshStandardMaterial color="#2A2F38" roughness={0.4} metalness={0.3} /></mesh>
          <Facade /><Scoreboard t={t} /><Pylon x={-28} /><Pylon x={28} />
          {Array.from({length: 7}).map((_, i) => <mesh key={i} position={[(i - 3) * 22 + (random(`cl${i}`) - 0.5) * 8, 42 + random(`cy${i}`) * 8, 10 - i * 4]} scale={[14 + random(`cs${i}`) * 8, 3.5, 7]}><sphereGeometry args={[1, 12, 8]} /><meshStandardMaterial color="#6E7480" roughness={1} /></mesh>)}
          <Rain t={t} n={420} area={[70, 40, 50]} center={[0, 20, 24]} />
        </group>
      ) : (
        <group>
          <Crowd w={12} rows={8} position={[0, -1.5, -2.5]} seed="hk" />
          {fans.map(([x, hair, skin], i) => <Fan key={i} position={[x, 0, 0]} look={{hair: hair as any, skin: skin as string}} face={{mouth: 0.15 + 0.1 * Math.sin(t * 3 + i), brow: -0.8, eye: 0.55}} pose={hand(t, i, 0)} />)}
          {fans.map(([x], i) => <Seat key={i} position={[x, 0, -0.1]} />)}
          <group position={[0, by, 0.4]} rotation={[0, 0, 0.02 * Math.sin(t * 5)]}>
            <SignBoard id="banner" text={['CAN UNITED WIN', 'A DAMN GAME?']} w={2.5} h={1.0} position={[0, 0, 0]} stick={false} bg="#FFE23A" fg="#C8102E" />
            {[-1.2, 1.2].map((x) => <mesh key={x} position={[x, 1.6, 0]}><cylinderGeometry args={[0.01, 0.01, 3.2, 6]} /><meshBasicMaterial color="#ddd" /></mesh>)}
          </group>
          <Rain t={t} n={120} area={[8, 8, 6]} center={[0, 4, 1]} />
        </group>
      )}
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
  const cam = camAt(t, [[8.3, [0, 1.9, 5.8, 0, 1.4, 0, 42]], [E.stadium, [-1.2, 1.2, 4.2, -1.2, 0.9, 0, 40]], [E.bench - 0.1, [1.2, 1.2, 4.2, 1.2, 0.8, 0, 40]], [E.meanwhile, [0, 1.9, 5.8, 0, 1.4, 0, 42]]]);
  return (
    <Shell cam={cam} bg="#1E2430" fog={['#1E2430', 8, 24]} bloom={0.35}>
      <Lights amb={0.7} sun={2.4} sunPos={[3, 7, 5]} />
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
  const hs = 0.22 + 0.2 * grow; const tall = 1 + 1.4 * grow;
  return (
    <group position={position}>
      <Fan position={[0, 0, 0]} look={{hair: 'bald', skin: '#D9A07A', beard: true, hairColor: '#2A1B12', kit: '#C8102E'}} face={face ?? {mouth: 0.2, brow: 0.3, eye: 0.8}} pose={{lSh: [-1.0, 0.45], rSh: [-1.0, 0.45], lEl: 1.4, rEl: 1.4, lean: 0.05, ...pose}} />
      <group position={[0, 1.3 + hs * tall * 0.92, -0.05]}>
        <mesh scale={[1, tall, 1]} castShadow><sphereGeometry args={[hs, 28, 22]} /><meshStandardMaterial color="#1E140E" roughness={1} /></mesh>
        {Array.from({length: 14}).map((_, i) => { const a = (i / 14) * 6.283, ph = random(`af${i}`); return <mesh key={i} position={[Math.cos(a) * hs * 0.85, (ph - 0.3) * hs * tall * 1.4, Math.sin(a) * hs * 0.85]} castShadow><sphereGeometry args={[hs * 0.38, 10, 8]} /><meshStandardMaterial color="#251912" roughness={1} /></mesh>; })}
        {grow > 0.5 && <group position={[0, hs * tall * 0.98, 0]}><mesh position={[0, 0.02, 0]}><cylinderGeometry args={[0.16, 0.12, 0.05, 12]} /><meshStandardMaterial color="#6B4A2A" /></mesh><mesh position={[0, 0.14 + 0.03 * Math.sin(t * 9), 0]}><sphereGeometry args={[0.055, 10, 8]} /><meshStandardMaterial color="#4DA3FF" /></mesh><mesh position={[0.06, 0.15 + 0.03 * Math.sin(t * 9), 0]} rotation={[0, 0, -1.57]}><coneGeometry args={[0.02, 0.05, 6]} /><meshStandardMaterial color="#FFB02E" /></mesh><mesh position={[-0.12, 0.08, 0.05]}><sphereGeometry args={[0.07, 8, 8]} /><meshStandardMaterial color="#3CB44B" /></mesh></group>}
      </group>
      {sign && <SignBoard id="nohaircut" text={['NO HAIRCUT', 'UNTIL 5 WINS']} w={1.3} h={0.82} position={[0, 0.66, 0.46]} rotation={[0, 0, 0.04 * Math.sin(t * 3)]} />}
      {cry && [-1, 1].map((s) => [0, 1, 2].map((k) => { const ph = ((t * 1.6 + k / 3 + (s > 0 ? 0.3 : 0)) % 1); return <mesh key={`${s}${k}`} position={[s * 0.06 + s * ph * 0.05, 1.22 - ph * 0.28, 0.2]}><sphereGeometry args={[0.018, 8, 8]} /><meshStandardMaterial color="#6FC3FF" emissive="#3FA0FF" emissiveIntensity={0.8} transparent opacity={1 - ph * 0.6} /></mesh>; }))}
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
  const cam = camAt(t, [[E.meanwhile, [0, 1.7, 5.6, 0, 1.4, 0, 38]], [E.fan, [0, 1.6, 3.8, 0, 1.35, 0, 36]], [E.cutHair - 0.3, [0.2, 1.7, 3.0, 0.2, 1.75, 0, 34]], [E.fiveRow, [0, 1.6, 4.2, 0, 1.7, 0, 38]], [E.eco, [0, 2.6, 7.2, 0, 2.2, 0, 40]], [E.head, [0, 2.4, 8.2, 0, 2.4, 0, 42]]]);
  return (
    <Shell cam={cam} bg="#242831" fog={['#242831', 9, 34]} bloom={0.4}>
      <Lights amb={0.55} sun={1.8} sunPos={[4, 9, 6]} />
      <Crowd w={14} rows={8} position={[0, -1.0, -3.3]} seed="f1" />
      <Seat position={[0, 0, -0.05]} />
      <AfroFan t={t} grow={grow} face={{mouth: t > E.cutHair + 1.2 && t < E.cutHair + 2.2 ? 0.3 : 0.1, brow: t > E.cutHair + 1.2 ? 1 : 0.2, eye: t > E.cutHair + 1.2 ? 0.7 : 0.9}} />
      {t > E.cutHair - 0.8 && t < E.cutHair + 2.4 && <Clippers t={t} />}
    </Shell>
  );
};
