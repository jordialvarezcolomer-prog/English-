import React, {useLayoutEffect, useMemo} from 'react';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {canvasTex, radial, speckle} from '../lib/textures';
import {rnd} from '../lib/math';

/** Fútbol 7 pitch in metres: 38 (x) by 52 (z). Rival goal at z=-26, own goal at z=+26. */
export const PW = 38, PL = 52;
const AW = PW + 4, AL = PL + 8; // turf area including run-off
const PX = 40; // texture pixels per metre

const turfTex = () => canvasTex('turf', AW * PX, AL * PX, (g) => {
  const W = AW * PX, H = AL * PX;
  g.fillStyle = '#1f6b2c'; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? '#247a33' : '#1c6128'; g.fillRect(0, (i * H) / 16, W, H / 16); }
  speckle(g, W, H, 90000, ['rgba(120,200,90,0.35)', 'rgba(10,50,15,0.45)', 'rgba(70,160,60,0.4)'], 3, 1);
  speckle(g, W, H, 9000, ['rgba(12,12,12,0.55)'], 3, 77); // rubber infill crumbs
  // granular painted lines
  const X = (x: number) => (x + AW / 2) * PX, Z = (z: number) => (z + AL / 2) * PX;
  g.strokeStyle = 'rgba(240,245,240,0.93)'; g.lineWidth = 0.14 * PX;
  g.strokeRect(X(-PW / 2), Z(-PL / 2), PW * PX, PL * PX);
  g.beginPath(); g.moveTo(X(-PW / 2), Z(0)); g.lineTo(X(PW / 2), Z(0)); g.stroke();
  g.beginPath(); g.arc(X(0), Z(0), 6 * PX, 0, Math.PI * 2); g.stroke();
  for (const s of [-1, 1]) {
    const gl = (s * PL) / 2;
    g.strokeRect(X(-12), Z(s < 0 ? gl : gl - 9), 24 * PX, 9 * PX);
    g.strokeRect(X(-5), Z(s < 0 ? gl : gl - 3), 10 * PX, 3 * PX);
    g.fillStyle = '#eef2ee'; g.beginPath(); g.arc(X(0), Z(gl - s * 7), 0.22 * PX, 0, Math.PI * 2); g.fill();
  }
  speckle(g, W, H, 26000, ['rgba(20,80,30,0.55)'], 2.5, 555); // wear breaks up the paint
});
const bumpTex = () => {
  const t = canvasTex('bump', 512, 512, (g) => {
    g.fillStyle = '#808080'; g.fillRect(0, 0, 512, 512);
    speckle(g, 512, 512, 30000, ['#b0b0b0', '#404040', '#989898'], 2, 3);
  }, false);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(9, 12);
  return t;
};

/** small procedural night sky used as reflection environment */
const EnvMap: React.FC = () => {
  const scene = useThree((s) => s.scene);
  useLayoutEffect(() => {
    const t = canvasTex('env', 512, 256, (g) => {
      const gr = g.createLinearGradient(0, 0, 0, 256);
      gr.addColorStop(0, '#050a18'); gr.addColorStop(0.5, '#26365c'); gr.addColorStop(1, '#0c1a10');
      g.fillStyle = gr; g.fillRect(0, 0, 512, 256);
      g.fillStyle = '#fff';
      [40, 170, 300, 430].forEach((x) => g.fillRect(x, 70, 34, 16));
    });
    t.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = t;
    scene.environmentIntensity = 0.45;
  }, [scene]);
  return null;
};

const Goal: React.FC<{z: number; dir: number}> = ({z, dir}) => {
  const net = useMemo(() => {
    const p: number[] = [];
    const W = 3, H = 2.3, D = 1.6;
    for (let x = -W; x <= W + 0.01; x += 0.3) { p.push(x, 0, -D, x, H, -D, x, H, -D, x, H, 0); }
    for (let y = 0; y <= H; y += 0.29) p.push(-W, y, -D, W, y, -D, -W, y, -D, -W, y, 0, W, y, -D, W, y, 0);
    for (let d = 0; d <= D; d += 0.32) p.push(-W, H, -d, W, H, -d, -W, 0, -d, -W, H, -d, W, 0, -d, W, H, -d);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    return g;
  }, []);
  return (
    <group position={[0, 0, z]} scale={[1, 1, dir]}>
      {[-3, 3].map((x) => (
        <mesh key={x} position={[x, 1.15, 0]} castShadow><cylinderGeometry args={[0.09, 0.09, 2.3, 12]} /><meshStandardMaterial color="#f4f4f4" roughness={0.3} /></mesh>
      ))}
      <group position={[0, 2.3, 0]} rotation={[0, 0, Math.PI / 2]}><mesh><cylinderGeometry args={[0.09, 0.09, 6.1, 12]} /><meshStandardMaterial color="#f4f4f4" roughness={0.3} /></mesh></group>
      <lineSegments geometry={net}><lineBasicMaterial color="#cfd8e6" transparent opacity={0.5} /></lineSegments>
    </group>
  );
};

const glassTex = () => canvasTex('glass', 512, 128, (g) => {
  g.clearRect(0, 0, 512, 128);
  g.fillStyle = 'rgba(160,200,255,0.10)'; g.fillRect(0, 0, 512, 128);
  g.strokeStyle = 'rgba(255,255,255,0.18)';
  for (let i = 0; i < 60; i++) { g.lineWidth = rnd(i) * 1.4; g.beginPath(); const x = rnd(i + 5) * 512, y = rnd(i + 9) * 128; g.moveTo(x, y); g.lineTo(x + rnd(i + 2) * 26 - 8, y + rnd(i + 3) * 10); g.stroke(); }
  g.fillStyle = 'rgba(255,255,255,0.09)';
  for (const x of [60, 300]) { g.beginPath(); g.moveTo(x, 128); g.lineTo(x + 70, 0); g.lineTo(x + 100, 0); g.lineTo(x + 30, 128); g.fill(); }
});

/** one straight run of perimeter wall: glass panes, dark posts, top rail and net */
const Wall: React.FC<{len: number; pos: [number, number, number]; rotY: number; net?: boolean}> = ({len, pos, rotY, net = true}) => {
  const n = Math.round(len / 4);
  const netGeo = useMemo(() => {
    const p: number[] = [];
    for (let x = -len / 2; x <= len / 2; x += 0.8) p.push(x, 1.4, 0, x, 3.6, 0);
    for (let y = 1.4; y <= 3.61; y += 0.55) p.push(-len / 2, y, 0, len / 2, y, 0);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    return g;
  }, [len]);
  return (
    <group position={pos} rotation={[0, rotY, 0]}>
      <mesh position={[0, 0.72, 0]}><planeGeometry args={[len, 1.4]} /><meshStandardMaterial map={glassTex()} transparent roughness={0.05} metalness={0.6} side={THREE.DoubleSide} depthWrite={false} /></mesh>
      <mesh position={[0, 1.44, 0]}><boxGeometry args={[len, 0.09, 0.09]} /><meshStandardMaterial color="#2a3142" metalness={0.8} roughness={0.3} /></mesh>
      <mesh position={[0, 0.06, 0]}><boxGeometry args={[len, 0.14, 0.14]} /><meshStandardMaterial color="#151a26" /></mesh>
      {Array.from({length: n + 1}, (_, i) => (
        <mesh key={i} position={[-len / 2 + (i * len) / n, net ? 1.8 : 0.72, 0]}><boxGeometry args={[0.11, net ? 3.6 : 1.44, 0.11]} /><meshStandardMaterial color="#232a3a" metalness={0.8} roughness={0.35} /></mesh>
      ))}
      {net && <lineSegments geometry={netGeo}><lineBasicMaterial color="#8c9bc0" transparent opacity={0.2} /></lineSegments>}
    </group>
  );
};

const beamTex = () => canvasTex('beam', 8, 128, (g) => {
  const gr = g.createLinearGradient(0, 0, 0, 128);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 8, 128);
});

const Tower: React.FC<{x: number; z: number; beams: boolean}> = ({x, z, beams}) => {
  const head = new THREE.Vector3(x, 15, z);
  const dir = new THREE.Vector3(x * 0.3, 0, z * 0.45).sub(head);
  const len = dir.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir.clone().normalize());
  const mid = head.clone().addScaledVector(dir, 0.5);
  return (
    <group>
      <mesh position={[x, 7.5, z]}><cylinderGeometry args={[0.18, 0.34, 15, 10]} /><meshStandardMaterial color="#39415a" metalness={0.7} roughness={0.4} /></mesh>
      <group position={[x, 15.3, z]} rotation={[0, Math.atan2(-x, -z), 0]}>
        <mesh><boxGeometry args={[3, 1.5, 0.35]} /><meshStandardMaterial color="#11141f" /></mesh>
        {Array.from({length: 12}, (_, i) => (
          <mesh key={i} position={[-1.1 + (i % 4) * 0.73, 0.4 - Math.floor(i / 4) * 0.42, 0.2]}><circleGeometry args={[0.18, 12]} /><meshBasicMaterial color={[5, 5.4, 6]} toneMapped={false} /></mesh>
        ))}
        <sprite position={[0, 0, 0.6]} scale={[9, 6, 1]}><spriteMaterial map={radial()} color="#9fc0ff" transparent opacity={0.3} blending={THREE.AdditiveBlending} depthWrite={false} /></sprite>
      </group>
      {beams && (
        <mesh position={mid} quaternion={q}><coneGeometry args={[6, len, 24, 1, true]} /><meshBasicMaterial map={beamTex()} color="#8fb4ff" transparent opacity={0.055} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} /></mesh>
      )}
    </group>
  );
};

const facadeTex = (v: number) => canvasTex('facade' + v, 128, 256, (g) => {
  g.fillStyle = ['#0d1224', '#111a2e', '#151227'][v]; g.fillRect(0, 0, 128, 256);
  for (let y = 8; y < 250; y += 16) for (let x = 8; x < 120; x += 16) {
    const r = rnd(v * 1000 + x * 7 + y);
    if (r > 0.6) { g.fillStyle = r > 0.9 ? '#9fd0ff' : '#ffcf7a'; g.globalAlpha = 0.35 + rnd(x + y) * 0.65; g.fillRect(x, y, 8, 9); g.globalAlpha = 1; }
  }
});

/** city skyline + out of focus lights (bokeh) */
const City: React.FC = () => (
  <group>
    {Array.from({length: 74}, (_, i) => {
      const a = (i / 74) * Math.PI * 2;
      const r = 92 + rnd(i) * 45, h = 9 + rnd(i + 3) * 30, w = 6 + rnd(i + 5) * 7;
      return (
        <mesh key={i} position={[Math.sin(a) * r, h / 2 - 1, Math.cos(a) * r]} rotation={[0, a, 0]}>
          <boxGeometry args={[w, h, 6]} /><meshBasicMaterial map={facadeTex(i % 3)} />
        </mesh>
      );
    })}
    {Array.from({length: 130}, (_, i) => {
      const a = rnd(i + 40) * Math.PI * 2, r = 60 + rnd(i + 41) * 35;
      const s = 0.7 + rnd(i + 42) * 2.2;
      return (
        <sprite key={i} position={[Math.sin(a) * r, 0.5 + rnd(i + 43) * 9, Math.cos(a) * r]} scale={[s, s, 1]}>
          <spriteMaterial map={radial()} color={['#ffb347', '#6fb7ff', '#fff2cc', '#ff6f91'][i % 4]} transparent opacity={0.5} blending={THREE.AdditiveBlending} depthWrite={false} />
        </sprite>
      );
    })}
  </group>
);

/** `open` removes the scenery beyond the rival goal (used for the Fútbol 11 size comparison) */
export const PitchEnvironment: React.FC<{open?: boolean; beams?: boolean}> = ({open = false, beams = true}) => (
  <group>
    <EnvMap />
    <hemisphereLight args={['#9db8ff', '#16321c', 0.75]} />
    <directionalLight position={[18, 34, 14]} intensity={2.1} color="#eef3ff" castShadow
      shadow-mapSize={[2048, 2048]} shadow-camera-left={-30} shadow-camera-right={30} shadow-camera-top={36} shadow-camera-bottom={-36} shadow-camera-far={90} shadow-bias={-0.0004} shadow-radius={4} />
    <directionalLight position={[-20, 18, -20]} intensity={0.8} color="#9ab8ff" />
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.04, 0]}><planeGeometry args={[400, 400]} /><meshStandardMaterial color="#0a0f18" roughness={1} /></mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[AW, AL]} /><meshStandardMaterial map={turfTex()} bumpMap={bumpTex()} bumpScale={1.6} roughness={0.92} /></mesh>
    <Goal z={-PL / 2} dir={1} /><Goal z={PL / 2} dir={-1} />
    <Wall len={PL + 6} pos={[-PW / 2 - 1.3, 0, 0]} rotY={Math.PI / 2} />
    <Wall len={PL + 6} pos={[PW / 2 + 1.3, 0, 0]} rotY={Math.PI / 2} />
    {!open && <Wall len={PW + 2.6} pos={[0, 0, -PL / 2 - 3]} rotY={0} />}
    <Wall len={PW + 2.6} pos={[0, 0, PL / 2 + 3]} rotY={0} net={false} />
    {[-1, 1].flatMap((sx) => (open ? [1] : [-1, 1]).map((sz) => <Tower key={sx + '' + sz} x={sx * 24} z={sz * 25} beams={beams} />))}
    {!open && <City />}
  </group>
);
