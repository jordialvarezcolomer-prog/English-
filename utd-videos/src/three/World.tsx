import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {useThree} from '@react-three/fiber';
import {Episode, Prop, Scene} from '../types';
import {Character, actorPos} from './Character';
import {clamp, easeOut, lerp, rng} from '../util';

const PITCH_W = 44, PITCH_L = 66;

/* ------------------------------------------------------------ pitch */
const Pitch: React.FC = () => {
  const stripes = useMemo(() => Array.from({length: 14}, (_, i) => i), []);
  const sl = PITCH_L / 14;
  const line = (w: number, l: number, x: number, z: number, key: string) => (
    <mesh key={key} rotation={[-Math.PI / 2, 0, 0]} position={[x, 0.015, z]}>
      <planeGeometry args={[w, l]} />
      <meshBasicMaterial color="#f4f4f4" />
    </mesh>
  );
  return (
    <group>
      {stripes.map((i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -PITCH_L / 2 + sl * (i + 0.5)]}>
          <planeGeometry args={[PITCH_W + 40, sl]} />
          <meshLambertMaterial color={i % 2 ? '#2f9a3a' : '#38ad43'} />
        </mesh>
      ))}
      {line(PITCH_W, 0.2, 0, -PITCH_L / 2, 'l1')}
      {line(PITCH_W, 0.2, 0, PITCH_L / 2, 'l2')}
      {line(0.2, PITCH_L, -PITCH_W / 2, 0, 'l3')}
      {line(0.2, PITCH_L, PITCH_W / 2, 0, 'l4')}
      {line(PITCH_W, 0.2, 0, 0, 'l5')}
      {line(22, 0.2, 0, -PITCH_L / 2 + 14, 'b1')}
      {line(0.2, 14, -11, -PITCH_L / 2 + 7, 'b2')}
      {line(0.2, 14, 11, -PITCH_L / 2 + 7, 'b3')}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.016, 0]}>
        <ringGeometry args={[5.4, 5.6, 40]} />
        <meshBasicMaterial color="#f4f4f4" />
      </mesh>
    </group>
  );
};

/* ------------------------------------------------------------ stadium */
const Crowd: React.FC<{t: number; jump: boolean}> = ({t, jump}) => {
  const ref = useRef<THREE.InstancedMesh>(null!);
  const data = useMemo(() => {
    const r = rng(7);
    const out: {x: number; y: number; z: number; c: THREE.Color; ph: number}[] = [];
    const palette = ['#c8102e', '#d4182f', '#a50d25', '#e22b3d', '#c8102e', '#c8102e', '#f5f5f5', '#161616', '#f0c419'];
    const add = (x: number, y: number, z: number) => {
      out.push({x: x + (r() - 0.5) * 0.3, y, z: z + (r() - 0.5) * 0.3, c: new THREE.Color(palette[Math.floor(r() * palette.length)]), ph: r() * 6.28});
    };
    const hw = PITCH_W / 2, hl = PITCH_L / 2;
    // far end (-z) and near end (+z)
    for (let row = 0; row < 14; row++) for (let i = 0; i < 64; i++) {
      const x = -hw - 6 + (i / 63) * (PITCH_W + 12);
      add(x, 1.2 + row * 0.95, -hl - 5 - row * 1.0);
      add(x, 1.2 + row * 0.95, hl + 5 + row * 1.0);
    }
    // sides
    for (let row = 0; row < 14; row++) for (let i = 0; i < 84; i++) {
      const z = -hl + (i / 83) * PITCH_L;
      add(-hw - 5 - row * 1.0, 1.2 + row * 0.95, z);
      add(hw + 5 + row * 1.0, 1.2 + row * 0.95, z);
    }
    return out;
  }, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    data.forEach((d, i) => {
      const bounce = jump ? Math.max(0, Math.sin(t * 9 + d.ph)) * 0.7 : Math.sin(t * 1.6 + d.ph) * 0.04;
      dummy.position.set(d.x, d.y + bounce, d.z);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
      ref.current.setColorAt(i, d.c);
    });
    ref.current.instanceMatrix.needsUpdate = true;
    if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, data.length]}>
      <sphereGeometry args={[0.36, 7, 5]} />
      <meshLambertMaterial />
    </instancedMesh>
  );
};

const Stands: React.FC = () => {
  const hw = PITCH_W / 2, hl = PITCH_L / 2;
  const rows = Array.from({length: 14}, (_, r) => r);
  const step = (key: string, pos: [number, number, number], size: [number, number, number]) => (
    <mesh key={key} position={pos}>
      <boxGeometry args={size} />
      <meshLambertMaterial color="#4f0a14" />
    </mesh>
  );
  return (
    <group>
      {rows.map((r) => {
        const h = 0.95 * (r + 1) + 0.2;
        return (
          <group key={r}>
            {step('f' + r, [0, h / 2, -hl - 5 - r - 0.2], [PITCH_W + 14, h, 1.0])}
            {step('n' + r, [0, h / 2, hl + 5 + r + 0.2], [PITCH_W + 14, h, 1.0])}
            {step('l' + r, [-hw - 5 - r - 0.2, h / 2, 0], [1.0, h, PITCH_L + 12])}
            {step('r' + r, [hw + 5 + r + 0.2, h / 2, 0], [1.0, h, PITCH_L + 12])}
          </group>
        );
      })}
      {/* ad boards */}
      {[-1, 1].map((s) => (
        <mesh key={'adS' + s} position={[s * (hw + 1.5), 0.55, 0]}>
          <boxGeometry args={[0.3, 1.1, PITCH_L + 4]} />
          <meshLambertMaterial color={s < 0 ? '#111' : '#b3121f'} />
        </mesh>
      ))}
      {[-1, 1].map((s) => (
        <mesh key={'adE' + s} position={[0, 0.55, s * (hl + 2)]}>
          <boxGeometry args={[PITCH_W + 4, 1.1, 0.3]} />
          <meshLambertMaterial color={s < 0 ? '#b3121f' : '#111'} />
        </mesh>
      ))}
      {/* roof */}
      <mesh position={[0, 24, 0]}>
        <boxGeometry args={[220, 0.5, 240]} />
        <meshBasicMaterial color="#0a0a14" />
      </mesh>
    </group>
  );
};

/* ------------------------------------------------------------ props */
const textTexture = (text: string, bg: string, fg: string, w = 512, h = 256) => {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  const lines = text.split('\n');
  const fs = Math.min(70, (h / lines.length) * 0.7);
  g.font = `${fs}px Anton, Impact, sans-serif`;
  lines.forEach((l, i) => g.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * fs * 1.15));
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
};

const PropView: React.FC<{p: Prop; prog: number}> = ({p, prog}) => {
  const pop = p.appear !== undefined ? easeOut(clamp((prog - p.appear) / 0.08)) : 1;
  if (pop <= 0) return null;
  const rot = p.rot ?? 0;
  const tex = useMemo(() => (p.type === 'sign' ? textTexture(p.text ?? '', p.color ?? '#fafafa', p.textColor ?? '#222') : null), [p.type, p.text, p.color, p.textColor]);
  if (p.type === 'goal') {
    return (
      <group position={[p.at[0], 0, p.at[1]]} rotation={[0, rot, 0]}>
        {[-3.66, 3.66].map((x) => (
          <mesh key={x} position={[x, 1.2, 0]}><cylinderGeometry args={[0.1, 0.1, 2.4, 8]} /><meshBasicMaterial color="#fff" /></mesh>
        ))}
        <mesh position={[0, 2.4, 0]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.1, 0.1, 7.4, 8]} /><meshBasicMaterial color="#fff" /></mesh>
        <mesh position={[0, 1.2, -1.6]}><planeGeometry args={[7.4, 2.4]} /><meshBasicMaterial color="#fff" transparent opacity={0.18} side={THREE.DoubleSide} /></mesh>
      </group>
    );
  }
  if (p.type === 'sign') {
    const [w, h] = p.size ?? [4, 2];
    return (
      <group position={[p.at[0], 0, p.at[1]]} rotation={[0, rot, 0]} scale={pop}>
        <mesh position={[0, (p.y ?? 1.8) + 0.0, 0]}>
          <boxGeometry args={[w, h, 0.12]} />
          <meshBasicMaterial map={tex!} />
        </mesh>
        {[-w / 2 + 0.2, w / 2 - 0.2].map((x) => (
          <mesh key={x} position={[x, ((p.y ?? 1.8) - h / 2) / 2, -0.1]}><boxGeometry args={[0.1, (p.y ?? 1.8) - h / 2, 0.1]} /><meshBasicMaterial color="#444" /></mesh>
        ))}
      </group>
    );
  }
  if (p.type === 'bucket') {
    return (
      <group position={[p.at[0], 0, p.at[1]]} scale={pop * (p.size?.[0] ?? 1)}>
        <mesh position={[0, 0.3, 0]}><cylinderGeometry args={[0.36, 0.28, 0.6, 14, 1, true]} /><meshLambertMaterial color="#9aa3ad" side={THREE.DoubleSide} /></mesh>
        <mesh position={[0, 0.4, 0]} rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[0.3, 14]} /><meshBasicMaterial color="#3d7fbf" /></mesh>
      </group>
    );
  }
  if (p.type === 'puddle') {
    const [w] = p.size ?? [3, 3];
    return (
      <mesh position={[p.at[0], 0.03, p.at[1]]} rotation={[-Math.PI / 2, 0, 0]} scale={[pop, pop, 1]}>
        <circleGeometry args={[w, 24]} />
        <meshBasicMaterial color="#5aa7e6" transparent opacity={0.75} />
      </mesh>
    );
  }
  return (
    <mesh position={[p.at[0], 0.3, p.at[1]]} scale={pop}>
      <coneGeometry args={[0.25, 0.6, 8]} /><meshLambertMaterial color="#ff7a1a" />
    </mesh>
  );
};

const Rain: React.FC<{t: number}> = ({t}) => {
  const ref = useRef<THREE.InstancedMesh>(null!);
  const drops = useMemo(() => {
    const r = rng(99);
    return Array.from({length: 600}, () => ({x: (r() - 0.5) * 50, z: (r() - 0.5) * 60, y0: r() * 18, v: 14 + r() * 8}));
  }, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    drops.forEach((d, i) => {
      dummy.position.set(d.x, 18 - ((d.y0 + t * d.v) % 18), d.z);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    });
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, drops.length]}>
      <boxGeometry args={[0.02, 0.7, 0.02]} />
      <meshBasicMaterial color="#9fd0ff" transparent opacity={0.55} />
    </instancedMesh>
  );
};

const Ball: React.FC<{scene: Scene; p: number}> = ({scene, p}) => {
  const b = scene.ball;
  const tex = useMemo(() => {
    const c = document.createElement('canvas'); c.width = 128; c.height = 64;
    const g = c.getContext('2d')!;
    g.fillStyle = '#fff'; g.fillRect(0, 0, 128, 64); g.fillStyle = '#111';
    [[10, 20], [40, 44], [70, 18], [100, 40], [120, 14], [25, 58]].forEach(([x, y]) => { g.beginPath(); g.arc(x, y, 9, 0, 6.3); g.fill(); });
    return new THREE.CanvasTexture(c);
  }, []);
  if (!b) return null;
  const s = b.start ?? 0, e = b.end ?? 0.9;
  const k = easeOut(clamp((p - s) / Math.max(0.001, e - s)));
  const pos: [number, number, number] = [lerp(b.from[0], b.to[0], k), lerp(b.from[1], b.to[1], k) + Math.sin(k * Math.PI) * (b.arc ?? 0), lerp(b.from[2], b.to[2], k)];
  return (
    <mesh position={pos} rotation={[k * 12, k * 7, 0]}>
      <sphereGeometry args={[0.3, 14, 10]} />
      <meshLambertMaterial map={tex} />
    </mesh>
  );
};

/* ------------------------------------------------------------ world */
export const World: React.FC<{data: Episode; scene: Scene; sceneIdx: number; p: number; t: number; absT: number; aspect: number; cam: THREE.PerspectiveCamera}> = ({data, scene, sceneIdx, p, t, absT, cam}) => {
  const {camera} = useThree();
  camera.position.copy(cam.position);
  camera.quaternion.copy(cam.quaternion);
  (camera as THREE.PerspectiveCamera).fov = cam.fov;
  (camera as THREE.PerspectiveCamera).aspect = cam.aspect;
  (camera as THREE.PerspectiveCamera).updateProjectionMatrix();
  camera.updateMatrixWorld();
  return (
    <>
      <color attach="background" args={['#0a0a14']} />
      <ambientLight intensity={1.15} />
      <hemisphereLight args={['#ffffff', '#3a6a3a', 0.55]} />
      <directionalLight position={[10, 25, 12]} intensity={1.6} />
      <Pitch />
      <Stands />
      <Crowd t={absT} jump={scene.crowd === 'jump'} />
      {(scene.props ?? [{type: 'goal', at: [0, -PITCH_L / 2], rot: 0} as Prop]).map((pr, i) => (
        <PropView key={`${sceneIdx}-p${i}`} p={pr} prog={p} />
      ))}
      {(scene.cast ?? []).map((a) => (
        <Character key={`${sceneIdx}-${a.id}`} a={a} p={p} t={t} home={data.home} away={data.away} />
      ))}
      <Ball scene={scene} p={p} />
      {scene.rain && <Rain t={absT} />}
    </>
  );
};
export {actorPos};
