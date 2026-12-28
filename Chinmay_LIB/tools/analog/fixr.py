import sys, json, pcbnew
src = open('fixgnd.py').read().split("L.gnd_vias(")[0]; sys.argv = ['x', 'RF_CELL_BG95']; exec(src)
ub = '/CE_USB_BOOT'; tr = [t for t in L.b.GetTracks() if t.GetNetname() == ub]
stub = min(tr, key=lambda t: t.GetStart().x); x, y = [pcbnew.ToMM(k) for k in stub.GetEnd()]
for t in tr:
    if t is not stub: L.b.Delete(t) if hasattr(L.b, 'Delete') else L.b.Remove(t)
a, b = L.pos('R2', '2'), L.pos('C7', '2'); L.track('GND', [a, (a[0], b[1]), b], .3)
L.gnd_vias([('D1', '2'), ('C13', '2')], w=.25, reach=4.0)
print(L.rnet(ub, [(x - OX, y - OY), L.pos('U1', '75')], .25)); L.fill(); pcbnew.SaveBoard(f, L.b)
