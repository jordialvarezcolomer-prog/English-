import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex} from './Rig';

/* ===== detailed stadium kit: tiered stands with seats + varied crowd (scarves, raised arms, hair), roof trusses, floodlights, flags, dugouts, LED boards ===== */
const SKINS = ['#EAC09B', '#D9A07A', '#8A5A3A', '#F2CDB0', '#5E3A24', '#C68B62'].map((c) => new THREE.Color(c));
const SHIRTS = ['#C8102E', '#C8102E', '#C8102E', '#A60C25', '#E5E5E8', '#1B1B1F', '#C8102E', '#D93A4E'].map((c) => new THREE.Color(c));
const HAIRS = ['#1B120C', '#3A2A1C', '#6A4A2A', '#B79A6A', '#8A8A8E', '#0E0E10'].map((c) => new THREE.Color(c));
const SCARF = ['#FFFFFF', '#C8102E', '#111111', '#FFD84A'].map((c) => new THREE.Color(c));

type Fan = {px: number; base: number; pz: number; h: number; lean: number; raiseL: boolean; raiseR: boolean; phase: number; arm: number; scarf: boolean; skin: number; shirt: number; hair: number; sc: number; seatC: number};
/** tiered stand: animated crowd (bobbing, jeering raised arms) + objects thrown onto the pitch (cups, bottles, scarves) */
export const Stand: React.FC<{w?: number; rows?: number; position?: [number, number, number]; rotY?: number; seed?: string; roof?: boolean; mood?: 'sad' | 'wild' | 'jeer'; t?: number; thrown?: number}> = ({w = 16, rows = 10, position = [0, 0, 0], rotY = 0, seed = 's', roof = false, mood = 'sad', t = 0, thrown = 0}) => {
  const cols = w * 2, n = cols * rows;
  const heads = useRef<THREE.InstancedMesh>(null), bodies = useRef<THREE.InstancedMesh>(null), hairs = useRef<THREE.InstancedMesh>(null), arms = useRef<THREE.InstancedMesh>(null), scarves = useRef<THREE.InstancedMesh>(null), seats = useRef<THREE.InstancedMesh>(null);
  const cups = useRef<THREE.InstancedMesh>(null), bottles = useRef<THREE.InstancedMesh>(null), cloth = useRef<THREE.InstancedMesh>(null);
  const fans = useMemo<Fan[]>(() => { const out: Fan[] = []; for (let r = 0; r < rows; r++) for (let x = 0; x < cols; x++) { const i = r * cols + x, R = (k: string) => random(`${seed}${k}${i}`); out.push({px: (x - w) * 0.5 + 0.25 + (R('jx') - 0.5) * 0.1, base: 0.5 + r * 0.62, pz: -r * 0.85 + (R('jz') - 0.5) * 0.08, h: 0.9 + R('h') * 0.2, lean: R('l'), raiseL: mood === 'sad' ? R('a') > 0.88 : R('a') > 0.35, raiseR: mood === 'sad' ? false : R('b') > 0.4, phase: R('p') * 6.28, arm: R('ax'), scarf: R('sc') > 0.62, skin: Math.floor(R('s') * SKINS.length), shirt: Math.floor(R('k') * SHIRTS.length), hair: Math.floor(R('hc') * HAIRS.length), sc: Math.floor(R('scc') * SCARF.length), seatC: R('seat')}); } return out; }, [w, rows, seed, mood, cols]);
  const objs = useMemo(() => Array.from({length: thrown}).map((_, i) => { const R = (k: string) => random(`${seed}th${k}${i}`); return {row: Math.floor(R('r') * rows), x: (R('x') - 0.5) * w, vx: (R('vx') - 0.5) * 3.4, vy: 4.5 + R('vy') * 3.2, vz: 3.2 + R('vz') * 5.5, per: 1.6 + R('per') * 1.4, ph: R('ph') * 3, kind: Math.floor(R('k') * 3), spin: 4 + R('sp') * 10}; }), [thrown, seed, rows, w]);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(1, 1, 1), pos = new THREE.Vector3();
    let a = 0, sI = 0; const setc = (mesh: THREE.InstancedMesh, i: number, c: THREE.Color) => mesh.setColorAt(i, c);
    fans.forEach((f, i) => {
      const jump = mood === 'sad' ? 0.008 * Math.sin(t * 2 + f.phase) : mood === 'wild' ? Math.max(0, Math.sin(t * 9 + f.phase)) * 0.22 : Math.abs(Math.sin(t * 6.5 + f.phase)) * 0.09;
      const lean = mood === 'sad' ? 0.18 + f.lean * 0.2 : (f.lean - 0.5) * 0.3 + (mood === 'jeer' ? 0.1 * Math.sin(t * 6 + f.phase) : 0);
      m.compose(pos.set(f.px, f.base + 0.28 + jump, f.pz), q.setFromEuler(e.set(lean * 0.4, 0, 0)), sc.set(1, f.h, 1)); bodies.current!.setMatrixAt(i, m); setc(bodies.current!, i, SHIRTS[f.shirt]);
      m.compose(pos.set(f.px, f.base + 0.64 + jump + 0.04 * (f.h - 1) * 5, f.pz + lean * 0.12), q.identity(), sc.set(1, 1.05, 1)); heads.current!.setMatrixAt(i, m); setc(heads.current!, i, SKINS[f.skin]);
      m.compose(pos.set(f.px, f.base + 0.7 + jump + 0.04 * (f.h - 1) * 5, f.pz + lean * 0.12 - 0.015), q.identity(), sc.set(1, 0.8, 1)); hairs.current!.setMatrixAt(i, m); setc(hairs.current!, i, HAIRS[f.hair]);
      for (const side of [-1, 1]) {
        const on = side < 0 ? f.raiseL : f.raiseR; if (!on || a >= n) continue;
        const wave = mood === 'sad' ? 0 : Math.sin(t * 8 + f.phase + side) * 0.35;
        if (mood === 'sad') m.compose(pos.set(f.px + side * 0.17, f.base + 0.62 + jump, f.pz + 0.12), q.setFromEuler(e.set(0.3, 0, -side * 0.25)), sc.set(1, 1, 1));
        else m.compose(pos.set(f.px + side * (0.2 + wave * 0.1), f.base + 0.86 + jump, f.pz), q.setFromEuler(e.set(0, 0, -side * (0.35 + wave))), sc.set(1, 1, 1));
        arms.current!.setMatrixAt(a, m); setc(arms.current!, a, SKINS[f.skin]); a++;
      }
      if (f.scarf) { m.compose(pos.set(f.px, f.base + 0.46 + jump, f.pz + 0.19), q.setFromEuler(e.set(0, 0, mood === 'sad' ? 0 : 0.2 * Math.sin(t * 6 + f.phase))), sc.set(1, 1, 1)); scarves.current!.setMatrixAt(sI, m); setc(scarves.current!, sI, SCARF[f.sc]); sI++; }
      m.compose(pos.set(f.px, f.base, f.pz), q.identity(), sc.set(1, 1, 1)); seats.current!.setMatrixAt(i, m); setc(seats.current!, i, f.seatC > 0.97 ? new THREE.Color('#EEEEEE') : new THREE.Color('#7A0C1E'));
    });
    for (let k = a; k < n; k++) { m.makeScale(0, 0, 0); arms.current!.setMatrixAt(k, m); }
    for (let k = sI; k < n; k++) { m.makeScale(0, 0, 0); scarves.current!.setMatrixAt(k, m); }
    for (const mesh of [heads.current!, bodies.current!, hairs.current!, arms.current!, scarves.current!, seats.current!]) { mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true; }
    if (thrown > 0) {
      const cnt = [0, 0, 0]; const meshes = [cups.current!, bottles.current!, cloth.current!];
      objs.forEach((o) => { const tau = (((t * 1 + o.ph) % o.per) + o.per) % o.per; const st = new THREE.Vector3(o.x, 0.5 + o.row * 0.62 + 0.9, -o.row * 0.85); const p = pos.set(st.x + o.vx * tau, st.y + o.vy * tau - 4.9 * tau * tau, st.z + o.vz * tau); if (p.y < 0.1) { m.makeScale(0, 0, 0); } else m.compose(p, q.setFromEuler(e.set(tau * o.spin, tau * o.spin * 0.7, tau * 2)), sc.set(1, 1, 1)); meshes[o.kind].setMatrixAt(cnt[o.kind]++, m); });
      meshes.forEach((mesh, k) => { for (let j = cnt[k]; j < thrown; j++) { m.makeScale(0, 0, 0); mesh.setMatrixAt(j, m); } mesh.instanceMatrix.needsUpdate = true; });
    }
  }, [fans, objs, t, mood, n, thrown]);
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      <instancedMesh ref={bodies} args={[undefined as any, undefined as any, n]}><capsuleGeometry args={[0.19, 0.28, 4, 10]} /><meshStandardMaterial roughness={0.85} /></instancedMesh>
      <instancedMesh ref={heads} args={[undefined as any, undefined as any, n]}><sphereGeometry args={[0.115, 12, 10]} /><meshStandardMaterial roughness={0.6} /></instancedMesh>
      <instancedMesh ref={hairs} args={[undefined as any, undefined as any, n]}><sphereGeometry args={[0.122, 10, 8, 0, 6.283, 0, 1.5]} /><meshStandardMaterial roughness={0.95} /></instancedMesh>
      <instancedMesh ref={arms} args={[undefined as any, undefined as any, n]}><capsuleGeometry args={[0.045, 0.3, 4, 8]} /><meshStandardMaterial roughness={0.6} /></instancedMesh>
      <instancedMesh ref={scarves} args={[undefined as any, undefined as any, n]}><boxGeometry args={[0.3, 0.08, 0.04]} /><meshStandardMaterial roughness={0.9} /></instancedMesh>
      <instancedMesh ref={seats} args={[undefined as any, undefined as any, n]}><boxGeometry args={[0.42, 0.06, 0.4]} /><meshStandardMaterial roughness={0.7} /></instancedMesh>
      {thrown > 0 && <>
        <instancedMesh ref={cups} args={[undefined as any, undefined as any, thrown]}><cylinderGeometry args={[0.1, 0.07, 0.26, 10]} /><meshStandardMaterial color="#F4F4F4" roughness={0.5} /></instancedMesh>
        <instancedMesh ref={bottles} args={[undefined as any, undefined as any, thrown]}><capsuleGeometry args={[0.07, 0.34, 4, 8]} /><meshStandardMaterial color="#3AA0FF" transparent opacity={0.8} roughness={0.2} /></instancedMesh>
        <instancedMesh ref={cloth} args={[undefined as any, undefined as any, thrown]}><boxGeometry args={[0.8, 0.06, 0.2]} /><meshStandardMaterial color="#DA291C" roughness={0.9} /></instancedMesh>
      </>}
      {Array.from({length: rows}).map((_, r) => <group key={r}><mesh position={[0, r * 0.62 + 0.2, -r * 0.85 - 0.05]} receiveShadow><boxGeometry args={[w + 1, 0.4, 0.85]} /><meshStandardMaterial color={r % 2 ? '#8C8C94' : '#7C7C84'} roughness={0.95} /></mesh><mesh position={[0, r * 0.62 + 0.42, -r * 0.85 + 0.38]}><boxGeometry args={[w + 1, 0.04, 0.04]} /><meshStandardMaterial color="#DA291C" /></mesh></group>)}
      <mesh position={[0, rows * 0.3, -rows * 0.85 - 0.3]}><boxGeometry args={[w + 2, rows * 0.7 + 4, 0.5]} /><meshStandardMaterial color="#26262C" roughness={0.9} /></mesh>
      {[-1, 0, 1].map((i) => <mesh key={i} position={[i * (w / 2.2), rows * 0.3 + 0.8, -rows * 0.85]}><boxGeometry args={[1.4, 1.8, 0.3]} /><meshStandardMaterial color="#0B0B0E" /></mesh>)}
      {roof && (
        <group position={[0, rows * 0.62 + 3.2, -rows * 0.4]}>
          <mesh rotation={[0.12, 0, 0]}><boxGeometry args={[w + 6, 0.25, rows * 0.85 + 4]} /><meshStandardMaterial color="#D8DADF" metalness={0.5} roughness={0.4} /></mesh>
          {Array.from({length: Math.floor(w / 2) + 2}).map((_, i) => <mesh key={i} position={[(i - w / 4 - 0.5) * 2.2, -0.9, 0]} rotation={[0.12, 0, 0]}><boxGeometry args={[0.08, 1.6, rows * 0.85 + 3]} /><meshStandardMaterial color="#9AA0AA" metalness={0.6} roughness={0.35} /></mesh>)}
          {Array.from({length: 8}).map((_, i) => <mesh key={`l${i}`} position={[(i - 3.5) * (w / 8), -0.3, 1.0]}><boxGeometry args={[1.6, 0.06, 0.3]} /><meshStandardMaterial color="#fff" emissive="#FFF2D0" emissiveIntensity={3} /></mesh>)}
        </group>
      )}
    </group>
  );
};
export const Floodlight: React.FC<{position: [number, number, number]; h?: number}> = ({position, h = 24}) => (
  <group position={position}>
    <mesh position={[0, h / 2, 0]}><cylinderGeometry args={[0.35, 0.6, h, 10]} /><meshStandardMaterial color="#6A6F7A" metalness={0.6} roughness={0.4} /></mesh>
    <group position={[0, h + 1, 0]}>{Array.from({length: 3}).map((_, r) => Array.from({length: 5}).map((_, c) => <mesh key={`${r}${c}`} position={[(c - 2) * 0.9, (r - 1) * 0.9, 0.3]}><boxGeometry args={[0.8, 0.8, 0.25]} /><meshStandardMaterial color="#fff" emissive="#FFF6DC" emissiveIntensity={4} /></mesh>))}<mesh position={[0, 0, 0]}><boxGeometry args={[5, 3.2, 0.3]} /><meshStandardMaterial color="#2A2E36" /></mesh></group>
  </group>
);
export const CornerFlag: React.FC<{position: [number, number, number]}> = ({position}) => (
  <group position={position}><mesh position={[0, 0.75, 0]}><cylinderGeometry args={[0.015, 0.015, 1.5, 6]} /><meshStandardMaterial color="#fff" /></mesh><mesh position={[0.15, 1.3, 0]}><planeGeometry args={[0.3, 0.22]} /><meshStandardMaterial color="#C8102E" side={THREE.DoubleSide} /></mesh></group>
);
export const Dugout: React.FC<{position: [number, number, number]; rotY?: number}> = ({position, rotY = 0}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh position={[0, 1.2, -0.6]}><boxGeometry args={[6, 2.2, 0.1]} /><meshStandardMaterial color="#2A2A30" /></mesh>
    <mesh position={[0, 2.35, 0]} rotation={[0.1, 0, 0]}><boxGeometry args={[6.4, 0.08, 1.8]} /><meshStandardMaterial color="#9ED8FF" transparent opacity={0.55} roughness={0.1} metalness={0.2} /></mesh>
    {[-3.1, 3.1].map((x) => <mesh key={x} position={[x, 1.2, 0]}><boxGeometry args={[0.08, 2.4, 1.4]} /><meshStandardMaterial color="#444" /></mesh>)}
    <mesh position={[0, 0.5, -0.2]}><boxGeometry args={[5.6, 0.12, 0.5]} /><meshStandardMaterial color="#C8102E" /></mesh>
    {[-2, -1, 0, 1, 2].map((x) => <mesh key={x} position={[x, 0.9, -0.45]}><boxGeometry args={[0.7, 0.8, 0.12]} /><meshStandardMaterial color="#1B1B1F" /></mesh>)}
  </group>
);
/** LED perimeter boards with several generic ads (no real brands) */
export const LedBoards: React.FC<{len?: number; position?: [number, number, number]; rotY?: number; t?: number; first?: string}> = ({len = 40, position = [0, 0, 0], rotY = 0, t = 0, first = 'THEATRE OF NIGHTMARES'}) => {
  const ads = useMemo(() => [first, 'FAN ZONE', 'SEASON TICKETS', 'PIES • TEA • DESPAIR', 'RESILIENCE™'].map((txt, i) => labelTex('ad' + txt, (c, w, h) => { const g = c.createLinearGradient(0, 0, w, 0); g.addColorStop(0, '#12060A'); g.addColorStop(1, ['#1A0A10', '#0A1A2A', '#0F2A12', '#2A1A0A', '#220A2A'][i % 5]); c.fillStyle = g; c.fillRect(0, 0, w, h); c.fillStyle = ['#FFE066', '#7BE06B', '#FF8A3D', '#7FD1FF', '#FF6B9A'][i % 5]; c.font = '900 118px Arial Black, DejaVu Sans, sans-serif'; c.textAlign = 'center'; c.fillText(txt, w / 2, 150); c.strokeStyle = '#C8102E'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10); }, 1536, 220)), [first]);
  const n = Math.ceil(len / 9);
  return <group position={position} rotation={[0, rotY, 0]}>{Array.from({length: n}).map((_, i) => <mesh key={i} position={[(i - (n - 1) / 2) * 9, 0.5, 0]}><planeGeometry args={[8.9, 1.0]} /><meshBasicMaterial map={ads[(i + Math.floor(t * 0.4)) % ads.length]} toneMapped={false} /></mesh>)}{Array.from({length: n}).map((_, i) => <mesh key={`b${i}`} position={[(i - (n - 1) / 2) * 9, 0.5, -0.04]}><boxGeometry args={[8.95, 1.04, 0.06]} /><meshStandardMaterial color="#111" /></mesh>)}</group>;
};
export const BigScreen: React.FC<{position: [number, number, number]; rotY?: number; text?: string; t?: number}> = ({position, rotY = 0, text = 'FULL TIME  0 - 1', t = 0}) => {
  const tx = useMemo(() => labelTex('bs' + text, (c, w, h) => { c.fillStyle = '#05070C'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFE066'; c.font = '900 100px Arial Black, DejaVu Sans, sans-serif'; c.textAlign = 'center'; c.fillText(text, w / 2, 160); }, 1024, 256), [text]);
  return <group position={position} rotation={[0, rotY, 0]}><mesh><boxGeometry args={[10.4, 3.2, 0.3]} /><meshStandardMaterial color="#111" /></mesh><mesh position={[0, 0, 0.16]}><planeGeometry args={[10, 2.8]} /><meshBasicMaterial map={tx} toneMapped={false} /></mesh></group>;
};
