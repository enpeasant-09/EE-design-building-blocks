"""Chinmay_OPAMP design blocks: op amp circuits for sensing, instrumentation and measurement.
Run: KISYM=<symbols dir> python3 opamp_blocks.py <repo root> [annotated twin dir]"""
import re, sys, os, json
from anasch import *
S23, SO8, SO14, SOT = 'Package_TO_SOT_SMD:SOT-23-5', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'Package_TO_SOT_SMD:SOT-23'
AO = 'Amplifier_Operational:'
ZD1 = P('OPA333', S23, 'Texas Instruments', 'OPA333AIDBVR', 'onsemi', 'NCS333SN2T1G', 'Zero-drift RRIO op amp, 1.8-5.5 V, 350 kHz, SOT-23-5. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/opa333.pdf')
ZD2 = P('OPA2333', SO8, 'Texas Instruments', 'OPA2333AIDR', 'onsemi', 'NCS2333DR2G', 'Dual zero-drift RRIO op amp, 1.8-5.5 V, 350 kHz, SOIC-8. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/opa2333.pdf')
ZD4 = P('NCS4333', SO14, 'onsemi', 'NCS4333DR2G', 'Analog Devices', 'ADA4522-4ARZ', 'Quad zero-drift op amp, SOIC-14, standard pinout. ADA4522-4 needs 4.5 V and its input stops 1.5 V below the supply', 'https://www.onsemi.com/pdf/datasheet/ncs333-d.pdf')
GP1 = P('TLV9061', S23, 'Texas Instruments', 'TLV9061IDBVR', 'STMicroelectronics', 'TSV911ILT', 'CMOS RRIO op amp, about 8-10 MHz, pA input current, 2.5-5.5 V, SOT-23-5. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/tlv9061.pdf')
GP2 = P('TLV9062', SO8, 'Texas Instruments', 'TLV9062IDR', 'STMicroelectronics', 'TSV912IDT', 'Dual CMOS RRIO op amp, about 8-10 MHz, pA input current, 2.5-5.5 V, SOIC-8. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/tlv9062.pdf')
HV1 = P('OPA197', S23, 'Texas Instruments', 'OPA197IDBVR', 'STMicroelectronics', 'TSB711ILT', '36 V RRIO precision op amp, SOT-23-5. Same pinout from both makers', 'https://www.ti.com/lit/ds/symlink/opa197.pdf')
INA = P('AD623', SO8, 'Analog Devices', 'AD623ARZ', 'Texas Instruments', 'INA126UA', 'Instrumentation amp, one gain resistor, SOIC-8 with the AD620 pinout. The gain formula differs per part, see the note', 'https://www.analog.com/media/en/technical-documentation/data-sheets/AD623.pdf')
BAV199 = P('BAV199', SOT, 'Nexperia', 'BAV199,215', 'onsemi', 'BAV199LT1G', 'Dual series diode 70 V, 5 nA max leakage, SOT-23')
BAV99 = P('BAV99', SOT, 'Nexperia', 'BAV99,215', 'onsemi', 'BAV99LT1G', 'Dual series switching diode 70 to 100 V, SOT-23')
SHUNT = P('10mR', 'Resistor_SMD:R_1206_3216Metric', 'Vishay Dale', 'WSL1206R0100FEA', 'Stackpole', 'CSNL1206FT10L0', '10 mOhm 1% current sense 1206')
R100P = P('100R 0.1%', 'Resistor_SMD:R_1206_3216Metric', 'Yageo', 'RT1206BRD07100RL', 'Panasonic', 'ERA-8AEB101V', '100R 0.1% 25ppm 1206, loop burden')
Z12 = P('12V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C12S-7-F', 'onsemi', 'MM3Z12VT1G', '12V zener SOD-323, gate clamp')
Z5 = P('5.6V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C5V6S-7-F', 'onsemi', 'MM3Z5V6T1G', '5.6V zener SOD-323, output clamp')
PF = P('BSS84', SOT, 'onsemi', 'BSS84LT1G', 'Nexperia', 'BSS84,215', 'P-MOSFET -50V 130mA SOT-23')
PTC = P('100mA 60V', 'Chinmay_Footprints:Fuse_1812_PTC_4.55x3.24mm', 'Bourns', 'MF-MSMF010-2', 'Littelfuse', '1812L010/60DR', 'Resettable fuse 100 mA hold, 300 mA trip, 60 V, 1812')
TV12 = P('SMBJ12A', 'Diode_SMD:D_SMB', 'Littelfuse', 'SMBJ12A', 'Vishay', 'SMBJ12A-E3/52', 'TVS 12 V unidirectional 600 W SMB')
NTC = P('10k NTC', C.FP['0603R'], 'Murata', 'NCP18XH103F03RB', 'TDK', 'NTCG163JF103FT1', '10k 1% NTC B3380 0603, cold junction')
RHV = r(470e3)
SY = {'ZD1': AO + 'OPA333xxDBV', 'ZD2': AO + 'OPA2333xxD', 'ZD4': AO + 'Opamp_Quad', 'GP1': AO + 'TLV9061xDBV', 'GP2': AO + 'TLV9062xD', 'HV1': AO + 'OPA197xDBV'}
SUP = 'POWER NETS: VDDA and GND are global. Rename them per instance if you use separate analog supplies.'
NOTES, INFO = {}, {}

def vsense(a):
    s = Sch('AFE_VSENSE', a); n = 'VS_'; y = 20
    s.inp(n + 'IN', 14, y, 16); s.H('R', RHV, 16, y); s.W((19, y), (21, y)); s.H('R', RHV, 21, y); s.W((24, y), (43, y))
    s.rg(r(39200), 27, y); s.cg(c('10N'), 32, y); s.clamp(BAV199, 37, y)
    s.amp1(SY['ZD1'], ZD1, 46, y + 1); s.follow(46, y + 1, 7); s.outrc(49, y + 1, 100, '10N', n + 'OUT'); s.dec(66, y - 4, ['100N', '1U']); return s
NOTES['AFE_VSENSE'] = '''AFE_VSENSE - DC voltage input, 0 to 60 V in, 0 to 2.40 V out (gain 0.0400).
RANGE: Vout = Vin x R3 / (R1 + R2 + R3). Change R3 to change the range. Two 470k resistors share the voltage: 0603 parts are rated 75 V each, so do not go above 120 V.
FILTER: R3 and C1 give about 420 Hz. D1 has under 5 nA leakage, which adds less than 0.2 mV.
OVERVOLTAGE: D1 steers the fault current (under 0.1 mA at 60 V over range) into VDDA.
OUTPUT: 100R and 10 nF hold the ADC input while it samples. The buffer is stable with this load.
LAYOUT: keep the divider node short, away from switching nodes. Leave 0.6 mm clearance around VS_IN.'''
INFO['AFE_VSENSE'] = ('DC voltage input 0-60 V to 0-2.4 V: divider, RC filter, clamp and zero-drift buffer', 'voltage sense divider buffer adc front end', ZD1)

def _diff(a, name, n, lib, d, rin, rf, cf, shunt):
    s = Sch(name, a); y = 23; yn = 30
    if shunt:
        s.V('R', SHUNT, 12, 25); s.W((12, 25), (12, 23), (18, 23)); s.W((12, 28), (12, 30), (18, 30)); s.L(n + 'LOAD', 12, 23, 180); s.L(n + 'RTN', 12, 30, 180)
    else: s.inp(n + 'IN_P', 15, y, 18); s.inp(n + 'IN_N', 15, yn, 18)
    s.H('R', rin, 18, y); s.H('R', rin, 18, yn); s.W((21, y), (33, y)); s.W((21, yn), (30, yn), (30, 25), (33, 25))
    s.V('R', rf, 25, 16); s.V('C', c(cf), 31.5, 16); s.W((31.5, 16), (25, 16), (25, 15)); s.L(n + 'VREF', 25, 15); s.W((31.5, 19), (25, 19), (25, y))
    s.amp1(lib, d, 36, 24); s.fb(30, yn, 42, 24, 34, [('R', rf), ('C', c(cf))]); s.W((39, 24), (42, 24)); s.outrc(42, 24, 100, '10N', n + 'OUT'); s.dec(60, 14, ['100N', '1U']); return s
def diff(a): return _diff(a, 'AFE_DIFF', 'DA_', SY['ZD1'], ZD1, r01(10e3), r01(100e3), '100P', False)
def isns_lo(a): return _diff(a, 'AFE_ISENSE_LO', 'ISL_', SY['ZD1'], ZD1, r01(1e3), r01(49900), '220P', True)
NOTES['AFE_DIFF'] = '''AFE_DIFF - difference amplifier, gain 10, for signals that do not share the ADC ground.
OUTPUT: Vout = 10 x (IN_P - IN_N) + VREF. Gain = R3 / R1. Keep R1 = R2 and R3 = R4.
VREF: drive it from a low-impedance source, for example AFE_VMID or a reference. Tie it to GND for one-way signals.
INPUT RANGE: the op amp inputs must stay between GND and VDDA. With VDDA = 5 V and VREF = 2.5 V the common mode may be -0.25 to +5.25 V.
COMMON MODE: 0.1 % resistors give at least 69 dB at gain 10. Source resistance adds to R1 and R2: keep it below 5 ohm or buffer it.
BANDWIDTH: 11 kHz (simulated).
LAYOUT: route IN_P and IN_N as a pair. Keep both summing nodes short and alike.'''
NOTES['AFE_ISENSE_LO'] = '''AFE_ISENSE_LO - low-side current sense, 10 mOhm shunt, gain 49.9: 0.499 V per amp, 5 A gives 2.50 V.
OUTPUT: Vout = 49.9 x I x 10 mOhm + VREF. Tie VREF to GND for one-way current, or drive it with half the supply for both directions.
CONNECT: LOAD is the load return, RTN is the power ground. Join RTN and GND at one point only. RTN must stay within 0.1 V of GND.
HEAT: 0.25 W at 5 A. The 1206 shunt is rated for that; use a 2512 part above 5 A.
OFFSET: 10 uV maximum gives an error of 1 mA. The shunt tolerance (1 %) sets the gain error.
BANDWIDTH: 4.7 kHz (simulated). For fast control loops use a 10 MHz op amp in the same package.
LAYOUT: the two sense tracks leave from the inner edges of the shunt pads and run as a pair.'''
INFO['AFE_DIFF'] = ('Difference amplifier, gain 10, 0.1 % resistors, reference input', 'difference amplifier differential common mode', ZD1)
INFO['AFE_ISENSE_LO'] = ('Low-side current sense, 10 mOhm shunt and gain 49.9, 0.5 V per amp, one-way or two-way', 'current sense shunt low side', ZD1)

def isns_hi(a):
    s = Sch('AFE_ISENSE_HI', a, vdd='VDDA'); n = 'ISH_'
    s.L(n + 'IN', 14, 16, 180); s.W((14, 16), (22, 16)); s.H('R', SHUNT, 22, 16); s.W((25, 16), (33, 16)); s.L(n + 'OUTP', 33, 16)
    s.W((18, 16), (18, 18)); s.V('R', r01(100), 18, 18); s.W((18, 21), (18, 31), (22, 31)); s.L(n + 'S', 18, 27); s.H('R', r(1e3), 22, 31); s.W((25, 31), (32, 31), (32, 29), (35, 29))
    s.W((28, 16), (28, 18)); s.V('R', r(1e3), 28, 18); s.W((28, 21), (28, 27), (35, 27))
    s.amp1(SY['HV1'], HV1, 38, 28, vp=n + 'VOP'); s.fb(32, 31, 42, 28, 36, [('C', c('100P'))])
    s.W((41, 28), (43, 28)); s.H('R', r(1e3), 43, 28); s.W((46, 28), (55, 28)); s.V('C', c('100P'), 48, 23); s.W((48, 26), (48, 28)); s.V('Z', Z12, 52, 23); s.W((52, 26), (52, 28))
    q = s.sym('Transistor_FET:BSS84', 'Q', 57, 28, PF, m='x', ra=(59, 27.5), va=(59, 28.5)); assert q['1'] == (55, 28) and q['2'] == (58, 26), q
    s.W((48, 23), (48, 22), (58, 22), (58, 26)); s.W((52, 23), (52, 22)); s.L(n + 'S', 58, 22)
    s.W((58, 30), (58, 34)); s.rg(r01(4990), 58, 34); s.W((58, 34), (65, 34)); s.V('Z', Z5, 65, 34); s.G(65, 37); s.W((65, 34), (68, 34)); s.outrc(68, 34, 1e3, '10N', n + 'OUT')
    s.L(n + 'IN', 72, 16, 180); s.W((72, 16), (74, 16)); s.H('R', r(10), 74, 16); s.W((77, 16), (86, 16)); s.cg(c('100NH'), 80, 16); s.cg(c('1UH'), 86, 16); s.L(n + 'VOP', 86, 16); return s
NOTES['AFE_ISENSE_HI'] = '''AFE_ISENSE_HI - high-side current sense for 5 to 36 V buses, 10 mOhm shunt, 0.5 V per amp, 5 A gives 2.50 V. No single-source current-sense IC.
HOW IT WORKS: the op amp holds the drop across R2 equal to the shunt drop. That current flows through Q1 into R6. Vout = I x R1 x R6 / R2.
ONE WAY: it reads current from IN to OUTP only. Reverse current reads zero.
GATE RC: R5 1k and C2 100 pF, returned to the source. D1 keeps the gate within 12 V of the source.
OUTPUT CLAMP: D2 holds the output near 5.6 V in an overload. Use an ADC that accepts this, or fit a 3.0 V zener for 3.3 V parts and lower R6.
SUPPLY: the op amp runs from the bus itself, about 1 mA. Protect the bus against spikes above 36 V.
OFFSET: 0.1 mV gives an error of 10 mA. The reading is not reliable below about 50 mA.
HEAT: 0.25 W in the shunt at 5 A.
LAYOUT: sense tracks from the inner edges of the shunt pads, straight to R2 and R4, as a pair.'''
INFO['AFE_ISENSE_HI'] = ('High-side current sense for 5-36 V buses, 10 mOhm shunt, op amp and P-FET, 0.5 V per amp', 'current sense shunt high side discrete', HV1)

def ina3(a):
    s = Sch('AFE_INA3', a, paper='A3'); n = 'IA_'
    for lab, y in ((n + 'IN_P', 19), (n + 'IN_N', 39)): s.inp(lab, 14, y, 16); s.H('R', r(1e3), 16, y); s.W((19, y), (35, y)); s.cg(c('1N'), 22, y)
    s.W((28, 19), (28, 27)); s.V('C', c('10NC'), 28, 27, left=True); s.W((28, 30), (28, 39))
    s.W((35, 21), (33, 21), (33, 30)); s.V('R', r01(1e3), 33, 30); s.W((33, 33), (33, 41), (35, 41))
    s.fb(33, 21, 44, 20, 26, [('R', r01(24900))]); s.fb(33, 41, 44, 40, 46, [('R', r01(24900))]); s.W((41, 20), (47, 20)); s.W((41, 40), (47, 40))
    s.H('R', r01(10e3), 47, 20); s.H('R', r01(10e3), 47, 40); s.W((50, 20), (53, 20), (53, 29), (57, 29)); s.W((50, 40), (53, 40), (53, 31), (57, 31))
    s.V('R', r01(10e3), 53, 15); s.W((53, 18), (53, 20)); s.W((53, 15), (53, 14)); s.L(n + 'REFB', 53, 14); s.fb(53, 40, 66, 30, 45, [('R', r01(10e3))]); s.W((63, 30), (66, 30)); s.outrc(66, 30, 100, '10N', n + 'OUT')
    s.inp(n + 'VREF', 84, 24, 87); s.follow(90, 25); s.W((93, 25), (96, 25)); s.L(n + 'REFB', 96, 25)
    s.ampn(SY['ZD4'], ZD4, [(38, 20), (38, 40), (60, 30), (90, 25)], (88, 40)); return s
NOTES['AFE_INA3'] = '''AFE_INA3 - three-op-amp instrumentation amplifier, gain 50.8, high input impedance on both inputs.
OUTPUT: Vout = (IN_P - IN_N) x (1 + 2 x 24.9k / R3) + VREF. R3 = 1k gives 50.8, 5.49k gives 10.1, 499R gives 101. R3 is the only part to change.
INPUT RANGE: the first stage amplifies the difference and passes the common mode. Keep common mode +- 25.4 x difference between GND and VDDA.
BIAS PATH: both inputs need a DC path to ground. For a floating source add 1 MOhm from each input to VREF.
FILTER: 1k, 1 nF and 10 nF: 160 kHz for common mode. With the op amp the whole block passes 4.6 kHz (simulated).
VREF is buffered here, so a plain divider can drive it.
COMMON MODE: 0.1 % resistors in the last stage and the gain of 50.8 give at least 88 dB at DC.
SECOND SOURCE: any quad op amp in SOIC-14 has this pinout. The ADA4522-4 input stops 1.5 V below VDDA, so it needs VDDA = 5 V and a low common mode.
LAYOUT: mirror the two input halves. Keep R3 and its two nodes tiny.'''
INFO['AFE_INA3'] = ('Three-op-amp instrumentation amplifier, gain 50.8 set by one resistor, buffered reference, SOIC-14 quad op amp', 'instrumentation amplifier three op amp INA differential', ZD4)

def bridge(a):
    s = Sch('AFE_BRIDGE', a); n = 'BR_'
    for lab, y in ((n + 'IN_N', 24), (n + 'IN_P', 36)): s.inp(lab, 14, y, 16); s.H('R', r(1e3), 16, y); s.W((19, y), (40, y)); s.cg(c('1N'), 22, y)
    s.W((28, 24), (28, 28.5)); s.V('C', c('10NC'), 28, 28.5); s.W((28, 31.5), (28, 36)); x, y = 44, 30
    p = s.sym('Amplifier_Instrumentation:AD623ARZ', 'U', x, y, INA, ra=(x + 1, y - 3.6), va=(x + 1, y - 2.7)); assert p['2'] == (41, 28) and p['3'] == (41, 32) and p['6'] == (49, 30), p
    s.W((40, 24), (40, 28), (41, 28)); s.W((40, 36), (40, 32), (41, 32)); s.V('R', r01(1e3), 38, 28.5, left=True); s.W((41, 29), (39, 29), (39, 28.5), (38, 28.5)); s.W((41, 31), (39, 31), (39, 31.5), (38, 31.5))
    s.W(p['7'], (44, 25)); s.PW(44, 25); s.G(*p['4']); s.W(p['5'], (46, 36)); s.L(n + 'VREF', 46, 36, 270 if False else 0); s.outrc(49, 30, 100, '10N', n + 'OUT'); s.dec(66, 24, ['100N', '1U'])
    s.PW(68, 38); s.W((68, 38), (69, 38)); s.H('R', r(10), 69, 38); s.W((72, 38), (77, 38)); s.cg(c('1U'), 74, 38); s.L(n + 'EXC', 77, 38); return s
NOTES['AFE_BRIDGE'] = '''AFE_BRIDGE - bridge, strain gauge and load cell amplifier with a one-chip instrumentation amp in the common AD620 pinout.
GAIN: 101 with the AD623 (1 + 100k / R3). The INA126UA fits the same pads but its gain is 5 + 80k / R3, so 85 with 1k. The AD620 and INA128 fit too but need +-2.5 V or more.
OUTPUT: Vout = gain x (IN_P - IN_N) + VREF. VREF must be low impedance (AFE_VMID or a reference): any resistance there spoils the common-mode rejection.
EXCITATION: BR_EXC is VDDA through 10R and 1 uF. Use VDDA as the ADC reference as well, so that supply changes cancel. A 350 ohm bridge at 5 V takes 14 mA and loses 0.14 V in the 10R.
FILTER: 1k, 1 nF and 10 nF: 7.6 kHz for the signal, 160 kHz for common mode.
OFFSET: up to 0.2 mV at the input, 20 mV at the output. Zero it in software. Use AFE_INA3 if drift matters more than part count.
LAYOUT: mirror the two inputs. Keep R3 at the pins.'''
INFO['AFE_BRIDGE'] = ('Bridge and strain gauge amplifier, gain 101, AD623 or INA126 in the standard AD620 pinout, filtered excitation', 'bridge strain gauge load cell instrumentation amplifier', INA)

def tia(a):
    s = Sch('AFE_TIA', a); n = 'TIA_'
    s.PW(18, 14); s.W((18, 14), (18, 15)); s.V('R', r(100e3), 18, 15); s.W((18, 18), (18, 23), (33, 23)); s.rg(r(2e3), 18, 23); s.cg(c('1U'), 23, 23); s.L(n + 'VB', 25, 23)
    s.amp1(SY['GP1'], GP1, 36, 24); s.W((33, 25), (30, 25), (30, 33)); s.inp(n + 'PD_K', 15, 33, 30); s.fb(30, 25, 42, 24, 33, [('R', r(1e6)), ('C', c('4P7'))]); s.W((39, 24), (42, 24)); s.outrc(42, 24, 100, '1N', n + 'OUT'); s.dec(60, 14, ['100N', '1U']); return s
NOTES['AFE_TIA'] = '''AFE_TIA - photodiode transimpedance amplifier, 1 V per uA, 34 kHz.
CONNECT: photodiode cathode to TIA_PD_K, anode to GND. The diode sees 0.1 V reverse bias.
OUTPUT: Vout = 0.1 V + I x R3. The 0.1 V offset keeps the output off the ground rail in the dark. Full scale is 4.8 uA with VDDA = 5 V.
CHANGING THE GAIN: bandwidth = 1 / (2 pi x R3 x C2). C2 must be at least sqrt(Cin / (2 pi x R3 x 10 MHz)), 1.2 pF for a 75 pF diode at 1 MOhm. The fitted 4.7 pF leaves margin up to about 1 nF of diode and cable.
ERROR: the op amp takes picoamps, so board leakage dominates. Clean the board well.
LAYOUT: PD_K, R3, C2 and pin 4 form one tiny node. No plane noise, no digital tracks near it. Surround PD_K with a guard track on TIA_VB for currents below 1 nA. Keep the photodiode within 20 mm or use coax.'''
INFO['AFE_TIA'] = ('Photodiode transimpedance amplifier, 1 V per uA, 34 kHz, single supply with 0.1 V pedestal', 'transimpedance photodiode TIA light sensor', GP1)

def lpf4(a):
    s = Sch('AFE_LPF4', a); n = 'LP_'
    def stage(x, y, r1, r2, c1, c2):                     # x = input wire start, y = signal row, amp output one row lower
        s.W((x, y), (x + 2, y)); s.H('R', r(r1), x + 2, y); s.W((x + 5, y), (x + 10, y)); s.H('R', r(r2), x + 10, y); s.W((x + 13, y), (x + 20, y)); s.cg(c(c2), x + 16, y)
        s.follow(x + 23, y + 1, 5); s.W((x + 7, y), (x + 7, y - 6), (x + 14, y - 6)); s.H('C', c(c1), x + 14, y - 6); s.W((x + 17, y - 6), (x + 28, y - 6), (x + 28, y + 1)); s.W((x + 26, y + 1), (x + 28, y + 1))
    s.L(n + 'IN', 12, 22, 180); stage(12, 22, 52300, 10200, '10NC', '4N7'); s.W((40, 23), (42, 23)); stage(42, 23, 95300, 26700, '10NC', '1N')
    s.outrc(70, 24, 100, '10N', n + 'OUT'); s.ampn(SY['GP2'], GP2, [(35, 23), (65, 24)], (30, 38)); return s
NOTES['AFE_LPF4'] = '''AFE_LPF4 - 4th-order Butterworth low-pass filter, 1 kHz, gain 1 (two Sallen-Key stages). Use it as the anti-alias filter ahead of an ADC.
RESPONSE: -3 dB at 1 kHz, about -80 dB at 10 kHz.
OTHER CORNERS: scale all four resistors by 1 kHz / f. Keep them between 1k and 1M, or scale the capacitors as well. Use C0G capacitors only.
INPUT: DC coupled. The signal must stay inside the supply, so bias AC signals at half supply first (AFE_VMID).
ORDER: the low-Q stage comes first, so a large signal does not clip inside the filter.
TOLERANCE: 5 % capacitors move the corner by up to about 5 %.
LAYOUT: keep the op amp + input nodes short.'''
INFO['AFE_LPF4'] = ('4th-order Butterworth low-pass 1 kHz, unity gain Sallen-Key, dual op amp, anti-alias filter', 'low pass filter Sallen-Key Butterworth anti-alias', GP2)

def notch(a):
    s = Sch('AFE_NOTCH', a); n = 'NF_'; R0, C0 = r(316e3), c('10NC')
    s.L(n + 'IN', 12, 20, 180); s.W((12, 20), (16, 20)); s.W((14, 20), (14, 32), (16, 32))
    s.H('R', R0, 16, 20); s.W((19, 20), (30, 20)); s.H('R', R0, 30, 20); s.W((33, 20), (40, 20)); s.H('C', C0, 16, 32); s.W((19, 32), (30, 32)); s.H('C', C0, 30, 32); s.W((33, 32), (36, 32), (36, 20))
    for x in (21, 26): s.V('C', C0, x, 20); s.V('R', R0, x, 32)
    s.W((21, 23), (21, 24), (28, 24)); s.W((26, 23), (26, 24)); s.L(n + 'BOOT', 28, 24); s.W((21, 35), (21, 36), (28, 36)); s.W((26, 35), (26, 36)); s.L(n + 'BOOT', 28, 36)
    s.follow(43, 21); s.W((46, 21), (50, 21)); s.V('R', r(1e3), 50, 21); s.W((50, 24), (50, 27), (56, 27)); s.V('R', r(9090), 50, 27); s.W((50, 30), (50, 32)); s.L(n + 'VREF', 50, 32); s.follow(59, 28); s.W((62, 28), (65, 28)); s.L(n + 'BOOT', 65, 28)
    s.W((50, 21), (60, 21)); s.outrc(60, 21, 100, '10N', n + 'OUT'); s.ampn(SY['GP2'], GP2, [(43, 21), (59, 28)], (80, 24)); return s
NOTES['AFE_NOTCH'] = '''AFE_NOTCH - mains hum filter, 50 Hz, Q about 2.5, gain 1 elsewhere (bootstrapped twin-T).
60 HZ: change the four 316k resistors to 267k.
DEPTH: set by how well the parts match. Expect 25 to 35 dB with 1 % resistors and 5 % capacitors. For more, use 0.1 % resistors and capacitors from one reel, or filter digitally.
WIDTH: Q = 1 / (4 x (1 - k)), k = R6 / (R5 + R6) = 0.90. A larger R5 makes the notch wider and less sensitive.
VREF: half supply, low impedance. The input must be centred on it.
WHY FOUR EQUAL PARTS: the twin-T needs R/2 and 2C. Two equal parts in parallel give both exactly.
LAYOUT: the 316k nodes pick up hum themselves. Keep them short and over the ground plane.'''
INFO['AFE_NOTCH'] = ('50 or 60 Hz notch filter, bootstrapped twin-T, Q 2.5, dual op amp', 'notch filter 50 Hz 60 Hz mains hum twin-T', GP2)

def rect(a):
    s = Sch('AFE_RECT', a, paper='A3'); n = 'RC_'
    s.L(n + 'IN', 14, 25, 180); s.W((14, 25), (20, 25)); s.H('R', r01(10e3), 20, 25); s.W((23, 25), (37, 25)); s.L(n + 'VREF', 33, 23, 180); s.W((33, 23), (37, 23))
    s.W((43, 24), (46, 24), (46, 28)); d = s.sym('Device:D_Dual_Series_AKC', 'D', 46, 30, BAV99, a=180, ra=(47.3, 27, 0, 'right'), va=(47.3, 28, 0, 'right')); assert d['2'] == (43, 30) and d['1'] == (49, 30) and d['3'] == (46, 28), d
    s.W((43, 30), (35, 30)); s.W((35, 25), (35, 35), (41, 35)); s.H('R', r01(10e3), 41, 35); s.W((44, 35), (51, 35), (51, 30)); s.W((49, 30), (55, 30)); s.L(n + 'HALF', 51, 30)
    s.H('R', r01(10e3), 55, 30); s.W((58, 30), (68, 30)); s.W((17, 25), (17, 42), (55, 42)); s.H('R', r01(20e3), 55, 42); s.W((58, 42), (61, 42), (61, 30)); s.L(n + 'VREF', 64, 28, 180); s.W((64, 28), (68, 28))
    s.fb(65, 30, 77, 29, 36, [('R', r01(22100)), ('C', c('1U'))]); s.W((74, 29), (77, 29)); s.outrc(77, 29, 100, '10N', n + 'OUT'); s.ampn(SY['GP2'], GP2, [(40, 24), (71, 29)], (96, 26)); return s
NOTES['AFE_RECT'] = '''AFE_RECT - AC to DC converter: precision full-wave rectifier with averaging. For AC current transformers, line voltage and vibration level.
OUTPUT: Vout = VREF + 1.105 x average of |IN - VREF|, which is 0.995 x the RMS value of a sine wave. For other wave shapes the reading is wrong: use a true-RMS method there.
SMOOTHING: 22.1k and 1 uF, 7 Hz. Ripple at 50 Hz input is about 5 % of the reading, settling takes 0.1 s. A larger C1 means less ripple and slower settling.
FAST USE: leave C1 out and the output is the rectified wave itself.
RANGE: IN may swing 1.5 V around VREF with VDDA = 5 V and VREF = 2.5 V. Accurate up to about 10 kHz.
VREF: half supply, low impedance.
LAYOUT: keep D1 next to pins 1 and 2 of U1: the diode node moves fast at each zero crossing.'''
INFO['AFE_RECT'] = ('Precision full-wave rectifier with averaging, calibrated for sine RMS, dual op amp', 'precision rectifier absolute value AC RMS average', GP2)

def charge(a):
    s = Sch('AFE_CHARGE', a, paper='A3'); n = 'QA_'
    s.inp(n + 'IN', 14, 25, 21); s.clamp(BAV199, 16, 25); s.W((21, 25), (23, 25)); s.H('R', r(100), 23, 25); s.W((26, 25), (35, 25)); s.L(n + 'VREF', 32, 23, 180); s.W((32, 23), (35, 23))
    s.fb(30, 25, 44, 24, 31, [('R', r(10e6)), ('C', c('1N'))]); s.W((41, 24), (47, 24)); s.H('C', c('1U'), 47, 24); s.W((50, 24), (60, 24)); s.V('R', r(100e3), 54, 24); s.W((54, 27), (54, 29)); s.L(n + 'VREF', 54, 29)
    s.fb(58, 26, 70, 25, 33, [('R', r(90900)), ('C', c('100P'))]); s.W((58, 26), (60, 26)); s.W((58, 37), (58, 39)); s.V('R', r(10e3), 58, 39); s.W((58, 42), (58, 44)); s.L(n + 'VREF', 58, 44); s.W((66, 25), (70, 25)); s.outrc(70, 25, 100, '10N', n + 'OUT')
    s.ampn(SY['GP2'], GP2, [(38, 24), (63, 25)], (92, 24)); return s
NOTES['AFE_CHARGE'] = '''AFE_CHARGE - charge amplifier for piezo sensors: vibration, acoustic emission, dynamic force.
GAIN: 1 mV per pC in the first stage (1 / C1), 10.1 in the second, so 10.1 mV per pC in all. Cable length does not change it. The output is inverted.
BAND: 16 Hz to 17 kHz (simulated). The low end is 1 / (2 pi x R2 x C1). For lower frequencies raise C1 and lower the gain, for example 10 nF gives 1.6 Hz.
RANGE: 230 pC peak with VDDA = 5 V and VREF = 2.5 V.
VREF: half supply, low impedance.
PROTECTION: D1 and R1 take the voltage a struck or heated piezo can make. For large sensors add a resistor in series with IN.
LAYOUT: IN is a high-impedance node. Use low-noise coax to the sensor and keep the summing node tiny.'''
INFO['AFE_CHARGE'] = ('Charge amplifier for piezo sensors, 10 mV per pC, 16 Hz to 17 kHz, dual op amp', 'charge amplifier piezo accelerometer vibration', GP2)

def isrc(a):
    s = Sch('AFE_ISRC', a); n = 'CS_'
    s.inp(n + 'VREF', 13, 23, 16); s.H('R', r01(100e3), 16, 23); s.W((19, 23), (35, 23)); s.V('R', r01(10e3), 25, 16); s.W((25, 19), (25, 23)); s.W((25, 16), (25, 15)); s.L(n + 'SENSE', 25, 15)
    s.fb(31, 25, 44, 24, 33, [('R', r01(10e3)), ('C', c('100P'))]); s.W((31, 25), (35, 25)); s.W((31, 33), (24, 33)); s.rg(r01(100e3), 24, 33); s.W((41, 24), (47, 24)); s.H('R', r01(249), 47, 24); s.W((50, 24), (60, 24)); s.L(n + 'OUT', 60, 24)
    s.cg(c('1N'), 53, 24); s.W((57, 24), (57, 32), (62, 32)); s.follow(65, 33); s.W((68, 33), (71, 33)); s.L(n + 'SENSE', 71, 33); s.ampn(SY['ZD2'], ZD2, [(38, 24), (65, 33)], (76, 18)); return s
NOTES['AFE_ISRC'] = '''AFE_ISRC - precision current source to ground, 1.004 mA from a 2.5 V reference (buffered Howland). For PT100, PT1000 and other resistive sensors.
CURRENT: I = VREF / 10 / R5. 249R gives 1.004 mA for a PT100. Use 2.49k for a PT1000 (0.1 mA).
CONNECT: sensor from CS_OUT to GND. SENSE is a buffered copy of the sensor voltage for the ADC: 100 mV at 0 degC, 139 mV at 100 degC with a PT100.
RATIO: use the same reference for the ADC and its drift cancels.
RANGE: the output reaches about 0.4 V below VDDA.
LEAD RESISTANCE: SENSE includes it. For long leads use four wires and measure at the sensor with AFE_INA3 or ADC_DS24_ADS1220.
ACCURACY: the four 0.1 % resistors set the output impedance, at least 600 kohm in the worst case. Offset 10 uV on 250 mV is negligible.
LAYOUT: keep both op amp input nodes short. C2 sits at the output terminal.'''
INFO['AFE_ISRC'] = ('Precision 1 mA current source for RTDs, buffered Howland, zero-drift dual op amp, buffered sense output', 'current source Howland RTD PT100 PT1000 excitation', ZD2)

def tc(a):
    s = Sch('AFE_THERMOCOUPLE', a, paper='A3'); n = 'TC_'
    s.inp(n + 'P', 13, 23, 20); s.V('R', r(10e6), 16, 16); s.PW(16, 15); s.W((16, 15), (16, 16)); s.W((16, 19), (16, 23)); s.H('R', r(1e3), 20, 23); s.W((23, 23), (35, 23)); s.cg(c('100N'), 26, 23)
    s.W((35, 25), (31, 25)); s.fb(31, 25, 44, 24, 31, [('R', r01(121e3)), ('C', c('1N'))]); s.W((31, 35), (31, 37)); s.V('R', r01(1e3), 31, 37); s.W((31, 40), (31, 42)); s.L(n + 'N', 31, 42); s.W((41, 24), (44, 24)); s.outrc(44, 24, 100, '100N', n + 'OUT')
    s.inp(n + 'VREF', 60, 24, 62); s.H('R', r01(40200), 62, 24); s.W((65, 24), (76, 24)); s.rg(r01(10e3), 66, 24); s.cg(c('100N'), 72.5, 24); s.follow(79, 25); s.W((82, 25), (85, 25)); s.L(n + 'N', 85, 25)
    s.L(n + 'VREF', 62, 36, 180); s.W((62, 36), (63, 36)); s.H('R', r01(10e3), 63, 36); s.W((66, 36), (77, 36)); s.V('TH', NTC, 68, 36); s.G(68, 39); s.cg(c('100N'), 74.5, 36); s.L(n + 'CJ', 77, 36)
    s.ampn(SY['ZD2'], ZD2, [(38, 24), (79, 25)], (96, 24)); return s
NOTES['AFE_THERMOCOUPLE'] = '''AFE_THERMOCOUPLE - thermocouple amplifier, gain 122, with cold-junction sensor and open-wire detection.
OUTPUT: Vout = 122 x Vtc + 0.498 V (from VREF = 2.5 V). Type K: 41 uV per degC gives 5.0 mV per degC, so about -100 to +400 degC in a 0 to 2.5 V ADC range.
COLD JUNCTION: read TC_CJ (10k NTC against 10k), convert it to a temperature, and add the matching thermocouple voltage in software. Put TH1 beside the thermocouple connector.
OPEN WIRE: R1 pulls the input up, so a broken sensor reads full scale. It adds 0.45 uA, 4.5 uV across a 10 ohm sensor (0.1 degC).
CONNECT: TC_N is a driven 0.5 V node. Do not ground the thermocouple tip: use an insulated probe, or add isolation.
FILTER: 1.6 kHz at the input, 1.3 kHz in the amplifier, 16 kHz at the output. Average the readings to remove mains hum.
OFFSET: 10 uV maximum is 0.25 degC.
LAYOUT: the two input tracks run as a pair, with equal parts and copper so both sides stay at one temperature.'''
INFO['AFE_THERMOCOUPLE'] = ('Thermocouple amplifier, gain 122, 0.5 V bias, open-wire detection, NTC cold junction, zero-drift dual op amp', 'thermocouple type K temperature cold junction', ZD2)

def rx420(a):
    s = Sch('AFE_RX_4_20MA', a); n = 'LR_'; y = 22
    s.inp(n + 'IN', 12, y, 14); s.H('F', PTC, 14, y); s.W((17, y), (27, y)); s.V('Z', TV12, 20, y); s.G(20, y + 3); s.rg(R100P, 25, y); s.H('R', r(10e3), 27, y); s.W((30, y), (43, y)); s.cg(c('100N'), 33, y); s.clamp(BAV199, 37, y)
    s.amp1(SY['ZD1'], ZD1, 46, y + 1); s.follow(46, y + 1, 7); s.outrc(49, y + 1, 100, '10N', n + 'OUT'); s.dec(66, y - 5, ['100N', '1U']); return s
NOTES['AFE_RX_4_20MA'] = '''AFE_RX_4_20MA - current loop receiver, 100 ohm burden: 4 mA gives 0.400 V, 20 mA gives 2.000 V.
CONNECT: loop current enters at LR_IN and leaves through GND.
WIRING FAULTS: if 24 V is wired straight to the input, D1 clamps at 14 to 18 V and F1 trips. R1 carries 2 to 3 W until then, so do not leave the fault on for minutes with a weak supply that cannot trip F1 (below 300 mA).
DIAGNOSIS: below 0.36 V the wire is broken (3.6 mA), above 2.1 V the sensor reports a fault (21 mA).
LOOP DROP: about 2.3 V at 20 mA, including F1.
FILTER: 10k and 100 nF, 160 Hz.
ACCURACY: 0.1 % from R1. Leakage of D1 (under 5 uA at 12 V, far less at 2 V) adds under 0.03 %.
LAYOUT: F1 and D1 at the connector.'''
INFO['AFE_RX_4_20MA'] = ('4-20 mA loop receiver, 100 ohm 0.1 % burden, resettable fuse, TVS, filter and zero-drift buffer', '4-20mA current loop receiver industrial sensor', ZD1)

def vmid(a):
    s = Sch('AFE_VMID', a); n = 'VM_'
    s.PW(16, 14); s.W((16, 14), (16, 15)); s.V('R', r01(100e3), 16, 15); s.W((16, 18), (16, 21), (33, 21)); s.rg(r01(100e3), 16, 22); s.W((16, 21), (16, 22)); s.cg(c('1U'), 22, 21)
    s.amp1(SY['GP1'], GP1, 36, 22); s.W((33, 23), (30, 23)); s.fb(30, 23, 42, 22, 30, [('C', c('1N'))]); s.W((39, 22), (44, 22)); s.H('R', r(10), 44, 22); s.W((47, 22), (58, 22)); s.cg(c('1U'), 50, 22); s.cg(c('100N'), 55, 22); s.L(n + 'OUT', 58, 22)
    s.W((30, 30), (30, 35), (34.5, 35)); s.H('R', r(10e3), 34.5, 35); s.W((37.5, 35), (48, 35), (48, 22)); s.dec(66, 18, ['100N', '1U']); return s
NOTES['AFE_VMID'] = '''AFE_VMID - buffered half-supply reference for the VREF inputs of the other AFE blocks.
OUTPUT: VDDA / 2, up to 10 mA either way. For another voltage change R1 and R2: V = VDDA x R2 / (R1 + R2).
STABLE WITH CAPACITORS: R3 separates the op amp from the 1.1 uF at the output, C2 and R4 close the loop on both sides of it. Up to 10 uF more may be added.
ACCURACY: it follows VDDA. For a fixed voltage feed the divider from a reference (for example the 2.5 V in ADC_SAR16_ADS8860).
START: settles in about 0.4 s because of R1, R2 and C1, which also filter supply noise below 3 Hz.
LAYOUT: one VMID block can feed several AFE blocks. Run its output as a wide track or a small pour.'''
INFO['AFE_VMID'] = ('Buffered half-supply reference, 10 mA, stable with capacitive load', 'virtual ground mid supply reference buffer', GP1)

def se2diff(a):
    s = Sch('AFE_SE2DIFF', a); n = 'SD_'
    s.inp(n + 'IN', 14, 20, 17); s.H('R', r(100), 17, 20); s.W((20, 20), (31, 20)); s.cg(c('100P'), 24, 20); s.follow(34, 21); s.W((37, 21), (54, 21))
    s.W((40, 21), (40, 33), (42, 33)); s.H('R', r01(1e3), 42, 33); s.W((45, 33), (55, 33)); s.L(n + 'VCM', 52, 31, 180); s.W((52, 31), (55, 31)); s.fb(50, 33, 64, 32, 39, [('R', r01(1e3)), ('C', c('100P'))]); s.W((61, 32), (66, 32))
    s.H('R', r(22), 54, 21); s.H('R', r(22), 66, 32); s.W((57, 21), (77, 21)); s.W((69, 32), (77, 32)); s.L(n + 'OUT_P', 77, 21); s.L(n + 'OUT_N', 77, 32); s.W((73, 21), (73, 25)); s.V('C', c('2N2'), 73, 25); s.W((73, 28), (73, 32))
    s.ampn(SY['GP2'], GP2, [(34, 21), (58, 32)], (90, 24)); return s
NOTES['AFE_SE2DIFF'] = '''AFE_SE2DIFF - single-ended to differential ADC driver from one dual op amp.
OUTPUT: OUT_P = IN, OUT_N = 2 x VCM - IN. The difference is 2 x (IN - VCM), so a 0 to 2.5 V input with VCM = 1.25 V gives +-2.5 V.
VCM: the ADC common-mode voltage, usually half its reference. Low current, but keep it clean.
FILTER: 22R, 22R and 2.2 nF, 1.6 MHz. This supplies the charge an ADC takes when it samples.
SPEED: good up to about 100 kHz. The inverting half is slower than the other one, so distortion rises above that. Use a fully differential amplifier for faster signals.
RANGE: both outputs must stay 50 mV inside the supply.
LAYOUT: put the 2.2 nF and both 22R resistors at the ADC pins. Route the outputs as a pair of equal length.'''
INFO['AFE_SE2DIFF'] = ('Single-ended to differential ADC driver, dual op amp, common-mode input, output filter', 'single ended to differential ADC driver', GP2)
BLOCKS = {'AFE_VSENSE': vsense, 'AFE_DIFF': diff, 'AFE_ISENSE_LO': isns_lo, 'AFE_ISENSE_HI': isns_hi, 'AFE_INA3': ina3, 'AFE_BRIDGE': bridge, 'AFE_TIA': tia, 'AFE_LPF4': lpf4, 'AFE_NOTCH': notch, 'AFE_RECT': rect,
          'AFE_CHARGE': charge, 'AFE_ISRC': isrc, 'AFE_THERMOCOUPLE': tc, 'AFE_RX_4_20MA': rx420, 'AFE_VMID': vmid, 'AFE_SE2DIFF': se2diff}
NOTE_AT = {}
REUSE = {}   # block -> existing blocks whose circuit it contains
def ports(f):
    """names the power nets that the schematic really uses"""
    v = sorted({re.search(r'"Value" "([^"]*)"', b)[1] for b in re.findall(r'\(lib_id "power:.*?"Footprint"', open(f, encoding='utf-8').read(), re.S)}, key=lambda k: (k.startswith('GND'), k))
    return f'Power port {v[0]} is global: rename it per instance.' if len(v) == 1 else f"Power ports {', '.join(v[:-1])} and {v[-1]} are global: rename them per instance."
def emit(fam, blocks, notes, info, root, twin=None):
    for n, f in blocks.items():
        for ann, d in ((False, f'{root}/Chinmay_{fam}/Chinmay_{fam}.kicad_blocks/{n}.kicad_block'), (True, twin)):
            if not d: continue
            os.makedirs(d, exist_ok=True); s = f(ann); yb = max(p[1] for p in s.netpins) / U + 5
            s.head(n, 12, 7); s.note(notes[n] + ('' if 'POWER NETS:' in notes[n] else '\n' + SUP), 12, yb, 130 if s.paper == 'A4' else 170); s.write(f'{d}/{n}.kicad_sch')
        t, k, p = info[n]; d = f'{root}/Chinmay_{fam}/Chinmay_{fam}.kicad_blocks/{n}.kicad_block'
        open(f'{d}/{n}.json', 'w').write(json.dumps({'description': t + '. ' + ports(f'{d}/{n}.kicad_sch'), 'keywords': k + ' analog instrumentation', 'fields': {'MPN1': p['mpn'], 'Manufacturer': p['mfr'], 'MPN2': p['mpn2'], 'Package': p['fp'].split(':')[1].split('_')[0], **({'Reuses': REUSE[n]} if n in REUSE else {})}}, indent=2) + '\n')
    print(fam, len(blocks), 'blocks')
if __name__ == '__main__': emit('OPAMP', BLOCKS, NOTES, INFO, *sys.argv[1:])
