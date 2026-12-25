import {Composition} from 'remotion';
import {TornadoDocumentary} from './TornadoDocumentary';

export const Root = () => (
  <Composition
    id="TornadoDocumentary"
    component={TornadoDocumentary}
    durationInFrames={300}
    fps={30}
    width={1080}
    height={1920}
  />
);
