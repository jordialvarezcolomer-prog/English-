import React, {useMemo} from 'react';
import * as THREE from 'three';
import {clamp} from '../util';

export type Look = {
  shirt: string; shorts: string; socks: string; boots?: string; skin: string; hair: string; hairStyle: 'short' | 'bald' | 'long' | 'quiff' | 'curly' | 'bun';
  num?: number; numColor?: string; gk?: boolean;
};
export type Pose = 'idle' | 'run' | 'sprint' | 'celebrate' | 'shrug' | 'panic' | 'point' | 'dance' | 'fall' | 'press' | 'think';

const numTex: Record<string, THREE.CanvasTexture> = {};
const numberTexture = (n: number, color: string) => {
  const k = n + color;
  if (!numTex[k]) {
    const c = document.createElement('canvas'); c.width = 128; c.height = 128;
    const g = c.getContext('2d')!;
    g.fillStyle = color; g.font = '110px Anton, Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(String(n), 64, 70);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; numTex[k] = t;
  }
  return numTex[k];
};

const Part: React.FC<{pos?: [number, number, number]; rot?: [number, number, number]; sc?: [number, number, number]; c: string; r?: number; geo: React.ReactNode; out?: number}> = ({pos, rot, sc, c, r = 0.8, geo, out = 1.09}) => (
  <group position={pos} rotation={rot} scale={sc}>
    <mesh>{geo}<meshStandardMaterial color={c} roughness={r} metalness={0.02} /></mesh>
    <mesh scale={out}>{geo}<meshBasicMaterial color="#07070b" side={THREE.BackSide} /></mesh>
  </group>
);
const M: React.FC<{c: string; r?: number}> = ({c, r = 0.8}) => <meshStandardMaterial color={c} roughness={r} metalness={0.02} />;

const Limb: React.FC<{len: number; rad: number; top: string; bottom?: string; split?: number; y?: number}> = ({len, rad, top, bottom, split = 0.5, y = 0}) => (
  <group position={[0, y, 0]}>
    <Part pos={[0, -len * split * 0.5, 0]} c={top} out={1.14} geo={<capsuleGeometry args={[rad, Math.max(0.01, len * split - rad * 2), 4, 10]} />} />
    {bottom && (
      <Part pos={[0, -len * split - (len * (1 - split)) * 0.5 + rad * 0.5, 0]} c={bottom} out={1.14} geo={<capsuleGeometry args={[rad * 0.92, Math.max(0.01, len * (1 - split) - rad * 1.4), 4, 10]} />} />
    )}
  </group>
);

export const Athlete: React.FC<{look: Look; pose: Pose; t: number; phase?: number; scale?: number; mouth?: 'smile' | 'open' | 'flat'; fallP?: number}> = ({look, pose, t, phase = 0, scale = 1, mouth, fallP = 0}) => {
  const tt = t + phase;
  let legL = 0, legR = 0, armL = 0, armR = 0, armLz = 0.1, armRz = -0.1, jump = 0, bob = Math.sin(tt * 2.4) * 0.015, lean = 0, yawJ = 0, headTilt = 0, kneeL = 0, kneeR = 0;
  let m: 'smile' | 'open' | 'flat' = mouth ?? 'smile';
  switch (pose) {
    case 'run': case 'sprint': case 'press': {
      const f = pose === 'sprint' ? 17 : pose === 'press' ? 14 : 12;
      const s = Math.sin(tt * f);
      legL = s * 1.0; legR = -s * 1.0; kneeL = Math.max(0, -s) * 0.9; kneeR = Math.max(0, s) * 0.9;
      armL = -s * 0.9; armR = s * 0.9; armLz = 0.15; armRz = -0.15;
      bob = Math.abs(Math.cos(tt * f)) * 0.1; lean = pose === 'sprint' ? 0.3 : 0.18;
      break;
    }
    case 'celebrate':
      armLz = 2.7; armRz = -2.7; jump = Math.abs(Math.sin(tt * 7)) * 0.5; legL = Math.sin(tt * 14) * 0.3; legR = -legL; m = 'open';
      break;
    case 'shrug':
      armLz = 1.0 + Math.sin(tt * 3) * 0.1; armRz = -armLz; armL = -0.6; armR = -0.6; headTilt = 0.2 * Math.sin(tt * 2); m = 'flat';
      break;
    case 'point':
      armR = -1.5; armRz = -0.2; armL = 0.1; m = 'open';
      break;
    case 'dance':
      armLz = 1.4 + Math.sin(tt * 8) * 0.8; armRz = -1.4 - Math.cos(tt * 8) * 0.8; jump = Math.abs(Math.sin(tt * 5)) * 0.2; yawJ = Math.sin(tt * 4) * 0.4; m = 'open';
      break;
    case 'panic':
      armLz = 2.4 + Math.sin(tt * 22) * 0.4; armRz = -2.4 - Math.sin(tt * 22) * 0.4;
      legL = Math.sin(tt * 20) * 0.8; legR = -legL; yawJ = Math.sin(tt * 15) * 0.25; jump = Math.abs(Math.sin(tt * 10)) * 0.12; m = 'open';
      break;
    case 'think':
      armR = -1.9; armRz = -0.5; armL = 0.05; headTilt = 0.15; m = 'flat';
      break;
    case 'fall':
      lean = -clamp(fallP) * 1.5; m = 'open';
      break;
  }
  const num = look.num !== undefined ? numberTexture(look.num, look.numColor ?? '#ffffff') : null;
  const gloves = look.gk ? '#ffffff' : look.skin;
  const hs = look.hairStyle;

  return (
    <group scale={scale} position={[0, jump, 0]} rotation={[0, yawJ, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03 - jump, 0]}>
        <circleGeometry args={[0.7, 20]} />
        <meshBasicMaterial color="#000" transparent opacity={0.3} />
      </mesh>
      <group rotation={[lean, 0, 0]} position={[0, bob, 0]}>
        {/* legs */}
        {[-1, 1].map((s) => {
          const sw = s < 0 ? legL : legR;
          const kn = s < 0 ? kneeL : kneeR;
          return (
            <group key={s} position={[s * 0.15, 0.78, 0]} rotation={[sw, 0, 0]}>
              <Part pos={[0, -0.12, 0]} c={look.shorts} geo={<capsuleGeometry args={[0.125, 0.12, 4, 10]} />} />
              <group position={[0, -0.28, 0]} rotation={[kn, 0, 0]}>
                <Part pos={[0, -0.22, 0]} c={look.socks} geo={<capsuleGeometry args={[0.095, 0.32, 4, 10]} />} />
                <Part pos={[0, -0.46, 0.05]} c={look.boots ?? '#141414'} r={0.5} geo={<boxGeometry args={[0.17, 0.1, 0.32]} />} />
                <mesh position={[0, -0.5, 0.05]}><boxGeometry args={[0.175, 0.025, 0.33]} /><meshBasicMaterial color="#e8e8e8" /></mesh>
              </group>
            </group>
          );
        })}
        {/* hips + shorts */}
        <Part pos={[0, 0.8, 0]} c={look.shorts} geo={<cylinderGeometry args={[0.27, 0.3, 0.2, 14]} />} />
        {/* torso */}
        <Part pos={[0, 1.12, 0]} sc={[1, 1, 0.68]} c={look.shirt} out={1.07} geo={<capsuleGeometry args={[0.29, 0.3, 6, 14]} />} />
        {num && (
          <mesh position={[0, 1.18, -0.2]} rotation={[0, Math.PI, 0]}>
            <planeGeometry args={[0.34, 0.34]} />
            <meshBasicMaterial map={num} transparent />
          </mesh>
        )}
        {/* collar */}
        <mesh position={[0, 1.5, 0.02]}><torusGeometry args={[0.1, 0.03, 6, 14]} /><M c="#ffffff" /></mesh>
        {/* arms */}
        {[-1, 1].map((s) => (
          <group key={s} position={[s * 0.37, 1.38, 0]} rotation={[s < 0 ? armL : armR, 0, s < 0 ? armLz : armRz]}>
            <Limb len={0.62} rad={0.08} top={look.shirt} bottom={look.skin} split={0.45} />
            <mesh position={[0, -0.66, 0]}><sphereGeometry args={[look.gk ? 0.11 : 0.085, 10, 8]} /><M c={gloves} /></mesh>
          </group>
        ))}
        {/* neck + head */}
        <mesh position={[0, 1.56, 0]}><cylinderGeometry args={[0.07, 0.08, 0.1, 8]} /><M c={look.skin} /></mesh>
        <group position={[0, 1.8, 0]} rotation={[0, 0, headTilt]}>
          <Part sc={[1, 1.05, 1]} c={look.skin} r={0.6} out={1.06} geo={<sphereGeometry args={[0.285, 24, 18]} />} />
          {[-1, 1].map((s) => (
            <mesh key={'e' + s} position={[s * 0.285, -0.02, 0]}><sphereGeometry args={[0.05, 8, 6]} /><M c={look.skin} /></mesh>
          ))}
          {/* eyes + brows */}
          {[-1, 1].map((s) => (
            <group key={'eye' + s} position={[s * 0.105, 0.04, 0.245]}>
              <mesh><sphereGeometry args={[0.062, 12, 10]} /><meshBasicMaterial color="#fff" /></mesh>
              <mesh position={[0, 0, 0.045]}><sphereGeometry args={[0.032, 8, 8]} /><meshBasicMaterial color="#12121a" /></mesh>
              <mesh position={[0, 0.095 + (m === 'open' ? 0.03 : 0), 0.01]} rotation={[0, 0, s * (m === 'flat' ? 0 : m === 'open' ? 0.25 : -0.12)]}>
                <boxGeometry args={[0.1, 0.022, 0.02]} /><meshBasicMaterial color={look.hair === '#e8d9a0' ? '#a08a4a' : '#2a1a10'} />
              </mesh>
            </group>
          ))}
          {/* mouth */}
          {m === 'open' && <mesh position={[0, -0.115, 0.265]} scale={[1, 0.75, 0.5]}><sphereGeometry args={[0.065, 10, 8]} /><meshBasicMaterial color="#3a0d12" /></mesh>}
          {m === 'smile' && <mesh position={[0, -0.1, 0.268]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.055, 0.012, 6, 12, Math.PI]} /><meshBasicMaterial color="#5a2a22" /></mesh>}
          {m === 'flat' && <mesh position={[0, -0.115, 0.27]}><boxGeometry args={[0.1, 0.018, 0.01]} /><meshBasicMaterial color="#5a2a22" /></mesh>}
          {/* hair */}
          {hs !== 'bald' && (
            <group>
              <mesh position={[0, 0.06, -0.02]} rotation={[-0.2, 0, 0]}>
                <sphereGeometry args={[0.305, 20, 12, 0, Math.PI * 2, 0, hs === 'long' ? Math.PI * 0.62 : Math.PI * 0.46]} />
                <M c={look.hair} r={0.9} />
              </mesh>
              {hs === 'quiff' && <mesh position={[0, 0.3, 0.1]} rotation={[0.5, 0, 0]}><capsuleGeometry args={[0.1, 0.12, 4, 8]} /><M c={look.hair} r={0.9} /></mesh>}
              {hs === 'curly' && [[-0.18, 0.2, 0], [0.18, 0.2, 0], [0, 0.28, -0.05], [0, 0.22, 0.15]].map((p, i) => <mesh key={i} position={p as any}><sphereGeometry args={[0.11, 8, 6]} /><M c={look.hair} r={0.9} /></mesh>)}
              {hs === 'bun' && <mesh position={[0, 0.33, -0.08]}><sphereGeometry args={[0.1, 8, 6]} /><M c={look.hair} /></mesh>}
              {hs === 'long' && <mesh position={[0, -0.05, -0.2]} scale={[1, 1.2, 0.5]}><sphereGeometry args={[0.25, 12, 8]} /><M c={look.hair} r={0.9} /></mesh>}
            </group>
          )}
        </group>
      </group>
    </group>
  );
};
