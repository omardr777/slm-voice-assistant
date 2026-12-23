// Averages many renders per frame (moved lens, moved lights) for soft shadows and real depth of field, then adds bloom, grain and type on a 2D canvas.
const V3 = THREE.Vector3, TAU = Math.PI * 2, mix = (a, b, p) => a + (b - a) * p, rnd = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const GLC = document.createElement('canvas'), R = new THREE.WebGLRenderer({ canvas: GLC, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
R.setSize(1920, 1080, false); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.NoToneMapping; R.localClippingEnabled = true; R.getContext().getExtension('EXT_float_blend');
const ENV = new THREE.PMREMGenerator(R);
// a studio of soft boxes for reflections: [[color, power, w, h, x, y, z], ...]
const studio = (list, base = '#000') => { const s = new THREE.Scene(); s.background = new THREE.Color(base); for (const [c, p, w, h, x, y, z] of list) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(p), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); } return ENV.fromScene(s, .01).texture; };
const phys = (c, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: .5, ...o }), basic = (c, p = 1, o = {}) => new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(p), ...o });
const mesh = (p, g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.position.set(x, y, z); p.add(o); return o; };
const rbox = (w, h, d, r) => new THREE.RoundedBoxGeometry(w, h, d, 6, r);
const slab = (w, h, d, r, b = .03) => { const s = new THREE.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * b, bevelSize: b, bevelOffset: -b, bevelThickness: b, bevelSegments: 5, curveSegments: 24 }); g.translate(0, 0, -(d - 2 * b) / 2); return g; };
const pic = (p, w, h, draw, { res = 220, power = 1, lit = false, x = 0, y = 0, z = 0, add = false, rough = .8 } = {}) => { const c = document.createElement('canvas'); c.width = w * res; c.height = h * res; const k = c.getContext('2d'); k.scale(res, res); draw(k, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; const m = lit ? new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: rough, envMapIntensity: .3 }) : new THREE.MeshBasicMaterial({ map: t, transparent: true, color: new THREE.Color(1, 1, 1).multiplyScalar(power) }); m.depthWrite = false; if (add) m.blending = THREE.AdditiveBlending; const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m); o.position.set(x, y, z); o.receiveShadow = lit; p.add(o); return o; };
const tx = (k, s, x, y, z, c, f = '500', fam = 'Helvetica Neue', al = 'left', sp = 0) => { k.font = `${f} ${z}px "${fam}"`; k.letterSpacing = sp * z + 'px'; k.textAlign = al; k.textBaseline = 'alphabetic'; k.fillStyle = c; k.fillText(s, x, y); };
const shapes = d => new THREE.SVGLoader().parse(`<svg xmlns="http://www.w3.org/2000/svg"><path d="${d}"/></svg>`).paths.flatMap(p => THREE.SVGLoader.createShapes(p));
const ham = (i, n) => { let b = i, r = 0, f = .5; while (b) { r += f * (b & 1); b >>= 1; f /= 2; } return [(i + .5) / n, r]; };
const rt = new THREE.WebGLRenderTarget(1920, 1080, { type: THREE.HalfFloatType }), acc = new THREE.WebGLRenderTarget(1920, 1080, { type: THREE.FloatType, depthBuffer: false });
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; qs.add(quad);
const vs = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
const addM = new THREE.ShaderMaterial({ uniforms: { m: { value: rt.texture }, w: { value: 1 } }, vertexShader: vs, fragmentShader: 'uniform sampler2D m;uniform float w;varying vec2 u;void main(){gl_FragColor=vec4(min(texture2D(m,u).rgb,vec3(12.))*w,1.);}', blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false });
const outM = new THREE.ShaderMaterial({ uniforms: { m: { value: acc.texture }, ex: { value: 1 }, hi: { value: 0 } }, vertexShader: vs, depthTest: false, fragmentShader: `uniform sampler2D m;uniform float ex,hi;varying vec2 u;
 vec3 neutral(vec3 c){float a=.76,d=.15,x=min(c.r,min(c.g,c.b)),o=x<.08?x-6.25*x*x:.04;c-=o;float p=max(c.r,max(c.g,c.b));if(p<a)return c;float e=1.-a,n=1.-e*e/(p+e-a);c*=n/p;float g=1.-1./(d*(p-n)+1.);return mix(c,vec3(n),g);}
 void main(){vec3 c=texture2D(m,u).rgb*ex;c=hi>0.?max(c-hi,vec3(0.))*.5:neutral(c);c=mix(c*12.92,1.055*pow(max(c,vec3(.0031308)),vec3(1./2.4))-.055,step(.0031308,c));gl_FragColor=vec4(c,1.);}` });
// L.move(i, N) runs before every sample, so an animated film gets real motion blur
// L: {scene, to, dist, az, el, fov, blur, focus, lights:[{l, pos, r}], ex, bloom, hi, grain, vig, type(k), N}
const shoot = (L, out) => {
  const N = L.N || 160, cam = new THREE.PerspectiveCamera(L.fov || 28, 16 / 9, .5, 400);
  R.setRenderTarget(acc); R.setClearColor(0, 1); R.clear();
  for (let i = 0; i < N; i++) {
    L.move?.(i, N); const to = new V3(...L.to), az = (L.az || 0) * Math.PI / 180, el = (L.el || 0) * Math.PI / 180;
    const [a, b] = ham(i, N), dir = new V3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)); cam.position.copy(to).addScaledVector(dir, L.dist); cam.lookAt(to); cam.updateMatrixWorld();
    const r = Math.sqrt(a) * (L.blur || 0), th = b * TAU, dx = r * Math.cos(th), dy = r * Math.sin(th), n = cam.near, foc = L.focus || L.dist, top = n * Math.tan(cam.fov * Math.PI / 360), right = top * 16 / 9, sx = -dx * n / foc + (rnd(i) - .5) * 2 * right / 1920, sy = -dy * n / foc + (rnd(i + 999) - .5) * 2 * top / 1080;
    cam.position.addScaledVector(new V3().setFromMatrixColumn(cam.matrixWorld, 0), dx).addScaledVector(new V3().setFromMatrixColumn(cam.matrixWorld, 1), dy); cam.updateMatrixWorld();
    cam.projectionMatrix.makePerspective(-right + sx, right + sx, top + sy, -top + sy, n, cam.far); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    (L.lights || []).forEach(({ l, pos, r: lr, dome }, j) => { if (dome) { const z = .05 + .95 * ham(i * 7 % N, N)[1], ph = a * TAU, q = Math.sqrt(1 - z * z); l.position.set(to.x + q * Math.cos(ph) * 40, z * 40, to.z + q * Math.sin(ph) * 40); } else { const u = Math.sqrt(rnd(i * 3 + j)) * lr, v = rnd(i * 5 + j + 40) * TAU; l.position.set(pos[0] + u * Math.cos(v), pos[1] + u * Math.sin(v), pos[2] + (rnd(i + 7 * j) - .5) * lr); } l.updateMatrixWorld(); });
    L.each?.(i, N); R.setRenderTarget(rt); R.autoClear = true; R.render(L.scene, cam); addM.uniforms.w.value = 1 / N; quad.material = addM; R.setRenderTarget(acc); R.autoClear = false; R.render(qs, qc); R.autoClear = true;
  }
  const k = out.getContext('2d'), final = hi => { outM.uniforms.ex.value = L.ex || 1; outM.uniforms.hi.value = hi; quad.material = outM; R.setRenderTarget(null); R.render(qs, qc); };
  k.globalCompositeOperation = 'source-over'; k.filter = 'none'; k.globalAlpha = 1; final(0); k.drawImage(GLC, 0, 0);
  if (L.bloom) { final(L.hi || .7); k.globalCompositeOperation = 'lighter'; for (const [s, o] of [[10, .5], [34, .4], [90, .35]]) { k.filter = `blur(${s}px)`; k.globalAlpha = o * L.bloom; k.drawImage(GLC, 0, 0); } k.filter = 'none'; k.globalAlpha = 1; k.globalCompositeOperation = 'source-over'; }
  if (L.vig) { const g = k.createRadialGradient(960, 540, 420, 960, 540, 1150); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${L.vig})`); k.fillStyle = g; k.fillRect(0, 0, 1920, 1080); }
  L.type?.(k);
  if (L.grain) { const im = k.getImageData(0, 0, 1920, 1080), d = im.data; for (let i = 0; i < d.length; i += 4) { const g = (Math.random() + Math.random() - 1) * L.grain; d[i] += g; d[i + 1] += g; d[i + 2] += g; } k.putImageData(im, 0, 0); }
};
const dirLight = (s, c, p, size = 14, tgt = [0, 0, 0]) => { const l = new THREE.DirectionalLight(c, p); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); const q = l.shadow.camera; q.left = q.bottom = -size; q.right = q.top = size; q.near = .5; q.far = 120; l.shadow.normalBias = .02; l.target.position.set(...tgt); s.add(l, l.target); return l; };
const spot = (s, c, p, ang, tgt = [0, 0, 0], pen = .4) => { const l = new THREE.SpotLight(c, p, 0, ang, pen, 2); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.normalBias = .02; l.target.position.set(...tgt); s.add(l, l.target); return l; };
