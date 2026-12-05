// Usage: node scripts/render.mjs ep01 [--still 3]   (renders out/<ep>.mp4 at 1080x1920, 30fps)
import {spawnSync} from 'node:child_process';
import path from 'node:path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const ep = process.argv[2] ?? 'ep01';
const rest = process.argv.slice(3);
const props = JSON.stringify({episode: ep});
const still = rest.indexOf('--still');
const args = still >= 0
  ? ['remotion', 'still', 'src/index.ts', process.env.COMP ?? 'Episode', `out/${ep}-frame${rest[still + 1]}.png`, `--frame=${rest[still + 1]}`, `--props=${props}`]
  : ['remotion', 'render', 'src/index.ts', process.env.COMP ?? 'Episode', `out/${ep}.mp4`, `--props=${props}`, '--concurrency=4', ...rest];
const r = spawnSync('npx', args, {cwd: root, stdio: 'inherit'});
process.exit(r.status ?? 1);
