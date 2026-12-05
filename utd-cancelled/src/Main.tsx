import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, delayRender, continueRender} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {FPS, W, H} from './timeline';
import {frameState, IMPACTS} from './sim';
import {World} from './World';
import {Hud} from './Hud';
import {loadAssets} from './assets';

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const [ready, setReady] = React.useState(false);
  const [handle] = React.useState(() => delayRender('assets'));
  React.useEffect(() => { loadAssets().then(() => { setReady(true); continueRender(handle); }); }, [handle]);
  const S = frameState(frame / FPS);
  return (
    <AbsoluteFill style={{background: '#8db4e6'}}>
      <ThreeCanvas width={W} height={H} dpr={0.7} shadows flat gl={{antialias: false, powerPreference: 'high-performance'}} camera={{position: [0, 6, -30], fov: 50}} style={{width: W, height: H}}>
        {ready ? <World S={S} imps={IMPACTS} /> : null}
      </ThreeCanvas>
      <Hud S={S} />
      <Audio src={staticFile('audio/mix.wav')} />
    </AbsoluteFill>
  );
};
