import D from './fbsegments.json';
/** word times measured on the final narration (pocketsphinx), seconds */
export const E = {
  damnGame: 1.8, social: 5.9, hookEnd: 8.1,
  dropping: 10.1, stadium: 11.5, bench: 13.9, meanwhile: 14.7, fan: 17.0, cutHair: 18.5, fiveRow: 19.8, eco: 22.4, head: 23.8,
  tunnel: 25.2, hazard: 26.1, shaw: 26.9, grass: 27.3, breeze: 29.4, hamstring: 30.5, sixWeeks: 32.9,
  kickoff: 33.9, eighty: 34.6, tactics: 36.8, sideways: 39.0, backwards: 40.2, lose: 41.0, bruno: 43.1, arms: 44.7, airport: 46.6,
  ninety: 47.8, openGoal: 49.0, twoYards: 49.9, sesko: 51.3, windUp: 51.7, launch: 52.8, orbit: 53.9, stands: 54.8, ratcliffe: 55.7, fires: 57.3, ballBoy: 57.9, pounds: 59.0,
  fullTime: 60.1, defeat: 60.8, press: 62.0, manager: 63.0, relax: 65.6, process: 66.7, comments: 68.2, haircut: 70.7,
};
export const FPS = 30;
export const SEGS = (D as any).segs as {scene: string; start: number; end: number; text: string}[];
export const VOICE_DUR = (D as any).dur as number;
export const END = VOICE_DUR + 1.0;
export const TOTAL = Math.round(END * FPS);
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const c01 = (x: number) => Math.min(1, Math.max(0, x));
export const sm = (u: number) => u * u * (3 - 2 * u);
export const back = (u: number) => { const c = 1.9; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); };
export const kf = (t: number, keys: [number, number][]) => { if (t <= keys[0][0]) return keys[0][1]; for (let i = 0; i < keys.length - 1; i++) { if (t <= keys[i + 1][0]) return lerp(keys[i][1], keys[i + 1][1], sm(c01((t - keys[i][0]) / Math.max(1e-6, keys[i + 1][0] - keys[i][0])))); } return keys[keys.length - 1][1]; };
/** smooth camera track: keys of [time, [px,py,pz, lx,ly,lz, fov]] */
export type CamK = [number, number[]][];
export const camAt = (t: number, keys: CamK): number[] => { if (t <= keys[0][0]) return keys[0][1]; for (let i = 0; i < keys.length - 1; i++) { if (t <= keys[i + 1][0]) { const u = sm(c01((t - keys[i][0]) / Math.max(1e-6, keys[i + 1][0] - keys[i][0]))); return keys[i][1].map((v, j) => lerp(v, keys[i + 1][1][j], u)); } } return keys[keys.length - 1][1]; };
