import {SC, TOTAL, DURATION} from '../src/timeline';
for (const [k, v] of Object.entries(SC)) console.log(k, v.start.toFixed(2), v.end.toFixed(2), 'len', v.len.toFixed(2));
console.log('TOTAL', TOTAL.toFixed(3), 'frames', DURATION);
