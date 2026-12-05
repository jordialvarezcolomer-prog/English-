import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {rng} from '../util';

export const PW = 44, PL = 66; // pitch width (x) and length (z), metres
const HW = PW / 2, HL = PL / 2;

/* ------------------------------------------------------------ textures */
const grassTexture = () => {
  const ppm = 18, W = (PW + 8) * ppm, H = (PL + 8) * ppm;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const stripes = 14, sh = H / stripes;
  for (let i = 0; i < stripes; i++) { g.fillStyle = i % 2 ? '#2e9a3b' : '#3bb04a'; g.fillRect(0, i * sh, W, sh + 1); }
  const r = rng(5);
  for (let i = 0; i < 9000; i++) { g.fillStyle = r() > 0.5 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.05)'; g.fillRect(r() * W, r() * H, 3 + r() * 5, 2); }
  const X = (x: number) => (x + PW / 2 + 4) * ppm, Z = (z: number) => (z + PL / 2 + 4) * ppm;
  g.strokeStyle = 'rgba(255,255,255,.92)'; g.lineWidth = 0.16 * ppm; g.fillStyle = '#fff';
  g.strokeRect(X(-HW), Z(-HL), PW * ppm, PL * ppm);
  g.beginPath(); g.moveTo(X(-HW), Z(0)); g.lineTo(X(HW), Z(0)); g.stroke();
  g.beginPath(); g.arc(X(0), Z(0), 5.5 * ppm, 0, 7); g.stroke();
  g.beginPath(); g.arc(X(0), Z(0), 0.35 * ppm, 0, 7); g.fill();
  for (const s of [-1, 1]) {
    const gz = s * HL;
    g.strokeRect(X(-11), s < 0 ? Z(gz) : Z(gz - 16), 22 * ppm, 16 * ppm);
    g.strokeRect(X(-5), s < 0 ? Z(gz) : Z(gz - 5.5), 10 * ppm, 5.5 * ppm);
    g.beginPath(); g.arc(X(0), Z(gz - s * 11), 0.3 * ppm, 0, 7); g.fill();
    g.beginPath(); g.arc(X(0), Z(gz - s * 11), 9 * ppm, s < 0 ? 0.65 : Math.PI + 0.65, s < 0 ? Math.PI - 0.65 : 2 * Math.PI - 0.65); g.stroke();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};
const adTexture = (words: string[], bg: string) => {
  const c = document.createElement('canvas'); c.width = 2048; c.height = 64;
  const g = c.getContext('2d')!;
  g.fillStyle = bg; g.fillRect(0, 0, 2048, 64);
  g.font = '46px Anton, Impact, sans-serif'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
  let x = 20; let i = 0;
  while (x < 2048) { const w = words[i++ % words.length]; g.fillText(w, x, 34); x += g.measureText(w).width + 90; g.fillStyle = i % 2 ? '#ffd21f' : '#fff'; }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
};

/* ------------------------------------------------------------ pitch + surroundings */
const Goal: React.FC<{z: number; dir: number}> = ({z, dir}) => (
  <group position={[0, 0, z]}>
    {[-3.66, 3.66].map((x) => <mesh key={x} position={[x, 1.22, 0]}><cylinderGeometry args={[0.09, 0.09, 2.44, 8]} /><meshStandardMaterial color="#fff" /></mesh>)}
    <mesh position={[0, 2.44, 0]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.09, 0.09, 7.4, 8]} /><meshStandardMaterial color="#fff" /></mesh>
    <mesh position={[0, 1.2, dir * 2]}><planeGeometry args={[7.4, 2.44]} /><meshBasicMaterial color="#fff" transparent opacity={0.16} side={THREE.DoubleSide} /></mesh>
    {[-3.66, 3.66].map((x) => <mesh key={'n' + x} position={[x, 1.2, dir * 1]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[2, 2.44]} /><meshBasicMaterial color="#fff" transparent opacity={0.12} side={THREE.DoubleSide} /></mesh>)}
  </group>
);

const Floodlight: React.FC<{x: number; z: number}> = ({x, z}) => (
  <group position={[x, 0, z]}>
    <mesh position={[0, 15, 0]}><cylinderGeometry args={[0.35, 0.6, 30, 8]} /><meshStandardMaterial color="#2a2d36" /></mesh>
    <mesh position={[0, 31, 0]} rotation={[0.5 * Math.sign(-z), 0, 0]}><boxGeometry args={[7, 4.5, 0.6]} /><meshBasicMaterial color="#fffbe6" /></mesh>
    <mesh position={[0, 31, 0]} rotation={[0.5 * Math.sign(-z), 0, 0]} scale={[1.6, 1.6, 1]}><planeGeometry args={[7, 4.5]} /><meshBasicMaterial color="#fff3c0" transparent opacity={0.18} depthWrite={false} /></mesh>
  </group>
);

export const Arena: React.FC<{t: number; jump: boolean}> = ({t, jump}) => {
  const grass = useMemo(grassTexture, []);
  const ads = useMemo(() => [adTexture(['UNITED', 'TACTICS', 'FOR', 'IDIOTS', '3-4-3'], '#a50f1a'), adTexture(['FOLLOW', 'THE', 'SHAPE', 'ARROWS', 'TRIANGLES'], '#10131c')], []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[PW + 8, PL + 8]} />
        <meshStandardMaterial map={grass} roughness={1} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.05, 0]}><planeGeometry args={[400, 400]} /><meshBasicMaterial color="#0b0c13" /></mesh>
      <Goal z={-HL} dir={-1} /><Goal z={HL} dir={1} />
      {/* ad boards (LED) */}
      {[-1, 1].map((s) => (
        <mesh key={'as' + s} position={[s * (HW + 3.2), 0.55, 0]} rotation={[0, s * -Math.PI / 2, 0]}>
          <planeGeometry args={[PL + 8, 1.1]} /><meshBasicMaterial map={ads[s < 0 ? 0 : 1]} />
        </mesh>
      ))}
      {[-1, 1].map((s) => (
        <mesh key={'ae' + s} position={[0, 0.55, s * (HL + 3.2)]} rotation={[0, s < 0 ? 0 : Math.PI, 0]}>
          <planeGeometry args={[PW + 8, 1.1]} /><meshBasicMaterial map={ads[s < 0 ? 1 : 0]} />
        </mesh>
      ))}
      {/* corner flags */}
      {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => (
        <group key={`${a}${b}`} position={[a * HW, 0, b * HL]}>
          <mesh position={[0, 0.75, 0]}><cylinderGeometry args={[0.03, 0.03, 1.5, 6]} /><meshBasicMaterial color="#fff" /></mesh>
          <mesh position={[0.25, 1.35, 0]} rotation={[0, 0, -Math.PI / 2]}><coneGeometry args={[0.15, 0.5, 3]} /><meshBasicMaterial color="#ffd21f" /></mesh>
        </group>
      ))}
      {/* dugouts */}
      {[0].map(() => (
        <group key="dug" position={[-HW - 6.5, 0, 6]}>
          <mesh position={[0, 0.5, 0]}><boxGeometry args={[1.2, 1, 12]} /><meshStandardMaterial color="#222733" /></mesh>
          <mesh position={[-0.2, 1.8, 0]}><boxGeometry args={[0.1, 1.6, 12.4]} /><meshStandardMaterial color="#9fd0ff" transparent opacity={0.35} /></mesh>
        </group>
      ))}
      <Floodlight x={-HW - 16} z={-HL - 16} /><Floodlight x={HW + 16} z={-HL - 16} />
      <Stands t={t} jump={jump} />
    </group>
  );
};

/* ------------------------------------------------------------ stands + crowd */
const ROWS = 15;
const Stands: React.FC<{t: number; jump: boolean}> = ({t, jump}) => {
  const ref = useRef<THREE.InstancedMesh>(null!);
  const data = useMemo(() => {
    const r = rng(11);
    const out: {x: number; y: number; z: number; c: THREE.Color; ph: number; s: number}[] = [];
    const pal = ['#c8102e', '#d4182f', '#a50d25', '#e22b3d', '#c8102e', '#c8102e', '#c8102e', '#f5f5f5', '#161616', '#f0c419'];
    const add = (x: number, y: number, z: number) => out.push({x: x + (r() - 0.5) * 0.25, y, z: z + (r() - 0.5) * 0.25, c: new THREE.Color(pal[Math.floor(r() * pal.length)]), ph: r() * 6.28, s: 0.85 + r() * 0.3});
    const base = 5.5;
    for (let row = 0; row < ROWS; row++) {
      const y = 1.5 + row * 0.95, off = base + row * 1.0;
      for (let i = 0; i < 60; i++) { if (i % 15 === 7) continue; const x = -HW - 8 + (i / 59) * (PW + 16); add(x, y, -HL - off); }
      for (let i = 0; i < 80; i++) { if (i % 16 === 8) continue; const z = -HL + (i / 79) * PL; add(-HW - off, y, z); add(HW + off, y, z); }
    }
    return out;
  }, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    data.forEach((d, i) => {
      const bounce = jump ? Math.max(0, Math.sin(t * 9 + d.ph)) * 0.75 : Math.sin(t * 1.6 + d.ph) * 0.04;
      dummy.position.set(d.x, d.y + bounce, d.z); dummy.scale.setScalar(d.s); dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix); ref.current.setColorAt(i, d.c);
    });
    ref.current.instanceMatrix.needsUpdate = true;
    if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
  });
  const steps = Array.from({length: ROWS}, (_, r) => r);
  const base = 5.5;
  return (
    <group>
      {steps.map((r) => {
        const h = 0.95 * (r + 1) + 0.2, off = base + r * 1.0;
        const col = r % 2 ? '#3d0912' : '#4a0b16';
        return (
          <group key={r}>
            <mesh position={[0, h / 2, -HL - off - 0.1]}><boxGeometry args={[PW + 22, h, 1.0]} /><meshStandardMaterial color={col} /></mesh>
            <mesh position={[-HW - off - 0.1, h / 2, 0]}><boxGeometry args={[1.0, h, PL + 12]} /><meshStandardMaterial color={col} /></mesh>
            <mesh position={[HW + off + 0.1, h / 2, 0]}><boxGeometry args={[1.0, h, PL + 12]} /><meshStandardMaterial color={col} /></mesh>
          </group>
        );
      })}
      {/* light ribbon on the rim */}
      <mesh position={[0, 0.95 * ROWS + 0.4, -HL - base - ROWS - 0.2]}><boxGeometry args={[PW + 22, 0.5, 0.3]} /><meshBasicMaterial color="#ff4a4a" /></mesh>
      <instancedMesh ref={ref} args={[undefined, undefined, data.length]}>
        <sphereGeometry args={[0.34, 8, 6]} />
        <meshStandardMaterial roughness={0.9} />
      </instancedMesh>
    </group>
  );
};
