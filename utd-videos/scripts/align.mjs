// Usage: node scripts/align.mjs ep02
// Finds where the voice starts/ends in each audio file and splits it into beats (one per sentence),
// proportionally to syllables, snapping every boundary to the quietest moment nearby.
// Output: public/episodes/<ep>/timings.json  { "01": {dur, start, end, beats:[t0,t1,...]} }
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const ep = process.argv[2] ?? 'ep02';
const mod = await import(pathToFileURL(path.join(root, `src/episodes/${ep}.js`)).href);
const data = mod.default;
const dir = path.join(root, 'public/episodes', ep, 'audio');
const SR = 16000, HOP = 160; // 10 ms frames

const syl = (s) => {
  let n = 0;
  for (const w of s.toLowerCase().replace(/[^a-z\s'-]/g, ' ').split(/[\s-]+/).filter(Boolean)) {
    if (/^ha(ha)+$/.test(w)) { n += 5; continue; }
    const g = w.replace(/e$/, '').match(/[aeiouy]+/g);
    n += Math.max(1, g ? g.length : 1);
  }
  const stops = (s.match(/[.!?:]/g) || []).length;
  return n + stops * 0.35;
};

const out = {};
for (const sc of data.scenes) {
  const f = fs.readdirSync(dir).find((x) => x.startsWith(sc.id + '.'));
  if (!f) { console.log('missing audio for scene', sc.id); continue; }
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(dir, f), '-ac', '1', '-ar', String(SR), '-f', 's16le', '-'], {maxBuffer: 1 << 28});
  const pcm = new Int16Array(raw.buffer, raw.byteOffset, Math.floor(raw.length / 2));
  const nf = Math.floor(pcm.length / HOP);
  const e = new Float64Array(nf);
  for (let i = 0; i < nf; i++) { let s = 0; for (let j = 0; j < HOP; j++) { const v = pcm[i * HOP + j] / 32768; s += v * v; } e[i] = Math.sqrt(s / HOP); }
  // smooth (50 ms)
  const sm = e.map((_, i) => { let s = 0, c = 0; for (let k = -2; k <= 2; k++) if (e[i + k] !== undefined) { s += e[i + k]; c++; } return s / c; });
  const peak = [...sm].sort((a, b) => a - b)[Math.floor(nf * 0.95)];
  const thr = peak * 0.08;
  let a = 0; while (a < nf && sm[a] < thr) a++;
  let b = nf - 1; while (b > 0 && sm[b] < thr) b--;
  const start = a / 100, end = (b + 1) / 100;
  // proportional boundaries
  const w = sc.beats.map((x) => syl(x.text));
  const tot = w.reduce((x, y) => x + y, 0);
  let acc = 0; const bounds = [start];
  for (let i = 0; i < w.length - 1; i++) {
    acc += w[i];
    const guess = start + (acc / tot) * (end - start);
    const gi = Math.round(guess * 100), R = 20; // snap within +-200 ms, preferring quiet frames close to the guess
    let best = gi, bv = Infinity;
    for (let k = Math.max(a, gi - R); k <= Math.min(b, gi + R); k++) {
      const cost = sm[k] / peak + 0.35 * Math.pow((k - gi) / R, 2);
      if (cost < bv) { bv = cost; best = k; }
    }
    bounds.push(best / 100);
  }
  bounds.push(end);
  // never let a beat be much shorter than its syllable share (min 55% of it, at least 0.4 s)
  for (let i = 1; i < bounds.length - 1; i++) {
    const exp = (w[i - 1] / tot) * (end - start);
    if (bounds[i] - bounds[i - 1] < Math.max(0.4, exp * 0.55)) bounds[i] = bounds[i - 1] + Math.max(0.4, exp * 0.55);
  }
  for (let i = bounds.length - 2; i >= 1; i--) {
    const exp = (w[i] / tot) * (end - start);
    if (bounds[i + 1] - bounds[i] < Math.max(0.4, exp * 0.55)) bounds[i] = bounds[i + 1] - Math.max(0.4, exp * 0.55);
  }
  out[sc.id] = {file: f, dur: nf / 100, start, end, beats: bounds};
  console.log(sc.id, f, 'dur', (nf / 100).toFixed(2), 'voice', start.toFixed(2), '-', end.toFixed(2), 'beats', bounds.map((x) => x.toFixed(2)).join(' '));
}
fs.writeFileSync(path.join(root, 'public/episodes', ep, 'timings.json'), JSON.stringify(out, null, 1));
