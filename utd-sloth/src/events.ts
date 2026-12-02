import {BEAT} from './timeline';
export interface Ev {t: number; k: string; g?: number}
const at = (id: string, lt: number) => BEAT[id].start + lt;
export const EVENTS: Ev[] = [];
const E = (id: string, lt: number, k: string, g = 1) => EVENTS.push({t: at(id, lt), k, g});
E('b3', 0.15, 'whistle', 1);
E('b4', 0.0, 'whoosh', 0.6);
E('b6', 0.2, 'creak', 0.8);
E('b7', 1.0, 'kick', 1); E('b7', 1.85, 'thud', 1); E('b7', 2.0, 'groan', 0.6);
E('b8', 0.3, 'creak', 1);
E('b9', 1.3, 'whoosh', 0.6); E('b9', 3.35, 'kick', 0.8); E('b9', 4.35, 'thud', 0.6);
E('b11', 1.75, 'kick', 1); E('b12', 0.15, 'thud', 1.1); E('b12', 4.55, 'net', 1); E('b12', 4.6, 'groan', 1);
E('b15', 1.0, 'thud', 0.5); E('b17', 0.45, 'thud', 1); E('b17', 1.65, 'net', 1); E('b17', 1.7, 'groan', 1);
E('b19', 1.15, 'kick', 1); E('b19', 1.95, 'net', 1); E('b19', 2.0, 'cheer', 1);
E('b20', 0.05, 'cheer', 0.8);
E('b21', 0.1, 'chew', 1);
E('b22', 0.0, 'whoosh', 0.7); E('b22', 0.2, 'stampede', 0.7);
E('b23', 0.15, 'yawn', 1);
E('b14', 0.0, 'whistle', 1);
E('b25', 0.0, 'whistle', 1);
E('b27', 0.1, 'ding', 1);
E('b28', 0.0, 'creak', 0.5);
EVENTS.sort((a, b) => a.t - b.t);

// moments where the music drops to bass + pad (slow sloth moments)
export const BREAKS: [number, number][] = [
  [BEAT.b6.start, BEAT.b7.start], [BEAT.b8.start, BEAT.b9.start], [BEAT.b13.start, BEAT.b14.start], [BEAT.b16.start, BEAT.b17.start],
  [BEAT.b21.start, BEAT.b22.start], [BEAT.b23.start, BEAT.b25.start], [BEAT.b26.start, BEAT.b27.start],
];
