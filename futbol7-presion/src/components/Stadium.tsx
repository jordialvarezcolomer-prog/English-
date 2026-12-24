import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {canvasTex, radial} from '../lib/textures';
import {rnd, sm} from '../lib/math';

/** Two-tier rounded bowl around the pitch. Everything is described by `d`, the distance out from the front wall. */
const CX = 17, CZ = 25, R0 = 6; // corner centres and radius of the front wall (|x|=23, |z|=31)

type Sample = {cx: number; cz: number; nx: number; nz: number};
/** points around the rounded rectangle, `step` metres apart at offset d */
const loop = (d: number, step: number): Sample[] => {
  const r = R0 + d;
  const parts: {len: number; at: (u: number) => Sample}[] = [];
  const line = (x0: number, z0: number, x1: number, z1: number, nx: number, nz: number) =>
    parts.push({len: Math.hypot(x1 - x0, z1 - z0), at: (u) => ({cx: x0 + (x1 - x0) * u, cz: z0 + (z1 - z0) * u, nx, nz})});
  const arc = (cx: number, cz: number, a0: number) =>
    parts.push({len: (r * Math.PI) / 2, at: (u) => ({cx, cz, nx: Math.cos(a0 + (u * Math.PI) / 2), nz: Math.sin(a0 + (u * Math.PI) / 2)})});
  line(CX, -CZ, CX, CZ, 1, 0); arc(CX, CZ, 0); line(CX, CZ, -CX, CZ, 0, 1); arc(-CX, CZ, Math.PI / 2);
  line(-CX, CZ, -CX, -CZ, -1, 0); arc(-CX, -CZ, Math.PI); line(-CX, -CZ, CX, -CZ, 0, -1); arc(CX, -CZ, Math.PI * 1.5);
  const total = parts.reduce((a, p) => a + p.len, 0);
  const n = Math.round(total / step);
  return Array.from({length: n}, (_, i) => {
    let s = (i / n) * total, j = 0;
    while (s > parts[j].len) { s -= parts[j].len; j++; }
    return parts[j].at(s / parts[j].len);
  });
};
const pt = (s: Sample, d: number): [number, number] => [s.cx + s.nx * (R0 + d), s.cz + s.nz * (R0 + d)];

/** sweep a (d, y) profile around the bowl. u runs 0..reps around the loop */
const sweep = (profile: [number, number][], reps = 1) => {
  const s = loop(0, 1.2);
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const W = profile.length;
  for (let i = 0; i <= s.length; i++) {
    const smp = s[i % s.length];
    profile.forEach(([d, y], j) => { const [x, z] = pt(smp, d); pos.push(x, y, z); uv.push((i / s.length) * reps, j / (W - 1)); });
    if (i < s.length) for (let j = 0; j < W - 1; j++) { const a = i * W + j, b = a + W; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  const flat = g.toNonIndexed(); flat.computeVertexNormals();
  return flat;
};

const ROW = 0.95, RISE = 0.62, ROWS = 9;
const TIERS = [{d: 0, y: 1.2}, {d: 10.2, y: 9}];
const stairs = (d0: number, y0: number) => {
  const p: [number, number][] = [[d0, y0]];
  for (let i = 0; i < ROWS; i++) { p.push([d0 + (i + 1) * ROW, y0 + i * RISE]); p.push([d0 + (i + 1) * ROW, y0 + (i + 1) * RISE]); }
  return p;
};

// ── crowd ──
type Fan = {x: number; y: number; z: number; yaw: number; seed: number; shirt: THREE.Color; skin: THREE.Color};
const HOME = ['#19a7ff', '#1488e8', '#ffffff', '#0e3f9e', '#19a7ff'];
const AWAY = ['#e11d2e', '#b3121f', '#ffffff', '#e11d2e'];
const NEUTRAL = ['#2b3247', '#50586e', '#c9ced8', '#1b2030', '#8a6d3b', '#3c4a3a', '#7d2e46'];
const buildFans = () => {
  const fans: Fan[] = [];
  let n = 0;
  for (const tier of TIERS) for (let row = 0; row < ROWS; row++) {
    const d = tier.d + (row + 0.55) * ROW, y = tier.y + row * RISE;
    loop(d, 0.86).forEach((s, i) => {
      n++;
      if (i % 17 === 0 || rnd(n * 3.7) > 0.95) return; // aisles and empty seats
      const [x, z] = pt(s, d);
      const set = z < -24 ? AWAY : z > 14 || x < -18 ? HOME : NEUTRAL;
      const c = rnd(n) < 0.72 ? set[n % set.length] : NEUTRAL[n % NEUTRAL.length];
      fans.push({x, y, z, yaw: Math.atan2(-s.nx, -s.nz), seed: n, shirt: new THREE.Color(c), skin: new THREE.Color(['#e3a672', '#b06f36', '#7d471c', '#eeb288'][n % 4])});
    });
  }
  return fans;
};

const bodyGeo = (() => { const g = new THREE.CylinderGeometry(0.2, 0.27, 0.66, 7); g.scale(1, 1, 0.7); g.translate(0, 0.45, 0); return g; })();
const headGeo = (() => { const g = new THREE.IcosahedronGeometry(0.17, 1); g.translate(0, 0.97, 0); return g; })();
const armGeo = (() => { const g = new THREE.BoxGeometry(0.1, 0.52, 0.1); g.translate(0, 0.24, 0); return g; })();

const Crowd: React.FC<{time: number}> = ({time}) => {
  const fans = useMemo(buildFans, []);
  const body = useRef<THREE.InstancedMesh>(null), head = useRef<THREE.InstancedMesh>(null), arms = useRef<THREE.InstancedMesh>(null);
  useLayoutEffect(() => {
    fans.forEach((f, i) => {
      body.current!.setColorAt(i, f.shirt); head.current!.setColorAt(i, f.skin);
      arms.current!.setColorAt(i * 2, f.shirt); arms.current!.setColorAt(i * 2 + 1, f.shirt);
    });
    for (const m of [body, head, arms]) m.current!.instanceColor!.needsUpdate = true;
  }, [fans]);
  useLayoutEffect(() => {
    // how excited the whole stadium is: goal, trigger, steal
    const goal = sm(time, 42.45, 42.8) * (1 - sm(time, 44, 44.6));
    const buzz = Math.max(goal, 0.6 * sm(time, 17, 17.3) * (1 - sm(time, 18.4, 19)), 0.5 * sm(time, 40, 40.3) * (1 - sm(time, 41.5, 42)));
    const o = new THREE.Object3D();
    fans.forEach((f, i) => {
      const r = rnd(f.seed * 1.3);
      const up = r < 0.12 + buzz * 0.75;
      const jump = up ? Math.abs(Math.sin(time * (5 + r * 4) + f.seed)) * (0.12 + goal * 0.3) : Math.sin(time * 2 + f.seed) * 0.025;
      o.position.set(f.x, f.y + jump, f.z); o.rotation.set(0, f.yaw, 0); o.scale.setScalar(0.95 + rnd(f.seed) * 0.2); o.updateMatrix();
      body.current!.setMatrixAt(i, o.matrix); head.current!.setMatrixAt(i, o.matrix);
      for (let a = 0; a < 2; a++) {
        const s = a ? 1 : -1;
        o.position.set(f.x + Math.cos(f.yaw) * s * 0.27, f.y + 0.7 + jump, f.z - Math.sin(f.yaw) * s * 0.27);
        o.rotation.set(0, f.yaw, up ? -s * (0.3 + Math.sin(time * 7 + f.seed) * 0.25) : -s * 2.85, 'YXZ'); o.updateMatrix();
        arms.current!.setMatrixAt(i * 2 + a, o.matrix);
        o.rotation.order = 'XYZ';
      }
    });
    for (const m of [body, head, arms]) m.current!.instanceMatrix.needsUpdate = true;
  }, [fans, time]);
  const flashes = Math.floor(time * 12);
  return (
    <group>
      <instancedMesh ref={body} args={[bodyGeo, undefined, fans.length]} frustumCulled={false}><meshLambertMaterial /></instancedMesh>
      <instancedMesh ref={head} args={[headGeo, undefined, fans.length]} frustumCulled={false}><meshLambertMaterial /></instancedMesh>
      <instancedMesh ref={arms} args={[armGeo, undefined, fans.length * 2]} frustumCulled={false}><meshLambertMaterial /></instancedMesh>
      {Array.from({length: 7}, (_, i) => {
        const f = fans[Math.floor(rnd(flashes * 13 + i * 7) * fans.length)];
        return <sprite key={i} position={[f.x, f.y + 1.1, f.z]} scale={[1.3, 1.3, 1]}><spriteMaterial map={radial()} color={[3, 3, 3.3]} toneMapped={false} transparent depthWrite={false} blending={THREE.AdditiveBlending} /></sprite>;
      })}
    </group>
  );
};

// ── LED boards, roof, screen ──
const ledTex = () => {
  const t = canvasTex('led', 2048, 64, (g) => {
    g.fillStyle = '#06102a'; g.fillRect(0, 0, 2048, 64);
    g.font = '900 44px Montserrat'; g.textBaseline = 'middle';
    ([['PRESS TOGETHER', '#24e6ff', 20], ['7-A-SIDE NIGHT', '#ffffff', 540], ['ALL AT ONCE', '#ffc93c', 1060], ['NO GAPS', '#27ff8c', 1560]] as const).forEach(([w, c, x]) => {
      g.fillStyle = c; g.fillText(w, x + 20, 34); g.fillRect(x + 440, 26, 16, 16);
    });
  });
  t.wrapS = THREE.RepeatWrapping;
  return t;
};

/** straight pitch-side boards, scrolling */
const Boards: React.FC<{time: number}> = ({time}) => {
  const runs: [number, number, number, number, number][] = [[-21.6, 0, Math.PI / 2, 56, 3], [21.6, 0, -Math.PI / 2, 56, 3], [0, -29.6, 0, 40, 2], [0, 29.6, Math.PI, 40, 2]];
  return (
    <group>
      {runs.map(([x, z, ry, len, rep], i) => {
        const tex = ledTex().clone(); tex.needsUpdate = true; tex.repeat.set(rep, 1); tex.offset.x = (time * 0.05 + i * 0.25) % 1;
        return (
          <group key={i} position={[x, 0.45, z]} rotation={[0, ry, 0]}>
            <mesh><boxGeometry args={[len, 0.9, 0.16]} /><meshStandardMaterial color="#0a0e18" /></mesh>
            <mesh position={[0, 0, 0.09]}><planeGeometry args={[len, 0.8]} /><meshBasicMaterial map={tex} color={[1.15, 1.15, 1.15]} toneMapped={false} /></mesh>
          </group>
        );
      })}
    </group>
  );
};

const Screen: React.FC<{time: number; z: number}> = ({time, z}) => {
  const goal = time >= 42.5;
  const tex = canvasTex('score' + goal, 768, 256, (g) => {
    g.fillStyle = '#050b1c'; g.fillRect(0, 0, 768, 256);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillStyle = '#19a7ff'; g.fillRect(40, 60, 200, 140); g.fillStyle = '#e11d2e'; g.fillRect(528, 60, 200, 140);
    g.fillStyle = '#fff'; g.font = '900 56px Montserrat'; g.fillText('BLUE', 140, 132); g.fillText('RED', 628, 132);
    g.font = '900 120px Montserrat'; g.fillStyle = goal ? '#ffc93c' : '#fff'; g.fillText(goal ? '1 - 0' : '0 - 0', 384, 136);
  });
  return (
    <group position={[0, 17.2, z]} rotation={[0, z > 0 ? Math.PI : 0, 0]}>
      <mesh><boxGeometry args={[14.6, 5.2, 0.5]} /><meshStandardMaterial color="#10141f" metalness={0.6} roughness={0.4} /></mesh>
      <mesh position={[0, 0, 0.28]}><planeGeometry args={[14, 4.6]} /><meshBasicMaterial map={tex} color={[1.1, 1.1, 1.1]} toneMapped={false} /></mesh>
    </group>
  );
};

const concrete = () => {
  const t = canvasTex('concrete', 256, 256, (g) => {
    g.fillStyle = '#1a2236'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 1800; i++) { g.fillStyle = i % 2 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.18)'; g.fillRect(rnd(i) * 256, rnd(i + 7) * 256, 3, 3); }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
};

const Structure: React.FC = () => {
  const geo = useMemo(() => ({
    front: sweep([[0, 0], [0, 1.2]]),
    lower: sweep(stairs(TIERS[0].d, TIERS[0].y), 60),
    ribbon: sweep([[9.6, TIERS[0].y + ROWS * RISE], [9.6, 9]]),
    band: sweep([[9.55, 7.35], [9.55, 8.45]], 6),
    upper: sweep(stairs(TIERS[1].d, TIERS[1].y), 60),
    back: sweep([[19, 14.5], [19.2, 20.6]]),
    outer: sweep([[19.8, 20.6], [19.8, 0]]),
    roof: sweep([[13.5, 20], [19.8, 20.9]]),
    edge: sweep([[13.5, 19.5], [13.5, 20]]),
    rail: sweep([[9.6, 9.05], [9.6, 9.2]]),
  }), []);
  const posts = useMemo(() => loop(18.8, 7), []);
  const lamps = useMemo(() => loop(13.3, 2.6), []);
  const band = ledTex();
  const seat = (c: string) => <meshStandardMaterial map={concrete()} color={c} roughness={0.95} side={THREE.DoubleSide} />;
  return (
    <group>
      <mesh geometry={geo.front}><meshStandardMaterial color="#0f4a9a" roughness={0.6} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.lower}>{seat('#b9c6e8')}</mesh>
      <mesh geometry={geo.ribbon}><meshStandardMaterial color="#141a2a" side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.band}><meshBasicMaterial map={band} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.rail}><meshBasicMaterial color={[1.6, 2.2, 3]} toneMapped={false} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.upper}>{seat('#a8b4d6')}</mesh>
      <mesh geometry={geo.back}><meshStandardMaterial color="#111727" side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.outer}><meshStandardMaterial color="#1b2236" metalness={0.4} roughness={0.6} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.roof}><meshStandardMaterial color="#222b42" metalness={0.65} roughness={0.45} side={THREE.DoubleSide} /></mesh>
      <mesh geometry={geo.edge}><meshStandardMaterial color="#c9d4ee" metalness={0.7} roughness={0.3} side={THREE.DoubleSide} /></mesh>
      {posts.map((s, i) => {
        const [x, z] = pt(s, 16.6);
        return (
          <group key={i} position={[x, 20.7, z]} rotation={[0, Math.atan2(s.nx, s.nz), 0]}>
            <mesh position={[0, 0.5, 0]} rotation={[0.14, 0, 0]}><boxGeometry args={[0.25, 0.3, 7]} /><meshStandardMaterial color="#8b97b5" metalness={0.8} roughness={0.35} /></mesh>
          </group>
        );
      })}
      {lamps.map((s, i) => {
        const [x, z] = pt(s, 13.3);
        return <mesh key={'l' + i} position={[x, 19.3, z]} rotation={[0, Math.atan2(s.nx, s.nz), 0]}><boxGeometry args={[1.5, 0.38, 0.2]} /><meshBasicMaterial color={[5, 5.4, 6.2]} toneMapped={false} /></mesh>;
      })}
      {lamps.filter((_, i) => i % 4 === 0).map((s, i) => {
        const [x, z] = pt(s, 13);
        return <sprite key={'g' + i} position={[x, 19.3, z]} scale={[7, 3.4, 1]}><spriteMaterial map={radial()} color="#9fc0ff" transparent opacity={0.3} blending={THREE.AdditiveBlending} depthWrite={false} /></sprite>;
      })}
    </group>
  );
};

const beamTex = () => canvasTex('beam', 8, 128, (g) => {
  const gr = g.createLinearGradient(0, 0, 0, 128);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 8, 128);
});
const Beam: React.FC<{x: number; z: number}> = ({x, z}) => {
  const head = new THREE.Vector3(x, 19, z), dir = new THREE.Vector3(x * 0.2, 0, z * 0.3).sub(head);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir.clone().normalize());
  return (
    <mesh position={head.clone().addScaledVector(dir, 0.5)} quaternion={q}>
      <coneGeometry args={[6.5, dir.length(), 24, 1, true]} />
      <meshBasicMaterial map={beamTex()} color="#8fb4ff" transparent opacity={0.04} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} />
    </mesh>
  );
};

const CornerFlag: React.FC<{x: number; z: number; time: number}> = ({x, z, time}) => (
  <group position={[x, 0, z]}>
    <mesh position={[0, 0.8, 0]}><cylinderGeometry args={[0.04, 0.04, 1.6, 8]} /><meshStandardMaterial color="#f2f2f2" /></mesh>
    <mesh position={[x > 0 ? -0.3 : 0.3, 1.4, 0]} rotation={[0, Math.sin(time * 6 + x) * 0.4, 0]}><planeGeometry args={[0.55, 0.36]} /><meshStandardMaterial color="#ffc93c" side={THREE.DoubleSide} /></mesh>
  </group>
);

const Dugout: React.FC<{z: number; c: string}> = ({z, c}) => (
  <group position={[-22.4, 0, z]}>
    <mesh position={[-0.45, 0.8, 0]}><boxGeometry args={[0.12, 1.6, 5.4]} /><meshStandardMaterial color="#1a2236" /></mesh>
    <mesh position={[0, 1.66, 0]} rotation={[0, 0, -0.18]}><boxGeometry args={[1.3, 0.1, 5.6]} /><meshStandardMaterial color="#9fc4ff" transparent opacity={0.45} metalness={0.7} roughness={0.15} /></mesh>
    {Array.from({length: 6}, (_, i) => <mesh key={i} position={[-0.1, 0.45, -2.2 + i * 0.88]}><boxGeometry args={[0.5, 0.65, 0.6]} /><meshStandardMaterial color={c} /></mesh>)}
  </group>
);

export const Stadium: React.FC<{time: number; sink: number}> = ({time, sink}) => (
  <group>
    <CornerFlag x={-19} z={-26} time={time} /><CornerFlag x={19} z={-26} time={time} /><CornerFlag x={-19} z={26} time={time} /><CornerFlag x={19} z={26} time={time} />
    {sink < 0.99 && (
      <group position={[0, -sink * 34, 0]}>
        <Structure />
        <Crowd time={time} />
        <Boards time={time} />
        <Dugout z={-6} c="#e11d2e" /><Dugout z={6} c="#19a7ff" />
        {time >= 4 && <Screen time={time} z={-49} />}<Screen time={time} z={49} />
        {[-1, 1].flatMap((sx) => [-1, 1].map((sz) => <Beam key={sx + '' + sz} x={sx * 33} z={sz * 41} />))}
      </group>
    )}
  </group>
);
