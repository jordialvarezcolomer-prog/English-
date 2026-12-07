import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url); const { chromium } = require('playwright'); const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const jobs = JSON.parse(process.argv[2]); const mime = { '.html': 'text/html', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'text/plain' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1');
await new Promise(r => srv.once('listening', r)); const b = await chromium.launch({ args: ['--no-sandbox'] }); const pg = await b.newPage();
await pg.goto(`http://127.0.0.1:${srv.address().port}/04_RENDER/atlas.html`); await pg.waitForFunction('window.ready===true');
for (const [name, opts] of Object.entries(jobs)) fs.writeFileSync(path.join(root, 'ref/full', `_mine_${name}.png`), Buffer.from((await pg.evaluate(o => window.single(o), opts)).split(',')[1], 'base64'));
await b.close(); srv.close();
