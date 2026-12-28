"""3D model of the 3.0 x 3.0 mm 6-pad ceramic SAW package (nominal outline): cadquery"""
import cadquery as cq
A = cq.Assembly(name='Filter_SAW_3.0x3.0x1.2mm_6pad')
A.add(cq.Workplane('XY').box(3, 3, .8, centered=(True, True, False)).translate((0, 0, .02)).edges('|Z').fillet(.15), name='ceramic', color=cq.Color(.82, .80, .74))
A.add(cq.Workplane('XY').box(2.6, 2.6, .38, centered=(True, True, False)).translate((0, 0, .82)).edges('|Z').fillet(.25), name='lid', color=cq.Color(.83, .69, .35))
for i, (x, y) in enumerate(((-1.05, 1.2), (-1.05, 0), (-1.05, -1.2), (1.05, -1.2), (1.05, 0), (1.05, 1.2))):
    w = 1.4 if i == 0 else .8; A.add(cq.Workplane('XY').box(w, .5, .04, centered=(True, True, False)).translate((x + (w - .8) / 2, y, 0)), name=f'pad{i+1}', color=cq.Color(.9, .75, .3))
A.add(cq.Workplane('XY').circle(.15).extrude(.01).translate((-1.0, 1.0, 1.2)), name='mark', color=cq.Color(.1, .1, .1))
A.export('../../Chinmay_3D.3dshapes/Filter_SAW_3.0x3.0x1.2mm_6pad.step')
