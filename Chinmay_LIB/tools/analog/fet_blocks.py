"""Chinmay_MOSFET design blocks: switches, drivers and protection from discrete MOSFETs and transistors.
Run: KISYM=<symbols dir> python3 fet_blocks.py <repo root> [annotated twin dir]"""
import sys
from anasch import *
import anasch, opamp_blocks as O
SOT, SOD = O.SOT, 'Diode_SMD:D_SOD-323'
NF = P('AO3400A', SOT, 'Alpha & Omega', 'AO3400A', 'Diodes Inc', 'DMN3404L-7', 'N-MOSFET 30 V, 5 A class, logic level, SOT-23 (gate, source, drain)')
PFT = P('AO3401A', SOT, 'Alpha & Omega', 'AO3401A', 'Diodes Inc', 'DMP3099L-7', 'P-MOSFET -30 V, 4 A class, logic level, SOT-23 (gate, source, drain). DMP3099L has about 40 % more resistance')
NS = P('2N7002', SOT, 'onsemi', '2N7002LT1G', 'Nexperia', '2N7002,215', 'N-MOSFET 60 V 115-300 mA SOT-23')
BSS = P('BSS138', SOT, 'onsemi', 'BSS138LT1G', 'Diodes Inc', 'BSS138-7-F', 'N-MOSFET 50 V 200 mA, low threshold, SOT-23')
PWR = P('IRLR024N', 'Package_TO_SOT_SMD:TO-252-2', 'Infineon', 'IRLR024NTRPBF', 'STMicroelectronics', 'STD12NF06LT4', 'N-MOSFET 55-60 V, 12-17 A, logic level, DPAK')
NPN = P('MMBT3904', SOT, 'onsemi', 'MMBT3904LT1G', 'Nexperia', 'MMBT3904,215', 'NPN 40 V 200 mA SOT-23')
PNP = P('MMBT3906', SOT, 'onsemi', 'MMBT3906LT1G', 'Nexperia', 'MMBT3906,215', 'PNP -40 V 200 mA SOT-23')
NPB = P('BC817-40', SOT, 'onsemi', 'BC817-40LT1G', 'Nexperia', 'BC817-40,215', 'NPN 45 V 500 mA, 1 A peak, SOT-23')
PNB = P('BC807-40', SOT, 'onsemi', 'BC807-40LT1G', 'Nexperia', 'BC807-40,215', 'PNP -45 V 500 mA, 1 A peak, SOT-23')
SS = P('SS34', 'Diode_SMD:D_SMA', 'onsemi', 'SS34FA', 'Vishay', 'SS34-E3/61T', 'Schottky 40 V 3 A SMA')
SS['mpn'], SS['mfr'] = 'SS34A', 'Taiwan Semiconductor'; SS['mpn2'], SS['mfr2'] = 'B340A-13-F', 'Diodes Inc'
B54 = P('BAT54C', SOT, 'onsemi', 'BAT54CLT1G', 'Nexperia', 'BAT54C,215', 'Dual Schottky, common cathode, 30 V 200 mA SOT-23')
R33 = P('0.33R 1W', 'Resistor_SMD:R_2512_6332Metric', 'Yageo', 'RL2512FK-070R33L', 'Panasonic', 'ERJ-1TRQFR33U', '0.33R 1% 1 W current sense 2512')
R10 = P('0.1R 1W', 'Resistor_SMD:R_2512_6332Metric', 'Yageo', 'RL2512FK-070R1L', 'Panasonic', 'ERJ-1TRSFR10U', '0.1R 1% 1 W current sense 2512')
TF, TB = 'Transistor_FET:', 'Transistor_BJT:'
class S(Sch):
    def __init__(s, n, a, **k):
        super().__init__(n, a, **k)
    def nf(s, x, y, d=NF, m=None, lib='Q_NMOS_GSD'):
        """gate at (x-2, y), drain (x+1, y-2), source (x+1, y+2); m='y' mirrors left-right"""
        f = -1 if m == 'y' else 1; p = s.sym(TF + lib, 'Q', x, y, d, m=m, ra=(x + 1.8 * f, y - .6, 0, 'left' if f > 0 else 'right'), va=(x + 1.8 * f, y + .4, 0, 'left' if f > 0 else 'right')); return p
    def pf(s, x, y, d=PFT):
        """P-FET with the source on top: gate (x-2, y), source (x+1, y-2), drain (x+1, y+2)"""
        return s.sym(TF + 'Q_PMOS_GSD', 'Q', x, y, d, m='x', ra=(x + 1.8, y - .6), va=(x + 1.8, y + .4))
    def bj(s, x, y, d, pnp=False):
        """NPN: collector on top. PNP: emitter on top"""
        return s.sym(TB + ('Q_PNP_BEC' if pnp else 'Q_NPN_BEC'), 'Q', x, y, d, m='x' if pnp else None, ra=(x + 1.8, y - .6), va=(x + 1.8, y + .4))
    def dio(s, x, y, d, a):
        """vertical diode from y to y+3; a=270 cathode on top"""
        s.sym('Device:D_Schottky', 'D', x, y + 1.5, d, a=a, ra=(x + 1, y + 1, 90, 'left'), va=(x + 1, y + 2, 90, 'left')); return (x, y + 3)
    def gate(s, lab, x, y, xg, rs=1e3, cg='1N', pd=100e3):
        """input label, pull-down, series resistor and capacitor to GND, ends at the gate (xg, y)"""
        s.inp(lab, x, y, x + 5); s.rg(r(pd), x + 2, y); s.H('R', r(rs), x + 5, y); s.W((x + 8, y), (xg, y)); s.cg(c(cg), x + 10, y)
def ls(a):
    s = S('FET_LS_SWITCH', a); n = 'LS_'; q = s.nf(32, 28); s.gate(n + 'IN', 14, 28, 30, 100); s.G(*q['2'])
    s.W(q['3'], (33, 23), (40, 23)); s.L(n + 'OUT', 40, 23); s.dio(33, 20, SS, 270); s.W((33, 20), (33, 18), (40, 18)); s.L(n + 'VLOAD', 40, 18); s.W((40, 18), (40, 18)); s.cg(c('100NH'), 50, 18); s.L(n + 'VLOAD', 50, 18); return s
def hs(a):
    s = S('FET_HS_SWITCH', a); n = 'HS_'; q = s.nf(32, 34, NS); s.gate(n + 'EN', 14, 34, 30); s.G(*q['2'])
    s.L(n + 'VIN', 22, 18, 180); s.W((22, 18), (43, 18)); p = s.pf(42, 20); s.W(p['2'], (43, 18)); s.W((33, 18), (33, 19)); s.V('R', r(100e3), 33, 19); s.W((33, 22), (33, 24), (40, 24), (40, 20)); s.W((33, 24), (33, 26)); s.V('R', r(100e3), 33, 26); s.W((33, 29), q['3'])
    s.W(p['3'], (43, 28), (52, 28)); s.L(n + 'VOUT', 52, 28); s.W((40, 24), (40, 25)); s.V('C', c('4N7'), 40, 25, left=True); s.W((37, 18), (37, 19)); s.V('C', c('100NH'), 37, 19); s.W((37, 22), (37, 24)); s.W((40, 28), (43, 28)); s.cg(c('1UH'), 48, 28); s.cg(c('1UH'), 25, 18); return s
def bidir(a):
    s = S('FET_BIDIR_SWITCH', a); n = 'BD_'; q = s.nf(32, 36, NS); s.gate(n + 'EN', 14, 36, 30); s.G(*q['2'])
    # two P-FETs, sources joined
    p1 = s.sym(TF + 'Q_PMOS_GSD', 'Q', 28, 19, PFT, a=90, m=None, ra=(28, 15.6, 90, None), va=(28, 16.5, 90, None)); p2 = s.sym(TF + 'Q_PMOS_GSD', 'Q', 40, 19, PFT, a=90, m='y', ra=(40, 15.6, 90, None), va=(40, 16.5, 90, None))
    s._p = (p1, p2); return s, p1, p2, q
def bidir2(a):
    s, p1, p2, q = bidir(a); n = 'BD_'; yb = p1['3'][1]
    s.W(p1['3'], (20, yb)); s.L(n + 'A', 20, yb, 180); s.W(p2['3'], (48, yb)); s.L(n + 'B', 48, yb); s.W(p1['2'], p2['2']); s.W(p1['1'], (28, 25), (40, 25), p2['1'])
    s.W((33, yb), (33, 21)); s.V('R', r(100e3), 33, 21, left=True); s.W((33, 24), (33, 25)); s.W((36, yb), (36, 21)); s.V('C', c('10N'), 36, 21); s.W((36, 24), (36, 25)); s.W((33, 25), (33, 28)); s.V('R', r(100e3), 33, 28); s.W((33, 31), q['3']); s.L(n + 'S', 34.5, yb, 90)
    s.L(n + 'A', 54, 18, 180); s.W((54, 18), (55, 18)); s.cg(c('1UH'), 55, 18); s.L(n + 'B', 62, 18, 180); s.W((62, 18), (63, 18)); s.cg(c('1UH'), 63, 18); return s
def mux(a):
    s = S('FET_POWER_MUX', a); n = 'PM_'; s.L(n + 'VMAIN', 14, 16, 180); s.W((14, 16), (29, 16)); s.sym('Device:D_Schottky', 'D', 30.5, 16, SS, a=180, ra=(30.5, 14, 0, None), va=(30.5, 14.9, 0, None)); s.W((32, 16), (52, 16)); s.L(n + 'VOUT', 52, 16)
    p = s.pf(38, 23); s.W(p['2'], (39, 16)); s.W(p['3'], (39, 29), (30, 29)); s.L(n + 'VBAT', 30, 29, 180)
    s.W((20, 16), (20, 23), (24, 23)); s.rg(r(10e3), 20, 23); s.H('R', r(1e3), 24, 23); s.W((27, 23), p['1']); s.cg(c('1N'), 29, 23)
    s.cg(c('10U'), 44, 16); s.cg(c('100N'), 49, 16); s.L(n + 'VMAIN', 58, 18, 180); s.W((58, 18), (59, 18)); s.cg(c('1UH'), 59, 18); s.L(n + 'VBAT', 58, 26, 180); s.W((58, 26), (59, 26)); s.cg(c('1UH'), 59, 26); return s
def efuse(a):
    s = S('FET_EFUSE', a, paper='A3'); n = 'EF_'; y = 18
    s.L(n + 'VIN', 14, y, 180); s.W((14, y), (40, y)); s.H('R', R33, 40, y); s.W((43, y), (63, y)); p = s.pf(62, 22); s.W((63, y), p['2'])
    # sense PNPs
    q2 = s.bj(35, 26, PNP, True); q4 = s.bj(23, 26, PNP, True); s.W((36, y), q2['2']); s.W((24, y), q4['2'])
    s.W(q2['1'], (31, 26), (31, 21), (45, 21)); s.H('R', r(1e3), 45, 21); s.W((48, 21), (50, 21), (50, y));
    s.W(q4['1'], (19, 26), (19, 21), (31, 21))
    s.W((28, y), (28, y)); s.V('C', c('10N'), 28, y); s.W((28, 21), (31, 21))
    s.W(q2['3'], (36, 30), (56, 30), (56, 22), p['1']); s.V('R', r(100e3), 54, y); s.W((54, 21), (54, 22), (56, 22))
    s.W(p['3'], (63, 30), (72, 30)); s.L(n + 'VOUT', 72, 30); s.W((56, 30), (56, 30)); s.H('C', c('10N'), 58, 30); s.V('C', c('220N'), 58, y); s.W((58, 21), (58, 22)); s.W((56, 30), (58, 30)); s.W((61, 30), (63, 30)); s.cg(c('1UH'), 68, 30)
    # latch NPN
    q3 = s.bj(35, 40, NPN); s.W(q4['3'], (24, 40), (25, 40)); s.H('R', r(10e3), 25, 40); s.W((28, 40), q3['1']); s.rg(r(10e3), 30, 40); s.G(*q3['2']); s.W(q3['3'], (36, 37)); s.V('R', r(10e3), 36, 34); s.W((36, 34), (39, 34), (39, 21))
    # enable
    q5 = s.nf(62, 44, NS); s.gate(n + 'EN', 44, 44, 60); s.G(*q5['2']); s.W(q5['3'], (63, 40)); s.V('R', r(100e3), 63, 37); s.W((63, 37), (56, 37), (56, 30)); s.cg(c('1UH'), 16, y); return s
def latch(a):
    s = S('FET_POWER_LATCH', a); n = 'PL_'; y = 16
    s.L(n + 'VIN', 14, y, 180); s.W((14, y), (43, y)); p = s.pf(42, 20); s.W((43, y), p['2']); s.W(p['3'], (43, 25), (52, 25)); s.L(n + 'VOUT', 52, 25); s.cg(c('1UH'), 48, 25); s.cg(c('1UH'), 18, y)
    s.V('R', r(100e3), 30, y); s.W((30, 19), (30, 20), p['1']); s.V('C', c('10N'), 36, y); s.W((36, 19), (36, 20)); s.W((30, 20), (30, 22)); s.V('R', r(10e3), 30, 22); s.W((30, 25), (30, 31))
    q = s.nf(29, 33, NS); s.gate(n + 'HOLD', 11, 33, 27); s.G(*q['2'])
    b = s.sym('Diode:BAT54C', 'D', 40, 29, B54, ra=(41.6, 30), va=(41.6, 31)); s.W((30, 29), b['1']); s.W(b['3'], (40, 34), (46, 34)); s.L(n + 'BTN', 46, 34); s.W(b['2'], (52, 29)); s.L(n + 'SENSE', 52, 29); return s
def lvl(a):
    s = S('FET_I2C_SHIFT', a); n = 'LV_'
    for i, k in enumerate(('SDA', 'SCL')):
        y = 20 + 14 * i; q = s.sym(TF + 'Q_NMOS_GSD', 'Q', 30, y, BSS, a=270, m='y' if False else None, ra=(30, y + 2.3, 270, None), va=(30, y + 3.3, 270, None)); s.q = getattr(s, 'q', []) + [q]
    return s, n
def lvl2(a):
    s, n = lvl(a)
    for q, k in zip(s.q, ('SDA', 'SCL')):
        ys = q['2'][1]; yg = q['1'][1]; xl, xr = (q['2'][0], q['3'][0]); d = 1 if xr > xl else -1
        a_, b_ = (('A', 'B') if d > 0 else ('B', 'A')); X = lambda v: v
        L, R = min(xl, xr), max(xl, xr); s.W((L, ys), (18, ys)); s.L(f'{n}{k}_{a_}', 18, ys, 180); s.W((R, ys), (42, ys)); s.L(f'{n}{k}_{b_}', 42, ys)
        top = min(yg, ys) - 4
        s.L(n + ('VA' if a_ == 'A' else 'VB'), 23, ys - 5, 90); s.V('R', r(4700), 23, ys - 5 + 2, left=True); s.W((23, ys - 5), (23, ys - 3)); s.L(n + ('VB' if a_ == 'A' else 'VA'), 37, ys - 5, 90); s.W((37, ys - 5), (37, ys - 3)); s.V('R', r(4700), 37, ys - 3)
        s.W(q['1'], (30, yg + (1 if yg > ys else -1))); s.L(n + 'VA', 30, yg + (1 if yg > ys else -1), 0)
    for i, k in enumerate(('VA', 'VB')): s.L(n + k, 52, 16 + 9 * i, 180); s.W((52, 16 + 9 * i), (53, 16 + 9 * i)); s.cg(c('100N'), 53, 16 + 9 * i)
    return s
def totem(a):
    s = S('FET_GATE_DRIVER', a, paper='A3'); n = 'GD_'; vt = 16
    s.L(n + 'VDRV', 20, vt, 180); s.W((20, vt), (62, vt)); q1 = s.nf(32, 30, NS); s.gate(n + 'IN', 14, 30, 30, 1e3, '100P'); s.G(*q1['2'])
    s.V('R', r(2200), 33, vt); s.W((33, 19), q1['3']); s.W((33, 25), (40, 25), (40, 30)); s.cg(c('100P'), 36, 25); q2 = s.nf(42, 30, NS); s.W((40, 30), q2['1']); s.G(*q2['2'])
    s.V('R', r(2200), 43, vt); s.W((43, 19), q2['3']); s.W((43, 24), (46, 24)); s.W((46, 20), (46, 28)); u = s.bj(48, 20, NPB); d = s.bj(48, 28, PNB, True); s.W((46, 20), u['1']); s.W((46, 28), d['1']); s.W(u['3'], (49, vt)); s.W(u['2'], d['2']); s.G(*d['3'])
    s.W((49, 24), (52, 24)); s.H('R', r(10), 52, 24); s.W((55, 24), (65, 24)); s.cg(c('1N'), 57, 24); s.rg(r(10e3), 61, 24); s.L(n + 'GATE', 65, 24); s.cg(c('1UH'), 57, vt); s.cg(c('100NH'), 62, vt); return s
def hbridge(a):
    s = S('FET_HBRIDGE', a, paper='A3'); n = 'HB_'
    for i, k in enumerate('AB'):
        X = 14 + 46 * i; q = s.nf(X + 18, 40, NS); s.gate(f'{n}{k}_HI', X, 40, X + 16, 1e3, '100P'); s.G(*q['2']); s.L(n + 'VM', X + 14, 18, 180); s.W((X + 14, 18), (X + 31, 18)); p = s.pf(X + 30, 22); s.W((X + 31, 18), p['2'])
        s.V('R', r(2200), X + 19, 18); s.W((X + 19, 21), (X + 19, 22), p['1']); s.W((X + 19, 22), (X + 19, 25)); s.V('R', r(2200), X + 19, 25); s.W((X + 19, 28), q['3']); s.V('C', c('100P'), X + 26, 18); s.W((X + 26, 21), (X + 26, 22))
        s.W(p['3'], (X + 31, 30), (X + 35, 30)); s.L(f'{n}OUT_{k}', X + 35, 30); t = s.nf(X + 30, 50, NF); s.W((X + 31, 30), t['3']); s.gate(f'{n}{k}_LO', X + 12, 50, X + 28, 100, '1N'); s.L(n + 'ISENSE', X + 31, 53, 0); s.W(t['2'], (X + 31, 53))
    s.L(n + 'VM', 106, 18, 180); s.W((106, 18), (117, 18)); s.cg(c('10U'), 107, 18); s.cg(c('10U'), 112, 18); s.cg(c('100NH'), 117, 18)
    s.L(n + 'ISENSE', 106, 32, 180); s.W((106, 32), (107, 32)); s.H('R', R10, 107, 32); s.W((110, 32), (111, 32)); s.G(111, 32); return s
def ccs(a):
    s = S('FET_CC_SINK', a, paper='A3'); n = 'CC_'; y = 26
    s.inp(n + 'SET', 14, y, 16); s.H('R', r(91e3), 16, y); s.W((19, y), (33, y)); s.rg(r(10e3), 23, y); s.cg(c('10N'), 28, y); s.amp1(O.SY['GP1'], O.GP1, 36, y + 1); s.W((39, y + 1), (45, y + 1)); s.H('R', r(100), 45, y + 1); q = s.nf(53, y + 1, PWR, lib='Q_NMOS_GDS'); s.W((48, y + 1), q['1'])
    s.W(q['2'], (54, 22), (60, 22)); s.L(n + 'LOAD', 60, 22); s.W(q['3'], (54, 34)); s.V('R', R10, 54, 34); s.G(54, 37); s.W((33, y + 2), (31.5, y + 2), (31.5, 33), (42, 33)); s.W((33, y + 2), (32, y + 2)); s.H('R', r(1e3), 44, 33); s.W((42, 33), (44, 33)); s.W((47, 33), (54, 33)); s.W((42, 33), (42, 32)); s.V('C', c('1N'), 42, 29); s.W((42, 29), (42, y + 1)); s.L(n + 'ISENSE', 58, 33); s.W((54, 33), (58, 33)); s.rg(r(100e3), 50, y + 1); s.dec(68, 20, ['100N', '1U']); return s
N, I = {}, {}
BLOCKS = {'FET_LS_SWITCH': ls, 'FET_HS_SWITCH': hs, 'FET_BIDIR_SWITCH': bidir2, 'FET_POWER_MUX': mux, 'FET_EFUSE': efuse, 'FET_POWER_LATCH': latch, 'FET_I2C_SHIFT': lvl2, 'FET_GATE_DRIVER': totem, 'FET_HBRIDGE': hbridge, 'FET_CC_SINK': ccs}
if __name__ == '__main__':
    from fet_notes import N, I
    O.SUP = 'POWER NETS: GND is global. All other nets are local labels with a block prefix.'; O.emit('MOSFET', BLOCKS, N, I, *sys.argv[1:])
