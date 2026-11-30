import React from 'react';
import {AbsoluteFill, Audio, Sequence, random, staticFile, useCurrentFrame} from 'remotion';
import {E, END, FPS, SEGS, TOTAL, back, c01, kf, lerp, sm} from './events';
import {HookScene, BenchScene, FanScene} from './Scenes1';
import {DressScene, ShawScene} from './Scenes2';
import {PassScene, MissScene, VipScene, PressScene, CryScene} from './Scenes3';

export const FB_TOTAL = TOTAL;
/** sidechain-style ducking: music + SFX drop while the narrator speaks */
const duck = (t: number) => { let d = 1; for (const sg of SEGS) { const k = sm(c01((t - (sg.start - 0.12)) / 0.15)) * (1 - sm(c01((t - (sg.end + 0.05)) / 0.25))); d = Math.min(d, 1 - 0.62 * k); } return d; };
const F = 'DejaVu Sans, Arial Black, sans-serif';
const SC: [string, number, number][] = [['hook', 0, 8.3], ['bench', 8.3, 14.7], ['fan', 14.7, 24.3], ['dress', 24.3, 26.3], ['shaw', 26.3, 33.8], ['pass', 33.8, 47.8], ['miss', 47.8, 54.6], ['vip', 54.6, 60.1], ['press', 60.1, 68.2], ['split', 68.2, END]];
const OV = 0.2;   // cross-dissolve + push-in overlap between scenes (s)
const Sc: React.FC<{from: number; to: number; first?: boolean; children: (t: number) => React.ReactNode}> = ({from, to, first, children}) => {
  const f = useCurrentFrame(), st = first ? from : from - OV, t = st + f / FPS, o = first ? 1 : sm(c01((t - st) / OV));
  return <AbsoluteFill style={{opacity: o, transform: `scale(${1 + 0.06 * (1 - o)})`}}>{children(t)}</AbsoluteFill>;
};
/* ---------- overlays (DOM) ---------- */
const Pill: React.FC<{text: string; sub?: string; color?: string; fg?: string; x?: number; y: number; at: number; t: number; dur?: number; size?: number; rot?: number}> = ({text, sub, color = '#FFE23A', fg = '#111', y, at, t, dur = 99, size = 54, rot = -2}) => {
  const lt = t - at; if (lt < 0 || lt > dur) return null;
  const k = lt < 0.3 ? back(lt / 0.3) : 1, o = lt > dur - 0.25 ? (dur - lt) / 0.25 : 1;
  return <div style={{position: 'absolute', left: 0, width: 1080, top: y, display: 'flex', justifyContent: 'center', opacity: o, transform: `scale(${k}) rotate(${rot}deg)`}}><div style={{background: color, color: fg, border: '6px solid #111', borderRadius: 26, padding: '10px 30px', fontFamily: F, fontWeight: 900, fontSize: size, textAlign: 'center', lineHeight: 1.05, maxWidth: 960, boxShadow: '0 8px 0 rgba(0,0,0,.35)'}}>{text}{sub && <div style={{fontSize: size * 0.5, marginTop: 4}}>{sub}</div>}</div></div>;
};
const Losses: React.FC<{t: number}> = ({t}) => {
  if (t < E.dropping - 0.2 || t > 14.7) return null;
  const seq = ['L', 'D', 'L', 'L', 'D'];
  return <div style={{position: 'absolute', left: 0, width: 1080, top: 940, display: 'flex', justifyContent: 'center', gap: 16, transform: 'rotate(-2deg)'}}>
    {seq.map((c, i) => { const at = E.dropping + i * 0.5, lt = t - at; if (lt < 0) return null; const k = lt < 0.25 ? back(lt / 0.25) : 1; return <div key={i} style={{width: 128, height: 128, borderRadius: 24, border: '6px solid #111', background: c === 'L' ? '#E8142C' : '#9A9AA2', color: '#fff', fontFamily: F, fontWeight: 900, fontSize: 90, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${k}) rotateX(${(1 - k) * 90}deg)`}}>{c}</div>; })}
  </div>;
};
const Monitor: React.FC<{t: number}> = ({t}) => {
  if (t < E.hamstring + 0.1 || t > 33.8) return null;
  const k = sm(c01((t - E.hamstring - 0.1) / 0.3)), ph = (t - E.hamstring) * 2.0;
  const pts = Array.from({length: 120}).map((_, i) => { const x = i / 119, tt = ((x * 3 + ph) % 1); const y = tt < 0.1 ? 0 : tt < 0.14 ? -0.2 : tt < 0.2 ? 1 : tt < 0.25 ? -0.6 : 0; return `${40 + x * 880},${90 - y * 60}`; }).join(' ');
  return <div style={{position: 'absolute', left: 60, width: 960, top: 900, height: 190, opacity: k, background: '#06140B', border: '8px solid #111', borderRadius: 28, boxShadow: '0 0 40px rgba(60,255,106,.4)'}}>
    <svg width={960} height={190} style={{position: 'absolute', left: 0, top: 0}}><polyline points={pts} fill="none" stroke="#3CFF6A" strokeWidth={7} strokeLinejoin="round" /><text x={36} y={176} fontFamily={F} fontWeight={900} fontSize={30} fill="#3CFF6A">♥ {Math.round(60 + 50 * Math.abs(Math.sin(t * 4)))}</text></svg>
  </div>;
};
const Counter: React.FC<{t: number}> = ({t}) => {
  if (t < 34.4 || t > 47.8) return null;
  const n = Math.round(842 * sm(c01((t - 34.4) / 6.6))), k = back(c01((t - 34.4) / 0.3));
  return <div style={{position: 'absolute', left: 0, width: 1080, top: 950, display: 'flex', justifyContent: 'center', transform: `scale(${k})`}}><div style={{background: '#111', border: '6px solid #FFE23A', borderRadius: 26, padding: '12px 28px', fontFamily: F, fontWeight: 900, fontSize: 50, color: '#FFE23A', textAlign: 'center', lineHeight: 1.1}}>{n} SIDEWAYS PASSES<div style={{color: '#FF4B4B', fontSize: 46}}>0 SHOTS ON TARGET</div></div></div>;
};
const Bubble: React.FC<{t: number}> = ({t}) => {
  if (t < E.arms - 0.2 || t > E.airport + 0.9) return null;
  const k = back(c01((t - E.arms + 0.2) / 0.3));
  return <div style={{position: 'absolute', left: 80, top: 640, transform: `scale(${k}) rotate(${-4 + Math.sin(t * 10) * 2}deg)`}}><div style={{background: '#fff', border: '6px solid #111', borderRadius: 34, padding: '10px 26px', fontFamily: F, fontWeight: 900, fontSize: 46, color: '#C8102E'}}>"REF, THAT'S A FOUL!"</div></div>;
};
const Subs: React.FC<{t: number}> = ({t}) => {
  const i = SEGS.findIndex((x) => t >= x.start - 0.03 && t <= x.end + 0.12);
  if (i < 0) return null;
  const sg = SEGS[i], words = sg.text.split(/\s+/), n = words.length, k = Math.ceil(n / 3), size = Math.ceil(n / k), chunks: string[][] = [];
  for (let j = 0; j < n; j += size) chunks.push(words.slice(j, j + size));
  const tot = chunks.reduce((a, c) => a + c.join(' ').length + 1, 0); let tt = sg.start; const cards: {t0: number; t1: number; w: {w: string; a: number}[]}[] = [];
  for (const c of chunks) { const d = ((sg.end - sg.start) * (c.join(' ').length + 1)) / tot, L = c.reduce((a, x) => a + x.length + 1, 0); let acc = tt; cards.push({t0: tt, t1: tt + d, w: c.map((x) => { const st = acc; acc += (d * (x.length + 1)) / L; return {w: x, a: st}; })}); tt += d; }
  const card = cards.find((c) => t >= c.t0 && t < c.t1 + 0.04) ?? cards[cards.length - 1];
  return (
    <div style={{position: 'absolute', left: 40, width: 1000, top: 1215, display: 'flex', justifyContent: 'center', flexWrap: 'wrap', gap: '2px 34px', textAlign: 'center'}}>
      {card.w.map((x, j) => { const act = t >= x.a - 0.02; return <span key={j} style={{fontFamily: F, fontWeight: 900, fontSize: 70, color: act ? '#FFE23A' : '#fff', WebkitTextStroke: '9px #111', paintOrder: 'stroke fill', textShadow: '0 6px 0 rgba(0,0,0,.45)', transform: act ? 'scale(1.06)' : 'scale(1)'}}>{x.w}</span>; })}
    </div>
  );
};
const Flash: React.FC<{t: number}> = ({t}) => {
  let v = 0;
  
  if (t > 61.5 && t < 70.5) { const x = Math.floor(t * 9); if (random(`fl${x}`) > 0.7) v = Math.max(v, 0.28 * (1 - ((t * 9) % 1))); }
  if (t >= E.fires && t < E.fires + 0.15) v = Math.max(v, 0.5 * (1 - (t - E.fires) / 0.15));
  if (t >= 2.4 && t < 2.55) v = Math.max(v, 0.6);
  return <AbsoluteFill style={{background: '#fff', opacity: v, pointerEvents: 'none'}} />;
};
const Overlays: React.FC<{t: number}> = ({t}) => {
  const shake = (t >= E.fires && t < E.fires + 0.4) || (t >= 52.6 && t < 52.9) ? Math.sin(t * 90) * 10 : 0;
  return (
    <AbsoluteFill style={{transform: `translate(${shake}px, ${shake * 0.6}px)`}}>
      <Losses t={t} />
      <Pill t={t} at={E.fiveRow} dur={4.4} y={900} text="DAY 400+ WITHOUT" sub="5 WINS IN A ROW" color="#FFF8E1" fg="#C8102E" size={52} rot={2} />
      <Pill t={t} at={E.eco} dur={2.2} y={1040} text="HAIR: +1 FOOT" color="#7BE06B" size={50} rot={-3} />
      <Pill t={t} at={E.hazard} dur={3.2} y={900} text="TUNNEL HAZARD LEVEL: MAX" color="#FF8A3D" size={46} rot={-2} />
      <Monitor t={t} />
      <Pill t={t} at={E.sixWeeks} dur={1.0} y={880} text="INJURED: 6 WEEKS" color="#FF3B30" fg="#fff" size={64} rot={-3} />
      <Counter t={t} />
      <Bubble t={t} />
      <Pill t={t} at={E.openGoal + 0.5} dur={3.5} y={950} text="xG: 0.99" color="#2D6CDF" fg="#fff" size={56} rot={2} />
      <Pill t={t} at={E.orbit} dur={3.4} y={950} text="xG: 0.99  •  RESULT: ORBIT" color="#FFE23A" size={48} rot={-2} />
      <Pill t={t} at={E.fires} dur={1.7} y={880} text="FIRED" color="#E8142C" fg="#fff" size={150} rot={-6} />
      <Pill t={t} at={E.pounds} dur={0.9} y={1000} text="£40 SAVED" color="#7BE06B" size={60} rot={3} />
      <Pill t={t} at={E.defeat} dur={1.9} y={930} text="FULL TIME: DEFEAT" color="#111" fg="#FF4B4B" size={56} rot={-2} />
      <Pill t={t} at={E.process} dur={2.0} y={950} text={'"IT\'S A PROCESS"'} color="#FFFFFF" size={62} rot={-3} />
      {t >= 68.2 && (
        <div style={{position: 'absolute', left: 0, width: 1080, top: 790, display: 'flex', justifyContent: 'center', transform: `scale(${back(c01((t - 68.2) / 0.4))}) rotate(-2deg)`}}>
          <div style={{background: '#FFE23A', border: '8px solid #111', borderRadius: 30, padding: '14px 36px', fontFamily: F, fontWeight: 900, fontSize: 64, color: '#111', textAlign: 'center', lineHeight: 1.05, boxShadow: '0 10px 0 rgba(0,0,0,.4)'}}>WILL HE EVER GET<br />A HAIRCUT?<div style={{fontSize: 52, color: '#C8102E', marginTop: 6}}>COMMENT BELOW!</div></div>
        </div>
      )}
      <Subs t={t} />
    </AbsoluteFill>
  );
};
export const FootballSatire: React.FC = () => {
  const f = useCurrentFrame(), t = f / FPS;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {SC.map(([id, a, b]) => {
        const first = id === 'hook', from = Math.round((first ? a : a - OV) * FPS), len = Math.round(b * FPS) - from + (id === 'split' ? 40 : 0);
        return (
          <Sequence key={id} from={from} durationInFrames={Math.max(1, len)}>
            <Sc from={a} to={b} first={first}>{(tt) => id === 'hook' ? <HookScene t={tt} /> : id === 'bench' ? <BenchScene t={tt} /> : id === 'fan' ? <FanScene t={tt} /> : id === 'dress' ? <DressScene t={tt} /> : id === 'shaw' ? <ShawScene t={tt} /> : id === 'pass' ? <PassScene t={tt} /> : id === 'miss' ? <MissScene t={tt} /> : id === 'vip' ? <VipScene t={tt} /> : id === 'press' ? <PressScene t={tt} /> : (
              <AbsoluteFill><div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 960, overflow: 'hidden'}}><PressScene t={tt} w={1080} h={960} split /></div><div style={{position: 'absolute', left: 0, top: 960, width: 1080, height: 960, overflow: 'hidden'}}><CryScene t={tt} /></div><div style={{position: 'absolute', left: 0, top: 952, width: 1080, height: 16, background: '#FFE23A'}} /></AbsoluteFill>
            )}</Sc>
          </Sequence>
        );
      })}
      <Flash t={t} />
      <Overlays t={t} />
      <Audio src={staticFile('audio/fb_voice.wav')} volume={1} />
      <Audio src={staticFile('audio/fb_sfx.wav')} volume={(fr) => 0.42 * duck(fr / FPS)} />
      <Audio src={staticFile('audio/fb_music.wav')} volume={(fr) => 0.3 * duck(fr / FPS)} />
    </AbsoluteFill>
  );
};
