"""3D models that KiCad does not ship, and copies of the KiCad footprints that point to them.
Run: python3 models.py <folder with the four stock .kicad_mod files> <Chinmay_LIB>   (needs cadquery)
Body sizes come from the footprint outlines and the data sheets. The shapes are simple: body, terminals and pin 1 mark."""
import os, re, sys, cadquery as cq
C = cq.Color; BK, SN, WH, GY = C(.09, .09, .10), C(.78, .78, .80), C(.92, .92, .90), C(.30, .30, .32)
def b(x0, y0, x1, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, -y1, z0))      # footprint coordinates, y down
def sip4():                                   # Murata MEE1, TRACO TBA 1, RECOM RO: 11.5 x 6.1 x 10 mm
    a = cq.Assembly(); a.add(b(-1.13, -2.08, 4.97, 9.45, .4, 10.4).edges('|Z').chamfer(.3), color=BK, name='body'); a.add(b(1.4, -1.4, 2.0, -.8, 10.4, 10.42), color=WH, name='mark')
    for i in range(4): a.add(b(-.13, 2.54 * i - .25, .13, 2.54 * i + .25, -3.2, .5), color=SN, name=f'pin{i + 1}')
    return a
def nano2():                                  # Littelfuse 451: 6.1 x 2.69 x 2.69 mm
    a = cq.Assembly(); a.add(b(-1.6, -1.27, 1.6, 1.27, .07, 2.62), color=WH, name='body')
    for i, x in enumerate((-3.05, 1.6)): a.add(b(x, -1.345, x + 1.45, 1.345, 0, 2.69).edges('|X').fillet(.2), color=SN, name=f'cap{i + 1}')
    return a
def srn():                                    # Bourns SRN8040TA: 8 x 8 x 4 mm
    p = [(-4, 3.3), (-2.3, 3.3), (-1.6, 4), (1.6, 4), (2.3, 3.3), (4, 3.3), (4, -3.3), (2.3, -3.3), (1.6, -4), (-1.6, -4), (-2.3, -3.3), (-4, -3.3)]
    a = cq.Assembly(); a.add(cq.Workplane('XY').polyline(p).close().extrude(3.95).translate((0, 0, .05)).faces('>Z').edges().chamfer(.25), color=GY, name='body')
    for i, x in enumerate((-3.95, 1.75)): a.add(b(x, -3.1, x + 2.2, 3.1, 0, .06), color=SN, name=f'pad{i + 1}')
    return a
def qfn28():                                  # 5 x 5 x 0.9 mm, 0.5 mm pitch, 3.7 mm pad
    a = cq.Assembly(); a.add(b(-2.5, -2.5, 2.5, 2.5, .02, .9), color=BK, name='body'); a.add(b(-1.85, -1.85, 1.85, 1.85, 0, .03), color=SN, name='pad'); a.add(cq.Workplane('XY').circle(.25).extrude(.01).translate((-1.9, 1.9, .9)), color=WH, name='mark')
    for i in range(7):
        t = -1.5 + .5 * i
        for j, r in enumerate(((-2.51, t - .12, -2.1, t + .12), (2.1, t - .12, 2.51, t + .12), (t - .12, -2.51, t + .12, -2.1), (t - .12, 2.1, t + .12, 2.51))): a.add(b(*r, 0, .2), color=SN, name=f't{i}_{j}')
    return a
M = {'Converter_DCDC_Murata_MEE1SxxxxSC_THT': sip4, 'Fuse_Littelfuse-NANO2-451_453': nano2, 'L_Bourns_SRN8040TA': srn, 'VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias': qfn28}
if __name__ == '__main__':
    src, lib = sys.argv[1:3]
    for n, f in M.items():
        f().export(f'{lib}/Chinmay_3D.3dshapes/{n}.step')
        t = open(f'{src}/{n}.kicad_mod', encoding='utf-8').read(); t = re.sub(r'\(model "[^"]*"', f'(model "C:/Users/crmar/Documents/Chinmay_LIB/Chinmay_3D.3dshapes/{n}.step"', t)
        if 'ThermalVias' in n: t = re.sub(r'\(size 0\.5 0\.5\)(\s*)\(drill 0\.2\)', r'(size 0.6 0.6)\1(drill 0.3)', t)      # 0.3 mm is the smallest standard drill at JLCPCB
        open(f'{lib}/Chinmay_Footprints.pretty/{n}.kicad_mod', 'w', encoding='utf-8', newline='\n').write(t); print(n)
