import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Look, Player, Pose, KITS, gait} from './Rig';
import {AdBoards, Ball, Crowd, Fan, Goal, Lights, Pitch, Rain} from './World';
import {Shell} from './Shell';
import {E, back, c01, camAt, kf, lerp, sm} from './events';

const BLUE: Partial<Look> = {kit: '#2D6CDF', shorts: '#FFFFFF', socks: '#2D6CDF'};
const SUIT = (skin: string, hair: string, hc: string): Look => ({skin, hair: hair as any, hairColor: hc, kit: '#1B1F2A', shorts: '#1B1F2A', socks: '#111'});
const Z = new THREE.Color('#fff');

/* ---------------- dressing room ---------------- */
const Lockers: React.FC = () => {
  const nums = useMemo(() => labelTex('lk', (c, w, h) => { c.fillStyle = '#16161A'; c.fillRect(0, 0, w, h); c.fillStyle = '#C8102E'; c.fillRect(0, 0, w, 30); c.fillStyle = '#fff'; c.font = '900 120px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('10', w / 2, 220); }, 256, 256), []);
  return <group>{Array.from({length: 9}).map((_, i) => (
    <group key={i} position={[-3.4, 1.1, -5 + i * 1.05]}>
      <mesh castShadow><boxGeometry args={[0.7, 2.2, 0.95]} /><meshStandardMaterial color={i % 2 ? '#B30F28' : '#C8102E'} roughness={0.25} metalness={0.5} /></mesh>
      <mesh position={[0.36, 0.2, 0]}><boxGeometry args={[0.02, 1.7, 0.85]} /><meshStandardMaterial color="#14141A" roughness={0.3} metalness={0.6} /></mesh>
      <mesh position={[0.375, 0.9, 0]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[0.4, 0.4]} /><meshBasicMaterial map={nums} /></mesh>
    </group>))}</group>;
};
export const DressScene: React.FC<{t: number}> = ({t}) => {
  const k = c01((t - 24.3) / 2.2);
  const board = useMemo(() => labelTex('wb', (c, w, h) => { c.fillStyle = '#F4F4F2'; c.fillRect(0, 0, w, h); c.strokeStyle = '#C8102E'; c.lineWidth = 8; c.strokeRect(6, 6, w - 12, h - 12); c.fillStyle = '#2E7D32'; c.fillRect(40, 70, w - 80, h - 110); c.strokeStyle = '#fff'; c.lineWidth = 4; c.strokeRect(50, 80, w - 100, h - 130); c.fillStyle = '#C8102E'; c.font = '900 46px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('TACTICS', w / 2, 50); c.strokeStyle = '#111'; c.lineWidth = 6; for (const [x, y] of [[160, 200], [340, 200], [250, 320]]) { c.beginPath(); c.moveTo(x - 14, y - 14); c.lineTo(x + 14, y + 14); c.moveTo(x + 14, y - 14); c.lineTo(x - 14, y + 14); c.stroke(); } c.beginPath(); c.moveTo(160, 200); c.lineTo(330, 200); c.lineTo(260, 300); c.setLineDash([12, 10]); c.stroke(); c.font = '900 34px Arial Black, DejaVu Sans'; c.fillStyle = '#111'; c.fillText('PASS SIDEWAYS', w / 2, h - 22); }, 512, 400), []);
  const cam = camAt(t, [[24.3, [2.4, 1.7, -7.6, -1.5, 1.3, 0, 54]], [26.4, [1.2, 1.7, -3.4, -1.2, 1.3, 3, 54]]]);
  const mates = [KITS.shaw, KITS.fernandes, KITS.maguire, KITS.mate1];
  return (
    <Shell cam={cam} bg="#1A1A1F" fog={['#1A1A1F', 10, 28]} bloom={0.55}>
      <Lights amb={1.1} sun={1.4} sunPos={[0, 8, -2]} shadow />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[9, 18]} /><meshStandardMaterial color="#17171C" roughness={0.12} metalness={0.7} /></mesh>
      <mesh position={[0, 1.6, 4.6]}><boxGeometry args={[9, 3.2, 0.2]} /><meshStandardMaterial color="#201014" /></mesh>
      <mesh position={[3.8, 1.6, 0]}><boxGeometry args={[0.2, 3.2, 18]} /><meshStandardMaterial color="#201014" /></mesh>
      <mesh position={[-4.0, 1.6, 0]}><boxGeometry args={[0.2, 3.2, 18]} /><meshStandardMaterial color="#26161A" /></mesh>
      <mesh position={[0, 3.2, 0]}><boxGeometry args={[9, 0.2, 18]} /><meshStandardMaterial color="#111" /></mesh>
      {[-5, -1, 3].map((z) => <mesh key={z} position={[0, 3.05, z]}><boxGeometry args={[2.6, 0.06, 0.5]} /><meshStandardMaterial color="#fff" emissive="#FFF6E0" emissiveIntensity={3.2} /></mesh>)}
      <mesh position={[3.65, 1.7, -1.5]} rotation={[0, -Math.PI / 2, 0]}><planeGeometry args={[2.6, 2.0]} /><meshStandardMaterial map={board} roughness={0.2} /></mesh>
      <Lockers />
      {[-5, -2, 1].map((z) => <mesh key={z} position={[-2.6, 0.25, z + 0.5]} castShadow><boxGeometry args={[0.45, 0.5, 2.4]} /><meshStandardMaterial color="#222" roughness={0.4} /></mesh>)}
      <mesh position={[0, 1.4, 4.45]}><planeGeometry args={[2.2, 2.8]} /><meshBasicMaterial color="#DFF1FF" /></mesh>
      {mates.map((l, i) => <Player key={i} look={l} position={[-1.4 + i * 0.9, 0, lerp(-3.4 + i * 0.3, 1.5 + i * 0.4, sm(k))]} rotY={0} pose={k < 0.25 ? {lean: 0.05} : gait(t * 6 + i, 0.55, 0.06)} face={{mouth: 0.05, brow: 0.2}} />)}
    </Shell>
  );
};

/* ---------------- tunnel + pitch edge: Luke Shaw gag ---------------- */
const Leaf: React.FC<{t: number}> = ({t}) => { const k = c01((t - 29.1) / 1.0); return k > 0 && k < 1 ? <mesh position={[lerp(2.4, -2.4, k), 0.18 + 0.12 * Math.sin(k * 12), 13.8 + 0.2 * Math.sin(k * 9)]} rotation={[k * 9, k * 7, k * 5]}><boxGeometry args={[0.16, 0.01, 0.1]} /><meshStandardMaterial color="#6DBE45" /></mesh> : null; };
export const ShawScene: React.FC<{t: number}> = ({t}) => {
  const brick = useMemo(() => labelTex('brick', (c, w, h) => { c.fillStyle = '#4A1018'; c.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 24) for (let x = (y / 24) % 2 ? 0 : 24; x < w; x += 48) { c.fillStyle = `rgb(${130 + random(`b${x}${y}`) * 50},${28 + random(`c${x}${y}`) * 16},${40 + random(`d${x}${y}`) * 16})`; c.fillRect(x + 2, y + 2, 44, 20); } }, 512, 512), []);
  const bt = useMemo(() => { const x = brick.clone(); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.set(10, 1.6); x.needsUpdate = true; return x; }, [brick]);
  const sign = useMemo(() => labelTex('tsign', (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFD84A'; c.font = '900 64px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('THEATRE OF DREAMS', w / 2, 90); }, 1024, 128), []);
  const sz = kf(t, [[26.3, 3.5], [28.0, 13.5], [29.4, 14.2]]), run = t < 29.0, collapse = c01((t - E.hamstring) / 0.5), onStr = t > 31.45;
  const strX = kf(t, [[30.8, -7], [31.45, 0.6], [33.6, 0.6]]) + (t > 32.0 ? -sm(c01((t - 32.0) / 1.6)) * 7 : 0), strZ = 14.2;
  const sh: Pose = run ? gait(t * 7.5, 0.85, 0.14) : t < E.hamstring ? {...gait(t * 3.5, 0.25, 0.04), lSh: [0, 0.1], rSh: [0, 0.1]} : {};
  const cam = camAt(t, [[26.3, [0, 1.75, -4.8, 0, 1.3, 8, 50]], [27.5, [-1.2, 1.5, 9.6, 0, 1.25, 14, 44]], [28.6, [2.2, 1.7, 8.4, 0, 1.0, 14, 40]], [29.2, [1.8, 0.45, 17.4, 0, 0.3, 14.2, 34]], [30.3, [1.8, 0.45, 17.4, 0, 0.3, 14.2, 34]], [30.6, [3.2, 1.5, 17.8, 0, 0.6, 14.2, 42]], [31.6, [4.6, 2.2, 17.4, 0.3, 0.8, 14.2, 44]], [33.5, [4.6, 2.4, 18.4, -1, 0.9, 14, 46]]]);
  const mates = [KITS.fernandes, KITS.maguire, KITS.mate1];
  return (
    <Shell cam={cam} bg="#8EA0B8" fog={['#8EA0B8', 24, 90]} bloom={0.6}>
      <Lights amb={0.7} sun={2.6} sunPos={[8, 16, 4]} warm />
      <group position={[0, 0, 64]}><Pitch /></group>
      <mesh position={[0, 1.6, 0]}><boxGeometry args={[0.2, 3.2, 26]} /><meshStandardMaterial color="#000" /></mesh>
      {[-2.3, 2.3].map((x) => <mesh key={x} position={[x, 1.6, 0]} rotation={[0, 0, 0]}><boxGeometry args={[0.1, 3.2, 26]} /><meshStandardMaterial map={bt} roughness={0.9} side={THREE.DoubleSide} /></mesh>)}
      <mesh position={[0, 3.2, 0]}><boxGeometry args={[4.6, 0.1, 26]} /><meshStandardMaterial color="#181818" /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]} receiveShadow><planeGeometry args={[4.4, 26]} /><meshStandardMaterial color="#222" roughness={0.3} metalness={0.4} /></mesh>
      {[-10, -6, -2, 2, 6, 10].map((z) => <mesh key={z} position={[0, 3.05, z]}><boxGeometry args={[3.6, 0.05, 0.3]} /><meshStandardMaterial color="#fff" emissive="#FFF4D8" emissiveIntensity={3} /></mesh>)}
      <mesh position={[0, 3.55, 13.1]}><planeGeometry args={[4.6, 0.58]} /><meshBasicMaterial map={sign} toneMapped={false} /></mesh>
      <Crowd w={24} rows={9} position={[-16, 0, 28]} rotY={Math.PI / 2} seed="sa" /><Crowd w={24} rows={9} position={[16, 0, 28]} rotY={-Math.PI / 2} seed="sb" />
      <AdBoards len={36} x={-11} z={30} rotY={Math.PI / 2} /><AdBoards len={36} x={11} z={30} rotY={-Math.PI / 2} />
      {mates.map((l, i) => <Player key={i} look={l} position={[(i - 1) * 0.8, 0, Math.min(kf(t, [[26.3, 1.2 - i * 1.4], [28.0, 11.5 - i * 1.4]]), 12.2 - i * 1.0)]} pose={t < 28.2 ? gait(t * 7.5 + i * 1.7, 0.8, 0.14) : {lean: 0.05, headTurn: 0.5}} face={{mouth: 0.05}} />)}
      <Player look={KITS.shaw} position={[onStr ? strX : 0, onStr ? 0.95 : collapse > 0 ? 0.2 * collapse : 0, onStr ? strZ : sz]} rotY={onStr ? 0 : 0} pose={onStr ? {pitch: -Math.PI / 2, lHip: 0, lKnee: 0, lEl: 0.3, rEl: 0.3, lSh: [0, 0.3], rSh: [0, 0.3]} : t > E.hamstring ? {roll: 1.45 * sm(collapse), hipY: 0, lHip: -0.5 * collapse, lKnee: 1.2 * collapse, rSh: [-0.5, 0.6], lSh: [-0.5, 0.6]} : sh} face={{mouth: t > E.hamstring ? 0.8 : 0.15, brow: t > E.hamstring ? 1 : 0, eye: t > E.hamstring ? 0.6 : 1, sweat: t > E.hamstring ? 1 : 0}} />
      <Leaf t={t} />
      {t > 30.7 && (
        <group position={[strX, 0, strZ]}>
          <mesh position={[0, 0.7, 0]} castShadow><boxGeometry args={[0.7, 0.12, 2.1]} /><meshStandardMaterial color="#E8E8EC" /></mesh>
          {[-0.35, 0.35].map((x) => [-0.95, 0.95].map((z) => <mesh key={`${x}${z}`} position={[x * 0.9, 0.35, z]}><cylinderGeometry args={[0.03, 0.03, 0.7, 6]} /><meshStandardMaterial color="#999" /></mesh>))}
          {[-1, 1].map((s) => <mesh key={s} position={[0, 0.7, s * 1.3]}><boxGeometry args={[0.9, 0.05, 0.06]} /><meshStandardMaterial color="#aaa" /></mesh>)}
        </group>
      )}
      {t > 30.7 && [-1, 1].map((s) => <Player key={s} look={{skin: s > 0 ? '#E0B08C' : '#7A4E32', hair: 'short', hairColor: '#222', kit: '#FFD400', shorts: '#222', socks: '#222'}} position={[strX, 0, strZ + s * 1.35]} rotY={s > 0 ? Math.PI : 0} pose={{...gait(t * 9 + (s > 0 ? 0 : 3), 0.5, 0.05), lSh: [-0.2, 0.15], rSh: [-0.2, 0.15], lEl: 0.2, rEl: 0.2}} face={{mouth: 0.2, brow: 0.5}} />)}
    </Shell>
  );
};
