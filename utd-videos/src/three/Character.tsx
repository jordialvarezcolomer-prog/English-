import React, {useMemo} from 'react';
import * as THREE from 'three';
import {Actor, Team} from '../types';
import {clamp, easeInOut, lerp} from '../util';

export const actorPos = (a: Actor, p: number): {x: number; z: number; yaw: number; moving: boolean} => {
  const s = a.start ?? 0.0, e = a.end ?? 0.85;
  const k = a.to ? easeInOut(clamp((p - s) / Math.max(0.001, e - s))) : 0;
  const x = a.to ? lerp(a.at[0], a.to[0], k) : a.at[0];
  const z = a.to ? lerp(a.at[1], a.to[1], k) : a.at[1];
  let yaw = 0;
  let moving = false;
  if (a.to) {
    const dx = a.to[0] - a.at[0], dz = a.to[1] - a.at[1];
    if (Math.hypot(dx, dz) > 0.01) {
      yaw = Math.atan2(dx, dz);
      moving = p > s && p < e;
    }
  }
  if (!moving && a.face) yaw = Math.atan2(a.face[0] - x, a.face[1] - z);
  return {x, z, yaw, moving};
};

const HAIR: Record<string, string> = {blond: '#d9b25f', dark: '#2a1d16', red: '#b8481f'};

const Box: React.FC<{size: [number, number, number]; pos?: [number, number, number]; color: string}> = ({size, pos, color}) => (
  <mesh position={pos}>
    <boxGeometry args={size} />
    <meshLambertMaterial color={color} />
  </mesh>
);

export const Character: React.FC<{a: Actor; p: number; t: number; home: Team; away: Team}> = ({a, p, t, home, away}) => {
  const {x, z, yaw, moving} = actorPos(a, p);
  const anim = a.anim ?? (moving ? 'run' : 'idle');
  const phase = (a.id.charCodeAt(a.id.length - 1) % 7) * 0.9;
  const tt = t + phase;

  const team = a.kind === 'away' ? away : home;
  let shirt = team.shirt, shorts = team.shorts, socks = team.socks, tie = '';
  if (a.kind === 'suit') { shirt = '#1b2748'; shorts = '#1b2748'; socks = '#1b2748'; tie = '#f2761b'; }
  if (a.kind === 'ref') { shirt = '#161616'; shorts = '#161616'; socks = '#161616'; }
  if (a.kind === 'keeper') { shirt = '#c8e63a'; shorts = '#222'; socks = '#c8e63a'; }
  if (a.kind === 'coat') { shirt = '#5a4331'; shorts = '#3b2d21'; socks = '#3b2d21'; }
  const skin = a.skin ?? '#f1bf97';
  const sc = a.scale ?? 1;

  // pose
  let legL = 0, legR = 0, armL = 0, armR = 0, armLz = 0, armRz = 0, jump = 0, bob = Math.sin(tt * 2.2) * 0.02, tilt = 0, fallX = 0, yawJ = 0;
  switch (anim) {
    case 'run': case 'sprint': {
      const f = anim === 'sprint' ? 18 : 12;
      const s = Math.sin(tt * f);
      legL = s * 0.9; legR = -s * 0.9; armL = -s * 0.8; armR = s * 0.8;
      bob = Math.abs(Math.cos(tt * f)) * 0.12; tilt = 0.18;
      break;
    }
    case 'celebrate':
      armLz = 2.6; armRz = -2.6; jump = Math.abs(Math.sin(tt * 7)) * 0.55; legL = Math.sin(tt * 14) * 0.3; legR = -legL;
      break;
    case 'shrug':
      armLz = 0.9 + Math.sin(tt * 3) * 0.15; armRz = -armLz; armL = -0.5; armR = -0.5;
      break;
    case 'point':
      armR = -1.6; armL = 0.1;
      break;
    case 'wave':
      armRz = -2.6 + Math.sin(tt * 9) * 0.35; armL = 0.1;
      break;
    case 'dance':
      armLz = 1.4 + Math.sin(tt * 8) * 0.8; armRz = -1.4 - Math.cos(tt * 8) * 0.8; jump = Math.abs(Math.sin(tt * 4)) * 0.2; yawJ = Math.sin(tt * 4) * 0.4;
      break;
    case 'panic':
      armLz = 2.4 + Math.sin(tt * 22) * 0.4; armRz = -2.4 - Math.sin(tt * 22) * 0.4;
      legL = Math.sin(tt * 20) * 0.8; legR = -legL; yawJ = Math.sin(tt * 15) * 0.25; jump = Math.abs(Math.sin(tt * 10)) * 0.15;
      break;
    case 'fall':
      fallX = -clamp(p / 0.25) * (Math.PI / 2) * 0.95;
      break;
    default:
      armLz = 0.08; armRz = -0.08;
  }

  const wide = a.kind === 'coat' ? 1.25 : 1;
  const hairMat = HAIR[a.hair ?? ''];
  const oneHair = a.hair === 'one';
  const sway = Math.sin(tt * 2.5) * 0.18;

  return (
    <group position={[x, jump, z]} rotation={[0, yaw + yawJ, 0]} scale={sc}>
      <group rotation={[fallX, 0, 0]}>
        {/* blob shadow */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02 - jump, 0]}>
          <circleGeometry args={[0.55, 14]} />
          <meshBasicMaterial color="#000" transparent opacity={0.28} />
        </mesh>
        <group rotation={[tilt, 0, 0]} position={[0, bob, 0]}>
          {/* legs */}
          {[-1, 1].map((s) => (
            <group key={s} position={[s * 0.15, 0.64, 0]} rotation={[s < 0 ? legL : legR, 0, 0]}>
              <Box size={[0.2 * wide, 0.3, 0.22]} pos={[0, -0.15, 0]} color={shorts} />
              <Box size={[0.17, 0.3, 0.19]} pos={[0, -0.45, 0]} color={a.kind === 'coat' ? shorts : socks} />
              <Box size={[0.2, 0.1, 0.3]} pos={[0, -0.64, 0.05]} color="#111" />
            </group>
          ))}
          {/* torso */}
          <Box size={[0.56 * wide, a.kind === 'coat' ? 1.05 : 0.72, 0.34 * wide]} pos={[0, a.kind === 'coat' ? 0.85 : 0.99, 0]} color={shirt} />
          {tie && <Box size={[0.09, 0.42, 0.02]} pos={[0, 1.06, 0.18]} color={tie} />}
          {a.num !== undefined && a.kind !== 'suit' && a.kind !== 'coat' && (
            <Box size={[0.16, 0.2, 0.01]} pos={[0, 1.1, -0.18]} color="#ffffff" />
          )}
          {/* arms */}
          {[-1, 1].map((s) => (
            <group key={s} position={[s * 0.37 * wide, 1.3, 0]} rotation={[s < 0 ? armL : armR, 0, s < 0 ? armLz : armRz]}>
              <Box size={[0.15, 0.5, 0.15]} pos={[0, -0.25, 0]} color={a.kind === 'suit' || a.kind === 'coat' ? shirt : shirt} />
              <mesh position={[0, -0.54, 0]}>
                <sphereGeometry args={[0.09, 8, 6]} />
                <meshLambertMaterial color={skin} />
              </mesh>
            </group>
          ))}
          {/* head */}
          <group position={[0, 1.74, 0]}>
            <mesh>
              <sphereGeometry args={[0.38, 20, 16]} />
              <meshLambertMaterial color={skin} />
            </mesh>
            {[-1, 1].map((s) => (
              <group key={s} position={[s * 0.14, 0.05, 0.3]}>
                <mesh>
                  <sphereGeometry args={[0.1, 10, 8]} />
                  <meshBasicMaterial color="#fff" />
                </mesh>
                <mesh position={[0, 0, 0.075]}>
                  <sphereGeometry args={[0.052, 8, 6]} />
                  <meshBasicMaterial color="#111" />
                </mesh>
              </group>
            ))}
            {hairMat && !oneHair && (
              <mesh position={[0, 0.03, -0.02]} rotation={[-0.25, 0, 0]}>
                <sphereGeometry args={[0.4, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.5]} />
                <meshLambertMaterial color={hairMat} />
              </mesh>
            )}
            {oneHair && (
              <group position={[0, 0.36, 0]}>
                {[0, 1, 2, 3, 4].map((i) => (
                  <mesh key={i} position={[Math.sin(i * 0.5 + sway) * 0.05 * i, 0.16 + i * 0.28, 0]} rotation={[0, 0, sway * (0.4 + i * 0.25)]}>
                    <cylinderGeometry args={[0.012, 0.016, 0.3, 4]} />
                    <meshBasicMaterial color="#c9a56b" />
                  </mesh>
                ))}
              </group>
            )}
            {a.hat === 'bucket' && (
              <group position={[0, 0.34, 0]}>
                <mesh>
                  <cylinderGeometry args={[0.36, 0.28, 0.5, 14]} />
                  <meshLambertMaterial color="#9aa3ad" />
                </mesh>
                <mesh position={[0, 0.25, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                  <ringGeometry args={[0.24, 0.37, 14]} />
                  <meshBasicMaterial color="#5c646d" side={THREE.DoubleSide} />
                </mesh>
              </group>
            )}
            {a.hat === 'umbrella' && (
              <group position={[0, 0.9, 0]}>
                <mesh>
                  <sphereGeometry args={[0.9, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2.2]} />
                  <meshLambertMaterial color="#e11d2e" side={THREE.DoubleSide} />
                </mesh>
                <mesh position={[0, -0.45, 0]}>
                  <cylinderGeometry args={[0.02, 0.02, 0.9, 4]} />
                  <meshBasicMaterial color="#222" />
                </mesh>
              </group>
            )}
          </group>
        </group>
      </group>
    </group>
  );
};
