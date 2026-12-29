"""Everything that needs KiCad's Python: reads a generated project and its block layouts, writes the placed board."""
import collections, glob, json, os, re, subprocess, sys, uuid
import pcbnew as pn

NS = uuid.UUID('5b1d7b0e-6f0e-5c44-9d0c-3f6f0a3b8f11')      # the board generator names its symbols with this
mm, to_mm = pn.FromMM, pn.ToMM
RULES = dict(min_clearance=0.127, min_track_width=0.127, min_copper_edge_clearance=0.3, min_hole_clearance=0.2, min_hole_to_hole=0.25, min_via_diameter=0.5, min_through_hole_diameter=0.3)   # JLCPCB standard
ORIGIN = 50.0                                               # position of the core area on the KiCad sheet, mm

# -------- netlist
TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)
def parse(text):
    stack, cur = [], []
    for a, b, q, w in TOKEN.findall(text):
        if a: stack.append(cur); cur = []
        elif b: done, cur = cur, stack.pop(); cur.append(done)
        else: cur.append(w if w else re.sub(r'\\(.)', r'\1', q))
    return cur[0]
def kids(e, name): return [x for x in e if isinstance(x, list) and x and x[0] == name]
def val(e, name): k = kids(e, name); return k[0][1] if k and len(k[0]) > 1 else ''

def sides(b): return [to_mm(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())]

def kicad_cli():
    near = os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe')
    return near if os.path.exists(near) else 'kicad-cli'

def footprint_folders(lib):
    """{library name: folder}: the project's own libraries win over KiCad's."""
    out = {}
    std = [os.environ[k] for k in os.environ if re.match(r'KICAD\d*_FOOTPRINT_DIR$', k)] + ['/usr/share/kicad/footprints',
           os.path.join(os.path.dirname(sys.executable), '..', 'share', 'kicad', 'footprints'), '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints']
    for d in std + [os.path.join(lib, '*')]:
        for p in glob.glob(os.path.join(d, '*.pretty')): out[os.path.basename(p)[:-7]] = p
    return out

def read_project(folder, lib, tmp):
    """Returns the parts with their pads, and the existing layout of every block, in mm."""
    name = next(os.path.basename(f)[:-10] for f in sorted(glob.glob(os.path.join(folder, '*.kicad_pro'))))
    net = os.path.join(tmp, name + '.net')
    subprocess.run([kicad_cli(), 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, os.path.join(folder, name + '.kicad_sch')], check=True, capture_output=True)
    tree = parse(open(net, encoding='utf-8').read()); pad = {}; kind = {}; classes = {}
    for n in kids(kids(tree, 'nets')[0], 'net'):
        classes[val(n, 'name')] = val(n, 'class')
        for d in kids(n, 'node'): pad[val(d, 'ref'), val(d, 'pin')] = val(n, 'name'); kind[val(d, 'ref'), val(d, 'pin')] = val(d, 'pintype')
    fps = footprint_folders(lib); parts = {}; symbol = {}
    for c in kids(kids(tree, 'components')[0], 'comp'):
        ref, fid = val(c, 'ref'), val(c, 'footprint')
        if not fid: print(f'note: {ref} has no footprint and is left out'); continue
        lb, fn = fid.split(':', 1)
        if lb not in fps: sys.exit(f'footprint library {lb} not found (needed by {ref})')
        f = pn.FootprintLoad(fps[lb], fn)
        if f is None: sys.exit(f'footprint {fid} not found (needed by {ref})')
        sheet = kids(c, 'sheetpath')[0]; ts = kids(c, 'tstamps')[0][1:]
        for t in ts: symbol[t] = ref
        pads = []
        for p in f.Pads():
            b = p.GetBoundingBox(); q = p.GetPosition()
            pads.append(dict(num=p.GetNumber(), x=to_mm(q.x), y=to_mm(q.y), w=to_mm(b.GetWidth()), h=to_mm(b.GetHeight()), net=pad.get((ref, p.GetNumber()), ''), type=kind.get((ref, p.GetNumber()), '')))
        cy = f.GetCourtyard(pn.F_CrtYd)
        if cy.OutlineCount(): box = sides(cy.BBox())
        else: box = [min(p['x'] - p['w'] / 2 for p in pads) - .25, min(p['y'] - p['h'] / 2 for p in pads) - .25, max(p['x'] + p['w'] / 2 for p in pads) + .25, max(p['y'] + p['h'] / 2 for p in pads) + .25]
        fields = {val(x, 'name'): x[2] if len(x) > 2 else '' for x in kids(kids(c, 'fields')[0], 'field')} if kids(c, 'fields') else {}
        parts[ref] = dict(ref=ref, value=val(c, 'value'), fp=fid, sheet=val(sheet, 'names').strip('/'), path=val(sheet, 'tstamps') + ts[0], fields=fields, box=box, pads=pads,
                          flags={val(x, 'name') for x in kids(c, 'property')})
    plan = json.load(open(os.path.join(folder, 'plan.json'), encoding='utf-8')); blocks = {k: v['block'] for k, v in plan['blocks'].items()}
    where = {os.path.basename(os.path.dirname(f))[:-12]: f for f in glob.glob(os.path.join(lib, '**', '*.kicad_block', '*.kicad_pcb'), recursive=True)}
    macros = {}; missing = []
    for inst, blk in blocks.items():
        refs = {r for r, p in parts.items() if p['sheet'] == inst}
        if not refs: continue
        if blk not in where: missing.append(blk); continue
        brd = pn.LoadBoard(where[blk]); pos = {}; edges = []; seen = collections.defaultdict(collections.Counter)
        for f in brd.GetFootprints():
            ref = symbol.get(str(uuid.uuid5(NS, '/'.join((name, 'item', inst, f.GetPath().AsString().split('/')[-1])))))
            edges.append(sides(f.GetCourtyard(pn.F_CrtYd).BBox()))        # copied to plain numbers at once: KiCad frees these objects
            if ref not in refs or str(f.GetFPID().GetLibItemName()) != parts[ref]['fp'].split(':')[1] or f.IsFlipped(): continue
            pos[ref] = [to_mm(f.GetPosition().x), to_mm(f.GetPosition().y), f.GetOrientationDegrees()]
            byn = {p['num']: p['net'] for p in parts[ref]['pads']}
            for p in f.Pads():
                if p.GetNetname(): seen[p.GetNetname()][byn.get(p.GetNumber(), '')] += 1
        edges += [sides(t.GetBoundingBox()) for t in brd.GetTracks()]; edges = [e for e in edges if e[2] > e[0]]
        box = [f(e[i] for e in edges) for i, f in enumerate((min, min, max, max))]
        if set(pos) != refs: missing.append(f'{blk} (its layout does not match the schematic: {sorted(refs - set(pos))[:4]})'); continue
        nets = {k: v.most_common(1)[0][0] for k, v in seen.items()}
        macros[inst] = dict(pcb=where[blk], parts=pos, box=box, nets=nets, layers=brd.GetCopperLayerCount(), exits=exits(brd, nets))
    return dict(name=name, folder=folder, parts=parts, blocks=blocks, macros=macros, missing=missing, fps=fps, classes=classes, layers=4 if any(m['layers'] > 2 for m in macros.values()) else 2)

def exits(brd, nets):
    """{net: points where the block's own tracks end in the open}: the place where a connection to the rest of the board starts."""
    ends = collections.Counter(); at = {}; out = collections.defaultdict(list); tracks = [t for t in brd.GetTracks() if t.GetClass() != 'PCB_VIA']; vias = [t for t in brd.GetTracks() if t.GetClass() == 'PCB_VIA']
    for t in tracks:
        for q in (t.GetStart(), t.GetEnd()): k = (q.x, q.y, t.GetLayer()); ends[k] += 1; at[k] = t
    pads = collections.defaultdict(list); lines = collections.defaultdict(list)
    for q in brd.GetPads(): pads[q.GetNetname()].append(q)
    for t in tracks + vias: lines[t.GetNetname()].append(t)
    for (x, y, l), n in ends.items():
        t = at[x, y, l]; name = t.GetNetname(); q = pn.VECTOR2I(x, y)
        if n == 1 and nets.get(name) and not any(d.IsOnLayer(l) and d.HitTest(q) for d in pads[name]) and not any(u.IsOnLayer(l) and u.HitTest(q) for u in lines[name] if u.m_Uuid.AsString() != t.m_Uuid.AsString()): out[nets[name]].append((to_mm(x), to_mm(y)))
    return dict(out)

# -------- board
def write_board(prj, folder, out, W, top, bottom, pos, stamp, holes, layers=2):
    """pos: {ref: (x, y, angle)}, stamp: blocks whose tracks are copied (name, centre x, y, turn), holes: M3 centres."""
    V = lambda x, y: pn.VECTOR2I(mm(x + ORIGIN), mm(y + ORIGIN))
    b = pn.NewBoard(out); b.SetCopperLayerCount(layers)
    nets = {}
    def net(n):
        if n not in nets: nets[n] = pn.NETINFO_ITEM(b, n); b.Add(nets[n])
        return nets[n]
    net('GND')
    e = pn.PCB_SHAPE(b, pn.SHAPE_T_RECT); e.SetLayer(pn.Edge_Cuts); e.SetStart(V(0, -top)); e.SetEnd(V(W, bottom)); e.SetWidth(mm(0.1)); b.Add(e)
    def load(fid): lb, fn = fid.split(':', 1); f = pn.FootprintLoad(prj['fps'][lb], fn); f.SetFPID(pn.LIB_ID(lb, fn)); return f
    for r in sorted(prj['parts'], key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))):
        p = prj['parts'][r]; f = load(p['fp']); x, y, a = pos[r]
        f.SetReference(r); f.SetValue(p['value']); f.SetPath(pn.KIID_PATH(p['path'])); f.SetSheetname('/' + p['sheet'] + '/')
        f.SetDNP('dnp' in p['flags']); f.SetExcludedFromBOM('exclude_from_bom' in p['flags'])
        for k, v in p['fields'].items():
            if k not in ('Reference', 'Value', 'Footprint'): f.SetField(k, v)
        for q in f.GetFields():
            if not q.IsReference(): q.SetVisible(False)
        b.Add(f); f.SetPosition(V(x, y)); f.SetOrientationDegrees(a); byn = {q['num']: q['net'] for q in p['pads']}
        for q in f.Pads():
            if byn.get(q.GetNumber()): q.SetNet(net(byn[q.GetNumber()]))
        f.Reference().SetTextSize(pn.VECTOR2I(mm(0.8), mm(0.8))); f.Reference().SetTextThickness(mm(0.12))
    texts(b, prj, pos, stamp, V)
    for i, (x, y) in enumerate(holes):
        f = load('MountingHole:MountingHole_3.2mm_M3'); f.SetReference(f'H{i + 1}'); f.SetAttributes(f.GetAttributes() | pn.FP_BOARD_ONLY | pn.FP_EXCLUDE_FROM_BOM | pn.FP_EXCLUDE_FROM_POS_FILES)
        f.Reference().SetVisible(False); b.Add(f); f.SetPosition(V(x, y))
    pads = collections.Counter(q['net'] for p in prj['parts'].values() for q in p['pads'])
    for s, x, y, a in stamp:
        m = prj['macros'][s]; src = pn.LoadBoard(m['pcb']); cx, cy = mm((m['box'][0] + m['box'][2]) / 2), mm((m['box'][1] + m['box'][3]) / 2); o = V(x, y)
        T = lambda q: turned(q.x - cx, q.y - cy, a, o)
        for t in list(src.GetTracks()) + [z for z in src.Zones() if z.GetNetname() != 'GND' or z.IsOnLayer(pn.F_Cu)]:
            n = m['nets'].get(t.GetNetname()); kind = t.GetClass(); area = kind == 'ZONE' and t.GetIsRuleArea()
            if not area and (not n or (kind != 'ZONE' and pads[n] < 2)): continue             # tracks of unused pins are left out
            if kind == 'PCB_VIA': k = pn.PCB_VIA(b); k.SetPosition(T(t.GetPosition())); k.SetDrill(t.GetDrillValue()); k.SetWidth(t.GetWidth(pn.F_Cu))
            elif kind in ('PCB_TRACK', 'PCB_ARC'):
                k = (pn.PCB_ARC if kind == 'PCB_ARC' else pn.PCB_TRACK)(b); k.SetStart(T(t.GetStart())); k.SetEnd(T(t.GetEnd())); k.SetWidth(t.GetWidth()); k.SetLayer(t.GetLayer())
                if kind == 'PCB_ARC': k.SetMid(T(t.GetMid()))
            else:
                k = pn.ZONE(b); k.SetLayerSet(t.GetLayerSet()); k.SetLocalClearance(mm(0.15) if m['layers'] > 2 else mm(0.2)); k.SetMinThickness(t.GetMinThickness()); k.SetPadConnection(t.GetPadConnection()); k.SetAssignedPriority(5 + t.GetAssignedPriority())
                for i in range(t.Outline().OutlineCount()):
                    k.Outline().NewOutline(); l = t.Outline().Outline(i)
                    for j in range(l.PointCount()): q = T(l.CPoint(j)); k.Outline().Append(q.x, q.y)
                if area: k.SetIsRuleArea(True); k.SetDoNotAllowTracks(t.GetDoNotAllowTracks()); k.SetDoNotAllowVias(t.GetDoNotAllowVias()); k.SetDoNotAllowPads(t.GetDoNotAllowPads()); k.SetDoNotAllowFootprints(t.GetDoNotAllowFootprints()); k.SetDoNotAllowZoneFills(t.GetDoNotAllowZoneFills())
            if not area: k.SetNet(net(n))
            b.Add(k)
    plane(b, pn.B_Cu, 'GND')
    if layers > 2:                                        # ground on the second layer, the most used supply on the third
        rails = [n for n in pads if re.match(r'^(/.*)?\+\d', n)]
        plane(b, pn.In1_Cu, 'GND', 0.15)
        if rails: plane(b, pn.In2_Cu, max(rails, key=lambda n: (pads[n], n)), 0.15)
    b.Save(out)
    pro = json.load(open(os.path.join(folder, prj['name'] + '.kicad_pro'), encoding='utf-8'))
    d = pro.setdefault('board', {}).setdefault('design_settings', {}); d.setdefault('rules', {}).update(RULES)
    def rules(): json.dump(pro, open(out[:-10] + '.kicad_pro', 'w', encoding='utf-8'), indent=2)
    rules(); b = pn.LoadBoard(out); pn.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out); rules()      # saving a board rewrites the project file
    gap = tightest(out); low = RULES['min_clearance']
    if gap is not None and gap >= low - 1e-6:             # the rule must not be stricter than the copper inside the blocks
        gap = max(low, int(gap * 1000) / 1000)
        for c in pro.get('net_settings', {}).get('classes', []):
            if c.get('clearance') and c['clearance'] > gap: c['clearance'] = gap
        rules()
    else: gap = None
    return gap

def tightest(out):
    """Smallest clearance that breaks a net class rule, or None. Before routing, all of them lie inside the block layouts."""
    f = out[:-10] + '.check.json'
    try:
        subprocess.run([kicad_cli(), 'pcb', 'drc', '--format', 'json', '--severity-error', '-o', f, out], check=True, capture_output=True)
        return min((float(m.group(1)) for v in json.load(open(f, encoding='utf-8'))['violations'] if v['type'] == 'clearance' for m in [re.search(r'actual ([\d.]+) mm', v['description'])] if m), default=None)
    finally:
        if os.path.exists(f): os.remove(f)

def texts(b, prj, pos, stamp, V):
    """Reference texts go to a free spot beside their part, or are hidden when there is none. Edge connectors get their function and pin names."""
    fps = {f.GetReference(): f for f in b.GetFootprints()}; no = []                # taken areas, mm
    for f in fps.values():
        no += [sides(p.GetBoundingBox()) for p in f.Pads()] + [sides(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() == pn.F_SilkS]
    for s, x, y, a in stamp: no += [[to_mm(q.x) - .3, to_mm(q.y) - .3, to_mm(q.x) + .3, to_mm(q.y) + .3] for q in via_spots(prj, s, x, y, a, V)]
    edge = sides(b.GetBoardEdgesBoundingBox()) if b.GetBoardEdgesBoundingBox().GetWidth() else None
    def free(q): return (edge is None or (q[0] > edge[0] + .3 and q[1] > edge[1] + .3 and q[2] < edge[2] - .3 and q[3] < edge[3] - .3)) and not any(q[0] < t[2] + .12 and q[2] > t[0] - .12 and q[1] < t[3] + .12 and q[3] > t[1] - .12 for t in no)
    used = set()
    for c in json.load(open(os.path.join(prj['folder'], 'plan.json'), encoding='utf-8')).get('connectors', []):
        names = [p[0] for p in c['pins']]; own = [r for r, p in prj['parts'].items() if p['sheet'] == 'CONNECTORS' and r not in used and [q['net'].strip('/') for q in sorted(p['pads'], key=lambda q: int(q['num'] or 0))] == [n[1].strip('/') for n in c['pins']]]
        if not own: continue
        used.add(own[0]); f = fps[own[0]]; q = sides(f.GetCourtyard(pn.F_CrtYd).BBox()); down = q[1] < ORIGIN; pads = {p.GetNumber(): p.GetPosition() for p in f.Pads()}   # top strip: text below the part
        def put(t, x, y, size, turn=0):
            k = pn.PCB_TEXT(b); k.SetText(t); k.SetLayer(pn.F_SilkS); k.SetTextSize(pn.VECTOR2I(mm(size), mm(size))); k.SetTextThickness(mm(size * .15)); k.SetTextAngleDegrees(turn)
            for d in range(9):
                k.SetPosition(pn.VECTOR2I(mm(x), mm(y + (d if down else -d) * .25))); u = sides(k.GetBoundingBox())
                if free(u): no.append(u); b.Add(k); return
        base = q[3] + .8 if down else q[1] - .8
        for i, n in enumerate(names):
            if str(i + 1) in pads: put(n, to_mm(pads[str(i + 1)].x), base, 0.8 if len(names) < 5 else 0.7, 0 if len(names) < 5 else 90)
        put(c['title'], (q[0] + q[2]) / 2, base + (1.2 if down else -1.2), 1.0)
    for r, f in sorted(fps.items(), key=lambda k: (k[0][0] not in 'JU', k[0])):
        t = f.Reference(); t.SetTextAngleDegrees(0); b0 = f.GetCourtyard(pn.F_CrtYd).BBox(); q = sides(b0); u = sides(t.GetBoundingBox()); w, h = u[2] - u[0], u[3] - u[1]; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; spots = []
        for turn, (a, c) in ((0, (w, h)), (90, (h, w))):
            for g in (0, .4, .9):
                for k in (0, -.5, .5, -1, 1): spots += [(turn, cx + k, q[1] - c / 2 + .1 - g), (turn, cx + k, q[3] + c / 2 - .1 + g), (turn, q[0] - a / 2 + .1 - g, cy + k), (turn, q[2] + a / 2 - .1 + g, cy + k)]
        for turn, x, y in spots:
            a, c = (w, h) if turn == 0 else (h, w); z = [x - a / 2, y - c / 2, x + a / 2, y + c / 2]
            if free(z): t.SetTextAngleDegrees(turn); t.SetPosition(pn.VECTOR2I(mm(x), mm(y))); no.append(z); break
        else: t.SetVisible(False); t.SetPosition(pn.VECTOR2I(mm(cx), mm(cy)))

def via_spots(prj, s, x, y, a, V):
    m = prj['macros'][s]; o = V(x, y); cx, cy = mm((m['box'][0] + m['box'][2]) / 2), mm((m['box'][1] + m['box'][3]) / 2); out = []
    for t in pn.LoadBoard(m['pcb']).GetTracks():
        if t.GetClass() == 'PCB_VIA': q = t.GetPosition(); out.append(turned(q.x - cx, q.y - cy, a, o))
    return out
def turned(u, v, a, o):
    u, v = {0: (u, v), 90: (v, -u), 180: (-u, -v), 270: (-v, u)}[round(a) % 360]
    return pn.VECTOR2I(int(o.x + u), int(o.y + v))

def plane(b, layer, net, gap=0.25):
    """Copper area over the whole board on one layer."""
    r = b.GetBoardEdgesBoundingBox(); d = mm(0.4); z = pn.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetLocalClearance(mm(gap)); z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pn.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3)); z.Outline().NewOutline()
    for x, y in ((r.GetLeft() + d, r.GetTop() + d), (r.GetRight() - d, r.GetTop() + d), (r.GetRight() - d, r.GetBottom() - d), (r.GetLeft() + d, r.GetBottom() - d)): z.Outline().Append(x, y)
    b.Add(z); return z
