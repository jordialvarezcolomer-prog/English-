// Usage: node scripts/render-parallel.mjs <episode> <Composition> [procs=4]
// WebGL-heavy comps get corrupted frames when one browser renders several tabs at once, so we run N
// independent single-tab renders on frame ranges, then concat them and mux the audio rendered separately.
import {execFileSync, spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const ep = process.argv[2] ?? 'f343';
const comp = process.argv[3] ?? 'Match';
const N = Number(process.argv[4] ?? 4);
const props = JSON.stringify({episode: ep});
const out = path.join(root, 'out');
fs.mkdirSync(out, {recursive: true});

const timings = JSON.parse(fs.readFileSync(path.join(root, 'public/episodes', ep, 'timings.json'), 'utf8'));
const total = Object.values(timings).reduce((a, t) => a + Math.ceil(t.dur * 30), 0) + 30; // +30 = 1 s outro (matches Root.tsx)
console.log(`${comp}: ${total} frames`);
const run = (args) => new Promise((res, rej) => {
  const p = spawn('npx', ['remotion', 'render', 'src/index.ts', ...args, `--props=${props}`, '--log=error'], {cwd: root, stdio: 'inherit'});
  p.on('exit', (code) => (code === 0 ? res() : rej(new Error('render failed ' + args.join(' ')))));
});
const per = Math.ceil(total / N);
const jobs = [];
const parts = [];
for (let i = 0; i < N; i++) {
  const a = i * per, b = Math.min(total - 1, (i + 1) * per - 1);
  if (a > b) break;
  const f = path.join(out, `${ep}_part${i}.mp4`);
  parts.push(f);
  jobs.push(run([comp, f, `--frames=${a}-${b}`, '--concurrency=1', '--muted', '--crf=18']));
}
jobs.push(run([comp, path.join(out, `${ep}_audio.aac`), '--codec=aac']));
await Promise.all(jobs);
fs.writeFileSync(path.join(out, `${ep}_list.txt`), parts.map((f) => `file '${f}'`).join('\n'));
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(out, `${ep}_list.txt`), '-i', path.join(out, `${ep}_audio.aac`), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', path.join(out, `${ep}.mp4`)]);
console.log('done', path.join(out, `${ep}.mp4`));
