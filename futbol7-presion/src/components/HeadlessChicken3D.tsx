import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {canvasTex, radial} from '../lib/textures';
import {rnd} from '../lib/math';

const bib = (num: number) => canvasTex('vest' + num, 512, 256, (g) => {
  g.fillStyle = '#19a7ff'; g.fillRect(0, 0, 512, 256);
  g.fillStyle = '#0b6fc4'; g.fillRect(0, 0, 512, 22); g.fillRect(0, 234, 512, 22);
  // the vest wraps a horizontal body, so the number is painted sideways on each flank
  g.fillStyle = '#fff'; g.font = '900 100px Montserrat'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 7;
  for (const [x, r] of [[128, 1], [384, -1]]) {
    g.save(); g.translate(x, 128); g.rotate((r * Math.PI) / 2); g.scale(2.1, 0.9); g.strokeText(String(num), 0, 4); g.fillText(String(num), 0, 4); g.restore();
  }
});

const featherGeo = (() => { const g = new THREE.SphereGeometry(1, 8, 6); g.scale(0.062, 0.12, 0.022); g.translate(0, 0.055, 0); return g; })();
const featherMat = new THREE.MeshStandardMaterial({color: '#f7f4ec', roughness: 0.85});

/** plumage: overlapping flat feathers over an ellipsoid, all pointing to the tail */
const Plumage: React.FC = () => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const N = 360;
  useLayoutEffect(() => {
    const m = new THREE.Object3D(), tail = new THREE.Vector3(0, 0.25, -1).normalize(), n = new THREE.Vector3(), d = new THREE.Vector3();
    for (let i = 0; i < N; i++) {
      const y = 1 - (2 * (i + 0.5)) / N, r = Math.sqrt(1 - y * y), a = i * 2.39996;
      n.set(Math.cos(a) * r, y, Math.sin(a) * r);
      m.position.set(n.x * 0.42, n.y * 0.4, n.z * 0.54);
      d.copy(tail).addScaledVector(n, -tail.dot(n)).normalize().addScaledVector(n, 0.2).normalize();
      m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d);
      const s = 0.8 + rnd(i) * 0.5; m.scale.set(s, s, s); m.updateMatrix();
      ref.current!.setMatrixAt(i, m.matrix);
    }
    ref.current!.instanceMatrix.needsUpdate = true;
  }, []);
  return <instancedMesh ref={ref} args={[featherGeo, featherMat, N]} castShadow />;
};

/** comic (bloodless) headless chicken in a numbered blue shirt. Faces +z. */
export const HeadlessChicken3D: React.FC<{x: number; z: number; yaw: number; num: number; time: number; scale?: number}> = ({x, z, yaw, num, time, scale = 1.9}) => {
  const t = time * 1 + num * 0.37;
  const flap = Math.sin(t * 32) * 0.8 + 0.3, step = Math.sin(t * 26);
  const tailFeathers = useMemo(() => Array.from({length: 9}, (_, i) => (i - 4) / 4), []);
  return (
    <group position={[x, 0, z]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}><planeGeometry args={[2.2, 2.2]} /><meshBasicMaterial map={radial()} color="#000" transparent opacity={0.55} depthWrite={false} /></mesh>
      <group rotation={[0, yaw, 0]} scale={scale}>
        <group position={[0, 0.96 + Math.abs(step) * 0.1, 0]} rotation={[0.1 + step * 0.06, 0, Math.sin(t * 13) * 0.16]}>
          <mesh scale={[0.4, 0.38, 0.52]} castShadow><sphereGeometry args={[1, 24, 18]} /><meshStandardMaterial color="#efeae0" roughness={0.9} /></mesh>
          <Plumage />
          {/* shirt */}
          <group rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0.02]}>
            <mesh rotation={[0, Math.PI / 2, 0]} castShadow scale={[0.99, 1, 0.95]}><cylinderGeometry args={[0.495, 0.495, 0.4, 32, 1, true]} /><meshStandardMaterial map={bib(num)} roughness={0.75} side={THREE.DoubleSide} /></mesh>
          </group>
          {/* neck stump: a fluffy tuft, nothing gory */}
          <group position={[0, 0.3, 0.38]} rotation={[0.55 + Math.sin(t * 17) * 0.25, 0, Math.sin(t * 11) * 0.25]}>
            <mesh position={[0, 0.14, 0]}><cylinderGeometry args={[0.1, 0.16, 0.34, 14]} /><meshStandardMaterial color="#f7f4ec" roughness={0.9} /></mesh>
            {Array.from({length: 8}, (_, i) => <mesh key={i} position={[Math.sin(i * 0.8) * 0.085, 0.31, Math.cos(i * 0.8) * 0.085]}><sphereGeometry args={[0.062, 8, 8]} /><meshStandardMaterial color="#ffffff" roughness={1} /></mesh>)}
            <mesh position={[0, 0.33, 0]} scale={[1, 0.45, 1]}><sphereGeometry args={[0.085, 12, 10]} /><meshStandardMaterial color="#ff8fa3" roughness={0.7} /></mesh>
          </group>
          {[-1, 1].map((s) => (
            <group key={s} position={[s * 0.45, 0.14, 0]} rotation={[0, 0, s * flap]}>
              {Array.from({length: 6}, (_, i) => (
                <group key={i} position={[s * 0.18, 0, 0.14 - i * 0.075]} rotation={[0, s * (0.1 + i * 0.14), 0]}>
                  <mesh scale={[0.3 - i * 0.018, 0.028, 0.065]} castShadow><sphereGeometry args={[1, 14, 8]} /><meshStandardMaterial color="#f4f0e6" roughness={0.9} /></mesh>
                </group>
              ))}
            </group>
          ))}
          {tailFeathers.map((f, i) => (
            <group key={i} position={[f * 0.12, 0.14, -0.46]} rotation={[-0.95, 0, -f * 0.8]}>
              <mesh position={[0, 0.2, 0]} scale={[0.055, 0.24, 0.018]}><sphereGeometry args={[1, 10, 8]} /><meshStandardMaterial color="#e9e3d6" /></mesh>
            </group>
          ))}
        </group>
        {[-1, 1].map((s) => (
          <group key={s} position={[s * 0.19, 0.68, 0]} rotation={[s * step * 0.85, 0, 0]}>
            <mesh position={[0, -0.33, 0]} castShadow><cylinderGeometry args={[0.055, 0.042, 0.66, 8]} /><meshStandardMaterial color="#ffa31a" /></mesh>
            {[-0.55, 0, 0.55].map((a) => <group key={a} position={[0, -0.65, 0]} rotation={[0, a, 0]}><mesh position={[0, 0, 0.11]}><boxGeometry args={[0.04, 0.035, 0.22]} /><meshStandardMaterial color="#ffa31a" /></mesh></group>)}
          </group>
        ))}
      </group>
    </group>
  );
};

/** transformation burst: white smoke + feathers. `age` = seconds since the poof */
export const Poof: React.FC<{x: number; z: number; age: number; seed: number}> = ({x, z, age, seed}) => {
  if (age < 0 || age > 2.4) return null;
  const k = 1 - Math.pow(1 - Math.min(1, age / 0.5), 3);
  return (
    <group position={[x, 1.3, z]}>
      {age < 1.1 && Array.from({length: 22}, (_, i) => {
        const a = rnd(seed + i) * Math.PI * 2, b = rnd(seed + i + 50) * 2 - 0.6, d = 0.4 + rnd(seed + i + 80) * 1.9;
        const s = (1 + rnd(seed + i + 9) * 1.6) * (0.5 + k);
        return <sprite key={i} position={[Math.cos(a) * d * k, b * k + age * 0.8, Math.sin(a) * d * k]} scale={[s, s, 1]}><spriteMaterial map={radial()} color="#f4f7ff" transparent opacity={Math.max(0, 0.9 * (1 - age / 1.1))} depthWrite={false} /></sprite>;
      })}
      {Array.from({length: 34}, (_, i) => {
        const a = rnd(seed + i * 2) * Math.PI * 2, v = 1.5 + rnd(seed + i * 3) * 3, up = 2 + rnd(seed + i * 5) * 4;
        const py = Math.max(-1.25, up * age - 3 * age * age);
        const drag = (1 - Math.exp(-2.2 * age)) / 2.2;
        return <mesh key={'f' + i} position={[Math.cos(a) * v * drag * 1.4 + Math.sin(age * 6 + i) * 0.15, py, Math.sin(a) * v * drag * 1.4]} rotation={[age * 5 + i, i, age * 3]} scale={[0.09, 0.012, 0.24 * Math.max(0.05, 1 - Math.max(0, age - 1.8) * 1.6)]}><sphereGeometry args={[1, 8, 6]} /><meshStandardMaterial color="#ffffff" emissive="#444444" /></mesh>;
      })}
    </group>
  );
};
