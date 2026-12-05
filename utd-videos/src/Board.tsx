import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {parseCaption} from './Overlays';
import {FORM} from './episodes/ep02.js';
import {clamp, easeInOut, easeOut, lerp} from './util';

export type BoardTimings = Record<string, {file: string; dur: number; start: number; end: number; beats: number[]}>;
export type BoardProps = {episode: string; data?: any; timings?: BoardTimings; starts?: number[]};

const FONT = 'Anton, Impact, "Arial Narrow", sans-serif';
const W = 960, H = 1380, X0 = 60, Y0 = 440;
const px = (p: number[]) => [p[0] * W, p[1] * H];
const stroke = '0 0 0 #000, 3px 3px 0 #000, -3px 3px 0 #000, 3px -3px 0 #000, -3px -3px 0 #000, 0 5px 8px rgba(0,0,0,.6)';

type Pos = Record<string, number[]>;
const resolveBeats = (beats: any[]) => {
  let form = 'att', vis: string[] | 'all' = 'all';
  return beats.map((b) => {
    if (b.form) form = b.form;
    if (b.vis) vis = b.vis;
    else if (b.popIn === undefined && vis !== 'all' && b.vis === undefined && beats.indexOf(b) > 0) vis = 'all';
    return {...b, form, visR: vis};
  });
};
const startPos = (b: any): Pos => ({...(FORM as any)[b.form], ...(b.pos ?? {})});
const endPos = (b: any): Pos => ({...startPos(b), ...(b.posTo ?? {})});

export const Board: React.FC<BoardProps> = ({episode, data, timings, starts}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!data || !timings || !starts) return null;
  // current scene
  let si = starts.length - 1;
  for (let i = 0; i < starts.length; i++) if (frame >= starts[i]) si = i;
  const sc = data.scenes[si];
  const tm = timings[sc.id];
  const tScene = (frame - starts[si]) / fps; // seconds into the audio file
  const beats = resolveBeats(sc.beats);
  let bi = 0;
  for (let i = 0; i < beats.length; i++) if (tScene >= tm.beats[i] - 0.001 || i === 0) bi = i;
  const b = beats[bi];
  const bt0 = bi === 0 ? 0 : tm.beats[bi];
  const bt1 = bi === beats.length - 1 ? tm.dur : tm.beats[bi + 1];
  const t = tScene - bt0; // time inside beat
  const p = clamp(t / Math.max(0.2, bt1 - bt0));

  // previous beat end positions (for smooth morphs between beats, also across scenes)
  const prev = bi > 0 ? endPos(beats[bi - 1]) : si > 0 ? (() => { const pb = resolveBeats(data.scenes[si - 1].beats); return endPos(pb[pb.length - 1]); })() : startPos(b);
  const s0 = startPos(b), e0 = endPos(b);
  const ids = Object.keys(s0);
  const ent = easeInOut(clamp(t / 0.45));
  const posOf = (id: string) => {
    const a = [lerp(prev[id][0], s0[id][0], ent), lerp(prev[id][1], s0[id][1], ent)];
    let x = a[0], y = a[1];
    if (b.posTo?.[id]) { const k = easeInOut(p); x = lerp(a[0], e0[id][0], k); y = lerp(a[1], e0[id][1], k); }
    const o = b.osc?.[id];
    if (o) { x += Math.sin(t * o[2]) * o[0]; y += Math.sin(t * o[2]) * o[1]; }
    if (b.wobble?.includes(id)) { x += Math.sin(t * 14 + id.charCodeAt(0)) * 0.006; y += Math.cos(t * 11 + id.charCodeAt(1)) * 0.004; }
    return [x, y];
  };
  const P: Pos = Object.fromEntries(ids.map((id) => [id, posOf(id)]));
  const hl: string[] = b.hl ?? [];
  const order = ['GK', 'LCB', 'CCB', 'RCB', 'LWB', 'LCM', 'RCM', 'RWB', 'LW', 'ST', 'RW'];

  const visible = (id: string) => {
    if (b.visR === 'all') return 1;
    if (b.popIn) { const k = order.indexOf(id); return easeOut(clamp((t - 0.2 - k * 0.12) / 0.25)); }
    return (b.visR as string[]).includes(id) ? 1 : 0;
  };

  // ball
  let ball: number[] | null = null;
  if (b.ball) {
    const k = b.ball.loop ? (Math.sin(t * 5) + 1) / 2 : easeInOut(p);
    ball = [lerp(b.ball.from[0], b.ball.to[0], k), lerp(b.ball.from[1], b.ball.to[1], k)];
  }

  const words = b.cap ? parseCaption(b.cap) : [];
  const capPop = easeOut(clamp(t / 0.18));
  const bigPop = b.big ? easeOut(clamp(t / 0.28)) : 0;
  const shake = b.shake ? Math.sin(t * 50) * 4 : 0;

  return (
    <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 30%, #1d2230 0%, #0a0c12 75%)', fontFamily: FONT}}>
      {/* header */}
      <div style={{position: 'absolute', top: 70, left: 0, right: 0, textAlign: 'center', color: '#ffffff88', fontSize: 34, letterSpacing: 8}}>TACTICS FOR IDIOTS</div>
      {/* caption */}
      <div style={{position: 'absolute', left: 60, right: 60, top: 140, height: 270, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontSize: 92, lineHeight: 1.05, textShadow: stroke, transform: `scale(${0.9 + 0.1 * capPop})`, opacity: words.length ? capPop : 0}}>
        <div>{words.map((x, i) => <span key={i} style={{color: x.c, marginRight: 18, display: 'inline-block'}}>{x.w}</span>)}</div>
      </div>

      {/* pitch */}
      <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}} viewBox="0 0 1080 1920">
        <defs>
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          <clipPath id="pitchClip"><rect x={X0} y={Y0} width={W} height={H} rx={26} /></clipPath>
        </defs>
        <g transform={`translate(${shake},0)`}>
          <rect x={X0 - 10} y={Y0 - 10} width={W + 20} height={H + 20} rx={34} fill="#0e1018" />
          <g clipPath="url(#pitchClip)">
            {Array.from({length: 12}, (_, i) => <rect key={i} x={X0} y={Y0 + (H / 12) * i} width={W} height={H / 12} fill={i % 2 ? '#2d8f3a' : '#36a244'} />)}
          </g>
          {/* lines */}
          <g stroke="#ffffffcc" strokeWidth={5} fill="none" transform={`translate(${X0},${Y0})`}>
            <rect x={0} y={0} width={W} height={H} rx={26} />
            <line x1={0} y1={H / 2} x2={W} y2={H / 2} />
            <circle cx={W / 2} cy={H / 2} r={120} />
            <rect x={W * 0.2} y={0} width={W * 0.6} height={H * 0.15} />
            <rect x={W * 0.2} y={H * 0.85} width={W * 0.6} height={H * 0.15} />
            <rect x={W * 0.35} y={0} width={W * 0.3} height={H * 0.055} />
            <rect x={W * 0.35} y={H * 0.945} width={W * 0.3} height={H * 0.055} />
          </g>
          <g transform={`translate(${X0},${Y0})`}>
            {/* triangles */}
            {(b.tri ?? []).map((tr: string[], i: number) => {
              const pts = tr.map((id) => px(P[id]).join(',')).join(' ');
              const a = easeOut(clamp((t - i * 0.15) / 0.25));
              return <polygon key={i} points={pts} fill="#ffd21f" fillOpacity={0.22 * a} stroke="#ffd21f" strokeWidth={6} strokeOpacity={a} strokeLinejoin="round" />;
            })}
            {(b.lines ?? []).map((l: string[], i: number) => {
              const A = px(P[l[0]]), B = px(P[l[1]]);
              return <line key={i} x1={A[0]} y1={A[1]} x2={B[0]} y2={B[1]} stroke="#ffffff" strokeWidth={6} strokeDasharray="14 12" strokeOpacity={0.9} />;
            })}
            {/* arrows */}
            {(b.arrows ?? []).map((a: any, i: number) => {
              const A = px(a.from), B = px(a.to);
              const k = easeOut(clamp((t - 0.1 - i * 0.12) / 0.35));
              const X = lerp(A[0], B[0], k), Y = lerp(A[1], B[1], k);
              const ang = Math.atan2(B[1] - A[1], B[0] - A[0]);
              const hx = 26;
              return (
                <g key={i} opacity={k > 0 ? 1 : 0}>
                  <line x1={A[0]} y1={A[1]} x2={X} y2={Y} stroke={a.c} strokeWidth={10} strokeLinecap="round" />
                  <polygon points={`${X},${Y} ${X - hx * Math.cos(ang - 0.45)},${Y - hx * Math.sin(ang - 0.45)} ${X - hx * Math.cos(ang + 0.45)},${Y - hx * Math.sin(ang + 0.45)}`} fill={a.c} />
                </g>
              );
            })}
            {/* players */}
            {order.map((id) => {
              const v = visible(id);
              if (v <= 0) return null;
              const [x, y] = px(P[id]);
              const on = hl.includes(id);
              const dim = hl.length > 0 && !on;
              const r = (on ? 54 : 45) * (0.6 + 0.4 * v);
              const ring = b.ring?.includes(id);
              const pulse = ring ? 1 + Math.sin(t * 12) * 0.08 : 1;
              const gk = id === 'GK';
              return (
                <g key={id} transform={`translate(${x},${y}) scale(${pulse})`} opacity={(dim ? 0.35 : 1) * v}>
                  {on && <circle r={r + 14} fill="#ffd21f" fillOpacity={0.25} filter="url(#glow)" />}
                  {ring && <circle r={r + 22} fill="none" stroke="#ff3b3b" strokeWidth={8} strokeDasharray="10 8" />}
                  <circle cx={0} cy={6} r={r} fill="#000" opacity={0.3} />
                  <circle r={r} fill={gk ? '#c8e63a' : '#d8161f'} stroke="#fff" strokeWidth={on ? 7 : 5} />
                  <text textAnchor="middle" dy="0.34em" fontSize={on ? 34 : 30} fill={gk ? '#222' : '#fff'} style={{fontFamily: FONT}}>{id}</text>
                </g>
              );
            })}
            {ball && <g transform={`translate(${ball[0] * W},${ball[1] * H})`}><circle r={17} fill="#fff" stroke="#111" strokeWidth={4} /><circle r={6} fill="#111" /></g>}
            {/* labels */}
            {(b.labels ?? []).map((l: any, i: number) => {
              const a = easeOut(clamp((t - 0.15 - i * 0.1) / 0.2));
              return (
                <g key={i} transform={`translate(${l.x * W},${l.y * H}) scale(${0.7 + 0.3 * a})`} opacity={a}>
                  <rect x={-Math.max(90, l.text.length * 14)} y={-30} width={Math.max(180, l.text.length * 28)} height={60} rx={10} fill="#0b0d14" fillOpacity={0.88} stroke={l.c} strokeWidth={4} />
                  <text textAnchor="middle" dy="0.35em" fontSize={34} fill={l.c} style={{fontFamily: FONT, letterSpacing: 1}}>{l.text}</text>
                </g>
              );
            })}
          </g>
        </g>
      </svg>

      {b.big && (
        <div style={{position: 'absolute', left: 0, right: 0, top: 820, textAlign: 'center', fontSize: 330, color: b.big.color, textShadow: stroke, transform: `scale(${0.4 + 0.6 * bigPop})`, opacity: bigPop}}>{b.big.text}</div>
      )}
      {b.flash && <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: clamp(1 - t / 0.3) * 0.7}} />}

      {data.scenes.map((s: any, i: number) => (
        <Sequence key={s.id} from={starts[i]} durationInFrames={Math.ceil(timings[s.id].dur * fps) + 1}>
          <Audio src={staticFile(`episodes/${episode}/audio/${timings[s.id].file}`)} />
        </Sequence>
      ))}
      {data.scenes.flatMap((s: any, i: number) =>
        s.beats.map((bb: any, j: number) => bb.sfx ? (
          <Sequence key={`${s.id}-${j}`} from={starts[i] + Math.round(timings[s.id].beats[j] * fps)} durationInFrames={90}>
            <Audio src={staticFile(`shared/sfx-${bb.sfx}.mp3`)} volume={0.3} />
          </Sequence>
        ) : null),
      )}
    </AbsoluteFill>
  );
};
