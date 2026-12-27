"""Chinmay_SOLAR design blocks: schematic writer (KiCad 10).
Run: python3 solar_blocks.py <kicad symbols dir> <repo root> [twin dir]
The block keeps references as 'R?'; the annotated twin (for ERC, netlist and layout) goes to [twin dir]."""
import sys, os, re, json, textwrap
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'som')]
import common as C
import sx

_rot = sx.rot
def rot(x, y, a, mirror=None):      # KiCad rotates first, then mirrors on screen
    x, y = _rot(x, y, a)
    return (x, -y) if mirror == 'x' else (-x, y) if mirror == 'y' else (x, y)
sx.rot = rot

SYMDIR, ROOT = sys.argv[1], sys.argv[2]
TWIN = sys.argv[3] if len(sys.argv) > 3 else None

# ---- parts this family adds to the house list ------------------------------------------------
C.CAPS.setdefault('CAP-0603-22P-50V-C0G', ('22pF', '0603C', 'Murata', 'GRM1885C1H220JA01D', 'Samsung', 'CL10C220JB8NNNC', '22pF 50V C0G 0603'))

C.CAPS.setdefault('CAP-0603-220N-50V-X7R', ('220nF', '0603C', 'Murata', 'GRM188R71H224KAC4D', 'Samsung', 'CL10B224KB8NNNC', '220nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-470N-25V-X7R', ('470nF', '0603C', 'Murata', 'GRM188R71E474KA12D', 'Samsung', 'CL10B474KA8NNNC', '470nF 25V X7R 0603'))
C.CAPS.setdefault('CAP-0603-22N-50V-X7R', ('22nF', '0603C', 'Murata', 'GRM188R71H223KA01D', 'Samsung', 'CL10B223KB8NNNC', '22nF 50V X7R 0603'))
C.CAPS.setdefault('CAP-0603-1N-50V-C0G', ('1nF', '0603C', 'Murata', 'GRM1885C1H102JA01D', 'Samsung', 'CL10C102JB8NNNC', '1nF 50V C0G 0603'))
C.CAPS.setdefault('CAP-1206-1U-100V-X7R', ('1uF', '1206C', 'Murata', 'GRM31CR72A105KA01L', 'Samsung', 'CL31B105KCHNNNE', '1uF 100V X7R 1206'))

def P(value, fp, mfr, mpn, mfr2, mpn2, desc, ipn='', ds=''):
    return dict(value=value, fp=fp, mfr=mfr, mpn=mpn, mfr2=mfr2, mpn2=mpn2, desc=desc, ipn=ipn, ds=ds)
R1206, R2010, R0603 = ('Resistor_SMD:R_1206_3216Metric', 'Resistor_SMD:R_2010_5025Metric', C.FP['0603R'])
PARTS = {
 'BQ24650': P('BQ24650RVAR', 'Package_DFN_QFN:Texas_RVA_VQFN-16-1EP_3.5x3.5mm_P0.5mm_EP2.14x2.14mm', 'Texas Instruments', 'BQ24650RVAR',
              'Texas Instruments', 'BQ24650RVAT', 'Synchronous buck solar charge controller, MPPT by input-voltage regulation, 5-28 V in, VQFN-16',
              ds='https://www.ti.com/lit/ds/symlink/bq24650.pdf'),
 'FET': P('SiS468DN', 'Chinmay_Footprints:Vishay_PowerPAK_1212-8_Single', 'Vishay', 'SIS468DN-T1-GE3', '', '',
          'N-MOSFET 80V PowerPAK 1212-8 (house part, also in BUCK_MAX17506)', ds='https://www.vishay.com/docs/63750/sis468dn.pdf'),
 'L6u8': P('6.8uH', 'Inductor_SMD:L_Coilcraft_XAL6060-XXX', 'Coilcraft', 'XAL6060-682MEC', 'Coilcraft', 'XGL6060-682MEC', '6.8uH shielded, 6.56x6.36 mm (house part)'),
 'RSNS': P('10mR', R1206, 'Vishay Dale', 'WSL1206R0100FEA', 'Stackpole', 'CSNL1206FT10L0', '10 mOhm 1% current sense 1206'),
 'DIN': P('PDS1040', 'Diode_SMD:D_PowerDI-5', 'Diodes Inc', 'PDS1040-13', 'Diodes Inc', 'SBR10U45SP5-13', '40V 10A Schottky PowerDI-5, blocks battery to panel current at night'),
 'DBST': P('BAT54', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BAT54WS-7-F', 'onsemi', 'BAT54HT1G', '30V 200mA Schottky SOD-323, bootstrap'),
 'Q7002': P('2N7002', 'Package_TO_SOT_SMD:SOT-23', 'Diodes Inc', '2N7002-7-F', 'onsemi', '2N7002LT1G', '60V N-MOSFET SOT-23, charge disable'),
 'LEDY': P('CHG yellow', 'LED_SMD:LED_0603_1608Metric', 'Lite-On', 'LTST-C191KSKT', 'Kingbright', 'APT1608SYCK', 'Yellow LED 0603'),
 'LEDG': P('DONE green', 'LED_SMD:LED_0603_1608Metric', 'Lite-On', 'LTST-C191KGKT', 'Kingbright', 'APT1608SGC', 'Green LED 0603'),
 'LM74700': P('LM74700-Q1', 'Package_TO_SOT_SMD:SOT-23-6', 'Texas Instruments', 'LM74700QDBVRQ1', 'Texas Instruments', 'LM74700QDBVTQ1',
              'Ideal diode controller, 3.2-65 V, reverse input to -65 V, SOT-23-6', ds='https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf'),
 'FET60': P('DMT6007LFG', 'Package_SON:Diodes_PowerDI3333-8', 'Diodes Inc', 'DMT6007LFG-7', 'Diodes Inc', 'DMT6007LFGQ-7', 'N-MOSFET 60V 8.5 mOhm max at 4.5 V, PowerDI3333-8'),
 'TVS33': P('SMBJ33CA', 'Diode_SMD:D_SMB', 'Littelfuse', 'SMBJ33CA', 'Bourns', 'SMBJ33CA', 'TVS 33V bidirectional 600W SMB'),
 'BQ25570': P('BQ25570', 'Package_DFN_QFN:QFN-20-1EP_3.5x3.5mm_P0.5mm_EP2x2mm', 'Texas Instruments', 'BQ25570RGRR', 'Texas Instruments', 'BQ25570RGRT',
              'Nano-power boost charger with MPPT and buck converter for energy harvesting, 0.1-5.1 V in, VQFN-20', ds='https://www.ti.com/lit/ds/symlink/bq25570.pdf'),
 'L22u': P('22uH', 'Inductor_SMD:L_Coilcraft_LPS4018', 'Coilcraft', 'LPS4018-223MRB', '', '', '22uH shielded 4x4x1.8 mm, boost (datasheet part)'),
 'L10u': P('10uH', 'Inductor_SMD:L_Coilcraft_LPS4018', 'Coilcraft', 'LPS4018-103MRB', '', '', '10uH shielded 4x4x1.8 mm, buck'),
 'BQ7695202': P('BQ7695202', 'Package_QFP:TQFP-48_7x7mm_P0.5mm', 'Texas Instruments', 'BQ7695202PFBR', 'Texas Instruments', 'BQ7695202PFB',
              '3 to 16 cell battery monitor and protector, I2C with CRC, REG1 on at 3.3 V, TQFP-48', ds='https://www.ti.com/lit/ds/symlink/bq76952.pdf'),
 'FET100': P('BSC040N10NS5', 'Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm', 'Infineon', 'BSC040N10NS5ATMA1', 'Infineon', 'BSC035N10NS5ATMA1', 'N-MOSFET 100V 4 mOhm TDSON-8'),
 'SHUNT1M': P('1mR', 'Resistor_SMD:R_2512_6332Metric', 'Bourns', 'CSS2H-2512R-1L00F', 'Stackpole', 'HCS2512FT1L00', '1 mOhm 1% metal element current sense 2512'),
 'DBAT': P('BAT46W', 'Diode_SMD:D_SOD-123', 'Diodes Inc', 'BAT46W-7-F', 'Vishay', 'BAT46W-E3-08', '100V 150mA Schottky SOD-123'),
 'ZG16': P('16V', 'Diode_SMD:D_SOD-323', 'Diodes Inc', 'BZT52C16S-7-F', 'onsemi', 'MM3Z16VT1G', '16V zener SOD-323, gate clamp'),
 'NPN150': P('FCX495', 'Package_TO_SOT_SMD:SOT-89-3', 'Diodes Inc', 'FCX495TA', '', '', '150V 1A NPN SOT-89, REGIN pre-regulator (datasheet part)'),
 'NTC10K': P('10k NTC', R0603, 'Murata', 'NCP18XH103F03RB', 'TDK', 'NTCG163JF103FT1', '10k 1% NTC B3380 0603, FET temperature'),
 'R2R': P('2R', R2010, 'Vishay Dale', 'CRCW20102R00FKEF', 'Yageo', 'RC2010FK-072RL', '2R 1% 0.75W 2010, input hot-plug damper'),
 'R2R2': P('2.2R', R0603, 'Yageo', 'RC0603FR-072R2L', 'Vishay Dale', 'CRCW06032R20FKEA', '2.2R 1% 0603, gate resistor', ipn='RES-0603-2.2R-1%'),
 'R10_1206': P('10R', R1206, 'Yageo', 'RC1206FR-0710RL', 'Vishay Dale', 'CRCW120610R0FKEA', '10R 1% 1206, VCC filter'),
 'R499K01': P('499k 0.1%', R0603, 'Yageo', 'RT0603BRD07499KL', 'Vishay Dale', 'TNPW0603499KBEEA', '499k 0.1% 25ppm 0603'),
 'R100K01': P('100k 0.1%', R0603, 'Yageo', 'RT0603BRD07100KL', 'Vishay Dale', 'TNPW0603100KBEEA', '100k 0.1% 25ppm 0603'),
}
def cap(ipn): return C.cap_fields(ipn)
def res(o):
    d = C.r_fields(o); d['fp'] = R0603; return d

# ---- stock symbols, flattened -----------------------------------------------------------------
_cache = {}
def _raw(lib, name):
    t = _cache.setdefault(lib, open(f'{SYMDIR}/{lib}.kicad_sym', encoding='utf-8').read())
    return _ext(t, name)
def _ext(t, name):
    i = t.index(f'\n\t(symbol "{name}"') + 2
    j = t.index('\n\t)', i) + 3
    return t[i:j]
def stock(lib_id):
    lib, name = lib_id.split(':')
    b = _raw(lib, name)
    assert '(extends' not in b, name
    return b.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)

class Block(sx.Sheet):
    def __init__(self, name, paper, annotate):
        super().__init__(name, paper); self.ann, self.cnt = annotate, {}
    def uid(self, *k):          # independent of the reference, so block and annotated twin share uuids
        self.n += 1; return sx.U(self.name, self.n)
    def ref(self, pre):
        self.cnt[pre] = self.cnt.get(pre, 0) + 1
        return f'{pre}{self.cnt[pre]}' if self.ann else pre + '?'
    def place(self, lib_id, *a, **k):
        if lib_id not in self.libs: self.add_lib(lib_id, stock(lib_id))
        return super().place(lib_id, *a, **k)
    def part(self, lib_id, pre, x, y, d, a=0, ref_at=None, val_at=None, dnp=False):
        props = {'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2'], 'IPN': d['ipn']}
        if ref_at is None:
            if a in (0, 180): ref_at, val_at = (x + 2.54, y - 1.27, 0, 'left'), (x + 2.54, y + 1.27, 0, 'left')
            else:             ref_at, val_at = (x, y - 6.35, 90, None), (x, y - 3.81, 90, None)
        return self.place(lib_id, x, y, self.ref(pre), d['value'], props, a=a, dnp=dnp, fp=d['fp'],
                          ds=d.get('ds', ''), descr=d['desc'], ref_at=ref_at, val_at=val_at)
    def gnd(self, x, y): self.power('GND', x, y)
    def cgnd(self, x, y, d):
        """cap whose top pin is at (x,y), bottom to GND"""
        self.part('Device:C', 'C', x, y + 3.81, d); self.gnd(x, y + 7.62)

def mppt_bq24650(annotate):
    s = Block('MPPT_BQ24650', 'A3', annotate)
    N = 'MPPT_'
    # ---- IC
    ux, uy = 152.4, 101.6
    u = s.part('Battery_Management:BQ24650', 'U', ux, uy, PARTS['BQ24650'],
               ref_at=(142.24, 78.74, 0, 'left'), val_at=(154.94, 78.74, 0, 'left'))
    s.gnd(ux, 124.46)
    by = 50.8                                                   # input bus
    # ---- panel input: damper, MPPT divider, blocking diode
    s.power('PV_IN', 40.64, by); s.wire([(40.64, by), (50.8, by), (66.04, by), (85.09, by)])
    s.wire([(50.8, by), (50.8, 53.34)]); s.junction(50.8, by)
    s.part('Device:R', 'R', 50.8, 57.15, PARTS['R2R']); s.wire([(50.8, 60.96), (50.8, 63.5)])
    s.cgnd(50.8, 63.5, cap('CAP-1210-2U2-100V-X7R'))
    s.wire([(66.04, by), (66.04, 53.34)]); s.junction(66.04, by)
    s.part('Device:R', 'R', 66.04, 57.15, res(499e3))
    s.wire([(66.04, 60.96), (66.04, 62.23), (66.04, 63.5)]); s.junction(66.04, 62.23)
    s.wire([(66.04, 62.23), (71.12, 62.23)]); s.label(N + 'MPPSET', 71.12, 62.23)
    s.part('Device:R', 'R', 66.04, 67.31, res(36e3)); s.gnd(66.04, 71.12)
    s.part('Device:D_Schottky', 'D', 88.9, by, PARTS['DIN'], a=180, ref_at=(88.9, by - 5.08, 0, None), val_at=(88.9, by - 2.54, 0, None))
    qd = 215.9
    s.wire([(92.71, by), (ux, by), (175.26, by), (187.96, by), (200.66, by), (qd, by), (qd, 78.74)])
    s.label(N + 'VIN', 101.6, by)
    # ---- VCC filter
    s.junction(ux, by); s.wire([(ux, by), (ux, 57.15)])
    s.part('Device:R', 'R', ux, 60.96, PARTS['R10_1206'])
    s.wire([(ux, 64.77), (ux, 67.31), (ux, 78.74)]); s.junction(ux, 67.31)
    s.wire([(ux, 67.31), (132.08, 67.31)]); s.cgnd(132.08, 67.31, cap('CAP-0805-1U-50V-X7R'))
    s.label(N + 'VCC', 138.43, 67.31)
    # ---- input caps
    for x, c in ((175.26, 'CAP-1210-10U-50V-X7R'), (187.96, 'CAP-1210-10U-50V-X7R'), (200.66, 'CAP-0603-100N-50V-X7R')):
        s.junction(x, by); s.wire([(x, by), (x, 53.34)]); s.cgnd(x, 53.34, cap(c))
    # ---- half bridge
    fv = dict(ref_at=(218.44, 0, 0, 'left'))
    FET = 'Transistor_FET:SiS415DNT'
    s.part(FET, 'Q', 213.36, 83.82, PARTS['FET'], ref_at=(219.71, 78.74, 0, 'left'), val_at=(219.71, 81.28, 0, 'left'))
    s.part(FET, 'Q', 213.36, 101.6, PARTS['FET'], ref_at=(219.71, 100.33, 0, 'left'), val_at=(219.71, 102.87, 0, 'left'))
    s.gnd(qd, 106.68)
    s.wire([(165.1, 83.82), (185.42, 83.82)]); s.wire([(193.04, 83.82), (203.2, 83.82), (208.28, 83.82)]); s.label(N + 'HIDRV', 170.18, 83.82)
    s.wire([(165.1, 93.98), (195.58, 93.98)]); s.wire([(195.58, 101.6), (203.2, 101.6), (208.28, 101.6)]); s.label(N + 'LODRV', 170.18, 93.98)
    s.wire([(165.1, 86.36), (195.58, 86.36), (195.58, 91.44), (203.2, 91.44), (qd, 91.44)])
    s.label(N + 'SW', 170.18, 86.36)
    s.wire([(qd, 88.9), (qd, 91.44), (qd, 96.52)]); s.junction(qd, 91.44)
    s.wire([(qd, 91.44), (224.79, 91.44)])
    s.part('Device:L', 'L', 228.6, 91.44, PARTS['L6u8'], a=90)
    s.wire([(232.41, 91.44), (237.49, 91.44), (247.65, 91.44)]); s.label(N + 'SRP', 236.22, 91.44)
    s.part('Device:R', 'R', 251.46, 91.44, PARTS['RSNS'], a=90)
    s.wire([(255.27, 91.44), (270.51, 91.44), (283.21, 91.44), (298.45, 91.44), (317.5, 91.44), (325.12, 91.44)])
    s.power('VBAT', 325.12, 91.44)
    for x in (270.51, 283.21):
        s.junction(x, 91.44); s.wire([(x, 91.44), (x, 93.98)]); s.cgnd(x, 93.98, cap('CAP-1210-10U-50V-X7R'))
    # ---- battery voltage divider
    s.junction(298.45, 91.44); s.wire([(298.45, 91.44), (298.45, 93.98)])
    s.part('Device:R', 'R', 298.45, 97.79, PARTS['R499K01'])
    s.wire([(298.45, 101.6), (298.45, 102.87), (298.45, 104.14)]); s.junction(298.45, 102.87)
    s.part('Device:R', 'R', 298.45, 107.95, PARTS['R100K01']); s.gnd(298.45, 111.76)
    s.junction(317.5, 91.44); s.wire([(317.5, 91.44), (317.5, 93.98)])
    s.part('Device:C', 'C', 317.5, 97.79, cap('CAP-0603-22P-50V-C0G'))
    s.wire([(317.5, 101.6), (317.5, 102.87), (298.45, 102.87)])
    s.wire([(298.45, 102.87), (293.37, 102.87)]); s.label(N + 'VFB', 293.37, 102.87, 180)
    # ---- IC right side
    for y, n in ((88.9, 'BTST'), (91.44, 'REGN'), (109.22, 'VFB'), (111.76, 'TS'), (116.84, 'STAT1'), (119.38, 'STAT2')):
        s.wire([(165.1, y), (168.91, y)]); s.label(N + n, 168.91, y)
    s.wire([(165.1, 99.06), (172.72, 99.06), (172.72, 97.79), (181.61, 97.79)])
    s.wire([(165.1, 104.14), (172.72, 104.14), (172.72, 105.41), (181.61, 105.41)])
    s.part('Device:C', 'C', 181.61, 101.6, cap('CAP-0603-100N-50V-X7R'))
    s.label(N + 'SRP', 173.99, 97.79)
    s.wire([(181.61, 105.41), (185.42, 105.41)]); s.power('VBAT', 185.42, 105.41, a=270)
    # ---- IC left side
    s.wire([(139.7, 91.44), (134.62, 91.44), (116.84, 91.44), (111.76, 91.44)]); s.label(N + 'VREF', 111.76, 91.44, 180)
    s.wire([(139.7, 93.98), (134.62, 93.98), (134.62, 91.44)]); s.junction(134.62, 91.44)
    s.junction(116.84, 91.44); s.wire([(116.84, 91.44), (116.84, 93.98)]); s.cgnd(116.84, 93.98, cap('CAP-0603-1U-16V-X7R'))
    s.wire([(139.7, 99.06), (137.16, 99.06)]); s.label(N + 'MPPSET', 137.16, 99.06, 180)
    # ---- bootstrap cell
    y = 154.94
    s.wire([(55.88, y), (60.96, y), (74.93, y)]); s.label(N + 'REGN', 55.88, y, 180)
    s.junction(60.96, y); s.wire([(60.96, y), (60.96, 157.48)]); s.cgnd(60.96, 157.48, cap('CAP-0603-1U-16V-X7R'))
    s.part('Device:D_Schottky', 'D', 78.74, y, PARTS['DBST'], a=180, ref_at=(78.74, y - 5.08, 0, None), val_at=(78.74, y - 2.54, 0, None))
    s.wire([(82.55, y), (97.79, y)]); s.label(N + 'BTST', 83.82, y)
    s.part('Device:C', 'C', 101.6, y, cap('CAP-0603-100N-50V-X7R'), a=90)
    s.wire([(105.41, y), (109.22, y)]); s.label(N + 'SW', 109.22, y)
    # ---- NTC cell
    x = 137.16
    s.wire([(x, 146.05), (x, 143.51)]); s.label(N + 'VREF', x, 143.51)
    s.part('Device:R', 'R', x, 149.86, res(5230)); s.wire([(x, 153.67), (x, 156.21), (x, 157.48)]); s.junction(x, 156.21)
    s.wire([(x, 156.21), (x - 5.08, 156.21)]); s.label(N + 'TS', x - 5.08, 156.21, 180)
    s.part('Device:R', 'R', x, 161.29, res(30100)); s.gnd(x, 165.1)
    # ---- status LEDs
    for x, n, l in ((165.1, 'STAT1', 'LEDY'), (187.96, 'STAT2', 'LEDG')):
        s.wire([(x, 146.05), (x, 143.51)]); s.label(N + 'VREF', x, 143.51)
        s.part('Device:R', 'R', x, 149.86, res(1000)); s.wire([(x, 153.67), (x, 157.48)])
        s.part('Device:LED', 'D', x, 161.29, PARTS[l], a=90, ref_at=(x + 5.08, 160.02, 90, 'right'), val_at=(x + 5.08, 162.56, 90, 'right'))
        s.wire([(x, 165.1), (x, 167.64)]); s.label(N + n, x, 167.64)
    # ---- charge disable
    s.part('Transistor_FET:Q_NMOS_GSD', 'Q', 236.22, 154.94, PARTS['Q7002'], ref_at=(242.57, 153.67, 0, 'left'), val_at=(242.57, 156.21, 0, 'left'))
    s.gnd(238.76, 160.02); s.wire([(238.76, 149.86), (238.76, 147.32)]); s.label(N + 'MPPSET', 238.76, 147.32)
    s.wire([(205.74, 154.94), (208.28, 154.94), (213.36, 154.94)]); s.label(N + 'CE_N', 205.74, 154.94, 180); s.junction(208.28, 154.94)
    s.wire([(208.28, 154.94), (208.28, 157.48)])
    s.part('Device:R', 'R', 208.28, 161.29, res(100e3)); s.gnd(208.28, 165.1)
    # ---- RC at every gate
    s.part('Device:R', 'R', 189.23, 83.82, PARTS['R2R2'], a=90); s.junction(203.2, 83.82); s.part('Device:C', 'C', 203.2, 87.63, cap('CAP-0603-220P-50V-C0G'), ref_at=(205.74, 86.36, 0, 'left'), val_at=(205.74, 88.9, 0, 'left')); s.junction(203.2, 91.44)
    s.part('Device:R', 'R', 195.58, 97.79, PARTS['R2R2']); s.junction(203.2, 101.6); s.cgnd(203.2, 101.6, cap('CAP-0603-220P-50V-C0G'))
    s.part('Device:R', 'R', 217.17, 154.94, res(1e3), a=90); s.wire([(220.98, 154.94), (223.52, 154.94), (231.14, 154.94)]); s.junction(223.52, 154.94); s.cgnd(223.52, 154.94, cap('CAP-0603-1N-50V-C0G'))
    # ---- titles + notes
    for t, x, y in (('PANEL INPUT AND MPP SETPOINT', 38.1, 38.1), ('SYNCHRONOUS BUCK', 175.26, 38.1), ('BOOTSTRAP', 45.72, 139.7),
                    ('BATTERY NTC', 121.92, 137.16), ('STATUS', 165.1, 137.16), ('CHARGE DISABLE', 203.2, 139.7)):
        s.text(t, x, y, 2.0)
    s.text(NOTES, 38.1, 185.42)
    s.text(NOTES2, 218.44, 185.42)
    return s

def ideal_lm74700(annotate):
    s = Block('IDEAL_LM74700', 'A4', annotate)
    N = 'IDEAL_'; ux, uy, by = 116.84, 81.28, 50.8
    u = s.part('Power_Management:LM74700', 'U', ux, uy, PARTS['LM74700'], ref_at=(128.27, 80.01, 0, 'left'), val_at=(128.27, 82.55, 0, 'left'))
    s.gnd(ux, 91.44)
    # main path: source on the input side, drain on the output side
    q = s.place('Transistor_FET:SiS415DNT', ux, 53.34, s.ref('Q'), PARTS['FET60']['value'], {'Manufacturer': 'Diodes Inc', 'MPN1': 'DMT6007LFG-7', 'MFR2': 'Diodes Inc', 'MPN2': 'DMT6007LFGQ-7', 'IPN': ''},
                a=FET_A, mirror=FET_M, fp=PARTS['FET60']['fp'], descr=PARTS['FET60']['desc'], ref_at=(ux, 43.18, 90, None), val_at=(ux, 45.72, 90, None))
    sx_, dx_, g = q['1'], q['5'], q['4']
    assert sx_[0] < ux < dx_[0] and g[1] > 53, (q,)
    s.wire([g, (ux, 60.96), (ux, 62.23)]); s.wire([(ux, 69.85), (ux, 71.12)]); s.label(N + 'GATE', ux, 69.85)
    s.power('PV_IN', 45.72, by); s.wire([(45.72, by), (58.42, by), (73.66, by), (91.44, by), (109.22, by), sx_])
    s.wire([(109.22, by), (109.22, 60.96), (109.22, 71.12)]); s.junction(109.22, by)
    s.wire([dx_, (124.46, by), (144.78, by), (157.48, by), (170.18, by), (180.34, by)]); s.power('PV_OUT', 180.34, by)
    s.wire([(124.46, by), (124.46, 71.12)]); s.junction(124.46, by)
    # TVS and input cap
    s.junction(58.42, by); s.wire([(58.42, by), (58.42, 53.34)])
    s.part('Device:D_TVS', 'D', 58.42, 57.15, PARTS['TVS33'], a=270, ref_at=(60.96, 55.88, 90, 'left'), val_at=(60.96, 58.42, 90, 'left')); s.gnd(58.42, 60.96)
    s.junction(73.66, by); s.wire([(73.66, by), (73.66, 53.34)]); s.cgnd(73.66, 53.34, cap('CAP-0603-100N-100V-X7R'))
    # charge pump cap to ANODE, enable pull-up
    s.junction(91.44, by); s.wire([(91.44, by), (91.44, 74.93)])
    s.part('Device:C', 'C', 91.44, 78.74, cap('CAP-0603-100N-50V-X7R'), ref_at=(88.9, 77.47, 0, 'right'), val_at=(88.9, 80.01, 0, 'right'))
    s.wire([(91.44, 82.55), (91.44, 83.82), (104.14, 83.82)]); s.label(N + 'VCAP', 92.71, 83.82)
    s.power('PV_IN', 78.74, 91.44); s.part('Device:R', 'R', 78.74, 95.25, res(100e3))
    s.wire([(78.74, 99.06), (78.74, 101.6), (101.6, 101.6), (101.6, 86.36), (104.14, 86.36)]); s.junction(78.74, 101.6)
    s.wire([(78.74, 101.6), (71.12, 101.6)]); s.label(N + 'EN', 71.12, 101.6, 180)
    # output caps
    for x, c in ((144.78, 'CAP-0603-100N-100V-X7R'), (157.48, 'CAP-1210-10U-50V-X7R'), (170.18, 'CAP-1210-10U-50V-X7R')):
        s.junction(x, by); s.wire([(x, by), (x, 53.34)]); s.cgnd(x, 53.34, cap(c))
    # RC at the gate
    s.part('Device:R', 'R', ux, 66.04, res(10), ref_at=(ux + 2.54, 63.5, 0, 'left'), val_at=(ux + 2.54, 66.04, 0, 'left')); s.junction(ux, 60.96); s.junction(109.22, 60.96)
    s.part('Device:C', 'C', 113.03, 60.96, cap('CAP-0603-1N-50V-C0G'), a=90, ref_at=(107.95, 59.69, 90, 'left'), val_at=(107.95, 62.23, 90, 'left'))
    s.text(NOTES_ID, 134.62, 78.74 + 20.32)
    return s
FET_A, FET_M = 90, 'y'

def harvest_bq25570(annotate):
    s = Block('HARVEST_BQ25570', 'A3', annotate)
    N = 'HARV_'; ux, uy = 127.0, 101.6; L, Rr = ux - 15.24, ux + 15.24
    s.part('Battery_Management:BQ25570', 'U', ux, uy, PARTS['BQ25570'], ref_at=(130.81, 119.38, 0, 'left'), val_at=(130.81, 121.92, 0, 'left'))
    s.gnd(ux, 119.38)
    # harvester input, boost inductor
    y = 73.66
    s.power('HARV_IN', 60.96, y); s.wire([(60.96, y), (71.12, y), (78.74, y), (ux - 2.54, y), (ux - 2.54, 83.82)])
    s.junction(71.12, y); s.wire([(71.12, y), (71.12, 76.2)]); s.cgnd(71.12, 76.2, cap('CAP-0603-4U7-10V-X5R'))
    s.junction(78.74, y); s.wire([(78.74, y), (78.74, 88.9), (86.36, 88.9)])
    s.part('Device:L', 'L', 90.17, 88.9, PARTS['L22u'], a=90); s.wire([(93.98, 88.9), (L, 88.9)]); s.label(N + 'LBOOST', 96.52, 88.9)
    # VSTOR
    y = 53.34
    s.wire([(ux, 83.82), (ux, y), (111.76, y), (99.06, y), (88.9, y)]); s.label(N + 'VSTOR', 88.9, y, 180)
    for x, c in ((111.76, 'CAP-0603-10N-50V-X7R'), (99.06, 'CAP-0603-4U7-10V-X5R')):
        s.junction(x, y); s.cgnd(x, y, cap(c))
    # storage element
    y = 73.66
    s.wire([(ux + 2.54, 83.82), (ux + 2.54, y), (175.26, y), (187.96, y)]); s.power('HARV_BAT', 187.96, y)
    s.junction(175.26, y); s.cgnd(175.26, y, cap('CAP-1210-100U-6V3-X5R'))
    # buck
    y = 88.9
    s.wire([(Rr, y), (161.29, y)]); s.label(N + 'LBUCK', Rr + 1.27, y); s.part('Device:L', 'L', 165.1, y, PARTS['L10u'], a=90)
    s.wire([(168.91, y), (173.99, y), (184.15, y), (196.85, y)]); s.power('HARV_3V3', 196.85, y)
    s.wire([(Rr, 93.98), (173.99, 93.98), (173.99, y)]); s.junction(173.99, y)
    s.junction(184.15, y); s.cgnd(184.15, y, cap('CAP-1210-22U-25V-X7R'))
    # labels on the IC
    for yy, n in ((99.06, 'VBAT_OK'), (104.14, 'VRDIV'), (106.68, 'OK_HYST'), (109.22, 'OK_PROG'), (111.76, 'VBAT_OV'), (114.3, 'VOUT_SET')):
        s.wire([(Rr, yy), (Rr + 2.54, yy)]); s.label(N + n, Rr + 2.54, yy)
    for yy, n in ((99.06, 'VOC_SAMP'), (104.14, 'EN_N'), (106.68, 'VOUT_EN')):
        s.wire([(L, yy), (L - 2.54, yy)]); s.label(N + n, L - 2.54, yy, 180)
    s.wire([(L, 114.3), (92.71, 114.3)]); s.label(N + 'VREF_SAMP', 93.98, 114.3); s.cgnd(92.71, 114.3, cap('CAP-0603-10N-50V-X7R'))
    # threshold dividers
    y = 96.52; xs = (242.57, 270.51, 298.45)
    s.wire([(231.14, y), *[(x, y) for x in xs]]); s.label(N + 'VRDIV', 231.14, y, 180)
    for x in xs[:2]: s.junction(x, y)
    for x, vals, names in ((xs[0], (7.32e6, 5.62e6), ('VBAT_OV',)), (xs[1], (1.07e6, 7.68e6, 4.42e6), ('OK_HYST', 'OK_PROG')), (xs[2], (8.25e6, 4.75e6), ('VOUT_SET',))):
        yy = y
        for i, v in enumerate(vals):
            s.part('Device:R', 'R', x, yy + 3.81, res(v)); yy += 7.62
            if i < len(names):
                s.wire([(x, yy), (x, yy + 2.54)]); yy += 2.54
                s.wire([(x, yy), (x - 2.54, yy)]); s.junction(x, yy); s.label(N + names[i], x - 2.54, yy, 180)
        s.gnd(x, yy)
    # straps
    y = 142.24
    s.wire([(58.42, y), (58.42, y - 2.54)]); s.label(N + 'VSTOR', 58.42, y - 2.54); s.part('Device:R', 'R', 58.42, y + 3.81, res(0))
    s.wire([(58.42, y + 7.62), (58.42, y + 10.16)]); s.wire([(58.42, y + 10.16), (55.88, y + 10.16)]); s.junction(58.42, y + 10.16); s.label(N + 'VOC_SAMP', 55.88, y + 10.16, 180)
    s.part('Device:R', 'R', 58.42, y + 13.97, res(0), dnp=True); s.gnd(58.42, y + 17.78)
    s.wire([(88.9, y), (88.9, y - 2.54)]); s.label(N + 'VBAT_OK', 88.9, y - 2.54); s.part('Device:R', 'R', 88.9, y + 3.81, res(0))
    s.wire([(88.9, y + 7.62), (88.9, y + 10.16)]); s.label(N + 'VOUT_EN', 88.9, y + 10.16)
    s.wire([(114.3, y), (114.3, y - 2.54)]); s.label(N + 'EN_N', 114.3, y - 2.54); s.part('Device:R', 'R', 114.3, y + 3.81, res(10e6)); s.gnd(114.3, y + 7.62)
    for t, x, yy in (('THRESHOLDS', 231.14, 88.9), ('MPP: 80 % OR 50 %', 40.64, 132.08), ('LOAD GATE', 86.36, 132.08), ('ENABLE', 111.76, 132.08)): s.text(t, x, yy, 1.8)
    s.text(NOTES_HV, 142.24, 137.16)
    return s

def w(s, n=100): return '\n'.join('\n'.join(textwrap.wrap(p, n)) for p in s.strip().split('\n'))
NOTES = w('''MPPT_BQ24650 - solar battery charger, constant-voltage MPPT, for a 36-cell (12 V class) panel and a 3S Li-ion pack, 4 A.

INPUT: panel Vmp 17.8 V, Voc up to 28 V (VCC absolute maximum 33 V). VMPP = 1.2 V x (1 + 499k/36k) = 17.8 V. Change the 36k for another panel.
CHARGE VOLTAGE: VBAT = 2.1 V x (1 + 499k/100k) = 12.58 V (4.19 V per cell). For 4S LiFePO4 at 14.4 V fit 590k; the 0.1 % divider keeps the total error near 0.7 %.
CHARGE CURRENT: 40 mV / 10 mR = 4 A. Precharge and termination are 0.4 A. For 2 A use 20 mR, 10 uH and 15 uF.
LC: 6.8 uH with 20 uF nominal gives 13.6 kHz. The datasheet asks for 12 to 17 kHz. Ripple at 17.8 V in, 12.6 V out, 600 kHz is about 0.9 A.
NTC: fit a 10k 103AT thermistor from MPPT_TS to GND in the pack. Window is about 0 to 45 C. Charging stays off with the thermistor missing.
CE_N: low or open = charge, high = disable. 3.3 V logic drives it.
GATE RC: 2.2 R and 220 pF at Q1 and Q2 damp ringing. Keep them small: the BQ24650 dead time is only 30 ns. 1k and 1 nF filter the Q3 gate.
STAT1 on = charging, STAT2 on = done, both off = fault, sleep or no battery. LEDs run from the 3.3 V VREF so a 3.3 V MCU can read STAT1 and STAT2.''')
NOTES2 = w('''LAYOUT (datasheet section 11): keep the CIN, Q1, Q2 loop as small as possible on the top layer. Keep SW copper short and wide. Route SRP and SRN as a Kelvin pair from the inside edges of the 10 mR shunt. Put the VCC, VREF, REGN and bootstrap parts at their pins. Tie analog and power ground under the thermal pad and use thermal vias.

POWER NETS: PV_IN, VBAT and GND are global power ports. Rename PV_IN and VBAT if two chargers share a design.

BATTERY SAFETY: this block does not protect the pack. Use a pack with its own protection or a battery monitor block.

SOURCE: TI BQ24650 datasheet SLUSA75B, typical application and Table 1 (4 A column).''')

NOTES_ID = w('''IDEAL_LM74700 - ideal diode for a solar panel, battery or adapter input. Replaces a series Schottky, blocks reverse current and reverse polarity.

RATING: 5 to 28 V in, 5 A. At 4 A the FET drops under 35 mV (0.14 W) against about 0.45 V (1.8 W) for a 10 A Schottky.
EN: pulled up to PV_IN through 100k, so the diode is always on. Pull it low with an open-drain switch rated for the input voltage. With EN low the FET body diode still conducts, so this is not a load switch.
VCAP: 100 nF is more than ten times the FET input capacitance plus C6, as the datasheet asks.
GATE RC: 10 R and 1 nF add about 0.1 us to the 0.75 us reverse turn-off. Do not raise them much.
TVS: SMBJ33CA is bidirectional so a reversed panel does not short through it.
OUTPUT: 20 uF nominal. Add bulk capacitance near the load if it draws pulses.

LAYOUT: ANODE, GATE and CATHODE go straight to the FET source, gate and drain. Keep R2 and C6 at the gate and the trace short. Keep the VCAP capacitor away from the FET, because heat lowers its value.
POWER NETS: PV_IN, PV_OUT and GND are global. Rename them per instance.
SOURCE: TI LM74700-Q1 datasheet SNOSD17G, 12 V typical application.''', 78)

NOTES_HV = w('''HARVEST_BQ25570 - energy harvester for a small solar cell or TEG. Charges one Li-ion cell and makes 3.3 V for a sensor node.

INPUT: 0.1 to 5.1 V while running, about 0.6 V to cold start. 5.5 V absolute maximum and 510 mW peak, so a 6 V panel needs a clamp.
CHARGE LIMIT: 1.5 x 1.21 V x (1 + 7.32M/5.62M) = 4.18 V.
VBAT_OK: rises at 1.21 V x (1 + 8.75M/4.42M) = 3.61 V, falls at 1.21 V x (1 + 7.68M/4.42M) = 3.31 V.
OUTPUT: 1.21 V x (1 + 8.25M/4.75M) = 3.31 V, 100 mA. It follows the battery down when the cell is below about 3.5 V.
LOAD GATE: VBAT_OK drives VOUT_EN, so the load starts only on a charged cell. Remove the 0R to drive VOUT_EN from a host.
EN_N: low = run. High (at the battery voltage) = ship mode; replace the 10M then, as it draws 0.4 uA.
MPP: 0R to VSTOR gives 80 % of Voc for solar. For a TEG fit the other 0R instead (50 %). Never fit both.
CHARGED CELL: connect the harvester first, or discharge VSTOR first. Otherwise the battery switch can stay off until input power arrives.
BATTERY SAFETY: use a cell with its own protection.

LAYOUT: CBYP, CSTOR and CIN at the pins, then the inductors. No top ground pour near the megohm dividers and CREF. Clean flux off well.
POWER NETS: HARV_IN, HARV_BAT, HARV_3V3 and GND are global. Rename them per instance.
SOURCE: TI BQ25570 datasheet SLUSBH2G, solar application circuit.''', 92)

def bms_bq76952(annotate):
    s = Block('BMS_BQ76952', 'A3', annotate)
    N = 'BMS_'; ux, uy = 172.72, 147.32; L, Rt = ux - 20.32, ux + 20.32
    c220, r = cap('CAP-0603-220N-50V-X7R'), lambda x, y, d, **k: s.part('Device:R', 'R', x, y, d, **k)
    # ---- cell input filters, one row per tap
    x0, xr, xa, xb, xl = 40.64, 52.07, 63.5, 78.74, 88.9
    for n in range(16, -1, -1):
        y = 45.72 + (16 - n) * 7.62
        if n == 16: s.wire([(x0, y), (x0, y - 2.54)]); s.power('BMS_BATP', x0, y - 2.54); s.wire([(x0, y), (xr - 3.81, y)])
        elif n == 0: s.wire([(x0, y), (x0, y + 2.54)]); s.gnd(x0, y + 2.54); s.wire([(x0, y), (xr - 3.81, y)])
        else: s.wire([(x0, y), (xr - 3.81, y)]); s.label(f'{N}CELL{n}', x0, y, 180)
        r(xr, y, res(33), a=90, ref_at=(xr - 2.54, y - 2.54, 90, None), val_at=(xr + 3.81, y - 2.54, 90, None))
        s.wire([(xr + 3.81, y), (xa, y), (xb, y), (xl, y)]); s.label(f'{N}VC{n}', xl, y)
        cx = xa if n % 2 else xb
        s.part('Device:C', 'C', cx, y + 3.81, c220)                 # to the tap below; VC1-VC0 as well
        for q in ((cx, y),) + (((cx, y + 7.62),) if n else ()): s.junction(*q)
        if n == 0: s.gnd(cx, y + 7.62)
    # ---- monitor
    s.part('Battery_Management:BQ76952PFB', 'U', ux, uy, PARTS['BQ7695202'], ref_at=(ux + 3.81, 193.04, 0, 'left'), val_at=(ux + 3.81, 195.58, 0, 'left'))
    s.gnd(ux, 193.04)
    left = {**{f'VC{n}': 40.64 - (16 - n) * 2.54 for n in range(17)}, 'SRN': -5.08, 'SRP': -7.62, 'TS1': -12.7, 'TS2_WAKE': -15.24, 'TS3': -17.78, 'RST_SHUT': -22.86}
    for n, py in left.items():
        y = round(uy - py, 2); s.wire([(L, y), (L - 2.54, y)]); s.label(N + n, L - 2.54, y, 180)
    right = {'CHG': 30.48, 'DSG': 27.94, 'PACK': 22.86, 'LD': 17.78, 'BREG': 5.08, 'REGIN': 0, 'REG2': -5.08, 'REG18': -7.62, 'CFETOFF': -12.7, 'SDA': -17.78, 'SCL': -20.32,
             'ALERT': -25.4, 'DDSG': -30.48, 'DCHG': -33.02, 'DFETOFF': -35.56}
    for n, py in right.items():
        y = round(uy - py, 2); s.wire([(Rt, y), (Rt + 2.54, y)]); s.label(N + n, Rt + 2.54, y)
    y = uy + 2.54; s.wire([(Rt, y), (Rt + 17.78, y)]); s.power('BMS_3V3', Rt + 17.78, y, a=270)
    for py in (35.56, 12.7, 10.16, -15.24): s.nc(Rt, round(uy - py, 2))
    # ---- BAT supply and charge pump
    y = 83.82
    s.power('BMS_BATP', 116.84, y); s.wire([(116.84, y), (121.92, y)])
    s.part('Device:D_Schottky', 'D', 125.73, y, PARTS['DBAT'], a=180, ref_at=(125.73, y - 5.08, 0, None), val_at=(125.73, y - 2.54, 0, None))
    s.wire([(129.54, y), (134.62, y)]); r(138.43, y, res(100), a=90)
    s.wire([(142.24, y), (154.94, y), (ux, y), (198.12, y)]); s.wire([(ux, y), (ux, 101.6)]); s.junction(ux, y); s.label(N + 'BAT', 143.51, y)
    s.junction(154.94, y); s.cgnd(154.94, y, cap('CAP-1206-1U-100V-X7R'))
    s.part('Device:C', 'C', 198.12, y + 3.81, cap('CAP-0603-470N-25V-X7R')); s.wire([(198.12, y + 7.62), (198.12, 106.68), (Rt, 106.68)]); s.label(N + 'CP1', 198.12, 96.52)
    # ---- power path
    y = 53.34; xc, xd = 256.54, 299.72
    F = 'Transistor_FET:SiS415DNT'; d = PARTS['FET100']
    def fet(x, mir):
        return s.place(F, x, y + 2.54, s.ref('Q'), d['value'], {'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2'], 'IPN': ''}, a=90, mirror=mir,
                       fp=d['fp'], descr=d['desc'], ref_at=(x, y - 7.62, 90, None), val_at=(x, y - 5.08, 90, None))
    q1, q2 = fet(xc, 'y'), fet(xd, None)
    assert q1['1'][0] < xc < q1['5'][0] and q2['5'][0] < xd < q2['1'][0], (q1, q2)
    gc = []
    for q, x, sg, nm, rail in ((q1, xc, -1, 'CHG', 'BMS_BATP'), (q2, xd, 1, 'DSG', 'BMS_PACKP')):
        xz, xr2, xg, xe = x + sg * 20.32, x + sg * 10.16, x + sg * 30.48, x + sg * 35.56
        gc.append((xg, y)); s.wire([q['1'], (xr2, y), (xz, y), (xg, y), (xe, y)]); s.power(rail, xe, y); s.junction(xr2, y); s.junction(xz, y)
        g = q['4']; yg = y + 15.24
        s.wire([g, (x, yg), (x, yg + 2.54)]); s.junction(x, yg)
        s.wire([(xr2, y), (xr2, y + 3.81)]); r(xr2, y + 7.62, res(10e6)); s.wire([(xr2, y + 11.43), (xr2, yg)])
        s.wire([(xz, y), (xz, y + 3.81)]); s.part('Device:D_Zener', 'D', xz, y + 7.62, PARTS['ZG16'], a=90, ref_at=(xz + 2.54, y + 6.35, 90, 'right'), val_at=(xz + 2.54, y + 8.89, 90, 'right'))
        s.wire([(xg, y + 11.43), (xg, yg), (xz, yg)]); s.junction(xz, yg); s.wire([(xz, y + 11.43), (xz, yg), (xr2, yg)]); s.wire([(xr2, yg), (x, yg)]); s.junction(xr2, yg)
        r(x, yg + 6.35, res(5100)); s.wire([(x, yg + 10.16), (x, yg + 12.7)]); s.label(N + nm, x, yg + 12.7)
        s.label(N + nm + '_G', x + 0.0, yg - 1.27)
    s.wire([q1['5'], q2['5']]); s.label(N + 'CD', 271.78, y)
    # ---- pack sense, ESD caps
    for x, n in ((350.52, 'PACK'), (363.22, 'LD')):
        s.power('BMS_PACKP', x, 53.34); r(x, 57.15, res(10e3)); s.wire([(x, 60.96), (x, 63.5)]); s.label(N + n, x, 63.5)
    for x, a, b in ((375.92, 'BMS_PACKP', 'BMS_PACKN'), (391.16, 'BMS_BATP', 'BMS_PACKP')):
        s.power(a, x, 53.34); s.part('Device:C', 'C', x, 57.15, cap('CAP-0603-100N-100V-X7R')); s.part('Device:C', 'C', x, 64.77, cap('CAP-0603-100N-100V-X7R'))
        s.wire([(x, 68.58), (x, 72.39), (x + 2.54, 72.39)]); s.power(b, x + 2.54, 72.39, a=270)
    # ---- pre-regulator
    x = 259.08; y = 109.22
    s.wire([(x, y), (x, y - 2.54)]); s.label(N + 'CD', x, y - 2.54)
    s.part('Device:D_Schottky', 'D', x, y + 3.81, PARTS['DBAT'], a=90, ref_at=(x + 2.54, y + 2.54, 90, 'right'), val_at=(x + 2.54, y + 5.08, 90, 'right'))
    s.wire([(x, y + 7.62), (x, y + 10.16)]); r(x, y + 13.97, res(300)); s.wire([(x, y + 17.78), (x, y + 20.32), (x, y + 22.86)]); s.junction(x, y + 20.32)
    s.wire([(x, y + 20.32), (x + 15.24, y + 20.32)]); s.cgnd(x + 15.24, y + 20.32, cap('CAP-1206-1U-100V-X7R'))
    qn = s.part('Transistor_BJT:Q_NPN_BCE', 'Q', x - 2.54, y + 27.94, PARTS['NPN150'], ref_at=(x + 3.81, y + 29.21, 0, 'left'), val_at=(x + 3.81, y + 31.75, 0, 'left'))
    s.wire([(x - 7.62, y + 27.94), (x - 12.7, y + 27.94)]); s.label(N + 'BREG', x - 12.7, y + 27.94, 180)
    s.wire([(x, y + 33.02), (x, y + 35.56)]); s.cgnd(x, y + 35.56, cap('CAP-0603-22N-50V-X7R')); s.junction(x, y + 35.56); s.wire([(x, y + 35.56), (x - 12.7, y + 35.56)]); s.label(N + 'REGIN', x - 12.7, y + 35.56, 180)
    # ---- LDO caps
    y = 109.22
    s.power('BMS_3V3', 304.8, y); s.cgnd(304.8, y, cap('CAP-0603-1U-16V-X7R'))
    for x, n, c in ((322.58, 'REG2', 'CAP-0603-1U-16V-X7R'), (340.36, 'REG18', 'CAP-0603-2U2-10V-X7R')):
        s.wire([(x, y), (x, y - 2.54)]); s.label(N + n, x, y - 2.54); s.cgnd(x, y, cap(c))
    # ---- FET temperature
    x = 363.22; s.wire([(x, y), (x, y - 2.54)]); s.label(N + 'TS3', x, y - 2.54); s.part('Device:Thermistor_NTC', 'RT', x, y + 3.81, PARTS['NTC10K'], ref_at=(x + 3.81, y + 2.54, 0, 'left'), val_at=(x + 3.81, y + 5.08, 0, 'left')); s.gnd(x, y + 7.62)
    # ---- host pulls
    y = 142.24
    for x, n in ((304.8, 'SDA'), (322.58, 'SCL'), (340.36, 'ALERT')):
        s.power('BMS_3V3', x, y); r(x, y + 3.81, res(10e3)); s.wire([(x, y + 7.62), (x, y + 10.16)]); s.label(N + n, x, y + 10.16)
    y = 167.64
    for x, n in ((304.8, 'RST_SHUT'), (322.58, 'CFETOFF'), (340.36, 'DFETOFF')):
        s.wire([(x, y), (x, y - 2.54)]); s.label(N + n, x, y - 2.54); r(x, y + 3.81, res(10e3)); s.gnd(x, y + 7.62)
    # ---- current sense
    y = 203.2
    s.gnd(233.68, y + 2.54); s.wire([(233.68, y + 2.54), (233.68, y), (241.3, y), (246.38, y)]); s.part('Device:R', 'R', 250.19, y, PARTS['SHUNT1M'], a=90)
    s.wire([(254.0, y), (259.08, y), (266.7, y)]); s.power('BMS_PACKN', 266.7, y, a=270)
    for x, n in ((241.3, 'SRP'), (259.08, 'SRN')):
        s.junction(x, y); r(x, y - 6.35 - 3.81, res(100), ref_at=(x + 2.54, y - 11.43, 0, 'left'), val_at=(x + 2.54, y - 8.89, 0, 'left')); s.wire([(x, y), (x, y - 6.35)]); s.wire([(x, y - 13.97), (x, y - 17.78), (x, y - 20.32)]); s.junction(x, y - 17.78); s.label(N + n, x, y - 20.32)
    s.wire([(241.3, y - 17.78), (246.38, y - 17.78)]); s.part('Device:C', 'C', 250.19, y - 17.78, cap('CAP-0603-100N-50V-X7R'), a=90, ref_at=(250.19, y - 13.97, 90, None), val_at=(250.19, y - 11.43, 90, None)); s.wire([(254.0, y - 17.78), (259.08, y - 17.78)])
    for t, x, yy in (('CELL TAPS', 33.02, 33.02), ('SUPPLY AND CHARGE PUMP', 111.76, 71.12), ('CHARGE AND DISCHARGE FETS', 226.06, 38.1), ('PACK SENSE AND ESD', 340.36, 38.1),
                     ('REGIN PRE-REGULATOR', 243.84, 99.06), ('LDO CAPS AND FET TEMPERATURE', 299.72, 99.06), ('HOST PULLS', 299.72, 134.62), ('CURRENT SENSE', 233.68, 175.26)): s.text(t, x, yy, 1.8)
    for x, yc in gc:                                            # RC at each gate: 1 nF gate to source behind the 5.1k
        s.junction(x, yc); s.wire([(x, yc), (x, yc + 3.81)]); s.part('Device:C', 'C', x, yc + 7.62, cap('CAP-0603-1N-50V-C0G'))
    s.text(NOTES_BMS, 33.02, 205.74); s.text(NOTES_BMS2, 299.72, 185.42)
    return s

NOTES_BMS = w('''BMS_BQ76952 - battery monitor and protector for a 16-cell lithium pack (48 V storage). Measures every cell, balances, and opens the pack on a fault.

VARIANT: BQ7695202, I2C with CRC and REG1 on at 3.3 V. The plain BQ76952 starts with REG1 off, so its pull-ups would be dead.
CELLS: CELL1 to CELL15 are the taps, BMS_BATP is cell 16 plus, GND is cell 1 minus. For fewer cells short unused VC pins to the next one. Keep cells 1, 2 and 16.
BALANCING: 33 R in each tap. The datasheet allows 20 to 100 R.
FETS: 100 V, 4 mOhm. Planned for 15 A: about 0.9 W in each FET. Use more FETs in parallel for higher current.
FET DRIVE: 5.1k and 1 nF at each gate filter the drive, slow the turn-off and limit the kick from cable inductance. Check short-circuit turn-off on the bench. Add a TVS at the pack terminals.
SHUNT: 1 mOhm. Its temperature coefficient should be 50 ppm or better.''', 105)
NOTES_BMS2 = w('''REG1: 3.3 V for the host. Keep it under 10 mA at 16 cells, as the NPN burns the difference (0.6 W at 10 mA).
TS1: fit a 10k 103AT thermistor to GND at the cells. RT1 reads the FETs.
WAKE: pull TS2_WAKE to GND for a moment to leave shutdown.
GROUND: GND is the cell side of the shunt. The load and charger return to BMS_PACKN, never to GND.
NOT USED: FUSE, PCHG, PDSG, HDQ. There is no precharge path.
SETUP: protection limits are registers. Set them before relying on the protection.

LAYOUT: Kelvin traces from the inside of the shunt pads to R, C and SRP/SRN. REG18 capacitor at its pin.
POWER NETS: BMS_BATP, BMS_PACKP, BMS_PACKN, BMS_3V3 and GND are global. Rename them per instance.
SOURCE: TI BQ76952 datasheet SLUSE13B, figures 16-1 to 16-3.''', 88)

INFO = {'BMS_BQ76952': {
  'description': '16-cell battery monitor and protector, BQ7695202 (I2C, CRC), cell filters, 1 mOhm shunt, high-side 100 V charge and discharge FETs, 3.3 V output. '
                 'Power-port nets BMS_BATP, BMS_PACKP, BMS_PACKN and BMS_3V3 are global: rename per instance.',
  'keywords': 'bms battery monitor protector bq76952 16s lifepo4 li-ion storage balancing renewable',
  'fields': {'MPN1': 'BQ7695202PFBR', 'Manufacturer': 'Texas Instruments', 'Package': 'TQFP-48 7x7mm'}},
 'HARVEST_BQ25570': {
  'description': 'Energy harvester, BQ25570 boost charger with MPPT and 3.3 V buck, single Li-ion cell 4.18 V, load gated by VBAT_OK. '
                 'Power-port nets HARV_IN, HARV_BAT and HARV_3V3 are global: rename per instance.',
  'keywords': 'energy harvesting solar teg mppt bq25570 li-ion supercap nano power renewable',
  'fields': {'MPN1': 'BQ25570RGRR', 'Manufacturer': 'Texas Instruments', 'Package': 'VQFN-20 3.5x3.5mm'}},
 'IDEAL_LM74700': {
  'description': 'Ideal diode / reverse polarity protection, LM74700-Q1 with 60 V N-FET, 5-28 V, 5 A, bidirectional input TVS. '
                 'Power-port nets PV_IN and PV_OUT are global: rename per instance.',
  'keywords': 'ideal diode reverse polarity oring solar panel battery lm74700 renewable',
  'fields': {'MPN1': 'LM74700QDBVRQ1', 'Manufacturer': 'Texas Instruments', 'Package': 'SOT-23-6'}},
 'MPPT_BQ24650': {
  'description': 'Solar MPPT battery charger, BQ24650 synchronous buck, 17.8 V MPP input, 3S Li-ion 12.6 V at 4 A, NTC, status LEDs. '
                 'Reuses house FET SiS468DN and inductor XAL6060-682. Power-port nets PV_IN and VBAT are global: rename per instance.',
  'keywords': 'solar mppt charger bq24650 li-ion lifepo4 buck renewable photovoltaic',
  'fields': {'MPN1': 'BQ24650RVAR', 'Manufacturer': 'Texas Instruments', 'Package': 'VQFN-16 3.5x3.5mm'}}}
BLOCKS = {'MPPT_BQ24650': mppt_bq24650, 'IDEAL_LM74700': ideal_lm74700, 'HARVEST_BQ25570': harvest_bq25570, 'BMS_BQ76952': bms_bq76952}

if __name__ == '__main__':
    for n, f in BLOCKS.items():
        d = f'{ROOT}/Chinmay_SOLAR/Chinmay_SOLAR.kicad_blocks/{n}.kicad_block'
        os.makedirs(d, exist_ok=True)
        f(False).write(f'{d}/{n}.kicad_sch')
        open(f'{d}/{n}.json', 'w').write(json.dumps(INFO[n], indent=2) + '\n')
        if TWIN:
            os.makedirs(TWIN, exist_ok=True); f(True).write(f'{TWIN}/{n}.kicad_sch')
        print('wrote', n)
