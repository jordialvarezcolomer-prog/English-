import React, {useMemo} from 'react';
import * as THREE from 'three';
import {mulberry, clamp} from './timeline';

// Individual 3D fans (body + head + waving arm) on stepped terraces. They bob, jump and raise their arms with the crowd "excitement".
interface StandDef {ry: number; d: number; w: number}
export const STANDS: StandDef[] = [{ry: 0, d: 60, w: 80}, {ry: Math.PI, d: 60, w: 80}, {ry: Math.PI / 2, d: 40, w: 124}, {ry: -Math.PI / 2, d: 40, w: 124}];
const ROWS = 15, SPACING = 0.64;
export const rowTop = (r: number) => 0.8 + r * 0.62;
export const rowZ = (r: number) => 1.2 + r * 0.95;

interface Fan {x: number; y: number; z: number; ry: number; cx: number; cz: number; ph: number; sp: number; thr: number; body: number; skin: number; sc: number}
const BODY = ['#d11520', '#d11520', '#d11520', '#e3232d', '#f1f1ee', '#f1f1ee', '#e9b923', '#171717', '#a60f18', '#f1f1ee'];
const SKIN = ['#f2c79a', '#d9a273', '#a8693c', '#e8b88a', '#7a4a2b', '#f5d3b3'];

export const Crowd: React.FC<{t: number; exc: number; slump: number}> = ({t, exc, slump}) => {
  const body = React.useRef<THREE.InstancedMesh>(null!), head = React.useRef<THREE.InstancedMesh>(null!), arm = React.useRef<THREE.InstancedMesh>(null!);
  const fans = useMemo(() => {
    const r = mulberry(11); const out: Fan[] = [];
    for (const s of STANDS) {
      const cs = Math.cos(s.ry), sn = Math.sin(s.ry);
      for (let row = 0; row < ROWS; row++) {
        const n = Math.floor(s.w / SPACING);
        for (let i = 0; i < n; i++) {
          const lx = -s.w / 2 + (i + 0.5) * SPACING + (r() - 0.5) * 0.14; const lz = s.d + rowZ(row) + (r() - 0.5) * 0.2;
          // rotate local (lx, lz) by ry about Y
          const wx = lx * cs + lz * sn, wz = -lx * sn + lz * cs;
          out.push({x: wx, y: rowTop(row), z: wz, ry: s.ry + Math.PI, cx: cs, cz: sn, ph: r() * 6.28, sp: 6 + r() * 3.5, thr: r(), body: (r() * BODY.length) | 0, skin: (r() * SKIN.length) | 0, sc: 0.9 + r() * 0.25});
        }
      }
    }
    return out;
  }, []);
  const geos = useMemo(() => {
    const b = new THREE.CylinderGeometry(0.2, 0.25, 0.62, 8); b.translate(0, 0.39, 0);
    const h = new THREE.SphereGeometry(0.19, 10, 8); h.translate(0, 0.91, 0);
    const a = new THREE.CapsuleGeometry(0.055, 0.3, 3, 6); a.translate(0, 0.19, 0);
    return {b, h, a};
  }, []);
  const mats = useMemo(() => ({
    b: new THREE.MeshLambertMaterial({color: '#ffffff', emissive: '#2a0a0c'}), h: new THREE.MeshLambertMaterial({color: '#ffffff'}), a: new THREE.MeshLambertMaterial({color: '#e8b88a'}),
  }), []);
  // static colours
  React.useLayoutEffect(() => {
    const c = new THREE.Color();
    fans.forEach((f, i) => { c.set(BODY[f.body]); body.current.setColorAt(i, c); c.set(SKIN[f.skin]); head.current.setColorAt(i, c); arm.current.setColorAt(i, c); });
    [body, head, arm].forEach((m) => { if (m.current.instanceColor) m.current.instanceColor.needsUpdate = true; });
  }, [fans]);
  // animation (deterministic function of t)
  const m = useMemo(() => new THREE.Matrix4(), []); const q = useMemo(() => new THREE.Quaternion(), []); const e = useMemo(() => new THREE.Euler(), []);
  const p = useMemo(() => new THREE.Vector3(), []); const s = useMemo(() => new THREE.Vector3(), []); const one = useMemo(() => new THREE.Vector3(1, 1, 1), []);
  React.useLayoutEffect(() => {
    for (let i = 0; i < fans.length; i++) {
      const f = fans[i];
      const bob = 0.015 * Math.sin(t * 2 + f.ph) * (1 - slump);
      const act = exc > f.thr * 0.9 ? exc : 0;
      const jump = Math.max(0, Math.sin(t * f.sp + f.ph)) * 0.42 * act;
      const sink = -0.22 * slump * (0.6 + 0.4 * Math.sin(f.ph)) ;
      const y = f.y + bob + jump + sink;
      const lean = 0.18 * slump + 0.05 * Math.sin(t * 1.3 + f.ph) * (1 - slump);
      e.set(lean, f.ry, 0.04 * Math.sin(t * 1.7 + f.ph)); q.setFromEuler(e);
      p.set(f.x, y, f.z); s.set(f.sc, f.sc, f.sc); m.compose(p, q, s);
      body.current.setMatrixAt(i, m);
      // head slightly more motion
      e.set(lean * 1.4 + 0.08 * Math.sin(t * 2.4 + f.ph), f.ry + 0.3 * Math.sin(t * 0.8 + f.ph) * (1 - exc), 0); q.setFromEuler(e);
      m.compose(p, q, s); head.current.setMatrixAt(i, m);
      // arm: hangs down; waves up when excited
      const raise = clamp((act - 0.15) / 0.5) * (f.thr > 0.4 ? 1 : 0.6);
      const ang = (1 - raise) * (Math.PI - 0.12) + raise * (-0.4 + 0.5 * Math.sin(t * f.sp * 0.9 + f.ph));
      // arm pivot at the right shoulder in the fan's local frame
      const ox = 0.25 * f.sc * Math.cos(f.ry), oz = -0.25 * f.sc * Math.sin(f.ry);
      e.set(0, f.ry, ang); q.setFromEuler(e);
      p.set(f.x + ox, y + 0.66 * f.sc, f.z + oz); s.set(f.sc, f.sc, f.sc); m.compose(p, q, s);
      arm.current.setMatrixAt(i, m);
    }
    body.current.instanceMatrix.needsUpdate = true; head.current.instanceMatrix.needsUpdate = true; arm.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={body} args={[geos.b, mats.b, fans.length]} frustumCulled={false} />
      <instancedMesh ref={head} args={[geos.h, mats.h, fans.length]} frustumCulled={false} />
      <instancedMesh ref={arm} args={[geos.a, mats.a, fans.length]} frustumCulled={false} />
    </>
  );
};
