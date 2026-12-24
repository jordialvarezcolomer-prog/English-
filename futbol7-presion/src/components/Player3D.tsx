import React from 'react';
import * as THREE from 'three';
import {canvasTex, radial, speckle} from '../lib/textures';
import {rnd} from '../lib/math';
import {TacticalRing, RingColor} from './TacticalOverlays3D';

export const PLAYER_SCALE = 1.55; // slightly larger than life so they read on a phone
export type Anim = 'idle' | 'run' | 'sprint' | 'shuffle' | 'kick' | 'celebrate' | 'frozen' | 'ask' | 'frustrated' | 'dive';
export type Team = 'blue' | 'red' | 'bluegk' | 'redgk';

const KIT: Record<Team, {shirt: string; dark: string; shorts: string; socks: string; num: string; sleeve: string}> = {
  blue: {shirt: '#19a7ff', dark: '#0b6fc4', shorts: '#0e1f52', socks: '#1488e8', num: '#ffffff', sleeve: '#19a7ff'},
  bluegk: {shirt: '#e8d21d', dark: '#b39f0a', shorts: '#0e1f52', socks: '#1488e8', num: '#101830', sleeve: '#e8d21d'},
  red: {shirt: '#e11d2e', dark: '#9b0f1c', shorts: '#f2f2f2', socks: '#d5182a', num: '#ffffff', sleeve: '#e11d2e'},
  redgk: {shirt: '#8b2fd6', dark: '#5d1b95', shorts: '#2a1145', socks: '#7a25bd', num: '#ffffff', sleeve: '#8b2fd6'},
};
const SKIN = ['#e3a672', '#b06f36', '#7d471c', '#cc8a52', '#eeb288'];
const HAIR = ['#1c1410', '#3b2314', '#0d0d0d', '#a5682a', '#d8b56a'];

const shirtTex = (team: Team, num: number) => canvasTex(`shirt-${team}-${num}`, 512, 256, (g) => {
  const k = KIT[team];
  g.fillStyle = k.shirt; g.fillRect(0, 0, 512, 256);
  // fabric folds
  for (let i = 0; i < 26; i++) {
    const x = rnd(i * 3 + num) * 512, y = 90 + rnd(i * 5 + num) * 160;
    g.strokeStyle = i % 2 ? 'rgba(0,0,0,0.14)' : 'rgba(255,255,255,0.11)';
    g.lineWidth = 3 + rnd(i) * 6; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + 25, y + 10, x + 48, y - 6 + rnd(i + 2) * 22); g.stroke();
  }
  speckle(g, 512, 256, 2500, ['rgba(0,0,0,0.08)', 'rgba(255,255,255,0.07)'], 2, num);
  g.fillStyle = k.dark; g.fillRect(0, 246, 512, 10);
  // u: 0 = front, 0.5 = back
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = k.num;
  g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 7; g.font = '900 118px Montserrat';
  g.strokeText(String(num), 256, 140); g.fillText(String(num), 256, 140);
  g.font = '900 44px Montserrat';
  for (const x of [0, 512]) g.fillText(String(num), x, 118);
});

// torso profile (waist → shoulders)
const torsoGeo = new THREE.LatheGeometry(
  [[0.165, 0], [0.175, 0.08], [0.17, 0.18], [0.2, 0.34], [0.235, 0.46], [0.22, 0.54], [0.13, 0.6], [0.075, 0.62]].map(([x, y]) => new THREE.Vector2(x, y)), 28);

const M: React.FC<{c: string; r?: number}> = ({c, r = 0.65}) => <meshStandardMaterial color={c} roughness={r} />;
/** tapered limb segment with rounded ends, hanging down from `y` */
const Limb: React.FC<{r0: number; r1: number; l: number; y: number; c: string}> = ({r0, r1, l, y, c}) => (
  <group position={[0, y, 0]}>
    <mesh position={[0, -l / 2, 0]} castShadow><cylinderGeometry args={[r0, r1, l, 16]} /><M c={c} /></mesh>
    <mesh><sphereGeometry args={[r0, 14, 10]} /><M c={c} /></mesh>
    <mesh position={[0, -l, 0]}><sphereGeometry args={[r1, 14, 10]} /><M c={c} /></mesh>
  </group>
);

const Hair: React.FC<{style: number; c: string}> = ({style, c}) => {
  if (style === 0) return <mesh position={[0, 0.02, -0.012]} rotation={[-0.35, 0, 0]}><sphereGeometry args={[0.158, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.48]} /><M c={c} r={0.9} /></mesh>;
  if (style === 1) return <group>{Array.from({length: 7}, (_, i) => <mesh key={i} position={[0, 0.15 - Math.pow(i - 3, 2) * 0.008, -0.105 + i * 0.035]}><boxGeometry args={[0.045, 0.09, 0.05]} /><M c={c} /></mesh>)}</group>;
  if (style === 2) return <group>{Array.from({length: 34}, (_, i) => { const a = i * 2.4, h = 0.08 + (i / 34) * 0.08, r = Math.sqrt(Math.max(0, 0.022 - (h - 0.02) * (h - 0.02))); return <mesh key={i} position={[Math.sin(a) * r * 1.05, h, Math.cos(a) * r * 1.05 - 0.02]}><sphereGeometry args={[0.045, 8, 8]} /><M c={c} r={1} /></mesh>; })}</group>;
  if (style === 3) return <group><mesh position={[0, 0.015, -0.01]} rotation={[-0.3, 0, 0]}><sphereGeometry args={[0.16, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.46]} /><M c={c} /></mesh><group position={[0.03, 0.125, 0.085]} rotation={[0.5, 0, -0.35]}><mesh scale={[1.6, 0.6, 1]}><sphereGeometry args={[0.065, 14, 10]} /><M c={c} /></mesh></group></group>;
  return <mesh position={[0, 0.012, -0.006]} rotation={[-0.3, 0, 0]}><sphereGeometry args={[0.152, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.45]} /><M c={c} r={1} /></mesh>;
};

const Head: React.FC<{skin: string; hair: string; style: number; mouth: number; beard: boolean}> = ({skin, hair, style, mouth, beard}) => (
  <group>
    <mesh castShadow scale={[0.94, 1.08, 0.98]}><sphereGeometry args={[0.145, 28, 22]} /><M c={skin} r={0.55} /></mesh>
    {[-1, 1].map((s) => (
      <group key={s}>
        <mesh position={[s * 0.052, 0.02, 0.127]} scale={[1.25, 0.85, 0.6]}><sphereGeometry args={[0.019, 12, 10]} /><M c="#ffffff" r={0.2} /></mesh>
        <mesh position={[s * 0.051, 0.018, 0.142]}><sphereGeometry args={[0.0105, 10, 8]} /><M c="#2a1a10" r={0.1} /></mesh>
        <mesh position={[s * 0.055, 0.062, 0.134]} rotation={[0, s * 0.3, s * 0.12]}><boxGeometry args={[0.05, 0.012, 0.014]} /><M c={hair} /></mesh>
        <mesh position={[s * 0.136, 0, 0]} scale={[0.45, 1, 0.75]}><sphereGeometry args={[0.04, 10, 10]} /><M c={skin} /></mesh>
      </group>
    ))}
    <mesh position={[0, -0.018, 0.142]} rotation={[-0.25, 0, 0]} scale={[0.85, 1.35, 1]}><sphereGeometry args={[0.022, 12, 10]} /><M c={skin} /></mesh>
    <mesh position={[0, -0.07, 0.126]} scale={[1.5, 0.35 + mouth * 1.3, 0.55]}><sphereGeometry args={[0.025, 14, 10]} /><M c="#5a1f1f" /></mesh>
    {beard && <mesh position={[0, -0.022, 0.012]}><sphereGeometry args={[0.142, 22, 12, Math.PI * 0.15, Math.PI * 0.7, Math.PI * 0.66, Math.PI * 0.28]} /><M c={hair} r={1} /></mesh>}
    <Hair style={style} c={hair} />
  </group>
);

export type PlayerProps = {
  team: Team; num: number; seed: number; x: number; z: number; yaw: number; anim: Anim;
  time: number; dist: number; speed: number; headYaw?: number; kickP?: number; ring?: RingColor | null; y?: number;
};

export const Player3D: React.FC<PlayerProps> = ({team, num, seed, x, z, yaw, anim, time, dist, speed, headYaw = 0, kickP = 0, ring, y = 0}) => {
  const k = KIT[team];
  const skin = SKIN[seed % SKIN.length], hair = HAIR[(seed * 3 + 1) % HAIR.length];
  const t = time + seed * 0.71;
  const moving = anim === 'run' || anim === 'sprint';
  const sprint = anim === 'sprint';
  const ph = (dist / (sprint ? 2.9 : 2.3)) * Math.PI * 2 + seed;
  const amp = moving ? (sprint ? 1.05 : 0.72) * Math.min(1, speed / 3 + 0.35) : 0;

  let hipY = 0.95, lean = 0.04, tilt = 0, mouth = 0.15, hy = headYaw, hx = 0;
  const leg = [-1, 1].map((s) => ({hip: 0, knee: 0.06, side: s * 0.02}));
  const arm = [-1, 1].map((s) => ({sh: 0, side: s * 0.14, el: -0.25}));

  if (moving) {
    [0, 1].forEach((i) => {
      const p = ph + i * Math.PI;
      leg[i].hip = -Math.sin(p) * amp - (sprint ? 0.18 : 0.08);
      leg[i].knee = 0.25 + Math.max(0, Math.cos(p)) * amp * 1.7;
      arm[i].sh = Math.sin(p) * amp * 1.05;
      arm[i].el = -1.35 + Math.sin(p) * 0.25;
    });
    hipY += Math.abs(Math.cos(ph)) * 0.07 - 0.03;
    lean = sprint ? 0.34 : 0.18;
    mouth = sprint ? 0.8 : 0.35;
  } else if (anim === 'shuffle') {
    const step = Math.sin(dist * 5 + t * 7);
    hipY = 0.82 + Math.abs(step) * 0.03; lean = 0.32;
    [0, 1].forEach((i) => { const s = i ? 1 : -1; leg[i] = {hip: -0.55 + s * step * 0.18, knee: 0.95, side: s * (0.22 + step * 0.05)}; arm[i] = {sh: -0.35, side: s * 0.65, el: -0.6}; });
  } else if (anim === 'kick') {
    const p = kickP; // 0 wind-up, 0.45 impact, 1 follow-through
    const swing = p < 0.45 ? 0.95 * Math.sin((p / 0.45) * Math.PI * 0.5) - (p / 0.45) * 0 : 0.95 - ((p - 0.45) / 0.55) * 2.2;
    leg[1] = {hip: swing, knee: p < 0.45 ? 1.35 : 0.2, side: 0.04};
    leg[0] = {hip: -0.18, knee: 0.3, side: -0.08};
    arm[0] = {sh: -0.7, side: -0.8, el: -0.4}; arm[1] = {sh: 0.6, side: 0.5, el: -0.5};
    lean = 0.14; hx = 0.3;
  } else if (anim === 'celebrate') {
    const j = Math.abs(Math.sin(t * 6));
    hipY = 0.95 + j * 0.28; mouth = 1;
    [0, 1].forEach((i) => { const s = i ? 1 : -1; arm[i] = {sh: -0.2, side: s * (2.6 + Math.sin(t * 12) * 0.2), el: -0.3}; leg[i] = {hip: -0.15 * j, knee: j * 0.7, side: s * 0.08}; });
  } else if (anim === 'ask') {
    arm[1] = {sh: -0.2, side: 2.65 + Math.sin(t * 9) * 0.25, el: -0.25}; arm[0] = {sh: 0, side: -0.3, el: -0.2};
    hipY += Math.abs(Math.sin(t * 5)) * 0.04; mouth = 0.9;
  } else if (anim === 'frustrated') {
    [0, 1].forEach((i) => { const s = i ? 1 : -1; arm[i] = {sh: -0.5, side: s * 1.95, el: -2.2}; });
    lean = -0.04; mouth = 0.85; hy = Math.sin(t * 6) * 0.35; hx = 0.15;
  } else if (anim === 'dive') {
    const p = Math.min(1, kickP);
    tilt = -p * 1.35; hipY = 0.95 - p * 0.35;
    [0, 1].forEach((i) => { const s = i ? 1 : -1; arm[i] = {sh: -0.2, side: s * (0.4 + p * 2.3), el: -0.1}; });
  } else if (anim === 'frozen') {
    lean = 0.02;
  } else {
    const b = Math.sin(t * 2.2);
    hipY = 0.93 + b * 0.008; lean = 0.1;
    [0, 1].forEach((i) => { const s = i ? 1 : -1; leg[i] = {hip: -0.16, knee: 0.3, side: s * 0.1}; arm[i] = {sh: 0.05 + b * 0.04, side: s * 0.2, el: -0.45}; });
    hy = headYaw + Math.sin(t * 0.9 + seed) * 0.45;
  }

  return (
    <group position={[x, y, z]}>
      {/* contact shadow */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}><planeGeometry args={[1.5, 1.5]} /><meshBasicMaterial map={radial()} color="#000000" transparent opacity={0.55} depthWrite={false} /></mesh>
      {ring && <TacticalRing color={ring} time={time} />}
      <group rotation={[0, yaw, 0]} scale={PLAYER_SCALE}>
        <group position={[0, hipY, 0]} rotation={[0, 0, tilt]}>
          {/* pelvis */}
          <mesh castShadow position={[0, -0.01, 0]} scale={[1, 1, 0.72]}><cylinderGeometry args={[0.168, 0.18, 0.2, 18]} /><M c={k.shorts} /></mesh>
          {[0, 1].map((i) => (
            <group key={i} position={[(i ? 1 : -1) * 0.1, -0.06, 0]} rotation={[leg[i].hip, 0, leg[i].side]}>
              <Limb r0={0.092} r1={0.062} l={0.4} y={0} c={skin} />
              <mesh castShadow position={[0, -0.11, 0]}><cylinderGeometry args={[0.108, 0.09, 0.27, 16]} /><M c={k.shorts} /></mesh>
              <group position={[0, -0.4, 0]} rotation={[leg[i].knee, 0, 0]}>
                <Limb r0={0.062} r1={0.043} l={0.4} y={0} c={skin} />
                <mesh position={[0, -0.12, -0.008]} scale={[1, 1.9, 1]}><sphereGeometry args={[0.066, 14, 12]} /><M c={k.socks} /></mesh>
                <Limb r0={0.063} r1={0.047} l={0.3} y={-0.11} c={k.socks} />
                <mesh position={[0, -0.1, 0]}><cylinderGeometry args={[0.069, 0.068, 0.028, 16]} /><M c="#ffffff" /></mesh>
                <group position={[0, -0.42, 0.04]}>
                  <mesh castShadow scale={[0.85, 0.65, 1.7]}><sphereGeometry args={[0.082, 16, 12]} /><M c={seed % 2 ? '#f5f5f5' : '#15151a'} r={0.3} /></mesh>
                  {[-0.07, 0.01, 0.09].map((dz) => [-0.035, 0.035].map((dx) => <mesh key={dz + '' + dx} position={[dx, -0.062, dz]}><cylinderGeometry args={[0.012, 0.008, 0.03, 6]} /><M c="#c9d1d9" /></mesh>))}
                </group>
              </group>
            </group>
          ))}
          <group position={[0, 0.04, 0]} rotation={[lean, moving ? Math.sin(ph) * 0.12 : 0, 0]}>
            <mesh geometry={torsoGeo} castShadow scale={[1, 1, 0.68]}><meshStandardMaterial map={shirtTex(team, num)} roughness={0.75} /></mesh>
            {[0, 1].map((i) => (
              <group key={i} position={[(i ? 1 : -1) * 0.215, 0.49, 0]} rotation={[arm[i].sh, 0, arm[i].side]}>
                <Limb r0={0.075} r1={0.055} l={0.14} y={0} c={k.sleeve} />
                <Limb r0={0.052} r1={0.042} l={0.17} y={-0.12} c={skin} />
                <group position={[0, -0.29, 0]} rotation={[arm[i].el, 0, 0]}>
                  <Limb r0={0.043} r1={0.031} l={0.23} y={0} c={skin} />
                  <mesh position={[0, -0.27, 0]} scale={[0.75, 1.15, 1]}><sphereGeometry args={[0.048, 12, 10]} /><M c={team.endsWith('gk') ? '#eaff3d' : skin} /></mesh>
                </group>
              </group>
            ))}
            <mesh position={[0, 0.615, 0]} rotation={[Math.PI / 2, 0, 0]} scale={[1, 0.8, 1]}><torusGeometry args={[0.079, 0.016, 10, 24]} /><M c={k.num} /></mesh>
            <mesh position={[0, 0.66, 0]}><cylinderGeometry args={[0.064, 0.074, 0.12, 16]} /><M c={skin} /></mesh>
            <group position={[0, 0.8, 0.01]} rotation={[hx, hy, 0]} scale={0.95}>
              <Head skin={skin} hair={hair} style={(seed * 7 + 2) % 5} mouth={mouth} beard={seed % 3 === 0} />
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};
