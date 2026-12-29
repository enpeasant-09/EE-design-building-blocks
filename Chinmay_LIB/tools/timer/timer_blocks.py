"""Chinmay_TIMER design blocks: oscillators, one-shots, PWM, delays, watchdogs and latches from timer ICs, op amps and MOSFETs.
Run: KISYM=<symbols dir> python3 timer_blocks.py <repo root> [annotated twin dir]"""
import sys, re
from anasch import *
import anasch, common as C, opamp_blocks as O, fet_blocks as F
SOT, SO8, SO16, T6, S6 = O.SOT, O.SO8, 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'Package_TO_SOT_SMD:TSOT-23-6', 'Package_TO_SOT_SMD:SOT-23-6'
AD = 'Analog Devices'; ds = lambda n: f'https://www.analog.com/media/en/technical-documentation/data-sheets/{n}.pdf'
def tb(n, a, b, what, d): return P(n, T6, AD, a, AD, b, f'{what}, TSOT-23-6. One maker only: MPN2 is the wider temperature grade', ds(d))
L0 = tb('LTC6990', 'LTC6990CS6#TRMPBF', 'LTC6990IS6#TRMPBF', 'Voltage-controlled silicon oscillator 488 Hz to 2 MHz', 'LTC6990')
L1 = tb('LTC6991', 'LTC6991CS6#TRMPBF', 'LTC6991IS6#TRMPBF', 'Resettable low-frequency oscillator, period 1 ms to 9.5 h', 'LTC6991')
L2 = tb('LTC6992-1', 'LTC6992CS6-1#TRMPBF', 'LTC6992IS6-1#TRMPBF', 'Voltage-controlled PWM 3.8 Hz to 1 MHz, duty 0 to 100 %', 'LTC6992-1-6992-2-6992-3-6992-4')
L3 = tb('LTC6993-1', 'LTC6993CS6-1#TRMPBF', 'LTC6993IS6-1#TRMPBF', 'One-shot 1 us to 33.6 s, rising edge, not retriggerable', '69931234fc')
L4 = tb('LTC6994-2', 'LTC6994CS6-2#TRMPBF', 'LTC6994IS6-2#TRMPBF', 'Delay and debounce 1 us to 33.6 s, both edges', '699412fb')
L5 = tb('LTC6995-2', 'LTC6995IS6-2#TRMPBF', 'LTC6995CS6-2#TRMPBF', 'Long timer and power-on reset, 0.5 ms to 9.5 h', 'LTC6995-6695-1-6695-2')
L5['desc'] = L5['desc'].replace('wider', 'other')
T555 = P('TLC555', SO8, 'Texas Instruments', 'TLC555CDR', 'Renesas', 'ICM7555CBAZ-T', 'CMOS 555 timer, SOIC-8. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/tlc555.pdf')
H4538 = P('74HC4538', SO16, 'Texas Instruments', 'CD74HC4538M96', 'Nexperia', '74HC4538D,653', 'Dual precision one-shot, 2-6 V, SOIC-16', 'https://www.ti.com/lit/ds/symlink/cd74hc4538.pdf')
H4060 = P('74HC4060', SO16, 'Nexperia', '74HC4060D,653', 'Texas Instruments', 'CD74HC4060M96', '14-stage binary counter with oscillator, 2-6 V, SOIC-16', 'https://assets.nexperia.com/documents/data-sheet/74HC_HCT4060.pdf')
H4017 = P('74HC4017', SO16, 'Texas Instruments', 'CD74HC4017M96', 'Nexperia', '74HC4017D,653', 'Decade counter with 10 decoded outputs, 2-6 V, SOIC-16', 'https://www.ti.com/lit/ds/symlink/cd74hc4017.pdf')
W10 = P('TPL5010', S6, 'Texas Instruments', 'TPL5010DDCR', 'Texas Instruments', 'TPL5010DDCT', 'Nano-power timer with watchdog, 35 nA, SOT-23-6. One maker only: MPN2 is the small reel', 'https://www.ti.com/lit/ds/symlink/tpl5010.pdf')
W110 = P('TPL5110', S6, 'Texas Instruments', 'TPL5110DDCR', 'Texas Instruments', 'TPL5110DDCT', 'Nano-power timer with P-MOSFET driver, 35 nA, SOT-23-6. One maker only: MPN2 is the small reel', 'https://www.ti.com/lit/ds/symlink/tpl5110.pdf')
RTC = P('DS3231M', SO8, AD, 'DS3231MZ+TRL', AD, 'DS3231MZ+', 'I2C real-time clock with internal MEMS resonator, 5 ppm, SOIC-8. One maker only: MPN2 is the tube', ds('DS3231M'))
SD = P('1N4148WS', 'Diode_SMD:D_SOD-323', 'Vishay', '1N4148WS-E3-08', 'Diodes Inc', '1N4148WS-7-F', 'Switching diode 75 V 150 mA SOD-323')
TRIM = P('100k', 'Potentiometer_SMD:Potentiometer_Bourns_3314J_Vertical', 'Bourns', '3314J-1-104E', 'Bourns', '3314J-2-104E', '100k single-turn trimmer 4.5 mm SMD, top adjust. MPN2 is the same trimmer in the other packing')
LEDC = P('green', 'LED_SMD:LED_0603_1608Metric', 'Lite-On', 'LTST-C191KGKT', 'Wurth Elektronik', '150060VS75000', 'Yellow-green AlInGaP LED 0603, used as a 1.7 V gate clamp', '')
LV = P('SI2302CDS', F.SOT, 'Vishay', 'SI2302CDS-T1-GE3', 'Infineon', 'IRLML6344TRPBF', 'N-MOSFET 20-30 V, threshold 1.1 V max, SOT-23 (gate, source, drain). The low threshold is needed so that the LED clamp turns it on. Must not have an ESD diode at the gate')
BSS, NS, PFS, B54 = F.BSS, F.NS, O.PF, F.B54
CAP['22N'] = 'CAP-0603-22N-50V-X7R'
def derive(new, base, pin1, inv=False):
    """TimerBlox parts share five of six pins: same body, other name on pin 1"""
    b = stock('Timer:' + base); b = b.replace(f'"Timer:{base}"', f'"Chinmay_TIMER:{new}"').replace(f'(symbol "{base}_', f'(symbol "{new}_').replace(f'"Value" "{base}"', f'"Value" "{new}"')
    old = re.search(r'\(name "(TRIG|IN)"', b)[1]; b = b.replace(f'(name "{old}"', f'(name "{pin1}"')
    EXTRA['Chinmay_TIMER:' + new] = b
derive('LTC6990xS6', 'LTC6993xS6-1', 'OE'); derive('LTC6991xS6', 'LTC6993xS6-1', 'RST'); derive('LTC6992xS6-1', 'LTC6993xS6-1', 'MOD'); derive('LTC6995xS6-2', 'LTC6993xS6-1', '~{RST}')
for k in list(EXTRA):                                # own fields for the derived symbols
    p = {'LTC6990xS6': L0, 'LTC6991xS6': L1, 'LTC6992xS6-1': L2, 'LTC6995xS6-2': L5}.get(k.split(':')[1])
    if p:
        for f, v in (('Datasheet', p['ds']), ('Description', p['desc'])): EXTRA[k] = re.sub(rf'(\(property "{f}" )"(?:[^"\\]|\\.)*"', lambda m: m[1] + json.dumps(v), EXTRA[k])
J = lambda j: {'left': 'right', 'right': 'left'}[j]
class S(F.S):
    def sym(s, lib_id, pre, x, y, d, **k):
        s._d = d; return super().sym(lib_id, pre, x, y, d, **k)
    def place(s, lib_id, x, y, ref, value, pr=None, **k):
        if pr and pr.get('MPN1'): q = lambda m: m.replace('#', '%23').replace('+', '%2B').replace(',', '%2C').replace('/', '%2F'); pr = {**pr, 'Procurement': C.dk(q(pr['MPN1'])), 'Procurement2': C.mo(q(pr['MPN1']))}
        return super().place(lib_id, x, y, ref, value, pr, **k)
    def d4(s, x, y, a):
        """switching diode; a = 0: horizontal, cathode left. 180: cathode right. 270: vertical, cathode on top. 90: cathode at the bottom. Starts at (x, y), 3 long"""
        if a in (0, 180): s.sym('Device:D', 'D', x + 1.5, y, SD, a=a, ra=(x + 1.5, y - 2, 0, None), va=(x + 1.5, y - 1.1, 0, None)); return (x + 3, y)
        s.sym('Device:D', 'D', x, y + 1.5, SD, a=a, ra=(x + 1, y + 1, 90, 'left' if a == 270 else 'left'), va=(x + 1, y + 2, 90, 'left')); return (x, y + 3)
    def led(s, x, y, left=False):
        """gate clamp to GND: the gate always starts its timing swing from the LED voltage"""
        xx, j = (x - 1.2, 'right') if left else (x + 2.2, 'left'); s.sym('Device:LED', 'D', x, y + 1.5, LEDC, a=90, ra=(xx, y + 1, 90, J(j)), va=(xx, y + 2, 90, J(j))); s.G(x, y + 3)
    def clamp(s, d, x, y):
        s.sym('Device:D_Dual_Series_AKC', 'D', x + 2, y, d, a=90, m='y', ra=(x + 3.2, y - 2.6, 90, 'left'), va=(x + 3.2, y - 1.7, 90, 'left')); s.PW(x + 2, y - 3); s.G(x + 2, y + 3)
    def nf(s, x, y, d=F.NF, m=None, lib='Q_NMOS_GSD'):
        if m != 'y': return super().nf(x, y, d, m, lib)
        return s.sym(F.TF + lib, 'Q', x, y, d, m=m, ra=(x - 1.8, y - .6, 0, 'left'), va=(x - 1.8, y + .4, 0, 'left'))
    def nc1(s, p): s.nc(p[0] * U, p[1] * U)
    def vr(s, ohm, x, y, net=None, **o): s.PW(x, y, net); s.V('R', r(ohm), x, y, **o)       # pull-up from the supply, 3 long
    def out(s, lab, x, y, x2): s.W((x, y), (x2, y)); s.H('R', r(100), x2, y); s.W((x2 + 3, y), (x2 + 5, y)); s.L(lab, x2 + 5, y)
def anasch_sch(n, a, paper='A4'): return S(n, a, paper=paper, vdd='VDD')
def box(n, a, lib, d, pfx, in_, rset, r1, r2, outl, rc=None, pull='dn', setto='gnd'):
    """TimerBlox core: divider on DIV, RSET, bypass and output resistor. The U1 centre is (44, 24)"""
    s = anasch_sch(n, a); x, y = 44, 24; p = s.sym(lib, 'U', x, y, d, ra=(x + 1, y - 3.6), va=(x + 1, y - 2.7)); s.W((x, y - 3), (x, y - 4)); s.PW(x, y - 4); s.G(x, y + 3)
    s.vr(r1, 32, 13); s.W((32, 16), (32, 17), (38, 17), (38, 23), (40, 23)); s.rg(r(r2), 32, 17)
    s.V('R', r(rset), 38, 26, left=True); s.W((40, 25), (38, 25), (38, 26)); s._set = (38, 25)
    if setto == 'gnd': s.G(38, 29)
    else: s.W((38, 29), (38, 31), (50, 31), (50, 24))
    s.inp(pfx + in_, 14, y, 18); s.H('R', r(rc[0] if rc else 1000), 18, y); s.W((21, y), (40, y))
    if pull == 'dn': s.rg(r(1e6 if rc else 100e3), 24, y)
    elif pull == 'up': s.vr(100e3, 24, y - 4); s.W((24, y - 1), (24, y))
    if rc: s.cg(c(rc[1]), 28, y)
    s.out(pfx + outl, 48, y, 52); s.dec(66, 18, ['100N', '1U']); return s
CT = 'Chinmay_TIMER:'
def vco(a):
    s = box('TMR_VCO_LTC6990', a, CT + 'LTC6990xS6', L0, 'VO_', 'EN', 93.1e3, 1e6, 280e3, 'OUT', pull='up')
    s.inp('VO_CTRL', 14, 33, 18); s.H('R', r(110e3), 18, 33); s.W((21, 33), (34, 33), (34, 25), (38, 25)); return s
def lfclk(a): return box('TMR_CLOCK_LTC6991', a, CT + 'LTC6991xS6', L1, 'LC_', 'RST', 95.3e3, 1e6, 280e3, 'OUT')
def pwm(a): return box('TMR_PWM_LTC6992', a, CT + 'LTC6992xS6-1', L2, 'PW_', 'MOD', 124e3, 976e3, 182e3, 'OUT', rc=(10e3, '10N'))
def shot(a): return box('TMR_ONESHOT_LTC6993', a, 'Timer:LTC6993xS6-1', L3, 'OS_', 'TRIG', 97.6e3, 1e6, 280e3, 'OUT')
def delay(a): return box('TMR_DELAY_LTC6994', a, 'Timer:LTC6994xS6-2', L4, 'DB_', 'IN', 243e3, 1e6, 392e3, 'OUT')
def por(a): return box('TMR_POR_LTC6995', a, CT + 'LTC6995xS6-2', L5, 'PR_', 'RST_N', 191e3, 1e6, 280e3, 'OUT', setto='out', pull='up')
def t555(s, x, y):
    p = s.sym('Timer:TLC555xD', 'U', x, y, T555, ra=(x + 2.2, y - 4.2), va=(x + 2.2, y - 3.3)); s.W((x + 1, y - 4), (x + 1, y - 6)); s.PW(x + 1, y - 6); s.G(x, y + 4)
    s.W((x, y - 4), (x, y - 5), (x - 3, y - 5)); s.H('C', c('10N'), x - 6, y - 5); s.W((x - 6, y - 5), (x - 7, y - 5)); s.G(x - 7, y - 5); return p
def ast555(a):
    s = anasch_sch('TMR_ASTABLE_555', a); x, y = 44, 28; t555(s, x, y)
    s.inp('AS_EN', 14, 26, 18); s.H('R', r(1e3), 18, 26); s.W((21, 26), (40, 26)); s.vr(100e3, 24, 22); s.W((24, 25), (24, 26))
    s.vr(10e3, 34, 18 - 1); s.W((34, 20), (34, 25)); s.W((34, 25), (34, 27), (40, 27)); s.V('R', r(68e3), 34, 28, left=True); s.W((34, 27), (34, 28)); s.W((34, 31), (34, 32)); s.W((34, 32), (38, 32), (38, 29), (40, 29)); s.W((38, 30), (40, 30)); s.cg(c('10NC'), 34, 32)
    s.out('AS_OUT', 48, y, 52); s.dec(66, 18, ['100N', '1U']); return s
def mono555(a):
    s = anasch_sch('TMR_ONESHOT_555', a); x, y = 48, 28; t555(s, x, y)
    s.inp('MS_RST_N', 14, 26, 18); s.H('R', r(1e3), 18, 26); s.W((21, 26), (44, 26)); s.vr(100e3, 24, 22); s.W((24, 25), (24, 26))
    s.vr(909e3, 38, 17); s.W((38, 20), (38, 27), (44, 27)); s.W((38, 27), (38, 29), (44, 29)); s.W((38, 29), (38, 31)); s.cg(c('10NC'), 38, 31)
    s.inp('MS_TRIG_N', 14, 36, 18); s.H('R', r(1e3), 18, 36); s.W((21, 36), (22, 36)); s.H('C', c('1N'), 22, 36); s.W((25, 36), (42, 36), (42, 30), (44, 30)); s.vr(10e3, 27, 32); s.W((27, 35), (27, 36)); s.PW(31, 32); s.d4(31, 32, 270); s.W((31, 35), (31, 36))
    s.out('MS_OUT', 52, y, 56); s.dec(70, 18, ['100N', '1U']); return s
def h4538(a):
    s = anasch_sch('TMR_ONESHOT_74HC4538', a, 'A3'); rf = s.ref('U'); X = (32, 76)
    for i, k in enumerate('AB'):
        x, y = X[i], 34; p = s.sym('4xxx:4538', 'U', x, y, H4538, unit=i + 1, ref=rf, ra=(x + 3, y - 5.6), va=(x + 3, y - 4.7)); q = lambda n: p[str(n if i == 0 else 16 - n)]
        cx, rcx, rst, ap, bn, Q, QN = [q(n) for n in range(1, 8)]
        s.W(cx, (cx[0], y - 8)); s.H('C', c('100N'), x - 1.5, y - 8); s.W((cx[0], y - 8), (x - 1.5, y - 8)); s.W(rcx, (rcx[0], y - 8)); s.W((x + 1.5, y - 8), (rcx[0], y - 8)); s.W((cx[0], y - 8), (cx[0] - 3, y - 8)); s.G(cx[0] - 3, y - 8); s.vr(143e3, rcx[0], y - 12); s.W((rcx[0], y - 9), (rcx[0], y - 8))
        s.inp(f'DM_TRIG_{k}', x - 18, ap[1], x - 15); s.H('R', r(1e3), x - 15, ap[1]); s.W((x - 12, ap[1]), ap); s.rg(r(100e3), x - 11, ap[1])
        if i == 0: s.W(bn, (bn[0] - 1, bn[1]), (bn[0] - 1, y + 7.5), (x + 7, y + 7.5), (x + 7, QN[1])); s.W(QN, (x + 7, QN[1]), (x + 8, QN[1]))
        else: s.W(bn, (bn[0] - 1.5, bn[1])); s.PW(bn[0] - 1.5, bn[1]); s.W(QN, (x + 8, QN[1]))
        s.L(f'DM_Q_N_{k}', x + 8, QN[1]); s.out(f'DM_Q_{k}', *Q, x + 8)
        s.W(rst, (x - 8, rst[1])); s.L(f'DM_RST_N_{k}', x - 8, rst[1], 180) if 0 else None
        s.W((x - 8, rst[1]), (x - 18, rst[1])); s.L(f'DM_RST_N_{k}', x - 18, rst[1], 180); s.V('R', r(100e3), x - 16, rst[1]); s.W((x - 16, rst[1] + 3), (x - 8, rst[1] + 3)); s.PW(x - 8, rst[1] + 3)
    p = s.sym('4xxx:4538', 'U', 110, 32, H4538, unit=3, ref=rf, ra=(112.5, 31), va=(112.5, 32)); s.W(p['16'], (110, 25)); s.PW(110, 25); s.G(*p['8']); s.dec(118, 25, ['100N', '1U']); return s
def h4060(a):
    s = anasch_sch('TMR_LONG_74HC4060', a, 'A3'); x, y = 44, 32; p = s.sym('74xx:74HC4060', 'U', x, y, H4060, ra=(x + 1, y - 8.6), va=(x + 1, y - 7.7)); s.W(p['16'], (x, y - 9)); s.PW(x, y - 9); s.G(*p['8'])
    a9, a10, a11, mr = p['9'], p['10'], p['11'], p['12']; j = 28
    s.H('C', c('10NC'), 33, a9[1]); s.W((36, a9[1]), a9); s.W((33, a9[1]), (j, a9[1])); s.H('R', r(100e3), 33 - 4, a10[1] + 1) if 0 else None
    s.W(a10, (37, a10[1]), (37, 29)); s.H('R', r(100e3), 33, 29 + 1.5); s.W((36, 30.5), (37, 30.5), (37, 29)); s.W((33, 30.5), (j, 30.5)); s.W((j, a9[1]), (j, 35)); s.H('R', r(470e3), 32, 35); s.W((j, 35), (32, 35)); s.W((35, 35), (38, 35), (38, a11[1]), a11)
    s.W(mr, (38.5, mr[1]), (38.5, 39)) ; s.W((38.5, 39), (26, 39)); s.H('R', r(1e3), 18, 39); s.W((21, 39), (26, 39)); s.inp('LT_RST', 14, 39, 18); s.rg(r(100e3), 24, 39)
    for n, k in (('7', 'Q4'), ('14', 'Q8'), ('15', 'Q10'), ('1', 'Q12'), ('2', 'Q13')): s.W(p[n], (56, p[n][1])); s.L('LT_' + k, 56, p[n][1])
    for n in ('5', '4', '6', '13'): s.nc1(p[n])
    s.W(p['3'], (56, p['3'][1])); s.L('LT_Q14', 56, p['3'][1]); s.L('LT_Q14', 68, 37, 180); s.W((68, 37), (69, 37)); s.sym('Device:D', 'D', 70.5, 37, SD, a=180, ra=(70.5, 35, 0, None), va=(70.5, 35.9, 0, None)); s.W((72, 37), (75, 37)); s.L('LT_OSC', 75, 37); s.L('LT_OSC', 38, a11[1], 180) if 0 else s.L('LT_OSC', 38, 35, 270 - 270)
    s.dec(70, 23, ['100N', '1U']); return s
def h4017(a):
    s = anasch_sch('TMR_SEQ_74HC4017', a, 'A3'); x, y = 44, 34; p = s.sym('4xxx:4017', 'U', x, y, H4017, ra=(x + 1, y - 8.6), va=(x + 1, y - 7.7)); s.W(p['16'], (x, y - 9)); s.PW(x, y - 9); s.G(*p['8'])
    ck, en, rs = p['14'], p['13'], p['15']; s.inp('SQ_CLK', 14, ck[1], 18); s.H('R', r(1e3), 18, ck[1]); s.W((21, ck[1]), ck); s.rg(r(100e3), 24, ck[1])
    s.W(en, (37, en[1]), (37, en[1] + 0)); s.W((37, en[1]), (30, en[1])); s.L('SQ_HOLD', 30, en[1], 180); s.V('R', r(100e3), 34, en[1]); s.G(34, en[1] + 3)
    yr = 40; s.W(rs, (38, rs[1]), (38, yr), (24, yr)); s.inp('SQ_RST', 14, yr, 18); s.d4(18, yr, 180); s.W((21, yr), (24, yr)); s.inp('SQ_MOD', 14, yr + 5, 18); s.d4(18, yr + 5, 180); s.W((21, yr + 5), (24, yr + 5), (24, yr)); s.rg(r(100e3), 28, yr); s.PW(34, yr - 0 - 3.0) if 0 else None
    s.V('C', c('100N'), 34, yr + 1); s.W((34, yr), (34, yr + 1)); s.W((34, yr + 4), (40, yr + 4)); s.PW(40, yr + 4)
    for i, n in enumerate(('3', '2', '4', '7', '10', '1', '5', '6', '9', '11')): s.W(p[n], (52, p[n][1])); s.L(f'SQ_Q{i}', 52, p[n][1])
    s.W(p['12'], (52, p['12'][1])); s.L('SQ_CARRY', 52, p['12'][1]); s.dec(62, 25, ['100N', '1U']); return s
def wake(a):
    s = anasch_sch('TMR_WAKE_TPL5110', a); x, y = 38, 26; p = s.sym('Timer:TPL5110', 'U', x, y, W110, ra=(x + 1, y - 4.6), va=(x + 1, y - 3.7)); s.W(p['1'], (x, 20)); s.PW(x, 20); s.G(*p['2'])
    s.W(p['6'], (28, y)); s.L('WK_EN', 28, y, 180) if 0 else None; s.W((28, y), (22, y)); s.L('WK_MODE', 22, y, 180); s.vr(100e3, 25, y - 4); s.W((25, y - 1), (25, y))
    d = p['3']; s.W(d, (30, d[1])); s.V('R', r(22e3), 30, d[1]); s.G(30, d[1] + 3); s.W((30, d[1]), (22, d[1])); s.L('WK_MAN', 22, d[1], 180)
    dn = p['4']; s.W(dn, (45, dn[1]), (45, 32), (46, 32)); s.H('R', r(1e3), 46, 32); s.W((49, 32), (54, 32)); s.L('WK_DONE', 54, 32); s.V('R', r(100e3), 45, 32); s.G(45, 35)
    dr = p['5']; s.W(dr, (47, dr[1])); s.H('R', r(1e3), 47, dr[1]); s.W((50, dr[1]), (58, dr[1])); q = s.pf(60, dr[1]); s.V('C', c('1N'), 53, dr[1] - 4); s.W((53, dr[1] - 1), (53, dr[1])); s.V('R', r(1e6), 57, dr[1] - 4); s.W((57, dr[1] - 1), (57, dr[1])); s.W((53, dr[1] - 4), (53, 21), (61, 21)); s.W((57, 22), (57, 21)); s.PW(57, 21); s.W((61, 21), q['2'])
    s.W(q['3'], (61, 30), (70, 30)); s.L('WK_VOUT', 70, 30); s.cg(c('1U'), 66, 30); s.dec(72, 17, ['100N', '1U']); return s
def wdt(a):
    s = anasch_sch('TMR_WATCHDOG_TPL5010', a); x, y = 38, 26; p = s.sym('Timer:TPL5010', 'U', x, y, W10, ra=(x + 1, y - 4.6), va=(x + 1, y - 3.7)); s.W(p['1'], (x, 20)); s.PW(x, 20); s.G(*p['2'])
    d = p['3']; s.W(d, (30, d[1])); s.V('R', r(11.3e3), 30, d[1]); s.G(30, d[1] + 3); s.W((30, d[1]), (22, d[1])); s.L('WT_MAN', 22, d[1], 180)
    o = p['6']; s.W(o, (52, o[1])); s.L('WT_RST_N', 52, o[1]); s.vr(100e3, 48, o[1] - 4); s.W((48, o[1] - 1), (48, o[1]))
    dn = p['4']; s.W(dn, (56, dn[1])); s.H('R', r(1e3), 56, dn[1]); s.W((59, dn[1]), (62, dn[1])); s.L('WT_DONE', 62, dn[1]); s.V('R', r(100e3), 54, dn[1]) ; s.G(54, dn[1] + 3)
    w = p['5']; s.W(w, (44, w[1]), (44, 32), (46, 32)); s.L('WT_WAKE', 46, 32); s.dec(70, 18, ['100N', '1U']); return s
def rtc(a):
    s = anasch_sch('TMR_RTC_DS3231M', a); x, y = 40, 28; p = s.sym('Timer_RTC:DS3231MZ', 'U', x, y, RTC, ra=(x + 1, y - 4.6), va=(x + 1, y - 3.7)); s.W(p['2'], (x, 21)); s.PW(x, 21); s.G(*p['5'])
    b = p['6']; s.W(b, (b[0], 20), (30, 20)) ; s.L('RT_VBAT', 28, 20, 180); s.W((28, 20), (30, 20)); s.cg(c('100N'), 30, 20)
    for n, k, xx in (('8', 'SCL', 18), ('7', 'SDA', 22)):
        q = p[n]; s.W(q, (14, q[1])); s.L('RT_' + k, 14, q[1], 180); s.vr(4700, xx, 20, dnp=True); s.W((xx, 23), (xx, q[1]))
    q = p['4']; s.W(q, (14, q[1])); s.L('RT_RST_N', 14, q[1], 180)
    for n, k, xx in (('1', '32K', 49), ('3', 'INT_N', 53)): q = p[n]; s.W(q, (58, q[1])); s.L('RT_' + k, 58, q[1]); s.vr(10e3, xx, 20); s.W((xx, 23), (xx, q[1]))
    s.dec(66, 18, ['100N', '1U']); return s
# ---- op amp versions
OP1, OP2 = (O.SY['GP1'], O.GP1), (O.SY['GP2'], O.GP2)
def opv(s, x, y): return s.amp1(*OP1, x, y)
def relax(s, x, y, rt, ct, amp, u=6, d=5):
    """Schmitt relaxation oscillator round an op amp at (x, y): thresholds VDD/3 and 2 VDD/3. returns the capacitor and output nodes"""
    xo = x + 3
    s.W((x - 3, y - 1), (x - 8, y - 1)); s.vr(100e3, x - 8, y - 5); s.W((x - 8, y - 2), (x - 8, y - 1)); s.rg(r(100e3), x - 8, y - 1); s.W((x - 5, y - 1), (x - 5, y - u), (x - 1.5 - 1, y - u)); s.H('R', r(100e3), x - 2.5, y - u); s.W((x + .5, y - u), (xo + 1, y - u), (xo + 1, y)); s.W((xo, y), (xo + 1, y))
    s.W((x - 3, y + 1), (x - 4, y + 1), (x - 4, y + d + 1)); s.cg(c(ct), x - 4, y + d + 1); s.W((x - 4, y + d), (x - 2, y + d)); s.H('R', r(rt), x - 2, y + d); s.W((x + 1, y + d), (xo + 1, y + d), (xo + 1, y)); return (x - 4, y + d), (xo + 1, y)
def dual(s, spots, pw, caps=('100N', '1U')): s.ampn(*OP2, spots, pw, caps)
def oast(a):
    s = anasch_sch('TMO_ASTABLE', a); x, y = 30, 24; opv(s, x, y) if 0 else None
    p = s.sym(OP1[0], 'U', x, y, OP1[1], ra=(x + .6, y - 3), va=(x + .6, y - 2.1)); s.W((x - 1, y - 3), (x - 1, y - 4)); s.PW(x - 1, y - 4); s.G(x - 1, y + 3)
    return s, relax(s, x, y, 71.5e3, '10NC', None, 8, 8)
def oast2(a):
    s, (cp, o) = oast(a); s.out('OA_OUT', *o, 38); s.dec(52, 18, ['100N', '1U']); return s
def oshot(a):
    s = anasch_sch('TMO_ONESHOT', a); x, y = 46, 26; opv(s, x, y)
    s.inp('OO_TRIG', 12, 25, 14); s.H('R', r(100), 14, 25); s.W((17, 25), (18, 25)); s.H('C', c('22N'), 18, 25); s.W((21, 25), (24, 25)); s.rg(r(10e3), 23, 25); s.d4(24, 25, 180) if 0 else s.d4(26, 25, 180); s.W((24, 25), (26, 25)); s.W((29, 25), (43, 25)); s.rg(r(576e3), 32, 25)
    s.clamp(O.BAV99, 37, 25)
    s.W((35, 25), (35, 17), (44, 17)); s.H('C', c('2N2'), 44, 17); s.W((47, 17), (51, 17), (51, 26)); s.W((49, 26), (51, 26))
    s.W((43, 27), (41, 27), (41, 34)); s.vr(100e3, 41, 30 + 1) if 0 else None; s.W((41, 34), (36, 34)); s.vr(100e3, 36, 30); s.W((36, 33), (36, 34)); s.rg(r(100e3), 36, 34); s.PW(30, 30); s.V('C', c('1N'), 30, 30); s.W((30, 33), (30, 34), (36, 34))
    s.out('OO_OUT', 51, 26, 53); s.dec(66, 18, ['100N', '1U']); return s
def olatch(a):
    s = anasch_sch('TMO_LATCH', a); x, y = 42, 26; opv(s, x, y)
    s.inp('OL_SET', 12, 25, 16); s.rg(r(100e3), 14, 25); s.H('R', r(1e3), 16, 25); s.W((19, 25), (20, 25)); s.d4(20, 25, 180); s.W((23, 25), (39, 25)); s.rg(r(100e3), 34, 25); s.cg(c('100P'), 26, 25)
    s.W((30, 25), (30, 18), (40, 18)); s.H('R', r(47e3), 40, 18); s.W((43, 18), (46, 18), (46, 26)); s.W((45, 26), (46, 26))
    s.inp('OL_RST', 12, 36, 16); s.rg(r(100e3), 14, 36); s.H('R', r(1e3), 16, 36); s.W((19, 36), (20, 36)); s.d4(20, 36, 180); s.W((23, 36), (37, 36), (37, 27), (39, 27)); s.vr(100e3, 26, 32); s.W((26, 35), (26, 36)); s.rg(r(100e3), 26, 36); s.PW(31, 32); s.V('C', c('10N'), 31, 32); s.W((31, 35), (31, 36))
    s.out('OL_Q', 46, 26, 48); s.dec(62, 18, ['100N', '1U']); return s
def opwm(a):
    s = anasch_sch('TMO_PWM', a, 'A3'); x, y = 30, 26; X, Y = 58, 28
    dual(s, [(x, y), (X, Y)], (74, 26)); cp, o = relax(s, x, y, 71.5e3, '1N', None)
    # comparator: control voltage on +, ramp on -
    s.W(cp, (cp[0] - 0, cp[1])); s.W((x - 4, y + 5), (x - 6, y + 5), (x - 6, y + 13), (52, y + 13), (52, Y + 1), (X - 3, Y + 1)); s.L('OP_RAMP', 52, y + 13)
    s.inp('OP_CTRL', 38, Y - 1, 39); s.H('R', r(100e3), 39, Y - 1); s.W((42, Y - 1), (X - 3, Y - 1)); s.vr(100e3, 44, Y - 5); s.W((44, Y - 2), (44, Y - 1)); s.V('R', r(100e3), 44, Y - 1); s.G(44, Y + 2); s.cg(c('1N'), 48, Y - 1)
    s.out('OP_OUT', X + 3, Y, X + 4); return s
def ovco(a):
    s = anasch_sch('TMO_VCO', a, 'A3'); x, y = 36, 28; X, Y = 64, 30
    dual(s, [(x, y), (X, Y)], (84, 26))
    s.inp('OV_CTRL', 10, 24, 13); s.W((13, 24), (14, 24)); s.H('R', r(51e3), 14, 24); s.W((17, 24), (30, 24), (30, 27), (33, 27)); s.rg(r(51e3), 20, 24); s.cg(c('1N'), 25, 24)
    s.W((13, 24), (13, 33), (14, 33)); s.H('R', r(100e3), 14, 33); s.W((17, 33), (31, 33), (31, 29), (33, 29)); s.W((31, 33), (31, 36), (35, 36)); s.H('C', c('1N'), 35, 36); s.W((38, 36), (41, 36), (41, 28), (39, 28))
    q = s.nf(25, 41, BSS); s.V('R', r(49.9e3), 26, 33); s.W((26, 36), q['3']); s.G(*q['2'])
    s.W((41, 28), (43, 28), (43, 31), (X - 3, 31))                                   # triangle to the inverting input
    s.W((X - 3, 29), (46, 29)); s.vr(100e3, 50, 25); s.W((50, 28), (50, 29)); 
    s.W((57, 29), (57, 22), (62, 22)); s.H('R', r(100e3), 62, 22); s.W((65, 22), (69, 22), (69, 30)); s.W((67, 30), (69, 30)); s.W((46, 29), (46, 28)); s.V('R', r(100e3), 46, 25); s.W((46, 25), (45, 25)); s.G(45, 25)
    s.out('OV_OUT', 69, 30, 71); s.L('OV_TRI', 43, 28, 0)
    s.W((69, 30), (69, 46), (17, 46), (17, 41)); s.H('R', r(1e3), 18, 41); s.W((17, 41), (18, 41)); s.W((21, 41), q['1']); s.cg(c('100P'), 22, 41); return s
def odelay(a):
    s = anasch_sch('TMO_DELAY', a, 'A3'); x, y = 38, 28; X, Y = 60, 28
    dual(s, [(x, y), (X, Y)], (74, 26))
    s.inp('OD_IN', 10, 29, 12); s.H('R', r(1e3), 12, 29); s.W((15, 29), (18, 29)); s.rg(r(1e6), 16, 29); s.H('R', r(182e3), 18, 29); s.W((21, 29), (35, 29)); s.cg(c('100N'), 26, 29)
    s.W((35, 27), (30, 27)); s.vr(100e3, 30, 23); s.W((30, 26), (30, 27)); s.W((30, 27), (24, 27)); s.V('R', r(100e3), 24, 24); s.W((24, 24), (23, 24)); s.G(23, 24)
    s.W((33, 27), (33, 20), (36, 20)); s.H('R', r(100e3), 36, 20); s.W((39, 20), (43, 20), (43, 28)); s.W((41, 28), (43, 28)); s.L('OD_OUT_N', 43, 24)
    s.W((43, 28), (43, 29), (X - 3, 29)); s.W((X - 3, 27), (47, 27)); s.vr(100e3, 50, 23); s.W((50, 26), (50, 27)); s.V('R', r(100e3), 47, 24); s.W((47, 24), (46, 24)); s.G(46, 24); s.out('OD_OUT', X + 3, Y, X + 4); return s
def kick(s, lab, x, y, rk=10):
    """edge-triggered discharge switch: a rising edge opens the FET for about 1 ms. returns the drain node"""
    s.inp(lab, x, y, x + 4); s.rg(r(100e3), x + 2, y); s.H('R', r(1e3), x + 4, y); s.W((x + 7, y), (x + 8, y)); s.H('C', c('10N'), x + 8, y); s.W((x + 11, y), (x + 15, y)); s.rg(r(100e3), x + 13, y); q = s.nf(x + 17, y, BSS); s.G(*q['2']); s.V('R', r(rk), x + 18, y - 5); return (x + 18, y - 5)
def owdt(a):
    s = anasch_sch('TMO_WATCHDOG', a); x, y = 50, 26; opv(s, x, y); k = kick(s, 'OW_KICK', 12, 38); s.W(k, (30, 27)); s.vr(1e6, 30, 22); s.W((30, 25), (30, 27), (47, 27)); s.cg(c('1U'), 35, 27)
    s.W((47, 25), (41, 25)); s.vr(100e3, 41, 21); s.W((41, 24), (41, 25)); s.V('R', r(100e3), 38, 22); s.W((38, 25), (41, 25)); s.W((38, 22), (37, 22)); s.G(37, 22)
    s.W((45, 25), (45, 19), (48, 19)); s.H('R', r(100e3), 48, 19); s.W((51, 19), (55, 19), (55, 26)); s.W((53, 26), (55, 26)); s.out('OW_RST_N', 55, 26, 57); s.dec(70, 18, ['100N', '1U']); return s
# ---- MOSFET versions
def pair(s, xl, xr, y, d=LV):
    """two N-FETs facing outwards: left one mirrored so that both gates point to the middle"""
    a = s.nf(xl, y, d, m='y'); b = s.nf(xr, y, d); s.G(*a['2']); s.G(*b['2']); return a, b
def buf(s, lab, x, y, x0):
    """output inverter so that the load does not touch the timing"""
    s.H('R', r(1e3), x0, y); s.W((x0 + 3, y), (x - 2, y)); s.cg(c('100P'), x0 + 4, y); q = s.nf(x, y, BSS); s.G(*q['2']); s.vr(1e3, x + 1, y - 7); s.W((x + 1, y - 4), q['3']); s.W((x + 1, y - 3), (x + 5, y - 3)); s.L(lab, x + 5, y - 3)
def tast(s, ct, rt, lab, mode):
    """astable: drains left and right, gate resistors between"""
    xl, xr, y, xm = 22, 50, 42, 36; a, b = pair(s, xl, xr, y); da, db, ga, gb = a['3'], b['3'], a['1'], b['1']; s.vr(4.7e3, da[0], 14); s.vr(4.7e3, db[0], 14); s.W((da[0], 17), da); s.W((db[0], 17), db)
    s.W((da[0], 34), (xm - 1.5, 34)); s.H('C', c(ct), xm - 1.5, 34); s.W((xm + 1.5, 34), (gb[0], 34), gb); s.W((db[0], 38), (xm + 1.5, 38)); s.H('C', c(ct), xm - 1.5, 38); s.W((xm - 1.5, 38), (ga[0], 38), ga)
    k = s.sym('Diode:BAT54C', 'D', xm, 20, B54, ra=(xm + 1.8, 21), va=(xm + 1.8, 21.9)); s.W(k['1'], (da[0], 20)); s.W(k['2'], (db[0], 20)); K = k['3']; xa, xb = 29, 43
    if mode == 'ast':
        s.W(K, (xm, 26)); s.W((xa, 26), (xb, 26)); s.V('R', r(rt), xa, 26, left=True); s.V('R', r(rt), xb, 26)
    elif mode == 'pwm':
        v = s.sym('Device:R_Potentiometer_Trim', 'RV', xm, 26, TRIM, a=270, ra=(xm, 29.4 - 0, 90, None), va=(xm, 28.5, 90, None)); s._v = v; s.W(K, v['2']); s.W(v['1'], (xa, 26)) if v['1'][0] < xm else s.W(v['3'], (xa, 26)); s.W(v['3'], (xb, 26)) if v['3'][0] > xm else s.W(v['1'], (xb, 26)); s.V('R', r(rt), xa, 26, left=True); s.V('R', r(rt), xb, 26)
    else:
        q = s.nf(xm - 1, 24, BSS); s.W(K, q['3']); s.W(q['2'], (xm, 27)); s.W((xa, 27), (xb, 27)); s.V('R', r(rt), xa, 27, left=True); s.V('R', r(rt), xb, 27); s.W((xa, 30), (xa, 30)); s._q = q
    e = 30 if mode == 'vco' else 29
    s.W((xa, e), (xa, 38)); s.W((xb, e), (xb, 34)); s.W((ga[0], 38), (xa, 38)); s.W((xb, 34), (gb[0], 34)); s.W(ga, (27, 42)); s.led(27, 42); s.W(gb, (45, 42)); s.led(45, 42, True)
    s.W((db[0], 30), (55, 30)); buf(s, lab, 65, 30, 55); s.dec(74, 18, ['100N', '1U']); return s
def fastable(a): return tast(anasch_sch('TMF_ASTABLE', a, 'A3'), '4N7', 150e3, 'FA_OUT', 'ast')
def fpwm(a): return tast(anasch_sch('TMF_PWM', a, 'A3'), '1N', 15.8e3, 'FP_OUT', 'pwm')
def fvco(a):
    s = tast(anasch_sch('TMF_VCO', a, 'A3'), '1N', 100e3, 'FV_OUT', 'vco'); q = s._q; s.inp('FV_CTRL', 11, 24, 12); s.H('R', r(10e3), 12, 24); s.W((15, 24), q['1']); s.cg(c('1N'), 26, 24) if 0 else s.cg(c('1N'), 17, 24); s.rg(r(1e6), 13 - 0, 27) if 0 else None; return s
def fshot(a):
    s = anasch_sch('TMF_ONESHOT', a, 'A3'); y = 36
    # trigger, edge coupled into Q1
    s.inp('FO_TRIG', 10, y, 12); s.H('R', r(1e3), 12, y); s.W((15, y), (16, y)); s.H('C', c('1N'), 16, y); s.W((19, y), (24, y)); s.rg(r(100e3), 21, y); q1 = s.nf(26, y, BSS); s.G(*q1['2']); q2 = s.nf(36, y, BSS); s.G(*q2['2'])
    s.vr(4.7e3, 27, 17); s.W((27, 20), q1['3']); s.W((27, 30), (37, 30), q2['3']); s.W((37, 30), (39, 30)); s.H('C', c('10NC'), 39, 30); s.W((42, 30), (48, 30), (48, y), (50, y)); s.vr(150e3, 45, 17); s.W((45, 20), (45, 30)); s.W((48, y), (46, y)); s.led(46, y, True); q3 = s.nf(52, y, LV); s.G(*q3['2']); s.vr(4.7e3, 53, 17); s.W((53, 20), q3['3'])
    s.W((53, 27), (66, 27)); s.L('FO_OUT', 66, 27); s.W((58, 27), (58, 43)); s.W((58, 43), (44, 43)); s.H('R', r(1e3), 41, 43); s.W((41, 43), (33, 43), (33, y), q2['1']); s.cg(c('100P'), 33, 43)
    s.dec(72, 18, ['100N', '1U']); return s
def flatch(a):
    s = anasch_sch('TMF_LATCH', a, 'A3'); y = 30; xl, xr = 34, 52; a_, b_ = pair(s, xl, xr, y, BSS); da, db, ga, gb = a_['3'], b_['3'], a_['1'], b_['1']; s.vr(4.7e3, da[0], 14); s.vr(4.7e3, db[0], 14); s.W((da[0], 17), da); s.W((db[0], 17), db)
    s.W((da[0], 22), (41.5, 22)); s.H('R', r(10e3), 41.5, 22); s.W((44.5, 22), (gb[0], 22), gb); s.W((db[0], 25), (44.5, 25)); s.H('R', r(10e3), 41.5, 25); s.W((41.5, 25), (ga[0], 25), ga); s.cg(c('100N'), 39, 33) if 0 else None
    s.W((gb[0], y), (gb[0], y + 0)); s.cg(c('1N'), 38, y); s.W(ga, (38, y)); s.cg(c('100P'), 47, y); s.W(gb, (47, y))
    # set pulls Q_N low, reset pulls Q low
    q3 = s.nf(24, y, NS if 0 else BSS); s.gate('FL_SET', 6, y, 22, 1e3); s.G(*q3['2']); s.W(q3['3'], (25, 20), (da[0], 20)); q4 = s.nf(62, y, BSS, m='y'); s.G(*q4['2']); s.W(q4['3'], (61, 20), (db[0], 20))
    s.W(q4['1'], (72, y)); s.H('R', r(1e3), 72, y); s.W((75, y), (79, y)); s.L('FL_RST', 79, y); s.cg(c('1N'), 67, y); s.rg(r(100e3), 77, y)
    s.W((da[0], 19), (30, 19)); s.L('FL_Q_N', 30, 19, 180); s.W((db[0], 19), (56, 19)); s.L('FL_Q', 56, 19); s.dec(86, 18, ['100N', '1U']); return s
def cmpf(s, x, y, tap, lab, rl=100e3, rs=15e3):
    """comparator from two N-FETs with a common source resistor, input on the gate at (x-2, y). The threshold is the divider on Q(right), not the gate threshold.
    tap 1: output in phase with the input, tap 2: inverted"""
    a_ = s.nf(x, y, BSS); b_ = s.nf(x + 12, y, BSS, m='y'); s.vr(47e3, x + 1, y - 9); s.W((x + 1, y - 6), a_['3']); s.W(a_['2'], (x + 1, y + 3), (x + 11, y + 3), b_['2']); s.V('R', r(rs), x + 6, y + 3); s.G(x + 6, y + 6)
    if tap == 1: s.W(b_['3'], (x + 11, y - 9)); s.PW(x + 11, y - 9); n = (x + 4, y - 4)
    else: s.vr(47e3, x + 11, y - 9); s.W((x + 11, y - 6), b_['3']); s.W((x + 11, y - 4), (x + 14, y - 4)); n = (x + 14, y - 4)
    s.W(b_['1'], (x + 17, y)); s.vr(100e3, x + 17, y - 4); s.W((x + 17, y - 1), (x + 17, y)); s.rg(r(100e3), x + 17, y)
    s.W((x + 1, y - 4), (x + 4, y - 4), (x + 4, y + 9), (x + 8, y + 9)); s.H('R', r(220e3), x + 8, y + 9); s.W((x + 11, y + 9), (x + 14, y + 9), (x + 14, y))
    s.W(n, (n[0], y - 13), (x + 22, y - 13), (x + 22, y - 5)); s.H('R', r(1e3), x + 22, y - 5); s.W((x + 25, y - 5), (x + 27, y - 5)); s.cg(c('100P'), x + 26, y - 5)
    q = s.pf(x + 29, y - 5, F.PFT); s.W(q['2'], (x + 30, y - 9)); s.PW(x + 30, y - 9); s.W(q['3'], (x + 30, y - 2), (x + 35, y - 2)); s.rg(r(10e3), x + 30, y - 2); s.L(lab, x + 35, y - 2); s.dec(x + 44, y - 12, ['100N', '1U'])
def fdelay(a):
    s = anasch_sch('TMF_DELAY', a, 'A3'); y = 30; s.inp('FD_IN', 10, y, 12); s.H('R', r(1e3), 12, y); s.W((15, y), (18, y)); s.rg(r(1e6), 16, y); s.H('R', r(220e3), 18, y); s.W((21, y), (32, y)); s.cg(c('100N'), 26, y); cmpf(s, 34, y, 1, 'FD_OUT', 47e3, 1e3); return s
def fwdt(a):
    s = anasch_sch('TMF_WATCHDOG', a, 'A3'); y = 26; k = kick(s, 'FW_KICK', 10, 38); s.W(k, (28, y)); s.vr(1e6, 28, y - 6); s.W((28, y - 3), (28, y), (38, y)); s.cg(c('1U'), 33, y); cmpf(s, 40, y, 2, 'FW_RST_N'); return s
N, I = {}, {}
BLOCKS = {'TMR_CLOCK_LTC6991': lfclk, 'TMR_VCO_LTC6990': vco, 'TMR_PWM_LTC6992': pwm, 'TMR_ONESHOT_LTC6993': shot, 'TMR_DELAY_LTC6994': delay, 'TMR_POR_LTC6995': por, 'TMR_ASTABLE_555': ast555, 'TMR_ONESHOT_555': mono555, 'TMR_ONESHOT_74HC4538': h4538,
 'TMR_LONG_74HC4060': h4060, 'TMR_SEQ_74HC4017': h4017, 'TMR_WAKE_TPL5110': wake, 'TMR_WATCHDOG_TPL5010': wdt, 'TMR_RTC_DS3231M': rtc,
 'TMO_ASTABLE': oast2, 'TMO_VCO': ovco, 'TMO_PWM': opwm, 'TMO_ONESHOT': oshot, 'TMO_DELAY': odelay, 'TMO_WATCHDOG': owdt, 'TMO_LATCH': olatch,
 'TMF_ASTABLE': fastable, 'TMF_VCO': fvco, 'TMF_PWM': fpwm, 'TMF_ONESHOT': fshot, 'TMF_DELAY': fdelay, 'TMF_WATCHDOG': fwdt, 'TMF_LATCH': flatch}
if __name__ == '__main__':
    from timer_notes import N, I
    O.SUP = 'POWER NETS: VDD and GND are global. Rename them per instance if you use separate supplies.'; O.emit('TIMER', BLOCKS, N, I, *sys.argv[1:])
    import glob
    for f in glob.glob(sys.argv[1] + '/Chinmay_TIMER/*/*/*.json'): t = open(f).read().replace('Power ports VDDA', 'Power ports VDD').replace(' analog instrumentation', ''); open(f, 'w').write(t)
