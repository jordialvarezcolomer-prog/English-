import React from 'react';
import {Composition, staticFile} from 'remotion';
import {getAudioDurationInSeconds} from '@remotion/media-utils';
import {Episode} from './Episode';
import {EpisodeProps, Timing} from './types';
import {episodes} from './episodes';
import {Board, BoardProps, BoardTimings} from './Board';
import ep02 from './episodes/ep02.js';
import f343 from './episodes/f343.js';
import {Match, MatchProps, MatchTimings} from './Match';

const FPS = 30;
const AUDIO_EXT = ['mp3', 'wav', 'm4a', 'ogg'];
// rough reading speed used before the real audio exists, so the preview already has believable pacing
const estimate = (say: string) => {
  const words = say.replace(/\[[^\]]*\]/g, '').split(/\s+/).filter(Boolean).length;
  return Math.max(1.6, words * 0.36 + 0.4);
};

const findAudio = async (ep: string, id: string): Promise<{file: string; secs: number} | null> => {
  for (const ext of AUDIO_EXT) {
    const file = `${id}.${ext}`;
    const url = staticFile(`episodes/${ep}/audio/${file}`);
    try {
      const head = await fetch(url, {method: 'HEAD'});
      const ct = head.headers.get('content-type') ?? '';
      if (!head.ok || ct.includes('html')) continue;
      return {file, secs: await getAudioDurationInSeconds(url)};
    } catch {
      /* try next */
    }
  }
  return null;
};

export const Root: React.FC = () => (
  <>
    <Composition
      id="Episode"
      component={Episode}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 30}
      defaultProps={{episode: 'ep01'} as EpisodeProps}
      calculateMetadata={async ({props}) => {
        const data = episodes[props.episode];
        if (!data) throw new Error(`Unknown episode "${props.episode}". Known: ${Object.keys(episodes).join(', ')}`);
        const timings: Timing[] = [];
        let from = 0;
        for (const sc of data.scenes) {
          const a = await findAudio(props.episode, sc.id);
          const secs = (a ? a.secs : estimate(sc.say)) + (sc.pad ?? 0.3);
          const frames = Math.max(15, Math.round(secs * FPS));
          timings.push({from, frames, audio: a ? a.file : null});
          from += frames;
        }
        return {durationInFrames: from, props: {...props, data, timings}};
      }}
    />
    <Composition
      id="Board"
      component={Board}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 60}
      defaultProps={{episode: 'ep02'} as BoardProps}
      calculateMetadata={async ({props}) => {
        const data = ep02;
        const res = await fetch(staticFile(`episodes/${props.episode}/timings.json`));
        const timings = (await res.json()) as BoardTimings;
        const starts: number[] = [];
        let f = 0;
        for (const sc of data.scenes) {
          starts.push(f);
          f += Math.ceil(timings[sc.id].dur * FPS);
        }
        return {durationInFrames: f + 6, props: {...props, data, timings, starts}};
      }}
    />
    <Composition
      id="Match"
      component={Match}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={FPS * 60}
      defaultProps={{episode: 'f343'} as MatchProps}
      calculateMetadata={async ({props}) => {
        const data = f343;
        const res = await fetch(staticFile(`episodes/${props.episode}/timings.json`));
        const timings = (await res.json()) as MatchTimings;
        const starts: number[] = [];
        let f = 0;
        for (const sc of data.scenes) {
          starts.push(f);
          f += Math.ceil(timings[sc.id].dur * FPS);
        }
        return {durationInFrames: f + 30, props: {...props, data, timings, starts}};
      }}
    />
  </>
);
