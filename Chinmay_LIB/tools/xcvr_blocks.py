"""Transceiver design blocks with EMC provisions (CAN FD, RS-485/422, SPI Ethernet, USB 2.0 HS ULPI PHY).
Each interface has one reusable EMC sub-block (Chinmay_EMC) that every transceiver block embeds unchanged."""
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import proc_core_blocks as P  # from PR 6 (Chinmay_LIB/tools/proc_core_blocks.py)
from proc_core_blocks import BB, embed, place_ic, place_passives, C, R, SW, U, LAB, set_props
import symx, common as CM, gen
OUT = os.environ.get('XCVR_OUT', os.path.join(HERE, 'out_xcvr'))  # generated here, then copied into the repo
KS = os.environ.get('KICAD_SYMBOL_DIR', 'C:/Program Files/KiCad/10.0/share/kicad/symbols/')  # stock KiCad symbol libraries
REPO = P.REPO
XT = f'{REPO}/Chinmay_XTAL/Chinmay_XTAL.kicad_blocks'
CM.CAPS.setdefault('CAP-0603-4N7-50V-X7R', ('4.7nF', '0603C', 'Murata', 'GRM188R71H472KA01D', 'Samsung', 'CL10B472KB8NNNC', '4.7nF 50V X7R 0603'))
CM.CAPS.setdefault('CAP-0603-100P-50V-C0G', ('100pF', '0603C', 'Murata', 'GRM1885C1H101JA01D', 'Samsung', 'CL10C101JB8NNNC', '100pF 50V C0G 0603'))
C100, C1U, C4U7, C10U = 'CAP-0603-100N-50V-X7R', 'CAP-0603-1U-16V-X7R', 'CAP-0603-4U7-10V-X5R', 'CAP-1206-10U-25V-X7R'

# ---------------------------------------------------------------- symbols
def flat(path, name):
    """flatten an extends chain (any depth); returns symbol text named `name` (no lib prefix)"""
    d = symx.extract(path, name); m = re.search(r'\(extends "([^"]*)"\)', d)
    if not m: return d
    base = flat(path, m.group(1)); bn = m.group(1)
    t = base.replace(f'(symbol "{bn}"', f'(symbol "{name}"', 1).replace(f'(symbol "{bn}_', f'(symbol "{name}_')
    for k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description', 'ki_keywords', 'ki_fp_filters'):
        v = symx.prop(d, k)
        if v is not None and re.search(r'\(property "%s" ' % k, t):
            t = re.sub(r'(\(property "%s" )"[^"]*"' % k, lambda mm: mm.group(1) + '"' + v.replace('\\', '\\\\') + '"', t, count=1)
    return t

def variant(src_lib, src, new, value=None, fp=None, ds=None, desc=None, mfr=None, mpn=None, mfr2='', mpn2='', pin_rename=None):
    t = flat(KS + src_lib + '.kicad_sym', src)
    t = t.replace(f'(symbol "{src}"', f'(symbol "{new}"', 1).replace(f'(symbol "{src}_', f'(symbol "{new}_')
    upd = {}
    if value: upd['Value'] = value
    if fp: upd['Footprint'] = fp
    if ds: upd['Datasheet'] = ds
    if desc: upd['Description'] = desc
    if mpn: upd.update(gen.bomfields(mfr, mpn, mfr2, mpn2))
    for k, v in upd.items():
        if re.search(r'\(property "%s" "' % re.escape(k), t):
            t = re.sub(r'(\(property "%s" )"[^"]*"' % re.escape(k), lambda m: m.group(1) + gen.q(v), t, count=1)
        else:
            i = t.index(f'(symbol "{new}_')
            t = t[:i] + f'(property {gen.q(k)} {gen.q(v)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n\t\t' + t[i:]
    for old, nw in (pin_rename or {}).items():
        t = re.sub(r'(\(name ")%s(")' % re.escape(old), lambda m: m.group(1) + nw + m.group(2), t)
    return t

def lib_ref(t, lib):  # symbol text -> schematic lib_symbols entry with lib prefix
    n = re.match(r'\(symbol "([^"]+)"', t).group(1)
    return t.replace(f'(symbol "{n}"', f'(symbol "{lib}:{n}"', 1), f'{lib}:{n}'

def write_lib(path, syms):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n' + '\n'.join(syms) + '\n)\n')

# ---------------------------------------------------------------- generic placer
def place(b, libid, st, ref, val, x, y, netmap, fields, fp, ds, desc, dnp=False, gnd=('GND',)):
    ps = symx.pins(st); nums = []
    for p in ps:
        if p['num'] not in nums: nums.append(p['num'])
    ys = [p['y'] for p in ps] or [0]
    b.sym(libid, ref, val, x, y, nums, fields=fields, fp=fp, ds=ds, desc=desc, dnp=dnp, rp=(x - 3, y - max(ys) - 4), vp=(x - 3, y - min(ys) + 4))
    for p in ps:
        px, py = round(x + p['x'], 2), round(y - p['y'], 2); n = netmap.get(p['num'])
        if n is None: continue
        if n == 'NC': b.noconn(px, py)
        elif n == 'GND': b.gnd(px, py)
        else: b.label(n, px, py, LAB[p['ang']])

def ipc_place(b, libid, st, nets, X, Y, mfr, mpn, mfr2, mpn2, fp, ds, title):
    """IC placement: pins in `nets` by number; 'NC' -> no-connect; unmapped pins with et no_connect -> no-connect"""
    ps = symx.pins(st); nums = []
    for p in ps:
        if p['num'] not in nums: nums.append(p['num'])
    b.sym(libid, 'U?', mpn, X, Y, nums, fields=gen.bomfields(mfr, mpn, mfr2, mpn2), fp=fp, ds=ds, desc=title, rp=(X - 10, Y - max(p['y'] for p in ps) - 5), vp=(X + 2, Y - max(p['y'] for p in ps) - 5))
    seen = set()
    for p in ps:
        px, py = round(X + p['x'], 2), round(Y - p['y'], 2)
        if (px, py) in seen: continue
        seen.add((px, py)); n = nets.get(p['num'])
        if n is None: n = 'NC' if p['et'] in ('no_connect', 'free') else re.sub(r'[^A-Za-z0-9_+]', '_', p['name'].replace('~{', '').replace('}', ''))
        if n == 'NC': b.noconn(px, py)
        elif n == 'GND': b.gnd(px, py)
        else: b.label(n, px, py, LAB[p['ang']])
    return ps

def finish(b, outdir, name, libs, desc, kw, fields, paper='A3'):
    d = os.path.join(outdir, name + '.kicad_block'); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, name + '.kicad_sch'); b.write(f, name, list(libs.values()))
    t = open(f).read()
    if paper != 'A4': t = t.replace('(paper "A4")', f'(paper "{paper}")')
    open(f, 'w').write(t)
    s2 = re.sub(r'"(?:[^"\\]|\\.)*"', '""', t); assert s2.count('(') == s2.count(')'), name
    json.dump({'description': desc, 'keywords': kw, 'fields': fields}, open(os.path.join(d, name + '.json'), 'w'), indent=2)
    return f

def emb(b, libs, path, x, y, ren, title, edit=None):
    ls, w, h = embed(b, path, x, y, ren, edit, title)
    for l in ls: libs[re.match(r'\(symbol "([^"]+)"', l).group(1)] = l
    return w, h

def base_libs():
    return {'Device:R_Small': P.LIBS['Device:R_Small'], 'Device:C_Small': P.LIBS['Device:C_Small'], 'power:GND': P.LIBS['power:GND']}

# ---------------------------------------------------------------- footprints (land patterns from TDK datasheets)
def cmc_fp(name, descr, px, py, sx, sy, body, crt):
    """4-pad CMC; pads numbered for KiCad Filter_EMI_LL: 1-2 = line A (top), 3-4 = line B (bottom)"""
    bx, by = body; cx, cy = crt
    pads = [('1', -px, -py), ('2', px, -py), ('3', -px, py), ('4', px, py)]
    s = [f'(footprint "{name}"', '\t(version 20240108)', '\t(generator "pcbnew")', '\t(generator_version "8.0")', '\t(layer "F.Cu")',
         f'\t(descr "{descr}")', '\t(tags "common mode choke cmc emc")',
         f'\t(property "Reference" "REF**" (at 0 {-cy-0.8:.2f} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'\t(property "Value" "{name}" (at 0 {cy+0.8:.2f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         '\t(property "Footprint" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27) (thickness 0.15))))',
         '\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27) (thickness 0.15))))',
         '\t(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27) (thickness 0.15))))',
         '\t(attr smd)',
         f'\t(fp_rect (start {-bx/2:.3f} {-by/2:.3f}) (end {bx/2:.3f} {by/2:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
         f'\t(fp_rect (start {-cx:.3f} {-cy:.3f}) (end {cx:.3f} {cy:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
         f'\t(fp_line (start {-bx/2+0.1:.3f} {-by/2-0.12:.3f}) (end {bx/2-0.1:.3f} {-by/2-0.12:.3f}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         f'\t(fp_line (start {-bx/2+0.1:.3f} {by/2+0.12:.3f}) (end {bx/2-0.1:.3f} {by/2+0.12:.3f}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
         f'\t(fp_circle (center {-px-sx/2-0.35:.3f} {-py:.3f}) (end {-px-sx/2-0.25:.3f} {-py:.3f}) (stroke (width 0.12) (type solid)) (fill solid) (layer "F.SilkS"))',
         '\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))))']
    for n, x, y in pads: s.append(f'\t(pad "{n}" smd roundrect (at {x:.3f} {y:.3f}) (size {sx:.3f} {sy:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15))')
    return '\n'.join(s) + '\n)\n'
FP_ACT = 'CMC_TDK_ACT1210D_3.2x2.5mm'
FP_ACM = 'CMC_TDK_ACM2012_2.0x1.2mm'
FOOTPRINTS = {
  FP_ACT: cmc_fp(FP_ACT, 'TDK ACT1210D CAN FD common mode choke 3.2x2.5 mm. Land pattern per TDK ACT1210D datasheet (pads 1.05 x 0.6 mm, 2.0 mm gap, 0.4 mm row gap). Pad 1-2 = TDK pins 1-4 (line A), pad 3-4 = TDK pins 2-3 (line B), numbered to match KiCad Filter_EMI_LL',
                 1.525, 0.5, 1.05, 0.6, (3.2, 2.5), (2.4, 1.6)),
  FP_ACM: cmc_fp(FP_ACM, 'TDK ACM2012 signal common mode filter 2.0x1.2 mm. Land pattern per TDK ACM2012 datasheet (pads 0.75 x 0.4 mm, 1.1 mm gap, 0.4 mm row gap). Pad 1-2 = TDK pins 1-4 (line A), pad 3-4 = TDK pins 2-3 (line B), numbered to match KiCad Filter_EMI_LL',
                 0.925, 0.4, 0.75, 0.4, (2.0, 1.2), (1.6, 0.95)),
}

# ---------------------------------------------------------------- EMC parts (Chinmay_EMC.kicad_sym)
DS = dict(esdcan='https://www.ti.com/lit/ds/symlink/esd2can24-q1.pdf', esd762='https://www.ti.com/lit/ds/symlink/esd762.pdf',
          tpd2e='https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf', tpd4e='https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf',
          act='https://product.tdk.com/system/files/dam/doc/product/emc/emc/cmf_cmc/catalog/cmf_automotive_signal_act1210d_en.pdf',
          acm='https://product.tdk.com/en/system/files/dam/doc/product/emc/emc/cmf_cmc/catalog/cmf_commercial_signal_acm2012_en.pdf',
          smf='https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smf.aspx',
          blm='https://www.murata.com/en-us/products/productdetail?partno=BLM18PG121SN1D')
EMC = {}   # key -> (symtext, libid, fields, fp, ds, desc, value)
def emc_def(key, src_lib, src, new, value, fp, ds, desc, mfr, mpn, mfr2, mpn2):
    t = variant(src_lib, src, new, value=value, fp=fp, ds=ds, desc=desc, mfr=mfr, mpn=mpn, mfr2=mfr2, mpn2=mpn2)
    EMC[key] = (t, 'Chinmay_EMC:' + new, gen.bomfields(mfr, mpn, mfr2, mpn2), fp, ds, desc, value)
emc_def('esdcan', 'Power_Protection', 'NUP2105L', 'ESD2CANFD24-Q1', 'ESD2CANFD24-Q1', 'Package_TO_SOT_SMD:SOT-23', DS['esdcan'],
        'Dual bidirectional ESD/TVS for CAN FD, +/-24 V working, 2.5 pF typ (3 pF ESD2CAN24 alt), IEC 61000-4-2 25 kV, SOT-23', 'Texas Instruments', 'ESD2CANFD24DBZRQ1', 'Texas Instruments', 'ESD2CAN24DBZRQ1')
emc_def('esd762', 'Power_Protection', 'NUP2105L', 'ESD762', 'ESD762', 'Package_TO_SOT_SMD:SOT-23', DS['esd762'],
        'Dual bidirectional ESD/surge diode, +/-24 V working, 1.7 pF typ, IEC 61000-4-5 2.5 A, SOT-23 (ESD752 alt: 3 pF, 5.7 A)', 'Texas Instruments', 'ESD762DBZR', 'Texas Instruments', 'ESD752DBZR')
emc_def('act', 'Device', 'Filter_EMI_CommonMode', 'ACT1210D-510-2P', 'ACT1210D-510-2P', 'Chinmay_Footprints:' + FP_ACT, DS['act'],
        'Common mode choke for CAN FD, 51 uH +50/-30 % @100 kHz, 3.0 ohm max per line, 115 mA, 80 V, -40..150 C, AEC-Q200, CiA/IEC compliant', 'TDK', 'ACT1210D-510-2P-TL00', 'TDK', 'ACT1210D-101-2P-TL00')
emc_def('acm', 'Device', 'Filter_EMI_CommonMode', 'ACM2012-900-2P', 'ACM2012-900-2P', 'Chinmay_Footprints:' + FP_ACM, DS['acm'],
        'Common mode filter for USB 2.0 HS, 90 ohm typ (65 min) @100 MHz common mode, 0.19 ohm max per line, 400 mA, 50 V', 'TDK', 'ACM2012-900-2P-T002', 'Murata', 'DLW21SN900HQ2L')
emc_def('tpd2e', 'Power_Protection', 'TPD2E2U06DCK', 'TPD2E2U06DCK', 'TPD2E2U06', 'Package_TO_SOT_SMD:SOT-323_SC-70', DS['tpd2e'],
        '2-channel low-capacitance ESD for USB 2.0 HS D+/D-, 1.5 pF, 5.5 V working, IEC 61000-4-2 25 kV, SC-70', 'Texas Instruments', 'TPD2E2U06DCKR', 'Texas Instruments', 'TPD2E2U06DRLR')
emc_def('tpd4e', 'Power_Protection', 'TPD4E05U06DQA', 'TPD4E05U06DQA', 'TPD4E05U06', 'Package_SON:USON-10_2.5x1.0mm_P0.5mm', DS['tpd4e'],
        '4-channel 0.5 pF ESD array, flow-through USON-10, for 10/100 Ethernet MDI pairs, IEC 61000-4-2 12 kV', 'Texas Instruments', 'TPD4E05U06DQAR', 'Texas Instruments', 'TPD4E05U06DQAT')
emc_def('smf', 'Device', 'D_TVS', 'SMF5.0CA', 'SMF5.0CA', 'Diode_SMD:D_SMF', DS['smf'],
        'Bidirectional TVS for USB VBUS, 5.0 V working, 6.4 V breakdown, 200 W 10/1000 us, SOD-123FL', 'Littelfuse', 'SMF5.0CA', 'Bourns', 'SMF5.0CA')
emc_def('fb', 'Device', 'FerriteBead_Small', 'BLM18PG121SN1D', 'BLM18PG121SN1D', 'Inductor_SMD:L_0603_1608Metric', DS['blm'],
        'Ferrite bead 120 ohm @100 MHz, 2 A, 0603 (3V3 to analog 3V3A)', 'Murata', 'BLM18PG121SN1D', 'TDK', 'MPZ1608S121ATA00')

def e(b, libs, key, ref, x, y, nets, dnp=False):
    t, libid, fd, fp, ds, desc, val = EMC[key]; lt, _ = lib_ref(t, 'Chinmay_EMC'); libs[libid] = lt
    place(b, libid, t, ref, val, x, y, nets, fd, fp, ds, desc, dnp=dnp)

def rr(b, libs, ohm, top, bot, x, y, desc, dnp=False):
    place_passives(b, [R(ohm, top, bot, desc, dnp)], x, y, cols=1)
def cc(b, libs, ipn, top, bot, x, y, desc, dnp=False):
    place_passives(b, [C(ipn, top, bot, desc, dnp)], x, y, cols=1)

# ---------------------------------------------------------------- EMC sub-blocks
CMC_CAN_NOTE = (
 'CMC ANALYSIS (ACT1210D-510-2P, 51 uH):\n'
 '* Signal: CAN FD data phase up to 8 Mbit/s (125 ns bit, fundamental 4 MHz, edges 20-50 ns). TDK Sdd21 is about -0.15 dB flat to ~30 MHz, -0.5 dB at 200 MHz: no measurable loss of the differential signal.\n'
 '* Noise: Scc21 about -33 dB at 10 MHz and -45 dB at ~100 MHz (minimum), so common-mode emissions/immunity in the 1-100 MHz band are attenuated by 20-45 dB.\n'
 '* Mode conversion Ssd21 < -80 dB below 10 MHz (CiA 110 / IEC 62228 class part): the choke does not turn common-mode noise into differential.\n'
 '* Ringing: leakage resonance with bus-side C (ESD 2.5 pF + optional 100 pF + ~20 pF trace/connector) lands at 40-80 MHz; with the 60 ohm bus load Q = (1/60)*sqrt(Lleak/C) < 1 for Lleak < 0.4 uH, i.e. overdamped. 51 uH is preferred over 100 uH for CAN FD (lower leakage, less ringing).\n'
 '* DC: 3 ohm max per line in series with the 60 ohm bus = <0.1 dB loss. Rated 115 mA >= dominant current (~40 mA); short-circuit faults (TCAN1044 IOS up to ~115 mA) sit at the rating, brief faults only.\n'
 '* Voltage: 80 V rated > +/-58 V bus fault rating of TCAN1044A. Transients: per TI SLLA271 the ESD diode sits on the TRANSCEIVER side of the choke to clamp choke flyback on bus shorts.\n'
 '* Bypass: fit the two 0R (DNP) instead of the choke if the network OEM forbids chokes or ringing is seen; never fit both.')
def emc_can(outdir):
    b = BB(U()); libs = base_libs(); X0, Y0 = 50.8, 63.5
    e(b, libs, 'esdcan', 'D?', X0, Y0 + 12.7, {'1': 'TXR_H', '2': 'TXR_L', '3': 'GND'})
    e(b, libs, 'act', 'FL?', X0 + 45.72, Y0, {'1': 'TXR_H', '2': 'BUS_H', '3': 'TXR_L', '4': 'BUS_L'})
    rr(b, libs, 0, 'TXR_H', 'BUS_H', X0 + 83.82, Y0 - 12.7, 'CMC bypass CANH, DNP (fit only without the choke)', True)
    rr(b, libs, 0, 'TXR_L', 'BUS_L', X0 + 99.06, Y0 - 12.7, 'CMC bypass CANL, DNP (fit only without the choke)', True)
    rr(b, libs, 60.4, 'BUS_H', 'CAN_SPLIT', X0 + 114.30, Y0, 'Split termination CANH half (60.4 ohm 1 %), DNP: fit only at the two bus ends', True)
    rr(b, libs, 60.4, 'CAN_SPLIT', 'BUS_L', X0 + 129.54, Y0, 'Split termination CANL half (60.4 ohm 1 %), DNP: fit only at the two bus ends', True)
    cc(b, libs, 'CAP-0603-4N7-50V-X7R', 'CAN_SPLIT', 'GND', X0 + 144.78, Y0, 'Split termination common-mode cap 4.7 nF, DNP with the termination', True)
    cc(b, libs, 'CAP-0603-100P-50V-C0G', 'BUS_H', 'GND', X0 + 160.02, Y0, 'CANH to GND 100 pF C0G, DNP (OEM EMC option; keep <=100 pF for CAN FD)', True)
    cc(b, libs, 'CAP-0603-100P-50V-C0G', 'BUS_L', 'GND', X0 + 175.26, Y0, 'CANL to GND 100 pF C0G, DNP (OEM EMC option; keep <=100 pF for CAN FD)', True)
    b.text('EMC_CAN_FD - CAN / CAN FD bus EMC front end (reusable). TXR_H/TXR_L = transceiver CANH/CANL pins, BUS_H/BUS_L = connector side (no connector in block).\n'
           'Chain: transceiver - ESD2CANFD24 (2.5 pF, at transceiver side of the choke) - ACT1210D-510 CMC (0R bypass DNP) - split termination (DNP) - optional 100 pF to GND (DNP) - bus.\n'
           'Termination: fit 2 x 60.4 ohm + 4.7 nF only on the two end nodes (split termination improves emissions vs a single 120 ohm). 0603 terminations are 0.1 W: use 1206 if the bus can be shorted to 12/24 V.\n'
           'Layout: CANH/CANL as a 120 ohm differential pair, ESD and choke within 10 mm of the transceiver, ESD GND via straight to the plane, no plane split under the choke.', 25.4, 22.86, size=1.27)
    b.text(CMC_CAN_NOTE, 25.4, 104.14, size=1.1)
    return finish(b, outdir, 'EMC_CAN_FD', libs, 'CAN / CAN FD bus EMC front end: ESD2CANFD24 ESD, TDK ACT1210D-510 51 uH common mode choke with 0R bypass provision, split termination and bus-cap provisions (DNP). Embedded by every Chinmay_CAN block.',
                  'can can-fd emc esd common-mode-choke cmc split-termination act1210d esd2canfd24', {'MPN1': 'ACT1210D-510-2P-TL00', 'Manufacturer': 'TDK'})

CMC_485_NOTE = (
 'CMC ANALYSIS (ACT1210D-510-2P, DNP by default, same part as CAN for a common BOM):\n'
 '* 50 Mbit/s NRZ: fundamental 25 MHz, 3rd harmonic 75 MHz. TDK Sdd21 about -0.15 dB at 25 MHz and -0.3 dB at 75 MHz: eye amplitude loss < 4 %.\n'
 '* DCR 3 ohm max per line: 6 ohm in series with the 54 ohm load (two 120 ohm ends) = -0.9 dB; driver VOD >= 1.5 V still gives > 1.3 V at the far end. Rated 115 mA > driver 60 mA operating current.\n'
 '* Common-mode rejection Scc21 about -33 dB at 10 MHz: fit the choke for long cables / drives / VFD environments, otherwise keep the 0R links.\n'
 '* ESD762 (1.7 pF) adds 3.4 pF per pair: RC with 60 ohm line half = 0.2 ns, negligible at 50 Mbit/s. For <= 1 Mbit/s links that need IEC 61000-4-5 surge > 2.5 A, swap to SM712 (75 pF, 12 A) on the same SOT-23 footprint.')
def emc_485(outdir):
    b = BB(U()); libs = base_libs(); X0, Y0 = 50.8, 63.5
    e(b, libs, 'esd762', 'D?', X0, Y0 + 12.7, {'1': 'TXR_P', '2': 'TXR_N', '3': 'GND'})
    e(b, libs, 'act', 'FL?', X0 + 45.72, Y0, {'1': 'TXR_P', '2': 'BUS_P', '3': 'TXR_N', '4': 'BUS_N'}, dnp=True)
    rr(b, libs, 0, 'TXR_P', 'BUS_P', X0 + 83.82, Y0 - 12.7, 'CMC bypass A/Y, fitted (remove when the choke is fitted)')
    rr(b, libs, 0, 'TXR_N', 'BUS_N', X0 + 99.06, Y0 - 12.7, 'CMC bypass B/Z, fitted (remove when the choke is fitted)')
    rr(b, libs, 120, 'BUS_P', 'BUS_N', X0 + 114.30, Y0, 'Line termination 120 ohm, DNP: fit only at the two bus ends (receiver pair for RS-422)', True)
    rr(b, libs, 560, 'VCC_485', 'BUS_P', X0 + 129.54, Y0, 'Fail-safe bias pull-up on A (560 ohm), DNP: one node per bus, only if the transceiver lacks open/idle fail-safe', True)
    rr(b, libs, 560, 'BUS_N', 'GND', X0 + 144.78, Y0, 'Fail-safe bias pull-down on B (560 ohm), DNP', True)
    b.text('EMC_RS485 - RS-485 / RS-422 pair EMC front end (reusable, one per twisted pair). TXR_P/TXR_N = transceiver A/B (or Y/Z), BUS_P/BUS_N = cable side (no connector in block).\n'
           'Chain: transceiver - ESD762 (1.7 pF, +/-24 V working covers the -7..+12 V and THVD +/-15 V common-mode range) - CMC provision (DNP, 0R fitted) - 120 ohm termination (DNP) - bias (DNP) - cable.\n'
           'VCC_485 = transceiver supply (3V3 or 5V). Layout: 120 ohm differential pair, ESD at the transceiver side of the choke, short GND via.', 25.4, 22.86, size=1.27)
    b.text(CMC_485_NOTE, 25.4, 104.14, size=1.1)
    return finish(b, outdir, 'EMC_RS485', libs, 'RS-485/RS-422 pair EMC front end: ESD762 low-capacitance ESD/surge diode, ACT1210D common mode choke provision with 0R bypass, termination and fail-safe bias (DNP). Embedded by every Chinmay_RS485 block.',
                  'rs485 rs422 emc esd tvs common-mode-choke termination failsafe esd762', {'MPN1': 'ESD762DBZR', 'Manufacturer': 'Texas Instruments'})

CMC_USB_NOTE = (
 'CMC ANALYSIS (ACM2012-900-2P, DNP by default):\n'
 '* USB 2.0 HS 480 Mbit/s: fundamental 240 MHz. The ACM2012 is a bifilar-wound filter whose differential impedance stays near the 90 ohm line (TDK model: 3.7 nH per line, k ~ 1), so the eye is preserved; TDK lists it for USB 2.0 HS.\n'
 '* Common mode: 90 ohm typ / 65 ohm min at 100 MHz, rising to several hundred ohm at 480 MHz-1 GHz, against the 45 ohm common-mode source = 4-10 dB of CM emission reduction where it matters (harmonics of 480 MHz).\n'
 '* Risk: a CMC can push HS eye / SYNC field off spec; run USB-IF eye test with it fitted. Start with the 0R links (fitted) and fit the choke only if radiated emissions need it.\n'
 '* DCR 0.19 ohm, 400 mA: no effect on FS/LS signalling or HS 400 mV levels.\n'
 '* ESD: TPD2E2U06 (1.5 pF) on the connector side of the choke (USB rule: ESD at the connector); 1.5 pF is within the USB 2.0 HS capacitance budget. VBUS: SMF5.0CA TVS.')
def emc_usb(outdir):
    b = BB(U()); libs = base_libs(); X0, Y0 = 50.8, 63.5
    e(b, libs, 'acm', 'FL?', X0, Y0, {'1': 'TXR_DP', '2': 'BUS_DP', '3': 'TXR_DM', '4': 'BUS_DM'}, dnp=True)
    rr(b, libs, 0, 'TXR_DP', 'BUS_DP', X0 + 38.10, Y0 - 12.7, 'CMC bypass D+, fitted (remove when the choke is fitted)')
    rr(b, libs, 0, 'TXR_DM', 'BUS_DM', X0 + 53.34, Y0 - 12.7, 'CMC bypass D-, fitted (remove when the choke is fitted)')
    e(b, libs, 'tpd2e', 'D?', X0 + 83.82, Y0 + 2.54, {'1': 'BUS_DP', '2': 'BUS_DM', '3': 'GND'})
    e(b, libs, 'smf', 'D?', X0 + 121.92, Y0 + 2.54, {'1': 'BUS_VBUS', '2': 'GND'})
    b.text('EMC_USB2_HS - USB 2.0 high-speed EMC front end (reusable). TXR_DP/TXR_DM = PHY/MCU D+/D-, BUS_DP/BUS_DM/BUS_VBUS = connector side (no connector in block).\n'
           'Chain: PHY - ACM2012-900 CMC provision (DNP, 0R fitted) - TPD2E2U06 ESD at the connector side - connector. VBUS: SMF5.0CA bidirectional TVS.\n'
           'Layout: 90 ohm differential pair, length-matched within 0.15 mm, ESD within 5 mm of the connector, no stubs (place ESD pads on the trace).', 25.4, 22.86, size=1.27)
    b.text(CMC_USB_NOTE, 25.4, 99.06, size=1.1)
    return finish(b, outdir, 'EMC_USB2_HS', libs, 'USB 2.0 high-speed EMC front end: TDK ACM2012-900 common mode filter provision with 0R bypass, TPD2E2U06 low-capacitance ESD on D+/D-, SMF5.0CA TVS on VBUS. Embedded by every USB PHY block.',
                  'usb usb2 high-speed emc esd common-mode-filter acm2012 tpd2e2u06 vbus tvs', {'MPN1': 'TPD2E2U06DCKR', 'Manufacturer': 'Texas Instruments'})

def emc_eth(outdir):
    b = BB(U()); libs = base_libs(); X0, Y0 = 63.5, 63.5
    e(b, libs, 'tpd4e', 'D?', X0, Y0, {'1': 'MDI_TD_P', '2': 'MDI_TD_N', '3': 'GND', '4': 'MDI_RD_P', '5': 'MDI_RD_N', '6': 'NC', '7': 'NC', '8': 'GND', '9': 'NC', '10': 'NC'})
    b.text('EMC_ETH_MDI - 10/100BASE-TX MDI ESD (reusable). MDI_TD_P/N, MDI_RD_P/N = PHY-side pairs going to the magnetics or MagJack (no connector in block).\n'
           'TPD4E05U06 (0.5 pF/line, flow-through USON-10): route each pair straight through the device pads, ESD GND (pins 3, 8) to the plane with two vias.\n'
           'No common mode choke: 10/100BASE-TX magnetics already contain the CMC (and Bob Smith termination sits on the cable side of the MagJack).\n'
           'Placement: next to the magnetics on the PHY side; the transformer isolates cable ESD, this array catches what couples through and protects the PHY pins.', 25.4, 22.86, size=1.27)
    return finish(b, outdir, 'EMC_ETH_MDI', libs, '10/100 Ethernet MDI ESD protection: TI TPD4E05U06 4-channel 0.5 pF array on TX and RX pairs (PHY side of the magnetics). Embedded by SPI Ethernet blocks; reusable for RMII PHY blocks.',
                  'ethernet mdi esd tpd4e05u06 10base-t 100base-tx magnetics', {'MPN1': 'TPD4E05U06DQAR', 'Manufacturer': 'Texas Instruments'})

# ---------------------------------------------------------------- transceiver blocks
def xblock(outdir, name, libid, st_lib, nets, ic, pas, embeds, notes, desc, kw, extra_fields=None, X=101.6, Y=101.6, paper='A3'):
    b = BB(U()); libs = base_libs(); libs[libid] = st_lib
    st = st_lib  # symbol text with lib prefix: pins identical
    ps = ipc_place(b, libid, st, nets, X, Y, ic['mfr'], ic['mpn'], ic['mfr2'], ic['mpn2'], ic['fp'], ic['ds'], ic['title'])
    ys = [p['y'] for p in ps]; xs = [p['x'] for p in ps]
    RX = X + max(xs) + 30; cy = Y - max(ys) - 10
    for path, ren, title, edit in embeds:
        w, h = emb(b, libs, path, RX, cy, ren, title, edit); cy += h + 22
    if any(i['kind'] == 'SW' for i in pas): libs['Switch:SW_Push'] = P.s_sw
    bot = max(Y - min(ys) + 12, cy)
    place_passives(b, pas, round((X - 60) / 2.54) * 2.54, round((bot + 15) / 2.54) * 2.54, cols=12)
    b.text('\n'.join(notes), 25.4, 22.86, size=1.27)
    f = {'MPN1': ic['mpn'], 'Manufacturer': ic['mfr'], 'Package': ic['fp'].split(':')[-1]}
    f.update(extra_fields or {})
    return finish(b, outdir, name, libs, desc, kw, f, paper=paper)

CANDS = dict(tcan33='https://www.ti.com/lit/ds/symlink/tcan3413.pdf', tcan='https://www.ti.com/lit/ds/symlink/tcan1044a-q1.pdf', tja='https://www.nxp.com/docs/en/data-sheet/TJA1057.pdf',
             mcp='https://www.microchip.com/en-us/product/MCP2562FD', mcpfd='https://www.microchip.com/en-us/product/MCP2518FD')
SOIC8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
def can_syms():
    s = {}
    s['TCAN1044AV'] = variant('Interface_CAN_LIN', 'TJA1051T-3', 'TCAN1044AV', value='TCAN1044AVDRQ1', fp=SOIC8, ds=CANDS['tcan'],
        desc='CAN FD transceiver 8 Mbit/s, VIO 1.8-5 V, standby, +/-58 V bus fault, AEC-Q100, SOIC-8', mfr='Texas Instruments', mpn='TCAN1044AVDRQ1', mfr2='Texas Instruments', mpn2='TCAN1044AVDRBRQ1', pin_rename={'S': 'STB'})
    s['TJA1057GT-3'] = variant('Interface_CAN_LIN', 'TJA1051T-3', 'TJA1057GT-3', value='TJA1057GT/3J', fp=SOIC8, ds=CANDS['tja'],
        desc='CAN FD transceiver 5 Mbit/s, VIO 3-5 V, silent mode, SOIC-8 (NXP successor to TJA1051T/3)', mfr='NXP', mpn='TJA1057GT/3J', mfr2='NXP', mpn2='TJA1057GT/3Z')
    s['MCP2562FD'] = variant('Interface_CAN_LIN', 'MCP2562-E-SN', 'MCP2562FD-E-SN', value='MCP2562FD-E/SN', fp=SOIC8, ds=CANDS['mcp'],
        desc='CAN FD transceiver 8 Mbit/s, VIO 1.8-5.5 V, standby, SOIC-8', mfr='Microchip', mpn='MCP2562FD-E/SN', mfr2='Microchip', mpn2='MCP2562FDT-E/SN')
    s['TCAN3413'] = variant('Interface_CAN_LIN', 'TJA1051T-3', 'TCAN3413', value='TCAN3413DR', fp=SOIC8, ds=CANDS['tcan33'],
        desc='CAN FD transceiver for a single 3.3 V supply, 5 Mbit/s (8 Mbit/s in simple networks), VIO 1.7-3.6 V, standby with wake-up, +/-58 V bus fault, SOIC-8', mfr='Texas Instruments', mpn='TCAN3413DR', pin_rename={'S': 'STB'})
    s['MCP2518FD'] = variant('Interface_CAN_LIN', 'MCP2517FD-xSL', 'MCP2518FD-xSL', value='MCP2518FD-E/SL', fp='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', ds=CANDS['mcpfd'],
        desc='External CAN FD controller, SPI up to 20 MHz, 8 Mbit/s data phase, 40/20/4 MHz oscillator, SOIC-14 (pin and function compatible with MCP2517FD)', mfr='Microchip', mpn='MCP2518FD-E/SL', mfr2='Microchip', mpn2='MCP2518FDT-E/SL')
    return s

def can_emb(pre=''):
    return (f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_blocks/EMC_CAN_FD.kicad_block/EMC_CAN_FD.kicad_sch',
            {'TXR_H': pre + 'CANH_X', 'TXR_L': pre + 'CANL_X', 'BUS_H': pre + 'CANH', 'BUS_L': pre + 'CANL', 'CAN_SPLIT': pre + 'CAN_SPLIT'}, 'Reused design block: EMC_CAN_FD', None)

def can_xcvr(outdir, syms, key, name, stb_pin_note, longevity, notes_extra, vbus='5V'):
    st = syms[key]; lt, libid = lib_ref(st, 'Chinmay_CAN')
    vcc = 'VDD' if 'MCP' in key else 'VCC'
    nets = {'1': 'CAN_TXD', '2': 'GND', '3': vbus, '4': 'CAN_RXD', '5': '3V3', '6': 'CANL_X', '7': 'CANH_X', '8': 'CAN_STB'}
    ic = dict(mfr=symx.prop(st, 'Manufacturer'), mpn=symx.prop(st, 'MPN1'), mfr2=symx.prop(st, 'MFR2') or '', mpn2=symx.prop(st, 'MPN2') or '', fp=SOIC8, ds=symx.prop(st, 'Datasheet'), title=symx.prop(st, 'Description'))
    pas = [C(C100, vbus, 'GND', f'{vcc} 100 nF at pin 3'), C(C4U7, vbus, 'GND', f'{vcc} 4.7 uF bulk'), C(C100, '3V3', 'GND', 'VIO 100 nF at pin 5'),
           R(10e3, 'CAN_STB', 'GND', f'{stb_pin_note} pull-down: transceiver in normal mode when the MCU pin floats')]
    notes = [f'{name} - {ic["mpn"]} CAN FD transceiver. ' + (f'Supplies: 5V on {vcc} (bus driver), 3V3 on VIO (MCU logic level).' if vbus == '5V' else f'One supply: 3V3 on {vcc} (bus driver) and VIO (MCU logic level), no 5 V needed.') + f' Labels: CAN_TXD/CAN_RXD/CAN_STB to the MCU, CANH/CANL to the connector.',
             f'Bus EMC: reused design block EMC_CAN_FD (ESD2CANFD24 at the transceiver side, ACT1210D-510 51 uH CMC with 0R bypass DNP, split termination DNP, 100 pF DNP). See the CMC analysis in that block.',
             f'{stb_pin_note} (pin 8) has an internal pull-up to VIO (standby/silent when floating): the 10k pull-down selects normal mode; drive it from a GPIO for low-power standby.',
             'Layout: 100 nF on VCC and VIO at the pins; CANH/CANL 120 ohm differential pair; keep TXD/RXD away from the bus pair; ground plane continuous under transceiver and choke.',
             f'Longevity/stock: {longevity}'] + notes_extra
    return xblock(outdir, name, libid, lt, nets, ic, pas, [can_emb()], notes, f'{ic["mpn"]} CAN FD transceiver with VIO{"" if vbus == "5V" else ", single 3.3 V supply"}, normal-mode strap and reused EMC_CAN_FD bus front end (ESD, 51 uH CMC, split termination provisions).',
                  f'can can-fd transceiver {key.lower()} vio emc cmc esd automotive industrial', {'Reuses': 'EMC_CAN_FD', 'Longevity': longevity})

def can_spi(outdir, syms, xcvr_path):
    st = syms['MCP2518FD']; lt, libid = lib_ref(st, 'Chinmay_CAN')
    nets = {'1': 'CANFD_TXCAN', '2': 'CANFD_RXCAN', '3': 'CANFD_CLKO', '4': 'CANFD_INT_N', '5': 'CANFD_OSC2', '6': 'CANFD_OSC1', '7': 'GND', '8': 'CANFD_INT1_N',
            '9': 'CANFD_XSTBY', '10': 'CANFD_SCK', '11': 'CANFD_SDI', '12': 'CANFD_SDO', '13': 'CANFD_CS_N', '14': '3V3'}
    ic = dict(mfr='Microchip', mpn='MCP2518FD-E/SL', mfr2='Microchip', mpn2='MCP2518FDT-E/SL', fp='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', ds=CANDS['mcpfd'], title=symx.prop(st, 'Description'))
    pas = [C(C100, '3V3', 'GND', 'VDD 100 nF at pin 14'), C(C1U, '3V3', 'GND', 'VDD 1 uF'), R(10e3, '3V3', 'CANFD_INT_N', 'INT pull-up (open-drain option)'),
           R(10e3, '3V3', 'CANFD_INT1_N', 'INT1 (RX interrupt) pull-up'), R(10e3, '3V3', 'CANFD_CS_N', 'nCS pull-up: deselected while the MCU boots')]
    xt = f'{XT}/XTAL_40MHz_ECX2236.kicad_block/XTAL_40MHz_ECX2236.kicad_sch'
    embeds = [(xt, {'XIN': 'CANFD_OSC1', 'XOUT': 'CANFD_OSC2'}, 'Reused design block: XTAL_40MHz_ECX2236', None),
              (xcvr_path, {'CAN_TXD': 'CANFD_TXCAN', 'CAN_RXD': 'CANFD_RXCAN', 'CAN_STB': 'CANFD_XSTBY'}, 'Reused design block: CAN_MCP2562FD (includes EMC_CAN_FD)', None)]
    notes = ['CAN_MCP2518FD - SPI CAN FD node: Microchip MCP2518FD controller + reused CAN_MCP2562FD transceiver block (with its EMC_CAN_FD front end) + reused 40 MHz crystal block.',
             'MCU side: CANFD_SCK/SDI/SDO/CS_N (SPI mode 0,0 or 1,1, <= 20 MHz with a 40 MHz clock), CANFD_INT_N (any interrupt), CANFD_INT1_N (RX), CANFD_CLKO (optional clock out).',
             'INT0/GPIO0/XSTBY drives the transceiver STBY (CANFD_XSTBY): configure XSTBY in IOCON, otherwise the 10k pull-down in the transceiver block keeps it in normal mode.',
             'Clock: 40 MHz needed for 8 Mbit/s data phase. Reused XTAL_40MHz_ECX2236 (CL 8 pF, ESR 40 ohm) - VERIFY oscillator margin against the MCP2518FD datasheet OSC table, or feed OSC1 from a 40 MHz XO.',
             'Supply: VDD 3V3 here (2.7-5.5 V allowed) so TXCAN/RXCAN levels match the transceiver VIO = 3V3. Longevity: MCP2517FD is NRND in favour of the MCP2518FD (Microchip).']
    return xblock(outdir, 'CAN_MCP2518FD', libid, lt, nets, ic, pas, embeds, notes, 'SPI CAN FD node: MCP2518FD controller, reused 40 MHz crystal block and reused CAN_MCP2562FD transceiver block with EMC_CAN_FD front end.',
                  'can can-fd spi controller mcp2518fd mcp2562fd emc', {'Reuses': 'XTAL_40MHz_ECX2236, CAN_MCP2562FD, EMC_CAN_FD'}, paper='A2')

RSDS = dict(thvd='https://www.ti.com/lit/ds/symlink/thvd1450.pdf', adm='https://www.analog.com/media/en/technical-documentation/data-sheets/adm3061e-3062e-3063e-3064e-3065e-3066e-3067e-3068e.pdf')
def rs_syms():
    s = {}
    s['THVD1450'] = variant('Interface_UART', 'THVD1450D', 'THVD1450DR', value='THVD1450DR', fp=SOIC8, ds=RSDS['thvd'],
        desc='RS-485 half-duplex transceiver 50 Mbit/s, 3-5.5 V, +/-15 V common mode, +/-18 kV IEC ESD, fail-safe, SOIC-8', mfr='Texas Instruments', mpn='THVD1450DR', mfr2='Texas Instruments', mpn2='THVD1450DGKR')
    s['ADM3065E'] = variant('Interface_UART', 'THVD1450D', 'ADM3065EBRZ', value='ADM3065EBRZ', fp=SOIC8, ds=RSDS['adm'],
        desc='RS-485 half-duplex transceiver 50 Mbit/s, 3-5.5 V, +/-12 kV IEC ESD, fail-safe, SOIC-8 (standard RO/RE/DE/DI/A/B pinout)', mfr='Analog Devices', mpn='ADM3065EBRZ', mfr2='Analog Devices', mpn2='ADM3065EBRZ-RL7')
    s['THVD1451'] = variant('Interface_UART', 'THVD1451D', 'THVD1451DR', value='THVD1451DR', fp=SOIC8, ds=RSDS['thvd'],
        desc='RS-485/RS-422 full-duplex transceiver 50 Mbit/s, 3-5.5 V, always enabled, +/-18 kV IEC ESD, SOIC-8', mfr='Texas Instruments', mpn='THVD1451DR', mfr2='Texas Instruments', mpn2='THVD1451DRBR')
    return s

def rs_emb(txp, txn, bp, bn, title='Reused design block: EMC_RS485'):
    return (f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_blocks/EMC_RS485.kicad_block/EMC_RS485.kicad_sch', {'TXR_P': txp, 'TXR_N': txn, 'BUS_P': bp, 'BUS_N': bn}, title, None)

def rs_half(outdir, syms, key, name, longevity):
    st = syms[key]; lt, libid = lib_ref(st, 'Chinmay_RS485')
    nets = {'1': 'RS485_RO', '2': 'RS485_RE_N', '3': 'RS485_DE', '4': 'RS485_DI', '5': 'GND', '6': 'A_X', '7': 'B_X', '8': 'VCC_485'}
    ic = dict(mfr=symx.prop(st, 'Manufacturer'), mpn=symx.prop(st, 'MPN1'), mfr2=symx.prop(st, 'MFR2'), mpn2=symx.prop(st, 'MPN2'), fp=SOIC8, ds=symx.prop(st, 'Datasheet'), title=symx.prop(st, 'Description'))
    pas = [C(C100, 'VCC_485', 'GND', 'VCC 100 nF at pin 8'), C(C1U, 'VCC_485', 'GND', 'VCC 1 uF'), R(10e3, 'RS485_DE', 'GND', 'DE pull-down: driver off while the MCU boots'),
           R(10e3, 'RS485_RE_N', 'GND', 'RE pull-down: receiver on by default'), R(10e3, 'VCC_485', 'RS485_RO', 'RO pull-up (RO is high-Z when RE is high), DNP', True)]
    notes = [f'{name} - {ic["mpn"]} half-duplex RS-485 transceiver (50 Mbit/s). VCC_485 = 3V3 or 5V (5 V gives > 2.1 V VOD for PROFIBUS); logic levels follow VCC_485.',
             'MCU side: RS485_DI (UART TX), RS485_RO (UART RX), RS485_DE + RS485_RE_N (tie together for a single direction GPIO, or use the UART RTS/DE output). Bus side: A / B.',
             'Bus EMC: reused design block EMC_RS485 (ESD762 1.7 pF, CMC provision DNP with 0R fitted, 120 ohm termination DNP, fail-safe bias DNP). See the CMC analysis in that block.',
             'Defaults: DE pulled low (driver off at reset), RE pulled low (receiver on). The transceiver has open/short/idle fail-safe, so external bias is only for mixed legacy buses.',
             'Layout: 100 nF at VCC pin; A/B as a 120 ohm differential pair; stubs < 0.1 x rise-time length (about 30 cm at 50 Mbit/s is too long - keep stubs a few cm).',
             f'Longevity/stock: {longevity}']
    return xblock(outdir, name, libid, lt, nets, ic, pas, [rs_emb('A_X', 'B_X', 'A', 'B')], notes, f'{ic["mpn"]} half-duplex 50 Mbit/s RS-485 transceiver with direction straps and reused EMC_RS485 bus front end.',
                  f'rs485 rs-485 half-duplex transceiver {key.lower()} 50mbps emc esd modbus profibus', {'Reuses': 'EMC_RS485', 'Longevity': longevity})

def rs_full(outdir, syms):
    st = syms['THVD1451']; lt, libid = lib_ref(st, 'Chinmay_RS485')
    nets = {'1': 'VCC_485', '2': 'RS485_RO', '3': 'RS485_DI', '4': 'GND', '5': 'Y_X', '6': 'Z_X', '7': 'B_X', '8': 'A_X'}
    ic = dict(mfr='Texas Instruments', mpn='THVD1451DR', mfr2='Texas Instruments', mpn2='THVD1451DRBR', fp=SOIC8, ds=RSDS['thvd'], title=symx.prop(st, 'Description'))
    pas = [C(C100, 'VCC_485', 'GND', 'VCC 100 nF at pin 1'), C(C1U, 'VCC_485', 'GND', 'VCC 1 uF')]
    notes = ['RS485_THVD1451 - THVD1451DR full-duplex RS-485/RS-422 transceiver (50 Mbit/s, driver and receiver always enabled). VCC_485 = 3V3 or 5V.',
             'MCU side: RS485_DI (UART TX) -> Y/Z driver pair, A/B receiver pair -> RS485_RO (UART RX). Point-to-point RS-422 or 4-wire RS-485 master.',
             'Bus EMC: EMC_RS485 reused twice - driver pair (Y/Z) and receiver pair (A/B). Fit the 120 ohm termination only on the RECEIVER pair at the far end of each link (Y/Z termination stays DNP).',
             'Layout: two separate 120 ohm differential pairs, do not interleave driver and receiver pairs; 100 nF at VCC.',
             'Longevity/stock: TI active, THVD14xx family (2018 release); DigiKey stock seen for THVD1450/1451.']
    return xblock(outdir, 'RS485_THVD1451', libid, lt, nets, ic, pas, [rs_emb('Y_X', 'Z_X', 'Y', 'Z', 'Reused design block: EMC_RS485 (driver pair Y/Z)'), rs_emb('A_X', 'B_X', 'A', 'B', 'Reused design block: EMC_RS485 (receiver pair A/B)')],
                  notes, 'THVD1451 full-duplex 50 Mbit/s RS-485/RS-422 transceiver with EMC_RS485 front ends on both pairs.', 'rs485 rs422 full-duplex transceiver thvd1451 50mbps emc esd',
                  {'Reuses': 'EMC_RS485 x2'}, paper='A2')

def w5500(outdir):
    lt = P.flat_symbol(KS + 'Interface_Ethernet.kicad_sym', 'W5500', 'Interface_Ethernet'); libid = 'Interface_Ethernet:W5500'
    nets = {'1': 'W_TXN', '2': 'W_TXP', '3': 'GND', '4': '3V3A', '5': 'W_RXN', '6': 'W_RXP', '7': 'NC', '8': '3V3A', '9': 'GND', '10': 'W_EXRES1', '11': '3V3A', '12': 'NC', '13': 'NC',
            '14': 'GND', '15': '3V3A', '16': 'GND', '17': '3V3A', '18': 'NC', '19': 'GND', '20': 'W_TOCAP', '21': '3V3A', '22': 'W_1V2O', '23': 'NC', '24': 'NC', '25': 'W_LINKLED',
            '26': 'NC', '27': 'W_ACTLED', '28': '3V3', '29': 'GND', '30': 'W5500_XI', '31': 'W5500_XO', '32': 'ETH_SCS_N', '33': 'ETH_SCLK', '34': 'ETH_MISO', '35': 'ETH_MOSI',
            '36': 'ETH_INT_N', '37': 'ETH_RST_N', '38': 'NC', '39': 'NC', '40': 'NC', '41': 'NC', '42': 'NC', '43': 'ETH_PMODE2', '44': 'ETH_PMODE1', '45': 'ETH_PMODE0', '46': 'NC', '47': 'NC', '48': 'GND'}
    ic = dict(mfr='WIZnet', mpn='W5500', mfr2='', mpn2='', fp='Package_QFP:LQFP-48_7x7mm_P0.5mm', ds='https://docs.wiznet.io/Product/Chip/Ethernet/W5500', title='WIZnet W5500 hardwired TCP/IP 10/100 Ethernet controller with MAC+PHY, SPI up to 80 MHz, LQFP-48')
    eth_emc = (f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_blocks/EMC_ETH_MDI.kicad_block/EMC_ETH_MDI.kicad_sch', {'MDI_TD_P': 'ETH_TD_P', 'MDI_TD_N': 'ETH_TD_N', 'MDI_RD_P': 'ETH_RD_P', 'MDI_RD_N': 'ETH_RD_N'}, 'Reused design block: EMC_ETH_MDI', None)
    xt = (f'{XT}/XTAL_25MHz_ECX2236.kicad_block/XTAL_25MHz_ECX2236.kicad_sch', {'XIN': 'W5500_XI', 'XOUT': 'W5500_XO'}, 'Reused design block: XTAL_25MHz_ECX2236', None)
    fb = {'kind': 'C', 'ipn': C100, 'top': '3V3A', 'bot': 'GND', 'desc': ''}
    pas = [R(0, 'W_TXP', 'ETH_TD_P', 'TXP damping option (WIZnet: 33 ohm was best for EMI)'), R(0, 'W_TXN', 'ETH_TD_N', 'TXN damping option (33 ohm for EMI)'),
           R(49.9, '3V3A', 'ETH_TD_P', 'TX+ termination 49.9 ohm 1 % to 3V3A (WIZnet ref R1)'), R(49.9, '3V3A', 'ETH_TD_N', 'TX- termination 49.9 ohm 1 % to 3V3A (WIZnet ref R2)'),
           R(10, '3V3A', 'ETH_TCT', 'TX centre-tap feed 10 ohm 1 % (WIZnet ref R3)'), C('CAP-0603-22N-50V-X7R', 'ETH_TCT', 'GND', 'TX centre-tap 22 nF (WIZnet ref C8)'),
           R(0, 'W_RXP', 'W_RXP2', 'RXP damping option'), R(0, 'W_RXN', 'W_RXN2', 'RXN damping option'),
           R(49.9, 'W_RXP2', 'ETH_RCT', 'RX+ termination 49.9 ohm 1 % (WIZnet ref R6)'), R(49.9, 'W_RXN2', 'ETH_RCT', 'RX- termination 49.9 ohm 1 % (WIZnet ref R7)'),
           C('CAP-0603-10N-50V-X7R', 'ETH_RCT', 'GND', 'RX centre-tap 10 nF (WIZnet ref C15)'), C('CAP-0603-6N8-50V-X7R', 'W_RXP2', 'ETH_RD_P', 'RX+ AC coupling 6.8 nF (WIZnet ref C9)'),
           C('CAP-0603-6N8-50V-X7R', 'W_RXN2', 'ETH_RD_N', 'RX- AC coupling 6.8 nF (WIZnet ref C10)'), R(12.4e3, 'W_EXRES1', 'GND', 'EXRES1 bias 12.4 k 1 % (required value)'),
           C(C4U7, 'W_TOCAP', 'GND', 'TOCAP 4.7 uF'), C('CAP-0603-10N-50V-X7R', 'W_1V2O', 'GND', '1V2O regulator 10 nF'),
           ] + [C(C100, '3V3A', 'GND', f'AVDD 100 nF (pins 4/8/11/15/17/21) #{i+1}') for i in range(6)] + [
           C(C10U, '3V3A', 'GND', 'AVDD 10 uF bulk'), C(C100, '3V3', 'GND', 'VDD 100 nF at pin 28'), C(C10U, '3V3', 'GND', 'VDD 10 uF bulk'),
           R(330, 'W_LINKLED', 'ETH_LED_LINK', 'LINK LED series 330 ohm (LED anode to 3V3, active low)'), R(330, 'W_ACTLED', 'ETH_LED_ACT', 'ACT LED series 330 ohm'),
           R(10e3, '3V3', 'ETH_RST_N', 'RSTn pull-up (hold low >= 500 us to reset)'), R(10e3, '3V3', 'ETH_SCS_N', 'SCSn pull-up: deselected at boot'), R(10e3, '3V3', 'ETH_INT_N', 'INTn pull-up')]
    notes = ['ETH_SPI_W5500 - WIZnet W5500 SPI Ethernet (hardwired TCP/IP + 10/100 MAC + PHY). MCU side: ETH_SCLK/MOSI/MISO/SCS_N (SPI mode 0/3, up to 80 MHz), ETH_INT_N, ETH_RST_N.',
             'MDI side (no connector): ETH_TD_P/N + ETH_TCT (TX pair, centre tap fed from 3V3A via 10R) and ETH_RD_P/N + ETH_RCT (RX pair) to an RJ45 with integrated magnetics (1CT:1CT, e.g. J1B1211CCD) - per WIZnet "RJ45 with transformer" reference.',
             'EMC: reused EMC_ETH_MDI (TPD4E05U06 0.5 pF ESD on both pairs); 0R damping resistors in TX/RX are the WIZnet EMI option (fit 33 ohm if emissions need it); 3V3A from 3V3 through the BLM18PG121 ferrite.',
             'Clock: reused XTAL_25MHz_ECX2236 (CL 8 pF, ESR 60 ohm; WIZnet guide: <= 50 ppm crystal, drive level <= 59 uW) - VERIFY gain margin with the W5100S/W5500 crystal guide.',
             'PMODE[2:0] internal pull-ups = all capable, auto-negotiation; strap with labels if a fixed mode is needed. LEDs: ETH_LED_LINK/ACT are active-low sinks for the MagJack LEDs.',
             'Layout (WIZnet notes): equal-length MDI pairs, void power/ground planes under the magnetics, keep the RJ45 away from the power jack, analog and digital 3V3 split only by the ferrite.']
    b = BB(U()); libs = base_libs(); libs[libid] = lt; X, Y = 114.3, 114.3
    ps = ipc_place(b, libid, lt, nets, X, Y, ic['mfr'], ic['mpn'], ic['mfr2'], ic['mpn2'], ic['fp'], ic['ds'], ic['title'])
    t, lid, fd, fp, ds, desc, val = EMC['fb']; libs[lid] = lib_ref(t, 'Chinmay_EMC')[0]
    place(b, lid, t, 'FB?', val, X - 50.8, Y - 50.8, {'1': '3V3', '2': '3V3A'}, fd, fp, ds, desc)
    RX = X + 60; cy = Y - 50
    for path, ren, title, edit in [xt, eth_emc]:
        w, h = emb(b, libs, path, RX, cy, ren, title, edit); cy += h + 22
    place_passives(b, pas, round((X - 75) / 2.54) * 2.54, round((max(Y + 45, cy) + 10) / 2.54) * 2.54, cols=12)
    b.text('\n'.join(notes), 25.4, 22.86, size=1.27)
    return finish(b, outdir, 'ETH_SPI_W5500', libs, 'WIZnet W5500 SPI Ethernet controller (hardwired TCP/IP, 10/100 MAC+PHY) per WIZnet RJ45-with-magnetics reference, reused 25 MHz crystal block and EMC_ETH_MDI ESD; MDI fanned out to labels (no connector).',
                  'ethernet spi w5500 wiznet tcp/ip 10/100 mac phy emc esd', {'MPN1': 'W5500', 'Manufacturer': 'WIZnet', 'Reuses': 'XTAL_25MHz_ECX2236, EMC_ETH_MDI'}, paper='A2')

def usb3300(outdir):
    lt = P.flat_symbol(KS + 'Interface_USB.kicad_sym', 'USB3300-EZK', 'Interface_USB'); libid = 'Interface_USB:USB3300-EZK'
    nets = {'1': 'GND', '2': 'GND', '3': 'USB_CPEN', '4': 'USB_VBUS', '5': 'USB_ID', '6': '3V3', '7': 'USB_DP_X', '8': 'USB_DM_X', '9': 'ULPI_RESET', '10': 'USB_EXTVBUS',
            '11': 'ULPI_NXT', '12': 'ULPI_DIR', '13': 'ULPI_STP', '14': 'ULPI_CLK', '15': 'USB_1V8', '16': '3V3', '17': 'ULPI_D7', '18': 'ULPI_D6', '19': 'ULPI_D5', '20': 'ULPI_D4',
            '21': 'ULPI_D3', '22': 'ULPI_D2', '23': 'ULPI_D1', '24': 'ULPI_D0', '25': '3V3', '26': 'USB_1V8', '27': 'NC', '28': 'USB_PHY_XI', '29': 'USB_1V8A', '30': '3V3',
            '31': '3V3', '32': 'USB_RBIAS', '33': 'GND'}
    ic = dict(mfr='Microchip', mpn='USB3300-EZK', mfr2='Microchip', mpn2='USB3300-EZK-TR', fp='Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm',
              ds='https://www.microchip.com/en-us/product/USB3300', title='Microchip USB3300 Hi-Speed USB 2.0 host/device/OTG PHY, ULPI 8-bit, 24 MHz reference, QFN-32')
    pas = [R(12e3, 'USB_RBIAS', 'GND', 'RBIAS 12 k 1 % (datasheet)'), C(C100, 'USB_1V8', 'GND', 'VDD1.8 pin 15 100 nF'), C(C4U7, 'USB_1V8', 'GND', 'VDD1.8 pin 26 4.7 uF low-ESR (internal regulator)'),
           C(C100, 'USB_1V8A', 'GND', 'VDDA1.8 pin 29 100 nF'), C(C4U7, 'USB_1V8A', 'GND', 'VDDA1.8 pin 29 4.7 uF (internal regulator)')] + \
          [C(C100, '3V3', 'GND', f'VDD3.3 100 nF (pins 6/16/25/30) #{i+1}') for i in range(4)] + [
           C(C4U7, '3V3', 'GND', '3V3 bulk 4.7 uF'), C(C1U, 'USB_VBUS', 'GND', 'CVBUS 1 uF (device: 1-10 uF, OTG: 1-6.5 uF; host needs >= 120 uF at the port)'),
           R(10e3, 'ULPI_RESET', 'GND', 'RESET pull-down (datasheet: tie low if unused)'), R(10e3, 'USB_EXTVBUS', 'GND', 'EXTVBUS pull-down (no external VBUS comparator)')]
    xo = (f'{XT}/XO_24MHz_ECS2520MV.kicad_block/XO_24MHz_ECS2520MV.kicad_sch', {'CLK': 'USB_PHY_XI', 'VDD': '3V3', 'OE': 'USB_XO_OE'}, 'Reused design block: XO_24MHz_ECS2520MV', None)
    usb_emc = (f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_blocks/EMC_USB2_HS.kicad_block/EMC_USB2_HS.kicad_sch', {'TXR_DP': 'USB_DP_X', 'TXR_DM': 'USB_DM_X', 'BUS_DP': 'USB_DP', 'BUS_DM': 'USB_DM', 'BUS_VBUS': 'USB_VBUS'}, 'Reused design block: EMC_USB2_HS', None)
    notes = ['USB_PHY_USB3300 - Microchip USB3300 ULPI Hi-Speed USB 2.0 PHY (host/device/OTG) for MCUs with a ULPI link (STM32F4/F7/H7 OTG_HS, i.MX RT, Zynq). Supply 3V3 only: REG_EN = 3V3 enables the internal 1.8 V regulators.',
             'MCU side: ULPI_CLK (60 MHz out from the PHY), ULPI_DIR/NXT/STP, ULPI_D0..D7 - route as a matched bus (+/-5 mm), 50 ohm single-ended, series 22-33 ohm at the source if traces exceed 5 cm. USB_CPEN enables an external VBUS switch (host/OTG).',
             'Clock: the datasheet crystal spec is ESR <= 30 ohm, 0.5 mW drive - the house 24 MHz crystals (ESR 50 ohm) do not meet it, so this block reuses XO_24MHz_ECS2520MV driving XI with a 0-3.3 V clock (XO pin left open), as the datasheet allows.',
             'Bus EMC: reused EMC_USB2_HS (ACM2012-900 CMC provision with 0R fitted, TPD2E2U06 1.5 pF ESD, SMF5.0CA on VBUS). USB_DP/USB_DM/USB_VBUS/USB_ID go to the connector (not in block). The PHY has internal 45 ohm terminations: no series resistors on D+/D-.',
             'Layout (Microchip AN1310): 90 ohm D+/D- pair, 4.7 uF + 100 nF at VDD1.8 and VDDA1.8 pins, RBIAS close to pin 32 with its own ground return, exposed pad to GND with a via array.',
             'Longevity/stock: USB3300 "In Production" at Microchip; distributor stock seen (Future Electronics 9,800). USB3320 is the newer drop-in style alternative (different package/pinout).']
    return xblock(outdir, 'USB_PHY_USB3300', libid, lt, nets, ic, pas, [xo, usb_emc], notes,
                  'Microchip USB3300 ULPI USB 2.0 Hi-Speed PHY with internal regulators, reused 24 MHz XO block and reused EMC_USB2_HS front end (CMC provision, ESD, VBUS TVS).',
                  'usb usb2 high-speed ulpi phy usb3300 otg host device emc esd', {'Reuses': 'XO_24MHz_ECS2520MV, EMC_USB2_HS', 'Longevity': 'Microchip In Production'}, X=114.3, Y=114.3, paper='A2')

def main():
    import shutil
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    made = []
    ed = f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_blocks'
    for fn in (emc_can, emc_485, emc_usb, emc_eth): made.append(fn(ed))
    write_lib(f'{OUT}/Chinmay_EMC/Chinmay_EMC.kicad_sym', [v[0] for v in EMC.values()])
    cs = can_syms(); cd = f'{OUT}/Chinmay_CAN/Chinmay_CAN.kicad_blocks'
    made.append(can_xcvr(cd, cs, 'TCAN1044AV', 'CAN_TCAN1044AV', 'STB', 'TI active, AEC-Q100; DigiKey stock 11,839 (TCAN1044AVDRQ1)', []))
    made.append(can_xcvr(cd, cs, 'TJA1057GT-3', 'CAN_TJA1057GT3', 'S (silent)', 'NXP recommended replacement for TJA1051T/3 (NXP migration table) - VERIFY current stock', []))
    made.append(can_xcvr(cd, cs, 'TCAN3413', 'CAN_TCAN3413', 'STB', 'TI active (data sheet SLLSFS8A); VERIFY stock', [
        'Supply current: 50 mA typ, 60 mA max while dominant with a 50 ohm bus, 130 mA max with a bus short. Give the 3V3 regulator that margin.',
        'Talks to 5 V CAN nodes on the same bus (ISO 11898-2:2016 levels). 5 Mbit/s in normal networks, 8 Mbit/s only in simple ones.',
        'Same pads and pins as CAN_TCAN1044AV. No second source fits as is: TCAN3414DR (pin 5) = shutdown when high, SN65HVD230 (pin 5) = Vref output.'], vbus='3V3'))
    mcp = can_xcvr(cd, cs, 'MCP2562FD', 'CAN_MCP2562FD', 'STBY', 'Microchip active; VERIFY stock', []); made.append(mcp)
    made.append(can_spi(cd, cs, mcp))
    write_lib(f'{OUT}/Chinmay_CAN/Chinmay_CAN.kicad_sym', list(cs.values()))
    rs = rs_syms(); rd = f'{OUT}/Chinmay_RS485/Chinmay_RS485.kicad_blocks'
    made.append(rs_half(rd, rs, 'THVD1450', 'RS485_THVD1450', 'TI active, THVD14xx family; VERIFY stock'))
    made.append(rs_half(rd, rs, 'ADM3065E', 'RS485_ADM3065E', 'ADI production; VERIFY stock'))
    made.append(rs_full(rd, rs))
    write_lib(f'{OUT}/Chinmay_RS485/Chinmay_RS485.kicad_sym', list(rs.values()))
    made.append(w5500(f'{OUT}/Chinmay_ETH_SPI/Chinmay_ETH_SPI.kicad_blocks'))
    made.append(usb3300(f'{OUT}/Chinmay_USB_PHY/Chinmay_USB_PHY.kicad_blocks'))
    os.makedirs(f'{OUT}/fp', exist_ok=True)
    for n, t in FOOTPRINTS.items(): open(f'{OUT}/fp/{n}.kicad_mod', 'w').write(t)
    print('\n'.join(made))
if __name__ == '__main__': main()
