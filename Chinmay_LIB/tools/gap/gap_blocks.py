"""Design blocks that fill gaps in the library: power, memory, motion, sensing, user interface and LIN.
Run: KISYM=<symbols dir> python3 gap_blocks.py <repo root> <annotated twin dir> [NAMES]"""
import sys
from gap_lib import *
BL = {}                                                          # name -> (family, function, notes, description, keywords)
def block(name, fam, descr, kw):
    def deco(f): BL[name] = (fam, f, f.__doc__.strip(), descr, kw); return f
    return deco
SO8, SO16, S235, S236 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'Package_TO_SOT_SMD:SOT-23-5', 'Package_TO_SOT_SMD:SOT-23-6'
TI, NXP, DIO, MCH = 'Texas Instruments', 'NXP', 'Diodes Inc', 'Microchip'
ti = lambda n: f'https://www.ti.com/lit/ds/symlink/{n}.pdf'
def ecap(v, fp, *m): d = P(v, 'Capacitor_SMD:' + fp, *m); d['pol'] = 1; return d
E100 = ecap('100uF 50V', 'CP_Elec_8x10.5', 'Panasonic', 'EEE-FK1H101P', 'Nichicon', 'UUD1H101MNL1GS', '100uF 50V aluminium electrolytic, 8 x 10.2 mm SMD')
E47 = ecap('47uF 63V', 'CP_Elec_8x10.5', 'Panasonic', 'EEE-FK1J470P', 'Nichicon', 'UUD1J470MNL1GS', '47uF 63V aluminium electrolytic, 8 x 10.2 mm SMD')
L22 = P('2.2uH', 'Inductor_SMD:L_Coilcraft_XAL4020-XXX', 'Coilcraft', 'XAL4020-222MEC', 'Bourns', 'SRP4020TA-2R2M', '2.2uH shielded inductor 4 x 4 x 2 mm, over 4 A. Check the SRP4020TA land before you use MPN2')
SS6 = P('SS36', 'Diode_SMD:D_SMA', DIO, 'B360A-13-F', 'onsemi', 'SS36FA', 'Schottky 60 V 3 A SMA')
SS6['mpn2'], SS6['mfr2'] = 'SK36A-LTP', 'Micro Commercial'
DN = lambda d: {**d, 'dnp': 1}
def i2c(s, at=(None, None), sda='SDA', scl='SCL'): s.pu(sda, 4700, dnp=True, at=at[0], w=.6); s.pu(scl, 4700, dnp=True, at=at[1], w=.6)

# ------------------------------------------------------------------ BUCK
def _buck(s, d, lib, pn, vref, rows, r1, r2, cff, vin, cin, l, foot):
    """VIN bus on the left, SW and feedback on the right. pn: pin names -> numbers"""
    s.main = d; y = 25; p = s.sym(lib, 'U', 40, y - s_y(s, lib, pn['VIN']), d, ra=(37, y - 3), va=(37, y - 2.1)); u = s.icref = s.last; q = lambda k: p[pn[k]]
    s.W((16, y), q('VIN')); s.PW(16, y, 'VIN')
    for i, k in enumerate(cin): s.cg(cc(k), 16 + 5 * i, y); s.pin('1', pn['VIN'], 6 if i == len(cin) - 1 else 4)
    s.W(q('EN'), (q('EN')[0] - 1, q('EN')[1]), (q('EN')[0] - 1, y + 3)); s.L('EN', q('EN')[0] - 1, y + 3); s.G(*q('GND')) if q('GND')[1] > y else (s.W(q('GND'), (q('GND')[0], y + 6)), s.G(q('GND')[0], y + 6))
    sw = q('SW'); s.W(sw, (52, y)); s.L('SW', 46.5 if 'BST' not in pn else 47, y); s.H('L', l, 52, y); s.pin('1', pn['SW'], 3); s.W((55, y), (82, y)); s.PW(82, y, 'VOUT')
    if 'BST' in pn: b = q('BST'); s.W(b, (45, b[1]), (45, 21), (46, 21)); s.H('C', c('100N'), 46, 21); s.pin('1', pn['BST'], 4); s.W((49, 21), (50.5, 21), (50.5, y))
    fb = q('FB'); s.W(fb, (46, fb[1]), (46, y + 4), (66, y + 4)); s.L('FB', 48, y + 4); s.V('R', r(r1), 66, y); s.pin('2', pn['FB'], 2); s.W((66, y + 3), (66, y + 4)); s.V('R', r(r2), 66, y + 4); s.pin('1', pn['FB'], 3); s.G(66, y + 7)
    if cff: s.V('C', c(cff), 60, y); s.W((60, y + 3), (60, y + 4))
    for i in range(2): s.cg(c('22U'), 72 + 5 * i, y)
    s.flow(86, 17, 114); s.pu('EN', 10e3 if vref > .7 else 100e3, 'VIN', at=pn['EN'])
    out = []
    for v, a, b, ll, vm in rows:
        act = vref * (1 + a / b); out.append((f'{v:g}', C.r_disp(a), C.r_disp(b), f'{act:.3f}', f'{(act / v - 1) * 100:+.2f}%', ll, vm + ('  <- FITTED' if (a, b) == (r1, r2) else '')))
    R1, R2 = ('R1', 'R2')
    s.note_y = s.table(f'VOUT PROGRAMMING TABLE  (1% resistors; upper = VOUT to FB, lower = FB to GND; VFB {vref} V)', ('VOUT (V)', 'upper', 'lower', 'VOUT actual', 'Error', 'L (suggested)', 'VIN min (V)'), out, 12, 40, (9, 9, 9, 11, 9, 13, 12)) + 1
    return s
def s_y(s, lib, n):
    if lib not in s.libs: s.add_lib(lib, stock(lib))
    return -s.pinmaps[lib][n][1] / U
TPS56 = P('TPS563201', S236, TI, 'TPS563201DDCR', TI, 'TPS563208DDCR', '4.5-17 V 3 A synchronous buck, SOT-23-6. MPN2 is the forced-PWM version with the same pins', ti('tps563201'))
@block('BUCK_TPS563201', 'BUCK', '4.5 to 17 V input, 3 A synchronous buck with an output of 1.0 to 5 V, SOT-23-6', 'buck dc-dc 12V 5V 3.3V 1.0V core supply TPS563201')
def buck12(n, a):
    """BUCK_TPS563201 - small low-cost buck, 4.5 to 17 V in, up to 3 A out, about 580 kHz. It has a 1.0 V setting for processor and FPGA cores.
OUTPUT: VOUT = 0.768 x (1 + upper / lower). Change the upper resistor from the table. Use 3.3 uH for 5 V.
INPUT: for a 24 V input use one of the MAX17503 or RAA211 blocks. Keep the surge below 19 V.
CAPACITORS: the part needs 20 to 68 uF of real capacitance at the output. The 25 V 1210 parts keep most of their value up to 5 V.
ENABLE: the 10k resistor starts the regulator with VIN. Drive EN low with an open-drain output to stop it.
CURRENT: 3 A needs copper to spread about 1 W. Plan for 2 A continuous without extra copper.
LAYOUT: input capacitors next to pins 3 and 1, short SW copper, FB divider next to pin 4 and away from SW."""
    R = [(1.0, 3090, 10e3, '2.2uH', '4.5'), (1.05, 3740, 10e3, '2.2uH', '4.5'), (1.2, 5760, 10e3, '2.2uH', '4.5'), (1.5, 9530, 10e3, '2.2uH', '4.5'), (1.8, 13.7e3, 10e3, '2.2uH', '4.5'), (2.5, 22.6e3, 10e3, '2.2uH', '4.5'), (3.3, 33.2e3, 10e3, '2.2uH', '5.0'), (5, 54.9e3, 10e3, '3.3uH', '7.0')]
    return _buck(B(n, a), TPS56, 'Regulator_Switching:TPS563201', dict(VIN='3', EN='5', SW='2', BST='6', FB='4', GND='1'), .768, R, 33.2e3, 10e3, None, None, ['10U', '10U', '100N'], L22, 0)
TLV = P('TLV62569', S235, TI, 'TLV62569DBVR', DIO, 'AP3429KTTR-G1', '2.5-5.5 V 2 A synchronous buck, SOT-23-5. MPN2 has the same pins and the same 0.6 V reference, from 2.7 V', ti('tlv62569'))
@block('BUCK_TLV62569', 'BUCK', '2.5 to 5.5 V input, 2 A synchronous buck with an output of 0.8 to 3.3 V, SOT-23-5', 'buck dc-dc 5V 3.3V 1.8V 1.2V 1.0V core supply TLV62569 AP3429')
def buck5(n, a):
    """BUCK_TLV62569 - small buck for a 5 V or 3.3 V rail or one lithium cell, up to 2 A out. Two makers fit the same footprint.
OUTPUT: VOUT = 0.6 x (1 + upper / lower). Change the upper resistor from the table. The inductor stays 2.2 uH.
VIN MIN: the lowest input that still gives the output at 2 A. Below it the output follows the input.
FEED-FORWARD: 10 pF across the upper resistor improves the load step.
ENABLE: the 100k resistor starts the regulator with VIN. Drive EN low to stop it. EN must not go above VIN.
SEQUENCE: chain EN to the power-good or the output of the rail before it.
LAYOUT: input capacitors next to pins 4 and 2, short SW copper, FB divider next to pin 5 and away from SW."""
    R = [(.8, 33.2e3, 100e3, '2.2uH', '2.5'), (.9, 49.9e3, 100e3, '2.2uH', '2.5'), (1.0, 66.5e3, 100e3, '2.2uH', '2.5'), (1.1, 82.5e3, 100e3, '2.2uH', '2.5'), (1.2, 100e3, 100e3, '2.2uH', '2.5'), (1.35, 124e3, 100e3, '2.2uH', '2.5'), (1.5, 150e3, 100e3, '2.2uH', '2.5'), (1.8, 200e3, 100e3, '2.2uH', '2.7'), (2.5, 316e3, 100e3, '2.2uH', '3.4'), (3.3, 453e3, 100e3, '2.2uH', '4.3')]
    return _buck(B(n, a), TLV, 'Regulator_Switching:TLV62569DBV', dict(VIN='4', EN='1', SW='3', FB='5', GND='2'), .6, R, 200e3, 100e3, '10P', None, ['10U', '100N'], L22, 0)

# ------------------------------------------------------------------ POWER
VTT = P('TPS51200', 'Package_SON:VSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm', TI, 'TPS51200DRCR', TI, 'TPS51200DRCT', '3 A sink/source DDR termination regulator, VSON-10. One maker only: MPN2 is the small reel', ti('tps51200'))
@block('VTT_TPS51200', 'POWER', 'DDR termination supply: VTT that sinks and sources up to 3 A, and a buffered VREF, for DDR2, DDR3, DDR3L and DDR4', 'ddr vtt vref termination regulator sink source TPS51200')
def vtt(n, a):
    """VTT_TPS51200 - termination supply for DDR address and command lines. VTT follows half of VDDQ and sources or sinks current.
USE: one or two memory chips next to the processor usually do not need VTT. Fit this block for fly-by chains, modules and long buses.
RAILS: VDD is the 3.3 V bias (2.4 to 3.5 V). VDDQ is the memory I/O supply: 1.8 V DDR2, 1.5 V DDR3, 1.35 V DDR3L, 1.2 V DDR4.
VREF: VTT_REFOUT is the reference for the memory and the controller, up to 10 mA. Put 100 nF at every load.
ENABLE: pull VTT_EN low in standby. The reference then stays alive and VTT is off.
CURRENT: 3 A is a peak value. The average heat is about half of VDDQ times the VTT current: 1 A at 1.35 V gives 0.7 W.
LAYOUT: three 10 uF capacitors at VO, sense line VOSNS from the capacitors, several ground vias under the pad."""
    s = B(n, a, 'VTT_'); s.main = VTT; s.ic('Regulator_Linear:TPS51200DRC', VTT, 36, 25, {'1': 'REFIN', '2': '^VDDQ', '3': '^VTT', '4,8,11': 'G', '5': '^VTT', '6': 'REFOUT', '7': 'EN', '9': 'PGOOD', '10': '^VDD'})
    s.flow(56, 14, 112); s.dc('^VDDQ', ['10U', '10U'], '2'); s.dc('^VDD', ['4U7'], '10'); s.dc('^VTT', ['10U', '10U', '10U'], '3')
    s.nl(); s.div('^VDDQ', 10e3, 'REFIN', 10e3, cap='1N', at='1'); s.sh('REFOUT', '100N', '6'); s.pu('PGOOD', 100e3, at='9'); s.pu('EN', 100e3, at='7'); return s
NEG = P('LMC7660', SO8, TI, 'LMC7660IMX/NOPB', MCH, 'TC7660COA713', 'Charge-pump voltage inverter 1.5-10 V, 20 mA, SOIC-8. ICL7660 (Renesas) and MAX1044 have the same pins', ti('lmc7660'))
@block('NEG_LMC7660', 'POWER', 'Negative supply from a positive one: charge-pump inverter for up to 20 mA, SOIC-8 from several makers', 'negative rail inverter charge pump op amp supply LMC7660 ICL7660 TC7660')
def neg(n, a):
    """NEG_LMC7660 - makes a small negative supply for op amps, bias and level shifting. VNEG is about -VPOS.
RANGE: VPOS 3.5 to 10 V as fitted. For 1.5 to 3.5 V fit the 0R link that ties LV to GND. Remove the link again above 3.5 V: it damages the part.
OUTPUT: about 55 ohm source resistance. 5 V in gives -4.7 V at 5 mA and -4.45 V at 10 mA. It is not regulated.
RIPPLE: 10 kHz switching. For precision analog add an RC filter or the ferrite and capacitor shown in the analog blocks.
SECOND SOURCES: the ICL7660 without a letter needs a diode in series with VOUT above 6.5 V. LMC7660, TC7660 and ICL7660A do not.
LAYOUT: both 10 uF capacitors next to the pins. The CAP+ and CAP- copper switches: keep it short."""
    s = B(n, a, 'NEG_'); s.main = NEG; s.ic('Regulator_SwitchedCapacitor:LMC7660', NEG, 34, 23, {'1': 'nc', '2': 'CAP_P', '3': 'G', '4': 'CAP_N', '5': '^VNEG', '6': 'LV', '7': 'nc', '8': '^VPOS'})
    s.flow(54, 14, 112); s.dc('^VPOS', ['10U', '100N'], '8'); s.ser('CAP_P', 'C', 'CAP_N', c('10U'), '2', w=3); s.nl(); s.v2('G', 'C', c('10U'), '^VNEG', '5', '2') if 0 else s.dc('^VNEG', ['10U'], '5'); s.pd('LV', 0, dnp=True, at='6'); return s
FUSE = P('4A', 'Chinmay_Footprints:Fuse_Littelfuse-NANO2-451_453', 'Littelfuse', '0451004.MRL', 'Eaton', 'TR2/6125FF4-R', '4 A 125 V fast fuse 6.1 x 2.7 mm SMD')
TV28 = P('SMBJ28CA', 'Diode_SMD:D_SMB', 'Littelfuse', 'SMBJ28CA', DIO, 'SMBJ28CA-13-F', 'TVS 28 V bidirectional 600 W SMB')
PF60 = P('IRFR5305', 'Package_TO_SOT_SMD:TO-252-2', 'Infineon', 'IRFR5305TRPBF', 'Alpha & Omega', 'AOD409', 'P-MOSFET -55 to -60 V, 20 A class, 40 to 65 mohm, DPAK')
Z12 = O_Z12 = P('12V', 'Diode_SMD:D_SOD-323', DIO, 'BZT52C12S-7-F', 'onsemi', 'MM3Z12VT1G', '12V zener SOD-323, gate clamp')
L22B = P('2.2uH', 'Inductor_SMD:L_Coilcraft_XAL6030-XXX', 'Coilcraft', 'XAL6030-222MEC', 'Bourns', 'SRP6030VA-2R2M', '2.2uH shielded inductor 6 x 6 x 3 mm, over 8 A. Check the SRP6030VA land before you use MPN2')
@block('PWR_INPUT_DC', 'POWER', 'DC power input 6 to 24 V, 3 A: fuse, surge clamp, reverse polarity P-MOSFET, input filter and bulk capacitor', 'dc input fuse tvs reverse polarity filter 12V 24V barrel jack terminal')
def dcin(n, a):
    """PWR_INPUT_DC - put this between the power connector and the first regulator. DCIN_RAW comes from the connector, VIN goes to the regulators.
RANGE: 6 to 24 V nominal, 3 A continuous. The TVS starts at 31 V and holds a surge below about 45 V: the regulator after it must survive that, or fit a lower TVS.
FOR 12 V ONLY: fit SMBJ15CA (24 V clamp) so that 24 to 28 V regulators are safe. A 17 V buck such as BUCK_TPS563201 needs a separate limiter against load dump.
REVERSE POLARITY: Q1 blocks it and nothing conducts. At 3 A it drops about 0.2 V and turns 0.6 W into heat: leave copper on the tab.
FILTER: 2.2 uH with the ceramic capacitors stops switching noise of the regulators from leaving on the cable. The electrolytic capacitor damps it and stops ringing at plug-in.
FUSE: 4 A fast. Change it with the load: about 1.3 times the largest input current. For a self-resetting input fit a PTC in 1812.
LAYOUT: TVS close to the connector, wide copper, Q1 tab to the filter side."""
    s = B(n, a, 'DCIN_'); s.main = PF60; y = 22; s.L('DCIN_RAW', 16, y, 180); s.W((16, y), (17, y)); s.H('FU', FUSE, 17, y); s.W((20, y), (33, y)); s.L('DCIN_F', 21, y)
    s.sym('Device:D_TVS', 'D', 25, y + 1.5, TV28, a=90, ra=(26.2, y + 1, 90, 'right'), va=(26.2, y + 2, 90, 'right')); s.G(25, y + 3); s.pairs.append(('D1', '1', 'F1', '2', 2))
    p = s.sym('Transistor_FET:Q_PMOS_GDS', 'Q', 35, y + 1, PF60, a=90, ra=(33, y - 3, 90, 'right'), va=(33, y - 2, 90, 'right')); s.W((33, y), p['2']); g = p['1']; s.W(p['3'], (56, y)); s.icref = s.last
    s.W(g, (35, y + 5)); s.V('R', r(10e3), 35, y + 5); s.pin('1', '1', 1); s.G(35, y + 8); s.W((35, y + 4), (47, y + 4)); s.V('Z', Z12, 41, y); s.pin('2', '1', 1.5); s.V('C', c('10N'), 47, y); s.pin('2', '1', 1.5); s.W((41, y + 3), (41, y + 4)); s.W((47, y + 3), (47, y + 4)); s.L('DCIN_G', 36, y + 4)
    s.L('DCIN_P', 49.5, y); s.cg(c('10UH'), 54, y); s.H('L', L22B, 57, y); s.W((56, y), (57, y)); s.W((60, y), (82, y)); s.PW(82, y, 'VIN'); s.cg(c('10UH'), 64, y); s.cg(c('100N'), 69, y); s.V('CP', E100, 74, y); s.G(74, y + 3); return s
ISO = P('5V to 5V 1W', 'Chinmay_Footprints:Converter_DCDC_Murata_MEE1SxxxxSC_THT', 'Murata', 'MEE1S0505SC', 'TRACO Power', 'TBA 1-0511', 'Isolated DC-DC 5 V in, 5 V 200 mA out, 1 kV, SIP-4. The same four pins as RECOM RO-0505S and Murata CRE1S0505SC', 'https://pim.murata.com/asset/pim4/isolatedDCDCconverter/KDC_MEE1_PDF_ISOLATEDDCDCCONVERTER')
@block('ISO_DCDC_1W', 'POWER', 'Isolated 1 W supply, 5 V in and 5 V 200 mA out, SIP-4 module from several makers, for isolated CAN, RS-485, ADC and gate drive', 'isolated dcdc 1W SIP module galvanic isolation supply MEE1 RO-0505S')
def iso(n, a):
    """ISO_DCDC_1W - isolated supply for the far side of a digital isolator. VDD_ISO and GND_ISO float from VDD and GND.
MODULE: SIP-4 with pins -Vin, +Vin, -Vout, +Vout. RECOM, TRACO, Murata, XP Power and MORNSUN sell this pinout. Fit the 3.3 V input or the 12 V or 3.3 V output version when needed: only the value changes.
ISOLATION: 1 kV DC functional insulation. It is not safe for mains. For mains use a reinforced module with a wider body.
REGULATION: none. The output is 5 V +/-10 % between 20 and 200 mA. With little load it can rise above 6 V: the 390R resistor is a 13 mA minimum load.
RATING: an LDO after it (LDO_TLV1117 or similar) gives a clean 3.3 V.
NOISE: the 1 nF 2 kV capacitor between the grounds is not fitted. Fit it if radiated noise is too high and the leakage is allowed.
LAYOUT: no copper of one side below the other side. Keep the gap between the two grounds at least as wide as the gap between pins 2 and 3."""
    s = B(n, a, 'ISO_', vdd='VDD'); s.main = ISO; s.ic('Converter_DCDC_Isolated:MEE1S0505SC', ISO, 32, 22, {'1': 'G', '2': '^VDD', '3': 'GND_ISO', '4': '^VDD_ISO'})
    s.flow(50, 14, 112); s.dc('^VDD', ['4U7', '100N'], '2'); s.dc('^VDD_ISO', ['4U7', '100N'], '4', gnd='GND_ISO'); s.v2('^VDD_ISO', 'R', r(390), 'GND_ISO', '4', '1'); s.nl(); s.ser('G', 'C', 'GND_ISO', c('1NHV'), dnp=True); return s
PD = P('TPS2378', 'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.05mm', TI, 'TPS2378DDAR', TI, 'TPS2378DDA', 'PoE powered-device interface, IEEE 802.3at type 2, 25.5 W, SOIC-8 with pad. One maker only: MPN2 is the tube', ti('tps2378'))
custom('Chinmay_POWER', sx.SymDef('TPS2378DDA', 'U', 'TPS2378', PD['fp'], PD['ds'], PD['desc'], [('', [('1', 'VDD', 'pwr'), ('2', 'DEN', 'pas'), ('3', 'CLS', 'pas'), ('8', 'APD', 'in')], [('7', '~{T2P}', 'oc'), ('6', '~{CDB}', 'oc'), ('5', 'RTN', 'pwr'), ('4', 'VSS', 'pwr'), ('9', 'PAD', 'pas')])], min_w=15.24))
BR = P('DF10S', 'Diode_SMD:Diode_Bridge_Vishay_DFS', 'onsemi', 'DF10S', DIO, 'DF10S-T', 'Bridge rectifier 1000 V 1 A, DFS')
TV58 = P('SMAJ58A', 'Diode_SMD:D_SMA', 'Littelfuse', 'SMAJ58A', DIO, 'SMAJ58A-13-F', 'TVS 58 V unidirectional 400 W SMA')
@block('POE_PD_TPS2378', 'POWER', 'Power over Ethernet input for a powered device, IEEE 802.3af and 802.3at up to 25.5 W: bridges, surge clamp, detection, class and inrush limit', 'poe pd 802.3at 802.3af powered device ethernet 48V TPS2378')
def poe(n, a):
    """POE_PD_TPS2378 - takes 37 to 57 V from the Ethernet cable and gives VPOE for a 60 V buck such as BUCK_MAX17503. Connect the four centre taps of a PoE jack to PD_A1, PD_A2, PD_B1 and PD_B2.
GROUND: GND is the RTN pin, the switched negative line. PD_VSS is the cable side: never join it to GND.
ISOLATION: this block does not isolate. It is only right for a closed plastic case with no metal connectors to other equipment. Otherwise put an isolated converter after it.
CLASS: 63.4R asks for class 4 (25.5 W). 90.9R is class 3 (13 W), 137R class 2 (6.5 W), 243R class 1 (3.84 W), 1.27k class 0 (13 W).
START: PD_EN is low while the 47 uF capacitor charges at 140 mA. Connect it to the enable of the buck. More bulk capacitance only makes the start longer.
TYPE 2: PD_T2P_N goes low when the switch offers 25.5 W. Limit the load to 13 W while it is high. It is an open drain to GND that stands 100 V.
HEAT: two bridge diodes and the 0.5 ohm switch lose about 1.4 W at 25.5 W.
LAYOUT: 0.5 mm between VPOE and the other nets, wide PD_VSS copper on the pad, bridges close to the jack."""
    s = B(n, a, 'PD_', vdd='VPOE'); s.main = PD; H = 'Chinmay_POWER:TPS2378DDA'; s.ic(H, PD, 34, 21, {'1': '^VPOE', '2': 'DEN', '3': 'CLS', '4,9': 'VSS', '5': 'G', '6': 'EN', '7': 'T2P_N', '8': 'G'}); ic = s.icref
    for i, (x, t) in enumerate(((22, 'A'), (42, 'B'))): s.ic('Diode_Bridge:DF10S', BR, x, 40, {'1': '^VPOE', '2': 'VSS', '3': t + '1', '4': t + '2'}, pre='D', ra=(x + 2, 36.6), va=(x + 2, 37.5))
    s.icref = ic; s.flow(56, 14, 112); s.dc('^VPOE', [c('100NH')], '1', gnd='G') if 0 else s.v2('^VPOE', 'C', c('100NH'), 'VSS', '1', '1', w=4)
    x, y = s.cell(7); y += 2; x += 2; s.end('^VPOE', x, y, 'u'); s.sym('Device:D_TVS', 'D', x, y + 1.5, TV58, a=90, ra=(x + 1.2, y + 1, 90, 'right'), va=(x + 1.2, y + 2, 90, 'right')) if 0 else s.V('Z', TV58, x, y); s.pin('1', '1', 2); s.W((x, y + 3), (x, y + 4)); s.end('VSS', x, y + 4, 'r')
    s.v2('^VPOE', 'R', r(24.9e3), 'DEN', '2'); s.v2('CLS', 'R', r(63.4), 'VSS', '3'); s.nl(); s.dc('^VPOE', [E47], None); s.dc('^VPOE', [c('2U2H')], None); return s

# ------------------------------------------------------------------ LIN
LIN = P('TJA1021', SO8, NXP, 'TJA1021T/20/CM,118', MCH, 'MCP2003B-E/SN', 'LIN 2.x transceiver with wake-up and regulator control, 20 kBd, SOIC-8. MPN2 has the same pins', 'https://www.nxp.com/docs/en/data-sheet/TJA1021.pdf')
PES = P('PESD1LIN', 'Diode_SMD:D_SOD-323', 'Nexperia', 'PESD1LIN,115', 'STMicroelectronics', 'ESDLIN1524BJ', 'ESD protection for one LIN line, SOD-323')
@block('LIN_TJA1021', 'LIN', 'LIN bus port with TJA1021: slave by default, master with two more parts, wake-up, regulator control and ESD protection', 'lin bus automotive transceiver TJA1021 MCP2003B body electronics')
def lin(n, a):
    """LIN_TJA1021 - one-wire LIN bus up to 20 kBd. VBAT is the 12 V supply after its reverse-polarity diode (5.5 to 27 V). VDD is the supply of the microcontroller, 3.3 or 5 V.
SLAVE: as fitted. The part has its own 30k pull-up. The bus capacitor is 220 pF.
MASTER: fit the diode and the 1k resistor from VBAT to LIN, and change the bus capacitor to 1 nF.
SLEEP: hold LIN_SLP_N high to keep the part awake. Low puts it to sleep at about 7 uA. A bus message or a low level on LIN_WAKE_N wakes it up.
INH: drives a regulator enable at VBAT level. It is high when the part is awake. Leave it open when you do not use it.
RXD: open drain with a 10k pull-up to VDD.
CONNECTOR: LIN, 12 V and ground. Put the ESD diode next to the connector.
LAYOUT: 100 nF next to pin 7, LIN track at least 0.25 mm wide."""
    s = B(n, a, 'LIN_'); s.main = LIN; s.ic('Interface_CAN_LIN:TJA1021xT', LIN, 34, 23, {'1': 'RXD', '2': 'SLP_N', '3': 'WAKE_N', '4': 'TXD', '5': 'G', '6': 'BUS', '7': '^VBAT', '8': 'INH'})
    s.flow(56, 14, 112); s.dc('^VBAT', ['100N', '10UH'], '7'); s.pu('RXD', at='1'); s.pu('WAKE_N', net='VBAT', at='3'); s.pd('SLP_N', 100e3, at='2'); s.sh('BUS', '220P', '6'); s.nl(1)
    x, y = s.cell(8); x += 2; y += 1; s.PW(x, y, 'VBAT'); s.sym('Device:D', 'D', x, y + 1.5, DN(T.SD), a=90, ra=(x + 1, y + 1, 90, 'right'), va=(x + 1, y + 2, 90, 'right'), dnp=True); s.V('R', r(1000), x, y + 3, dnp=True); s.pin('2', '6', 1); s.W((x, y + 6), (x, y + 7)); s.end('BUS', x, y + 7, 'r')
    x, y = s.cell(8); x += 2; y += 3; s.end('BUS', x, y, 'r'); s.V('T', PES, x, y); s.G(x, y + 3); return s

# ------------------------------------------------------------------ MEMORY
FR = P('MB85RS2MTA', SO8, 'RAMXEED (Fujitsu)', 'MB85RS2MTAPNF-G-BDERE1', 'Infineon', 'FM25V10-GTR', '2 Mbit SPI FRAM, 1.7-3.6 V, SOIC-8. MPN2 has the same pins but only 1 Mbit', 'https://www.fujitsu.com/jp/group/fsm/en/')
FR['ds'] = 'https://www.mouser.com/datasheet/2/1113/MB85RS2MTA_DS6v0_E-3538530.pdf'
@block('FRAM_SPI_2Mb_MB85RS2MTA', 'MEMORY', '2 Mbit (256K x 8) SPI FRAM: no write delay and more than 10^13 write cycles, SOIC-8, with decoupling, pull-ups and CLK series termination', 'fram ferroelectric nonvolatile data logger spi memory MB85RS2MTA FM25V10')
def fram(n, a):
    """FRAM_SPI_2Mb_MB85RS2MTA - non-volatile memory for data that changes all the time: counters, logs, state at power loss. A write is finished as soon as the bus transfer ends.
SPEED: up to 40 MHz SPI, mode 0 or 3. No page limits and no busy time.
SUPPLY: VDD 1.7 to 3.6 V.
SECOND SOURCE: FM25V10-G (1 Mbit) fits the same pads. EEPROMs in SOIC-8 fit too, with their usual write delay.
POWER LOSS: pull CS_N up to VDD (fitted) so that nothing is written while the supply falls.
CHECK THE RATING: FRAM keeps data for 10 years at 85 C. It can lose data during reflow, so program it after assembly.
LAYOUT: 100 nF next to pin 8. Put the CLK resistor at the processor if the track is longer than 50 mm."""
    s = B(n, a, 'FRAM_'); s.main = FR; s.ic('Memory_NVRAM:MB85RS2MTAPNF', FR, 32, 22, {'1': 'CS_N', '2': 'MISO', '3': 'WP_N', '4': 'G', '5': 'MOSI', '6': 'CK', '7': 'HOLD_N', '8': '^VDD'})
    s.flow(52, 14, 112); s.dc('^VDD', ['100N', '1U'], '8'); s.pu('CS_N', at='1'); s.pu('WP_N', at='3'); s.pu('HOLD_N', at='7'); s.ser('SCLK', 'R', 'CK', r(27), '6', '2'); return s
PSR = P('APS6404L', SO8, 'AP Memory', 'APS6404L-3SQR-SN', 'Espressif', 'ESP-PSRAM64H', '64 Mbit QSPI PSRAM, 2.7-3.6 V, SOIC-8', 'https://www.apmemory.com/en/downloadFiles/0324112120mm608993')
renamed('Chinmay_Memory:APS6404L-3SQR-SN', 'Memory_RAM:APS6404L-SQRx-SN', PSR)
@block('PSRAM_QSPI_64Mb_APS6404L', 'MEMORY', '64 Mbit (8M x 8) QSPI PSRAM: extra RAM for a microcontroller on six pins, SOIC-8, with decoupling, CS pull-up and CLK series termination', 'psram qspi external ram buffer display audio APS6404L ESP-PSRAM64H')
def psram(n, a):
    """PSRAM_QSPI_64Mb_APS6404L - 8 MB of RAM on a QSPI port, for display buffers, audio and logging. For RP2350, STM32 with OCTOSPI, ESP32-S3 and others.
SUPPLY: VDD 2.7 to 3.6 V. Do not use it on a 1.8 V bus: order the APS6404L-SQR version for that.
SPEED: up to 104 MHz at 3.3 V within a page. A burst across a 1024-byte page works to 84 MHz only.
REFRESH: CS_N must not stay low for more than 8 us (4 us at high temperature). Set the controller to split long transfers.
SHARED BUS: it can share the QSPI data lines with a flash. Each chip needs its own CS_N.
LAYOUT: keep the data lines and CLK alike in length and next to a ground plane. Put the CLK resistor at the processor if you can."""
    s = B(n, a, 'PSRAM_'); s.main = PSR; s.ic('Chinmay_Memory:APS6404L-3SQR-SN', PSR, 34, 23, {'1': 'CS_N', '2': 'IO1', '3': 'IO2', '4': 'G', '5': 'IO0', '6': 'CK', '7': 'IO3', '8': '^VDD'})
    s.flow(48, 14, 112); s.dc('^VDD', ['100N', '1U'], '8'); s.pu('CS_N', at='1'); s.ser('CLK', 'R', 'CK', r(27), '6', '2'); return s
SDR = P('IS42S16160J', 'Package_SO:TSOP-II-54_22.2x10.16mm_P0.8mm', 'ISSI', 'IS42S16160J-7TLI', 'Alliance Memory', 'AS4C16M16SA-7TCN', '256 Mbit SDRAM 16M x 16, 143 MHz, 3.3 V, TSOP-II-54. Winbond W9825G6KH-6 has the same pins', 'https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf')
renamed('Chinmay_Memory:IS42S16160J-xTL', 'Memory_RAM:IS42S16400J-xT', SDR, {'36': ('A12', 'input')})
@block('SDRAM_256Mb_IS42S16160J', 'MEMORY', '256 Mbit (16M x 16, 32 MB) SDRAM for a microcontroller or FPGA with an SDRAM port, TSOP-II-54 from three makers, with decoupling and CLK series termination', 'sdram external ram 16 bit fmc display framebuffer fpga IS42S16160 W9825G6KH AS4C16M16SA')
def sdram(n, a):
    """SDRAM_256Mb_IS42S16160J - 32 MB of RAM on a 16-bit bus. For STM32 parts with an FMC, i.MX RT and FPGAs. Three makers sell this pinout.
ADDRESSING: 4 banks, 8192 rows (A0 to A12), 512 columns (A0 to A8). A10 is also the precharge-all bit.
SMALLER PARTS: 64 and 128 Mbit chips in TSOP-II-54 fit the same pads. They do not use A12.
SPEED: grade -7 runs at 143 MHz with CAS latency 3 and at 100 MHz with latency 2.
SUPPLY: VDD 3.0 to 3.6 V, up to 150 mA. One 100 nF capacitor per supply pin pair and 10 uF for the chip.
START: CKE has a pull-down so that the chip stays quiet until the processor starts its clock. Wait 200 us before the first command.
LAYOUT: put the chip within 50 mm of the processor. Keep all tracks at 50 ohm above a ground plane, data within 10 mm of CLK in length and address within 20 mm.
TWO LAYERS: this layout shows the capacitors and the breakout. A real SDRAM bus needs a board with four or more layers."""
    s = B(n, a, 'SDR_', paper='A3'); s.main = SDR; q = {'1,14,27': '^VDD', '3,9,43,49': '^VDD', '6,12,46,52': 'G', '28,41,54': 'G', '40': 'nc', '36': None, '15': 'DQML', '39': 'DQMH', '16': 'WE_N', '17': 'CAS_N', '18': 'RAS_N', '19': 'CS_N', '20': 'BA0', '21': 'BA1', '22': 'A10', '35': 'A11', '37': 'CKE', '38': 'CK'}
    for i, k in enumerate((23, 24, 25, 26, 29, 30, 31, 32, 33, 34)): q[str(k)] = f'A{i}'
    for i, k in enumerate((2, 4, 5, 7, 8, 10, 11, 13, 42, 44, 45, 47, 48, 50, 51, 53)): q[str(k)] = f'DQ{i}'
    p = s.ic('Chinmay_Memory:IS42S16160J-xTL', SDR, 36, 34, q); X, Y = p['36']; s.W((X, Y), (X + 3, Y)); s.L('SDR_A12', X + 3, Y)
    s.flow(60, 18, 150, 11); s.sec('Decoupling: one capacitor per supply pin'); s.dc('^VDD', ['100N'] * 7, ['1', '3', '9', '14', '27', '43', '49'], w=5); s.dc('^VDD', ['10U', '4U7'], '1', w=1); s.sec('Clock termination and start-up'); s.ser('CLK', 'R', 'CK', r(22), '38', '2'); s.pd('CKE', at='37'); s.pu('CS_N', at='19'); return s

# ------------------------------------------------------------------ MOTION
TMC = P('TMC2209', 'Chinmay_Footprints:VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias', 'Analog Devices', 'TMC2209-LA-T', 'Analog Devices', 'TMC2209-LA', 'Stepper driver 4.75-29 V, 2 A RMS, STEP/DIR and UART, QFN-28. One maker only: MPN2 is the tray', 'https://www.analog.com/media/en/technical-documentation/data-sheets/TMC2209_datasheet_rev1.09.pdf')
RS11 = P('0.11R', 'Resistor_SMD:R_1206_3216Metric', 'Yageo', 'RL1206FR-070R11L', 'Panasonic', 'ERJ-8RQFR11V', '0.11R 1% current sense 1206')
@block('STEP_TMC2209', 'MOTION', 'Silent stepper motor driver, 5 to 28 V, 1 A RMS per phase as set (up to 1.7 A), STEP and DIR inputs or UART control', 'stepper motor driver silent microstep TMC2209 3d printer cnc')
def step(n, a):
    """STEP_TMC2209 - drives one two-phase stepper motor quietly. Works with STEP and DIR alone, or with the UART for current, stall detection and microsteps.
CURRENT: Irms = 1.77 A x Vref / 2.5 V with the 0.11R sense resistors. The divider sets Vref to 1.41 V, which is 1.0 A RMS. Lower resistor 2.0k: 0.59 A. 3.92k: 1.0 A (fitted). 6.65k: 1.41 A.
HEAT: above 1.2 A RMS the chip needs a large ground plane and airflow.
MICROSTEPS without UART: MS2 MS1 = 00: 8, 01: 32, 10: 64, 11: 16. Both are pulled low.
UART: one wire on STEP_UART, address on MS1 and MS2 (0 to 3). From a two-wire UART connect RX directly and TX through 1k.
ENABLE: STEP_EN_N is pulled high, so the motor is free until the processor drives it low.
STANDSTILL: STEP_UART high keeps full current. Use the UART or pull it low to reduce the current at rest.
MOTOR: never unplug the motor while the driver is powered. The supply must take back energy when the motor brakes: keep the 100 uF capacitor.
LAYOUT: sense resistors straight to the ground plane, 100 nF next to VS, vias under the pad."""
    s = B(n, a, 'STEP_', paper='A3'); s.main = TMC; s.ic('Driver_Motor:TMC2209-LA', TMC, 38, 34, {'1': 'OB2', '2': 'EN_N', '3,18,29,25': 'G', '4': 'CPO', '5': 'CPI', '6': 'VCP', '7': 'G', '8': '5VOUT', '9': 'MS1', '10': 'MS2', '11': 'DIAG', '12': 'INDEX', '13': 'G', '14': 'UART', '15': '^VDD', '16': 'STEP', '17': 'VREF', '19': 'DIR', '20': 'G', '21': 'OA2', '22,28': '^VM', '23': 'BRA', '24': 'OA1', '26': 'OB1', '27': 'BRB'})
    s.flow(62, 18, 150, 11); s.sec('Supply and charge pump'); s.dc('^VM', ['100N', '100N'], ['22', '28'], w=6); s.dc('^VM', [E100], '22', w=1); s.dc('^VDD', ['100N'], '15'); s.v2('^VM', 'C', c('100N'), 'VCP', '6', '2', w=3); s.sh('5VOUT', '4U7', '8'); s.ser('CPO', 'C', 'CPI', c('22N'), '4', w=4)
    s.sec('Current setting and sense resistors'); s.v2('BRA', 'R', RS11, 'G', '23', '1', w=4); s.v2('BRB', 'R', RS11, 'G', '27', '1', w=4); s.div('5VOUT', 10e3, 'VREF', 3920, cap='10N', at='17')
    s.nl(-1); s.sec('Defaults at power-up'); s.pu('EN_N', at='2'); s.pu('UART', at='14'); s.pd('MS1', at='9'); s.pd('MS2', at='10'); return s
BL_ = P('DRV8313', 'Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP3.4x9.5mm_ThermalVias', TI, 'DRV8313PWPR', TI, 'DRV8313PWP', 'Three half bridges 8-60 V, 2.5 A peak, HTSSOP-28. One maker only: MPN2 is the tube', ti('drv8313'))
custom('Chinmay_MOTION', sx.SymDef('DRV8313PWP', 'U', 'DRV8313', BL_['fp'], BL_['ds'], BL_['desc'], [('', [('26', 'EN1', 'in'), ('27', 'IN1', 'in'), ('24', 'EN2', 'in'), ('25', 'IN2', 'in'), ('22', 'EN3', 'in'), ('23', 'IN3', 'in'), None, ('17', '~{SLEEP}', 'in'), ('16', '~{RESET}', 'in'), ('18', '~{FAULT}', 'oc'), None, ('12', 'COMPP', 'in'), ('13', 'COMPN', 'in'), ('19', '~{COMPO}', 'oc'), ('21', 'NC', 'nc'), ('15', 'V3P3', 'pout')],
    [('4', 'VM', 'pwr'), ('11', 'VM', 'pwr'), ('3', 'VCP', 'pas'), ('2', 'CPH', 'pas'), ('1', 'CPL', 'pas'), None, ('5', 'OUT1', 'out'), ('8', 'OUT2', 'out'), ('9', 'OUT3', 'out'), None, ('6', 'PGND1', 'pas'), ('7', 'PGND2', 'pas'), ('10', 'PGND3', 'pas'), None, ('14', 'GND', 'pwr'), ('20', 'GND', 'pwr'), ('28', 'GND', 'pwr'), ('29', 'PAD', 'pwr')])]))
RS1 = P('0.1R 1W', 'Resistor_SMD:R_2512_6332Metric', 'Yageo', 'RL2512FK-070R1L', 'Panasonic', 'ERJ-1TRSFR10U', '0.1R 1% 1 W current sense 2512')
@block('BLDC_DRV8313', 'MOTION', 'Three half bridges for a brushless motor, gimbal motor or solenoids, 8 to 60 V, 2.5 A peak, with current sense and overcurrent flag', 'bldc brushless gimbal foc motor driver three phase half bridge DRV8313')
def bldc(n, a):
    """BLDC_DRV8313 - three half bridges with their own MOSFETs. For small brushless and gimbal motors with field-oriented control, or up to three solenoids.
CONTROL: PWM on BL_IN1 to BL_IN3 and high on BL_EN1 to BL_EN3 for three-PWM control. For six-step control use the EN pins to float a phase. The chip adds its own dead time.
CURRENT: 2.5 A peak and about 1.75 A RMS per phase with a good ground plane.
SENSE: all three phases return through one 0.1R resistor: 0.1 V per amp on BL_ISENSE. Filter it at the ADC and sample in the middle of the PWM.
LIMIT: BL_OC_N goes low above 2.5 A (the 100k and 8.25k divider sets 0.25 V). Use it as a timer break input. It does not stop the chip by itself.
SUPPLY: VM 8 to 60 V as rated by the chip. The fitted electrolytic capacitor is 50 V: use VM up to 40 V, or fit an 80 V part.
SLEEP: SLEEP and RESET are pulled up to VDD. Drive BL_SLEEP_N low for sleep: VM then draws 500 uA typical, 800 uA max at 24 V. BL_FAULT_N is open drain.
LAYOUT: capacitors at both VM pins, wide tracks to the motor, many vias under the pad, sense resistor close to the chip."""
    s = B(n, a, 'BL_', paper='A3'); s.main = BL_; s.ic('Chinmay_MOTION:DRV8313PWP', BL_, 38, 34, {'26': 'EN1', '27': 'IN1', '24': 'EN2', '25': 'IN2', '22': 'EN3', '23': 'IN3', '17': 'SLEEP_N', '16': 'RESET_N', '18': 'FAULT_N', '12': 'ISENSE', '13': 'ILIM', '19': 'OC_N', '21': 'nc', '15': 'V3P3', '4,11': '^VM', '3': 'VCP', '2': 'CPH', '1': 'CPL', '5': 'OUT1', '8': 'OUT2', '9': 'OUT3', '6,7,10': 'ISENSE', '14,20,28,29': 'G'})
    s.flow(62, 18, 150, 11); s.sec('Supply and charge pump'); s.dc('^VM', ['100NH', '100NH'], ['4', '11'], w=5); s.dc('^VM', [E100], '4', w=1); s.v2('^VM', 'C', c('100N'), 'VCP', '3', '2', w=3); s.ser('CPH', 'C', 'CPL', c('10NH'), '2', w=4); s.sh('V3P3', '470N', '15')
    s.sec('Current sense and limit'); s.v2('ISENSE', 'R', RS1, 'G', '7', '1', w=3); s.div('V3P3', 100e3, 'ILIM', 8250, cap='10N', at='13'); s.nl(-1); s.sec('Pull-ups'); s.pu('SLEEP_N', at='17'); s.pu('RESET_N', at='16'); s.pu('FAULT_N', at='18'); s.pu('OC_N', at='19'); return s
IMU = P('LSM6DSO', 'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y', 'STMicroelectronics', 'LSM6DSOTR', 'STMicroelectronics', 'ISM330DHCXTR', '6-axis accelerometer and gyroscope, I2C and SPI, LGA-14. MPN2 is the industrial version with the same pins', 'https://www.st.com/resource/en/datasheet/lsm6dso.pdf')
renamed('Chinmay_MOTION:LSM6DSO', 'Sensor_Motion:ISM330DHCX', IMU)
@block('IMU_LSM6DSO', 'MOTION', '6-axis motion sensor (accelerometer and gyroscope) on I2C or SPI, with two interrupt outputs', 'imu accelerometer gyroscope motion tilt vibration LSM6DSO ISM330DHCX')
def imu(n, a):
    """IMU_LSM6DSO - acceleration up to 16 g and rotation up to 2000 degrees per second. The industrial ISM330DHCX fits the same pads and runs to 105 C.
I2C: as fitted. IMU_CS is pulled high. Address 0x6A, or 0x6B with IMU_SDO high.
SPI: connect IMU_CS, IMU_SCL (clock), IMU_SDA (data in) and IMU_SDO (data out). Up to 10 MHz, mode 3 or 0. Do not fit the I2C pull-ups.
SUPPLY: VDD 1.71 to 3.6 V.
SENSOR HUB: pins 2 and 3 are tied to GND because no second sensor is connected. Pins 10 and 11 stay open.
INTERRUPTS: IMU_INT1 and IMU_INT2 are push-pull. INT1 must not be pulled high at power-up.
AXES: X, Y and Z are printed in the datasheet relative to pin 1. Note the direction in your firmware.
LAYOUT: place it near a mounting point and away from heat, board edges and connectors. No tracks or vias under the package on the top layer."""
    s = B(n, a, 'IMU_'); s.main = IMU; s.ic('Chinmay_MOTION:LSM6DSO', IMU, 34, 24, {'1': 'SDO', '2': 'G', '3': 'G', '4': 'INT1', '5': '^VDD', '6,7': 'G', '8': '^VDD', '9': 'INT2', '10': 'nc', '11': 'nc', '12': 'CS', '13': 'SCL', '14': 'SDA'})
    s.flow(56, 14, 112); s.dc('^VDD', ['100N', '100N', '1U'], ['8', '5', '8']); s.pu('CS', at='12'); s.pd('SDO', at='1'); s.nl(); i2c(s, ('14', '13')); return s
ENC = P('AS5600', SO8, 'ams OSRAM', 'AS5600-ASOM', 'ams OSRAM', 'AS5600-ASOT', 'Contactless 12-bit magnetic angle sensor, SOIC-8. One maker only: MPN2 is the other reel size', 'https://look.ams-osram.com/m/7059eac7531a86fd/original/AS5600-DS000365.pdf')
custom('Chinmay_MOTION', sx.SymDef('AS5600', 'U', 'AS5600', SO8, ENC['ds'], ENC['desc'], [('', [('1', 'VDD5V', 'pwr'), ('2', 'VDD3V3', 'pwr'), None, ('8', 'DIR', 'in'), ('4', 'GND', 'pwr')], [('6', 'SDA', 'io'), ('7', 'SCL', 'in'), None, ('3', 'OUT', 'out'), ('5', 'PGO', 'in')])], min_w=15.24))
@block('ENC_AS5600', 'MOTION', 'Magnetic angle sensor, 12 bit over one turn, I2C and analog or PWM output, for motor shafts and knobs', 'encoder magnetic angle position hall AS5600 motor feedback knob')
def enc(n, a):
    """ENC_AS5600 - measures the angle of a magnet above the chip without contact. 4096 steps per turn. Pairs with the stepper and brushless motor blocks.
MAGNET: 6 mm disc, 2.5 mm thick, magnetised across the diameter, 0.5 to 3 mm above the package and centred within 0.25 mm of the chip centre.
SUPPLY: VDD 3.0 to 3.6 V on both supply pins, 6.5 mA. For a 5 V system, separate the pins: 5 V on pin 1 and 1 uF on pin 2.
I2C: address 0x36, fixed. For two sensors use a second bus or an I2C switch. The pull-ups are not fitted.
OUTPUT: ENC_OUT gives 0 to VDD over one turn, or PWM, as set in a register.
DIRECTION: ENC_DIR low counts up clockwise, seen from above.
SPEED: the filter delays the angle by up to 2.2 ms in the slowest setting. For fast motor control use the fast filter or an SPI encoder.
LAYOUT: the space around the chip is free of parts so that the magnet and its holder fit. Keep motor currents 10 mm away."""
    s = B(n, a, 'ENC_'); s.main = ENC; s.ic('Chinmay_MOTION:AS5600', ENC, 34, 22, {'1': '^VDD', '2': '^VDD', '8': 'DIR', '4': 'G', '6': 'SDA', '7': 'SCL', '3': 'OUT', '5': 'nc'})
    s.flow(52, 14, 112); s.dc('^VDD', ['100N', '1U'], '2'); s.pd('DIR', at='8'); i2c(s, ('6', '7')); return s

# ------------------------------------------------------------------ SENSOR
R10K = r01(10e3)
@block('SENS_NTC_4CH', 'SENSOR', 'Four thermistor inputs for 10k NTC sensors with precision pull-ups and RC filters, for any ADC', 'ntc thermistor temperature input adc multi channel')
def ntc(n, a):
    """SENS_NTC_4CH - reads four 10k NTC thermistors, for motors, batteries, heat sinks and water. Connect each sensor from NTC_Tx to GND.
MEASURE: ratio = Vout / VDDA = R / (R + 10k). Supply the ADC reference from VDDA too: then the supply voltage cancels.
RANGE with a B = 3435 to 3950 sensor: -30 to 110 C with a 12-bit ADC. At 25 C the output is half of VDDA. For 100 to 200 C use 1k pull-ups.
ACCURACY: the 0.1 % pull-up adds under 0.03 C. The sensor (1 %) and self-heating (0.3 mW at 3.3 V) are larger.
FAULTS: an open sensor reads VDDA, a short circuit reads 0.
FILTER: 1k and 100 nF give 1.6 kHz at the ADC and protect it. Long cables: add an ESD diode at the connector.
LAYOUT: put the 100 nF capacitors at the ADC. Keep the sensor tracks away from switching nodes."""
    s = B(n, a, 'NTC_', vdd='VDDA'); s.main = R10K; s.f = [12, 12, 12, 112, 12]
    for i in range(1, 5):
        x, y = 22 + 46 * ((i - 1) % 2), 17 + 13 * ((i - 1) // 2); s.PW(x + 4, y); s.V('R', R10K, x + 4, y); s.end(f'T{i}', x, y + 3.5, 'l'); s.W((x, y + 3.5), (x + 10, y + 3.5)); s.W((x + 4, y + 3), (x + 4, y + 3.5)); s.H('R', r(1000), x + 10, y + 3.5); s.pairs.append((s.last, '1', f'R{2 * i - 1}', '2', 2)); s.W((x + 13, y + 3.5), (x + 22, y + 3.5)); s.cg(c('100N'), x + 16, y + 3.5); s.pairs.append((s.last, '1', f'R{2 * i}', '2', 3)); s.end(f'OUT{i}', x + 22, y + 3.5, 'r')
    return s
NAU = P('NAU7802', SO16, 'Nuvoton', 'NAU7802SGI', 'Nuvoton', 'NAU7802SGI TR', '24-bit bridge ADC with gain and excitation regulator, I2C, SOIC-16. One maker only: MPN2 is the reel', 'https://www.nuvoton.com/resource-files/NAU7802%20Data%20Sheet%20V1.7.pdf')
custom('Chinmay_SENSOR', sx.SymDef('NAU7802SGI', 'U', 'NAU7802', SO16, NAU['ds'], NAU['desc'], [('', [('1', 'REFP', 'in'), ('3', 'VIN1P', 'in'), ('2', 'VIN1N', 'in'), ('5', 'VIN2P', 'in'), ('4', 'VIN2N', 'in'), ('7', 'REFN', 'in'), None, ('6', 'VBG', 'pas')], [('16', 'AVDD', 'pout'), ('15', 'DVDD', 'pwr'), ('14', 'SDIO', 'io'), ('13', 'SCLK', 'in'), ('12', 'DRDY', 'out'), ('10', 'XIN', 'pas'), ('11', 'XOUT', 'pas'), ('8', 'AVSS', 'pwr'), ('9', 'DVSS', 'pwr')])], min_w=15.24))
@block('LOADCELL_NAU7802', 'SENSOR', 'Load cell input: 24-bit ADC with gain 128 and its own excitation supply on I2C, for scales and force sensors', 'load cell scale strain gauge bridge weight force NAU7802 HX711')
def cell(n, a):
    """LOADCELL_NAU7802 - connects one four-wire load cell or strain gauge bridge. The chip makes the excitation, amplifies by up to 128 and converts at 10 to 320 samples per second.
WIRING: LC_EXC and GND supply the bridge. LC_SP and LC_SN are the signal wires. Swap them if the weight reads negative.
EXCITATION: LC_EXC comes from the regulator in the chip. Set it to 3.0 V in firmware when VDD is 3.3 V. It gives 10 mA: enough for one 350 ohm cell (8.6 mA).
RATIO: the reference pins use the same LC_EXC, so the excitation cancels.
CHANNEL 2 is not used. The 330 pF capacitor there filters the amplifier: switch it on in the PGA_CAP register.
I2C: address 0x2A, fixed. LC_DRDY goes high when a result is ready. The pull-ups are not fitted.
CLOCK: the internal oscillator is used. XIN and XOUT stay open.
WHY NOT HX711: this part is on I2C and brings its own excitation regulator.
LAYOUT: route LC_SP and LC_SN as a pair, filter parts next to the chip."""
    s = B(n, a, 'LC_', paper='A3'); s.main = NAU; s.ic('Chinmay_SENSOR:NAU7802SGI', NAU, 36, 26, {'1': 'EXC', '3': 'INP', '2': 'INN', '5': 'PGA_P', '4': 'PGA_N', '7': 'G', '6': 'VBG', '16': 'EXC', '15': '^VDD', '14': 'SDA', '13': 'SCL', '12': 'DRDY', '10': 'nc', '11': 'nc', '8': 'G', '9': 'G'})
    s.flow(58, 14, 150); s.dc('^VDD', ['100N', '1U'], '15'); s.sh('EXC', '100N', '16', w=4); s.sh('EXC', '4U7', '16', w=2); s.sh('VBG', '100N', '6', w=4); s.nl(1)
    s.ser('SP', 'R', 'INP', r(100), '3', '2'); s.ser('SN', 'R', 'INN', r(100), '2', '2'); s.ser('INP', 'C', 'INN', c('100N'), '3', w=3); s.ser('PGA_P', 'C', 'PGA_N', c('330P'), '5', w=3); i2c(s, ('14', '13')); return s
TOF = P('VL53L1X', 'Sensor_Distance:ST_VL53L1x', 'STMicroelectronics', 'VL53L1CXV0FY/1', 'STMicroelectronics', 'VL53L4CDV0DH/1', 'Laser distance sensor to 4 m, I2C, 12-pin module. MPN2 has the same pins and measures to 1.3 m', 'https://www.st.com/resource/en/datasheet/vl53l1x.pdf')
@block('TOF_VL53L1X', 'SENSOR', 'Laser distance sensor up to 4 m on I2C, with interrupt and shutdown', 'distance tof lidar proximity range presence VL53L1X VL53L4CD')
def tof(n, a):
    """TOF_VL53L1X - measures distance up to 4 m in the dark and about 0.7 to 1.3 m in bright light. The laser is class 1, safe for the eyes.
SUPPLY: VDD 2.6 to 3.5 V, 40 mA peak while it measures. All signals are at VDD level.
I2C: address 0x29 (0x52 with the write bit), up to 400 kHz. The address can change after power-up: hold the other sensors in shutdown with TOF_XSHUT.
SIGNALS: TOF_XSHUT low is off. TOF_INT_N goes low when a result is ready. Both have 10k pull-ups. The I2C pull-ups are not fitted.
OTHER SENSORS: VL53L4CD (1 mm to 1.3 m) and VL53L4CX (to 6 m) fit the same pads.
WINDOW: remove the protective film after assembly. A cover glass needs an air gap below 1 mm or a light barrier.
LAYOUT: put it at the board edge. No tall parts within 5 mm in front of the windows."""
    s = B(n, a, 'TOF_'); s.main = TOF; s.ic('Sensor_Distance:VL53L1CXV0FY1', TOF, 34, 24, {'1,11': '^VDD', '2,3,4,6,12': 'G', '5': 'XSHUT', '7': 'INT_N', '8': 'nc', '9': 'SDA', '10': 'SCL'})
    s.flow(54, 14, 112); s.dc('^VDD', ['100N', '4U7'], ['11', '1']); s.pu('XSHUT', at='5'); s.pu('INT_N', at='7'); i2c(s, ('9', '10')); return s
MUX = P('74HC4051', SO16, 'Nexperia', '74HC4051D,653', TI, 'CD74HC4051M96', '8-channel analog multiplexer 2-10 V, SOIC-16. Same pinout from many makers', 'https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf')
@block('MUX_74HC4051', 'SENSOR', 'Eight analog or digital signals on one pin: 8-channel multiplexer, SOIC-16 from many makers', 'analog multiplexer 8 channel adc expander 74HC4051 CD4051')
def mux(n, a):
    """MUX_74HC4051 - connects one of eight signals to MUX_COM. Use it to give one ADC pin eight inputs. It works in both directions.
RANGE: signals must stay between VEE and VDD. VDD 2 to 6 V. VEE is tied to GND by the 0R link.
NEGATIVE SIGNALS: remove the link and put a negative supply on MUX_VEE, for example from NEG_LMC7660. VDD to VEE must stay below 10 V.
RESISTANCE: about 80 ohm at 4.5 V and more at 3.3 V. Drive a high-impedance ADC. Wait 5 time constants after a change of channel.
SELECT: MUX_S2, S1, S0 choose the channel as a binary number. MUX_EN_N low connects, high disconnects all. It is pulled low.
LOGIC LEVEL: with VDD at 5 V a 3.3 V output is not a safe high level. Use the 74HCT4051 then.
UNUSED INPUTS: tie them to GND so that they do not disturb their neighbours.
LAYOUT: put it next to the ADC and keep MUX_COM short."""
    s = B(n, a, 'MUX_'); s.main = MUX; q = {'3': 'COM', '6': 'EN_N', '7': 'VEE', '8': 'G', '9': 'S2', '10': 'S1', '11': 'S0', '16': '^VDD'}; q.update({str(k): f'A{i}' for i, k in enumerate((13, 14, 15, 12, 1, 5, 2, 4))})
    q['7'] = None; p = s.ic('74xx:74HC4051', MUX, 34, 24, q); X, Y = p['7']; s.W((X, Y), (X, Y + 1), (X + 3, Y + 1)); s.L('MUX_VEE', X + 3, Y + 1)
    s.flow(52, 14, 112); s.dc('^VDD', ['100N', '1U'], '16'); s.pd('EN_N', at='6'); s.sh('VEE', '100N', '7'); s.pd('VEE', 0, at='7'); return s

# ------------------------------------------------------------------ UI
PCA = P('PCA9685', 'Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm', NXP, 'PCA9685PW,118', NXP, 'PCA9685PW,112', '16-channel 12-bit PWM driver, I2C, TSSOP-28. One maker only: MPN2 is the tube', 'https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf')
RN = P('4x 220R', 'Resistor_SMD:R_Array_Convex_4x0603', 'Yageo', 'YC164-JR-07220RL', 'Bourns', 'CAY16-221J4LF', 'Four isolated 220R resistors in a 1206 array')
@block('LED_PCA9685', 'UI', '16 PWM outputs with 12-bit resolution on I2C, for LEDs, servos and MOSFET gates', 'led driver pwm 16 channel servo i2c PCA9685 rgb')
def pca(n, a):
    """LED_PCA9685 - sixteen PWM outputs from two I2C pins. Each output has its own on and off time in 4096 steps. The frequency is common, 24 to 1526 Hz.
LEDS: as fitted, connect each LED from VDD_LED to an output through its 220R: about 6 mA at 3.3 V and 14 mA at 5 V. An output sinks 25 mA and sources 10 mA.
SERVOS: set 50 Hz and use the same outputs as signals. Give the servos their own 5 V supply.
MOSFETS: put 100 pF to 1 nF from gate to source next to the MOSFET. With 220R it gives the gate RC filter of this library.
SUPPLY: VDD 2.3 to 5.5 V. The logic level follows VDD.
ADDRESS: 0x40 with all links to GND. For A0, A1 or A2 high remove the 0R and fit the 10k. This gives eight boards on one bus. The chip also answers to 0x70 (all call).
OUTPUT ENABLE: PWM_OE_N low switches the outputs on. It is pulled low. The outputs are off after power-up.
LAYOUT: 100 nF next to pin 28. The resistor arrays sit next to the outputs."""
    s = B(n, a, 'PWM_', paper='A3'); s.main = PCA; q = {'1': 'AD0', '2': 'AD1', '3': 'AD2', '4,5,24': 'G', '14': 'G', '23': 'OE_N', '25': 'G', '26': 'SCL', '27': 'SDA', '28': '^VDD'}
    L = [6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22]; q.update({str(k): f'Q{i}' for i, k in enumerate(L)}); s.ic('Driver_LED:PCA9685PW', PCA, 34, 32, q); u = s.icref
    s.flow(58, 18, 150, 11); s.sec('Supply, address links and defaults'); s.dc('^VDD', ['100N', '10U'], '28'); s.strap('AD0', '1'); s.strap('AD1', '2'); s.strap('AD2', '3'); s.pd('OE_N', at='23'); i2c(s, ('27', '26')); s.sec('Output resistors')
    for g in range(4):
        x, y = s.cell(22); x += 7; y += 3; p = s.sym('Device:R_Pack04', 'RN', x + 3, y + 2, RN, a=90, ra=(x + 3, y - 1.6, 90, None), va=(x + 3, y + 5.2, 90, None)); rf = s.last
        for i in range(4):
            aa, bb = p[str(i + 1)], p[str(8 - i)]; lo, hi = sorted((aa, bb)); s.W(lo, (lo[0] - 1, lo[1])); s.end(f'Q{4 * g + i}', lo[0] - 1, lo[1], 'l'); s.W(hi, (hi[0] + 1, hi[1])); s.end(f'CH{4 * g + i}', hi[0] + 1, hi[1], 'r'); s.pairs.append((rf, str(i + 1) if aa == lo else str(8 - i), u, str(L[4 * g + i]), 1.5))
    return s
AL = P('AL8860', 'Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.5x1.8mm', DIO, 'AL8860MP-13', DIO, 'AL8860QMP-13', '40 V 1.5 A buck LED driver, MSOP-8 with pad. One maker only: MPN2 is the automotive version', 'https://www.diodes.com/assets/Datasheets/AL8860.pdf')
RS15 = P('0.15R', 'Resistor_SMD:R_1206_3216Metric', 'Yageo', 'RL1206FR-070R15L', 'Panasonic', 'ERJ-8RQFR15V', '0.15R 1% current sense 1206')
L47 = P('47uH', 'Chinmay_Footprints:L_Bourns_SRN8040TA', 'Bourns', 'SRN8040TA-470M', 'Taiyo Yuden', 'NRS8040T470MJGJ', '47uH semi-shielded inductor 8 x 8 x 4 mm, over 1.5 A')
@block('LED_AL8860', 'UI', 'Constant-current driver for power LEDs, 5 to 36 V in, 0.67 A as set (up to 1 A), with analog or PWM dimming', 'led driver constant current high power lighting dimming AL8860 buck')
def al(n, a):
    """LED_AL8860 - drives a string of power LEDs at a constant current. For 1 W and 3 W LEDs, lighting, indicators and illumination for cameras.
CURRENT: I = 0.1 V / R1. 0.3R: 0.33 A. 0.15R: 0.67 A (fitted). 0.1R: 1 A.
STRING: connect the LEDs from LED_A to LED_K. The sum of their voltages must be 2 V or more below VLED. Three white LEDs need about 12 V.
SUPPLY: VLED 5 to 36 V. Never connect or remove the LEDs while the supply is on.
DIMMING: LED_CTRL open is full current. PWM below 500 Hz: low (under 0.2 V) is off. An analog voltage from 0.3 to 2.5 V sets 12 to 100 %.
CONTROL LEVEL: LED_CTRL takes 3.3 V logic. The 1k resistor and 10 nF capacitor keep noise out.
RIPPLE: the 1 uF capacitor across the LEDs reduces the current ripple to a few percent. Remove it for PWM dimming with short pulses.
HEAT: mount power LEDs on a metal board. The driver itself loses about 0.5 W.
LAYOUT: small loop of the input capacitor, D1 and SW. R1 next to pins 1 and 8."""
    s = B(n, a, 'LED_', vdd='VLED'); s.main = AL; p = s.ic('Driver_LED:AL8860MP', AL, 34, 23, {'1': None, '2,3,9': 'G', '4': 'CT', '5,6': None, '7': 'nc', '8': '^VLED'})
    u = s.icref; s.W(p['1'], (39.5, 22), (39.5, 17), (56, 17)); s.L('LED_A', 56, 17); s.W(p['5'], (46, 24)); s.L('LED_SW', 42.5, 24); s.H('L', L47, 46, 24); s.pin('1', '5', 3); s.W((49, 24), (56, 24)); s.L('LED_K', 56, 24)
    s.PW(42, 12, 'VLED'); s.dio(42, 12, SS6, 270); s.pin('2', '5', 4); s.W((42, 15), (42, 24)); s.PW(47, 12, 'VLED'); s.V('R', RS15, 47, 12); s.pin('2', '1', 4); s.W((47, 15), (47, 17)); s.W((53, 17), (53, 19)); s.V('C', c('1UH'), 53, 19); s.W((53, 22), (53, 24))
    s.flow(66, 14, 114); s.dc('^VLED', ['10UH', '100N'], '8', w=5); s.ser('CTRL', 'R', 'CT', r(1000), '4', '2'); s.sh('CT', '10N', '4'); return s
MIC = P('ICS-43434', 'Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm', 'TDK InvenSense', 'ICS-43434', 'Syntiant (Knowles)', 'SPH0645LM4H-1', 'I2S MEMS microphone, bottom port, 3.5 x 2.65 mm. MPN2 has the same pin order; compare its land drawing first', 'https://invensense.tdk.com/wp-content/uploads/2016/02/DS-000069-ICS-43434-v1.2.pdf')
@block('MIC_ICS43434', 'UI', 'Digital microphone with I2S output, no codec needed, two on one bus for stereo', 'microphone mems i2s audio voice ICS-43434 SPH0645')
def mic(n, a):
    """MIC_ICS43434 - microphone that sends 24-bit audio straight into an I2S port. Use two blocks on the same three wires for stereo.
CHANNEL: MIC_LR low is the left channel (fitted). For the second microphone remove the 0R and fit the 10k.
CLOCK: SCK is 64 times the sample rate: 3.072 MHz for 48 kHz. It runs from 23 to 51.6 kHz.
SUPPLY: VDD 1.65 to 3.63 V, 0.5 mA. The signals are at VDD level.
DATA: the 100k resistor holds MIC_SD low while no microphone drives it. Fit one for the bus.
SOUND PORT: the hole is in the bottom of the chip and the board. Keep it open: no paste, no coating and no washing. The case needs a matching hole and a soft gasket.
PLACE: far from fans, speakers and switching inductors.
LAYOUT: 100 nF next to the supply pin. Keep the ring around the sound hole on GND without gaps."""
    s = B(n, a, 'MIC_'); s.main = MIC; s.ic('Sensor_Audio:ICS-43434', MIC, 34, 22, {'1': 'WS', '2': 'LR', '3': 'G', '4': 'SCK', '5': '^VDD', '6': 'SD'}); s.flow(52, 14, 112); s.dc('^VDD', ['100N', '1U'], '5'); s.strap('LR', '2'); s.pd('SD', 100e3, at='6'); return s
HAP = P('DRV2605L', 'Package_SO:TSSOP-10_3x3mm_P0.5mm', TI, 'DRV2605LDGSR', TI, 'DRV2605LDGST', 'Haptic driver for ERM and LRA motors with effect library, I2C, VSSOP-10. One maker only: MPN2 is the small reel', ti('drv2605l'))
@block('HAPTIC_DRV2605L', 'UI', 'Vibration motor driver with 123 built-in effects on I2C, for ERM and LRA motors', 'haptic vibration motor erm lra feedback DRV2605L')
def hap(n, a):
    """HAPTIC_DRV2605L - drives a small vibration motor with ready-made clicks, buzzes and ramps. Works with ERM (rotating) and LRA (linear) motors.
MOTOR: connect it to HAP_OUTP and HAP_OUTN. Do not ground either wire. Load 8 ohm or more, up to 250 mA.
SUPPLY: VDD 2 to 5.2 V. The motor takes its current from here: allow 150 to 250 mA.
START: run the auto-calibration once for each motor type and store the result in the processor.
TRIGGER: HAP_TRIG can start an effect, or take a PWM or audio signal. It is pulled low when it is not used.
ENABLE: HAP_EN is pulled high. Drive it low for the lowest standby current.
I2C: address 0x5A, fixed. The pull-ups are not fitted.
LAYOUT: 1 uF next to pin 10 and 1 uF next to pin 1. Motor tracks 0.3 mm or wider."""
    s = B(n, a, 'HAP_'); s.main = HAP; s.ic('Driver:DRV2605LDGS', HAP, 34, 22, {'1': 'REG', '2': 'SCL', '3': 'SDA', '4': 'TRIG', '5': 'EN', '6,10': '^VDD', '7': 'OUTP', '8': 'G', '9': 'OUTN'})
    s.flow(54, 14, 112); s.dc('^VDD', ['1U', '10U'], '10'); s.sh('REG', '1U', '1'); s.pd('TRIG', 100e3, at='4'); s.pu('EN', at='5'); i2c(s, ('3', '2')); return s
if __name__ == '__main__':
    N = sys.argv[3:]; emit({k: v for k, v in BL.items() if not N or k in N}, sys.argv[1], sys.argv[2])
