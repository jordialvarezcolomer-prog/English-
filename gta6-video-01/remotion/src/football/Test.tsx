import React from 'react';
import {ThreeCanvas} from '@remotion/three';
import {Environment, Lightformer} from '@react-three/drei';
import {Bloom, EffectComposer, Vignette} from '@react-three/postprocessing';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {KITS, Player, gait} from './Rig';
import {Cam} from '../fitness/Gym';

export const FbTest: React.FC = () => {
  const f = useCurrentFrame(), t = f / 30, {width, height} = useVideoConfig();
  return (
    <ThreeCanvas width={width} height={height} shadows gl={{antialias: true}}>
      <Cam pos={[0, 1.5, 6.5]} look={[0, 1.0, 0]} fov={34} />
      <color attach="background" args={['#1b2330']} />
      <ambientLight intensity={0.5} /><directionalLight position={[4, 6, 3]} intensity={2.2} castShadow shadow-mapSize={[1024, 1024]} />
      <Environment resolution={64}><Lightformer intensity={2} position={[0, 5, 2]} scale={[8, 3, 1]} /><Lightformer intensity={1} color="#C8102E" position={[-5, 2, 0]} scale={[3, 3, 1]} /></Environment>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[30, 30]} /><meshStandardMaterial color="#2E7D32" /></mesh>
      <Player look={KITS.fernandes} pose={gait(t * 8)} position={[-1.2, 0, 0]} rotY={0.4} />
      <Player look={KITS.shaw} pose={gait(t * 8 + 2)} position={[0, 0, 0]} />
      <Player look={KITS.maguire} pose={{lSh: [-2.6, 0.2], rSh: [-2.6, 0.2], lEl: 0.2, rEl: 0.2}} position={[1.2, 0, 0]} rotY={-0.4} face={{mouth: 0.6, brow: 1}} />
      <EffectComposer><Bloom intensity={0.5} luminanceThreshold={0.85} mipmapBlur /><Vignette darkness={0.5} offset={0.3} /></EffectComposer>
    </ThreeCanvas>
  );
};
