import React from 'react';
import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/700.css';
import '@fontsource/barlow-condensed/800.css';
import {FrameState} from './types';
import {W, H, clamp, sstep, easeOutBack, easeOutCubic} from './timeline';
import {RED, YEL, BLUE} from './sim';

const FONT = '"Barlow Condensed", "Arial Narrow", sans-serif';

const Caption: React.FC<{parts: {s: string; c?: string; box?: boolean; t?: number; nl?: boolean}[]; capT: number; lt: number; glitch?: boolean}> = ({parts, capT, lt, glitch}) => {
  // split into lines at `nl`; every word appears at its own time (kinetic typography locked to the voice)
  const lines: typeof parts[] = [[]];
  parts.forEach((p) => { if (p.nl && lines[lines.length - 1].length) lines.push([]); lines[lines.length - 1].push(p); });
  const maxChars = Math.max(...lines.map((l) => l.reduce((n, p) => n + p.s.length, 0)));
  const size = Math.min(118, Math.floor(1000 / (maxChars * 0.43)));
  const stroke = Math.max(4, size * 0.055);
  const g = glitch && capT < 0.35 ? (1 - capT / 0.35) * 7 : 0;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 322, textAlign: 'center'}}>
      {lines.map((ln, li) => (
        <div key={li} style={{whiteSpace: 'nowrap', lineHeight: 1.02, minHeight: size * 1.02}}>
          {ln.map((p, i) => {
            const t0 = p.t ?? 0; if (lt < t0) return null;
            const k = easeOutBack((lt - t0) / 0.16); const sc = 0.8 + 0.2 * clamp(k, 0, 1.2);
            const col = p.c ?? '#fff';
            return (
              <span key={i} style={{display: 'inline-block', transform: `scale(${sc})`, opacity: clamp((lt - t0) / 0.05), margin: p.box ? '0 6px' : 0}}>
                <span style={{fontFamily: FONT, fontWeight: 800, fontSize: size, textTransform: 'uppercase', whiteSpace: 'pre', letterSpacing: '0.01em', color: p.box ? '#fff' : col,
                  background: p.box ? '#e32a2a' : 'transparent', padding: p.box ? '0 16px 4px' : 0, borderRadius: p.box ? 8 : 0,
                  WebkitTextStroke: p.box ? '0px transparent' : `${stroke}px rgba(8,10,16,0.9)`, paintOrder: 'stroke fill',
                  textShadow: g ? `${g}px 0 rgba(255,40,60,0.9), ${-g}px 0 rgba(40,220,255,0.9)` : '0 6px 18px rgba(0,0,0,0.5)'}}>{p.s}</span>
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

const Scoreboard: React.FC<{score: [number, number]; minute: string}> = ({score, minute}) => (
  <div style={{position: 'absolute', left: 46, top: 196, display: 'flex', alignItems: 'center', height: 84, transform: 'scale(1.15)', transformOrigin: 'left top', background: 'rgba(14,16,22,0.92)', borderRadius: 10, overflow: 'hidden', fontFamily: FONT, fontWeight: 800, color: '#fff', fontSize: 40, boxShadow: '0 6px 20px rgba(0,0,0,0.4)'}}>
    <div style={{background: '#d4111c', height: '100%', display: 'flex', alignItems: 'center', padding: '0 16px', letterSpacing: '0.04em'}}>MUN</div>
    <div style={{padding: '0 14px', display: 'flex', gap: 10, fontSize: 44}}><span>{score[0]}</span><span style={{opacity: 0.5}}>-</span><span>{score[1]}</span></div>
    <div style={{background: '#1b78c4', height: '100%', display: 'flex', alignItems: 'center', padding: '0 16px', letterSpacing: '0.04em'}}>COV</div>
    <div style={{padding: '0 18px', background: '#f2f2f0', color: '#14161c', height: '100%', display: 'flex', alignItems: 'center', minWidth: 62, justifyContent: 'center'}}>{minute}</div>
  </div>
);

const Row: React.FC<{label: string; a: number | string; b: number | string; t: number; pa: number}> = ({label, a, b, t, pa}) => {
  const k = easeOutCubic(clamp(t / 0.45));
  return (
    <div style={{opacity: clamp(t / 0.2), transform: `translateY(${(1 - k) * 18}px)`, margin: '14px 0'}}>
      <div style={{display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', fontFamily: FONT, fontWeight: 800, color: '#fff'}}>
        <span style={{fontSize: 74, color: '#ff4b4b', minWidth: 160}}>{typeof a === 'number' ? Math.round(a * k) : a}</span>
        <span style={{fontSize: 44, letterSpacing: '0.14em', color: '#d6dbe6'}}>{label}</span>
        <span style={{fontSize: 74, color: YEL, minWidth: 160, textAlign: 'right'}}>{typeof b === 'number' ? Math.round(b * k) : b}</span>
      </div>
      <div style={{height: 12, background: 'rgba(255,255,255,0.16)', borderRadius: 6, overflow: 'hidden', display: 'flex'}}>
        <div style={{width: `${pa * 100 * k}%`, background: '#ff4b4b'}} /><div style={{flex: 1}} /><div style={{width: `${(1 - pa) * 100 * k}%`, background: YEL}} />
      </div>
    </div>
  );
};

export const Hud: React.FC<{S: FrameState}> = ({S}) => {
  const h = S.hud; const lt = S.lt; const nodes: React.ReactNode[] = [];
  if (h.caption) nodes.push(<Caption key={'cap' + h.caption.parts.map((p) => p.s).join('')} parts={h.caption.parts} capT={h.capT ?? 0} lt={lt} glitch={h.caption.glitch} />);
  if (h.big) {
    const k = easeOutBack(h.big.t0 / 0.18); const o = 1 - sstep(S.dur - 0.12, S.dur, lt);
    nodes.push(<div key="big" style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', opacity: o, transform: `scale(${clamp(k, 0, 1.2)})`}}>
      <span style={{fontFamily: FONT, fontWeight: 800, fontSize: h.big.text.length > 4 ? 240 : 420, whiteSpace: 'nowrap', lineHeight: 1, color: h.big.color, WebkitTextStroke: '14px rgba(10,10,14,0.9)', paintOrder: 'stroke fill', textShadow: '0 14px 40px rgba(0,0,0,0.5)'}}>{h.big.text}</span>
    </div>);
  }
  if (h.timer !== null) {
    const s = Math.floor(h.timer);
    nodes.push(<div key="timer" style={{position: 'absolute', left: 0, right: 0, top: 1160, textAlign: 'center', fontFamily: FONT, fontWeight: 800, color: '#fff'}}>
      <div style={{fontSize: 190, lineHeight: 1, color: RED, WebkitTextStroke: '10px rgba(10,10,14,0.9)', paintOrder: 'stroke fill'}}>0:0{s}</div>
      <div style={{fontSize: 46, letterSpacing: '0.3em', marginTop: 6, textShadow: '0 4px 14px rgba(0,0,0,0.7)'}}>EYELID CLOSING</div></div>);
  }
  if (h.chip) {
    const k = easeOutBack(lt / 0.25);
    nodes.push(<div key="chip" style={{position: 'absolute', left: 0, right: 0, top: 1210, display: 'flex', justifyContent: 'center', transform: `scale(${clamp(k, 0, 1.1)})`}}>
      <div style={{display: 'flex', alignItems: 'stretch', background: 'rgba(14,16,22,0.92)', borderRadius: 12, overflow: 'hidden', boxShadow: '0 8px 26px rgba(0,0,0,0.45)'}}>
        <div style={{width: 14, background: h.chip.color}} />
        <div style={{padding: '10px 30px 14px 24px', fontFamily: FONT, fontWeight: 800, color: '#fff'}}>
          <div style={{fontSize: h.chip.text === 'ZZZ' ? 110 : 64, lineHeight: 1, letterSpacing: '0.04em'}}>{h.chip.text}</div>
          {h.chip.sub ? <div style={{fontSize: 80, lineHeight: 1, color: h.chip.color}}>{h.chip.sub}</div> : null}
        </div></div></div>);
  }
  if (h.card === 'stats') {
    const t = h.cardU; const k = easeOutCubic(clamp(t / 0.35));
    nodes.push(<div key="stats" style={{position: 'absolute', left: 70, right: 70, top: 560, transform: `translateY(${(1 - k) * 60}px)`, opacity: k, background: 'rgba(12,14,20,0.9)', border: '3px solid rgba(255,255,255,0.2)', borderRadius: 22, padding: '26px 40px 30px', boxShadow: '0 22px 70px rgba(0,0,0,0.55)'}}>
      <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 44, letterSpacing: '0.16em', color: '#fff', textAlign: 'center', marginBottom: 6}}><span style={{color: '#ff4b4b'}}>MAN UTD</span> • STATS • <span style={{color: YEL}}>COVENTRY</span></div>
      {(h.stats?.rows ?? []).map((r, i) => <Row key={i} label={r.label} a={r.a} b={r.b} t={t - r.t} pa={r.pa} />)}
    </div>);
  }
  if (h.card === 'motm') {
    const k = easeOutBack(h.cardU / 0.3);
    nodes.push(<div key="motm" style={{position: 'absolute', left: 0, right: 0, top: 480, textAlign: 'center', transform: `scale(${clamp(k, 0, 1.12)})`}}>
      <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 70, letterSpacing: '0.3em', color: '#fff', WebkitTextStroke: '6px rgba(10,10,14,0.9)', paintOrder: 'stroke fill'}}>MAN OF</div>
      <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 190, lineHeight: 0.95, color: '#ffd84a', WebkitTextStroke: '10px rgba(10,10,14,0.9)', paintOrder: 'stroke fill'}}>THE MATCH</div></div>);
  }
  if (S.hud.whistle) nodes.push(<div key="wh" style={{position: 'absolute', inset: 0, background: '#fff', opacity: 0.28 * (1 - clamp(lt / 0.4))}} />);
  return (
    <div style={{position: 'absolute', inset: 0, width: W, height: H, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse 85% 70% at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.38) 100%)'}} />
      {h.news ? <div style={{position: 'absolute', left: 0, right: 0, top: 120, height: 66, display: 'flex', alignItems: 'center', background: '#c4161c', color: '#fff', fontFamily: FONT, fontWeight: 800, fontSize: 44, letterSpacing: '0.12em', padding: '0 46px', boxShadow: '0 6px 20px rgba(0,0,0,0.4)'}}><span style={{background: '#fff', color: '#c4161c', padding: '0 14px', marginRight: 22, fontSize: 40}}>BREAKING</span><span>{h.news}</span></div> : null}
      {h.showScore ? <Scoreboard score={h.score} minute={h.minute} /> : null}
      {nodes}
    </div>
  );
};
