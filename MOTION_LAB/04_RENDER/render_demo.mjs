// Renderiza demo_farm.html fotograma a fotograma (determinista) con Chromium+SwiftShader y lo codifica con ffmpeg.
// Uso: node 04_RENDER/render_demo.mjs [--still 3.2 ...] [--out out/demo_farm.mp4]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawnSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module'; const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); const args = process.argv.slice(2);
const stills = []; for (let i = 0; i < args.length; i++) if (args[i] === '--still') stills.push(parseFloat(args[++i]));
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1');
await new Promise(r => srv.once('listening', r)); const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
const pg = await b.newPage({ viewport: { width: 576, height: 1024 } }); pg.on('console', m => console.log('[page]', m.text())); pg.on('pageerror', e => console.log('[pageerror]', e.message));
await pg.goto(`http://127.0.0.1:${port}/04_RENDER/demo_farm.html`); await pg.waitForFunction('window.ready===true', null, { timeout: 120000 });
const outDir = path.join(root, '04_RENDER/out'); fs.mkdirSync(outDir, { recursive: true });
const save = (f, d) => fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64'));
if (stills.length) { for (const t of stills) save(path.join(outDir, `still_${t.toFixed(2)}.png`), await pg.evaluate(f => window.renderFrame(f), Math.round(t * 30))); }
else {
  const total = await pg.evaluate('window.TOTAL'); const fd = path.join(outDir, 'frames'); fs.rmSync(fd, { recursive: true, force: true }); fs.mkdirSync(fd, { recursive: true });
  for (let f = 0; f < total; f++) { save(path.join(fd, `f_${String(f).padStart(4, '0')}.png`), await pg.evaluate(f => window.renderFrame(f), f)); if (f % 30 === 0) console.log('frame', f, '/', total); }
  const mp4 = path.join(outDir, 'demo_farm.mp4'); const r = spawnSync('ffmpeg', ['-y', '-v', 'error', '-framerate', '30', '-i', path.join(fd, 'f_%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', mp4], { stdio: 'inherit' }); console.log('MP4:', mp4, r.status);
}
await b.close(); srv.close();
