"""Generic layouts for the Chinmay_FPGA blocks (JLCPCB rules). Run under KiCad's Python:
python3 fpga_layouts.py <BLOCK> <netlist xml of the annotated copy> <tags json from fpga_blocks.py> <out.kicad_pcb>
Parts are placed by hand by their tag (their job in the schematic); all tracks and plane vias come from grid_router (path in GRID_ROUTER).
Needs blocklayout.py. Coordinates are relative to the centre of the FPGA."""
import sys, os, json, math, subprocess, re, pcbnew
from blocklayout import Layout, F, B, V, MM, OX, OY
ROUTER = os.environ.get('GRID_ROUTER', './grid_router')
mm = pcbnew.ToMM

class FL(Layout):
    def __init__(self, netxml, tags, box, at, prefix, layers=2, clr=0.15, off=0.05):
        super().__init__(netxml, box, prefix=prefix); self.CLR = clr; self.at = at; self.off = off
        self.b.SetCopperLayerCount(layers); self.b.GetDesignSettings().m_NetSettings.GetDefaultNetclass().SetClearance(MM(clr)); self.nl = layers
        by = {}
        for r, c in self.comps.items():
            for u in c.find('tstamps').text.split(): by[u] = r
            for s in c.iter('unit'):
                pass
        self.t = {}
        for u, t in tags.items():
            if u in by: self.t[t] = by[u]
        self.rn = []; self.done = set(); self.keepouts = []
    def put(self, **_): pass
    def parts(self, P):
        for t, (x, y, a) in P.items(): self.place(self.t[t], x + self.at[0], y + self.at[1], a)
        miss = set(self.t) - set(P); print('not placed', sorted(miss)) if miss else None
    def p(self, x, y): return (x + self.at[0], y + self.at[1])
    def rel(self, tag, num): x, y = self.pos(self.t[tag], num); return (x - self.at[0], y - self.at[1])
    def netof(self, tag, num): return self.pin2net[(self.t[tag], str(num))]
    def via_(self, net, x, y, d=0.6): self.via(net, *self.p(x, y), d=d)
    def line(self, net, *pts, w=0.25, layer=F): self.track(net, [self.p(*q) for q in pts], w, layer)
    def pour(self, net, *pts, layer=F, prio=3, solid=True): return self.zone(net, [self.p(*q) for q in pts], layer, prio, solid, clr=max(self.CLR, .15))
    def say(self, s, x, y, a=0, size=0.8, j=0):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetPosition(V(*[o + q for o, q in zip((OX, OY), self.p(x, y))])); t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(V(size, size)); t.SetTextThickness(MM(0.15)); t.SetTextAngleDegrees(a)
        t.SetHorizJustify({0: pcbnew.GR_TEXT_H_ALIGN_CENTER, -1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[j]); self.b.Add(t)
    # ---- shared cells
    def buck(self, T, x, y, vin, vout, cff=False, sgn=1):
        """SOT-23-5 buck, output to the left. Input capacitor across VIN and GND with the return under the body, short SW copper"""
        P = {'.U': (0, 0, 0), '.CI': (3.2, .95, 90), '.L': (-4.6, 1.15, 180), '.CO': (-8.3, 1.0, 90), '.R1': (-1.4, -2.9, 0), '.R2': (1.9, -2.9, 0)}
        if T + '.RE' in self.t: P.update({'.RE': (-5.0, -2.9, 0), '.CE': (-5.0, -4.5, 180)})
        if cff: P['.CF'] = (-1.4, -4.5, 0)
        for t, (a, b, r) in P.items(): self.place(self.t[T + t], self.at[0] + x + a, self.at[1] + y + b, r)
        q = lambda *p: [(x + a, y + b) for a, b in p]; sw = self.netof(T + '.U', 3)
        self.pour(sw, *q((-3.6, -.2), (-1.9, .5), (-.55, .5), (-.55, 1.4), (-1.9, 1.4), (-2.4, 2.4), (-3.6, 2.4)))
        self.pour(vin, *q((.5, .6), (1.9, .6), (2.3, 1.25), (4.1, 1.25), (4.1, 2.7), (2.2, 2.7), (1.4, 1.4), (.5, 1.4)))
        self.pour('GND', *q((-1.75, -.28), (2.2, -.28), (2.4, -.7), (4.1, -.7), (4.1, .65), (2.35, .65), (2.1, .28), (-1.75, .28)), prio=4)
        self.pour(vout, *q((-9.2, 1.3), (-7.4, 1.3), (-7.2, -.2), (-5.4, -.2), (-5.4, 2.7), (-7.4, 2.7), (-7.4, 4.5), (-9.2, 4.5)))
        for a in (0, .9): self.via_('GND', x - .4 + a, y)
        for a in (2.75, 3.65): self.via_('GND', x + a, y - 1.05); self.line('GND', *q((a, -1.05), (a, -.3)), w=.5)
        self.want(self.netof(T + '.U', 5), [(T + '.U', 5), (T + '.R2', 1), (T + '.R1', 2)] + ([(T + '.CF', 2)] if cff else []), lc=(1, 8))
        self.want(vout, [(T + '.R1', 1), (x - 7.9, y + 2.0)] if not cff else [(T + '.CF', 1), (T + '.R1', 1), (x - 7.9, y + 2.0)], lc=(1, 2))
        self.want(self.netof(T + '.U', 1), [(T + '.U', 1)] + ([(T + '.RE', 2), (T + '.CE', 1)] if T + '.RE' in self.t else [(T + '.CI', 1)]), lc=(1, 2))
        if T + '.RE' in self.t: self.want(vin, [(T + '.RE', 1), (T + '.CI', 1)], w=.25, lc=(1, 1.5))
        self.done |= {self.netof(T + '.U', 5), sw}
    def spread(self, items):
        """items: (key, wanted position, half width) along one edge: least total shift without overlap, order kept"""
        off = [0]
        for (_, _, a), (_, _, b) in zip(items, items[1:]): off.append(off[-1] + a + b)
        bl = []
        for (k, p, _), o in zip(items, off):
            bl.append([p - o, 1])
            while len(bl) > 1 and bl[-2][0] > bl[-1][0]: b = bl.pop(); c = bl.pop(); n = b[1] + c[1]; bl.append([(b[0] * b[1] + c[0] * c[1]) / n, n])
        v = [m for m, n in bl for _ in range(n)]; return {k: round(m + o, 2) for (k, _, _), m, o in zip(items, v, off)}
    # ---- router interface
    def want(self, net, terms, w=0.2, vc=25, lc=(1, 2)):
        """terms: (tag, pin) | (x, y) | (x0, y0, x1, y1, 'F' or 'B' or 'FB')"""
        self.rn.append((net, terms, w, vc, lc))
    def plane(self, net, pads, w=0.3, reach=2.2, box=None, lc=(1, 6)):
        """each pad to a via of its own into the plane of its net"""
        for q in pads:
            x, y = self.rel(*q[:2]) if isinstance(q[0], str) else q; b = box or (-1e3, -1e3, 1e3, 1e3)
            self.rn.append((net, [q, (max(x - reach, b[0]), max(y - reach, b[1]), min(x + reach, b[2]), min(y + reach, b[3]), 'B')], w, 12, lc))
    def pads_of(self, net, skip=()):
        return [(t, n) for t, r in self.t.items() if r in self.fp and t not in skip for (q, n), k in self.pin2net.items() if q == r and k == net]
    def solve(self, vd=0.6, vp=0.85, rounds=25, step=0.1):
        ids = {}; nid = lambda n: ids.setdefault(n, len(ids) + 1); o = []; s = step
        x0, y0 = [round(math.floor((c + a) / s) * s - a, 4) for c, a in ((self.x0 - self.at[0], self.off), (self.y0 - self.at[1], self.off))]
        W, H = int((self.x1 - self.x0) / s) + 1, int((self.y1 - self.y0) / s) + 1; o.append(f'G {x0 + self.at[0]} {y0 + self.at[1]} {s} {W} {H} 2 {self.CLR} {vd} {vp} {int(os.environ.get("ROUNDS", rounds))}')
        poly = lambda ps: [[(mm(q.x) - OX, mm(q.y) - OY) for q in (ps.Outline(i).CPoint(j) for j in range(ps.Outline(i).PointCount()))] for i in range(ps.OutlineCount())]
        wr = lambda net, m, nv, r, pts: o.append(f'S {net} {m} {nv} {r} {len(pts)} ' + ' '.join(f'{x:.4f} {y:.4f}' for x, y in pts))
        for f in self.fp.values():
            for q in f.Pads():
                m = (1 if q.IsOnLayer(F) else 0) | (2 if q.IsOnLayer(B) else 0); hole = q.GetAttribute() in (pcbnew.PAD_ATTRIB_NPTH, pcbnew.PAD_ATTRIB_PTH); m = 3 if hole else m
                if not m: continue
                n = nid(q.GetNetname()) if q.GetNetname() else 100000 + len(o)
                for pts in poly(q.GetEffectivePolygon(F if m & 1 else B, pcbnew.ERROR_OUTSIDE)): wr(n, m, 2 if hole else 1, 0.1 if hole else 0, pts)
            for z in f.Zones():
                if z.GetIsRuleArea():
                    for pts in poly(z.Outline()): o.append(f'K 3 {int(z.GetDoNotAllowTracks())} {int(z.GetDoNotAllowVias())} {len(pts)} ' + ' '.join(f'{x:.4f} {y:.4f}' for x, y in pts))
        for t in self.b.GetTracks():
            n = nid(t.GetNetname())
            if isinstance(t, pcbnew.PCB_VIA): wr(n, 3, 2, mm(t.GetWidth(F)) / 2, [(mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY)])
            else: wr(n, 1 if t.GetLayer() == F else 2, 0, mm(t.GetWidth()) / 2, [(mm(e.x) - OX, mm(e.y) - OY) for e in (t.GetStart(), t.GetEnd())])
        for z in self.b.Zones():
            if z.GetNetname() == 'GND' and z.GetLayer() == B or z.GetLayer() not in (F, B): continue
            for pts in poly(z.Outline()): wr(nid(z.GetNetname()), 1 if z.GetLayer() == F else 2, 0, 0, pts)
        for m, t, v, pts in self.keepouts: o.append(f'K {m} {t} {v} {len(pts)} ' + ' '.join(f'{x + self.at[0]:.4f} {y + self.at[1]:.4f}' for x, y in pts))
        for net, terms, w, vc, lc in self.rn:
            full = self.n(net).GetNetname(); T = []
            for q in terms:
                if isinstance(q[0], str):
                    pd = self.pad(self.t[q[0]], q[1]); x, y = self.pos(self.t[q[0]], q[1]); T.append(f'P {x} {y} {(1 if pd.IsOnLayer(F) else 0) | (2 if pd.IsOnLayer(B) else 0)}')
                elif len(q) == 2: T.append(f'P {q[0] + self.at[0]} {q[1] + self.at[1]} 1')
                else: T.append(f'R {q[0] + self.at[0]} {q[1] + self.at[1]} {q[2] + self.at[0]} {q[3] + self.at[1]} {("F" in q[4]) + 2 * ("B" in q[4]) + 8 * ("O" in q[4])}')
            o.append(f'N {nid(full)} {w} {vc} {lc[0]} {lc[1]} {len(T)} ' + ' '.join(T))
        open(os.environ.get('RIN','/tmp/router.in'), 'w').write('\n'.join(o)); inv = {v: k for k, v in ids.items()}; r = subprocess.run([ROUTER], input='\n'.join(o), capture_output=True, text=True); print(r.stderr.split('\r')[-1].strip()); bad = 0
        for l in r.stdout.splitlines():
            a = l.split()
            if a[0] == 'T': c = [float(v) for v in a[5:]]; self.track(inv[int(a[1])], list(zip(c[::2], c[1::2])), float(a[2]), F if a[3] == '0' else B)
            elif a[0] == 'V': self.via(inv[int(a[1])], float(a[2]), float(a[3]), d=vd)
            else: print(a[0], inv[int(a[1])]); bad += 1
        self.rn = []; return bad
    def finish(self, out, manual={}):
        self.refs(clear_text=True, manual={self.t[k]: (*self.p(*v[:2]), *v[2:]) for k, v in manual.items()}); self.fill(); pcbnew.SaveBoard(out, self.b); print('saved', out)

def ice40(xml, tags, out):
    k = FL(xml, tags, (0, 0, 45, 38), (20, 14), 'ICE_')
    k.parts({'U': (0, 0, 0),
        # left side: bank 2 supply pin 1, core pin 5
        'IO2.C2': (-6.0, -3.7, 180), 'IO2.C1': (-6.0, -5.3, 180), 'IO2.R': (-9.3, -5.3, 180), 'VCC5': (-6.0, -.55, 180), 'RDONE': (-11.8, 1.7, 180), 'RRST': (-11.8, 3.3, 180),
        # bottom: flash signals 12 to 17, flash bank supply pin 22, VPP pin 24
        'SPI22': (1.75, 6.0, 270), 'VPP.C2': (3.9, 6.0, 270), 'VPP.C1': (5.5, 6.0, 270), 'VPP.D': (8.6, 8.6, 0), 'SPIB': (5.5, 9.4, 270),
        'NOR.U1': (-9.5, 13.4, 0), 'NOR.R5': (-7.8, 7.6, 90), 'NOR.R6': (-6.2, 7.6, 90), 'NOR.R3': (-4.6, 7.6, 90), 'NOR.R2': (-3.0, 7.6, 90), 'NOR.R4': (-1.0, 7.6, 90),
        'NOR.C1': (-2.9, 11.0, 0), 'NOR.C2': (-2.9, 14.2, 0), 'NOR.R8': (-2.9, 12.6, 180), 'NOR.R1': (-15.8, 11.0, 0), 'NOR.R7': (-15.8, 14.2, 0), 'RSCK': (-15.8, 9.4, 0),
        # right: PLL filter pin 29, core pin 30, bank 0 pin 33, oscillator pin 35
        'PLL.C2': (6.7, 1.6, 0), 'PLL.C1': (9.9, 1.6, 0), 'PLL.R': (13.1, 1.6, 180), 'VCC30': (6.7, .1, 0), 'VCCB': (9.9, .1, 0), 'IO0.C2': (6.7, -2.75, 0), 'IO0.C1': (9.9, -2.75, 0), 'IO0.R': (13.1, -2.75, 180),
        'XO.X1': (13.4, -6.4, 0), 'XO.R2': (10.0, -5.8, 180), 'XO.C1': (13.4, -8.8, 180), 'XO.R1': (16.4, -6.4, 90),
        # supplies
        'P12.U': (17.2, 5.6, 180), 'P12.CI': (20.6, 5.6, 270), 'P12.CO': (13.9, 5.6, 270), 'P33.U': (17.2, 11.4, 180), 'P33.CI': (20.6, 11.4, 270), 'P33.CO': (13.9, 11.4, 270), 'P33.RE': (17.2, 14.0, 180), 'P33.CE': (17.2, 15.6, 180),
        'J': (4.2, 18.4, 0)})
    for x in (-1.8, -.6, .6, 1.8):
        for y in (-1.8, -.6, .6, 1.8): k.via_('GND', x, y)
    lab = lambda n: k.netof('U', n).replace('/ICE_', '').replace('IOB_', '').replace('IOT_', '').replace('_G', 'G')
    # fan-out: every I/O ends in a labelled stub clear of the capacitors
    for n, x, y in ((2, -9.6, -2.9), (3, -9.6, -1.9), (4, -9.6, -.9), (6, -9.6, .1), (9, -9.6, 4.8), (10, -9.6, 5.8), (11, -9.6, 6.8)): k.want(k.netof('U', n), [('U', n), (x, y)], vc=60); k.say(lab(n), x - .4, y, j=1)
    for n, x in ((18, -.6 + .3), (19, .7), (20, 1.7), (21, 2.7), (23, 3.7)): k.want(k.netof('U', n), [('U', n), (x, 8.8)], vc=60); k.say(lab(n), x, 9.2, 90, j=1)
    for n, x, y in ((28, 8.4, 3.4), (27, 8.4, 4.4), (26, 8.4, 5.4), (25, 8.4, 6.4), (31, 11.8, -.2), (32, 11.8, -1.3), (34, 8.4, -4.3)): k.want(k.netof('U', n), [('U', n), (x, y)], vc=60); k.say(lab(n), x + .4, y, j=-1)
    for i, n in enumerate((36, *range(37, 49))): x = 6.5 - i; k.want(k.netof('U', n), [('U', n), (x, -6.8)], vc=60); k.say(lab(n), x, -7.2, 90, j=-1)
    k.plane('GND', [q for q in k.pads_of('GND') if q[0] not in ('U', 'J')]); k.plane('GND', [('J', n) for n in ('3', '5', '9')])
    skip = {'GND'} | {n for n in k.nets if len(k.pads_of(n)) < 2}
    W = {'+5V': .4, '+3V3': .3, '+1V2': .3, 'VCCIO0': .3, 'VCCIO2': .3, 'VCC_VPP': .3, 'VCCPLL': .3}
    for n in k.nets:
        if n not in skip: k.want(n, k.pads_of(n), W.get(n, .2), 25, (1, 2.5))
    k.pour('GND', (-18.4, -12.6), (23.4, -12.6), (23.4, 22.4), (-18.4, 22.4), layer=B, prio=0, solid=False)
    k.solve(); k.manual = {'NOR.R4': (.3, 7.6, 90), 'NOR.R2': (-3.0, 5.6), 'NOR.C1': (-4.3, 9.75)}; return k

IN1, IN2 = pcbnew.In1_Cu, pcbnew.In2_Cu
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def ecp5(xml, tags, out):
    k = FL(xml, tags, (0, 0, 57, 60), (20, 24), 'ECP_', layers=4); k.place(k.t['U'], *k.at, 0); used = {'U'}
    cap = {17: 'AUX.C2', 53: 'AUX.C3', 96: 'AUX.C4', 132: 'AUX.C5', **{n: f'VCC{n}' for n in (20, 29, 38, 66, 83, 130)}, **{n: f'IO{n}' for n in (9, 16, 36, 43, 70, 86, 100, 122, 137)}}
    side = {'L': [(n, -8.75 + .5 * (n - 1)) for n in range(1, 37)], 'B': [(n, -8.75 + .5 * (n - 37)) for n in range(37, 73)], 'R': [(n, 8.75 - .5 * (n - 73)) for n in range(108, 72, -1)], 'T': [(n, 8.75 - .5 * (n - 109)) for n in range(144, 108, -1)]}
    gnd = [int(n) for (r, n), v in k.pin2net.items() if r == k.t['U'] and v == 'GND']; R = float(os.environ.get('RR', 15.4)); E = R + 2.1; CW = float(os.environ.get('CW', .8)); goal = {}; fan = {}
    for s, L in side.items():
        pos = k.spread([(n, p, CW if n in cap else .25) for n, p in L if n not in gnd and n not in (109, 144)])
        for n, p in pos.items():
            xy = lambda r: {'L': (-r, p), 'R': (r, p), 'T': (p, -r), 'B': (p, r)}[s]
            if n in cap: x, y = xy(R); k.place(k.t[cap[n]], k.at[0] + x, k.at[1] + y, {'L': 180, 'R': 0, 'T': 90, 'B': 270}[s]); used.add(cap[n])
            else: goal[n] = xy(E)
            px = dict(L)[n]; fan[n] = (s, px, p)
    k.buck('P11', 32, 1.2, '+5V', '+1V1'); k.buck('P33', 32, 12.6, '+5V', '+3V3'); used |= {t for t in k.t if t.split('.')[0] in ('P11', 'P33')}
    P = {'P25.U': (30.0, -10.5, 180), 'P25.CI': (33.4, -10.5, 270), 'P25.CO': (26.6, -10.5, 270), 'AUX.FB': (23.6, -11.3, 180), 'AUX.C1': (20.4, -10.3, 270),
         'VCCB1': (20.0, -2.0, 90), 'VCCB2': (22.0, -2.0, 90), 'VCCB3': (-14.6, 14.6, 0), 'IOB1': (-14.6, -14.6, 180), 'IOB2': (14.6, 14.6, 0),
         'NOR.R4': (-6.6, 19.4, 90), 'NOR.R3': (-5.0, 19.4, 90), 'NOR.R2': (-.7, 19.4, 90), 'RCCLK': (.9, 19.4, 90), 'NOR.U1': (-7.0, 26.0, 0), 'NOR.C1': (-.6, 24.0, 0), 'NOR.R6': (-.6, 25.6, 180), 'NOR.C2': (-.6, 27.2, 0), 'NOR.R1': (-13.4, 24.0, 0), 'NOR.R5': (-13.4, 27.2, 0),
         'XO.R2': (-.8, -19.4, 270), 'XO.X1': (-2.2, -22.6, 0), 'XO.C1': (1.4, -22.0, 0), 'XO.R1': (-5.6, -22.6, 90), 'J': (10.0, 30.6, 0)}
    for i, n in enumerate(('RINIT', 'RDONE', 'RPROG', 'RCFG2', 'RCFG1')): P[n] = (3.0 + 1.6 * i, 20.6, 270 if n == 'RCFG2' else 90)
    for i, n in enumerate(('RTDO', 'RTDI', 'RCFG0', 'RTCK', 'RTMS')): P[n] = (4.6 + 1.6 * i, 25.0, 270 if n in ('RCFG0', 'RTCK') else 90)
    for n, (x, y, a) in P.items(): k.place(k.t[n], k.at[0] + x, k.at[1] + y, a); used.add(n)
    print('not placed', set(k.t) - used)
    # ---- supplies: 1.1 V island on layer 3 under the FPGA, reached by vias inside the pin ring; 3.3 V on the rest of layer 3
    U = lambda n: ('U', n); inside = (-9.7, -9.7, 9.7, 9.7)
    def fanout(n, end):  # straight out of the pin, 45 degrees, straight on: with the order kept, equal starts never touch
        s, a, c = fan[n]; q = {'L': lambda d, p: (-d, p), 'R': lambda d, p: (d, p), 'T': lambda d, p: (p, -d), 'B': lambda d, p: (p, d)}[s]
        k.line(k.netof('U', n), q(10.8, a), q(D0, a), q(D0 + abs(c - a), c), q(max(end, D0 + abs(c - a)), c), w=.2)
    D0 = 11.55
    for n in cap: fanout(n, R - .8)
    k.plane('+1V1', [U(n) for n in cap if cap[n].startswith('VCC')], w=.25, reach=3, box=inside); k.plane('GND', [U(n) for n in gnd], w=.25, reach=3, box=inside)
    k.plane('GND', [q for q in k.pads_of('GND') if q[0] != 'U' and not q[0].startswith('P11.U') and not q[0].startswith('P33.U') and q[0] not in ('P11.CI', 'P33.CI')] + [(c, 2) for c in ('P11.CO', 'P33.CO', 'VCCB1', 'VCCB2')], w=.4)
    k.plane('+3V3', [q for q in k.pads_of('+3V3') if q[0] not in ('U', 'P33.L', 'P33.CO', 'P33.R1')], w=.3)
    for x in (23.2, 24.1): 
        for y in (4.4, 5.3): k.via_('+1V1', x, y)
    for x in (23.2, 24.1):
        for y in (15.8, 16.7): k.via_('+3V3', x, y)
    k.plane('+1V1', [('VCCB1', 1), ('VCCB2', 1), ('VCCB1', 1), ('VCCB2', 1)], w=.5); k.want('+1V1', [('VCCB3', 1), ('VCC38', 1)], w=.3)
    k.want('+5V', [('P11.CI', 1), ('P33.CI', 1)], w=.8, lc=(1, 2)); k.want('+2V5', k.pads_of('+2V5'), w=.4); k.want('VCCAUX', [('AUX.FB', 2), ('AUX.C1', 1)], w=.4); k.want('VCCAUX', [('AUX.C1', 1)] + [(f'AUX.C{i}', 1) for i in (2, 3, 4, 5)], w=.3, lc=(1.5, 1), vc=15)
    k.done |= {'GND', '+3V3', '+1V1', '+5V', '+2V5', 'VCCAUX'}
    for n, g in goal.items():
        net = k.netof('U', n)
        if len(k.pads_of(net)) < 2: fanout(n, E); k.done.add(net)
    for n in k.nets:
        if n not in k.done and len(k.pads_of(n)) > 1: k.want(n, k.pads_of(n), lc=(1, 1.3), vc=20)
    e0, e1 = E + .15, E + .5
    for q in ((-e1, -e1, -e0, 13.6), (e0, -e1, e1, 13.6), (-e1, -e1, -1.6, -e0), (.6, -e1, e1, -e0)): k.keepouts.append((1, 1, 0, rect(*q)))  # stubs end facing outward, free to continue
    bad = k.solve()
    e = (-19.4, -23.4, 36.4, 35.4)
    k.pour('GND', *rect(*e), layer=IN1, prio=0, solid=False); k.pour('+3V3', *rect(*e), layer=IN2, prio=0, solid=False); k.pour('GND', *rect(*e), layer=B, prio=0, solid=False)
    k.pour('+1V1', (-10.2, -10.2), (10.2, -10.2), (10.2, -3.6), (24.9, -3.6), (24.9, 6.0), (18.6, 6.0), (18.6, 1.2), (10.2, 1.2), (10.2, 10.2), (-10.2, 10.2), layer=IN2, prio=2, solid=False)
    k.manual = {}; return k

def artix(xml, tags, out):
    """The FPGA is turned by 180 degrees, so that VCCINT leaves the ball field towards the supplies on the right"""
    k = FL(xml, tags, (0, 0, 68, 54), (35, 23), 'A7_', layers=4, clr=.14, off=0); u = k.t['U']; k.place(u, *k.at, 180)
    k.buck('P10', 27, -1, '+5V', '+1V0', cff=True); k.buck('P33', 27, 12.6, '+5V', '+3V3', cff=True); k.buck('P18', -5, 24.6, '+5V', '+1V8', cff=True)
    P = {'NOR.U1': (-25, -2, 0), 'NOR.R1': (-31.4, -4, 0), 'NOR.R7': (-31.4, -.8, 0), 'NOR.C1': (-18.6, -5.2, 0), 'NOR.R8': (-18.6, -3.6, 180), 'NOR.C2': (-18.6, -6.8, 0),
         'NOR.R6': (-15.2, -5.2, 0), 'NOR.R5': (-15.2, -3.6, 0), 'NOR.R4': (-15.2, -2.0, 0), 'NOR.R3': (-15.2, -.4, 0), 'NOR.R2': (-15.2, 1.2, 0),
         'XO.R2': (-3.3, -14.8, 270), 'XO.X1': (-4.7, -18.0, 0), 'XO.C1': (-1.1, -17.4, 0), 'XO.R1': (-8.1, -18.0, 90), 'J': (7.2, -19.4, 0), 'RINIT': (-1.4, -14.4, 90), 'RDONE': (.2, -14.4, 90), 'RPROG': (1.8, -14.4, 90),
         'INT.C1': (11.2, 9.4, 0), 'INT.C2': (11.2, -9.4, 0), 'INT.C3': (11.2, 11.0, 0), 'BRAM.C1': (11.2, -11.0, 0), 'INT.M1': (11.2, 12.6, 0), 'INT.M2': (11.2, -12.6, 0), 'INT.H1': (15.0, -4.4, 90), 'BRAM.B1': (18.4, -4.4, 90),
         'AUX.C1': (-11.2, 9.4, 180), 'AUX.C2': (-11.2, -9.4, 180), 'AUX.C3': (-11.2, 11.0, 180), 'AUX.M1': (-11.2, 12.6, 180), 'AUX.M2': (-11.2, -11.0, 180), 'AUX.B1': (-11.2, -13.4, 180),
         'ADC.FB': (-11.2, 14.2, 180), 'ADC.C2': (-11.2, 15.8, 180), 'ADC.C1': (-11.2, 17.4, 180), 'O0.B1': (15.0, 21.4, 90), 'OB.H1': (11.4, 21.4, 90)}
    for bank, sx, sy in ((14, -1, -1), (15, -1, 1), (34, 1, -1), (35, 1, 1)):
        for i, c in enumerate(('C1', 'C2', 'C3', 'C4', 'M1', 'M2')): P[f'O{bank}.{c}'] = (sx * (14.6 if (sx, sy) != (-1, -1) else 15.4), sy * (9.4 + 1.6 * i), 0 if sx > 0 else 180)
    for n, (x, y, a) in P.items(): k.place(k.t[n], k.at[0] + x, k.at[1] + y, a)
    print('not placed', {t for t in k.t if k.t[t] not in k.fp})
    U = lambda n: ('U', n); ball = {n: v for (r, n), v in k.pin2net.items() if r == u}
    # ---- supplies: layer 3 carries a VCCINT and a VCCAUX island, every supply ball drops into its island by a via of its own
    box = {'E10': (-2.3, 2.7, -.7, 3.3), 'L6': (1.7, -3.3, 3.3, -2.7), 'J12': (-4.3, -.3, -3.7, .3), 'J2': (5.7, -1.3, 7.3, -.7), 'F1': (6.7, 2.7, 7.3, 3.3), 'L16': (-7.3, -3.3, -6.7, -2.7), 'E7': (.7, 3.7, 2.3, 4.3), 'M9': (-1.3, -4.3, .3, -3.7), 'L10': (-2.3, -3.3, -1.7, -1.7), 'J10': (-2.3, -1.3, -1.7, .3), 'G10': (-2.3, .7, -1.7, 1.3), 'K9': (-.9, -2.3, .3, -.7), 'H9': (-.9, -.3, .3, 1.3)}
    for net in ('GND', '+3V3', '+1V0', '+1V8'):
        for n, v in ball.items():
            if v == net: k.plane(net, [U(n)], w=.2, reach=.7, box=box.get(n), lc=(1, 9))
    skip = ('P10.CI', 'P18.CI', 'P33.CI', 'P10.U', 'P18.U', 'P33.U', 'U')
    k.plane('GND', [q for q in k.pads_of('GND') if q[0] not in skip], w=.4)
    k.plane('+3V3', [q for q in k.pads_of('+3V3') if q[0] not in ('U', 'P33.L', 'P33.CO', 'P33.R1', 'P33.CF') and q[0][:3] not in ('O14', 'O15', 'O34', 'O35')], w=.4)
    for s, bk in ((1, ('O34', 'O35')), (-1, ('O14', 'O15'))): k.plane('+3V3', [q for q in k.pads_of('+3V3') if q[0][:3] in bk], w=.4, box=tuple(sorted((s * 13.3, s * 17)))[:1] + (-30,) + tuple(sorted((s * 13.3, s * 17)))[1:] + (30,))
    for net, L in (('+1V0', ('INT.C', 'INT.M', 'BRAM.C')), ('+1V8', ('AUX.C', 'AUX.M', 'ADC.FB'))): k.plane(net, [q for q in k.pads_of(net) if q[0].startswith(L)], w=.4, reach=1.6, box=(9.7, -30, 12.6, 30) if net == '+1V0' else (-12.6, -30, -9.7, 30))
    for c in ('INT.H1', 'BRAM.B1', 'AUX.B1', 'O0.B1', 'OB.H1'): net = k.netof(c, 1); k.plane(net, [(c, 1)], w=.6, box=(-12.4, -30, -9.8, 30) if c == 'AUX.B1' else None); k.plane('GND', [(c, 2)], w=.6)
    for net, x, y in (('+1V0', 18.2, 2.2), ('+3V3', 18.2, 15.8), ('+1V8', -13.8, 27.8)):
        for i in (0, .9):
            for j in (0, .9): k.via_(net, x + i, y + j)
    k.want('+5V', [('P10.CI', 1), ('P33.CI', 1), ('P18.CI', 1)], w=.8, lc=(1, 1.5)); k.want('VCCADC', [('ADC.FB', 2), ('ADC.C1', 1), ('ADC.C2', 1)], w=.3); k.want('VCCADC', [('ADC.C2', 1), U('G8')], w=.15, vc=8, lc=(1.3, 1))
    k.done |= {'GND', '+3V3', '+1V0', '+1V8', '+5V', 'VCCADC'}
    # ---- free pins: from the ball to the nearest side, on whichever outer layer has room
    E, S = 10.6, 8.2; free = [n for n, v in ball.items() if v not in k.done and len(k.pads_of(v)) < 2]; print(len(free), 'free pins')
    for n in free:
        side = (-E, -E, E, E, 'FBO')
        k.want(ball[n], [U(n), side], w=.15, vc=8, lc=(1, 1)); k.done.add(ball[n])
    for n in k.nets:
        if n and n not in k.done and len(k.pads_of(n)) > 1: k.want(n, k.pads_of(n), w=.15, lc=(1, 1), vc=8)
    os.environ.setdefault('SEED', '3'); k.solve(vd=.56, vp=.8, rounds=300)
    e = (-34.4, -22.4, 32.4, 30.4); neg = lambda *q: [(-x, -y) for x, y in q]
    k.pour('GND', *rect(*e), layer=IN1, prio=0, solid=False); k.pour('+3V3', *rect(*e), layer=IN2, prio=0, solid=False); k.pour('GND', *rect(*e), layer=B, prio=0, solid=False)
    k.pour('+1V0', (12.95, -13.6), (12.95, -7.4), (20.4, -7.4), (20.4, 4.2), (12.95, 4.2), (12.95, 13.6), (9.35, 13.6), (9.35, 2.1), (3.4, 2.1), (3.4, 3.4), (-3.4, 3.4), (-3.4, 1.6), (-1.3, 1.6), (-1.3, -3.4), (1.5, -3.4), (1.5, -1.6), (3.4, -1.6), (3.4, -.1), (9.35, -.1), (9.35, -13.6), layer=IN2, prio=2, solid=False)
    k.pour('+1V8', (-1.5, 1.4), (-3.4, 1.4), (-3.4, -.9), (-9.35, -.9), (-9.35, 15.0), (-9.35, 29.4), (-14.6, 29.4), (-14.6, 19.0), (-12.95, 19.0), (-12.95, -.9), (-13.6, -.9), (-13.6, -15.2), (-9.35, -15.2), (-9.35, -2.6), (-3.4, -2.6), (-3.4, -3.4), (-1.5, -3.4), layer=IN2, prio=2, solid=False)
    for v in k.b.GetTracks():  # no unused via pads on the inner layers: the supply copper needs the room between the vias
        if isinstance(v, pcbnew.PCB_VIA): v.SetRemoveUnconnected(True); v.SetKeepStartEnd(True)
    for z in k.b.Zones():
        if z.GetLayer() in (IN1, IN2): z.SetMinThickness(MM(.15))
    k.b.GetDesignSettings().m_HoleClearance = MM(.2); k.manual = {'U': (0, -9.3)}; return k

if __name__ == '__main__':
    f = {'FPGA_ICE40UP5K': ice40, 'FPGA_ECP5_25F': ecp5, 'FPGA_ARTIX7_35T': artix}[sys.argv[1]]; k = f(sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4])
    if isinstance(k, FL): k.finish(sys.argv[4], getattr(k, 'manual', {}))
