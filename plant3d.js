/* 3D view of the whole plant: feed line, column with its trays, condenser loop and reboiler loop. Uses three.js (global THREE).
   Plant3D(host, still, onStage) -> {set(state), view(name), zoom(k), resize(), run(on)}. Layout is schematic; sizes and colours follow the state. */
function Plant3D(host, still, onStage) {
  const T = THREE, V = (x, y, z = 0) => new T.Vector3(x, y, z);
  const ren = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: false });
  ren.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); ren.outputEncoding = T.sRGBEncoding;
  ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; ren.shadowMap.autoUpdate = false;
  host.prepend(ren.domElement);
  const scene = new T.Scene(); scene.background = new T.Color('#0e3a40');
  const cam = new T.PerspectiveCamera(32, 1, .1, 200), ctl = new T.OrbitControls(cam, ren.domElement);
  ctl.enableDamping = !still; ctl.enableZoom = false; ctl.enablePan = false; ctl.minPolarAngle = .35; ctl.maxPolarAngle = 1.55;
  ren.domElement.style.touchAction = 'pan-y';
  scene.add(new T.HemisphereLight('#f4ffff', '#23474b', .85));
  const sun = new T.DirectionalLight('#fff6e6', 1.15); sun.position.set(-9, 20, 15); sun.target.position.set(0, 3, 0); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 13, bottom: -13, near: 1, far: 55 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .03;
  scene.add(sun, sun.target); const back = new T.DirectionalLight('#9fd6e6', .35); back.position.set(8, 6, -8); scene.add(back);
  const lin = c => new T.Color(c).convertSRGBToLinear(), mat = (color, o = {}) => new T.MeshStandardMaterial({ color: lin(color), metalness: .25, roughness: .45, ...o });
  const M = { steel: mat('#c9d5d6'), dark: mat('#5d7a7f'), paint: mat('#2b8fd0', { metalness: .1 }), cast: mat('#e9f1f1'), brass: mat('#ffd23f', { metalness: .1 }), conc: mat('#8fa5a7', { metalness: 0, roughness: .95 }), hot: mat('#ff5a3c', { metalness: .1 }), cool: mat('#63c5f0', { metalness: .1 }),
    shell: mat('#c9d5d6', { side: T.DoubleSide }), glass: mat('#e8ffff', { transparent: true, opacity: .2, roughness: .08, depthWrite: false, side: T.DoubleSide }), drop: new T.MeshBasicMaterial({ color: '#fff' }) };
  const keep = new Set(Object.values(M));
  const mesh = (g, m, p, par, sh = true) => { const o = new T.Mesh(g, m); if (p) o.position.copy(p); o.castShadow = sh && !m.transparent; o.receiveShadow = !m.transparent; par.add(o); return o; };
  const cyl = (r, h, m, p, par, ax = 'y', r2 = r, seg = 32) => { const o = mesh(new T.CylinderGeometry(r2, r, h, seg), m, p, par); if (ax == 'x') o.rotation.z = -Math.PI / 2; if (ax == 'z') o.rotation.x = Math.PI / 2; return o; };
  const box = (w, h, d, m, p, par) => mesh(new T.BoxGeometry(w, h, d), m, p, par);
  const ground = mesh(new T.CircleGeometry(60, 48), new T.MeshStandardMaterial({ color: lin('#1c5259'), roughness: 1 }), null, scene, false); ground.rotation.x = -Math.PI / 2;
  scene.fog = new T.Fog('#0e3a40', 34, 75);

  /* ---- fixed equipment: three identical pumps ---- */
  const FX = -5.6, PY = .95, fixed = new T.Group(), imps = []; scene.add(fixed);
  function pump(ox, oz) { const PX = 0, g0 = new T.Group(); g0.position.set(ox, 0, oz); fixed.add(g0);
  box(3, .22, 1.3, M.conc, V(.85, .11), g0); box(2.7, .1, .95, M.dark, V(.85, .27), g0);
  const vol = new T.Shape(); /* spiral casing outline, seen along the shaft */
  for (let i = 0; i <= 60; i++) { const a = -Math.PI / 2 + i / 60 * 2 * Math.PI, r = .44 + .16 * i / 60; vol[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); }
  const ext = { depth: .3, bevelEnabled: true, bevelThickness: .05, bevelSize: .05, bevelSegments: 4, curveSegments: 40 };
  const cas = mesh(new T.ExtrudeGeometry(vol, ext), M.glass, V(PX - .15, PY), g0); cas.rotation.y = Math.PI / 2;
  const rim = mesh(new T.TorusGeometry(.6, .045, 12, 60), M.paint, V(PX + .17, PY), g0); rim.rotation.y = Math.PI / 2;
  cyl(.62, .09, M.paint, V(PX + .24, PY), g0, 'x'); /* back plate */
  const imp = new T.Group(); imp.position.set(PX, PY, 0); g0.add(imp); imps.push(imp);
  cyl(.4, .035, M.brass, V(.12, 0), imp, 'x'); cyl(.11, .24, M.brass, V(.02, 0), imp, 'x', .07);
  for (let i = 0; i < 6; i++) { const s = new T.CatmullRomCurve3([0, 1, 2, 3, 4].map(j => { const r = .1 + j * .073, a = i * Math.PI / 3 - j * .27; return V(0, Math.cos(a) * r, Math.sin(a) * r); })), n = 14, pos = [], ix = [];
    for (let j = 0; j <= n; j++) { const p = s.getPoint(j / n); pos.push(-.09, p.y, p.z, .11, p.y, p.z); if (j < n) { const k = j * 2; ix.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(ix); g.computeVertexNormals(); const m = mesh(g, M.brass2 || (M.brass2 = mat('#ffd23f', { metalness: .1, side: T.DoubleSide })), null, imp); keep.add(M.brass2); }
  cyl(.2, .55, M.paint, V(PX + .55, PY), g0, 'x', .15); box(.3, .5, .35, M.paint, V(PX + .55, .56), g0); /* bearing housing */
  cyl(.055, .5, M.steel, V(PX + .98, PY), g0, 'x'); cyl(.15, .2, M.dark, V(PX + .98, PY), g0, 'x'); /* shaft, coupling */
  cyl(.37, .95, M.paint, V(PX + 1.62, PY), g0, 'x'); cyl(.39, .12, M.dark, V(PX + 2.15, PY), g0, 'x', .33); /* motor, fan cowl */
  for (let i = 0; i < 20; i++) { const a = i / 20 * Math.PI * 2, f = box(.85, .07, .02, M.paint, V(PX + 1.62, PY + Math.cos(a) * .4, Math.sin(a) * .4), g0); f.rotation.x = a; }
  box(.34, .24, .22, M.dark, V(PX + 1.55, PY + .46), g0); box(.8, .3, .6, M.paint, V(PX + 1.62, .46), g0);
  }
  pump(FX, 0); pump(6.4, 2); pump(4.3, 3.9);
  /* drum */
  const DX = -8.4, DY = 3.75, drum = new T.Group(); drum.position.set(DX, DY, 0); fixed.add(drum);
  for (const a of [.785, 2.356, 3.927, 5.498]) box(.12, 2.9, .12, M.dark, V(DX + Math.sin(a) * .78, 1.45, Math.cos(a) * .78), fixed);
  const dg = r => [mesh(new T.CylinderGeometry(r, r, 1.7, 40, 1, true), M.glass, null, drum), ...[1, -1].map(s => { const c = mesh(new T.SphereGeometry(r, 40, 12, 0, Math.PI * 2, 0, Math.PI / 2), M.glass, V(0, s * .85), drum); c.scale.y = .4 * s; return c; })];
  dg(.92); for (const y of [.85, -.85]) { const t = mesh(new T.TorusGeometry(.93, .035, 10, 48), M.steel, V(0, y), drum); t.rotation.x = Math.PI / 2; }
  box(.36, .1, .36, M.conc, V(-3.35, .05, -.42), fixed);
  /* steel structure that carries the condenser and the reflux drum */
  for (const x of [5.3, 8.9]) for (const z of [-.95, .95]) box(.14, 7.3, .14, M.dark, V(x, 3.65, z), fixed);
  for (const y of [4.1, 7.25]) { for (const z of [-.95, .95]) box(3.74, .14, .1, M.dark, V(7.1, y, z), fixed); for (const x of [5.3, 8.9]) box(.1, .14, 1.9, M.dark, V(x, y, 0), fixed); box(3.6, .04, 1.8, M.dark, V(7.1, y + .08, 0), fixed); }
  const CX = 7.1, CY = 8.1, RY = 4.95, KX = 3.1, KY = 1.75;

  /* ---- parts that follow the condition ---- */
  let dyn = null, runs = [], fall = null, rise = null, cur = null;
  function path(pts, f = .32) { const c = new T.CurvePath(); let a = pts[0];
    for (let i = 1; i < pts.length; i++) { const p = pts[i]; if (i == pts.length - 1) { c.add(new T.LineCurve3(a, p)); break; }
      const n = pts[i + 1], q = p.clone().add(a.clone().sub(p).setLength(Math.min(f, p.distanceTo(a) * .5))), s = p.clone().add(n.clone().sub(p).setLength(Math.min(f, p.distanceTo(n) * .5))); c.add(new T.LineCurve3(a, q)); c.add(new T.QuadraticBezierCurve3(q, p, s)); a = s; } return c; }
  function pipe(pts, r, liq, speed, n, gas) {
    const c = path(pts, .3 + r), seg = Math.round(c.getLength() * 14); mesh(new T.TubeGeometry(c, seg, r, 18), M.glass, null, dyn); mesh(new T.TubeGeometry(c, seg, r * .8, 16), liq, null, dyn);
    const k = Math.max(4, Math.round(c.getLength() * n)), im = new T.InstancedMesh(new T.SphereGeometry(1, 8, 6), M.drop, k); dyn.add(im);
    runs.push({ im, k, len: c.getLength(), speed, r, gas, pts: c.getSpacedPoints(240), s: Array.from({ length: k }, (_, i) => [i / k, i * 2.4, gas ? .5 + (i * 7 % 5) / 6 : 1]) }); return c; }
  const flange = (x, y, r, ax, z = 0) => { for (const d of [-.035, .035]) cyl(r * 1.75, .05, M.steel, ax == 'x' ? V(x + d, y, z) : V(x, y + d, z), dyn, ax); };
  const lit = (c, o = {}) => { const k = lin(c); return new T.MeshStandardMaterial({ color: k, emissive: k, emissiveIntensity: .1, roughness: .3, side: T.DoubleSide, ...o }); };
  const gasOf = (c, a = .45) => lit(c, { transparent: true, opacity: a, depthWrite: false });
  const caps = (R, y, d, m, k = .45) => { const c = mesh(new T.SphereGeometry(R, 48, 14, 0, Math.PI * 2, 0, Math.PI / 2), m, V(0, y), dyn); c.scale.y = k * d; return c; };
  const arrow = (x, y, z, m) => { const a = mesh(new T.ConeGeometry(.24, .5, 24), m, V(x + .25, y, z), dyn); a.rotation.z = -Math.PI / 2; };
  /* a lying drum along x: glass shell, half-full liquid, domed ends */
  function lying(x, y, z, r, len, liq, level) {
    const g = new T.Group(); g.position.set(x, y, z); dyn.add(g);
    const t = mesh(new T.CylinderGeometry(r, r, len, 40, 1, true), M.glass, null, g); t.rotation.z = Math.PI / 2;
    for (const d of [-1, 1]) { const c = mesh(new T.SphereGeometry(r, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), M.glass, V(d * len / 2, 0), g); c.rotation.z = -d * Math.PI / 2; c.scale.y = .45; const q = mesh(new T.TorusGeometry(r + .01, .03, 8, 48), M.steel, V(d * len / 2, 0), g); q.rotation.y = Math.PI / 2; }
    if (liq) { const a = Math.acos(1 - 2 * level), sh = new T.Shape(), rr = r * .95; for (let i = 0; i <= 30; i++) { const w = -a + 2 * a * i / 30; sh[i ? 'lineTo' : 'moveTo'](Math.sin(w) * rr, -Math.cos(w) * rr); } const l = mesh(new T.ExtrudeGeometry(sh, { depth: len + r * .4, bevelEnabled: false }), liq, V(-(len + r * .4) / 2, 0), g); l.rotation.y = Math.PI / 2; }
    for (const d of [-.33, .33]) box(.14, r * .7 + .1, r * 1.5, M.dark, V(d * len, -r * 1.02), g); return g; }
  function tubes(g, r, len, m, y0 = 0) { for (let i = 0; i < 13; i++) { const a = i * 2.4, d = r * Math.sqrt(i / 13); const c = cyl(.045, len, m, V(0, y0 + Math.cos(a) * d, Math.sin(a) * d), g, 'x', .045, 10); c.castShadow = false; } }
  let trays = [];
  function set(s) { /* s: R column radius, hf height factor, stages[] {n, c, feed} top to bottom, r feed pipe, r2 after heater, vap, v, colours: feed, top, topV, bot, botV, qc, qr 0..1, name */
    if (dyn) { scene.remove(dyn); dyn.traverse(o => { o.geometry && o.geometry.dispose(); if (o.material && !keep.has(o.material)) o.material.dispose(); if (o.isInstancedMesh) o.dispose(); }); }
    dyn = new T.Group(); scene.add(dyn); runs = []; trays = []; cur = s;
    const R = s.R, r = s.r, r2 = s.r2, n = s.stages.length, b = 2.2, tz = 7.2 * s.hf, t0 = 3.35, pitch = tz / (n - .2), ty = i => t0 + tz - pitch * (i + .55), top = t0 + tz + .95, fi = s.stages.findIndex(t => t.feed);
    const L = lit(s.feed), LT = lit(s.top), LB = lit(s.bot), GT = gasOf(s.topV), GB = gasOf(s.botV), y = Math.max(3.1, ty(fi) + Math.min(.27, pitch * .55));
    s.y = y; s.top_ = top;
    /* ---- feed line ---- */
    const PX = FX; cyl(.86, 1.25, L, V(DX, DY - .2), dyn, 'y', .86, 40); const bt = mesh(new T.SphereGeometry(.86, 40, 12, 0, Math.PI * 2, 0, Math.PI / 2), L, V(DX, DY - .82), dyn); bt.scale.y = -.4;
    pipe([V(DX, DY - 1.15), V(DX, PY), V(PX - .2, PY)], r, L, s.v, 3); flange(PX - .32, PY, r, 'x'); flange(DX, DY - 1.35, r, 'y');
    const casing = (x, z, m) => { const lm = m.clone(); lm.transparent = true; lm.opacity = .45; lm.depthWrite = false; const g = mesh(new T.TorusGeometry(.48, .1, 12, 48), lm, V(x, PY, z), dyn, false); g.rotation.y = Math.PI / 2; };
    casing(PX, 0, L);
    const hx = -2.55, end = s.vap ? hx - .5 : -R * .1, vr = Math.max(r * 1.7, .17);
    pipe([V(PX, PY + .5), V(PX, y), V(end, y)], r, L, s.v, 3); flange(PX, PY + .72, r, 'y');
    mesh(new T.SphereGeometry(vr, 28, 18), M.cast, V(PX, 2.15), dyn); flange(PX, 2.15 + vr + .05, r, 'y'); flange(PX, 2.15 - vr - .05, r, 'y'); cyl(vr * .55, .1, M.dark, V(PX, 2.15, vr), dyn, 'z');
    const valve = (x, y, z, r) => { const vr = Math.max(r * 1.7, .17); mesh(new T.SphereGeometry(vr, 28, 18), M.cast, V(x, y, z), dyn); flange(x - vr - .05, y, r, 'x', z); flange(x + vr + .05, y, r, 'x', z); cyl(.045, .55, M.steel, V(x, y + vr + .2, z), dyn); cyl(.3, .07, M.paint, V(x, y + vr + .5, z), dyn); mesh(new T.SphereGeometry(.29, 28, 10, 0, Math.PI * 2, 0, Math.PI / 2), M.paint, V(x, y + vr + .53, z), dyn).scale.y = .55; };
    const cx = -4.35; valve(cx, y, 0, r);
    box(.12, y - r, .12, M.dark, V(-3.35, (y - r) / 2, -.42), dyn); box(.14, .1, .62, M.dark, V(-3.35, y - r * 1.05 - .05, -.18), dyn);
    if (s.vap) { cyl(.36, .8, M.cast, V(hx, y), dyn, 'x'); for (const d of [-.44, .44]) cyl(.42, .07, M.steel, V(hx + d, y), dyn, 'x'); cyl(.07, .6, M.hot, V(hx - .2, y + .6), dyn); cyl(.07, .5, M.steel, V(hx + .2, y - .55), dyn); pipe([V(hx + .5, y), V(-R * .1, y)], r2, gasOf(s.feed, 1 - .65 * s.vap), s.v * 1.8, 6, true); }
    const rn = s.vap ? r2 : r; const noz = (x, y, r) => { cyl(r * 1.35, .3, M.steel, V(x, y), dyn, 'x'); flange(x + Math.sign(x) * .2, y, r, 'x'); }; noz(-R - .1, y, rn);
    /* ---- column, cut open from the first tray to the last ---- */
    const w0 = 3.05, w1 = top - .3; const sh = (h, p, a, l) => mesh(new T.CylinderGeometry(R, R, h, 72, 1, true, a, l), M.shell, p, dyn);
    sh(w0 - b, V(0, (w0 + b) / 2), 0, Math.PI * 2); sh(top - w1, V(0, (top + w1) / 2), 0, Math.PI * 2); sh(w1 - w0, V(0, (w0 + w1) / 2), 1.3, Math.PI * 2 - 2.6);
    caps(R, top, 1, M.shell); caps(R, b, -1, M.shell); cyl(R * .92, b, M.dark, V(0, b / 2 - .1), dyn, 'y', R * .92, 48); for (const q of [w0, w1, b, top]) { const t = mesh(new T.TorusGeometry(R + .01, .035, 10, 64), M.dark, V(0, q), dyn); t.rotation.x = Math.PI / 2; }
    cyl(R - .03, .5, LB, V(0, w0 - .15), dyn, 'y', R - .03, 48); /* sump */
    s.stages.forEach((st, i) => { const q = ty(i), side = (i - fi) % 2 ? 1 : -1, lh = Math.min(.1, pitch * .24), tm = lit(st.c, { transparent: true, opacity: .85, emissiveIntensity: .14 });
      cyl(R - .03, .03, M.steel, V(0, q), dyn, 'y', R - .03, 48); const l = cyl(R - .05, lh, tm, V(0, q + .015 + lh / 2), dyn, 'y', R - .05, 48); l.castShadow = false; l.userData.stage = st.n; trays.push(l);
      box(.03, pitch * .8 + lh, R * 1.1, M.steel, V(side * R * .8, q - pitch * .4 + lh), dyn); });
    /* ---- overhead: vapor line, condenser, reflux drum, reflux pump ---- */
    const oy = top + 1.05, rl = .1, rv = .2, cr = .42 + .24 * s.qc, yr = t0 + tz + .3;
    pipe([V(0, top + R * .4), V(0, oy), V(CX, oy), V(CX, CY + cr - .05)], rv, GT, 1.5, 2.4, true); flange(0, top + R * .45 + .12, rv, 'y');
    const cg = lying(CX, CY, 0, cr, 2.3, null); cg.position.y = 7.45 + cr; tubes(cg, cr * .72, 2.3, M.paint); cyl(cr * 1.02, .3, M.paint, V(1.25, 0), cg, 'x'); cyl(.08, .8, M.cool, V(1.25, cr + .3), cg); cyl(.08, .7, M.cool, V(1.25, -cr - .2), cg);
    const dc = lying(CX, RY, 0, .5, 2.2, LT, .55); dc.position.y = 4.75;
    pipe([V(CX, 7.55), V(CX, 5.2)], rl, LT, 1, 4); pipe([V(5.95, 4.4), V(5.95, PY), V(5.95, PY, 2), V(6.2, PY, 2)], rl, LT, 1, 3); flange(6.08, PY, rl, 'x', 2);
    casing(6.4, 2, LT); const tee = 3; pipe([V(6.4, PY + .5, 2), V(6.4, tee, 2), V(9.9, tee, 2)], rl, LT, .7, 3); flange(6.4, PY + .72, rl, 'y', 2); valve(8.1, tee, 2, rl); arrow(9.9, tee, 2, LT);
    pipe([V(6.4, tee, 2), V(4.6, tee, 2), V(4.6, yr, 2), V(4.6, yr, 0), V(R * .15, yr, 0)], rl, LT, .8 + s.rr, 3); mesh(new T.SphereGeometry(rl * 1.35, 20, 14), M.steel, V(6.4, tee, 2), dyn); noz(R + .1, yr, rl);
    /* ---- bottoms: kettle reboiler and bottoms pump ---- */
    const kr = .5 + .22 * s.qr, kl = 2.1, ky = 1.35 + kr * .4, kg = lying(KX + .15, ky, 0, kr, kl, gasOf(s.bot, .55), .62); tubes(kg, kr * .42, kl * .9, M.hot, -kr * .35);
    cyl(kr * .75, .28, M.cast, V(kl / 2 + .2, -kr * .2), kg, 'x'); cyl(.08, .8, M.hot, V(kl / 2 + .22, kr * .75), kg); cyl(.07, .5, M.steel, V(kl / 2 + .22, -kr * 1.1), kg);
    pipe([V(0, b - .35), V(0, .45), V(2.5, .45), V(2.5, ky - kr * .9)], rl * 1.25, LB, 1, 3); pipe([V(KX + .1, ky + kr * .95), V(KX + .1, 2.98), V(R * .7, 2.98)], rv, GB, 1.4, 3, true); noz(R + .1, 2.98, rv);
    pipe([V(3.75, ky - kr * .9), V(3.75, .7), V(3.75, .7, 3.4), V(3.75, PY, 3.9), V(4.1, PY, 3.9)], rl, LB, .8, 3); flange(3.98, PY, rl, 'x', 3.9); casing(4.3, 3.9, LB);
    pipe([V(4.3, PY + .5, 3.9), V(4.3, 2.05, 3.9), V(9.9, 2.05, 3.9)], rl, LB, .8, 3); flange(4.3, PY + .72, rl, 'y', 3.9); valve(7.6, 2.05, 3.9, rl); arrow(9.9, 2.05, 3.9, LB);
    /* feed landing on its stage, vapor rising through the trays */
    fall = new T.InstancedMesh(new T.SphereGeometry(.026, 8, 6), L, 60); fall.r = rn; fall.y0 = y; fall.h = Math.max(.04, y - rn - ty(fi) - .1); dyn.add(fall);
    rise = new T.InstancedMesh(new T.SphereGeometry(.022, 8, 6), M.drop, 220); rise.a = w0; rise.b = top - .1; rise.R = R; dyn.add(rise);
    /* names: [text, label x y z, box x0 x1 y0 y1 z0 z1 that belongs to the part, camera view it titles]. The smallest box around the point wins */
    const pumpBox = (x, z) => [x - .5, x + 2.4, 0, 1.75, z - .8, z + .8];
    anchors = [['Feed drum', [DX, DY + 1.35, 0], [DX - 1.1, DX + 1.1, 0, 5.3, -1.1, 1.1]], ['Feed pump', [PX + 1.4, PY + 1, 0], pumpBox(PX, 0), 'pump'], ['Impeller', [PX - .1, PY - .72, .5], [PX - .12, PX + .16, PY - .45, PY + .45, -.45, .45]], ['Motor', [PX + 1.62, PY + .8, 0], [PX + 1.1, PX + 2.3, .3, 1.6, -.5, .5]],
      ['Check valve', [PX + .75, 2.15, 0], [PX - .4, PX + .4, 1.8, 2.5, -.4, .4]], ['Control valve', [cx, y + 1.2, 0], [cx - .5, cx + .5, y - .35, y + 1.1, -.4, .4]], ...(s.vap ? [['Heater', [hx, y - .8, 0], [hx - .55, hx + .55, y - .85, y + 1, -.5, .5]]] : []),
      ['Feed pipe', [-3.4, y + .45, 0], [DX, -R, .5, y + .4, -.4, .4]], [s.name, [R + .75, y - .2, 0], [-R - .02, R + .02, ty(fi) - .04, ty(fi) + pitch * .8, -R, R + .02], 'stage'], ['Column', [0, top + .75, R], [-R - .06, R + .06, 0, top + .6, -R - .06, R + .06]],
      ['Vapor to condenser', [CX / 2, oy + .45, 0], [-.4, CX + .4, top + .3, oy + .4, -.4, .4]], ['Vapor to condenser ', [CX - 1, CY + 1.9, 0], [CX - .3, CX + .3, CY + cr, oy, -.3, .3]], ['Condenser', [CX - .2, 7.45 + cr * 2 + .4, 0], [5.7, 8.7, 7.36, 7.5 + cr * 2, -.9, .9], 'cond'], ['Cooling in and out', [CX + 1.3, 7.45 + cr * 2 + 1.05, 0], [CX + 1.1, CX + 1.4, 6.5, 9.6, -.12, .12]],
      ['Reflux drum', [CX, 5.65, 0], [5.6, 8.6, 4.2, 5.4, -.9, .9]], ['Reflux pump', [7.9, 1.95, 2], pumpBox(6.4, 2)], ['Reflux to column', [3.4, yr + .45, 0], [R, 6.3, 2.7, yr + .3, -.3, 2.3]], ['Distillate', [8.9, tee + .5, 2], [6.42, 10.6, 2.6, 4.2, 1.6, 2.4]],
      ['Reboiler', [KX + .1, ky - kr - .4, .5], [KX - 1.5, KX + 1.6, .55, ky + kr + .02, -.95, .95], 'reb'], ['Steam', [KX + 1.42, ky + kr * .75 + .65, 0], [KX + 1.3, KX + 1.6, ky + .1, ky + 1.4, -.12, .12]], ['Vapor to column', [2.2, 3.5, 0], [R, KX + .5, ky + kr, 3.3, -.3, .3]], ['Liquid to reboiler', [1.8, .1, .3], [R * .9, 2.8, .2, 1.2, -.3, .3]], ['Bottoms pump', [5.7, 1.95, 3.9], pumpBox(4.3, 3.9)], ['Bottoms', [8.6, 1.5, 3.9], [4.3, 10.6, 1.7, 3.3, 3.5, 4.3]]];
    part = null;
    label(); view(mode || 'plant', true); step(0); ren.shadowMap.needsUpdate = true; draw(); }

  /* ---- labels ---- */
  let anchors = [], els = [], part = null;
  function label() { els.forEach(e => e.remove()); els = anchors.map(a => { const e = document.createElement('div'); e.className = 'lab3'; e.textContent = a[0].trim(); host.append(e); return e; }); }
  const tmp = new T.Vector3();
  /* one name at a time: the part pointed at, or the part the camera button opened */
  function put() { const W = host.clientWidth, H = host.clientHeight; anchors.forEach((a, i) => { const e = els[i], on = part ? part == a : !!a[3] && a[3] == mode; e.style.visibility = on ? 'visible' : 'hidden'; if (!on) return;
    tmp.set(...a[1]).project(cam); const w = e.offsetWidth / 2 + 4; e.style.left = Math.max(w, Math.min(W - w, (tmp.x + 1) / 2 * W)) + 'px'; e.style.top = Math.max(18, Math.min(H - 18, (1 - tmp.y) / 2 * H)) + 'px'; }); }
  function partAt(p) { let best = null, size = 1e9; for (const a of anchors) { const b = a[2], e = .03; if (p.x > b[0] - e && p.x < b[1] + e && p.y > b[2] - e && p.y < b[3] + e && p.z > b[4] - e && p.z < b[5] + e) { const v = (b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4]); if (v < size) { size = v; best = a; } } } return best; }

  /* ---- camera ---- */
  let mode = '', tw = null, zoomK = 1;
  function view(n, keepAngle) { if (n != mode) part = null; const same = n == mode, y = cur ? cur.y : 5, tp = cur ? cur.top_ : 11, f = { plant: [V(.45, 5.6, .6), 21.5, 14.6, V(-.2, .22, 1)], column: [V(.6, tp / 2 + 1.2), 6.4, tp + .6, V(-.16, .12, 1)], feed: [V(-3.9, Math.max(6, y + 1.6) / 2), 12.4, Math.max(6, y + 1.6) + 1.4, V(-.3, .2, 1)], pump: [V(-5.3, 1.2), 4.4, 2.9, V(-.95, .38, 1)], stage: [V(-.9, y), 4.9, 2.9, V(-.3, .3, 1)], cond: [V(7, 5.2, .8), 7.6, 11, V(.3, .16, 1)], reb: [V(4.9, 1.9, 1.8), 11.2, 5.4, V(-.12, .42, 1)] }[n]; mode = n; if (!same) zoomK = 1;
    const t = Math.tan(cam.fov * Math.PI / 360), d = Math.max(f[2] / 2 / t, f[1] / 2 / (t * cam.aspect)) * 1.06 / zoomK, dir = same && keepAngle && ctl.moved ? cam.position.clone().sub(ctl.target).normalize() : f[3].clone().normalize(); if (!same) ctl.moved = false; scene.fog.near = d + 9; scene.fog.far = d + 48;
    const to = { p: f[0].clone().add(dir.multiplyScalar(d)), t: f[0] }; if (still || !cam.placed || (same && keepAngle)) { cam.position.copy(to.p); ctl.target.copy(to.t); ctl.update(); cam.placed = true; tw = null; draw(); } else tw = { a: cam.position.clone(), b: ctl.target.clone(), ...to, k: 0 }; }
  function zoom(k) { const z = Math.max(.6, Math.min(3, zoomK * k)); const o = cam.position.clone().sub(ctl.target).multiplyScalar(zoomK / z); zoomK = z; tw = null; cam.position.copy(ctl.target).add(o); ctl.update(); draw(); }
  ctl.addEventListener('start', () => { tw = null; ctl.moved = true; }); ctl.addEventListener('change', () => { if (still) draw(); });

  /* ---- motion ---- */
  const m4 = new T.Matrix4(), q0 = new T.Quaternion(), sc = new T.Vector3(); let clock = 0;
  const h = i => { const v = Math.sin(i * 127.1) * 43758.5; return v - Math.floor(v); };
  function step(dt) { clock += dt; for (const m of imps) m.rotation.x -= dt * 7;
    for (const u of runs) { u.s.forEach((p, i) => { const f = (p[0] + clock * u.speed * .7 / u.len) % 1, a = u.pts[Math.min(239, Math.floor(f * 240))], j = u.r * .5; m4.compose(tmp.set(a.x + Math.sin(p[1]) * j * .6, a.y + Math.cos(p[1] * 1.7) * j, a.z + u.r * .55 + Math.sin(p[1]) * j * .3), q0, sc.setScalar(u.r * (u.gas ? .22 : .16) * p[2])); u.im.setMatrixAt(i, m4); }); u.im.instanceMatrix.needsUpdate = true; }
    if (!cur) return;
    for (let i = 0; i < 60; i++) { const f = (h(i) + clock * 1.6) % 1; m4.compose(tmp.set(-.95 + .85 * (i % 12) / 11, fall.y0 - fall.r - f * f * fall.h, (h(i + 99) - .5) * fall.r * 1.2), q0, sc.setScalar(1 - .75 * cur.vap)); fall.setMatrixAt(i, m4); } fall.instanceMatrix.needsUpdate = true;
    for (let i = 0; i < 220; i++) { const f = (h(i + 7) + clock * .06 * (.7 + h(i))) % 1, a = h(i + 31) * 6.28, r = Math.sqrt(h(i + 63)) * rise.R * .78; m4.compose(tmp.set(Math.cos(a) * r, rise.a + f * (rise.b - rise.a), Math.sin(a) * r), q0, sc.setScalar(1)); rise.setMatrixAt(i, m4); } rise.instanceMatrix.needsUpdate = true; }
  function draw() { if (!host.clientWidth) return; ren.render(scene, cam); put(); }
  let on = false, last = 0, raf = 0;
  function frame(t) { if (!on) return; const dt = Math.max(0, Math.min(.05, (t - last) / 1000 || 0)); last = t; if (!document.hidden) { if (tw) { tw.k = Math.min(1, tw.k + dt / .8); const e = 1 - (1 - tw.k) ** 3; cam.position.lerpVectors(tw.a, tw.p, e); ctl.target.lerpVectors(tw.b, tw.t, e); if (tw.k == 1) tw = null; } step(dt); ctl.update(); draw(); } raf = requestAnimationFrame(frame); }
  function run(v) { if (still) { if (v) { ren.shadowMap.needsUpdate = true; draw(); } return; } if (v == on) return; on = v; if (v) { last = performance.now(); raf = requestAnimationFrame(frame); } else cancelAnimationFrame(raf); }
  function resize() { const W = host.clientWidth, H = host.clientHeight; if (!W || !H) return; ren.setSize(W, H, false); cam.aspect = W / H; cam.updateProjectionMatrix(); if (mode) view(mode, true); }
  /* point at a tray to read it */
  const ray = new T.Raycaster(), pt = new T.Vector2(); let hot = null;
  function mark(n) { if (hot) hot.material.emissiveIntensity = .14; hot = n ? trays.find(t => t.userData.stage == n) || null : null; if (hot) hot.material.emissiveIntensity = .75; if (still) draw(); }
  function point(e) { if (!dyn) return; const b = ren.domElement.getBoundingClientRect(); pt.set((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2); ray.setFromCamera(pt, cam);
    const all = ray.intersectObjects([dyn, fixed], true).filter(k => !k.object.isInstancedMesh), k = all.find(k => k.object.material != M.glass) || all[0], g = all[0], st = k && k.object.userData.stage;
    const was = part; part = k && !st ? partAt(k.point) || (g && partAt(g.point)) : null; ren.domElement.style.cursor = part || st ? 'pointer' : ''; if (onStage) onStage(st || null, e); if (part != was && !on) draw(); }
  ren.domElement.addEventListener('pointermove', e => { if (!e.buttons) point(e); }); ren.domElement.addEventListener('pointerdown', point);
  ren.domElement.addEventListener('pointerleave', e => { if (e.pointerType != 'touch' && part) { part = null; if (!on) draw(); } });
  ren.domElement.addEventListener('pointerleave', () => onStage && onStage(null));
  resize();
  return { mark, set, view, zoom, resize, run, canvas: ren.domElement, get mode() { return mode; } };
}
