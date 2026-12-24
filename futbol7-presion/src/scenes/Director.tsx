import React from 'react';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {Player3D, Anim} from '../components/Player3D';
import {HeadlessChicken3D, Poof} from '../components/HeadlessChicken3D';
import {Ball, BALL_R} from '../components/Ball';
import {PitchEnvironment} from '../components/PitchEnvironment';
import {ease, lerp, clamp01, out, sm, V3} from '../lib/math';
import {Scene, Spec, P2, ROSTER} from './types';
import {s1, s2, s3} from './act1';
import {s4, s5, s6, s7, s8, s9, s10} from './act2';
import {s11, s12, s13, s14, s15, REWIND} from './act3';

export const SCENES: Scene[] = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15];
export const sceneAt = (t: number) => SCENES.find((s) => t >= s.from && t < s.to) ?? SCENES[SCENES.length - 1];

/** smooth position through the keys (Hermite with zero speed at rests and ends) */
const posAt = (s: Spec, t: number): P2 => {
  const k = s.k;
  if (t <= k[0][0]) return [k[0][1], k[0][2]];
  if (t >= k[k.length - 1][0]) return [k[k.length - 1][1], k[k.length - 1][2]];
  let i = 0; while (t > k[i + 1][0]) i++;
  const a = k[i], b = k[i + 1], d = b[0] - a[0], u = (t - a[0]) / d;
  const tan = (j: number, c: 1 | 2) => {
    if (j === 0 || j === k.length - 1) return 0;
    const p = k[j - 1], q = k[j + 1];
    if (Math.hypot(k[j][1] - p[1], k[j][2] - p[2]) < 0.05 || Math.hypot(q[1] - k[j][1], q[2] - k[j][2]) < 0.05) return 0;
    return (q[c] - p[c]) / (q[0] - p[0]);
  };
  const u2 = u * u, u3 = u2 * u;
  const h = (c: 1 | 2) => (2 * u3 - 3 * u2 + 1) * a[c] + (u3 - 2 * u2 + u) * d * tan(i, c) + (-2 * u3 + 3 * u2) * b[c] + (u3 - u2) * d * tan(i + 1, c);
  return [h(1), h(2)];
};

const distCache = new WeakMap<Spec, number[]>();
const distAt = (s: Spec, from: number, to: number, t: number) => {
  let d = distCache.get(s);
  if (!d) {
    d = [0];
    let p = posAt(s, from);
    for (let i = 1; i <= Math.ceil((to - from) * 60); i++) {
      const q = posAt(s, from + i / 60);
      d.push(d[i - 1] + Math.hypot(q[0] - p[0], q[1] - p[1]));
      p = q;
    }
    distCache.set(s, d);
  }
  return d[Math.max(0, Math.min(d.length - 1, Math.round((t - from) * 60)))];
};
const lerpAngle = (a: number, b: number, k: number) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;

const resolve = (sc: Scene, s: Spec, t: number, ball: P2 | null) => {
  const [x, z] = posAt(s, t);
  const a = posAt(s, t - 0.06), b = posAt(s, t + 0.06);
  const vx = (b[0] - a[0]) / 0.12, vz = (b[1] - a[1]) / 0.12, speed = Math.hypot(vx, vz);
  const look: P2 | null = s.look === 'ball' ? ball : s.look ?? null;
  let yaw = look && Math.hypot(look[0] - x, look[1] - z) > 0.3 ? Math.atan2(look[0] - x, look[1] - z) : 0;
  let anim: Anim = s.anim?.(t) ?? (speed > 5 ? 'sprint' : speed > 0.6 ? 'run' : 'idle');
  if (anim === 'run' || anim === 'sprint') yaw = lerpAngle(yaw, Math.atan2(vx, vz), clamp01((speed - 0.6) / 1.2));
  let kickP = 0;
  for (const [tk, tx, tz] of s.kicks ?? []) {
    if (t > tk - 0.4 && t < tk + 0.34) {
      const k = clamp01((t - tk + 0.4) / 0.14);
      yaw = lerpAngle(yaw, Math.atan2(tx - x, tz - z), k);
      anim = 'kick'; kickP = clamp01((t - tk + 0.27) / 0.6);
    }
  }
  if (anim === 'dive') kickP = clamp01((t - 42.1) / 0.45);
  let head = 0;
  if (ball) head = Math.max(-0.9, Math.min(0.9, Math.atan2(Math.sin(Math.atan2(ball[0] - x, ball[1] - z) - yaw), Math.cos(Math.atan2(ball[0] - x, ball[1] - z) - yaw))));
  return {x, z, yaw, anim, speed, kickP, head, dist: distAt(s, sc.from, sc.to, t)};
};

/** ball on the grass: owned (at a player's feet) or travelling between keys */
const ballAt = (sc: Scene, t: number): {x: number; z: number; y: number} => {
  const k = sc.ball;
  const place = (target: P2 | string, when: number): P2 => {
    if (typeof target !== 'string') return target;
    const s = sc.players[target];
    const p = posAt(s, when);
    const r = resolve(sc, s, when, null);
    let yaw = r.yaw;
    if (r.anim === 'idle' || r.anim === 'ask' || r.anim === 'frustrated') yaw = s.look && s.look !== 'ball' ? r.yaw : Math.atan2(-p[0] * 0.3, -p[1] * 0.3 || 1);
    const touch = r.speed > 1 ? Math.abs(Math.sin(r.dist * 1.9)) * 0.7 : 0;
    return [p[0] + Math.sin(yaw) * (0.85 + touch), p[1] + Math.cos(yaw) * (0.85 + touch)];
  };
  let i = 0; while (i < k.length - 1 && t >= k[i + 1][0]) i++;
  const a = k[i], b = k[i + 1];
  if (!b || t <= a[0] || (typeof a[1] === 'string' && a[1] === b[1])) { const p = place(a[1], t); return {x: p[0], z: p[1], y: 0}; }
  const u = clamp01((t - a[0]) / (b[0] - a[0])), e = 1 - Math.pow(1 - u, 1.6);
  const p = place(a[1], a[0]), q = place(b[1], b[0]);
  return {x: lerp(p[0], q[0], e), z: lerp(p[1], q[1], e), y: (b[2] ?? 0.12) * Math.sin(u * Math.PI)};
};

const Cam: React.FC<{sc: Scene; t: number}> = ({sc, t}) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const k = sc.cam;
  let i = 0; while (i < k.length - 2 && t >= k[i + 1][0]) i++;
  const a = k[i], b = k[i + 1] ?? a;
  const u = b === a ? 0 : ease((t - a[0]) / (b[0] - a[0]));
  const mix = (p: V3, q: V3): V3 => [lerp(p[0], q[0], u), lerp(p[1], q[1], u), lerp(p[2], q[2], u)];
  const pos = mix(a[1], b[1]), tar = mix(a[2], b[2]);
  // handheld drift + impact shake
  let sh = 0;
  for (const [ti, amp] of [[2.35, 0.55], [17.0, 0.5], [39.95, 0.3], [42.5, 0.6], [49.35, 0.5]]) if (t >= ti) sh += amp * Math.exp(-(t - ti) * 7);
  const d = Math.hypot(pos[0] - tar[0], pos[1] - tar[1], pos[2] - tar[2]);
  const k2 = sc.open ? 0 : d / 90; // no drift on the near-vertical top view
  camera.position.set(pos[0] + Math.sin(t * 1.3) * 0.12 * k2 + Math.sin(t * 71) * sh * k2 * 2, pos[1] + Math.sin(t * 1.7) * 0.08 * k2 + Math.sin(t * 83) * sh * k2 * 2, pos[2]);
  // quick punch-in at the start of every scene
  camera.fov = lerp(a[3] ?? 45, b[3] ?? 45, u) * (sc.from === 0 ? 1 : 1 + 0.07 * (1 - out((t - sc.from) / 0.35)));
  camera.near = 0.3; camera.far = 800;
  camera.lookAt(tar[0], tar[1], tar[2]);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
  return null;
};

export const World: React.FC<{t: number}> = ({t}) => {
  const sc = sceneAt(t);
  // rewind: scene 12 opens by running scene 11's last steal backwards
  const b = ballAt(sc, t);
  const prev = ballAt(sc, t - 1 / 60);
  const moved = Math.hypot(b.x - prev.x, b.z - prev.z);
  const heading = moved > 0.001 ? Math.atan2(b.x - prev.x, b.z - prev.z) : 0;
  const roll = (b.x * Math.sin(heading) + b.z * Math.cos(heading)) / BALL_R;
  return (
    <>
      <Cam sc={sc} t={t} />
      <PitchEnvironment time={t} sink={sc.open ? sm(t, sc.from, sc.from + 0.7) : 0} />
      {Object.entries(sc.players).map(([id, s]) => {
        if (s.hide?.(t)) return null;
        const r = resolve(sc, s, t, [b.x, b.z]);
        const [team, num] = ROSTER[id];
        const rewind = sc.from === REWIND[0] && t < REWIND[1];
        return <Player3D key={id} team={team} num={num} seed={num + (team.startsWith('red') ? 2 : 0)} x={r.x} z={r.z} yaw={r.yaw} anim={rewind ? 'idle' : r.anim} time={t} dist={r.dist} speed={r.speed} headYaw={r.head} kickP={r.kickP} ring={s.ring?.(t) ?? null} />;
      })}
      {(sc.chickens ?? []).map((c) => {
        const age = t - c.from;
        const s = sc.players[c.id];
        const start = posAt(s, c.from);
        const nodes: React.ReactNode[] = [<Poof key={'p' + c.id} x={start[0]} z={start[1]} age={age} seed={c.num * 31} />];
        if (t >= c.from && t < c.to) {
          const circle = (u: number): P2 => [c.cx + Math.sin(c.ph + u * c.w) * c.r + Math.sin(u * 7.3 + c.num) * 0.5, c.cz + Math.cos(c.ph + u * c.w) * c.r * 0.8 + Math.cos(u * 6.1 + c.num) * 0.5];
          const k = out(age / 0.7);
          const at2 = (u: number): P2 => { const p = circle(u), e = out(u / 0.7); return [lerp(start[0], p[0], e), lerp(start[1], p[1], e)]; };
          const p = at2(age), q = at2(age + 0.05);
          nodes.push(<HeadlessChicken3D key={c.id} x={p[0]} z={p[1]} yaw={Math.atan2(q[0] - p[0], q[1] - p[1])} num={c.num} time={t} scale={1.9 * (0.6 + 0.4 * k) * (sc.from > 40 ? 1.7 : 1)} />);
        }
        return <React.Fragment key={c.id}>{nodes}</React.Fragment>;
      })}
      {sc === s13 && s13.chickens!.map((c) => <Poof key={'end' + c.id} x={c.cx} z={c.cz} age={t - c.to} seed={c.num * 57} />)}
      <Ball x={b.x} y={b.y} z={b.z} roll={roll} heading={heading} />
      {sc.overlay?.(t)}
    </>
  );
};
