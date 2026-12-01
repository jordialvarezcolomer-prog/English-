import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {FPS, W, H} from './timeline';
import {frameState} from './sim';
import {World} from './World';
import {Hud} from './Hud';

export const DPR = 0.7;

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const S = frameState(frame / FPS);
  return (
    <AbsoluteFill style={{background: '#02060a'}}>
      <ThreeCanvas
        width={W}
        height={H}
        dpr={DPR}
        shadows
        gl={{antialias: false, powerPreference: 'high-performance'}}
        camera={{position: [0, 10, -30], fov: 50}}
        style={{width: W, height: H}}
      >
        <World S={S} />
      </ThreeCanvas>
      <Hud S={S} />
      <Audio src={staticFile('audio/mix.wav')} />
    </AbsoluteFill>
  );
};
