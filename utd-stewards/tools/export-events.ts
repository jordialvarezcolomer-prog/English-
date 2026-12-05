import fs from 'node:fs';
import {EVENTS, BREAKS} from '../src/events';
import {SCENE, ORDER, TOTAL, voiceStart} from '../src/timeline';
fs.writeFileSync(process.argv[2], JSON.stringify({total: TOTAL, voice: Object.fromEntries(ORDER.map((id) => [id, voiceStart(id)])), scenes: Object.fromEntries(ORDER.map((id) => [id, SCENE[id]])), events: EVENTS, breakdowns: BREAKS}, null, 1));
console.log('events', EVENTS.length, 'total', TOTAL.toFixed(3));
