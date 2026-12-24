import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import {FPS, TOTAL} from './lib/timeline';

export const Root: React.FC = () => (
  // the recorded narration; after a new take run scripts/align.py and adjust src/lib/sync.json
  <Composition id="Futbol7Presion" component={Video} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} defaultProps={{sfx: true, voice: 'audio/voice.wav' as string | null}} />
);
