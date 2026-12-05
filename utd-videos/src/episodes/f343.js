// "Best formation explained for idiots" — 3-4-3 (red, United) vs a 4-4-2 (blue). 3D version.
// Normalised pitch coords: x 0..1 left→right, y 0 = rival goal (far) … 1 = our goal (near camera).
export const OURS = {
  att: {GK: [.5, .93], LCB: [.28, .68], CCB: [.5, .71], RCB: [.72, .68], LWB: [.07, .5], LCM: [.38, .53], RCM: [.62, .53], RWB: [.93, .5], LW: [.2, .36], ST: [.5, .34], RW: [.8, .36]},
  def: {GK: [.5, .93], LCB: [.3, .74], CCB: [.5, .76], RCB: [.7, .74], LWB: [.08, .72], RWB: [.92, .72], LW: [.16, .6], LCM: [.38, .6], RCM: [.62, .6], RW: [.84, .6], ST: [.5, .46]},
};
export const RIVALS = {rGK: [.5, .1], rLB: [.14, .27], rLCB: [.38, .25], rRCB: [.62, .25], rRB: [.86, .27], rLM: [.17, .43], rLCM: [.39, .43], rRCM: [.61, .43], rRM: [.83, .43], rS1: [.42, .58], rS2: [.58, .58]};
export const NUM = {GK: 1, LCB: 4, CCB: 5, RCB: 6, LWB: 3, LCM: 8, RCM: 7, RWB: 2, LW: 11, ST: 9, RW: 10, rGK: 1, rLB: 3, rLCB: 4, rRCB: 5, rRB: 2, rLM: 11, rLCM: 6, rRCM: 8, rRM: 7, rS1: 9, rS2: 10};
export const TAG = {rGK: 'GK', rLB: 'LB', rLCB: 'CB', rRCB: 'CB', rRB: 'RB', rLM: 'LM', rLCM: 'CM', rRCM: 'CM', rRM: 'RM', rS1: 'ST', rS2: 'ST'};

const BACK = ['LCB', 'CCB', 'RCB'], WB = ['LWB', 'RWB'], MID = ['LCM', 'RCM'], FRONT = ['LW', 'ST', 'RW'];
const OUR = Object.keys(OURS.att), RIV = Object.keys(RIVALS);
const Y = '#ffd21f', R = '#ff4a4a', G = '#5ee07a', B = '#4db8ff';

export default {
  title: 'Best formation: 3-4-3 (explained for idiots)',
  scenes: [
    {id: '01', beats: [
      {text: 'STOP SCROLLING!', cap: '{r|STOP} SCROLLING!', cam: {k: 'front', f: [.5, .4], d: 10}, flash: true, an: {ST: 'point'}, crowd: 'jump'},
      {text: 'The BEST formation in football. Explained for IDIOTS.', cap: 'THE {y|BEST} FORMATION. EXPLAINED FOR {r|IDIOTS}', cam: {k: 'z', f: [.5, .46], w: 40, el: 52}, an: Object.fromEntries(OUR.map((i) => [i, 'shrug']))},
      {text: 'Even a United defender can follow this.', cap: 'EVEN A {r|UNITED DEFENDER} CAN FOLLOW', cam: {k: 'z', f: [.5, .7], w: 26, el: 38}, hl: BACK, an: {LCB: 'think', CCB: 'shrug', RCB: 'think'}, labels: [{at: 'CCB', text: 'UNITED DEFENDER', c: R}]},
      {text: 'Three. Four. THREE!', cap: '', cam: {k: 'z', f: [.5, .46], w: 40, el: 54, az: 18}, big: {text: '3-4-3', c: Y}, flash: true, sfx: 'roar', crowd: 'jump', an: Object.fromEntries(OUR.map((i) => [i, 'celebrate']))},
      {text: 'Yes. Three centre-backs. Relax.', cap: 'YES. {y|THREE} CENTRE-BACKS. RELAX.', cam: {k: 'z', f: [.5, .7], w: 26, el: 40, az: -14}, hl: BACK},
      {text: "We're playing against a four-four-two.", cap: 'VS A {b|4-4-2}', cam: {k: 'z', f: [.5, .42], w: 40, el: 70}, hl: RIV.filter((i) => i !== 'rGK'), labels: [{at: [.5, .16], text: 'THEIR 4-4-2', c: B}]},
    ]},
    {id: '02', beats: [
      {text: 'Their two strikers attack our three centre-backs.', cap: 'THEIR {b|2 STRIKERS} ATTACK OUR {y|3 CBs}', cam: {k: 'z', f: [.5, .64], w: 32, el: 40}, hl: [...BACK, 'rS1', 'rS2'], posTo: {rS1: [.4, .64], rS2: [.6, .64]}, arrows: [{from: 'rS1', to: 'LCB', c: B}, {from: 'rS2', to: 'RCB', c: B}]},
      {text: 'Three versus two! One EXTRA man, always!', cap: '{g|3 v 2}! ONE {g|EXTRA} MAN!', cam: {k: 'z', f: [.5, .64], w: 32, el: 62}, hl: [...BACK, 'rS1', 'rS2'], labels: [{at: [.5, .79], text: '+1 EXTRA MAN', c: G}], flash: true},
      {text: 'In theory.', cap: 'IN {r|THEORY}', cam: {k: 'z', f: [.5, .68], w: 24, el: 36}, hl: BACK, an: {LCB: 'shrug', CCB: 'shrug', RCB: 'shrug'}},
      {text: 'Hahaha!', cap: '{y|HAHAHA!}', cam: {k: 'z', f: [.5, .62], w: 40, el: 50, az: 24}, an: {LCB: 'dance', CCB: 'dance', RCB: 'dance', rS1: 'dance', rS2: 'dance'}, shake: 0.05, crowd: 'jump'},
      {text: 'Seriously though: one steps up, two cover.', cap: 'ONE STEPS UP. TWO {g|COVER}', cam: {k: 'z', f: [.5, .64], w: 32, el: 56}, hl: BACK, posTo: {CCB: [.5, .6]}, arrows: [{from: 'CCB', to: [.5, .56], c: G}], labels: [{at: 'LCB', text: 'COVER', c: G}, {at: 'RCB', text: 'COVER', c: G}]},
      {text: 'Nobody is exposed.', cap: 'NOBODY IS {g|EXPOSED}', cam: {k: 'z', f: [.5, .68], w: 30, el: 40, az: 16}, hl: BACK},
      {text: 'Except... HIM.', cap: 'EXCEPT... {r|HIM}', cam: {k: 'z', f: [.68, .7], w: 20, el: 38}, ring: ['RCB'], hl: ['RCB'], labels: [{at: 'RCB', text: 'EXPOSED', c: R}], posTo: {rS2: [.66, .72]}},
      {text: 'Yes. Him.', cap: '{r|YES. HIM.}', cam: {k: 'z', f: [.72, .74], w: 22, el: 34}, ring: ['RCB'], an: {RCB: 'panic', rS2: 'sprint'}, posTo: {rS2: [.74, .8]}},
    ]},
    {id: '03', beats: [
      {text: 'Now the wing-backs! Left and right!', cap: 'NOW THE {y|WING-BACKS}', cam: {k: 'z', f: [.5, .5], w: 40, el: 58}, hl: WB, labels: [{at: 'LWB', text: 'LEFT', c: Y}, {at: 'RWB', text: 'RIGHT', c: Y}]},
      {text: 'Defender AND winger!', cap: '{b|DEFENDER} AND {g|WINGER}', cam: {k: 'z', f: [.5, .5], w: 40, el: 70}, hl: WB, arrows: [{from: [.07, .5], to: [.07, .72], c: B}, {from: [.93, .5], to: [.93, .72], c: B}, {from: [.07, .5], to: [.07, .3], c: G}, {from: [.93, .5], to: [.93, .3], c: G}]},
      {text: 'They sprint ninety minutes.', cap: 'THEY SPRINT {y|90 MINUTES}', cam: {k: 'z', f: [.5, .5], w: 40, el: 54, az: 22}, hl: WB, an: {LWB: 'sprint', RWB: 'sprint'}, osc: {LWB: [0, .12, 4], RWB: [0, .12, 4]}},
      {text: 'Up, down, up, down, up, down!', cap: 'UP. DOWN. UP. DOWN. UP. DOWN.', cam: {k: 'z', f: [.5, .5], w: 40, el: 70}, hl: WB, an: {LWB: 'sprint', RWB: 'sprint'}, osc: {LWB: [0, .2, 9], RWB: [0, .2, 9]}, big: {text: '90′', c: '#ffffff'}},
      {text: 'Nobody asks how they feel.', cap: 'NOBODY ASKS HOW THEY {r|FEEL}', cam: {k: 'z', f: [.12, .52], w: 18, el: 32, az: -14}, hl: ['LWB'], an: {LWB: 'shrug'}, labels: [{at: 'LWB', text: 'EXHAUSTED', c: R}]},
      {text: 'Each one faces their winger, one on one!', cap: '{y|1 v 1} VS THEIR WINGER', cam: {k: 'z', f: [.5, .5], w: 40, el: 56, az: -20}, hl: ['LWB', 'rLM', 'RWB', 'rRM'], lines: [['LWB', 'rLM', Y], ['RWB', 'rRM', Y]]},
      {text: 'And ours has the whole flank.', cap: 'OURS HAS THE {g|WHOLE FLANK}', cam: {k: 'z', f: [.2, .4], w: 28, el: 44, az: -26}, hl: ['LWB'], an: {LWB: 'sprint'}, arrows: [{from: [.04, .56], to: [.04, .18], c: G}], posTo: {LWB: [.05, .3]}},
    ]},
    {id: '04', beats: [
      {text: 'Two central midfielders.', cap: 'TWO {y|CENTRAL} MIDFIELDERS', cam: {k: 'z', f: [.5, .53], w: 28, el: 42}, hl: MID},
      {text: 'THE ENGINE ROOM!', cap: 'THE {y|ENGINE ROOM}!', cam: {k: 'z', f: [.5, .5], w: 24, el: 30}, hl: MID, flash: true, an: {LCM: 'celebrate', RCM: 'celebrate'}, crowd: 'jump', sfx: 'roar'},
      {text: 'Their midfield: two. Our midfield: two. Equal numbers.', cap: '2 v 2. {y|EQUAL} NUMBERS', cam: {k: 'z', f: [.5, .48], w: 28, el: 62}, hl: [...MID, 'rLCM', 'rRCM'], lines: [['LCM', 'rLCM', Y], ['RCM', 'rRCM', Y]], labels: [{at: [.5, .38], text: 'THEIR 2', c: B}, {at: [.5, .6], text: 'OUR 2', c: Y}]},
      {text: 'Fair fight. Terrifying.', cap: 'FAIR FIGHT. {r|TERRIFYING}', cam: {k: 'z', f: [.5, .52], w: 24, el: 30, az: 12}, an: {LCM: 'panic', RCM: 'panic', rLCM: 'shrug', rRCM: 'shrug'}, shake: 0.05},
      {text: 'So the wingers tuck in.', cap: 'THE WINGERS {y|TUCK IN}', cam: {k: 'z', f: [.5, .48], w: 40, el: 66}, hl: ['LW', 'RW'], posTo: {LW: [.36, .45], RW: [.64, .45]}, arrows: [{from: 'LW', to: [.36, .45], c: Y}, {from: 'RW', to: [.64, .45], c: Y}]},
      {text: "Suddenly it's FOUR versus two!", cap: '{g|4 v 2}!', cam: {k: 'z', f: [.5, .48], w: 32, el: 46}, hl: ['LW', 'RW', ...MID], pos: {LW: [.36, .45], RW: [.64, .45]}, big: {text: '4v2', c: G}, flash: true, crowd: 'jump', tri: [['LW', 'LCM', 'RCM'], ['RW', 'RCM', 'LCM']]},
    ]},
    {id: '05', beats: [
      {text: 'Up front: three attackers against their four defenders!', cap: '{y|3 ATTACKERS} VS {b|4 DEFENDERS}', cam: {k: 'z', f: [.5, .32], w: 36, el: 42}, hl: [...FRONT, 'rLB', 'rLCB', 'rRCB', 'rRB']},
      {text: 'Wide forwards pin the full-backs.', cap: 'WIDE FORWARDS {y|PIN} THE FULL-BACKS', cam: {k: 'z', f: [.5, .32], w: 40, el: 56}, hl: ['LW', 'RW', 'rLB', 'rRB'], lines: [['LW', 'rLB', Y], ['RW', 'rRB', Y]]},
      {text: 'The striker, between the centre-backs.', cap: 'STRIKER BETWEEN THE {b|CENTRE-BACKS}', cam: {k: 'z', f: [.5, .28], w: 20, el: 38}, hl: ['ST', 'rLCB', 'rRCB'], tri: [['ST', 'rLCB', 'rRCB']]},
      {text: 'Press high! Swap places! Make TRIANGLES!', cap: 'PRESS HIGH! SWAP PLACES!', cam: {k: 'z', f: [.5, .34], w: 38, el: 62}, hl: FRONT, an: {LW: 'press', RW: 'press', ST: 'press'}, posTo: {LW: [.8, .33], RW: [.2, .33], ST: [.5, .27]}, arrows: [{from: [.3, .39], to: [.7, .39], c: Y}, {from: [.7, .43], to: [.3, .43], c: Y}]},
      {text: 'TRIANGLES EVERYWHERE!', cap: '', cam: {k: 'z', f: [.5, .38], w: 38, el: 70}, big: {text: '△', c: Y}, flash: true, sfx: 'roar', crowd: 'jump', hl: [...FRONT, ...MID], pos: {LW: [.8, .33], RW: [.2, .33], ST: [.5, .27]}, tri: [FRONT, ['LW', 'ST', 'LCM'], ['RW', 'ST', 'RCM'], ['LCM', 'RCM', 'ST']]},
      {text: 'Lose the ball?', cap: 'LOSE THE BALL?', cam: {k: 'z', f: [.5, .26], w: 26, el: 40}, ball: {from: [.5, .3], to: [.42, .21]}, an: {rLCB: 'celebrate'}, pos: {LW: [.8, .33], RW: [.2, .33], ST: [.5, .27]}},
      {text: 'Three players chase it.', cap: '{g|THREE} PLAYERS CHASE IT', cam: {k: 'z', f: [.5, .28], w: 30, el: 58}, hl: FRONT, an: {LW: 'sprint', RW: 'sprint', ST: 'sprint'}, pos: {LW: [.8, .33], RW: [.2, .33], ST: [.5, .27]}, posTo: {LW: [.5, .24], RW: [.36, .22], ST: [.43, .21]}, ball: {from: [.42, .21], to: [.42, .21]}, arrows: [{from: 'LW', to: [.45, .22], c: G}, {from: 'RW', to: [.4, .22], c: G}, {from: 'ST', to: [.42, .215], c: G}]},
      {text: 'From ten metres away.', cap: 'FROM {r|TEN METRES} AWAY', cam: {k: 'z', f: [.46, .25], w: 22, el: 40, az: 26}, pos: {LW: [.5, .24], RW: [.36, .22], ST: [.43, .21]}, hl: ['LW'], lines: [['LW', 'RW', R]], labels: [{at: [.5, .26], text: '10 m', c: R}]},
    ]},
    {id: '06', beats: [
      {text: 'Verdict.', cap: '{y|VERDICT}', cam: {k: 'z', f: [.5, .5], w: 40, el: 48, az: 30}, an: {}, flash: true},
      {text: 'Attack: three-four-three.', cap: 'ATTACK: {g|3-4-3}', cam: {k: 'z', f: [.5, .52], w: 40, el: 70}, hl: OUR.filter((i) => i !== 'GK'), labels: [{at: [.5, .82], text: '3-4-3', c: G}]},
      {text: 'Defence: wing-backs drop, five-four-one.', cap: 'DEFENCE: {b|5-4-1}', form: 'def', cam: {k: 'z', f: [.5, .58], w: 40, el: 70}, hl: OUR.filter((i) => i !== 'GK'), arrows: [{from: [.07, .5], to: [.08, .7], c: B}, {from: [.93, .5], to: [.92, .7], c: B}], labels: [{at: [.5, .84], text: '5-4-1', c: B}]},
      {text: 'Shape is easy.', cap: 'SHAPE IS {g|EASY}', form: 'att', cam: {k: 'z', f: [.5, .5], w: 40, el: 54}, labels: [{at: [.5, .82], text: 'SHAPE: OK', c: G}]},
      {text: 'The players are the problem.', cap: 'THE {r|PLAYERS} ARE THE PROBLEM', form: 'att', cam: {k: 'z', f: [.5, .7], w: 28, el: 36}, ring: ['LCB', 'RCB', 'RWB'], an: {LCB: 'panic', CCB: 'shrug', RCB: 'panic', RWB: 'fall'}, labels: [{at: [.5, .8], text: 'PLAYERS: ???', c: R}]},
      {text: 'Follow for the next formation.', cap: 'FOLLOW FOR THE NEXT {y|FORMATION}', form: 'att', cam: {k: 'z', f: [.5, .5], w: 40, el: 52, az: -20}, an: Object.fromEntries(OUR.map((i) => [i, 'celebrate'])), crowd: 'jump'},
      {text: 'Or the next excuse.', cap: 'OR THE NEXT {r|EXCUSE}', form: 'att', cam: {k: 'z', f: [.5, .5], w: 40, el: 54}, big: {text: 'FOLLOW', c: '#ffffff'}, an: Object.fromEntries(OUR.map((i) => [i, 'shrug']))},
    ]},
  ],
};
