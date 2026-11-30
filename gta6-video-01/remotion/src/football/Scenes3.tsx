import React, {useMemo} from 'react';
import * as THREE from 'three';
import {random} from 'remotion';
import {labelTex, Look, Player, Pose, KITS, gait} from './Rig';
import {AdBoards, Ball, Crowd, Fan, Goal, Lights, Pitch, Rain} from './World';
import {AfroFan} from './Scenes1';
import {Shell} from './Shell';
import {Stand, Floodlight, CornerFlag, Dugout, LedBoards, BigScreen} from './Stadium';
import {E, back, c01, camAt, kf, lerp, sm, shotCam} from './events';

const BLUE = {kit: '#2D6CDF', shorts: '#FFFFFF', socks: '#2D6CDF', hair: 'short' as const};
const face2 = (a: [number, number, number], b: [number, number, number]) => Math.atan2(b[0] - a[0], b[2] - a[2]);

/* ---------------- S3: pointless passing triangle, Bruno directing airport traffic ---------------- */
const P: [number, number, number][] = [[0, 0, -4.2], [-3.2, 0, 0.2], [3.2, 0, 0.2], [0, 0, 4.4]];
const SEQ = [0, 1, 2, 0, 3, 1, 2, 3, 0, 2, 1, 3];
export const PassScene: React.FC<{t: number}> = ({t}) => {
  const steal = t > E.lose;
  const PER = 0.78, T0 = 34.2, tt = Math.max(0, t - T0), k = Math.floor(tt / PER), u = (tt / PER) % 1;
  const bruno = t > E.bruno - 0.2;
  const passer = SEQ[k % SEQ.length], recv = SEQ[(k + 1) % SEQ.length];
  const dirOf = (a: [number, number, number], b: [number, number, number]) => { const dx = b[0] - a[0], dz = b[2] - a[2], L = Math.hypot(dx, dz) || 1; return [dx / L, dz / L] as [number, number]; };
  const foot = (p: [number, number, number], d: [number, number]): [number, number, number] => [p[0] + d[0] * 0.42, 0.11, p[2] + d[1] * 0.42];
  const dPR = dirOf(P[passer], P[recv]), pf = foot(P[passer], dPR), rf = foot(P[recv], dirOf(P[recv], P[passer]).map((v) => -v) as [number, number]);
  const rolling = c01((u - 0.3) / 0.62), ease = 1 - Math.pow(1 - rolling, 2.2);
  let bp: [number, number, number] = u < 0.3 ? [pf[0] + (u / 0.3) * 0.0, 0.11, pf[2]] : [lerp(pf[0], rf[0], ease), 0.11 + 0.025 * Math.sin(Math.min(1, rolling * 1.6) * Math.PI), lerp(pf[2], rf[2], ease)];
  if (steal) { const q = sm(c01((t - E.lose) / 0.5)); bp = [lerp(bp[0], 7, q), 0.11, lerp(bp[2], 2, q)]; }
  if (bruno) { const q = c01((t - (E.bruno - 0.2)) / 3.0); bp = [lerp(7, 9.5, q), 0.11, lerp(2, -12, q)]; }
  const mates: Look[] = [KITS.fernandes, KITS.maguire, KITS.mate1, KITS.mate2];
  const cam = bruno ? camAt(t, [[E.bruno - 0.2, [1.0, 1.7, 4.6, -0.2, 1.5, 0, 34]], [E.arms, [0.5, 1.55, 3.0, -0.1, 1.5, 0, 34]], [47.6, [0.4, 1.6, 3.8, 0, 1.5, 0, 34]]]) : shotCam(t, [{from: 33.8, a: [9, 11, 12, 0, 0, 0, 44], b: [7, 8, 9.5, 0, 0.3, 0, 46]}, {from: 35.4, a: [-4.2, 1.5, 3.2, 0, 0.6, -0.5, 40], b: [-3.6, 1.4, 2.6, 0.5, 0.5, -0.5, 38]}, {from: 37.0, a: [3.2, 4.5, 5.5, 0, 0.4, 0, 46], b: [-3.4, 4.0, 5.0, 0, 0.4, 0, 46]}, {from: E.sideways, a: [-6, 6.5, 8, 0, 0.3, 0, 48], b: [-3.5, 5.5, 6.5, 0, 0.3, 0, 46]}, {from: E.backwards + 0.4, a: [1.0, 1.1, -7.6, 0, 0.6, -2.5, 46], b: [0.4, 1.1, -6.6, 0, 0.6, -2.5, 44]}, {from: E.lose - 0.3, a: [6, 6, 8, 3, 0.3, 1, 48], b: [5, 5, 7, 4, 0.3, 1, 48]}], E.bruno - 0.2);
  const flail = Math.sin(t * 9), flail2 = Math.sin(t * 8 + 1.7);
  const playerPose = (i: number): Pose => {
    if (i === passer) { const hip = u < 0.22 ? 0.9 * sm(u / 0.22) : u < 0.34 ? lerp(0.9, -1.0, sm((u - 0.22) / 0.12)) : lerp(-1.0, 0, sm(c01((u - 0.34) / 0.3))); const w = u < 0.22 ? sm(u / 0.22) : 1 - sm(c01((u - 0.22) / 0.2)); return {rHip: hip, rKnee: u < 0.22 ? 1.0 * sm(u / 0.22) : u < 0.34 ? lerp(1.0, 0.15, sm((u - 0.22) / 0.12)) : 0.15, lHip: -0.1, lKnee: 0.15, lSh: [0.4 * w, 0.3], rSh: [-0.5 * w, 0.3], lean: -0.05 * w}; }
    if (i === recv) { const c = sm(c01((u - 0.72) / 0.2)); return {rHip: -0.7 * c, rKnee: 0.3 * c, lKnee: 0.2, lSh: [-0.2, 0.5], rSh: [-0.2, 0.5], lean: 0.08 * c}; }
    return gait(t * 6 + i * 2, 0.3, 0.07);
  };
  return (
    <Shell cam={cam} bg="#223A52" fog={['#2B4A66', 40, 140]} bloom={0.5}>
      <Lights amb={0.75} sun={2.6} sunPos={[6, 18, 6]} warm />
      <Pitch />
      <Stand w={34} rows={12} position={[-38, 0, 0]} rotY={Math.PI / 2} seed="pa" roof mood="jeer" t={t} thrown={12} /><Stand w={34} rows={12} position={[38, 0, 0]} rotY={-Math.PI / 2} seed="pb" roof mood="jeer" t={t} /><Stand w={24} rows={12} position={[0, 0, -58]} rotY={0} seed="pc" roof mood="jeer" t={t} />
      <LedBoards len={60} position={[-35, 0, -10]} rotY={Math.PI / 2} t={t} /><LedBoards len={60} position={[35, 0, -10]} rotY={-Math.PI / 2} t={t} /><LedBoards len={50} position={[0, 0, -54.5]} rotY={0} t={t} />
      <Floodlight position={[-40, 0, -50]} /><Floodlight position={[40, 0, -50]} /><Dugout position={[-33, 0, 6]} rotY={Math.PI / 2} /><CornerFlag position={[-34, 0, -52]} /><CornerFlag position={[34, 0, -52]} />
      {!bruno && P.map((pos, i) => <Player key={i} look={mates[i]} position={pos} rotY={face2(pos, [bp[0], 0, bp[2]])} pose={playerPose(i)} face={{mouth: 0.05, brow: 0.2}} />)}
      {!bruno && ([[7, 0, 2], [5.5, 0, -6]] as [number, number, number][]).map((pos, i) => <Player key={`o${i}`} look={{...BLUE, skin: i ? '#6E4A30' : '#E6B793'}} position={(steal ? [lerp(pos[0], 5.2, sm(c01((t - 40.2) / 0.8))), 0, lerp(pos[2], pos[2] * 0.5 + 2, sm(c01((t - 40.2) / 0.8)))] : pos) as [number, number, number]} rotY={-1.2} pose={gait(t * 7 + i * 3, 0.7, 0.14)} />)}
      {bruno && (
        <group>
          <Player look={KITS.fernandes} position={[0, 0, 0]} rotY={0.1 * Math.sin(t * 3)} wandL wandR pose={{lSh: [-2.5 + 0.5 * flail, 0.5 + 0.25 * flail2], lEl: 0.4 + 0.3 * flail2, rSh: [-2.4 + 0.5 * flail2, 0.5 - 0.2 * flail], rEl: 0.4 + 0.3 * flail, lean: 0.06 * flail, headNod: -0.1, fistL: 1, fistR: 1}} face={{mouth: 0.9, brow: 1, eye: 1.15}} />
          <Player look={{skin: '#E2B089', hair: 'short', hairColor: '#111', kit: '#F2D200', shorts: '#111', socks: '#111'}} position={[-1.8, 0, -6]} rotY={0.5} pose={{lean: 0.04, rSh: [-1.2, 0.2], rEl: 1.4}} face={{mouth: 0.05, brow: -0.2, eye: 0.6}} />
          <Player look={{...BLUE, skin: '#D9A07A'}} position={[3.2, 0, -4]} rotY={-0.6} pose={gait(t * 4, 0.2, 0.03)} />
        </group>
      )}
      <Ball position={bp} spin={t * 9} />
      {bruno && <mesh position={[bp[0], 0.01, bp[2]]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.16, 0.2, 20]} /><meshBasicMaterial color="#FF8A1E" /></mesh>}
    </Shell>
  );
};

/* ---------------- S4a: the open-goal miss into orbit ---------------- */
const Plane3: React.FC<{k: number}> = ({k}) => (
  <group position={[lerp(30, -30, k), 45, -22]} rotation={[0, Math.PI / 2, 0]}>
    <mesh rotation={[0, 0, Math.PI / 2]}><capsuleGeometry args={[0.9, 5.5, 6, 12]} /><meshStandardMaterial color="#F4F4F6" /></mesh>
    <mesh position={[0, 0, 0]}><boxGeometry args={[9, 0.12, 1.6]} /><meshStandardMaterial color="#DDE" /></mesh>
    <mesh position={[0, 1.1, -2.8]}><boxGeometry args={[0.1, 2, 1.4]} /><meshStandardMaterial color="#C8102E" /></mesh>
    <mesh position={[0, 0, 12]}><boxGeometry args={[0.1, 0.1, 18]} /><meshBasicMaterial color="#fff" transparent opacity={0.5} /></mesh>
  </group>
);
export const MissScene: React.FC<{t: number}> = ({t}) => {
  const kick = t - 52.45, bt = Math.max(0, t - E.launch + 0.0), ballY = t < E.launch ? 0.11 : 0.11 + 5 * bt + 38 * bt * bt;
  const ballPos: [number, number, number] = [0, ballY, 1.8];
  const swing = kf(t, [[E.windUp - 0.1, 0], [E.windUp + 0.45, 1.1], [52.45, 1.1], [52.62, -1.5], [53.0, -0.5]]);
  const cam: number[] = t < E.launch ? camAt(t, [[E.ninety, [0, 1.3, 11, 0, 1.0, 0, 40]], [E.openGoal, [-2.0, 1.2, 7.5, 0, 1.2, 0.5, 40]], [E.twoYards, [3.0, 0.8, 6.5, 0, 0.5, 1.4, 38]], [E.sesko, [0.6, 1.4, 6.2, 0, 1.0, 2.0, 38]], [E.launch, [0.8, 1.3, 6.0, 0, 0.9, 1.6, 38]]]) : (() => { const y = ballY; return [2.0, 1.4 + Math.min(14, y * 0.3), 9 + Math.min(14, y * 0.25), 0, Math.max(1.1, y * 0.97), 1.8, 46]; })();
  const orbit = Math.max(0, t - E.launch);
  return (
    <Shell cam={cam} bg={orbit > 0.9 ? '#6E7B8E' : '#7C8FA8'} fog={['#7C8FA8', 40, 200]} bloom={0.5}>
      <Lights amb={0.75} sun={2.6} sunPos={[8, 20, 6]} warm />
      <group position={[0, 0, 52]}><Pitch /></group>
      <Goal position={[0, 0, 0]} />
      <Stand w={26} rows={12} position={[0, 0, -4.2]} seed="g1" mood="sad" roof /><LedBoards len={40} position={[0, 0, -2.4]} t={t} /><Floodlight position={[-30, 0, -14]} /><Floodlight position={[30, 0, -14]} /><CornerFlag position={[-34, 0, 0.5]} /><CornerFlag position={[34, 0, 0.5]} /><BigScreen position={[0, 14, -12]} text={'0 - 1  •  90+2'} />
      {Array.from({length: 8}).map((_, i) => <mesh key={i} position={[(i - 3.5) * 14, 70 + (i % 3) * 8, -30 + (i % 2) * 18]} scale={[9, 2.4, 4]}><sphereGeometry args={[1, 10, 8]} /><meshStandardMaterial color="#F2F4F8" roughness={1} /></mesh>)}
      <Player look={KITS.sesko} position={[0, 0, 3.0]} rotY={Math.PI} pose={t < E.windUp - 0.2 ? {lean: 0.05, headNod: 0.35} : t < E.launch + 0.3 ? {lHip: -swing * 0.0, rHip: swing > 0 ? swing : swing, rKnee: swing > 0 ? 1.0 * swing : 0.2, lSh: [0.5 * swing, 0.5], rSh: [-0.5 * swing, 0.5], lean: -0.1 * swing} : {lean: 0.2, headNod: 0.6, lSh: [-0.2, 0.2], rSh: [-0.2, 0.2]}} face={{mouth: t > E.launch + 0.4 ? 0.8 : 0.1, brow: t > E.launch + 0.4 ? 1 : -0.5, eye: t > E.launch + 0.4 ? 1.2 : 1}} />
      <group position={ballPos} scale={1 + ballY * 0.12}><Ball position={[0, 0, 0]} spin={bt * 20} /></group>
      {t > E.launch - 0.1 && t < E.launch + 1.0 && <mesh position={[0, 0.2, 1.8]}><sphereGeometry args={[0.3 + (t - E.launch) * 0.8, 10, 8]} /><meshBasicMaterial color="#fff" transparent opacity={Math.max(0, 0.5 - (t - E.launch))} /></mesh>}
      {ballY > 2 && <mesh position={[0, ballY * 0.5, 1.8]}><cylinderGeometry args={[0.06, 0.02, ballY, 6]} /><meshBasicMaterial color="#fff" transparent opacity={0.4} /></mesh>}
      <Plane3 k={c01((t - 53.0) / 1.9)} />
    </Shell>
  );
};

/* ---------------- S4b: VIP box, Ratcliffe stamps FIRED ---------------- */
export const VipScene: React.FC<{t: number}> = ({t}) => {
  const fired = t > E.fires, stampK = kf(t, [[E.fires - 0.5, 0], [E.fires - 0.05, 1], [E.fires + 0.05, 0.0], [E.fires + 0.6, 0.2]]);
  const notice = useMemo(() => labelTex('notice', (c, w, h) => { c.fillStyle = '#FFFDF5'; c.fillRect(0, 0, w, h); c.fillStyle = '#222'; c.font = '700 34px Arial, DejaVu Sans'; c.textAlign = 'center'; c.fillText('OFFICIAL NOTICE', w / 2, 56); for (let i = 0; i < 4; i++) c.fillRect(40, 90 + i * 26, w - 80 - i * 40, 8); }, 384, 288), []);
  const fi = useMemo(() => labelTex('fired', (c, w, h) => { c.clearRect(0, 0, w, h); c.save(); c.translate(w / 2, h / 2); c.rotate(-0.2); c.strokeStyle = '#E8142C'; c.lineWidth = 12; c.strokeRect(-150, -52, 300, 104); c.fillStyle = '#E8142C'; c.font = '900 86px Arial Black, DejaVu Sans'; c.textAlign = 'center'; c.fillText('FIRED', 0, 30); c.restore(); }, 384, 288), []);
  const cam = camAt(t, [[54.6, [-3.0, 1.7, 5.2, 0.2, 1.3, 0, 46]], [E.ratcliffe, [0.7, 1.75, 4.0, 0.5, 1.45, 0, 36]], [E.fires - 0.2, [0.4, 1.7, 3.6, 0.1, 1.35, 0, 38]], [E.ballBoy + 0.4, [-0.2, 1.4, 3.0, -0.2, 1.2, 0, 34]], [59.9, [0.1, 1.45, 3.9, 0, 1.25, 0, 38]]]);
  const slam = c01((t - (E.fires - 0.5)) / 0.45), arm: [number, number] = [kf(t, [[E.ratcliffe, -0.2], [E.fires - 0.5, -2.7], [E.fires - 0.05, -1.45], [E.fires + 0.5, -1.2]]), 0.35];
  const shake = t > E.fires && t < E.fires + 0.4 ? Math.sin(t * 80) * 0.03 : 0;
  const drop = t > E.fires + 0.3 ? c01((t - E.fires - 0.3) / 0.6) : 0;
  return (
    <Shell cam={[cam[0] + shake, cam[1], ...cam.slice(2)]} bg="#14161C" fog={['#14161C', 8, 26]} bloom={0.55}>
      <Lights amb={0.55} sun={1.2} sunPos={[2, 7, 5]} warm />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[12, 12]} /><meshStandardMaterial color="#3A0E16" roughness={0.9} /></mesh>
      <mesh position={[0, 1.6, -2.4]}><boxGeometry args={[9, 3.2, 0.2]} /><meshStandardMaterial color="#6A4A30" roughness={0.4} /></mesh>
      <mesh position={[0, 1.7, -2.28]}><boxGeometry args={[6.4, 1.8, 0.04]} /><meshStandardMaterial color="#0B1B33" emissive="#1B3C6E" emissiveIntensity={0.7} /></mesh>
      {Array.from({length: 30}).map((_, i) => <mesh key={i} position={[-3 + random(`v${i}`) * 6, 1.0 + random(`w${i}`) * 1.4, -2.24]}><sphereGeometry args={[0.03, 6, 6]} /><meshBasicMaterial color={['#FFD98A', '#fff', '#C8102E'][i % 3]} /></mesh>)}
      <mesh position={[0, 0.02, -2.25]}><boxGeometry args={[6.4, 0.05, 0.05]} /><meshStandardMaterial color="#aaa" /></mesh>
      {[-1.8, 1.9].map((x) => <mesh key={x} position={[x, 0.35, -0.9]} castShadow><boxGeometry args={[0.9, 0.7, 0.8]} /><meshStandardMaterial color="#1B1B22" roughness={0.3} /></mesh>)}
      <mesh position={[-1.2, 0.4, -1.3]} castShadow><boxGeometry args={[1.2, 0.05, 0.6]} /><meshStandardMaterial color="#222" roughness={0.2} metalness={0.6} /></mesh>
      <mesh position={[-1.2, 0.62, -1.3]}><cylinderGeometry args={[0.05, 0.05, 0.4, 10]} /><meshStandardMaterial color="#2F6E2F" /></mesh>
      <mesh position={[2.6, 0.4, -1.4]} castShadow><boxGeometry args={[1.8, 0.8, 0.9]} /><meshStandardMaterial color="#2A1A12" roughness={0.3} /></mesh><mesh position={[2.6, 0.85, -1.62]}><boxGeometry args={[1.8, 0.7, 0.2]} /><meshStandardMaterial color="#2A1A12" roughness={0.3} /></mesh>
      {[-3.2, 3.4].map((x) => <mesh key={x} position={[x, 1.4, -2.2]}><cylinderGeometry args={[0.18, 0.18, 2.8, 14]} /><meshStandardMaterial color="#B8A06A" metalness={0.5} roughness={0.35} /></mesh>)}
      <mesh position={[-2.3, 1.7, -2.28]}><boxGeometry args={[0.7, 0.5, 0.04]} /><meshStandardMaterial color="#C8102E" /></mesh><mesh position={[2.1, 1.7, -2.28]}><boxGeometry args={[0.7, 0.5, 0.04]} /><meshStandardMaterial color="#E8E8E8" /></mesh>
      {[-0.9, -1.5].map((x, i) => <mesh key={i} position={[x - 0.3, 0.7, -1.3]}><cylinderGeometry args={[0.03, 0.025, 0.14, 10]} /><meshStandardMaterial color="#DFF1FF" transparent opacity={0.6} /></mesh>)}
      <Player look={{...SUITL}} position={[0.6, 0, 0]} rotY={-0.15} pose={{rSh: arm, rEl: 0.3 + 0.3 * (1 - slam), lSh: [-0.15, 0.2], lEl: 0.5, lean: 0.06 + 0.08 * slam * (fired ? 0 : 1), headNod: 0.1}} face={{mouth: 0.05, brow: fired ? -0.6 : 0.2, eye: 0.7}}>
        </Player>
      <Player look={{skin: '#E0B08C', hair: 'short', hairColor: '#3A2A1C', kit: '#FFD400', shorts: '#222', socks: '#FFD400'}} scale={0.78} position={[-0.25, 0, 0.5]} rotY={0.25} pose={{lSh: [-0.9, 0.3], lEl: 1.4, rSh: [-1.1, 0.2], rEl: 1.2, lean: 0.05}} face={{mouth: fired ? 0.95 : 0.1, brow: fired ? 1 : 0.2, eye: fired ? 1.3 : 0.9, sweat: fired ? 1 : 0}} />
      <group position={[-0.07, 1.0 - drop * 0.9, 0.78]} rotation={[0, 0.2, drop * 0.3]}><mesh><icosahedronGeometry args={[0.1, 1]} /><meshStandardMaterial color="#fff" flatShading /></mesh></group>
      {t > E.fires - 0.7 && t < E.fires + 1.0 && (() => { const k = kf(t, [[E.fires - 0.7, 0], [E.fires - 0.5, 0.15], [E.fires - 0.06, 0.15], [E.fires + 0.02, 1], [E.fires + 0.6, 1], [E.fires + 0.9, 0.3]]); return <group position={[lerp(0.42, 0.0, k), lerp(1.55, 1.12, k), lerp(0.5, 0.93, k)]}><mesh position={[0, 0.0, 0]}><boxGeometry args={[0.2, 0.05, 0.14]} /><meshStandardMaterial color="#111" /></mesh><mesh position={[0, 0.09, 0]}><cylinderGeometry args={[0.035, 0.035, 0.14, 10]} /><meshStandardMaterial color="#C8102E" /></mesh></group>; })()}
      <group position={[-0.02, 1.08, 0.88]} rotation={[-0.1, 0.25, 0.05]}><mesh><planeGeometry args={[0.52, 0.4]} /><meshStandardMaterial map={notice} /></mesh>{fired && <mesh position={[0, 0, 0.01]} scale={[1, 1, 1]}><planeGeometry args={[0.52, 0.4]} /><meshBasicMaterial map={fi} transparent /></mesh>}</group>
    </Shell>
  );
};
const SUITL: Look = {skin: '#E6BC9C', hair: 'slick', hairColor: '#A8A8AE', kit: '#1B2540', shorts: '#1B2540', socks: '#111'};

/* ---------------- S5: press conference ---------------- */
export const PressScene: React.FC<{t: number; w?: number; h?: number; split?: boolean}> = ({t, w = 1080, h = 1920, split}) => {
  const back0 = useMemo(() => labelTex('press', (c, W, H) => { c.fillStyle = '#0B1B3A'; c.fillRect(0, 0, W, H); c.fillStyle = 'rgba(255,255,255,.88)'; c.font = '900 34px Arial Black, DejaVu Sans'; c.textAlign = 'center'; for (let y = 0; y < 8; y++) for (let x = 0; x < 4; x++) { c.fillStyle = (x + y) % 2 ? 'rgba(200,16,46,.7)' : 'rgba(255,255,255,.55)'; c.fillText('OLD TRAFFORD', 150 + x * 330 + (y % 2) * 165, 50 + y * 68); } }, 1280, 560), []);
  const talk = t > E.relax && t < E.process + 1.0, mouth = talk ? 0.12 + 0.3 * Math.abs(Math.sin(t * 12)) : 0.03;
  const push = split ? [[60.1, [0.2, 1.4, 3.8, 0, 1.3, 0, 36]], [E.press, [0.2, 1.38, 3.0, 0, 1.3, 0, 34]], [E.relax, [0.08, 1.33, 1.9, 0, 1.3, 0, 30]], [E.process, [0.02, 1.32, 1.55, 0, 1.3, 0, 28]], [80, [0.02, 1.32, 1.4, 0, 1.3, 0, 26]]] : [[60.1, [0.2, 1.4, 4.6, 0, 1.2, 0, 38]], [E.press, [0.2, 1.38, 3.2, 0, 1.25, 0, 34]], [E.relax, [0.08, 1.33, 1.9, 0, 1.3, 0, 30]], [E.process, [0.02, 1.32, 1.55, 0, 1.3, 0, 28]], [80, [0.02, 1.32, 1.4, 0, 1.3, 0, 26]]];
  const cam = camAt(t, push as any);
  const fl = Math.max(0, Math.sin(t * 17.3) * Math.sin(t * 5.1)) ** 6;
  return (
    <Shell w={w} h={h} cam={cam} bg="#0A1022" fog={['#0A1022', 8, 20]} bloom={0.55}>
      <Lights amb={0.5} sun={1.0} sunPos={[1, 6, 6]} />
      <pointLight position={[-1.5, 1.8, 3.6]} intensity={fl * 40} color="#FFFFFF" />
      <mesh position={[0, 1.6, -1.7]}><planeGeometry args={[9, 4]} /><meshStandardMaterial map={back0} roughness={0.6} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[12, 12]} /><meshStandardMaterial color="#101826" roughness={0.3} metalness={0.4} /></mesh>
      <mesh position={[0, 0.4, 0.55]} castShadow><boxGeometry args={[3.2, 0.8, 0.9]} /><meshStandardMaterial color="#F2F2F4" roughness={0.9} /></mesh>
      <mesh position={[0, 0.82, 0.55]}><boxGeometry args={[3.3, 0.04, 1.0]} /><meshStandardMaterial color="#2A2A30" /></mesh>
      {[-0.5, 0.15, 0.7].map((x, i) => <group key={i} position={[x, 0.84, 0.75]}><mesh position={[0, 0.1, 0]}><cylinderGeometry args={[0.012, 0.012, 0.2, 6]} /><meshStandardMaterial color="#111" /></mesh><mesh position={[0, 0.22, 0]}><sphereGeometry args={[0.035, 10, 8]} /><meshStandardMaterial color="#222" /></mesh></group>)}
      <Fan look={{skin: '#E2B08E', hair: 'buzz', hairColor: '#6A6A70', stubble: true, kit: '#12192E', shorts: '#12192E', socks: '#111', iris: '#3A2A1A'}} position={[0, 0, 0]} pose={{hipY: -0.42, lHip: -1.5, rHip: -1.5, lKnee: 1.5, rKnee: 1.5, lSh: [-0.5, 0.15], rSh: [-0.5, 0.15], lEl: 1.4, rEl: 1.4, lean: -0.03}} face={{mouth, brow: -0.15, eye: 0.62}} />
      {split && <group />}
      <pointLight position={[0, 2.4, 2]} intensity={6} color="#CFE0FF" />
      <mesh position={[0, 0.5, 1.012]}><planeGeometry args={[1.5, 0.3]} /><meshBasicMaterial map={useMemo(() => labelTex('plate', (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '900 64px Arial Black, DejaVu Sans'; c.fillText('POCHETTINO', w / 2, 76); c.fillStyle = '#DA291C'; c.fillRect(0, h - 12, w, 12); }, 512, 110), [])} /></mesh>
      {[-1.2, -0.55, 0.55, 1.25].map((x, i) => <group key={i} position={[x, 0.25, 2.2 + (i % 2) * 0.4]} scale={1.25}><mesh position={[0, 0.9, 0]}><sphereGeometry args={[0.17, 14, 12]} /><meshStandardMaterial color={['#2A1B12', '#6A4A2A', '#111', '#B79A6A'][i]} roughness={0.95} /></mesh><mesh position={[0, 0.45, 0]}><capsuleGeometry args={[0.24, 0.5, 6, 12]} /><meshStandardMaterial color={['#222', '#34495E', '#5A2A2A', '#2A3A2A'][i]} /></mesh><mesh position={[(i % 2 ? -1 : 1) * 0.22, 1.1, 0.1]}><boxGeometry args={[0.2, 0.14, 0.12]} /><meshStandardMaterial color="#111" /></mesh>{(Math.floor(t * 9 + i * 3) % 7 === 0) && <mesh position={[(i % 2 ? -1 : 1) * 0.22, 1.1, 0.0]}><sphereGeometry args={[0.1, 10, 8]} /><meshBasicMaterial color="#fff" /></mesh>}</group>)}
    </Shell>
  );
};
export const CryScene: React.FC<{t: number}> = ({t}) => (
  <Shell w={1080} h={960} cam={[0, 1.95, 3.9, 0, 1.95, 0, 46]} bg="#20242E" fog={['#20242E', 8, 28]} bloom={0.4}>
    <Lights amb={0.6} sun={1.6} sunPos={[3, 8, 6]} />
    <Stand w={14} rows={8} position={[0, -1.0, -3.3]} seed="f1" mood="sad" />
    <AfroFan t={t} grow={0.55} cry face={{mouth: 0.6 + 0.2 * Math.sin(t * 12), brow: 1, eye: 0.5, sweat: 1}} pose={{lSh: [-1.0, 0.5], rSh: [-1.0, 0.5], lEl: 2.2, rEl: 2.2, headNod: 0.2}} sign={false} />
  </Shell>
);
