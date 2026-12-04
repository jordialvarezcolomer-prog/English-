// Tiny helpers to write scenes fast. Pitch: x = width (-22..22), z = length. Home attacks towards -z (far goal at z=-33).
export const home = (id, x, z, o = {}) => ({id, kind: 'home', at: [x, z], ...o});
export const away = (id, x, z, o = {}) => ({id, kind: 'away', at: [x, z], ...o});
export const suit = (id, x, z, o = {}) => ({id, kind: 'suit', at: [x, z], ...o});
export const ref = (id, x, z, o = {}) => ({id, kind: 'ref', at: [x, z], ...o});
export const coat = (id, x, z, o = {}) => ({id, kind: 'coat', at: [x, z], ...o});
export const goal = (z = -33, x = 0) => ({type: 'goal', at: [x, z]});
export const sign = (x, z, text, o = {}) => ({type: 'sign', at: [x, z], text, ...o});
export const bucket = (x, z, o = {}) => ({type: 'bucket', at: [x, z], ...o});
export const puddle = (x, z, r = 3, o = {}) => ({type: 'puddle', at: [x, z], size: [r, r], ...o});

export const UNITED = {name: 'Manchester United', short: 'MUN', shirt: '#d8161f', shorts: '#ffffff', socks: '#111111'};
