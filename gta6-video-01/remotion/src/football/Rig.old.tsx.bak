import React, {useMemo} from 'react';
import * as THREE from 'three';

/* Procedural articulated footballer (no assets). Units: metres, y up, faces +z. Generic red kit, NO club crest / sponsor marks. */
export type Pose = {
  lean?: number; twist?: number; headNod?: number; headTurn?: number;
  lSh?: [number, number]; lEl?: number; rSh?: [number, number]; rEl?: number;   // shoulder [forward/back x, out z], elbow bend
  lHip?: number; lKnee?: number; rHip?: number; rKnee?: number; hipY?: number; roll?: number; pitch?: number;
};
export type Look = {skin: string; hair?: 'short' | 'bald' | 'afro' | 'buzz' | 'slick'; hairColor?: string; beard?: boolean; beardColor?: string; kit?: string; shorts?: string; socks?: string; num?: string; name?: string; scale?: number; build?: number; hairSize?: number};
export type Face = {mouth?: number; brow?: number; eye?: number; sweat?: number};
const RED = '#C8102E', RED_D = '#8E0A20';

const texCache = new Map<string, THREE.CanvasTexture>();
export const labelTex = (key: string, draw: (c: CanvasRenderingContext2D, w: number, h: number) => void, w = 256, h = 256) => {
  let t = texCache.get(key); if (t) return t;
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d')!, w, h);
  t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; texCache.set(key, t); return t;
};
const BackTex = (name: string, num: string) => labelTex(`back${name}${num}`, (c, w, h) => {
  c.clearRect(0, 0, w, h); c.textAlign = 'center'; c.fillStyle = '#fff'; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = 5;
  c.font = '900 34px Arial Black, DejaVu Sans, sans-serif'; c.strokeText(name, w / 2, 56); c.fillText(name, w / 2, 56);
  c.font = '900 150px Arial Black, DejaVu Sans, sans-serif'; c.strokeText(num, w / 2, 200); c.fillText(num, w / 2, 200);
}, 256, 256);

const M = (color: string, rough = 0.7, metal = 0) => <meshStandardMaterial color={color} roughness={rough} metalness={metal} />;
const Limb: React.FC<{len: number; r0: number; r1: number; color: string; y0?: number}> = ({len, r0, r1, color, y0 = 0}) => (
  <mesh position={[0, y0 - len / 2, 0]} castShadow><cylinderGeometry args={[r0, r1, len, 14]} />{M(color, 0.65)}</mesh>
);

export const Player: React.FC<{look: Look; pose?: Pose; face?: Face; position?: [number, number, number]; rotY?: number; scale?: number; children?: React.ReactNode; wandL?: boolean; wandR?: boolean; held?: React.ReactNode}> = ({look, pose = {}, face = {}, position = [0, 0, 0], rotY = 0, scale = 1, children, wandL, wandR}) => {
  const p = {lean: 0, twist: 0, headNod: 0, headTurn: 0, lSh: [0, 0.12] as [number, number], lEl: 0.2, rSh: [0, 0.12] as [number, number], rEl: 0.2, lHip: 0, lKnee: 0, rHip: 0, rKnee: 0, hipY: 0, roll: 0, pitch: 0, ...pose};
  const f = {mouth: 0.1, brow: 0, eye: 1, sweat: 0, ...face};
  const k = look.kit ?? RED, sh = look.shorts ?? '#F4F4F4', so = look.socks ?? '#161616', b = look.build ?? 1, S = (look.scale ?? 1) * scale;
  const back = useMemo(() => (look.num ? BackTex(look.name ?? '', look.num) : null), [look.name, look.num]);
  const hairC = look.hairColor ?? '#2A1B12';
  const arm = (side: 1 | -1, shoulder: [number, number], elbow: number, wand?: boolean) => (
    <group position={[side * 0.215 * b, 0.34, 0]} rotation={[shoulder[0], 0, side * (shoulder[1])]}>
      <mesh castShadow><sphereGeometry args={[0.075 * b, 12, 10]} />{M(k)}</mesh>
      <Limb len={0.27} r0={0.058 * b} r1={0.05} color={k} />
      <group position={[0, -0.27, 0]} rotation={[-elbow, 0, 0]}>
        <Limb len={0.25} r0={0.047} r1={0.04} color={look.skin} />
        <mesh position={[0, -0.27, 0]} castShadow><sphereGeometry args={[0.052, 12, 10]} />{M(look.skin)}</mesh>
        {wand && <group position={[0, -0.27, 0]} rotation={[-1.1, 0, 0]}><mesh position={[0, -0.16, 0]}><cylinderGeometry args={[0.014, 0.014, 0.48, 8]} /><meshStandardMaterial color="#FF8A1E" emissive="#FF6A00" emissiveIntensity={2.4} /></mesh></group>}
      </group>
    </group>
  );
  const leg = (side: 1 | -1, hip: number, knee: number) => (
    <group position={[side * 0.095 * b, 0, 0]} rotation={[hip, 0, 0]}>
      <mesh position={[0, -0.2, 0]} castShadow><cylinderGeometry args={[0.092 * b, 0.075 * b, 0.4, 14]} />{M(sh, 0.8)}</mesh>
      <group position={[0, -0.4, 0]} rotation={[knee, 0, 0]}>
        <mesh position={[0, -0.02, 0]}><sphereGeometry args={[0.068, 12, 10]} />{M(look.skin)}</mesh>
        <Limb len={0.42} r0={0.062} r1={0.045} color={so} y0={-0.02} />
        <mesh position={[0, -0.455, 0.045]} castShadow><boxGeometry args={[0.095, 0.07, 0.24]} />{M('#111', 0.4, 0.2)}</mesh>
        <mesh position={[0, -0.43, 0.06]}><boxGeometry args={[0.1, 0.02, 0.2]} /><meshStandardMaterial color="#C9F31D" emissive="#9BD100" emissiveIntensity={0.5} /></mesh>
      </group>
    </group>
  );
  const hair = () => {
    const hs = look.hairSize ?? 1;
    switch (look.hair ?? 'short') {
      case 'bald': return null;
      case 'afro': return <mesh position={[0, 0.045 * hs, -0.01]} scale={[1, 0.92, 1]} castShadow><sphereGeometry args={[0.2 * hs, 24, 20]} />{M(hairC, 0.95)}</mesh>;
      case 'buzz': return <mesh position={[0, 0.02, -0.005]}><sphereGeometry args={[0.121, 20, 16, 0, 6.283, 0, 1.45]} />{M(hairC, 0.95)}</mesh>;
      case 'slick': return <mesh position={[0, 0.03, -0.02]} rotation={[-0.25, 0, 0]}><sphereGeometry args={[0.124, 20, 16, 0, 6.283, 0, 1.4]} />{M(hairC, 0.5)}</mesh>;
      default: return <mesh position={[0, 0.03, -0.015]}><sphereGeometry args={[0.127, 20, 16, 0, 6.283, 0, 1.55]} />{M(hairC, 0.9)}</mesh>;
    }
  };
  return (
    <group position={position} rotation={new THREE.Euler(p.pitch, rotY, p.roll, 'YXZ')} scale={S}>
      <group position={[0, 0.95 + p.hipY, 0]}>
        <mesh position={[0, 0.03, 0]} castShadow><boxGeometry args={[0.34 * b, 0.2, 0.2]} />{M(sh, 0.8)}</mesh>
        {leg(1, p.lHip, p.lKnee)}{leg(-1, p.rHip, p.rKnee)}
        <group rotation={[p.lean, p.twist, 0]}>
          <mesh position={[0, 0.27, 0]} scale={[1, 1, 0.68]} castShadow><capsuleGeometry args={[0.165 * b, 0.28, 8, 18]} />{M(k, 0.6)}</mesh>
          <mesh position={[0, 0.1, 0]} scale={[1, 1, 0.68]}><cylinderGeometry args={[0.166 * b, 0.15 * b, 0.05, 18]} />{M(RED_D)}</mesh>
          {back && <mesh position={[0, 0.3, -0.118]} rotation={[0, Math.PI, 0]}><planeGeometry args={[0.3, 0.3]} /><meshBasicMaterial map={back} transparent toneMapped={false} /></mesh>}
          <mesh position={[0, 0.5, 0.02]}><cylinderGeometry args={[0.05, 0.06, 0.1, 10]} />{M(look.skin)}</mesh>
          {arm(1, p.lSh, p.lEl, wandL)}{arm(-1, p.rSh, p.rEl, wandR)}
          <group position={[0, 0.66, 0.02]} rotation={[p.headNod, p.headTurn, 0]}>
            <mesh castShadow scale={[1, 1.08, 1.02]}><sphereGeometry args={[0.118, 28, 22]} />{M(look.skin, 0.6)}</mesh>
            <mesh position={[0, -0.005, 0.12]} scale={[1, 0.8, 1]}><sphereGeometry args={[0.022, 10, 8]} />{M(look.skin, 0.6)}</mesh>
            {hair()}
            {look.beard && <mesh position={[0, -0.07, 0.035]} scale={[1, 0.8, 0.9]}><sphereGeometry args={[0.108, 20, 14, 0, 6.283, 1.65, 1.35]} />{M(look.beardColor ?? hairC, 0.95)}</mesh>}
            {[-1, 1].map((s) => (
              <group key={s} position={[s * 0.045, 0.02, 0.1]}>
                <mesh scale={[1, f.eye, 1]}><sphereGeometry args={[0.024, 12, 10]} /><meshStandardMaterial color="#fff" roughness={0.3} /></mesh>
                <mesh position={[0, 0, 0.018]} scale={[1, f.eye, 1]}><sphereGeometry args={[0.012, 10, 8]} /><meshStandardMaterial color="#111" /></mesh>
                <mesh position={[0, 0.04 + 0.01 * f.brow, 0.006]} rotation={[0, 0, s * f.brow * 0.5]}><boxGeometry args={[0.05, 0.01, 0.01]} />{M(hairC, 0.9)}</mesh>
              </group>
            ))}
            <mesh position={[0, -0.055, 0.108]} scale={[1, 0.3 + f.mouth * 2.2, 0.5]}><sphereGeometry args={[0.03, 12, 10]} /><meshStandardMaterial color="#5A1A18" /></mesh>
            {f.sweat > 0 && <mesh position={[0.1, 0.05 - 0.04 * f.sweat, 0.07]}><sphereGeometry args={[0.014, 8, 8]} /><meshStandardMaterial color="#9FD8FF" emissive="#5FB8FF" emissiveIntensity={0.6} /></mesh>}
          </group>
        </group>
      </group>
      {children}
    </group>
  );
};

/** running / jogging gait: returns a Pose for phase (radians) */
export const gait = (ph: number, amp = 0.8, lean = 0.12): Pose => ({
  lHip: Math.sin(ph) * amp, rHip: -Math.sin(ph) * amp, lKnee: Math.max(0, -Math.sin(ph)) * amp * 1.5 + 0.1, rKnee: Math.max(0, Math.sin(ph)) * amp * 1.5 + 0.1,
  lSh: [-Math.sin(ph) * amp * 0.9, 0.1], rSh: [Math.sin(ph) * amp * 0.9, 0.1], lEl: 0.9, rEl: 0.9, lean, hipY: -Math.abs(Math.cos(ph)) * 0.03 * amp,
});
export const KITS = {
  fernandes: {skin: '#E2B089', hair: 'slick', hairColor: '#2A1B12', beard: true, num: '8', name: 'FERNANDES'} as Look,
  shaw: {skin: '#E8B796', hair: 'short', hairColor: '#4A3426', num: '23', name: 'SHAW'} as Look,
  maguire: {skin: '#E4B592', hair: 'bald', num: '5', name: 'MAGUIRE', build: 1.12, scale: 1.04} as Look,
  sesko: {skin: '#EAC3A2', hair: 'buzz', hairColor: '#C9A46A', num: '30', name: 'ŠEŠKO', scale: 1.08} as Look,
  mate1: {skin: '#7A4E32', hair: 'buzz', hairColor: '#17110D', num: '10', name: 'MATE'} as Look,
  mate2: {skin: '#D9A07A', hair: 'short', hairColor: '#8A5A2B', beard: true, num: '16', name: 'MATE'} as Look,
  mate3: {skin: '#5E3A24', hair: 'short', hairColor: '#120C09', num: '11', name: 'MATE'} as Look,
  mate4: {skin: '#EDC7A8', hair: 'short', hairColor: '#2A1B12', num: '4', name: 'MATE'} as Look,
};
