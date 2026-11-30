import React from 'react';
import {ThreeCanvas} from '@remotion/three';
import {Bloom, EffectComposer, Vignette} from '@react-three/postprocessing';
import {Cam} from './World';

export const Shell: React.FC<{w?: number; h?: number; cam: number[]; bg?: string; fog?: [string, number, number]; bloom?: number; vig?: number; children: React.ReactNode}> = ({w = 1080, h = 1920, cam, bg = '#10141C', fog, bloom = 0.45, vig = 0.55, children}) => (
  <ThreeCanvas width={w} height={h} shadows gl={{antialias: true}} style={{width: w, height: h}}>
    <color attach="background" args={[bg]} />
    {fog && <fog attach="fog" args={fog} />}
    <Cam p={cam} />
    {children}
    <EffectComposer multisampling={0}><Bloom intensity={bloom} luminanceThreshold={0.82} luminanceSmoothing={0.2} mipmapBlur /><Vignette darkness={vig} offset={0.28} /></EffectComposer>
  </ThreeCanvas>
);
