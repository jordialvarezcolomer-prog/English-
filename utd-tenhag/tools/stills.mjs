import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
const times = process.argv.slice(2).map(Number);
const outDir = process.env.OUT || '/tmp/stills';
const browserExecutable = '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), webpackOverride: (c) => c});
const comp = await selectComposition({serveUrl, id: 'Main', browserExecutable, chromiumOptions: {gl: 'angle'}});
console.log('duration frames', comp.durationInFrames, (comp.durationInFrames / comp.fps).toFixed(2) + 's');
for (const t of times) {
  const frame = Math.min(comp.durationInFrames - 1, Math.round(t * comp.fps));
  const out = path.join(outDir, `t${String(t).replace('.', '_')}.jpg`);
  const s = Date.now();
  await renderStill({composition: comp, serveUrl, output: out, frame, browserExecutable, chromiumOptions: {gl: 'angle'}, imageFormat: 'jpeg', jpegQuality: 88, logLevel: 'error', timeoutInMilliseconds: 120000});
  console.log('still', t, 'frame', frame, ((Date.now() - s) / 1000).toFixed(1) + 's');
}
