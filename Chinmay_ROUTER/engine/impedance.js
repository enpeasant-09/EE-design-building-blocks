// Quasi-static 2D field solver for the cross-section of a track or a differential pair (finite differences, conjugate gradient).
// It gives impedance and effective permittivity, and finds the width for a target impedance.
const C0 = 299792458, E0 = 8.8541878128e-12;

// sec: {w, gap (pair only), t, h, er, up: {h, er} for a plane above, cover: er above without a plane (1 = air), pour: gap to a grounded pour, or 0}
export function solveSection(sec) {
  const { w, gap = 0, t = 0.035, h, er, up, pour = 0 } = sec, pair = gap > 0, big = Math.max(6 * h, 8 * w, 3);
  // x runs from the middle of the pair (or of the track) outwards. The middle is a wall at 0 V for the odd mode of a pair, and a mirror for a single track.
  const xs = pair ? [0, gap / 2, gap / 2 + w] : [0, w / 2], right = xs[xs.length - 1]; if (pour) xs.push(right + pour);
  const f = Math.min(w, h, gap || 1, pour || 1) / 40, X = lines([...xs, xs[xs.length - 1] + big], f), top = up ? h + t + up.h : h + t + Math.max(8 * h, 3);
  const Y = lines([0, h, h + t, top], Math.min(f, t / 2, h / 9)), nx = X.length, ny = Y.length, N = nx * ny, fix = new Int8Array(N), V = new Float64Array(N);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = j * nx + i, x = X[i], y = Y[j]; if (j === 0 || j === ny - 1 && up || pair && i === 0 || i === nx - 1) fix[q] = 1; if (y > h - 1e-9 && y < h + t + 1e-9) { if (pour && x > right + pour - 1e-9) fix[q] = 1; if (x > (pair ? gap / 2 : 0) - 1e-9 && x < right + 1e-9) { fix[q] = 2; V[q] = 1; } } }
  const cap = diel => { // energy of the field, F/m
    const ge = new Float64Array(N), gn = new Float64Array(N), e = j => { if (!diel) return 1; const y = (Y[j] + Y[j + 1]) / 2; return y < h ? er : up ? (y < h + t ? up.er : up.er) : sec.cover && y < h + t + 0.02 ? sec.cover : 1; };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = j * nx + i; if (i < nx - 1) ge[q] = ((j ? e(j - 1) * (Y[j] - Y[j - 1]) : 0) + (j < ny - 1 ? e(j) * (Y[j + 1] - Y[j]) : 0)) / 2 / (X[i + 1] - X[i]); if (j < ny - 1) gn[q] = e(j) * ((i ? X[i] - X[i - 1] : 0) + (i < nx - 1 ? X[i + 1] - X[i] : 0)) / 2 / (Y[j + 1] - Y[j]); }
    const x = V.slice(), A = (v, o) => { o.fill(0); for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = j * nx + i; if (i < nx - 1) { const d = ge[q] * (v[q] - v[q + 1]); o[q] += d; o[q + 1] -= d; } if (j < ny - 1) { const d = gn[q] * (v[q] - v[q + nx]); o[q] += d; o[q + nx] -= d; } } }, D = new Float64Array(N); for (let q = 0; q < N; q++) D[q] = ge[q] + gn[q] + (q % nx ? ge[q - 1] : 0) + (q >= nx ? gn[q - nx] : 0);
    const r = new Float64Array(N), Ap = new Float64Array(N), p = new Float64Array(N); A(x, r); let rz = 0; for (let q = 0; q < N; q++) { r[q] = fix[q] ? 0 : -r[q]; p[q] = r[q] / D[q]; rz += r[q] * p[q]; } const r0 = rz;
    for (let it = 0; it < 2000 && rz > r0 * 1e-10; it++) { A(p, Ap); let pa = 0; for (let q = 0; q < N; q++) { if (fix[q]) Ap[q] = 0; pa += p[q] * Ap[q]; } const al = rz / pa; let rn = 0; for (let q = 0; q < N; q++) { x[q] += al * p[q]; r[q] -= al * Ap[q]; rn += r[q] * r[q] / D[q]; } const be = rn / rz; rz = rn; for (let q = 0; q < N; q++) p[q] = r[q] / D[q] + be * p[q]; }
    A(x, r); let Q = 0; for (let q = 0; q < N; q++) if (fix[q] === 2) Q += r[q]; return E0 * Q * (pair ? 1 : 2);
  };
  const c = cap(true), c0 = cap(false), z = 1 / (C0 * Math.sqrt(c * c0)); return { z: pair ? 2 * z : z, eeff: c / c0, c };
}
function lines(pts, f) { // grid lines through all points, fine near each and coarser between
  const o = [pts[0]]; for (let k = 1; k < pts.length; k++) { const a = pts[k - 1], b = pts[k], L = b - a, last = k === pts.length - 1, st = []; let s = Math.min(f, L / 2), x = 0; if (L <= 0) continue; const half = last ? L : L / 2; while (x + s < half) { st.push(s); x += s; s *= 1.3; } st.push(half - x); if (st.length > 1 && st[st.length - 1] < st[st.length - 2] / 2) { const e = st.pop(); st[st.length - 1] += e; } const all = last ? st : st.concat(st.slice().reverse()); x = a; for (let i = 0; i < all.length - 1; i++) { x += all[i]; o.push(x); } o.push(b); } return o;
}
const memo = new Map(); export function section(s) { const k = JSON.stringify(s); let r = memo.get(k); if (!r) memo.set(k, r = solveSection(s)); return r; }

// The cross-section seen by layer l of the board: distance to the nearest planes and the permittivity between.
export function layerSection(B, l, planes) {
  const S = stackOf(B), at = S.cu, find = d => { for (let m = l + d; m >= 0 && m < B.L; m += d) if (planes[m]) return m; return -1; }, span = m => { let h = 0, e = 0; const [a, b] = m > l ? [l, m] : [m, l]; for (let i = a; i < b; i++) { h += S.gap[i].t; e += S.gap[i].t * S.gap[i].er; if (i > a) { h += at[i]; e += at[i] * S.gap[i].er; } } return { h, er: e / h }; };
  let dn = find(1), up = find(-1); if (dn < 0 && up < 0) { dn = l === B.L - 1 ? -1 : B.L - 1; up = l === B.L - 1 ? 0 : -1; }
  const D = dn >= 0 ? span(dn) : null, U = up >= 0 ? span(up) : null, outer = l === 0 || l === B.L - 1, t = at[l], guess = S.assumed;
  if (D && U) { const [n, f] = D.h < U.h ? [D, U] : [U, D]; return { h: n.h, er: n.er, t, up: f, guess }; } const n = D || U; return { h: n.h, er: n.er, t, cover: outer ? 3.5 : n.er, guess };
}
export function stackOf(B) {
  if (B.stack && B.stack.filter(s => /\.Cu$/.test(s.name)).length === B.L) { const cu = [], gap = []; for (const s of B.stack) { if (/\.Cu$/.test(s.name)) { cu.push(s.t || 0.035); gap.push({ t: 0, er: 0 }); } else if (gap.length) { const g = gap[gap.length - 1]; g.er = (g.er * g.t + (s.er || 4.4) * s.t) / (g.t + s.t || 1); g.t += s.t; } } gap.pop(); if (gap.every(g => g.t > 0)) return { cu, gap, assumed: false }; }
  const T = B.thickness || 1.6, L = B.L; if (L === 2) return { cu: [0.035, 0.035], gap: [{ t: T - 0.07, er: 4.5 }], assumed: true };
  const pre = 0.21, cu = Array.from({ length: L }, (_, i) => i === 0 || i === L - 1 ? 0.035 : 0.0152), g = L - 1, gap = []; const core = (T - pre * Math.ceil(g / 2) - cu.reduce((a, b) => a + b, 0)) / Math.floor(g / 2); for (let i = 0; i < g; i++) gap.push(i % 2 ? { t: core, er: 4.6 } : { t: pre, er: 4.4 }); return { cu, gap, assumed: true };
}
export function widthFor(sec, target, gap, lim = [0.1, 1.2]) { // bisection: impedance falls as the track gets wider
  let [a, b] = lim; const z = w => section({ ...sec, w: +w.toFixed(3), gap }).z; if (z(a) <= target) return { w: a, z: z(a) }; if (z(b) >= target) return { w: b, z: z(b) }; for (let i = 0; i < 9; i++) { const m = (a + b) / 2; if (z(m) > target) a = m; else b = m; } const w = Math.round((a + b) / 2 * 100) / 100; return { w, z: z(w) };
}
