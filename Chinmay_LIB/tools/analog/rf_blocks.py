"""Chinmay_RF design blocks: 50 ohm building blocks for the 868/915 MHz band (tables give other bands).
Run: KISYM=<symbols dir> python3 rf_blocks.py <repo root> [annotated twin dir]"""
import sys
from anasch import *
import anasch, opamp_blocks as O
C04, L04, R04 = 'Capacitor_SMD:C_0402_1005Metric', 'Inductor_SMD:L_0402_1005Metric', 'Resistor_SMD:R_0402_1005Metric'
SOD3, SOD5 = 'Diode_SMD:D_SOD-323', 'Diode_SMD:D_SOD-523'
def rc(pf):
    """0402 C0G 50 V"""
    if pf < 10: k = f'{pf:.1f}'.replace('.', 'R'); a, b = 'BA01D', 'BB5NNNC'; tol = '0.1 pF'
    else: e = len(str(int(pf))) - 2; k = f'{int(pf) // 10 ** e}{e}'; a, b = 'JA01D', 'JB5NNNC'; tol = '5 %'
    v = '1nF' if pf == 1000 else f'{pf:g}pF'; return P(v, C04, 'Murata', f'GRM1555C1H{k}{a}', 'Samsung', f'CL05C{k}{b}', f'{v} {tol} C0G 50 V 0402')
C100N = P('100nF', C04, 'Murata', 'GRM155R71C104KA88D', 'Samsung', 'CL05B104KO5NNNC', '100 nF 10 % X7R 16 V 0402')
def rl(nh):
    k = f'{nh:.1f}'.replace('.', 'N') if nh < 10 else f'{int(nh)}N'
    return P(f'{nh:g}nH', L04, 'Murata', f'LQG15HS{k}J02D', 'TDK', f'MLG1005S{k}JT000', f'{nh:g} nH 5 % multilayer RF inductor 0402. Lower loss: Murata LQW15AN series (wire wound)')
def rr(o):
    if o == 0: return P('0R', R04, 'Yageo', 'RC0402JR-070RL', 'Panasonic', 'ERJ-2GE0R00X', '0R jumper 0402')
    d = f'{o:g}R' if o < 1000 else f'{o / 1000:g}k'; y = f'{o:g}R' if o < 1000 else f'{o / 1000:g}K'
    if '.' in y: y = y[:-1].replace('.', y[-1])
    m, e = float(o), 0
    while m >= 1000: m /= 10; e += 1
    p = f'{round(m)}{e}' if o >= 100 else f'{o:.1f}'.replace('.', 'R')
    return P(d, R04, 'Yageo', f'RC0402FR-07{y}L', 'Panasonic', f'ERJ-2RKF{p}X', f'{d} 1 % 0402')
CHK = P('68nH', 'Inductor_SMD:L_0603_1608Metric', 'Murata', 'LQW18AN68NJ00D', 'Coilcraft', '0603CS-68NXJRW', '68 nH 5 % wire wound RF choke 0603, 340 mA')
UFL = P('U.FL', 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical', 'Hirose', 'U.FL-R-SMT-1(10)', 'I-PEX', '20279-001E-03', '50 ohm micro coaxial connector, U.FL / MHF I type')
ESD = P('PESD5V0F1BL', 'Diode_SMD:D_SOD-882', 'Nexperia', 'PESD5V0F1BL,315', 'Texas Instruments', 'TPD1E0B04DPYR', 'Bidirectional ESD diode, 0.4 pF (Nexperia) or 0.13 pF (TI, 3.6 V working voltage), 1.0 x 0.6 mm')
PIN = P('RN142S', SOD5, 'Rohm', 'RN142SMT2R', 'Toshiba', '1SV308,L3F', 'RF PIN diode, 2 ohm at 10 mA, 0.45 pF, SOD-523')
DET = P('BAT15-03W', SOD3, 'Infineon', 'BAT1503WE6327HTSA1', 'Nexperia', '1PS76SB17,115', 'RF Schottky detector diode 4 V, 0.35 pF (Nexperia part about 1 pF: less sensitive), SOD-323')
SAW = P('SAW 866.5 MHz', 'Chinmay_Footprints:Filter_SAW_3.0x3.0mm_6pad', 'TAI-SAW', 'TA0801A', 'Vanlong', 'SF2137E-2', 'SAW band-pass 3.0 x 3.0 mm, 6 pads: 2 = in, 5 = out, others GND, 50 ohm without matching. The second part is centred at 869 MHz')
AMP = P('ADL5611', 'Package_TO_SOT_SMD:SOT-89-3', 'Analog Devices', 'ADL5611ARKZ-R7', 'Mini-Circuits', 'GVA-84+', 'Gain block 5 V, 50 ohm, SOT-89: 1 = in, 2 and tab = GND, 3 = out and bias')
class R(Sch):
    KIND = dict(Sch.KIND, I=('Device:L', 'L', 0, 90), S=('Device:D_Schottky', 'D', 270, 180), PD=('Device:D', 'D', 270, 180), PN=('Device:D', 'D', 90, 0))
    def sh(s, k, d, x, y=20, **o): s.V(k, d, x, y, **o); s.G(x, y + 3)
    def line(s, y, a, b, parts):
        """horizontal line from a to b with parts {x: (kind, part, options)}"""
        x = a
        for q in sorted(parts):
            k, d, *o = parts[q]; s.W((x, y), (q, y)); s.H(k, d, q, y, **(o[0] if o else {})); x = q + 3
        s.W((x, y), (b, y))
    def io(s, a, b, x0, x1, y=20): s.L(a, x0, y, 180); s.L(b, x1, y)
def match(a):
    s = R('RF_ANT_MATCH', a); s.line(20, 14, 46, {23: ('I', dict(rr(0), desc='0R 0402, replace with the matching inductor or capacitor'))}); s.L('MA_RF', 14, 20, 180); s.sh('C', dict(rc(1.0), value='DNP'), 19, dnp=True); s.sh('C', dict(rc(1.0), value='DNP'), 30, dnp=True); s.sh('T', ESD, 36)
    j = s.sym('Connector:Conn_Coaxial', 'J', 48, 20, UFL, ra=(49.4, 19.6), va=(49.4, 20.6)); s.G(*j['2']); s.L('MA_ANT', 41, 20, 90); return s
def atten(a):
    s = R('RF_ATTENUATOR', a); s.line(20, 14, 40, {24: ('R', rr(71.5))}); s.io('AT_IN', 'AT_OUT', 14, 40); s.sh('R', rr(95.3), 20); s.sh('R', rr(95.3), 31); return s
def tee(a):
    s = R('RF_BIAS_TEE', a); s.line(26, 14, 40, {20: ('C', rc(100))}); s.io('BT_RF', 'BT_RF_DC', 14, 40, 26); s.V('I', CHK, 30, 20); s.W((30, 23), (30, 26)); s.W((30, 20), (30, 16), (38, 16)); s.sh('C', rc(100), 34, 16); s.H('R', r(10), 38, 16); s.W((41, 16), (53, 16)); s.sh('C', C100N, 44, 16); s.sh('C', c('1U'), 49, 16); s.L('BT_VDC', 53, 16); return s
def lpf(a):
    s = R('RF_LPF', a); s.line(20, 14, 48, {22: ('I', rl(10)), 34: ('I', rl(10))}); s.io('LP_IN', 'LP_OUT', 14, 48); s.sh('C', rc(3.3), 19); s.sh('C', rc(6.2), 29.0); s.sh('C', rc(3.3), 41); return s
def saw(a):
    s = R('RF_SAW_BPF', a); s.line(20, 14, 29, {21: ('C', rc(100))}); s.line(20, 37, 52, {42: ('C', rc(100))}); s.io('SW_IN', 'SW_OUT', 14, 52); s.sh('I', dict(rl(10), value='DNP'), 27, dnp=True); s.sh('I', dict(rl(10), value='DNP'), 39, dnp=True, )
    p = s.sym('RF_Filter:B3715', 'FL', 33, 20, SAW, ra=(33, 15.9, 0, None), va=(33, 16.8, 0, None)); s.G(*p['1']); return s
def balun(a):
    s = R('RF_BALUN', a); s.line(17, 24, 44, {27: ('I', rl(13))}); s.line(27, 24, 44, {27: ('C', rc(2.4))}); s.L('BL_SE', 14, 22, 180); s.W((14, 22), (24, 22)); s.W((24, 17), (24, 27)); s.sh('C', rc(2.4), 33, 17); s.sh('I', rl(13), 33, 27); s.L('BL_P', 44, 17); s.L('BL_N', 44, 27); return s
def split(a):
    s = R('RF_SPLITTER', a); s.line(16, 24, 46, {27: ('I', rl(13))}); s.line(26, 24, 46, {27: ('I', rl(13))}); s.L('SP_COM', 14, 21, 180); s.W((14, 21), (24, 21)); s.W((24, 16), (24, 26)); s.sh('C', rc(5.1), 19, 21); s.sh('C', rc(2.4), 33, 26); s.sh('C', rc(2.4), 33, 16)
    s.W((40, 16), (40, 19)); s.V('R', rr(100), 40, 19); s.W((40, 22), (40, 26)); s.L('SP_1', 46, 16); s.L('SP_2', 46, 26); return s
def gain(a):
    s = R('RF_GAIN_BLOCK', a); s.line(26, 14, 26, {19: ('C', rc(100))}); s.L('GB_IN', 14, 26, 180); u = s.sym('RF_Amplifier:ADL5610', 'U', 29, 26, AMP, ra=(29.6, 22.8), va=(29.6, 23.7)); s.G(*u['2'])
    s.line(26, 32, 47, {39: ('C', rc(100))}); s.L('GB_OUT', 47, 26); s.V('I', CHK, 35, 20); s.W((35, 23), (35, 26)); s.W((35, 20), (35, 16), (53, 16)); s.sh('C', rc(100), 39, 16); s.sh('C', C100N, 44, 16); s.sh('C', c('1U'), 49, 16); s.L('GB_5V', 53, 16); return s
def trsw(a):
    s = R('RF_TR_SWITCH', a, paper='A3'); y = 28; s.line(y, 14, 72, {17: ('C', rc(100)), 31: ('PD', PIN), 47: ('I', rl(9.1)), 62: ('C', rc(100))}); s.io('TR_TX', 'TR_RX', 14, 72, y)
    s.V('I', CHK, 25, 21); s.W((25, 24), (25, y)); s.W((25, 21), (25, 17), (33, 17)); s.sh('C', rc(100), 29, 17); s.H('R', rr(150), 33, 17); s.W((36, 17), (44, 17)); s.sh('C', rc(100), 39, 17); s.L('TR_TXEN', 44, 17)
    s.W((40, y), (40, 30)); s.V('C', rc(100), 40, 30); s.W((40, 33), (40, 34)); s.L('TR_ANT', 40, 34, 270); s.sh('C', rc(3.6), 44, y); s.sh('C', rc(3.3), 53, y); s.sh('PN', PIN, 58, y); return s
def det(a):
    s = R('RF_DETECTOR', a); y = 24; s.line(y, 14, 50, {22: ('C', rc(100)), 30: ('S', DET), 41: ('R', rr(1000))}); s.io('PD_RF', 'PD_OUT', 14, 50, y); s.sh('R', rr(60.4), 18, y)
    s.W((27, y), (27, y + 1)); e = s.sym('Device:D_Schottky', 'D', 27, y + 2.5, DET, a=270, ra=(28, y + 2, 90, 'left'), va=(28, y + 3, 90, 'left')); s.G(27, y + 4); s.sh('C', rc(100), 36, y); s.sh('R', rr(100000), 46, y); return s
BLOCKS = {'RF_ANT_MATCH': match, 'RF_ATTENUATOR': atten, 'RF_BIAS_TEE': tee, 'RF_LPF': lpf, 'RF_SAW_BPF': saw, 'RF_BALUN': balun, 'RF_SPLITTER': split, 'RF_GAIN_BLOCK': gain, 'RF_TR_SWITCH': trsw, 'RF_DETECTOR': det}
if __name__ == '__main__':
    from rf_notes import N, I
    O.SUP = 'POWER NETS: GND is global. All other nets are local labels with a block prefix.'; O.emit('RF', BLOCKS, N, I, *sys.argv[1:])
