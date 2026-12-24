import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import {FPS, TOTAL} from './lib/timeline';

export const Root: React.FC = () => (
  // voice: put your recording in public/audio/ and set e.g. voice: 'audio/voz.wav'
  <Composition id="Futbol7Presion" component={Video} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} defaultProps={{sfx: true, voice: null as string | null}} />
);
