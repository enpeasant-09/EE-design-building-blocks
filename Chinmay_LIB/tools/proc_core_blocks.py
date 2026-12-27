"""Chinmay_PROC_CORE: microcontroller core design blocks. Reuses existing design blocks (XTAL, NOR) by embedding them
unchanged (embed()), so a part change in the source block carries into every larger block that uses it."""
import sys, os, re, json, uuid, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import xtal_blocks as XB, xtal as XT, common as CM, gen
from gen import q, eff
import symx
U = XB.U; LIBS = dict(XB.LIBS)
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.environ.get('PROC_OUT', os.path.join(HERE, 'out_proc_core'))  # generated here, then copied into the repo
KSYM = os.environ.get('KICAD_SYMBOL_DIR', 'C:/Program Files/KiCad/10.0/share/kicad/symbols/')  # stock KiCad symbol libraries
ESP = os.environ.get('ESPRESSIF_KICAD_LIBS', 'kicad-libraries/')  # clone of github.com/espressif/kicad-libraries (CC-BY-SA 4.0)
CM.CAPS.setdefault('CAP-0603-20P-50V-C0G', ('20pF','0603C','Murata','GRM1885C1H200JA01D','Samsung','CL10C200JB8NNNC','20pF 50V C0G 0603'))

# ------------------------------------------------------------------ s-expression helpers
def split_top(text):
    k = text.index('(') + 1; depth = 1; forms = []; start = None; n = len(text)
    while k < n:
        c = text[k]
        if c == '"':
            k += 1
            while text[k] != '"':
                if text[k] == '\\': k += 1
                k += 1
        elif c == '(':
            if depth == 1: start = k
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 1: forms.append(text[start:k + 1])
            if depth == 0: break
        k += 1
    return forms
def head(f): return re.match(r'\((\w+)', f).group(1)
def shift(f, dx, dy):
    f = re.sub(r'\(at ([-\d.]+) ([-\d.]+)', lambda m: f'(at {float(m.group(1)) + dx:.2f} {float(m.group(2)) + dy:.2f}', f)
    return re.sub(r'\(xy ([-\d.]+) ([-\d.]+)\)', lambda m: f'(xy {float(m.group(1)) + dx:.2f} {float(m.group(2)) + dy:.2f})', f)
def newuuids(f): return re.sub(r'\(uuid "[^"]*"\)', lambda m: f'(uuid "{U()}")', f)
def pts_of(f):
    out = [(float(a), float(b)) for a, b in re.findall(r'\(at ([-\d.]+) ([-\d.]+)', f)]
    return out + [(float(a), float(b)) for a, b in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', f)]
def set_props(f, upd):
    for k, v in upd.items():
        if re.search(r'\(property "%s" "' % re.escape(k), f):
            f = re.sub(r'(\(property "%s" )"[^"]*"' % re.escape(k), lambda m: m.group(1) + q(v), f, count=1)
        else:
            f = f.replace('\n  (pin ', f'\n  (property {q(k)} {q(v)} (at 0 0 0) {eff(hide=True)})\n  (pin ', 1)
    return f

def embed(b, path, ax, ay, rename=None, edit=None, title=None):
    """copy every item of an existing block schematic into b, centred on (cx, cy); returns its lib_symbols.
    rename: {old label: new label}; edit: fn(symbol_form) -> symbol_form"""
    txt = open(path).read(); root = re.search(r'\(uuid "([^"]+)"', txt).group(1)
    forms = split_top(txt); libs = []; items = []
    for f in forms:
        h = head(f)
        if h == 'lib_symbols': libs = split_top(f); continue
        if h in ('uuid', 'paper', 'title_block', 'sheet_instances', 'generator', 'generator_version', 'version', 'embedded_fonts', 'text'): continue
        items.append(f)
    pts = [p for f in items for p in pts_of(f)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    g = lambda v: round(v / 2.54) * 2.54
    dx, dy = g(ax - x0), g(ay - y0)
    for f in items:
        f = f.replace(root, b.root); f = shift(f, dx, dy); f = newuuids(f)
        if head(f) == 'label' and rename:
            m = re.match(r'\(label "([^"]*)"', f)
            if m.group(1) in rename: f = f.replace(f'(label "{m.group(1)}"', f'(label "{rename[m.group(1)]}"', 1)
        if head(f) == 'symbol' and edit: f = edit(f)
        b.items.append(f)
    if title: b.text(title, ax, ay - 6, size=1.5, bold=True)
    return libs, (x1 - x0), (y1 - y0)

# ------------------------------------------------------------------ KiCad symbol handling
def flat_symbol(path, name, lib):
    d = symx.extract(path, name); m = re.search(r'\(extends "([^"]*)"\)', d)
    if m:
        bn = m.group(1); base = symx.extract(path, bn)
        t = base.replace(f'(symbol "{bn}"', f'(symbol "{name}"', 1).replace(f'(symbol "{bn}_', f'(symbol "{name}_')
        for k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'):
            v = symx.prop(d, k)
            if v is not None: t = re.sub(r'(\(property "%s" )"[^"]*"' % k, lambda mm: mm.group(1) + '"' + v.replace('\\', '\\\\') + '"', t, count=1)
    else: t = d
    return t.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)

def hdr(name, extra=''):
    return f'(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n{extra}\n)\n'

class BB(XB.B):
    def noconn(self, x, y): self.items.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid "{U()}"))')

LAB = {0: 180, 180: 0, 270: 90, 90: 270}   # pin angle -> label angle (outward)

def place_ic(b, libid, symtxt, ref, val, X, Y, nets, fields, fp, ds, desc, gnd_names=('VSS', 'VSSA', 'GND', 'VREG_PGND')):
    ps = symx.pins(symtxt); seen = set(); nums = []
    for p in ps:
        if p['num'] not in nums: nums.append(p['num'])
    b.sym(libid, ref, val, X, Y, nums, fields=fields, fp=fp, ds=ds, desc=desc, rp=(X - 20, Y - 62), vp=(X + 2, Y - 62))
    for p in ps:
        px, py = X + p['x'], Y - p['y']; key = (round(px, 2), round(py, 2))
        if key in seen: continue
        seen.add(key)
        net = nets.get(p['num'], nets.get(p['name']))
        if p['et'] == 'no_connect' or (net is None and p['name'] == 'NC'): b.noconn(px, py); continue
        if net is None and any(p['name'].startswith(g) for g in gnd_names): net = 'GND'
        if net is None:
            m = re.match(r'(P[A-Z]\d+|GPIO\d+)', p['name']); net = m.group(1) if m else re.sub(r'[^A-Za-z0-9_+]', '_', p['name'])
        if net == 'GND': b.gnd(px, py)
        else: b.label(net, px, py, LAB[p['ang']])
    return ps

def pfields(fd): return XB.pfields(fd)
def sw_fields(): return gen.bomfields('C&K', 'PTS636SM25SMTRLFS', 'C&K', 'PTS636SL25SMTRLFS')

def place_passives(b, items, x0, y0, cols=12, dx=20.32, dy=25.4):
    for k, it in enumerate(items):
        x = x0 + dx * (k % cols); y = y0 + dy * (k // cols); kind = it['kind']
        top = it['top']; bot = it['bot']
        if kind == 'C':
            fd = CM.cap_fields(it['ipn']); lib = 'Device:C_Small'
            b.sym(lib, 'C?', fd['value'], x, y, ['1', '2'], fields=pfields(fd), fp=fd['fp'], desc=f'{fd["desc"]} - {it["desc"]}', dnp=it.get('dnp', False), rp=(x + 2, y - 1.5), vp=(x + 2, y + 1.0), hide_ref=True)
        elif kind == 'R':
            fd = CM.r_fields(it['ohm'])
            if it['ohm'] and it['ohm'] < 100 and it['ohm'] != int(it['ohm']): fd['mpn2'] = 'ERJ-3EKF' + ('%g' % it['ohm']).replace('.', 'R') + 'V'
            b.sym('Device:R_Small', 'R?', fd['value'], x, y, ['1', '2'], fields=pfields(fd), fp=CM.FP['0603R'], desc=f'{fd["desc"]} - {it["desc"]}', dnp=it.get('dnp', False), rp=(x + 2, y - 1.5), vp=(x + 2, y + 1.0), hide_ref=True)
        elif kind == 'L':
            b.sym('Device:L_Small', 'L?', '3.3uH', x, y, ['1', '2'], fields=gen.bomfields('Abracon', 'AOTA-B201610S3R3-101-T', '', ''), fp='Chinmay_Footprints:L_0806_2016Metric_AOTA-B201610S',
                  desc='3.3uH 2016 (0806) power inductor for RP2350 on-chip buck (Raspberry Pi hardware design guide). land pattern per Abracon datasheet (pads 1.00 x 1.60 mm, 1.00 mm gap)', rp=(x + 2, y - 1.5), vp=(x + 2, y + 1.0), hide_ref=True)
        elif kind == 'SW':
            b.sym('Switch:SW_Push', 'SW?', it['name'], x, y, ['1', '2'], fields=sw_fields(), fp='Button_Switch_SMD:SW_Tactile_SPST_NO_Straight_CK_PTS636Sx25SMTRLFS',
                  desc=f'Tactile switch - {it["desc"]}', rp=(x + 3, y - 1.5), vp=(x + 3, y + 1.0), hide_ref=True)
        if kind == 'SW':
            b.label(top, x - 5.08, y, 180)
            if bot == 'GND': b.gnd(x + 5.08, y)
            else: b.label(bot, x + 5.08, y, 0)
        else:
            b.label(top, x, y - 2.54, 90)
            if bot == 'GND': b.gnd(x, y + 2.54)
            else: b.label(bot, x, y + 2.54, 270)
def C(ipn, top, bot='GND', desc='', dnp=False): return dict(kind='C', ipn=ipn, top=top, bot=bot, desc=desc, dnp=dnp)
def R(ohm, top, bot, desc='', dnp=False): return dict(kind='R', ohm=ohm, top=top, bot=bot, desc=desc, dnp=dnp)
def SW(name, top, desc, bot='GND'): return dict(kind='SW', name=name, top=top, bot=bot, desc=desc)
C100, C1U, C2U2, C4U7, C10U = 'CAP-0603-100N-50V-X7R', 'CAP-0603-1U-16V-X7R', 'CAP-0603-2U2-10V-X7R', 'CAP-0603-4U7-10V-X5R', 'CAP-1206-10U-25V-X7R'
def dec(net, n, desc, ipn=C100): return [C(ipn, net, 'GND', desc) for _ in range(n)]

# ------------------------------------------------------------------ reusable sub-blocks
def build_xtal12(outdir):
    row = (12e6, '12M', 'ABM8-272-T3', 'ABM8-272', 10, 50, 3.0, 100, 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', '', 'STM32 HSE, RP2350 (Raspberry Pi reference crystal), 12 MHz USB-boot')
    XT.DS['ABM8-272'] = 'https://abracon.com/datasheets/ABM8-272-T3.pdf'
    name, b, libs, meta = XB.crystal_block(row)
    alt = [('Shenzhen SCTF', 'SX3B12.000F1010F30'), ('YIC', '12M10PI/XT324-10/20'), ('Suntsu', 'SXT32410AA48-12.000M'), ('Abracon', 'ABM8G-106-12.000MHZ-T'), ('ECS', 'ECS-120-10-33-AGM-TR')]
    upd = {'Manufacturer': 'Abracon', 'MPN1': 'ABM8-272-T3', 'MFR2': alt[0][0], 'MPN2': alt[0][1], 'Procurement': 'https://www.digikey.in/en/products/result?keywords=ABM8-272-T3'}
    for i, (m, p) in enumerate(alt[1:], 3): upd[f'MFR{i}'] = m; upd[f'MPN{i}'] = p
    upd['Alternates'] = ('5 alternates, all 12 MHz / CL 10 pF / 3.2x2.5 mm, STM32 only. MPN2 SCTF, MPN3 YIC, MPN4 Suntsu (ESR 100 ohm) and MPN5 Abracon ABM8G-106 (ESR 120 ohm) are -40..85 C per DigiKey; '
                         'MPN6 ECS-120-10-33-AGM-TR (ESR 100 ohm) is -20..70 C only - commercial builds. gm_crit = 4*ESR*(2*pi*f)^2*(C0+CL)^2 = 0.38-0.46 mA/V at ESR 100-120, C0 3 pF, '
                         'vs 1.5 mA/V Gm_crit_max in the STM32C071, G0 and H533 datasheets. NOT for RP2350 (needs ESR <= 50 ohm: ABM8-272-T3 only). Datasheet: C0 3.0 pF max, drive 10-200 uW.')
    b.items[0] = set_props(b.items[0], upd)
    b.text('Common PROC_CORE crystal: 12 MHz, CL 10 pF, ESR 50 ohm (ABM8-272-T3, Raspberry Pi RP2350 reference). C1 = C2 = 15 pF C0G (Raspberry Pi value; 2*(CL-Cs) with Cs 2 pF gives 16 pF).\n'
           'Alternates MPN2..MPN6 (ESR 100-120 ohm; MPN6 is -20..70 C) are for STM32 only; ABM8-272-T3 is the only part verified for the RP2350. Reused unchanged by PROC_STM32C071 / G0B1 / H533 / RP2350.', 66.0, 105.0, size=1.1)
    d = os.path.join(outdir, name + '.kicad_block'); os.makedirs(d)
    b.write(os.path.join(d, name + '.kicad_sch'), name, libs)
    meta['desc'] += ' Common PROC_CORE crystal (RP2350 reference part), 5 alternates for STM32.'
    meta['kw'] += ' abm8-272 abracon rp2350 stm32 12mhz'; meta['fields'].update({'Alternates': '5 (ESR 100-120 ohm, STM32 only; 4 are -40..85 C)'})
    json.dump({'description': meta['desc'], 'keywords': meta['kw'], 'fields': meta['fields']}, open(os.path.join(d, name + '.json'), 'w'), indent=2)
    return name, os.path.join(d, name + '.kicad_sch')

def build_debug(outdir):
    libid = 'Connector:Conn_ARM_JTAG_SWD_10'; st = flat_symbol(KSYM + 'Connector.kicad_sym', 'Conn_ARM_JTAG_SWD_10', 'Connector')
    b = BB(U()); X, Y = 101.6, 76.2
    nets = {'1': 'VTREF', '2': 'SWDIO', '4': 'SWCLK', '6': 'SWO', '8': 'TDI', '10': 'NRST', '3': 'GND', '5': 'GND', '9': 'GND'}
    ps = symx.pins(st)
    b.sym(libid, 'J?', 'TC2050-IDC-NL', X, Y, [p['num'] for p in ps], fields=gen.bomfields('Tag-Connect', 'TC2050-IDC-NL', 'Tag-Connect', 'TC2050-IDC'),
          fp='Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical', ds='https://www.tag-connect.com/product/tc2050-idc-nl-10-pin-no-legs-cable-with-ribbon-connector',
          desc='Tag-Connect TC2050-IDC-NL 10-pin footprint (ARM Cortex debug pinout): SWD + JTAG; BOM part is the cable', rp=(X - 10, Y - 14), vp=(X + 2, Y - 14))
    for p in ps:
        px, py = X + p['x'], Y - p['y']; n = nets.get(p['num'])
        if p['num'] == '7': b.noconn(px, py)
        elif n == 'GND': b.gnd(px, py)
        else: b.label(n, px, py, LAB[p['ang']])
    b.text('PROC_DEBUG_TC2050 - Tag-Connect TC2050-IDC-NL (no legs), 10-pin ARM Cortex debug pinout, footprint only (no connector fitted)\n'
           '1 VTref(3V3)  2 SWDIO/TMS  3 GND  4 SWCLK/TCK  5 GND  6 SWO/TDO  7 KEY (no pad function)  8 TDI  9 GNDDetect  10 NRST\n'
           'SWD-only MCUs leave TDI/SWO unconnected. Cable: TC2050-IDC-NL (with legs: TC2050-IDC).  Verified: TC2050 pad n = Cortex 10-pin n (Tag-Connect cable pages); the standard cable leaves pads 5 and 9 unconnected.', 40.0, 112.0, size=1.1)
    libs = [st, LIBS['power:GND']]
    name = 'PROC_DEBUG_TC2050'; d = os.path.join(outdir, name + '.kicad_block'); os.makedirs(d)
    b.write(os.path.join(d, name + '.kicad_sch'), name, libs)
    json.dump({'description': 'Tag-Connect TC2050-IDC-NL debug port (SWD + JTAG, ARM Cortex 10-pin pinout), footprint only. Reused by all PROC_CORE MCU blocks.',
               'keywords': 'tag-connect tc2050 swd jtag debug cortex 10-pin programming', 'fields': {'MPN1': 'TC2050-IDC-NL', 'Manufacturer': 'Tag-Connect'}},
              open(os.path.join(d, name + '.json'), 'w'), indent=2)
    return name, os.path.join(d, name + '.kicad_sch')

# ------------------------------------------------------------------ MCU blocks
DBG_NETS = {'VTREF': '3V3'}
def hse_note(extra=''):
    return ('Crystal: reused design block XTAL_12MHz_ABM8272 (12 MHz ABM8-272-T3, CL 10 pF, ESR 50 ohm, 2 x 15 pF C0G, Rext, Rf DNP) embedded unchanged. ' + extra)

def build_mcu(s, outdir, xtal_path, dbg_path, nor_path):
    b = BB(U()); X, Y = s.get('X', 170.0), s.get('Y', 150.0)
    libid = s['libid']; st = s['symtxt']
    ps = place_ic(b, libid, st, 'U?', s['mpn'], X, Y, s['nets'], gen.bomfields(s['mfr'], s['mpn'], s['mfr2'], s['mpn2']), s['fp'], s['ds'], s['title'])
    ys = [p['y'] for p in ps]; H = (max(ys) - min(ys)); bot = Y + max(ys) + 8
    libs = {libid: st, 'Device:R_Small': LIBS['Device:R_Small'], 'Device:C_Small': LIBS['Device:C_Small'], 'power:GND': LIBS['power:GND'], 'Switch:SW_Push': s_sw}
    RX = X + 70; cy = Y - 95
    def emb(path, ren, edt, title):
        nonlocal cy
        ls, w, h = embed(b, path, RX, cy, ren, edt, title)
        for l in ls: libs[re.match(r'\(symbol "([^"]+)"', l).group(1)] = l
        cy += h + 22
    if s.get('xtal'): emb(xtal_path, s['xtal'].get('rename'), s['xtal'].get('edit'), 'Reused design block: XTAL_12MHz_ABM8272')
    emb(dbg_path, DBG_NETS if not s.get('dbg') else {**DBG_NETS, **s['dbg']}, None, 'Reused design block: PROC_DEBUG_TC2050')
    if s.get('nor'): emb(nor_path, s['nor'], None, 'Reused design block: NOR_QSPI_128Mb_W25Q128JVS')
    bot = max(bot, cy)
    if any(i['kind'] == 'L' for i in s['pas']): libs['Device:L_Small'] = LIBS['Device:L_Small']
    place_passives(b, s['pas'], round((X - 110) / 2.54) * 2.54, round((bot + 24) / 2.54) * 2.54, cols=12, dx=20.32, dy=25.4)
    b.text('\n'.join(s['notes']), 25.4, 22.86, size=1.27)
    d = os.path.join(outdir, s['name'] + '.kicad_block'); os.makedirs(d)
    fpth = os.path.join(d, s['name'] + '.kicad_sch'); b.write(fpth, s['name'], list(libs.values()))
    t = open(fpth).read().replace('(paper "A4")', '(paper "A2")'); open(fpth, 'w').write(t)
    json.dump({'description': s['desc'], 'keywords': s['kw'], 'fields': {'MPN1': s['mpn'], 'Manufacturer': s['mfr'], 'Package': s['fp'].split(':')[1], 'Longevity': s['longevity'], 'Reuses': s['reuses']}},
              open(os.path.join(d, s['name'] + '.json'), 'w'), indent=2)
    st2 = re.sub(r'"(?:[^"\\]|\\.)*"', '""', t); assert st2.count('(') == st2.count(')'), s['name']
    return fpth

s_sw = flat_symbol(KSYM + 'Switch.kicad_sym', 'SW_Push', 'Switch')
LIBS['Device:L_Small'] = LIBS.get('Device:L_Small')

def rext_edit(ohm):
    def f(sym):
        if '"Rext' in sym or 'Rext drive limiter' in sym:
            fd = CM.r_fields(ohm)
            sym = set_props(sym, {'Value': fd['value'], 'IPN': fd['ipn'], 'Manufacturer': fd['mfr'], 'MPN1': fd['mpn'], 'MFR2': fd['mfr2'], 'MPN2': fd['mpn2'],
                                  'Description': f'{fd["desc"]} - Rext in series with XOUT (1k per Raspberry Pi RP2350 hardware design guide: prevents overdriving the crystal at IOVDD 3.3 V)'})
        return sym
    return f

def specs():
    S = []
    c0 = KSYM + 'MCU_ST_STM32C0.kicad_sym'; g0 = KSYM + 'MCU_ST_STM32G0.kicad_sym'; h5 = KSYM + 'MCU_ST_STM32H5.kicad_sym'
    common_stm = lambda extra: {'xtal': {'rename': {'XIN': 'OSC_IN', 'XOUT': 'OSC_OUT'}}, **extra}
    # --- STM32C071
    S.append(common_stm(dict(
        name='PROC_STM32C071', libid='MCU_ST_STM32C0:STM32C071CBTx', symtxt=flat_symbol(c0, 'STM32C071CBTx', 'MCU_ST_STM32C0'),
        mfr='STMicroelectronics', mpn='STM32C071CBT6', mfr2='STMicroelectronics', mpn2='STM32C071CBT6TR', fp='Package_QFP:LQFP-48_7x7mm_P0.5mm', ds='https://www.st.com/resource/en/datasheet/stm32c071cb.pdf',
        title='STM32C071CB Cortex-M0+ 48 MHz, 128 KB flash, USB FS device (crystal-less), LQFP-48',
        desc='STMicroelectronics STM32C071CBT6 Cortex-M0+ MCU core: decoupling, NRST, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect TC2050 SWD port (reused debug block). 10-year longevity program.',
        kw='stm32c071 stm32c0 cortex-m0+ mcu microcontroller usb lqfp48 tag-connect swd', longevity='ST 10-year longevity program (rolling, renewed annually)', reuses='XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050',
        nets={'6': '3V3', '5': 'VREF+', '8': 'OSC_IN', '9': 'OSC_OUT', '10': 'NRST', '33': 'USB_DM', '34': 'USB_DP', '35': 'SWDIO', '36': 'SWCLK', '42': 'SWO'},
        dbg={'TDI': 'DBG_TDI'},
        pas=dec('3V3', 1, 'VDD/VDDA 100 nF at pin 6 (ST datasheet Fig. 14)') + [C(C4U7, '3V3', 'GND', 'VDD/VDDA 4.7 uF bulk (ST datasheet Fig. 14)'), C(C100, 'VREF+', 'GND', 'VREF+ 100 nF (ST datasheet Fig. 14)'),
              R(0, '3V3', 'VREF+', 'VREF+ tied to VDDA (remove to feed an external reference)'), C(C100, 'NRST', 'GND', 'NRST 100 nF (ST: only component needed on NRST)'), SW('RESET', 'NRST', 'NRST push-button')],
        notes=['PROC_STM32C071 - STM32C071CBT6 (LQFP-48, Cortex-M0+ 48 MHz, 128 KB flash, 24 KB RAM). Labels are the MCU pin names; rename to your nets. Supply: 3V3 (2.0-3.6 V).',
               'Power (ST datasheet Fig. 14): 100 nF on VDD/VDDA + VREF+, 4.7 uF bulk on VDD/VDDA, all on the pin side of the board. NRST: 100 nF to GND (internal pull-up). BOOT0 is PA14 (shared with SWCLK, option-byte selected, pull-down at reset).',
               'USB FS device (PA11 = USB_DM pin 33, PA12 = USB_DP pin 34 in the default mapping): fan out USB_DM / USB_DP / VBUS to the connector block; place ESD at the connector. Crystal-less operation uses the 48 MHz HSI48 with clock recovery (HSE not needed for USB).',
               hse_note('HSE is 4-48 MHz (datasheet). Needed gm_crit with the shared crystal (ESR 50-100 ohm, C0 3 pF, CL 10 pF, 12 MHz) is 0.19-0.46 mA/V; ST C071 datasheet (Table 39) gives Gm max critical crystal transconductance 1.5 mA/V - OK (margin 3.3x at ESR 120). Fit the crystal only if you need better than the +/-1 % HSI48.'),
               'Debug: Tag-Connect TC2050-IDC-NL, SWD only (Cortex-M0+ has no SWO/TDI). Reused block PROC_DEBUG_TC2050.',
               'Longevity: ST rolling 10-year commitment (STM32C0 series). Stock seen at DigiKey (1,789 STM32C071CBT6). VERIFY: LQFP-48 pin map vs KiCad symbol; keep PA14 (BOOT0) low at reset or set option bytes.'])))
    # --- STM32G0B1
    S.append(common_stm(dict(
        name='PROC_STM32G0B1', libid='MCU_ST_STM32G0:STM32G0B1CETx', symtxt=flat_symbol(g0, 'STM32G0B1CETx', 'MCU_ST_STM32G0'),
        mfr='STMicroelectronics', mpn='STM32G0B1CET6', mfr2='STMicroelectronics', mpn2='STM32G0B1CET6TR', fp='Package_QFP:LQFP-48_7x7mm_P0.5mm', ds='https://www.st.com/resource/en/datasheet/stm32g0b1ce.pdf',
        title='STM32G0B1CE Cortex-M0+ 64 MHz, 512 KB flash, USB FS + FDCAN + USB-PD, LQFP-48',
        desc='STMicroelectronics STM32G0B1CET6 Cortex-M0+ MCU core: decoupling, NRST, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect TC2050 SWD port (reused debug block). 10-year longevity program.',
        kw='stm32g0b1 stm32g0 cortex-m0+ mcu microcontroller usb fdcan ucpd lqfp48 tag-connect swd', longevity='ST 10-year longevity program (rolling, renewed annually)', reuses='XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050',
        nets={'4': '3V3', '5': 'VREF+', '6': '3V3', '8': 'OSC_IN', '9': 'OSC_OUT', '10': 'NRST', '33': 'USB_DM', '34': 'USB_DP', '35': 'SWDIO', '36': 'SWCLK', '42': 'SWO'},
        dbg={'TDI': 'DBG_TDI'},
        pas=dec('3V3', 2, 'VDD/VDDA 100 nF (pin 6) and VBAT 100 nF (pin 4)') + [C(C4U7, '3V3', 'GND', 'VDD/VDDA 4.7 uF bulk'), C(C100, 'VREF+', 'GND', 'VREF+ 100 nF'),
              R(0, '3V3', 'VREF+', 'VREF+ tied to VDDA (remove to feed an external reference)'), C(C100, 'NRST', 'GND', 'NRST 100 nF'), SW('RESET', 'NRST', 'NRST push-button')],
        notes=['PROC_STM32G0B1 - STM32G0B1CET6 (LQFP-48, Cortex-M0+ 64 MHz, 512 KB flash, 144 KB RAM, USB FS, FDCAN, USB-PD UCPD). Supply 3V3 (1.7-3.6 V).',
               'VBAT is tied to 3V3 with 100 nF (no battery). VDD/VDDA pin 6: 100 nF + 4.7 uF. VREF+ tied to VDDA through a 0R link with 100 nF. NRST: 100 nF to GND. BOOT0 is PA14 (nBOOT_SEL option byte).',
               'USB FS: PA11 = USB_DM (pin 33), PA12 = USB_DP (pin 34) fan out to the connector block (ESD at the connector). Crystal-less USB using HSI48.',
               hse_note('G0 HSE is 4-48 MHz; the ST G0 table (G0C1 datasheet) gives Gm_crit_max 1.5 mA/V vs 0.19-0.46 mA/V needed with the shared crystal (ESR 50-100 ohm) - OK.'), 'Debug: Tag-Connect TC2050-IDC-NL, SWD only. Reused block PROC_DEBUG_TC2050.',
               'Longevity: ST rolling 10-year commitment (STM32G0). Stock: STM32G0B1 family listed at DigiKey/Mouser. VERIFY STM32G0B1CET6 stock before ordering.'])))
    # --- STM32H533
    S.append(common_stm(dict(
        name='PROC_STM32H533', libid='MCU_ST_STM32H5:STM32H533CETx', symtxt=flat_symbol(h5, 'STM32H533CETx', 'MCU_ST_STM32H5'),
        mfr='STMicroelectronics', mpn='STM32H533CET6', mfr2='STMicroelectronics', mpn2='STM32H533CET6TR', fp='Package_QFP:LQFP-48_7x7mm_P0.5mm', ds='https://www.st.com/resource/en/datasheet/stm32h533ce.pdf',
        title='STM32H533CE Cortex-M33 250 MHz, 512 KB flash, USB FS, FDCAN, LQFP-48',
        desc='STMicroelectronics STM32H533CET6 Cortex-M33 MCU core: decoupling, VCAP, NRST, BOOT0, shared 12 MHz HSE crystal (reused XTAL block), USB FS fan-out, Tag-Connect TC2050 SWD/JTAG port (reused debug block). 10-year longevity (to Jan 2035, rolling).',
        kw='stm32h533 stm32h5 cortex-m33 mcu microcontroller usb fdcan lqfp48 tag-connect jtag swd trustzone', longevity='ST 10-year commitment, STM32H5: available up to Jan 2035 (renewed annually)', reuses='XTAL_12MHz_ABM8272, PROC_DEBUG_TC2050',
        nets={'1': '3V3', '9': '3V3', '24': '3V3', '36': '3V3', '48': '3V3', '22': 'VCAP', '46': 'VCAP', '5': 'OSC_IN', '6': 'OSC_OUT', '7': 'NRST', '44': 'BOOT0', '32': 'USB_DM', '33': 'USB_DP',
              '34': 'SWDIO', '37': 'SWCLK', '38': 'TDI', '39': 'SWO', '40': 'NJTRST'},
        pas=dec('3V3', 3, 'VDD 100 nF at pins 24 / 36 / 48') + [C(C4U7, '3V3', 'GND', 'VDD 4.7 uF bulk (ST AN5711)'), C(C100, '3V3', 'GND', 'VBAT 100 nF (VBAT tied to VDD)'), C(C1U, '3V3', 'GND', 'VDDA 1 uF (pin 9)'), C(C100, '3V3', 'GND', 'VDDA 100 nF (pin 9)'),
              C(C2U2, 'VCAP', 'GND', 'VCAP pin 22 2.2 uF (ST AN5711)'), C(C2U2, 'VCAP', 'GND', 'VCAP pin 46 2.2 uF (ST AN5711)'), R(10e3, 'BOOT0', 'GND', 'BOOT0 pull-down (ST AN5711 reference uses 10k)'),
              C(C100, 'NRST', 'GND', 'NRST 100 nF'), SW('RESET', 'NRST', 'NRST push-button'), SW('BOOT', 'BOOT0', 'BOOT0 to 3V3: tie BOOT0 label to 3V3 to enter system bootloader', bot='3V3')],
        notes=['PROC_STM32H533 - STM32H533CET6 (LQFP-48, Cortex-M33 250 MHz with TrustZone, 512 KB flash, 272 KB RAM, USB FS, FDCAN). Supply 3V3 (1.71-3.6 V, no SMPS on this part).',
               'ST AN5711 (LQFP48/64): 100 nF per VDD/VSS pair + >= 4.7 uF ceramic; VDDA 1 uF + 100 nF (VREF+ bonded to VDDA internally); VCAP x2 2.2 uF each (two pins, tie together); VBAT tied to VDD with 100 nF; VDDUSB is internally tied to VDD.',
               'BOOT0 (pin 44): 10k pull-down (AN5711 reference) + switch to 3V3. NRST: 100 nF. SWD on PA13/PA14; JTAG also on PA15 (TDI), PB3 (TDO/SWO), PB4 (NJTRST - not on the 10-pin port).',
               'USB FS: PA11 = USB_DM (pin 32), PA12 = USB_DP (pin 33); crystal-less (HSI48 + CRS). Fan out to the connector block (ESD at the connector).',
               hse_note('H533 HSE is 4-50 MHz; needed gm_crit is 0.19-0.46 mA/V with the shared crystal. the ST H533 datasheet gives Gmcritmax 1.5 mA/V - OK.'), 'Debug: Tag-Connect TC2050-IDC-NL with full JTAG (TDI wired). Reused block PROC_DEBUG_TC2050.',
               'Longevity: ST 10-year commitment, STM32H5 (H533: available up to Jan 2035, renewed annually). Stock: DigiKey ~1,200-1,340 STM32H533CET6 (active). VERIFY: VCAP/VDD counts vs the full datasheet.'])))
    # --- RP2350A
    S.append(dict(
        name='PROC_RP2350', libid='MCU_RaspberryPi:RP2350A', symtxt=flat_symbol(KSYM + 'MCU_RaspberryPi.kicad_sym', 'RP2350A', 'MCU_RaspberryPi'),
        mfr='Raspberry Pi', mpn='SC1509(13)', mfr2='Raspberry Pi', mpn2='RP2350A', fp='Package_DFN_QFN:QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm', ds='https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf',
        title='RP2350A dual Cortex-M33 / Hazard3 RISC-V 150 MHz, 520 KB SRAM, QFN-60, external QSPI flash',
        desc='Raspberry Pi RP2350A MCU core following the Raspberry Pi "Hardware design with RP2350" minimal design: on-chip buck with 3.3 uH inductor, shared 12 MHz crystal (reused XTAL block, 1k Rext), 128 Mbit QSPI flash (reused NOR block), BOOTSEL/RUN, USB FS fan-out with 27R, Tag-Connect TC2050 SWD (reused debug block). Production until at least Jan 2045.',
        kw='rp2350 rp2350a raspberry pi cortex-m33 risc-v hazard3 mcu microcontroller usb qspi qfn60 tag-connect swd', longevity='Raspberry Pi: in production until at least January 2045', reuses='XTAL_12MHz_ABM8272 (Rext 1k), NOR_QSPI_128Mb_W25Q128JVS, PROC_DEBUG_TC2050',
        xtal={'rename': {'XIN': 'XIN', 'XOUT': 'XOUT'}, 'edit': rext_edit(1000)},
        nor={'CLK': 'QSPI_SCLK', 'CS#': 'QSPI_SS', 'IO0': 'QSPI_SD0', 'IO1': 'QSPI_SD1', 'IO2': 'QSPI_SD2', 'IO3': 'QSPI_SD3', 'VDD': '3V3'},
        nets={'1': '3V3', '11': '3V3', '20': '3V3', '30': '3V3', '38': '3V3', '45': '3V3', '6': '1V1', '23': '1V1', '39': '1V1', '44': '3V3', '46': 'VREG_AVDD', '48': 'VREG_LX', '49': '3V3', '50': '1V1',
              '51': 'USB_DM_CHIP', '52': 'USB_DP_CHIP', '53': '3V3', '54': '3V3', '21': 'XIN', '22': 'XOUT', '24': 'SWCLK', '25': 'SWDIO', '26': 'RUN', '60': 'QSPI_SS', '55': 'QSPI_SD3', '56': 'QSPI_SCLK',
              '57': 'QSPI_SD0', '58': 'QSPI_SD2', '59': 'QSPI_SD1', '61': 'GND', '47': 'GND', '40': 'GPIO26', '41': 'GPIO27', '42': 'GPIO28', '43': 'GPIO29'},
        dbg={'NRST': 'RUN', 'SWO': 'DBG_SWO', 'TDI': 'DBG_TDI'},
        pas=dec('3V3', 6, 'IOVDD 100 nF (pins 1, 11, 20, 30, 38, 45)') + dec('1V1', 3, 'DVDD 100 nF (pins 6, 23, 39)') + dec('3V3', 1, 'ADC_AVDD 100 nF (pin 44)') + dec('3V3', 1, 'USB_OTP_VDD + QSPI_IOVDD 100 nF (pins 53/54 share one cap, Raspberry Pi C12)') + [
              C(C4U7, '3V3', 'GND', 'VREG_VIN 4.7 uF (pin 49, Raspberry Pi C6; reference uses 0402)'), C(C4U7, '1V1', 'GND', 'VREG output 4.7 uF at VREG_FB (Raspberry Pi C7; reference uses 0402)'),
              dict(kind='L', top='VREG_LX', bot='1V1', desc='VREG_LX to 1V1 3.3 uH'), R(33, '3V3', 'VREG_AVDD', 'VREG_AVDD RC filter 33 ohm (Raspberry Pi R3)'), C(C4U7, 'VREG_AVDD', 'GND', 'VREG_AVDD filter 4.7 uF (Raspberry Pi C9)'),
              R(27, 'USB_DM_CHIP', 'USB_DM', 'USB_DM 27 ohm series, close to chip (Raspberry Pi R8)'), R(27, 'USB_DP_CHIP', 'USB_DP', 'USB_DP 27 ohm series, close to chip (Raspberry Pi R7)'),
              R(1000, 'QSPI_SS', 'BOOTSEL_SW', 'BOOTSEL 1k from QSPI_SS to switch (Raspberry Pi R6)'), SW('BOOTSEL', 'BOOTSEL_SW', 'BOOTSEL: hold while RUN toggles to enter USB boot'), SW('RUN', 'RUN', 'RUN (reset) push-button'),
              R(10e3, '3V3', 'QSPI_SS', 'QSPI_SS pull-up, DNP (Raspberry Pi R1: fit only if the flash needs it)', True)],
        notes=['PROC_RP2350 - RP2350A (QFN-60, 150 MHz dual Cortex-M33 / Hazard3, 520 KB SRAM) after Raspberry Pi "Hardware design with RP2350" (RP2350A minimal design). Supply 3V3 only; the on-chip buck makes 1V1 (DVDD).',
               'VREG: 3.3 uH inductor (Abracon AOTA-B201610S3R3-101-T per Raspberry Pi) from VREG_LX to 1V1; VREG_VIN 4.7 uF; 1V1 output 4.7 uF; VREG_AVDD via 33 ohm + 4.7 uF. Reference uses 0402 4.7 uF caps; house 0603 used here. Inductor footprint L_0806_2016Metric_AOTA-B201610S follows the Abracon recommended land pattern (pads 1.00 x 1.60 mm, 1.00 mm gap); 3.3 uH, DCR 115 mOhm typ.',
               'Decoupling: one 100 nF per power pin (pins 53/54 share one). Crystal: reused block XTAL_12MHz_ABM8272 with Rext = 1k (Raspberry Pi R2) and 15 pF caps (their C3/C4). ESR must be <= 50 ohm: use ABM8-272-T3 only.',
               'USB: 27 ohm series on USB_DP/USB_DM close to the chip, 90 ohm differential, no pull-ups; ESD at the connector. BOOTSEL: 1k from QSPI_SS to a switch (hold at reset for USB boot). RUN: push-button (internal pull-up).',
               'QSPI flash: reused design block NOR_QSPI_128Mb_W25Q128JVS (Raspberry Pi reference flash W25Q128JV, 128 Mbit max). QSPI_IOVDD = 3V3. Debug: Tag-Connect TC2050 SWD (RUN = reset).',
               'Longevity: Raspberry Pi "expects" production until at least Jan 2045 (RP2350) - an expectation, not a contract. Stock: DigiKey SC1509(13) 2,748 (US). MPN SC1509(13) is the DigiKey/Raspberry Pi reel part; RP2350A at LCSC/JLCPCB.',
               'VERIFY: 0603 vs 0402 VREG caps; QFN-60 EP 3.4 mm footprint vs Raspberry Pi land pattern; USB_OTP_VDD tied to 3V3 as in the reference.']))
    return S

def esp_spec():
    st = flat_symbol(ESP + 'symbols/Espressif.kicad_sym', 'ESP32-C5-WROOM-1', 'Chinmay_PROC_CORE').replace('PCM_Espressif:ESP32-C5-WROOM-1', 'Chinmay_Footprints:ESP32-C5-WROOM-1')
    return dict(
        name='PROC_ESP32C5', libid='Chinmay_PROC_CORE:ESP32-C5-WROOM-1', symtxt=st, X=170.0, Y=150.0,
        mfr='Espressif Systems', mpn='ESP32-C5-WROOM-1-N4', mfr2='', mpn2='', fp='Chinmay_Footprints:ESP32-C5-WROOM-1', ds='https://www.espressif.com/sites/default/files/documentation/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf',
        title='ESP32-C5-WROOM-1-N4 module: dual-band Wi-Fi 6, Bluetooth LE 5, 802.15.4, 4 MB flash, PCB antenna',
        desc='Espressif ESP32-C5-WROOM-1-N4 module core: 3V3 decoupling, EN reset RC, BOOT/RESET buttons, USB Serial/JTAG fan-out (IO13/IO14) and Tag-Connect TC2050 JTAG port on MTMS/MTDI/MTCK/MTDO (reused debug block). The module carries its own 48 MHz crystal and flash, so no crystal block is used. 12-year SoC longevity (to Jan 2037).',
        kw='esp32-c5 wroom wifi6 dual-band 5ghz bluetooth le zigbee thread module risc-v tag-connect jtag usb', longevity='Espressif 12-year commitment for ESP32-C5 (Jan 2025 - Jan 2037)', reuses='PROC_DEBUG_TC2050 (module has its own 48 MHz crystal and flash)',
        nets={'2': '3V3', '3': 'NRST', '4': 'SWDIO', '5': 'TDI', '17': 'SWCLK', '16': 'SWO', '13': 'USB_DM', '14': 'USB_DP', '15': 'GPIO28', '24': 'U0RXD', '25': 'U0TXD', '1': 'GND', '28': 'GND', '29': 'GND'},
        pas=[C(C10U, '3V3', 'GND', '3V3 10 uF bulk (Espressif module schematic)'), C(C1U, '3V3', 'GND', '3V3 1 uF (Espressif module schematic)'), C(C100, '3V3', 'GND', '3V3 100 nF (Espressif module schematic)'),
             R(10e3, '3V3', 'NRST', 'EN pull-up (Espressif: R = 10k)'), C(C1U, 'NRST', 'GND', 'EN delay cap (Espressif: C = 1 uF)'), SW('RESET', 'NRST', 'EN (reset) push-button'),
             SW('BOOT', 'GPIO28', 'BOOT: hold low (GPIO28 = 0 with GPIO27 = 1) at reset for download mode')],
        notes=['PROC_ESP32C5 - ESP32-C5-WROOM-1-N4 module (Wi-Fi 6 2.4/5 GHz, BLE 5, Zigbee/Thread, 4 MB flash, PCB antenna). Supply 3V3 (3.0-3.6 V), >= 0.6 A peak capability. Symbol and footprint: Espressif kicad-libraries (CC-BY-SA 4.0).',
               'EN: 10k pull-up + 1 uF to GND (Espressif RC delay recommendation) + reset button. Boot strapping: GPIO28 = 1 (default pull-up) gives SPI boot; GPIO27 = 1 and GPIO28 = 0 gives download boot - BOOT button pulls GPIO28 low. Do not drive strapping pins GPIO25/26/27/28 and MTMS/MTDI at reset.',
               'USB Serial/JTAG (full speed): IO13 = USB_D-, IO14 = USB_D+ fan out to the connector block (no series resistor required by the datasheet); ESD at the connector. Use it for flashing/debug without a UART bridge.',
               'JTAG: Tag-Connect TC2050 (reused block PROC_DEBUG_TC2050) carries GPIO2 = MTMS (SWDIO/TMS), GPIO4 = MTCK (SWCLK/TCK), GPIO5 = MTDO (SWO/TDO), GPIO3 = MTDI (TDI), EN = NRST. The GPIO7 strap selects the JTAG source - check the TRM before relying on pad JTAG.',
               'Crystal/flash: the module integrates the 48 MHz crystal (the only crystal the ESP32-C5 firmware supports) and the SPI flash, so the shared 12 MHz block is not used. Antenna keep-out per the datasheet / hardware design guidelines: no copper or components under the antenna end.',
               'Longevity: the Espressif published 12-year commitment lists ESP32-C5 as Jan 2025 to Jan 2037 (the table is per SoC, modules not listed separately). Espressif PCN20251201 moved the C5 series to chip v1.2 and updated the ESP32-C5HF4 pin layout and module schematics: Checked: the current WROOM-1 datasheet v1.3 pin table matches this symbol pin-for-pin; the PCN change is inside the module (in-package flash pins NC), the part number is unchanged and new modules are marked MDxxxx. N4 has no PSRAM, so pin 19 is usable as GPIO15. Stock seen: DigiKey ESP32-C5-WROOM-1-N4 (286 UK). MPN2 intentionally empty (no alternate verified).',
               'VERIFY: UART0 is on U0TXD/U0RXD (GPIO11/12) for logging; strap summary taken from the MINI-1 datasheet (same chip); WROOM-1 pin table from the Espressif KiCad symbol.'])

def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    xdir = f'{OUT}/Chinmay_XTAL/Chinmay_XTAL.kicad_blocks'; pdir = f'{OUT}/Chinmay_PROC_CORE/Chinmay_PROC_CORE.kicad_blocks'
    os.makedirs(xdir); os.makedirs(pdir)
    xn, xp = build_xtal12(xdir); dn, dp = build_debug(pdir)
    nor = f'{REPO}/Chinmay_MEMORY/Chinmay_NOR.kicad_blocks/NOR_QSPI_128Mb_W25Q128JVS.kicad_block/NOR_QSPI_128Mb_W25Q128JVS.kicad_sch'
    made = [xp, dp]
    for s in specs() + [esp_spec()]: made.append(build_mcu(s, pdir, xp, dp, nor))
    # symbol library for the Espressif module (renamed lib, no prefix)
    e = esp_spec()['symtxt'].replace('(symbol "Chinmay_PROC_CORE:', '(symbol "', 1)
    open(f'{OUT}/Chinmay_PROC_CORE/Chinmay_PROC_CORE.kicad_sym', 'w').write('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n' + e + '\n)\n')
    print('\n'.join(made))
if __name__ == '__main__': main()
