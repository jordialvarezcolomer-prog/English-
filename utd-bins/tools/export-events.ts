import fs from 'node:fs';
import {EVENTS} from '../src/sim';
import {SC, ORDER, TOTAL, voiceStart} from '../src/timeline';
const out = {
  total: TOTAL,
  voice: Object.fromEntries(ORDER.map((id) => [id, voiceStart(id)])),
  scenes: Object.fromEntries(ORDER.map((id) => [id, SC[id]])),
  events: EVENTS,
};
fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
console.log('events', EVENTS.length, 'total', TOTAL.toFixed(3));
const kinds: Record<string, number> = {};
EVENTS.forEach((e) => (kinds[e.k] = (kinds[e.k] || 0) + 1));
console.log(kinds);
