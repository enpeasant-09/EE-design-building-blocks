"""Fusion script: part-accurate STEP models for Chinmay_3D.3dshapes.

Run inside Fusion. Set ONLY_SET (list of names) before exec to build a subset.
Units mm, KiCad model axes (x right, y up = minus KiCad board y, z up, z=0 board).
Only documents created here are closed; any other open document is left alone.
Dimensions: maker's drawing named in each function; nominal, or the maximum
where the drawing gives only a maximum.
"""
import adsk.core, adsk.fusion, math, os

OUTDIR = r'C:/Users/crmar/Documents/Chinmay_LIB/Chinmay_3D.3dshapes'
ONLY = globals().get('ONLY_SET', [])
P3, V3 = adsk.core.Point3D.create, adsk.core.Vector3D.create
T = adsk.fusion.TemporaryBRepManager.get()
BT = adsk.fusion.BooleanTypes
K, M, CU, W, G = 'black', 'metal', 'copper', 'white', 'grey'
LOOKS = {K: 'Plastic - Matte (Black)', M: 'Nickel - Satin', CU: 'Copper - Polished',
         W: 'Plastic - Matte (White)', G: 'Paint - Enamel Glossy (Dark Grey)'}


def obb(c, a, b, sa, sb, sc):
    return T.createBox(adsk.core.OrientedBoundingBox3D.create(
        P3(*[v / 10 for v in c]), V3(*a), V3(*b), sa / 10, sb / 10, sc / 10))

def box(x0, x1, y0, y1, z0, z1):
    return obb(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, z1 - z0)

def cyl(x, y, z0, z1, r):
    return T.createCylinderOrCone(P3(x / 10, y / 10, z0 / 10), r / 10, P3(x / 10, y / 10, z1 / 10), r / 10)

def cylx(y, z, x0, x1, r):
    return T.createCylinderOrCone(P3(x0 / 10, y / 10, z / 10), r / 10, P3(x1 / 10, y / 10, z / 10), r / 10)

def _op(a, tools, kind):
    for t in tools:
        if not T.booleanOperation(a, t, kind):
            raise RuntimeError('boolean failed')
    return a

def cut(a, *t): return _op(a, t, BT.DifferenceBooleanType)
def add(a, *t): return _op(a, t, BT.UnionBooleanType)
def common(a, *t): return _op(a, t, BT.IntersectionBooleanType)

def rbox(w, l, r, z0, z1):
    a = box(-w / 2 + r, w / 2 - r, -l / 2, l / 2, z0, z1)
    add(a, box(-w / 2, w / 2, -l / 2 + r, l / 2 - r, z0, z1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            add(a, cyl(sx * (w / 2 - r), sy * (l / 2 - r), z0, z1, r))
    return a

def octa(w, ch, z0, z1):
    s = (w - ch) * math.sqrt(2); q = math.sqrt(0.5)
    return common(box(-w / 2, w / 2, -w / 2, w / 2, z0, z1),
                  obb((0, 0, (z0 + z1) / 2), (q, q, 0), (-q, q, 0), s, s, z1 - z0))

def draft(a, hx, hy, zb, deg):
    """lean the four sides inward by deg above z = zb"""
    c, s, S = math.cos(math.radians(deg)), math.sin(math.radians(deg)), 20
    for sg in (-1, 1):
        cut(a, obb((sg * (hx + c * S / 2), 0, zb + s * S / 2), (sg * c, 0, s), (0, 1, 0), S, S, S))
        cut(a, obb((0, sg * (hy + c * S / 2), zb + s * S / 2), (0, sg * c, s), (1, 0, 0), S, S, S))
    return a

def mark(out, body, x, y, ztop, r, col=W):
    """flush ink dot, 0.02 deep"""
    cut(body, cyl(x, y, ztop - 0.02, ztop + 1, r))
    out.append(('Mark', cyl(x, y, ztop - 0.02, ztop, r), col))


def qfn(size, h, n_side, pitch, b, L, ep, a3=0.2):
    out, H = [], size / 2
    body = box(-H, H, -H, H, 0.02, h)
    first = (n_side - 1) * pitch / 2
    n = 1
    for side in range(4):
        for i in range(n_side):
            t = first - i * pitch
            r = [(-H, -H + L, t - b / 2, t + b / 2), (-t - b / 2, -t + b / 2, -H, -H + L),
                 (H - L, H, -t - b / 2, -t + b / 2), (t - b / 2, t + b / 2, H - L, H)][side]
            lead = box(*r, 0, a3)
            cut(body, lead); out.append((f'Pin{n}', lead, M)); n += 1
    e = ep / 2; q = math.sqrt(0.5); ch = 0.3
    pad = box(-e, e, -e, e, 0, a3)
    d = (2 * e - ch) * q
    cut(pad, obb((-q * (d + 5), q * (d + 5), 0), (-q, q, 0), (q, q, 0), 10, 10, 10))
    cut(body, pad); out.append((f'Pin{n}', pad, M))
    mark(out, body, -H + 0.5, H - 0.5, h, 0.2 if size > 5 else 0.15)
    return [('Body', body, K)] + out

def rgr20():   # TI RGR0020A 4219031/B: 3.5 sq, 0.8-1.0 high, b 0.18-0.30, L 0.3-0.5, EP 2.05
    return qfn(3.5, 0.9, 5, 0.5, 0.24, 0.4, 2.05)

def rva16():   # TI RVA 4209676/B: 3.5 sq, 0.8-1.0 high, b 0.18-0.30, L 0.3-0.5; pad 2.14 from land drawing 4211274/B
    return qfn(3.5, 0.9, 4, 0.5, 0.24, 0.4, 2.14)

def rp2350():  # RP2350 datasheet fig. 147: 7 sq, A 0.85, b 0.18, L 0.40, EP 3.40
    return qfn(7.0, 0.85, 15, 0.4, 0.18, 0.4, 3.4, 0.203)

def tdson8():  # Infineon Z8B00003332 rev 03: E 6.15, E1 5.90, D 5.15, A 1.0, b 0.44, L 0.55, D2 4.3, E2 3.6, c 0.25
    out = []
    body = draft(box(-2.95, 2.95, -2.575, 2.575, 0.01, 1.0), 2.95, 2.575, 0.25, 10)
    for i in range(4):
        y = 1.905 - 1.27 * i
        out.append((f'Pin{i + 1}', box(-3.075, -2.525, y - 0.22, y + 0.22, 0, 0.25), M))
    d = box(-1.075, 2.525, -2.15, 2.15, 0, 0.25)
    for i in range(4):
        y = -1.905 + 1.27 * i
        add(d, box(2.5, 3.075, y - 0.22, y + 0.22, 0, 0.25))
    for s in (-1, 1):
        add(d, box(-1.075, -0.825, min(s * 2.1, s * 2.695), max(s * 2.1, s * 2.695), 0, 0.25))
    out.append(('Drain', d, M))
    cut(body, *[t for _, t, _ in out])
    mark(out, body, -2.2, 1.9, 1.0, 0.25)
    return [('Body', body, K)] + out

def powerdi5():  # Diodes PowerDI-5: E 6.51, E1 5.37, D 3.966, A 1.10, A2 0.381, b1 0.89, b2 1.78, L 0.85, e 1.84, D2 3.05, E2 3.549
    body = draft(box(-2.685, 2.685, -1.983, 1.983, 0.01, 1.10), 2.685, 1.983, 0.381, 10)
    k = add(box(-2.399, 1.15, -1.525, 1.525, 0, 0.381), box(-3.255, -2.3, -0.89, 0.89, 0, 0.381))
    out = [('Cathode', k, M)]
    for s in (-1, 1):
        out.append(('Anode', box(2.405, 3.255, s * 0.92 - 0.445, s * 0.92 + 0.445, 0, 0.381), M))
    cut(body, *[t for _, t, _ in out])
    cut(body, box(-2.2, -1.7, -1.7, 1.7, 1.08, 2)); out.append(('Band', box(-2.2, -1.7, -1.7, 1.7, 1.08, 1.10), W))
    return [('Body', body, K)] + out

def tmv():     # Traco TMV rev Apr 15 2026, 12 Vin: 19.5 x 6.1 x 10.2, standoff 0.5, pins 0.50 x 0.25 x 3.2; origin = pin 1
    x0, x1, y0, y1 = -4.925, 1.175, -17.4, 2.1
    body = cut(box(x0, x1, y0, y1, 0, 10.2), box(x0 - 1, x1 + 1, y0 + 0.5, y1 - 0.5, -1, 0.5))
    out = []
    for n, y in ((1, 0), (2, -2.54), (5, -10.16), (6, -12.7), (7, -15.24)):
        out.append((f'Pin{n}', box(-0.125, 0.125, y - 0.25, y + 0.25, -3.2, 0.5), M))
    cut(body, cylx(0.94, 2.0, x0 - 1, x0 + 0.02, 0.45)); out.append(('Mark', cylx(0.94, 2.0, x0, x0 + 0.02, 0.45), W))
    return [('Body', body, K)] + out

def drum(w, r, h, tw, ti, clip, ro, ri, lobe_at, lobe_r):
    """shielded ferrite drum inductor, terminals on +/-x"""
    body = rbox(w, w, r, 0.1, h)
    ring = cyl(0, 0, h - 0.4, h + 1, ro)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add(ring, cyl(sx * lobe_at, sy * lobe_at, h - 0.4, h + 1, lobe_r))
    cut(ring, cyl(0, 0, h - 1, h + 2, ri)); cut(body, ring)
    out = []
    for s in (-1, 1):
        a, b = sorted((s * ti, s * w / 2)); c, d = sorted((s * (w / 2 - 0.2), s * w / 2))
        t = add(box(a, b, -tw / 2, tw / 2, 0, 0.25), box(c, d, -tw / 2, tw / 2, 0, clip))
        cut(body, t); out.append(('Terminal', t, M))
    return [('Core', body, G)] + out

def srr1210(): # Bourns SRR1210(A): 12.0 x 12.0 x 10.0 max, terminal 4.9 wide, 7.9 between terminals
    return drum(12.0, 1.0, 10.0, 4.9, 3.95, 0.9, 5.1, 4.8, 3.9, 0.95)

def srr0745(): # Bourns SRR0745A: 7.30 x 7.30 x 4.50, terminal 2.00 wide, 4.60 between terminals
    return drum(7.3, 0.5, 4.5, 2.0, 2.3, 0.6, 2.65, 2.4, 2.1, 0.4)

def srp1265(): # Bourns SRP1265A lead-frame type: 13.5 x 12.5 x 6.2, terminal 4.7 wide, 2.3 under body, 2.75 overall
    body = rbox(12.6, 12.5, 1.0, 0.1, 6.2); out = []
    for s in (-1, 1):
        a, b = sorted((s * 4.0, s * 6.75)); c, d = sorted((s * 6.3, s * 6.75))
        t = add(box(a, b, -2.35, 2.35, 0, 0.25), box(c, d, -2.35, 2.35, 0, 3.4))
        cut(t, box(min(c, d) - 0.01, max(c, d) + 0.01, -0.75, 0.75, 2.4, 4))
        cut(body, t); out.append(('Terminal', t, M))
    return [('Core', body, G)] + out

def octcore(w, ch, h, gap, rc, th, four, dot):
    """Coilcraft octagonal shielded core with wrap-around terminals"""
    H = w / 2; g = gap / 2
    body = octa(w, ch, 0.05, h - 0.05)
    cut(body, box(-g, g, -H - 1, H + 1, 0, th))
    if four: cut(body, box(-H - 1, H + 1, -g, g, 0, th))
    cut(body, cyl(0, 0, 0, 0.4, rc))
    ring = cut(octa(w + 0.1, ch + 0.03, 0, th), octa(w, ch, 0.05, th + 1), cyl(0, 0, -1, 1, rc))
    out = []
    quads = [(sx, sy) for sx in (-1, 1) for sy in (1, -1)] if four else [(-1, 0), (1, 0)]
    for sx, sy in quads:
        x0, x1 = sorted((sx * g, sx * (H + 1)))
        y0, y1 = sorted((sy * g, sy * (H + 1))) if sy else (-H - 1, H + 1)
        out.append(('Terminal', common(T.copy(ring), box(x0, x1, y0, y1, -1, th + 1)), M))
    out.append(('Winding', cyl(0, 0, 0.1, 0.5 if th < 0.6 else 0.85, rc - 0.15), CU))
    cut(body, T.copy(out[-1][1]))
    top = octa(w, ch, h - 0.05, h)
    mark(out, top, dot[0], dot[1], h, dot[2], K)
    return [('Core', body, K), ('Top', top, W)] + out

def lps4018(): # Coilcraft LPS4018: 3.90 sq (+0.13 max with terminals), 1.70 high, corner flat 2.4, terminal gap 1.52
    return octcore(3.9, 0.75, 1.7, 1.52, 1.55, 0.5, False, (-1.45, 0, 0.2))

def lpr6235(): # Coilcraft LPR6235: 6.00 sq, 3.50 max high, terminal gap 2.00, dot at pin 1
    return octcore(6.0, 1.2, 3.5, 2.0, 2.2, 0.85, True, (-2.0, 2.0, 0.3))

def aota():    # Abracon AOTA-B201610S3R3 rev A: 2.00 x 1.60 x 1.00 max, terminals 0.60
    body = box(-1, 1, -0.8, 0.8, 0.05, 1.0); out = []
    for a, b in ((-1, -0.4), (0.4, 1)):
        t = box(a, b, -0.8, 0.8, 0, 0.1); cut(body, t); out.append(('Terminal', t, M))
    mark(out, body, 0.6, 0.4, 1.0, 0.2)
    return [('Body', body, G)] + out

def cmc(l, w, h, plate, fl, tl, tw, ty, th, wz, wire):
    """wound common mode choke: two flanges, winding, top plate"""
    out = [('Plate', rbox(l, w, 0.08, h - plate, h), K)]
    core = box(-l / 2, l / 2, -w * 0.28, w * 0.28, wz[0] + 0.12, wz[1] - 0.12)
    for s in (-1, 1):
        a, b = sorted((s * l / 2, s * (l / 2 - fl)))
        add(core, box(a, b, -w / 2, w / 2, 0.02, h - plate))
    wind = cut(box(-l / 2 + fl, l / 2 - fl, -w * 0.36, w * 0.36, *wz), T.copy(core))
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = sorted((sx * l / 2, sx * (l / 2 - tl))); c, d = sorted((sx * l / 2, sx * (l / 2 - 0.05)))
            y0, y1 = sy * ty - tw / 2, sy * ty + tw / 2
            t = add(box(a, b, y0, y1, 0, 0.07), box(c, d, y0, y1, 0, th))
            cut(core, t); out.append(('Terminal', t, M))
            if wire:
                x0, x1 = sorted((sx * l / 2, sx * wire / 2)); y = sy * (w / 2 - 0.3)
                out.append(('WireEnd', box(x0, x1, y - 0.15, y + 0.15, 0.2, 0.5), CU))
    return [('Core', core, K), ('Winding', wind, CU)] + out

def act1210(): # TDK ACT1210D: 3.2 x 2.5, 2.5 max high, 3.9 max over wire ends, terminals 0.6 x 0.6, 0.5 apart
    return cmc(3.2, 2.5, 2.5, 0.72, 0.65, 0.6, 0.6, 0.55, 1.0, (0.55, 1.5), 3.9)

def acm2012(): # TDK ACM2012: 2.0 x 1.2 x 1.2, terminals 0.4 x 0.3, 0.5 apart, 0.8 high
    return cmc(2.0, 1.2, 1.2, 0.33, 0.45, 0.4, 0.3, 0.4, 0.8, (0.2, 0.8), 0)


PARTS = {
    'CMC_TDK_ACT1210D_3.2x2.5mm': act1210,
    'CMC_TDK_ACM2012_2.0x1.2mm': acm2012,
    'L_Bourns_SRR1210_12.0x12.0x10.0mm': srr1210,
    'L_Bourns_SRP1265A_13.5x12.5x6.2mm': srp1265,
    'L_Coilcraft_LPS4018': lps4018,
    'L_Bourns_SRR0745A_7.3x7.3x4.5mm': srr0745,
    'D_PowerDI-5': powerdi5,
    'QFN-20-1EP_3.5x3.5mm_P0.5mm_EP2x2mm': rgr20,
    'Texas_RVA_VQFN-16-1EP_3.5x3.5mm_P0.5mm_EP2.14x2.14mm': rva16,
    'Infineon_PG-TDSON-8_6.15x5.15mm': tdson8,
    'Converter_DCDC_TRACO_TMV-121xD_Dual_THT': tmv,
    'QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm': rp2350,
    'L_0806_2016Metric_AOTA-B201610S': aota,
    'Transformer_1-100_6.0x6.0mm_LPR6235': lpr6235,
}

def run(_context: str):
    app = adsk.core.Application.get()
    lib = app.materialLibraries.itemByName('Fusion Appearance Library')
    before = app.activeDocument
    for name, fn in PARTS.items():
        if ONLY and name not in ONLY: continue
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        try:
            des = adsk.fusion.Design.cast(app.activeProduct)
            des.designType = adsk.fusion.DesignTypes.DirectDesignType
            root = des.rootComponent
            for nm, tb, col in fn():
                b = root.bRepBodies.add(tb); b.name = nm
                b.appearance = des.appearances.itemByName(LOOKS[col]) or \
                    des.appearances.addByCopy(lib.appearances.itemByName(LOOKS[col]), LOOKS[col])
            path = os.path.join(OUTDIR, name + '.step')
            ok = des.exportManager.execute(des.exportManager.createSTEPExportOptions(path, root))
            bb = root.boundingBox
            print(name, ok, root.bRepBodies.count, os.path.getsize(path),
                  [round(10 * v, 3) for v in (bb.minPoint.x, bb.maxPoint.x, bb.minPoint.y, bb.maxPoint.y, bb.minPoint.z, bb.maxPoint.z)])
        finally:
            doc.close(False)
    if before and before.isValid: before.activate()
