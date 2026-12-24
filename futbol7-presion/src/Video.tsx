import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {EffectComposer, Bloom, Vignette, ToneMapping, HueSaturation, BrightnessContrast} from '@react-three/postprocessing';
import {ToneMappingMode} from 'postprocessing';
import * as THREE from 'three';
import {World} from './scenes/Director';
import {KineticSubtitles} from './components/KineticSubtitles';
import {sm, clamp01} from './lib/math';
import {warp} from './lib/timeline';

const useFont = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('font'));
  useEffect(() => {
    const f = new FontFace('Montserrat', `url(${staticFile('fonts/montserrat-latin-900-normal.woff2')}) format('woff2')`, {weight: '900'});
    f.load().then((x) => { (document.fonts as unknown as {add: (f: FontFace) => void}).add(x); setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

export type Props = {sfx: boolean; voice: string | null};
export const Video: React.FC<Props> = ({sfx, voice}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const now = frame / fps; // video time (the voice)
  const t = warp(now); // story time (the choreography)
  const ready = useFont();
  const gray = sm(t, 55.8, 56.25) * (t < 58 ? 1 : 0);
  // white flash on hard cuts and on the transformations
  let flash = 0;
  for (const c of [2.35, 4, 7, 10, 16, 19, 23, 27, 31, 35, 39, 44, 49, 54, 58]) if (t >= c) flash = Math.max(flash, (c === 2.35 ? 0.75 : 0.35) * clamp01(1 - (t - c) / 0.18));
  const rewinding = t >= 44 && t < 45.1;
  return (
    <AbsoluteFill style={{background: '#050914'}}>
      {sfx && <Audio src={staticFile('audio/sfx.wav')} volume={0.3} />}
      {voice && <Audio src={staticFile(voice)} />}
      {ready && (
        <AbsoluteFill style={{filter: gray > 0 ? `grayscale(${gray}) contrast(${1 + 0.25 * gray}) brightness(${1 - 0.08 * gray})` : undefined}}>
          <ThreeCanvas width={width} height={height} shadows={{type: THREE.PCFSoftShadowMap}} gl={{antialias: true}} camera={{fov: 45, position: [0, 20, 30]}}>
            <color attach="background" args={['#070c1c']} />
            <World t={t} />
            <EffectComposer multisampling={4}>
              <Bloom mipmapBlur intensity={0.75} luminanceThreshold={1.05} luminanceSmoothing={0.2} />
              <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
              <HueSaturation saturation={0.12} />
              <BrightnessContrast brightness={0.015} contrast={0.08} />
              <Vignette offset={0.3} darkness={0.55} />
            </EffectComposer>
          </ThreeCanvas>
        </AbsoluteFill>
      )}
      {/* darker band behind the subtitles */}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(3,6,16,0.6) 0px, rgba(3,6,16,0.45) 420px, rgba(3,6,16,0) 640px)'}} />
      {rewinding && (
        <AbsoluteFill style={{opacity: clamp01((45.1 - t) / 0.2)}}>
          <AbsoluteFill style={{background: 'repeating-linear-gradient(0deg, rgba(120,200,255,0.16) 0px, rgba(120,200,255,0.16) 4px, transparent 4px, transparent 18px)', transform: `translateY(${(frame * 9) % 36 - 18}px)`}} />
          <svg width={1080} height={1920} style={{position: 'absolute'}}>
            <g transform={`translate(540 900) scale(${1 + 0.06 * Math.sin(t * 25)})`}>
              <circle r={150} fill="rgba(5,10,25,0.75)" stroke="#24e6ff" strokeWidth={10} />
              {[-48, 48].map((x) => <path key={x} d={`M ${x + 38} -62 L ${x - 52} 0 L ${x + 38} 62 Z`} fill="#24e6ff" />)}
            </g>
          </svg>
        </AbsoluteFill>
      )}
      <KineticSubtitles t={now} />
      {flash > 0 && <AbsoluteFill style={{background: '#fff', opacity: flash}} />}
    </AbsoluteFill>
  );
};
