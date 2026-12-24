import React, {useMemo} from 'react';
import * as THREE from 'three';
import {Billboard} from '@react-three/drei';
import {canvasTex, radial, textTex} from '../lib/textures';
import {out, rnd, V3} from '../lib/math';

export type RingColor = 'cyan' | 'red' | 'green' | 'gold';
export const HOLO: Record<RingColor, string> = {cyan: '#24e6ff', red: '#ff2b3f', green: '#27ff8c', gold: '#ffc93c'};
/** colour pushed above 1 so only the holograms (and floodlights) bloom */
export const glow = (c: string, k = 1.7) => new THREE.Color(c).multiplyScalar(k);
const Holo: React.FC<{c: string; o?: number; k?: number; depth?: boolean}> = ({c, o = 1, k = 1.7, depth = true}) => (
  <meshBasicMaterial color={glow(c, k)} transparent opacity={o} toneMapped={false} depthWrite={false} depthTest={depth} side={THREE.DoubleSide} />
);
const flat: V3 = [-Math.PI / 2, 0, 0];

export const TacticalRing: React.FC<{color: RingColor; time: number}> = ({color, time}) => {
  const c = HOLO[color], p = (time * 1.4) % 1;
  return (
    <group position={[0, 0.06, 0]}>
      <mesh rotation={flat}><ringGeometry args={[0.92, 1.12, 48]} /><Holo c={c} o={0.95} /></mesh>
      <mesh rotation={flat}><ringGeometry args={[1.05 + p * 0.9, 1.13 + p * 0.9, 48]} /><Holo c={c} o={(1 - p) * 0.7} /></mesh>
      <mesh rotation={flat}><circleGeometry args={[0.92, 40]} /><Holo c={c} o={0.16} k={1} /></mesh>
      <group rotation={[0, time * 1.6, 0]}>{[0, 1, 2].map((i) => <mesh key={i} rotation={flat}><ringGeometry args={[1.2, 1.3, 16, 1, (i * Math.PI * 2) / 3, 0.7]} /><Holo c={c} o={0.8} /></mesh>)}</group>
    </group>
  );
};

type P2 = [number, number];
const curveOf = (pts: P2[], y: number) => new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, y, z)), false, 'centripetal');

/** flat ribbon along a curve between u0..u1 */
const ribbon = (curve: THREE.CatmullRomCurve3, u0: number, u1: number, w: number) => {
  const n = Math.max(2, Math.ceil((u1 - u0) * 60)), pos: number[] = [], idx: number[] = [];
  for (let i = 0; i <= n; i++) {
    const u = u0 + ((u1 - u0) * i) / n;
    const p = curve.getPointAt(Math.min(1, u)), t = curve.getTangentAt(Math.min(1, u));
    const nx = -t.z, nz = t.x, l = Math.hypot(nx, nz) || 1;
    pos.push(p.x + (nx / l) * w, p.y, p.z + (nz / l) * w, p.x - (nx / l) * w, p.y, p.z - (nz / l) * w);
    if (i < n) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  return g;
};

/** dashed laser on the grass. `progress` 0..1 draws it in */
export const PassLine: React.FC<{pts: P2[]; color: RingColor; progress: number; time: number; width?: number; dashed?: boolean; y?: number}> = ({pts, color, progress, time, width = 0.17, dashed = true, y = 0.09}) => {
  if (progress <= 0) return null;
  const c = curveOf(pts, y), len = c.getLength();
  const dash = 1.1, gap = dashed ? 0.6 : 0, per = dash + gap;
  const segs: [number, number][] = [];
  if (!dashed) segs.push([0, progress]);
  else for (let s = ((time * 3) % per) - per; s < len * progress; s += per) {
    const a = Math.max(0, s) / len, b = Math.min(s + dash, len * progress) / len;
    if (b > a) segs.push([a, b]);
  }
  return (
    <group>
      {segs.map(([a, b], i) => <mesh key={i} geometry={ribbon(c, a, b, width)}><Holo c={HOLO[color]} /></mesh>)}
      <mesh geometry={ribbon(c, 0, progress, width * 3)}><Holo c={HOLO[color]} o={0.13} k={1} /></mesh>
    </group>
  );
};

/** curved movement arrow with animated trail and arrow head */
export const Arrow: React.FC<{pts: P2[]; color?: RingColor; progress: number; time: number; width?: number}> = ({pts, color = 'cyan', progress, time, width = 0.28}) => {
  if (progress <= 0.02) return null;
  const c = curveOf(pts, 0.11), u = Math.min(1, progress);
  const p = c.getPointAt(u), t = c.getTangentAt(u);
  const yaw = Math.atan2(t.x, t.z);
  return (
    <group>
      {Array.from({length: 8}, (_, i) => <mesh key={i} geometry={ribbon(c, (u * i) / 8, (u * (i + 1)) / 8, width * (0.35 + (0.65 * (i + 1)) / 8))}><Holo c={HOLO[color]} o={0.2 + (0.75 * (i + 1)) / 8} k={1.5} /></mesh>)}
      {[0, 0.33, 0.66].map((o) => { const v = c.getPointAt(Math.min(1, ((time * 0.9 + o) % 1) * u)); return <sprite key={o} position={[v.x, 0.3, v.z]} scale={[1.1, 1.1, 1]}><spriteMaterial map={radial()} color={glow(HOLO[color], 2)} toneMapped={false} transparent depthWrite={false} blending={THREE.AdditiveBlending} /></sprite>; })}
      <group position={[p.x, 0.12, p.z]} rotation={[0, yaw, 0]}>
        <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.45]} scale={[1, 1, 0.25]}><coneGeometry args={[width * 2.9, 1.3, 3]} /><Holo c={HOLO[color]} /></mesh>
      </group>
    </group>
  );
};

const Bar: React.FC<{a: number; c: string; l: number; w: number}> = ({a, c, l, w}) => (
  <mesh rotation={[0, 0, a]} renderOrder={21}><boxGeometry args={[l, w, 0.05]} /><Holo c={c} depth={false} /></mesh>
);
/** 3D shield with a bright ✕ that pops above a closed passing lane */
export const BlockX: React.FC<{x: number; z: number; age: number; time: number; y?: number; size?: number}> = ({x, z, age, time, y = 2, size = 1}) => {
  if (age <= 0) return null;
  const s = size * (1 + 0.9 * Math.max(0, 1 - age / 0.22)) * out(age / 0.12);
  return (
    <group position={[x, y + Math.sin(time * 3 + x) * 0.12, z]} scale={s}>
      <Billboard>
        <mesh renderOrder={20}><circleGeometry args={[1.25, 6]} /><Holo c="#ff2b3f" o={0.22} k={1} depth={false} /></mesh>
        <mesh renderOrder={20}><ringGeometry args={[1.2, 1.36, 6]} /><Holo c="#ff2b3f" depth={false} /></mesh>
        <Bar a={Math.PI / 4} c="#ff2b3f" l={1.6} w={0.32} /><Bar a={-Math.PI / 4} c="#ff2b3f" l={1.6} w={0.32} />
      </Billboard>
    </group>
  );
};

/** floating 3D plate with text (always faces the camera) */
export const Label3D: React.FC<{text: string; pos: V3; h: number; age: number; color?: string; border?: string; bg?: string}> = ({text, pos, h, age, color, border, bg}) => {
  if (age <= 0) return null;
  const {tex, aspect} = textTex(text, {color, border, bg});
  const s = h * (1 + 0.5 * Math.max(0, 1 - age / 0.25)) * out(age / 0.15);
  return (
    <sprite position={pos} scale={[s * aspect, s, 1]} renderOrder={30}>
      <spriteMaterial map={tex} transparent depthTest={false} depthWrite={false} toneMapped={false} />
    </sprite>
  );
};

/** Fútbol 11 outline around the F7 pitch, plus the ghost second pitch */
export const F11Compare: React.FC<{age: number; time: number}> = ({age, time}) => {
  if (age <= 0) return null;
  const Z0 = 26.6, Z1 = Z0 - 105, W = 34;
  const draw = out(age / 1.0);
  const loop: P2[][] = [[[-W, Z0], [W, Z0]], [[W, Z0], [W, Z1]], [[W, Z1], [-W, Z1]], [[-W, Z1], [-W, Z0]]];
  const ghost = out((age - 0.9) / 0.6);
  return (
    <group>
      {loop.map((l, i) => <PassLine key={i} pts={l} color="gold" progress={Math.max(0, Math.min(1, draw * 4 - i))} time={time} width={0.55} dashed={false} y={0.12} />)}
      <mesh rotation={flat} position={[0, -0.02, (Z0 + Z1) / 2]}><planeGeometry args={[W * 2, 105]} /><meshStandardMaterial color="#14401f" transparent opacity={0.6 * draw} /></mesh>
      {ghost > 0 && (
        <group position={[0, 0.1 + (1 - ghost) * 6, -52.4]}>
          <mesh rotation={flat}><planeGeometry args={[38, 50]} /><Holo c="#2f9bff" o={0.22 * ghost} k={1} /></mesh>
          {([[[-19, -25], [19, -25]], [[19, -25], [19, 25]], [[19, 25], [-19, 25]], [[-19, 25], [-19, -25]], [[-19, 0], [19, 0]]] as P2[][]).map((l, i) => <PassLine key={i} pts={l} color="cyan" progress={ghost} time={time} width={0.35} dashed={false} />)}
          <mesh rotation={flat}><ringGeometry args={[5.6, 6.2, 48]} /><Holo c="#24e6ff" o={ghost} /></mesh>
        </group>
      )}
      <Label3D text="AND ANOTHER FITS!" pos={[0, 5, -47]} h={8} age={age - 1.2} border="#24e6ff" />
      <Label3D text="7-A-SIDE" pos={[0, 5, 4]} h={6} age={age - 0.2} />
      <Label3D text="11-A-SIDE" pos={[0, 5, -69]} h={7} age={age - 0.6} color="#ffc93c" />
    </group>
  );
};

/** shaded rectangle between z0 and z1 */
export const Zone: React.FC<{z0: number; z1: number; color: RingColor; opacity: number; time: number}> = ({z0, z1, color, opacity, time}) => {
  if (opacity <= 0 || Math.abs(z1 - z0) < 0.1) return null;
  const tex = canvasTex('hatch', 256, 256, (g) => { g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 14; for (let i = -256; i < 512; i += 48) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 256, 256); g.stroke(); } g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect(0, 0, 256, 256); });
  return (
    <mesh rotation={flat} position={[0, 0.05, (z0 + z1) / 2]}>
      <planeGeometry args={[37.6, Math.abs(z1 - z0)]} />
      <meshBasicMaterial map={tex} color={glow(HOLO[color], 1.2)} toneMapped={false} transparent opacity={opacity * (0.85 + 0.15 * Math.sin(time * 6))} depthWrite={false} />
    </mesh>
  );
};

/** dotted golden arc through the air with distance tag */
export const DistanceArc: React.FC<{a: P2; b: P2; progress: number; age: number; time: number; label: string}> = ({a, b, progress, age, time, label}) => {
  if (progress <= 0) return null;
  const at = (u: number): V3 => [a[0] + (b[0] - a[0]) * u, 0.4 + Math.sin(u * Math.PI) * 6, a[1] + (b[1] - a[1]) * u];
  return (
    <group>
      {Array.from({length: 46}, (_, i) => { const u = i / 45; return u <= progress ? <mesh key={i} position={at(u)} scale={1 + 0.5 * Math.max(0, Math.sin(time * 9 - i * 0.45))}><sphereGeometry args={[0.2, 10, 8]} /><Holo c="#ffc93c" /></mesh> : null; })}
      <PassLine pts={[a, b]} color="gold" progress={progress} time={time} />
      <Label3D text={label} pos={[(a[0] + b[0]) / 2, 8.6, (a[1] + b[1]) / 2]} h={2.7} age={age} color="#ffc93c" />
    </group>
  );
};

/** reticle on the glass + two translucent defenders raising their arms behind it */
export const WallDefenders: React.FC<{age: number; time: number; x: number; z: number}> = ({age, time, x, z}) => {
  if (age <= 0) return null;
  const o = out(age / 0.4);
  const grid = canvasTex('grid', 512, 128, (g) => { g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 3; for (let i = 0; i <= 512; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 128); g.stroke(); } for (let j = 0; j <= 128; j += 32) { g.beginPath(); g.moveTo(0, j); g.lineTo(512, j); g.stroke(); } });
  const Body = () => (
    <group>
      <mesh position={[0, 1.55, 0]}><capsuleGeometry args={[0.34, 0.75, 6, 14]} /><Holo c="#24e6ff" o={0.42 * o} k={1.2} /></mesh>
      <mesh position={[0, 2.55, 0]}><sphereGeometry args={[0.28, 18, 14]} /><Holo c="#24e6ff" o={0.5 * o} k={1.2} /></mesh>
      {[-1, 1].map((s) => <group key={s} position={[0, 2.05, s * 0.38]} rotation={[s * (0.75 + Math.sin(time * 8) * 0.15), 0, 0]}><mesh position={[0, 0.48, 0]}><capsuleGeometry args={[0.11, 0.8, 4, 10]} /><Holo c="#24e6ff" o={0.55 * o} k={1.3} /></mesh></group>)}
      {[-1, 1].map((s) => <mesh key={'l' + s} position={[0, 0.5, s * 0.2]}><capsuleGeometry args={[0.14, 0.75, 4, 10]} /><Holo c="#24e6ff" o={0.4 * o} k={1.2} /></mesh>)}
    </group>
  );
  return (
    <group>
      <mesh position={[x, 0.8, z]} rotation={[0, -Math.PI / 2, 0]}><planeGeometry args={[13, 1.5]} /><meshBasicMaterial map={grid} color={glow('#24e6ff', 1.5)} toneMapped={false} transparent opacity={0.6 * o} depthWrite={false} side={THREE.DoubleSide} /></mesh>
      {[-2.3, 2.3].map((dz) => <group key={dz} position={[x + 1.1, (1 - o) * -1.5, z + dz]} scale={1.15}><Body /></group>)}
    </group>
  );
};

/** expanding cyan shockwave on the grass */
export const Shockwave: React.FC<{x: number; z: number; age: number}> = ({x, z, age}) => {
  if (age <= 0 || age > 1.3) return null;
  const r = 1 + out(age / 1.3) * 34;
  return (
    <group position={[x, 0.13, z]}>
      <mesh rotation={flat}><ringGeometry args={[r, r + 0.8, 80]} /><Holo c="#24e6ff" o={1 - age / 1.3} k={2} /></mesh>
      <mesh rotation={flat}><ringGeometry args={[Math.max(0.1, r - 3), r, 80]} /><Holo c="#24e6ff" o={0.25 * (1 - age / 1.3)} k={1} /></mesh>
    </group>
  );
};

export const Spotlight: React.FC<{x: number; z: number; o: number}> = ({x, z, o}) => o <= 0 ? null : (
  <group position={[x, 0, z]}>
    <mesh rotation={flat} position={[0, 0.07, 0]}><circleGeometry args={[2.6, 48]} /><meshBasicMaterial map={radial()} color={glow('#ffc93c', 1)} toneMapped={false} transparent opacity={0.4 * o} depthWrite={false} blending={THREE.AdditiveBlending} /></mesh>
    <mesh position={[0, 5, 0]}><cylinderGeometry args={[0.7, 2.4, 10, 32, 1, true]} /><meshBasicMaterial color="#ffd97a" transparent opacity={0.018 * o} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} /></mesh>
  </group>
);

export const Confetti: React.FC<{x: number; z: number; age: number}> = ({x, z, age}) => {
  if (age < 0) return null;
  const drag = (1 - Math.exp(-1.6 * age)) / 1.6;
  return (
    <group position={[x, 1.5, z]}>
      {Array.from({length: 220}, (_, i) => {
        const a = rnd(i) * Math.PI * 2, v = 2 + rnd(i + 1) * 9, up = 5 + rnd(i + 2) * 11;
        const y = Math.max(-1.45, up * drag - 2.2 * Math.max(0, age - 0.3) ** 1.5);
        return <mesh key={i} position={[Math.cos(a) * v * drag + Math.sin(age * 4 + i) * 0.2, y, Math.sin(a) * v * drag]} rotation={[age * 7 + i, age * 5 + i * 2, i]}><planeGeometry args={[0.34, 0.2]} /><meshBasicMaterial color={['#19a7ff', '#ffffff', '#ffc93c', '#27ff8c', '#ff4d8d'][i % 5]} side={THREE.DoubleSide} /></mesh>;
      })}
    </group>
  );
};
