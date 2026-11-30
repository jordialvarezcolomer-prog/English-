import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Look, Player, Pose, KITS, gait} from './Rig';
import {AdBoards, Ball, Crowd, Fan, Goal, Lights, Pitch, Rain} from './World';
import {Shell} from './Shell';
import {DressingRoom} from './Scenes4';
import {Stand, Floodlight, CornerFlag, Dugout, LedBoards, BigScreen} from './Stadium';
import {E, back, c01, camAt, kf, lerp, sm} from './events';

const BLUE: Partial<Look> = {kit: '#2D6CDF', shorts: '#FFFFFF', socks: '#2D6CDF'};
const SUIT = (skin: string, hair: string, hc: string): Look => ({skin, hair: hair as any, hairColor: hc, kit: '#1B1F2A', shorts: '#1B1F2A', socks: '#111'});
const Z = new THREE.Color('#fff');

/* ---------------- dressing room walk-out ---------------- */
export const DressScene: React.FC<{t: number}> = ({t}) => {
  const k = c01((t - 24.3) / 2.2);
  const cam = camAt(t, [[24.3, [2.2, 1.65, 3.6, -0.2, 1.3, -1.0, 52]], [25.2, [1.0, 1.6, 2.6, -0.3, 1.3, -0.4, 50]], [26.3, [0.3, 1.55, 1.2, 0, 1.4, 4.4, 56]]]);
  const mates = [KITS.shaw, KITS.fernandes, KITS.maguire, KITS.mate1, KITS.mate2];
  return (
    <Shell cam={cam} bg="#0C0C10" fog={['#0C0C10', 10, 26]} bloom={0.55}>
      <Lights amb={1.0} sun={1.3} sunPos={[0, 8, 2]} />
      <pointLight position={[0, 2.5, 0]} intensity={6} color="#FFE9D0" />
      <DressingRoom t={t} />
      {mates.map((l, i) => { const z = lerp(-1.1 + (i % 2) * 0.35, 2.6 + i * 0.6, sm(k)); const x = lerp(-1.8 + i * 0.9, -0.9 + i * 0.5, sm(k)); return <Player key={i} look={l} position={[x, 0, z]} rotY={k < 0.2 ? Math.PI / 5 : lerp(0.5, 0.0, sm(k))} pose={k < 0.2 ? {lean: 0.06, lSh: [0, 0.14], rSh: [0, 0.14]} : gait(t * 5.6 + i, 0.5, 0.06)} face={{mouth: 0.05, brow: 0.3}} />; })}
    </Shell>
  );
};

/* ---------------- tunnel + pitch edge: Luke Shaw gag ---------------- */
const Leaf: React.FC<{t: number}> = ({t}) => { const k = c01((t - 29.1) / 1.0); return k > 0 && k < 1 ? <group position={[lerp(2.4, -2.4, k), 0.18 + 0.12 * Math.sin(k * 12), 13.8 + 0.2 * Math.sin(k * 9)]} rotation={[k * 9, k * 7, k * 5]}><mesh><boxGeometry args={[0.16, 0.012, 0.1]} /><meshStandardMaterial color="#6DBE45" roughness={0.9} /></mesh><mesh position={[0.09, 0, 0]}><boxGeometry args={[0.04, 0.008, 0.01]} /><meshStandardMaterial color="#8A6A2A" /></mesh></group> : null; };
const Stretcher: React.FC<{x: number; z: number}> = ({x, z}) => (
  <group position={[x, 0, z]}>
    <mesh position={[0, 0.72, 0]} castShadow><boxGeometry args={[2.1, 0.05, 0.64]} /><meshStandardMaterial color="#1F5FBF" roughness={0.6} /></mesh>
    <mesh position={[0, 0.755, 0]}><boxGeometry args={[2.0, 0.03, 0.56]} /><meshStandardMaterial color="#2C7BE5" roughness={0.8} /></mesh>
    {[-1, 1].map((s) => <mesh key={s} position={[0, 0.74, s * 0.33]}><boxGeometry args={[2.2, 0.04, 0.03]} /><meshStandardMaterial color="#B8BDC8" metalness={0.8} roughness={0.3} /></mesh>)}
    {[-1, 1].map((e) => [-1, 1].map((s) => <group key={`${e}${s}`} position={[e * 0.8, 0.36, s * 0.3]}><mesh><cylinderGeometry args={[0.022, 0.022, 0.72, 8]} /><meshStandardMaterial color="#B8BDC8" metalness={0.8} roughness={0.3} /></mesh><mesh position={[0, -0.34, 0]}><sphereGeometry args={[0.04, 8, 8]} /><meshStandardMaterial color="#111" /></mesh></group>))}
    {[-1, 1].map((e) => <mesh key={e} position={[e * 1.28, 0.78, 0]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.022, 0.022, 0.4, 8]} /><meshStandardMaterial color="#222" /></mesh>)}
    {[-1, 1].map((e) => <mesh key={`h${e}`} position={[e * 1.18, 0.78, 0]}><boxGeometry args={[0.04, 0.03, 0.66]} /><meshStandardMaterial color="#222" /></mesh>)}
    <mesh position={[0, 0.76, 0.33]}><boxGeometry args={[0.5, 0.02, 0.01]} /><meshStandardMaterial color="#fff" /></mesh>
  </group>
);
export const ShawScene: React.FC<{t: number}> = ({t}) => {
  const brick = useMemo(() => labelTex('brick', (c, w, h) => { c.fillStyle = '#3A0D14'; c.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 24) for (let x = (y / 24) % 2 ? 0 : 24; x < w; x += 48) { c.fillStyle = `rgb(${130 + random(`b${x}${y}`) * 50},${28 + random(`c${x}${y}`) * 16},${40 + random(`d${x}${y}`) * 16})`; c.fillRect(x + 2, y + 2, 44, 20); } }, 512, 512), []);
  const bt = useMemo(() => { const x = brick.clone(); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.set(10, 1.6); x.needsUpdate = true; return x; }, [brick]);
  const sign = useMemo(() => labelTex('tsign', (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFD84A'; c.font = '900 64px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('THEATRE OF DREAMS', w / 2, 90); }, 1024, 128), []);
  const sz = kf(t, [[26.3, 3.5], [28.0, 13.5], [29.4, 14.2]]);
  const run = t < 29.0, down = t > E.hamstring;
  const collapse = c01((t - E.hamstring) / 0.5), lift = sm(c01((t - 31.2) / 0.55));
  const sx = t < 31.3 ? kf(t, [[30.5, 9], [31.3, 0]]) : -sm(c01((t - 32.0) / 1.8)) * 8;
  const strZ = 13.2, groundZ = 14.6;
  const shawPos: [number, number, number] = [lerp(0, sx + 0.85, lift), lerp(0.2 * collapse, 0.9, lift), lerp(down ? groundZ : sz, strZ, lift)];
  const shawPose: Pose = down ? {roll: 1.45 * sm(collapse) * (1 - lift), pitch: -Math.PI / 2 * lift, hipY: 0, lHip: lerp(-0.5 * collapse, 0, lift), lKnee: lerp(1.2 * collapse, 0.1, lift), rSh: [lerp(-0.5, 0.2, lift), 0.6], lSh: [lerp(-0.5, 0.2, lift), 0.6], lEl: lerp(0.3, 0.2, lift), rEl: 0.2} : (run ? gait(t * 7.5, 0.85, 0.14) : {...gait(t * 3.5, 0.25, 0.04), lSh: [0, 0.1], rSh: [0, 0.1]});
  const cam = camAt(t, [[26.3, [0, 1.75, -4.8, 0, 1.3, 8, 50]], [27.5, [-1.2, 1.5, 9.6, 0, 1.25, 14, 44]], [28.6, [2.2, 1.7, 8.4, 0, 1.0, 14, 40]], [29.2, [1.8, 0.45, 17.4, 0, 0.3, 14.2, 34]], [30.3, [1.8, 0.45, 17.4, 0, 0.3, 14.2, 34]], [30.7, [3.6, 1.5, 19.5, 0, 0.6, 14, 42]], [31.6, [3.0, 1.7, 19.2, 0, 0.9, 13.9, 42]], [32.4, [-1.0, 1.6, 19.5, -1.5, 0.9, 13.6, 42]], [33.7, [-6.5, 1.8, 19.5, -6.5, 0.9, 13.4, 44]]]);
  const mates = [KITS.fernandes, KITS.maguire, KITS.mate1];
  const medicLook = (skin: string) => ({skin, hair: 'short' as const, hairColor: '#222', kit: '#FFD400', shorts: '#1A1A1A', socks: '#1A1A1A', trim: '#111', num: '+', name: 'MEDICAL', build: 1.02});
  const moving = t > 32.0;
  return (
    <Shell cam={cam} bg="#9DB2CC" fog={['#9DB2CC', 40, 150]} bloom={0.6}>
      <Lights amb={0.75} sun={2.7} sunPos={[10, 18, 4]} warm />
      <group position={[0, 0, 65.5]}><Pitch /></group>
      <Stand w={34} rows={14} position={[-40, 0, 40]} rotY={Math.PI / 2} seed="sa" roof /><Stand w={34} rows={14} position={[40, 0, 40]} rotY={-Math.PI / 2} seed="sb" roof />
      <Stand w={20} rows={12} position={[0, 0, 124]} rotY={Math.PI} seed="sc" roof />
      <LedBoards len={54} position={[-31, 0, 12.5]} rotY={0} t={t} /><LedBoards len={54} position={[31, 0, 12.5]} rotY={0} t={t} />
      <Floodlight position={[-36, 0, 18]} /><Floodlight position={[36, 0, 18]} /><CornerFlag position={[-34, 0, 14]} /><CornerFlag position={[34, 0, 14]} />
      <Dugout position={[-17, 0, 15.6]} rotY={0} /><Dugout position={[17, 0, 15.6]} rotY={0} />
      <mesh position={[0, 1.6, 0]}><boxGeometry args={[0.2, 3.2, 26]} /><meshStandardMaterial color="#000" /></mesh>
      {[-2.3, 2.3].map((x) => <mesh key={x} position={[x, 1.6, 0]}><boxGeometry args={[0.1, 3.2, 26]} /><meshStandardMaterial map={bt} roughness={0.9} side={THREE.DoubleSide} /></mesh>)}
      <mesh position={[0, 3.2, 0]}><boxGeometry args={[4.6, 0.1, 26]} /><meshStandardMaterial color="#181818" /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]} receiveShadow><planeGeometry args={[4.4, 26]} /><meshStandardMaterial color="#1E1E22" roughness={0.25} metalness={0.5} /></mesh>
      {[-10, -6, -2, 2, 6, 10].map((z) => <mesh key={z} position={[0, 3.05, z]}><boxGeometry args={[3.6, 0.05, 0.3]} /><meshStandardMaterial color="#fff" emissive="#FFF4D8" emissiveIntensity={3} /></mesh>)}
      <mesh position={[0, 3.55, 13.1]}><planeGeometry args={[4.6, 0.58]} /><meshBasicMaterial map={sign} toneMapped={false} /></mesh>
      {mates.map((l, i) => <Player key={i} look={l} position={[(i - 1) * 0.8, 0, Math.min(kf(t, [[26.3, 1.2 - i * 1.4], [28.0, 11.5 - i * 1.4]]), 12.2 - i * 1.0)]} pose={t < 28.2 ? gait(t * 7.5 + i * 1.7, 0.8, 0.14) : {lean: 0.05, headTurn: 0.5}} face={{mouth: 0.05}} />)}
      <Player look={KITS.shaw} position={shawPos} rotY={Math.PI / 2 * lift} pose={shawPose} face={{mouth: down ? 0.85 : 0.15, brow: down ? 1 : 0, eye: down ? 0.6 : 1, sweat: down ? 1 : 0}} />
      <Leaf t={t} />
      {t > 30.6 && <Stretcher x={sx} z={strZ} />}
      {t > 30.6 && [-1, 1].map((s) => <Player key={s} look={medicLook(s > 0 ? '#E0B08C' : '#7A4E32')} position={[sx + s * 1.62, 0, strZ]} rotY={-Math.PI / 2} pose={{...(moving || t < 31.3 ? gait(t * 9 + (s > 0 ? 0 : 3), 0.5, 0.05) : {}), lSh: [s > 0 ? -0.35 : 0.5, 0.1], rSh: [s > 0 ? -0.35 : 0.5, 0.1], lEl: 0.25, rEl: 0.25, fistL: 1, fistR: 1}} face={{mouth: 0.15, brow: 0.5}} />)}
    </Shell>
  );
};
