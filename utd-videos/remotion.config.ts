import {Config} from '@remotion/cli/config';
import fs from 'fs';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setOverwriteOutput(true);
Config.setCodec('h264');
Config.setPixelFormat('yuv420p');

// In the cloud container Chromium is preinstalled; elsewhere Remotion downloads its own.
const chromium = '/opt/pw-browsers/chromium';
if (fs.existsSync(chromium)) {
  Config.setBrowserExecutable(chromium);
  Config.setChromiumOpenGlRenderer('angle');
}
