"""Generic 2-layer layouts for the Chinmay_CAN and Chinmay_RS485 blocks (JLCPCB standard rules). Run under KiCad's Python:
python3 bus_layouts.py <BLOCK> <netlist xml of the annotated twin> <out.kicad_pcb>
Logic side on the left, bus side on the right. The bus pair runs straight through the ESD part and the choke. Bottom: ground plane."""
import sys
from blocklayout import B
from buck_layouts import Buck

class Bus(Buck):
    def ref(self, r): return r
    def hop(self, net, pad, v, to, w=0.25):
        """slow net or supply that has to cross others: pad, via at v, bottom layer"""
        self.line(net, pad, v, w=w); self.vias(v, net=net); self.net(net, v, to, w=w, la=B)

def chain(k, x, y, p, n, D, FL, RP, RN, px=None, nx=None):
    """ESD part at x, choke and its two bypass resistors behind it. p: net of pins 1 and 2 (upper line), n: net of pins 3 and 4. Returns the x of the choke."""
    f = x + 4.6; px, nx = px or p + '_X', nx or n + '_X'
    k.line(px, (D, 1), (x + 1.9, y - .95), (x + 2.35, y - .5), (FL, 1)); k.line(nx, (D, 2), (x + 1.9, y + .95), (x + 2.35, y + .5), (FL, 3))
    k.line(px, (x + 2.35, y - .5), (x + 2.35, y - 1.0), (RP, 1)); k.line(nx, (x + 2.35, y + .5), (x + 2.35, y + 1.0), (RN, 1))
    k.line(p, (FL, 2), (f + 2.25, y - .5), (f + 2.25, y - 1.0), (RP, 2)); k.line(n, (FL, 4), (f + 2.25, y + .5), (f + 2.25, y + 1.0), (RN, 2))
    k.vias((x + 1.95, y + 0)); k.line('GND', (D, 3), (x + 1.95, y)); return f
def chain_parts(x, y, D, FL, RP, RN): return {D: (x, y, 0), FL: (x + 4.6, y, 0), RP: (x + 4.6, y - 2.45, 0), RN: (x + 4.6, y + 2.45, 0)}

def can_parts(x, y, U, C5a, C5b, C3, RS, D, FL, RP, RN, T1, T2, CS, CP, CN):
    return {U: (x, y, 0), C5a: (x - 4.9, y, 90), C5b: (x - 6.6, y, 90), C3: (x + 2.9, y + 4.2, 270), RS: (x + 2.9, y - 4.2, 90), **chain_parts(x + 6.1, y, D, FL, RP, RN),
            T1: (x + 14.3, y - 1.5, 270), T2: (x + 14.3, y + 1.5, 270), CS: (x + 16.8, y, 0), CP: (x + 17.2, y - 3.7, 90), CN: (x + 17.2, y + 3.7, 270)}
def can_route(k, x, y, stb, U, C5a, C5b, C3, RS, D, FL, RP, RN, T1, T2, CS, CP, CN, vbus='5V'):
    k.line('CANH_X', (U, 7), (x + 4.4, y - .635), (D, 1)); k.line('CANL_X', (U, 6), (x + 4.4, y + .635), (D, 2)); f = chain(k, x + 6.1, y, 'CANH', 'CANL', D, FL, RP, RN)
    k.line('CANH', (f + 2.25, y - 1.0), (T1, 1), (x + 17.2, y - 2.325)); k.line('CANL', (f + 2.25, y + 1.0), (T2, 2), (x + 17.2, y + 2.325)); k.line('CANH', (CP, 1), (x + 17.2, y - 2.325)); k.line('CANL', (CN, 1), (x + 17.2, y + 2.325))
    k.line('CAN_SPLIT', (T1, 2), (T2, 1)); k.line('CAN_SPLIT', (x + 14.3, y), (CS, 1))
    k.line(vbus, (U, 3), (C5a, 1), w=0.4); k.line(vbus, (C5a, 1), (C5b, 1), w=0.4); k.line('GND', (U, 2), (C5a, 2), w=0.4); k.line('GND', (C5a, 2), (C5b, 2), w=0.4); k.vias((x - 5.75, y - .825), (x - 7.6, y - .825)); k.line('GND', (x - 7.6, y - .825), (C5b, 2), w=0.4)
    k.net('3V3', (U, 5), (C3, 1), w=0.4); k.net(stb, (U, 8), (RS, 1)); k.gnd((C3, 2), (RS, 2), (CS, 2), (CP, 2), (CN, 2))
    k.text('CANH', x + 20.6, y - 2.0); k.text('CANL', x + 20.6, y + 2.0)

def can(netxml, out, vbus='5V'):
    k = Bus(netxml, out, (0, 0, 34.4, 13.4), (10.6, 6.7), 0); a = ('U1', 'C4', 'C5', 'C6', 'R5', 'D1', 'FL1', 'R1', 'R2', 'R3', 'R4', 'C1', 'C2', 'C3')
    k.place(**can_parts(0, 0, *a)); can_route(k, 0, 0, 'CAN_STB', *a, vbus=vbus)
    if vbus == '3V3': k.net('3V3', ('U1', 3), ('U1', 5), w=0.4)      # one supply: join VCC (pin 3) and VIO (pin 5)
    for s, x, y in (('TXD', -4.9, -2.6), ('RXD', -4.9, 2.6), (vbus, -8.7, 1.0), ('3V3', 0.6, 3.6), ('STB', 0.6, -3.6)): k.text(s, x, y)
    k.done()

def can_3v3(netxml, out): can(netxml, out, '3V3')

def can_mcp2518fd(netxml, out):
    k = Bus(netxml, out, (0, 0, 48.6, 17.8), (9.6, 7.9), 0); X, Y = 15.4, 4.2
    a = ('U2', 'C6', 'C7', 'C8', 'R7', 'D1', 'FL1', 'R3', 'R4', 'R5', 'R6', 'C3', 'C4', 'C5')
    k.place(U1=(0, 0, 180), Y1=(8.4, -4.2, 0), R2=(4.6, -1.9, 270), R1=(8.1, -1.1, 180), C1=(4.6, -5.0, 90), C2=(12.1, -4.9, 0), C9=(-2.9, 6.6, 270), C10=(-4.6, 6.6, 270), R10=(-5.4, 3.35, 90), R9=(-5.4, -5.0, 270), R8=(5.4, 0.65, 180), **can_parts(X, Y, *a))
    can_route(k, X, Y, 'CANFD_XSTBY', *a)
    k.net('CANFD_OSC1', ('U1', 6), ('R2', 1)); k.net('CANFD_OSC1', ('R2', 1), ('C1', 1)); k.net('CANFD_OSC1', ('C1', 1), ('Y1', 1)); k.net('CANFD_OSC2', ('U1', 5), ('R2', 2)); k.net('CANFD_OSC2', ('R2', 2), ('R1', 2))
    x2 = 'Net-(C2-Pad1)'; k.net(x2, ('Y1', 3), ('C2', 1)); k.net(x2, ('R1', 1), ('C2', 1))
    k.line('CANFD_INT_N', ('U1', 4), (3.5, 0), (4.15, .65), ('R8', 2)); k.net('CANFD_INT1_N', ('U1', 8), ('R9', 2)); k.net('CANFD_CS_N', ('U1', 13), ('R10', 2))
    k.net('3V3', ('U1', 14), ('C9', 1), w=0.4); k.net('3V3', ('C9', 1), ('C10', 1), w=0.4); k.net('3V3', ('C10', 1), ('R10', 1))
    k.net('CANFD_TXCAN', ('U1', 1), ('U2', 1)); k.hop('CANFD_RXCAN', ('U1', 2), (4.2, 2.54), ('U2', 4)); k.line('CANFD_XSTBY', ('U1', 9), (-0.9, -2.54), (1.0, -.64), (3.6, -.64), (3.96, -.28), (9.4, -.28), (10.4, .72), (17.0, .72), ('R7', 1))
    k.gnd(('U1', 7), ('Y1', 2), ('Y1', 4), ('C1', 2), ('C2', 2), ('C9', 2), ('C10', 2))
    k.net('3V3', ('C9', 1), ('C8', 1), w=0.4); k.net('3V3', ('R8', 1), ('C8', 1))
    v, w = (-1.0, -1.1), (-1.0, -3.9); k.line('3V3', ('U1', 14), (-1.0, 3.81), v); k.vias(v, w, net='3V3'); k.L.track('3V3', [k.xy(v), k.xy(w)], .25, B); k.line('3V3', w, (-1.0, -5.1), (-1.7, -5.825), ('R9', 1))
    for s, x, y in (('SCK', -5.2, -1.27), ('SDI', -5.2, 0), ('SDO', -5.2, 1.27), ('5V', X - 8.6, Y + 1.2), ('CS', -7.8, 2.5), ('INT1', -8.0, -4.1), ('INT', 5.6, 2.0)): k.text(s, x, y)
    k.done(manual={'R2': (6.0, -1.9, 90)})

def tail(k, f, y, p, n, RT, RB, RG):
    """120 ohm termination and bias parts on the bus side"""
    t = f + 3.6; e = f + 7.6; k.line(p, (f + 2.25, y - 1.0), (t - .3, y - 1.0), (RT, 1)); k.line(n, (f + 2.25, y + 1.0), (t - .3, y + 1.0), (RT, 2)); k.line(p, (RT, 1), (f + 5.6, y - .825)); k.line(n, (RT, 2), (f + 5.6, y + .825))
    k.line(p, (RB, 2), (f + 5.6, y - .825)); k.line(n, (RG, 1), (f + 5.6, y + .825)); k.gnd((RG, 2)); k.text(p, e + 1.0, y - 1.0); k.text(n, e + 1.0, y + 1.0)
def tail_parts(f, y, RT, RB, RG): return {RT: (f + 3.6, y, 270), RB: (f + 5.6, y - 2.4, 270), RG: (f + 5.6, y + 2.4, 270)}

def rs485(netxml, out):
    k = Bus(netxml, out, (0, 0, 31.6, 12.6), (9.2, 6.3), 0); x = 7.6; f = x + 4.6
    k.place(U1=(0, 0, 0), C1=(2.9, -4.2, 90), C2=(4.7, -4.2, 90), R8=(-2.9, -4.2, 270), R7=(-5.4, -1.0, 180), R6=(-5.4, 0.8, 180), **chain_parts(x, 0, 'D1', 'FL1', 'R1', 'R2'), **tail_parts(f, 0, 'R3', 'R4', 'R5'))
    k.line('B_X', ('U1', 7), (4.0, -.635), (5.4, .765), (5.8, .95), ('D1', 2)); k.line('A_X', ('U1', 6), (4.0, .635)); k.vias((4.0, .635), (5.3, -.95), net='A_X'); k.L.track('A_X', [k.xy((4.0, .635)), k.xy((5.3, -.95))], .25, B); k.line('A_X', (5.3, -.95), ('D1', 1))
    chain(k, x, 0, 'A', 'B', 'D1', 'FL1', 'R1', 'R2'); tail(k, f, 0, 'A', 'B', 'R3', 'R4', 'R5')
    k.net('VCC_485', ('U1', 8), ('C1', 1), w=0.4); k.net('VCC_485', ('C1', 1), ('C2', 1), w=0.4); k.net('VCC_485', ('C2', 1), ('R4', 1)); k.net('VCC_485', ('C1', 1), ('R8', 1))
    k.net('RS485_RE_N', ('U1', 2), ('R7', 1)); k.net('RS485_DE', ('U1', 3), ('R6', 1)); k.net('RS485_RO', ('U1', 1), ('R8', 2)); k.gnd(('U1', 5), ('C1', 2), ('C2', 2), ('R7', 2), ('R6', 2))
    for s, a, b in (('RO', -4.5, -3.65), ('RE', -5.6, -2.25), ('DE', -5.4, 2.05), ('DI', -3.0, 3.4), ('VCC', 0.4, -3.4)): k.text(s, a, b)
    k.done(manual={'R7': (-8.0, -1.0), 'R6': (-8.0, 0.8), 'R8': (-4.7, -4.95)})

def rs485_full(netxml, out):
    k = Bus(netxml, out, (0, 0, 30.6, 19.6), (6.9, 9.8), 0); x = 8.0; f = x + 4.6; h = 4.6
    k.place(U1=(0, 0, 0), C1=(-2.9, -4.2, 90), C2=(-4.7, -4.2, 90), **chain_parts(x, -h, 'D2', 'FL2', 'R6', 'R7'), **tail_parts(f, -h, 'R8', 'R9', 'R10'), **chain_parts(x, h, 'D1', 'FL1', 'R1', 'R2'), **tail_parts(f, h, 'R3', 'R4', 'R5'))
    k.line('A_X', ('U1', 8), (4.0, -1.905), (6.0, -3.905 - .5), (6.0, -h - .55), (6.4, -h - .95), ('D2', 1)); k.line('B_X', ('U1', 7), (4.3, -.635), (6.5, -2.835), ('D2', 2))
    k.line('Z_X', ('U1', 6), (4.0, .635), (6.0, 2.635), (6.0, h + .55), (6.4, h + .95), ('D1', 2)); k.line('Y_X', ('U1', 5), (4.0, 1.905)); k.vias((4.0, 1.905), (6.9, h - 1.9), net='Y_X'); k.L.track('Y_X', [k.xy((4.0, 1.905)), k.xy((4.8, 2.7)), k.xy((6.9, 2.7))], .25, B); k.line('Y_X', (6.9, h - 1.9), ('D1', 1))
    chain(k, x, -h, 'A', 'B', 'D2', 'FL2', 'R6', 'R7'); tail(k, f, -h, 'A', 'B', 'R8', 'R9', 'R10'); chain(k, x, h, 'Y', 'Z', 'D1', 'FL1', 'R1', 'R2'); tail(k, f, h, 'Y', 'Z', 'R3', 'R4', 'R5')
    k.net('VCC_485', ('U1', 1), ('C1', 1), w=0.4); k.net('VCC_485', ('C1', 1), ('C2', 1), w=0.4); k.gnd(('U1', 4), ('C1', 2), ('C2', 2)); k.net('VCC_485', ('C1', 1), ('R9', 1)); k.line('VCC_485', ('U1', 1), (-0.9, -1.905), (1.0, 0), (f + 4.225, 0), ('R4', 1))
    for s, a, b in (('RO', -4.6, -.635), ('DI', -4.6, .635), ('VCC', -5.0, -6.6)): k.text(s, a, b)
    k.done()

LAYOUTS = {'CAN_MCP2562FD': can, 'CAN_TCAN1044AV': can, 'CAN_TJA1057GT3': can, 'CAN_TCAN3413': can_3v3, 'CAN_MCP2518FD': can_mcp2518fd, 'RS485_ADM3065E': rs485, 'RS485_THVD1450': rs485, 'RS485_THVD1451': rs485_full}
if __name__ == '__main__': LAYOUTS[sys.argv[1]](sys.argv[2], sys.argv[3])
