// QC: renders one still per time (seconds) -> out/stills/*.jpg   usage: node scripts/stills.mjs 1 3.5 ...
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition, openBrowser} from '@remotion/renderer';
import path from 'path';
const times = process.argv.slice(2).map(Number);
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const browserExecutable = '/opt/pw-browsers/chromium';
const chromiumOptions = {gl: 'swangle'};
const browser = await openBrowser('chrome', {browserExecutable, chromiumOptions});
const composition = await selectComposition({serveUrl, id: 'Futbol7Presion', puppeteerInstance: browser});
for (const t of times) {
  const s = Date.now();
  await renderStill({serveUrl, composition, frame: Math.round(t * 60), output: `out/stills/t${String(t.toFixed(2)).padStart(5, '0')}.jpg`, imageFormat: 'jpeg', scale: 0.5, puppeteerInstance: browser, chromiumOptions});
  console.log(t, ((Date.now() - s) / 1000).toFixed(1) + 's');
}
await browser.close({silent: true});
