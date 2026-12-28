"""Chinmay_ADC design blocks: ADC front ends for measurement.
Run: KISYM=<symbols dir> python3 adc_blocks.py <repo root> [annotated twin dir]"""
import sys, os
from anasch import *
import anasch, opamp_blocks as O
_c = anasch._c
_c('CAP-0603-220N-50V-X7R', '220nF', 'Murata', 'GRM188R71H224KAC4D', 'CL10B224KB8NNNC', '220nF 50V X7R 0603'); CAP['220N'] = 'CAP-0603-220N-50V-X7R'
SO16, MS10 = 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'Package_SO:MSOP-10_3x3mm_P0.5mm'
MCP = P('MCP3208', SO16, 'Microchip', 'MCP3208-CI/SL', 'Microchip', 'MCP3208-BI/SL', '12-bit 8-channel SAR ADC, SPI, 2.7-5.5 V, SOIC-16. Single source', 'http://ww1.microchip.com/downloads/en/DeviceDoc/21298c.pdf')
SAR = P('ADS8860', MS10, 'Texas Instruments', 'ADS8860IDGSR', 'Analog Devices', 'AD7685BRMZ', '16-bit SAR ADC, SPI, single-ended, MSOP-10. AD7685 has the same pinout', 'https://www.ti.com/lit/ds/symlink/ads8860.pdf')
REF = P('2.5V ref', O.SO8, 'Texas Instruments', 'REF5025AIDR', 'Analog Devices', 'ADR4525ARZ', '2.5 V precision reference, SOIC-8. Same VIN, GND and VOUT pins from both makers', 'https://www.ti.com/lit/ds/symlink/ref5025.pdf')
A1115 = P('ADS1115', 'Package_SO:TSSOP-10_3x3mm_P0.5mm', 'Texas Instruments', 'ADS1115IDGSR', 'Texas Instruments', 'ADS1015IDGSR', '16-bit 4-channel delta-sigma ADC, I2C, VSSOP-10. ADS1015 is the 12-bit version. Single source', 'http://www.ti.com/lit/ds/symlink/ads1115.pdf')
A1220 = P('ADS1220', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm', 'Texas Instruments', 'ADS1220IPWR', 'Texas Instruments', 'ADS1120IPWR', '24-bit delta-sigma ADC with PGA and current sources, SPI, TSSOP-16. ADS1120 is the 16-bit version. Single source', 'https://www.ti.com/lit/ds/symlink/ads1220.pdf')
M04 = P('ADS131M04', 'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm', 'Texas Instruments', 'ADS131M04IPWR', 'Texas Instruments', 'ADS131M04IPWT', '24-bit 4-channel simultaneous delta-sigma ADC, SPI, TSSOP-20. Single source', 'https://www.ti.com/lit/ds/symlink/ads131m04.pdf')
AMC = P('AMC1306M25', 'Package_SO:SOIC-8_7.5x5.85mm_P1.27mm', 'Texas Instruments', 'AMC1306M25DWVR', 'Analog Devices', 'ADUM7701-8BRIZ', 'Isolated delta-sigma modulator, +-250 mV, wide SOIC-8. ADuM7701-8 has the same pinout and needs 5 V on the isolated side', 'https://www.ti.com/lit/ds/symlink/amc1306m25.pdf')
ISO = sx.SymDef('Isolated_Modulator_AMC1306', 'U', 'Isolated_Modulator_AMC1306', AMC['fp'], AMC['ds'], AMC['desc'],
                [('', [('1', 'AVDD', 'pwr'), None, ('2', 'AINP', 'in'), ('3', 'AINN', 'in'), None, ('4', 'AGND', 'pwr')], [('8', 'DVDD', 'pwr'), None, ('7', 'CLKIN', 'in'), ('6', 'DOUT', 'out'), None, ('5', 'DGND', 'pwr')])], keywords='isolated delta-sigma modulator AMC1306 ADuM7701')
EXTRA['Chinmay_ADC:Isolated_Modulator_AMC1306'] = ISO.body('Chinmay_ADC')
O.SUP = 'POWER NETS: VDDA, VDDD and GND are global. Rename them per instance if you use separate supplies.'
def cell(s, x, y, lab, net, ro, co, dy=0):
    s.inp(lab, x, y, x + 1); s.H('R', r(ro), x + 1, y); s.W((x + 4, y), (x + 8, y)); s.cg(c(co), x + 6, y); s.L(net, x + 8, y)
def tag(s, p, n, d):
    s.W(p, (p[0] + 2 * d, p[1])); s.L(n, p[0] + 2 * d, p[1], 0 if d > 0 else 180)
def series(s, p, lab, x):
    s.W(p, (x, p[1])); s.H('R', r(27), x, p[1]); s.W((x + 3, p[1]), (x + 5, p[1])); s.L(lab, x + 5, p[1])

def mcp3208(a):
    s = Sch('ADC_SAR12_MCP3208', a, paper='A3'); n = 'M8_'; x, y = 40, 24
    p = s.sym('Analog_ADC:MCP3208', 'U', x, y, MCP, ra=(x + 3.4, y - 5.6), va=(x + 3.4, y - 4.7))
    for i in range(8): tag(s, p[str(i + 1)], f'{n}A{i}', -1)
    s.G(*p['9']); s.G(*p['14']); s.W(p['16'], (42, 17)); s.PW(42, 17); s.W(p['15'], (39, 16), (36, 16)); s.L(n + 'VREF', 36, 16, 180)
    for k, l in (('13', 'SCLK'), ('11', 'MOSI'), ('10', 'CS_N')): tag(s, p[k], n + l, 1)
    series(s, p['12'], n + 'MISO', 58); s.dec(72, 18, ['100N', '1U'])
    s.PW(86, 18); s.W((86, 18), (87, 18)); s.H('R', r(0), 87, 18); s.W((90, 18), (97, 18)); s.cg(c('10U'), 92, 18); s.cg(c('100N'), 97, 18); s.L(n + 'VREF', 97, 18)
    for i in range(8): cell(s, 14 + 26 * (i % 4), 40 + 8 * (i // 4), f'{n}IN{i}', f'{n}A{i}', 220, '100N')
    return s
def sar16(a):
    s = Sch('ADC_SAR16_ADS8860', a, paper='A3'); n = 'S16_'; x, y = 62, 28
    s.inp(n + 'IN', 14, 26, 32); s.amp1(O.SY['GP1'], O.GP1, 35, 27); s.follow(35, 27, 7); s.W((38, 27), (41, 27)); s.H('R', r(47), 41, 27); s.W((44, 27), (56, 27)); s.cg(c('2N2'), 48, 27)
    p = s.sym('Analog_ADC:AD40xxBRMZ', 'U', x, y, SAR, ra=(x + 2.6, y + 3.6), va=(x + 2.6, y + 4.5)); assert p['3'] == (56, 27), p
    s.W(p['4'], (55, 29), (55, 32)); s.G(55, 32); s.G(*p['5']); s.W(p['1'], (61, 20), (58, 20)); s.L(n + 'VREF', 58, 20, 180); s.W(p['2'], (62, 21)); s.L(n + 'AVDD', 62, 21, 90); s.W(p['10'], (63, 23), (67, 23)); s.PW(67, 23, 'VDDD')
    s.W(p['9'], (70, 26), (70, 25)); s.PW(70, 25, 'VDDD'); tag(s, p['8'], n + 'SCLK', 1); series(s, p['7'], n + 'MISO', 74); tag(s, p['6'], n + 'CONVST', 1)
    s.PW(88, 14, 'VDDD'); s.W((88, 14), (88, 15), (89, 15)); s.H('R', r(10), 89, 15); s.W((92, 15), (94, 15)); s.cg(c('1U'), 94, 15); s.L(n + 'AVDD', 94, 15); s.dec(102, 14, ['1U'], 'VDDD')
    q = s.sym('Reference_Voltage:ADR4525', 'U', 96, 32, REF, ra=(98, 28.6), va=(98, 29.5)); s.W(q['2'], (95, 28)); s.PW(95, 28); s.G(*q['4']); s.W(q['6'], (108, 32)); s.cg(c('10U'), 102, 32); s.cg(c('10U'), 107, 32); s.L(n + 'VREF', 108, 32); s.dec(80, 36, ['100N', '1U'], None); s.dec(94, 40, ['1U'], None); return s
def ads1115(a):
    s = Sch('ADC_DS16_ADS1115', a, paper='A3'); n = 'D16_'; x, y = 44, 24
    p = s.sym('Analog_ADC:ADS1115IDGS', 'U', x, y, A1115, ra=(x + 1.4, y - 5), va=(x + 1.4, y - 4.1)); s.G(*p['3']); s.W(p['8'], (44, 18)); s.PW(44, 18)
    for i in range(4): tag(s, p[str(4 + i)], f'{n}A{i}', -1)
    for k, l in (('10', 'SCL'), ('9', 'SDA'), ('2', 'ALERT')): tag(s, p[k], n + l, 1)
    s.W(p['1'], (50, 26), (50, 28)); s.rg(r(0), 50, 28)
    for i, (l, d) in enumerate((('ALERT', False), ('SCL', True), ('SDA', True))):
        xx = 62 + 7 * i; s.PW(xx, 17); s.W((xx, 17), (xx, 18)); s.V('R', r(10e3 if l == 'ALERT' else 4700), xx, 18, dnp=d); s.W((xx, 21), (xx, 23)); s.L(n + l, xx, 23)
    s.dec(86, 18, ['100N', '1U'])
    for i in range(4): cell(s, 14 + 26 * i, 40, f'{n}IN{i}', f'{n}A{i}', 1e3, '100N')
    return s
def ads1220(a):
    s = Sch('ADC_DS24_ADS1220', a, paper='A3'); n = 'D24_'; x, y = 62, 28
    p = s.sym('Analog_ADC:ADS1220xPW', 'U', x, y, A1220, ra=(x + 5.6, y - 6), va=(x + 5.6, y - 5.1)); s.W((62, 33), (63, 33)); s.G(62, 33); s.W(p['12'], (63, 22), (65, 22)); s.PW(65, 22); s.W(p['13'], (62, 22), (60, 22)); s.PW(60, 22, 'VDDD')
    for k, l in (('1', 'SCLK'), ('16', 'MOSI'), ('2', 'CS_N'), ('14', 'DRDY_N')): tag(s, p[k], n + l, 1)
    s.W(p['15'], (79, 27)); s.H('R', r(27), 79, 27); s.W((82, 27), (84, 27)); s.L(n + 'MISO', 84, 27); s.W(p['3'], (70, 31), (70, 32)); s.G(70, 32)
    for k, l in (('9', 'REFP'), ('11', 'A0'), ('10', 'A1'), ('7', 'RTD2'), ('6', 'RTD1')): tag(s, p[k], n + l, -1)
    s.W(p['8'], (54, 31), (54, 32)); s.G(54, 32)
    # sensor side
    for lab, yy, net, k in (('RTD1', 18, 'A0', 1), ('RTD2', 30, 'A1', 0)):
        s.inp(n + lab, 14, yy, 17); s.H('R', r(1e3), 17, yy); s.W((20, yy), (36, yy)); s.cg(c('1N'), 23, yy); s.L(n + net, 36, yy)
    s.W((30, 18), (30, 22.5)); s.V('C', c('10NC'), 30, 22.5); s.W((30, 25.5), (30, 30))
    s.inp(n + 'RTD3', 14, 42, 17); s.rg(r01(1620), 17, 42); s.W((17, 42), (23, 42)); s.H('R', r(1e3), 23, 42); s.W((26, 42), (34, 42)); s.cg(c('10NC'), 30, 42); s.L(n + 'REFP', 34, 42)
    s.dec(92, 18, ['100N', '1U']); s.dec(92, 30, ['100N', '1U'], 'VDDD'); return s
def ads131(a):
    s = Sch('ADC_DS24_ADS131M04', a, paper='A3'); n = 'PM_'; x, y = 46, 26
    p = s.sym('Analog_ADC:ADS131M04xPW', 'U', x, y, M04, ra=(x + 5.6, y - 7.6), va=(x + 5.6, y - 6.7)); s.W(p['2'], p['19']); s.G(*p['2']); s.W(p['1'], (45, 18), (43, 18)); s.PW(43, 18); s.W(p['20'], (47, 18), (49, 18)); s.PW(49, 18, 'VDDD')
    for k, l in (('3', 'A0P'), ('4', 'A0N'), ('6', 'A1P'), ('5', 'A1N'), ('7', 'A2P'), ('8', 'A2N'), ('10', 'A3P'), ('9', 'A3N')): tag(s, p[k], n + l, -1)
    for k, l in (('17', 'CLKIN'), ('14', 'SCLK'), ('16', 'MOSI'), ('12', 'CS_N'), ('13', 'DRDY_N'), ('11', 'RESET_N')): tag(s, p[k], n + l, 1)
    s.W(p['15'], (62, 24)); s.H('R', r(27), 62, 24); s.W((65, 24), (67, 24)); s.L(n + 'MISO', 67, 24); s.W(p['18'], (55, 31)); s.cg(c('220N'), 55, 31)
    s.PW(76, 17, 'VDDD'); s.W((76, 17), (76, 18)); s.V('R', r(10e3), 76, 18); s.W((76, 21), (76, 23)); s.L(n + 'RESET_N', 76, 23); s.dec(86, 18, ['100N', '1U']); s.dec(100, 18, ['100N', '1U'], 'VDDD')
    for i in range(4):
        X, Y = 14 + 26 * i, 42
        for q, yy in (('P', Y), ('N', Y + 6)): s.inp(f'{n}IN{i}{q}', X, yy, X + 1); s.H('R', r(330), X + 1, yy); s.W((X + 4, yy), (X + 9, yy)); s.L(f'{n}A{i}{q}', X + 9, yy)
        s.W((X + 6, Y), (X + 6, Y + 1.5)); s.V('C', c('10NC'), X + 6, Y + 1.5); s.W((X + 6, Y + 4.5), (X + 6, Y + 6))
    return s
def amc1306(a):
    s = Sch('ADC_ISO_AMC1306', a, paper='A4'); n = 'IM_'; x, y = 50, 26; gi = lambda X, Y: s.power('GND_ISO', X * U, Y * U)
    d = {**AMC}; p = s.sym('Chinmay_ADC:Isolated_Modulator_AMC1306', 'U', x, y, d, ra=(x - 4, y - 5.6), va=(x - 4, y - 4.7))
    X, Y = p['1']; s.W((X, Y), (X - 2, Y)); s.PW(X - 2, Y, 'VDD_ISO'); X4, Y4 = p['4']; s.W((X4, Y4), (X4 - 1, Y4), (X4 - 1, Y4 + 1)); gi(X4 - 1, Y4 + 1)
    X8, Y8 = p['8']; s.W((X8, Y8), (X8 + 2, Y8)); s.PW(X8 + 2, Y8, 'VDDD'); X5, Y5 = p['5']; s.W((X5, Y5), (X5 + 1, Y5), (X5 + 1, Y5 + 1)); s.G(X5 + 1, Y5 + 1)
    tag(s, p['7'], n + 'CLK', 1); X6, Y6 = p['6']; s.W((X6, Y6), (X6 + 9, Y6)); s.H('R', r(27), X6 + 9, Y6); s.W((X6 + 12, Y6), (X6 + 14, Y6)); s.L(n + 'DATA', X6 + 14, Y6)
    yp, yn = 20, 34; X2, Y2 = p['2']; X3, Y3 = p['3']
    for lab, yy, q in (('SH_P', yp, (X2, Y2)), ('SH_N', yn, (X3, Y3))):
        s.inp(n + lab, 14, yy, 17); s.H('R', r(10), 17, yy); xx = 36; s.W((20, yy), (xx, yy), (xx, q[1]), q); s.V('C', c('220P'), 25, yy); gi(25, yy + 3)
    s.PW(14, 46, 'VDD_ISO'); s.W((14, 46), (14, 47), (19, 47)); s.V('C', c('100N'), 14, 47); gi(14, 50); s.V('C', c('10U'), 19, 47); gi(19, 50); s.dec(66, 46, ['100N', '10U'], 'VDDD'); return s
N, I = {}, {}
N['ADC_SAR12_MCP3208'] = '''ADC_SAR12_MCP3208 - 8 channels, 12 bit, SPI, up to 100 kSPS at 5 V and 50 kSPS at 2.7 V. For many slow voltages at low cost.
SINGLE SOURCE: MCP3208 is made by Microchip only. The -B grade is more linear.
RANGE: 0 V to VREF on every channel. VREF is VDDA through R2 (0R) by default. For better accuracy leave R2 out and drive M8_VREF with a reference.
LOGIC LEVEL: the SPI pins follow VDDA. With VDDA = 5 V, MISO is 5 V: use a level shifter for a 3.3 V processor, or run VDDA at 3.3 V.
FILTER: 220R and 100 nF per channel, 7.2 kHz. The capacitor supplies the sampling charge, so a step from one channel to the next costs less than 1 count. For faster signals use an op amp and a smaller capacitor.
UNUSED CHANNELS: tie the input to GND.
LAYOUT: put each RC at its pin. Keep the SPI tracks on the other side of the chip.'''
I['ADC_SAR12_MCP3208'] = ('8-channel 12-bit SAR ADC with SPI, RC filter per channel, supply or external reference', 'ADC SAR 12-bit SPI 8 channel MCP3208', MCP)
N['ADC_SAR16_ADS8860'] = '''ADC_SAR16_ADS8860 - one channel, 16 bit, SPI, with driver op amp and 2.5 V reference. For precise measurements up to 100 kSPS.
SECOND SOURCE: every chip here has two makers with the same pinout: ADS8860 or AD7685, REF5025 or ADR4525, TLV9061 or TSV911.
RANGE: 0 to 2.500 V. The driver has gain 1 and a high input impedance.
SUPPLIES: VDDA = 5 V for the driver and the reference. VDDD = 3.3 V for the ADC. Do not put 5 V on VDDD: the ADS8860 stops at 3.6 V.
SPI: SDI is tied high (3-wire mode, no busy bit). A rising edge on CONVST starts a conversion, then wait for the conversion time and pull it low to read 16 bits.
INPUT RC: 47R and 2.2 nF. The driver needs about 1.2 us to settle after sampling.
REFERENCE: two 10 uF capacitors, one at the reference, one at ADC pin 1. S16_VREF may also feed other blocks.
LAYOUT: the 10 uF at pin 1 matters most: same layer, short and wide. Keep SPI away from pins 1 to 4.'''
I['ADC_SAR16_ADS8860'] = ('16-bit SAR ADC with driver op amp and 2.5 V reference, SPI, 100 kSPS, every IC dual-sourced', 'ADC SAR 16-bit SPI precision ADS8860 AD7685 reference', SAR)
N['ADC_DS16_ADS1115'] = '''ADC_DS16_ADS1115 - 4 channels, 16 bit, I2C, up to 860 samples per second. For battery voltage, temperature and other slow signals.
SINGLE SOURCE: ADS1115 comes from TI only. ADS1015 fits the same pads with 12 bit and 3300 samples per second.
RANGE: +-0.256 V to +-6.144 V by software, but the pins must stay between GND and VDDA. Channels can be used in pairs for differential signals.
ADDRESS: R1 to GND gives 0x48. For 0x49, 0x4A or 0x4B connect ADDR to VDDA, SDA or SCL instead.
I2C: R3 and R4 are not fitted. Fit them only if the bus has no pull-ups elsewhere. R2 pulls ALERT up.
FILTER: 1k and 100 nF per channel, 1.6 kHz.
LAYOUT: put the 100 nF at VDD. Keep I2C away from the inputs.'''
I['ADC_DS16_ADS1115'] = ('4-channel 16-bit delta-sigma ADC with I2C, RC filter per channel, address strap', 'ADC delta-sigma 16-bit I2C ADS1115', A1115)
N['ADC_DS24_ADS1220'] = '''ADC_DS24_ADS1220 - 24 bit, SPI, up to 2000 samples per second, with current sources for RTDs. For temperature and bridge sensors.
SINGLE SOURCE: ADS1220 comes from TI only. ADS1120 fits the same pads with 16 bit.
3-WIRE RTD: connect the two single-side leads to RTD1 and RTD2 and the common lead to RTD3... see the wiring line below. Set IDAC1 to AIN3 and IDAC2 to AIN2, 500 uA each, external reference REFP0 / REFN0, gain 8.
WIRING: RTD1 to one end of the sensor. RTD2 and RTD3 to the two leads on the other end. Both currents return through R4 (1.62k), which makes the 1.62 V reference, so their drift cancels.
RANGE: PT100 up to 850 degC (0.195 V x 8 = 1.56 V). For a PT1000 use 50 uA x 2, R4 = 16.2k and check the range.
BRIDGE: turn both currents off, connect the bridge output to RTD1 and RTD2, supply the bridge from VDDA and choose the supply as reference.
FILTER: 1k, 1 nF and 10 nF. Use the built-in 50/60 Hz filter at 20 samples per second.
SUPPLIES: VDDA 3.3 or 5 V, VDDD to suit the processor.
LAYOUT: route RTD1 and RTD2 as a pair. Take REFP from the pad of R4.'''
I['ADC_DS24_ADS1220'] = ('24-bit delta-sigma ADC for RTD and bridge sensors, ratiometric reference resistor, SPI', 'ADC delta-sigma 24-bit RTD PT100 bridge ADS1220', A1220)
N['ADC_DS24_ADS131M04'] = '''ADC_DS24_ADS131M04 - 4 differential channels sampled at the same moment, 24 bit, SPI, up to 32 kSPS. For power metering, battery and grid monitoring.
SINGLE SOURCE: ADS131M04 comes from TI only.
RANGE: +-1.2 V differential at gain 1, down to +-9.4 mV at gain 128. Use a shunt or a current transformer with burden for current, a divider for voltage. Inputs may go slightly below GND.
CLOCK: PM_CLKIN needs 8.192 MHz from the processor or an oscillator (use an XTAL block).
FILTER: 330R, 330R and 10 nF per channel, 24 kHz. Use the same values on all channels so that voltage and current keep their phase.
SUPPLIES: VDDA and VDDD 3.3 V.
RESET_N: pulled up by R2. A short low pulse synchronises, a long one resets.
UNUSED CHANNELS: tie both inputs to GND.
LAYOUT: route each input pair together. Keep CLKIN away from the inputs.'''
I['ADC_DS24_ADS131M04'] = ('4-channel simultaneous 24-bit delta-sigma ADC for power metering, differential RC filters, SPI', 'ADC delta-sigma 24-bit simultaneous power meter ADS131M04', M04)
N['ADC_ISO_AMC1306'] = '''ADC_ISO_AMC1306 - isolated shunt measurement, +-250 mV, 1-bit data stream at 5 to 20 MHz. For motor drives, inverters and high-side battery current.
SECOND SOURCE: AMC1306M25 (TI) or ADuM7701-8 (Analog Devices), same pinout. The ADuM7701 needs VDD_ISO = 4.5 to 5.5 V. The TI part also runs from 3.0 V.
SHUNT: outside this block. Pick it for 200 mV or less at full current, for example 1 mOhm for 200 A. Join GND_ISO to the SH_N side at the shunt.
DIGITAL FILTER: the processor needs a sinc3 filter (STM32 DFSDM, C2000 SDFM, an FPGA). 20 MHz and a ratio of 256 give 78 kSPS at about 14 useful bits.
SUPPLIES: VDD_ISO is a separate isolated 5 V, for example from the gate driver supply. VDDD 3.3 V.
ISOLATION: no copper on any layer under the chip between the two sides. The gap across the chip is 8.8 mm in this layout, set by its pads. Keep it in your board and check it against your safety standard.
FILTER: 10R and 220 pF per input.
LAYOUT: route SH_P and SH_N as a pair from the inner shunt pads.
POWER NETS: VDD_ISO, GND_ISO, VDDD and GND are global. Rename the isolated ones for each channel.'''
I['ADC_ISO_AMC1306'] = ('Isolated delta-sigma modulator for shunt current, +-250 mV, dual-sourced', 'isolated ADC delta-sigma modulator shunt inverter AMC1306 ADuM7701', AMC)
N['ADC_DS24_ADS1220'] = N['ADC_DS24_ADS1220'].replace("3-WIRE RTD: connect the two single-side leads to RTD1 and RTD2 and the common lead to RTD3... see the wiring line below. Set", "3-WIRE RTD: set")
BLOCKS = {'ADC_SAR12_MCP3208': mcp3208, 'ADC_SAR16_ADS8860': sar16, 'ADC_DS16_ADS1115': ads1115, 'ADC_DS24_ADS1220': ads1220, 'ADC_DS24_ADS131M04': ads131, 'ADC_ISO_AMC1306': amc1306}
if __name__ == '__main__':
    O.emit('ADC', BLOCKS, N, I, *sys.argv[1:]); open(sys.argv[1] + '/Chinmay_ADC/Chinmay_ADC.kicad_sym', 'w').write(sx.lib_file([ISO]))
