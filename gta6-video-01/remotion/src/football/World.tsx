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

const lcg = (seed: number) => { let x = seed; return () => { x = (x * 1664525 + 1013904223) % 4294967296; return x / 4294967296; }; };
const makeGrass = () => {
  const w = 1536, h = 2304, r = lcg(7);
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d')!;
  const bc = document.createElement('canvas'); bc.width = w; bc.height = h; const b = bc.getContext('2d')!; b.fillStyle = '#808080'; b.fillRect(0, 0, w, h);
  const stripes = 21;
  for (let i = 0; i < stripes; i++) { const g = c.createLinearGradient(0, 0, w, 0); const hi = i % 2 ? '#3F9A3C' : '#2F7F31'; g.addColorStop(0, hi); g.addColorStop(1, hi); c.fillStyle = hi; c.fillRect(0, (h / stripes) * i, w, h / stripes + 1); const e = c.createLinearGradient(0, (h / stripes) * i, 0, (h / stripes) * (i + 1)); e.addColorStop(0, 'rgba(0,0,0,.07)'); e.addColorStop(0.5, 'rgba(255,255,255,.03)'); e.addColorStop(1, 'rgba(0,0,0,.07)'); c.fillStyle = e; c.fillRect(0, (h / stripes) * i, w, h / stripes); }
  for (let i = 0; i < 520; i++) { const x = r() * w, y = r() * h, rad = 40 + r() * 170; const g = c.createRadialGradient(x, y, 0, x, y, rad); const dark = r() > 0.5; g.addColorStop(0, dark ? 'rgba(10,50,16,.18)' : 'rgba(150,200,80,.12)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(x - rad, y - rad, rad * 2, rad * 2); }
  for (let i = 0; i < 90000; i++) { const x = r() * w, y = r() * h, len = 4 + r() * 9, a = (r() - 0.5) * 0.5 + Math.PI / 2; const tone = r(); c.strokeStyle = tone > 0.66 ? `rgba(${70 + r() * 40},${150 + r() * 50},${50 + r() * 30},.55)` : tone > 0.33 ? `rgba(${20 + r() * 20},${80 + r() * 40},${28 + r() * 20},.5)` : `rgba(${120 + r() * 40},${180 + r() * 40},${70 + r() * 30},.35)`; c.lineWidth = 1 + r() * 0.8; c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(a) * len, y - Math.sin(a) * len); c.stroke(); if (i % 3 === 0) { b.strokeStyle = r() > 0.5 ? 'rgba(255,255,255,.5)' : 'rgba(0,0,0,.5)'; b.lineWidth = 1.2; b.beginPath(); b.moveTo(x, y); b.lineTo(x + Math.cos(a) * len, y - Math.sin(a) * len); b.stroke(); } }
  const wear = (x: number, y: number, rx: number, ry: number) => { const g = c.createRadialGradient(x, y, 0, x, y, rx); g.addColorStop(0, 'rgba(96,78,40,.5)'); g.addColorStop(0.6, 'rgba(110,100,50,.22)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.save(); c.translate(x, y); c.scale(1, ry / rx); c.translate(-x, -y); c.fillStyle = g; c.fillRect(x - rx, y - rx, rx * 2, rx * 2); c.restore(); };
  wear(w / 2, 150, 260, 140); wear(w / 2, h - 150, 260, 140); wear(w / 2, h / 2, 120, 120); wear(260, h / 2, 150, 300); wear(w - 260, h / 2, 150, 300);
  c.lineCap = 'round'; c.strokeStyle = 'rgba(245,245,240,.95)'; c.lineWidth = 10;
  const line = (f: () => void) => { c.beginPath(); f(); c.stroke(); };
  line(() => c.rect(46, 46, w - 92, h - 92)); line(() => { c.moveTo(46, h / 2); c.lineTo(w - 46, h / 2); }); line(() => c.arc(w / 2, h / 2, 210, 0, 6.283));
  for (const top of [true, false]) { const y0 = top ? 46 : h - 46, d = top ? 1 : -1; line(() => c.rect(w / 2 - 370, top ? y0 : y0 - 370, 740, 370)); line(() => c.rect(w / 2 - 165, top ? y0 : y0 - 130, 330, 130)); line(() => c.arc(w / 2, y0 + d * 250, 210, top ? 0.64 : Math.PI + 0.64, top ? 2.5 : Math.PI + 2.5)); c.fillStyle = '#F4F4EE'; c.beginPath(); c.arc(w / 2, y0 + d * 250, 11, 0, 6.283); c.fill(); }
  c.fillStyle = '#F4F4EE'; c.beginPath(); c.arc(w / 2, h / 2, 13, 0, 6.283); c.fill();
  c.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 26000; i++) { c.fillStyle = `rgba(0,0,0,${0.1 + r() * 0.25})`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 2 + r() * 5); } c.globalCompositeOperation = 'source-over';
  const bg = c.createLinearGradient(0, 0, w, 0); bg.addColorStop(0, 'rgba(0,20,0,.22)'); bg.addColorStop(0.12, 'rgba(0,0,0,0)'); bg.addColorStop(0.88, 'rgba(0,0,0,0)'); bg.addColorStop(1, 'rgba(0,20,0,.22)'); c.fillStyle = bg; c.fillRect(0, 0, w, h);
  const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; tx.wrapS = tx.wrapT = THREE.ClampToEdgeWrapping;
  const bm = new THREE.CanvasTexture(bc); bm.anisotropy = 8;
  return {tx, bm};
};
let GRASS: ReturnType<typeof makeGrass> | null = null;
/** pitch: x width 68 (-34..34), z length 105 (-52..52). Pitch long axis = z. Painted lines, mow stripes, worn goalmouths, blade-level bump. */
export const Pitch: React.FC<{lit?: number}> = ({lit = 1}) => {
  const g = useMemo(() => (GRASS ??= makeGrass()), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[68, 105]} /><meshStandardMaterial map={g.tx} bumpMap={g.bm} bumpScale={1.4} roughness={0.96} color={new THREE.Color().setScalar(lit)} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}><planeGeometry args={[400, 400]} /><meshStandardMaterial color="#1E5C27" roughness={1} /></mesh>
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
let BALLGEO: THREE.BufferGeometry | null = null;
const ballGeo = () => {
  if (BALLGEO) return BALLGEO;
  const g = new THREE.IcosahedronGeometry(1, 2).toNonIndexed(); const pos = g.attributes.position, col = new Float32Array(pos.count * 3), nor = new Float32Array(pos.count * 3);
  const ico = new THREE.IcosahedronGeometry(1, 0), vs: THREE.Vector3[] = []; for (let i = 0; i < ico.attributes.position.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(ico.attributes.position, i); if (!vs.some((q) => q.distanceTo(v) < 1e-3)) vs.push(v); }
  for (let f = 0; f < pos.count; f += 3) {
    const cen = new THREE.Vector3(); for (let k = 0; k < 3; k++) cen.add(new THREE.Vector3().fromBufferAttribute(pos, f + k)); cen.normalize();
    const d = Math.min(...vs.map((q) => q.angleTo(cen))), dark = d < 0.37, mid = d >= 0.37 && d < 0.43;
    for (let k = 0; k < 3; k++) { const v = new THREE.Vector3().fromBufferAttribute(pos, f + k).normalize(); nor.set([v.x, v.y, v.z], (f + k) * 3); const c = dark ? 0.06 : mid ? 0.55 : 0.97; col.set([c, c, c], (f + k) * 3); }
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); return (BALLGEO = g);
};
export const Ball: React.FC<{position: [number, number, number]; spin?: number; spinAxis?: [number, number, number]}> = ({position, spin = 0, spinAxis = [1, 0, 0.4]}) => (
  <group position={position}><mesh rotation={new THREE.Euler(spin * spinAxis[0], spin * 0.6, spin * spinAxis[2])} scale={0.11} castShadow geometry={ballGeo()}><meshStandardMaterial vertexColors roughness={0.32} metalness={0.05} /></mesh></group>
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
