import React from 'react';
import * as THREE from 'three';
import {Episode, Scene} from './types';
import {clamp, easeOut} from './util';
import {actorPos} from './three/Character';

const COL: Record<string, string> = {y: '#ffd21f', r: '#ff3b3b', b: '#3db4ff', g: '#5ee07a', w: '#ffffff'};
const FONT = 'Anton, Impact, "Arial Narrow", sans-serif';

export const parseCaption = (s: string): {w: string; c: string}[] => {
  const out: {w: string; c: string}[] = [];
  const re = /\{([yrbgw])\|([^}]+)\}|([^{]+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(s))) {
    const color = m[1] ? COL[m[1]] : COL.w;
    const txt = m[2] ?? m[3];
    txt.split(/\s+/).filter(Boolean).forEach((w) => out.push({w, c: color}));
  }
  return out;
};

const stroke = '0 0 0 #000, 3px 3px 0 #000, -3px 3px 0 #000, 3px -3px 0 #000, -3px -3px 0 #000, 0 5px 8px rgba(0,0,0,.6)';

export const Overlays: React.FC<{data: Episode; scene: Scene; p: number; dur: number; t: number; cam: THREE.PerspectiveCamera; w: number; h: number}> = ({data, scene, p, dur, t, cam, w, h}) => {
  const words = scene.caption ? parseCaption(scene.caption) : [];
  const reveal = clamp((t - 0.04) / Math.max(0.3, dur * 0.55));
  const shown = Math.max(1, Math.ceil(reveal * words.length));

  // projected tag
  let tag: React.ReactNode = null;
  if (scene.tag) {
    const a = scene.cast?.find((c) => c.id === scene.tag!.actor);
    if (a) {
      const {x, z} = actorPos(a, p);
      const v = new THREE.Vector3(x, 0.1 * (a.scale ?? 1), z).project(cam);
      const sx = (v.x * 0.5 + 0.5) * w, sy = (-v.y * 0.5 + 0.5) * h;
      const pop = easeOut(clamp(t / 0.25));
      tag = (
        <div style={{position: 'absolute', left: sx, top: sy + 28, transform: `translate(-50%,0) scale(${pop})`, fontFamily: FONT, textAlign: 'center'}}>
          <div style={{background: 'rgba(15,15,15,.92)', padding: '8px 22px', border: '3px solid #fff', color: '#fff', fontSize: 40, letterSpacing: 1, whiteSpace: 'nowrap'}}>
            {scene.tag.text}
            {scene.tag.sub && <div style={{color: scene.tag.subColor ?? '#ffd21f', fontSize: 34}}>{scene.tag.sub}</div>}
          </div>
        </div>
      );
    }
  }

  const big = scene.big;
  const bigPop = big ? easeOut(clamp(t / 0.3)) : 0;

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {scene.clock && (
        <div style={{position: 'absolute', left: 36, top: 150, display: 'flex', alignItems: 'center', fontFamily: FONT, fontSize: 32, color: '#fff', background: 'rgba(0,0,0,.78)', borderRadius: 8, overflow: 'hidden'}}>
          <span style={{background: data.home.shirt, padding: '6px 12px'}}>{data.home.short}</span>
          <span style={{padding: '6px 14px'}}>{scene.score?.[0] ?? 0} - {scene.score?.[1] ?? 0}</span>
          <span style={{background: data.away.shirt, padding: '6px 12px'}}>{data.away.short}</span>
          <span style={{padding: '6px 14px', background: '#fff', color: '#111'}}>{scene.clock}</span>
        </div>
      )}
      {words.length > 0 && (
        <div style={{position: 'absolute', left: 50, right: 50, top: 250, textAlign: 'center', fontFamily: FONT, fontSize: 84, lineHeight: 1.08, textTransform: 'uppercase', textShadow: stroke, letterSpacing: 1}}>
          {words.slice(0, shown).map((x, i) => (
            <span key={i} style={{color: x.c, marginRight: 18, display: 'inline-block'}}>{x.w}</span>
          ))}
        </div>
      )}
      {big && (
        <div style={{position: 'absolute', left: 0, right: 0, top: '38%', textAlign: 'center', fontFamily: FONT, fontSize: 300, color: big.color ?? '#ffd21f', textShadow: stroke, transform: `scale(${0.4 + 0.6 * bigPop})`, opacity: bigPop}}>
          {big.text}
        </div>
      )}
      {tag}
      {scene.fx === 'flash' && <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: clamp(1 - t / 0.35) * 0.8}} />}
    </div>
  );
};
