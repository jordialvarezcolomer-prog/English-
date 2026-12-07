// Renderiza un fotograma de cada escenario 3D de la biblioteca → 02_BIBLIOTECA/atlas/scenes/<nombre>.png (y una hoja de contactos)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url); const { chromium } = require('playwright'); const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const names = process.argv.slice(2); const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1');
await new Promise(r => srv.once('listening', r));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
const pg = await b.newPage({ viewport: { width: 576, height: 1024 } }); pg.on('console', m => { if (!/GL Driver|willReadFrequently/.test(m.text())) console.log('[page]', m.text()); }); pg.on('pageerror', e => console.log('[pageerror]', e.message));
await pg.goto(`http://127.0.0.1:${srv.address().port}/04_RENDER/scenes.html`); await pg.waitForFunction('window.ready===true', null, { timeout: 120000 });
const all = ['stadium', 'locker_room', 'cell_day', 'cell_night', 'vault', 'underground', 'newspaper_insert', 'screen_insert']; const outDir = path.join(root, '02_BIBLIOTECA/atlas/scenes'); fs.mkdirSync(outDir, { recursive: true });
for (const n of (names.length ? names : all)) { const d = await pg.evaluate(n => window.show(n, 1.3), n); fs.writeFileSync(path.join(outDir, n + '.png'), Buffer.from(d.split(',')[1], 'base64')); console.log('OK', n); }
await b.close(); srv.close();
