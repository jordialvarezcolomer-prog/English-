import React from 'react';
import * as THREE from 'three';
import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/700.css';
import '@fontsource/barlow-condensed/800.css';
import {FrameState, OWN_GOAL_T, SHOT_COUNT_AT, T3, T5, BIN5, HERO_BIN, U4} from './sim';
import {SC, rc, NLINES, W, H, clamp, sstep, easeOutBack, easeOutCubic, V3} from './timeline';

const FONT = '"Barlow Condensed", "Arial Narrow", sans-serif';
const YEL = '#ffe62e';
const BLUE = '#3b95ff';
const RED = '#ff3b3b';

const camObj = new THREE.PerspectiveCamera(50, W / H, 0.2, 400);
const v3 = new THREE.Vector3();
export function project(S: FrameState, p: V3): {x: number; y: number; vis: boolean} {
  camObj.fov = S.cam.fov;
  camObj.position.set(...S.cam.p);
  camObj.lookAt(...S.cam.l);
  camObj.updateProjectionMatrix();
  camObj.updateMatrixWorld();
  v3.set(p[0], p[1], p[2]).project(camObj);
  return {x: (v3.x * 0.5 + 0.5) * W, y: (-v3.y * 0.5 + 0.5) * H, vis: v3.z < 1 && v3.z > -1};
}

// appear/disappear envelope
const env = (t: number, t0: number, t1: number, inD = 0.3, outD = 0.25) => ({
  i: clamp((t - t0) / inD),
  o: 1 - sstep(t1 - outD, t1, t),
  on: t >= t0 && t <= t1,
});

// ------------------------------------------------------------------ pieces
const Caption: React.FC<{t: number; t0: number; t1: number; parts: {s: string; c?: string}[]; top?: number}> = ({t, t0, t1, parts, top = 222}) => {
  const e = env(t, t0, t1, 0.38, 0.22);
  if (!e.on) return null;
  const k = easeOutCubic(e.i);
  return (
    <div style={{position: 'absolute', left: 56, top, opacity: e.o, transform: `translateX(${(1 - k) * -60}px)`}}>
      <div style={{overflow: 'hidden', clipPath: `inset(0 ${(1 - k) * 100}% 0 0)`, whiteSpace: 'nowrap'}}>
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 84, lineHeight: 0.95, letterSpacing: '0.01em', textTransform: 'uppercase', color: '#fff', textShadow: '0 4px 18px rgba(0,0,0,0.6)'}}>
          {parts.map((p, i) => (
            <span key={i} style={{color: p.c ?? '#fff'}}>{p.s}</span>
          ))}
        </div>
      </div>
      <div style={{marginTop: 12, height: 6, width: 600 * k, background: 'linear-gradient(90deg,#ffe62e 0 34%, rgba(255,255,255,0.75) 34% 100%)', opacity: 0.95}} />
      <div style={{marginTop: 4, height: 2, width: 600 * k, background: 'rgba(255,255,255,0.22)'}} />
    </div>
  );
};

const Chip: React.FC<{S: FrameState; at: V3; dx: number; dy: number; abs?: {x: number; y: number}; t0: number; t1: number; text: string; sub?: string; color?: string; size?: number; leader?: boolean}> = ({S, at, dx, dy, t0, t1, text, sub, color = YEL, size = 42, leader = true, abs}) => {
  const e = env(S.st, t0, t1, 0.35, 0.2);
  if (!e.on) return null;
  const p = abs ? {x: abs.x, y: abs.y, vis: true} : project(S, at);
  if (!p.vis) return null;
  const k = easeOutBack(e.i);
  const cx = Math.min(W - 70, Math.max(70, p.x + dx)), cy = p.y + dy;
  return (
    <>
      {leader ? (
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: e.o * e.i, pointerEvents: 'none'}}>
          <line x1={p.x} y1={p.y} x2={cx} y2={cy} stroke={color} strokeWidth={3} />
          <circle cx={p.x} cy={p.y} r={9} fill="none" stroke={color} strokeWidth={3} />
          <circle cx={p.x} cy={p.y} r={3.5} fill={color} />
        </svg>
      ) : null}
      <div style={{position: 'absolute', left: cx, top: cy, transform: `translate(-50%,-50%) scale(${k})`, opacity: e.o}}>
        <div style={{display: 'flex', alignItems: 'stretch', background: 'rgba(6,10,16,0.86)', border: '1.5px solid rgba(255,255,255,0.16)', borderRadius: 8, overflow: 'hidden', boxShadow: '0 10px 30px rgba(0,0,0,0.5)'}}>
          <div style={{width: 10, background: color}} />
          <div style={{padding: '8px 22px 9px 18px'}}>
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: size, lineHeight: 1, color: '#fff', letterSpacing: '0.04em', textTransform: 'uppercase', whiteSpace: 'nowrap'}}>{text}</div>
            {sub ? <div style={{fontFamily: FONT, fontWeight: 600, fontSize: size * 0.5, lineHeight: 1.2, color, letterSpacing: '0.16em', textTransform: 'uppercase', marginTop: 3, whiteSpace: 'nowrap'}}>{sub}</div> : null}
          </div>
        </div>
      </div>
    </>
  );
};

const Kinetic: React.FC<{S: FrameState; at: V3; t0: number; text: string; dx?: number; dy?: number; rot?: number}> = ({S, at, t0, text, dx = 0, dy = 0, rot = -6}) => {
  const dt = S.st - t0;
  if (dt < 0 || dt > 0.95) return null;
  const p = project(S, at);
  if (!p.vis) return null;
  const k = easeOutBack(dt / 0.18);
  const o = 1 - sstep(0.6, 0.95, dt);
  return (
    <div style={{position: 'absolute', left: p.x + dx, top: p.y + dy, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${k})`, opacity: o}}>
      <div style={{background: YEL, color: '#0a0c10', fontFamily: FONT, fontWeight: 800, fontSize: 92, lineHeight: 1, padding: '2px 22px 6px', letterSpacing: '0.02em', transform: 'skewX(-8deg)', boxShadow: '0 12px 40px rgba(0,0,0,0.55)'}}>{text}</div>
    </div>
  );
};

const Scoreboard: React.FC<{score: [number, number]; clock: string; t: number}> = ({score, clock, t}) => {
  const sc = (n: number) => <span style={{display: 'inline-block', minWidth: 22, textAlign: 'center'}}>{n}</span>;
  return (
    <div style={{position: 'absolute', left: 56, top: 116, display: 'flex', alignItems: 'stretch', background: 'rgba(6,10,16,0.82)', border: '1.5px solid rgba(255,255,255,0.18)', borderRadius: 40, height: 64, overflow: 'hidden', boxShadow: '0 8px 26px rgba(0,0,0,0.45)'}}>
      <div style={{width: 12, background: '#d4141b', margin: 0}} />
      <div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '0 26px 0 18px', fontFamily: FONT, fontWeight: 700, fontSize: 38, color: '#fff', letterSpacing: '0.06em'}}>
        <span>MUN</span>
        <span style={{color: YEL}}>{sc(score[0])}</span>
        <span style={{opacity: 0.6}}>-</span>
        <span style={{color: YEL}}>{sc(score[1])}</span>
        <span>GUL</span>
        <span style={{opacity: 0.5, fontSize: 30}}>•</span>
        <span style={{color: '#cfd8e6', minWidth: 54}}>{clock}</span>
      </div>
    </div>
  );
};

const Stat: React.FC<{S: FrameState; shots: number; on: number}> = ({shots, on}) => (
  <div style={{position: 'absolute', left: 56, top: 356, display: 'flex', alignItems: 'center', gap: 0, background: 'rgba(6,10,16,0.86)', border: '1.5px solid rgba(255,255,255,0.16)', borderRadius: 10, fontFamily: FONT, fontWeight: 800, color: '#fff', overflow: 'hidden'}}>
    <div style={{padding: '8px 22px', display: 'flex', alignItems: 'baseline', gap: 12}}>
      <span style={{fontSize: 30, letterSpacing: '0.12em', fontWeight: 600, color: '#b9c4d6'}}>SHOTS</span>
      <span style={{fontSize: 62, minWidth: 64, textAlign: 'right', color: YEL, fontVariantNumeric: 'tabular-nums'}}>{shots}</span>
    </div>
    <div style={{width: 2, alignSelf: 'stretch', background: 'rgba(255,255,255,0.22)'}} />
    <div style={{padding: '8px 22px', display: 'flex', alignItems: 'baseline', gap: 12}}>
      <span style={{fontSize: 30, letterSpacing: '0.12em', fontWeight: 600, color: '#b9c4d6'}}>ON TARGET</span>
      <span style={{fontSize: 62, color: RED, fontVariantNumeric: 'tabular-nums'}}>{on}</span>
    </div>
  </div>
);

const chunkWords = (text: string, max = 27): string[] => {
  const words = text.split(/\s+/);
  const out: string[] = [];
  let cur = '';
  for (const w of words) {
    if (cur && (cur + ' ' + w).length > max) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w;
  }
  if (cur) out.push(cur);
  return out;
};
const CHUNKS = NLINES.map((l) => {
  const ch = chunkWords(l.text);
  const tot = ch.reduce((n, c) => n + c.length + 1, 0);
  let acc = 0;
  return ch.map((c) => {
    const s0 = l.start + ((l.end - l.start) * acc) / tot;
    acc += c.length + 1;
    return {text: c, start: s0, end: l.start + ((l.end - l.start) * acc) / tot};
  });
}).flat();
const Subtitle: React.FC<{t: number}> = ({t}) => {
  // always exactly one line: the sentence is shown in short word chunks, in sync with the voice
  let C = CHUNKS.find((c) => t >= c.start - 0.01 && t < c.end);
  if (!C) C = CHUNKS.find((c) => t >= c.end && t < c.end + 0.12);
  if (!C) return null;
  return (
    <div style={{position: 'absolute', left: 30, right: 30, top: 1395, textAlign: 'center', whiteSpace: 'nowrap'}}>
      <span style={{fontFamily: FONT, fontWeight: 800, fontSize: 84, lineHeight: 1.05, color: '#fff', textShadow: '0 4px 18px rgba(0,0,0,0.95), 0 0 4px rgba(0,0,0,0.85)', letterSpacing: '0.01em', textTransform: 'uppercase'}}>{C.text}</span>
    </div>
  );
};

// ------------------------------------------------------------------ main HUD
export const Hud: React.FC<{S: FrameState; tNew: number}> = ({S, tNew}) => {
  const t = S.t;
  const st = S.st;
  const sid = S.sid;
  const parts: React.ReactNode[] = [];

  // --- clock & score
  let clock = "0'";
  let score: [number, number] = [0, 0];
  if (sid === 's3') clock = `${Math.min(31, 1 + Math.floor(st * 2.2))}'`;
  if (sid === 's4') clock = "62'";
  if (sid === 's5') clock = st < 0.45 ? "88'" : "89'";
  if (sid === 's6') clock = 'FT';
  if (sid === 's5' || sid === 's6') if (t >= OWN_GOAL_T) score = [0, 1];
  if (sid === 's2' || sid === 's1') clock = "0'";

  // --- captions (top-left)
  const cap = (t0: number, t1: number, p: {s: string; c?: string}[], key: string) => (
    <Caption key={key} t={st} t0={t0} t1={t1} parts={p} />
  );
  const sl = SC[sid].len;
  if (sid === 's1') {
    parts.push(cap(0.2, 4.8, [{s: 'THE '}, {s: 'SIMULATION', c: YEL}], 'a'));
    parts.push(cap(4.95, 7.8, [{s: '11 PLAYERS '}, {s: '• 11 SEAGULLS', c: YEL}], 'b'));
    parts.push(cap(7.9, sl, [{s: 'ZERO '}, {s: 'RESPECT', c: YEL}], 'c'));
  }
  if (sid === 's2') {
    parts.push(cap(0.2, 2.95, [{s: 'THE '}, {s: 'PREDICTION', c: YEL}], 'a'));
    parts.push(cap(3.0, sl, [{s: 'ONE GULL '}, {s: 'DISAGREES', c: YEL}], 'b'));
  }
  if (sid === 's3') {
    parts.push(cap(0.1, 2.7, [{s: 'THE '}, {s: 'KICK-OFF', c: YEL}], 'a'));
    parts.push(cap(2.75, sl, [{s: '30 SHOTS '}, {s: '• 0 ON TARGET', c: YEL}], 'b'));
  }
  if (sid === 's4') parts.push(cap(0.1, sl, [{s: 'DEFENSIVE '}, {s: 'LINE', c: YEL}], 'a'));
  if (sid === 's5') {
    parts.push(cap(0.1, 9.45, [{s: '89TH '}, {s: 'MINUTE', c: YEL}], 'a'));
    parts.push(cap(9.5, sl, [{s: 'OWN '}, {s: 'GOAL', c: RED}], 'b'));
  }
  if (sid === 's6') parts.push(cap(0.1, sl - 0.9, [{s: 'FULL '}, {s: 'TIME', c: YEL}], 'a'));

  // --- S1 callouts
  if (sid === 's1') {
    const bin: V3 = [2.6, 1.7, 6];
    const t0 = rc('s1', 4).start;
    parts.push(<Chip key="c1" S={S} at={bin} dx={190} dy={-170} t0={t0 + 0.15} t1={SC.s1.len} text="NO TACTICS" color={RED} />);
    parts.push(<Chip key="c2" S={S} at={bin} dx={-250} dy={-40} t0={t0 + 0.7} t1={SC.s1.len} text="NO MANAGER" color={BLUE} />);
    parts.push(<Chip key="c3" S={S} at={bin} dx={210} dy={120} t0={t0 + 2.0} t1={SC.s1.len} text="NO RESPECT" color={YEL} />);
    parts.push(<Chip key="u1" S={S} at={[0, 0, 0]} abs={{x: 540, y: 1170}} dx={0} dy={0} t0={5.1} t1={6.55} text="11 UNITED" sub="RED • READY" color={RED} leader={false} size={56} />);
    parts.push(<Chip key="u2" S={S} at={[0, 0, 0]} abs={{x: 540, y: 1170}} dx={0} dy={0} t0={6.7} t1={7.5} text="11 SEAGULLS" sub="FEATHERS • NO TACTICS" color={BLUE} leader={false} size={56} />);
  }
  // --- S2
  if (sid === 's2') {
    const e = env(st, 0.25, 3.0, 0.2, 0.3);
    if (e.on) {
      const flick = st < 0.9 ? (Math.floor(st * 14) % 2 === 0 ? 1 : 0.35) : 1;
      const k = easeOutBack(e.i);
      parts.push(
        <div key="big" style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', opacity: e.o * flick, transform: `scale(${0.8 + 0.2 * k})`}}>
          <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 330, lineHeight: 0.9, color: '#fff', textShadow: '0 10px 50px rgba(0,0,0,0.75)', letterSpacing: '0.01em'}}>
            10<span style={{display: 'inline-block', width: 96, height: 26, background: YEL, margin: '0 34px', verticalAlign: 'middle', transform: 'translateY(-12px)'}} />0
          </div>
          <div style={{margin: '14px auto 0', height: 5, width: 640 * e.i, background: YEL}} />
          <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 74, letterSpacing: '0.34em', color: '#fff', marginTop: 16, textShadow: '0 4px 20px rgba(0,0,0,0.8)'}}>BY HALF-TIME</div>
        </div>,
      );
    }
    parts.push(<Chip key="fl" S={S} at={[2.3, 1.95, 16]} dx={-60} dy={-210} t0={4.6} t1={SC.s2.len} text="FUTURE LEGEND?" sub="SPOTTED A CHIP" color={BLUE} size={50} />);
  }
  // --- S3
  if (sid === 's3') {
    const shots = SHOT_COUNT_AT(st);
    if (st > 2.75) parts.push(<Stat key="stat" S={S} shots={shots} on={0} />);
    parts.push(<Kinetic key="k1" S={S} at={[0.1, 1.1, 50.4]} t0={T3.h1 + 0.02} text="SQUAWK!" dx={-60} dy={-260} />);
    parts.push(<Chip key="o1" S={S} at={[0, 3.0, 50]} dx={150} dy={-430} t0={T3.h1 + 0.25} t1={T3.h1 + 1.2} text="STOLEN MID-AIR" color={RED} size={40} />);
    parts.push(<Chip key="o2" S={S} at={[6.9, 3.2, 47.5]} dx={-110} dy={-330} t0={T3.h2 + 0.1} t1={T3.h2 + 1.1} text="PECKED OFF" color={RED} size={40} />);
    parts.push(<Chip key="o3" S={S} at={[-6.9, 3.6, 47.3]} dx={0} dy={-260} t0={T3.k3 + 0.55} t1={T3.k3 + 0.95} text="CAUGHT IN THE BEAK" color={RED} size={40} />);
    parts.push(<Chip key="o4" S={S} at={[6.9, 3.2, 44]} dx={-150} dy={-300} t0={T3.k4 + 0.35} t1={T3.k4 + 0.95} text="ALREADY THERE" color={RED} size={40} />);
    parts.push(<Chip key="o5" S={S} at={[-3, 11, 66]} dx={0} dy={-100} t0={T3.k5 + 1.15} t1={T3.k5 + 1.95} text="ROW Z" color={RED} size={40} />);
    // big final tally
    const e = env(st, 11.7, sl, 0.35, 0.01);
    if (e.on) {
      const k = easeOutBack(e.i);
      parts.push(
        <div key="tally" style={{position: 'absolute', left: 56, top: 930, transform: `scale(${0.85 + 0.15 * k})`, transformOrigin: 'left top', opacity: e.i}}>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 22, fontFamily: FONT, fontWeight: 800, color: '#fff', textShadow: '0 6px 30px rgba(0,0,0,0.8)'}}>
            <span style={{fontSize: 230, lineHeight: 0.9, color: YEL}}>30</span>
            <span style={{fontSize: 74, letterSpacing: '0.12em'}}>SHOTS</span>
          </div>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 22, fontFamily: FONT, fontWeight: 800, color: '#fff', marginTop: -8, textShadow: '0 6px 30px rgba(0,0,0,0.8)'}}>
            <span style={{fontSize: 230, lineHeight: 0.9, color: RED}}>0</span>
            <span style={{fontSize: 74, letterSpacing: '0.12em'}}>ON TARGET</span>
          </div>
        </div>,
      );
    }
  }
  // --- S4
  if (sid === 's4') {
    parts.push(<Chip key="pl" S={S} at={[9.4, 0.9, 47.5]} dx={-60} dy={-300} t0={2.9} t1={4.75} text="PERFECT LINE" sub="0.0M DEVIATION" color={BLUE} size={52} />);
    parts.push(<Chip key="cm" S={S} at={[0, 2.2, -13]} dx={0} dy={-380} t0={7.7} t1={SC.s4.len} text="0 COMMUNICATION" color={YEL} size={46} />);
    parts.push(<Chip key="oo" S={S} at={[11, 0.5, -12.9]} dx={-230} dy={260} t0={9.7} t1={SC.s4.len} text="7M OUT OF LINE" sub="UNITED BACK FOUR" color={RED} size={58} />);
  }
  // --- S5
  if (sid === 's5') {
    const e = env(st, 0.12, 2.0, 0.2, 0.35);
    if (e.on) {
      const pulse = 1 + 0.035 * Math.sin(st * 9);
      parts.push(
        <div key="89" style={{position: 'absolute', left: 0, right: 0, top: 520, textAlign: 'center', opacity: e.o * easeOutCubic(e.i), transform: `scale(${pulse * (0.9 + 0.1 * easeOutBack(e.i))})`}}>
          <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 360, lineHeight: 0.9, color: '#fff', textShadow: '0 10px 60px rgba(0,0,0,0.8)'}}>89<span style={{color: YEL}}>'</span></div>
          <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 60, letterSpacing: '0.34em', color: '#cfd8e6', marginTop: 4}}>STILL 0 - 0</div>
        </div>,
      );
    }
    parts.push(<Chip key="gk" S={S} at={[0.1, 2.4, -47.5]} dx={110} dy={-230} t0={0.9} t1={2.45} text="UNITED GK" sub="CLEARING THE BALL" color={BLUE} size={44} />);
    parts.push(<Chip key="sb" S={S} at={[BIN5[0], 1.9, BIN5[2]]} dx={-70} dy={-280} t0={5.6} t1={7.25} text="STRIKER GULL" sub="0 TOUCHES • 1 CHANCE" color={YEL} size={44} />);
    parts.push(<Kinetic key="k5" S={S} at={[BIN5[0], 1.3, BIN5[2]]} t0={T5.clang + 0.01} text="SQUAWK!" dx={80} dy={-170} rot={5} />);
    const og = env(st, 9.55, sl, 0.25, 0.01);
    if (og.on) {
      const k = easeOutBack((st - 9.55) / 0.25);
      parts.push(
        <div key="og" style={{position: 'absolute', left: 0, right: 0, top: 620, textAlign: 'center', transform: `scale(${clamp(k, 0, 1.2)}) rotate(-3deg)`}}>
          <div style={{display: 'inline-block', background: RED, color: '#fff', fontFamily: FONT, fontWeight: 800, fontSize: 210, lineHeight: 1, padding: '2px 46px 10px', letterSpacing: '0.02em', transform: 'skewX(-6deg)', boxShadow: '0 20px 70px rgba(0,0,0,0.6)'}}>OWN GOAL</div>
        </div>,
      );
    }
  }
  // --- S6
  if (sid === 's6') {
    const l2 = rc('s6', 1).start;
    const e = env(st, l2 + 0.05, sl - 0.9, 0.3, 0.2);
    if (e.on) {
      const k = easeOutBack(e.i);
      parts.push(
        <div key="ft" style={{position: 'absolute', left: 0, right: 0, top: 720, display: 'flex', justifyContent: 'center', opacity: e.o, transform: `scale(${0.85 + 0.15 * k})`}}>
          <div style={{display: 'flex', alignItems: 'stretch', background: 'rgba(6,10,16,0.9)', border: '2px solid rgba(255,255,255,0.28)', borderRadius: 18, overflow: 'hidden', fontFamily: FONT, fontWeight: 800, color: '#fff', boxShadow: '0 24px 80px rgba(0,0,0,0.65)'}}>
            <div style={{width: 18, background: BLUE}} />
            <div style={{display: 'flex', alignItems: 'center', gap: 34, padding: '10px 40px 16px 30px', fontSize: 92, letterSpacing: '0.03em'}}>
              <span>SEAGULLS</span>
              <span style={{color: YEL, fontSize: 150}}>1 - 0</span>
              <span>UNITED</span>
            </div>
            <div style={{width: 18, background: '#d4141b'}} />
          </div>
        </div>,
      );
    }
    const l3 = rc('s6', 2).start;
    const c = env(st, l3 + 0.1, sl - 0.9, 0.3, 0.2);
    if (c.on) {
      parts.push(
        <div key="cta" style={{position: 'absolute', left: 0, right: 0, top: 1000, display: 'flex', justifyContent: 'center', opacity: c.o * c.i, transform: `translateY(${(1 - easeOutCubic(c.i)) * 40}px)`}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 22, background: YEL, color: '#0a0c10', fontFamily: FONT, fontWeight: 800, fontSize: 64, letterSpacing: '0.08em', padding: '8px 44px 12px', borderRadius: 60}}>
            FOLLOW <span style={{fontSize: 52, opacity: 0.75}}>FOR THE NEXT SIMULATION</span>
          </div>
        </div>,
      );
    }
  }

  // --- rewind / loop transition
  const rw = S.rewind;
  const rwNodes = rw > 0 ? (
    <>
      <div style={{position: 'absolute', inset: 0, background: `repeating-linear-gradient(0deg, rgba(0,0,0,${0.35 * rw}) 0 3px, rgba(255,255,255,${0.06 * rw}) 3px 6px)`, mixBlendMode: 'multiply'}} />
      {[0.12, 0.31, 0.47, 0.66, 0.83].map((y, i) => (
        <div key={i} style={{position: 'absolute', left: 0, right: 0, top: `${(y * 100 + ((t * 260 + i * 37) % 6)) % 100}%`, height: 10 + (i % 3) * 14, background: `rgba(${i % 2 ? '70,190,255' : '255,70,90'},${0.28 * rw})`, transform: `translateX(${Math.sin(t * 40 + i * 2) * 60 * rw}px)`, mixBlendMode: 'screen'}} />
      ))}
      <div style={{position: 'absolute', left: 56, top: 222, fontFamily: FONT, fontWeight: 800, fontSize: 84, color: '#fff', opacity: Math.floor(t * 10) % 2 ? 1 : 0.4}}>
        ◀◀ <span style={{color: YEL}}>REWIND</span>
      </div>
      <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: Math.max(0, 1 - Math.abs(rw - 0.6) * 14) * 0.7}} />
    </>
  ) : null;

  return (
    <div style={{position: 'absolute', inset: 0, width: W, height: H, overflow: 'hidden'}}>
      {/* cinematic vignette + top/bottom shading */}
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse 78% 62% at 50% 52%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.62) 100%)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 520, background: 'linear-gradient(180deg, rgba(2,6,10,0.72), rgba(2,6,10,0))'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 700, background: 'linear-gradient(0deg, rgba(2,6,10,0.65), rgba(2,6,10,0))'}} />
      {S.flash > 0 ? <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: S.flash * 0.45}} /> : null}
      <Scoreboard score={score} clock={clock} t={t} />
      {parts}
      <Subtitle t={tNew} />
      {rwNodes}
    </div>
  );
};
void HERO_BIN;
void U4;
