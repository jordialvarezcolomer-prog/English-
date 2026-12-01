import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, delayRender, continueRender} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {FPS, W, H, warp} from './timeline';
import {frameState} from './sim';
import {World, loadAssets} from './World';
import {Hud} from './Hud';

export const DPR = 0.7;

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const [ready, setReady] = React.useState(false);
  const [handle] = React.useState(() => delayRender('assets'));
  React.useEffect(() => { loadAssets().then(() => { setReady(true); continueRender(handle); }); }, [handle]);
  const tNew = frame / FPS;
  const S = frameState(warp(tNew));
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
        {ready ? <World S={S} /> : null}
      </ThreeCanvas>
      <Hud S={S} tNew={tNew} />
      <Audio src={staticFile('audio/mix.wav')} />
    </AbsoluteFill>
  );
};
