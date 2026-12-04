import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {EpisodeProps} from './types';
import {World} from './three/World';
import {Overlays} from './Overlays';
import {makeCamera} from './camera';

// The 3D layer is rendered at a lower resolution and scaled up (software GL is the bottleneck in the cloud);
// captions/tags stay crisp because they are HTML at full 1080x1920.
const GL_SCALE = 0.667;

export const Episode: React.FC<EpisodeProps> = ({episode, data, timings}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  if (!data || !timings) return null;

  let idx = timings.findIndex((tm) => frame >= tm.from && frame < tm.from + tm.frames);
  if (idx < 0) idx = timings.length - 1;
  const scene = data.scenes[idx];
  const tm = timings[idx];
  const t = (frame - tm.from) / fps;
  const dur = tm.frames / fps;
  const p = Math.min(1, t / dur);
  const absT = frame / fps;
  const cam = makeCamera(scene, p, t, width / height);

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: width * GL_SCALE, height: height * GL_SCALE, transform: `scale(${1 / GL_SCALE})`, transformOrigin: '0 0'}}>
        <ThreeCanvas width={Math.round(width * GL_SCALE)} height={Math.round(height * GL_SCALE)} camera={{fov: 50, near: 0.1, far: 400, position: [0, 5, 10]}} gl={{antialias: true}}>
          <World data={data} scene={scene} sceneIdx={idx} p={p} t={t} absT={absT} aspect={width / height} cam={cam} />
        </ThreeCanvas>
      </div>
      <Overlays data={data} scene={scene} p={p} dur={dur} t={t} cam={cam} w={width} h={height} />
      {timings.map((x, i) =>
        x.audio ? (
          <Sequence key={'a' + i} from={x.from} durationInFrames={x.frames}>
            <Audio src={staticFile(`episodes/${episode}/audio/${x.audio}`)} />
          </Sequence>
        ) : null,
      )}
      {data.scenes.map((s, i) =>
        s.sfx ? (
          <Sequence key={'s' + i} from={timings[i].from} durationInFrames={timings[i].frames}>
            <Audio src={staticFile(`shared/sfx-${s.sfx}.mp3`)} volume={0.35} />
          </Sequence>
        ) : null,
      )}
      <Audio src={staticFile('shared/crowd.mp3')} volume={0.07} loop />
    </AbsoluteFill>
  );
};
