import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {HookScene, BenchScene, FanScene} from './Scenes1';
import {DressScene, ShawScene} from './Scenes2';
import {PassScene, MissScene, VipScene, PressScene} from './Scenes3';
export const PREV_T = [0.3,1.1,1.8,2.6,3.4,4.0,5.0,5.6,6.4,7.2,9.0,10.8,12.4,13.2,15.5,18.0,19.0,20.5,22.7,34.6,35.0,36.5,38.0,40.0,42.0,62.5,64.0,66.0];
export const FbPreview: React.FC = () => {
  const f = useCurrentFrame(), t = PREV_T[Math.min(PREV_T.length - 1, f)];
  return <AbsoluteFill>{t < 8.3 ? <HookScene t={t} /> : t < 14.7 ? <BenchScene t={t} /> : t < 24.3 ? <FanScene t={t} /> : t < 26.3 ? <DressScene t={t} /> : t < 33.8 ? <ShawScene t={t} /> : t < 47.8 ? <PassScene t={t} /> : t < 54.6 ? <MissScene t={t} /> : t < 60.1 ? <VipScene t={t} /> : <PressScene t={t} />}</AbsoluteFill>;
};
