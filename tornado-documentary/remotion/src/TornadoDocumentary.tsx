import {Audio, Video} from '@remotion/media';
import {AbsoluteFill, staticFile} from 'remotion';

// Frame-exact edit: direct cuts only. Ranges mirror blender/scripts/shots.py.
const SHOTS = [
  {name: '1 Something is wrong (driver POV)', src: 'shot1.mp4', from: 0, duration: 66},
  {name: '2 The realization (side window)', src: 'shot2.mp4', from: 66, duration: 63},
  {name: '3 True scale (exterior tracking)', src: 'shot3.mp4', from: 129, duration: 69},
  {name: '4 The storm hits (driver POV)', src: 'shot4.mp4', from: 198, duration: 54},
  {name: '5 Final reveal (braking)', src: 'shot5.mp4', from: 252, duration: 48},
];

// Stems are pre-mixed against each other and share one limiter curve: leave at 1 for the master balance.
const STEMS = [
  {name: 'rain', volume: 1},
  {name: 'wind', volume: 1},
  {name: 'buffet', volume: 1},
  {name: 'tornado', volume: 1},
  {name: 'road', volume: 1},
  {name: 'wipers', volume: 1},
  {name: 'thunder', volume: 1},
  {name: 'events', volume: 1},
];

export const TornadoDocumentary = () => (
  <AbsoluteFill style={{backgroundColor: 'black'}}>
    {SHOTS.map((s) => (
      <Video
        key={s.src}
        name={s.name}
        src={staticFile(`footage/${s.src}`)}
        from={s.from}
        durationInFrames={s.duration}
        muted
        style={{width: '100%', height: '100%', position: 'absolute'}}
      />
    ))}
    {STEMS.map((s) => (
      <Audio key={s.name} name={s.name} src={staticFile(`audio/${s.name}.wav`)} volume={s.volume} />
    ))}
  </AbsoluteFill>
);
