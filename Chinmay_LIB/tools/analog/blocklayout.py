"""Layout helper for power design blocks: placement + pours by hand, small nets by a 0.1 mm grid router.
Runs under KiCad's Python (pcbnew). See solar_layouts.py for use."""
import pcbnew, heapq, math, xml.etree.ElementTree as ET
MM = pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
OX, OY = 100.0, 100.0                       # block origin on the sheet

class Layout:
    novip = False
    viagap = False                              # keep new vias 0.85 mm from all others, reuse a via of the same net
    CLR = 0.2
    def __init__(self, netxml, box, step=0.1, prefix='MPPT_'):
        self.prefix = prefix
        self.b = b = pcbnew.BOARD(); b.SetCopperLayerCount(2)
        ds = b.GetDesignSettings()
        ds.m_MinClearance = MM(0.127); ds.m_TrackMinWidth = MM(0.127); ds.m_ViasMinSize = MM(0.5)
        ds.m_MinThroughDrill = MM(0.3); ds.m_ViasMinAnnularWidth = MM(0.13); ds.m_HoleToHoleMin = MM(0.5)
        ds.m_CopperEdgeClearance = MM(0.3)
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(MM(self.CLR)); nc.SetTrackWidth(MM(0.25)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
        root = ET.parse(netxml).getroot()
        self.comps = {c.get('ref'): c for c in root.find('components')}
        self.pin2net, self.nets = {}, {}
        for n in root.find('nets'):
            ni = pcbnew.NETINFO_ITEM(b, n.get('name')); b.Add(ni); self.nets[n.get('name')] = ni
            for x in n: self.pin2net[(x.get('ref'), x.get('pin'))] = n.get('name')
        self.x0, self.y0, self.x1, self.y1 = box; self.s = step
        self.W = int(round((self.x1 - self.x0) / step)) + 1; self.H = int(round((self.y1 - self.y0) / step)) + 1
        self.fp, self.zrects, self.keep, self.cache = {}, [], [], {}
    def n(self, name): return self.nets[name] if name in self.nets else self.nets['/' + self.prefix + name]
    # ---- placement
    def place(self, ref, x, y, a=0, fpdir='/usr/share/kicad/footprints'):
        c = self.comps[ref]; lib, name = c.find('footprint').text.split(':')
        f = pcbnew.FootprintLoad(f'{fpdir}/{lib}.pretty', name); assert f, name
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(ref); f.SetValue(c.find('value').text)
        f.SetPath(pcbnew.KIID_PATH('/' + c.find('tstamps').text.split()[0]))
        for fl in c.find('fields') if c.find('fields') is not None else []:
            if fl.get('name') not in ('Footprint', 'Datasheet', 'Description') and fl.text:
                f.SetField(fl.get('name'), fl.text); f.GetField(fl.get('name')).SetVisible(False)
        if any(q.get('name') == 'dnp' for q in c.findall('property')): f.SetDNP(True)
        self.b.Add(f); f.SetPosition(V(OX + x, OY + y)); f.SetOrientationDegrees(a)
        for p in f.Pads():
            k = (ref, p.GetNumber())
            if k in self.pin2net: p.SetNet(self.nets[self.pin2net[k]])
        self.fp[ref] = f; return f
    def pad(self, ref, num): return next(p for p in self.fp[ref].Pads() if p.GetNumber() == str(num))
    def pos(self, ref, num):
        p = self.pad(ref, num).GetPosition(); return (pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY)
    # ---- copper
    def track(self, net, pts, w=0.25, layer=F):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) == (x2, y2): continue
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(V(OX + x1, OY + y1)); t.SetEnd(V(OX + x2, OY + y2))
            t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(self.n(net)); self.b.Add(t)
    def via(self, net, x, y, d=0.6, h=0.3):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(V(OX + x, OY + y)); v.SetWidth(MM(d)); v.SetDrill(MM(h))
        v.SetNet(self.n(net)); self.b.Add(v)
    def zone(self, net, pts, layer=F, prio=1, solid=True, clr=None, minw=0.25):
        z = pcbnew.ZONE(self.b); z.SetLayer(layer); z.SetNet(self.n(net)); z.SetAssignedPriority(prio)
        o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(MM(OX + x), MM(OY + y))
        z.SetLocalClearance(MM(clr or self.CLR)); z.SetMinThickness(MM(minw))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z); return z
    def nopour(self, x0, y0, x1, y1, layer=F):
        """keep pours out of a rectangle (Kelvin routes); tracks and pads stay allowed"""
        z = pcbnew.ZONE(self.b); z.SetLayer(layer); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True)
        for f in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints): f(False)
        o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(MM(OX + x), MM(OY + y))
        self.b.Add(z)
    def fill(self): self.b.BuildConnectivity(); pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones()); self.b.BuildConnectivity()
    # ---- grid router
    def _stamp(self, grid, poly, name):
        bb = poly.BBox(); s, W = self.s, self.W
        i0 = max(0, int((pcbnew.ToMM(bb.GetLeft()) - OX - self.x0) / s) - 1); i1 = min(W - 1, int((pcbnew.ToMM(bb.GetRight()) - OX - self.x0) / s) + 1)
        j0 = max(0, int((pcbnew.ToMM(bb.GetTop()) - OY - self.y0) / s) - 1); j1 = min(self.H - 1, int((pcbnew.ToMM(bb.GetBottom()) - OY - self.y0) / s) + 1)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                k = j * W + i; g = grid.get(k)
                if g == name or g == '*': continue
                if poly.Contains(V(OX + self.x0 + i * s, OY + self.y0 + j * s)): grid[k] = name if g is None else '*'
    def _maps(self, w, vd, zones):
        T = {F: {}, B: {}}; VV = {}
        items = [p for f in self.b.GetFootprints() for p in f.Pads()] + list(self.b.GetTracks())
        for it in items:
            nm = it.GetNetname() or '#'
            for L in (F, B):
                if not it.IsOnLayer(L): continue
                if hasattr(it, 'GetNumber') and it.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and not it.IsOnCopperLayer(): continue
                for tag, g, r in ((L, T[L], w / 2), ('via', VV, vd / 2)):
                    key = (it.m_Uuid.AsString(), L, tag, r)
                    if key not in self.cache:                       # shapes do not move once routing has started
                        ps = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(ps, L, MM(self.CLR + r + 0.005), MM(0.01), pcbnew.ERROR_OUTSIDE)
                        t = {}; self._stamp(t, ps, nm); self.cache[key] = list(t)
                    for k in self.cache[key]:
                        o = g.get(k); g[k] = nm if o is None or o == nm else '*'
        for z in zones:
            nm = z.GetNetname(); L = z.GetFirstLayer()
            for tag, g, r in (('t', T[L], w / 2), ('v', VV, vd / 2)):
                key = ('zone', z.m_Uuid.AsString(), tag, r)
                if key not in self.cache:
                    ps = pcbnew.SHAPE_POLY_SET(z.Outline()); ps.Inflate(MM(self.CLR + r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01)); q = {}; self._stamp(q, ps, nm); self.cache[key] = list(q)
                for k in self.cache[key]:
                    o = g.get(k); g[k] = nm if o is None or o == nm else '*'
        key = ('keep', len(self.keep))
        if key not in self.cache:
            kt = {F: set(), B: set(), 'v': set()}
            for (x0, y0, x1, y1, L) in self.keep:
                for j in range(int((y0 - self.y0) / self.s), int((y1 - self.y0) / self.s) + 1):
                    for i in range(int((x0 - self.x0) / self.s), int((x1 - self.x0) / self.s) + 1):
                        k = j * self.W + i; kt['v'].add(k)
                        if L in (F, 'all'): kt[F].add(k)
                        if L in (B, 'all'): kt[B].add(k)
            self.cache[key] = {n: dict.fromkeys(v, '*') for n, v in kt.items()}
        K = self.cache[key]; T[F].update(K[F]); T[B].update(K[B]); VV.update(K['v'])
        return T, VV
    def route(self, net, a, b, w=0.25, vd=0.6, viacost=25, bcost=1.3, la=F, lb=F):
        """a,b: points (x,y) on layers la/lb. Pours of other nets are obstacles."""
        nm = self.n(net).GetNetname(); zones = [z for z in self.b.Zones() if z.GetNetname() != 'GND' and not z.GetIsRuleArea()]
        T, VV = self._maps(w, vd, zones); s, W, H = self.s, self.W, self.H
        own = set()                                          # no via inside a pad of the same net
        for f in self.fp.values():
            for p in f.Pads():
                if self.novip and p.GetNetname() == nm:
                    c, r = p.GetBoundingBox(), vd / 2 + 0.05; x1, x2, y1, y2 = [pcbnew.ToMM(k) for k in (c.GetLeft(), c.GetRight(), c.GetTop(), c.GetBottom())]
                    for j in range(int((y1 - r - OY - self.y0) / s), int((y2 + r - OY - self.y0) / s) + 2):
                        for i in range(int((x1 - r - OX - self.x0) / s), int((x2 + r - OX - self.x0) / s) + 2): own.add((i, j))
        cell = lambda p: (int(round((p[0] - self.x0) / s)), int(round((p[1] - self.y0) / s)))
        have = set()
        if self.viagap:
            for t in self.b.GetTracks():
                if not isinstance(t, pcbnew.PCB_VIA): continue
                c = cell((pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY))
                own |= {(c[0] + i, c[1] + j) for i in range(-9, 10) for j in range(-9, 10) if math.hypot(i, j) * s < .85}
                if t.GetNetname() == nm: have.add(c)
            own -= have
        ca, cb = cell(a), cell(b)
        st, go = (ca[0], ca[1], la), (cb[0], cb[1], lb)
        okT = lambda i, j, L: 0 <= i < W and 0 <= j < H and T[L].get(j * W + i, nm) == nm
        h = lambda i, j: 10 * max(abs(i - cb[0]), abs(j - cb[1])) + 4 * min(abs(i - cb[0]), abs(j - cb[1]))
        dist, prev, pq = {(st, -1): 0}, {}, [(h(*ca), 0, st, -1)]
        D = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
        end = None
        while pq:
            f, g, n, d0 = heapq.heappop(pq)
            if g > dist.get((n, d0), 1e18): continue
            if n == go: end = (n, d0); break
            i, j, L = n; m = 1 if L == F else bcost
            for d, (dx, dy, c) in enumerate(D):
                if d0 >= 0 and dx * D[d0][0] + dy * D[d0][1] < 0: continue
                q = (i + dx, j + dy, L)
                if not okT(*q): continue
                ng = g + c * m + (0 if d0 in (-1, d) else 6)
                if ng < dist.get((q, d), 1e18):
                    dist[(q, d)] = ng; prev[(q, d)] = (n, d0); heapq.heappush(pq, (ng + h(q[0], q[1]), ng, q, d))
            q = (i, j, B if L == F else F)
            if VV.get(j * W + i, nm) == nm and okT(*q) and (i, j) not in own:
                ng = g + viacost * 10
                if ng < dist.get((q, -1), 1e18):
                    dist[(q, -1)] = ng; prev[(q, -1)] = (n, d0); heapq.heappush(pq, (ng + h(i, j), ng, q, -1))
        if end is None: print('ROUTE FAIL', net, a, b); return False
        path = [end]
        while path[-1] in prev: path.append(prev[path[-1]])
        path = [p[0] for p in reversed(path)]
        xy = lambda n: (round(self.x0 + n[0] * s, 3), round(self.y0 + n[1] * s, 3))
        seg = [a]; cur = path[0][2]
        for u, v in zip(path, path[1:]):
            if u[2] != v[2]:
                seg.append(xy(u)); self._poly(net, seg, w, u[2]); (u[:2] in have) or self.via(net, *xy(u), d=vd); seg = [xy(v)]; cur = v[2]
            else: seg.append(xy(v))
        seg.append(b); self._poly(net, seg, w, cur); return True
    def _poly(self, net, pts, w, L):
        o = []
        for p in pts:
            if o and abs(o[-1][0] - p[0]) + abs(o[-1][1] - p[1]) < 1e-6: continue
            if len(o) >= 2:
                (x0, y0), (x1, y1) = o[-2], o[-1]
                if abs((x1 - x0) * (p[1] - y1) - (y1 - y0) * (p[0] - x1)) < 1e-9 and (x1 - x0) * (p[0] - x1) + (y1 - y0) * (p[1] - y1) > 0: o.pop()
            o.append(p)
        self.track(net, o, w, L)
    def gnd_vias(self, pads, d=0.6, reach=2.2, net='GND', w=0.4):
        """one via next to each GND pad, linked by a short track"""
        for ref, num in pads:
            zones = [z for z in self.b.Zones() if z.GetNetname() != 'GND' and not z.GetIsRuleArea()]
            T, VV = self._maps(w, d, zones); x, y = self.pos(ref, num); best = None
            p = self.pad(ref, num); ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, F, MM(d / 2 + 0.05), MM(0.01), pcbnew.ERROR_OUTSIDE)
            for j in range(self.H):
                yy = self.y0 + j * self.s
                if abs(yy - y) > reach: continue
                for i in range(self.W):
                    xx = self.x0 + i * self.s; r = math.hypot(xx - x, yy - y)
                    if r > reach or (best and r >= best[0]): continue
                    k = j * self.W + i
                    if VV.get(k, net) != net or ps.Contains(V(OX + xx, OY + yy)): continue
                    if any(isinstance(t, pcbnew.PCB_VIA) and math.hypot(pcbnew.ToMM(t.GetPosition().x) - OX - xx, pcbnew.ToMM(t.GetPosition().y) - OY - yy) < 0.85 for t in self.b.GetTracks()): continue
                    n = max(2, int(r / 0.1))
                    if all(T[F].get(int(round((y + (yy - y) * t / n - self.y0) / self.s)) * self.W + int(round((x + (xx - x) * t / n - self.x0) / self.s)), net) == net for t in range(n + 1)):
                        best = (r, xx, yy)
            if best: self.via(net, best[1], best[2], d); self.track(net, [(x, y), best[1:]], w)
            else: print('NO GND VIA', ref, num)
    def text(self, s, x, y, size=1.0, th=0.15):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetPosition(V(OX + x, OY + y)); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(V(size, size)); t.SetTextThickness(MM(th)); self.b.Add(t)
    def stitch(self, pts, edge, d=0.6):
        """add GND vias at the listed points where they fit"""
        zones = [z for z in self.b.Zones() if z.GetNetname() != 'GND' and not z.GetIsRuleArea()]; n = 0
        T, VV = self._maps(0.4, d, zones)
        lim = pcbnew.SHAPE_POLY_SET(); lim.NewOutline()
        for x, y in edge: lim.Append(MM(OX + x), MM(OY + y))
        lim.Deflate(MM(0.6), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01))
        for x, y in pts:
            if not lim.Contains(V(OX + x, OY + y)): continue
            k = int(round((y - self.y0) / self.s)) * self.W + int(round((x - self.x0) / self.s))
            if VV.get(k) not in (None,): continue
            if any(isinstance(t, pcbnew.PCB_VIA) and math.hypot(pcbnew.ToMM(t.GetPosition().x) - OX - x, pcbnew.ToMM(t.GetPosition().y) - OY - y) < 0.85 for t in self.b.GetTracks()): continue
            self.via('GND', x, y, d); n += 1
        print('stitching vias', n)
    # ---- silkscreen references
    def refs(self, size=0.8, th=0.15, manual={}, clear_text=False):
        obs = []
        if clear_text: obs += [g.GetBoundingBox() for g in self.b.GetDrawings() if isinstance(g, pcbnew.PCB_TEXT)]
        for f in self.b.GetFootprints():
            for p in f.Pads(): obs.append(p.GetBoundingBox())
            for g in f.GraphicalItems():
                if g.GetLayer() == pcbnew.F_SilkS and not isinstance(g, pcbnew.PCB_TEXT): obs.append(g.GetBoundingBox())
        obs = [(pcbnew.ToMM(o.GetLeft()), pcbnew.ToMM(o.GetTop()), pcbnew.ToMM(o.GetRight()), pcbnew.ToMM(o.GetBottom())) for o in obs]
        vias = [t for t in self.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
        for t in vias:
            c = t.GetPosition(); obs.append((pcbnew.ToMM(c.x) - .3, pcbnew.ToMM(c.y) - .3, pcbnew.ToMM(c.x) + .3, pcbnew.ToMM(c.y) + .3))
        for ref, f in sorted(self.fp.items(), key=lambda kv: kv[1].GetCourtyard(F).BBox().GetWidth()):
            t = f.Reference(); t.SetTextSize(V(size, size)); t.SetTextThickness(MM(th)); t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True); f.Value().SetVisible(False)
            t.SetKeepUpright(True); t.SetTextAngleDegrees(0)
            c = f.GetCourtyard(F).BBox(); cx, cy = pcbnew.ToMM(c.GetCenter().x), pcbnew.ToMM(c.GetCenter().y); hw, hh = pcbnew.ToMM(c.GetWidth()) / 2, pcbnew.ToMM(c.GetHeight()) / 2
            w = len(ref) * size * 0.95 / 2 + 0.1; q = size / 2 + 0.12; best = None
            for i in range(-60, 61):
                for j in range(-60, 61):
                    x, y = cx + i * 0.1, cy + j * 0.1
                    out = max(abs(x - cx) - hw - w, abs(y - cy) - hh - q)
                    if out > 1.2: continue
                    r = (x - w, y - q, x + w, y + q)
                    if any(r[0] < o[2] and r[2] > o[0] and r[1] < o[3] and r[3] > o[1] for o in obs): continue
                    sc = abs(out) * 2 + 0.3 * math.hypot(x - cx, y - cy)
                    if best is None or sc < best[0]: best = (sc, x, y, r)
            if ref in manual:
                x, y, *a = manual[ref]; x += OX; y += OY; best = (0, x, y, (x - w, y - q, x + w, y + q))
                if a: t.SetTextAngleDegrees(a[0]); best = (0, x, y, (x - q, y - w, x + q, y + w))
            if best: t.SetPosition(V(best[1], best[2])); obs.append(best[3])
            else: print('no room for ref', ref); t.SetLayer(pcbnew.F_Fab)
