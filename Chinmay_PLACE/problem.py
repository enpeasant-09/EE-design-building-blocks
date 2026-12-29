"""Turns a board (geom.json, macros.json, plan.json) into placement problems for placer, and reads results back."""
import copy, json, math, re, subprocess, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
PLACER = os.path.join(HERE, 'placer.exe' if os.name == 'nt' else 'placer')
HALO = {'blocks': 0.6, 'parts': 0.15}        # mm kept free around every module, for tracks and vias
FILL = {'blocks': 0.75, 'parts': 0.50}       # share of the core area that the modules use
NOISY = re.compile(r'^(BUCK|FET_HBRIDGE)'); USB_LIP = 1.125      # the USB-C shell hangs over the board edge by this much
QUIET = re.compile(r'^(AFE|ADC|RF)_')

FAST = re.compile(r'RGMII|RMII|ULPI|QSPI|OCTOSPI|SDMMC|HSDIFF|HSML|SE_CLK|MDI\d|HSUSB|PCIE', re.I)    # net name or net class of a fast bus

def turn(x, y, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c     # KiCad: y points down, positive angles turn anticlockwise

def is_rail(n): return bool(re.match(r'^(\+|VIN|VBUS|VSYS|VBAT)', n))

class Board:
    def __init__(self, prj, corner=0, fill=None, label=0):
        """prj: what kicad_io.read_project returns. corner: room kept free at the ends of both edge strips, for the mounting holes. label: room for a line of text beside the connectors."""
        self.name = prj['name']; self.parts = copy.deepcopy(prj['parts']); self.macros = prj['macros']; self.blocks = prj['blocks']; self.corner = corner; self.label = label; self.fill = dict(FILL, **(fill or {}))
        for p in self.parts.values():
            for q in p['pads']:
                if q['net'].startswith('unconnected-'): q['net'] = ''
        cnt = collections.Counter(q['net'] for p in self.parts.values() for q in p['pads'])
        L = {q['net'] for p in self.parts.values() if p['ref'][0] == 'L' for q in p['pads']}
        Uu = {q['net'] for p in self.parts.values() if p['ref'][0] == 'U' for q in p['pads']}
        Y = {q['net'] for p in self.parts.values() if p['ref'][0] == 'Y' for q in p['pads']}
        def w(n):
            if not n or n == 'GND' or cnt[n] < 2: return 0
            if is_rail(n): return 0.3
            if n in L & Uu: return 3.0
            if n in Y or FAST.search(n) or FAST.search(prj.get('classes', {}).get(n, '')): return 2.0
            return 1.0
        self.weight = {n: w(n) for n in cnt}
        # every bypass capacitor belongs to one supply pin of a chip in its own block
        self.bypass = []; used = collections.Counter()
        for p in self.parts.values():
            if p['ref'][0] != 'C': continue
            nets = {q['net'] for q in p['pads']}
            for n in nets - {'GND', ''}:
                if 'GND' not in nets or not is_rail(n): continue
                c = [(u['ref'], i) for u in self.parts.values() if u['ref'][0] == 'U' and u['sheet'] == p['sheet'] for i, q in enumerate(u['pads']) if q['net'] == n]
                if not c: continue
                k = min(c, key=lambda a: (used[a], a)); used[k] += 1
                self.bypass.append((p['ref'], next(i for i, q in enumerate(p['pads']) if q['net'] == n), *k))
        # modules that sit in the edge strips: connectors, and the USB block with its opening outwards
        self.edge = [('part', r) for r, p in self.parts.items() if p['sheet'] == 'CONNECTORS'] + [('usb', s) for s, b in self.blocks.items() if 'USBC' in b and s in self.macros]
        self.edge_sheets = {s for k, s in self.edge if k == 'usb'} | {'CONNECTORS'}

    def macro_pos(self, s, ref):
        """Part position inside its block, relative to the centre of the block."""
        m = self.macros[s]; b = m['box']; x, y, a = m['parts'][ref][:3]
        return x - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2, a
    def pads(self, ref, x, y, a):
        for i, q in enumerate(self.parts[ref]['pads']):
            dx, dy = turn(q['x'], q['y'], a); yield i, x + dx, y + dy, q
    def box(self, ref, x, y, a):
        b = self.parts[ref]['box']; c = [turn(u, v, a) for u in (b[0], b[2]) for v in (b[1], b[3])]
        return x + min(p[0] for p in c), y + min(p[1] for p in c), x + max(p[0] for p in c), y + max(p[1] for p in c)

    # -------- edge strips
    def edge_size(self, e, side):
        """Width along the edge, depth, and the turn that points the opening outwards."""
        k, r = e
        if k == 'usb':
            m = self.macros[r]; b = m['box']; j = next(q for q in m['parts'] if q[0] == 'J'); a = m['parts'][j][2]
            open_ = turn(0, 1, a); t = next(t for t in (0, 90, 180, 270) if turn(*open_, t)[1] > 0.9)
            w, h = b[2] - b[0], b[3] - b[1]; return (w, h - USB_LIP, t) if t % 180 == 0 else (h, w - USB_LIP, t)
        b = self.box(r, 0, 0, 0); w, h = b[2] - b[0], b[3] - b[1]
        if 'PinHeader' in self.parts[r]['fp']: return max(w, h), min(w, h), 90
        return w, h, 0 if side == 'bottom' else 180
    def outline(self, level):
        if level == 'blocks': A = sum((m['box'][2] - m['box'][0] + 1.2) * (m['box'][3] - m['box'][1] + 1.2) for s, m in self.macros.items() if s not in self.edge_sheets)
        else: A = sum((p['box'][2] - p['box'][0]) * (p['box'][3] - p['box'][1]) for p in self.parts.values() if p['sheet'] not in self.edge_sheets)
        A /= self.fill[level]; ws = [self.edge_size(e, 'bottom')[0] + 1.5 for e in self.edge]
        W = max(math.sqrt(A * 1.35), sum(ws) / 2 + max(ws + [0]) / 2 * (len(ws) > 1), max(ws + [0]) + 2)
        W = max(W, sum(ws) / 2 + max(ws + [0]) / 2 * (len(ws) > 1) + 2 * self.corner)
        if level == 'blocks': W = max(W, max(max(m['box'][2] - m['box'][0], m['box'][3] - m['box'][1]) for m in self.macros.values()) + 2)
        return math.ceil(W), math.ceil(A / W * 2) / 2
    def strip_fill(self, order, W):
        """order: edge modules from top left to top right, then bottom left to bottom right."""
        top, x = [], 0; rest = list(order); usb = [e for e in rest if e[0] == 'usb']; rest = [e for e in rest if e[0] != 'usb']; W -= 2 * self.corner
        tot = sum(self.edge_size(e, 'top')[0] + 1.5 for e in order)
        while rest and x + self.edge_size(rest[0], 'top')[0] + 1.5 <= W and x < tot / 2: x += self.edge_size(rest[0], 'top')[0] + 1.5; top.append(rest.pop(0))
        return top, usb + rest
    def ring(self, order, W, Hc):
        """Fixed positions of the edge modules; the core starts at (0, 0), so the top strip has negative y."""
        out = {}
        for side, es in zip(('top', 'bottom'), self.strip_fill(order, W)):
            sz = [self.edge_size(e, side) for e in es]; gap = (W - 2 * self.corner - sum(s[0] for s in sz)) / max(1, len(es)); x = self.corner + gap / 2
            for e, (w, d, t) in zip(es, sz):
                cy = -d / 2 if side == 'top' else Hc + d / 2; cx = x + w / 2; x += w + gap
                if e[0] == 'usb':
                    cy += USB_LIP / 2
                    for r in self.macros[e[1]]['parts']:
                        px, py, a = self.macro_pos(e[1], r); qx, qy = turn(px, py, t); out[r] = (cx + qx, cy + qy, (a + t) % 360)
                else:
                    b = self.box(e[1], 0, 0, t); out[e[1]] = (cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2, t)
        # push everything outwards so that connectors line up with the board edge
        d = {'top': max([self.corner] + [self.edge_size(e, 'top')[1] for e in self.strip_fill(order, W)[0]]), 'bottom': max([self.corner] + [self.edge_size(e, 'bottom')[1] for e in self.strip_fill(order, W)[1]])}
        t, bt = self.strip_fill(order, W)
        if t: d['top'] = max(d['top'], max(self.edge_size(e, 'top')[1] for e in t if e[0] != 'usb') + self.label)
        if any(e[0] != 'usb' for e in bt): d['bottom'] = max(d['bottom'], max(self.edge_size(e, 'bottom')[1] for e in bt if e[0] != 'usb') + self.label)
        for e in t + bt:
            side = 'top' if e in t else 'bottom'; sh = d[side] - self.edge_size(e, side)[1]
            for r in (self.macros[e[1]]['parts'] if e[0] == 'usb' else [e[1]]):
                x, y, a = out[r]; out[r] = (x, y - sh if side == 'top' else y + sh, a)
        return out, d

    # -------- problem files
    def modules(self, level):
        """[(name, w, h, [(dx, dy, net, ref, pad index)])]"""
        out = []; h = HALO[level]
        if level == 'blocks':
            for s, m in self.macros.items():
                if s in self.edge_sheets: continue
                b = m['box']; by = collections.defaultdict(list)
                for r in m['parts']:
                    for i, x, y, q in self.pads(r, *self.macro_pos(s, r)): by[q['net']].append((x, y))
                for n, v in m.get('exits', {}).items(): by[n] = [(x - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2) for x, y in v]      # a net leaves the block where its track ends, not at its pad
                pins = [(sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v), n, None, None) for n, v in by.items() if self.weight.get(n)]
                out.append((s, b[2] - b[0] + 2 * h, b[3] - b[1] + 2 * h, pins))
        else:
            for r, p in self.parts.items():
                if p['sheet'] in self.edge_sheets: continue
                b = p['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                out.append((r, b[2] - b[0] + 2 * h, b[3] - b[1] + 2 * h, [(q['x'] - cx, q['y'] - cy, q['net'], r, i) for i, q in enumerate(p['pads']) if self.weight.get(q['net'])]))
        return out
    def problem(self, level, order, dims=None):
        W, H = dims or self.outline(level); mods = self.modules(level); ring, depth = self.ring(order, W, H); nid = {}; wt = []; pins = []
        def net(n, w):
            if n not in nid: nid[n] = len(wt); wt.append(w)
            return nid[n]
        where = {}
        for k, (nm, w, h, ps) in enumerate(mods):
            for dx, dy, n, r, i in ps:
                where[r, i] = (k, dx, dy); pins.append((k, dx, dy, net(n, self.weight[n])))
        for r, (x, y, a) in ring.items():
            for i, px, py, q in self.pads(r, x, y, a):
                if self.weight.get(q['net']): where[r, i] = (-1, px, py); pins.append((-1, px, py, net(q['net'], self.weight[q['net']])))
        if level == 'parts':
            for c, ci, u, ui in self.bypass:
                n = net(f'bypass:{c}', 1.5)
                for k in ((c, ci), (u, ui)):
                    if k in where: pins.append((*where[k], n))
        touch = collections.defaultdict(set)         # nets inside one module do not matter
        for m, x, y, n in pins: touch[n].add((m, x, y) if m < 0 else m)
        pins = [p for p in pins if len(touch[p[3]]) > 1 and any(not isinstance(t, tuple) for t in touch[p[3]])]
        noise = []; ix = {m[0]: k for k, m in enumerate(mods)}
        if level == 'blocks':
            a = [s for s in ix if NOISY.match(self.blocks[s])]; v = [s for s in ix if QUIET.match(self.blocks[s])]; D, w = 30, 20
        else:
            cls = lambda r, rx: rx.match(self.blocks.get(self.parts[r]['sheet'], ''))
            a = [r for r in ix if cls(r, NOISY) and (r[0] == 'L' or (r[0] == 'Q' and 'TO-252' in self.parts[r]['fp']) or (r[0] == 'Q' and 'HBRIDGE' in self.blocks[self.parts[r]['sheet']]))]; v = [r for r in ix if cls(r, QUIET) and r[0] == 'U']; D, w = 20, 10
        noise = [(ix[p], ix[q], D, w) for p in a for q in v]
        t = [f'{W} {H} {len(mods)} {len(wt)} {len(pins)} {len(noise)}'] + [f'{w:.4f} {h:.4f} 1' for _, w, h, _ in mods] + [' '.join(map(str, wt)) or ''] + \
            [f'{m} {x:.4f} {y:.4f} {n}' for m, x, y, n in pins] + [f'{a} {b} {D} {w}' for a, b, D, w in noise]
        return '\n'.join(t) + '\n', dict(W=W, H=H, names=[m[0] for m in mods], ring=ring, depth=depth, level=level, order=order)
    def expand(self, meta, rows):
        """Result of placer -> {ref: (x, y, angle)}"""
        out = dict(meta['ring'])
        for nm, (x, y, r) in zip(meta['names'], rows):
            a = 90 * r
            if meta['level'] == 'blocks':
                for ref in self.macros[nm]['parts']:
                    px, py, pa = self.macro_pos(nm, ref); qx, qy = turn(px, py, a); out[ref] = (x + qx, y + qy, (pa + a) % 360)
            else:
                b = self.parts[nm]['box']; qx, qy = turn((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, a); out[nm] = (x - qx, y - qy, a % 360)
        return out

    def stamps(self, meta, rows, pos):
        """Blocks whose own tracks are copied to the board: (block, centre x, centre y, turn)."""
        out = [(n, x, y, 90 * r) for n, (x, y, r) in zip(meta['names'], rows)] if meta['level'] == 'blocks' else []
        for s in sorted(self.edge_sheets - {'CONNECTORS'}):
            r = next(iter(self.macros[s]['parts'])); px, py, a = self.macro_pos(s, r); x, y, t = pos[r]; t = (t - a) % 360; qx, qy = turn(px, py, t); out.append((s, x - qx, y - qy, t))
        return out

def run(path, alg, sec, seed, repeat=False):
    p = subprocess.run([PLACER, path, alg, str(sec), str(seed)] + ['repeat'] * repeat, capture_output=True, text=True)
    if not p.stderr.strip(): sys.exit('placer did not run')
    rows = [(float(a), float(b), int(c)) for a, b, c in (l.split() for l in p.stdout.splitlines())]
    return json.loads(p.stderr.strip().splitlines()[-1]), rows

def fit_ring(b, tmp, sec=1.0, rounds=5, alg='coord', repeat=False):
    """Order of the edge connectors: place the blocks, sort the connectors by where their nets end up, repeat."""
    order = list(b.edge); best = (1e18, order)
    for k in range(rounds):
        txt, meta = b.problem('blocks', order); open(tmp, 'w').write(txt); st, rows = run(tmp, alg, sec, k + 1, repeat)
        if st['legal'] and st['cost'] < best[0]: best = (st['cost'], order)
        pos = b.expand(meta, rows); W, H = meta['W'], meta['H']; pts = collections.defaultdict(list)
        for r, (x, y, a) in pos.items():
            if r in meta['ring']: continue
            for i, px, py, q in b.pads(r, x, y, a):
                if b.weight.get(q['net']): pts[q['net']].append((px, py))
        want = {}
        for e in order:
            w = [(p, b.weight[q['net']] / len(pts[q['net']])) for r in (b.macros[e[1]]['parts'] if e[0] == 'usb' else [e[1]]) for q in b.parts[r]['pads'] if pts.get(q['net']) for p in pts[q['net']]]
            s = sum(v for _, v in w) or 1; want[e] = (sum(p[0] * v for p, v in w) / s, sum(p[1] * v for p, v in w) / s) if w else (W / 2, H / 2)
        rank = sorted(order, key=lambda e: want[e][1]); tot = sum(b.edge_size(e, 'top')[0] + 1.5 for e in rank); x, top = 0, []
        for e in rank:
            if e[0] != 'usb' and x < tot / 2 and x + b.edge_size(e, 'top')[0] + 1.5 <= W - 2 * b.corner: x += b.edge_size(e, 'top')[0] + 1.5; top.append(e)
        order = sorted(top, key=lambda e: want[e][0]) + sorted([e for e in rank if e not in top], key=lambda e: want[e][0])
    return best
