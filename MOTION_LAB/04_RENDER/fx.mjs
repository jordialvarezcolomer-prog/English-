// Efectos de imagen del proyecto (todos deterministas):
//  · DOF  : desenfoque por PROFUNDIDAD REAL (z-buffer de la escena → círculo de confusión por píxel → mezcla de niveles de desenfoque)
//  · shaft/dust : luz volumétrica (haces cónicos aditivos + motas de polvo) integrada en la escena 3D, por lo que el DOF las desenfoca bien
//  · hblur: desenfoque horizontal de transición (calibrado con data/blur_calibration.json)
import * as THREE from 'three';

export class DOF {
  constructor(renderer, W, H, radii = [0, 2, 4, 7, 11, 16, 22]) {
    this.r = renderer; this.W = W; this.H = H; this.radii = radii;
    this.rt = new THREE.WebGLRenderTarget(W, H, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.buf = new Uint8Array(W * H * 4);
    this.lv = radii.map(() => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; });
    this.out = new ImageData(W, H);
  }
  /** srcCanvas: render del mundo (sin personajes). focus: distancia de enfoque en m. k: apertura (px·m). maxCoC: tope en px. */
  apply(scene, cam, srcCanvas, ctx, { focus = 8, k = 70, maxCoC = 20 } = {}) {
    const { r, W, H, radii } = this; const oc = new THREE.Color(), oa = r.getClearAlpha(); r.getClearColor(oc);
    const ov = scene.overrideMaterial; scene.overrideMaterial = this.depthMat; r.setRenderTarget(this.rt); r.setClearColor(0xffffff, 1); r.clear(); r.render(scene, cam); r.setRenderTarget(null); r.setClearColor(oc, oa);
    scene.overrideMaterial = ov; r.readRenderTargetPixels(this.rt, 0, 0, W, H, this.buf);
    const imgs = radii.map((rad, i) => { const g = this.lv[i].getContext('2d'); g.clearRect(0, 0, W, H); if (rad === 0) g.drawImage(srcCanvas, 0, 0); else { const m = rad * 2; g.filter = `blur(${rad}px)`; g.drawImage(srcCanvas, -m, -m, W + 2 * m, H + 2 * m); g.filter = 'none'; } return g.getImageData(0, 0, W, H).data; });
    const near = cam.near, far = cam.far, o = this.out.data, b = this.buf, nL = radii.length; const invF = 1 / focus;
    for (let y = 0; y < H; y++) { const row = (H - 1 - y) * W * 4, dst = y * W * 4;
      for (let x = 0; x < W; x++) { const p = row + x * 4;
        const d = (b[p] + b[p + 1] / 255 + b[p + 2] / 65025 + b[p + 3] / 16581375) / 255; const z = d >= 0.9999 ? far : near * far / (far - d * (far - near));
        let coc = k * Math.abs(invF - 1 / z); if (coc > maxCoC) coc = maxCoC;
        // elegir niveles vecinos
        let i = 1; while (i < nL - 1 && radii[i] < coc) i++; const a = radii[i - 1], c = radii[i], t = coc <= a ? 0 : (coc - a) / (c - a); const q = dst + x * 4;
        const A = imgs[i - 1], B = imgs[i];
        o[q] = A[q] + (B[q] - A[q]) * t; o[q + 1] = A[q + 1] + (B[q + 1] - A[q + 1]) * t; o[q + 2] = A[q + 2] + (B[q + 2] - A[q + 2]) * t; o[q + 3] = 255; } }
    ctx.putImageData(this.out, 0, 0);
  }
}

// ---- luz volumétrica ----
const shaftMat = (color, intensity) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false,
  uniforms: { uColor: { value: new THREE.Color(color) }, uI: { value: intensity } },
  vertexShader: 'varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ vUv=uv; vN=normalize(normalMatrix*normal); vec4 mv=modelViewMatrix*vec4(position,1.); vV=normalize(-mv.xyz); gl_Position=projectionMatrix*mv; }',
  fragmentShader: 'uniform vec3 uColor; uniform float uI; varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ float f=abs(dot(normalize(vN),normalize(vV))); float a=pow(f,1.6)*pow(vUv.y,1.3)*uI; gl_FragColor=vec4(uColor*a,a); }' });
/** Haz cónico de luz desde `from` (punto pequeño, p. ej. una ventana) hacia `to` (suelo, ancho). */
export function shaft(scene, from, to, { r0 = .25, r1 = 1.6, color = 0xfff0c8, intensity = .55 } = {}) {
  const dir = new THREE.Vector3().subVectors(to, from), len = dir.length();
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, len, 40, 1, true), shaftMat(color, intensity));
  m.position.copy(from).addScaledVector(dir, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir.clone().normalize()); m.renderOrder = 5; scene.add(m); return m;
}
const moteTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'), gr = g.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, 'rgba(255,245,220,1)'); gr.addColorStop(1, 'rgba(255,245,220,0)'); g.fillStyle = gr; g.fillRect(0, 0, 32, 32); return new THREE.CanvasTexture(c); })();
/** Motas de polvo flotando dentro de una caja (determinista en t). */
export function dust(scene, center, size, n = 220, { opacity = .55, sizePx = .12 } = {}) {
  let s = 4242; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; const base = new Float32Array(n * 3), ph = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { base[i * 3] = (rnd() - .5) * size.x; base[i * 3 + 1] = (rnd() - .5) * size.y; base[i * 3 + 2] = (rnd() - .5) * size.z; ph[i * 3] = rnd() * 6.28; ph[i * 3 + 1] = rnd() * 6.28; ph[i * 3 + 2] = rnd() * 6.28; }
  const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ map: moteTex, size: sizePx, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true, fog: false })); pts.frustumCulled = false; scene.add(pts);
  pts.userData.update = t => { for (let i = 0; i < n; i++) { pos[i * 3] = center.x + base[i * 3] + Math.sin(t * .31 + ph[i * 3]) * .25; pos[i * 3 + 1] = center.y + ((base[i * 3 + 1] + t * .06 * (1 + ph[i * 3 + 2] % 1) + size.y * 10) % size.y) - size.y / 2; pos[i * 3 + 2] = center.z + base[i * 3 + 2] + Math.cos(t * .27 + ph[i * 3 + 1]) * .25; } geo.attributes.position.needsUpdate = true; };
  return pts;
}
/** Desenfoque horizontal de longitud Lpx (promedio de desplazamientos) src -> ctx. */
export function hblur(ctx, src, Lpx, W, H, taps = 17) { if (Lpx < .5) { ctx.drawImage(src, 0, 0); return; } ctx.clearRect(0, 0, W, H); for (let i = 0; i < taps; i++) { const dx = (i / (taps - 1) - .5) * Lpx; ctx.globalAlpha = 1 / (i + 1); ctx.drawImage(src, dx, 0); } ctx.globalAlpha = 1; }
