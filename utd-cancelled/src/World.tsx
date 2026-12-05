import React, {useMemo} from 'react';
import * as THREE from 'three';
import {useThree} from '@react-three/fiber';
import {FrameState, PlayerS, SlothS, Impact} from './types';
import {V3, clamp, lerp, sstep, mulberry} from './timeline';
import {Crowd, STANDS, rowTop, rowZ} from './Crowd';
import {bannerTex, stripeTex, plateTex, labelTex, lampTex, makeMicroTexture, makePitchTexture, makeCrowdTexture, makeBoardTexture, makeNetTexture, makeBallTexture, radialTex, backTex, chestTex} from './assets';

// ---------------------------------------------------------------- shared resources
let R: ReturnType<typeof build> | null = null;
function build() {
  const std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({roughness: 0.85, ...o});
  const crowdT = makeCrowdTexture(); crowdT.repeat.set(5, 2);
  const pitchT = makePitchTexture();
  const microT = makeMicroTexture(); microT.wrapS = microT.wrapT = THREE.RepeatWrapping; microT.repeat.set(88 / 1.4, 125 / 1.4); microT.colorSpace = THREE.NoColorSpace;
  const ballT = makeBallTexture();
  const netT = makeNetTexture();
  return {
    glow: radialTex(), lamp: lampTex(),
    M: {
      pitch: new THREE.MeshStandardMaterial({map: pitchT, roughness: 0.95, bumpMap: microT, bumpScale: 2.2}),
      red: std({color: '#d4111c'}), white: std({color: '#f4f4f1'}), sock: std({color: '#151515'}), boot: std({color: '#0c0c0c', roughness: 0.4}),
      gkShirt: std({color: '#c8f018'}), gkShorts: std({color: '#161616'}), gkSock: std({color: '#c8f018'}), glove: std({color: '#ffffff'}),
      refShirt: std({color: '#1a1a1d'}), refShorts: std({color: '#1a1a1d'}), refSock: std({color: '#1a1a1d'}),
      skin: [0xf2c79a, 0xd9a273, 0xa8693c, 0xe8b88a, 0x7a4a2b, 0xf5d3b3].map((c) => std({color: c})),
      hair: ['#1b1410', '#3a2415', '#0e0e0e', '#6b4a2a', '#1b1410', '#caa16a'].map((c) => std({color: c})),
      suit: new THREE.MeshLambertMaterial({color: '#1d2b4d'}), suitDark: new THREE.MeshLambertMaterial({color: '#141b30'}), suitLight: new THREE.MeshLambertMaterial({color: '#3d4f7a'}), shirtWhite: new THREE.MeshLambertMaterial({color: '#f1f1ee'}), tie: new THREE.MeshLambertMaterial({color: '#ff7a1a'}), scarf: new THREE.MeshLambertMaterial({color: '#ff7a1a'}), clog: new THREE.MeshLambertMaterial({color: '#d9a441'}),
      rag: new THREE.MeshLambertMaterial({color: '#6b5a44'}), ragDark: new THREE.MeshLambertMaterial({color: '#463b2c'}), ragPatch: new THREE.MeshLambertMaterial({color: '#8a6d4a'}), beanie: new THREE.MeshLambertMaterial({color: '#2e4a3a'}), beard: new THREE.MeshLambertMaterial({color: '#3a2a1e'}), cardboard: new THREE.MeshLambertMaterial({color: '#b8935a'}), hairBlond: new THREE.MeshLambertMaterial({color: '#e5c070'}), gold: new THREE.MeshStandardMaterial({color: '#ffcf33', metalness: 0.7, roughness: 0.25}), strand: new THREE.MeshLambertMaterial({color: '#efe6d2', emissive: '#6b6250'}),
      sand1: new THREE.MeshLambertMaterial({color: '#e2b872'}), sand2: new THREE.MeshLambertMaterial({color: '#6fbf3a'}), sand3: new THREE.MeshLambertMaterial({color: '#e8837a'}),
      table: new THREE.MeshLambertMaterial({color: '#1a1d26'}), tableCloth: new THREE.MeshLambertMaterial({color: '#e8e8ee'}), mic: new THREE.MeshLambertMaterial({color: '#cc2222'}), wood: new THREE.MeshLambertMaterial({color: '#8b6a3e'}), boardWhite: new THREE.MeshLambertMaterial({color: '#f4f4f0'}), screen: new THREE.MeshBasicMaterial({color: '#0e1630'}), glass: new THREE.MeshLambertMaterial({color: '#a9d4ff', transparent: true, opacity: 0.22}),
      vest: new THREE.MeshLambertMaterial({color: '#ffe11a', emissive: '#3a3200'}), swPants: new THREE.MeshLambertMaterial({color: '#161c2b'}), swCap: new THREE.MeshLambertMaterial({color: '#10131c'}), reflect: new THREE.MeshStandardMaterial({color: '#e6e9ee', metalness: 0.6, roughness: 0.3, emissive: '#4a4d52'}), redLed: new THREE.MeshBasicMaterial({color: '#ff2a2a'}), ticketPaper: new THREE.MeshLambertMaterial({color: '#fbfbf4'}),
      sky: new THREE.MeshLambertMaterial({color: '#7cc4f2'}), pcDark: new THREE.MeshLambertMaterial({color: '#10131a'}), stubble: new THREE.MeshLambertMaterial({color: '#3d3128'}), band: new THREE.MeshLambertMaterial({color: '#ff8a1a'}),
      stripeMat: new THREE.MeshLambertMaterial({map: stripeTex(), color: '#ffffff'}), gourd: new THREE.MeshLambertMaterial({color: '#7a4a22'}), thermos: new THREE.MeshStandardMaterial({color: '#c9ced6', metalness: 0.7, roughness: 0.3}),
      cabWood: new THREE.MeshLambertMaterial({color: '#6a4528'}), cabGlass: new THREE.MeshLambertMaterial({color: '#bfe3ff', transparent: true, opacity: 0.22, side: THREE.DoubleSide}), cabInside: new THREE.MeshLambertMaterial({color: '#1c1410'}),
      cardY: new THREE.MeshBasicMaterial({color: '#ffd400', side: THREE.DoubleSide}), cardR: new THREE.MeshBasicMaterial({color: '#e4202a', side: THREE.DoubleSide}),
      cupGold: new THREE.MeshStandardMaterial({color: '#ffcf33', metalness: 0.8, roughness: 0.2, emissive: '#6b4a00', emissiveIntensity: 0.4}),
      coat: new THREE.MeshLambertMaterial({color: '#15171d'}), coatLight: new THREE.MeshLambertMaterial({color: '#3a3f4c'}), hairGrey: new THREE.MeshLambertMaterial({color: '#cfd2d6'}),
      chairMetal: new THREE.MeshStandardMaterial({color: '#9aa1ab', metalness: 0.6, roughness: 0.35}), chairTire: new THREE.MeshLambertMaterial({color: '#121214'}), pogoRed: new THREE.MeshStandardMaterial({color: '#e33a2a', roughness: 0.4}),
      eye: new THREE.MeshBasicMaterial({color: '#ffffff'}), pupil: new THREE.MeshBasicMaterial({color: '#111111'}),
      brow: new THREE.MeshBasicMaterial({color: '#1c1410'}), mouth: new THREE.MeshBasicMaterial({color: '#4a1414'}),
      nose: [0xe9ac80, 0xc98e63, 0x935a30, 0xd9a073, 0x6a3d20, 0xeab890].map((c) => std({color: c})),
      stripe: new THREE.MeshBasicMaterial({color: '#f4f4f0'}),
      // sloth
      fur: std({color: '#8b6a4c', roughness: 1}), furDark: std({color: '#5b4330', roughness: 1}), furLight: std({color: '#b79a77', roughness: 1}),
      face: std({color: '#ecd9b8'}), patch: std({color: '#3a281b'}), claw: std({color: '#f3ead7'}), black: new THREE.MeshBasicMaterial({color: '#0b0b0b'}),
      leaf: std({color: '#4caf2d'}), medal: std({color: '#ffcf33', metalness: 0.6, roughness: 0.3, emissive: '#7a5200', emissiveIntensity: 0.4}),
      ball: new THREE.MeshStandardMaterial({map: ballT, roughness: 0.5}),
      post: std({color: '#f6f6f6', roughness: 0.4}), net: new THREE.MeshBasicMaterial({map: netT, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false}),
      stand: new THREE.MeshLambertMaterial({color: '#ffffff', map: crowdT, emissive: '#ffffff', emissiveMap: crowdT, emissiveIntensity: 0.22, side: THREE.DoubleSide}),
      wall: new THREE.MeshLambertMaterial({color: '#8d1118'}), board: new THREE.MeshBasicMaterial({map: makeBoardTexture(), toneMapped: false}),
      blade: new THREE.MeshLambertMaterial({color: '#2b8a3a'}),
      step: [new THREE.MeshLambertMaterial({color: '#6b1016'}), new THREE.MeshLambertMaterial({color: '#7a141a'})],
      roof: new THREE.MeshLambertMaterial({color: '#0b0e16'}),
    },
  };
}
const res = () => R || (R = build());

const GEO = (() => {
  let G: Record<string, THREE.BufferGeometry> | null = null;
  return () => G || (G = {
    sph: new THREE.SphereGeometry(1, 20, 14), cap: new THREE.CapsuleGeometry(1, 1, 4, 10), box: new THREE.BoxGeometry(1, 1, 1),
    plane: new THREE.PlaneGeometry(1, 1), cyl: new THREE.CylinderGeometry(1, 1, 1, 12), cone: new THREE.ConeGeometry(1, 1, 8),
    tor: new THREE.TorusGeometry(1, 0.16, 6, 14, Math.PI), ring: new THREE.TorusGeometry(1, 0.075, 8, 28), cylOpen: new THREE.CylinderGeometry(1, 1, 1, 24, 1, true), blade: new THREE.ConeGeometry(0.05, 0.36, 3),
  });
})();

// ---------------------------------------------------------------- Toon person
const Toon: React.FC<{p: PlayerS; t: number}> = ({p, t}) => {
  const {M} = res(); const g = GEO();
  const gk = p.kit === 'gk', ref = p.kit === 'ref', wg = false, th = p.kit === 'th', pc = p.kit === 'pc', sw = p.kit === 'sw';
  const lk = p.look; const tramp = lk === 'tramp', cut = lk === 'cut', dutch = lk === 'dutch', bald = lk === 'bald' || lk === 'hair';
  const shirt = gk ? M.gkShirt : ref ? M.refShirt : sw ? M.vest : pc ? M.sky : th ? (tramp ? M.rag : cut ? M.cardboard : M.suit) : M.red;
  const shorts = gk ? M.gkShorts : ref ? M.refShorts : sw ? M.swPants : pc ? M.pcDark : th ? (tramp ? M.ragDark : cut ? M.cardboard : M.suitDark) : M.white;
  const sock = gk ? M.gkSock : ref ? M.refSock : sw ? M.swPants : pc ? M.sky : th ? (tramp ? M.ragDark : cut ? M.cardboard : M.suitDark) : M.sock;
  const si = pc ? 3 : th ? 0 : p.id % 6; const skin = cut ? M.cardboard : M.skin[si]; const hair = pc ? M.hair[2] : th ? (dutch && p.id % 2 === 1 ? M.hairBlond : M.hairGrey) : M.hair[si];
  const showHair = pc || !th || (dutch && p.id % 2 === 1);
  const run = p.run, ph = p.phase;
  const br = Math.sin(t * 2.2 + p.id * 1.7);
  const idle = 1 - clamp(run * 3);
  let hipL = -Math.sin(ph) * 0.95 * run + 0.03 * br * idle, hipR = Math.sin(ph) * 0.95 * run - 0.03 * br * idle;
  let kneeL = clamp(run * 0.6 * (1 + Math.sin(ph - 1)), 0, 1.6) + 0.04, kneeR = clamp(run * 0.6 * (1 + Math.sin(ph + Math.PI - 1)), 0, 1.6) + 0.04;
  let armL = Math.sin(ph) * 0.85 * run, armR = -Math.sin(ph) * 0.85 * run;
  let elbL = -(0.25 + 0.9 * run), elbR = -(0.25 + 0.9 * run);
  let spL = 0.1, spR = 0.1, lean = p.lean + run * 0.18, pelvisY = 0.82, tilt = 0;
  if (p.kick >= 0) {
    const k = p.kick, back = sstep(0, 0.42, k), fwd = sstep(0.42, 0.58, k), ret = sstep(0.64, 1, k);
    hipR = 0.95 * back * (1 - fwd) - 1.35 * fwd * (1 - ret); kneeR = 1.5 * back * (1 - fwd) + 0.12 * fwd; hipL = 0.05; kneeL = 0.25;
    lean = p.lean + 0.08 + 0.3 * fwd * (1 - ret); armL = -0.9 * fwd + 0.6 * back * (1 - fwd); armR = 0.9 * fwd - 0.4 * back; spL = spR = 0.5; elbL = elbR = -0.5;
  }
  if (p.kneel > 0) { const k = p.kneel; hipL = lerp(hipL, 0.1, k); hipR = lerp(hipR, 0.1, k); kneeL = lerp(kneeL, 1.65, k); kneeR = lerp(kneeR, 1.65, k); pelvisY = lerp(pelvisY, 0.46, k); lean += 0.2 * k; }
  if (p.arms > 0) { const a = p.arms; armL = lerp(armL, -2.55, a); armR = lerp(armR, -2.55, a); elbL = lerp(elbL, -2.2, a); elbR = lerp(elbR, -2.2, a); spL = spR = lerp(spL, 0.45, a); }
  if (p.raise > 0) { const a = p.raise; armL = lerp(armL, -3.0, a); armR = lerp(armR, -3.0, a); elbL = lerp(elbL, -0.15, a); elbR = lerp(elbR, -0.15, a); spL = spR = lerp(spL, 0.3, a); }
  if (p.gest === 1) { armR = -1.55; elbR = -0.05; spR = -0.15; }
  if (p.gest === 3) { armR = -1.25; elbR = -0.25; armL = 0.25; elbL = -0.3; }
  if (p.gest === 2) { armL = 0.35; armR = 0.35; elbL = elbR = -1.5; spL = spR = 0.62; }
  if (p.prop === 'chair') { hipL = hipR = -1.5; kneeL = kneeR = 1.5; pelvisY = 0.5; lean = 0.04; armL = armR = -0.55; elbL = elbR = -0.3; spL = spR = 0.28; }
  if (p.prop === 'pogo') { hipL = hipR = -0.32; kneeL = kneeR = 0.7; pelvisY = 0.84; armL = armR = -0.95; elbL = elbR = -0.45; spL = spR = 0.2; lean = 0.08; }
  if (lk === 'mate') { armL = lerp(armL, -1.15 - 0.55 * p.aux, 0.92); elbL = -1.25 - 0.6 * p.aux; spL = 0.05; armR = lerp(armR, -0.95, 0.85); elbR = -0.7; spR = 0.12; }
  if (lk === 'torch') { armL = -1.55; elbL = -0.12; spL = 0.03; }
  if (lk === 'radio') { armL = -2.35; elbL = -1.85; spL = 0.15; }
  if (lk === 'ticket') { armL = -1.25; elbL = -0.35; spL = 0.05; armR = lerp(armR, -0.5, 0.8); }
  if (p.gest === 6) { armL = armR = 0; elbL = elbR = 0; spL = spR = 1.5; }
  if (lk === 'cab') { armL = armR = -1.4; elbL = elbR = -0.45; spL = spR = 0.12; }
  if (p.gest === 4) { armL = armR = -1.5; elbL = elbR = -0.95; spL = spR = 0.02; }
  if (p.gest === 5) { armR = -2.5; elbR = -2.3; spR = 0.3; armL = 0.2; }
  if (p.prop === 'sit') { hipL = hipR = -1.5; kneeL = kneeR = 1.5; pelvisY = 0.5; lean = 0.05; }
  if (p.prop === 'sleep') { lean = 0.1; armL = armR = 0.1; elbL = elbR = -0.2; spL = spR = 0.12; }
  if (p.lie !== 0) { // lying on the back (lie>0) or face-down (lie<0)
    const a = Math.abs(p.lie); tilt = (p.lie > 0 ? -1 : 1) * 1.5 * a; pelvisY = lerp(pelvisY, 0.3, a);
    armL = lerp(armL, -0.4 + 0.5 * Math.sin(t * 1.5 + p.id), a); armR = lerp(armR, -0.4 + 0.5 * Math.sin(t * 1.3 + p.id * 2), a); spL = spR = lerp(spL, 0.9, a);
    hipL = lerp(hipL, 0.3 * Math.sin(t * 1.4 + p.id), a); hipR = lerp(hipR, -0.3 * Math.sin(t * 1.2 + p.id), a);
  }
  const blink = p.prop === 'sleep' ? 0.06 : (Math.sin(t * 0.9 + p.id * 2.7) > 0.985 || Math.sin(t * 1.7 + p.id) > 0.995) ? 0.08 : 1;
  const m = p.mood;
  const browY = m === 2 ? 0.21 : m === 1 ? 0.185 : 0.17, browR = m === 3 ? 0.38 : m === 2 ? -0.1 : m === 4 ? -0.25 : 0;
  const handM = gk ? M.glove : skin;
  const back = backTex(p.name, p.num, gk ? '#141414' : th ? '#e8e8e8' : pc ? '#0b2a55' : sw ? '#111111' : '#ffffff');
  const priceTex = labelTex('£80M', '#e32a2a');
  const chest = !gk && !ref && !th && !pc && !sw ? chestTex() : null;
  return (
    <group position={[p.pos[0], p.jump, p.pos[2]]} rotation-y={p.ry} scale={p.flat ? [p.scale, p.scale, 0.08] : p.scale}>
      <group position-y={pelvisY} rotation-x={tilt}>
        <mesh geometry={g.box} material={shorts} castShadow position-y={-0.04} scale={[0.44, 0.24, 0.32]} />
        {tramp ? <mesh geometry={g.cyl} material={M.rag} castShadow position={[0, -0.24, 0]} scale={[0.28, 0.5, 0.21]} /> : null}
        <group rotation-x={lean + idle * 0.03 * br}>
          <mesh geometry={g.cap} material={shirt} castShadow position={[0, 0.34, 0]} scale={[0.22, 0.2, 0.17]} />
          {!ref && p.name ? <mesh geometry={g.plane} position={[0, 0.34, -0.183]} rotation-y={Math.PI} scale={[0.36, 0.45, 1]}><meshBasicMaterial map={back} transparent depthWrite={false} toneMapped={false} /></mesh> : null}
          {th && !tramp && !cut ? (
            <>
              <mesh geometry={g.box} material={M.shirtWhite} position={[0, 0.5, 0.168]} scale={[0.16, 0.3, 0.01]} />
              <mesh geometry={g.box} material={M.tie} position={[0, 0.44, 0.176]} scale={[0.05, 0.3, 0.012]} />
              <mesh geometry={g.box} material={M.suitLight} position={[0.1, 0.5, 0.17]} rotation-z={0.25} scale={[0.02, 0.28, 0.012]} />
              <mesh geometry={g.box} material={M.suitLight} position={[-0.1, 0.5, 0.17]} rotation-z={-0.25} scale={[0.02, 0.28, 0.012]} />
            </>
          ) : null}
          {sw ? <>{[0.2, 0.44].map((y, i) => <mesh key={i} geometry={g.cylOpen} material={M.reflect} position={[0, y, 0]} scale={[0.226, 0.045, 0.176]} />)}</> : null}
          {pc ? <mesh geometry={g.cylOpen} material={M.stripeMat} position={[0, 0.34, 0]} scale={[0.226, 0.47, 0.176]} /> : null}
          {tramp ? [[0.12, 0.3], [-0.14, 0.12], [0.06, 0.05]].map((q, i) => <mesh key={i} geometry={g.box} material={M.ragPatch} position={[q[0], q[1] + 0.3, 0.172]} scale={[0.1, 0.09, 0.012]} />) : null}
          {dutch ? <mesh geometry={g.cyl} material={M.scarf} position={[0, 0.66, 0]} scale={[0.2, 0.09, 0.17]} /> : null}
          {dutch ? <mesh geometry={g.box} material={M.scarf} position={[0.07, 0.5, 0.17]} scale={[0.07, 0.3, 0.012]} /> : null}
          {cut ? <mesh geometry={g.plane} position={[0, 0.34, 0.176]} scale={[0.34, 0.2, 1]}><meshBasicMaterial map={priceTex} transparent toneMapped={false} depthWrite={false} /></mesh> : null}
          {chest ? <mesh geometry={g.plane} position={[0, 0.38, 0.1725]} scale={[0.27, 0.232, 1]}><meshStandardMaterial map={chest} roughness={0.7} /></mesh> : null}
          {!gk && !ref && !th && !pc && !sw ? <><mesh geometry={g.box} material={M.stripe} position={[0.23, 0.6, 0]} rotation-z={-0.4} scale={[0.17, 0.035, 0.16]} /><mesh geometry={g.box} material={M.stripe} position={[-0.23, 0.6, 0]} rotation-z={0.4} scale={[0.17, 0.035, 0.16]} /></> : null}
          {/* head */}
          <group position={[0, 0.92, 0]} rotation-y={p.lookYaw} rotation-x={p.head + (p.prop === 'sleep' ? 0.5 + 0.06 * Math.sin(t * 1.4) : 0)}>
            <mesh geometry={g.sph} material={skin} castShadow scale={[0.31, 0.32, 0.3]} />
            {showHair ? <mesh geometry={g.sph} material={hair} position={[0, 0.07, -0.025]} scale={[0.325, 0.31, 0.32]} rotation-x={-0.1} /> : null}
            {sw ? <><mesh geometry={g.sph} material={M.swCap} position={[0, 0.2, -0.01]} scale={[0.335, 0.14, 0.33]} /><mesh geometry={g.box} material={M.swCap} position={[0, 0.215, 0.3]} scale={[0.3, 0.025, 0.2]} /></> : null}
            {pc ? <mesh geometry={g.sph} material={M.stubble} position={[0, -0.185, 0.13]} scale={[0.225, 0.11, 0.17]} /> : null}
            {lk === 'press' ? <mesh geometry={g.cyl} material={M.band} position={[0, 0.13, 0]} scale={[0.326, 0.05, 0.31]} /> : null}
            {tramp ? <><mesh geometry={g.sph} material={M.beanie} position={[0, 0.1, 0]} scale={[0.335, 0.27, 0.33]} /><mesh geometry={g.sph} material={M.beard} position={[0, -0.14, 0.12]} scale={[0.24, 0.17, 0.2]} /></> : null}
            <mesh geometry={g.sph} material={skin} position={[0.3, -0.01, 0]} scale={[0.05, 0.07, 0.05]} /><mesh geometry={g.sph} material={skin} position={[-0.3, -0.01, 0]} scale={[0.05, 0.07, 0.05]} />
            {[1, -1].map((sd) => (
              <group key={sd} position={[sd * 0.115, 0.045, 0.255]}>
                <mesh geometry={g.sph} material={M.eye} scale={[0.085, 0.095 * blink, 0.05]} />
                <mesh geometry={g.sph} material={M.pupil} position={[p.lookYaw * -0.02, 0, 0.035]} scale={[0.04, 0.045 * blink, 0.03]} />
                <mesh geometry={g.box} material={M.brow} position={[0, browY - 0.045, 0.02]} rotation-z={sd * browR} scale={[0.12, 0.024, 0.02]} />
              </group>
            ))}
            <mesh geometry={g.sph} material={M.nose[si]} position={[0, -0.035, 0.3]} scale={[0.05, 0.045, 0.045]} />
            {m === 2 || m === 4 ? <mesh geometry={g.sph} material={M.mouth} position={[0, -0.14, 0.275]} scale={[m === 4 ? 0.08 : 0.04, m === 4 ? 0.085 : 0.055, 0.03]} />
              : m === 1 ? <mesh geometry={g.tor} material={M.mouth} position={[0, -0.095, 0.285]} rotation-z={Math.PI} scale={[0.09, 0.07, 0.05]} />
              : m === 3 ? <mesh geometry={g.tor} material={M.mouth} position={[0, -0.16, 0.285]} scale={[0.07, 0.05, 0.05]} />
              : <mesh geometry={g.box} material={M.mouth} position={[0, -0.13, 0.285]} scale={[0.1, 0.02, 0.02]} />}
          </group>
          {/* arms */}
          {[1, -1].map((sd) => {
            const a = sd === 1 ? armL : armR, e = sd === 1 ? elbL : elbR, s = sd === 1 ? spL : spR;
            return (
              <group key={sd} position={[sd * 0.3, 0.55, 0]} rotation={[a, 0, sd * s]}>
                <mesh geometry={g.cap} material={shirt} castShadow position-y={-0.17} scale={[0.085, 0.1, 0.085]} />
                <group position-y={-0.36} rotation-x={e}>
                  <mesh geometry={g.cap} material={skin} castShadow position-y={-0.14} scale={[0.07, 0.08, 0.07]} />
                  <mesh geometry={g.sph} material={handM} position-y={-0.3} scale={[0.085, 0.085, 0.085]} />
                  {lk === 'torch' && sd === 1 ? <group position={[0, -0.34, 0.04]}><mesh geometry={g.cyl} material={M.chairMetal} scale={[0.05, 0.2, 0.05]} />{p.aux > 0.5 ? <mesh geometry={g.cone} position={[0, -1.75, 0]} scale={[1.05, 3.4, 1.05]}><meshBasicMaterial color="#fff6c0" transparent opacity={0.1} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} /></mesh> : null}</group> : null}
                  {lk === 'radio' && sd === 1 ? <group position={[0, -0.3, 0.05]}><mesh geometry={g.box} material={M.black as any} scale={[0.09, 0.2, 0.05]} /><mesh geometry={g.cyl} material={M.chairMetal} position={[0.03, 0.16, 0]} scale={[0.008, 0.2, 0.008]} /><mesh geometry={g.sph} material={M.redLed} position={[0, 0.06, 0.03]} scale={0.014} /></group> : null}
                  {lk === 'ticket' && sd === 1 ? <group position={[0, -0.36, 0.06]}><mesh geometry={g.box} material={M.ticketPaper} scale={[0.26, 0.34, 0.015]} /><mesh geometry={g.box} material={M.black as any} position={[0, -0.1, 0.01]} scale={[0.18, 0.04, 0.005]} /></group> : null}
                  {lk === 'mate' && sd === 1 ? <group position={[0, -0.34, 0.06]}><mesh geometry={g.cyl} material={M.gourd} position-y={0.0} scale={[0.065, 0.1, 0.065]} /><mesh geometry={g.cyl} material={M.chairMetal} position={[0.02, 0.13, 0]} rotation-z={0.3} scale={[0.008, 0.2, 0.008]} /></group> : null}
                  {lk === 'mate' && sd === -1 ? <group position={[0, -0.32, 0.1]}><mesh geometry={g.cyl} material={M.thermos} castShadow position-y={0.0} scale={[0.085, 0.3, 0.085]} /><mesh geometry={g.cyl} material={M.black as any} position-y={0.31} scale={[0.09, 0.04, 0.09]} /></group> : null}
                </group>
              </group>
            );
          })}
        </group>
        {[1, -1].map((sd) => {
          const h = sd === 1 ? hipL : hipR, k = sd === 1 ? kneeL : kneeR;
          return (
            <group key={'l' + sd} position={[sd * 0.12, 0, 0]} rotation-x={h}>
              <mesh geometry={g.cap} material={shorts} castShadow position-y={-0.2} scale={[0.115, 0.11, 0.115]} />
              <group position-y={-0.42} rotation-x={k}>
                <mesh geometry={g.cap} material={sock} castShadow position-y={-0.2} scale={[0.095, 0.11, 0.095]} />
                <mesh geometry={g.box} material={dutch ? M.clog : M.boot} castShadow position={[0, -0.4, 0.06]} scale={dutch ? [0.18, 0.11, 0.34] : [0.16, 0.09, 0.3]} />
              </group>
            </group>
          );
        })}
      </group>
      {lk === 'hair' ? <Hair a={p.hairA} t={t} target={p.hairT} gold={p.hairGold} /> : null}
      {lk === 'cab' ? <Cabinet open={p.aux} /> : null}
      {p.prop === 'chair' ? <Wheelchair ph={p.phase} /> : null}
      {p.prop === 'pogo' ? <Pogo /> : null}
    </group>
  );
};
// the long single hair: a chain of tapered segments that sways, bends (a), or reaches a world target (local coords)
const UPV = new THREE.Vector3(0, 1, 0);
const Hair: React.FC<{a: number; t: number; target: V3 | null; gold: boolean}> = ({a, t, target, gold}) => {
  const {M} = res(); const g = GEO(); const N = 14, L = 1.55;
  const base = new THREE.Vector3(0, 2.04, 0);
  const pts: THREE.Vector3[] = [base.clone()];
  if (target) { // tip goes to the target, the rest hangs in a smooth curve from base to it
    const tip = new THREE.Vector3(...target);
    for (let i = 1; i <= N; i++) { const u = i / N; const q = base.clone().lerp(tip, u); q.y += Math.sin(Math.PI * u) * 0.45; q.x += 0.1 * Math.sin(t * 5 + u * 6) * (1 - u); pts.push(q); }
  } else {
    let cur = base.clone();
    for (let i = 0; i < N; i++) {
      const u = i / N; const th = a * Math.pow(u, 0.9) + 0.1 * Math.sin(t * 2.6 + u * 4); const wx = 0.16 * Math.sin(t * 2.0 + u * 5.5);
      const d = new THREE.Vector3(wx, Math.cos(th), Math.sin(th)).normalize().multiplyScalar(L / N); cur = cur.clone().add(d); pts.push(cur);
    }
  }
  return (
    <group>
      {pts.slice(0, -1).map((p0, i) => {
        const p1 = pts[i + 1]; const d = p1.clone().sub(p0); const len = d.length(); const q = new THREE.Quaternion().setFromUnitVectors(UPV, d.clone().normalize()); const mid = p0.clone().add(p1).multiplyScalar(0.5);
        return <mesh key={i} geometry={g.cyl} material={M.strand} castShadow position={mid} quaternion={q} scale={[0.05 - i * 0.0018, len * 1.08, 0.05 - i * 0.0018]} />;
      })}
      {gold ? <mesh geometry={g.sph} material={M.gold} position={pts[pts.length - 1]} scale={0.16} /> : null}
    </group>
  );
};
const Sandwich: React.FC<{pos: V3; ry: number}> = ({pos, ry}) => {
  const {M} = res(); const g = GEO();
  return (
    <group position={pos} rotation-y={ry}>
      <mesh geometry={g.box} material={M.sand1} castShadow position-y={-0.13} scale={[0.8, 0.1, 0.5]} />
      <mesh geometry={g.box} material={M.sand2} position-y={-0.06} scale={[0.82, 0.03, 0.52]} />
      <mesh geometry={g.box} material={M.sand3} position-y={-0.02} scale={[0.78, 0.03, 0.48]} />
      <mesh geometry={g.box} material={M.sand1} castShadow position-y={0.22} rotation-z={0.04} scale={[0.8, 0.1, 0.5]} />
    </group>
  );
};
let BOARD_T: THREE.CanvasTexture | null = null;
const boardTex = () => {
  if (BOARD_T) return BOARD_T;
  const c = mkCanvasLocal(512, 320); const g = c.getContext('2d')!;
  g.fillStyle = '#f7f7f2'; g.fillRect(0, 0, 512, 320);
  g.strokeStyle = '#d0252b'; g.lineWidth = 6; g.lineCap = 'round';
  const arrow = (x0: number, y0: number, x1: number, y1: number) => { g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); const a = Math.atan2(y1 - y0, x1 - x0); g.beginPath(); g.moveTo(x1, y1); g.lineTo(x1 - 22 * Math.cos(a - 0.45), y1 - 22 * Math.sin(a - 0.45)); g.moveTo(x1, y1); g.lineTo(x1 - 22 * Math.cos(a + 0.45), y1 - 22 * Math.sin(a + 0.45)); g.stroke(); };
  g.strokeStyle = '#1b3a8a'; [[70, 230], [170, 120], [270, 220], [380, 110], [440, 200]].forEach(([x, y]) => { g.beginPath(); g.arc(x, y, 26, 0, 7); g.stroke(); });
  arrow(96, 224, 148, 140); arrow(194, 130, 250, 208); arrow(296, 212, 360, 126); arrow(404, 122, 424, 182);
  g.strokeStyle = '#d0252b'; arrow(60, 60, 440, 280); g.fillStyle = '#d0252b'; g.font = '800 64px "Barlow Condensed", sans-serif'; g.textAlign = 'center'; g.fillText('THE PROCESS', 256, 58);
  g.fillStyle = '#1b3a8a'; g.font = '800 54px "Barlow Condensed", sans-serif'; g.fillText('? ? ?', 256, 300);
  BOARD_T = new THREE.CanvasTexture(c); BOARD_T.colorSpace = THREE.SRGBColorSpace; return BOARD_T;
};
const mkCanvasLocal = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const Whiteboard: React.FC<{pos: V3; ry: number; u: number}> = ({pos, ry, u}) => {
  const {M} = res(); const g = GEO(); const h = 1.6 * u;
  return (
    <group position={pos} rotation-y={ry}>
      {[-1, 1].map((s) => <mesh key={s} geometry={g.cyl} material={M.chairMetal} position={[s * 1.4, 1.2, 0]} scale={[0.04, 2.4, 0.04]} />)}
      <mesh geometry={g.cyl} material={M.chairMetal} position={[0, 2.35, 0]} rotation-z={Math.PI / 2} scale={[0.06, 2.9, 0.06]} />
      <mesh geometry={g.plane} position={[0, 2.35 - h / 2, 0.02]} scale={[2.7, Math.max(0.01, h), 1]}><meshBasicMaterial map={boardTex()} toneMapped={false} /></mesh>
    </group>
  );
};
const VarBooth: React.FC = () => {
  const {M} = res(); const g = GEO();
  return (
    <group position={[-11, 0, 22]} rotation-y={Math.PI / 2 + 0.2}>
      <mesh geometry={g.box} material={M.table} castShadow position={[0, 0.5, 0]} scale={[2.8, 1.0, 0.8]} />
      {[-1, 1].map((s) => <group key={s} position={[s * 1.05, 1.0, 0.1]} rotation-y={-s * 0.5}>
        <mesh geometry={g.box} material={M.screen} position={[0, 0.45, 0]} scale={[0.75, 0.55, 0.05]} />
        <mesh geometry={g.box} material={M.chairMetal} position={[0, 0.1, 0]} scale={[0.06, 0.2, 0.06]} />
      </group>)}
      {[[-1.4, -0.7], [1.4, -0.7], [-1.4, 0.8], [1.4, 0.8]].map((q, i) => <mesh key={i} geometry={g.cyl} material={M.chairMetal} position={[q[0], 1.45, q[1]]} scale={[0.04, 2.9, 0.04]} />)}
      <mesh geometry={g.box} material={M.glass} position={[0, 1.45, 0.82]} scale={[2.9, 2.9, 0.02]} />
      <mesh geometry={g.box} material={M.table} position={[0, 2.95, 0.05]} scale={[3.0, 0.15, 1.7]} />
      <mesh geometry={g.plane} position={[0, 2.95, 0.93]} scale={[1.6, 0.16, 1]}><meshBasicMaterial map={varSignTex()} toneMapped={false} /></mesh>
    </group>
  );
};
let VAR_T: THREE.CanvasTexture | null = null;
const varSignTex = () => { if (VAR_T) return VAR_T; const c = mkCanvasLocal(512, 80); const g = c.getContext('2d')!; g.fillStyle = '#0d0d12'; g.fillRect(0, 0, 512, 80); g.fillStyle = '#4aa8ff'; g.font = '800 72px "Barlow Condensed", sans-serif'; g.textAlign = 'center'; g.fillText('VAR ROOM', 256, 64); VAR_T = new THREE.CanvasTexture(c); VAR_T.colorSpace = THREE.SRGBColorSpace; return VAR_T; };
const PressTable: React.FC = () => {
  const {M} = res(); const g = GEO();
  return (
    <group position={[16, 0, 34]} rotation-y={-Math.PI / 2}>
      <mesh geometry={g.box} material={M.tableCloth} castShadow position={[0, 0.5, 0]} scale={[9, 1.0, 1.1]} />
      <mesh geometry={g.box} material={M.table} position={[0, 2.0, -1.5]} scale={[9.4, 3.6, 0.1]} />
      <mesh geometry={g.plane} position={[0, 2.9, -1.43]} scale={[9, 0.8, 1]}><meshBasicMaterial map={pressTex()} toneMapped={false} /></mesh>
      {Array.from({length: 11}, (_, i) => <mesh key={i} geometry={g.sph} material={M.mic} position={[-4 + i * 0.8, 1.15, 0.1]} scale={0.07} />)}
    </group>
  );
};
let PRESS_T: THREE.CanvasTexture | null = null;
const pressTex = () => { if (PRESS_T) return PRESS_T; const c = mkCanvasLocal(1024, 96); const g = c.getContext('2d')!; g.fillStyle = '#0d0d12'; g.fillRect(0, 0, 1024, 96); g.fillStyle = '#fff'; g.font = '800 70px "Barlow Condensed", sans-serif'; g.textAlign = 'center'; g.fillText('PRESS CONFERENCE', 512, 72); PRESS_T = new THREE.CanvasTexture(c); PRESS_T.colorSpace = THREE.SRGBColorSpace; return PRESS_T; };
const Cover: React.FC<{pos: V3; u: number}> = ({pos, u}) => (
  <group position={pos}>
    <mesh geometry={GEO().box} castShadow position={[0, 1.1 + 2.6 * u, 0]} scale={[1.4, 2.2 * (1 - u * 0.95) + 0.001, 0.6]}><meshLambertMaterial color="#7d1019" /></mesh>
    <mesh geometry={GEO().box} position={[0, 1.1 + 2.6 * u, 0.31]} scale={[1.2, 0.5 * (1 - u), 0.01]}><meshBasicMaterial color="#ffd84a" /></mesh>
  </group>
);
const Flag: React.FC<{a: number; pos: V3}> = ({a, pos}) => (
  <group position={pos} rotation-z={a}>
    <mesh geometry={GEO().cyl} castShadow scale={[0.03, 1.5, 0.03]} position-y={0.75}><meshLambertMaterial color="#f3f3f3" /></mesh>
    <mesh geometry={GEO().box} castShadow scale={[0.42, 0.28, 0.02]} position={[0.2, 1.36, 0]}><meshLambertMaterial color="#e11d28" side={THREE.DoubleSide} /></mesh>
  </group>
);
const Cabinet: React.FC<{open: number}> = ({open}) => {
  const {M} = res(); const g = GEO();
  return (
    <group position={[0, 0.95, 0.68]}>
      <mesh geometry={g.box} material={M.cabInside} position={[0, 0, -0.2]} scale={[0.95, 1.25, 0.04]} />
      <mesh geometry={g.box} material={M.cabWood} castShadow position={[-0.5, 0, 0]} scale={[0.06, 1.3, 0.5]} />
      <mesh geometry={g.box} material={M.cabWood} castShadow position={[0.5, 0, 0]} scale={[0.06, 1.3, 0.5]} />
      <mesh geometry={g.box} material={M.cabWood} castShadow position={[0, 0.65, 0]} scale={[1.06, 0.06, 0.5]} />
      <mesh geometry={g.box} material={M.cabWood} castShadow position={[0, -0.65, 0]} scale={[1.06, 0.06, 0.5]} />
      {[-0.22, 0.2].map((y, i) => <mesh key={i} geometry={g.box} material={M.cabWood} position={[0, y, 0]} scale={[0.95, 0.03, 0.46]} />)}
      <group position={[-0.47, 0, 0.26]} rotation-y={-open * 1.9}><mesh geometry={g.box} material={M.cabGlass} position={[0.47, 0, 0]} scale={[0.94, 1.22, 0.02]} /></group>
      <mesh geometry={g.plane} position={[0, 0.72, 0.26]} scale={[0.8, 0.12, 1]}><meshBasicMaterial map={labelTex('TROPHIES', '#3a2412')} toneMapped={false} /></mesh>
    </group>
  );
};
const SignProp: React.FC<{pos: V3; ry: number; text: string; color: string}> = ({pos, ry, text, color}) => {
  const {M} = res(); const g = GEO();
  return (
    <group position={pos} rotation-y={ry}>
      <mesh geometry={g.cyl} material={M.chairMetal} position-y={1.0} scale={[0.04, 2.0, 0.04]} />
      <mesh geometry={g.plane} position={[0, 1.95, 0]} scale={[1.7, 1.0, 1]}><meshBasicMaterial map={labelTex(text, color)} toneMapped={false} side={THREE.DoubleSide} /></mesh>
    </group>
  );
};
const BagFrame: React.FC<{pos: V3; ry: number}> = ({pos, ry}) => {
  const {M} = res(); const g = GEO(); const s = 0.4;
  const ed: [V3, V3][] = [];
  [-1, 1].forEach((a) => [-1, 1].forEach((b) => { ed.push([[0, a * s / 2, b * s / 2], [s, 0.025, 0.025]], [[a * s / 2, 0, b * s / 2], [0.025, s, 0.025]], [[a * s / 2, b * s / 2, 0], [0.025, 0.025, s]]); }));
  return <group position={pos} rotation-y={ry}>{ed.map((e, i) => <mesh key={i} geometry={g.box} material={M.redLed} position={e[0]} scale={e[1]} />)}</group>;
};
const BannerProp: React.FC<{pos: V3; ry: number; text: string; bg: string; fg: string; w: number; sway: number; t: number}> = ({pos, ry, text, bg, fg, w, sway, t}) => {
  const g = GEO(); const tex = bannerTex(text, bg, fg); const h = w * 0.5;
  return (
    <group position={pos} rotation-y={ry} rotation-z={sway * Math.sin(t * 3.4 + pos[0])}>
      {[-1, 1].map((s) => <mesh key={s} geometry={g.cyl} material={res().M.chairMetal} position={[s * w / 2, -0.2, 0]} scale={[0.035, 1.9, 0.035]} />)}
      <mesh geometry={g.plane} position={[0, h / 2 + 0.2, 0.02]} scale={[w, h, 1]}><meshBasicMaterial map={tex} toneMapped={false} /></mesh>
      <mesh geometry={g.plane} position={[0, h / 2 + 0.2, -0.02]} rotation-y={Math.PI} scale={[w, h, 1]}><meshBasicMaterial map={tex} toneMapped={false} /></mesh>
    </group>
  );
};
let FACADE_T: THREE.CanvasTexture | null = null;
const ExteriorProp: React.FC = () => {
  const {M} = res(); const g = GEO();
  const lamps = [-34, -18, 18, 34];
  const sign = useMemo(() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 160; const x = c.getContext('2d')!; x.fillStyle = '#0d0d12'; x.fillRect(0, 0, 1024, 160); x.fillStyle = '#e11d28'; x.fillRect(0, 0, 1024, 12); x.fillStyle = '#fff'; x.font = '800 118px "Barlow Condensed", sans-serif'; x.textAlign = 'center'; x.fillText('OLD TRAFFORD', 512, 132); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }, []);
  void FACADE_T;
  return (
    <group>
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.01, -135]}><planeGeometry args={[220, 90]} /><meshLambertMaterial color="#3a3d46" /></mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, 0.02, -102]}><planeGeometry args={[220, 4]} /><meshLambertMaterial color="#555963" /></mesh>
      <mesh geometry={g.plane} position={[0, 20, -93.6]} rotation-y={Math.PI} scale={[34, 5.2, 1]}><meshBasicMaterial map={sign} toneMapped={false} /></mesh>
      {[-24, 0, 24].map((x, i) => <mesh key={i} geometry={g.box} material={M.cabInside} position={[x, 3.2, -93.7]} scale={[8, 6.4, 0.4]} />)}
      {[-24, 0, 24].map((x, i) => <mesh key={'g' + i} geometry={g.box} position={[x, 6.9, -93.9]} scale={[8.6, 0.5, 0.3]}><meshBasicMaterial color="#ffd84a" toneMapped={false} /></mesh>)}
      {lamps.map((x, i) => (
        <group key={i} position={[x, 0, -108]}>
          <mesh geometry={g.cyl} material={M.roof} position-y={4.5} scale={[0.14, 9, 0.14]} />
          <sprite scale={[9, 9, 1]} position={[0, 9.2, 0]}><spriteMaterial map={res().glow} color="#ffe6b0" blending={THREE.AdditiveBlending} depthWrite={false} transparent opacity={0.85} toneMapped={false} /></sprite>
        </group>
      ))}
      {Array.from({length: 18}, (_, i) => <mesh key={'f' + i} geometry={g.box} material={M.chairMetal} position={[-34 + i * 4, 0.55, -103]} scale={[3.8, 1.1, 0.08]} />)}
      {[-70, -52, 52, 70, -84, 84].map((x, i) => <mesh key={'b' + i} geometry={g.box} material={M.roof} position={[x, 7 + (i % 3) * 3, -170]} scale={[14, 14 + (i % 3) * 6, 10]} />)}
    </group>
  );
};
const Cards: React.FC<{pos: V3; t: number}> = ({pos, t}) => {
  const {M} = res(); const g = GEO();
  return (
    <group position={pos}>
      {Array.from({length: 44}, (_, i) => { const h1 = hash(i, 1, 7), h2 = hash(i, 2, 7), h3 = hash(i, 3, 7); const f = ((t * (0.5 + h3 * 0.5) + h1) % 1); return <mesh key={i} geometry={g.plane} material={i % 2 ? M.cardY : M.cardR} position={[(h1 - 0.5) * 3.2, 3.6 - f * 3.4, (h2 - 0.5) * 3.2]} rotation={[f * 9 + i, f * 7, i]} scale={[0.2, 0.3, 1]} />; })}
    </group>
  );
};
const CupProp: React.FC<{pos: V3; kind: 'cup' | 'plate'; ry: number}> = ({pos, kind, ry}) => {
  const {M} = res(); const g = GEO();
  if (kind === 'plate') return (
    <group position={pos} rotation-y={ry}>
      <mesh geometry={g.plane} position={[0, 0, 0]} scale={[1.2, 1.2, 1]}><meshBasicMaterial map={plateTex()} transparent toneMapped={false} side={THREE.DoubleSide} /></mesh>
    </group>
  );
  return (
    <group position={pos} rotation-y={ry}>
      <mesh geometry={g.cyl} material={M.cupGold} position-y={-0.34} scale={[0.17, 0.08, 0.17]} />
      <mesh geometry={g.cyl} material={M.cupGold} position-y={-0.18} scale={[0.05, 0.28, 0.05]} />
      <mesh geometry={g.sph} material={M.cupGold} position-y={0.12} scale={[0.26, 0.26, 0.26]} />
      {[1, -1].map((s) => <mesh key={s} geometry={g.ring} material={M.cupGold} position={[s * 0.28, 0.12, 0]} scale={0.1} />)}
    </group>
  );
};
const Wheelchair: React.FC<{ph: number}> = ({ph}) => {
  const {M} = res(); const g = GEO();
  return (
    <group>
      <mesh geometry={g.box} material={M.chairMetal} castShadow position={[0, 0.4, 0]} scale={[0.56, 0.05, 0.5]} />
      <mesh geometry={g.box} material={M.chairMetal} castShadow position={[0, 0.78, -0.26]} scale={[0.56, 0.7, 0.05]} />
      <mesh geometry={g.box} material={M.chairMetal} position={[0, 1.15, -0.34]} scale={[0.56, 0.04, 0.12]} />
      {[1, -1].map((sd) => (
        <group key={sd}>
          <group position={[sd * 0.36, 0.3, -0.05]} rotation-x={ph}>
            <mesh geometry={g.ring} material={M.chairTire} castShadow rotation-y={Math.PI / 2} scale={0.3} />
            {[0, 1, 2, 3, 4, 5].map((i) => <mesh key={i} geometry={g.box} material={M.chairMetal} rotation-x={(i * Math.PI) / 6} position={[sd * 0.0, 0, 0]} scale={[0.02, 0.58, 0.02]} />)}
          </group>
          <mesh geometry={g.ring} material={M.chairTire} castShadow position={[sd * 0.24, 0.1, 0.52]} rotation-y={Math.PI / 2} scale={0.1} />
          <mesh geometry={g.box} material={M.chairMetal} position={[sd * 0.24, 0.22, 0.4]} scale={[0.03, 0.3, 0.03]} />
          <mesh geometry={g.box} material={M.chairMetal} position={[sd * 0.26, 0.15, 0.62]} scale={[0.1, 0.03, 0.18]} />
        </group>
      ))}
    </group>
  );
};
const Pogo: React.FC = () => {
  const {M} = res(); const g = GEO();
  return (
    <group>
      <mesh geometry={g.cyl} material={M.pogoRed} castShadow position={[0, 0.5, 0.2]} scale={[0.035, 1.0, 0.035]} />
      <mesh geometry={g.cyl} material={M.chairMetal} position={[0, 0.07, 0.2]} scale={[0.07, 0.14, 0.07]} />
      <mesh geometry={g.box} material={M.pogoRed} castShadow position={[0, 1.02, 0.2]} scale={[0.5, 0.04, 0.04]} />
      {[1, -1].map((sd) => <mesh key={sd} geometry={g.box} material={M.pogoRed} position={[sd * 0.1, 0.3, 0.2]} scale={[0.1, 0.03, 0.1]} />)}
      <mesh geometry={g.cyl} material={M.chairMetal} position={[0, 0.2, 0.2]} scale={[0.05, 0.16, 0.05]} />
    </group>
  );
};

const FUR: V3[] = [[0.3, 0.2, 0.1], [-0.32, 0.05, 0.12], [0.28, -0.25, 0.14], [-0.25, -0.3, 0.1], [0.1, 0.42, 0.05], [-0.15, 0.4, 0.06], [0, -0.45, 0.05], [0.33, 0.35, -0.05]];
// ---------------------------------------------------------------- the sloth
const Sloth: React.FC<{s: SlothS; t: number}> = ({s, t}) => {
  const {M} = res(); const g = GEO();
  if (!s.vis) return null;
  const sw = Math.sin(t * 0.7) * s.sway;
  const hang = s.mode === 'hang', lie = s.mode === 'lie';
  const rootY = hang ? (s.hangH ?? 2.44) / s.scale - 1.13 : lie ? 0.5 : 0.62;
  const armUp = hang ? Math.PI - 0.18 : 0;
  const wv = s.wave * Math.sin(t * 0.8);
  const armsRot = (sd: number): [number, number, number] => {
    if (hang) return sd === 1 || !s.hug ? [0, 0, sd * armUp] : [-0.7, 0, -sd * 0.7 * -1];
    if (lie) return [-2.2 + wv * 0.6 * sd, 0, sd * (0.5 + 0.4 * wv)];
    return s.hug ? [-1.1, 0, sd * 0.35] : [-0.4, 0, sd * 0.2];
  };
  const legRot = (sd: number): [number, number, number] => (hang ? [0.15 * sd * sw, 0, sd * 0.1] : lie ? [-1.9 + wv * 0.5 * sd, 0, sd * 0.3] : [-1.3, 0, sd * 0.15]);
  const eyeY = (v: number) => 0.03 + 0.05 * clamp(v);
  const yawnA = s.yawn, mouthOpen = yawnA > 0.02;
  return (
    <group position={[s.pos[0], s.pos[1] + rootY * s.scale * 0, s.pos[2]]} rotation-y={s.ry} scale={s.scale}>
      <group position-y={rootY} rotation={[lie ? -1.35 : 0, 0, sw * 0.5]}>
        {/* body */}
        <mesh geometry={g.sph} material={M.fur} castShadow position={[0, 0, 0]} scale={[0.42, 0.52, 0.36]} />
        <mesh geometry={g.sph} material={M.furLight} position={[0, -0.02, 0.17]} scale={[0.3, 0.4, 0.2]} />
        {FUR.map((q, i) => (
          <mesh key={i} geometry={g.sph} material={i % 2 ? M.fur : M.furDark} position={q as V3} scale={[0.1, 0.11, 0.1]} />
        ))}
        {/* head */}
        <group position={[0, 0.66 + (mouthOpen ? 0.02 : 0), 0.08]} rotation={[s.tilt - yawnA * 0.35, s.head, 0]}>
          <mesh geometry={g.sph} material={M.fur} castShadow scale={[0.3, 0.27, 0.27]} />
          <mesh geometry={g.sph} material={M.face} position={[0, -0.01, 0.17]} scale={[0.26, 0.23, 0.14]} />
          {[1, -1].map((sd) => (
            <group key={sd} position={[sd * 0.105, 0.035, 0.285]} rotation-z={-sd * 0.45}>
              <mesh geometry={g.sph} material={M.patch} scale={[0.09, 0.056, 0.03]} />
              <mesh geometry={g.sph} material={M.eye} position={[0, 0, 0.02]} scale={[0.042, 0.042, 0.02]} />
              <mesh geometry={g.sph} material={M.pupil} position={[0, 0, 0.034]} scale={[0.026, 0.004 + 0.034 * clamp(sd === 1 ? s.eyesL : s.eyesR), 0.012]} />
            </group>
          ))}
          <mesh geometry={g.sph} material={M.black} position={[0, -0.03, 0.315]} scale={[0.05, 0.034, 0.03]} />
          {s.smile > 0 && !mouthOpen ? <mesh geometry={g.tor} material={M.mouth} position={[0, -0.06, 0.305]} rotation-z={Math.PI} scale={[0.05 + 0.03 * s.smile, 0.04, 0.03]} /> : null}
          {mouthOpen ? <mesh geometry={g.sph} material={M.mouth} position={[0, -0.09, 0.3]} scale={[0.06 + 0.07 * yawnA, 0.03 + 0.09 * yawnA, 0.05]} /> : null}
          {s.chew > 0 ? (
            <group position={[0.03, -0.07 + 0.012 * Math.sin(t * 4.5), 0.315]} rotation-z={0.6 + 0.2 * Math.sin(t * 4.5)}>
              <mesh geometry={g.sph} material={M.leaf} scale={[0.07, 0.025, 0.045]} />
            </group>
          ) : null}
          {s.medal ? <mesh geometry={g.cyl} material={M.medal} position={[0, -0.33, 0.2]} rotation-x={Math.PI / 2} scale={[0.11, 0.015, 0.11]} /> : null}
        </group>
        {/* arms */}
        {[1, -1].map((sd) => (
          <group key={'a' + sd} position={[sd * 0.38, 0.28, 0]} rotation={armsRot(sd)}>
            <mesh geometry={g.cap} material={M.fur} castShadow position-y={-0.32} scale={[0.075, 0.28, 0.075]} />
            {[-1, 0, 1].map((c) => <mesh key={c} geometry={g.cone} material={M.claw} position={[c * 0.035, -0.85, 0]} rotation-x={Math.PI} scale={[0.018, 0.14, 0.018]} />)}
          </group>
        ))}
        {/* legs */}
        {[1, -1].map((sd) => (
          <group key={'g' + sd} position={[sd * 0.2, -0.38, 0]} rotation={legRot(sd)}>
            <mesh geometry={g.cap} material={M.fur} castShadow position-y={-0.22} scale={[0.09, 0.17, 0.09]} />
            {[-1, 0, 1].map((c) => <mesh key={c} geometry={g.cone} material={M.claw} position={[c * 0.03, -0.55, 0.01]} rotation-x={Math.PI} scale={[0.016, 0.1, 0.016]} />)}
          </group>
        ))}
      </group>
    </group>
  );
};

// ---------------------------------------------------------------- goal + net
const NET = {W: 7.32, Hh: 2.44, D: 2.0};
const NetMesh: React.FC<{goal: 'N' | 'S'; t: number; imps: Impact[]}> = ({goal, t, imps}) => {
  const {M} = res();
  const geom = useMemo(() => { const gm = new THREE.PlaneGeometry(NET.W, NET.Hh, 26, 12); const uv = gm.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * NET.W) / 0.22, (uv.getY(i) * NET.Hh) / 0.22); gm.userData.base = Float32Array.from(gm.attributes.position.array as Float32Array); return gm; }, []);
  const base = geom.userData.base as Float32Array; const pos = geom.attributes.position as THREE.BufferAttribute; const arr = pos.array as Float32Array;
  const mine = imps.filter((i) => i.goal === goal);
  for (let i = 0; i < pos.count; i++) {
    const x = base[i * 3], y = base[i * 3 + 1] + NET.Hh / 2; let d = 0;
    for (const im of mine) { const dt = t - im.t0; if (dt < 0 || dt > 3) continue; const r = Math.hypot(x - im.u, y - im.v); d += im.amp * (Math.exp(-(r * r) / 1.6) * Math.exp(-dt * 2.6) * (0.65 + 0.35 * Math.cos(dt * 13)) + 0.3 * Math.exp(-dt * 2.2) * Math.exp(-r * 0.45) * Math.cos(dt * 17 - r * 3.4)); }
    arr[i * 3 + 2] = d;
  }
  pos.needsUpdate = true;
  return <mesh geometry={geom} material={M.net} position={[0, NET.Hh / 2, NET.D]} />;
};
const Goal: React.FC<{goal: 'N' | 'S'; t: number; imps: Impact[]}> = ({goal, t, imps}) => {
  const {M} = res(); const g = GEO(); const r = 0.07;
  return (
    <group position={[0, 0, (goal === 'N' ? 1 : -1) * 52.5]} rotation-y={goal === 'N' ? 0 : Math.PI}>
      <mesh material={M.post} castShadow position={[-NET.W / 2, NET.Hh / 2, 0]} scale={[r, NET.Hh, r]} geometry={g.cyl} />
      <mesh material={M.post} castShadow position={[NET.W / 2, NET.Hh / 2, 0]} scale={[r, NET.Hh, r]} geometry={g.cyl} />
      <mesh material={M.post} castShadow position={[0, NET.Hh, 0]} rotation-z={Math.PI / 2} scale={[r, NET.W + 0.14, r]} geometry={g.cyl} />
      <mesh material={M.post} position={[-NET.W / 2, NET.Hh / 2, NET.D]} scale={[0.04, NET.Hh, 0.04]} geometry={g.cyl} />
      <mesh material={M.post} position={[NET.W / 2, NET.Hh / 2, NET.D]} scale={[0.04, NET.Hh, 0.04]} geometry={g.cyl} />
      <mesh material={M.post} position={[0, NET.Hh, NET.D]} rotation-z={Math.PI / 2} scale={[0.03, NET.W, 0.03]} geometry={g.cyl} />
      <NetMesh goal={goal} t={t} imps={imps} />
      {[1, -1].map((sd) => <mesh key={sd} material={M.net} geometry={g.plane} position={[sd * NET.W / 2, NET.Hh / 2, NET.D / 2]} rotation-y={Math.PI / 2} scale={[NET.D, NET.Hh, 1]} />)}
      <mesh material={M.net} geometry={g.plane} position={[0, NET.Hh, NET.D / 2]} rotation-x={-Math.PI / 2} scale={[NET.W, NET.D, 1]} />
    </group>
  );
};

// ---------------------------------------------------------------- stadium, grass, lights
const FlagPole: React.FC<{x: number; z: number}> = ({x, z}) => {
  const g = GEO();
  return (
    <group position={[x, 0, z]}>
      <mesh geometry={g.cyl} castShadow scale={[0.03, 1.5, 0.03]} position-y={0.75}><meshLambertMaterial color="#f3f3f3" /></mesh>
      <mesh geometry={g.box} castShadow scale={[0.42, 0.28, 0.02]} position={[0.2, 1.36, 0]}><meshLambertMaterial color="#e11d28" side={THREE.DoubleSide} /></mesh>
    </group>
  );
};
const Stadium: React.FC = () => {
  const {M} = res(); const g = GEO();
  const bokeh = useMemo(() => { const r = mulberry(8); return Array.from({length: 46}, () => { const a = r() * 6.28; const rad = 70 + r() * 20; return {x: Math.cos(a) * rad, y: 26 + r() * 16, z: Math.sin(a) * rad * 1.15, s: 3 + r() * 5, o: 0.25 + r() * 0.4}; }); }, []);
  return (
    <group>
      {STANDS.map((s, i) => (
        <group key={i} rotation-y={s.ry}>
          {Array.from({length: 15}, (_, r) => (
            <mesh key={r} geometry={g.box} material={M.step[r % 2]} position={[0, rowTop(r) / 2 - 0.02, s.d + rowZ(r)]} scale={[s.w, rowTop(r), 0.95]} />
          ))}
          <mesh geometry={g.box} material={M.wall} position={[0, 0.5, s.d]} scale={[s.w, 1.0, 0.4]} />
          <mesh geometry={g.plane} material={M.stand} position={[0, 15.6, s.d + 23]} rotation-x={Math.PI / 4.6} scale={[s.w, 17, 1]} />
          <mesh geometry={g.box} material={M.wall} position={[0, 22, s.d + 33]} scale={[s.w + 6, 44, 1]} />
          <mesh geometry={g.box} material={M.roof} position={[0, 27, s.d + 20]} rotation-x={-0.12} scale={[s.w + 6, 0.8, 24]} />
          <mesh geometry={g.box} position={[0, 26.3, s.d + 9.2]} scale={[s.w * 0.9, 0.3, 0.3]}><meshBasicMaterial color="#e8f0ff" toneMapped={false} /></mesh>
        </group>
      ))}
      {[-1, 1].map((d) => <mesh key={'bz' + d} geometry={g.plane} material={M.board} position={[0, 0.58, d * 57.8]} rotation-y={d > 0 ? Math.PI : 0} scale={[76, 1.16, 1]} />)}
      {[-1, 1].map((d) => <mesh key={'bx' + d} geometry={g.plane} material={M.board} position={[d * 37.8, 0.58, 0]} rotation-y={d > 0 ? -Math.PI / 2 : Math.PI / 2} scale={[116, 1.16, 1]} />)}
      {[[-34, -52.5], [34, -52.5], [-34, 52.5], [34, 52.5]].map(([x, z], i) => <FlagPole key={i} x={x} z={z} />)}
      {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([sx, sz], i) => {
        const x = sx * 64, z = sz * 82; const yaw = Math.atan2(-x, -z);
        return (
          <group key={i} position={[x, 0, z]}>
            <mesh geometry={g.cyl} material={M.roof} position-y={24} scale={[0.8, 48, 0.8]} />
            <group position-y={49} rotation-y={yaw}>
              <mesh geometry={g.box} scale={[12, 7.5, 0.8]}><meshBasicMaterial map={res().lamp} toneMapped={false} /></mesh>
              <sprite scale={[70, 70, 1]} position={[0, 0, 2]}><spriteMaterial map={res().glow} color="#fff0d0" blending={THREE.AdditiveBlending} depthWrite={false} transparent opacity={0.9} toneMapped={false} /></sprite>
            </group>
          </group>
        );
      })}
      {bokeh.map((b, i) => <sprite key={i} position={[b.x, b.y, b.z]} scale={[b.s, b.s, 1]}><spriteMaterial map={res().glow} color="#fff4dd" blending={THREE.AdditiveBlending} depthWrite={false} transparent opacity={b.o} toneMapped={false} /></sprite>)}
    </group>
  );
};

// Realistic turf: many thin, tapered, curved blades (3 segments each), dark at the root and light at the tip
const BLADE = (() => {
  let g: THREE.BufferGeometry | null = null;
  return () => {
    if (g) return g;
    g = new THREE.BufferGeometry();
    const pos: number[] = [], col: number[] = [], idx: number[] = [], nor: number[] = [];
    const SEG = 3;
    for (let i = 0; i <= SEG; i++) {
      const t = i / SEG; const hw = 0.5 * (1 - 0.9 * Math.pow(t, 1.3)); const bend = 0.55 * t * t;
      const c = 0.5 + 0.7 * t;
      pos.push(-hw, t, bend, hw, t, bend); col.push(c, c, c * 0.92, c, c, c * 0.92); nor.push(0, 0.4, 1, 0, 0.4, 1);
    }
    for (let i = 0; i < SEG; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    g.setIndex(idx); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    return g;
  };
})();
const hash = (a: number, b: number, c: number) => { let h = (a * 374761393 + b * 668265263 + c * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177; h ^= h >>> 16; return (h >>> 0) / 4294967296; };
const Grass: React.FC<{cx: number; cz: number; tall: boolean}> = ({cx, cz, tall}) => {
  const ref = React.useRef<THREE.InstancedMesh>(null!);
  const N = 34000;
  const CELL = tall ? 0.085 : 0.1, HALF = tall ? 7.5 : 8.5;
  const mat = useMemo(() => new THREE.MeshLambertMaterial({vertexColors: true, side: THREE.DoubleSide, color: '#ffffff'}), []);
  const gx = Math.round(cx / 2) * 2, gz = Math.round(cz / 2) * 2;
  React.useLayoutEffect(() => {
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3(), e = new THREE.Euler(), col = new THREE.Color();
    const i0 = Math.round((gx - HALF) / CELL), i1 = Math.round((gx + HALF) / CELL), j0 = Math.round((gz - HALF) / CELL), j1 = Math.round((gz + HALF) / CELL);
    let n = 0;
    for (let i = i0; i < i1 && n < N; i++) for (let j = j0; j < j1 && n < N; j++) {
      const x = (i + hash(i, j, 1)) * CELL, z = (j + hash(i, j, 2)) * CELL;
      if (Math.abs(x) > 34 || Math.abs(z) > 52.5) continue;
      const dx = x - gx, dz = z - gz; if (dx * dx + dz * dz > HALF * HALF) continue;
      const patch = 0.75 + 0.5 * hash(Math.floor(x * 1.3), Math.floor(z * 1.3), 12);   // clumps of longer / shorter grass
      const h = (tall ? 0.16 : 0.055) * patch * (0.7 + hash(i, j, 5) * 0.7);
      const w = 0.016 + hash(i, j, 6) * 0.012;
      p.set(x, -0.005, z); sc.set(w, h, h * (0.5 + hash(i, j, 13)));
      e.set((hash(i, j, 7) - 0.5) * 0.5, hash(i, j, 8) * 6.28, (hash(i, j, 9) - 0.5) * 0.35); q.setFromEuler(e);
      m.compose(p, q, sc); ref.current.setMatrixAt(n, m);
      const stripe = Math.floor((z + 62.5) / 7.5) % 2; const v = (stripe ? 1.06 : 0.92) * (0.85 + hash(i, j, 10) * 0.3);
      col.setRGB(0.27 * v, 0.7 * v, 0.24 * v); ref.current.setColorAt(n, col);
      n++;
    }
    ref.current.count = n; ref.current.instanceMatrix.needsUpdate = true; if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
  }, [gx, gz, tall]);
  return <instancedMesh ref={ref} args={[BLADE(), mat, N]} frustumCulled={false} receiveShadow />;
};
// the tree the sloth hangs from in the hook: trunk, one long horizontal limb and a leafy crown
const Tree: React.FC = () => {
  const g = GEO();
  const bark = useMemo(() => new THREE.MeshLambertMaterial({color: '#5a3d26'}), []);
  const leafA = useMemo(() => new THREE.MeshLambertMaterial({color: '#2f8f3a'}), []);
  const leafB = useMemo(() => new THREE.MeshLambertMaterial({color: '#3fa84a'}), []);
  const blobs = useMemo(() => { const r = mulberry(4); return Array.from({length: 26}, () => ({x: -2.6 + (r() - 0.5) * 3.6, y: 4.2 + r() * 2.4, z: (r() - 0.5) * 3.4, s: 0.7 + r() * 0.9, b: r() < 0.5})); }, []);
  return (
    <group>
      <mesh geometry={g.cyl} material={bark} castShadow position={[-2.1, 1.9, 0]} scale={[0.3, 3.8, 0.3]} rotation-z={0.03} />
      <mesh geometry={g.cyl} material={bark} castShadow position={[-2.1, 0.12, 0]} scale={[0.5, 0.3, 0.5]} />
      <mesh geometry={g.cyl} material={bark} castShadow position={[0.1, 3.38, 0]} scale={[0.09, 4.7, 0.09]} rotation-z={Math.PI / 2 - 0.02} />
      <mesh geometry={g.cyl} material={bark} castShadow position={[-2.3, 4.3, 0.2]} scale={[0.09, 2.2, 0.09]} rotation-z={-0.7} />
      {blobs.map((b, i) => <mesh key={i} geometry={g.sph} material={b.b ? leafA : leafB} castShadow position={[b.x, b.y, b.z]} scale={b.s} />)}
      {[0.5, 1.4, 2.3].map((x, i) => <mesh key={i} geometry={g.sph} material={leafB} castShadow position={[x - 0.3, 3.6 + (i % 2) * 0.1, 0.15 * (i - 1)]} scale={[0.35, 0.18, 0.3]} />)}
    </group>
  );
};

const Rig: React.FC<{S: FrameState}> = ({S}) => {
  const camera = useThree((st) => st.camera) as THREE.PerspectiveCamera;
  let amp = 0; // small shake right after the ball hits the net
  amp = S.shakeN > 0 || S.shakeS > 0 ? 0.05 * Math.exp(-Math.max(S.shakeN, S.shakeS) * 8) : 0;
  camera.position.set(S.cam.p[0] + Math.sin(S.t * 91) * amp, S.cam.p[1] + Math.sin(S.t * 77) * amp, S.cam.p[2]);
  camera.fov = S.cam.fov; camera.near = 0.15; camera.far = 400; camera.lookAt(...S.cam.l); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  return null;
};
const Lights: React.FC<{S: FrameState}> = ({S}) => {
  const tgt = useMemo(() => new THREE.Object3D(), []); const ctgt = useMemo(() => new THREE.Object3D(), []);
  tgt.position.set(S.focus[0], 0, S.focus[2]); tgt.updateMatrixWorld(); ctgt.position.set(...S.cam.l); ctgt.updateMatrixWorld();
  return (
    <>
      <hemisphereLight args={['#aebcff', '#3c6a38', 0.85]} />
      <directionalLight position={[S.cam.p[0], S.cam.p[1] + 3, S.cam.p[2]]} target={ctgt} intensity={0.4} color="#fff6e8" /><primitive object={ctgt} />
      <directionalLight castShadow position={[S.focus[0] - 14, 26, S.focus[2] - 12]} target={tgt} intensity={3.1} color="#fff3dc" shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} shadow-camera-near={4} shadow-camera-far={80} shadow-bias={-0.0004} shadow-normalBias={0.04} />
      <primitive object={tgt} />
    </>
  );
};

const GroundRing: React.FC<{x: number; z: number; r: number; a: number}> = ({x, z, r, a}) => (
  <mesh position={[x, 0.05, z]} rotation-x={-Math.PI / 2}>
    <ringGeometry args={[r * 0.88, r, 64]} />
    <meshBasicMaterial color="#ffd23a" transparent opacity={0.9 * a} depthWrite={false} toneMapped={false} />
  </mesh>
);

export const World: React.FC<{S: FrameState; imps: Impact[]}> = ({S, imps}) => {
  const {M} = res(); const g = GEO();
  return (
    <>
      <color attach="background" args={['#0a1124']} /><fogExp2 attach="fog" args={['#0d1630', 0.0042]} />
      <Rig S={S} /><Lights S={S} />
      <mesh rotation-x={-Math.PI / 2} receiveShadow material={M.pitch}><planeGeometry args={[88, 125]} /></mesh>
      <mesh rotation-x={-Math.PI / 2} position-y={-0.02}><planeGeometry args={[400, 400]} /><meshBasicMaterial color="#3a9a4a" /></mesh>
      <Stadium /><Crowd t={S.t} exc={S.crowd.exc} slump={S.crowd.slump} /><Grass cx={S.cam.l[0]} cz={S.cam.l[2]} tall={S.tall} />{S.tree ? <Tree /> : null}{S.props.board ? <Whiteboard {...S.props.board} /> : null}{S.props.sandwich ? <Sandwich {...S.props.sandwich} /> : null}{S.props.varBooth ? <VarBooth /> : null}{S.props.press ? <PressTable /> : null}{S.props.cover && S.props.cover.u < 0.98 ? <Cover {...S.props.cover} /> : null}{S.props.flag ? <Flag a={S.props.flag.a} pos={S.props.flag.pos} /> : null}{S.props.sign ? <SignProp {...S.props.sign} /> : null}{S.props.frame ? <BagFrame {...S.props.frame} /> : null}{S.props.outside ? <ExteriorProp /> : null}{(S.props.banners ?? []).map((b, i) => <BannerProp key={'bn' + i} {...b} t={S.t} />)}{S.props.cards ? <Cards pos={S.props.cards.pos} t={S.t} /> : null}{S.props.cup ? <CupProp {...S.props.cup} /> : null}{S.ring ? <GroundRing {...S.ring} /> : null}
      <Goal goal="N" t={S.t} imps={imps} /><Goal goal="S" t={S.t} imps={imps} />
      {S.players.map((p) => (p.vis ? <Toon key={'p' + p.id} p={p} t={S.t} /> : null))}
      <Sloth s={S.sloth} t={S.t} />
      {S.ball.vis ? <mesh geometry={g.sph} material={M.ball} castShadow position={S.ball.pos} rotation={S.ball.rot} scale={0.26} /> : null}
    </>
  );
};
