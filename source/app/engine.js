/* 3D engine: one draw call per body system, state of every structure in a small texture. */
import {Scene, PerspectiveCamera, WebGLRenderer, BufferGeometry, BufferAttribute, Mesh, ShaderMaterial, GLSL3, DataTexture, RGBAFormat, FloatType, UnsignedByteType, NearestFilter, WebGLRenderTarget, Vector3, Vector4, Color, DoubleSide, Matrix4, TOUCH, MOUSE} from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const W = 2048;
/* data is z-up with the face towards -y; the scene is y-up with the face towards +z */
export const toScene = p => new Vector3(p[0], p[2], -p[1]);

const VERT = `
precision highp float; precision highp int;
in vec3 apos; in vec4 anor; in vec2 aia; in vec4 acol;
uniform highp sampler2D uState; uniform highp sampler2D uAxis; uniform int uRow; uniform int uPass;
out vec3 vP; out vec3 vN; out vec3 vV; out vec4 vC; out float vAO; flat out vec4 vS; flat out int vId; flat out vec4 vAx;
void main(){
  int id = int(aia.x + .5); float aao = aia.y / 65535.;
  vec4 s = floor(texelFetch(uState, ivec2(id, uRow), 0) * 255. + .5);
  bool on = uPass == 1 ? s.r == 2. : s.r == 1.;
  vec3 p = apos;
  vAx = texelFetch(uAxis, ivec2(id, 0), 0);
  vP = p; vec3 q = vec3(p.x, p.z, -p.y); vec3 n = vec3(anor.x, anor.z, -anor.y);
  vec4 mv = modelViewMatrix * vec4(q, 1.);
  vN = mat3(modelViewMatrix) * n; vV = -mv.xyz; vC = acol; vAO = aao; vS = s; vId = id;
  gl_Position = on ? projectionMatrix * mv : vec4(2., 2., 2., 1.);
}`;
const COMMON = `
precision highp float; precision highp int;
in vec3 vP; in vec3 vN; in vec3 vV; in vec4 vC; in float vAO; flat in vec4 vS; flat in int vId; flat in vec4 vAx;
uniform vec4 uCut; uniform int uRow;
void cut(){ vec3 q = vP; if (uRow == 1) q.x = -q.x; if (uCut.w < 9. && dot(q, uCut.xyz) > uCut.w) discard; }`;
const FRAG = COMMON + `
uniform int uPass; uniform vec3 uHi; uniform float uDark; uniform float uPulse; uniform float uFiber;
out vec4 o;
float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
void main(){
  cut();
  vec3 N = normalize(vN), V = normalize(vV); bool back = dot(N, V) < 0.; if (back) N = -N;
  vec3 c = pow(vC.rgb, vec3(2.2)); float ten = vC.a, ao = vAO;
  if (uFiber > 0. && vAx.w > .5) {
    vec3 a = normalize(vAx.xyz), u = normalize(abs(a.z) < .9 ? cross(a, vec3(0, 0, 1)) : cross(a, vec3(1, 0, 0))), w = cross(a, u);
    float s = atan(dot(vP, w), dot(vP, u));
    vec2 k = vec2(dot(vP, u) + dot(vP, w) * .7, dot(vP, a)); float fw = length(vec2(dFdx(k.x), dFdy(k.x)));
    float fine = ns(vec2(k.x * 1500., k.y * 26.)), wide = ns(vec2(k.x * 420., k.y * 11.));
    float t = mix(.5, fine, clamp(1.2 - fw * 1500., 0., 1.)) * .55 + mix(.5, wide, clamp(1.3 - fw * 420., 0., 1.)) * .45;
    c *= mix(.72 + .56 * t, .93 + .14 * t, ten);
  }
  float hl = vS.g; vec3 hi = pow(uHi, vec3(2.2));
  if (hl == 1.) c = mix(c, hi, .72); else if (hl == 2.) c = mix(c, vec3(.02, .55, .22), .78 * uPulse); else if (hl == 3.) c = mix(c, vec3(.78, .03, .03), .8);
  else if (hl == 4.) c = mix(c, hi, .28);
  vec3 L1 = normalize(vec3(-.45, .62, .72)), L2 = normalize(vec3(.8, .1, .35)), Hv = normalize(L1 + V);
  float d1 = max(0., (dot(N, L1) + .28) / 1.28), d2 = max(0., dot(N, L2)), nv = max(dot(N, V), 0.);
  float up = N.y * .5 + .5; vec3 amb = mix(vec3(.30, .27, .27), vec3(.62, .66, .72), up) * mix(1., .86, uDark);
  vec3 col = c * (amb * ao + vec3(1.62, 1.52, 1.40) * d1 * d1 * mix(1., ao, .55) + vec3(.22, .27, .34) * d2 * ao);
  float sp = pow(max(dot(N, Hv), 0.), 38.) * mix(.10, .30, ten) + pow(max(dot(N, Hv), 0.), 9.) * .05;
  col += vec3(1., .97, .92) * sp * ao;
  float rim = pow(1. - nv, 3.2); col += mix(c, vec3(1.), .35) * rim * mix(.10, .24, uDark) * ao;
  if (back) col = c * .34 * (amb + .35);
  float al = 1.;
  if (uPass == 1) { al = mix(.045, .55, pow(1. - nv, 2.1)); col = mix(col, mix(c * 1.1, vec3(uDark), .25), .6); }
  col = col / (1. + col * .16);
  o = vec4(pow(max(col, 0.), vec3(1. / 2.2)), al);
}`;
const PICK = COMMON + `
uniform int uOnly; out vec4 o; void main(){ if (uOnly >= 0 && vId != uOnly) discard; cut(); int k = vId + 1 + uRow * ${W}; o = vec4(float(k & 255), float((k >> 8) & 255), float((k >> 16) & 255), 255.) / 255.; }`;

export class Engine {
  constructor(canvas, atlas, quality = 'full') {
    this.quality = quality;
    this.cv = canvas; this.atlas = atlas; this.layers = {}; this.loading = {};
    this.R = new WebGLRenderer({canvas, antialias: true, alpha: true, powerPreference: 'high-performance'});
    if (!this.R.capabilities.isWebGL2) throw new Error('webgl2');
    this.dpr = Math.min(window.devicePixelRatio || 1, 2); this.R.setPixelRatio(this.dpr); this.R.setClearColor(0, 0); this.R.autoClear = true; this.R.sortObjects = false;
    this.scene = new Scene(); this.cam = new PerspectiveCamera(24, 1, .01, 30);
    this.state = new Uint8Array(W * 2 * 4); this.tex = this.dt(this.state, W, 2);
    this.astate = new Uint8Array(W * 2 * 4); this.atex = this.dt(this.astate, W, 2);
    const ax = new Float32Array(W * 4); atlas.parts.forEach((p, i) => { if (p.axis) ax.set([...p.axis, 1], i * 4); });
    this.axis = new DataTexture(ax, W, 1, RGBAFormat, FloatType); this.axis.minFilter = this.axis.magFilter = NearestFilter; this.axis.needsUpdate = true;
    this.shared = {uCut: {value: new Vector4(0, 0, 0, 10)}, uHi: {value: new Color('#e8a020')}, uDark: {value: 0}, uPulse: {value: 1}};
    const C = this.ctl = new OrbitControls(this.cam, canvas); C.enableDamping = true; C.dampingFactor = .14; C.minDistance = .03; C.maxDistance = 9; C.zoomSpeed = 1.2; C.zoomToCursor = true; C.rotateSpeed = .85;
    C.touches = {ONE: TOUCH.ROTATE, TWO: TOUCH.DOLLY_PAN}; C.mouseButtons = {LEFT: MOUSE.ROTATE, MIDDLE: MOUSE.PAN, RIGHT: MOUSE.PAN};
    C.addEventListener('change', () => this.wake()); C.addEventListener('start', () => { this.fly = null; this.moving = true; }); C.addEventListener('end', () => { this.moving = false; this.wake(); });
    this.need = 2; this.shift = [0, 0]; this.pt = new WebGLRenderTarget(17, 17, {depthBuffer: true}); this.px = new Uint8Array(17 * 17 * 4);
    this.onframe = () => {}; this.slow = 0;
    const loop = () => { requestAnimationFrame(loop); this.tick(); }; requestAnimationFrame(loop);
    this.home(true);
  }
  dt(d, w, h) { const t = new DataTexture(d, w, h, RGBAFormat, UnsignedByteType); t.minFilter = t.magFilter = NearestFilter; t.needsUpdate = true; return t; }
  wake(n = 2) { this.need = Math.max(this.need, n); }
  async load(name, progress) {
    if (this.layers[name]) return; if (this.loading[name]) return this.loading[name];
    return this.loading[name] = (async () => {
      const r = await fetch('data/' + this.quality + '/' + name + '.bin?v=' + this.atlas.version); if (!r.ok) throw new Error(name + ' ' + r.status);
      const total = this.atlas.files[this.quality][name], rd = r.body.getReader(), ch = []; let got = 0;
      for (;;) { const {done, value} = await rd.read(); if (done) break; ch.push(value); got += value.length; progress?.(Math.min(1, got / total)); }
      let buf = await new Blob(ch).arrayBuffer();
      if (new Uint8Array(buf, 0, 2)[0] === 0x1f) buf = await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      const [nv, ni, la, lb] = new Uint32Array(buf, 0, 4); await MeshoptDecoder.ready;
      const v = new Uint8Array(nv * 28), ix = new Uint8Array(ni * 4);
      MeshoptDecoder.decodeGltfBuffer(v, nv, 28, new Uint8Array(buf, 16, la), 'ATTRIBUTES'); MeshoptDecoder.decodeGltfBuffer(ix, ni, 4, new Uint8Array(buf, 16 + la, lb), 'TRIANGLES');
      const g = new BufferGeometry(), f32 = new Float32Array(v.buffer), sn = new Int16Array(v.buffer), us = new Uint16Array(v.buffer), P = new Float32Array(nv * 3), N = new Int16Array(nv * 4), D = new Uint16Array(nv * 2), K = new Uint8Array(nv * 4);
      for (let k = 0; k < nv; k++) { const a = k * 7, b = k * 14, c = k * 28; P[k * 3] = f32[a]; P[k * 3 + 1] = f32[a + 1]; P[k * 3 + 2] = f32[a + 2]; N[k * 4] = sn[b + 6]; N[k * 4 + 1] = sn[b + 7]; N[k * 4 + 2] = sn[b + 8]; D[k * 2] = us[b + 9]; D[k * 2 + 1] = v[c + 24] * 257; K[k * 4] = v[c + 20]; K[k * 4 + 1] = v[c + 21]; K[k * 4 + 2] = v[c + 22]; K[k * 4 + 3] = v[c + 23]; }
      const free = q => q.onUpload(function () { this.array = null; });
      g.setAttribute('apos', free(new BufferAttribute(P, 3))); g.setAttribute('anor', free(new BufferAttribute(N, 4, true))); g.setAttribute('aia', free(new BufferAttribute(D, 2))); g.setAttribute('acol', free(new BufferAttribute(K, 4, true)));
      g.setIndex(new BufferAttribute(new Uint32Array(ix.buffer), 1));
      const att = name === 'attach', S = {uState: {value: att ? this.atex : this.tex}, uAxis: {value: this.axis}, uFiber: {value: name === 'muscle' ? 1 : 0}, ...this.shared}, M = [];
      for (const row of [0, 1]) for (const pass of [0, 1]) {
        const mk = (f, x) => new ShaderMaterial({glslVersion: GLSL3, vertexShader: VERT, fragmentShader: f, side: DoubleSide, uniforms: {...S, uRow: {value: row}, uPass: {value: pass}, uOnly: {value: -1}}, ...x});
        const m = new Mesh(g, mk(FRAG, pass ? {transparent: true, depthWrite: false} : {})); m.frustumCulled = false; if (row) m.scale.x = -1; m.renderOrder = pass * 10; m.updateMatrixWorld();
        m.userData = {pass, row, show: m.material, pick: pass ? null : mk(PICK, {})}; M.push(m);
      }
      M.sort((a, b) => a.userData.pass - b.userData.pass); this.layers[name] = {g, M}; this.scene.add(...M);
      this.scene.children.sort((a, b) => a.userData.pass - b.userData.pass); this.count(); this.wake(4);
    })().catch(e => { delete this.loading[name]; throw e; });
  }
  /* skip layers without anything visible */
  count() {
    const P = this.atlas.parts, on = {};
    P.forEach((p, i) => { for (const row of [0, 1]) { const s = this.state[(row * W + i) * 4]; if (s) on[p.L + s + row] = 1; } });
    for (const n in this.layers) if (n !== 'attach') for (const m of this.layers[n].M) m.visible = !!on[n + (m.userData.pass + 1) + m.userData.row];
    if (this.layers.attach) { let a = [0, 0]; for (let k = 0; k < W * 2; k++) if (this.astate[k * 4]) a[k >= W ? 1 : 0] = 1; for (const m of this.layers.attach.M) m.visible = !m.userData.pass && !!a[m.userData.row]; }
  }
  set(i, row, vis, hl) { const k = (row * W + i) * 4; this.state[k] = vis; this.state[k + 1] = hl; }
  setAtt(i, row, vis) { this.astate[(row * W + i) * 4] = vis; }
  commit() { this.tex.needsUpdate = true; this.atex.needsUpdate = true; this.count(); this.wake(3); }
  resize(w, h) { this.w = w; this.h = h; this.R.setSize(w, h, false); this.cam.aspect = w / h; this.offset(); this.wake(3); }
  offset(sx = this.shift[0], sy = this.shift[1]) { this.shift = [sx, sy]; if (!this.w) return; this.cam.setViewOffset(this.w, this.h, sx, sy, this.w, this.h); this.cam.updateProjectionMatrix(); this.wake(3); }
  /* what lies under the finger; r = tolerance in pixels */
  pick(x, y, r = 0, accept, only) {
    const s = 17, h = 8, k = r ? Math.max(1, r / h) : 1; this.cam.setViewOffset(this.w, this.h, this.shift[0] + x - h * k, this.shift[1] + y - h * k, s * k, s * k); this.cam.updateProjectionMatrix();
    const vis = [];
    for (const n in this.layers) for (const m of this.layers[n].M) { vis.push([m, m.visible]); if (n === 'attach' || m.userData.pass) m.visible = false; else { m.material = m.userData.pick; m.material.uniforms.uOnly.value = only ?? -1; } }
    const old = this.R.getPixelRatio(); this.R.setRenderTarget(this.pt); this.R.clear(); this.R.render(this.scene, this.cam); this.R.readRenderTargetPixels(this.pt, 0, 0, s, s, this.px); this.R.setRenderTarget(null);
    for (const [m, v] of vis) { m.visible = v; m.material = m.userData.show; } this.offset();
    const at = (a, b) => { const q = (b * s + a) * 4, id = this.px[q] | this.px[q + 1] << 8 | this.px[q + 2] << 16; return id ? [(id - 1) % W, (id - 1) / W | 0] : null; };
    const c = at(h, h); if (!r || c && (!accept || accept(...c))) return c;
    let best = null, bd = 1e9; for (let a = 0; a < s; a++) for (let b = 0; b < s; b++) { const q = at(a, b); if (!q) continue; const d = (a - h) ** 2 + (b - h) ** 2; if (d <= h * h && (accept ? accept(...q) : 1) && d < bd) { bd = d; best = q; } }
    return best || c;
  }
  sceneCentre(p, row) { const v = toScene(p.c); if (row) v.x = -v.x; return v; }
  go(target, pos, ms = 750) { this.fly = {t0: this.ctl.target.clone(), p0: this.cam.position.clone(), t: target, p: pos, s: performance.now(), ms: matchMedia('(prefers-reduced-motion:reduce)').matches ? 1 : ms}; this.wake(3); }
  fit(size) { const f = this.cam.fov * Math.PI / 360, a = this.free ? this.free[0] / this.free[1] : this.cam.aspect, hh = this.free ? this.free[1] / this.h : 1; return size / 2 / Math.tan(f) / Math.min(1, a) / hh; }
  home(now, dir = new Vector3(0, 0, 1)) { const t = new Vector3(0, .85, 0), f = this.cam.fov * Math.PI / 360, a = this.free ? this.free[0] / this.free[1] : this.cam.aspect, hh = this.free ? this.free[1] / (this.h || 1) : 1, d = Math.max(2.02 / 2 / Math.tan(f), .92 / 2 / Math.tan(f) / a) / hh, p = t.clone().addScaledVector(dir, d); if (now) { this.ctl.target.copy(t); this.cam.position.copy(p); this.ctl.update(); this.wake(3); } else this.go(t, p); }
  look(dir) { const d = this.cam.position.distanceTo(this.ctl.target), t = this.ctl.target.clone(), n = new Vector3(...dir).normalize(); this.go(t, t.clone().addScaledVector(n, d)); }
  focus(centre, radius, dir) { const d = Math.max(.2, this.fit(radius * 2) * 1.6), n = dir || this.cam.position.clone().sub(this.ctl.target).normalize(); this.go(centre, centre.clone().addScaledVector(n, d)); }
  project(v) { const q = v.clone().project(this.cam); return [(q.x + 1) / 2 * this.w, (1 - q.y) / 2 * this.h, q.z < 1]; }
  span(rad, d) { return this.h * .5 * Math.min(1, rad / d / Math.tan(this.cam.fov * Math.PI / 360)) + 4; }
  hits(i, row) { let s = 0; for (let q = 0; q < 17 * 17; q++) if ((this.px[q * 4] | this.px[q * 4 + 1] << 8 | this.px[q * 4 + 2] << 16) - 1 === i + row * W) s++; return s; }
  /* how much of a structure would be seen from there if nothing covered it */
  solo(i, row, dir) { const p = this.atlas.parts[i], c = this.sceneCentre(p, row), keep = [this.cam.position.clone(), this.cam.quaternion.clone()], sx = this.shift, d = Math.max(.12, p.rad * 5); this.shift = [0, 0]; this.cam.position.copy(c).addScaledVector(dir, d); this.cam.lookAt(c); this.cam.near = .01; this.cam.far = d + 3; this.cam.updateMatrixWorld(); this.pick(this.w / 2, this.h / 2, this.span(p.rad, d), 0, i); const s = this.hits(i, row); this.cam.position.copy(keep[0]); this.cam.quaternion.copy(keep[1]); this.cam.updateMatrixWorld(); this.offset(...sx); this.wake(2); return s; }
  /* the direction from which a structure is seen best */
  best(i, row, bare) {
    const p = this.atlas.parts[i], c = this.sceneCentre(p, row), keep = [this.cam.position.clone(), this.ctl.target.clone(), this.cam.quaternion.clone()], sx = this.shift, d = Math.max(.12, p.rad * 5); let B = [-1, new Vector3(0, 0, 1)]; this.shift = [0, 0];
    const front = c.z >= -.01 ? 0 : 4;
    for (const el of [0.06, -.75, .8]) if (el < .1 && el > 0 || B[0] < 14) for (let k = 0; k < 8; k++) { const a = (k + front) * Math.PI / 4, n = new Vector3(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el)); this.cam.position.copy(c).addScaledVector(n, d); this.cam.lookAt(c); this.cam.near = .01; this.cam.far = d + 3; this.cam.updateMatrixWorld(); this.pick(this.w / 2, this.h / 2, this.span(p.rad, d), bare ? q => q === i : 0, bare && i); let s = this.hits(i, row); s *= Math.abs(el) > .1 ? .62 : 1; if (s > B[0]) B = [s, n]; }
    this.cam.position.copy(keep[0]); this.ctl.target.copy(keep[1]); this.cam.quaternion.copy(keep[2]); this.cam.updateMatrixWorld(); this.offset(...sx); this.wake(2); return {score: B[0], dir: B[1]};
  }
  tick() {
    if (document.hidden) return; const t0 = performance.now();
    if (this.fly) { const f = this.fly, u = Math.min(1, (t0 - f.s) / f.ms), k = u * u * (3 - 2 * u), t = f.t0.clone().lerp(f.t, k), a = f.p0.clone().sub(f.t0), b = f.p.clone().sub(f.t), l = a.length() * (1 - k) + b.length() * k; a.normalize(); b.normalize(); let n = a.clone().lerp(b, k); if (n.length() < .15) n.add(new Vector3(b.z, .1, -b.x).multiplyScalar(Math.sin(k * Math.PI))); n.normalize(); this.ctl.target.copy(t); this.cam.position.copy(t).addScaledVector(n, l); if (u >= 1) this.fly = null; this.need = 3; }
    this.ctl.update(); if (this.need <= 0) return; this.need--;
    const T = this.ctl.target; T.clamp(new Vector3(-.5, -.12, -.35), new Vector3(.5, 1.85, .35));
    const D = this.cam.position.distanceTo(T); this.cam.near = Math.max(.004, D * .02); this.cam.far = D + 3; this.cam.updateProjectionMatrix();
    this.R.render(this.scene, this.cam); this.onframe();
    /* on slow phones lower the resolution while moving */
    if (this.last && t0 - this.last < 200 && this.moving) { this.slow = this.slow * .9 + (t0 - this.last) * .1; const want = this.slow > 34 ? Math.max(1, this.dpr * .6) : this.dpr; if (want !== this.R.getPixelRatio() && want < this.dpr) { this.R.setPixelRatio(want); this.R.setSize(this.w, this.h, false); } } else if (!this.moving && !this.fly && this.R.getPixelRatio() !== this.dpr) { this.R.setPixelRatio(this.dpr); this.R.setSize(this.w, this.h, false); this.need = 2; }
    this.last = t0;
  }
}
