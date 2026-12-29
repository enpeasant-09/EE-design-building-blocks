// Grid router with several track widths, vias, copper pours, rip-up and negotiated congestion, and physics cost fields.
// A node is layer * N + cell. All lengths are in mm.

const DX = [1, 1, 0, -1, -1, -1, 0, 1], DY = [0, 1, 1, 1, 0, -1, -1, -1];
export const RULES = { clearance: 0.2, track: 0.2, neck: 0.2, via: 0.6, drill: 0.3, edge: 0.3, holeGap: 0.25, copper: 0.035, plating: 0.02, er: 4.4, step: 0 };

export function segDist(px, py, a, b) { const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy; let t = l ? ((px - a[0]) * dx + (py - a[1]) * dy) / l : 0; t = t < 0 ? 0 : t > 1 ? 1 : t; return Math.hypot(px - a[0] - t * dx, py - a[1] - t * dy); }
export function polyDist(x, y, p) {
  const n = p.length; if (n === 1) return Math.hypot(x - p[0][0], y - p[0][1]); if (n === 2) return segDist(x, y, p[0], p[1]);
  let d = 1e9, inn = false;
  for (let i = 0, j = n - 1; i < n; j = i++) { const v = segDist(x, y, p[i], p[j]); if (v < d) d = v; if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) inn = !inn; }
  return inn ? 0 : d;
}

// Mutual capacitance per metre of two parallel tracks over a plane at height h (image method, F/m). It sets the crosstalk cost.
export function mutualC(gap, h, w, er) { const e = 8.854e-12 * (er + 1) / 2, r = w / 4, k = 1 / (2 * Math.PI * e), p = k * Math.log(2 * h / r), m = k * Math.log(Math.hypot(gap, 2 * h) / Math.max(gap, r * 2)); return m >= p ? 0 : m / (p * p - m * m); }

const FIX = 200; // weight of copper that may not be crossed
export class Router {
  hot = []; // cells of the last conflicts
  constructor(board, rules = {}) {
    if (!board.pads.length) throw Error("This board has no parts yet. Bring them in from the schematic first.");
    this.B = board; this.R = { ...RULES, ...rules };
    this.nets = board.nets.map(n => ({ id: n.id, name: n.name, w: this.R.track, vn: 1, sens: 0, aggr: 0, heat: 0, clr: 0, pair: null, pads: [], paths: [], locked: [], plane: 0, fail: false, st: null, limit: null }));
    for (const p of board.pads) if (p.net) this.nets[p.net - 1].pads.push(p.i);
    this.L = board.L; this.pres = 1; this.setup();
  }
  net(id) { return this.nets[id - 1]; }
  padShapes(p) { const f = this.B.parts[p.part]; return p.sh.map(s => ({ r: s.r, p: s.p.map(q => [q[0] + f.x, q[1] + f.y]) })); }

  setup() {
    const B = this.B, R = this.R; let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
    for (const e of B.edges) for (const q of e) { a = Math.min(a, q[0]); b = Math.min(b, q[1]); c = Math.max(c, q[0]); d = Math.max(d, q[1]); }
    if (!R.step) { // the grid must reach every fine-pitch pad
      let gap = 9; for (const p of B.parts) { const q = p.pads.map(i => B.pads[i]); for (let i = 0; i < q.length; i++) for (let j = i + 1; j < q.length && j < i + 3; j++) { const v = Math.hypot(q[i].dx - q[j].dx, q[i].dy - q[j].dy); if (v > 0.1 && q[i].mask & q[j].mask) gap = Math.min(gap, v); } }
      this.S = gap < 0.62 ? 0.05 : 0.1; if ((c - a) * (d - b) / this.S ** 2 > 4e6) this.S = 0.1;
    } else this.S = R.step;
    const S = this.S; this.X0 = Math.floor(a / S) * S; this.Y0 = Math.floor(b / S) * S; this.W = Math.ceil((c - this.X0) / S) + 1; this.H = Math.ceil((d - this.Y0) / S) + 1; this.N = this.W * this.H;
    this.box = [a, b, c, d]; const N = this.N, M = N * this.L;
    this.hv = [0, 1, 2, 3].map(() => new Int32Array(N)); this.ov = [0, 1, 2, 3].map(() => new Int16Array(N)); this.histV = new Float32Array(N);
    this.hist = new Float32Array(M); this.fPow = new Float32Array(M); this.fSens = new Float32Array(M); this.fAggr = new Float32Array(M); this.fVict = new Float32Array(M); this.fHeat = new Float32Array(N); this.lay = new Float32Array(M).fill(1);
    this.g = new Float32Array(M); this.gs = new Int32Array(M); this.pr = new Int32Array(M); this.pc = new Uint8Array(M); this.goal = new Int32Array(M); this.gen = 0; this.mark = new Int32Array(N); this.mk = 0; this.disks = new Map();
    this.classes = []; this.hard = []; this.occ = []; this.heap = new Heap();
    this.obst(); this.setWidths();
  }
  cx(i) { return this.X0 + (i % this.W) * this.S; } cy(i) { return this.Y0 + Math.floor((i % this.N) / this.W) * this.S; }
  cell(x, y) { const i = Math.round((x - this.X0) / this.S), j = Math.round((y - this.Y0) / this.S); return Math.max(0, Math.min(this.H - 1, j)) * this.W + Math.max(0, Math.min(this.W - 1, i)); }

  scan(p, r, f, round) { // every cell within r of the shape p
    let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const q of p) { a = Math.min(a, q[0]); b = Math.min(b, q[1]); c = Math.max(c, q[0]); d = Math.max(d, q[1]); }
    const S = this.S, i0 = Math.max(0, Math.floor((a - r - this.X0) / S)), i1 = Math.min(this.W - 1, Math.ceil((c + r - this.X0) / S)), j0 = Math.max(0, Math.floor((b - r - this.Y0) / S)), j1 = Math.min(this.H - 1, Math.ceil((d + r - this.Y0) / S));
    if (!round) { for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) if (polyDist(this.X0 + i * S, this.Y0 + j * S, p) < r - 1e-6) f(j * this.W + i); return; }
    const far = Math.sqrt(r * r + S * S / 2) - 1e-6; // a diagonal step between two cells cuts the round part around a corner, so cells next to a corner are marked (1e6 + net): no diagonal step from one to another
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = this.X0 + i * S, y = this.Y0 + j * S, d = polyDist(x, y, p); if (d < r - 1e-6) f(j * this.W + i, false); else if (d < far && p.some(q => Math.hypot(x - q[0], y - q[1]) < far)) f(j * this.W + i, true); }
  }
  own(h, i, n, ring) { if (ring) { if (h[i] === 0) h[i] = 1e6 + Math.max(0, n); return; } if (h[i] === 0 || h[i] >= 1e6) h[i] = n; else if (h[i] !== n) h[i] = -1; }

  obst() { // obstacles that do not move: pads, holes, board edge and keepouts
    this.zc = this.wide = null; this.zonesDirty = true;
    this.shapes = []; for (const p of this.B.pads) { p.cells = null; for (const s of this.padShapes(p)) this.shapes.push({ pad: p, net: p.net || -1 - p.i, mask: p.mask, r: s.r, p: s.p, x: Math.max(p.net ? this.net(p.net).clr : 0, (p.clr || 0) - this.R.clearance, 0), g: Math.max(this.R.holeGap, p.clr || 0) }); }
    (this.B.art || []).forEach((a, k) => { const f = a.part >= 0 ? this.B.parts[a.part] : null, p = f ? a.p.map(q => [q[0] + f.x, q[1] + f.y]) : a.p; let net = a.net || 0; if (!net) for (const s of this.shapes) if (s.net > 0 && s.mask & a.mask && p.concat([[(p[0][0] + p[p.length - 1][0]) / 2, (p[0][1] + p[p.length - 1][1]) / 2]]).some(q => polyDist(q[0], q[1], s.p) <= s.r + a.r)) { net = s.net; break; } this.shapes.push({ pad: { w: 99, h: 99, hole: 0, art: true }, net: net || -1 - this.B.pads.length - k, mask: a.mask, r: a.r, p, x: 0, g: this.R.holeGap }); });
    const N = this.N, inn = this.inside = new Uint8Array(N), ed = this.B.edges, S = this.S; // even-odd scan along each row
    for (let j = 0; j < this.H; j++) { const y = this.Y0 + j * S + 1e-5, xs = []; for (const [p, q] of ed) if ((p[1] > y) !== (q[1] > y)) xs.push(p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1])); xs.sort((u, v) => u - v); for (let k = 0; k + 1 < xs.length; k += 2) for (let i = Math.max(0, Math.ceil((xs[k] - this.X0) / S)); i <= Math.min(this.W - 1, Math.floor((xs[k + 1] - this.X0) / S)); i++) inn[j * this.W + i] = 1; }
    const R = this.R; const gap = Math.max(R.via + 0.05, R.drill + R.holeGap + 0.005); this.viaGap = gap; this.pairPitch = Math.max(R.via + R.clearance + Math.max(0, ...this.nets.map(n => n.pair && n.clr || 0)), R.drill + R.holeGap) + 0.05; this.vr = [R.via / 2, (gap + R.via) / 2, gap * Math.SQRT1_2 + R.via / 2, this.pairPitch / 2 + R.via / 2]; // one via, two, four in a square, and the two vias of a differential pair
    for (let k = 0; k < 4; k++) { const h = this.hv[k].fill(0), vr = this.vr[k], al = k === 3 ? this.alias.bind(this) : v => v; for (let i = 0; i < N; i++) if (!inn[i]) h[i] = -1;
      for (const s of this.shapes) { const pad = s.pad, near = s.r + R.clearance + s.x + vr, id = al(s.net); this.scan(s.p, near, i => this.own(h, i, id));
        if (pad.np && pad.hole) this.scan(s.p, s.g + pad.hole / 2 + vr, i => { h[i] = -1; }); const m = Math.min(pad.w, pad.h); if (pad.hole) this.scan(s.p, Math.max(near, R.holeGap + pad.hole / 2 + vr - R.via / 2 + R.drill / 2), i => { h[i] = -1; }); else if (m < 1.6 || pad.np) this.scan(s.p, s.r + vr + 0.02, i => { h[i] = -1; }); }
      for (const e of ed) this.scan(e, R.edge + vr, i => { h[i] = -1; }); for (const z of this.B.keepouts) if (z.vias) this.scan(z.p, vr, i => { h[i] = -1; }); }
  }
  wider(k, x) { // blocked cells for a net whose class asks for x mm more clearance than the board rule
    const key = k + ':' + x, X = this.wide || (this.wide = new Map()); if (X.has(key)) return X.get(key); const R = this.R, N = this.N, via = typeof k === 'string', v = via ? +k[1] : 0, base = via ? this.hv[v] : this.hard[this.classes.indexOf(k)], h = base.slice(), al = via ? v === 3 : k < 0, half = via ? this.vr[v] : Math.abs(k) / 2;
    for (const s of this.shapes) { if (s.x >= x || s.pad.np) continue; const id = al ? this.alias(s.net) : s.net; this.scan(s.p, s.r + R.clearance + x + half, (i, ring) => { if (via) { if (!ring) this.own(h, i, id); } else for (let l = 0; l < this.L; l++) if (s.mask >> l & 1) this.own(h, l * N + i, id, ring); }, true); }
    X.set(key, h); return h; }
  setWidths() { // track width classes in use, wide to narrow, and the blocked cells of each
    const R = this.R, want = new Set([R.track, R.neck]), pairs = new Set(this.pairWidths || []); for (const n of this.nets) for (let w = n.w; w > R.track * 1.3; w /= 1.6) want.add(+Math.max(w, R.track).toFixed(2));
    for (const n of this.nets) for (const p of n.paths.concat(n.locked)) if (p.w) for (const w of new Set(p.w)) want.add(w);
    const list = [...want].sort((a, b) => b - a).concat([...pairs].map(w => -w)), old = new Map(this.classes.map((w, i) => [w, i])), H = [], O = [], M = this.N * this.L, ed = this.B.edges;
    for (const wk of list) { const w = Math.abs(wk), al = wk < 0 ? this.alias.bind(this) : v => v; if (old.has(wk)) { H.push(this.hard[old.get(wk)]); O.push(new Int16Array(M)); continue; }
      const h = new Int32Array(M); for (let l = 0; l < this.L; l++) { for (let i = 0; i < this.N; i++) if (!this.inside[i]) h[l * this.N + i] = -1; for (const e of ed) this.scan(e, R.edge + w / 2, i => { h[l * this.N + i] = -1; }); }
      for (const s of this.shapes) { const r = s.pad.np ? s.r + s.g + w / 2 : s.r + R.clearance + s.x + w / 2, id = al(s.net); this.scan(s.p, r, (i, ring) => { for (let l = 0; l < this.L; l++) if (s.mask >> l & 1) this.own(h, l * this.N + i, id, ring); }, true); }
      for (const z of this.B.keepouts) if (z.tracks) this.scan(z.p, w / 2, (i, ring) => { for (let l = 0; l < this.L; l++) if (z.mask >> l & 1) this.own(h, l * this.N + i, -1, ring); }, true);
      H.push(h); O.push(new Int16Array(M)); }
    this.cv = (this.cv || 0) + 1; this.classes = list; this.nw = want.size; this.hard = H; this.occ = O; for (const o of this.ov) o.fill(0); for (const f of [this.fSens, this.fAggr, this.fVict]) f.fill(0);
    for (const n of this.nets) { n.st = n.sl = null; n.on = false; this.addNet(n); }
  }
  alias(id) { const n = id > 0 && this.net(id); return n && n.pair ? Math.min(id, n.pair) : id; }
  reset(keepLocked = true) { for (const n of this.nets) { this.remove(n); n.paths = []; if (!keepLocked) n.locked = []; this.addNet(n); n.fail = false; } this.hist.fill(0); this.histV.fill(0); this.pres = 1; }
  moved() { const keep = this.nets.map(n => [n.paths, n.locked]); this.classes = []; this.obst(); this.hist.fill(0); this.histV.fill(0); this.nets.forEach((n, i) => { [n.paths, n.locked] = keep[i]; }); this.setWidths(); this.zonesDirty = true; }

  disk(r) { const k = Math.round(r * 1000); let d = this.disks.get(k); if (!d) { d = []; const q = Math.ceil(r / this.S); for (let j = -q; j <= q; j++) for (let i = -q; i <= q; i++) if (Math.hypot(i, j) * this.S < r - 1e-6) d.push(i, j); this.disks.set(k, d); } return d; }
  // the part of a disk that is new after a step in direction e: enough to extend a line of disks by one cell
  edge(r, e) { const k = Math.round(r * 1000) * 16 + 1 + e; let d = this.disks.get(-k); if (!d) { d = []; const a = this.disk(r), S = this.S; for (let q = 0; q < a.length; q += 2) if (Math.hypot(a[q] + DX[e], a[q + 1] + DY[e]) * S >= r - 1e-6) d.push(a[q], a[q + 1]); if (e & 1) { const n = Math.ceil(r / S) + 1; for (let j = -n; j <= n; j++) for (let i = -n; i <= n; i++) if (Math.hypot(i + DX[e] / 2, j + DY[e] / 2) * S < r - 1e-6 && Math.hypot(i, j) * S >= r - 1e-6 && Math.hypot(i + DX[e], j + DY[e]) * S >= r - 1e-6) d.push(i, j); } this.disks.set(-k, d); } return d; } // a diagonal step also covers what its middle comes close to
  stampRun(c, i, r, out, off, w) { // node i of path c; w = widths when they matter
    if (i > 0) { const s = c[i] - c[i - 1], W = this.W; let e = -1; if (w && w[i] !== w[i - 1]) e = -1; else if (s === 1) e = 0; else if (s === W + 1) e = 1; else if (s === W) e = 2; else if (s === W - 1) e = 3; else if (s === -1) e = 4; else if (s === -W - 1) e = 5; else if (s === -W) e = 6; else if (s === 1 - W) e = 7; if (e >= 0) return this.stamp(c[i] % this.N, r, out, off, this.edge(r, e)); }
    this.stamp(c[i] % this.N, r, out, off); }
  stamp(c, r, out, off, list) { const d = list || this.disk(r), x = c % this.W, y = (c / this.W) | 0, W = this.W, H = this.H, m = this.mark, k = this.mk; for (let q = 0; q < d.length; q += 2) { const i = x + d[q], j = y + d[q + 1]; if (i < 0 || j < 0 || i >= W || j >= H) continue; const e = j * W + i; if (m[e] !== k) { m[e] = k; out.push(off + e); } } }

  // A path is {c: [nodes], w: [track width at each node], v: via kind}. A via is where the layer changes.
  stamps(n, paths) { const R = this.R, N = this.N, C = this.classes, st = { o: C.map(() => []), v: [[], [], [], []] }, X = n.clr; if (!paths.length) return st;
    for (let k = 0; k < C.length; k++) for (let l = 0; l < this.L; l++) { this.mk++; for (const p of paths) for (let i = 0; i < p.c.length; i++) { const a = p.c[i]; if (this.isVia(p, i)) this.stamp(a % N, this.vr[p.v || 0] + (p.m || 0) + X + R.clearance + Math.abs(C[k]) / 2, st.o[k], l * N); if (((a / N) | 0) === l) this.stampRun(p.c, i, p.w[i] / 2 + (p.m || 0) + X + R.clearance + Math.abs(C[k]) / 2, st.o[k], l * N, p.w); } }
    for (let k = 0; k < 4; k++) { this.mk++; for (const p of paths) for (let i = 0; i < p.c.length; i++) { this.stampRun(p.c, i, p.w[i] / 2 + (p.m || 0) + X + R.clearance + this.vr[k], st.v[k], 0, p.w); if (this.isVia(p, i)) this.stamp(p.c[i] % N, this.vr[p.v || 0] + (p.m || 0) + X + this.vr[k] + Math.max(R.clearance, R.holeGap - R.via + R.drill), st.v[k], 0); } } return st; }
  apply(st, z) { for (let k = 0; k < st.o.length; k++) { const o = this.occ[k], L = st.o[k]; for (let i = 0; i < L.length; i++) o[L[i]] += z; } for (let k = 0; k < 4; k++) { const o = this.ov[k], L = st.v[k]; for (let i = 0; i < L.length; i++) o[L[i]] += z; } }
  lift(n) { if (n.st) for (const t of n.st) this.apply(t, -n.z); if (n.sl) for (const t of n.sl) this.apply(t, -FIX); } // takes the copper of a net out of the map for a moment
  drop(n) { if (n.st) for (const t of n.st) this.apply(t, n.z); if (n.sl) for (const t of n.sl) this.apply(t, FIX); }
  stampOf(n, p) { if (p.st && p.sk === this.cv && p.sx === n.clr && p.sc === p.c && p.sn === p.c.length && p.sw === p.w) return p.st; p.sk = this.cv; p.sx = n.clr; p.sc = p.c; p.sn = p.c.length; p.sw = p.w; return p.st = this.stamps(n, [p]); }
  addNet(n) { // hand-made and finished copper weighs FIX: no other net may cross it
    n.sl = n.locked.map(p => this.stampOf(n, p)); n.st = n.paths.map(p => this.stampOf(n, p)); n.z = n.frozen ? FIX : 1; this.drop(n); n.on = true; this.couple(n, 1); this.touch(n, n.paths); }
  remove(n) { if (!n.on) return; this.lift(n); n.on = false; this.couple(n, -1); n.st = null; this.touch(n, n.paths); }
  addPath(n, p) { // the same as remove, push, addNet, without doing the rest of the net again
    if (!n.on) { n.paths.push(p); return; } n.paths.push(p); const t = this.stampOf(n, p); n.st.push(t); this.apply(t, n.z); this.couple(n, 1, [p]); this.touch(n, [p]); }
  touch(n, paths) { // pours have to be filled again only when copper of another net comes or goes
    if (this.zonesDirty || !this.B.zones.length) return; if (!this.zc) { this.zonesDirty = true; return; } const m = this.zc.mem; for (const p of paths) { const z = this.zst(p); for (let i = 0; i < z.length; i++) if (m[z[i]] !== 0 && m[z[i]] !== n.id) { this.zonesDirty = true; this.stale++; return; } } }
  zst(p) { let z = p.z; if (z && p.zn === p.c.length && p.zc === p.c) return z; const out = [], N = this.N, g = this.gapR; for (let l = 0; l < this.L; l++) { this.mk++; for (let i = 0; i < p.c.length; i++) { if (((p.c[i] / N) | 0) === l) this.stampRun(p.c, i, p.w[i] / 2 + g, out, l * N, p.w); if (this.isVia(p, i)) this.stamp(p.c[i] % N, this.vr[p.v || 0] + g, out, l * N); } } p.zn = p.c.length; p.zc = p.c; return p.z = Int32Array.from(out); }
  couple(n, s, list) { // noisy nets raise the cost for quiet nets nearby, and the other way round
    if (!n.sens && !n.aggr || !this.coupling) return; const N = this.N, fl = n.aggr ? this.fAggr : this.fVict, amt = (n.aggr || n.sens) * s, K = this.kernel();
    for (const p of list || n.paths.concat(n.locked)) for (let i = 0; i < p.c.length; i += 2) { const a = p.c[i], l = (a / N) | 0, c = a % N, x = c % this.W, y = (c / this.W) | 0; for (let q = 0; q < K.length; q += 3) { const u = x + K[q], v = y + K[q + 1]; if (u < 0 || v < 0 || u >= this.W || v >= this.H) continue; fl[l * N + v * this.W + u] += amt * K[q + 2]; } }
  }
  kernel() { if (this.kern) return this.kern; const R = this.R, h = this.B.L > 2 ? 0.2 : this.B.thickness, k0 = mutualC(0.35, h, R.track, R.er), o = [], q = Math.round(2 / this.S), st = Math.max(1, Math.round(0.1 / this.S)); for (let j = -q; j <= q; j++) for (let i = -q; i <= q; i++) { const d = Math.hypot(i, j) * this.S; if (d < 2 && (i % st || j % st) === 0) o.push(i, j, mutualC(Math.max(d, 0.35), h, R.track, R.er) / k0); } return this.kern = o; }
  isVia(p, i) { const N = this.N, a = p.c[i]; return i > 0 && p.c[i - 1] !== a && p.c[i - 1] % N === a % N || i + 1 < p.c.length && p.c[i + 1] !== a && p.c[i + 1] % N === a % N; }

  padCells(p) { // nodes where a track that ends there touches the pad
    if (p.cells) return p.cells; const o = [], seen = new Set(), m = Math.min(p.w, p.h);
    for (const inset of [Math.min(this.R.neck / 2, m * 0.3), 0.01, -this.S * 0.72]) { for (const s of this.padShapes(p)) { const f = i => { if (!seen.has(i)) { seen.add(i); for (let l = 0; l < this.L; l++) if (p.mask >> l & 1) o.push(l * this.N + i); } }; if (s.p.length > 2) this.scan(s.p, 1e-5, i => { if (s.r > inset || edgeDist(this.cx(i), this.cy(i), s.p) >= inset - s.r) f(i); }); else if (s.r > inset) this.scan(s.p, s.r - inset, f); if (s.p.length > 2 && s.r > inset) this.scan(s.p, s.r - inset, f); } if (o.length) break; }
    return p.cells = o;
  }

  // ---- pours ----
  fillZones() { // which cells each pour covers, in order of priority. fill[node] = zone number + 1
    if (this.fill && (!this.zonesDirty || this.lazy && this.zc && this.stale < this.lazy)) return this.fill; this.stale = 0; const N = this.N, M = N * this.L, Z = this.B.zones, F = this.fill || (this.fill = new Int16Array(M)), S = this.S; this.zonesDirty = false; this.lab = null; F.fill(0); if (!Z.length) return F; const gapR = this.gapR = this.B.zones.reduce((m, z) => Math.max(m, Math.max(z.clr, this.R.clearance) + Math.min(z.min, 0.5) / 2), 0.2);
    if (!this.zc) { // parts that do not change while routing: pads, and the cells inside each outline
      const base = new Int32Array(M); for (const s of this.shapes) this.scan(s.p, s.r + gapR, i => { for (let l = 0; l < this.L; l++) if (s.mask >> l & 1 || s.pad.hole) this.own(base, l * N + i, s.net); }); const ko = new Uint8Array(M); for (const z of this.B.keepouts) if (z.pour) this.scan(z.p, 0.1, i => { for (let l = 0; l < this.L; l++) if (z.mask >> l & 1) ko[l * N + i] = 1; });
      const cells = Z.map(z => { const o = []; if (z.net) this.inPoly(z.p, i => { if (this.inside[i]) for (let l = 0; l < this.L; l++) if (z.mask >> l & 1 && !ko[l * N + i]) o.push(l * N + i); }); return Int32Array.from(o); }); const rings = []; this.spokes = new Map(); for (const z of Z) if (z.net) for (const i of this.net(z.net).pads) { const p = this.B.pads[i], m = p.mask & z.mask, j = p.join >= 0 ? p.join : z.join; if (!m || j === 2 || j === 3 && !p.th) continue; const f = this.B.parts[p.part], g = p.tgap || z.gap, sh = this.padShapes(p); if (!this.shapes.length || !sh.length) continue; const cx = f.x + p.dx, cy = f.y + p.dy; for (const s of sh) this.scan(s.p, s.r + g, i => { for (let l = 0; l < this.L; l++) if (m >> l & 1) rings.push(l * N + i, z.net); }); if (!this.inZone(cx, cy, z.p)) continue; const k = [], c = Math.cos(p.a * Math.PI / 180), n = -Math.sin(p.a * Math.PI / 180), e = g + Math.min(z.min, 0.3) / 2 + S; for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = u * (p.w / 2 + e), y = v * (p.h / 2 + e); k.push(this.cell(cx + x * c - y * n, cy + x * n + y * c)); } this.spokes.set(i, { m, k: j ? k : [], n: j }); }
      const mem = new Int32Array(M); cells.forEach((C, k) => { for (let i = 0; i < C.length; i++) { const q = C[i]; mem[q] = mem[q] === 0 || mem[q] === Z[k].net ? Z[k].net : -1; } });
      this.zc = { mem, rings, base, cells, ord: Z.map((z, i) => i).sort((a, b) => Z[b].pri - Z[a].pri) }; }
    const block = this.zblock || (this.zblock = new Int32Array(M)); block.set(this.zc.base);
    for (const n of this.nets) for (const list of [n.paths, n.locked]) for (const p of list) { const z = this.zst(p), id = n.id; for (let i = 0; i < z.length; i++) { const c = z[i], h = block[c]; if (h === 0) block[c] = id; else if (h !== id) block[c] = -1; } }
    const W = this.W, H = this.H, many = Z.some(z => z.net !== Z[0].net); for (const k of this.zc.ord) { const z = Z[k], net = z.net, C = this.zc.cells[k]; if (!C.length) continue; const gap = Math.ceil((z.clr + 0.1) / S);
      if (!many) { for (let i = 0; i < C.length; i++) { const q = C[i], b = block[q]; if (!F[q] && (b === 0 || b === net)) F[q] = k + 1; } continue; }
      const got = []; for (let i = 0; i < C.length; i++) { const q = C[i], b = block[q]; if (F[q] || b !== 0 && b !== net) continue; const l = (q / N) | 0, c = q - l * N, x = c % W, y = (c / W) | 0; let e; if (x + gap < W && (e = F[q + gap]) && Z[e - 1].net !== net || x >= gap && (e = F[q - gap]) && Z[e - 1].net !== net || y + gap < H && (e = F[q + gap * W]) && Z[e - 1].net !== net || y >= gap && (e = F[q - gap * W]) && Z[e - 1].net !== net) continue; got.push(q); } for (let i = 0; i < got.length; i++) F[got[i]] = k + 1; }
    const R0 = this.zc.rings; for (let i = 0; i < R0.length; i += 2) { const c = R0[i]; if (F[c] && Z[F[c] - 1].net === R0[i + 1]) F[c] = 0; }
    return F;
  }
  labels() { // islands of the pours: lab[node] = island number, isl[number] = {net, cells, box}
    const F = this.fillZones(); if (this.lab) return this.lab; const M = F.length, N = this.N, W = this.W, H = this.H, Z = this.B.zones, lab = this.labBuf || (this.labBuf = new Int32Array(M)), st = this.labSt || (this.labSt = new Int32Array(M)); lab.fill(0); this.isl = [null]; const net = new Int32Array(Z.length + 1); Z.forEach((z, i) => { net[i + 1] = z.net; });
    for (let s = 0; s < M; s++) if (F[s] && !lab[s]) { const k = this.isl.length, id = net[F[s]], off = ((s / N) | 0) * N; let h = 0, t = 0; st[t++] = s; lab[s] = k; let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1; while (h < t) { const q = st[h++], c = q - off, x = c % W, y = (c / W) | 0; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; let b; if (x + 1 < W && !lab[b = q + 1] && F[b] && net[F[b]] === id) { lab[b] = k; st[t++] = b; } if (x > 0 && !lab[b = q - 1] && F[b] && net[F[b]] === id) { lab[b] = k; st[t++] = b; } if (y + 1 < H && !lab[b = q + W] && F[b] && net[F[b]] === id) { lab[b] = k; st[t++] = b; } if (y > 0 && !lab[b = q - W] && F[b] && net[F[b]] === id) { lab[b] = k; st[t++] = b; } } this.isl.push({ net: id, cells: st.slice(0, t), box: [x0, y0, x1, y1] }); }
    return this.lab = lab; }
  inZone(x, y, p) { let o = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) o = !o; return o; }
  thermal(i, isN, lab) { // pour cells that the thermal spokes of a pad reach, when at least two spokes on a layer are free (or all copper is solid)
    const s = this.spokes && this.spokes.get(i); if (!s) return []; const o = [], least = 1.5 / this.S ** 2; for (let l = 0; l < this.L; l++) if (s.m >> l & 1) { const g = s.k.map(c => l * this.N + c).filter(c => isN(c) && (!lab || this.isl[lab[c]].cells.length > least)); if (g.length > 1) o.push(...g); } return o; }
  inPoly(p, f) { let b = 1e9, d = -1e9; for (const q of p) { b = Math.min(b, q[1]); d = Math.max(d, q[1]); } const S = this.S; for (let j = Math.max(0, Math.ceil((b - this.Y0) / S)); j <= Math.min(this.H - 1, Math.floor((d - this.Y0) / S)); j++) { const y = this.Y0 + j * S + 1e-6, xs = []; for (let i = 0, k = p.length - 1; i < p.length; k = i++) { const A = p[k], B = p[i]; if ((A[1] > y) !== (B[1] > y)) xs.push(A[0] + (y - A[1]) * (B[0] - A[0]) / (B[1] - A[1])); } xs.sort((u, v) => u - v); for (let k = 0; k + 1 < xs.length; k += 2) for (let i = Math.max(0, Math.ceil((xs[k] - this.X0) / S - 1e-6)); i <= Math.min(this.W - 1, Math.floor((xs[k + 1] - this.X0) / S + 1e-6)); i++) f(j * this.W + i); } }
  // Groups of connected copper of a net. Each group: {pads, nodes, zone: [cells of pours]}
  groups(n, withZones = true) {
    const N = this.N, par = new Map(), find = a => { let r = a; while (par.get(r) !== r) r = par.get(r); while (par.get(a) !== r) { const t = par.get(a); par.set(a, r); a = t; } return r; }, add = a => { if (!par.has(a)) par.set(a, a); }, join = (a, b) => { add(a); add(b); a = find(a); b = find(b); if (a !== b) par.set(a, b); };
    const node = new Map(); // node -> key
    const put = (c, k) => { add(k); const o = node.get(c); if (o === undefined) node.set(c, k); else join(o, k); };
    for (const i of n.pads) { const k = 'p' + i; add(k); for (const c of this.padCells(this.B.pads[i])) put(c, k); }
    n.paths.concat(n.locked).forEach((p, i) => { const k = 't' + i; for (const c of p.c) put(c, k); for (let j = 0; j < p.c.length; j++) if (this.isVia(p, j)) for (let l = 0; l < this.L; l++) put(l * N + p.c[j] % N, k); });
    let fc = null; if (withZones && this.B.zones.some(z => z.net === n.id)) { const F = this.fillZones(), Z = this.B.zones, lab = this.labels(); fc = new Map(); const comp = new Map(), isN = q => F[q] && Z[F[q] - 1].net === n.id;
      const spk = n.pads.map(i => [i, this.thermal(i, isN, lab)]), seeds = [...node.keys()].filter(isN); for (const e of spk) for (const c of e[1]) seeds.push(c); for (const s of seeds) { const key = 'z' + lab[s]; comp.set(s, key); if (!fc.has(key)) { add(key); fc.set(key, lab[s]); } }
      for (const s of seeds) if (node.has(s)) join(node.get(s), comp.get(s)); for (const [i, g] of spk) for (const c of g) join('p' + i, comp.get(c)); }
    const G = new Map(), of = k => { const r = find(k); if (!G.has(r)) G.set(r, { pads: [], nodes: [], zone: [] }); return G.get(r); };
    for (const i of n.pads) of('p' + i).pads.push(i); for (const [c, k] of node) of(k).nodes.push(c); if (fc) for (const [k, cells] of fc) of(k).zone.push(cells);
    n.paths.concat(n.locked).forEach((p, i) => { const g = of('t' + i); if (p.pairOf) g.cpl = true; (g.paths ||= []).push(p); });
    const all = [...G.values()]; n.loose = all.filter(g => !g.pads.length && !g.zone.length).flatMap(g => g.paths || []); return all.filter(g => g.pads.length || g.cpl && !g.zone.length);
  }

  // ---- search ----
  // Finds the cheapest path from the nodes `from` to any node marked in this.goal with the current this.gen.
  holes(n) { // no second hole close to a hole of the same net
    const b = this.ban || (this.ban = new Int32Array(this.N)); if (b.length !== this.N) this.ban = new Int32Array(this.N); for (const c of this.banned || []) this.ban[c] = 0; const o = this.banned = [], r0 = this.R.drill + this.R.holeGap, far = v => v === 1 ? this.viaGap / 2 : v === 2 ? this.viaGap * Math.SQRT1_2 : 0, mine = far(Math.min(2, n.vn > 2 ? 2 : n.vn - 1)), W = this.W; for (const p of n.paths.concat(n.locked)) for (let i = 1; i < p.c.length; i++) if (p.c[i] !== p.c[i - 1] && p.c[i] % this.N === p.c[i - 1] % this.N) { const q = p.c[i] % this.N; this.mk++; const t = o.length; this.stamp(q, r0 + mine + far(p.v), o, 0); for (let k = t; k < o.length; k++) if (o[k] !== q) this.ban[o[k]] = n.id; } }
  search(n, from, opt = {}) { this.holes(n); // first near the shortest way, then on the whole board
    if (opt.full || this.W * this.H < 2e5) return this.find(n, from, opt); let [a, b, c, d] = opt.box; const N = this.N, W = this.W; for (const q of from) { const i = q % N, x = i % W, y = (i / W) | 0; if (x < a) a = x; if (x > c) c = x; if (y < b) b = y; if (y > d) d = y; } const m = Math.round(3 / this.S + 0.2 * Math.max(c - a, d - b)), win = [Math.max(0, a - m), Math.max(0, b - m), Math.min(W - 1, c + m), Math.min(this.H - 1, d + m)], p = this.find(n, from, { ...opt, win }); if (p && p.cost < 1e4 * 40) return p; if (win[0] === 0 && win[1] === 0 && win[2] === W - 1 && win[3] === this.H - 1) return p; if (!p || this.pres > 20) { const gg = this.gen++; const g = this.find(n, from, { ...opt, goalGen: gg }); return g || p; } return p; }
  find(n, from, opt = {}) { // a short search first. When that is not enough, the search with the cost to go
    if (this.N * this.L < 2e5 || opt.noFuture) return this.find1(n, from, opt); const gg = opt.goalGen ?? this.gen; const p = this.find1(n, from, { ...opt, noFuture: true, max: 15000 }); if (p || this.seen <= 15000) return p; this.gen++; const q = this.find1(n, from, { ...opt, goalGen: gg }); return q; }
  find1(n, from, opt = {}) {
    const N = this.N, W = this.W, H = this.H, L = this.L, C = this.classes, g = this.g, gs = this.gs, pr = this.pr, pc = this.pc, goal = this.goal, gen = this.gen, gg = opt.goalGen ?? gen, hp = this.heap, key = this.key?.length === N * L ? this.key : this.key = new Float32Array(N * L), [wx0, wy0, wx1, wy1] = opt.win || [0, 0, W - 1, H - 1], vk = opt.pairW ? 3 : Math.min(2, n.vn > 2 ? 2 : n.vn - 1), S = this.S;
    let k0, k1; if (opt.pairW) k0 = k1 = C.indexOf(-opt.pairW); else { k0 = C.findIndex(w => w > 0 && w <= n.w + 1e-6); k1 = this.nw - 1; if (k0 < 0) k0 = k1; } const wide = Math.abs(C[k0]), ice = opt.rework ? 1e9 : FIX, pres = opt.strict ? 1e5 : this.pres * 10, phys = !!this.physics, kS = phys ? n.sens * 14 : 0, kA = phys ? n.aggr * 14 : 0, kH = phys ? n.heat * 6 : 0, viaC = (opt.viaCost ?? 40) / 10 / S * 1, vc = 10 * viaC / Math.sqrt(n.vn);
    const HK = this.hard.slice(); if (n.clr) for (let k = k0; k <= k1; k++) HK[k] = this.wider(C[k], n.clr);
    const b = opt.box, tx0 = b[0], ty0 = b[1], tx1 = b[2], ty1 = b[3]; const hw = N * L > 6e5 ? 1.3 : 1.15; const heur0 = c => { const q = c % N, x = q % W, y = (q / W) | 0, a = x < tx0 ? tx0 - x : x > tx1 ? x - tx1 : 0, d = y < ty0 ? ty0 - y : y > ty1 ? y - ty1 : 0; return hw * (a > d ? 10 * a + 4 * d : 10 * d + 4 * a); };
    const b1 = !opt.noFuture && L * N > 2e5 ? this.future(from, { hard: HK[k1], hv: n.clr ? this.wider('v' + vk, n.clr) : this.hv[vk], id: opt.pairW ? this.alias(n.id) : n.id, ov: this.ov[vk], occ: this.occ[k1], ice, pres, vc, hw: 1.05, gg, win: [wx0, wy0, wx1, wy1], layerCost: opt.layerCost, plane: n.plane, oneLayer: opt.oneLayer, cells: this.aimed, zl: opt.zl }) : 0; if (b1 === null) { this.seen = 0; return null; } const far = heur0, heur = b1 ? c => { const u = far(c), v = b1(c); return u > v ? u : v; } : far;
    hp.clear(); for (const c of from) { const s0 = opt.start ? opt.start(c) : 0; if (gs[c] === gen && g[c] <= s0) continue; g[c] = s0; gs[c] = gen; pr[c] = -1; pc[c] = k0; hp.push(key[c] = s0 + heur(c), c); }
    const ban = this.ban, bg = n.id;
    const zl = opt.zl, zlab = opt.lab, hv = (n.clr ? this.wider('v' + vk, n.clr) : this.hv[vk]), ov = this.ov[vk], id = opt.pairW ? this.alias(n.id) : n.id, lay = this.lay, plane = n.plane; let end = -1, seen = 0; const lim = opt.max || 6e6;
    while (hp.n) {
      const f = hp.k[0], c = hp.pop(); if (f > key[c]) continue; if ((goal[c] === gg || zl && zl[zlab[c]] === 1) && !(opt.pairW && pr[c] >= 0 && ((pr[c] / N) | 0) !== ((c / N) | 0))) { end = c; break; } if (++seen > lim) break;
      const l = (c / N) | 0, q = c - l * N, x = q % W, y = (q / W) | 0, gc = g[c]; let p = pr[c], dir = -1, sq = q; if (opt.pairW && p >= 0 && ((p / N) | 0) !== l) { sq = p % N; p = pr[p]; if (p >= 0) p = l * N + p % N; } if (p >= 0 && ((p / N) | 0) === l) { const dx = q % W - (p % N) % W, dy = y - (((p % N) / W) | 0); for (let e = 0; e < 8; e++) if (DX[e] === dx && DY[e] === dy) { dir = e; break; } }
      for (let e = 0; e < 8; e++) {
        let t = 0; if (dir >= 0) { t = Math.abs(e - dir); if (t > 4) t = 8 - t; if (t > 2) continue; } const u = x + DX[e], v = y + DY[e]; if (u < wx0 || v < wy0 || u > wx1 || v > wy1) continue; const a = l * N + v * W + u, len = e & 1 ? 14 : 10;
        let best = 1e30, bk = -1; for (let k = k0; k <= k1; k++) { const h = HK[k][a]; if (h !== 0 && h !== id) { if (h < 1e6) continue; if (opt.pairW && e & 1 && h !== 1e6 + id && HK[k][c] >= 1e6) continue; } if (e & 1 && !opt.pairW && (h || HK[k][c] >= 1e6) && !this.clearPads({ l, w: C[k], a: [this.X0 + x * S, this.Y0 + y * S], b: [this.X0 + u * S, this.Y0 + v * S] }, n, 1e-6)) continue; const w = Math.abs(C[k]), o = this.occ[k][a]; if (o >= ice) continue; const s = len * (1 + 0.6 * (wide / w - 1)) + (o ? pres * o : 0); if (s < best) { best = s; bk = k; } if (!o) break; }
        if (bk < 0) continue; const s = gc + best * 1 + len * (lay[a] - 1) * (plane ? 0.3 : 1) + (opt.layerCost ? len * opt.layerCost[l] : 0) + (t === 1 ? 4 : t === 2 ? 14 : 0) + this.hist[a] + (kS ? kS * this.fAggr[a] : 0) + (kA ? kA * this.fVict[a] : 0) + (kH ? kH * this.fHeat[a % N] : 0);
        if (gs[a] !== gen || s < g[a] - 1e-3) { gs[a] = gen; g[a] = s; pr[a] = c; pc[a] = bk; hp.push(key[a] = s + heur(a), a); }
      }
      if (L > 1 && !opt.oneLayer && !(opt.pairW && (gc < 60 || goal[c] === gg)) && !(pr[c] >= 0 && ((pr[c] / N) | 0) !== l) && (hv[q] === 0 || hv[q] === id) && ov[q] < ice && ban[q] !== bg) { const s0 = gc + vc + (ov[q] ? 2 * pres * ov[q] : 0) + this.histV[q]; for (let m = 0; m < L; m++) if (m !== l) { const a = m * N + q; let bk = -1; for (let k = k0; k <= k1; k++) { const h = HK[k][a]; if ((h === 0 || h === id || h >= 1e6) && this.occ[k][a] < ice) { bk = k; if (!this.occ[k][a]) break; } } if (bk < 0) continue; const s = s0 + (this.occ[bk][a] ? pres : 0); if (gs[a] !== gen || s < g[a] - 1e-3) { gs[a] = gen; g[a] = s; pr[a] = c; pc[a] = bk; hp.push(key[a] = s + heur(a), a); } } }
    }
    this.seen = seen; if (end < 0) return null; const nodes = [], ws = []; for (let c = end; c >= 0; c = pr[c]) { nodes.push(c); ws.push(Math.abs(C[pc[c]])); } nodes.reverse(); ws.reverse(); if (ws.length > 1 && !opt.pairW) { let k = C.indexOf(ws[1]); const c = nodes[0]; while (k < this.nw - 1 && !((HK[k][c] === 0 || HK[k][c] === n.id || HK[k][c] >= 1e6) && !this.occ[k][c])) k++; ws[0] = C[k]; } return { c: nodes, w: ws, v: vk, cost: g[end] };
  }
  // Cost to go, on a map of blocks of cells, from the goals outwards (the idea of BonnRoute's future cost). It knows
  // about walls and crowded places, so the fine search opens few cells, and it tells at once when there is no way.
  future(from, o) {
    const { hard, hv, id, ov, occ, ice, pres, vc, hw, gg, win, layerCost, plane } = o, B = this.BL || (this.BL = Math.max(4, Math.min(12, Math.round(0.6 / this.S)))), N = this.N, W = this.W, H = this.H, L = this.L, w = Math.ceil(W / B), h = Math.ceil(H / B), M = w * h, T = M * L; if (!this.fD || this.fD.length !== T) { this.fD = new Float32Array(T); this.fC = new Float32Array(T); this.fV = new Float32Array(M); this.fg = new Int32Array(T); this.fk = new Int32Array(T); this.fvk = new Int32Array(M); this.fgen = 0; this.heap2 = new Heap(); }
    const D = this.fD, C = this.fC, V = this.fV, fg = this.fg, fk = this.fk, fvk = this.fvk, q = this.heap2, k = ++this.fgen, lay = this.lay, hist = this.hist, goal = this.goal, x0 = (win[0] / B) | 0, y0 = (win[1] / B) | 0, x1 = (win[2] / B) | 0, y1 = (win[3] / B) | 0; q.clear();
    const cost = b => { if (fk[b] === k) return C[b]; fk[b] = k; const l = (b / M) | 0, e = b - l * M, bx = (e % w) * B, by = ((e / w) | 0) * B; let m = 1e30; const off = l * N, xe = Math.min(W, bx + B), ye = Math.min(H, by + B), lc = layerCost ? 10 * layerCost[l] : 0; for (let y = by; y < ye; y++) for (let x = bx; x < xe; x++) { const a = off + y * W + x, t = hard[a]; if (t !== 0 && t !== id && t < 1e6 && goal[a] !== gg) continue; const c = occ[a]; if (c >= ice) continue; const s = 10 + 10 * (lay[a] - 1) * (plane ? 0.3 : 1) + lc + c * pres + hist[a]; if (s < m) { m = s; if (c === 0 && hist[a] === 0) { y = ye; break; } } } return C[b] = m; };
    const via = e => { if (fvk[e] === k) return V[e]; fvk[e] = k; const bx = (e % w) * B, by = ((e / w) | 0) * B, xe = Math.min(W, bx + B), ye = Math.min(H, by + B); let m = 1e30; for (let y = by; y < ye; y++) for (let x = bx; x < xe; x++) { const a = y * W + x; if (hv[a] !== 0 && hv[a] !== id) continue; const c = ov[a]; if (c >= ice) continue; const s = vc + 2 * pres * c + this.histV[a]; if (s < m) { m = s; if (c === 0) { y = ye; break; } } } return V[e] = m; };
    const blk = c => { const l = (c / N) | 0, i = c - l * N; return l * M + (((i / W) | 0) / B | 0) * w + ((i % W) / B | 0); }, seed = b => { if (fg[b] !== k) { fg[b] = k; D[b] = 0; q.push(0, b); } };
    for (const c of o.cells) seed(blk(c)); if (o.zl) for (let z = 1; z < o.zl.length; z++) if (o.zl[z]) { const cs = this.isl[z].cells; for (let i = 0; i < cs.length; i++) seed(blk(cs[i])); }
    const want = new Set(); for (const c of from) want.add(blk(c)); let left = want.size, stop = 1e30, top = 0, hit = false;
    while (q.n) { const f = q.k[0], b = q.pop(); if (f > D[b] + 0.01) continue; if (f > stop) break; top = f; if (want.has(b)) { hit = true; if (stop > 1e29) stop = f * 1.12 + 20 * B; if (!--left) stop = Math.min(stop, f * 1.05 + 12 * B); } const l = (b / M) | 0, e = b - l * M, x = e % w, y = (e / w) | 0;
      for (let d = 0; d < 8; d++) { const u = x + DX[d], v = y + DY[d]; if (u < x0 || v < y0 || u > x1 || v > y1) continue; const a = l * M + v * w + u, c = want.has(a) ? 10 : cost(a); if (c > 1e29) continue; const s = f + c * B * (d & 1 ? 1.4 : 1); if (fg[a] !== k || s < D[a] - 1e-3) { fg[a] = k; D[a] = s; q.push(s, a); } }
      if (L > 1 && !o.oneLayer) { const c = via(e); if (c < 1e29) for (let m = 0; m < L; m++) if (m !== l) { const a = m * M + e, s = f + c; if (!want.has(a) && cost(a) > 1e29) continue; if (fg[a] !== k || s < D[a] - 1e-3) { fg[a] = k; D[a] = s; q.push(s, a); } } } }
    if (!hit) return null; const slack = 10 * B; return c => { const b = blk(c), d = fg[b] === k ? Math.min(D[b], top) : top; return d > slack ? hw * (d - slack) : 0; }; }
  aim(cells) { this.aimed = cells; let a = 1e9, b = 1e9, c = -1, d = -1; const N = this.N, W = this.W; for (const q of cells) { this.goal[q] = this.gen; const i = q % N, x = i % W, y = (i / W) | 0; if (x < a) a = x; if (y < b) b = y; if (x > c) c = x; if (y > d) d = y; } return [a, b, c, d]; }

  planeLayer(n) { let best = -1, area = 0; const inner = this.planes?.slice(1, -1).some(x => x); for (const z of this.B.zones) if (z.net === n.id && z.pri === 0) for (let l = this.L - 1; l >= 0; l--) if (z.mask >> l & 1 && !(inner && (l === 0 || l === this.L - 1))) { let s = 0; for (let i = 0, j = z.p.length - 1; i < z.p.length; j = i++) s += z.p[j][0] * z.p[i][1] - z.p[i][0] * z.p[j][1]; if (Math.abs(s) / 2 > area * 1.01) { area = Math.abs(s) / 2; best = l; } } const B = this.box; return area > 0.4 * (B[2] - B[0]) * (B[3] - B[1]) ? best : -1; }
  prepare() { // plane nets, and a cost that keeps other nets off the plane and out of pours
    this.lay.fill(1); for (const n of this.nets) { const l = this.planeLayer(n); n.plane = l < 0 ? 0 : l + 1; if (l >= 0) for (let i = 0; i < this.N; i++) this.lay[l * this.N + i] = 1.5; }
    for (const z of this.B.zones) if (z.pri > 0 || !this.net(z.net)?.plane) this.inPoly(z.p, i => { for (let l = 0; l < this.L; l++) if (z.mask >> l & 1) this.lay[l * this.N + i] = 3; });
  }
  routeNet(n, final) { // connects all groups of the net, with the least cost found
    n.fail = false; const N = this.N; let done = 0;
    if (n.plane && !final) { // a via to the plane for each surface pad
      const pl = n.plane - 1; for (const i of n.pads) { const p = this.B.pads[i]; if (p.mask >> pl & 1) continue; const cells = this.padCells(p); if (n.paths.concat(n.locked).some(t => cells.includes(t.c[0]) || cells.includes(t.c[t.c.length - 1]))) continue; const w = n.w; n.w = Math.max(this.R.track, Math.min(w, Math.min(p.w, p.h)));
        this.gen++; const q = cells[0] % N, x = q % this.W, y = (q / this.W) | 0, r = Math.round(5 / this.S), hv = this.hv[0], F = []; for (let v = Math.max(0, y - r); v <= Math.min(this.H - 1, y + r); v++) for (let u = Math.max(0, x - r); u <= Math.min(this.W - 1, x + r); u++) { const c = v * this.W + u; if (hv[c] === 0 || hv[c] === n.id) F.push(pl * N + c); }
        this.aim(F); this.lift(n); const path = this.search(n, cells, { box: [0, 0, this.W, this.H], viaCost: 5 }); this.drop(n); n.w = w; if (path) { this.addPath(n, path); done++; } }
      return true;
    }
    for (let round = 0; round < n.pads.length + 4; round++) {
      const G = this.groups(n, final || !n.plane); if (G.length < 2) { n.zoneOnly = !n.paths.length; return true; }
      G.sort((a, b) => a.pads.length - b.pads.length || a.nodes.length - b.nodes.length); const s = G[0]; this.gen++; const cells = []; let zl = null; for (let i = 1; i < G.length; i++) { for (const c of G[i].nodes) cells.push(c); for (const z of G[i].zone) (zl ||= new Uint8Array(this.isl.length))[z] = 1; }
      const from = s.nodes.slice(); for (const z of s.zone) for (const c of this.isl[z].cells) from.push(c);
      const box = this.aim(cells); if (zl) for (let z = 1; z < zl.length; z++) if (zl[z]) { const b = this.isl[z].box; box[0] = Math.min(box[0], b[0]); box[1] = Math.min(box[1], b[1]); box[2] = Math.max(box[2], b[2]); box[3] = Math.max(box[3], b[3]); }
      this.lift(n); const path = this.search(n, from, { box, zl, lab: this.lab }); this.drop(n); if (!path) { n.fail = true; return false; } this.addPath(n, path);
    }
    return true;
  }
  conflicts(n, learn, paths) { // cells where this net touches another. The two halves of a pair are allowed to be as close as their gap.
    if (!n.paths.length) return 0; const N = this.N, M = n.pair && this.net(n.pair), list = paths || n.paths; let bad = 0; this.lift(n); if (M) this.lift(M);
    const look = (p, skip) => { const j = p.c.length - 1, near = skip ? (i => skip.some(q => { const d = p.c[i] - q, x = Math.abs(((p.c[i] % N) % this.W) - ((q % N) % this.W)), y = Math.abs((((p.c[i] % N) / this.W) | 0) - (((q % N) / this.W) | 0)); return Math.max(x, y) * this.S < n.w + n.pg + this.S * 2; })) : null; for (let i = 0; i <= j; i++) { const k = this.classes.indexOf(p.w[i]), c = p.c[i]; if (near && near(i)) { if (this.touchesPair(M, p, i, n)) { bad++; if (learn) { this.hist[c] += 8; this.hot.push(c % N); } } continue; } if (k >= 0 && this.occ[k][c] > 0) { bad++; if (learn) { this.hist[c] += 8; this.hot.push(c % N); } } if (this.isVia(p, i) && this.ov[p.v || 0][c % N] > 0) { bad++; if (learn) { this.histV[c % N] += 30; this.hot.push(c % N); } } } };
    for (const p of list) look(p); if (M) { this.drop(M); const cp = new Set(); for (const p of n.paths) if (p.pairOf) for (const c of p.c) cp.add(c); for (const p of list) if (!p.pairOf) look(p, [p.c[0], p.c[p.c.length - 1]].filter(c => cp.has(c))); } this.drop(n); return bad; }
  around(units, r = 1) { // units with a path within r mm of the last conflicts: they may stand in the way without touching anything
    const N = this.N, q = Math.round(r / this.S), m = new Uint8Array(N); for (const c of new Set(this.hot)) { const x = c % this.W, y = (c / this.W) | 0; for (let j = Math.max(0, y - q); j <= Math.min(this.H - 1, y + q); j++) m.fill(1, j * this.W + Math.max(0, x - q), j * this.W + Math.min(this.W - 1, x + q) + 1); } return units.filter(u => u.n.some(n => !n.frozen && n.paths.some(p => p.c.some(c => m[c % N])))); }
  touchesPair(M, p, i, n) { // exact distance from a node of a path to the coupled track of the partner
    const x = this.cx(p.c[i] % this.N), y = this.cy(p.c[i]), l = (p.c[i] / this.N) | 0, C = this.R.clearance - 4e-4, via = this.isVia(p, i), h = via ? this.R.via / 2 : p.w[i] / 2; const q = i + 1 < p.c.length && ((p.c[i + 1] / this.N) | 0) === l ? [(x + this.cx(p.c[i + 1] % this.N)) / 2, (y + this.cy(p.c[i + 1])) / 2] : null;
    for (const m of M.paths) if (m.pairOf && m.geo) { for (const e of m.geo.seg) if ((via || e.l === l) && (segDist(x, y, e.a, e.b) < C + h + e.w / 2 || q && segDist(q[0], q[1], e.a, e.b) < C + h + e.w / 2)) return true; for (const v of m.geo.via) if (Math.hypot(v[0] - x, v[1] - y) < C + h + this.R.via / 2) return true; }
    const N = this.N, at = c => [this.cx(c % N), this.cy(c)]; for (const m of M.paths.concat(M.locked)) if (!m.geo) for (let j = 0; j < m.c.length; j++) { const a = at(m.c[j]); if (Math.abs(a[0] - x) + Math.abs(a[1] - y) > 6) continue; if (this.isVia(m, j) && Math.hypot(a[0] - x, a[1] - y) < C + h + this.R.via / 2) return true; if (!via && ((m.c[j] / N) | 0) !== l) continue; const b = j + 1 < m.c.length && ((m.c[j + 1] / N) | 0) === ((m.c[j] / N) | 0) ? at(m.c[j + 1]) : a, r = C + h + m.w[j] / 2; if (segDist(x, y, a, b) < r || q && segDist(q[0], q[1], a, b) < r) return true; } return false; }
  length(n) { let s = 0; for (const p of n.paths.concat(n.locked)) if (p.geo) { for (const e of p.geo.seg) s += Math.hypot(e.b[0] - e.a[0], e.b[1] - e.a[1]); } else for (let i = 1; i < p.c.length; i++) if (((p.c[i] / this.N) | 0) === ((p.c[i - 1] / this.N) | 0)) s += Math.hypot(this.cx(p.c[i]) - this.cx(p.c[i - 1]), this.cy(p.c[i]) - this.cy(p.c[i - 1])); return s; }

  // Routes the given nets (default all). A generator, so that a page can draw each step. yields {net, round, left}
  *route(ids, opt = {}) {
    this.prepare(); const rounds = opt.rounds || 40, set = ids ? ids.map(i => this.net(i)) : this.nets, span = n => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const i of n.pads) { const p = this.B.pads[i], f = this.B.parts[p.part]; a = Math.min(a, f.x + p.dx); c = Math.max(c, f.x + p.dx); b = Math.min(b, f.y + p.dy); d = Math.max(d, f.y + p.dy); } return c - a + d - b; };
    let list = set.filter(n => n.pads.length > 1 || n.plane && n.pads.length); list.sort((a, b) => (b.plane > 0) - (a.plane > 0) || (b.w > 0.5) - (a.w > 0.5) || span(a) - span(b)); this.pres = 0.6;
    for (const n of list) { this.remove(n); n.paths = []; this.addNet(n); this.routeNet(n); yield { net: n.id, round: 0, left: 0 }; }
    let rnd = 7; const rand = () => (rnd = (rnd * 16807) % 2147483647) / 2147483647; const other = () => this.nets.filter(n => !n.off && n.paths.length); let best = 1e9, keep = null;
    for (let r = 1; r <= rounds; r++) {
      const bad = other().filter(n => this.conflicts(n, true)), fail = list.filter(n => n.fail); for (const n of fail) if (!bad.includes(n)) bad.push(n); const left = bad.length; if (left < best) { best = left; keep = this.save(); } if (!left) break; yield { net: 0, round: r, left };
      this.pres = Math.min(this.pres * 1.6, 150); for (let i = bad.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [bad[i], bad[j]] = [bad[j], bad[i]]; }
      for (const n of bad) { this.remove(n); n.paths = []; this.addNet(n); this.routeNet(n); yield { net: n.id, round: r, left }; }
    }
    if (best > 0 && keep) this.load(keep); yield* this.finish(list, opt);
  }
  *finish(list, opt = {}) { // join what the pours left apart, then repair new conflicts without touching the rest
    this.pres = 60; const have = list || this.nets;
    for (let r = 0; r < 4; r++) { let work = 0; const todo = this.nets.filter(n => (n.pads.length > 1) && (this.B.zones.some(z => z.net === n.id) && have.some(h => h.plane || h === n) || n.fail && have.includes(n))); for (const n of todo) { const before = n.paths.length; this.routeNet(n, true); if (n.paths.length > before) { work++; yield { net: n.id, round: 90 + r, left: 0 }; } } for (const n of this.nets) if (n.paths.length && this.conflicts(n, true)) { work++; this.remove(n); n.paths = []; this.addNet(n); this.routeNet(n); yield { net: n.id, round: 90 + r, left: 1 }; } if (!work) break; }
    // what still touches another net is taken out: an open connection is safe, a short is not
    for (const n of this.nets) for (let i = n.paths.length - 1; i >= 0; i--) { const all = n.paths; if (this.conflicts(n, false, [all[i]])) { this.remove(n); n.paths = all.filter((p, j) => j !== i); this.addNet(n); n.fail = true; } }
    this.prune();
  }
  prune() { // cuts dead ends off, and removes paths that join nothing
    for (const n of this.nets) { if (n.paths.length && !n.plane) { this.groups(n); const bad = new Set(n.loose); if (n.paths.some(p => bad.has(p))) { this.remove(n); n.paths = n.paths.filter(p => !bad.has(p)); this.addNet(n); } }
     for (let again = true, guard = 0; again && guard < 200; guard++) { again = false; if (!n.paths.length) break; const cnt = new Map(); for (const p of n.paths.concat(n.locked)) for (const c of new Set(p.c)) cnt.set(c, (cnt.get(c) || 0) + 1); const pads = new Set(); for (const i of n.pads) for (const c of this.padCells(this.B.pads[i])) pads.add(c); const F = this.B.zones.some(z => z.net === n.id) ? this.fillZones() : null, ok = c => pads.has(c) || cnt.get(c) > 1 || F && F[c] && this.B.zones[F[c] - 1].net === n.id || this.viaAt(n, c);
      for (const p of n.paths) { let a = 0, b = p.c.length - 1; while (a <= b && !ok(p.c[a])) a++; if (!n.plane) while (b > a && !ok(p.c[b])) b--; if (a === 0 && b === p.c.length - 1 && b > 0) continue; this.remove(n); if (b - a < 1) n.paths = n.paths.filter(q => q !== p); else this.trim(p, a, b); this.addNet(n); again = true; break; } } } }
  trim(p, a, b) { // keeps the nodes a..b of a path, and the same part of its exact lines
    const N = this.N, A = p.c[a], Z = p.c[b], n0 = p.c.length; p.c = p.c.slice(a, b + 1); p.w = p.w.slice(a, b + 1); if (!p.geo) return;
    const at = c => [this.cx(c % N), this.cy(c)], cut = (c, list, end) => { const q = at(c), l = (c / N) | 0; let bi = -1, bd = 1e9; list.forEach((e, i) => { if (e.l !== l) return; const d = segDist(q[0], q[1], e.a, e.b); if (d < bd - 1e-9) { bd = d; bi = i; } }); if (bi < 0) return list; const e = list[bi], dx = e.b[0] - e.a[0], dy = e.b[1] - e.a[1], L = dx * dx + dy * dy, t = Math.max(0, Math.min(1, L ? ((q[0] - e.a[0]) * dx + (q[1] - e.a[1]) * dy) / L : 0)), v = [e.a[0] + dx * t, e.a[1] + dy * t]; return end ? [...list.slice(0, bi), { ...e, b: v }] : [{ ...e, a: v }, ...list.slice(bi + 1)]; };
    let g = p.geo.seg; if (b < n0 - 1) g = cut(Z, g, true); if (a > 0) g = cut(A, g, false); const via = p.geo.via.filter(v => p.c.some((c, i) => this.isVia(p, i) && Math.hypot(this.cx(c % N) - v[0], this.cy(c) - v[1]) < this.S)); p.geo = { seg: g, via }; }
  nearby(e, m) { // pads that can be within m of a line
    const Q = 2, W = Math.ceil(this.W * this.S / Q) + 1; if (this.binsOf !== this.shapes) { this.binsOf = this.shapes; this.bins = new Map(); for (const s of this.shapes) { const b = boxOf(s), m = 1 + s.x; for (let j = Math.floor((b[1] - m - this.Y0) / Q); j <= Math.floor((b[3] + m - this.Y0) / Q); j++) for (let i = Math.floor((b[0] - m - this.X0) / Q); i <= Math.floor((b[2] + m - this.X0) / Q); i++) { const k = j * W + i; if (!this.bins.has(k)) this.bins.set(k, []); this.bins.get(k).push(s); } } }
    const x = Math.floor((e.a[0] - this.X0) / Q), y = Math.floor((e.a[1] - this.Y0) / Q); return m <= 1 - this.S * 1.5 && Math.hypot(e.b[0] - e.a[0], e.b[1] - e.a[1]) <= this.S * 1.5 ? this.bins.get(y * W + x) || [] : this.shapes; }
  clearPads(e, n, tol = 1e-4) { // exact check of one line against the pads of other nets
    const L = Math.hypot(e.b[0] - e.a[0], e.b[1] - e.a[1]), k = Math.max(1, Math.ceil(L / 0.015)); for (const s of this.nearby(e, e.w / 2 + this.R.clearance + Math.max(n.clr, this.maxClr || 0) + 0.3)) { if (s.net === n.id || !(s.mask >> e.l & 1)) continue; const lim = e.w / 2 + (s.pad.np ? s.g : this.R.clearance + Math.max(s.x, n.clr)) + s.r - tol, bb = boxOf(s), m = lim - s.r; if (Math.min(e.a[0], e.b[0]) > bb[2] + m || Math.max(e.a[0], e.b[0]) < bb[0] - m || Math.min(e.a[1], e.b[1]) > bb[3] + m || Math.max(e.a[1], e.b[1]) < bb[1] - m) continue; for (let i = 0; i <= k; i++) { const x = e.a[0] + (e.b[0] - e.a[0]) * i / k, y = e.a[1] + (e.b[1] - e.a[1]) * i / k, d = polyDist(x, y, s.p); if (d < lim || s.r > 0 && s.p.length > 2 && d < lim + 0.0015 && s.p.some(q => Math.abs(Math.hypot(x - q[0], y - q[1]) - d) < 1e-6)) return false; } } for (const z of this.B.keepouts) if (z.tracks && z.mask >> e.l & 1) { const b = boxOf(z.box ||= { p: z.p, r: 0 }), m = e.w / 2; if (Math.min(e.a[0], e.b[0]) > b[2] + m || Math.max(e.a[0], e.b[0]) < b[0] - m || Math.min(e.a[1], e.b[1]) > b[3] + m || Math.max(e.a[1], e.b[1]) < b[1] - m) continue; for (let i = 0; i <= k; i++) if (polyDist(e.a[0] + (e.b[0] - e.a[0]) * i / k, e.a[1] + (e.b[1] - e.a[1]) * i / k, z.p) < m - tol) return false; } return true; } // KiCad draws round corners up to 0.001 mm larger
  viaAt(n, c) { const N = this.N; return n.paths.concat(n.locked).some(p => p.c.some((q, i) => q !== c && q % N === c % N && this.isVia(p, i))); }
  lines(p) { // the exact tracks and vias of a path. l = -1: via
    if (p.ex && p.exc === p.c && p.exn === p.c.length && p.exg === p.geo) return p.ex; const N = this.N, o = [], at = c => [this.cx(c % N), this.cy(c)]; p.exc = p.c; p.exn = p.c.length; p.exg = p.geo;
    if (p.geo) { for (const e of p.geo.seg) o.push({ l: e.l, w: e.w, a: e.a, b: e.b }); for (const v of p.geo.via) o.push({ l: -1, w: v[2] || this.R.via, a: [v[0], v[1]], b: [v[0], v[1]] }); }
    else { let s = 0; for (let i = 1; i < p.c.length; i++) { const d = p.c[i] - p.c[i - 1], same = ((p.c[i] / N) | 0) === ((p.c[i - 1] / N) | 0); if (!same) { const v = at(p.c[i]); for (const [x, y] of this.viaSpots(p.v || 0)) o.push({ l: -1, w: this.R.via, a: [v[0] + x, v[1] + y], b: [v[0] + x, v[1] + y] }); s = i; continue; } const w = Math.min(p.w[i], p.w[i - 1]), next = i + 1 < p.c.length && p.c[i + 1] - p.c[i] === d && Math.min(p.w[i + 1], p.w[i]) === w; if (!next) { o.push({ l: (p.c[i] / N) | 0, w, a: at(p.c[s]), b: at(p.c[i]) }); s = i; } } }
    return p.ex = o; }
  exact(only) { // pairs of paths of different nets that are too close, measured on the exact lines. only: a Set of nets, one of each pair has to be in it
    const Q = 1.5, bins = new Map(), out = new Map(), R = this.R, reach = R.clearance / 2 + 0.3; let id = 0; const via = Math.max(0, R.holeGap - R.via + R.drill - R.clearance);
    const side = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]), gap = (a, b) => side(a.a, a.b, b.a) * side(a.a, a.b, b.b) < 0 && side(b.a, b.b, a.a) * side(b.a, b.b, a.b) < 0 ? 0 : Math.min(segDist(a.a[0], a.a[1], b.a, b.b), segDist(a.b[0], a.b[1], b.a, b.b), segDist(b.a[0], b.a[1], a.a, a.b), segDist(b.b[0], b.b[1], a.a, a.b));
    for (const n of this.nets) for (const p of n.paths.concat(n.locked)) for (const e of this.lines(p)) { const me = { n, p, e, id: id++ }, h = e.w / 2 + reach, seen = new Set(), L = Math.hypot(e.b[0] - e.a[0], e.b[1] - e.a[1]), k = Math.ceil(L / 0.7) || 1; for (let i = 0; i <= k; i++) { const x = e.a[0] + (e.b[0] - e.a[0]) * i / k, y = e.a[1] + (e.b[1] - e.a[1]) * i / k; for (let v = Math.floor((y - h) / Q); v <= Math.floor((y + h) / Q); v++) for (let u = Math.floor((x - h) / Q); u <= Math.floor((x + h) / Q); u++) seen.add(v * 1e5 + u); }
      for (const b of seen) { let g = bins.get(b); if (!g) bins.set(b, g = []); for (const o of g) { if (o.n === n || only && !only.has(n) && !only.has(o.n) || p.hand && o.p.hand || e.l >= 0 && o.e.l >= 0 && e.l !== o.e.l) continue; const d = gap(e, o.e) - (e.w + o.e.w) / 2, c = R.clearance + Math.max(n.clr, o.n.clr) + (e.l < 0 && o.e.l < 0 ? via : 0); if (d < c - 6e-4) { const key = me.id < o.id ? me.id + ',' + o.id : o.id + ',' + me.id; if (!out.has(key)) out.set(key, { n, p, m: o.n, q: o.p, d }); } } g.push(me); } }
    return [...out.values()]; }
  settle() { // after a stop in the middle: takes out what still touches another net, so that no short is left. An attempt that was still going is undone first
    if (this.safe) { this.load(this.safe); this.safe = null; } for (const n of this.nets) if (!n.frozen) for (let i = n.paths.length - 1; i >= 0; i--) { const p = n.paths[i]; if (this.conflicts(n, false, [p])) { this.remove(n); n.paths = n.paths.filter(q => q !== p); this.addNet(n); n.fail = true; } } for (let r = 0; r < 6; r++) { // and what the grid can't see, on the exact lines
      let c = 0; for (const v of this.exact()) { const side = [[v.n, v.p], [v.m, v.q]].filter(([n, p]) => n.paths.includes(p) && !p.hand); if (side.length < 2 && ![[v.n, v.p], [v.m, v.q]].every(([n, p]) => n.paths.includes(p) || n.locked.includes(p))) continue; if (!side.length) continue; side.sort((a, b) => a[0].frozen - b[0].frozen || a[1].c.length - b[1].c.length); const [n, p] = side[0]; this.remove(n); n.paths = n.paths.filter(q => q !== p); this.addNet(n); if (!p.own) n.fail = true; c++; } if (!c) break; }
    this.prune(); }
  save() { return this.nets.map(n => ({ p: n.paths.slice(), l: n.locked.slice(), w: n.w, vn: n.vn, f: n.fail })); }
  load(s) { for (const n of this.nets) this.remove(n); this.nets.forEach((n, i) => { n.paths = s[i].p.slice(); n.locked = s[i].l.slice(); n.w = s[i].w; n.vn = s[i].vn; n.fail = s[i].f; }); this.setWidths(); }

  // ---- results ----
  open() { const o = []; for (const n of this.nets) if (n.pads.length > 1) { const G = this.groups(n).filter(g => g.pads.length); if (G.length > 1) { const at = g => { const p = this.B.pads[g.pads[0]], f = this.B.parts[p.part]; return [f.x + p.dx, f.y + p.dy, g.pads]; }; const pts = G.map(at), used = [pts.shift()]; while (pts.length) { let bd = 1e9, bi = 0, bj = 0; pts.forEach((q, i) => { for (let j = 0; j < used.length; j++) for (const a of q[2]) for (const b of used[j][2]) { const p = this.pos(a), r = this.pos(b), d = Math.hypot(p[0] - r[0], p[1] - r[1]); if (d < bd) { bd = d; bi = i; bj = j; o.t = [p, r]; } } }); o.push({ net: n.id, a: o.t[0], b: o.t[1] }); used.push(pts.splice(bi, 1)[0]); } } } delete o.t; return o; }
  pos(i) { const p = this.B.pads[i], f = this.B.parts[p.part]; return [f.x + p.dx, f.y + p.dy]; }
  viaSpots(v) { const d = this.viaGap; return v === 0 ? [[0, 0]] : v === 1 ? [[-d / 2, 0], [d / 2, 0]] : [[-d / 2, -d / 2], [d / 2, -d / 2], [-d / 2, d / 2], [d / 2, d / 2]]; }
  output(nets = this.nets) { // straight tracks and vias for KiCad
    const T = [], V = [], N = this.N, seen = new Set();
    for (const n of nets) for (const p of n.paths.concat(n.locked)) {
      if (p.geo) { const F = v => [+v[0].toFixed(6), +v[1].toFixed(6)]; for (const e of p.geo.seg) if (Math.hypot(e.a[0] - e.b[0], e.a[1] - e.b[1]) > 1e-4) T.push({ net: n.id, hand: !!p.hand, l: e.l, w: e.w, a: F(e.a), b: F(e.b) }); for (const e of p.geo.via) V.push({ net: n.id, hand: !!p.hand, x: +e[0].toFixed(6), y: +e[1].toFixed(6), d: e[2] || this.R.via, h: e[3] || this.R.drill }); continue; }
      let s = 0; const P = i => [+this.cx(p.c[i] % N).toFixed(4), +this.cy(p.c[i]).toFixed(4)], put = (l, w, a, b) => { if (a[0] === b[0] && a[1] === b[1]) return; T.push({ net: n.id, hand: !!p.hand, l, w, a, b }); };
      for (let i = 1; i <= p.c.length; i++) { const lay = i < p.c.length && ((p.c[i] / N) | 0) === ((p.c[i - 1] / N) | 0), sw = j => Math.min(p.w[j], p.w[j - 1]), str = lay && i - 1 > s && p.c[i] - p.c[i - 1] === p.c[i - 1] - p.c[i - 2] && sw(i) === sw(i - 1); if (!lay || !str && i - 1 > s) { if (i - 1 > s) put((p.c[s] / N) | 0, sw(i - 1), P(s), P(i - 1)); s = lay ? i - 1 : i; } if (!lay && i < p.c.length) { const k = n.id + ':' + p.c[i] % N; if (!seen.has(k)) { seen.add(k); const [x, y] = P(i); for (const [dx, dy] of this.viaSpots(p.v || 0)) { V.push({ net: n.id, hand: !!p.hand, x: x + dx, y: y + dy, d: this.R.via, h: this.R.drill }); if (dx || dy) for (const l of [(p.c[i] / N) | 0, (p.c[i - 1] / N) | 0]) T.push({ net: n.id, hand: !!p.hand, l, w: this.R.via, a: [x, y], b: [+(x + dx).toFixed(4), +(y + dy).toFixed(4)] }); } } } }
    }
    return { tracks: T, vias: V };
  }
  // Tracks that are already in the file become locked paths on the grid.
  adopt(tracks, vias, lock = true) { const N = this.N; for (const t of tracks) { if (!t.net) continue; const nodes = (this.trace ? this.trace([t.a, t.b]) : [this.cell(...t.a)]).map(q => t.l * N + q); const off = Math.max(0, ...nodes.map(q => segDist(this.cx(q % N), this.cy(q), t.a, t.b)), ...[t.a, t.b].map(v => { const q = this.cell(...v); return Math.hypot(this.cx(q) - v[0], this.cy(q) - v[1]); })); if (nodes.length < 2) nodes.push(nodes[0]); const w = +t.w.toFixed(3); const g0 = [this.cx(nodes[0] % N), this.cy(nodes[0])]; this.net(t.net)[lock ? 'locked' : 'paths'].push({ c: nodes, w: nodes.map(() => w), v: 0, m: off > 1e-6 ? off + 0.004 : 0, hand: lock, geo: { seg: [{ l: t.l, w: t.w, a: t.a, b: t.b }], via: [] } }); } for (const v of vias) if (v.net) { const c = this.cell(v.x, v.y); this.net(v.net)[lock ? 'locked' : 'paths'].push({ c: Array.from({ length: this.L }, (_, l) => l * N + c), w: Array(this.L).fill(this.R.track), v: 0, m: this.S * 0.5, hand: lock, geo: { seg: [], via: [[v.x, v.y, v.d, v.h]] } }); } this.setWidths(); }
}
function edgeDist(x, y, p) { let d = 1e9; for (let i = 0, j = p.length - 1; i < p.length; j = i++) d = Math.min(d, segDist(x, y, p[i], p[j])); return d; }

class Heap { constructor() { this.k = new Float32Array(1 << 16); this.v = new Int32Array(1 << 16); this.n = 0; } clear() { this.n = 0; }
  push(k, v) { let i = this.n++; if (i >= this.k.length) { const a = new Float32Array(i * 2); a.set(this.k); this.k = a; const b = new Int32Array(i * 2); b.set(this.v); this.v = b; } const K = this.k, V = this.v; while (i) { const p = (i - 1) >> 1; if (K[p] <= k) break; K[i] = K[p]; V[i] = V[p]; i = p; } K[i] = k; V[i] = v; }
  pop() { const K = this.k, V = this.v, r = V[0], n = --this.n; if (n) { const k = K[n], v = V[n]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && K[c + 1] < K[c]) c++; if (K[c] >= k) break; K[i] = K[c]; V[i] = V[c]; i = c; } K[i] = k; V[i] = v; } return r; } }
function boxOf(s) { if (s.bb) return s.bb; let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const q of s.p) { a = Math.min(a, q[0]); b = Math.min(b, q[1]); c = Math.max(c, q[0]); d = Math.max(d, q[1]); } return s.bb = [a - s.r, b - s.r, c + s.r, d + s.r]; }
