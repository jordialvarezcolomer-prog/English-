import React, {useLayoutEffect, useMemo} from 'react';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {canvasTex, speckle} from '../lib/textures';
import {Stadium} from './Stadium';

/** Fútbol 7 pitch in metres: 38 (x) by 52 (z). Rival goal at z=-26, own goal at z=+26. */
export const PW = 38, PL = 52;
const AW = PW + 8, AL = PL + 10; // turf area including run-off
const PX = 48; // texture pixels per metre

const turfTex = () => canvasTex('turf', AW * PX, AL * PX, (g) => {
  const W = AW * PX, H = AL * PX;
  g.fillStyle = '#1f6b2c'; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? '#247a33' : '#1c6128'; g.fillRect(0, (i * H) / 16, W, H / 16); }
  speckle(g, W, H, 170000, ['rgba(120,200,90,0.16)', 'rgba(10,50,15,0.2)', 'rgba(70,160,60,0.2)'], 2.5, 1);
  speckle(g, W, H, 7000, ['rgba(12,12,12,0.3)'], 2.5, 77); // rubber infill crumbs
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
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(14, 19);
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

/** `sink` 0..1 lowers the whole bowl out of sight (used for the 11-a-side size comparison) */
export const PitchEnvironment: React.FC<{time: number; sink?: number}> = ({time, sink = 0}) => (
  <group>
    <EnvMap />
    <hemisphereLight args={['#c4d6ff', '#1c3a22', 0.95]} />
    <directionalLight position={[18, 34, 14]} intensity={2.3} color="#f4f7ff" castShadow
      shadow-mapSize={[3072, 3072]} shadow-camera-left={-30} shadow-camera-right={30} shadow-camera-top={36} shadow-camera-bottom={-36} shadow-camera-far={90} shadow-bias={-0.0004} shadow-radius={4} />
    <directionalLight position={[-20, 18, -20]} intensity={1.0} color="#a8c4ff" />
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.04, 0]}><planeGeometry args={[500, 500]} /><meshStandardMaterial color="#0a0f18" roughness={1} /></mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[AW, AL]} /><meshStandardMaterial map={turfTex()} bumpMap={bumpTex()} bumpScale={0.9} roughness={0.9} /></mesh>
    <Goal z={-PL / 2} dir={1} /><Goal z={PL / 2} dir={-1} />
    <Stadium time={time} sink={sink} />
  </group>
);
