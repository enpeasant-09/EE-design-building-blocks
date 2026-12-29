"""Mixed-integer floorplanning (Sutanthavibul 1991): add a few modules at a time, solve each step with HiGHS."""
import sys, json, time, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix
def read(path):
    t = iter(open(path).read().split()); f = lambda: float(next(t)); n = lambda: int(next(t))
    W, H = f(), f(); N, M, P, Q = n(), n(), n(), n()
    return W, H, [(f(), f(), n()) for _ in range(N)], [f() for _ in range(M)], [(n(), f(), f(), n()) for _ in range(P)], [(n(), n(), f(), f()) for _ in range(Q)]
def solve(prob, budget, step=3, rng=None):
    t0 = time.time(); W, H, mod, wt, pins, _ = prob; N = len(mod); done = {}; jit = rng.lognormal(0, 0.5, N) if rng is not None else np.ones(N)
    nets = {k: [p for p in pins if p[3] == k] for k in range(len(wt))}
    tie = lambda m, S: sum(wt[k] / len(v) for k, v in nets.items() if any(p[0] == m for p in v) and any(p[0] in S for p in v))
    left = set(range(N)); proven = True; nstep = -(-N // step)
    for it in range(nstep):
        S = set(done) | {-1}; grp = []
        for _ in range(min(step, len(left))):
            m = max(left, key=lambda m: (tie(m, S) * jit[m], mod[m][0] * mod[m][1] * jit[m])); grp.append(m); left.remove(m); S.add(m)
        nv = 0; lb, ub, integ, c = [], [], [], []; rows = []
        def var(l, u, i=0, cost=0.0):
            nonlocal nv; lb.append(l); ub.append(u); integ.append(i); c.append(cost); nv += 1; return nv - 1
        def con(terms, lo, hi): rows.append((terms, lo, hi))
        X, Y, Z = {}, {}, {}
        for m in grp:
            X[m], Y[m] = var(0, W), var(0, H); Z[m] = [var(0, 1, 1) for _ in range(4)]; con([(z, 1) for z in Z[m]], 1, 1)
        hw = lambda m: [(Z[m][r], (mod[m][1] if r & 1 else mod[m][0]) / 2) for r in range(4)]; hh = lambda m: [(Z[m][r], (mod[m][0] if r & 1 else mod[m][1]) / 2) for r in range(4)]
        neg = lambda t: [(i, -v) for i, v in t]
        for m in grp:
            con([(X[m], 1)] + neg(hw(m)), 0, np.inf); con([(X[m], 1)] + hw(m), -np.inf, W); con([(Y[m], 1)] + neg(hh(m)), 0, np.inf); con([(Y[m], 1)] + hh(m), -np.inf, H)
        def apart(a, b):         # b: other new module, or a placed rectangle
            p, q = var(0, 1, 1), var(0, 1, 1)
            if isinstance(b, int): bx, by, bw, bh, c0 = [(X[b], 1)], [(Y[b], 1)], hw(b), hh(b), (0, 0, 0, 0)
            else: x, y, w, h = b; bx = by = bw = bh = []; c0 = (x, y, w / 2, h / 2)
            A = [(X[a], 1)], [(Y[a], 1)]; bigx, bigy = 2 * W, 2 * H
            # four cases, chosen by (p, q)
            con(A[0] + hw(a) + neg(bx) + bw + [(p, -bigx), (q, -bigx)], -np.inf, c0[0] - c0[2])
            con(bx + bw + neg(A[0]) + hw(a) + [(p, -bigx), (q, bigx)], -np.inf, bigx - c0[0] - c0[2])
            con(A[1] + hh(a) + neg(by) + bh + [(p, bigy), (q, -bigy)], -np.inf, bigy + c0[1] - c0[3])
            con(by + bh + neg(A[1]) + hh(a) + [(p, bigy), (q, bigy)], -np.inf, 2 * bigy - c0[1] - c0[3])
        for i, a in enumerate(grp):
            for b in grp[:i]: apart(a, b)
            for b, (x, y, r) in done.items(): apart(a, (x, y, *(mod[b][:2] if not r & 1 else mod[b][1::-1])))
        for k, v in nets.items():
            if not wt[k] or not any(p[0] in X for p in v): continue
            act = [p for p in v if p[0] in X or p[0] in done or p[0] < 0]
            if len(act) < 2: continue
            e = [var(-1e3, 1e3, 0, s * wt[k]) for s in (-1, 1, -1, 1)]
            for m, dx, dy, _ in act:
                o = [(dx, dy), (dy, -dx), (-dx, -dy), (-dy, dx)]
                if m in X: px = [(X[m], 1)] + [(Z[m][r], o[r][0]) for r in range(4)]; py = [(Y[m], 1)] + [(Z[m][r], o[r][1]) for r in range(4)]; kx = ky = 0
                else: px = py = []; kx, ky = (dx, dy) if m < 0 else (done[m][0] + o[done[m][2]][0], done[m][1] + o[done[m][2]][1])
                con(px + [(e[0], -1)], -kx, np.inf); con(px + [(e[1], -1)], -np.inf, -kx); con(py + [(e[2], -1)], -ky, np.inf); con(py + [(e[3], -1)], -np.inf, -ky)
        ij = [(i, j, v) for i, (t, _, _) in enumerate(rows) for j, v in t]
        A = coo_matrix(([v for *_, v in ij], ([i for i, *_ in ij], [j for _, j, _ in ij])), shape=(len(rows), nv)).tocsr()
        lim = max(0.5, (budget - (time.time() - t0)) / (nstep - it))
        r = milp(np.array(c), constraints=LinearConstraint(A, [a for _, a, _ in rows], [b for *_, b in rows]), bounds=Bounds(lb, ub), integrality=integ, options=dict(time_limit=lim, mip_rel_gap=1e-3))
        proven &= r.status == 0
        if r.x is None: return None, time.time() - t0, False
        for m in grp: done[m] = (r.x[X[m]], r.x[Y[m]], int(np.argmax([r.x[z] for z in Z[m]])))
    return [done[m] for m in range(N)], time.time() - t0, proven
def wire(prob, rows):
    _, _, _, wt, pins, _ = prob; box = {}
    for m, dx, dy, k in pins:
        if m >= 0: x, y, r = rows[m]; ox, oy = [(dx, dy), (dy, -dx), (-dx, -dy), (-dy, dx)][r]; dx, dy = x + ox, y + oy
        b = box.setdefault(k, [dx, dx, dy, dy]); b[0] = min(b[0], dx); b[1] = max(b[1], dx); b[2] = min(b[2], dy); b[3] = max(b[3], dy)
    return sum(wt[k] * (b[1] - b[0] + b[3] - b[2]) for k, b in box.items())
if __name__ == '__main__':                               # repeat with other orders until the time is used
    prob, budget = read(sys.argv[1]), float(sys.argv[2]); rng = np.random.default_rng(int(sys.argv[3])); t0 = time.time(); best = (np.inf, None); n = fail = 0
    while n == 0 or time.time() - t0 < budget:
        rows, _, _ = solve(prob, max(1, budget - (time.time() - t0)), 3 + n % 2, rng if n else None); n += 1; fail += rows is None
        if rows and wire(prob, rows) < best[0]: best = (wire(prob, rows), rows)
    print(json.dumps(dict(seconds=time.time() - t0, tries=n, dead_ends=fail)), file=sys.stderr)
    if best[1]: print('\n'.join('%.5f %.5f %d' % r for r in best[1]))
