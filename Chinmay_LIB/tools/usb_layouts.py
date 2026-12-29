"""Generic 2-layer layouts for the Chinmay_EMC, Chinmay_USB2UART, Chinmay_ETH_SPI and Chinmay_USB_PHY blocks (JLCPCB standard rules). Run under KiCad's Python:
python3 usb_layouts.py <BLOCK> <netlist xml of the annotated twin> <out.kicad_pcb>
Cable side on the left for USB, on the right for Ethernet and the EMC blocks. Bottom: ground plane."""
import sys
from blocklayout import F, B
from buck_layouts import Buck
from bus_layouts import Bus, chain, chain_parts, tail, tail_parts

def bk(netxml, out, box, at, pre):
    k = Buck(netxml, out, box, at, pre); k.ref = lambda r: f'{r[0]}{pre}{int(r[1:]):02d}'; return k
def ep(k, net_pins, xs, ys):
    """ground pins straight into the exposed pad, vias in the exposed pad"""
    for p, q in net_pins: k.line('GND', ('U1', p), q)
    k.vias(*[(x, y) for x in xs for y in ys])
def esd(k, x, y, dp, dm, flip=False, xe=None):
    """USBLC6-2 with the cable on its left. dp, dm: points of the chip side, first point at the ESD part's exit"""
    a, b, c, d = ('6', '1', '4', '3') if flip else ('1', '6', '3', '4')
    k.line('USB_DP', ('D1', a), ('D1', b), *dp); k.line('USB_DM', ('D1', c), ('D1', d), *dm); s = 1 if flip else -1
    k.text('D+', x - 3.4, y + s * .95); k.text('D-', x - 3.4, y - s * .95)

def vbus(k, x, y, *to):
    """VBUS pin of the ESD part sits between the two data lines: one via, then the bottom layer"""
    v = (x + 2.25, y); k.line('VBUS', ('D1', 5), v, w=.4); k.vias(v, net='VBUS')
    for t in to: k.net('VBUS', v, t, w=.3, la=B)

# ---- USB to UART
def ch340(netxml, out, pre, xtal):
    k = bk(netxml, out, (0, 0, 24.6, 17.4 if xtal else 13.4), (13.9, 6.7), pre)
    k.place(U1=(0, 0, 0), D1=(-9.5, 1.27, 0), C1=(5.6, -4.445, 0), C2=(-5.6, -.75, 180))
    esd(k, -9.5, 1.27, [(-4.6, .32), (-4.285, .635), ('U1', 5)], [(-4.6, 2.22), (-4.285, 1.905), ('U1', 6)])
    k.net('+3V3', ('U1', 4), ('C2', 1), w=.4); k.net('+3V3', ('U1', 16), ('C1', 1), w=.4); k.net('+3V3', ('U1', 4), ('U1', 16), w=.4)
    if xtal:
        k.place(Y1=(-6.0, 5.6, 180), C3=(-5.9, 3.35, 180), C4=(-6.2, 8.1, 180))
        k.net('XI', ('U1', 7), ('C3', 1)); k.net('XI', ('C3', 1), ('Y1', 1)); k.net('XO', ('U1', 8), ('C4', 1)); k.net('XO', ('C4', 1), ('Y1', 3)); k.gnd(('C3', 2), ('C4', 2), ('Y1', 2), ('Y1', 4))
    k.gnd(('U1', 1), ('C1', 2), ('C2', 2), ('D1', 2))
    for s, x, y in (('TXD', -5.0, -3.175), ('RXD', -5.0, -1.95), ('3V3', 5.6, -6.0), ('RTS', 5.0, -1.905), ('DTR', 5.0, -.635), ('CTS', 5.0, 4.445)): k.text(s, x, y)
    k.done()
def ch340c(n, o): ch340(n, o, 6, False)
def ch340g(n, o): ch340(n, o, 7, True)

def ch343p(netxml, out):
    k = bk(netxml, out, (0, 0, 20.0, 12.6), (14.0, 7.0), 8)
    k.place(U1=(0, 0, 270), D1=(-9.0, .5, 0), C3=(-4.5, -1.2, 180), C2=(-.25, -4.0, 90), C1=(1.5, -4.0, 90))
    esd(k, -9.0, .5, [(-6.4, -.45), (-5.7, .25), ('U1', 7)], [(-6.4, 1.45), (-5.7, .75), ('U1', 8)])
    ep(k, ((2, (.25, -.5)),), (-.5, .5), (-.5, .5))
    k.line('VBUS', ('U1', 3), ('C2', 1), w=.3); k.net('VBUS', ('C2', 1), ('C1', 1), w=.4); k.line('VIO_3V3', ('U1', 6), (-2.6, -.25), (-3.55, -1.2), ('C3', 1)); 
    k.gnd(('C1', 2), ('C2', 2), ('C3', 2), ('D1', 2)); vbus(k, -9.0, .5, ('C2', 1), ('U1', 9)); k.net('VIO_3V3', ('C3', 1), ('U1', 1))
    for s, x, y in (('RXD', -4.0, -2.55), ('TXD', -3.2, -4.0), ('DTR', 1.3, 3.0), ('RTS', 3.6, 1.0), ('CTS', 3.6, -.35), ('VBUS', 4.4, -3.4)): k.text(s, x, y)
    k.done()

def cp2102n(netxml, out):
    k = bk(netxml, out, (0, 0, 19.4, 14.2), (14.2, 5.7), 2)
    k.place(U1=(0, 0, 0), D1=(-9.0, .25, 0), C4=(-5.3, 2.3, 180), C3=(-9.0, 3.6, 180), C2=(-4.8, 5.4, 270), C1=(-6.5, 5.4, 270), R2=(-3.1, 5.0, 270), R1=(-1.5, 5.0, 90), R3=(.4, 5.0, 90))
    esd(k, -9.0, .25, [(-6.4, -.7), (-5.7, 0), ('U1', 4)], [(-6.4, 1.2), (-5.7, .5), ('U1', 5)])
    ep(k, ((3, (-1.2, -.5)),), (-1.1, 0, 1.1), (-1.1, 0, 1.1))
    k.net('VIO_3V3', ('U1', 6), ('C4', 1)); k.net('VIO_3V3', ('C4', 1), ('C3', 1), w=.4); k.net('VBUS', ('U1', 7), ('C2', 1)); k.net('VBUS', ('C2', 1), ('C1', 1), w=.4)
    k.net('VBUS_SENSE', ('U1', 8), ('R1', 2)); k.net('VBUS_SENSE', ('R1', 2), ('R2', 1)); k.net('RST_N', ('U1', 9), ('R3', 2)); k.gnd(('C1', 2), ('C2', 2), ('C3', 2), ('C4', 2), ('R2', 2), ('D1', 2))
    vbus(k, -9.0, .25, ('C1', 1)); k.net('VBUS', ('R1', 1), ('C2', 1)); k.net('VIO_3V3', ('R3', 1), ('C4', 1))
    for s, x, y in (('DTR', -3.1, -3.7), ('TXD', -1.4, -5.1), ('RXD', .1, -3.7), ('RTS', 1.7, -5.1), ('CTS', 3.3, -3.7), ('RST', 2.6, 4.0), ('VBUS', -9.4, 6.2), ('3V3', -12.0, 3.6)): k.text(s, x, y)
    k.done()

def cp2108(netxml, out):
    k = bk(netxml, out, (0, 0, 30.6, 18.4), (17.65, 9.25), 10)
    k.place(U1=(0, 0, 90), D1=(-11.4, 3.0, 0), C3=(-7.0, .2, 180), C2=(-7.0, 1.75, 180), R1=(-11.2, -.4, 0), R2=(-11.2, -2.0, 180), C1=(-11.2, -3.6, 180), R3=(-7.1, 5.4, 0), C4=(-2.75, 7.4, 270), C5=(7.4, .25, 0), C6=(.75, -7.4, 90))
    esd(k, -11.4, 3.0, [(-8.8, 2.05), (-8.1, 2.75), ('U1', 62)], [(-8.8, 3.95), (-8.1, 3.25), ('U1', 63)])
    q = 2.62; k.line('VIO_3V3', (-q, .75), (-q, -q), (.75, -q), (q, -q), (q, .25), (q, q), (-q, q), (-q, .75), w=.3)
    for n, p in ((58, (-q, .75)), (39, (.75, -q)), (24, (q, .25))): k.line('VIO_3V3', ('U1', n), p)
    k.line('VIO_3V3', ('U1', 3), (-2.75, 3.2), (-2.3, q)); k.vias(*[(x, y) for x in (-1.4, 0, 1.4) for y in (-1.4, 0, 1.4)]); v = ((-3.5, 3.45), (3.45, -.5), (-3.45, 1.5)); k.vias(*v); k.line('GND', ('U1', 2), (-3.25, 4.0), v[0]); k.line('GND', ('U1', 25), (3.9, -.25), v[1]); k.line('GND', ('U1', 59), (-3.9, 1.25), v[2])
    k.net('VIO_3V3', ('U1', 58), ('C3', 1)); w = (-5.4, 1.45); k.line('VBUS', ('U1', 60), ('C2', 1)); k.vias(w, net='VBUS'); k.line('VBUS', w, (-5.4, 1.75)); vbus(k, -11.4, 3.0, ('R1', 1)); k.net('VBUS', (-9.15, 3.0), w, w=.3, la=B, lb=B); k.line('VIO_3V3', ('U1', 3), ('C4', 1)); k.net('VIO_3V3', ('U1', 24), ('C5', 1)); k.net('VIO_3V3', ('U1', 39), ('C6', 1))
    k.net('RST_N', ('U1', 64), ('R3', 2)); k.gnd(*[(c, 2) for c in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'R2', 'D1')])
    k.net('VBUS_SENSE', ('R1', 2), ('R2', 1)); k.net('VBUS_SENSE', ('U1', 61), ('R1', 2)); k.net('VBUS', ('R1', 1), ('C1', 1), w=.4); k.net('VIO_3V3', ('R3', 1), ('C4', 1))
    for s, x, y in (('UART0', -7.8, -2.4), ('UART1', -4.0, -6.3), ('UART2', 4.4, 6.3), ('UART3', -6.0, 7.4), ('RST', -9.8, 5.4), ('VBUS', -14.6, -3.6), ('3V3', 10.2, .25)): k.text(s, x, y)
    k.done(manual={'C3': (-7.0, -1.1)})

def ft230xs(netxml, out):
    k = bk(netxml, out, (0, 0, 20.0, 14.4), (14.6, 6.9), 5)
    k.place(U1=(0, 0, 270), D1=(-10.6, 0, 0), R1=(-6.4, -.95, 0), R2=(-6.4, .95, 0), C4=(-5.4, -3.0, 180), C5=(-5.4, 3.0, 180), C3=(-1.8, 5.3, 270), C2=(-.1, 5.3, 270), C1=(1.6, 5.3, 270))
    esd(k, -10.6, 0, [('R1', 1)], [('R2', 1)])
    k.net('FT_DP', ('R1', 2), ('C4', 1)); k.net('FT_DP', ('C4', 1), ('U1', 8)); k.net('FT_DM', ('R2', 2), ('C5', 1)); k.net('FT_DM', ('C5', 1), ('U1', 9))
    k.net('VIO_3V3', ('U1', 10), ('C3', 1)); k.net('VBUS', ('U1', 12), ('C2', 1)); k.net('VBUS', ('C2', 1), ('C1', 1), w=.4); k.net('VIO_3V3', ('U1', 10), ('U1', 3)); k.gnd(('U1', 5), ('U1', 13), *[(c, 2) for c in ('C1', 'C2', 'C3', 'C4', 'C5', 'D1')]); vbus(k, -10.6, 0, ('C2', 1))
    for s, x, y in (('CTS', -1.7, -4.7), ('RXD', .1, -5.9), ('RTS', 1.9, -4.7), ('TXD', 3.4, -5.9), ('VBUS', 4.2, 4.5), ('3V3', -4.2, 5.0)): k.text(s, x, y)
    k.done()

def ft231xs(netxml, out):
    k = bk(netxml, out, (0, 0, 24.0, 14.4), (17.6, 7.4), 4); y = -2.54
    k.place(U1=(0, 0, 180), D1=(-13.0, y, 0), R1=(-8.8, y - .95, 0), R2=(-8.8, y + .95, 0), C4=(-5.9, -4.9, 90), C5=(-5.9, -.5, 270), C3=(-4.35, .3, 270), C2=(-4.7, 3.6, 270), C1=(-6.4, 3.6, 270))
    esd(k, -13.0, y, [('R1', 1)], [('R2', 1)])
    k.net('FT_DP', ('R1', 2), ('C4', 1)); k.net('FT_DP', ('C4', 1), ('U1', 11)); k.net('FT_DM', ('R2', 2), ('C5', 1)); k.net('FT_DM', ('C5', 1), ('U1', 12))
    k.net('VIO_3V3', ('U1', 13), ('C3', 1)); k.net('VIO_3V3', ('U1', 13), ('U1', 3)); k.net('VBUS', ('U1', 15), ('C2', 1)); k.net('VBUS', ('C2', 1), ('C1', 1), w=.4); k.gnd(('U1', 6), ('U1', 16), *[(c, 2) for c in ('C1', 'C2', 'C3', 'C4', 'C5', 'D1')]); vbus(k, -13.0, y, ('C1', 1))
    for s, a, b in (('CTS', 4.8, -2.223), ('RXD', 4.8, .7), ('RTS', 4.8, 2.0), ('DTR', 4.8, 3.3), ('TXD', -2.2, 5.4), ('VBUS', -9.2, 2.8)): k.text(s, a, b)
    k.done()

def ft232rnl(netxml, out):
    k = bk(netxml, out, (0, 0, 24.4, 14.0), (17.0, 7.0), 3); y = -3.9
    k.place(U1=(0, 0, 180), D1=(-11.6, y, 0), C3=(-6.9, -2.1, 180), C2=(-6.9, -.5, 180), C1=(-6.9, 1.1, 180))
    esd(k, -11.6, y, [(-9.0, y - .95), (-8.375, -4.225), ('U1', 15)], [(-9.0, y + .95), (-8.375, -3.575), ('U1', 16)])
    
    for p, q in ((18, (-2.1, -2.275)), (21, (-2.1, -.325)), (7, (2.1, .325)), (25, (-2.1, 2.275))): k.line('GND', ('U1', p), q, w=.3); k.vias(q)
    k.net('VIO_3V3', ('U1', 17), ('C3', 1)); k.net('VIO_3V3', ('U1', 17), ('U1', 4)); k.net('VBUS', ('U1', 20), ('C2', 1), w=.3); k.net('VBUS', ('C2', 1), ('C1', 1), w=.4); k.gnd(('C1', 2), ('C2', 2), ('C3', 2), ('D1', 2)); k.line('GND', ('U1', 25), ('U1', 26), w=.3); vbus(k, -11.6, y, ('C1', 1))
    for s, a, b in (('CTS', 6.0, -2.925), ('RXD', 6.0, 1.5), ('RTS', 6.0, 2.75), ('DTR', 6.0, 3.95), ('TXD', 6.0, 5.15), ('VBUS', -6.9, 2.7)): k.text(s, a, b)
    k.done()

def mcp2221a(netxml, out):
    k = bk(netxml, out, (0, 0, 24.2, 12.0), (15.2, 7.4), 9)
    k.place(U1=(0, 0, 180), D1=(-10.6, .975, 180), C1=(-6.1, -1.0, 180), R3=(-4.4, -4.6, 270), R2=(-2.7, -4.6, 270), C2=(6.2, 1.95, 0), R1=(6.2, .2, 180))
    esd(k, -10.6, .975, [(-5.4, 1.925), (-4.775, 1.3), ('U1', 13)], [(-5.4, .025), (-4.775, .65), ('U1', 12)], flip=True)
    k.line('GND', ('U1', 14), (-1.5, 1.95), w=.3); k.vias((-1.5, 1.95)); k.net('SDA', ('U1', 9), ('R2', 2)); k.net('SCL', ('U1', 10), ('R3', 2)); k.net('+3V3', ('U1', 11), ('C1', 1)); k.net('+3V3', ('U1', 1), ('C2', 1), w=.4); k.net('RST_N', ('U1', 4), ('R1', 2)); k.net('+3V3', ('R1', 1), ('C2', 1)); k.net('+3V3', ('U1', 11), ('U1', 1), w=.3); k.net('+3V3', ('R2', 1), ('R3', 1)); k.net('+3V3', ('R3', 1), ('C1', 1))
    k.gnd(('C1', 2), ('C2', 2), ('D1', 2))
    for s, a, b in (('RXD', 5.2, -.95), ('TXD', 5.2, -2.1), ('3V3', 6.2, 3.5), ('SDA', -.6, -3.8), ('SCL', -6.6, -3.8), ('RST', 5.0, -3.4)): k.text(s, a, b)
    k.done()

# ---- EMC blocks
def emc_can(netxml, out):
    k = Bus(netxml, out, (0, 0, 21.0, 13.4), (4.8, 6.7), 0); f = 4.6
    k.place(**chain_parts(0, 0, 'D1', 'FL1', 'R1', 'R2'), R3=(8.2, -1.5, 270), R4=(8.2, 1.5, 270), C1=(10.7, 0, 0), C2=(11.1, -3.7, 90), C3=(11.1, 3.7, 270))
    chain(k, 0, 0, 'BUS_H', 'BUS_L', 'D1', 'FL1', 'R1', 'R2', 'TXR_H', 'TXR_L')
    k.line('BUS_H', (f + 2.25, -1.0), (8.2, -2.325), ('R3', 1), (11.1, -2.325), ('C2', 1)); k.line('BUS_L', (f + 2.25, 1.0), (8.2, 2.325), ('R4', 2), (11.1, 2.325), ('C3', 1)); k.line('CAN_SPLIT', ('R3', 2), ('R4', 1)); k.line('CAN_SPLIT', (8.2, 0), ('C1', 1)); k.gnd(('C1', 2), ('C2', 2), ('C3', 2))
    for s, x, y in (('TXR_H', -.6, -2.5), ('TXR_L', -.6, 2.5), ('BUS_H', 14.0, -2.3), ('BUS_L', 14.0, 2.3)): k.text(s, x, y)
    k.done()

def emc_rs485(netxml, out):
    k = Bus(netxml, out, (0, 0, 21.0, 12.6), (4.8, 6.3), 0); f = 4.6
    k.place(**chain_parts(0, 0, 'D1', 'FL1', 'R1', 'R2'), **tail_parts(f, 0, 'R3', 'R4', 'R5')); chain(k, 0, 0, 'BUS_P', 'BUS_N', 'D1', 'FL1', 'R1', 'R2', 'TXR_P', 'TXR_N'); tail(k, f, 0, 'BUS_P', 'BUS_N', 'R3', 'R4', 'R5')
    for s, x, y in (('TXR_P', -.6, -2.5), ('TXR_N', -.6, 2.5), ('VCC', 12.6, -3.6)): k.text(s, x, y)
    k.done(manual={'FL1': (2.6, -3.7)})

def usb2_hs(k, x, y, D, FL, RP, RN, p, n, px, nx):
    """choke or its two bypass resistors, then the ESD part; chip on the left, cable on the right"""
    k.line(px, (FL, 1), (x - 1.75, y - .4), (x - 1.75, y - 1.55), (x - 1.45, y - 1.85), (RP, 1)); k.line(nx, (FL, 3), (x - 1.75, y + .4), (x - 1.75, y + 1.55), (x - 1.45, y + 1.85), (RN, 1))
    k.line(p, (RP, 2), (x + 1.45, y - 1.85), (x + 1.75, y - 1.55), (x + 1.75, y - .4)); k.line(n, (RN, 2), (x + 1.45, y + 1.85), (x + 1.75, y + 1.55), (x + 1.75, y + .4))
    k.line(p, (FL, 2), (x + 3.2, y - .4), (D, 1)); k.line(n, (FL, 4), (x + 3.2, y + .4), (D, 2)); k.gnd((D, 3))
def hs_parts(x, y, D, FL, RP, RN): return {FL: (x, y, 0), RP: (x, y - 1.85, 0), RN: (x, y + 1.85, 0), D: (x + 4.6, y, 0)}

def emc_usb2(netxml, out):
    k = Bus(netxml, out, (0, 0, 15.6, 11.4), (4.6, 4.4), 0); k.place(**hs_parts(0, 0, 'D1', 'FL1', 'R1', 'R2'), D2=(4.6, 4.2, 180)); usb2_hs(k, 0, 0, 'D1', 'FL1', 'R1', 'R2', 'BUS_DP', 'BUS_DM', 'TXR_DP', 'TXR_DM'); k.gnd(('D2', 2), ('D2', 2))
    for s, x, y in (('D+', -3.2, -.7), ('D-', -3.2, .7), ('D+', 4.0, -1.9), ('D-', 4.0, 1.9), ('VBUS', 9.0, 4.2)): k.text(s, x, y)
    k.done()

def esd4(k, x, y, D, nets):
    """TPD4E05U06: each line runs straight through its two pads"""
    for a, b, net in zip((1, 2, 4, 5), (10, 9, 7, 6), nets): k.line(net, (D, a), (D, b), w=.2)
    k.line('GND', (D, 3), (D, 8), w=.25)
def emc_eth(netxml, out):
    k = Bus(netxml, out, (0, 0, 11.0, 6.6), (5.5, 3.3), 0); k.place(D1=(0, 0, 0)); esd4(k, 0, 0, 'D1', ('MDI_TD_P', 'MDI_TD_N', 'MDI_RD_P', 'MDI_RD_N')); k.line('GND', ('D1', 3), (-1.3, 0)); k.line('GND', ('D1', 8), (1.3, 0)); k.vias((-1.3, 0), (1.3, 0))
    for s, x, y in (('TD', -2.8, -.9), ('RD', -2.8, .9), ('TD', 2.8, -.9), ('RD', 2.8, .9)): k.text(s, x, y)
    k.done(manual={'D1': (0, -2.2)})

# ---- Ethernet and USB PHY
def w5500(netxml, out):
    k = Bus(netxml, out, (0, 0, 41.0, 21.4), (16.65, 9.75), 0); X = 10.6; a, b, c, d = .75, 2.3, 5.8, 7.35
    k.place(U1=(0, 0, 180), R9=(X, a, 0), R8=(X, b, 0), R4=(X, c, 0), R3=(X, d, 0), R11=(X + 2.4, a - .825, 90), R10=(X + 2.4, b + .825, 270), C6=(X + 4.7, a, 0), C5=(X + 4.7, b, 0), C4=(X + 4.7, a - 1.65, 0), R6=(X + 5.0, c - .825, 270), R5=(X + 5.0, d + .825, 90),
            D1=(X + 9.4, 4.05, 180), R7=(X + 7.3, d + 1.65, 0), C3=(X + 10.4, d + 1.65, 0), C9=(7.0, 1.5, 0), C10=(6.8, -1.0, 0), R12=(6.8, -2.6, 0), C11=(6.8, -4.2, 0), C12=(2.15, -7.1, 90), C13=(.5, -7.1, 90), C7=(-1.15, -7.1, 90), C14=(-2.8, -7.1, 90), C8=(-4.45, -7.1, 90),
            R13=(-7.4, -5.5, 180), R14=(-7.4, -3.9, 180), C16=(-7.4, -2.3, 180), R2=(-6.6, 0, 270), R1=(-8.9, .825, 0), Y1=(-14.3, -.1, 180), C1=(-11.7, -2.6, 90), C2=(-12.9, 3.1, 270), R15=(-2.75, 7.3, 90), R17=(-4.45, 7.3, 90), R16=(-6.15, 7.3, 90), C17=(.4, 8.9, 180), FB1=(4.3, 8.9, 0), C15=(8.3, 9.9, 0))
    # ---- MDI pairs: each pair swaps sides by passing between the pads of its own series resistor
    w = .2
    for n, p, rn, rp, yn, yp, y, z in (('W_RXN', 'W_RXP', 'R9', 'R8', .75, .25, a, b), ('W_TXN', 'W_TXP', 'R4', 'R3', 2.75, 2.25, c, d)):
        t = y - .8; q = abs(y - yn); r = abs(t - yp); k.line(n, ('U1', {'W_RXN': 5, 'W_TXN': 1}[n]), (5.4, yn), (5.4 + q, y), (rn, 1), w=w); k.line(p, ('U1', {'W_RXP': 6, 'W_TXP': 2}[p]), (5.6 if r < 1 else 5.5, yp), ((5.6 if r < 1 else 5.5) + r, t), (X - .3, t), (X, t + .3), (X, z - .3), (X - .3, z), (rp, 1), w=w)
    k.line('W_RXN2', ('R9', 2), ('C6', 1), w=w); k.line('W_RXP2', ('R8', 2), ('C5', 1), w=w)
    e = X + 9.4 - .385; o = X + 5.4
    k.line('ETH_RD_N', ('C6', 2), (o + .5, a), (o + 2.8, 3.05), ('D1', 6), w=w); k.line('ETH_RD_P', ('C5', 2), (o + 1.0, b), (o + 2.25, 3.55), ('D1', 7), w=w)
    k.line('ETH_TD_N', ('R4', 2), (o + 1.0, c), (o + 2.25, 4.55), ('D1', 9), w=w); k.line('ETH_TD_P', ('R3', 2), (o + .5, d), (o + 2.8, 5.05), ('D1', 10), w=w)
    for p, q, n in ((1, 10, 'ETH_TD_P'), (2, 9, 'ETH_TD_N'), (4, 7, 'ETH_RD_P'), (5, 6, 'ETH_RD_N')): k.line(n, ('D1', p), ('D1', q), w=w)
    k.line('GND', ('D1', 8), ('D1', 3), (e + 1.7, 4.05)); k.vias((e + 1.7, 4.05))
    # ---- analog supply: rail under the chip, one capacitor per pin pair
    A = '3V3A'; r = 2.3; k.line(A, ('U1', 4), (r, 1.25), (r, -r), (-1.25, -r), w=.3)
    for n, q in ((8, (r, -.75)), (11, (r, -2.25)), (21, (-1.25, -r))): k.line(A, ('U1', n), q)
    k.line(A, ('U1', 15), (1.75, -3.4), (2.0, -3.15), (2.0, -r)); k.line(A, ('U1', 17), (.75, -3.4), (.6, -3.25), (.6, -r))
    for n, cc in ((4, 'C9'), (8, 'C10'), (11, 'C11'), (15, 'C12'), (17, 'C13'), (21, 'C14')): k.net(A, ('U1', n), (cc, 1))
    k.net('W_EXRES1', ('U1', 10), ('R12', 1)); k.net('W_TOCAP', ('U1', 20), ('C7', 1)); k.net('W_1V2O', ('U1', 22), ('C8', 1)); k.gnd(('U1', 19), ('U1', 48), w=.25)
    for n, *q in ((3, (2.05, 1.75), (1.9, 1.9)), (9, (3.35, -1.25), (2.95, -1.4)), (14, (2.25, -4.9), (2.6, -5.38)), (16, (1.3, -2.95)), (29, (-2.9, -.6))): k.line('GND', ('U1', n), *q); k.vias(q[-1])
    # ---- crystal, LEDs
    k.net('W5500_XI', ('U1', 30), ('R2', 1)); k.net('W5500_XO', ('U1', 31), ('R2', 2)); k.net('W5500_XO', ('R2', 2), ('R1', 2)); k.net('W5500_XI', ('R2', 1), ('C1', 1)); k.net('W5500_XI', ('C1', 1), ('Y1', 1)); x2 = 'Net-(C2-Pad1)'; k.net(x2, ('R1', 1), ('C2', 1)); k.net(x2, ('C2', 1), ('Y1', 3))
    k.net('W_LINKLED', ('U1', 25), ('R13', 1)); k.net('W_ACTLED', ('U1', 27), ('R14', 1)); k.net('3V3', ('U1', 28), ('C16', 1))
    # ---- transformer centre taps, pull-ups, supplies
    k.gnd(*[(f'C{n}', 2) for n in (*range(1, 5), *range(7, 18))], ('R12', 2), ('Y1', 2), ('Y1', 4), ('C15', 2), ('C17', 2))
    k.net('ETH_RCT', ('R11', 2), ('C4', 1)); k.net('ETH_RCT', ('R10', 2), ('C4', 1)); k.net('ETH_TCT', ('R7', 2), ('C3', 1)); k.net(A, ('R5', 1), ('R7', 1), w=.3); k.net(A, ('C15', 1), ('R5', 1), w=.4); k.net(A, ('R6', 1), ('R5', 1)); k.net(A, ('FB1', 2), ('C15', 1), w=.4)
    k.net('ETH_RST_N', ('U1', 37), ('R15', 2)); k.net('ETH_INT_N', ('U1', 36), ('R17', 2)); k.net('3V3', ('R15', 1), ('R17', 1)); k.net('3V3', ('R17', 1), ('R16', 1)); k.net('3V3', ('C17', 1), ('FB1', 1), w=.4); k.net('3V3', ('R15', 1), ('C17', 1))
    v = (1.4, .6); k.vias(v, net=A); k.line(A, v, (r, .6), w=.3); k.net(A, v, ('FB1', 2), w=.4, la=B)
    u = (-2.2, -1.25); k.line('3V3', ('U1', 28), u); k.vias(u, net='3V3'); k.net('3V3', u, ('C17', 1), w=.4, la=B); s = (-2.7, .75); k.line('ETH_SCS_N', ('U1', 32), s); k.vias(s, net='ETH_SCS_N'); k.net('ETH_SCS_N', s, ('R16', 2), la=B)
    for t, x, y in (('CS', -8.6, 2.4), ('SCK', -8.6, 3.6), ('MISO', -8.6, 4.8), ('MOSI', -8.6, 6.0), ('INT', -8.6, 7.4), ('RST', -.6, 6.4), ('LINK', -11.6, -7.0), ('ACT', -11.2, -5.5), ('RD', X + 11.4, 3.2), ('TD', X + 11.4, 4.9), ('3V3', -3.8, 10.0), ('TCT', X + 8.6, d + 3.2), ('RCT', X + 4.5, -2.4)): k.text(t, x, y)
    k.done(manual={'R14': (-10.2, -4.2)})

def usb3300(netxml, out):
    k = Bus(netxml, out, (0, 0, 24.6, 22.8), (15.05, 13.45), 0); x, y = -6.6, 3.9
    k.place(U1=(0, 0, 0), FL1=(x, y, 180), R4=(x, y - 1.85, 180), R3=(x, y + 1.85, 180), D1=(x - 4.6, y, 180), D2=(-11.2, -1.6, 180), C11=(-5.9, -1.35, 180), C7=(-5.9, .25, 180), R5=(-3.85, -5.4, 90), C8=(-2.2, -5.4, 90), C4=(-.55, -5.4, 90), C5=(-.55, -8.5, 90), R2=(1.5, -5.4, 270), C2=(3.2, -5.4, 90), C9=(4.9, -5.4, 90),
            X1=(2.4, -9.6, 0), C1=(5.4, -10.5, 0), R1=(-1.0, -11.0, 0), C10=(6.6, -5.4, 90), R6=(-3.6, 5.4, 270), R7=(-1.9, 5.4, 270), C3=(2.1, 5.2, 270), C6=(4.0, 5.2, 270))
    # ---- USB pair: D+ crosses to the other side between the pads of R4 and of the choke
    k.line('USB_DP_X', ('U1', 7), (x + .3, 1.25), (x, 1.55), (x, y + .1), (x + .3, y + .4), ('FL1', 1)); k.line('USB_DM_X', ('U1', 8), (-5.2, 1.75), (-5.5, 2.05), ('R4', 1))
    k.line('USB_DM_X', ('FL1', 3), (x + 1.75, y - .4), (x + 1.75, y - 1.55), (x + 1.45, y - 1.85), ('R4', 1)); k.line('USB_DP_X', ('FL1', 1), (x + 1.75, y + .4), (x + 1.75, y + 1.55), (x + 1.45, y + 1.85), ('R3', 1))
    k.line('USB_DM', ('R4', 2), (x - 1.45, y - 1.85), (x - 1.75, y - 1.55), (x - 1.75, y - .4)); k.line('USB_DP', ('R3', 2), (x - 1.45, y + 1.85), (x - 1.75, y + 1.55), (x - 1.75, y + .4)); k.line('USB_DM', ('FL1', 4), (x - 3.2, y - .4), ('D1', 2)); k.line('USB_DP', ('FL1', 2), (x - 3.2, y + .4), ('D1', 1))
    for n, q in ((1, -1.55), (2, -1.25)): k.line('GND', ('U1', n), (-1.6, q), w=.25)
    k.vias(*[(a, b) for a in (-1.2, 0, 1.2) for b in (-1.2, 0, 1.2)])
    # ---- the two supplies that sit on opposite sides pass under the chip, so the ULPI side stays free
    for net, w, *q in (('USB_1V8', .2, (1.4, -3.35), (.1, -3.35), (-.6, -2.65), (-.6, 2.65), (.1, 3.35), (1.4, 3.35)), ('3V3', .2, (2.5, -3.0), (1.9, -2.4), (1.0, -2.4), (.6, -2.0), (.6, 2.0), (1.0, 2.4), (1.9, 2.4), (2.5, 3.0))):
        k.vias(q[0], q[-1], net=net); k.L.track(net, [k.xy(p) for p in q], w, B)
    k.line('USB_1V8', ('U1', 26), (1.25, -3.2), (1.4, -3.35), (1.75, -3.7), (2.7, -3.7), ('C2', 1)); k.line('USB_1V8', ('U1', 15), (1.25, 3.2), (1.4, 3.35)); k.line('3V3', ('U1', 25), (2.0, -3.0), (2.5, -3.0)); k.line('3V3', ('U1', 16), (2.0, 3.0), (2.5, 3.0)); k.line('USB_PHY_XI', ('U1', 28), (.25, -3.5), (.9, -4.15), ('R2', 2))
    k.net('USB_VBUS', ('U1', 4), ('C11', 1)); k.net('USB_VBUS', ('C11', 1), ('D2', 1)); k.net('3V3', ('U1', 6), ('C7', 1)); k.net('USB_RBIAS', ('U1', 32), ('R5', 1)); k.net('3V3', ('U1', 30), ('C8', 1)); k.net('3V3', ('U1', 31), ('C8', 1)); k.net('USB_1V8A', ('U1', 29), ('C4', 1)); k.net('USB_1V8A', ('C4', 1), ('C5', 1))
    k.net('Net-(X1-OUT)', ('R2', 1), ('X1', 3)); k.net('3V3', (2.5, -3.0), ('C9', 1)); k.net('3V3', ('C9', 1), ('C10', 1), w=.4); k.net('3V3', ('X1', 4), ('C1', 1)); k.net('USB_XO_OE', ('X1', 1), ('R1', 2))
    k.net('ULPI_RESET', ('U1', 9), ('R6', 1)); k.net('USB_EXTVBUS', ('U1', 10), ('R7', 1)); k.net('USB_1V8', (1.4, 3.35), ('C3', 1)); k.net('3V3', (2.5, 3.0), ('C6', 1)); k.gnd(('D1', 3), ('D2', 2), ('D2', 2), ('R5', 2), ('R6', 2), ('R7', 2), ('X1', 2), *[(f'C{n}', 2) for n in range(1, 12)])
    k.net('3V3', ('C10', 1), ('C1', 1)); v = (-1.35, -3.4); k.line('3V3', ('C8', 1), v); k.vias(v, net='3V3'); k.net('3V3', v, (2.5, -3.0), w=.3, la=B, lb=B); k.net('3V3', v, ('C7', 1), w=.3, la=B); k.net('3V3', ('R1', 1), ('C1', 1))
    for t, a, b in (('D-', -13.6, 2.6), ('D+', -13.6, 5.2), ('VBUS', -11.2, -3.6), ('ULPI', 5.4, .6), ('CLK', .2, 7.8), ('RST', -5.8, 7.4 + .4), ('3V3', 8.2, -2.6)): k.text(t, a, b)
    k.done()

LAYOUTS = {'USB2UART_CH340C': ch340c, 'USB2UART_CH340G': ch340g, 'USB2UART_CH343P': ch343p, 'USB2UART_CP2102N': cp2102n, 'USB2UART_CP2108': cp2108, 'USB2UART_FT230XS': ft230xs, 'USB2UART_FT231XS': ft231xs, 'USB2UART_FT232RNL': ft232rnl, 'USB2UART_MCP2221A': mcp2221a,
           'EMC_CAN_FD': emc_can, 'EMC_RS485': emc_rs485, 'EMC_USB2_HS': emc_usb2, 'EMC_ETH_MDI': emc_eth, 'ETH_SPI_W5500': w5500, 'USB_PHY_USB3300': usb3300}
if __name__ == '__main__': LAYOUTS[sys.argv[1]](sys.argv[2], sys.argv[3])
