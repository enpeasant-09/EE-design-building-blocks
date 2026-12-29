"""Generic 2-layer layouts for the Chinmay_LDO blocks (JLCPCB standard rules). Run under KiCad's Python:
python3 ldo_layouts.py <BLOCK> <netlist xml> <out.kicad_pcb>
Input on the left, output on the right. The VOUT copper on the tab is the heatsink. Bottom: unbroken ground plane."""
import sys
from buck_layouts import Buck

# courtyard left, right, half height; pin x, pin pitch, pin right edge
SOT = (-4.4, 4.4, 3.6, -3.15, 2.3, -2.2, -0.6)
TO = (-10.2, 6.45, 5.65, -7.65, 2.54, -5.4, -3.7)

def ldo(netxml, out, pre, pkg, chalf, cpad, cout='C3', cadj=True, diode=False, lt3080=False):
    """chalf: half length of the output capacitor's courtyard; cpad: right edge of its pad 1 from its centre"""
    cl, cr, hy, px, p, pr, rx = pkg; ox = cr + chalf + 0.15; c1x, c1y = cl - 1.5, p + 1.475; row = -hy - 1.2; r2x = rx - 3.1
    top = row - (4.6 if cadj else 2.4); bot = max(c1y + 3.6, 8.2 if diode else 0); left = c1x - 3.2; right = ox + chalf + 1.4
    k = Buck(netxml, out, (0, 0, round(right - left, 1), round(bot - top, 1)), (round(-left, 1), round(-top, 1)), pre)
    P = {'U1': (0, 0, 0), 'C1': (c1x, c1y, 270), cout: (ox, 0, 0)}
    top_r, low_r = ('R2', 'R1') if lt3080 else ('R1', 'R2')          # output side resistor, ADJ/SET to GND resistor
    P[top_r] = (rx, row, 180); P[low_r] = (r2x, row, 180)
    if cadj: P['C2'] = (r2x, row - 1.7, 180) if lt3080 else (r2x - 0.4, row - 2.15, 180)
    if diode: P['D1'] = (0, 6.0, 0)
    k.place(**P)
    # ---- input, output and heatsink copper
    vin = [(c1x - 0.95, p - 0.8), (pr, p - 0.8), (pr, p + 0.8)]
    k.zone('VIN', *(vin + ([(-0.75, p + 0.8), (-0.75, 6.9), (-3.4, 6.9), (-3.4, p + 0.8)] if diode else []) + [(c1x - 0.95, p + 0.8)]))
    tl = 2.0 if pkg is SOT else -3.3; b = 6.9 if diode else hy + 0.6; e = ox - cpad
    k.zone('VOUT', (px - 0.95, -0.7), (tl, -0.7), (tl, -hy - 0.2), (rx + 0.4, -hy - 0.2), (rx + 0.4, row - 0.5), (e, row - 0.5), (e, b), *([(0.75, b), (0.75, 5.0), (tl, 4.4)] if diode else [(tl, b)]), (tl, 0.7), (px - 0.95, 0.7))
    # ---- adjust pin
    a = 'ADJ'; k.net(a, ('U1', 1), (low_r, 1))
    if not lt3080: k.net(a, (low_r, 1), (top_r, 2))
    if cadj: k.net(a, (low_r, 1), ('C2', 1))
    k.gnd(*[(c, 2) for c in ('C1', 'C1', 'C1', cout, cout, cout)], (low_r, 2), *([('C2', 2)] if cadj else []), *([(top_r, 2)] if lt3080 else []))
    k.text('VIN', c1x, p - 2.0); k.text('VOUT', ox - 0.3, 3.3)
    k.done()

LAYOUTS = {
    'LDO_AZ1117C': lambda n, o: ldo(n, o, 3, SOT, 2.3, 0.85, cout='C2', cadj=False), 'LDO_NCP1117': lambda n, o: ldo(n, o, 4, SOT, 2.46, 0.8),
    'LDO_TLV1117': lambda n, o: ldo(n, o, 2, SOT, 4.41, 2.0, diode=True), 'LDO_LT3080': lambda n, o: ldo(n, o, 5, SOT, 2.3, 0.85, lt3080=True),
    'LDO_LM1084': lambda n, o: ldo(n, o, 8, TO, 3.76, 1.4), 'LDO_LM1085': lambda n, o: ldo(n, o, 7, TO, 3.76, 1.4), 'LDO_LM1086': lambda n, o: ldo(n, o, 6, TO, 3.76, 1.4)}
if __name__ == '__main__': LAYOUTS[sys.argv[1]](sys.argv[2], sys.argv[3])
