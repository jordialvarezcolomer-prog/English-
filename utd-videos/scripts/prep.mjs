// Usage: node scripts/prep.mjs [ep01]
// 1) makes the SFX/ambience files in public/shared (ffmpeg, synthesised, no downloads)
// 2) writes public/episodes/<ep>/SCRIPT.txt with one numbered line per scene to paste into the voice generator
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const ep = process.argv[2] ?? 'ep01';
const shared = path.join(root, 'public/shared');
fs.mkdirSync(shared, {recursive: true});

const ff = (name, args) => {
  const out = path.join(shared, name);
  if (fs.existsSync(out)) return;
  execFileSync('ffmpeg', ['-v', 'error', '-y', ...args, out]);
};
ff('crowd.mp3', ['-f', 'lavfi', '-i', 'anoisesrc=color=brown:duration=60:amplitude=0.9', '-af', 'lowpass=f=700,highpass=f=80,tremolo=f=0.4:d=0.4,volume=2.5']);
ff('sfx-roar.mp3', ['-f', 'lavfi', '-i', 'anoisesrc=color=pink:duration=2.5:amplitude=0.9', '-af', 'lowpass=f=1800,highpass=f=200,afade=t=in:d=0.4,afade=t=out:st=1.5:d=1,volume=2']);
ff('sfx-whistle.mp3', ['-f', 'lavfi', '-i', 'sine=f=3100:d=0.9', '-af', 'tremolo=f=28:d=0.7,afade=t=out:st=0.6:d=0.3,volume=0.8']);
ff('sfx-fail.mp3', ['-f', 'lavfi', '-i', 'sine=f=300:d=1.2', '-af', "vibrato=f=6:d=0.5,afade=t=out:st=0.8:d=0.4,volume=0.8"]);

const {episodes} = await import(pathToFileURL(path.join(root, 'src/episodes/index.js')).href);
const data = episodes[ep];
if (!data) throw new Error('unknown episode ' + ep);
const lines = data.scenes.map((s) => `${s.id}\t${s.say}`);
const dir = path.join(root, 'public/episodes', ep);
fs.mkdirSync(path.join(dir, 'audio'), {recursive: true});
fs.writeFileSync(path.join(dir, 'SCRIPT.txt'), lines.join('\n') + '\n');
const md = [`# ${data.title}`, '', 'Paste each **SAY** line into the voice generator, one audio per scene. Save as `01.mp3`, `02.mp3`... in `public/episodes/' + ep + '/audio/`.', '',
  ...data.scenes.flatMap((s) => [`## Scene ${s.id}  ·  tone: ${s.tone ?? 'normal'}`, '', `**SAY:** ${s.say}`, '', `Caption on screen: ${(s.caption ?? '').replace(/\{[a-z]\|([^}]+)\}/g, '$1')}`, ''])].join('\n');
fs.writeFileSync(path.join(dir, 'SCRIPT.md'), md);
const have = fs.readdirSync(path.join(dir, 'audio')).filter((f) => /^\d+\./.test(f)).map((f) => f.split('.')[0]);
const missing = data.scenes.filter((s) => !have.includes(s.id)).map((s) => s.id);
console.log(`${data.title}: ${data.scenes.length} scenes. Audio found: ${have.length}. Missing: ${missing.join(', ') || 'none'}`);
