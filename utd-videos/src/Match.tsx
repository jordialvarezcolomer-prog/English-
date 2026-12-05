import React, {useMemo} from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {Arena} from './three/Arena';
import {Athlete, Look, Pose} from './three/Athlete';
import {parseCaption} from './Overlays';
import {OURS, RIVALS, NUM, TAG} from './episodes/f343.js';
import {clamp, easeInOut, easeOut, lerp} from './util';

export type MatchTimings = Record<string, {file: string; dur: number; start: number; end: number; beats: number[]}>;
export type MatchProps = {episode: string; data?: any; timings?: MatchTimings; starts?: number[]};

const FONT = 'Anton, Impact, "Arial Narrow", sans-serif';
const GL_SCALE = 0.85;
const PS = 2.45; // figure scale (toy-like figures so they read on a vertical screen)
const SW = 38, SL = 60;
const toM = (n: number[]): [number, number] => [(n[0] - 0.5) * SW, (n[1] - 0.5) * SL];
const stroke = '0 0 0 #000, 3px 3px 0 #000, -3px 3px 0 #000, 3px -3px 0 #000, -3px -3px 0 #000, 0 5px 8px rgba(0,0,0,.6)';

/* ---------------------------------------------------------------- looks */
const SKINS = ['#f1bf97', '#d9a074', '#a9714a', '#7a4a2e', '#f4cfae', '#c98f63'];
const HAIRS = ['#2a1d16', '#5a3a22', '#d9b25f', '#111111', '#b8481f', '#e8d9a0'];
const STYLES: Look['hairStyle'][] = ['short', 'short', 'quiff', 'curly', 'bald', 'short', 'long', 'bun'];
const hashId = (id: string) => [...id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const lookFor = (id: string): Look => {
  const h = hashId(id);
  const rival = id.startsWith('r') && id !== 'rGK' ? true : id === 'rGK';
  const gk = id === 'GK' || id === 'rGK';
  const base = rival
    ? {shirt: gk ? '#ff8a1f' : '#1f63e0', shorts: gk ? '#222' : '#0c2c70', socks: gk ? '#ff8a1f' : '#1f63e0'}
    : {shirt: gk ? '#c8e63a' : '#d8161f', shorts: gk ? '#222' : '#ffffff', socks: gk ? '#c8e63a' : '#151515'};
  return {...base, skin: SKINS[h % SKINS.length], hair: HAIRS[(h >> 3) % HAIRS.length], hairStyle: STYLES[(h >> 5) % STYLES.length], num: NUM[id], numColor: rival ? '#fff' : '#fff', gk};
};

/* ---------------------------------------------------------------- cameras */
type Cam = {k?: string; f?: number[]; d?: number; w?: number; el?: number; az?: number};
const camPose = (c: Cam): {pos: THREE.Vector3; look: THREE.Vector3; fov: number; drift: number} => {
  const F = toM(c.f ?? [0.5, 0.5]);
  const d = c.d ?? 12;
  const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  if (c.k === 'z') {
    // tactical framing: fit a given WIDTH (metres) of pitch on screen from an elevated angle, optional diagonal (az)
    const fov = 60, tanH = Math.tan((fov / 2) * Math.PI / 180) * (1080 / 1920);
    const dist = ((c.w ?? 44) / 2) / tanH;
    const el = ((c.el ?? 45) * Math.PI) / 180, az = ((c.az ?? 0) * Math.PI) / 180;
    return {pos: V(F[0] + Math.sin(az) * Math.cos(el) * dist, Math.sin(el) * dist, F[1] + Math.cos(az) * Math.cos(el) * dist), look: V(F[0], 0.8, F[1]), fov, drift: 0.04};
  }
  switch (c.k) {
    case 'top': return {pos: V(F[0] * 0.4, 44, F[1] + 27), look: V(F[0] * 0.4, 0, F[1] - 1), fov: 56, drift: 0.05};
    case 'back': return {pos: V(F[0] * 0.6, 3.4 + d * 0.22, F[1] + d), look: V(F[0] * 0.9, 2.4, F[1] - 4), fov: 58, drift: 0.12};
    case 'front': return {pos: V(F[0] * 0.8 + 1.5, 3.2 + d * 0.15, F[1] - d), look: V(F[0], 2.4, F[1] + 2), fov: 58, drift: 0.12};
    case 'side': return {pos: V(F[0] + d, 4 + d * 0.15, F[1] + 5), look: V(F[0], 2, F[1] - 1), fov: 56, drift: 0.1};
    case 'sideL': return {pos: V(F[0] + d * 0.8 + 9, 4 + d * 0.15, F[1] + 6), look: V(F[0], 2, F[1] - 1), fov: 56, drift: 0.1};
    case 'orbit': return {pos: V(Math.sin(0.4) * 34, 24, Math.cos(0.4) * 34 + F[1]), look: V(0, 0, F[1] - 4), fov: 60, drift: 0};
    default: return {pos: V(0, 38, 47), look: V(0, 0, -4), fov: 62, drift: 0.04};
  }
};

/* ---------------------------------------------------------------- 3D overlays */
const Ring: React.FC<{x: number; z: number; c: string; r?: number; pulse?: number; dashed?: boolean}> = ({x, z, c, r = 1.9, pulse = 1}) => (
  <mesh position={[x, 0.08, z]} rotation={[-Math.PI / 2, 0, 0]} scale={pulse}>
    <ringGeometry args={[r * 0.82, r, 32]} />
    <meshBasicMaterial color={c} transparent opacity={0.95} depthWrite={false} />
  </mesh>
);
const Strip: React.FC<{a: number[]; b: number[]; c: string; w?: number; head?: boolean; k?: number; y?: number}> = ({a, b, c, w = 0.55, head, k = 1, y = 0.1}) => {
  const dx = b[0] - a[0], dz = b[1] - a[1];
  const len = Math.hypot(dx, dz) * k;
  if (len < 0.05) return null;
  const ang = Math.atan2(dx, dz);
  const hl = head ? 2.2 : 0;
  const L = Math.max(0.05, len - hl);
  return (
    <group position={[a[0], y, a[1]]} rotation={[0, ang, 0]}>
      <mesh position={[0, 0, L / 2]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[w, L]} /><meshBasicMaterial color={c} transparent opacity={0.95} depthWrite={false} /></mesh>
      {head && k > 0.2 && (
        <mesh position={[0, 0, L + hl / 2]} rotation={[-Math.PI / 2, 0, 0]}>
          <coneGeometry args={[1.25, hl, 3]} /><meshBasicMaterial color={c} depthWrite={false} />
        </mesh>
      )}
    </group>
  );
};
const Tri: React.FC<{pts: number[][]; c: string; k: number}> = ({pts, c, k}) => {
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap((p) => [p[0], 0.09, p[1]]), 3));
    g.setIndex([0, 1, 2, 0, 2, 1]);
    return g;
  }, [JSON.stringify(pts)]);
  return (
    <group>
      <mesh geometry={geo}><meshBasicMaterial color={c} transparent opacity={0.28 * k} depthWrite={false} side={THREE.DoubleSide} /></mesh>
      {pts.map((p, i) => <Strip key={i} a={p} b={pts[(i + 1) % 3]} c={c} w={0.45} k={k} />)}
    </group>
  );
};

/* ---------------------------------------------------------------- scene */
type P2 = number[];
const resolve = (beats: any[]) => {
  let form = 'att';
  return beats.map((b) => { if (b.form) form = b.form; return {...b, form}; });
};
const startOf = (b: any): Record<string, P2> => ({...(OURS as any)[b.form], ...RIVALS, ...(b.pos ?? {})});
const endOf = (b: any): Record<string, P2> => ({...startOf(b), ...(b.posTo ?? {})});

const CamRig: React.FC<{cam: THREE.PerspectiveCamera}> = ({cam}) => {
  const {camera} = useThree();
  camera.position.copy(cam.position);
  camera.quaternion.copy(cam.quaternion);
  (camera as THREE.PerspectiveCamera).fov = cam.fov;
  (camera as THREE.PerspectiveCamera).aspect = cam.aspect;
  (camera as THREE.PerspectiveCamera).updateProjectionMatrix();
  camera.updateMatrixWorld();
  return null;
};

export const Match: React.FC<MatchProps> = ({episode, data, timings, starts}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  if (!data || !timings || !starts) return null;

  let si = starts.length - 1;
  for (let i = 0; i < starts.length; i++) if (frame >= starts[i]) si = i;
  const sc = data.scenes[si];
  const tm = timings[sc.id];
  const tScene = (frame - starts[si]) / fps;
  const beats = resolve(sc.beats);
  let bi = 0;
  for (let i = 0; i < beats.length; i++) if (tScene >= tm.beats[i]) bi = i;
  const b = beats[bi];
  const bt0 = bi === 0 ? 0 : tm.beats[bi];
  const bt1 = bi === beats.length - 1 ? tm.dur : tm.beats[bi + 1];
  const t = tScene - bt0;
  const p = clamp(t / Math.max(0.25, bt1 - bt0));
  const absT = frame / fps;

  // previous beat (for smooth transitions across beats and scenes)
  const prevBeat = bi > 0 ? beats[bi - 1] : si > 0 ? (() => { const pb = resolve(data.scenes[si - 1].beats); return pb[pb.length - 1]; })() : b;
  const s0 = startOf(b), e0 = endOf(b), pe = endOf(prevBeat);
  const ent = easeInOut(clamp(t / 0.5));

  const ids = Object.keys(s0);
  const posAt = (id: string, tt: number): P2 => {
    const e = easeInOut(clamp(tt / 0.5));
    let x = lerp(pe[id][0], s0[id][0], e), y = lerp(pe[id][1], s0[id][1], e);
    if (b.posTo?.[id]) { const k = easeInOut(clamp(tt / Math.max(0.25, bt1 - bt0))); x = lerp(x, e0[id][0], k); y = lerp(y, e0[id][1], k); }
    const o = b.osc?.[id];
    if (o) { y += Math.sin(tt * o[2]) * o[1]; x += Math.sin(tt * o[2]) * o[0]; }
    return [x, y];
  };
  const M: Record<string, [number, number]> = {};
  const YAW: Record<string, number> = {};
  const MOVING: Record<string, boolean> = {};
  for (const id of ids) {
    const a = posAt(id, t), a2 = posAt(id, t + 0.1);
    M[id] = toM(a);
    const m2 = toM(a2);
    const dx = m2[0] - M[id][0], dz = m2[1] - M[id][1];
    const sp = Math.hypot(dx, dz) / 0.1;
    MOVING[id] = sp > 1.0;
    const rival = id.startsWith('r') && id !== 'GK';
    YAW[id] = MOVING[id] ? Math.atan2(dx, dz) : rival ? 0 : Math.PI;
  }

  // camera
  const camA = camPose(b.cam ?? {});
  const prevCam = camPose(prevBeat.cam ?? {});
  const camE = easeInOut(clamp(t / 0.45));
  const pushK = camA.drift * easeInOut(p);
  const pos = prevCam.pos.clone().lerp(camA.pos, camE);
  const look = prevCam.look.clone().lerp(camA.look, camE);
  pos.lerp(look, pushK);
  const sh = (b.shake ?? 0) + (b.flash ? 0.08 * clamp(1 - t / 0.3) : 0);
  if (sh) { pos.x += Math.sin(t * 53) * sh; pos.y += Math.sin(t * 61) * sh; }
  const fov = lerp(prevCam.fov, camA.fov, camE) - (b.flash ? 5 * clamp(1 - t / 0.25) : 0);
  const cam = new THREE.PerspectiveCamera(fov, width / height, 0.1, 400);
  cam.position.copy(pos);
  cam.lookAt(look);
  cam.updateMatrixWorld();

  const project = (v: THREE.Vector3) => { const q = v.clone().project(cam); return [(q.x * 0.5 + 0.5) * width, (-q.y * 0.5 + 0.5) * height]; };
  const where = (at: string | number[]): [number, number] => (typeof at === 'string' ? M[at] : toM(at as number[]));
  const hl: string[] = b.hl ?? [];
  const ring: string[] = b.ring ?? [];

  const poseOf = (id: string): Pose => (b.an?.[id] as Pose) ?? (MOVING[id] ? 'run' : 'idle');
  const phaseOf = (id: string) => (hashId(id) % 9) * 0.7;

  // ball
  let ball: number[] | null = null;
  if (b.ball) {
    const k = easeOut(clamp(t / Math.max(0.3, (bt1 - bt0) * 0.7)));
    const A = toM(b.ball.from), Z = toM(b.ball.to);
    ball = [lerp(A[0], Z[0], k), 0.35 + Math.sin(k * Math.PI) * 2.5, lerp(A[1], Z[1], k)];
  }

  const words = b.cap ? parseCaption(b.cap) : [];
  const capPop = easeOut(clamp(t / 0.16));
  const big = b.big;
  const bigPop = big ? easeOut(clamp(t / 0.25)) : 0;

  const tagProj = (id: string) => project(new THREE.Vector3(M[id][0], 4.9, M[id][1]));

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: width * GL_SCALE, height: height * GL_SCALE, transform: `scale(${1 / GL_SCALE})`, transformOrigin: '0 0'}}>
        <ThreeCanvas width={Math.round(width * GL_SCALE)} height={Math.round(height * GL_SCALE)} camera={{fov: 60, near: 0.1, far: 400, position: [0, 30, 40]}} gl={{antialias: true}}>
          <CamRig cam={cam} />
          <color attach="background" args={['#0a0a14']} />
          <ambientLight intensity={0.95} />
          <hemisphereLight args={['#ffffff', '#3a6a3a', 0.6]} />
          <directionalLight position={[14, 30, 18]} intensity={1.7} />
          <fog attach="fog" args={['#0a0a14', 120, 330]} />
          <Arena t={absT} jump={b.crowd === 'jump'} />
          {ids.map((id) => (
            <group key={id} position={[M[id][0], 0, M[id][1]]} rotation={[0, YAW[id], 0]} scale={hl.includes(id) ? 1.08 : 1}>
              <Athlete look={lookFor(id)} pose={poseOf(id)} t={t} phase={phaseOf(id)} scale={PS} fallP={clamp(t / 0.35)} />
            </group>
          ))}
          {/* ground decals */}
          {hl.map((id) => <Ring key={'h' + id} x={M[id][0]} z={M[id][1]} c={id.startsWith('r') && id !== 'GK' ? '#4db8ff' : '#ffd21f'} pulse={1 + Math.sin(t * 8) * 0.05} />)}
          {ring.map((id) => <Ring key={'r' + id} x={M[id][0]} z={M[id][1]} c="#ff3b3b" r={2.5} pulse={1 + Math.sin(t * 12) * 0.1} />)}
          {(b.lines ?? []).map((l: any, i: number) => <Strip key={'l' + i} a={where(l[0])} b={where(l[1])} c={l[2] ?? '#fff'} w={0.4} k={easeOut(clamp((t - i * 0.1) / 0.3))} />)}
          {(b.arrows ?? []).map((a: any, i: number) => <Strip key={'a' + i} a={where(a.from)} b={where(a.to)} c={a.c} head k={easeOut(clamp((t - 0.1 - i * 0.1) / 0.35))} />)}
          {(b.tri ?? []).map((tr: any[], i: number) => <Tri key={'t' + i} pts={tr.map((id) => where(id))} c="#ffd21f" k={easeOut(clamp((t - i * 0.12) / 0.3))} />)}
          {ball && <mesh position={[ball[0], ball[1], ball[2]]}><sphereGeometry args={[0.55, 14, 12]} /><meshStandardMaterial color="#ffffff" roughness={0.5} /></mesh>}
        </ThreeCanvas>
      </div>

      {/* HUD */}
      <div style={{position: 'absolute', top: 58, left: 0, right: 0, textAlign: 'center', color: '#fff9', fontFamily: FONT, fontSize: 30, letterSpacing: 8, textShadow: '0 2px 6px #000'}}>TACTICS FOR IDIOTS</div>
            <div style={{position: 'absolute', left: 36, bottom: 40, display: 'flex', gap: 22, fontFamily: FONT, fontSize: 34, color: '#fff', textShadow: '0 2px 6px #000'}}>
        <span><span style={{display: 'inline-block', width: 22, height: 22, borderRadius: 11, background: '#d8161f', border: '3px solid #fff', marginRight: 10}} />UNITED 3-4-3</span>
        <span><span style={{display: 'inline-block', width: 22, height: 22, borderRadius: 11, background: '#1f63e0', border: '3px solid #fff', marginRight: 10}} />RIVAL 4-4-2</span>
      </div>
      {words.length > 0 && (
        <div style={{position: 'absolute', left: 50, right: 50, top: 120, height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontFamily: FONT, fontSize: 96, lineHeight: 1.04, textShadow: stroke, transform: `scale(${0.88 + 0.12 * capPop})`, opacity: capPop}}>
          <div>{words.map((x, i) => <span key={i} style={{color: x.c, marginRight: 20, display: 'inline-block'}}>{x.w}</span>)}</div>
        </div>
      )}
      {hl.map((id) => {
        const [sx, sy] = tagProj(id);
        const lab = id.startsWith('r') && id !== 'GK' ? TAG[id] : id;
        return <div key={'tg' + id} style={{position: 'absolute', left: sx, top: sy, transform: 'translate(-50%,-100%)', fontFamily: FONT, fontSize: 34, color: '#fff', background: id.startsWith('r') && id !== 'GK' ? '#1f63e0' : '#d8161f', border: '3px solid #fff', borderRadius: 8, padding: '2px 12px'}}>{lab}</div>;
      })}
      {(b.labels ?? []).map((l: any, i: number) => {
        const m = where(l.at);
        const [sx, sy] = project(new THREE.Vector3(m[0], typeof l.at === 'string' ? 6.6 : 0.5, m[1]));
        const a = easeOut(clamp((t - 0.12 - i * 0.08) / 0.2));
        return <div key={'lb' + i} style={{position: 'absolute', left: sx, top: sy, transform: `translate(-50%,-100%) scale(${0.7 + 0.3 * a})`, opacity: a, fontFamily: FONT, fontSize: 42, color: l.c, background: 'rgba(8,10,16,.9)', border: `4px solid ${l.c}`, borderRadius: 12, padding: '4px 20px', whiteSpace: 'nowrap'}}>{l.text}</div>;
      })}
      {big && <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: FONT, fontSize: 340, color: big.c, textShadow: stroke, transform: `scale(${0.4 + 0.6 * bigPop})`, opacity: bigPop}}>{big.text}</div>}
      {b.flash && <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: clamp(1 - t / 0.25) * 0.55}} />}

      {data.scenes.map((s: any, i: number) => (
        <Sequence key={s.id} from={starts[i]} durationInFrames={Math.ceil(timings[s.id].dur * fps) + 1}>
          <Audio src={staticFile(`episodes/${episode}/audio/${timings[s.id].file}`)} />
        </Sequence>
      ))}
      {data.scenes.flatMap((s: any, i: number) => s.beats.map((bb: any, j: number) => bb.sfx ? (
        <Sequence key={`${s.id}-${j}`} from={starts[i] + Math.round(timings[s.id].beats[j] * fps)} durationInFrames={90}>
          <Audio src={staticFile(`shared/sfx-${bb.sfx}.mp3`)} volume={0.25} />
        </Sequence>
      ) : null))}
    </AbsoluteFill>
  );
};
