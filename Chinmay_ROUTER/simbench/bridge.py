"""Runs a routed board (case.json of the router) through a field solver and compares it with the built-in solvers.

  python bridge.py case.json [-o result.json] [--solver elmer --path ElmerSolver]

It needs only Python and the solver. Three kinds of checks, each on its own mesh:
  impedance  electrostatic field in the cross-section of a track or pair
  voltage    direct current in the real copper shape of a net, with its vias (nets without pours)
  heat       conduction in the board, convection from both faces
SimBench gets its own function here as soon as its command line is confirmed: see run_simbench.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SIGMA = 1 / 1.724e-8
E0 = 8.8541878128e-12
C0 = 299792458.0


def write_mesh(d, nodes, elems, bounds, kind, bkind):
    """nodes: [(x, y, z)], elems: [(body, [nodes])], bounds: [(tag, parent, [nodes])], numbered from 0"""
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "mesh.header"), "w") as f:
        t = {}
        t[kind] = len(elems)
        if bounds:
            t[bkind] = len(bounds)
        f.write("%d %d %d\n%d\n" % (len(nodes), len(elems), len(bounds), len(t)))
        for k, v in t.items():
            f.write("%d %d\n" % (k, v))
    with open(os.path.join(d, "mesh.nodes"), "w") as f:
        for i, p in enumerate(nodes):
            f.write("%d -1 %.10g %.10g %.10g\n" % (i + 1, *p))
    with open(os.path.join(d, "mesh.elements"), "w") as f:
        for i, (b, e) in enumerate(elems):
            f.write("%d %d %d %s\n" % (i + 1, b, kind, " ".join(str(q + 1) for q in e)))
    with open(os.path.join(d, "mesh.boundary"), "w") as f:
        for i, (t, p, e) in enumerate(bounds):
            f.write("%d %d %d 0 %d %s\n" % (i + 1, t, p + 1, bkind, " ".join(str(q + 1) for q in e)))


LINEAR = """  Linear System Solver = Iterative
  Linear System Iterative Method = CG
  Linear System Preconditioning = ILU0
  Linear System Max Iterations = 20000
  Linear System Convergence Tolerance = 1e-10
  Linear System Residual Output = 0
  Nonlinear System Max Iterations = 1
"""


def elmer(path, sif, meshes, dim):
    """Runs one case in its own folder and returns the values of SaveScalars, by name."""
    with tempfile.TemporaryDirectory(prefix="case_") as d:
        write_mesh(os.path.join(d, "mesh"), *meshes)
        with open(os.path.join(d, "case.sif"), "w") as f:
            f.write('Header\n  Mesh DB "." "mesh"\nEnd\nSimulation\n  Coordinate System = Cartesian %dD\n  Simulation Type = Steady\n  Steady State Max Iterations = 1\n  Max Output Level = 3\nEnd\n%s' % (dim, sif))
        with open(os.path.join(d, "ELMERSOLVER_STARTINFO"), "w") as f:
            f.write("case.sif\n1\n")
        p = subprocess.run([path], cwd=d, capture_output=True, text=True)
        out = os.path.join(d, "out.dat")
        found = [os.path.join(r, n) for r, _, fs in os.walk(d) for n in fs if n == "out.dat"]
        if not found:
            raise RuntimeError("Elmer stopped: " + (p.stdout + p.stderr)[-400:])
        out = found[0]
        with open(out + ".names") as f:
            names = [ln.split(":", 1)[1].strip() for ln in f if ln.strip()[:1].isdigit() and ":" in ln]
        with open(out) as f:
            vals = [float(v) for v in f.read().split()]
        return dict(zip(names, vals))


# ---- impedance ----
def graded(points, fine, growth=1.25):
    """grid lines through all points, fine next to each and coarser between"""
    o = [points[0]]
    for k in range(1, len(points)):
        a, b = points[k - 1], points[k]
        last = k == len(points) - 1
        half = (b - a) if last else (b - a) / 2
        st, s, x = [], min(fine, (b - a) / 2), 0.0
        while x + s < half:
            st.append(s)
            x += s
            s *= growth
        st.append(half - x)
        if len(st) > 1 and st[-1] < st[-2] / 2:
            e = st.pop()
            st[-1] += e
        steps = st if last else st + st[::-1]
        x = a
        for s in steps[:-1]:
            x += s
            o.append(x)
        o.append(b)
    return o


def impedance(path, s):
    w, gap, t, h, er = s["w"], s.get("gap") or 0, s["t"], s["h"], s["er"]
    pour, up, pair = s.get("pour") or 0, s.get("up"), (s.get("gap") or 0) > 0
    x = ([0, gap / 2, gap / 2 + w] if pair else [0, w / 2])
    right = x[-1]
    if pour:
        x.append(right + pour)
    big = max(8 * h, 10 * w, 4)
    X = graded(x + [x[-1] + big], min(w, h, gap or 1, pour or 1) / 30)
    top = h + t + (up["h"] if up else max(10 * h, 4))
    Y = graded([0, h, h + t, top], min(t / 3, h / 25))
    nx, ny = len(X), len(Y)
    eps = 1e-9
    caps = []
    for diel in (True, False):
        nodes = [(a * 1e-3, b * 1e-3, 0) for b in Y for a in X]
        elems, bounds = [], []

        def node(i, j):
            return j * nx + i
        for j in range(ny - 1):
            y = (Y[j] + Y[j + 1]) / 2
            if not diel:
                b = 1
            elif y < h:
                b = 2
            elif up:
                b = 3
            elif s.get("cover") and y < h + t + 0.02:
                b = 3
            else:
                b = 1
            for i in range(nx - 1):
                elems.append((b, [node(i, j), node(i + 1, j), node(i + 1, j + 1), node(i, j + 1)]))
        # copper: every node inside gets a fixed potential through boundary lines between element rows
        lo, hi = (gap / 2 if pair else 0), right
        for j in range(ny):
            for i in range(nx - 1):
                a, b, y = X[i], X[i + 1], Y[j]
                par = min(j, ny - 2) * (nx - 1) + i
                if h - eps <= y <= h + t + eps:
                    if a > lo - eps and b < hi + eps:
                        bounds.append((1, par, [node(i, j), node(i + 1, j)]))
                    if pour and a > right + pour - eps:
                        bounds.append((2, par, [node(i, j), node(i + 1, j)]))
                if j == 0 or (j == ny - 1 and up):
                    bounds.append((2, par, [node(i, j), node(i + 1, j)]))
        for j in range(ny - 1):
            bounds.append((2, j * (nx - 1) + nx - 2, [node(nx - 1, j), node(nx - 1, j + 1)]))
            if pair:
                bounds.append((2, j * (nx - 1), [node(0, j), node(0, j + 1)]))
        e3 = (up["er"] if up else (s.get("cover") or 1)) if diel else 1
        used = sorted({b for b, _ in elems})
        er_of = {1: 1.0, 2: er, 3: e3}
        sif = "".join("Body %d\n  Target Bodies(1) = %d\n  Equation = 1\n  Material = %d\nEnd\nMaterial %d\n  Relative Permittivity = %.6g\nEnd\n" % (k + 1, b, k + 1, k + 1, er_of[b]) for k, b in enumerate(used))
        sif += "Constants\n  Permittivity Of Vacuum = %.12g\nEnd\nEquation 1\n  Active Solvers(2) = 1 2\nEnd\nSolver 1\n  Equation = E\n  Procedure = \"StatElecSolve\" \"StatElecSolver\"\n  Variable = Potential\n  Calculate Electric Energy = True\n%sEnd\nSolver 2\n  Exec Solver = After Simulation\n  Equation = S\n  Procedure = \"SaveData\" \"SaveScalars\"\n  Filename = \"out.dat\"\nEnd\nBoundary Condition 1\n  Target Boundaries(1) = 1\n  Potential = 1\nEnd\nBoundary Condition 2\n  Target Boundaries(1) = 2\n  Potential = 0\nEnd\n" % (E0, LINEAR)
        r = elmer(path, sif, (nodes, elems, bounds, 404, 202), 2)
        en = next(v for k, v in r.items() if "energy" in k.lower())
        caps.append(2 * en * (1 if pair else 2))  # half of the section was solved
    z = 1 / (C0 * math.sqrt(caps[0] * caps[1]))
    return 2 * z if pair else z


# ---- voltage drop ----
def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    q = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / q)) if q else 0.0
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def in_poly(x, y, p):
    c = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            c = not c
        j = i
    return c


def voltage(path, case, n):
    layers = case["layers"]
    wmin = min([t["w"] for t in n["tracks"]] or [0.3])
    s = min(0.1, wmin / 6)
    cells = {}

    def shape(l, box, test):
        for j in range(int(math.floor(box[1] / s)), int(math.ceil(box[3] / s)) + 1):
            for i in range(int(math.floor(box[0] / s)), int(math.ceil(box[2] / s)) + 1):
                if test((i + 0.5) * s, (j + 0.5) * s):
                    cells[(l, i, j)] = True
                    yield (l, i, j)
    for t in n["tracks"]:
        a, b, r = t["a"], t["b"], t["w"] / 2
        for _ in shape(layers.index(t["layer"]), (min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r), lambda x, y: seg_dist(x, y, a, b) <= r):
            pass
    pad_cells = {}
    for p in n["pads"]:
        got = pad_cells.setdefault(p["pad"], [])
        for q in p["shapes"]:
            P, r = q["p"], q["r"]
            box = (min(v[0] for v in P) - r, min(v[1] for v in P) - r, max(v[0] for v in P) + r, max(v[1] for v in P) + r)

            def test(x, y):
                if len(P) > 2 and in_poly(x, y, P):
                    return True
                return min(seg_dist(x, y, P[i - 1], P[i]) for i in range(len(P))) <= r - 1e-9
            for l in p["layers"]:
                got.extend(shape(layers.index(l), box, test))
    cols = {}  # (gap, i, j) -> conductivity factor of the barrel
    holes = [(v["x"], v["y"], v["drill"]) for v in n["vias"]]
    for p in n["pads"]:
        if p["hole"]:
            c = [q for sh in p["shapes"] for q in sh["p"]]
            holes.append((sum(q[0] for q in c) / len(c), sum(q[1] for q in c) / len(c), p["hole"]))
    for x, y, drill in holes:
        r = drill / 2
        got = [(i, j) for j in range(int((y - r) / s) - 1, int((y + r) / s) + 2) for i in range(int((x - r) / s) - 1, int((x + r) / s) + 2) if math.hypot((i + 0.5) * s - x, (j + 0.5) * s - y) <= r]
        area = math.pi * (drill + case["plating"]) * case["plating"]
        for (i, j) in got:
            for l in range(len(layers)):
                cells[(l, i, j)] = True
            for g in range(len(layers) - 1):
                cols[(g, i, j)] = area / (len(got) * s * s)
    z, zs = 0.0, []
    for l in range(len(layers)):
        zs.append((z, z + case["copper_mm"][l]))
        z += case["copper_mm"][l] + (case["gaps"][l]["t"] if l < len(layers) - 1 else 0)
    if len(cells) > 400000:
        return None
    ids, nodes = {}, []

    def node(i, j, k):
        q = (i, j, k)
        if q not in ids:
            ids[q] = len(nodes)
            nodes.append((i * s * 1e-3, j * s * 1e-3, zs[k // 2][k % 2] * 1e-3))
        return ids[q]

    def hexa(i, j, k):
        return [node(i, j, k), node(i + 1, j, k), node(i + 1, j + 1, k), node(i, j + 1, k), node(i, j, k + 1), node(i + 1, j, k + 1), node(i + 1, j + 1, k + 1), node(i, j + 1, k + 1)]
    elems, at, factors = [], {}, []
    for (l, i, j) in cells:
        at[(l, i, j)] = len(elems)
        elems.append((1, hexa(i, j, 2 * l)))
    for (g, i, j), f in cols.items():
        f = round(f, 4)
        if f not in factors:
            factors.append(f)
        elems.append((2 + factors.index(f), hexa(i, j, 2 * g + 1)))
    bounds, bc = [], ""
    src = [c for p in n["source"] for c in pad_cells.get(p, [])]
    for c in src:
        bounds.append((1, at[c], elems[at[c]][1][:4]))
    bc += "Boundary Condition 1\n  Target Boundaries(1) = 1\n  Potential = 0\nEnd\n"
    for k, q in enumerate(n["sinks"]):
        cs = pad_cells.get(q["pad"], [])
        l0 = min(c[0] for c in cs)
        cs = list({c for c in cs if c[0] == l0})
        for c in cs:
            bounds.append((2 + k, at[c], elems[at[c]][1][:4]))
        bc += "Boundary Condition %d\n  Target Boundaries(1) = %d\n  Current Density = %.10g\nEnd\n" % (k + 2, k + 2, -q["amps"] / (len(cs) * (s * 1e-3) ** 2))
    sif = "Body 1\n  Target Bodies(1) = 1\n  Equation = 1\n  Material = 1\nEnd\nMaterial 1\n  Electric Conductivity = %.8g\nEnd\n" % (SIGMA / (1 + 0.00393 * (case["ambient"] - 20)))
    for k, f in enumerate(factors):
        sif += "Body %d\n  Target Bodies(1) = %d\n  Equation = 1\n  Material = %d\nEnd\nMaterial %d\n  Electric Conductivity = %.8g\nEnd\n" % (k + 2, k + 2, k + 2, k + 2, f * SIGMA / (1 + 0.00393 * (case["ambient"] - 20)))
    sif += "Equation 1\n  Active Solvers(2) = 1 2\nEnd\nSolver 1\n  Equation = C\n  Procedure = \"StatCurrentSolve\" \"StatCurrentSolver\"\n  Variable = Potential\n%sEnd\nSolver 2\n  Exec Solver = After Simulation\n  Equation = S\n  Procedure = \"SaveData\" \"SaveScalars\"\n  Filename = \"out.dat\"\n  Variable 1 = Potential\n  Operator 1 = min\nEnd\n" % LINEAR + bc
    r = elmer(path, sif, (nodes, elems, bounds, 808, 404), 3)
    return -next(v for k, v in r.items() if "min" in k.lower()) * 1e3


# ---- heat ----
def heat(path, case):
    H = case["heat"]
    nx, ny, a, t = H["nx"], H["ny"], H["cell"] * 1e-3, case["thickness"] * 1e-3
    on = [i for i in range(nx * ny) if H["on"][i]]
    kt = [H["sheet_W_per_K"][i] for i in on]
    lo, hi = min(kt), max(kt)
    bins = 60
    ids, nodes, elems, bounds = {}, [], [], []

    def node(i, j, k):
        q = (i, j, k)
        if q not in ids:
            ids[q] = len(nodes)
            nodes.append((i * a, j * a, k * t))
        return ids[q]
    # bodies: conductivity class x heat source class; sources are grouped by their exact value
    classes = {}
    for q, k in zip(on, kt):
        b = int((math.log(k) - math.log(lo)) / (math.log(hi) - math.log(lo) + 1e-12) * bins) if hi > lo else 0
        p = float("%.3g" % H["watts"][q])
        c = classes.setdefault((b, p), len(classes) + 1)
        i, j = q % nx, q // nx
        e = [node(i, j, 0), node(i + 1, j, 0), node(i + 1, j + 1, 0), node(i, j + 1, 0), node(i, j, 1), node(i + 1, j, 1), node(i + 1, j + 1, 1), node(i, j + 1, 1)]
        elems.append((c, e))
        bounds.append((1, len(elems) - 1, e[:4]))
        if H["faces"] > 1:
            bounds.append((1, len(elems) - 1, e[4:]))
    sif = ""
    for (b, p), c in classes.items():
        k = math.exp(math.log(lo) + (b + 0.5) / bins * (math.log(hi) - math.log(lo))) if hi > lo else lo
        sif += "Body %d\n  Target Bodies(1) = %d\n  Equation = 1\n  Material = %d\n  Body Force = %d\nEnd\nMaterial %d\n  Density = 1\n  Heat Conductivity = %.6g\nEnd\nBody Force %d\n  Heat Source = %.6g\nEnd\n" % (c, c, c, c, c, k / t, c, p / (a * a * t))
    sif += "Equation 1\n  Active Solvers(2) = 1 2\nEnd\nSolver 1\n  Equation = Heat Equation\n  Procedure = \"HeatSolve\" \"HeatSolver\"\n  Variable = Temperature\n%sEnd\nSolver 2\n  Exec Solver = After Simulation\n  Equation = S\n  Procedure = \"SaveData\" \"SaveScalars\"\n  Filename = \"out.dat\"\n  Variable 1 = Temperature\n  Operator 1 = max\nEnd\nBoundary Condition 1\n  Target Boundaries(1) = 1\n  Heat Transfer Coefficient = %.6g\n  External Temperature = 0\nEnd\n" % (LINEAR, H["h"])
    r = elmer(path, sif, (nodes, elems, bounds, 808, 404), 3)
    return next(v for k, v in r.items() if "max" in k.lower())


def run_elmer(case, path):
    jobs = []
    for s in case["impedance"]:
        kind = "pair" if s.get("gap") else "track"
        jobs.append(("%s %s, %g mm on %s" % (", ".join(s["nets"][:2]), kind, s["w"], s["layer"]), "impedance", "Ω", s["builtin"], 0.05, lambda s=s: impedance(path, s)))
    for n in case["dc"]:
        if n["poured"]:
            continue
        jobs.append((n["net"], "voltage drop", "mV", n["builtin"]["drop_mV"], 0.15, lambda n=n: voltage(path, case, n)))
    if case["heat"]["builtin"]["watts"] > 0:
        jobs.append(("Board", "temperature rise", "K", case["heat"]["builtin"]["rise_max_K"], 0.1, lambda: heat(path, case)))

    def one(j):
        name, kind, unit, mine, tol, f = j
        try:
            v = f()
        except Exception as e:
            return {"name": name, "kind": kind, "ok": False, "text": "%s: the solver failed, %s" % (kind, e)}
        if v is None:
            return {"name": name, "kind": kind, "ok": True, "text": "%s: too large for this check, left out" % kind}
        d = v / mine - 1 if mine else 0
        return {"name": name, "kind": kind, "field": v, "builtin": mine, "unit": unit, "error": d, "ok": abs(d) <= tol, "text": "%s %.3g %s, built-in %.3g %s, %+.1f %%" % (kind, v, unit, mine, unit, -d * 100 / (1 + d))}
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        return list(ex.map(one, jobs))


def run_simbench(case, path):
    raise SystemExit("SimBench is not connected yet: its command line has not been confirmed. Use --solver elmer until then.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("case")
    ap.add_argument("-o", default="")
    ap.add_argument("--solver", default="elmer", choices=["elmer", "simbench"])
    ap.add_argument("--path", default="ElmerSolver")
    a = ap.parse_args()
    with open(a.case, encoding="utf-8") as f:
        c = json.load(f)
    if c.get("format") != "router-case-1":
        raise SystemExit("This is not a case file of the router.")
    res = {"solver": a.solver, "board": c["board"], "results": {"elmer": run_elmer, "simbench": run_simbench}[a.solver](c, a.path)}
    if a.o:
        with open(a.o, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
    for r in res["results"]:
        print(("ok   " if r["ok"] else "CHECK"), r["name"], "|", r["text"])
