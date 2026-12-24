import React from 'react';
import {LINES} from '../lib/timeline';
import {back, out} from '../lib/math';

/** split a line into short on-screen phrases and give each word a time slot */
type Word = {w: string; from: number; to: number; key: boolean};
type Chunk = {words: Word[]; from: number; to: number};
const CHUNKS: Chunk[] = LINES.flatMap((l) => {
  const words = l.text.split(' ');
  const weight = words.map((w) => w.length + 2 + (/[.,:?!]$/.test(w) ? 4 : 0));
  const total = weight.reduce((a, b) => a + b, 0);
  const span = (l.to - l.from) * 0.93;
  let acc = 0;
  const timed: Word[] = words.map((w, i) => {
    const from = l.from + (acc / total) * span; acc += weight[i];
    return {w, from, to: l.from + (acc / total) * span, key: l.key.includes(w.replace(/[¿?¡!.,:]/g, ''))};
  });
  const groups: Word[][] = [[]];
  timed.forEach((w, i) => {
    const g = groups[groups.length - 1];
    g.push(w);
    const chars = g.reduce((n, x) => n + x.w.length + 1, 0);
    const rest = timed.length - i - 1;
    if (rest > 1 && (g.length >= 4 || chars >= 22 || (g.length >= 2 && /[.,:?!]$/.test(w.w)))) groups.push([]);
  });
  return groups.map((g, i) => ({words: g, from: g[0].from, to: i === groups.length - 1 ? l.to : groups[i + 1][0].from}));
});

export const KineticSubtitles: React.FC<{t: number}> = ({t}) => {
  const c = CHUNKS.find((x) => t >= x.from && t < x.to);
  if (!c) return null;
  const pop = back(t, c.from, 0.22);
  return (
    <div style={{position: 'absolute', left: 70, width: 890, top: 215, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'flex-start', gap: '10px 14px', transform: `scale(${c.from === 0 ? 1 : 0.86 + 0.14 * pop})`, fontFamily: 'Montserrat', fontWeight: 900, fontSize: 74, lineHeight: 1.12, textTransform: 'uppercase'}}>
      {c.words.map((w, i) => {
        const on = t >= w.from && t < w.to;
        const k = on ? out((t - w.from) / 0.12) : 0;
        return (
          <span key={i} style={{display: 'inline-block', padding: '2px 16px', borderRadius: 20, background: on ? (w.key ? '#ffc93c' : '#0a84ff') : 'transparent', color: on && w.key ? '#0b1020' : w.key ? '#ffd76a' : '#fff', opacity: t >= w.from - 0.05 || c.from === 0 ? 1 : 0.55, transform: `scale(${1 + 0.09 * k}) rotate(${on && w.key ? -2 : 0}deg)`, textShadow: on && w.key ? 'none' : '0 4px 0 #000, 0 0 18px rgba(0,0,0,0.9), 3px 3px 0 #000, -3px -3px 0 #000, 3px -3px 0 #000, -3px 3px 0 #000', boxShadow: on ? '0 8px 24px rgba(0,0,0,0.5)' : 'none'}}>{w.w}</span>
        );
      })}
    </div>
  );
};
