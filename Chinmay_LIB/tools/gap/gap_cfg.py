"""layout settings for the gap blocks. The pairs (which pad sits next to which IC pin) come from gap_pairs.json, written by gap_blocks.py"""
import json, math, os
PAIRS = json.load(open(os.environ.get('GAP_PAIRS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gap_pairs.json'))))
U0 = {'U1': (0, 0, 0)}
def pw(w, *n): return {k: w for k in n}
def under(x, y, ref='U1'):
    """no tracks or vias on the board under the middle of a sensor package"""
    def hook(L, terms, full, dx, dy, E): px, py = [v / 1e6 for v in L.fp[ref].GetPosition()]; from_ = L.keep.append((px - 100 - x, py - 100 - y, px - 100 + x, py - 100 + y, 'all'))
    return hook
def inner(pins, reach, ref='U1', ep='29', side=False):
    """GND pins of a package with a thermal pad: a short track from the pin inwards to the pad, no via outside"""
    def hook(L, *a):
        cx, cy = [v / 1e6 - 100 for v in L.fp[ref].GetPosition()]
        for p in pins:
            x, y = L.pos(ref, p); dx, dy = x - cx, y - cy; h = side or abs(dx) > abs(dy); e = lambda v: v - math.copysign(reach, v)
            L.track('GND', [(x, y), (cx + (e(dx) if h else dx), cy + (dy if h else e(dy)))], .25)
    return dict(hook=hook, noviapads=[(ref, p) for p in (*pins, ep)])
def step(L, terms, full, dx, dy, E):
    """motor side of the TMC2209 by hand: outputs to the right, VM on a spine on the bottom, sense resistors next to their pins"""
    inner(['3', '7', '13', '18', '20', '25'], .9)['hook'](L)
    P = lambda x, y: (round(x + dx, 3), round(y + dy, 3)); U = lambda n: L.pos('U1', n); T = lambda net, pts, w, **k: L.track(full(net), pts, w, **k)
    for s_, vm, cap, br, rs, a, o1, b, o2 in ((-1, '28', 'C2', '27', 'R2', '26', 'STEP_OB1', '1', 'STEP_OB2'), (1, '22', 'C1', '23', 'R1', '24', 'STEP_OA1', '21', 'STEP_OA2')):
        c = L.pos(cap, 1); T('VM', [U(vm), P(3.45, 1.5 * s_), P(3.45, 2.2 * s_)], .25); T('VM', [P(3.45, 2.2 * s_), P(3.45, 4.6 * s_)], .8); T('VM', [P(3.45, 4.6 * s_), c], .8)
        for y in (2.9, 3.8): L.via(full('VM'), *P(3.45, y * s_))
        r = L.pos(rs, 1); T('STEP_BRB' if s_ < 0 else 'STEP_BRA', [U(br), P(4.3, s_), r], .25)
        T(o1, [U(a), P(5.4, .5 * s_)], .25); T(o1, [P(5.4, .5 * s_), P(10, .55 * s_)], .6); T(o2, [U(b), P(1.5, 4.6 * s_)], .25); T(o2, [P(1.5, 4.6 * s_), P(1.5, 5.2 * s_), P(2.4, 6.1 * s_), P(10, 6.1 * s_)], .8)
        terms[full(o1)] = [P(10, .55 * s_)]; terms[full(o2)] = [P(10, 6.1 * s_)]; terms.pop(full('STEP_BRB' if s_ < 0 else 'STEP_BRA'))
    T('VM', [P(3.45, -3.8), P(3.45, 7.6)], 1.0, layer=B); c5, c3 = L.pos('C5', 1), L.pos('C3', 1)
    for x in (2.6, 3.45, 4.3): L.via(full('VM'), *P(x, 7.6))
    T('VM', [P(2.6, 7.6), P(10, 7.6)], 1.2); T('VM', [P(2.6, 7.6), P(4.3, 7.6)], 1.0, layer=B); T('VM', [P(2.6, 7.6), c3], 1.6); v = (c5[0], c5[1] - 1.2); L.via(full('VM'), *v); T('VM', [c5, v], .25); T('VM', [v, (P(3.45, 0)[0], v[1]), P(3.45, -3.8)], .4, layer=B); terms[full('VM')] = [P(10, 7.6)]
def bldc(L, terms, full, dx, dy, E):
    """motor side of the DRV8313 by hand: phases to the left, VM and the common sense net on the bottom next to the chip"""
    inner(['14', '20', '28'], 1.4, side=True)['hook'](L)
    P = lambda x, y: (round(x + dx, 3), round(y + dy, 3)); U = lambda n: L.pos('U1', n); T = lambda net, pts, w, **k: L.track(full(net), pts, w, **k); via = lambda net, *q: [L.via(full(net), *P(*k)) for k in q]; I = 'BL_ISENSE'
    for net, pin, pts, y in (('BL_OUT1', '5', [(-3.6, -1.625), (-3.95, -1.28), (-5.5, -1.28), (-6.1, -.65)], -.65), ('BL_OUT2', '8', [(-5.6, .325), (-6.1, .65)], .65), ('BL_OUT3', '9', [(-5.1, .975), (-6.1, 1.95)], 1.95)):
        T(net, [U(pin)] + [P(*q) for q in pts], .25); T(net, [P(-6.1, y), P(-12.5, y)], .9); terms[full(net)] = [P(-12.5, y)]
    T(I, [U('6'), P(-4.1, -.65)], .25); T(I, [U('7'), P(-4.1, -.65)], .25); T(I, [P(-4.1, -.65), P(-4.95, -.65)], .4); T(I, [U('10'), P(-4.1, 1.7)], .25); T(I, [U('12'), P(-4.0, 2.9)], .25); via(I, (-4.1, -.65), (-4.95, -.65), (-4.1, 1.7), (-4.0, 2.9), (-.2, 10.2), (-.2, 11), (-.2, 11.8))
    T(I, [P(-4.95, -.65), P(-4.05, -.65), P(-4.05, 10.2), P(-3.25, 11), P(-.2, 11)], .8, layer=B); T(I, [P(-.2, 10.2), P(-.2, 11.8)], .8, layer=B); r = L.pos('R1', 1); T(I, [P(-.2, 10.2), P(-.2, 11.8)], .6); [T(I, [P(-.2, 11 + k), (r[0], r[1] + k)], .8) for k in (-.8, 0, .8)]; terms[full(I)] = [r]
    T('VM', [U('4'), P(-4.4, -2.22), L.pos('C1', 1)], .25); T('VM', [P(-4.4, -2.22), L.pos('C1', 1)], .5); T('VM', [U('11'), P(-4.95, 2.3)], .25); T('VM', [P(-4.95, 2.3), L.pos('C2', 1)], .5); via('VM', (-4.4, -2.22), (-4.95, 2.3), (-5.35, 5.3), (-6.15, 5.3))
    T('VM', [P(-4.4, -2.22), P(-5.95, -1.6), P(-5.95, 5.3)], .8, layer=B); T('VM', [P(-4.95, 2.3), P(-5.95, 2.3)], .6, layer=B); T('VM', [P(-5.35, 5.3), P(-6.15, 5.3)], .8, layer=B); T('VM', [P(-5.35, 5.3), P(-12.5, 5.3)], 1.2); T('VM', [P(-11.4, 5.3), L.pos('C3', 1)], 1.6)
    c = L.pos('C4', 1); via('VM', (-8.7, -5.9)); T('VM', [c, P(-8.7, -5.9)], .25); T('VM', [P(-8.7, -5.9), P(-8.7, -1.9), P(-5.95, -1.6)], .4, layer=B); terms[full('VM')] = [P(-12.5, 5.3)]
    T('BL_VCP', [U('3'), P(-7.3, -2.925), P(-7.6, -3.3), L.pos('C4', 2)], .25); T('BL_CPH', [U('2'), P(-5.1, -3.575), P(-5.4, -3.9), L.pos('C5', 1)], .25); T('BL_CPL', [U('1'), P(-3.5, -4.225), P(-3.8, -4.5), L.pos('C5', 2)], .25)
    for n in ('BL_VCP', 'BL_CPH', 'BL_CPL'): terms.pop(full(n))
def imu(L, *a):
    under(.75, .5)(L, *a)
    for x, y in (('2', '3'), ('6', '7')): L.track('GND', [L.pos('U1', x), L.pos('U1', y)], .25)
B = 2                                                            # KiCad's number of the bottom copper layer
Q = lambda p, a, b: [f'{p}{i}' for i in range(a, b)]
CFG = {
 'BUCK_TPS563201': dict(prefix='', L=['VIN', 'EN'], R=['VOUT'], clr=.15, width={'VIN': .8, 'VOUT': 1.2, 'SW': .8}, w={'SW': 5}, first=['SW'], wide_first=1, gvias={('U1', '1'): 3, ('C5', '2'): 2, ('C1', '2'): 2}),
 'BUCK_TLV62569': dict(prefix='', L=['VIN', 'EN'], R=['VOUT'], clr=.15, width={'VIN': .8, 'VOUT': 1.2, 'SW': .8}, w={'SW': 5}, first=['SW'], wide_first=1, gvias={('U1', '2'): 3, ('C4', '2'): 2}),
 'VTT_TPS51200': dict(prefix='VTT_', L=['VDDQ', 'VDD', 'EN'], R=['VTT', 'REFOUT', 'PGOOD'], clr=.15, pw=.25, zones=[('VTT', ['U1', 'C4', 'C5', 'C6']), ('VDDQ', ['U1', 'C1', 'C2'])], gvias={('U1', '11'): 4}),
 'NEG_LMC7660': dict(prefix='NEG_', L=['VPOS'], R=['VNEG']),
 'PWR_INPUT_DC': dict(prefix='DCIN_', L=['RAW'], R=['VIN'], gap=.9, clr=.25, width=pw(1.6, 'DCIN_RAW', 'DCIN_F', 'DCIN_P', 'VIN'), wide_first=1, gvias={('D1', '1'): 4, ('C5', '2'): 2, ('C2', '2'): 2}),
 'ISO_DCDC_1W': dict(prefix='ISO_', L=['VDD_ISO', 'GND_ISO'], R=['VDD'], names={'VDD_ISO': 'VISO', 'GND_ISO': 'GISO'}, gap=.7, fixed={'U1': (0, 0, 270), 'C5': (-3.81, 7.2, 180)}, iso=(-4.2, -3.42), keep=[(-4.25, -6, -3.37, -1.4)]),
 'POE_PD_TPS2378': dict(prefix='PD_', L=['A1', 'A2', 'B1', 'B2'], R=['VPOE', 'EN', 'T2P_N'], clr=.25, pw=.8, gap=.9, width=pw(.8, 'PD_A1', 'PD_A2', 'PD_B1', 'PD_B2', 'PD_VSS', 'VPOE'), wide_first=1, gvias={('U1', '5'): 3, ('C2', '2'): 2}),
 'LIN_TJA1021': dict(prefix='LIN_', L=['VDD', 'TXD', 'RXD', 'SLP_N', 'WAKE_N'], R=['VBAT', 'BUS', 'INH']),
 'FRAM_SPI_2Mb_MB85RS2MTA': dict(prefix='FRAM_', L=['CS_N', 'MISO', 'WP_N', 'VDD'], R=['SCLK', 'MOSI', 'HOLD_N']),
 'PSRAM_QSPI_64Mb_APS6404L': dict(prefix='PSRAM_', L=['CS_N', 'IO1', 'IO2', 'VDD'], R=['CLK', 'IO0', 'IO3']),
 'SDRAM_256Mb_IS42S16160J': dict(prefix='SDR_', L=['DQ' + str(i) for i in range(8)] + ['DQML', 'WE_N', 'CAS_N', 'RAS_N', 'CS_N', 'BA0', 'BA1', 'A10', 'A0', 'A1', 'A2', 'A3'], R=['DQ' + str(i) for i in range(8, 16)] + ['DQMH', 'CLK', 'CKE', 'A12', 'A11', 'A9', 'A8', 'A7', 'A6', 'A5', 'A4', 'VDD'], clr=.15, pw=.25, pitch=1.25, fixed={**U0, 'C1': (-8.7, -12.4, 180), 'C2': (-8.7, -8.8, 180), 'C3': (-8.7, -4, 180), 'C4': (-8.7, 0, 180), 'C5': (-8.7, 10.4, 180), 'C6': (8.7, -1.6, 0), 'C7': (8.7, -6.4, 0), 'C8': (-3.5, -13.4, 0), 'C9': (2, -13.4, 0), 'R1': (8.7, 2.4, 180), 'R2': (4.5, 13.2, 0), 'R3': (-4.5, 13.2, 180)}),
 'STEP_TMC2209': dict(prefix='STEP_', L=['VDD', 'STEP', 'DIR', 'EN_N', 'UART', 'MS1', 'MS2', 'DIAG', 'INDEX'], R=['VM', 'OA1', 'OA2', 'OB1', 'OB2'], clr=.15, pw=.25, gap=.6, width={'VM': 1.2, **pw(.6, 'STEP_OA1', 'STEP_OA2', 'STEP_OB1', 'STEP_OB2')},
    fixed={'U1': (0, 0, 270), 'R2': (6.9, -2, 0), 'R1': (6.9, 2, 0), 'C2': (5.3, -4.6, 0), 'C1': (5.3, 4.6, 0), 'C3': (6.6, 13.3, 0), 'C7': (-.5, -4.8, 180), 'C5': (-4.4, -4.8, 0)}, keep=[(2.9, -6.8, 10, 8.4), (-6, -6.8, 2.9, -2.9), (.9, 2.9, 2.9, 8.4)], edge=.5,
    hook=step, noviapads=inner(['3', '7', '13', '18', '20', '25'], .9)['noviapads'], gvias={('R1', '2'): 3, ('R2', '2'): 3, ('C3', '2'): 3}),
 'BLDC_DRV8313': dict(prefix='BL_', L=['OUT1', 'OUT2', 'OUT3', 'VM'], R=['IN1', 'EN1', 'IN2', 'EN2', 'IN3', 'EN3', 'SLEEP_N', 'RESET_N', 'FAULT_N', 'OC_N', 'VDD', 'ISENSE'], clr=.15, pw=.3, gap=.6, width={'VM': 1.2, **pw(.9, 'BL_OUT1', 'BL_OUT2', 'BL_OUT3')},
    fixed={'U1': (0, 0, 0), 'C5': (-4.6, -6.6, 0), 'C4': (-7.6, -5.1, 270), 'C1': (-6.2, -2.1, 180), 'C2': (-5.85, 3.3, 180), 'C3': (-7, 11, 0), 'R1': (4.2, 11, 0)}, keep=[(-13.2, -7.5, -3.3, 6.4), (-.8, 9, .3, 13)], edge=.5,
    hook=bldc, noviapads=inner(['14', '20', '28'], 1)['noviapads'], gvias={('R1', '2'): 5, ('C3', '2'): 3}),
 'IMU_LSM6DSO': dict(prefix='IMU_', L=['SDA', 'SCL', 'SDO', 'INT1'], R=['CS', 'INT2', 'VDD'], clr=.15, pw=.25, gap=1.0, hook=imu, noviapads=[('U1', '3'), ('U1', '7')]),
 'ENC_AS5600': dict(prefix='ENC_', L=['VDD', 'OUT'], R=['SDA', 'SCL', 'DIR'], fixed=U0, keep=[(-4.5, -4.5, 4.5, 4.5)]),
 'SENS_NTC_4CH': dict(prefix='NTC_', L=['T1', 'T2', 'T3', 'T4', 'VDDA'], R=['OUT1', 'OUT2', 'OUT3', 'OUT4']),
 'LOADCELL_NAU7802': dict(prefix='LC_', L=['EXC', 'SP', 'SN'], R=['VDD', 'SDA', 'SCL', 'DRDY']),
 'TOF_VL53L1X': dict(prefix='TOF_', L=['VDD', 'XSHUT'], R=['SDA', 'SCL', 'INT_N'], clr=.15, pw=.25),
 'MUX_74HC4051': dict(prefix='MUX_', L=['A4', 'A6', 'COM', 'A7', 'A5', 'EN_N', 'VEE'], R=['VDD', 'A2', 'A1', 'A0', 'A3', 'S0', 'S1', 'S2'], fixed=U0),
 'LED_PCA9685': dict(prefix='PWM_', L=Q('CH', 0, 8) + ['VDD'], R=Q('CH', 8, 16) + ['OE_N', 'SCL', 'SDA'], clr=.15, pw=.25, gap=.9, pitch=1.6, fixed=U0),
 'LED_AL8860': dict(prefix='LED_', L=['VLED', 'CTRL'], R=['A', 'K'], names={'LED_A': 'LED+', 'LED_K': 'LED-'}, clr=.15, gap=.9, width={'VLED': .5, 'LED_A': .5, 'LED_K': 1.0, 'LED_SW': .5}, first=['LED_SW'], w={'LED_SW': 5}, gvias={('U1', '9'): 3, ('C2', '2'): 2}),
 'MIC_ICS43434': dict(prefix='MIC_', L=['VDD', 'LR'], R=['SCK', 'WS', 'SD'], clr=.15, pw=.25),
 'HAPTIC_DRV2605L': dict(prefix='HAP_', L=['SCL', 'SDA', 'TRIG', 'EN'], R=['VDD', 'OUTP', 'OUTN'], clr=.15, pw=.25, width=pw(.3, 'HAP_OUTP', 'HAP_OUTN')),
}
CFG['PWR_INPUT_DC']['prefix'] = 'DCIN_'
for n, c in CFG.items(): c.setdefault('edge', .5); c['pairs'] = [tuple(p) for p in PAIRS.get(n, [])]
