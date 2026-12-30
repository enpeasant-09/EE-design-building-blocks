"""3D models of the wireless modules: board, soldering edges, shield, antenna and pin 1 mark. cadquery, coordinates of the KiCad footprints"""
import json, cadquery as cq
P = json.load(open('module_pads.json')); C = cq.Color
GR, BL, SH, AU, WH, BK = C(.05, .25, .12), C(.05, .10, .28), C(.75, .76, .78), C(.88, .70, .28), C(.92, .92, .90), C(.08, .08, .09)
def b(x0, y0, x1, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, -y1, z0))   # footprint coordinates, y down
def meander(x0, x1, y0, y1, n, w=.5, z=.8):
    s = None; st = (x1 - x0 - w) / n
    for i in range(n + 1): q = b(x0 + i * st, y0, x0 + i * st + w, y1, z, z + .03); s = q if s is None else s.union(q)
    for i in range(n): y = y0 if i % 2 else y1 - w; s = s.union(b(x0 + i * st, y, x0 + (i + 1) * st + w, y + w, z, z + .03))
    return s
#        body x0 y0 x1 y1, board thickness, colour, total height, shield rectangle, extras
M = {'ESP32-C6-MINI-1': ((-6.6, -11.0, 6.6, 5.6), .8, BK, 2.4, (-6.1, -5.2, 6.1, 5.1), ('m', -5.6, 5.6, -10.4, -6.4, 9)),
     'HOPERF_RFM9XW_SMD': ((-8, -8, 8, 8), .8, GR, 1.8, None, ('chips',)),
     'RAK3172': ((-7.5, -7.75, 7.5, 7.75), .8, BL, 3.5, (-6.4, -6.6, 6.4, 6.6), None),
     'Digi_XBee_SMT': ((-11, -17.6, 11, 16.2), .8, GR, 3.0, (-8.6, -9.5, 8.6, 13.0), ('m', -8, 8, -16.6, -12.2, 9)),
     'Microchip_RN4871': ((-4.5, -8.25, 4.5, 3.25), .8, GR, 2.1, (-3.6, -4.0, 3.6, 2.2), ('ant', -3.5, -7.6, 3.5, -5.6)),
     'Quectel_BG95': ((-9.95, -11.8, 9.95, 11.8), .8, GR, 2.2, (-9.0, -10.9, 9.0, 10.9), None),
     'ublox_MAX': ((-4.85, -5.05, 4.85, 5.05), .8, GR, 2.5, (-3.9, -4.5, 3.9, 4.5), None)}
for n, (o, t, col, h, sh, ex) in M.items():
    A = cq.Assembly(name=n); A.add(b(*o, .02, t), name='board', color=col); pads = None
    for k, x, y, w, l in P[n]:
        x0, y0, x1, y1 = max(x - w / 2, o[0] - .01), max(y - l / 2, o[1] - .01), min(x + w / 2, o[2] + .01), min(y + l / 2, o[3] + .01)
        edge = x0 <= o[0] or x1 >= o[2] or y0 <= o[1] or y1 >= o[3]
        q = b(x0, y0, x1, y1, 0, .03)
        if edge:                                            # soldering edge: metal up the side and a narrow pad on top
            d = .5
            if x0 <= o[0]: q = q.union(b(x0, y0, x0 + d, y1, 0, t + .02))
            elif x1 >= o[2]: q = q.union(b(x1 - d, y0, x1, y1, 0, t + .02))
            elif y0 <= o[1]: q = q.union(b(x0, y0, x1, y0 + d, 0, t + .02))
            else: q = q.union(b(x0, y1 - d, x1, y1, 0, t + .02))
        pads = q if pads is None else pads.add(q)
    A.add(cq.Workplane(obj=cq.Compound.makeCompound(pads.vals())), name='pads', color=AU)
    if sh: A.add(b(*sh, t, h).edges('|Z').fillet(.4), name='shield', color=SH); mx, my, mz = sh[0] + 1.0, sh[1] + 1.0, h
    else: mx, my, mz = o[0] + 2.6, o[1] + 1.0, t
    if ex and ex[0] == 'm': A.add(meander(*ex[1:]), name='antenna', color=AU)
    if ex and ex[0] == 'ant': A.add(b(ex[1], ex[2], ex[3], ex[4], t, t + 1.0), name='antenna', color=WH)
    if ex and ex[0] == 'chips': A.add(b(-3, -3.2, 3, 2.8, t, t + .9), name='chip', color=BK); A.add(b(-2.2, 4.2, 1.0, 6.7, t, h), name='crystal', color=SH); [A.add(b(x, y, x + 1, y + .5, t, t + .5), name=f'p{i}', color=WH) for i, (x, y) in enumerate(((3.6, 4), (3.6, 5), (3.6, -5), (-4.6, -5), (1.8, -5.5), (-1.2, -5.5)))]
    A.add(cq.Workplane('XY').circle(.35).extrude(.02).translate((mx, -my, mz)), name='mark', color=BK if sh else WH)
    A.export(f'../../Chinmay_3D.3dshapes/{n}.step'); bb = A.toCompound().BoundingBox(); print(n, round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2))
