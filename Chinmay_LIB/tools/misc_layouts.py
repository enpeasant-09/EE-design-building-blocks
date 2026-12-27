"""Generic 2-layer layouts for the Chinmay_MEMORY, Chinmay_WD_RST and Chinmay_XTAL blocks (JLCPCB standard rules). Run under KiCad's Python:
python3 misc_layouts.py <BLOCK> <netlist xml of the annotated twin> <out.kicad_pcb>
Bottom: ground plane, opened only for short hops of slow nets and supplies."""
import sys, re
from blocklayout import B
from bus_layouts import Bus

class K(Bus):
    def ref(self, r):
        if not self.pre: return r
        a, n = re.match(r'([A-Z]+)(\d+)', r).groups(); return f'{a}{self.pre}{int(n):02d}'
def labels(k, *t):
    for s, x, y in t: k.text(s, x, y)

# ---- clocks
def xo(netxml, out):
    k = K(netxml, out, (0, 0, 14.6, 7.0), (6.4, 3.9), 0); k.place(X1=(0, 0, 0), C1=(3.3, -1.0, 0), R2=(3.3, .925, 0), R1=(-3.2, -.925, 0))
    k.net('VDD', ('X1', 4), ('C1', 1), w=.4); k.net('Net-(X1-OUT)', ('X1', 3), ('R2', 1)); k.net('OE', ('X1', 1), ('R1', 2)); k.net('VDD', ('R1', 1), ('C1', 1)); k.gnd(('X1', 2), ('C1', 2))
    labels(k, ('OE', -3.2, .7), ('CLK', 6.2, 1.1), ('VDD', 6.6, -1.6)); k.done()
def xtal(netxml, out, big=False):
    d = .35 if big else 0; k = K(netxml, out, (0, 0, 11.8, 10.2), (2.7, 4.2), 0); n = 'Net-(C2-Pad1)'
    k.place(Y1=(0, 0, 180), C1=(.05, -2.6 - d, 180), C2=(-.875 - d, 3.3 + d, 270), R1=(2.0, 2.5 + d, 0), R2=(4.5, .85, 270))
    k.net('XIN', ('Y1', 1), ('C1', 1)); k.net('XIN', ('Y1', 1), ('R2', 1)); k.net(n, ('Y1', 3), ('C2', 1)); k.net(n, ('C2', 1), ('R1', 1)); k.net('XOUT', ('R1', 2), ('R2', 2)); k.gnd(('C1', 2), ('C2', 2), ('Y1', 2), ('Y1', 4))
    labels(k, ('XIN', 6.9, 0), ('XOUT', 7.2, 1.7)); k.done()
def xtal33(n, o): xtal(n, o, True)
def xtal32k(netxml, out):
    k = K(netxml, out, (0, 0, 11.8, 7.0), (5.1, 3.5), 0); n = 'Net-(C2-Pad1)'
    k.place(Y1=(0, 0, 90), C1=(-2.8, -1.3, 180), C2=(-2.8, 1.3, 180), R1=(2.8, 1.3, 0)); k.net('XIN', ('Y1', 1), ('C1', 1)); k.net(n, ('Y1', 2), ('C2', 1)); k.net(n, ('Y1', 2), ('R1', 1)); k.gnd(('C1', 2), ('C2', 2)); labels(k, ('XIN', 2.7, -1.5), ('XOUT', 4.4, 2.9)); k.done()

# ---- memories
def ee_i2c(netxml, out, a):
    k = K(netxml, out, (0, 0, 26.4, 8.6), (14.6, 4.2), 0); q, p = -6.4, -11.6
    k.place(U1=(0, 0, 0), C1=(5.9, -2.3, 0), R7=(5.9, -.7, 0), R9=(5.9, .9, 180), R8=(5.9, 2.5, 180), **{f'R{2*i+1}': (q, 1.6 * i - 1.6, 180) for i in range(3)}, **{f'R{2*i+2}': (p, 1.6 * i - 1.6, 0) for i in range(3)})
    for i in range(3):
        n, y = f'{a}{i}', 1.6 * i - 1.6; k.net(n, ('U1', i + 1), (f'R{2*i+1}', 1)); k.line(n, (f'R{2*i+1}', 1), (q + 1.15, y + .475), (q + .825, y + .8), (q - 2.6, y + .8), (p + 1.15, y + .3), (f'R{2*i+2}', 2), w=.2)
    k.gnd(('U1', 4), ('R1', 2), ('R3', 2), ('R5', 2), ('C1', 2), ('R7', 2)); k.net('VDD', ('U1', 8), ('C1', 1), w=.4); k.net('WP', ('U1', 7), ('R7', 1)); k.net('SCL', ('U1', 6), ('R9', 2)); k.net('SDA', ('U1', 5), ('R8', 2)); k.net('VDD', ('R9', 1), ('R8', 1)); k.net('VDD', ('R9', 1), ('C1', 1)); k.net('VDD', ('R2', 1), ('R4', 1)); k.net('VDD', ('R4', 1), ('R6', 1)); k.net('VDD', ('R2', 1), ('C1', 1), w=.3)
    labels(k, ('VDD', 9.6, -2.4), ('WP', 9.4, -.7), ('SCL', 9.9, .9), ('SDA', 9.9, 2.5), (a, -8.4, 3.4)); k.done()
def ee_mc(n, o): ee_i2c(n, o, 'A')
def ee_st(n, o): ee_i2c(n, o, 'E')
def ee_eui(netxml, out):
    k = K(netxml, out, (0, 0, 15.6, 7.6), (7.6, 3.8), 0); k.place(U1=(0, 0, 0), C1=(4.0, .95, 0), R2=(-4.2, -1.0, 0), R1=(-4.2, 1.0, 0))
    k.net('SCL', ('U1', 1), ('R2', 2)); k.net('SDA', ('U1', 3), ('R1', 2)); k.net('VDD', ('U1', 4), ('C1', 1), w=.4); k.net('VDD', ('R1', 1), ('R2', 1)); k.net('VDD', ('R1', 1), ('C1', 1)); k.gnd(('U1', 2), ('C1', 2))
    labels(k, ('SCL', -3.2, -2.5), ('SDA', -3.2, 3.2), ('VDD', 4.0, 2.5)); k.done()

def spi8(netxml, out, pre, W, pad=False):
    """8-pin serial flash: series resistors next to the chip, pull-ups on the chip side. pre: prefix of the chip-side nets, W: x of the pins"""
    x = W + (3.6 if pad else 4.2); k = K(netxml, out, (0, 0, 2 * x + 8.0, 11.0), (x + 4.0, 6.9), 0)
    k.place(U1=(0, 0, 0), R1=(-x, -2.6, 0), R4=(-x, -.8, 180), R5=(-x, .8, 180), R7=(-x, 2.4, 0), C2=(x, -5.4, 0), C1=(x, -3.8, 0), R8=(x, -2.2, 180), R6=(x, -.6, 0), R2=(x, 1.0, 0), R3=(x, 2.6, 0)); c = f'{pre}_'
    if pad: k.vias(*[(a, b) for a in (-1.0, 1.0) for b in (-1.4, 0, 1.4)]); k.line('GND', ('U1', 4), (-1.5, 1.905), w=.4)
    else: k.gnd(('U1', 4))
    k.net('CS#', ('U1', 1), ('R1', 2)); k.net(c + 'IO1', ('U1', 2), ('R4', 1)); k.net(c + 'IO2', ('U1', 3), ('R5', 1)); k.net(c + 'IO2', ('R5', 1), ('R7', 2)); k.net(c + 'IO3', ('U1', 7), ('R6', 1)); k.net(c + 'IO3', ('R6', 1), ('R8', 2)); k.net(c + 'CLK', ('U1', 6), ('R2', 1)); k.net(c + 'IO0', ('U1', 5), ('R3', 1))
    k.net('VDD', ('U1', 8), ('C1', 1), w=.4); k.net('VDD', ('C1', 1), ('C2', 1), w=.4); k.gnd(('C1', 2), ('C2', 2)); k.net('VDD', ('R8', 1), ('C2', 1), w=.3); k.net('VDD', ('R1', 1), ('C2', 1), w=.3); k.net('VDD', ('R7', 1), ('R1', 1))
    labels(k, ('CS', -x + .6, -4.0), ('IO1', -x - 2.9, -1.0), ('IO2', -x - 2.9, .8), ('IO3', x + 2.9, -.6), ('CLK', x + 2.9, 1.0), ('IO0', x + 2.9, 2.6), ('VDD', x - 3.6, -5.4)); k.done()
def nor(n, o): spi8(n, o, 'NOR', 3.6)
def nand(n, o): spi8(n, o, 'NAND', 3.75, True)
def ee_spi(netxml, out):
    x = 6.0; k = K(netxml, out, (0, 0, 20.0, 9.0), (10.0, 5.4), 0)
    k.place(U1=(0, 0, 0), R1=(-x, -1.9, 0), R4=(-x, -.3, 180), R5=(-x, 1.3, 0), C1=(x, -2.4, 0), R6=(x, -.8, 180), R2=(x, .8, 0), R3=(x, 2.4, 0))
    k.net('CS#', ('U1', 1), ('R1', 2)); k.net('EE_MISO', ('U1', 2), ('R4', 1)); k.net('WP#', ('U1', 3), ('R5', 2)); k.net('VDD', ('U1', 8), ('C1', 1), w=.4); k.net('HOLD#', ('U1', 7), ('R6', 2)); k.net('EE_CLK', ('U1', 6), ('R2', 1)); k.net('EE_MOSI', ('U1', 5), ('R3', 1)); k.gnd(('U1', 4), ('C1', 2))
    k.net('VDD', ('R6', 1), ('C1', 1)); k.net('VDD', ('R1', 1), ('C1', 1), w=.3); k.net('VDD', ('R5', 1), ('R1', 1))
    labels(k, ('CS', -4.6, -3.2), ('MISO', -9.4, -.3 - .1), ('WP', -4.4, 2.7), ('SCK', x + 2.9, .8), ('MOSI', x + 3.2, 2.4), ('HOLD', 9.6, -.8), ('VDD', x, -3.8)); k.done()

def nand_par(netxml, out):
    x = 14.8; k = K(netxml, out, (0, 0, 43.0, 16.0), (22.6, 8.2), 0); c = 'NAND_'
    L = dict(R2=(-6.4, 0), R5=(-4.8, 180), R1=(-3.3, 0), R8=(-1.8, 180), C1=(-.25, 180), R6=(1.8, 180), R7=(3.4, 180), R4=(5.0, 180), R3=(6.6, 180)); R = dict(R16=-6.4, R15=-4.8, R14=-3.3, R13=-1.8, C2=-.25, R12=1.8, R11=3.4, R10=5.0, R9=6.6)
    k.place(U1=(0, 0, 0), C3=(-18.4, -.25, 180), **{r: (-x, y, a) for r, (y, a) in L.items()}, **{r: (x, y, 0) for r, y in R.items()})
    k.line('VDD', ('C1', 1), ('U1', 12), w=.25); k.line('VDD', ('U1', 12), ('U1', 37), w=.25); k.line('VDD', ('U1', 37), ('C2', 1), w=.25)
    for n, p, r, q in (('RB#', 7, 'R2', 2), ('RE#', 8, 'R5', 1), ('CLE', 16, 'R6', 1), ('ALE', 17, 'R7', 1), ('WE#', 18, 'R4', 1), ('WP#', 19, 'R3', 1), ('CE#', 9, 'R8', 1), ('IO7', 44, 'R16', 1), ('IO6', 43, 'R15', 1), ('IO5', 42, 'R14', 1), ('IO4', 41, 'R13', 1), ('IO3', 32, 'R12', 1), ('IO2', 31, 'R11', 1), ('IO1', 30, 'R10', 1), ('IO0', 29, 'R9', 1)):
        b, e = k.xy(('U1', p)), k.xy((r, q)); s = 1 if p > 24 else -1; at = lambda u, v: (u - k.at[0], v - k.at[1])  # straight out of the pin, 45 degrees, straight into the resistor
        m = b[0] + s * .95; d = min(abs(e[1] - b[1]), abs(e[0] - m)); k.line(c + n, ('U1', p), at(m, b[1]), at(m + s * d, b[1] + (d if e[1] > b[1] else -d)), (r, q), w=.2)
    k.net(c + 'CE#', ('R1', 2), ('R8', 1), w=.2); k.gnd(('C1', 2), ('C2', 2), ('C3', 2), ('R3', 2))
    for p, s in ((13, -1), (36, 1)): k.line('GND', ('U1', p), (s * 11.0, .25), (s * 11.3, .5), w=.2); k.vias((s * 11.3, .5))
    k.net('VDD', ('C1', 1), ('C3', 1), w=.4); k.net('VDD', ('R2', 1), ('R1', 1)); k.net('VDD', ('R1', 1), ('C3', 1))
    for t, y in (('RE', -4.8), ('CLE', 1.8), ('ALE', 3.4), ('WE', 5.0), ('WP', 6.6)): k.text(t, -18.2, y)
    k.text('CE', -11.8, -1.8); k.text('RB', -11.6, -7.6)
    for i, y in enumerate((6.6, 5.0, 3.4, 1.8, -1.8, -3.3, -4.8, -6.4)): k.text(f'IO{i}', 18.0, y)
    k.text('VDD', -19.0, -2.4); k.done()

# ---- watchdog and reset
SUP, V = '~{RST_SUP}', '+3V3'
def wd(pre, mr=True, r2=True, u=(0, 0, 180), c1=(-4.0, .95, 180), sw=(5.7, -4.7, 0), d1=(2.2, -2.5, 0), wdi=(-4.0, -.8), pins=dict(rst=1, mr=3, vdd=5), extra=None, y0=7.6, jp=('C1', 1), more=(), refs={}, gnd=((('U1', 2),))):
    """supervisor at the origin, OR gate and open-drain buffer to its right, reset output at the far right.
    mr: button on the supervisor's reset input, else on the reset output"""
    def go(netxml, out):
        k = K(netxml, out, (0, 0, 28.4, y0 + (7.4 if mr and sw[1] < 0 else 9.6)), (7.2, y0), pre); n4 = f'Net-(U{pre}02-Pad4)'; S = sw if mr else (17.0, 7.0, 180); D = d1 if mr else (18.2, 4.0, 180); nb = '~{MR}' if mr else 'nRST'
        k.place(U1=u, C1=c1, U2=(8.2, 1.9, 0), U3=(14.4, 1.9, 0), C2=(9.337, -1.4, 90), C3=(15.537, -1.4, 90), JP1=(4.9, 5.6, 0), R1=(8.4, 5.6, 0), SW1=S, D1=D)
        if r2: k.place(R2=(3.7, 2.75, 90))
        if extra: extra(k)
        if gnd: k.gnd(*gnd)
        for q in pins.get('vdds', ()): k.net(V, ('U1', q), ('U1', pins['vdd']), w=.2)
        k.net(V, ('U1', pins['vdd']), ('C1', 1), w=.3 if pre != 17 else .2)
        r = pins['rst']; k.net(SUP, ('U1', r), ('U2', 1), w=.25 if pre != 17 else .2)
        for q in pins.get('rst2', ()): k.net(SUP, ('U1', q), ('U1', r), w=.2)
        if r2: k.net(SUP, ('R2', 2), ('U2', 1))
        k.net('PROG', ('U2', 2), ('JP1', 2)); k.net('PROG', ('JP1', 2), ('R1', 1)); k.net(n4, ('U2', 4), ('U3', 2)); k.net(V, ('U2', 5), ('C2', 1), w=.4); k.net(V, ('U3', 5), ('C3', 1), w=.4); k.net(V, ('C2', 1), ('C3', 1), w=.4)
        a = -1 if S[2] == 0 else 1; X, Y = S[0], S[1]
        for net, yy in ((nb, Y - a * 1.075), ('GND', Y + a * 1.075)): k.line(net, (X - 2.075, yy), (X + 2.075, yy))
        e = min(((X + s * 2.075, Y - a * 1.075) for s in (-1, 1)), key=lambda p: abs(p[0] - D[0]))
        if mr: k.net(nb, ('U1', pins['mr']), ('D1', 2), w=.25 if pre != 17 else .2)
        else: k.net(nb, ('U3', 4), ('D1', 2))
        k.net(nb, ('D1', 2), e); k.gnd(('C1', 2), ('C2', 2), ('C3', 2), ('U2', 3), ('U3', 3), ('R1', 2), ('SW1', 1), ('D1', 1))
        if r2: k.net(V, ('R2', 1), ('JP1', 1), w=.3)
        k.net(V, jp, ('JP1', 1), w=.3 if jp[0] == 'C1' else .2)
        for a, b in more: k.net(V, a, b, w=.2)
        k.net(V, ('JP1', 1), ('U2', 5), w=.3)
        labels(k, ('WDI', *wdi), ('nRST', 19.2, 2.6), ('PROG', 6.2, 7.5), ('3V3', 12.4, -1.9)); k.done(manual=refs)
    return go
S5 = dict(rst=1, mr=3, vdd=5)
def x16056(k):
    k.place(C14=(4.0, -.7, 0), C12=(-4.0, -2.4, 180), R3=(-.2, -4.6, 270)); k.vias((0, -.6), (0, .6))
    k.line('GND', ('U1', 2), (.6, .325)); k.line('GND', ('U1', 7), (-.6, .325)); k.net('Net-(U1601-SWT)', ('U1', 3), ('C14', 1)); k.net('Net-(U1601-SRT)', ('U1', 5), ('C12', 1)); k.net('~{MR}', ('U1', 4), ('R3', 2)); k.net(V, ('R3', 1), ('C1', 1)); k.gnd(('C14', 2), ('C12', 2))
def x8613(k): k.line('GND', ('U1', 'A2'), ('U1', 'B2'), w=.2); k.line('GND', ('U1', 'A2'), (1.0, -.8), w=.2); k.vias((1.0, -.8))
def x6369(k): k.line('GND', ('U1', 2), (-.1, -.325), w=.2); k.vias((0, -.45)); k.line(V, ('U1', 6), (.35, .325), (-.3, .975), ('U1', 4), w=.2)
def x3850(k): k.vias((0, -.7), (0, .7)); k.line('GND', ('U1', 5), (-.5, 1.0))
def x3851(k): k.vias((0, -.7), (0, .7)); k.line('GND', ('U1', 4), (-.5, .975)); k.line('GND', ('U1', 5), (.5, .975))
def x35(k): k.line('GND', ('U1', 5), (1.137, 1.9)); k.vias((1.137, 1.9))
top = dict(u=(0, 0, 0), sw=(-2.0, -4.9, 0), d1=(-3.6, -2.2, 180), c1=(4.0, -1.9, 0), wdi=(-3.6, .5))
WD = {'TPS3823': wd(2, r2=False), 'TPS3828': wd(3), 'TPS3824': wd(4, mr=False, r2=False), 'STM6822': wd(5), 'STM6823': wd(6, r2=False), 'STM6824': wd(7, mr=False, r2=False), 'MCP1316': wd(8, r2=False), 'MCP1316M': wd(9, r2=False), 'MCP1318': wd(10, mr=False, r2=False), 'MCP1320': wd(11), 'MCP1321': wd(12, mr=False),
      'TPS35': wd(13, pins=dict(rst=7, mr=2, vdd=8, vdds=(6,)), extra=x35, gnd=(('U1', 1), ('U1', 4)), **top),
      'TPS3851': wd(14, pins=dict(rst=8, mr=3, vdd=1, rst2=(7,)), extra=x3851, gnd=(), **{**top, 'c1': (-4.4, -1.0, 180), 'wdi': (3.9, -1.5), 'sw': (-2.0, 5.4, 180), 'd1': (-3.9, 2.4, 180)}),
      'TPS3850': wd(15, refs=dict(U2=(6.6, -.85), C2=(9.34, -4.0)), mr=False, u=(0, 0, 0), c1=(-4.4, -1.0, 180), wdi=(3.9, -2.0), more=((('U1', 6), ('JP1', 1)),), pins=dict(rst=9, vdd=1, rst2=(8,), vdds=(3, 10)), extra=x3850, gnd=()),
      'MAX16056': wd(16, refs=dict(D1=(2.5, -3.8), C14=(5.0, -2.3), C2=(12.1, -3.3)), r2=False, wdi=(-4.2, -.65), y0=8.3, sw=(7.2, -5.5, 0), d1=(2.2, -2.6, 0), pins=dict(rst=1, mr=4, vdd=8), extra=x16056, gnd=()),
      'ADM8613': wd(17, u=(0, 0, 0), c1=(-3.4, -1.0, 180), sw=(-2.0, 5.0, 180), d1=(-2.6, 2.4, 180), wdi=(-3.4, .4), pins=dict(rst='C2', mr='C1', vdd='A1'), extra=x8613, gnd=()),
      'MAX6369': wd(18, refs=dict(C2=(9.34, -4.0), U2=(6.9, -.85)), mr=False, u=(0, 0, 0), c1=(4.0, -1.9, 0), wdi=(-3.9, -.975), pins=dict(rst=7, vdd=8), extra=x6369, jp=('U1', 4), more=((('C1', 1), ('C2', 1)),), gnd=(('U1', 5),))}

LAYOUTS = {**{f'WD_RST_{n}': f for n, f in WD.items()}, **{f'XO_{f}MHz_ECS2520MV': xo for f in ('12', '24', '25', '26', '33p3333', '48', '50', '100', '125')}, 'XTAL_8MHz_ECX33Q': xtal33, 'XTAL_32p768kHz_ECX31B': xtal32k,
           'EEPROM_I2C_256Kb_24LC256': ee_mc, 'EEPROM_I2C_64Kb_M24C64': ee_st, 'EEPROM_I2C_2Kb_EUI48_24AA02E48': ee_eui, 'EEPROM_SPI_256Kb_AT25256B': ee_spi, 'NAND_PAR_1Gb_W29N01HV': nand_par, 'NAND_SPI_1Gb_GD5F1GQ5UE': nand, 'NAND_SPI_1Gb_MX35LF1GE4AB': nand, 'NOR_QSPI_128Mb_IS25LP128F': nor, 'NOR_QSPI_128Mb_MX25L12833F': nor, 'NOR_QSPI_128Mb_W25Q128JVS': nor}
if __name__ == '__main__': LAYOUTS.get(sys.argv[1], xtal)(sys.argv[2], sys.argv[3])
