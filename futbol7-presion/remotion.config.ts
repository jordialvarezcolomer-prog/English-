import {Config} from '@remotion/cli/config';
import {existsSync} from 'fs';
// In the cloud container Chromium lives here; on your own machine Remotion downloads its browser.
if (existsSync('/opt/pw-browsers/chromium')) {
  Config.setBrowserExecutable('/opt/pw-browsers/chromium');
  Config.setChromiumOpenGlRenderer('swangle'); // no GPU in the container. With a GPU use 'angle'.
} else {
  Config.setChromiumOpenGlRenderer('angle');
}
Config.setCodec('h264');
Config.setCrf(16);
