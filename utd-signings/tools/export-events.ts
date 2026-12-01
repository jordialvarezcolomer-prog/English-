import fs from 'node:fs';
import {EVENTS} from '../src/sim';
import {SC, ORDER, NTOTAL, nVoiceStart, NSC, unwarp} from '../src/timeline';
const out = {
  total: NTOTAL,
  voice: Object.fromEntries(ORDER.map((id) => [id, nVoiceStart(id)])),
  scenes: Object.fromEntries(ORDER.map((id) => [id, NSC[id]])),
  events: EVENTS.map((e) => ({...e, t: unwarp(e.t)})),
};
fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
console.log('events', EVENTS.length, 'total', NTOTAL.toFixed(3));
const kinds: Record<string, number> = {};
EVENTS.forEach((e) => (kinds[e.k] = (kinds[e.k] || 0) + 1));
console.log(kinds);
