import React from 'react';
import {Composition} from 'remotion';
import {Main} from './Main';
import {DURATION, FPS, W, H} from './timeline';

export const Root: React.FC = () => (
  <Composition id="Main" component={Main} width={W} height={H} fps={FPS} durationInFrames={DURATION} />
);
