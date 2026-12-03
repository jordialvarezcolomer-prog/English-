import {BEAT} from './timeline';
export interface Ev {t: number; k: string; g?: number}
const at = (id: string, lt: number) => BEAT[id].start + lt;
export const EVENTS: Ev[] = [];
const E = (id: string, lt: number, k: string, g = 1) => EVENTS.push({t: at(id, lt), k, g});
// pogo landings (the idle bounce is |sin(5.5 t)|) while the pogo Wenger is on camera
const pogoLandings = (id: string) => { const b = BEAT[id]; for (let k = Math.ceil((b.start * 5.5) / Math.PI); (k * Math.PI) / 5.5 < b.start + b.dur - 0.05; k++) EVENTS.push({t: (k * Math.PI) / 5.5, k: 'boing', g: 0.9}); };
E('b11', 0.1, 'creak', 0.9); E('b12', 0.0, 'creak', 1);
pogoLandings('b13');
E('b15', 0.2, 'snore', 1);
E('b16', 0.62, 'kick', 1); E('b17', 0.0, 'thud', 0.8); E('b17', 0.1, 'boing', 1); E('b17', 0.35, 'thud', 0.8);
E('b19', 0.1, 'creak', 0.8); E('b19', 1.0, 'thud', 1.2); E('b19', 1.15, 'groan', 0.8); E('b20', 0.0, 'whistle', 0.9);
E('b21', 1.95, 'kick', 1); E('b22', 0.44, 'thud', 1); E('b23', 0.95, 'net', 1); E('b23', 1.0, 'groan', 1.1);
E('b26', 0.0, 'whistle', 1); E('b26', 0.4, 'groan', 0.7);
E('b27', 1.0, 'thud', 0.6); E('b28', 0.0, 'creak', 1); E('b29', 0.1, 'thud', 1); E('b29', 0.55, 'net', 1); E('b29', 0.6, 'groan', 1);
E('b32', 0.72, 'kick', 1.1); E('b32', 1.3, 'net', 1); E('b32', 1.35, 'cheer', 1.1);
E('b33', 0.3, 'snore', 1);
E('b34', 0.0, 'stampede', 0.8);
[0, 0.35, 0.75, 1.15, 1.5].forEach((l) => E('b35', l, 'boing', 1));
E('b37', 0.0, 'whistle', 1); E('b37', 0.5, 'groan', 0.8); E('b39', 0.1, 'ding', 1);
EVENTS.sort((a, b) => a.t - b.t);
export const BREAKS: [number, number][] = [];
