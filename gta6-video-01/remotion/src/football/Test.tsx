import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {KITS, Player, gait} from './Rig';
import {Lights} from './World';
import {Shell} from './Shell';
const CAMS = [[0, 1.45, 4.6, 0, 1.0, 0, 40], [-0.05, 1.7, 1.2, 0, 1.68, 0, 26], [0.9, 1.1, 2.0, 0.2, 1.0, 0, 38], [0, 0.8, 3.2, 0, 0.5, 0, 36]];
export const FbTest: React.FC = () => {
  const f = useCurrentFrame(), t = f * 0.4, c = CAMS[Math.min(CAMS.length - 1, f)];
  return (
    <AbsoluteFill>
      <Shell cam={c} bg="#2a3340">
        <Lights amb={0.9} sun={2.4} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[30, 30]} /><meshStandardMaterial color="#2E7D32" /></mesh>
        <Player look={KITS.fernandes} pose={gait(t * 8)} position={[-1.1, 0, 0]} rotY={0.3} face={{mouth: 0.5, brow: 0.6}} />
        <Player look={KITS.shaw} pose={{lSh: [-1.0, 0.2], rSh: [-1.0, 0.2], lEl: 1.5, rEl: 1.5, fistL: 1, fistR: 1}} position={[0, 0, 0]} />
        <Player look={KITS.maguire} pose={{lSh: [-2.6, 0.2], rSh: [-2.6, 0.2], lEl: 0.2, rEl: 0.2, fistL: 0.2, fistR: 0.2}} position={[1.1, 0, 0]} rotY={-0.3} face={{mouth: 0.8, brow: 1, eye: 1.1}} />
      </Shell>
    </AbsoluteFill>
  );
};
