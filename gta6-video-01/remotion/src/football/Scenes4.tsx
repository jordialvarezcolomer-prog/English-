import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Player, Pose, KITS, gait} from './Rig';
import {Lights} from './World';
import {Shell} from './Shell';
import {E, back, c01, camAt, kf, lerp, sm, shotCam} from './events';

/* ---------- detailed Man Utd-style dressing room (generic red/black, no crest) ---------- */
export const DressingRoom: React.FC<{t: number; tv?: 'glitch' | 'board'; z0?: number}> = ({t, tv = 'board'}) => {
  const num = (n: string) => labelTex('lkn' + n, (c, w, h) => { c.fillStyle = '#16161A'; c.fillRect(0, 0, w, h); c.fillStyle = '#C8102E'; c.fillRect(0, 0, w, 26); c.fillStyle = '#fff'; c.font = '900 130px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText(n, w / 2, 200); c.font = '700 30px Arial, DejaVu Sans'; c.fillText('FIRST TEAM', w / 2, 240); }, 256, 256);
  const dreams = useMemo(() => labelTex('tvA', (c, w, h) => { c.fillStyle = '#04060A'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFD84A'; c.font = '900 40px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('THEATRE OF DREAMS', w / 2, h / 2 + 14); c.strokeStyle = '#C8102E'; c.lineWidth = 8; c.strokeRect(6, 6, w - 12, h - 12); }, 768, 256), []);
  const pain = useMemo(() => labelTex('tvB', (c, w, h) => { c.fillStyle = '#04060A'; c.fillRect(0, 0, w, h); c.fillStyle = '#FF4B4B'; c.font = '900 44px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('THEATRE OF PAIN', w / 2, h / 2 + 14); c.strokeStyle = '#FF4B4B'; c.lineWidth = 8; c.strokeRect(6, 6, w - 12, h - 12); }, 768, 256), []);
  const wood = useMemo(() => labelTex('wallp', (c, w, h) => { c.fillStyle = '#1D1216'; c.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 64) { c.fillStyle = x % 128 ? '#241519' : '#1A1014'; c.fillRect(x, 0, 62, h); } c.fillStyle = '#C8102E'; c.fillRect(0, h - 44, w, 10); }, 512, 256), []);
  const g = t > E.damnGame + 0.45 && t < E.damnGame + 1.1, pain1 = t > E.damnGame + 0.7, fl = g ? random(`tg${Math.floor(t * 30)}`) > 0.5 : false;
  const lockers = Array.from({length: 8}).map((_, i) => ({x: i < 4 ? -4.4 + i * 1.02 : 1.3 + (i - 4) * 1.02, n: ['7', '8', '5', '23', '30', '10', '16', '4'][i]}));
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[11, 12]} /><meshStandardMaterial color="#141418" roughness={0.1} metalness={0.8} /></mesh>
      <mesh position={[0, 1.7, -2.7]}><boxGeometry args={[11, 3.4, 0.2]} /><meshStandardMaterial map={wood} roughness={0.5} /></mesh>
      {[-5.4, 5.4].map((x) => <mesh key={x} position={[x, 1.7, 1]}><boxGeometry args={[0.2, 3.4, 12]} /><meshStandardMaterial map={wood} roughness={0.5} /></mesh>)}
      <mesh position={[0, 3.45, 1]}><boxGeometry args={[11, 0.2, 12]} /><meshStandardMaterial color="#0C0C10" /></mesh>
      {[-3, 0, 3].map((x) => [-1.5, 2.2].map((z) => <mesh key={`${x}${z}`} position={[x, 3.32, z]}><boxGeometry args={[2.4, 0.06, 0.6]} /><meshStandardMaterial color="#fff" emissive="#FFF6E0" emissiveIntensity={3.4} /></mesh>))}
      {lockers.map((l, i) => (
        <group key={i} position={[l.x, 1.1, -2.2]}>
          <mesh castShadow><boxGeometry args={[0.96, 2.2, 0.8]} /><meshStandardMaterial color={i % 2 ? '#A60C25' : '#C8102E'} roughness={0.22} metalness={0.55} /></mesh>
          <mesh position={[0, 0.0, 0.41]}><boxGeometry args={[0.84, 2.0, 0.02]} /><meshStandardMaterial color="#14141A" roughness={0.3} metalness={0.5} /></mesh>
          <mesh position={[0, 0.3, 0.425]}><planeGeometry args={[0.7, 1.2]} /><meshStandardMaterial color="#0B0B0F" /></mesh>
          <mesh position={[0, 0.55, 0.43]}><planeGeometry args={[0.52, 0.52]} /><meshBasicMaterial map={num(l.n)} /></mesh>
          {[0.78, 0.7, 0.62].map((y, k) => <mesh key={k} position={[0, y, 0.435]}><boxGeometry args={[0.5, 0.012, 0.01]} /><meshStandardMaterial color="#555" /></mesh>)}
          <mesh position={[-0.26, -0.1, 0.44]} rotation={[0, 0, 0.05]}><planeGeometry args={[0.3, 0.5]} /><meshStandardMaterial color="#C8102E" side={THREE.DoubleSide} /></mesh>
          <mesh position={[0.1, -0.5, 0.43]}><boxGeometry args={[0.22, 0.06, 0.12]} /><meshStandardMaterial color="#111" /></mesh>
          <mesh position={[0.1, -0.7, 0.43]}><boxGeometry args={[0.26, 0.28, 0.12]} /><meshStandardMaterial color="#E8E8E8" /></mesh>
          <mesh position={[0, -0.95, 0.43]}><boxGeometry args={[0.8, 0.02, 0.25]} /><meshStandardMaterial color="#666" metalness={0.7} roughness={0.3} /></mesh>
        </group>
      ))}
      <mesh position={[0, 1.95, -2.58]}><boxGeometry args={[3.1, 1.75, 0.12]} /><meshStandardMaterial color="#050507" roughness={0.2} /></mesh>
      <mesh position={[0, 1.95, -2.5]}><planeGeometry args={[2.9, 1.55]} /><meshBasicMaterial map={g && fl ? dreams : pain1 ? pain : dreams} toneMapped={false} /></mesh>
      {g && <mesh position={[0, 1.95 + (random(`gl${Math.floor(t * 30)}`) - 0.5) * 1.2, -2.49]}><planeGeometry args={[2.9, 0.08]} /><meshBasicMaterial color="#fff" transparent opacity={0.6} /></mesh>}
      <mesh position={[0, 0.9, -2.52]}><boxGeometry args={[3.1, 0.5, 0.06]} /><meshStandardMaterial color="#2A1A1E" /></mesh>
      {[-1, 0, 1].map((i) => <mesh key={i} position={[i * 0.9, 0.9, -2.47]}><boxGeometry args={[0.06, 0.06, 0.04]} /><meshStandardMaterial color="#C8102E" /></mesh>)}
      <mesh position={[0, 0.25, -1.7]} castShadow><boxGeometry args={[9, 0.42, 0.5]} /><meshStandardMaterial color="#2A2A30" roughness={0.5} /></mesh>
      <mesh position={[0, 0.48, -1.7]}><boxGeometry args={[9.02, 0.07, 0.52]} /><meshStandardMaterial color="#8E0A20" roughness={0.55} /></mesh>
      {[-3.6, 3.7].map((x) => <mesh key={x} position={[x, 0.58, -1.7]}><boxGeometry args={[0.5, 0.12, 0.34]} /><meshStandardMaterial color="#F2F2F4" /></mesh>)}
      {[-2.4, 2.1].map((x) => <mesh key={x} position={[x, 0.68, -1.7]}><cylinderGeometry args={[0.04, 0.04, 0.3, 10]} /><meshStandardMaterial color="#3AA0FF" transparent opacity={0.8} /></mesh>)}
      <mesh position={[4.2, 0.35, 0.5]}><boxGeometry args={[0.8, 0.7, 1.4]} /><meshStandardMaterial color="#111" roughness={0.5} /></mesh>
      <mesh position={[0, 1.7, 4.6]}><boxGeometry args={[2.4, 3.0, 0.2]} /><meshStandardMaterial color="#DFF1FF" emissive="#BFE6FF" emissiveIntensity={1.2} /></mesh>
    </group>
  );
};
const seated: Pose = {hipY: -0.42, lHip: -1.5, rHip: -1.5, lKnee: 1.5, rKnee: 1.5};
export const HookRoom: React.FC<{t: number}> = ({t}) => {
  const cam = shotCam(t, [{from: 0, a: [-0.7, 1.2, 1.7, -0.7, 1.16, -1.8, 28], b: [-0.68, 1.2, 1.35, -0.7, 1.16, -1.8, 27]}, {from: 0.75, a: [0.05, 1.12, 1.6, 0, 1.08, -1.8, 28], b: [0.05, 1.1, 1.3, 0, 1.05, -1.8, 27]}, {from: 1.5, a: [0.85, 1.25, 1.7, 0.75, 1.18, -1.8, 28], b: [0.8, 1.25, 1.35, 0.75, 1.18, -1.8, 27]}, {from: 2.2, a: [0.0, 1.5, 1.6, 0, 1.6, -1.8, 46], b: [0.0, 1.7, 4.8, 0, 1.7, -1.8, 46]}], 3.0);
  const hf = t > 0.9 ? 0 : 1;
  return (
    <Shell cam={cam} bg="#0C0C10" fog={['#0C0C10', 8, 22]} bloom={0.55}>
      <Lights amb={1.0} sun={1.2} sunPos={[1, 6, 4]} />
      <pointLight position={[0, 2.4, 1]} intensity={6} color="#FFE9D0" />
      <DressingRoom t={t} />
      <Player look={KITS.fernandes} position={[-0.7, 0, -1.55]} rotY={0} pose={{...seated, lean: 0.25, headNod: 0.2 - 0.25 * Math.sin(t * 2), lSh: [-0.6, 0.2], rSh: [-0.6, 0.2], lEl: 0.9, rEl: 0.9, fistL: 0.9, fistR: 0.9, lookY: 0.5}} face={{mouth: 0.05, brow: 0.9, eye: 0.85}} />
      <Player look={KITS.maguire} position={[0, 0, -1.55]} rotY={0} pose={{...seated, lean: 0.55, headNod: 0.5, lSh: [-1.0, 0.1], rSh: [-1.0, 0.1], lEl: 2.4, rEl: 2.4, fistL: 0.3, fistR: 0.3}} face={{mouth: 0.05, brow: -0.6, eye: 0.35}} />
      <Player look={KITS.shaw} position={[0.75, 0, -1.55]} rotY={-0.1} pose={{...seated, lean: 0.2, headNod: 0.35, lSh: [-0.2, 0.15], rSh: [-0.2, 0.15], lEl: 1.0, rEl: 1.0}} face={{mouth: 0.06, brow: 0.8, eye: 0.7, sweat: 0.4}} />
    </Shell>
  );
};
