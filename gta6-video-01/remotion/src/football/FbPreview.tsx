import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {HookScene, BenchScene, FanScene} from './Scenes1';
import {DressScene, ShawScene} from './Scenes2';
import {PassScene, MissScene, VipScene, PressScene} from './Scenes3';
export const PREV_T = [3.6, 5.0, 7.0, 10.5, 12.5, 14.0, 25.0, 26.0, 27.0, 28.4, 29.6, 31.0, 32.0, 34.5, 37.0, 41.2, 44.0, 46.5, 48.5, 50.5, 52.0, 53.3, 55.2, 56.5, 57.6, 58.5, 61.0, 63.5, 66.0, 67.0];
export const FbPreview: React.FC = () => {
  const f = useCurrentFrame(), t = PREV_T[Math.min(PREV_T.length - 1, f)];
  return <AbsoluteFill>{t < 8.3 ? <HookScene t={t} /> : t < 14.7 ? <BenchScene t={t} /> : t < 24.3 ? <FanScene t={t} /> : t < 26.3 ? <DressScene t={t} /> : t < 33.8 ? <ShawScene t={t} /> : t < 47.8 ? <PassScene t={t} /> : t < 54.6 ? <MissScene t={t} /> : t < 60.1 ? <VipScene t={t} /> : <PressScene t={t} />}</AbsoluteFill>;
};
