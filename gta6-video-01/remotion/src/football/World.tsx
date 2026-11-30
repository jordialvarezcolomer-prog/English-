import React, {useMemo} from 'react';
import * as THREE from 'three';
import {Environment, Lightformer} from '@react-three/drei';
import {labelTex, Player, Look, Pose, Face} from './Rig';
import {random} from 'remotion';
import {useThree} from '@react-three/fiber';
import {useLayoutEffect} from 'react';

export const Cam: React.FC<{p: number[]}> = ({p}) => {
  const {camera} = useThree();
  useLayoutEffect(() => { camera.position.set(p[0], p[1], p[2]); (camera as THREE.PerspectiveCamera).fov = p[6]; camera.lookAt(p[3], p[4], p[5]); camera.updateProjectionMatrix(); });
  return null;
};
/** soft studio-ish lighting + cube-map reflections generated from lightformers (no network) */
export const Lights: React.FC<{key1?: number; warm?: boolean; shadow?: boolean; amb?: number; sunPos?: [number, number, number]; sun?: number}> = ({warm, shadow = true, amb = 0.55, sunPos = [6, 12, 6], sun = 2.2}) => (
  <>
    <ambientLight intensity={amb} color={warm ? '#FFE9C8' : '#DCE6FF'} />
    <directionalLight position={sunPos} intensity={sun} castShadow={shadow} shadow-mapSize={[1024, 1024]} shadow-camera-left={-14} shadow-camera-right={14} shadow-camera-top={14} shadow-camera-bottom={-14} shadow-bias={-0.0004} color={warm ? '#FFF1D6' : '#FFFFFF'} />
    <Environment resolution={32}><Lightformer intensity={1.6} position={[0, 6, 2]} scale={[10, 3, 1]} /><Lightformer intensity={0.8} color="#C8102E" position={[-6, 2, 0]} scale={[4, 4, 1]} /><Lightformer intensity={0.7} color="#9FC4FF" position={[6, 2, -2]} scale={[4, 4, 1]} /></Environment>
  </>
);

const grassTex = () => labelTex('grass', (c, w, h) => {
  for (let i = 0; i < 16; i++) { c.fillStyle = i % 2 ? '#2F8F3A' : '#3AA046'; c.fillRect(0, (h / 16) * i, w, h / 16 + 1); }
  for (let i = 0; i < 14000; i++) { c.fillStyle = `rgba(${20 + Math.random() * 30},${90 + Math.random() * 60},${30 + Math.random() * 30},${0.12 + Math.random() * 0.12})`; c.fillRect(Math.random() * w, Math.random() * h, 2, 5 + Math.random() * 5); }
  c.strokeStyle = 'rgba(255,255,255,.92)'; c.lineWidth = 9;
  c.strokeRect(40, 40, w - 80, h - 80); c.beginPath(); c.moveTo(40, h / 2); c.lineTo(w - 40, h / 2); c.stroke();
  c.beginPath(); c.arc(w / 2, h / 2, 190, 0, 6.283); c.stroke(); c.fillStyle = '#fff'; c.beginPath(); c.arc(w / 2, h / 2, 12, 0, 6.283); c.fill();
  for (const y0 of [40, h - 40]) { const d = y0 < h / 2 ? 1 : -1; c.strokeRect(w / 2 - 330, d > 0 ? 40 : h - 40 - 330, 660, 330); c.strokeRect(w / 2 - 150, d > 0 ? 40 : h - 40 - 120, 300, 120); }
}, 1024, 1536);
/** pitch: x width 68 (-34..34), z length 105 (-52..52). Pitch long axis = z. */
export const Pitch: React.FC<{lit?: number}> = ({lit = 1}) => {
  const tx = useMemo(grassTex, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[68, 105]} /><meshStandardMaterial map={tx} roughness={0.95} color={new THREE.Color().setScalar(lit)} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}><planeGeometry args={[400, 400]} /><meshStandardMaterial color="#1B5E25" /></mesh>
    </group>
  );
};
export const Goal: React.FC<{position?: [number, number, number]; rotY?: number}> = ({position = [0, 0, 0], rotY = 0}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    {[-3.66, 3.66].map((x) => <mesh key={x} position={[x, 1.22, 0]} castShadow><cylinderGeometry args={[0.06, 0.06, 2.44, 10]} /><meshStandardMaterial color="#fff" /></mesh>)}
    <mesh position={[0, 2.44, 0]} rotation={[0, 0, Math.PI / 2]} castShadow><cylinderGeometry args={[0.06, 0.06, 7.32, 10]} /><meshStandardMaterial color="#fff" /></mesh>
    <mesh position={[0, 1.22, -1.4]}><planeGeometry args={[7.32, 2.44, 18, 8]} /><meshBasicMaterial color="#fff" wireframe transparent opacity={0.4} /></mesh>
    <mesh position={[-3.66, 1.22, -0.7]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[1.4, 2.44, 4, 8]} /><meshBasicMaterial color="#fff" wireframe transparent opacity={0.35} /></mesh>
    <mesh position={[3.66, 1.22, -0.7]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[1.4, 2.44, 4, 8]} /><meshBasicMaterial color="#fff" wireframe transparent opacity={0.35} /></mesh>
  </group>
);
export const Ball: React.FC<{position: [number, number, number]; spin?: number}> = ({position, spin = 0}) => (
  <mesh position={position} rotation={[spin, spin * 0.7, 0]} castShadow><icosahedronGeometry args={[0.11, 1]} /><meshStandardMaterial color="#fff" roughness={0.4} flatShading /></mesh>
);
export const AdBoards: React.FC<{len?: number; z?: number; offset?: number; rotY?: number; x?: number; txt?: string}> = ({len = 40, z = 0, rotY = 0, x = 0, offset = 0, txt = 'THEATRE OF NIGHTMARES'}) => {
  const tx = useMemo(() => labelTex('led' + txt, (c, w, h) => { c.fillStyle = '#12060A'; c.fillRect(0, 0, w, h); c.fillStyle = '#FFE066'; c.font = '900 120px Arial Black, DejaVu Sans, sans-serif'; c.textAlign = 'center'; c.fillText(txt, w / 2, 160); c.strokeStyle = '#C8102E'; c.lineWidth = 12; c.strokeRect(6, 6, w - 12, h - 12); }, 1536, 220), [txt]);
  const t2 = useMemo(() => { const t = tx.clone(); t.needsUpdate = true; t.wrapS = THREE.RepeatWrapping; t.repeat.set(len / 12, 1); return t; }, [tx, len]);
  t2.offset.x = offset;
  return <mesh position={[x, 0.45, z]} rotation={[0, rotY, 0]}><planeGeometry args={[len, 0.9]} /><meshBasicMaterial map={t2} toneMapped={false} /></mesh>;
};
/** tiered stand with an instanced crowd of red-clad fans */
export const Crowd: React.FC<{w?: number; rows?: number; position?: [number, number, number]; rotY?: number; mood?: number; seed?: string}> = ({w = 30, rows = 9, position = [0, 0, 0], rotY = 0, seed = 'c'}) => {
  const n = w * 2 * rows; const hm = React.useRef<THREE.InstancedMesh>(null), bm = React.useRef<THREE.InstancedMesh>(null);
  const cols = useMemo(() => ['#C8102E', '#C8102E', '#C8102E', '#9E0B22', '#E8E8E8', '#1B1B1B', '#C8102E'].map((c) => new THREE.Color(c)), []);
  const skins = useMemo(() => ['#EAC09B', '#D9A07A', '#8A5A3A', '#F2CDB0', '#5E3A24'].map((c) => new THREE.Color(c)), []);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4(); let i = 0;
    for (let r = 0; r < rows; r++) for (let x = 0; x < w * 2; x++) {
      const px = (x - w) * 0.5 + (random(`${seed}jx${i}`) - 0.5) * 0.12, py = 0.5 + r * 0.62 + 0.0, pz = -r * 0.85;
      m.makeTranslation(px, py + 0.62, pz); hm.current!.setMatrixAt(i, m); hm.current!.setColorAt(i, skins[Math.floor(random(`${seed}s${i}`) * skins.length)]);
      m.makeTranslation(px, py + 0.28, pz); bm.current!.setMatrixAt(i, m); bm.current!.setColorAt(i, cols[Math.floor(random(`${seed}k${i}`) * cols.length)]);
      i++;
    }
    hm.current!.instanceMatrix.needsUpdate = true; bm.current!.instanceMatrix.needsUpdate = true; if (hm.current!.instanceColor) hm.current!.instanceColor.needsUpdate = true; if (bm.current!.instanceColor) bm.current!.instanceColor.needsUpdate = true;
  }, [w, rows, seed, cols, skins]);
  return (
    <group position={position} rotation={[0, rotY, 0]}>
      <instancedMesh ref={hm} args={[undefined as any, undefined as any, n]}><sphereGeometry args={[0.13, 10, 8]} /><meshStandardMaterial roughness={0.7} /></instancedMesh>
      <instancedMesh ref={bm} args={[undefined as any, undefined as any, n]}><capsuleGeometry args={[0.2, 0.3, 4, 8]} /><meshStandardMaterial roughness={0.8} /></instancedMesh>
      {Array.from({length: rows}).map((_, r) => <mesh key={r} position={[0, r * 0.62 + 0.18, -r * 0.85 - 0.1]} receiveShadow><boxGeometry args={[w + 1, 0.36, 0.8]} /><meshStandardMaterial color={r % 2 ? '#7A0C1E' : '#8E0F24'} roughness={0.9} /></mesh>)}
      <mesh position={[0, rows * 0.3, -rows * 0.85 - 0.5]}><boxGeometry args={[w + 2, rows * 0.7 + 3, 0.6]} /><meshStandardMaterial color="#2A2A30" /></mesh>
    </group>
  );
};
export const Rain: React.FC<{t: number; n?: number; area?: [number, number, number]; center?: [number, number, number]}> = ({t, n = 260, area = [30, 16, 30], center = [0, 8, 0]}) => {
  const geo = useMemo(() => { const g = new THREE.BufferGeometry(); const p = new Float32Array(n * 6); for (let i = 0; i < n; i++) { const x = (random(`rx${i}`) - 0.5) * area[0], z = (random(`rz${i}`) - 0.5) * area[2], y = random(`ry${i}`) * area[1]; p.set([x, y, z, x - 0.05, y - 0.5, z], i * 6); } g.setAttribute('position', new THREE.BufferAttribute(p, 3)); return g; }, [n, area]);
  return <lineSegments geometry={geo} position={[center[0], center[1] - ((t * 9) % area[1]), center[2]]}><lineBasicMaterial color="#B8C8DD" transparent opacity={0.4} /></lineSegments>;
};
/** generic spectator / extra built from the footballer rig (casual red shirt, no number) */
export const Fan: React.FC<{look?: Partial<Look>; pose?: Pose; face?: Face; position: [number, number, number]; rotY?: number; seated?: boolean; scale?: number; children?: React.ReactNode}> = ({look, pose, face, position, rotY = 0, seated = true, scale = 1, children}) => {
  const lk: Look = {skin: '#E6B793', hair: 'short', hairColor: '#2A1B12', kit: '#C8102E', shorts: '#2B2F3A', socks: '#2B2F3A', ...look};
  const ps: Pose = seated ? {hipY: -0.42, lHip: -1.5, rHip: -1.5, lKnee: 1.5, rKnee: 1.5, ...pose} : (pose ?? {});
  return <Player look={lk} pose={ps} face={face} position={position} rotY={rotY} scale={scale}>{children}</Player>;
};
export const Seat: React.FC<{position: [number, number, number]; rotY?: number}> = ({position, rotY = 0}) => (
  <group position={position} rotation={[0, rotY, 0]}>
    <mesh position={[0, 0.45, 0]}><boxGeometry args={[0.5, 0.08, 0.5]} /><meshStandardMaterial color="#9E0B22" roughness={0.6} /></mesh>
    <mesh position={[0, 0.8, -0.24]}><boxGeometry args={[0.5, 0.7, 0.08]} /><meshStandardMaterial color="#9E0B22" roughness={0.6} /></mesh>
    <mesh position={[0, 0.22, 0]}><boxGeometry args={[0.1, 0.44, 0.1]} /><meshStandardMaterial color="#333" /></mesh>
  </group>
);
export const SignBoard: React.FC<{text: string[]; w?: number; h?: number; position: [number, number, number]; rotation?: [number, number, number]; bg?: string; fg?: string; id: string; stick?: boolean}> = ({text, w = 1.1, h = 0.7, position, rotation = [0, 0, 0], bg = '#FFF8E1', fg = '#C8102E', id, stick = true}) => {
  const tx = useMemo(() => labelTex('sign' + id, (c, W, H) => { c.fillStyle = bg; c.fillRect(0, 0, W, H); c.strokeStyle = fg; c.lineWidth = 14; c.strokeRect(7, 7, W - 14, H - 14); c.fillStyle = fg; c.textAlign = 'center'; let fs = Math.min(110, (H - 60) / text.length * 0.92); c.font = `900 ${fs}px Arial Black, DejaVu Sans, sans-serif`; while (fs > 20 && Math.max(...text.map((l) => c.measureText(l).width)) > W - 50) { fs -= 4; c.font = `900 ${fs}px Arial Black, DejaVu Sans, sans-serif`; } text.forEach((l, i) => c.fillText(l, W / 2, 30 + fs * (i + 0.85) + i * 8)); }, 768, 480), [id]);
  return <group position={position} rotation={rotation}><mesh castShadow><boxGeometry args={[w, h, 0.03]} /><meshStandardMaterial color="#8A6A3A" /></mesh><mesh position={[0, 0, 0.018]}><planeGeometry args={[w * 0.96, h * 0.94]} /><meshBasicMaterial map={tx} toneMapped={false} /></mesh>{stick && <mesh position={[0, -h / 2 - 0.3, -0.02]}><cylinderGeometry args={[0.02, 0.02, 0.62, 8]} /><meshStandardMaterial color="#7A5A2A" /></mesh>}</group>;
};
