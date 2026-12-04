import {registerRoot, staticFile, delayRender, continueRender} from 'remotion';
import {Root} from './Root';

const handle = delayRender('font');
new FontFace('Anton', `url(${staticFile('fonts/anton.woff2')})`)
  .load()
  .then((f) => {
    (document as any).fonts.add(f);
    continueRender(handle);
  })
  .catch(() => continueRender(handle));

registerRoot(Root);
