"""2-layer layouts for the analog and ADC blocks (JLCPCB standard rules): optimised placement (placer.cpp), then grid routing.
Run under KiCad's Python: python3 autolay.py <net dir> <out dir> <BLOCK>...   Parts and tracks on top, ground plane on the bottom."""
import sys, os, json, math, heapq, subprocess, pcbnew, xml.etree.ElementTree as ET
from blocklayout import Layout, F, B, MM, V, OX, OY
from layout_cfg import CFG
if any(n in ' '.join(sys.argv) for n in ('RF_WIFI', 'RF_BLE', 'RF_ZIG', 'RF_LORA', 'RF_FSK', 'RF_UWB', 'RF_NFC', 'RF_GNSS', 'RF_CELL')): import wl_cfg; CFG.update(wl_cfg.CFG)
SUP = ('VDDA', 'VDDD', 'VDD_ISO', 'VDD', 'VDDQ', 'VTT', 'VIN', 'VOUT', 'VM', 'VBAT', 'VPOS', 'VNEG', 'VPOE', 'VLED')          # supply nets
if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gap')): sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gap')); import gap_cfg; CFG.update(gap_cfg.CFG)
HERE = os.path.dirname(os.path.abspath(__file__)); mm = pcbnew.ToMM
FPX = os.environ.get('CHINMAY_FP', '')
class L2(Layout):
    novip = True; viagap = True
    def place(self, ref, x, y, a=0, **k):
        lib = self.comps[ref].findtext('footprint').split(':')[0]
        return super().place(ref, x, y, a, fpdir=FPX if lib == 'Chinmay_Footprints' else '/usr/share/kicad/footprints')
    def refs2(self, size=0.8, th=0.15):
        """reference texts: close to their own part and never closer to a neighbour"""
        q4 = lambda o: (mm(o.GetLeft()) - OX, mm(o.GetTop()) - OY, mm(o.GetRight()) - OX, mm(o.GetBottom()) - OY); obs = []
        for f in self.b.GetFootprints():
            obs += [q4(p.GetBoundingBox()) for p in f.Pads()] + [q4(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS and not isinstance(g, pcbnew.PCB_TEXT)]
        obs += [q4(g.GetBoundingBox()) for g in self.b.GetDrawings() if isinstance(g, pcbnew.PCB_TEXT)]
        for v in self.b.GetTracks():
            if isinstance(v, pcbnew.PCB_VIA): c = v.GetPosition(); obs.append((mm(c.x) - OX - .3, mm(c.y) - OY - .3, mm(c.x) - OX + .3, mm(c.y) - OY + .3))
        BX = {r: q4(f.GetCourtyard(F).BBox()) for r, f in self.fp.items()}; gap = lambda b, x, y: math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))
        for ref, f in sorted(self.fp.items(), key=lambda kv: (BX[kv[0]][2] - BX[kv[0]][0]) * (BX[kv[0]][3] - BX[kv[0]][1])):
            t = f.Reference(); t.SetTextSize(V(size, size)); t.SetTextThickness(MM(th)); t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True); f.Value().SetVisible(False); t.SetKeepUpright(True); t.SetTextAngleDegrees(0)
            b = BX[ref]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; w = len(ref) * size * .95 / 2 + .2; q = size / 2 + .2; best = None
            for i in range(-60, 61):
                for j in range(-60, 61):
                    x, y = cx + i * .1, cy + j * .1; own = gap(b, x, y)
                    if own > 1.5 or x - w < .1 or y - q < .1 or x + w > self.x1 - .1 or y + q > self.y1 - .1: continue
                    r = (x - w, y - q, x + w, y + q)
                    if any(r[0] < o[2] and r[2] > o[0] and r[1] < o[3] and r[3] > o[1] for o in obs): continue
                    near = min((gap(z, x, y) for k, z in BX.items() if k != ref), default=9); inside = own == 0
                    sc = own * 1.5 + .25 * (abs(x - cx) + abs(y - cy)) + (0 if inside else 6 * max(0, own + .35 - near))
                    if best is None or sc < best[0]: best = (sc, x, y, r)
            if best: t.SetPosition(V(OX + best[1], OY + best[2])); obs.append(best[3])
            else: print('no room for ref', ref); t.SetLayer(pcbnew.F_Fab)
    def rnet(self, name, terms, w, vd=0.6, viacost=400, bcost=2.0, noB=False):
        """connect all terminals (x, y) of a net; each new branch may join any point already routed"""
        nm = name; s, W, H = self.s, self.W, self.H; net = self.nets[nm]
        cell = lambda p: (int(round((p[0] - self.x0) / s)), int(round((p[1] - self.y0) / s)))
        xy = lambda n: (round(self.x0 + n[0] * s, 3), round(self.y0 + n[1] * s, 3))
        left = list(range(1, len(terms))); tree = {(*cell(terms[0]), F): terms[0]}; bad = 0; ln = 0; nv = 0
        while left:
            zones = [z for z in self.b.Zones() if z.GetNetname() != 'GND' and not z.GetIsRuleArea()]
            T, VV = self._maps(w, vd, zones); own = set(); have = set()
            for f in self.fp.values():
                for p in f.Pads():
                    if p.GetNetname() == nm:
                        c, r = p.GetBoundingBox(), vd / 2 + 0.05; x1, x2, y1, y2 = [mm(k) for k in (c.GetLeft(), c.GetRight(), c.GetTop(), c.GetBottom())]
                        for j in range(int((y1 - r - OY - self.y0) / s), int((y2 + r - OY - self.y0) / s) + 2):
                            for i in range(int((x1 - r - OX - self.x0) / s), int((x2 + r - OX - self.x0) / s) + 2): own.add((i, j))
            for t in self.b.GetTracks():
                if not isinstance(t, pcbnew.PCB_VIA): continue
                c = cell((mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY)); own |= {(c[0] + i, c[1] + j) for i in range(-9, 10) for j in range(-9, 10) if math.hypot(i, j) * s < .85}
                if t.GetNetname() == nm: have.add(c)
            own -= have
            goal = {(*cell(terms[k]), F): k for k in left}; gl = list(goal)
            h = (lambda i, j: min(10 * max(abs(i - g[0]), abs(j - g[1])) + 4 * min(abs(i - g[0]), abs(j - g[1])) for g in gl)) if len(gl) < 7 else (lambda i, j: 0)
            okT = lambda i, j, L: 0 <= i < W and 0 <= j < H and T[L].get(j * W + i, nm) == nm
            dist = {(n, -1): 0 for n in tree}; prev = {}; pq = [(h(n[0], n[1]), 0, n, -1) for n in tree]; heapq.heapify(pq)
            D = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]; end = None
            while pq:
                f, g, n, d0 = heapq.heappop(pq)
                if g > dist.get((n, d0), 1e18): continue
                if n in goal: end = (n, d0); break
                i, j, L = n; m = 1 if L == F else bcost
                for d, (dx, dy, c) in enumerate(D):
                    if d0 >= 0 and dx * D[d0][0] + dy * D[d0][1] <= 0 and d != d0: continue
                    q = (i + dx, j + dy, L)
                    if not okT(*q): continue
                    ng = g + c * m + (0 if d0 in (-1, d) else 6)
                    if ng < dist.get((q, d), 1e18): dist[(q, d)] = ng; prev[(q, d)] = (n, d0); heapq.heappush(pq, (ng + h(q[0], q[1]), ng, q, d))
                q = (i, j, B if L == F else F)
                if not noB and VV.get(j * W + i, nm) == nm and okT(*q) and (i, j) not in own:
                    ng = g + viacost
                    if ng < dist.get((q, -1), 1e18): dist[(q, -1)] = ng; prev[(q, -1)] = (n, d0); heapq.heappush(pq, (ng + h(i, j), ng, q, -1))
            if end is None: bad += len(left); break
            path = [end]
            while path[-1] in prev: path.append(prev[path[-1]])
            path = [p[0] for p in reversed(path)]; k = goal[end[0]]; ln += dist[end] / 100
            P = lambda n: tree.get(n) if n == path[0] and tree.get(n) else terms[k] if n == path[-1] else xy(n)
            seg = [P(path[0])]
            for u, v in zip(path, path[1:]):
                if u[2] != v[2]:
                    seg[-1] = xy(u) if u != path[0] else seg[-1]
                    if u == path[0] and seg[0] != xy(u): seg.append(xy(u))
                    self._poly(nm, seg, w, u[2]); nv += 1
                    if u[:2] not in have: self.via(nm, *xy(u), d=vd)
                    seg = [xy(v)]
                else: seg.append(P(v))
            self._poly(nm, seg, w, path[-1][2])
            for n in path: tree.setdefault(n, None)
            for n in list(tree):
                if tree[n] is None: tree[n] = xy(n)
            tree[end[0]] = terms[k]; left.remove(k)
        return bad, nv, ln

def geom(xml):
    """courtyard boxes for the four rotations and pad positions"""
    L = L2(xml, (0, 0, 1, 1)); G = {}
    for r in L.comps:
        f = L.place(r, 0, 0); G[r] = dict(b=[], p=[(p.GetNumber(), p.GetNetname(), mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY) for p in f.Pads() if p.GetNumber() and p.IsOnCopperLayer()])
        for a in range(4):
            f.SetOrientationDegrees(90 * a); c = f.GetCourtyard(F).BBox(); G[r]['b'].append([mm(c.GetLeft()) - OX, mm(c.GetTop()) - OY, mm(c.GetRight()) - OX, mm(c.GetBottom()) - OY])
    return G, L

def place(G, cfg, nets, seed, iters, sub):
    refs = [r for r in G if r not in cfg.get('late', ())]; idx = {r: i for i, r in enumerate(refs)}; nn = [n for n in nets if n != 'GND']; ni = {n: i for i, n in enumerate(nn)}; fx = cfg.get('fixed', {})
    o = [f'{seed} {iters} {cfg.get("gap", .7)} {cfg.get("aspect", .75)}', str(len(refs))]
    for r in refs:
        g = G[r]; x, y, a = fx.get(r, (0, 0, 0)); o.append(f'{int(r in fx)} {x} {y} {a // 90} {len(g["p"])}'); o += [' '.join('%.3f' % k for k in b) for b in g['b']]; o += [f'{ni.get(n, -1)} {x:.3f} {y:.3f}' for _, n, x, y in g['p']]
    hot = set()
    for r in refs:
        if r[0] == 'U':
            for num, n, *_ in G[r]['p']:
                if sub(n) not in cfg['L'] + cfg['R'] and n not in cfg.get('cold', ()): hot.add(n)
    o.append(str(len(nn)))
    for n in nn: s = sub(n); w = cfg.get('w', {}).get(s, 2.2 if n in hot else 1); o.append(f'{w * (.35 if n in SUP else 1)} {1 if s in cfg["L"] else 2 if s in cfg["R"] else 0}')
    pr = []
    for a, pa, b, pb, w in cfg.get('pairs', []):
        ia = [k for k, p in enumerate(G[a]['p']) if p[0] == str(pa)][0]; ib = [k for k, p in enumerate(G[b]['p']) if p[0] == str(pb)][0]; pr.append(f'{idx[a]} {ia} {idx[b]} {ib} {w}')
    o += [str(len(pr))] + pr; ko = cfg.get('keep', []); o += [str(len(ko))] + [' '.join(map(str, k)) for k in ko]
    return subprocess.Popen([HERE + '/placer'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True), '\n'.join(o), refs

def build(xml, out, cfg, pl, G, order, final=False):
    c = cfg; pfx = c['prefix']; bb = [1e9, 1e9, -1e9, -1e9]
    for r, (x, y, a) in pl.items():
        b = G[r]['b'][a // 90]; bb = [min(bb[0], x + b[0]), min(bb[1], y + b[1]), max(bb[2], x + b[2]), max(bb[3], y + b[3])]
    for k in c.get('keep', []): bb = [min(bb[0], k[0]), min(bb[1], k[1]), max(bb[2], k[2]), max(bb[3], k[3])]
    lab = lambda n: c.get('names', {}).get(n, n.replace(pfx, '')); tw = lambda s: len(s) * .78 + .3
    SL = [n for n in c['L'] if n not in c.get('pour', ()) and not (c.get('iso') and n == 'GND_ISO')]; SR = [n for n in c['R'] if n not in c.get('pour', ())]
    ml = max([tw(lab(n)) for n in SL] + [.3]) + .5; mr = max([tw(lab(n)) for n in SR] + [.3]) + .5; PI = c.get('pitch', 1.8); need = max(len(SL), len(SR)) * (PI + .1) + .6; hh = bb[3] - bb[1]
    if hh < need: bb[1] -= (need - hh) / 2; bb[3] += (need - hh) / 2
    sh = lambda v: math.ceil(v * (2 if c.get('fixed') and 'clr' in c else 4)) / (2 if c.get('fixed') and 'clr' in c else 4)
    dx, dy = sh(ml - bb[0]), sh(.7 - bb[1]); E = [0, 0, round(bb[2] + dx + mr, 2), round(bb[3] + dy + .7, 2)]
    K = L2
    if 'late' in c: from rflay import RF as K
    L = K(xml, (0, 0, E[2], E[3]), prefix=pfx); full = lambda n: n if n in L.nets else '/' + (n if '/' + n in L.nets else pfx + n)
    for r, (x, y, a) in pl.items(): L.place(r, x + dx, y + dy, a)
    terms = {}
    for r in L.fp:
        for p in L.fp[r].Pads():
            if p.GetNumber() and p.IsOnCopperLayer() and p.GetNetname() and p.GetNetname() != 'GND': terms.setdefault(p.GetNetname(), []).append((mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY))
    iso = c.get('iso'); GI = 'GND_ISO' if iso else None
    if iso: L.keep += [(iso[0] + dx, 0, iso[1] + dx, E[3], 'all')]; terms.pop(GI, None)
    for f in L.fp.values():                          # plain holes (sound ports, locating pins)
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: q = p.GetPosition(); h = mm(p.GetDrillSize().x) / 2 + .25; L.keep.append((mm(q.x) - OX - h, mm(q.y) - OY - h, mm(q.x) - OX + h, mm(q.y) - OY + h, 'all'))
    if 'hook' in c: c['hook'](L, terms, full, dx, dy, E)
    if c.get('edge'): L.keep += [(0, 0, E[2], c['edge'], 'all'), (0, E[3] - c['edge'], E[2], E[3], 'all')]
    if 'court' in c:
        L.keep += [(0, 0, E[2], .45, 'all'), (0, E[3] - .5, E[2], E[3], 'all')]
        for f in L.fp.values():
            for z in f.Zones():
                if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                    q = z.GetBoundingBox(); L.keep.append((max(0, mm(q.GetLeft()) - OX - c.get('kinf', .2)), max(0, mm(q.GetTop()) - OY - c.get('kinf', .2)), min(E[2], mm(q.GetRight()) - OX + c.get('kinf', .2)), min(E[3], mm(q.GetBottom()) - OY + c.get('kinf', .2)), 'all')); L.keep.append((max(0, mm(q.GetLeft()) - OX - .35), max(0, mm(q.GetTop()) - OY - .35), min(E[2], mm(q.GetRight()) - OX + .35), min(E[3], mm(q.GetBottom()) - OY + .35), 'v'))
    ends = []
    for side, S in ((0, SL), (1, SR)):
        S = [(min(terms[full(n)], key=lambda q: q[0] if side == 0 else -q[0])[1], n) for n in S]; S.sort(); lo, hi = 1.45, E[3] - (.8 if c.get('edge') else .5); Y = [min(max(y, lo), hi) for y, _ in S]
        for _ in range(200 if PI == 1.8 else 3000):
            for i in range(len(Y) - 1):
                d = PI - (Y[i + 1] - Y[i])
                if d > 0: Y[i] -= d / 2; Y[i + 1] += d / 2
            Y = [min(max(y, lo), hi) for y in Y]
        for y, (_, n) in zip(Y, S):
            y = round(y, 1); w = c.get('width', {}).get(n, c.get('pw', .4) if n in SUP else .25); x = round(.05 + w / 2, 3); x = x if side == 0 else round(E[2] - x, 3); xi = round(ml - .1, 1) if side == 0 else round(E[2] - mr + .1, 1); ends.append((n, x, y, side)); L.track(full(n), [(x, y), (xi, y)], w); terms[full(n)].append((xi, y))
    dup = []
    if 'court' in c:
        for r in L.fp:
            if r == 'U1' or 'late' in c and r in c['late']: continue
            k = {}
            for p in L.fp[r].Pads():
                if p.GetNetname() == 'GND' and p.GetNumber():
                    k[p.GetNumber()] = k.get(p.GetNumber(), 0) + 1
                    if k[p.GetNumber()] > 1: dup.append((p, p.GetNumber())); p.SetNumber(f'{p.GetNumber()}~{k[p.GetNumber()]}')
    gp = [(r, p.GetNumber()) for r in L.fp for p in L.fp[r].Pads() if p.GetNetname() == 'GND' and (r, p.GetNumber()) not in c.get('noviapads', ())]
    seen = set(); gp = [g for g in gp if not (g in seen or seen.add(g))]
    gi = sorted({(r, p.GetNumber()) for r in L.fp for p in L.fp[r].Pads() if p.GetNetname() == GI}) if iso else []
    def gv():
        L.gnd_vias(gp, w=c.get('pw', .4)); L.gnd_vias(gi, net='GND_ISO') if gi else None
        for (r, k), m in c.get('gvias', {}).items():
            for _ in range(m - 1): L.gnd_vias([(r, k)], w=.8, reach=2.8)
    if order % 2 == 0: gv()
    hot = c.get('first', []); wd = c.get('width', {})
    def span(n): t = terms[n]; return max(p[0] for p in t) - min(p[0] for p in t) + max(p[1] for p in t) - min(p[1] for p in t)
    fr = c.get('_front', []); fail = []; ks = sorted((n for n in terms if len(terms[n]) > 1), key=lambda n: (fr.index(n) if n in fr else 99, full(hot[0]) != n if hot else 0, -max([wd[k] for k in wd if full(k) == n] + [0]) if c.get('wide_first') else 0, n in SUP and order < 4, span(n) * (1 if order in (0, 1, 4) else (1 + .4 * math.sin(order * 7 + len(n))))))
    bad = nv = 0; ln = 0
    for n in ks:
        if n in c.get('_skip', set()): continue
        w = next((wd[k] for k in wd if full(k) == n), c.get('pw', .4) if n in SUP else .25); b1, v1, l1 = L.rnet(n, terms[n], w, noB=bool(c.get('wide_first')) and w >= .8)
        if b1 and w > .25: pass
        bad += b1; nv += v1; ln += l1; fail += [n] if b1 else []
        if b1 and final: print('  unrouted', n, b1)
    if order % 2: gv()
    for p, k in dup: p.SetNumber(k)
    g = sum(1 for t in L.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() in ('GND', 'GND_ISO'))
    miss = max(0, len(gp) + len(gi) - g) if not c.get('gshare') else 0
    if final:
        xl = iso[1] + dx if iso else 0; L.zone('GND', [(xl, 0), (E[2], 0), (E[2], E[3]), (xl, E[3])], layer=B, prio=0, solid=False)
        if iso: xr = iso[0] + dx; L.zone('GND_ISO', [(0, 0), (xr, 0), (xr, E[3]), (0, E[3])], layer=B, prio=0, solid=False); L.text('GND_ISO', 3.6, E[3] - .8, 1.0, .15); L.text('GND', E[2] - 1.8, E[3] - .8, 1.0, .15)
        for n, x, y, side in ends:
            s = lab(n); L.text(s, .15 + tw(s) / 2 if side == 0 else E[2] - .15 - tw(s) / 2, y - .75, .8, .15)
        for s, x, y in c.get('text', []): L.text(s, x + dx, y + dy, 1.0, .15)
        L.refs2()
        for i, (n, rs) in enumerate(c.get('zones', [])):      # copper for real current: the box around the named pads of one net
            q = [p.GetBoundingBox() for r in rs for p in L.fp[r].Pads() if p.GetNetname() == full(n)]; e = .15
            x0, y0, x1, y1 = min(mm(b.GetLeft()) for b in q) - OX - e, min(mm(b.GetTop()) for b in q) - OY - e, max(mm(b.GetRight()) for b in q) - OX + e, max(mm(b.GetBottom()) for b in q) - OY + e
            L.zone(full(n), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], prio=5 + i)
        if 'post' in c: c['post'](L, dx, dy, E)
        L.fill(); pcbnew.SaveBoard(out, L.b)
        json.dump(dict(w=E[2], h=E[3], vias=nv, bad=bad), open(out[:-10] + '.json', 'w'))
    return bad * 100 + miss * 60 + nv * 4 + ln, bad, nv, ln, miss, fail

def run(name, nd, od, seeds=8, iters=600000, top=3):
    cfg = CFG[name]; L2.CLR = cfg.get('clr', .2); xml = f'{nd}/{name}.xml'; G, L0 = geom(xml)
    for r, q in cfg.get('court', {}).items(): G[r]['b'] = [list(q)] * 4
    nets = list(L0.nets); sub = lambda n: n.lstrip('/')
    cfg = {**cfg, 'L': [n if n in nets or '/' + n in nets else cfg['prefix'] + n for n in cfg['L']], 'R': [n if n in nets or '/' + n in nets else cfg['prefix'] + n for n in cfg['R']]}
    for n in cfg['L'] + cfg['R']: assert n in nets or '/' + n in nets, (name, n, nets)
    res = []; OV = []; fx = cfg.get('fixed', {}); J = [] if set(G) <= set(fx) else [place(G, cfg, nets, 11 * s + 1 + int(os.environ.get('SEED0', 0)), iters, sub) for s in range(seeds)]
    for p, i, refs in J:
        o = p.communicate(i)[0].split('\n'); c, x, ov = map(float, o[0].split())
        OV.append(ov)
        if ov < 1e-6: res.append((c, int(x), {r: (float(a), float(b), int(k)) for r, (a, b, k) in zip(refs, (l.split() for l in o[1:] if l))}))
    if not J: res = [(0, 0, dict(fx))]
    res.sort(key=lambda t: t[0]); best = None
    if not res: print(name, 'NO LEGAL PLACEMENT, smallest overlap', min(OV)); return
    retry = int(os.environ.get('RETRY', 0))                # nets that failed go first in the next try
    for c, x, pl in res[:top]:
        front = []
        for k in range(retry or 6):
            order = (1, 0, 3, 2)[k % 4] if retry else k; cf = {**cfg, '_front': list(front)} if retry else cfg
            q = build(xml, None, cf, pl, G, order); q0 = q[0] + c * .15
            if best is None or q0 < best[0]: best = (q0, q, pl, order, x); cfg['_front'] = list(front)
            if q[1] == 0 and q[4] == 0 and (retry or order >= 1 or cfg.get('wide_first')): break
            if retry: front = q[5] + [n for n in front if n not in q[5]]
        if retry and best[1][1] == 0 and best[1][4] == 0: break
    q0, q, pl, order, x = best; out = f'{od}/{name}.kicad_pcb'; build(xml, out, cfg, pl, G, order, True)
    print(f'{name}: unrouted {q[1]}, signal vias {q[2]}, length {q[3]:.0f} mm, missing gnd vias {q[4]}, crossings {x}', json.load(open(f'{od}/{name}.json')), flush=True)
if __name__ == '__main__':
    kw = {}
    if os.environ.get('SEEDS'): kw = dict(seeds=int(os.environ['SEEDS']), iters=int(os.environ.get('ITERS', 600000)), top=int(os.environ.get('TOP', 3)))
    for n in sys.argv[3:]: run(n, sys.argv[1], sys.argv[2], **kw)
