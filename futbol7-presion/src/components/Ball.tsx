import React, {useMemo} from 'react';
import * as THREE from 'three';
import {radial} from '../lib/textures';

export const BALL_R = 0.34; // larger than life so it can be followed on a phone
export const Ball: React.FC<{x: number; y: number; z: number; roll: number; heading: number}> = ({x, y, z, roll, heading}) => {
  const geo = useMemo(() => {
    const g = new THREE.IcosahedronGeometry(BALL_R, 12);
    const spots = new THREE.IcosahedronGeometry(1, 0).getAttribute('position');
    const centres = Array.from({length: spots.count}, (_, i) => new THREE.Vector3().fromBufferAttribute(spots, i).normalize());
    const p = g.getAttribute('position'), col: number[] = [], v = new THREE.Vector3();
    for (let i = 0; i < p.count; i += 3) {
      v.set(0, 0, 0);
      for (let j = 0; j < 3; j++) v.add(new THREE.Vector3().fromBufferAttribute(p, i + j));
      v.normalize();
      const black = centres.some((c) => c.dot(v) > 0.937);
      for (let j = 0; j < 3; j++) col.push(...(black ? [0.02, 0.02, 0.025] : [0.92, 0.94, 0.96]));
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    return g;
  }, []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.025, z]}><planeGeometry args={[1.3, 1.3]} /><meshBasicMaterial map={radial()} color="#000" transparent opacity={0.6 / (1 + y)} depthWrite={false} /></mesh>
      <group position={[x, BALL_R + y, z]} rotation={[0, heading, 0]}>
        <group rotation={[roll, 0, 0]}>
          <mesh geometry={geo} castShadow><meshStandardMaterial vertexColors roughness={0.28} emissive="#202428" /></mesh>
        </group>
      </group>
    </group>
  );
};
