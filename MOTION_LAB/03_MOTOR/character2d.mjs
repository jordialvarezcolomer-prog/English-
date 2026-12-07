// Personaje 2D "palito + cabezón" dibujado por código (original, en la gramática visual medida en la referencia).
// Gramática: cabeza huevo ancha (≈ 30-40 % del ancho de pantalla en planos medios), relleno plano crema + rubor suave,
// contorno grueso casi negro-violeta (≈4 % del ancho de cabeza), ojos = óvalos negros sólidos, dientes = rejilla blanca,
// torso = judía de color, brazos = tubos finos con contorno que acaban en punto negro (sin dedos), piernas = palos negros.
export const INK = '#16080d', SKIN = '#f8f3e7', BLUSH = '#f6cfc3';
const W = 768, H = 800, GX = 384, GY = 772;           // lienzo, punto de suelo
export const SIZE = { W, H, GX, GY };

function headPath(c) { c.beginPath(); c.moveTo(0, -102); c.bezierCurveTo(72, -102, 110, -58, 110, 0); c.bezierCurveTo(110, 64, 62, 99, 0, 99); c.bezierCurveTo(-62, 99, -110, 64, -110, 0); c.bezierCurveTo(-110, -58, -72, -102, 0, -102); c.closePath(); }
const dot = (c, x, y, rx, ry = rx) => { c.fillStyle = INK; c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, 7); c.fill(); };
const arc = (c, x, y, w, up = true, lw = 7) => { c.strokeStyle = INK; c.lineWidth = lw; c.lineCap = 'round'; c.beginPath(); c.moveTo(x - w, y); c.quadraticCurveTo(x, y + (up ? -w * .9 : w * .9), x + w, y); c.stroke(); };
function teeth(c, x, y, w, h, rows = 2) {            // boca negra con rejilla de dientes blancos
  c.fillStyle = INK; c.beginPath(); c.moveTo(x - w, y - h * .35); c.quadraticCurveTo(x, y - h * .5, x + w, y - h * .35); c.quadraticCurveTo(x + w * .9, y + h, x, y + h * 1.05); c.quadraticCurveTo(x - w * .9, y + h, x - w, y - h * .35); c.fill();
  c.save(); c.clip(); c.fillStyle = '#fff'; const cols = 6, cw = (2 * w - 10) / cols, rh = (h * 1.3) / rows;
  for (let r = 0; r < rows; r++) for (let i = 0; i < cols; i++) c.fillRect(x - w + 5 + i * cw + 2, y - h * .3 + r * rh + 2, cw - 4, rh - 4); c.restore();
}
const tongue = (c, x, y) => { c.fillStyle = '#e8526a'; c.strokeStyle = INK; c.lineWidth = 5; c.beginPath(); c.ellipse(x, y, 13, 17, 0, 0, 7); c.fill(); c.stroke(); };
export const EXPRESSIONS = {
  neutral: c => { dot(c, -38, -8, 10, 10.5); dot(c, 38, -8, 10, 10.5); c.strokeStyle = INK; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); c.moveTo(-18, 46); c.lineTo(18, 46); c.stroke(); },
  flat:    c => { for (const s of [-1, 1]) { dot(c, s * 38, -4, 11, 9); c.fillStyle = SKIN; c.fillRect(s * 38 - 14, -16, 28, 11); c.strokeStyle = INK; c.lineWidth = 6; c.beginPath(); c.moveTo(s * 38 - 15, -6); c.lineTo(s * 38 + 15, -6); c.stroke(); } c.beginPath(); c.moveTo(-16, 48); c.lineTo(16, 48); c.stroke(); },
  smirk:   c => { for (const s of [-1, 1]) { dot(c, s * 38, -4, 11, 9); c.strokeStyle = INK; c.lineWidth = 7; c.beginPath(); c.moveTo(s * 38 - 16, -9); c.lineTo(s * 38 + 16, -13 + (s > 0 ? 0 : 3)); c.stroke(); } c.beginPath(); c.moveTo(-20, 44); c.quadraticCurveTo(10, 62, 36, 38); c.stroke(); },
  grin:    c => { dot(c, -38, -12, 10, 10.5); dot(c, 38, -12, 10, 10.5); teeth(c, 0, 38, 50, 28, 2); },
  shock:   c => { for (const s of [-1, 1]) { c.fillStyle = '#fff'; c.strokeStyle = INK; c.lineWidth = 6; c.beginPath(); c.ellipse(s * 38, -8, 20, 24, 0, 0, 7); c.fill(); c.stroke(); dot(c, s * 38 + 2, -4, 5, 6); } c.fillStyle = INK; c.beginPath(); c.ellipse(0, 52, 16, 20, 0, 0, 7); c.fill(); },
  angry:   c => { dot(c, -36, 0, 9, 10); dot(c, 36, 0, 9, 10); c.strokeStyle = INK; c.lineWidth = 11; c.lineCap = 'round'; c.beginPath(); c.moveTo(-62, -28); c.lineTo(-18, -8); c.moveTo(62, -28); c.lineTo(18, -8); c.stroke(); teeth(c, 0, 44, 42, 22, 1); },
  joy:     c => { arc(c, -38, -4, 16, true, 8); arc(c, 38, -4, 16, true, 8); teeth(c, 0, 34, 46, 38, 1); tongue(c, 0, 62); },
  wink:    c => { dot(c, -38, -8, 10, 10.5); arc(c, 38, -4, 15, true, 8); c.strokeStyle = INK; c.lineWidth = 6; c.beginPath(); c.moveTo(-26, 40); c.quadraticCurveTo(0, 62, 28, 40); c.stroke(); tongue(c, 12, 58); },
  worry:   c => { dot(c, -38, -4, 10, 10.5); dot(c, 38, -4, 10, 10.5); c.strokeStyle = INK; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); c.moveTo(-26, 52); c.bezierCurveTo(-14, 40, -4, 62, 6, 48); c.bezierCurveTo(14, 38, 22, 56, 28, 48); c.stroke(); c.fillStyle = '#8fd3ff'; c.strokeStyle = INK; c.lineWidth = 4; c.beginPath(); c.moveTo(84, -50); c.quadraticCurveTo(100, -22, 84, -14); c.quadraticCurveTo(68, -22, 84, -50); c.fill(); c.stroke(); },
  dizzy_stars: c => { for (const s of [-1, 1]) { c.strokeStyle = INK; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); for (let i = 0; i < 40; i++) { const a = i * .5, r = 3 + i * .55; const x = s * 38 + Math.cos(a) * r, y = -6 + Math.sin(a) * r; i ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); } c.strokeStyle = INK; c.lineWidth = 6; c.beginPath(); c.moveTo(-24, 50); c.bezierCurveTo(-12, 40, -2, 60, 8, 48); c.bezierCurveTo(16, 40, 22, 54, 26, 48); c.stroke(); c.fillStyle = '#ffd23f'; c.strokeStyle = INK; c.lineWidth = 3; for (const [x, y] of [[-70, -105], [0, -122], [70, -105]]) { c.beginPath(); for (let k = 0; k < 10; k++) { const r = k % 2 ? 7 : 17, a = -Math.PI / 2 + k * Math.PI / 5; c.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); } c.closePath(); c.fill(); c.stroke(); } },
  sunglasses_grin: c => { c.fillStyle = INK; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 12, -26); c.lineTo(s * 70, -26); c.quadraticCurveTo(s * 72, 14, s * 40, 16); c.quadraticCurveTo(s * 14, 14, s * 12, -26); c.fill(); } c.strokeStyle = INK; c.lineWidth = 9; c.beginPath(); c.moveTo(-14, -22); c.lineTo(14, -22); c.moveTo(-70, -24); c.lineTo(-108, -34); c.moveTo(70, -24); c.lineTo(108, -34); c.stroke(); c.fillStyle = 'rgba(255,255,255,.55)'; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 24, -20); c.lineTo(s * 36, -20); c.lineTo(s * 26, 2); c.lineTo(s * 18, 2); c.fill(); } teeth(c, 0, 46, 46, 26, 2); },
  gritted_determined: c => { for (const s of [-1, 1]) { dot(c, s * 36, -2, 9, 8); c.fillStyle = SKIN; c.fillRect(s * 36 - 14, -16, 28, 7); c.strokeStyle = INK; c.lineWidth = 9; c.lineCap = 'round'; c.beginPath(); c.moveTo(s * 36 - 18, -14); c.lineTo(s * 36 + 18, -14 + s * 4 * -1 - 2); c.stroke(); c.lineWidth = 9; c.beginPath(); c.moveTo(s * 64, -34); c.lineTo(s * 20, -20); c.stroke(); } c.fillStyle = INK; c.beginPath(); c.roundRect(-40, 36, 80, 22, 8); c.fill(); c.fillStyle = '#fff'; for (let i = 0; i < 6; i++) c.fillRect(-36 + i * 12.5, 40, 10, 14); c.strokeStyle = INK; c.lineWidth = 3; c.beginPath(); c.moveTo(-40, 47); c.lineTo(40, 47); c.stroke(); },
  evil_mask_grin: c => { c.fillStyle = INK; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 66, -34); c.lineTo(s * 14, -6); c.lineTo(s * 24, 10); c.quadraticCurveTo(s * 56, 16, s * 66, -34); c.fill(); } c.fillStyle = '#fff'; for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * 40, -4, 6, 4, 0, 0, 7); c.fill(); } c.fillStyle = INK; c.beginPath(); c.moveTo(-60, 30); c.quadraticCurveTo(0, 96, 60, 30); c.quadraticCurveTo(0, 50, -60, 30); c.fill(); c.fillStyle = '#fff'; for (let i = -4; i <= 4; i++) { const x = i * 12, y = 30 + (60 - Math.abs(x)) * .12 + 12; c.beginPath(); c.moveTo(x - 5, y - 4); c.lineTo(x + 5, y - 4); c.lineTo(x, y + 8); c.fill(); } },
  closed_serene: c => { arc(c, -38, -2, 17, false, 7); arc(c, 38, -2, 17, false, 7); c.strokeStyle = INK; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); c.moveTo(-22, 42); c.quadraticCurveTo(0, 56, 22, 42); c.stroke(); c.fillStyle = 'rgba(246,160,150,.5)'; for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * 62, 28, 18, 10, 0, 0, 7); c.fill(); } },
  blink:   c => { arc(c, -38, -4, 14, false, 7); arc(c, 38, -4, 14, false, 7); c.strokeStyle = INK; c.lineWidth = 6; c.beginPath(); c.moveTo(-16, 46); c.lineTo(16, 46); c.stroke(); },
};
const HAIR = {
  spiky: c => { c.beginPath(); c.moveTo(-100, -20); for (let i = 0; i <= 8; i++) { const a = Math.PI + i * Math.PI / 8; c.lineTo(Math.cos(a) * 112, -22 + Math.sin(a) * 100 - (i % 2 ? 0 : 26)); } c.lineTo(100, -20); c.quadraticCurveTo(96, -60, 0, -66); c.quadraticCurveTo(-96, -60, -100, -20); c.closePath(); },
  side:  c => { c.beginPath(); c.moveTo(-108, 10); c.bezierCurveTo(-112, -90, 80, -112, 108, -10); c.quadraticCurveTo(70, -52, -20, -46); c.quadraticCurveTo(-80, -40, -86, 18); c.closePath(); },
  bun:   c => { c.beginPath(); c.moveTo(-104, -6); c.bezierCurveTo(-110, -96, 110, -96, 104, -6); c.quadraticCurveTo(60, -56, 0, -52); c.quadraticCurveTo(-60, -56, -104, -6); c.closePath(); },
  none:  null,
};
function limb(c, pts, w, col) { c.lineCap = 'round'; c.lineJoin = 'round'; for (const [lw, st] of [[w + 14, INK], [w, col]]) { c.strokeStyle = st; c.lineWidth = lw; c.beginPath(); c.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) c.lineTo(...pts[i]); c.stroke(); } }
/** Dibuja un personaje en ctx (lienzo SIZE.W×SIZE.H). o = {outfit,outfit2,hair,hairColor,hat,expr,pose}. */
export function drawCharacter(ctx, o) {
  const p = { sit: 0, spin: 0, cut: null, prop: null, lean: 0, bob: 0, armL: 0.5, armR: 0.5, bendL: 0.3, bendR: 0.3, legs: 0.18, squash: 1, tilt: 0, head: 1, ...(o.pose || {}) };
  ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(GX, GY); ctx.scale(1 / p.squash, p.squash); ctx.rotate(p.lean);
  if (p.spin) { ctx.translate(0, -330); ctx.rotate(p.spin); ctx.translate(0, 330); }              // rodar/caer: giro del cuerpo entero
  if (p.cut !== null) { ctx.beginPath(); ctx.rect(-400, -2000, 800, 2000 + p.cut); ctx.clip(); }  // asomar de un agujero: solo se ve por encima de y = cut
  const hipY = -250 + p.bob + p.sit * 120;
  // piernas (palos negros finos)
  ctx.strokeStyle = INK; ctx.lineWidth = 13; ctx.lineCap = 'round';
  if (p.sit) { const sy = hipY + 8; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(s * 26, sy); ctx.lineTo(s * 26 + (s > 0 ? 120 : 90), sy - 4); ctx.lineTo(s * 26 + (s > 0 ? 126 : 96), sy + 86 + (s > 0 ? 0 : 20)); ctx.stroke(); ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(s * 26 + (s > 0 ? 138 : 108), sy + 92 + (s > 0 ? 0 : 20), 20, 8, 0, 0, 7); ctx.fill(); } }
  else for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(s * 26, hipY); ctx.lineTo(s * (26 + 250 * p.legs), 0); ctx.stroke(); ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(s * (26 + 250 * p.legs) + s * 8, -3, 20, 8, 0, 0, 7); ctx.fill(); }
  // torso judía
  ctx.fillStyle = o.outfit; ctx.strokeStyle = INK; ctx.lineWidth = 12; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(-74, hipY - 130); ctx.bezierCurveTo(-96, hipY - 60, -84, hipY + 10, -44, hipY + 16); ctx.lineTo(44, hipY + 16); ctx.bezierCurveTo(84, hipY + 10, 96, hipY - 60, 74, hipY - 130); ctx.quadraticCurveTo(0, hipY - 154, -74, hipY - 130); ctx.closePath(); ctx.fill(); ctx.stroke();
  if (o.outfit2) { ctx.save(); ctx.clip(); ctx.fillStyle = o.outfit2; ctx.fillRect(-100, hipY - 82, 200, 38); ctx.restore(); ctx.stroke(); }
  ctx.save(); ctx.clip(); const g = ctx.createLinearGradient(-90, 0, 90, 0); g.addColorStop(0, 'rgba(255,255,255,.10)'); g.addColorStop(1, 'rgba(0,0,0,.22)'); ctx.fillStyle = g; ctx.fillRect(-100, hipY - 160, 200, 200); ctx.restore();
  // brazos (tubo + punto)
  for (const [s, a, b] of [[-1, p.armL, p.bendL], [1, p.armR, p.bendR]]) {
    const sx = s * 72, sy = hipY - 108, L = 82;
    const f1 = 0.25 + a * 2.6, f2 = f1 + b * 1.7;                 // ángulo desde "colgando" (0) hasta "arriba" (π)
    const ex = sx + s * Math.sin(f1) * L, ey = sy + Math.cos(f1) * L;
    const hx = ex + s * Math.sin(f2) * L, hy = ey + Math.cos(f2) * L;
    limb(ctx, [[sx, sy], [ex, ey], [hx, hy]], 15, o.outfit); ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(hx, hy, 15, 0, 7); ctx.fill();
    if (s > 0 && p.prop === 'mug') { ctx.fillStyle = '#e8e4d8'; ctx.strokeStyle = INK; ctx.lineWidth = 8; ctx.beginPath(); ctx.roundRect(hx - 6, hy - 46, 44, 52, 8); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.arc(hx + 40, hy - 22, 13, -1.4, 1.4); ctx.stroke(); ctx.strokeStyle = 'rgba(255,255,255,.7)'; ctx.lineWidth = 5; for (const dx of [8, 22]) { ctx.beginPath(); ctx.moveTo(hx + dx, hy - 58); ctx.quadraticCurveTo(hx + dx + 8, hy - 70, hx + dx, hy - 82); ctx.stroke(); } }
    if (s > 0 && p.prop === 'shovel') { ctx.strokeStyle = INK; ctx.lineWidth = 16; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(hx - 10, hy + 70); ctx.lineTo(hx + 10, hy - 150); ctx.stroke(); ctx.strokeStyle = '#a9744a'; ctx.lineWidth = 8; ctx.stroke(); ctx.fillStyle = '#9aa3ad'; ctx.strokeStyle = INK; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(hx - 34, hy + 70); ctx.lineTo(hx + 14, hy + 70); ctx.lineTo(hx + 24, hy + 130); ctx.quadraticCurveTo(hx - 10, hy + 150, hx - 44, hy + 130); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  }
  if (p.prop === 'bag') { ctx.save(); ctx.translate(56, hipY - 190); ctx.rotate(.35); ctx.fillStyle = '#c9a26a'; ctx.strokeStyle = INK; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(-34, -70); ctx.bezierCurveTo(-110, -40, -100, 70, -30, 78); ctx.lineTo(40, 78); ctx.bezierCurveTo(110, 70, 100, -40, 34, -70); ctx.lineTo(18, -86); ctx.lineTo(-18, -86); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#2f7d32'; ctx.font = '900 70px Liberation Sans, Arial'; ctx.textAlign = 'center'; ctx.fillText('$', 0, 38); ctx.strokeText('$', 0, 38); ctx.restore(); }
  // cabeza
  ctx.save(); ctx.translate(0, hipY - 262); ctx.rotate(p.tilt); ctx.scale(p.head, p.head);
  headPath(ctx); ctx.fillStyle = o.skin || SKIN; ctx.fill();
  ctx.save(); headPath(ctx); ctx.clip();
  const rg = ctx.createRadialGradient(-50, 70, 8, -50, 70, 120); rg.addColorStop(0, 'rgba(246,160,150,.55)'); rg.addColorStop(1, 'rgba(246,160,150,0)'); ctx.fillStyle = rg; ctx.fillRect(-120, -100, 240, 200);
  const sg = ctx.createLinearGradient(-110, 0, 110, 0); sg.addColorStop(.55, 'rgba(120,80,70,0)'); sg.addColorStop(1, 'rgba(120,80,70,.20)'); ctx.fillStyle = sg; ctx.fillRect(-120, -100, 240, 200); ctx.restore();
  (EXPRESSIONS[o.expr] || EXPRESSIONS.neutral)(ctx);
  const hr = HAIR[o.hair || 'none']; if (hr) { ctx.save(); hr(ctx); ctx.fillStyle = o.hairColor || '#3a2216'; ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 9; ctx.lineJoin = 'round'; ctx.stroke(); ctx.restore(); }
  if (o.hat === 'straw') { ctx.fillStyle = '#e3c36d'; ctx.strokeStyle = INK; ctx.lineWidth = 9; ctx.beginPath(); ctx.ellipse(0, -78, 150, 26, 0, 0, 7); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-76, -80); ctx.bezierCurveTo(-80, -150, 80, -150, 76, -80); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#c0392b'; ctx.fillRect(-74, -96, 148, 14); }
  if (o.hat === 'cap') { ctx.fillStyle = o.hatColor || '#2f7d32'; ctx.strokeStyle = INK; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(-104, -40); ctx.bezierCurveTo(-110, -128, 110, -128, 104, -40); ctx.quadraticCurveTo(140, -34, 128, -22); ctx.lineTo(-100, -26); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  headPath(ctx); ctx.strokeStyle = INK; ctx.lineWidth = 12; ctx.lineJoin = 'round'; ctx.stroke(); // contorno encima de todo lo que sale de la cabeza
  ctx.restore(); ctx.restore();
}
