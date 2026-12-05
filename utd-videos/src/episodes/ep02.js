// EP02 — "The best formation, explained for idiots": 3-4-3 tactics board.
// Pitch coords are normalised: x 0..1 left→right, y 0 = opponent goal (top) … 1 = own goal (bottom).
export const FORM = {
  att: {GK: [.5, .93], LCB: [.27, .77], CCB: [.5, .8], RCB: [.73, .77], LWB: [.09, .5], LCM: [.37, .56], RCM: [.63, .56], RWB: [.91, .5], LW: [.2, .26], ST: [.5, .19], RW: [.8, .26]},
  def: {GK: [.5, .93], LCB: [.3, .78], CCB: [.5, .8], RCB: [.7, .78], LWB: [.1, .72], RWB: [.9, .72], LW: [.15, .52], LCM: [.38, .56], RCM: [.62, .56], RW: [.85, .52], ST: [.5, .3]},
};
const ALL = Object.keys(FORM.att);
const BACK = ['LCB', 'CCB', 'RCB'], WB = ['LWB', 'RWB'], MID = ['LCM', 'RCM'], FRONT = ['LW', 'ST', 'RW'];

/** @type {any} */
export default {
  title: 'Best formation: 3-4-3 (explained for idiots)',
  scenes: [
    {
      id: '01',
      beats: [
        {text: 'The BEST formation in eleven-a-side football.', cap: 'THE {y|BEST} FORMATION', form: 'att', vis: [], popIn: true},
        {text: 'Explained for IDIOTS.', cap: 'EXPLAINED FOR {r|IDIOTS}', wobble: ALL},
        {text: 'So simple, even a United defender understands it.', cap: 'SO SIMPLE EVEN A {r|UNITED DEFENDER} GETS IT', hl: BACK, labels: [{x: .5, y: .66, text: 'UNITED DEFENDER: "OK."', c: '#ffd21f'}]},
        {text: 'THREE-FOUR-THREE!', cap: '', big: {text: '3-4-3', color: '#ffd21f'}, flash: true, sfx: 'roar'},
        {text: 'Yes. Three at the back. United fans, stay calm.', cap: '{y|THREE} AT THE BACK', hl: BACK, labels: [{x: .5, y: .69, text: 'STAY CALM', c: '#ff5a5a'}]},
      ],
    },
    {
      id: '02',
      beats: [
        {text: 'The back three. Three centre-backs.', cap: 'THE BACK {y|THREE}', hl: BACK, labels: [{x: .5, y: .69, text: '3 CENTRE-BACKS', c: '#ffd21f'}]},
        {text: 'Why three? Because TWO can lose the ball.', cap: 'WHY THREE? TWO CAN {r|LOSE THE BALL}', hl: ['LCB', 'RCB'], ball: {from: [.27, .7], to: [.73, .7]}, labels: [{x: .5, y: .69, text: '2 = LOSE IT', c: '#ff5a5a'}]},
        {text: 'But three can lose it in COMBINATION. Hahaha!', cap: 'THREE CAN LOSE IT IN {y|COMBINATION}', hl: BACK, tri: [BACK], ball: {from: [.3, .74], to: [.7, .74], loop: true}, shake: true},
        {text: 'Seriously: one steps up, two cover.', cap: 'ONE STEPS UP, TWO {g|COVER}', hl: BACK, posTo: {CCB: [.5, .6]}, arrows: [{from: [.5, .75], to: [.5, .62], c: '#5ee07a'}], labels: [{x: .27, y: .83, text: 'COVER', c: '#5ee07a'}, {x: .73, y: .83, text: 'COVER', c: '#5ee07a'}]},
        {text: 'Nobody gets exposed. Except whoever gets exposed.', cap: 'NOBODY GETS EXPOSED. {r|EXCEPT...}', hl: BACK, ring: ['RCB'], labels: [{x: .73, y: .67, text: 'EXPOSED', c: '#ff3b3b'}]},
      ],
    },
    {
      id: '03',
      beats: [
        {text: 'The wing-backs. Left and right.', cap: 'THE {y|WING-BACKS}', hl: WB, labels: [{x: .12, y: .43, text: 'LEFT', c: '#ffd21f'}, {x: .88, y: .43, text: 'RIGHT', c: '#ffd21f'}]},
        {text: 'Defender AND winger.', cap: '{b|DEFENDER} AND {g|WINGER}', hl: WB, labels: [{x: .12, y: .43, text: 'DEFEND', c: '#3db4ff'}, {x: .88, y: .43, text: 'ATTACK', c: '#5ee07a'}]},
        {text: 'Ninety minutes. Up and down. Up and down.', cap: '90 MINUTES. UP AND DOWN. UP AND DOWN.', hl: WB, osc: {LWB: [0, .22, 5], RWB: [0, .22, 5]}, big: {text: '90\'', color: '#ffffff'}},
        {text: 'Nobody asks how they feel.', cap: 'NOBODY ASKS HOW THEY {r|FEEL}', hl: WB, wobble: WB, labels: [{x: .12, y: .43, text: 'TIRED', c: '#ff5a5a'}, {x: .88, y: .43, text: 'VERY TIRED', c: '#ff5a5a'}]},
        {text: 'Inside them, two central midfielders: the ENGINE ROOM!', cap: 'THE {y|ENGINE ROOM}', hl: MID, labels: [{x: .5, y: .64, text: 'ENGINE ROOM', c: '#ffd21f'}]},
        {text: 'Four in midfield. Always an overload.', cap: 'FOUR IN MIDFIELD. ALWAYS AN {g|OVERLOAD}', hl: [...WB, ...MID], lines: [['LWB', 'LCM'], ['LCM', 'RCM'], ['RCM', 'RWB']], labels: [{x: .5, y: .47, text: '4 v 2', c: '#5ee07a'}]},
      ],
    },
    {
      id: '04',
      beats: [
        {text: 'Now the front three.', cap: 'NOW THE {y|FRONT THREE}', hl: FRONT},
        {text: 'Two inside forwards, one striker.', cap: '2 INSIDE FORWARDS. 1 {y|STRIKER}', hl: FRONT, labels: [{x: .2, y: .19, text: 'INSIDE FWD', c: '#ffd21f'}, {x: .8, y: .19, text: 'INSIDE FWD', c: '#ffd21f'}, {x: .5, y: .12, text: 'STRIKER', c: '#ffd21f'}]},
        {text: 'They press high, they swap places, they make triangles everywhere!', cap: 'PRESS HIGH. SWAP PLACES. {y|TRIANGLES}', hl: FRONT, pos: {}, posTo: {LW: [.8, .24], RW: [.2, .24], ST: [.5, .13]}, arrows: [{from: [.3, .27], to: [.7, .27], c: '#ffd21f'}, {from: [.7, .31], to: [.3, .31], c: '#ffd21f'}]},
        {text: 'TRIANGLES!', cap: '', big: {text: '△', color: '#ffd21f'}, flash: true, hl: [...FRONT, ...MID], tri: [FRONT, ['LW', 'ST', 'LCM'], ['RW', 'ST', 'RCM'], ['LCM', 'RCM', 'ST']], sfx: 'roar'},
        {text: 'Lose the ball? Three players chase it immediately.', cap: 'LOSE THE BALL? {g|THREE PLAYERS} CHASE IT', hl: FRONT, ball: {from: [.5, .05], to: [.5, .1]}, arrows: [{from: [.2, .26], to: [.46, .09], c: '#5ee07a'}, {from: [.5, .19], to: [.5, .1], c: '#5ee07a'}, {from: [.8, .26], to: [.54, .09], c: '#5ee07a'}], posTo: {LW: [.4, .1], RW: [.6, .1], ST: [.5, .09]}},
        {text: 'From ten metres away.', cap: 'FROM {r|TEN METRES} AWAY', hl: FRONT, labels: [{x: .5, y: .3, text: '10 m', c: '#ff5a5a'}], lines: [['ST', 'LCM']], ball: {from: [.5, .56], to: [.5, .56]}},
      ],
    },
    {
      id: '05',
      beats: [
        {text: 'Verdict.', cap: '{y|VERDICT}', form: 'att', big: {text: '⚖', color: '#ffd21f'}},
        {text: 'In attack: three-four-three.', cap: 'IN ATTACK: {g|3-4-3}', form: 'att', hl: ALL.filter((x) => x !== 'GK'), labels: [{x: .5, y: .64, text: '3-4-3', c: '#5ee07a'}]},
        {text: 'Without the ball: wing-backs drop, five-four-one.', cap: 'WITHOUT THE BALL: {b|5-4-1}', form: 'def', hl: ALL.filter((x) => x !== 'GK'), arrows: [{from: [.09, .5], to: [.1, .7], c: '#3db4ff'}, {from: [.91, .5], to: [.9, .7], c: '#3db4ff'}], labels: [{x: .5, y: .66, text: '5-4-1', c: '#3db4ff'}]},
        {text: 'Shape is easy. The players are the problem.', cap: 'SHAPE IS EASY. THE {r|PLAYERS} ARE THE PROBLEM', form: 'att', wobble: ALL, ring: ['LCB', 'RCB', 'LWB', 'RW'], labels: [{x: .5, y: .64, text: 'SHAPE: OK', c: '#5ee07a'}, {x: .5, y: .69, text: 'PLAYERS: ???', c: '#ff3b3b'}]},
        {text: 'Follow for the next formation. Or the next excuse.', cap: 'FOLLOW FOR THE NEXT {y|FORMATION}. OR EXCUSE.', form: 'att', big: {text: 'FOLLOW', color: '#ffffff'}},
      ],
    },
  ],
};
