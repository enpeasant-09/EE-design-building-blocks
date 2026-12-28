"""Chinmay_RENEW design blocks: renewable sources beyond solar, built from parts that several makers sell (KiCad 10).
Run: python3 renew_blocks.py <kicad symbols dir> <repo root> [twin dir]     (see solar_blocks.py)"""
import os, re, json
import solar_blocks as S
from solar_blocks import Block, P, C, R0603, cap, res, w, ROOT, TWIN

def stock(lib_id):
    """flattened stock symbol; a derived symbol gets its parent's drawing and its own fields"""
    if lib_id == 'Chinmay_RENEW:GateDrive_Opto_3120': return opto3120()
    lib, name = lib_id.split(':'); b = S._raw(lib, name)
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        base = m[1]; src = b; kid = dict(re.findall(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', b))
        b = S._raw(lib, base); assert '(extends' not in b, base
        b = b.replace(f'(symbol "{base}', f'(symbol "{name}')
        b = re.sub(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', lambda k: f'(property "{k[1]}" "{kid.get(k[1], k[2])}"', b)
        for k in kid:                                   # fields only the derived symbol has
            if f'(property "{k}"' not in b:
                i = src.index(f'\n\t\t(property "{k}"'); j = src.index('\n\t\t)', i) + 4; h = b.index('\n\t\t(symbol "'); b = b[:h] + src[i:j] + b[h:]
    return b.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
S.stock = stock
def opto3120(q='Chinmay_RENEW:'):
    """stock HCPL-3120 drawing; VEE is a supply input and the second output pin is passive, so the usual hook-up passes ERC"""
    b = S._raw('Driver_FET', 'HCPL-3120')
    for num, old, new in (('5', 'power_out', 'power_in'), ('7', 'output', 'passive')):
        j = b.index(f'(number "{num}"'); i = b.rindex(f'(pin {old} ', 0, j); b = b[:i] + f'(pin {new} ' + b[i + len(f'(pin {old} '):]
    b = b.replace('"HCPL-3120_', '"GateDrive_Opto_3120_').replace('(symbol "HCPL-3120"', f'(symbol "{q}GateDrive_Opto_3120"')
    return re.sub(r'(\(property "Value" )"[^"]*"', r'\1"GateDrive_Opto_3120"', b)

SOT23 = 'Package_TO_SOT_SMD:SOT-23'
C.CAPS.setdefault('CAP-0603-470P-100V-C0G', ('470pF', '0603C', 'Murata', 'GRM1885C2A471JA01D', 'Samsung', 'CL10C471JC8NNNC', '470pF 100V C0G 0603'))
C.CAPS.setdefault('CAP-0603-100P-50V-C0G', ('100pF', '0603C', 'Murata', 'GRM1885C1H101JA01D', 'Samsung', 'CL10C101JB8NNNC', '100pF 50V C0G 0603'))
C.CAPS.setdefault('CAP-0603-47N-50V-X7R', ('47nF', '0603C', 'Murata', 'GRM188R71H473KA61D', 'Samsung', 'CL10B473KB8NNNC', '47nF 50V X7R 0603'))
PARTS = {
 'PFET60': P('P-FET 60V 20m', 'Package_TO_SOT_SMD:TO-252-2', 'Vishay', 'SUD50P06-15L-E3', 'onsemi', 'NVD5117PLT4G-VF01',
             'P-MOSFET -60V, 20 to 22 mOhm max at -4.5 V, DPAK. Diodes DMPH6023SK3-13 also fits, with 40 mOhm and twice the heat', ds='https://www.vishay.com/docs/72250/sud50p06.pdf'),
 'BC857BS': P('BC857BS', 'Package_TO_SOT_SMD:SOT-363_SC-70-6', 'Nexperia', 'BC857BS,115', 'onsemi', 'BC857BDW1T1G', 'Dual PNP 45V 100mA, SOT-363. Diodes BC857BS-7-F also listed',
              ds='https://assets.nexperia.com/documents/data-sheet/BC857BS.pdf'),
 'D4148': P('1N4148WS', 'Diode_SMD:D_SOD-323', 'Diodes Inc', '1N4148WS-7-F', 'Vishay', '1N4148WS-E3-08', '75V 150mA switching diode SOD-323, sold by many makers. Fit both from one reel'),
 'ZG12': P('12V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C12S-7-F', 'onsemi', 'MM3Z12VT1G', '12V zener SOD-323, gate clamp'),
 'TVS33': S.PARTS['TVS33'],
 'BAV199': P('BAV199', SOT23, 'Nexperia', 'BAV199,215', 'onsemi', 'BAV199LT1G', 'Dual series diode 70V, 5 nA leakage, SOT-23', ds='https://www.nexperia.com/product/BAV199'),
 'BAV99': P('BAV99', SOT23, 'Nexperia', 'BAV99,215', 'onsemi', 'BAV99LT1G', 'Dual series diode 70 to 100V, 200 mA, SOT-23'),
 'BC857': P('BC857B', SOT23, 'Nexperia', 'BC857B,215', 'onsemi', 'BC857BLT1G', 'PNP 45V 100mA SOT-23'),
 'BC847': P('BC847B', SOT23, 'Nexperia', 'BC847B,215', 'onsemi', 'BC847BLT1G', 'NPN 45V 100mA SOT-23'),
 'BC817': P('BC817-40', SOT23, 'Nexperia', 'BC817-40,215', 'onsemi', 'BC817-40LT1G', 'NPN 45V 500mA SOT-23'),
 'BC807': P('BC807-40', SOT23, 'Nexperia', 'BC807-40,215', 'onsemi', 'BC807-40LT1G', 'PNP 45V 500mA SOT-23'),
 'BSS84': P('BSS84', SOT23, 'onsemi', 'BSS84LT1G', 'Nexperia', 'BSS84,215', 'P-MOSFET -50V 130mA SOT-23'),
 'ZS16': P('16V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C16S-7-F', 'Nexperia', 'BZX384-C16,115', '16V zener SOD-323, store clamp'),
 'ZS9': P('9.1V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C9V1S-7-F', 'Nexperia', 'BZX384-C9V1,115', '9.1V zener SOD-323, start threshold'),
 'L1M': P('1mH', 'Chinmay_Footprints:L_1mH_7.3x7.3mm_SRR0745HA_WE-PD-7345', 'Bourns', 'SRR0745HA-102M', 'Wurth Elektronik', '7447773102', '1 mH shielded 7.3x7.3x4.5 mm, 4.1 ohm max, 200 mA. The Wurth part is rated 120 V across the winding'),
 'D5A': P('B560C', 'Diode_SMD:D_SMC', 'Diodes Inc', 'B560C-13-F', 'Taiwan Semiconductor', 'SK56C', '60V 5A Schottky SMC (DO-214AB), sold by many makers as SK56, SS56 or B560C'),
 'NFET60': P('N-FET 60V 9m', 'Package_TO_SOT_SMD:TO-252-2', 'Infineon', 'IPD50N06S409ATMA2', 'Vishay', 'SQD50N06-09L_GE3', 'N-MOSFET 60V, 9 mOhm max at 10 V, DPAK. Any 60 V DPAK part under 15 mOhm fits'),
 'BC846': P('BC846B', SOT23, 'Nexperia', 'BC846B,215', 'onsemi', 'BC846BLT1G', 'NPN 65V 100mA SOT-23'),
 'LM393': P('LM393', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Texas Instruments', 'LM393DR', 'STMicroelectronics', 'LM393DT', 'Dual open-collector comparator, SOIC-8. Same pinout from every maker'),
 'TL431': P('TL431A', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Texas Instruments', 'TL431AIDR', 'STMicroelectronics', 'TL431AIDT', '2.495V 1% shunt reference, SOIC-8. Not SOT-23, where the pin order differs between makers'),
 'C220': P('220uF 50V', 'Capacitor_SMD:CP_Elec_10x10.5', 'Panasonic', 'EEE-FK1H221P', 'Nichicon', 'UUD1H221MNL1GS', '220uF 50V low-impedance aluminium electrolytic, 10x10 mm SMD'),
 'R10K01': P('10k 0.1%', R0603, 'Yageo', 'RT0603BRD0710KL', 'Panasonic', 'ERA-3AEB103V', '10k 0.1% 25ppm 0603'),
 'R15K4': P('15.4k 0.1%', R0603, 'Yageo', 'RT0603BRD0715K4L', 'Panasonic', 'ERA-3AEB1542V', '15.4k 0.1% 25ppm 0603'),
 'R150': P('150R', S.R1206, 'Yageo', 'RC1206FR-07150RL', 'Vishay Dale', 'CRCW1206150RFKEA', '150R 1% 0.25W 1206, balancing load'),
 'LEDB': P('BAL green', 'LED_SMD:LED_0603_1608Metric', 'Lite-On', 'LTST-C191KGKT', 'Kingbright', 'APT1608CGCK', 'Green LED 0603, 2 V'),
 'TL494': P('TL494', 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'Texas Instruments', 'TL494IDR', 'onsemi', 'TL494BDR2G', 'PWM controller, 40 V, SOIC-16, two error amplifiers', ds='https://www.ti.com/lit/ds/symlink/tl494.pdf'),
 'LM358': P('LM358', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Texas Instruments', 'LM358DR', 'STMicroelectronics', 'LM358DT', 'Dual op amp, input range includes ground, SOIC-8. Same pinout from every maker'),
 'ZS6': P('6.2V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C6V2S-7-F', 'Nexperia', 'BZX384-C6V2,115', '6.2V zener SOD-323, op amp supply'),
 'L22U': P('22uH', 'Inductor_SMD:L_12x12mm_H8mm', 'Bourns', 'SRR1210-220M', 'Wurth Elektronik', '7447709220', '22 uH shielded 12x12x10 mm, 5.2 A, 38 mOhm max'),
 'R3K3': P('3.3k', S.R1206, 'Yageo', 'RC1206FR-073K3L', 'Vishay Dale', 'CRCW12063K30FKEA', '3.3k 1% 0.25W 1206'),
 'R48K7': P('48.7k 0.1%', R0603, 'Yageo', 'RT0603BRD0748K7L', 'Panasonic', 'ERA-3AEB4872V', '48.7k 0.1% 25ppm 0603'),
 'R10K2': P('10.2k 0.1%', R0603, 'Yageo', 'RT0603BRD0710K2L', 'Panasonic', 'ERA-3AEB1022V', '10.2k 0.1% 25ppm 0603'),
 'RSNS': S.PARTS['RSNS'], 'NTC10K': S.PARTS['NTC10K'],
 'T100': P('1:100 7.5uH', 'Chinmay_Footprints:Transformer_1-100_6.0x6.0mm_LPR6235_WE-EHPI', 'Coilcraft', 'LPR6235-752SMRC', 'Wurth Elektronik', '74488540070', '1:100 step-up transformer, 7.5 uH primary, 6x6 mm. Only two makers. Turn the Wurth part 90 degrees counter-clockwise on this land', ds=''),
 'JFET': P('MMBFJ110', SOT23, 'onsemi', 'MMBFJ110', 'InterFET', 'SMPJ110', 'N-JFET 25V, 18 ohm, pinch-off 0.5 to 4 V, SOT-23. Drain and source may be swapped', ds='https://www.onsemi.com/pdf/datasheet/mmbfj110-d.pdf'),
 'SUP293': P('2.93V reset', SOT23, 'onsemi', 'MAX809STRG', 'Texas Instruments', 'TLV809EA29DBZR', '2.93 V voltage detector, push-pull, low when below, under 1 uA, SOT-23. Same pinout from both makers', ds='https://www.ti.com/lit/ds/symlink/tlv809e.pdf'),
 'BAV70': P('BAV70', SOT23, 'Nexperia', 'BAV70,215', 'onsemi', 'BAV70LT1G', 'Dual common-cathode diode 70 to 100V, SOT-23'),
 'BSS138': P('BSS138', SOT23, 'onsemi', 'BSS138LT1G', 'Diodes Inc', 'BSS138-7-F', 'N-MOSFET 50V 200mA, logic level, SOT-23'),
 'PFET20': P('P-FET 20V', SOT23, 'Vishay', 'SI2301CDS-T1-GE3', 'Diodes Inc', 'DMG2305UX-7', 'P-MOSFET -20V, threshold 1 V max, under 0.15 ohm at -2.5 V, SOT-23, sold by many makers'),
 'ZL56': P('5.6V 50uA', 'Diode_SMD:D_SOD-123', 'onsemi', 'MMSZ4690T1G', 'Vishay', 'MMSZ4690-E3-08', '5.6V zener specified at 50 uA, SOD-123. A normal 5.6 V zener leaks too much here'),
 'UC3843': P('UC3843', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'STMicroelectronics', 'UC3843BD1013TR', 'Texas Instruments', 'UC3843D8TR', 'Current-mode PWM controller, starts at 8.4 V, SOIC-8. Same pinout from every maker', ds='https://www.ti.com/lit/ds/symlink/uc3843.pdf'),
 'L33U': P('33uH', 'Inductor_SMD:L_Bourns_SRP1245A', 'Bourns', 'SRP1265A-330M', 'Vishay', 'IHLP5050FDER330M5A', '33 uH shielded 13.5x12.5x6.5 mm, 58 mOhm max, over 6 A'),
 'R50M': P('50mR', 'Resistor_SMD:R_2512_6332Metric', 'Stackpole', 'CSRN2512FK50L0', 'Bourns', 'CRM2512-FX-R050ELF', '50 mOhm 1% 2W current sense 2512'),
 'BCP56': P('BCP56-16', 'Package_TO_SOT_SMD:SOT-223', 'onsemi', 'BCP56-16T1G', 'Nexperia', 'BCP56-16,115', 'NPN 80V 1A SOT-223, supply follower'),
 'BAT54C': P('BAT54C', SOT23, 'Nexperia', 'BAT54C,215', 'onsemi', 'BAT54CLT1G', 'Dual common-cathode Schottky 30V 200mA, SOT-23'),
 'BAT54': P('BAT54', SOT23, 'Nexperia', 'BAT54,215', 'onsemi', 'BAT54LT1G', 'Schottky 30V 200mA, SOT-23. Anode pin 1, cathode pin 3'),
 'OPTO3120': P('FOD3120', 'Package_DIP:SMDIP-8_W9.53mm_Clearance8mm', 'onsemi', 'FOD3120SDV', 'Vishay', 'VO3120-X019T', '2.5 A gate drive optocoupler, 5 kV RMS, SMD-8. Same pinout from every maker of a 3120', ds='https://www.onsemi.com/download/data-sheet/pdf/fod3120-d.pdf'),
 'ISO1212': P('12V to 24V 1W iso', 'Converter_DCDC:Converter_DCDC_TRACO_TMV-051xD_121xD_Dual_THT', 'Traco Power', 'TMV 1212D', 'RECOM', 'RP-1212D', 'Isolated 1 W converter, +-12 V used as 24 V, 3 kV, SIP-7. Murata NMV1212SC has the same function', ds='https://tracopower.com/tmv-datasheet'),
 'ZS15': P('15V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C15S-7-F', 'Nexperia', 'BZX384-C15,115', '15V zener SOD-323, sets the on-level'),
 'ZS18': P('18V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C18S-7-F', 'Nexperia', 'BZX384-C18,115', '18V zener SOD-323, gate clamp'),
 'R820L': P('820R', S.R1206, 'Yageo', 'RC1206FR-07820RL', 'Vishay Dale', 'CRCW1206820RFKEA', '820R 1% 0.25W 1206, LED current'),
 'R10G': P('10R', S.R1206, 'Yageo', 'RC1206FR-0710RL', 'Vishay Dale', 'CRCW120610R0FKEA', '10R 1% 0.25W 1206, gate resistor'),
 'BAV23S': P('BAV23S', SOT23, 'Nexperia', 'BAV23S,215', 'onsemi', 'BAS21SLT1G', 'Dual series diode 250V, 225 mA, SOT-23. Pin 1 anode, 2 cathode, 3 common', ds='https://assets.nexperia.com/documents/data-sheet/BAV23_SER.pdf'),
 'PNPHV': P('MMBTA92', SOT23, 'onsemi', 'MMBTA92LT1G', 'Nexperia', 'PMBTA92,215', 'PNP 300V SOT-23', ds='https://assets.nexperia.com/documents/data-sheet/PMBTA92.pdf'),
 'NPNHV': P('MMBTA42', SOT23, 'onsemi', 'MMBTA42LT1G', 'Nexperia', 'PMBTA42,215', 'NPN 300V SOT-23', ds='https://www.onsemi.com/pdf/datasheet/mmbta42lt1-d.pdf'),
 'ZHV51': P('51V', 'Diode_SMD:D_SOD-123', 'onsemi', 'MMSZ5262BT1G', 'Vishay', 'MMSZ5262B-E3-08', '51V zener SOD-123, sets the firing voltage'),
 'C1NHV': P('1nF 630V', 'Capacitor_SMD:C_1206_3216Metric', 'TDK', 'C3216C0G2J102J085AA', 'Murata', 'GRM31A5C2J102JW01D', '1nF 630V C0G 1206'),
}

class RBlock(Block):
    def dual(self, lib_id, pre, d, spots):
        """two-unit part: spots = (x, y, a, mirror, ref_at, val_at) per unit; returns the pin maps"""
        r = self.ref(pre); props = {'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2'], 'IPN': d['ipn']}
        return [self.place(lib_id, x, y, r, d['value'], props, unit=i + 1, a=a, mirror=m, fp=d['fp'], ds=d['ds'], descr=d['desc'], ref_at=ra, val_at=va)
                for i, (x, y, a, m, ra, va) in enumerate(spots)]
    def bus(self, y, xs):
        """horizontal rail through xs, junctions at the inner points"""
        self.wire([(x, y) for x in xs])
        for x in xs[1:-1]: self.junction(x, y)
    def drop(self, x, y, ipn, stub=2.54):
        """rail cap to GND"""
        self.wire([(x, y), (x, y + stub)]); self.cgnd(x, y + stub, cap(ipn))

def ideal_pfet(annotate):
    s = RBlock('IDEAL_PFET', 'A4', annotate); N = 'IDLP_'; by = 50.8; ux = 104.14
    q = s.part('Transistor_FET:SUD50P06-15', 'Q', ux, by + 2.54, PARTS['PFET60'], a=90, ref_at=(ux, 43.18, 90, None), val_at=(ux, 45.72, 90, None))
    assert q['2'] == (ux - 5.08, by) and q['3'] == (ux + 5.08, by) and q['1'] == (ux, 58.42), q
    s.power('IDEAL_IN', 38.1, by); s.bus(by, [38.1, 45.72, 60.96, 73.66, 91.44, ux - 5.08])
    s.bus(by, [ux + 5.08, 119.38, 139.7, 152.4, 165.1, 177.8, 187.96]); s.power('IDEAL_OUT', 187.96, by)
    s.wire([(45.72, by), (45.72, 53.34)])
    s.part('Device:D_TVS', 'D', 45.72, 57.15, PARTS['TVS33'], a=270, ref_at=(48.26, 55.88, 90, 'left'), val_at=(48.26, 58.42, 90, 'left')); s.gnd(45.72, 60.96)
    s.drop(60.96, by, 'CAP-0603-100N-100V-X7R')
    for x, c in ((152.4, 'CAP-0603-100N-100V-X7R'), (165.1, 'CAP-1210-10U-50V-X7R'), (177.8, 'CAP-1210-10U-50V-X7R')): s.drop(x, by, c)
    # one diode in series with each emitter
    s.wire([(91.44, by), (91.44, 73.66)]); s.wire([(119.38, by), (119.38, 60.96), (119.38, 73.66)])
    s.part('Diode:1N4148WS', 'D', 91.44, 77.47, PARTS['D4148'], a=90, ref_at=(93.98, 76.2, 90, 'right'), val_at=(93.98, 78.74, 90, 'right'))
    s.part('Diode:1N4148WS', 'D', 119.38, 77.47, PARTS['D4148'], a=90, ref_at=(121.92, 76.2, 90, 'right'), val_at=(121.92, 78.74, 90, 'right'))
    qa, qb = s.dual('Transistor_BJT:BC857BS', 'Q', PARTS['BC857BS'], [(93.98, 86.36, 180, None, (88.9, 85.09, 0, 'left'), (88.9, 87.63, 0, 'left')),
                                                                    (116.84, 86.36, 0, 'x', (121.92, 85.09, 0, 'left'), (121.92, 87.63, 0, 'left'))])
    assert qa['1'] == (91.44, 81.28) and qb['4'] == (119.38, 81.28), (qa, qb)
    s.wire([qa['2'], (104.14, 86.36), qb['5']]); s.junction(104.14, 86.36)
    s.wire([(104.14, 86.36), (104.14, 93.98), (104.14, 96.52)]); s.wire([qa['6'], (91.44, 93.98), (104.14, 93.98)]); s.junction(104.14, 93.98); s.label(N + 'BASE', 93.98, 93.98)
    s.part('Device:R', 'R', 104.14, 100.33, res(100e3)); s.gnd(104.14, 104.14)
    s.wire([qb['3'], (119.38, 93.98), (119.38, 96.52)]); s.junction(119.38, 93.98); s.part('Device:R', 'R', 119.38, 100.33, res(150e3)); s.gnd(119.38, 104.14)
    s.wire([(119.38, 93.98), (132.08, 93.98), (132.08, 66.04)]); s.wire([q['1'], (ux, 60.96), (ux, 66.04), (107.95, 66.04)]); s.wire([(115.57, 66.04), (132.08, 66.04), (139.7, 66.04), (139.7, 60.96)]); s.junction(132.08, 66.04); s.label(N + 'GATE', 120.65, 66.04)
    s.wire([(139.7, by), (139.7, 53.34)]); s.part('Device:D_Zener', 'D', 139.7, 57.15, PARTS['ZG12'], a=270, ref_at=(142.24, 55.88, 90, 'left'), val_at=(142.24, 58.42, 90, 'left'))
    # speed-up cap, input to base
    s.wire([(73.66, by), (73.66, 53.34)]); s.part('Device:C', 'C', 73.66, 57.15, cap('CAP-0603-470P-100V-C0G'))
    s.wire([(73.66, 60.96), (73.66, 93.98), (91.44, 93.98)]); s.junction(91.44, 93.98)
    # RC at the gate
    s.part('Device:R', 'R', 111.76, 66.04, res(22), a=90, ref_at=(111.76, 68.58, 90, None), val_at=(111.76, 71.12, 90, None))
    s.part('Device:C', 'C', 107.95, 60.96, cap('CAP-0603-470P-100V-C0G'), a=90, ref_at=(110.49, 55.88, 90, 'right'), val_at=(110.49, 58.42, 90, 'right')); s.wire([(111.76, 60.96), (119.38, 60.96)]); s.junction(ux, 60.96); s.junction(119.38, 60.96)
    s.text(NOTES['IDEAL_PFET'], 40.64, 116.84); return s

def piezo_sshi(annotate):
    s = RBlock('PIEZO_SSHI', 'A3', annotate); N = 'PZH_'; A, Bn = N + 'A', N + 'B'
    dual = 'Device:D_Dual_Series_AKC'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    s.text('PEAK DETECTORS AND SWITCHES', 55.88, 48.26, 1.8); s.text('FLIP INDUCTOR', 152.4, 48.26, 1.8); s.text('RECTIFIER, STORE AND OUTPUT SWITCH', 205.74, 34.29, 1.8)
    def tag(n, p, d, a):                                    # label on a short vertical stub
        s.wire([p, (p[0], p[1] + 2.54 * d), (p[0] + 2.54, p[1] + 2.54 * d)]); s.label(n, p[0] + 2.54, p[1] + 2.54 * d, a)
    # envelope of both polarities: pin 1 follows the negative peak, pin 2 the positive one
    d = s.place(dual, 81.28, 66.04, s.ref('D'), 'BAV199', PR('BAV199'), mirror='x', fp=SOT23, descr=PARTS['BAV199']['desc'], ref_at=(81.28, 69.85, 0, None), val_at=(81.28, 72.39, 0, None))
    assert d['3'] == (81.28, 60.96) and d['2'] == (88.9, 66.04), d
    s.label(A, *d['3'], 180); s.label(N + 'ENVN', *d['1'], 180)
    # positive peak: Q1 senses A falling below the envelope, Q2 closes the inductor path
    q = s.place('Transistor_BJT:BC857', 99.06, 78.74, s.ref('Q'), 'BC857B', PR('BC857'), mirror='x', fp=SOT23, descr=PARTS['BC857']['desc'], **ra(104.14, 77.47))
    s.wire([d['2'], (101.6, 66.04), q['2']]); s.wire([(101.6, 66.04), (121.92, 66.04)]); s.junction(101.6, 66.04); s.label(N + 'ENVP', 104.14, 66.04)
    s.part('Device:C', 'C', 121.92, 69.85, cap('CAP-0603-1N-50V-C0G')); s.label(Bn, 121.92, 73.66, 180); s.label(A, *q['1'], 180)
    q3 = s.part('Transistor_BJT:BC817', 'Q', 114.3, 88.9, PARTS['BC817'], **ra(119.38, 87.63))
    s.wire([q['3'], (101.6, 88.9), q3['1']]); tag(Bn, q3['2'], 1, 0); s.wire([q3['3'], (127.0, 83.82)]); s.label(N + 'SWP', 127.0, 83.82)
    # negative peak, mirrored
    q = s.part('Transistor_BJT:BC847', 'Q', 99.06, 127.0, PARTS['BC847'], **ra(104.14, 125.73)); s.label(A, *q['1'], 180)
    q4 = s.place('Transistor_BJT:BC807', 114.3, 116.84, s.ref('Q'), 'BC807-40', PR('BC807'), mirror='x', fp=SOT23, descr=PARTS['BC807']['desc'], **ra(119.38, 115.57))
    s.wire([q['3'], (101.6, 116.84), q4['1']]); tag(Bn, q4['2'], -1, 0); s.wire([q4['3'], (127.0, 121.92)]); s.label(N + 'SWN', 127.0, 121.92)
    s.wire([(88.9, 139.7), (101.6, 139.7), (121.92, 139.7)]); s.wire([q['2'], (101.6, 139.7)]); s.junction(101.6, 139.7); s.label(N + 'ENVN', 88.9, 139.7, 180)
    s.part('Device:C', 'C', 121.92, 143.51, cap('CAP-0603-1N-50V-C0G')); s.label(Bn, 121.92, 147.32, 180)
    # inductor and steering diodes
    s.part('Device:L', 'L', 156.21, 96.52, PARTS['L1M'], a=90); s.wire([(147.32, 96.52), (152.4, 96.52)]); s.label(A, 147.32, 96.52, 180)
    d = s.place(dual, 180.34, 96.52, s.ref('D'), 'BAV99', PR('BAV99'), a=270, fp=SOT23, descr=PARTS['BAV99']['desc'], **ra(182.88, 95.25, g=90)); s.wire([(160.02, 96.52), d['3']]); s.label(N + 'FLIP', 160.02, 96.52)
    tag(N + 'SWN', d['1'], -1, 0); tag(N + 'SWP', d['2'], 1, 0)
    # bridge
    by = 50.8; s.bus(by, [210.82, 231.14, 246.38, 259.08, 271.78, 299.72, 309.88, 320.04, 327.66, 335.28, 342.9])
    for x, n in ((210.82, A), (231.14, Bn)):
        d = s.place(dual, x, 66.04, s.ref('D'), 'BAV199', PR('BAV199'), a=90, mirror='y', fp=SOT23, descr=PARTS['BAV199']['desc'], **ra(x + 3.81, 64.77, g=90))
        assert d['2'] == (x, 58.42), d
        s.wire([(x, by), d['2']]); s.gnd(*d['1']); s.label(n, *d['3'], 180)
    s.wire([(210.82, by), (203.2, by)]); s.junction(210.82, by); s.power('PIEZO_STORE', 203.2, by)
    s.wire([(246.38, by), (246.38, 53.34)]); s.part('Device:D_Zener', 'D', 246.38, 57.15, PARTS['ZS16'], a=270, ref_at=(248.92, 55.88, 90, 'left'), val_at=(248.92, 58.42, 90, 'left')); s.gnd(246.38, 60.96)
    s.drop(259.08, by, 'CAP-1210-22U-25V-X7R')
    s.wire([(271.78, by), (271.78, 53.34)]); s.part('Device:D_Zener', 'D', 271.78, 57.15, PARTS['ZS9'], a=270, ref_at=(274.32, 55.88, 90, 'left'), val_at=(274.32, 58.42, 90, 'left'))
    s.wire([(271.78, 60.96), (271.78, 66.04)]); s.part('Device:R', 'R', 271.78, 69.85, res(100e3)); s.wire([(271.78, 73.66), (271.78, 83.82)])
    # latch: Q6 and Q7 hold each other on, so nothing on the output can disturb the thresholds
    y = 83.82; s.wire([(259.08, y), (271.78, y), (281.94, y), (292.1, y)]); s.label(N + 'BASE', 260.35, y)
    s.junction(271.78, y); s.junction(281.94, y); s.cgnd(259.08, y, cap('CAP-0603-1N-50V-C0G')); s.part('Device:R', 'R', 281.94, 87.63, res(220e3)); s.gnd(281.94, 91.44)
    q = s.part('Transistor_BJT:BC847', 'Q', 297.18, y, PARTS['BC847'], **ra(302.26, 82.55)); s.gnd(*q['2'])
    s.wire([(299.72, by), (299.72, 53.34)]); s.part('Device:R', 'R', 299.72, 57.15, res(2.2e6)); s.wire([(299.72, 60.96), (299.72, 63.5), (299.72, 66.04)]); s.part('Device:R', 'R', 299.72, 69.85, res(2.2e6)); s.wire([(299.72, 73.66), q['3']])
    s.wire([(299.72, 63.5), (309.88, 63.5), (312.42, 63.5)]); s.junction(299.72, 63.5); s.junction(309.88, 63.5)
    s.wire([(309.88, by), (309.88, 53.34)]); s.part('Device:C', 'C', 309.88, 57.15, cap('CAP-0603-1N-50V-C0G')); s.wire([(309.88, 60.96), (309.88, 63.5)])
    q = s.place('Transistor_BJT:BC857', 317.5, 63.5, s.ref('Q'), 'BC857B', PR('BC857'), mirror='x', fp=SOT23, descr=PARTS['BC857']['desc'], **ra(322.58, 62.23)); assert q['1'] == (312.42, 63.5), q
    s.wire([(320.04, by), q['2']]); s.wire([q['3'], (320.04, 73.66), (320.04, 81.28)]); s.junction(320.04, 73.66)
    s.part('Device:R', 'R', 320.04, 85.09, res(1.5e6)); s.wire([(320.04, 88.9), (320.04, 99.06), (289.56, 99.06), (289.56, y)]); s.junction(289.56, y)
    s.wire([(320.04, 73.66), (325.12, 73.66)]); s.part('Device:R', 'R', 328.93, 73.66, res(3.3e6), a=90, ref_at=(328.93, 69.85, 90, None), val_at=(328.93, 76.2, 90, None))
    s.wire([(332.74, 73.66), (335.28, 73.66), (340.36, 73.66)]); s.junction(335.28, 73.66); s.wire([(335.28, 73.66), (335.28, 77.47)]); s.part('Device:R', 'R', 335.28, 81.28, res(1e6)); s.gnd(335.28, 85.09)
    q = s.part('Transistor_BJT:BC847', 'Q', 345.44, 73.66, PARTS['BC847'], **ra(350.52, 72.39)); s.gnd(*q['2']); s.part('Device:R', 'R', 347.98, 64.77, res(100e3)); assert q['3'] == (347.98, 68.58), q
    q = s.place('Transistor_FET:BSS84', 347.98, by + 2.54, s.ref('Q'), 'BSS84', PR('BSS84'), a=90, mirror='y', fp=SOT23, descr=PARTS['BSS84']['desc'], ref_at=(347.98, 43.18, 90, None), val_at=(347.98, 45.72, 90, None))
    assert q['2'] == (342.9, by) and q['1'] == (347.98, 58.42), q
    s.wire([(335.28, by), (335.28, 53.34)]); s.part('Device:R', 'R', 335.28, 57.15, res(2.2e6)); s.wire([(335.28, 60.96), (347.98, 60.96)]); s.wire([q['1'], (347.98, 60.96)]); s.junction(347.98, 60.96)
    s.bus(by, [353.06, 365.76, 378.46]); s.power('PIEZO_OUT', 378.46, by)
    s.drop(365.76, by, 'CAP-0603-1U-16V-X7R')
    # RC at the output switch gate: R8 with this cap
    s.wire([(327.66, by), (327.66, 53.34)]); s.part('Device:C', 'C', 327.66, 57.15, cap('CAP-0603-1N-50V-C0G')); s.wire([(327.66, 60.96), (335.28, 60.96)]); s.junction(335.28, 60.96)
    s.text(NOTES['PIEZO_SSHI'], 205.74, 116.84); return s
def rect3_dump(annotate):
    s = RBlock('RECT3_DUMP', 'A3', annotate); N = 'R3D_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    lab = lambda n, x, y, x2, a=0: (s.wire([(x, y), (x2, y)]), s.label(N + n, x2, y, a))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, res(o), **k); SK = 'Device:D_Schottky'
    # ---- rectifier and bus
    by = 50.8; s.bus(by, [40.64, 55.88, 81.28, 106.68, 127.0, 144.78, 165.1, 177.8, 187.96]); s.power('GEN_DC', 40.64, by); s.power('GEN_DC', 187.96, by)
    for x, n in ((55.88, 'GEN_A'), (81.28, 'GEN_B'), (106.68, 'GEN_C')):
        s.wire([(x, by), (x, 53.34)]); s.part(SK, 'D', x, 57.15, PARTS['D5A'], a=270, **ra(x + 2.54, 55.88, 'left', 90)); s.wire([(x, 60.96), (x, 63.5), (x, 66.04)]); s.junction(x, 63.5)
        lab(n, x, 63.5, x - 5.08, 180); s.part(SK, 'D', x, 69.85, PARTS['D5A'], a=270, **ra(x + 2.54, 68.58, 'left', 90)); s.gnd(x, 73.66)
    s.wire([(127.0, by), (127.0, 53.34)]); s.part('Device:D_TVS', 'D', 127.0, 57.15, PARTS['TVS33'], a=270, **ra(129.54, 55.88, 'left', 90)); s.gnd(127.0, 60.96)
    s.wire([(144.78, by), (144.78, 53.34)]); s.part('Device:C_Polarized', 'C', 144.78, 57.15, PARTS['C220'], **ra(147.32, 54.61)); s.gnd(144.78, 60.96)
    for x in (165.1, 177.8): s.drop(x, by, 'CAP-1210-10U-50V-X7R')
    # ---- 11 V supply for the control part
    s.power('GEN_DC', 55.88, 111.76); s.wire([(55.88, 111.76), (55.88, 114.3)]); R(55.88, 118.11, 10e3, **ra(53.34, 116.84, 'right')); s.wire([(55.88, 121.92), (55.88, 124.46), (55.88, 127.0)]); s.junction(55.88, 124.46)
    s.part('Device:D_Zener', 'D', 55.88, 130.81, PARTS['ZG12'], a=270, **ra(53.34, 129.54, 'right', 90)); s.gnd(55.88, 134.62)
    q = s.part('Transistor_BJT:BC846', 'Q', 66.04, 124.46, PARTS['BC846'], **ra(71.12, 121.92)); s.wire([(55.88, 124.46), q['1']]); s.power('GEN_DC', 68.58, 111.76); s.wire([(68.58, 111.76), q['3']])
    s.wire([q['2'], (68.58, 132.08)]); s.wire([(68.58, 132.08), (83.82, 132.08), (91.44, 132.08)]); s.label(N + 'VDD', 91.44, 132.08); s.junction(83.82, 132.08); s.cgnd(83.82, 132.08, cap('CAP-0603-1U-16V-X7R'))
    # ---- reference
    x = 119.38; s.wire([(x, 111.76), (x, 114.3)]); s.label(N + 'VDD', x, 111.76); R(x, 118.11, 4700); s.wire([(x, 121.92), (x, 124.46), (x, 128.27)]); s.junction(x, 124.46)
    q = s.part('Reference_Voltage:TL431D', 'U', x, 130.81, PARTS['TL431'], a=90, ref_at=(x + 3.81, 129.54, 90, 'right'), val_at=(x + 3.81, 132.08, 90, 'right')); s.gnd(x, 133.35); s.wire([(x - 2.54, 130.81), (x - 7.62, 130.81), (x - 7.62, 124.46), (x, 124.46)]); lab('REF', x, 124.46, x + 5.08)
    # ---- battery sense
    x = 147.32; s.power('GEN_DC', x, 111.76); s.wire([(x, 111.76), (x, 114.3)]); R(x, 118.11, 47e3); s.wire([(x, 121.92), (x, 124.46), (x, 127.0)]); s.junction(x, 124.46)
    s.wire([(x, 124.46), (x + 12.7, 124.46), (x + 15.24, 124.46)]); s.label(N + 'SENSE', x + 15.24, 124.46); s.junction(x + 12.7, 124.46); s.cgnd(x + 12.7, 124.46, cap('CAP-0603-4N7-50V-X7R'))
    R(x, 130.81, 910); s.wire([(x, 134.62), (x, 137.16), (x, 139.7)]); s.junction(x, 137.16); lab('SENSE_OV', x, 137.16, x - 5.08, 180); R(x, 143.51, 9100); s.gnd(x, 147.32)
    # ---- comparators: A runs the dump load, B reports a failed one
    ca, cb, cp = s.dual('Comparator:LM393', 'U', PARTS['LM393'], [(200.66, 124.46, 0, None, (200.66, 130.81, 0, 'left'), (200.66, 133.35, 0, 'left')), (200.66, 162.56, 0, None, (200.66, 168.91, 0, 'left'), (200.66, 171.45, 0, 'left')),
                                                               (231.14, 165.1, 0, None, (233.68, 163.83, 0, 'left'), (233.68, 166.37, 0, 'left'))])
    assert ca['3'] == (193.04, 121.92) and cb['7'] == (208.28, 162.56) and cp['8'] == (228.6, 157.48), (ca, cb, cp)
    s.wire([(187.96, 121.92), (190.5, 121.92), ca['3']]); s.label(N + 'SENSE', 187.96, 121.92, 180); lab('REF', *ca['2'], 187.96, 180); s.junction(190.5, 121.92)
    s.wire([(190.5, 121.92), (190.5, 111.76), (196.85, 111.76)]); R(200.66, 111.76, 680e3, a=90); s.wire([(204.47, 111.76), (210.82, 111.76), (210.82, 124.46)]); s.junction(210.82, 124.46)
    s.wire([ca['1'], (210.82, 124.46), (220.98, 124.46), (231.14, 124.46)]); s.junction(220.98, 124.46); s.label(N + 'DRV', 222.25, 124.46)
    s.wire([(220.98, 111.76), (220.98, 114.3)]); s.label(N + 'VDD', 220.98, 111.76, 180); R(220.98, 118.11, 10e3, **ra(218.44, 116.84, 'right')); s.wire([(220.98, 121.92), (220.98, 124.46)])
    # ---- gate driver, gate RC, switch
    q = s.part('Transistor_BJT:BC817', 'Q', 238.76, 116.84, PARTS['BC817'], **ra(243.84, 115.57)); s.wire([(231.14, 124.46), (231.14, 116.84), q['1']]); s.junction(231.14, 124.46); s.wire([q['3'], (241.3, 109.22)]); s.label(N + 'VDD', 241.3, 109.22)
    p = s.place('Transistor_BJT:BC807', 238.76, 132.08, s.ref('Q'), 'BC807-40', PR('BC807'), mirror='x', fp=SOT23, descr=PARTS['BC807']['desc'], **ra(243.84, 130.81)); s.wire([(231.14, 124.46), (231.14, 132.08), p['1']]); s.gnd(*p['3'])
    s.wire([q['2'], (241.3, 124.46), p['2']]); s.junction(241.3, 124.46); s.wire([(241.3, 124.46), (252.73, 124.46)]); R(256.54, 124.46, 47, a=90)
    s.wire([(260.35, 124.46), (264.16, 124.46), (276.86, 124.46), (287.02, 124.46)]); s.junction(264.16, 124.46); s.junction(276.86, 124.46); s.cgnd(264.16, 124.46, cap('CAP-0603-1N-50V-C0G')); R(276.86, 128.27, 100e3); s.gnd(276.86, 132.08)
    q = s.part('Transistor_FET:Q_NMOS_GDS', 'Q', 292.1, 124.46, PARTS['NFET60'], **ra(299.72, 123.19)); assert q['1'] == (287.02, 124.46), q; s.gnd(*q['3'])
    x = q['2'][0]; s.wire([q['2'], (x, 111.76), (x, 106.68)]); s.junction(x, 111.76); lab('DUMP_SW', x, 111.76, x + 7.62); s.part(SK, 'D', x, 102.87, PARTS['D5A'], a=270, **ra(x + 2.54, 101.6, 'left', 90)); s.power('GEN_DC', x, 96.52); s.wire([(x, 96.52), (x, 99.06)])
    # ---- failed-dump alarm
    y = 160.02; s.wire([(190.5, y), cb['5']]); s.wire([(177.8, y), (182.88, y), (190.5, y)]); s.junction(182.88, y); s.junction(190.5, y); R(173.99, y, 10e3, a=90); lab('REF', 170.18, y, 165.1, 180); s.cgnd(182.88, y, cap('CAP-0603-1N-50V-C0G'))
    s.wire([(190.5, y), (190.5, 149.86), (196.85, 149.86)]); R(200.66, 149.86, 330e3, a=90); s.wire([(204.47, 149.86), (210.82, 149.86), (210.82, 162.56)]); s.wire([cb['7'], (210.82, 162.56), (213.36, 162.56)]); s.junction(210.82, 162.56); s.label(N + 'FAULT_N', 213.36, 162.56)
    s.wire([cb['6'], (193.04, 177.8), (190.5, 177.8)]); s.label(N + 'SENSE_OV', 190.5, 177.8, 180)
    s.wire([(228.6, 152.4), (228.6, 154.94), cp['8']]); s.label(N + 'VDD', 228.6, 152.4); s.junction(228.6, 154.94); s.gnd(*cp['4']); s.wire([(228.6, 154.94), (248.92, 154.94)]); s.cgnd(248.92, 154.94, cap('CAP-0603-100N-50V-X7R'))
    for t, x, y in (('THREE-PHASE RECTIFIER AND DC BUS', 40.64, 38.1), ('CONTROL SUPPLY', 45.72, 101.6), ('REFERENCE', 109.22, 101.6), ('BATTERY SENSE', 139.7, 101.6), ('DUMP CONTROL', 187.96, 101.6), ('DUMP SWITCH', 281.94, 86.36), ('DUMP FAILED ALARM', 157.48, 144.78)): s.text(t, x, y, 1.8)
    s.text(NOTES['RECT3_DUMP'], 40.64, 190.5); s.text(NOTES['RECT3_DUMP2'], 228.6, 190.5); return s

def bal_tl431(annotate):
    """four identical shunt stages, one across each cell"""
    s = RBlock('BAL_TL431_4S', 'A3', annotate); N = 'CBAL_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, o if isinstance(o, dict) else res(o), **k)
    for i, n in enumerate((4, 3, 2, 1)):
        X = 40.64 + 180.34 * (i % 2); Y = 50.8 + 86.36 * (i // 2); y2 = Y + 60.96
        s.text(f'CELL {n}', X, Y - 7.62, 1.8)
        xs = [X, X + 7.62, X + 22.86, X + 43.18, X + 63.5]; s.wire([(x, Y) for x in xs]); s.label(f'{N}C{n}', X, Y, 180)
        for x in xs[1:-1]: s.junction(x, Y)
        lo = [X + 7.62, X + 22.86, X + 43.18, X + 63.5, X + 78.74, X + 93.98, X + 109.22]; s.wire([(X, y2)] + [(x, y2) for x in lo])
        for x in lo[:-1]: s.junction(x, y2)
        if n > 1: s.label(f'{N}C{n - 1}', X, y2, 180)
        else: s.gnd(X, y2)
        # cell capacitor and divider
        x = xs[1]; s.wire([(x, Y), (x, Y + 6.35)]); s.part('Device:C', 'C', x, Y + 10.16, cap('CAP-0603-1U-16V-X7R')); s.wire([(x, Y + 13.97), (x, y2)])
        x = xs[2]; s.wire([(x, Y), (x, Y + 6.35)]); R(x, Y + 10.16, PARTS['R10K01']); s.wire([(x, Y + 13.97), (x, Y + 34.29), (x, Y + 40.64), (x, Y + 45.72)]); s.junction(x, Y + 34.29); s.junction(x, Y + 40.64)
        R(x, Y + 49.53, PARTS['R15K4']); s.wire([(x, Y + 53.34), (x, y2)])
        # reference, base drive
        k = xs[3]; s.wire([(x, Y + 40.64), (k - 2.54, Y + 40.64)]); s.part('Reference_Voltage:TL431D', 'U', k, Y + 40.64, PARTS['TL431'], a=90, ref_at=(k + 3.81, Y + 39.37, 90, 'right'), val_at=(k + 3.81, Y + 41.91, 90, 'right')); s.wire([(k, Y + 43.18), (k, y2)])
        s.wire([(k, Y + 38.1), (k, Y + 34.29), (k, Y + 31.75)]); s.junction(k, Y + 34.29); R(k, Y + 27.94, 220); s.wire([(k, Y + 24.13), (k, Y + 20.32), (k, Y + 13.97)]); s.junction(k, Y + 20.32); R(k, Y + 10.16, 1000); s.wire([(k, Y), (k, Y + 6.35)])
        s.part('Device:C', 'C', X + 33.02, Y + 34.29, cap('CAP-0603-1N-50V-C0G'), a=90, ref_at=(X + 33.02, Y + 27.94, 90, None), val_at=(X + 33.02, Y + 30.48, 90, None)); s.wire([(x, Y + 34.29), (X + 29.21, Y + 34.29)]); s.wire([(X + 36.83, Y + 34.29), (k, Y + 34.29)])
        # pass transistor and loads
        q = s.place('Transistor_BJT:BC807', X + 60.96, Y + 20.32, s.ref('Q'), 'BC807-40', PR('BC807'), mirror='x', fp=SOT23, descr=PARTS['BC807']['desc'], **ra(X + 66.04, Y + 19.05)); assert q['3'][0] == X + 63.5, q
        s.wire([(k, Y + 20.32), q['1']]); s.wire([(X + 63.5, Y), q['2']]); yb = Y + 30.48; s.wire([q['3'], (X + 63.5, yb)]); s.wire([(x, yb) for x in lo[3:]]); s.label(f'{N}BAL{n}', X + 66.04, yb)
        for x in lo[3:-1]: s.junction(x, yb)
        for x in lo[3:-1]: s.wire([(x, yb), (x, yb + 6.35)]); R(x, yb + 10.16, PARTS['R150']); s.wire([(x, yb + 13.97), (x, y2)])
        x = lo[-1]; s.wire([(x, yb), (x, yb + 2.54)]); R(x, yb + 6.35, 1000); s.wire([(x, yb + 10.16), (x, yb + 12.7)]); s.part('Device:LED', 'D', x, yb + 16.51, PARTS['LEDB'], a=90, ref_at=(x + 3.81, yb + 15.24, 90, 'right'), val_at=(x + 3.81, yb + 17.78, 90, 'right')); s.wire([(x, yb + 20.32), (x, y2)])
    s.text(NOTES['BAL_TL431_4S'], 40.64, 210.82); s.text(NOTES['BAL_TL431_4S2'], 220.98, 210.82); return s

def chg_tl494(annotate):
    s = RBlock('CHG_TL494', 'A3', annotate); N = 'TLC_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    lab = lambda n, x, y, x2, a=0: (s.wire([(x, y), (x2, y)]), s.label(N + n, x2, y, a))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, o if isinstance(o, dict) else res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k)
    top = lambda n, x, y: s.label(N + n, x, y); pg = lambda x, y: s.power('PGND', x, y, kind='gnd')
    # ---- power stage: P-FET buck, input side returns to PGND
    by = 45.72; ux = 142.24; xi = [40.64, 53.34, 68.58, 81.28, 91.44, 101.6, 111.76, 121.92, 132.08, 137.16]; s.bus(by, xi); s.power('PV_IN', 40.64, by)
    s.wire([(53.34, by), (53.34, 48.26)]); s.part('Device:D_TVS', 'D', 53.34, 52.07, PARTS['TVS33'], a=270, **ra(55.88, 50.8, 'left', 90)); pg(53.34, 55.88)
    s.wire([(68.58, by), (68.58, 48.26)]); s.part('Device:C_Polarized', 'C', 68.58, 52.07, PARTS['C220'], ref_at=(71.12, 49.53, 0, 'left'), val_at=(68.58, 63.5, 0, None)); pg(68.58, 55.88)
    for x in xi[3:7]: s.wire([(x, by), (x, 48.26)]); Cp(x, 52.07, 'CAP-1210-10U-50V-X7R'); pg(x, 55.88)
    q = s.place('Transistor_FET:SUD50P06-15', ux, by + 2.54, s.ref('Q'), PARTS['PFET60']['value'], PR('PFET60'), a=90, mirror='y', fp=PARTS['PFET60']['fp'], ds=PARTS['PFET60']['ds'], descr=PARTS['PFET60']['desc'], ref_at=(ux, 38.1, 90, None), val_at=(ux, 40.64, 90, None))
    assert q['3'] == (137.16, by) and q['2'] == (147.32, by) and q['1'] == (ux, 53.34), q
    s.bus(by, [147.32, 157.48, 167.64]); s.label(N + 'SW', 148.59, by); s.part('Device:L', 'L', 171.45, by, PARTS['L22U'], a=90, ref_at=(171.45, 40.64, 90, None), val_at=(171.45, 43.18, 90, None))
    s.wire([(157.48, by), (157.48, 48.26)]); s.part('Device:D_Schottky', 'D', 157.48, 52.07, PARTS['D5A'], a=270, **ra(160.02, 50.8, 'left', 90)); pg(157.48, 55.88)
    s.bus(by, [175.26, 187.96, 203.2, 215.9, 228.6]); s.power('CHG_OUT', 228.6, by); s.wire([(187.96, by), (187.96, 48.26)]); s.part('Device:C_Polarized', 'C', 187.96, 52.07, PARTS['C220'], **ra(190.5, 49.53)); s.gnd(187.96, 55.88)
    for x in (203.2, 215.9): s.drop(x, by, 'CAP-1210-10U-50V-X7R')
    y = 50.8; s.wire([(246.38, y + 2.54), (246.38, y), (251.46, y)]); pg(246.38, y + 2.54); R(255.27, y, PARTS['RSNS'], a=90); s.wire([(259.08, y), (264.16, y), (264.16, y + 2.54)]); s.gnd(264.16, y + 2.54)
    # ---- gate drive: complementary followers, RC at the gate
    s.wire([(121.92, by), (121.92, 53.34)]); R(121.92, 57.15, 100e3); s.wire([(132.08, by), (132.08, 53.34)]); Cp(132.08, 57.15, 'CAP-0603-1N-50V-C0G')
    s.wire([(121.92, 60.96), (121.92, 63.5), (132.08, 63.5), (ux, 63.5)]); s.wire([(132.08, 60.96), (132.08, 63.5)]); s.junction(132.08, 63.5); s.junction(ux, 63.5)
    q1 = s.part('Transistor_BJT:BC817', 'Q', 124.46, 81.28, PARTS['BC817'], **ra(129.54, 78.74)); s.power('PV_IN', 127.0, 71.12); s.wire([(127.0, 71.12), q1['3']])
    q2 = s.place('Transistor_BJT:BC807', 124.46, 96.52, s.ref('Q'), 'BC807-40', PR('BC807'), mirror='x', fp=SOT23, descr=PARTS['BC807']['desc'], **ra(129.54, 96.52)); s.gnd(*q2['3'])
    s.wire([q1['2'], (127.0, 88.9), q2['2']]); s.junction(127.0, 88.9); s.wire([(127.0, 88.9), (130.81, 88.9)]); R(134.62, 88.9, 10, a=90, ref_at=(134.62, 92.71, 90, None), val_at=(134.62, 95.25, 90, None)); s.wire([(138.43, 88.9), (ux, 88.9), (ux, 63.5), q['1']])
    s.wire([(116.84, 88.9), (116.84, 81.28), q1['1']]); s.wire([(116.84, 88.9), (116.84, 96.52), q2['1']]); s.wire([(106.68, 88.9), (116.84, 88.9)]); s.junction(116.84, 88.9)
    s.power('PV_IN', 106.68, 71.12); s.wire([(106.68, 71.12), (106.68, 74.93)]); R(106.68, 78.74, 1000, **ra(104.14, 77.47, 'right')); s.wire([(106.68, 82.55), (106.68, 88.9), (106.68, 92.71)]); s.junction(106.68, 88.9)
    R(106.68, 96.52, 560, **ra(104.14, 95.25, 'right')); s.wire([(106.68, 100.33), (106.68, 104.14)]); s.label(N + 'DRV', 106.68, 104.14, 180)
    # ---- controller
    cx, cy = 248.92, 114.3; u = s.part('Regulator_Controller:TL494', 'U', cx, cy, PARTS['TL494'], **ra(cx + 2.54, cy - 20.32)); xl = cx - 12.7; assert u['3'] == (236.22, 111.76) and u['8'] == (261.62, 109.22), u
    for p, n in ((2, 'CV_N'), (1, 'CV_P'), (16, 'VREF'), (15, 'MPP_N'), (3, 'FB'), (14, 'V5'), (4, 'DTC')): lab(n, *u[str(p)], xl - 5.08, 180)
    s.wire([u['13'], (215.9, cy + 5.08), (215.9, cy + 7.62)]); s.gnd(215.9, cy + 7.62)
    s.wire([u['6'], (223.52, cy + 7.62), (223.52, cy + 12.7)]); R(223.52, cy + 16.51, 6800, **ra(220.98, cy + 15.24, 'right')); s.gnd(223.52, cy + 20.32)
    s.wire([u['5'], (231.14, cy + 10.16), (231.14, cy + 12.7)]); Cp(231.14, cy + 16.51, 'CAP-0603-1N-50V-C0G'); s.gnd(231.14, cy + 20.32); s.gnd(*u['7'])
    x = cx + 17.78; s.wire([u['8'], (x, cy - 5.08), (x, cy - 2.54), u['11']]); s.junction(x, cy - 2.54); lab('DRV', x, cy - 2.54, x + 5.08); s.wire([u['9'], (x, cy + 2.54), (x, cy + 5.08), u['10']]); s.junction(x, cy + 5.08); s.wire([(x, cy + 5.08), (x, cy + 7.62)]); s.gnd(x, cy + 7.62)
    yv = cy - 25.4; s.power('PV_IN', cx, yv); s.wire([(cx, yv), (cx, yv + 2.54), u['12']]); s.junction(cx, yv + 2.54); s.wire([(cx, yv + 2.54), (cx + 20.32, yv + 2.54)]); s.cgnd(cx + 20.32, yv + 2.54, cap('CAP-0603-100N-50V-X7R'))
    # ---- dividers, reference, soft start
    y = 124.46
    for x, port, r1, r2, n in ((50.8, 'PV_IN', 61.9e3, 10.2e3, 'MPP_N'), (81.28, 'CHG_OUT', PARTS['R48K7'], PARTS['R10K2'], 'CV_P')):
        s.power(port, x, y); s.wire([(x, y), (x, y + 2.54)]); R(x, y + 6.35, r1); s.wire([(x, y + 10.16), (x, y + 12.7), (x, y + 15.24)]); s.junction(x, y + 12.7); lab(n, x, y + 12.7, x + 5.08); R(x, y + 19.05, r2); s.gnd(x, y + 22.86)
    x = 114.3; top('V5', x, y); s.wire([(x, y), (x, y + 2.54)]); R(x, y + 6.35, 1000); s.wire([(x, y + 10.16), (x, y + 12.7), (x, y + 16.51)]); s.junction(x, y + 12.7); lab('VREF', x, y + 12.7, x + 5.08)
    s.part('Reference_Voltage:TL431D', 'U', x, y + 19.05, PARTS['TL431'], a=90, ref_at=(x + 3.81, y + 17.78, 90, 'right'), val_at=(x + 3.81, y + 20.32, 90, 'right')); s.gnd(x, y + 21.59); s.wire([(x - 2.54, y + 19.05), (x - 7.62, y + 19.05), (x - 7.62, y + 12.7), (x, y + 12.7)])
    x = 144.78; top('V5', x, y); s.wire([(x, y), (x, y + 2.54)]); Cp(x, y + 6.35, 'CAP-0603-2U2-10V-X7R'); s.wire([(x, y + 10.16), (x, y + 12.7), (x, y + 15.24)]); s.junction(x, y + 12.7); lab('DTC', x, y + 12.7, x + 5.08); R(x, y + 19.05, 22e3); s.gnd(x, y + 22.86)
    x = 170.18; top('V5', x, y); s.wire([(x, y), (x, y + 2.54)]); s.cgnd(x, y + 2.54, cap('CAP-0603-100N-50V-X7R'))
    # ---- loop compensation
    y = 172.72; s.wire([(40.64, y), (46.99, y)]); s.label(N + 'VREF', 40.64, y, 180); R(50.8, y, 10e3, a=90); s.wire([(54.61, y), (59.69, y), (66.04, y)]); s.junction(59.69, y); s.wire([(59.69, y), (59.69, y + 5.08)]); s.label(N + 'CV_N', 59.69, y + 5.08); Cp(69.85, y, 'CAP-0603-22N-50V-X7R', a=90); s.wire([(73.66, y), (78.74, y)]); R(82.55, y, 47e3, a=90); lab('FB', 86.36, y, 91.44)
    y = 190.5; s.wire([(59.69, y), (66.04, y)]); s.label(N + 'MPP_N', 59.69, y, 180); Cp(69.85, y, 'CAP-0603-39N-50V-X7R', a=90); s.wire([(73.66, y), (78.74, y)]); R(82.55, y, 4700, a=90); lab('FB', 86.36, y, 91.44)
    # ---- current limit and over-temperature stop
    yb = 185.42; yc = 223.52; oa, ob, oc = s.dual('Amplifier_Operational:LM358', 'U', PARTS['LM358'], [(157.48, yb, 0, 'x', (157.48, 191.77, 0, 'left'), (157.48, 194.31, 0, 'left')), (157.48, yc, 0, None, (157.48, 229.87, 0, 'left'), (157.48, 232.41, 0, 'left')), (81.28, 233.68, 0, None, (83.82, 232.41, 0, 'left'), (83.82, 234.95, 0, 'left'))])
    assert oa['2'] == (149.86, 182.88) and ob['5'] == (149.86, 220.98) and oc['8'] == (78.74, 226.06), (oa, ob, oc)
    y = yb - 2.54; pg(119.38, y + 2.54); s.wire([(119.38, y + 2.54), (119.38, y), (125.73, y)]); R(129.54, y, 1000, a=90, ref_at=(129.54, y + 3.81, 90, None), val_at=(129.54, y + 6.35, 90, None)); s.wire([(133.35, y), (137.16, y), (142.24, y), oa['2']]); s.junction(137.16, y); s.junction(142.24, y); s.cgnd(137.16, y, cap('CAP-0603-220P-50V-C0G'))
    top('VREF', 137.16, 167.64); s.wire([(137.16, 167.64), (137.16, 170.18)]); R(137.16, 173.99, 71500, **ra(134.62, 172.72, 'right')); s.wire([(137.16, 177.8), (137.16, y)]); s.wire([oa['3'], (147.32, yb + 2.54), (147.32, yb + 5.08)]); s.gnd(147.32, yb + 5.08)
    yf = 172.72; s.wire([(142.24, y), (142.24, yf), (146.05, yf)]); Cp(149.86, yf, 'CAP-0603-3N3-50V-X7R', a=90); s.wire([(153.67, yf), (157.48, yf)]); R(161.29, yf, 4700, a=90); s.wire([(165.1, yf), (170.18, yf), (170.18, yb)]); s.wire([oa['1'], (170.18, yb), (175.26, yb)]); s.junction(170.18, yb)
    s.part('Diode:1N4148WS', 'D', 179.07, yb, PARTS['D4148'], a=180, ref_at=(179.07, yb - 5.08, 0, None), val_at=(179.07, yb - 2.54, 0, None)); lab('FB', 182.88, yb, 187.96)
    y = yc - 2.54; s.wire([(137.16, y), (142.24, y), ob['5']]); s.junction(142.24, y); top('VREF', 137.16, 207.01); s.wire([(137.16, 207.01), (137.16, 209.55)]); R(137.16, 213.36, 33e3, **ra(134.62, 212.09, 'right')); s.wire([(137.16, 217.17), (137.16, y), (137.16, 223.52)]); s.junction(137.16, y); R(137.16, 227.33, 10e3, **ra(134.62, 226.06, 'right')); s.gnd(137.16, 231.14)
    s.wire([(142.24, y), (142.24, 210.82), (153.67, 210.82)]); R(157.48, 210.82, 220e3, a=90); s.wire([(161.29, 210.82), (170.18, 210.82), (170.18, yc)]); s.wire([ob['7'], (170.18, yc), (175.26, yc)]); s.junction(170.18, yc)
    s.part('Diode:1N4148WS', 'D', 179.07, yc, PARTS['D4148'], a=180, ref_at=(179.07, yc - 5.08, 0, None), val_at=(179.07, yc - 2.54, 0, None)); s.wire([(182.88, yc), (186.69, yc)]); R(190.5, yc, 1000, a=90); lab('DTC', 194.31, yc, 199.39)
    x = 114.3; yn = 246.38; s.wire([ob['6'], (144.78, yc + 2.54), (144.78, yn), (x, yn)]); top('V5', x, yn - 12.7); s.wire([(x, yn - 12.7), (x, yn - 10.16)]); R(x, yn - 6.35, 10e3); s.wire([(x, yn - 2.54), (x, yn), (x, yn + 2.54)]); s.junction(x, yn); s.label(N + 'TEMP', 119.38, yn); s.part('Device:Thermistor_NTC', 'TH', x, yn + 6.35, PARTS['NTC10K'], **ra(x + 3.81, yn + 5.08)); s.gnd(x, yn + 10.16)
    # ---- op amp supply
    y = 223.52; s.power('PV_IN', 48.26, 210.82); s.wire([(48.26, 210.82), (48.26, 213.36)]); R(48.26, 217.17, PARTS['R3K3']); s.wire([(48.26, 220.98), (48.26, y), (48.26, 226.06)]); s.junction(48.26, y); s.part('Device:D_Zener', 'D', 48.26, 229.87, PARTS['ZS6'], a=270, **ra(50.8, 228.6, 'left', 90)); s.gnd(48.26, 233.68)
    s.wire([(48.26, y), (66.04, y), (78.74, y), oc['8']]); s.junction(66.04, y); s.cgnd(66.04, y, cap('CAP-0603-100N-50V-X7R')); s.gnd(*oc['4']); s.label(N + 'VOP', 52.07, y)
    for t, x, y in (('BUCK POWER STAGE', 40.64, 33.02), ('CURRENT SHUNT', 241.3, 40.64), ('GATE DRIVE', 78.74, 66.04), ('PWM CONTROLLER', 213.36, 86.36), ('PANEL VOLTAGE', 43.18, 116.84), ('BATTERY VOLTAGE', 74.93, 116.84), ('REFERENCE', 107.95, 116.84), ('SOFT START', 139.7, 116.84), ('LOOP COMPENSATION', 40.64, 160.02), ('CURRENT LIMIT', 142.24, 160.02), ('OP AMP SUPPLY', 40.64, 203.2), ('OVER-TEMPERATURE STOP', 175.26, 203.2)): s.text(t, x, y, 1.8)
    s.text(NOTES['CHG_TL494'], 213.36, 157.48); return s

def store_switch(s, N, ST, OUT):
    """3.6 V on / 2.93 V off output switch of a harvester store; shared by TEG_JFET and TENG_LATCH"""
    ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k)
    # ---- thresholds: U2 is 2.93 V, U1 is the same part behind two diode drops
    y = 121.92; s.power(ST, 50.8, y); s.wire([(50.8, y), (55.88, y)]); d = s.place('Device:D_Dual_Series_AKC', 63.5, y, s.ref('D'), 'BAV99', PR('BAV99'), fp=SOT23, descr=PARTS['BAV99']['desc'], ref_at=(63.5, 114.3, 0, None), val_at=(63.5, 116.84, 0, None)); s.nc(*d['3'])
    s.bus(y, [71.12, 81.28, 96.52]); s.label(N + 'VHI', 72.39, y); s.cgnd(96.52, y, cap('CAP-0603-10N-50V-X7R')); s.wire([(81.28, y), (81.28, 127.0)])
    u = s.part('Power_Supervisor:LM809', 'U', 81.28, 137.16, PARTS['SUP293'], **ra(90.17, 142.24)); assert u['2'] == (88.9, 137.16) and u['3'] == (81.28, 127.0), u; s.gnd(*u['1'])
    d = s.part('Diode:BAV70', 'D', 114.3, 137.16, PARTS['BAV70'], ref_at=(114.3, 129.54, 0, None), val_at=(114.3, 132.08, 0, None)); s.wire([u['2'], d['1']]); s.label(N + 'HI', 91.44, 137.16); s.wire([d['2'], (127.0, 137.16), (127.0, 132.08)]); s.power(OUT, 127.0, 132.08)
    y = 147.32; s.wire([d['3'], (114.3, y), (118.11, y)]); R(121.92, y, 1000, a=90); s.bus(y, [125.73, 132.08, 144.78, 154.94]); s.cgnd(132.08, y, cap('CAP-0603-100N-50V-X7R')); R(144.78, y + 3.81, 4.7e6); s.gnd(144.78, y + 7.62)
    q3 = s.part('Transistor_FET:BSS138', 'Q', 160.02, y, PARTS['BSS138'], **ra(165.1, y - 1.27)); assert q3['1'] == (154.94, y), q3
    y = 170.18; u = s.part('Power_Supervisor:LM809', 'U', 81.28, y, PARTS['SUP293'], **ra(90.17, y + 5.08)); s.gnd(*u['1']); s.power(ST, 81.28, 157.48); s.wire([(81.28, 157.48), u['3']]); s.wire([u['2'], (118.11, y)]); s.label(N + 'LO', 91.44, y)
    R(121.92, y, 1000, a=90); s.bus(y, [125.73, 132.08, 154.94]); s.cgnd(132.08, y, cap('CAP-0603-1N-50V-C0G')); q4 = s.part('Transistor_FET:BSS138', 'Q', 160.02, y, PARTS['BSS138'], **ra(165.1, y - 1.27)); s.wire([q3['2'], q4['3']]); s.gnd(*q4['2'])
    # ---- output switch with gate RC
    yr = 114.3; yg = 132.08; s.bus(yr, [162.56, 185.42, 200.66]); s.power(ST, 185.42, yr - 5.08); s.wire([(185.42, yr - 5.08), (185.42, yr)])
    s.wire([(162.56, yr), (162.56, 116.84)]); R(162.56, 120.65, 1e6); s.wire([(162.56, 124.46), (162.56, yg), q3['3']]); s.junction(162.56, yg); s.wire([(162.56, yg), (170.18, yg)]); R(173.99, yg, 100e3, a=90, ref_at=(173.99, yg + 3.81, 90, None), val_at=(173.99, yg + 6.35, 90, None))
    s.wire([(177.8, yg), (185.42, yg), (193.04, yg)]); s.junction(185.42, yg); s.wire([(185.42, yr), (185.42, 118.11)]); Cp(185.42, 121.92, 'CAP-0603-2N2-50V-X7R'); s.wire([(185.42, 125.73), (185.42, yg)])
    q = s.place('Transistor_FET:AO3401A', 198.12, yg, s.ref('Q'), PARTS['PFET20']['value'], PR('PFET20'), mirror='x', fp=SOT23, descr=PARTS['PFET20']['desc'], **ra(203.2, 130.81)); assert q['1'] == (193.04, yg) and q['2'] == (200.66, 127.0), q
    s.wire([(200.66, yr), q['2']]); s.wire([q['3'], (200.66, 142.24)]); s.bus(142.24, [200.66, 215.9, 231.14]); s.drop(215.9, 142.24, 'CAP-0603-1U-16V-X7R'); s.power(OUT, 231.14, 142.24)

def teg_jfet(annotate):
    s = RBlock('TEG_JFET', 'A3', annotate); N = 'TEGH_'; by = 50.8; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k)
    # ---- blocking oscillator: JFET, transformer, secondary drives the gate
    s.bus(by, [40.64, 53.34, 66.04, 83.82]); s.power('TEG_IN', 40.64, by)
    for x in (53.34, 66.04): s.drop(x, by, 'CAP-1210-100U-6V3-X5R')
    t = s.part('Device:Transformer_1P_1S', 'T', 93.98, 55.88, PARTS['T100'], ref_at=(93.98, 43.18, 0, None), val_at=(93.98, 45.72, 0, None)); assert t['1'] == (83.82, by) and t['4'] == (104.14, by), t
    s.gnd(*t['3']); s.text('Dot ends: 1 and 4', 86.36, 66.04)
    q1 = s.place('Transistor_FET:MMBFJ111', 86.36, 78.74, s.ref('Q'), 'MMBFJ110', PR('JFET'), mirror='y', fp=SOT23, ds=PARTS['JFET']['ds'], descr=PARTS['JFET']['desc'], ref_at=(86.36, 83.82, 0, 'right'), val_at=(86.36, 86.36, 0, 'right'))
    q2 = s.place('Transistor_FET:MMBFJ111', 58.42, 78.74, s.ref('Q'), 'MMBFJ110', PR('JFET'), mirror='y', dnp=True, fp=SOT23, ds=PARTS['JFET']['ds'], descr=PARTS['JFET']['desc'], ref_at=(58.42, 83.82, 0, 'right'), val_at=(58.42, 86.36, 0, 'right'))
    assert q1['1'] == (83.82, 73.66) and q2['1'] == (55.88, 73.66), (q1, q2)
    s.wire([t['2'], (83.82, 71.12), q1['1']]); s.junction(83.82, 71.12); s.wire([(83.82, 71.12), (55.88, 71.12), q2['1']]); s.label(N + 'DRAIN', 63.5, 71.12); s.gnd(*q1['2']); s.gnd(*q2['2'])
    s.wire([q2['3'], (66.04, 78.74)]); s.label(N + 'GATE', 66.04, 78.74)
    s.wire([q1['3'], (116.84, 78.74), (129.54, 78.74), (129.54, 81.28)]); s.label(N + 'GATE', 96.52, 78.74); s.junction(116.84, 78.74); R(129.54, 85.09, 1e6); s.gnd(129.54, 88.9)
    s.bus(by, [104.14, 116.84, 132.08]); s.label(N + 'SEC', 107.95, by); s.wire([(116.84, by), (116.84, 53.34)]); Cp(116.84, 57.15, 'CAP-0603-330P-50V-C0G'); s.wire([(116.84, 60.96), (116.84, 78.74)])
    # ---- voltage doubler, store and clamp
    Cp(135.89, by, 'CAP-0603-1N-50V-C0G', a=90); s.wire([(139.7, by), (149.86, by)]); s.label(N + 'AC', 140.97, by)
    d = s.place('Device:D_Dual_Series_AKC', 154.94, by, s.ref('D'), 'BAV99', PR('BAV99'), a=90, mirror='y', fp=SOT23, descr=PARTS['BAV99']['desc'], **ra(158.75, 49.53, g=90)); assert d['3'] == (149.86, by) and d['2'] == (154.94, 43.18), d
    yt = 40.64; s.gnd(*d['1']); s.wire([d['2'], (154.94, yt)]); s.bus(yt, [154.94, 180.34, 195.58, 208.28, 223.52, 236.22]); s.power('TEG_STORE', 236.22, yt)
    s.wire([(180.34, yt), (180.34, 43.18)]); s.part('Device:D_Zener', 'D', 180.34, 46.99, PARTS['ZL56'], a=270, ref_at=(177.8, 45.72, 90, 'right'), val_at=(177.8, 48.26, 90, 'right')); s.gnd(180.34, by)
    for x, c in ((195.58, 'CAP-1210-100U-6V3-X5R'), (208.28, 'CAP-1210-100U-6V3-X5R'), (223.52, 'CAP-0603-100N-50V-X7R')): s.drop(x, yt, c)
    store_switch(s, N, 'TEG_STORE', 'TEG_OUT')
    for tx, x, yy in (('MILLIVOLT OSCILLATOR', 40.64, 38.1), ('DOUBLER, STORE AND CLAMP', 154.94, 33.02), ('ON ABOVE ABOUT 3.6 V', 50.8, 109.22), ('OFF BELOW 2.93 V', 45.72, 167.64), ('OUTPUT SWITCH', 157.48, 104.14)): s.text(tx, x, yy, 1.8)
    s.text(NOTES['TEG_JFET'], 40.64, 195.58); s.text(NOTES['TEG_JFET2'], 236.22, 195.58); return s

def boost_fc(annotate):
    s = RBlock('BOOST_FC_UC3843', 'A3', annotate); N = 'FCB_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, o if isinstance(o, dict) else res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k)
    top = lambda n, x, y: s.label(N + n, x, y); C1N, C100N = 'CAP-0603-1N-50V-C0G', 'CAP-0603-100N-50V-X7R'
    lab = lambda n, x, y, x2, a=0: (s.wire([(x, y), (x2, y)]), s.label(N + n, x2, y, a))
    # ---- input disconnect: P-FET with gate RC, slow turn-on
    by = 45.72; s.bus(by, [40.64, 53.34, 68.58, 81.28, 93.98]); s.power('FC_IN', 40.64, by); s.drop(53.34, by, 'CAP-1210-10U-50V-X7R')
    ux = 99.06; q = s.place('Transistor_FET:SUD50P06-15', ux, by + 2.54, s.ref('Q'), PARTS['PFET60']['value'], PR('PFET60'), a=90, mirror='y', fp=PARTS['PFET60']['fp'], ds=PARTS['PFET60']['ds'], descr=PARTS['PFET60']['desc'], ref_at=(ux, 38.1, 90, None), val_at=(ux, 40.64, 90, None))
    assert q['3'] == (93.98, by) and q['2'] == (104.14, by) and q['1'] == (ux, 53.34), q
    yg = 63.5; s.wire([(68.58, by), (68.58, 50.8)]); R(68.58, 54.61, 100e3, **ra(66.04, 53.34, 'right')); s.wire([(81.28, by), (81.28, 50.8)]); Cp(81.28, 54.61, 'CAP-0603-470N-25V-X7R', **ra(83.82, 53.34))
    s.wire([(68.58, 58.42), (68.58, yg)]); s.wire([(81.28, 58.42), (81.28, yg)]); s.bus(yg, [68.58, 81.28, ux, 104.14]); s.wire([(ux, yg), q['1']])
    Cp(107.95, yg, 'CAP-0603-47N-50V-X7R', a=90); s.wire([(111.76, yg), (116.84, yg), (116.84, by)])
    s.wire([(ux, yg), (ux, 66.04)]); R(ux, 69.85, 47e3, **ra(101.6, 68.58)); en = s.part('Transistor_FET:BSS138', 'Q', 96.52, 81.28, PARTS['BSS138'], **ra(101.6, 80.01)); assert en['3'] == (ux, 76.2) and en['1'] == (91.44, 81.28), en
    s.wire([(ux, 73.66), en['3']]); s.gnd(*en['2'])
    # enable: VREF through 100k into 2.2 uF; emptied by the cut-off and when VREF is lost
    y = 81.28; s.bus(y, [55.88, 60.96, 76.2, 91.44]); s.wire([(48.26, y), (43.18, y)]); s.label(N + 'VREF', 43.18, y, 180); R(52.07, y, 100e3, a=90); s.cgnd(76.2, y, cap('CAP-0603-2U2-10V-X7R')); s.wire([(60.96, y), (60.96, 88.9), (66.04, 88.9)]); s.label(N + 'EN', 66.04, 88.9)
    # ---- boost
    s.bus(by, [104.14, 116.84, 129.54, 147.32, 160.02, 170.18]); s.label(N + 'VIN', 120.65, by); s.wire([(129.54, by), (129.54, 48.26)]); s.part('Device:C_Polarized', 'C', 129.54, 52.07, PARTS['C220'], **ra(132.08, 49.53)); s.gnd(129.54, 55.88)
    for x in (147.32, 160.02): s.drop(x, by, 'CAP-1210-10U-50V-X7R')
    s.part('Device:L', 'L', 173.99, by, PARTS['L33U'], a=90, ref_at=(173.99, 40.64, 90, None), val_at=(173.99, 43.18, 90, None)); s.bus(by, [177.8, 187.96, 198.12]); s.label(N + 'SW', 179.07, by)
    d = s.part('Device:D_Schottky', 'D', 201.93, by, PARTS['D5A'], a=180, ref_at=(201.93, 40.64, 0, None), val_at=(201.93, 43.18, 0, None)); assert d['2'] == (198.12, by), d
    m = s.part('Transistor_FET:Q_NMOS_GDS', 'Q', 185.42, 60.96, PARTS['NFET60'], **ra(190.5, 59.69)); assert m['2'] == (187.96, 55.88) and m['3'] == (187.96, 66.04), m
    s.wire([(187.96, by), m['2']]); s.wire([m['3'], (187.96, 71.12), (187.96, 73.66)]); s.junction(187.96, 71.12); lab('CS', 187.96, 71.12, 193.04); R(187.96, 77.47, PARTS['R50M'], **ra(190.5, 76.2)); s.gnd(187.96, 81.28)
    s.wire([(147.32, 73.66), (149.86, 73.66)]); s.label(N + 'OUT', 147.32, 73.66, 180); R(153.67, 73.66, 10, a=90, ref_at=(153.67, 67.31, 90, None), val_at=(153.67, 69.85, 90, None)); s.wire([(157.48, 73.66), (167.64, 73.66), (175.26, 73.66), (175.26, 60.96), m['1']]); s.junction(167.64, 73.66); s.cgnd(167.64, 73.66, cap(C1N)); s.label(N + 'GATE', 168.91, 73.66)
    s.bus(by, [205.74, 213.36, 231.14, 243.84, 256.54, 269.24]); s.power('FC_OUT', 269.24, by); s.wire([(213.36, by), (213.36, 48.26)]); s.part('Device:C_Polarized', 'C', 213.36, 52.07, PARTS['C220'], **ra(215.9, 49.53)); s.gnd(213.36, 55.88)
    for x in (231.14, 243.84, 256.54): s.drop(x, by, 'CAP-1210-10U-50V-X7R')
    # ---- controller supply: stack directly, output through a 12 V follower
    y = 45.72; s.power('FC_OUT', 303.53, y); s.wire([(303.53, y), (303.53, 48.26), (303.53, 50.8)]); s.junction(303.53, 48.26); R(303.53, 54.61, 4700, **ra(300.99, 53.34, 'right')); s.wire([(303.53, 58.42), (303.53, 60.96), (303.53, 63.5)]); s.junction(303.53, 60.96)
    s.part('Device:D_Zener', 'D', 303.53, 67.31, PARTS['ZG12'], a=270, ref_at=(300.99, 66.04, 90, 'right'), val_at=(300.99, 68.58, 90, 'right')); s.gnd(303.53, 71.12)
    b = s.part('Transistor_BJT:BCP56', 'Q', 318.77, 60.96, PARTS['BCP56'], **ra(327.66, 59.69)); assert b['2'] == (321.31, 55.88) and b['1'] == (313.69, 60.96), b; s.wire([(303.53, 60.96), b['1']]); s.wire([(303.53, 48.26), (321.31, 48.26), b['2']])
    if b['4'] != b['2']: s.wire([b['4'], (b['4'][0], 48.26), (321.31, 48.26)]); s.junction(321.31, 48.26)
    d = s.part('Diode:BAT54C', 'D', 345.44, 73.66, PARTS['BAT54C'], ref_at=(345.44, 66.04, 0, None), val_at=(345.44, 68.58, 0, None)); assert d['3'] == (345.44, 78.74), d
    s.wire([b['3'], (321.31, 73.66), d['1']]); s.wire([d['2'], (355.6, 73.66), (355.6, 71.12)]); s.power('FC_IN', 355.6, 71.12)
    y = 88.9; s.wire([d['3'], (345.44, y), (349.25, y)]); R(353.06, y, 10, a=90); s.bus(y, [356.87, 363.22, 375.92, 386.08]); s.label(N + 'VCC', 386.08, y); s.cgnd(363.22, y, cap(C100N)); s.cgnd(375.92, y, cap('CAP-1210-22U-25V-X7R'))
    # ---- PWM controller
    cx, cy = 231.14, 114.3; u = s.part('Regulator_Controller:UC3843_SOIC8', 'U', cx, cy, PARTS['UC3843'], **ra(cx + 2.54, cy - 13.97)); top('VCC', cx, cy - 17.78); s.wire([(cx, cy - 17.78), u['7']]); s.gnd(*u['5'])
    assert u['1'] == (218.44, 109.22) and u['3'] == (243.84, 119.38), u; lab('COMP', *u['1'], 213.36, 180); lab('FB', *u['2'], 213.36, 180); lab('OUT', *u['6'], 248.92)
    s.wire([u['8'], (205.74, 116.84), (190.5, 116.84)]); s.label(N + 'VREF', 190.5, 116.84, 180); s.junction(205.74, 116.84); s.junction(195.58, 116.84); s.cgnd(195.58, 116.84, cap('CAP-0603-1U-16V-X7R')); s.wire([(205.74, 116.84), (205.74, 119.38)]); R(205.74, 123.19, 18e3, **ra(208.28, 124.46))
    s.wire([(205.74, 127.0), (205.74, 132.08), (213.36, 132.08), (213.36, 119.38), u['4']]); s.junction(205.74, 132.08); s.label(N + 'CT', 205.74, 129.54, 180); s.cgnd(205.74, 132.08, cap(C1N))
    # sense: filter, slope compensation, offset
    y = 119.38; s.bus(y, [243.84, 256.54, 269.24, 281.94]); s.cgnd(256.54, y, cap('CAP-0603-100P-50V-C0G')); R(285.75, y, 1000, a=90); lab('CS', 289.56, y, 294.64)
    s.wire([(269.24, y), (269.24, 116.84)]); R(269.24, 113.03, 15e3); top('VREF', 269.24, 104.14); s.wire([(269.24, 104.14), (269.24, 109.22)])
    s.wire([(281.94, y), (281.94, 124.46)]); s.junction(281.94, y); R(281.94, 128.27, 3900)
    t = s.place('Transistor_BJT:BC847', 279.4, 137.16, s.ref('Q'), 'BC847B', PR('BC847'), mirror='x', fp=SOT23, descr=PARTS['BC847']['desc'], **ra(284.48, 137.16)); assert t['2'] == (281.94, 132.08), t
    s.wire([t['1'], (269.24, 137.16)]); s.label(N + 'CT', 269.24, 137.16, 180); s.wire([t['3'], (281.94, 144.78), (287.02, 144.78)]); s.label(N + 'VREF', 287.02, 144.78)
    # ---- output voltage divider and loop network
    y = 116.84; s.power('FC_OUT', 50.8, 104.14); s.wire([(50.8, 104.14), (50.8, 106.68)]); R(50.8, 110.49, 86.6e3); s.wire([(50.8, 114.3), (50.8, y), (50.8, 119.38)]); R(50.8, 123.19, 10e3); s.gnd(50.8, 127.0)
    s.junction(50.8, y); s.bus(y, [50.8, 73.66, 78.74]); s.label(N + 'FB', 58.42, y); Cp(82.55, y, 'CAP-0603-22N-50V-X7R', a=90, ref_at=(82.55, 120.65, 90, None), val_at=(82.55, 123.19, 90, None)); s.wire([(86.36, y), (91.44, y)])
    R(95.25, y, 10e3, a=90, ref_at=(95.25, 120.65, 90, None), val_at=(95.25, 123.19, 90, None)); s.bus(y, [99.06, 104.14, 109.22]); s.label(N + 'COMP', 109.22, y); s.wire([(73.66, y), (73.66, 109.22), (85.09, 109.22)]); Cp(88.9, 109.22, 'CAP-0603-100P-50V-C0G', a=90); s.wire([(92.71, 109.22), (104.14, 109.22), (104.14, y)])
    # ---- soft start
    x = 139.7; top('VREF', x, 104.14); s.wire([(x, 104.14), (x, 106.68)]); R(x, 110.49, 100e3, **ra(137.16, 109.22, 'right')); s.wire([(x, 114.3), (x, y), (x, 119.38)]); s.junction(x, y); s.cgnd(x, 119.38, cap('CAP-0603-2U2-10V-X7R'))
    p = s.place('Transistor_BJT:BC857', 162.56, y, s.ref('Q'), 'BC857B', PR('BC857'), mirror='x', fp=SOT23, descr=PARTS['BC857']['desc'], **ra(167.64, 115.57)); assert p['2'] == (165.1, 111.76), p
    s.wire([(x, y), p['1']]); s.label(N + 'SS', 147.32, y); s.gnd(*p['3']); s.wire([p['2'], (165.1, 106.68)]); s.label(N + 'COMP', 165.1, 106.68)
    # both timing capacitors empty when VREF is lost
    d = s.part('Diode:BAV70', 'D', 91.44, 139.7, PARTS['BAV70'], ref_at=(91.44, 132.08, 0, None), val_at=(91.44, 134.62, 0, None)); lab('EN', *d['1'], 78.74, 180); lab('SS', *d['2'], 104.14); assert d['3'] == (91.44, 144.78), d
    s.wire([d['3'], (91.44, 147.32), (91.44, 149.86)]); s.junction(91.44, 147.32); lab('VREF', 91.44, 147.32, 96.52); R(91.44, 153.67, 2200); s.gnd(91.44, 157.48)
    # ---- stack voltage: hold loop and cut-off
    s.power('FC_IN', 50.8, 162.56); s.wire([(50.8, 162.56), (50.8, 165.1)]); R(50.8, 168.91, 23.7e3); y = 175.26; s.wire([(50.8, 172.72), (50.8, y), (50.8, 177.8)]); s.junction(50.8, y); R(50.8, 181.61, 10e3); s.gnd(50.8, 185.42)
    oa, ob, oc = s.dual('Amplifier_Operational:LM358', 'U', PARTS['LM358'], [(139.7, 177.8, 0, None, (139.7, 184.15, 0, 'left'), (139.7, 186.69, 0, 'left')), (139.7, 223.52, 0, None, (139.7, 229.87, 0, 'left'), (139.7, 232.41, 0, 'left')), (55.88, 218.44, 0, None, (58.42, 217.17, 0, 'left'), (58.42, 219.71, 0, 'left'))])
    assert oa['3'] == (132.08, y) and oa['2'] == (132.08, 180.34) and ob['5'] == (132.08, 220.98) and oc['8'] == (53.34, 210.82), (oa, ob, oc)
    s.bus(y, [50.8, 66.04, 132.08]); s.label(N + 'STK', 53.34, y); s.cgnd(66.04, y, cap(C1N)); y = 180.34; s.wire([(83.82, y), (88.9, y)]); s.label(N + 'VREF', 83.82, y, 180); R(92.71, y, 20e3, a=90, ref_at=(92.71, 184.15, 90, None), val_at=(92.71, 186.69, 90, None)); s.bus(y, [96.52, 106.68, 124.46, 132.08]); R(106.68, 184.15, 20e3); s.gnd(106.68, 187.96)
    s.wire([(124.46, y), (124.46, 195.58), (127.0, 195.58)]); Cp(130.81, 195.58, 'CAP-0603-4N7-50V-X7R', a=90, ref_at=(130.81, 199.39, 90, None), val_at=(130.81, 201.93, 90, None)); s.wire([(134.62, 195.58), (139.7, 195.58)]); R(143.51, 195.58, 10e3, a=90, ref_at=(143.51, 199.39, 90, None), val_at=(143.51, 201.93, 90, None)); s.wire([(147.32, 195.58), (154.94, 195.58), (154.94, 177.8)])
    s.bus(177.8, [147.32, 154.94, 160.02]); d = s.part('Diode:BAT54W', 'D', 163.83, 177.8, PARTS['BAT54'], ref_at=(163.83, 171.45, 0, None), val_at=(163.83, 173.99, 0, None)); assert d['3'] == (160.02, 177.8), d; lab('COMP', *d['1'], 172.72)
    y = 220.98; x = 114.3; s.label(N + 'VREF', x, 208.28, 180); s.wire([(x, 208.28), (x, 210.82)]); R(x, 214.63, 24.9e3, **ra(111.76, 213.36, 'right')); s.wire([(x, 218.44), (x, y), (x, 223.52)]); R(x, 227.33, 21.5e3, **ra(111.76, 226.06, 'right')); s.gnd(x, 231.14); s.bus(y, [x, 121.92, 132.08]); s.junction(x, y)
    s.wire([(121.92, y), (121.92, 208.28), (134.62, 208.28)]); R(138.43, 208.28, 100e3, a=90, ref_at=(138.43, 212.09, 90, None), val_at=(138.43, 214.63, 90, None)); s.wire([(142.24, 208.28), (154.94, 208.28), (154.94, 223.52)]); s.bus(223.52, [147.32, 154.94, 160.02])
    yb = 243.84; s.wire([ob['6'], (127.0, 226.06), (127.0, yb)]); s.wire([(83.82, yb), (88.9, yb)]); s.label(N + 'STK', 83.82, yb, 180); R(92.71, yb, 10e3, a=90); s.bus(yb, [96.52, 104.14, 127.0]); s.cgnd(104.14, yb, cap('CAP-0603-1U-16V-X7R'))
    R(163.83, 223.52, 47e3, a=90, ref_at=(163.83, 227.33, 90, None), val_at=(163.83, 229.87, 90, None)); s.wire([(167.64, 223.52), (172.72, 223.52)]); t = s.part('Transistor_BJT:BC847', 'Q', 177.8, 223.52, PARTS['BC847'], **ra(182.88, 222.25)); s.gnd(*t['2'])
    s.wire([t['3'], (180.34, 213.36), (180.34, 208.28)]); s.junction(180.34, 213.36); s.label(N + 'EN', 180.34, 208.28); s.wire([(180.34, 213.36), (185.42, 213.36)]); d = s.part('Diode:1N4148WS', 'D', 189.23, 213.36, PARTS['D4148'], ref_at=(189.23, 207.01, 0, None), val_at=(189.23, 209.55, 0, None)); assert d['1'] == (185.42, 213.36), d; lab('SS', *d['2'], 198.12)
    s.label(N + 'VCC', 53.34, 205.74); s.wire([(53.34, 205.74), (53.34, 208.28), oc['8']]); s.junction(53.34, 208.28); s.wire([(53.34, 208.28), (71.12, 208.28)]); s.cgnd(71.12, 208.28, cap(C100N)); s.gnd(*oc['4'])
    for tt, x, yy in (('STACK DISCONNECT, SLOW TURN-ON', 40.64, 33.02), ('BOOST 95 kHz', 147.32, 33.02), ('CONTROLLER SUPPLY', 299.72, 33.02), ('OUTPUT VOLTAGE LOOP', 40.64, 96.52), ('SOFT START', 132.08, 96.52), ('PWM CONTROLLER', 190.5, 93.98), ('CURRENT SENSE AND SLOPE', 264.16, 97.79), ('TIMER RESET', 78.74, 127.0), ('STACK VOLTAGE HOLD, 8.4 V', 40.64, 154.94), ('STARVATION CUT-OFF, 7 V', 78.74, 203.2)): s.text(tt, x, yy, 1.8)
    s.text(NOTES['BOOST_FC_UC3843'], 218.44, 160.02); return s

def gate_opto(annotate):
    s = RBlock('GATEDRV_OPTO3120', 'A4', annotate); N = 'GDI_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j)); C10 = 'CAP-1206-10U-25V-X7R'
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, o if isinstance(o, dict) else res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k); ge = lambda x, y: s.power('GD_E', x, y, kind='gnd')
    # ---- isolated supply, split into +15 V and about -9 V around the emitter
    y = 48.26; u = s.part('Converter_DCDC_Isolated:TMV1212D', 'U', 101.6, 50.8, PARTS['ISO1212'], ref_at=(101.6, 38.1, 0, None), val_at=(101.6, 40.64, 0, None)); assert u['1'] == (91.44, y) and u['5'] == (111.76, 53.34) and u['7'] == (111.76, y), u
    s.bus(y, [38.1, 48.26, 66.04, 91.44]); s.power('GD_12V', 38.1, y); s.drop(48.26, y, C10); s.drop(66.04, y, 'CAP-0603-100N-50V-X7R'); s.wire([u['2'], (86.36, 53.34), (86.36, 60.96)]); s.gnd(86.36, 60.96); s.nc(*u['6'])
    ye, yn = 60.96, 73.66; s.bus(y, [111.76, 127.0, 142.24, 160.02, 175.26]); s.label(N + 'VCC', 175.26, y); s.wire([u['5'], (116.84, 53.34), (116.84, yn), (127.0, yn)]); s.bus(yn, [127.0, 142.24, 160.02, 175.26]); s.junction(127.0, yn); s.label(N + 'VEE', 175.26, yn); s.bus(ye, [127.0, 142.24, 160.02, 175.26]); ge(175.26, ye)
    for x, c in ((142.24, C10), (160.02, 'CAP-0805-1U-50V-X7R')):
        for a, b in ((y, ye), (ye, yn)): m = (a + b) / 2; s.wire([(x, a), (x, m - 3.81)]); Cp(x, m, c); s.wire([(x, m + 3.81), (x, b)])
    m = (y + ye) / 2; s.wire([(127.0, y), (127.0, m - 3.81)]); s.part('Device:D_Zener', 'D', 127.0, m, PARTS['ZS15'], a=270, **ra(129.54, m - 1.27, 'left', 90)); s.wire([(127.0, m + 3.81), (127.0, ye)])
    m = (ye + yn) / 2; s.wire([(127.0, ye), (127.0, m - 3.81)]); R(127.0, m, 3300); s.wire([(127.0, m + 3.81), (127.0, yn)])
    # ---- LED drive
    y = 132.08; s.label(N + 'IN', 22.86, y, 180); s.wire([(22.86, y), (25.4, y)]); R(29.21, y, 100, a=90); s.bus(y, [33.02, 38.1, 52.07, 63.5])
    s.wire([(38.1, y), (38.1, 134.62)]); R(38.1, 138.43, 10e3); s.gnd(38.1, 142.24); s.drop(52.07, y, 'CAP-0603-100P-50V-C0G')
    q = s.part('Transistor_FET:BSS138', 'Q', 68.58, y, PARTS['BSS138'], **ra(73.66, 130.81)); assert q['1'] == (63.5, y) and q['3'] == (71.12, 127.0), q; s.gnd(*q['2'])
    o = s.part('Chinmay_RENEW:GateDrive_Opto_3120', 'U', 101.6, 116.84, PARTS['OPTO3120'], ref_at=(101.6, 101.6, 0, None), val_at=(101.6, 104.14, 0, None)); assert o['2'] == (91.44, 109.22) and o['5'] == (111.76, 124.46), o
    s.power('GD_12V', 71.12, 96.52); s.wire([(71.12, 96.52), (71.12, 99.06)]); R(71.12, 102.87, PARTS['R820L']); s.wire([(71.12, 106.68), (71.12, 109.22), (83.82, 109.22), o['2']]); s.junction(83.82, 109.22); s.wire([(83.82, 109.22), (83.82, 113.03)]); R(83.82, 116.84, 470, **ra(81.28, 115.57, 'right')); s.wire([(83.82, 120.65), (83.82, 124.46)])
    s.wire([o['3'], (83.82, 124.46), (71.12, 124.46), q['3']]); s.junction(83.82, 124.46); s.label(N + 'LEDK', 72.39, 124.46)
    # ---- gate network
    y = 114.3; s.wire([o['8'], (111.76, 104.14)]); s.label(N + 'VCC', 111.76, 104.14); s.wire([o['5'], (111.76, 129.54)]); s.label(N + 'VEE', 111.76, 129.54); s.wire([o['7'], (116.84, 119.38), (116.84, y)]); s.bus(y, [111.76, 116.84, 121.92]); R(125.73, y, PARTS['R10G'], a=90)
    yb = 134.62; s.bus(y, [129.54, 139.7, 154.94, 170.18, 182.88]); s.label(N + 'GATE', 182.88, y); s.bus(yb, [139.7, 154.94, 170.18, 182.88]); ge(182.88, yb)
    s.wire([(139.7, y), (139.7, 120.65)]); Cp(139.7, 124.46, 'CAP-0603-1N-50V-C0G'); s.wire([(139.7, 128.27), (139.7, yb)]); s.wire([(154.94, y), (154.94, 120.65)]); R(154.94, 124.46, 10e3); s.wire([(154.94, 128.27), (154.94, yb)])
    s.wire([(170.18, y), (170.18, 115.57)]); s.part('Device:D_Zener', 'D', 170.18, 119.38, PARTS['ZS18'], a=270, **ra(172.72, 118.11, 'left', 90)); s.wire([(170.18, 123.19), (170.18, 125.73)]); s.part('Device:D_Zener', 'D', 170.18, 129.54, PARTS['ZS18'], a=90, **ra(172.72, 128.27, 'right', 90)); s.wire([(170.18, 133.35), (170.18, yb)])
    for t, x, yy in (('ISOLATED SUPPLY', 38.1, 33.02), ('+15 V AND ABOUT -9 V', 127.0, 33.02), ('INPUT AND LED', 22.86, 91.44), ('GATE NETWORK', 127.0, 101.6)): s.text(t, x, yy, 1.8)
    s.text(NOTES['GATEDRV_OPTO3120'], 25.4, 154.94); return s

def teng_latch(annotate):
    s = RBlock('TENG_LATCH', 'A3', annotate); N = 'TENG_'; ra = lambda x, y, j='left', g=0: dict(ref_at=(x, y, g, j), val_at=(x, y + 2.54, g, j))
    R = lambda x, y, o, **k: s.part('Device:R', 'R', x, y, res(o), **k); Cp = lambda x, y, c, **k: s.part('Device:C', 'C', x, y, cap(c), **k); by = 45.72
    dual = lambda x, y: s.place('Device:D_Dual_Series_AKC', x, y, s.ref('D'), 'BAV23S', PR('BAV23S'), a=90, mirror='y', fp=SOT23, descr=PARTS['BAV23S']['desc'], **ra(x + 3.81, y - 1.27, g=90))
    # ---- 250 V bridge into a small high-voltage capacitor
    s.bus(by, [50.8, 81.28, 95.25, 109.22, 127.0]); s.label(N + 'HV', 64.77, by)
    for x, n in ((50.8, 'A'), (81.28, 'B')):
        d = dual(x, 60.96); assert d['2'] == (x, 53.34) and d['3'] == (x - 5.08, 60.96), d
        s.wire([(x, by), d['2']]); s.gnd(*d['1']); s.wire([d['3'], (x - 10.16, 60.96)]); s.label(N + n, x - 10.16, 60.96, 180)
    s.wire([(95.25, by), (95.25, 48.26)]); s.part('Device:C', 'C', 95.25, 52.07, PARTS['C1NHV'], ref_at=(92.71, 50.8, 0, 'right'), val_at=(92.71, 53.34, 0, 'right')); s.gnd(95.25, 55.88)
    # ---- self-triggering latch: PNP and NPN hold each other on, the zeners fire them
    yb = 55.88; yn = 76.2; ys = 91.44
    q = s.place('Transistor_BJT:MMBTA92', 111.76, yb, s.ref('Q'), 'MMBTA92', PR('PNPHV'), a=180, fp=SOT23, ds=PARTS['PNPHV']['ds'], descr=PARTS['PNPHV']['desc'], ref_at=(106.68, 60.96, 0, 'left'), val_at=(106.68, 63.5, 0, 'left'))
    assert q['1'] == (116.84, yb) and q['2'] == (109.22, 50.8) and q['3'] == (109.22, 60.96), q
    s.wire([(109.22, by), q['2']]); s.wire([q['3'], (109.22, yn)]); s.bus(yb, [116.84, 127.0, 144.78]); s.label(N + 'PB', 134.62, yb)
    s.wire([(127.0, by), (127.0, 46.99)]); R(127.0, 50.8, 2.2e6); s.wire([(127.0, 54.61), (127.0, yb)])
    dz = lambda y: s.part('Device:D_Zener', 'D', 127.0, y, PARTS['ZHV51'], a=270, **ra(130.81, y - 1.27, 'left', 90))
    dz(60.96); s.wire([(127.0, yb), (127.0, 57.15)]); s.wire([(127.0, 64.77), (127.0, 66.04), (127.0, 67.31)]); dz(71.12); s.wire([(127.0, 74.93), (127.0, yn)])
    s.junction(127.0, 66.04); s.wire([(127.0, 66.04), (119.38, 66.04), (119.38, 67.31)]); R(119.38, 71.12, 0, dnp=True, ref_at=(116.84, 69.85, 0, 'right'), val_at=(116.84, 72.39, 0, 'right')); s.wire([(119.38, 74.93), (119.38, yn)])
    s.bus(yn, [109.22, 119.38, 127.0, 137.16]); s.label(N + 'NB', 129.54, yn)
    q = s.part('Transistor_BJT:MMBTA42', 'Q', 142.24, yn, PARTS['NPNHV'], **ra(147.32, 77.47)); assert q['1'] == (137.16, yn) and q['3'] == (144.78, 71.12) and q['2'] == (144.78, 81.28), q
    s.wire([(144.78, yb), q['3']]); s.wire([q['2'], (144.78, ys)])
    s.wire([(109.22, yn), (109.22, 80.01)]); Cp(109.22, 83.82, 'CAP-0603-100P-50V-C0G'); s.wire([(109.22, 87.63), (109.22, ys)])
    s.wire([(127.0, yn), (127.0, 80.01)]); R(127.0, 83.82, 2.2e6); s.wire([(127.0, 87.63), (127.0, ys)])
    # ---- inductor, freewheel diode, store and clamp
    s.bus(ys, [109.22, 127.0, 144.78, 157.48, 162.56]); s.label(N + 'SW', 149.86, ys); d = dual(167.64, ys); assert d['3'] == (162.56, ys), d
    s.gnd(*d['1']); s.nc(*d['2']); yl = 71.12; s.wire([(157.48, ys), (157.48, yl), (170.18, yl)]); s.part('Device:L', 'L', 173.99, yl, PARTS['L1M'], a=90); s.wire([(177.8, yl), (187.96, yl), (187.96, by)])
    s.bus(by, [187.96, 200.66, 215.9, 228.6, 243.84, 256.54]); s.power('TENG_STORE', 256.54, by)
    s.wire([(200.66, by), (200.66, 48.26)]); s.part('Device:D_Zener', 'D', 200.66, 52.07, PARTS['ZL56'], a=270, ref_at=(198.12, 50.8, 90, 'right'), val_at=(198.12, 53.34, 90, 'right')); s.gnd(200.66, 55.88)
    for x, c in ((215.9, 'CAP-1210-100U-6V3-X5R'), (228.6, 'CAP-1210-100U-6V3-X5R'), (243.84, 'CAP-0603-100N-50V-X7R')): s.drop(x, by, c)
    store_switch(s, N, 'TENG_STORE', 'TENG_OUT')
    for tx, x, yy in (('250 V BRIDGE', 45.72, 38.1), ('SELF-TRIGGERING LATCH, FIRES AT ABOUT 105 V', 101.6, 38.1), ('STORE AND CLAMP', 187.96, 38.1), ('ON ABOVE ABOUT 3.6 V', 50.8, 109.22), ('OFF BELOW 2.93 V', 45.72, 167.64), ('OUTPUT SWITCH', 157.48, 109.22)): s.text(tx, x, yy, 1.8)
    s.text(NOTES['TENG_LATCH'], 40.64, 195.58); s.text(NOTES['TENG_LATCH2'], 236.22, 195.58); return s

def PR(k):
    d = PARTS[k]; return {'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2'], 'IPN': d['ipn']}
C.CAPS.setdefault('CAP-0603-3N3-50V-X7R', ('3.3nF', '0603C', 'Murata', 'GRM188R71H332KA01D', 'Samsung', 'CL10B332KB8NNNC', '3.3nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-330P-50V-C0G', ('330pF', '0603C', 'Murata', 'GRM1885C1H331JA01D', 'Samsung', 'CL10C331JB8NNNC', '330pF 50V C0G 0603'))
C.CAPS.setdefault('CAP-0603-2N2-50V-X7R', ('2.2nF', '0603C', 'Murata', 'GRM188R71H222KA01D', 'Samsung', 'CL10B222KB8NNNC', '2.2nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-10N-50V-X7R', ('10nF', '0603C', 'Murata', 'GRM188R71H103KA01D', 'Samsung', 'CL10B103KB8NNNC', '10nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-4N7-50V-X7R', ('4.7nF', '0603C', 'Murata', 'GRM188R71H472KA01D', 'Samsung', 'CL10B472KB8NNNC', '4.7nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-1N-50V-C0G', ('1nF', '0603C', 'Murata', 'GRM1885C1H102JA01D', 'Samsung', 'CL10C102JB8NNNC', '1nF 50V C0G 0603'))

NOTES = {'IDEAL_PFET': w('''IDEAL_PFET - ideal diode from common parts, 5 to 28 V, 5 A. No single-source IC. Use it for a panel, rectified wind or hydro, fuel cell, battery or adapter input.

HOW IT WORKS: Q2A and Q2B compare IN with OUT. IN above OUT by about 40 mV: Q2B starves and R2 pulls the gate low, Q1 conducts. OUT above IN: Q2B holds the gate at OUT and Q1 blocks. D2 and D3 keep the 5 V base-emitter limit of Q2 safe up to 28 V, forward or reversed.
SIMULATED, NOT BUILT: 5 A drop 112 mV at 12 V and 136 mV at 5 V with a 20 mOhm FET (about 0.2 V with a 40 mOhm one at 5 V). R2 above R1 sets the 30 to 45 mV light-load drop: do not lower R2, equal values let more current back. Up to 15 mV of mismatch between the two halves moves the light-load drop by the same 15 mV and never turns Q1 on backwards.
FAST REVERSE: if IN is shorted, some tens of amps flow back for about a microsecond before Q1 opens. C5 speeds this up, keep it fitted. The gate RC, R3 and C6, adds 5 % to that current at 12 V and 14 % at 28 V in simulation; larger values add much more. For hot-swap supplies that cannot stand this, use IDEAL_LM74700.
CURRENT DRAIN: about 0.2 mA at 12 V and 0.5 mA at 28 V. With IN absent, OUT still feeds R1.
RATINGS: Q1 sees IN plus OUT when IN is reversed, so 60 V covers -28 V in with 28 V out. Reversed-input surges above that must be clamped upstream.
HEAT: at 5 A Q1 loses about 0.6 W. Give the drain tab copper on IN and vias to the other layer.
LAYOUT: D2, D3, Q2 and R1/R2 close together and away from Q1 heat. Take the sense tracks from the Q1 pads, not from the ends of the pours.''', 118),
 'PIEZO_SSHI': w('''PIEZO_SSHI - vibration energy harvester with parallel synchronized switch (P-SSHI), built from common transistors and diodes. No IC, no firmware, no start-up supply.

HOW IT WORKS: at each voltage peak D1 and C1/C2 remember the peak. When the piezo voltage starts to fall, Q1 or Q3 fires Q2 or Q4 and L1 flips the voltage on the piezo in a few microseconds. The bridge then conducts for more of each half cycle.
PIEZO: 10 to 100 nF, 20 Hz to a few hundred Hz, 5 to 25 V open-circuit peak. Wire it to PZH_A and PZH_B. Both must float: neither side of the element may touch GND.
SIMULATED, NOT BUILT (22 nF, 70 Hz, 10 V peak): 217 uW into a 9 V store against 121 uW at best for a plain bridge. Below about 4 V open circuit the diode drops take most of the gain. L1 was modelled as 1 mH with 6 ohm, without core loss, so expect less.
OUTPUT: PIEZO_OUT switches on at about 9 V on the store and off at about 3.0 V (1.9 V at 85 C, 3.9 V at -20 C), so it delivers power in bursts. D6 leakage moves the switch-on point: with twice its 25 C datasheet maximum (0.5 uA at 6 V), the simulated switch-on at 85 C is 7.1 V.
HOST: follow it with any regulator that takes 3 to 10 V. Its input capacitance shares charge with the store, so keep it at 10 uF or less or enlarge the store. More capacitance on PIEZO_STORE gives longer bursts: E = C/2 x (9^2 - 3.0^2), 0.79 mJ with 22 uF. Load PIEZO_STORE directly to run at a fixed voltage.
CLAMP: D5 holds the store at 16 V if nothing draws power.
L1: peak flip current is about Vpeak x sqrt(Cpiezo / L1), 47 mA per 10 V with 22 nF. Keep it below 200 mA: use a larger L1 for big elements.
LAYOUT: keep A, B and the two envelope nodes short, and clean the board: flux residue leaks.''', 100)}
NOTES['RECT3_DUMP'] = w('''RECT3_DUMP - three-phase rectifier and dump-load controller for a small wind or pico hydro generator charging a 12 V battery, 5 A. Built from parts that several makers sell.

HOW IT WORKS: D1 to D6 rectify the generator onto GEN_DC, which is wired straight to the battery. When the battery is full, U2A turns on Q4 and the generator feeds the dump resistor instead. A wind or water turbine must never be left without a load, because it overspeeds.
THRESHOLDS: dump on at 14.4 V, off at 13.6 V. Von = 2.495 V x (1 + R3/10.01k + R3/680k). For 24 V fit R3 = 105k: 29.0 V on, 27.3 V off.
DUMP RESISTOR: connect it from GEN_DC to R3D_DUMP_SW. It must draw more than the generator's full current: 1.8 R, 150 W for 12 V, 3.6 R, 300 W for 24 V, 8 A maximum. Fuse its lead: a shorted Q4 would drain the battery.
SIMULATED, NOT BUILT (4.7 A generator at 12 V, 6 A at 24 V): if the battery is disconnected, the switch chops at 10 to 40 kHz and holds GEN_DC below 15.4 V, or 31 V in the 24 V version. Treat that as a fault to clear, not a way to run: the ripple current is above the rating of C1.
FAULT_N: open collector, goes low above about 15 V (30 V in the 24 V version), when the dump load is missing or too small. Use it to short the generator phases with a relay. Pull it up to the host supply.''', 118)
NOTES['RECT3_DUMP2'] = w('''LIMITS: the generator's open-circuit DC voltage must stay below 30 V, or shorting must be fitted. D7 only takes spikes; it cannot hold back a runaway turbine. Fuse the battery lead: a reversed battery conducts through D1 to D6.
GATE RC: R8 and C6 slow the Q4 edges and filter the gate. Q2 and Q3 drive them.
HEAT: each rectifier diode loses about 0.9 W at 5 A. The phase and bus copper is the heatsink.
LAYOUT: C1 to C3, D9 and Q4 close together, with the dump terminals beside them. Keep the sense divider away from D9 and Q4.
POWER NETS: GEN_DC and GND are global. Rename them per instance.''', 100)
NOTES['CHG_TL494'] = w('''CHG_TL494 - solar charger for a 12 V battery (lead-acid, AGM or 4S LiFePO4) from a 36-cell panel, 3.5 A. Built from parts that several makers sell. No solar-specific IC.

HOW IT WORKS: U1 runs a P-FET buck at about 150 kHz. Three loops share the FB node and the one that asks for the least current wins: battery voltage (14.4 V), panel voltage (held at 17.6 V, near the maximum power point) and charge current (3.5 A).
PANEL SETTING: V = 2.495 V x (1 + R/10.2k), R = 61.9k. This is fixed-voltage maximum power tracking: set it to the panel's Vmp when warm. Panel open-circuit voltage 28 V maximum.
CURRENT SETTING: I = 2.495 V / 71.5k x 1k / 10 mOhm. Keep it at 3.5 A: the inductor saturates at 4.5 A.
REVERSE BLOCKING: this block does not block current from battery to panel. Put IDEAL_PFET between CHG_OUT and the battery, or the battery feeds the control circuit at night. Its drop makes the battery see about 14.37 V when nearly full.
CONSTANT VOLTAGE: it holds 14.4 V for as long as there is sun. Lead-acid needs a drop to about 13.6 V for float and a temperature correction, so let the host handle that, or fit 45.3k for 13.6 V.
TWO GROUNDS: PGND is the panel minus and power-stage return. GND is the battery minus. They join only through the 10 mOhm shunt. Do not connect the panel minus to GND elsewhere, or the current limit stops working.
OVER-TEMPERATURE: TH1 sits by the P-FET. Charging stops at about 90 C and restarts at about 80 C.
GATE RC: 10 R and 1 nF at the P-FET gate. The gate gets 11 V at 18 V input and 17 V at 28 V.
SIMULATED, NOT BUILT: all three loops settle, at 11 to 14.35 V battery and 22 or 28 V open-circuit panel. If the battery is disconnected at full charge, CHG_OUT rises to about 15 V. Start-up peaks at about 5 A.
LAYOUT: input capacitors, P-FET and diode in a tight loop on PGND. Sense the shunt at its pads. POWER NETS are global: rename them per instance.''', 122)
NOTES['BAL_TL431_4S'] = w('''BAL_TL431_4S - passive cell balancer for four Li-ion cells in series (4.2 V type). Four identical stages, one across each cell, built from parts that several makers sell. Use fewer stages for fewer cells.

HOW IT WORKS: when a cell reaches 4.135 V its TL431 turns on the PNP and three 150 R resistors take about 80 mA past that cell, 90 mA in all with the LED and base drive. The other cells catch up. The LED shows which cells are full.
THRESHOLD: V = 2.495 V x (1 + 10k/15.4k) + 2 uA x 10k = 4.135 V, 4.07 to 4.20 V over part tolerance at room temperature. Fit TL431BIDR for half the reference error. For LiFePO4 at 3.6 V change 15.4k to 22.6k 0.1 %.
SIMULATED, NOT BUILT: turn-on takes about 5 mV from off to full current and stays stable with 0.2 to 5 uH of cell wiring.''', 118)
NOTES['BAL_TL431_4S2'] = w('''NOT A PROTECTOR: once a stage is fully on, the cell voltage can still rise. The charger must taper below about 90 mA near full, and a separate protection circuit must stop charging and discharging.
STANDBY DRAIN: 0.2 mA from each cell at 3.9 V, about 1.8 Ah a year, and more just below the threshold. Disconnect it for long storage or use it only while charging.
TAPS: fuse each tap at the cell. Connect GND first, then C1 to C4 in order. A broken tap leaves two stages in series across two cells, so check the taps.
HEAT: 1.5 W with all four stages on. Leave space around the resistors.
POWER NET: GND is the bottom of cell 1 and is global. Rename it per instance.''', 100)
INFO = {'IDEAL_PFET': {'description': 'Ideal diode from common parts: 60 V P-FET, PNP pair, two switching diodes. 5-28 V, 5 A, blocks reverse current and reversed input. No single-source IC. '
        'Power ports IDEAL_IN, IDEAL_OUT, GND are global: rename them per instance.', 'keywords': 'ideal diode reverse polarity P-FET discrete multi-source renewable solar wind hydro',
        'fields': {'MPN1': 'SUD50P06-15L-E3', 'Manufacturer': 'Vishay', 'Package': 'TO-252'}}}
INFO['PIEZO_SSHI'] = {'description': 'Piezo vibration harvester: self-powered P-SSHI switch, low-leakage bridge, 16 V clamped store and a 9 V on / 3.0 V off output switch. Discrete parts only. '
        'Power ports PIEZO_STORE, PIEZO_OUT, GND are global: rename them per instance.', 'keywords': 'piezo vibration energy harvesting SSHI P-SSHI discrete multi-source renewable',
        'fields': {'MPN1': 'BAV199,215', 'Manufacturer': 'Nexperia', 'Package': 'SOT-23'}}
INFO['RECT3_DUMP'] = {'description': 'Three-phase Schottky rectifier and dump-load controller for wind and pico hydro, 12 V (24 V by one resistor), 5 A, with a dump-failed alarm. LM393, TL431 and discrete parts only. '
        'Power ports GEN_DC and GND are global: rename them per instance.', 'keywords': 'wind hydro turbine three phase rectifier dump load diversion controller LM393 TL431 discrete multi-source renewable',
        'fields': {'MPN1': 'LM393DR', 'Manufacturer': 'Texas Instruments', 'Package': 'SOIC-8'}}
INFO['BAL_TL431_4S'] = {'description': 'Passive balancer for four series Li-ion cells: TL431 and PNP shunt per cell, 4.135 V threshold, 90 mA, one LED per cell. No single-source IC. '
        'Power port GND is global: rename it per instance.', 'keywords': 'cell balancer passive shunt TL431 Li-ion 4S battery discrete multi-source renewable',
        'fields': {'MPN1': 'TL431AIDR', 'Manufacturer': 'Texas Instruments', 'Package': 'SOIC-8'}}
NOTES['TEG_JFET'] = w('''TEG_JFET - thermoelectric (heat) harvester that starts from tens of millivolts. Common parts except the transformer, which only two makers sell.

HOW IT WORKS: Q1 conducts at zero gate voltage, so it oscillates with T1 (1:100) from the first millivolts, at about 50 to 70 kHz. C4 and D1 rectify the secondary into the store. U1, U2 and Q3 to Q5 connect TEG_OUT when the store reaches about 3.6 V and disconnect it at 2.93 V, so power comes in bursts.
SIMULATED, NOT BUILT, with a 2 ohm source and a typical JFET: 28 uW into the store at 80 mV open circuit, 41 uW at 100 mV, 114 uW at 200 mV, 192 uW at 300 mV. Core loss was not modelled, so expect less.
START VOLTAGE depends on the pinch-off voltage of Q1: about 30 mV for a 1.2 V part, 70 mV typical (2.9 V), 100 mV worst case (4 V). With a 5 ohm source: 40, 90 and 120 mV. Pick low pinch-off parts for the coldest starts.
Q2 (not fitted): a second JFET doubles the power above about 150 mV but raises the start voltage by 10 to 30 mV.
SOURCE: 2 to 5 ohm module, warm side positive, 300 mV open circuit at most. TEG_IN needs short, wide wiring: 0.1 ohm costs several millivolts. Negative input does no harm but gives no power.''', 118)
NOTES['TEG_JFET2'] = w('''BURST: E = C/2 x (3.6^2 - 2.93^2), about 0.24 mJ, because C5 and C6 keep only about 55 uF each at 3.6 V. Add a capacitor on TEG_STORE for longer bursts. Keep the capacitance on TEG_OUT below a tenth of the store.
SWITCH-ON POINT: U1 is a second 2.93 V detector behind the two diodes of D3, so it moves about -4 mV per degree C.
CLAMP: D2 holds the store near 5.6 V when nothing draws power. It is specified at 50 uA; an ordinary 5.6 V zener leaks too much at this power level.
T1: the Wurth part fits this land turned 90 degrees counter-clockwise. Both windings then swap ends together, so the phase stays right.
GATE RC: Q3, Q4 and Q5 each have a series resistor and capacitor. Q1 and Q2 are JFETs driven by the resonance itself through C3: no series resistor there.
LAYOUT: C1, C2, T1 primary and Q1 in a tight loop. Keep GATE, SEC and AC short and clean the board.
POWER NETS: TEG_IN, TEG_STORE, TEG_OUT and GND are global. Rename them per instance.''', 100)
INFO['TEG_JFET'] = {'description': 'Thermoelectric harvester starting from tens of millivolts: JFET oscillator with 1:100 transformer, diode doubler, and an output switch on at about 3.6 V, off at 2.93 V. Common parts except the transformer (two makers). '
        'Power ports TEG_IN, TEG_STORE, TEG_OUT and GND are global: rename them per instance.', 'keywords': 'thermoelectric TEG heat energy harvesting millivolt JFET step-up oscillator discrete renewable',
        'fields': {'MPN1': 'MMBFJ110', 'Manufacturer': 'onsemi', 'Package': 'SOT-23'}}
INFO['CHG_TL494'] = {'description': 'Solar charger for 12 V batteries, 36-cell panel, 3.5 A: TL494 P-FET buck with panel-voltage, battery-voltage and current loops, TL431 reference, LM358. No single-source IC. '
        'Power ports PV_IN, CHG_OUT, PGND, GND are global: rename them per instance. Use with IDEAL_PFET on the output.', 'keywords': 'solar charger MPPT buck TL494 TL431 LM358 lead-acid LiFePO4 discrete multi-source renewable',
        'fields': {'MPN1': 'TL494IDR', 'Manufacturer': 'Texas Instruments', 'Package': 'SOIC-16'}}
NOTES['BOOST_FC_UC3843'] = w('''BOOST_FC_UC3843 - boost converter for a small hydrogen fuel cell stack, 24 V at about 1 A out. Sized for a 14-cell PEM stack (30 W, 8.4 V at 3.6 A, about 13 V open circuit). Built from parts that several makers sell.

WHY IT IS SPECIAL: a fuel cell that is loaded harder than its gas supply allows is starved, and starved cells reverse and are damaged. Two loops watch the stack, not only the output.
HOLD: when the stack falls to 8.4 V, half of U2 takes over the control voltage and lets the output sag instead. V = 2.5 V x (1 + R/10k), R = 23.7k.
CUT-OFF: below 7.0 V for about 10 ms the other half of U2 stops the converter and opens the stack P-FET. It closes again above about 10 V. Set both levels from the stack maker's data: roughly 0.6 V and 0.5 V per cell.
START: about 0.2 s. The stack must be above about 10.5 V before the load is applied. Keep a hard load off until 24 V is there.
OUTPUT: V = 2.5 V x (1 + 86.6k/10k) = 24.1 V. Peak switch current limit is about 8 A.
SHORTED OUTPUT: a boost cannot block current by itself. The P-FET opens and retries about every 0.1 s, and it heats by about 4 to 8 W while the short lasts. Fit a 3 A fuse or an e-fuse at FC_OUT if a lasting short is possible.
SUPPLY: U1 and U2 run from the stack at first and from the output, through a 12 V follower, afterwards. The stack must stay below 25 V.
GATE RC: 10 R and 1 nF at the boost FET. 47k, 470 nF and 47 nF at the P-FET, so the input capacitors charge at about 3 A.
NOT INCLUDED: gas valve, fan, purge and hydrogen sensor. Those are safety functions of the system.
SIMULATED, NOT BUILT: start, load steps, gas shortage and recovery, overload and short, with both extremes of the controller's supply thresholds.
LAYOUT: boost FET, diode, output ceramics and shunt in a tight loop. Sense the shunt at its pads. Keep the CT and sense parts at U1. POWER NETS are global: rename them per instance.''', 118)
INFO['BOOST_FC_UC3843'] = {'description': 'Fuel cell boost, 14-cell PEM stack to 24 V 1 A: UC3843 current-mode boost with stack-voltage hold loop, starvation cut-off with P-FET disconnect, soft start, LM358. No single-source IC. '
        'Power ports FC_IN, FC_OUT, GND are global: rename them per instance.', 'keywords': 'fuel cell PEM hydrogen boost UC3843 LM358 starvation cut-off discrete multi-source renewable',
        'fields': {'MPN1': 'UC3843BD1013TR', 'Manufacturer': 'STMicroelectronics', 'Package': 'SOIC-8'}}
NOTES['GATEDRV_OPTO3120'] = w('''GATEDRV_OPTO3120 - isolated gate driver for one IGBT or silicon MOSFET, for high-side switches in inverters, wind rectifiers and battery converters. A 3120-type optocoupler and a 1 W SIP converter, both sold by several makers with the same pinout.
OUTPUT: +15 V on, about -9 V off (-6 to -12 V with load and supply). D1 holds the on-level. GD_E is the emitter or source and moves with it. Peak current about 2 A. Not for 5 V or 10 V gates, nor for parts whose gate may not go to -12 V, as with many SiC types.
GATE RC: R6 10 R and C8 1 nF at the gate. Change R6 to set the switching speed, not below 10 R.
LIMIT: gate charge x frequency up to 13 mA, for example 600 nC at 20 kHz. R6 and the 1 W supply set this.
INPUT: GDI_IN high turns the gate on. 3.3 or 5 V logic. An open input keeps the gate off. The LED gets about 10 mA. Allow 0.4 us delay each way and at least 1 us dead time.
ISOLATION: the optocoupler is rated 5 kV RMS, the converter 3 kV DC for one minute. The smallest copper gap is 5.8 mm, at the converter pins. Check this against your safety standard. Put no copper on any layer in the gap.
NOT INCLUDED: short-circuit (desaturation) detection. Do not short GATE to GD_E or the supply for more than 0.5 s.
Simulated, not built. POWER NETS are global: rename GD_12V and GD_E for each driver.''', 135)
INFO['GATEDRV_OPTO3120'] = {'description': 'Isolated gate driver for one IGBT or MOSFET: 3120 optocoupler, 1 W isolated SIP converter, +15 V / -9 V, gate RC and clamp. No single-source IC. '
        'Power ports GD_12V, GD_E, GND are global: rename them per instance.', 'keywords': 'isolated gate driver optocoupler 3120 IGBT MOSFET inverter high side discrete multi-source renewable',
        'fields': {'MPN1': 'FOD3120SDV', 'Manufacturer': 'onsemi', 'Package': 'SMDIP-8'}}
NOTES['TENG_LATCH'] = w('''TENG_LATCH - triboelectric (contact and friction) harvester front end. Experimental. Built from parts that several makers sell.

HOW IT WORKS: a triboelectric generator is a few hundred picofarads charged to hundreds of volts, so almost nothing flows into a 3 V store directly. Here it charges C1 through the bridge first. At about 105 V D3 and D4 fire the latch Q1/Q2, C1 empties through L1 into the store, and the latch lets go when the current ends. No supply is needed: it starts from an empty store.
SIMULATED, NOT BUILT, 300 V peak and 300 pF generator: about 98 uW at 10 Hz against 11 uW for a plain bridge, 18 uW at 2 Hz, about 1 mW at 100 Hz. Real generators and leakage give less.
GENERATOR: open-circuit peak above about 120 V. Below that the latch may never fire. Fit R2 (0 R) for sources from about 70 V: it fires at about 55 V.
LEAKAGE decides everything at slow motion: 1 uA at 105 V stops it at 2 Hz. Clean the board, coat the HV area.
HIGH VOLTAGE: up to about 115 V on HV, PB, NB, SW, A and B with zeners at +5 %. Do not raise D3 and D4: the Wurth L1 is rated 120 V, and it sees HV minus the store. The stored energy is tiny, but it stings and it kills probes and logic pins.''', 118)
NOTES['TENG_LATCH2'] = w('''BURST: about 0.24 mJ per switch-on, because C3 and C4 keep only about 55 uF each at 3.6 V. Add a capacitor on TENG_STORE for longer bursts. Keep the capacitance on TENG_OUT below a tenth of the store.
CURRENT: short pulses of about 0.11 A in Q1, Q2 and L1, 0.2 A with a 3 nF generator. The Nexperia transistors allow 0.2 A for 1 ms: use the onsemi ones for generators above 1 nF.
CLAMP: D6 holds the store near 5.6 V when nothing draws power. It is specified at 50 uA; an ordinary 5.6 V zener leaks too much here.
SWITCH-ON POINT: U1 is a second 2.93 V detector behind the two diodes of D7, so it moves about -4 mV per degree C.
GATE RC: Q3, Q4 and Q5 each have a series resistor and capacitor.
MEASURING: a 10 Mohm probe on HV loads it with 15 uA and stops it. Measure at TENG_STORE.
POWER NETS: TENG_STORE, TENG_OUT and GND are global. Rename them per instance.''', 100)
INFO['TENG_LATCH'] = {'description': 'Triboelectric harvester front end (experimental): 250 V bridge, self-triggering 105 V transistor latch and inductor into a 5.6 V clamped store, output switch on at about 3.6 V, off at 2.93 V. No single-source IC. '
        'Power ports TENG_STORE, TENG_OUT, GND are global: rename them per instance. Reuses the output switch of TEG_JFET.', 'keywords': 'triboelectric TENG energy harvesting high voltage latch MMBTA42 MMBTA92 discrete multi-source renewable',
        'fields': {'MPN1': 'MMBTA42LT1G', 'Manufacturer': 'onsemi', 'Package': 'SOT-23'}}
BLOCKS = {'TENG_LATCH': teng_latch, 'GATEDRV_OPTO3120': gate_opto, 'BOOST_FC_UC3843': boost_fc, 'TEG_JFET': teg_jfet, 'IDEAL_PFET': ideal_pfet, 'PIEZO_SSHI': piezo_sshi, 'RECT3_DUMP': rect3_dump, 'BAL_TL431_4S': bal_tl431, 'CHG_TL494': chg_tl494}
if __name__ == '__main__':
    open(f'{ROOT}/Chinmay_RENEW/Chinmay_RENEW.kicad_sym', 'w').write('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n\t' + opto3120('').strip() + '\n)\n')
    for n, f in BLOCKS.items():
        d = f'{ROOT}/Chinmay_RENEW/Chinmay_RENEW.kicad_blocks/{n}.kicad_block'; os.makedirs(d, exist_ok=True)
        f(False).write(f'{d}/{n}.kicad_sch'); open(f'{d}/{n}.json', 'w').write(json.dumps(INFO[n], indent=2) + '\n')
        if TWIN: os.makedirs(TWIN, exist_ok=True); f(True).write(f'{TWIN}/{n}.kicad_sch')
        print('wrote', n)
