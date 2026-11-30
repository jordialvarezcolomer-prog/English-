import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {HookScene, BenchScene, FanScene} from './Scenes1';
import {DressScene, ShawScene} from './Scenes2';
import {PassScene, MissScene, VipScene, PressScene} from './Scenes3';
export const PREV_T = [28.4,30.4,31.2,31.5,31.9,32.5,33.3,60.8,62];
export const FbPreview: React.FC = () => {
  const f = useCurrentFrame(), t = PREV_T[Math.min(PREV_T.length - 1, f)];
  return <AbsoluteFill>{t < 8.3 ? <HookScene t={t} /> : t < 14.7 ? <BenchScene t={t} /> : t < 24.3 ? <FanScene t={t} /> : t < 26.3 ? <DressScene t={t} /> : t < 33.8 ? <ShawScene t={t} /> : t < 47.8 ? <PassScene t={t} /> : t < 54.6 ? <MissScene t={t} /> : t < 60.1 ? <VipScene t={t} /> : <PressScene t={t} />}</AbsoluteFill>;
};
