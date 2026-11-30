import React, {useMemo} from 'react';
import * as THREE from 'three';

/* Procedural articulated footballer (no assets). Units: metres, y up, faces +z. Generic red kit, NO club crest / sponsor marks. */
export type Pose = {
  lean?: number; twist?: number; headNod?: number; headTurn?: number; headTilt?: number;
  lSh?: [number, number]; lEl?: number; rSh?: [number, number]; rEl?: number;
  lHip?: number; lKnee?: number; rHip?: number; rKnee?: number; hipY?: number; roll?: number; pitch?: number; fistL?: number; fistR?: number; lookX?: number; lookY?: number;
};
export type Look = {skin: string; hair?: 'short' | 'bald' | 'afro' | 'buzz' | 'slick' | 'curly'; hairColor?: string; beard?: boolean; beardColor?: string; stubble?: boolean; kit?: string; trim?: string; shorts?: string; socks?: string; num?: string; name?: string; scale?: number; build?: number; hairSize?: number; iris?: string; glasses?: boolean; boots?: string; armband?: boolean};
export type Face = {mouth?: number; brow?: number; eye?: number; sweat?: number; smile?: number};
const RED = '#DA291C', RED_D = '#8E1710';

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
const shade = (hex: string, k: number) => { const c = new THREE.Color(hex); c.multiplyScalar(k); return '#' + c.getHexString(); };
/** fabric texture: fine vertical weave + subtle darker side panels, no logos */
const FabricTex = (kit: string) => labelTex('fab' + kit, (c, w, h) => {
  c.fillStyle = kit; c.fillRect(0, 0, w, h);
  for (let x = 0; x < w; x += 6) { c.fillStyle = x % 12 ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.06)'; c.fillRect(x, 0, 3, h); }
  const g = c.createLinearGradient(0, 0, w, 0); g.addColorStop(0, 'rgba(0,0,0,.28)'); g.addColorStop(0.18, 'rgba(0,0,0,0)'); g.addColorStop(0.82, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.28)'); c.fillStyle = g; c.fillRect(0, 0, w, h);
  const v = c.createLinearGradient(0, 0, 0, h); v.addColorStop(0, 'rgba(255,255,255,.08)'); v.addColorStop(1, 'rgba(0,0,0,.18)'); c.fillStyle = v; c.fillRect(0, 0, w, h);
}, 128, 128);

const M = (color: string, rough = 0.7, metal = 0) => <meshStandardMaterial color={color} roughness={rough} metalness={metal} />;
const Seg: React.FC<{len: number; r0: number; r1: number; color: string; y0?: number; tex?: THREE.Texture}> = ({len, r0, r1, color, y0 = 0, tex}) => (
  <mesh position={[0, y0 - len / 2, 0]} castShadow><cylinderGeometry args={[r0, r1, len, 16]} /><meshStandardMaterial color={tex ? '#fff' : color} map={tex} roughness={0.65} /></mesh>
);
const Hand: React.FC<{skin: string; fist: number; wand?: boolean}> = ({skin, fist: f0, wand}) => { const fist = wand ? 1 : f0; return (
  <group>
    <mesh scale={[1, 1.05, 0.62]} castShadow><sphereGeometry args={[0.046, 14, 12]} />{M(skin, 0.6)}</mesh>
    {[-0.027, -0.009, 0.009, 0.027].map((x, i) => (
      <group key={i} position={[x, -0.035, 0.0]} rotation={[-fist * 1.55, 0, 0]}>
        <mesh position={[0, -0.022, 0]}><capsuleGeometry args={[0.0095, 0.03 + (i === 1 || i === 2 ? 0.006 : 0), 4, 8]} />{M(skin, 0.6)}</mesh>
        <group position={[0, -0.045, 0]} rotation={[-fist * 1.2, 0, 0]}><mesh position={[0, -0.015, 0]}><capsuleGeometry args={[0.0085, 0.02, 4, 8]} />{M(skin, 0.6)}</mesh></group>
      </group>
    ))}
    <group position={[0.045, -0.01, 0.014]} rotation={[0, 0, 0.6 + fist * 0.4]}><mesh position={[0, -0.02, 0]}><capsuleGeometry args={[0.011, 0.03, 4, 8]} />{M(skin, 0.6)}</mesh></group>
    {wand && <group position={[0, -0.04, 0.012]} rotation={[0, 0, Math.PI / 2 + 0.25]}><mesh><cylinderGeometry args={[0.016, 0.016, 0.62, 12]} /><meshStandardMaterial color="#FF8A1E" emissive="#FF6A00" emissiveIntensity={2.6} /></mesh><mesh position={[0, 0.31, 0]}><sphereGeometry args={[0.022, 10, 8]} /><meshStandardMaterial color="#FFE0A8" emissive="#FFC070" emissiveIntensity={3.2} /></mesh><mesh position={[0, -0.31, 0]}><sphereGeometry args={[0.02, 10, 8]} /><meshStandardMaterial color="#FFE0A8" emissive="#FFC070" emissiveIntensity={3.2} /></mesh></group>}
  </group>
); };
const Boot: React.FC<{color: string; accent: string}> = ({color, accent}) => (
  <group position={[0, -0.455, 0.045]}>
    <mesh castShadow scale={[1, 1, 1]}><boxGeometry args={[0.092, 0.07, 0.2]} />{M(color, 0.35, 0.25)}</mesh>
    <mesh position={[0, -0.005, 0.11]} scale={[1, 0.8, 1]}><sphereGeometry args={[0.046, 12, 10]} />{M(color, 0.35, 0.25)}</mesh>
    <mesh position={[0, 0.045, -0.06]}><boxGeometry args={[0.09, 0.05, 0.08]} />{M(color, 0.4, 0.2)}</mesh>
    <mesh position={[0, -0.04, 0.02]}><boxGeometry args={[0.096, 0.016, 0.27]} />{M('#EFEFEF', 0.5)}</mesh>
    <mesh position={[0, 0.0, 0.03]}><boxGeometry args={[0.094, 0.012, 0.1]} /><meshStandardMaterial color={accent} emissive={accent} emissiveIntensity={0.5} /></mesh>
    {[[-0.03, -0.05, 0.1], [0.03, -0.05, 0.1], [-0.03, -0.05, -0.04], [0.03, -0.05, -0.04]].map((p, i) => <mesh key={i} position={p as [number, number, number]}><cylinderGeometry args={[0.008, 0.01, 0.018, 6]} />{M('#222', 0.5)}</mesh>)}
  </group>
);

export const Player: React.FC<{look: Look; pose?: Pose; face?: Face; position?: [number, number, number]; rotY?: number; scale?: number; children?: React.ReactNode; wandL?: boolean; wandR?: boolean}> = ({look, pose = {}, face = {}, position = [0, 0, 0], rotY = 0, scale = 1, children, wandL, wandR}) => {
  const p = {lean: 0, twist: 0, headNod: 0, headTurn: 0, headTilt: 0, lSh: [0, 0.12] as [number, number], lEl: 0.2, rSh: [0, 0.12] as [number, number], rEl: 0.2, lHip: 0, lKnee: 0, rHip: 0, rKnee: 0, hipY: 0, roll: 0, pitch: 0, fistL: 0.3, fistR: 0.3, lookX: 0, lookY: 0, ...pose};
  const f = {mouth: 0.1, brow: 0, eye: 1, sweat: 0, smile: 0, ...face};
  const k = look.kit ?? RED, trim = look.trim ?? '#0E0E0E', sh = look.shorts ?? '#F4F4F4', so = look.socks ?? '#161616', b = look.build ?? 1, S = (look.scale ?? 1) * scale;
  const back = useMemo(() => (look.num ? BackTex(look.name ?? '', look.num) : null), [look.name, look.num]);
  const fab = useMemo(() => FabricTex(k), [k]);
  const hairC = look.hairColor ?? '#2A1B12', iris = look.iris ?? '#5A3A22', skinD = shade(look.skin, 0.88);
  const hs = look.hairSize ?? 1, boot = look.boots ?? '#171717';
  const arm = (side: 1 | -1, shoulder: [number, number], elbow: number, fist: number, wand?: boolean) => (
    <group position={[side * 0.22 * b, 0.36, 0]} rotation={[shoulder[0], 0, side * shoulder[1]]}>
      <mesh castShadow><sphereGeometry args={[0.066 * b, 16, 12]} />{M(k, 0.6)}</mesh>
      <Seg len={0.27} r0={0.058 * b} r1={0.052} color={k} tex={fab} />
      <mesh position={[0, -0.255, 0]}><torusGeometry args={[0.052, 0.009, 8, 20]} />{M(trim, 0.5)}</mesh>{[-0.012, 0.012].map((z) => <mesh key={z} position={[0.0, -0.06, z * 0]} ><torusGeometry args={[0.0585 * b + 0.0, 0.0045, 6, 20]} />{M(trim, 0.5)}</mesh>)}
      <group position={[0, -0.27, 0]} rotation={[-elbow, 0, 0]}>
        <mesh><sphereGeometry args={[0.046, 12, 10]} />{M(look.skin, 0.6)}</mesh>
        <Seg len={0.25} r0={0.047} r1={0.036} color={look.skin} />
        <mesh position={[0, -0.12, 0.002]} scale={[1.1, 1.5, 1]}><sphereGeometry args={[0.04, 12, 10]} />{M(look.skin, 0.6)}</mesh>
        <group position={[0, -0.275, 0]}><mesh position={[0, 0.02, 0]}><cylinderGeometry args={[0.032, 0.03, 0.03, 10]} />{M(look.skin, 0.6)}</mesh><group position={[0, 0.0, 0]}><Hand skin={look.skin} fist={fist} wand={wand} /></group></group>
      </group>
    </group>
  );
  const leg = (side: 1 | -1, hip: number, knee: number) => (
    <group position={[side * 0.1 * b, 0, 0]} rotation={[hip, 0, 0]}>
      <mesh position={[0, -0.21, 0]} castShadow><cylinderGeometry args={[0.092 * b, 0.082 * b, 0.4, 18]} />{M(sh, 0.8)}</mesh>
      <mesh position={[0, -0.41, 0]}><torusGeometry args={[0.083 * b, 0.007, 8, 20]} />{M(RED, 0.7)}</mesh>
      <mesh position={[side * 0.083 * b, -0.2, 0]}><boxGeometry args={[0.01, 0.34, 0.03]} />{M(trim, 0.7)}</mesh>
      <mesh position={[0, -0.34, 0.0]} scale={[1, 1, 1]}><cylinderGeometry args={[0.0905 * b, 0.083 * b, 0.12, 18]} />{M(look.skin, 0.65)}</mesh>
      <mesh position={[0, -0.395, 0]} scale={[1, 1, 1]}><cylinderGeometry args={[0.084 * b, 0.083 * b, 0.05, 18]} />{M(sh, 0.8)}</mesh>
      <group position={[0, -0.4, 0]} rotation={[knee, 0, 0]}>
        <mesh position={[0, -0.01, 0]}><sphereGeometry args={[0.07, 14, 12]} />{M(look.skin, 0.65)}</mesh>
        <mesh position={[0, -0.23, 0]} scale={[1, 1, 1]}><cylinderGeometry args={[0.066, 0.046, 0.42, 16]} />{M(so, 0.85)}</mesh>
        <mesh position={[0, -0.1, 0]}><cylinderGeometry args={[0.0675, 0.0665, 0.03, 16]} />{M('#F2F2F2', 0.7)}</mesh><mesh position={[0, -0.13, 0]}><cylinderGeometry args={[0.0668, 0.0664, 0.03, 16]} />{M(RED, 0.7)}</mesh>
        <mesh position={[0, -0.14, -0.04]} scale={[1, 1.5, 0.8]}><sphereGeometry args={[0.055, 12, 10]} />{M(so, 0.85)}</mesh>
        <Boot color={boot} accent={look.skin === '#7A4E32' || look.skin === '#5E3A24' ? '#FFB02E' : '#C9F31D'} />
      </group>
    </group>
  );
  const hair = () => {
    const st = look.hair ?? 'short';
    if (st === 'bald') return null;
    if (st === 'buzz') return <mesh position={[0, 0.02, -0.005]}><sphereGeometry args={[0.1215, 22, 18, 0, 6.283, 0, 1.38]} />{M(hairC, 0.98)}</mesh>;
    if (st === 'slick') return <group><mesh position={[0, 0.03, -0.012]} rotation={[-0.22, 0, 0]}><sphereGeometry args={[0.124, 24, 18, 0, 6.283, 0, 1.45]} />{M(hairC, 0.32)}</mesh><mesh position={[0, 0.07, -0.07]} scale={[1, 0.8, 1.1]}><sphereGeometry args={[0.1, 14, 12]} />{M(hairC, 0.32)}</mesh>{[-1, 1].map((s) => <mesh key={s} position={[s * 0.115, -0.015, 0.0]} scale={[0.4, 1.7, 1]}><sphereGeometry args={[0.03, 8, 8]} />{M(hairC, 0.5)}</mesh>)}</group>;
    if (st === 'afro' || st === 'curly') return null;
    return <group><mesh position={[0, 0.03, -0.015]}><sphereGeometry args={[0.127, 24, 18, 0, 6.283, 0, 1.52]} />{M(hairC, 0.88)}</mesh>{[-2, -1, 0, 1, 2].map((i) => <mesh key={i} position={[i * 0.036, 0.062 - Math.abs(i) * 0.008, 0.095 - Math.abs(i) * 0.02]} scale={[1.3, 0.55, 0.7]}><sphereGeometry args={[0.02, 8, 8]} />{M(hairC, 0.88)}</mesh>)}{[-1, 1].map((s) => <mesh key={s} position={[s * 0.113, 0.0, 0.018]} scale={[0.28, 1.2, 0.7]}><sphereGeometry args={[0.02, 8, 8]} />{M(hairC, 0.9)}</mesh>)}</group>;
  };
  const lk = {x: p.lookX * 0.012, y: p.lookY * 0.008};
  const eyeLid = Math.max(0.05, Math.min(1.25, f.eye));
  return (
    <group position={position} rotation={new THREE.Euler(p.pitch, rotY, p.roll, 'YXZ')} scale={S}>
      <group position={[0, 0.95 + p.hipY, 0]}>
        <mesh position={[0, 0.0, 0]} castShadow scale={[1.12, 0.62, 0.86]}><sphereGeometry args={[0.16 * b, 20, 14]} />{M(sh, 0.8)}</mesh>
        {leg(1, p.lHip, p.lKnee)}{leg(-1, p.rHip, p.rKnee)}
        <group rotation={[p.lean, p.twist, 0]}>
          <mesh position={[0, 0.14, 0]} scale={[1, 1, 0.74]} castShadow><cylinderGeometry args={[0.158 * b, 0.143 * b, 0.2, 20]} /><meshStandardMaterial map={fab} color="#fff" roughness={0.6} /></mesh>
          <mesh position={[0, 0.07, 0]} scale={[1, 1, 0.76]}><cylinderGeometry args={[0.15 * b, 0.15 * b, 0.05, 20]} />{M(RED_D, 0.7)}</mesh>
          <mesh position={[0, 0.34, 0]} scale={[1.02, 1, 0.72]} castShadow><sphereGeometry args={[0.185 * b, 24, 18]} /><meshStandardMaterial map={fab} color="#fff" roughness={0.6} /></mesh>
          <mesh position={[0, 0.43, 0.01]} scale={[1.2, 0.5, 0.8]}><sphereGeometry args={[0.15 * b, 18, 12]} /><meshStandardMaterial map={fab} color="#fff" roughness={0.6} /></mesh>
          <mesh position={[0, 0.5, 0.012]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.062, 0.014, 10, 24]} />{M(trim, 0.5)}</mesh>
          <mesh position={[0, 0.48, 0.055]} rotation={[0.6, 0, 0]}><boxGeometry args={[0.08, 0.002, 0.07]} />{M(trim, 0.6)}</mesh>
          {back && <mesh position={[0, 0.33, -0.1335]} rotation={[0, Math.PI, 0]}><planeGeometry args={[0.32, 0.32]} /><meshBasicMaterial map={back} transparent toneMapped={false} polygonOffset polygonOffsetFactor={-2} /></mesh>}
          <mesh position={[0, 0.54, 0.02]}><cylinderGeometry args={[0.052, 0.062, 0.12, 14]} />{M(look.skin, 0.6)}</mesh>
          {arm(1, p.lSh, p.lEl, p.fistL, wandL)}{arm(-1, p.rSh, p.rEl, p.fistR, wandR)}
          <group position={[0, 0.68, 0.02]} rotation={[p.headNod, p.headTurn, p.headTilt]}>
            <mesh castShadow scale={[0.98, 1.1, 1.04]}><sphereGeometry args={[0.118, 32, 26]} />{M(look.skin, 0.55)}</mesh>
            <mesh position={[0, -0.06, 0.035]} scale={[0.9, 0.75, 0.9]}><sphereGeometry args={[0.1, 22, 16]} />{M(look.skin, 0.55)}</mesh>
            <mesh position={[0, -0.095, 0.082]} scale={[1, 0.75, 0.9]}><sphereGeometry args={[0.032, 12, 10]} />{M(look.skin, 0.55)}</mesh>
            {[-1, 1].map((s) => <mesh key={s} position={[s * 0.118, -0.005, -0.005]} scale={[0.35, 1, 0.7]} rotation={[0, 0, s * 0.15]}><sphereGeometry args={[0.032, 12, 10]} />{M(skinD, 0.6)}</mesh>)}
            <mesh position={[0, -0.01, 0.118]} rotation={[0.25, 0, 0]} scale={[0.85, 1.3, 1]}><coneGeometry args={[0.02, 0.05, 12]} />{M(look.skin, 0.55)}</mesh>
            <mesh position={[0, -0.04, 0.13]} scale={[1.4, 0.7, 1]}><sphereGeometry args={[0.017, 10, 8]} />{M(look.skin, 0.55)}</mesh>
            {[-1, 1].map((s2) => <group key={`fc${s2}`}><mesh position={[s2 * 0.064, -0.03, 0.082]} scale={[1, 0.9, 0.7]}><sphereGeometry args={[0.032, 14, 12]} />{M(shade(look.skin, 1.03), 0.55)}</mesh><mesh position={[s2 * 0.066, -0.028, 0.098]} scale={[1, 0.8, 0.4]}><sphereGeometry args={[0.026, 12, 10]} /><meshStandardMaterial color="#E8947F" transparent opacity={0.1} roughness={0.8} /></mesh><mesh position={[s2 * 0.046, -0.002, 0.108]} scale={[1.1, 0.35, 0.5]}><sphereGeometry args={[0.027, 12, 8]} /><meshStandardMaterial color={skinD} transparent opacity={0.45} roughness={0.9} /></mesh><mesh position={[s2 * 0.018, -0.094, 0.138]} scale={[1, 0.8, 0.8]}><sphereGeometry args={[0.0062, 8, 6]} /><meshStandardMaterial color="#3A1A14" /></mesh></group>)}
            <mesh position={[0, -0.112, 0.07]} scale={[1.1, 0.8, 0.9]}><sphereGeometry args={[0.038, 14, 12]} />{M(look.skin, 0.55)}</mesh>
            <mesh position={[0, 0.045, 0.112]} scale={[2.2, 0.7, 0.5]}><sphereGeometry args={[0.03, 12, 8]} />{M(shade(look.skin, 0.97), 0.55)}</mesh>
            {hair()}
            {look.beard && <group><mesh position={[0, -0.07, 0.03]} scale={[1, 0.85, 0.95]}><sphereGeometry args={[0.11, 22, 16, 0, 6.283, 1.62, 1.4]} />{M(look.beardColor ?? hairC, 0.97)}</mesh><mesh position={[0, -0.058, 0.108]} scale={[1, 0.35, 0.5]}><sphereGeometry args={[0.04, 10, 8]} />{M(look.beardColor ?? hairC, 0.97)}</mesh></group>}
            {look.stubble && <mesh position={[0, -0.06, 0.035]} scale={[0.9, 0.75, 0.9]}><sphereGeometry args={[0.1013, 22, 16, 0, 6.283, 1.25, 1.9]} /><meshStandardMaterial color={shade(look.skin, 0.5)} roughness={1} transparent opacity={0.5} /></mesh>}
            {[-1, 1].map((s) => (
              <group key={s} position={[s * 0.045, 0.018, 0.098]}>
                <mesh scale={[1.15, Math.max(0.15, Math.min(1, f.eye)) * 0.95, 0.9]}><sphereGeometry args={[0.025, 14, 12]} /><meshStandardMaterial color="#F7F4EE" roughness={0.3} /></mesh>
                <mesh position={[lk.x, lk.y, 0.018]} scale={[1, Math.max(0.2, Math.min(1, f.eye)), 0.5]}><sphereGeometry args={[0.0135, 12, 10]} /><meshStandardMaterial color={iris} roughness={0.35} /></mesh>
                <mesh position={[lk.x, lk.y, 0.024]} scale={[1, Math.max(0.2, Math.min(1, f.eye)), 0.4]}><sphereGeometry args={[0.0068, 10, 8]} /><meshStandardMaterial color="#080808" /></mesh>
                <mesh position={[lk.x + 0.004, lk.y + 0.005, 0.03]}><sphereGeometry args={[0.0028, 6, 6]} /><meshBasicMaterial color="#fff" /></mesh><mesh position={[0, 0, 0.012]} scale={[1.18, Math.max(0.2, Math.min(1, f.eye)) * 0.96, 1]}><torusGeometry args={[0.0262, 0.0022, 6, 22]} /><meshStandardMaterial color={shade(look.skin, 0.45)} roughness={0.8} /></mesh><mesh position={[0, -0.02, 0.012]} scale={[1.2, 0.4, 0.8]}><sphereGeometry args={[0.022, 10, 8]} /><meshStandardMaterial color={skinD} transparent opacity={0.5} roughness={0.9} /></mesh>
                <mesh position={[0, 0.012 + 0.012 * (1 - Math.min(1, eyeLid)), 0.012]} scale={[1.2, 0.55 * (1 - Math.min(1, eyeLid) * 0.75), 1]} rotation={[0.05, 0, 0]}><sphereGeometry args={[0.027, 12, 8, 0, 6.283, 0, 1.5]} />{M(look.skin, 0.6)}</mesh>
                <group position={[0, 0.036 + 0.012 * f.brow, 0.012]} rotation={[0, 0, s * f.brow * 0.45]}><mesh rotation={[0, 0, Math.PI / 2]}><capsuleGeometry args={[0.0058, 0.04, 4, 8]} />{M(hairC, 0.95)}</mesh></group>
              </group>
            ))}
            {look.glasses && [-1, 1].map((s) => <mesh key={s} position={[s * 0.047, 0.018, 0.118]}><torusGeometry args={[0.03, 0.004, 8, 20]} />{M('#222', 0.4, 0.6)}</mesh>)}
            <group position={[0, -0.057, 0.108]}>
              <mesh scale={[1, 0.14 + f.mouth * 2.4, 0.5]}><sphereGeometry args={[0.03, 14, 10]} /><meshStandardMaterial color="#4A1210" roughness={0.5} /></mesh>
              {f.mouth > 0.35 && <mesh position={[0, 0.012 + f.mouth * 0.012, 0.007]} scale={[1, 0.22, 0.4]}><sphereGeometry args={[0.024, 12, 8]} /><meshStandardMaterial color="#F6F6F2" roughness={0.3} /></mesh>}
              {f.mouth > 0.55 && <mesh position={[0, -0.014 - f.mouth * 0.014, 0.004]} scale={[0.8, 0.25, 0.4]}><sphereGeometry args={[0.02, 10, 8]} /><meshStandardMaterial color="#C2575F" roughness={0.6} /></mesh>}
              <mesh position={[0, 0.011 + f.mouth * 0.032, 0.01]} scale={[1, 0.26, 0.5]}><sphereGeometry args={[0.031, 12, 8]} />{M('#B8605A', 0.55)}</mesh>
              <mesh position={[0, -0.012 - f.mouth * 0.032, 0.01]} scale={[0.9, 0.3, 0.5]}><sphereGeometry args={[0.03, 12, 8]} />{M('#C26E68', 0.55)}</mesh>
            </group>
            {f.sweat > 0 && [0, 1].map((i) => <mesh key={i} position={[0.1 - i * 0.2, 0.05 - 0.05 * f.sweat * (1 - i * 0.3), 0.07]} scale={[0.8, 1.3, 0.8]}><sphereGeometry args={[0.013, 8, 8]} /><meshStandardMaterial color="#9FD8FF" emissive="#5FB8FF" emissiveIntensity={0.7} /></mesh>)}
          </group>
        </group>
      </group>
      {children}
    </group>
  );
};

export const gait = (ph: number, amp = 0.8, lean = 0.12): Pose => ({
  lHip: Math.sin(ph) * amp, rHip: -Math.sin(ph) * amp, lKnee: Math.max(0, -Math.sin(ph)) * amp * 1.5 + 0.1, rKnee: Math.max(0, Math.sin(ph)) * amp * 1.5 + 0.1,
  lSh: [-Math.sin(ph) * amp * 0.9, 0.1], rSh: [Math.sin(ph) * amp * 0.9, 0.1], lEl: 0.9, rEl: 0.9, lean, hipY: -Math.abs(Math.cos(ph)) * 0.03 * amp, fistL: 0.7, fistR: 0.7,
});
export const KITS = {
  fernandes: {skin: '#E2B089', hair: 'slick', hairColor: '#2A1B12', beard: true, num: '8', name: 'FERNANDES', iris: '#4A3020'} as Look,
  shaw: {skin: '#E8B796', hair: 'short', hairColor: '#4A3426', num: '23', name: 'SHAW', stubble: true, iris: '#3E6E8E'} as Look,
  maguire: {skin: '#E4B592', hair: 'bald', num: '5', name: 'MAGUIRE', build: 1.12, scale: 1.04, stubble: true, iris: '#3E6E8E'} as Look,
  sesko: {skin: '#EAC3A2', hair: 'buzz', hairColor: '#C9A46A', num: '30', name: 'ŠEŠKO', scale: 1.08, iris: '#6C8CAA'} as Look,
  mate1: {skin: '#7A4E32', hair: 'buzz', hairColor: '#17110D', num: '10', name: 'MATE', iris: '#2A1A10'} as Look,
  mate2: {skin: '#D9A07A', hair: 'short', hairColor: '#8A5A2B', beard: true, num: '16', name: 'MATE'} as Look,
  mate3: {skin: '#5E3A24', hair: 'short', hairColor: '#120C09', num: '11', name: 'MATE'} as Look,
  mate4: {skin: '#EDC7A8', hair: 'short', hairColor: '#2A1B12', num: '4', name: 'MATE'} as Look,
};
