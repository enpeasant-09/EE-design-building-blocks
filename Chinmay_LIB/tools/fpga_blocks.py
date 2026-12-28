"""Chinmay_FPGA: FPGA core design blocks (iCE40UP5K, ECP5-25F, Artix-7 35T). Each block runs from +5V and carries its supplies in the
start-up order of the datasheet, configuration flash, clock, programming pads and decoupling. The flash (NOR) and oscillator (XO) blocks are
embedded unchanged unless a note says otherwise. python3 fpga_blocks.py  -> writes FPGA_OUT; KICAD_SYMBOL_DIR = stock symbols."""
import sys, os, re, json, uuid, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import xtal_blocks as XB, common as CM, gen, symx
from gen import q, eff
U = XB.U; LIBS = dict(XB.LIBS)
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.environ.get('FPGA_OUT', os.path.join(HERE, 'out_fpga'))
KSYM = os.environ.get('KICAD_SYMBOL_DIR', '/usr/share/kicad/symbols/')
NOR = f'{REPO}/Chinmay_MEMORY/Chinmay_NOR.kicad_blocks/NOR_QSPI_128Mb_W25Q128JVS.kicad_block/NOR_QSPI_128Mb_W25Q128JVS.kicad_sch'
XO = REPO + '/Chinmay_XTAL/Chinmay_XTAL.kicad_blocks/XO_{0}_ECS2520MV.kicad_block/XO_{0}_ECS2520MV.kicad_sch'
CM.CAPS.update({
 'CAP-0805-10U-10V-X7R': ('10uF', '0805C', 'Murata', 'GRM21BR71A106KA73L', 'Samsung', 'CL21B106KPQNNNE', '10uF 10V X7R 0805'),
 'CAP-0805-22U-10V-X5R': ('22uF', '0805C', 'Murata', 'GRM21BR61A226ME51L', 'Samsung', 'CL21A226MPQNNNE', '22uF 10V X5R 0805')})
C100, C470, C1U, C4U7, C10, C22, C47, CB100 = 'CAP-0603-100N-50V-X7R', 'CAP-0603-470N-16V-X7R', 'CAP-0603-1U-16V-X7R', 'CAP-0603-4U7-10V-X5R', 'CAP-0805-10U-10V-X7R', 'CAP-0805-22U-10V-X5R', 'CAP-1210-47U-10V-X7R', 'CAP-1210-100U-6V3-X5R'
C330 = 'CAP-0603-330N-16V-X7R'

# ---- s-expression helpers (same method as proc_core_blocks.py)
def split_top(t):
    k = t.index('(') + 1; d = 1; out = []; st = None
    while k < len(t):
        c = t[k]
        if c == '"':
            k += 1
            while t[k] != '"': k += 2 if t[k] == '\\' else 1
        elif c == '(':
            if d == 1: st = k
            d += 1
        elif c == ')':
            d -= 1
            if d == 1: out.append(t[st:k + 1])
            if d == 0: break
        k += 1
    return out
def head(f): return re.match(r'\((\w+)', f).group(1)
def shift(f, dx, dy):
    f = re.sub(r'\(at ([-\d.]+) ([-\d.]+)', lambda m: f'(at {float(m[1]) + dx:.2f} {float(m[2]) + dy:.2f}', f)
    return re.sub(r'\(xy ([-\d.]+) ([-\d.]+)\)', lambda m: f'(xy {float(m[1]) + dx:.2f} {float(m[2]) + dy:.2f})', f)
def pts_of(f): return [(float(a), float(b)) for a, b in re.findall(r'\((?:at|xy) ([-\d.]+) ([-\d.]+)', f)]
def flat(lib, name):
    path = KSYM + lib + '.kicad_sym'; d = symx.extract(path, name); m = re.search(r'\(extends "([^"]*)"\)', d); t = d
    if m:
        bn = m[1]; t = symx.extract(path, bn).replace(f'(symbol "{bn}"', f'(symbol "{name}"', 1).replace(f'(symbol "{bn}_', f'(symbol "{name}_')
        for k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'):
            v = symx.prop(d, k)
            if v is not None: t = re.sub(r'(\(property "%s" )"[^"]*"' % k, lambda mm: mm[1] + '"' + v + '"', t, count=1)
    return t.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
LAB = {0: 180, 180: 0, 270: 90, 90: 270}

class Blk(XB.B):
    """block writer: wired rows, stock power ports, tags that let the layout find a part by its job"""
    def __init__(self):
        super().__init__(U()); self.tags = {}; self.libs = {}; self.use('power:GND', LIBS['power:GND'])
    def use(self, lid, txt=None):
        if lid not in self.libs: self.libs[lid] = txt or LIBS.get(lid) or flat(*lid.split(':'))
        return self.libs[lid]
    def add(self, tag, lid, *a, **k):
        self.use(lid); self.sym(lid, *a, **k)
        if k.get('ang') in (90, 270): self.items[-1] = re.sub(r'(\(property "(?:Reference|Value)" "[^"]*" \(at [-\d.]+ [-\d.]+) 0\)', r'\1 90)', self.items[-1])
        self.tags[re.search(r'\(uuid "([^"]+)"', self.items[-1])[1]] = tag
    def pwr(self, net, x, y, ang=0):
        """stock power port; a rail without a stock port reuses the +3V3 symbol with its own Value"""
        if net == 'GND': return self.gnd(x, y, ang)
        s = net if net in ('+5V', '+3V3', '+2V5', '+1V8', '+1V2', '+1V1', '+1V0') else '+3V3'; self.use('power:' + s)
        self.sym('power:' + s, '#PWR?', net, x, y, ['1'], ang=ang, inbom=False, rp=(x, y + 6), vp=(x - 2.5, y - 4.2) if ang == 0 else (x - 3.2 - 1.15 * len(net), y) if ang == 90 else (x + 3.2, y), hide_ref=True)
        if ang in (90, 270): self.items[-1] = re.sub(r'(\(property "Value" "[^"]*" \(at [-\d.]+ [-\d.]+) 0\)', r'\1 90)', self.items[-1]).replace('(justify left)', '(justify left)' if ang == 90 else '(justify left)')
    def end(self, net, x, y, a):
        """net end at (x, y): power port or label, a = outward direction"""
        if net == 'GND': self.gnd(x, y) if a == 270 else (self.wire((x, y), (x, y)) if 0 else self.gnd(x, y))
        elif net[0] == '+' or net.startswith('VCC'): self.pwr(net, x, y, {90: 0, 0: 270, 180: 90, 270: 180}[a])
        else: self.label(net, x, y, a)
    def cap(self, tag, ipn, x, y, why='', dnp=False, left=False):
        f = CM.cap_fields(ipn); self.add(tag, 'Device:C_Small', 'C?', f['value'], x, y, ['1', '2'], fields=XB.pfields(f), fp=f['fp'], desc=f'{f["desc"]} - {why}', rp=(x - 5.5 if left else x + 1.6, y - 1.5), vp=(x - 6.5 if left else x + 1.6, y + 1.5), dnp=dnp)
    def res(self, tag, ohm, x, y, why='', ang=0, dnp=False):
        f = CM.r_fields(ohm); rv = dict(rp=(x + 1.6, y - 1.2), vp=(x + 1.6, y + 1.2)) if ang == 0 else dict(rp=(x - 2.5, y - 2.4), vp=(x - 2.5, y + 2.4))
        self.add(tag, 'Device:R_Small', 'R?', f['value'], x, y, ['1', '2'], ang=ang, fields=XB.pfields(f), fp=CM.FP['0603R'], desc=f'{f["desc"]} - {why}', dnp=dnp, **rv)
    def bank(self, rail, x, y, caps, why, title=None):
        """decoupling row on one wire: caps = [(tag, ipn), ...]"""
        n = len(caps); X = [x + 10.16 * i for i in range(n)]
        for i, (t, ipn) in enumerate(caps):
            self.cap(t, ipn, X[i], y, why); self.wire((X[i], y - 2.54), (X[i], y - 5.08)); self.wire((X[i], y + 2.54), (X[i], y + 5.08))
            if i: self.wire((X[i - 1], y - 5.08), (X[i], y - 5.08)); self.wire((X[i - 1], y + 5.08), (X[i], y + 5.08))
            if 0 < i < n - 1: self.junction(X[i], y - 5.08); self.junction(X[i], y + 5.08)
        self.pwr(rail, x, y - 5.08); self.gnd(x, y + 5.08)
        if n > 1: self.junction(x, y - 5.08) if 0 else None
        if title: self.text(title, x - 2.54, y - 13.5, size=1.27)
    def pull(self, tag, ohm, x, y, top, bot, why, dnp=False):
        self.res(tag, ohm, x, y, why, dnp=dnp); self.wire((x, y - 2.54), (x, y - 5.08)); self.wire((x, y + 2.54), (x, y + 5.08)); self.end(top, x, y - 5.08, 90); self.end(bot, x, y + 5.08, 270)
    def buck(self, t, x, y, vout, rail, r1, r2, delay=None, note='', cff=False):
        """2 A synchronous buck in the SOT-23-5 pinout shared by TLV62569DBV and SY8089A1: EN GND SW VIN FB, 0.6 V reference"""
        lid = 'Regulator_Switching:TLV62569DBV'; S = gen.bomfields('Texas Instruments', 'TLV62569DBVR', 'Silergy', 'SY8089A1AAC')
        self.add(t + '.U', lid, 'U?', 'TLV62569DBV', x, y, list('12345'), fields=S, fp='Package_TO_SOT_SMD:SOT-23-5', ds='https://www.ti.com/lit/ds/symlink/tlv62569.pdf', desc=f'{vout} V 2 A 1.5 MHz synchronous buck, 2.5-5.5 V in, SOT-23-5', rp=(x - 5, y - 7), vp=(x + 1.5, y + 7))
        i = x - 38.1; v = y - 2.54
        self.pwr('+5V', i, v); self.wire((i, v), (i + 10.16, v)); self.wire((i + 10.16, v), (x - 7.62, v)); self.cap(t + '.CI', C10, i, y + 2.54, 'buck input, at VIN and GND pins'); self.wire((i, v), (i, y)); self.wire((i, y + 5.08), (i, y + 7.62)); self.gnd(i, y + 7.62)
        if delay is None: self.wire((x - 12.7, v), (x - 12.7, y), (x - 7.62, y)); self.junction(x - 12.7, v)
        else:
            e = x - 22.86; self.res(t + '.RE', 100e3, e, y + 2.54, 'start-up delay'); self.wire((e, v), (e, y)); self.junction(e, v)
            self.wire((e, y + 5.08), (e, y + 7.62)); self.cap(t + '.CE', delay, e, y + 10.16, 'start-up delay', left=True); self.wire((e, y + 12.7), (e, y + 15.24)); self.gnd(e, y + 15.24)
            self.wire((e, y + 7.62), (x - 12.7, y + 7.62), (x - 12.7, y), (x - 7.62, y)); self.junction(e, y + 7.62)
        self.gnd(x, y + 7.62); l = x + 17.78
        self.add(t + '.L', 'Device:L_Small', 'L?', '2.2uH', l, v, ['1', '2'], ang=90, fields=gen.bomfields('Bourns', 'SRN4018-2R2M', 'Sunlord', 'SWPA4018S2R2MT'), fp='Inductor_SMD:L_Bourns-SRN4018', ds='https://www.bourns.com/docs/Product-Datasheets/SRN4018.pdf', desc='2.2 uH 4x4x1.8 mm semi-shielded power inductor', rp=(l - 2.5, v - 4.6), vp=(l - 2.5, v - 2.4))
        self.wire((x + 7.62, v), (l - 2.54, v)); o = l + 10.16; self.wire((l + 2.54, v), (o, v)); f = o
        self.res(t + '.R1', r1, f, y + 2.54, 'feedback, top'); self.wire((f, v), (f, y)); self.wire((f, y + 5.08), (f, y + 7.62), (f, y + 10.16)); self.res(t + '.R2', r2, f, y + 12.7, 'feedback, bottom'); self.gnd(f, y + 15.24); self.junction(f, y + 7.62); self.junction(f, v)
        if cff:
            g = f - 7.62; self.cap(t + '.CF', 'CAP-0603-10P-50V-C0G', g, y + 2.54, 'feed-forward option for the FB divider, not fitted', dnp=True); self.wire((g, v), (g, y)); self.wire((g, y + 5.08), (g, y + 7.62)); self.junction(g, v); self.junction(g, y + 7.62)
        self.wire((f, y + 7.62), (x + 12.7, y + 7.62), (x + 12.7, y), (x + 7.62, y)); p = f + 12.7
        self.wire((f, v), (p, v)); self.cap(t + '.CO', C22, p, y + 2.54, 'buck output'); self.wire((p, v), (p, y)); self.wire((p, y + 5.08), (p, y + 7.62)); self.gnd(p, y + 7.62); self.pwr(rail, p, v); self.text(f'{vout} V buck: {note}', i - 2.54, y - 13.5, bold=True)
    def ldo(self, t, x, y, vout, src, rail, code, delay=None, note='', co=C4U7):
        """LDO in the SOT-23-5 pinout IN GND EN NC OUT shared by TLV755P and AP2112K"""
        lid = f'Regulator_Linear:AP2112K-{vout}'; mp = f'TLV755{code}PDBVR'
        self.add(t + '.U', lid, 'U?', mp[:-1], x, y, list('12345'), fields=gen.bomfields('Texas Instruments', mp, 'Diodes Incorporated', f'AP2112K-{vout}TRG1'), fp='Package_TO_SOT_SMD:SOT-23-5', ds='https://www.ti.com/lit/ds/symlink/tlv755p.pdf', desc=f'{vout} V 500 mA LDO, SOT-23-5', rp=(x - 5, y - 7), vp=(x + 1.5, y + 7))
        i = x - 30.48; v = y - 2.54; self.pwr(src, i, v); self.wire((i, v), (x - 7.62, v)); self.cap(t + '.CI', C1U, i, y + 2.54, 'LDO input'); self.wire((i, v), (i, y)); self.wire((i, y + 5.08), (i, y + 7.62)); self.gnd(i, y + 7.62)
        if delay is None: self.wire((x - 12.7, v), (x - 12.7, y), (x - 7.62, y)); self.junction(x - 12.7, v)
        else:
            e = x - 17.78; self.res(t + '.RE', 100e3, e, y + 2.54, 'start-up delay'); self.wire((e, v), (e, y)); self.junction(e, v); self.wire((e, y + 5.08), (e, y + 7.62)); self.cap(t + '.CE', delay, e, y + 10.16, 'start-up delay', left=True); self.gnd(e, y + 12.7)
            self.wire((e, y + 7.62), (x - 10.16, y + 7.62), (x - 10.16, y), (x - 7.62, y)); self.junction(e, y + 7.62)
        self.gnd(x, y + 7.62); p = x + 17.78; self.wire((x + 7.62, v), (p, v)); self.cap(t + '.CO', co, p, y + 2.54, 'LDO output'); self.wire((p, v), (p, y)); self.wire((p, y + 5.08), (p, y + 7.62)); self.gnd(p, y + 7.62); self.pwr(rail, p, v); self.text(f'{vout} V LDO: {note}', i - 2.54, y - 13.5, bold=True)
    def filt(self, t, x, y, a, b, part, caps, why):
        """series part from rail a to rail b, then capacitors"""
        if part == 'FB': self.add(t + '.FB', 'Device:FerriteBead_Small', 'FB?', '120R@100MHz', x, y, ['1', '2'], ang=90, fields=gen.bomfields('Murata', 'BLM18PG121SN1D', 'TDK', 'MPZ1608S121ATAH0'), fp='Inductor_SMD:L_0603_1608Metric', desc=f'120 ohm 2 A ferrite bead 0603 - {why}', rp=(x - 2.5, y - 3.2), vp=(x - 7, y + 3.2))
        elif part == 'D': self.add(t + '.D', 'Diode:BAT54W', 'D?', 'BAT54W', x, y, ['1', '2', '3'], ang=180, fields=gen.bomfields('Diodes Incorporated', 'BAT54W-7-F', 'Nexperia', 'BAT54W,115'), fp='Package_TO_SOT_SMD:SOT-323_SC-70', desc=f'30 V 200 mA Schottky SOT-323 - {why}', rp=(x - 2.5, y - 3.2), vp=(x - 4.5, y + 3.2))
        else: self.res(t + '.R', part, x, y, why, ang=90)
        d = 3.81 if part == 'D' else 2.54
        self.pwr(a, x - 12.7, y); self.wire((x - 12.7, y), (x - d, y)); X = [x + 7.62 + 10.16 * i for i in range(len(caps))]; self.wire((x + d, y), (X[0], y))
        for i, ipn in enumerate(caps):
            self.cap(f'{t}.C{i + 1}', ipn, X[i], y + 5.08, why); self.wire((X[i], y), (X[i], y + 2.54)); self.gnd(X[i], y + 7.62)
            if i: self.wire((X[i - 1], y), (X[i], y))
            if i < len(caps) - 1: self.junction(X[i], y)
        self.pwr(b, X[-1], y)
    def embed(self, pre, path, ax, ay, rename, title, rval={}, drop=()):
        """copy an existing block; rename labels; {tag: ohm} changes a resistor. A renamed label that starts with + becomes a power port"""
        txt = open(path).read(); root = re.search(r'\(uuid "([^"]+)"', txt)[1]; items = []; cnt = {}
        for f in split_top(txt):
            h = head(f)
            if h == 'lib_symbols':
                for l in split_top(f): self.libs.setdefault(re.match(r'\(symbol "([^"]+)"', l)[1], l)
            elif h in ('symbol', 'wire', 'junction', 'label', 'no_connect'): items.append(f)
        P = [p for f in items for p in pts_of(f) if p != (0, 0)]; x0 = min(p[0] for p in P); y0 = min(p[1] for p in P); g = lambda v: round(v / 2.54) * 2.54; dx, dy = g(ax - x0), g(ay - y0)
        for net in drop:                                                      # leave out the series resistor and label of an unused host net
            pt = {tuple(pts_of(f)[0]) for f in items if head(f) == 'label' and f.startswith(f'(label "{net}"')}; n0 = -1; R1 = lambda p: (round(p[0], 2), round(p[1], 2)); pt = {R1(p) for p in pt}
            while len(pt) != n0:
                n0 = len(pt)
                for f in list(items):
                    ps = [R1(p) for p in pts_of(f)]
                    if head(f) == 'wire' and pt & set(ps): pt |= set(ps); items.remove(f)
                    elif head(f) == 'label' and ps[0] in pt: items.remove(f)
                    elif head(f) == 'symbol' and 'Device:R_Small' in f[:60] and any(abs(p[0] - ps[0][0]) + abs(p[1] - ps[0][1]) < 2.55 for p in pt): pt |= {R1((2 * ps[0][0] - p[0], 2 * ps[0][1] - p[1])) for p in pt if abs(p[0] - ps[0][0]) + abs(p[1] - ps[0][1]) < 2.55}; items.remove(f)
        for f in items:
            f = shift(f.replace(root, self.root), dx, dy); f = re.sub(r'\(uuid "[^"]*"\)', lambda m: f'(uuid "{U()}")', f)
            if head(f) == 'label':
                m = re.match(r'\(label "([^"]*)"\s*\(at ([-\d.]+) ([-\d.]+) (\d+)', f); n = rename.get(m[1], m[1])
                if n[0] == '+': self.pwr(n, float(m[2]), float(m[3]), {90: 0, 0: 270, 180: 90, 270: 180}[int(m[4])]); continue
                f = f.replace(f'(label "{m[1]}"', f'(label "{n}"', 1)
            if head(f) == 'symbol':
                r = re.search(r'\(property\s+"Reference"\s+"([A-Z]+)\?"', f)
                if r:
                    cnt[r[1]] = cnt.get(r[1], 0) + 1; tag = f'{pre}.{r[1]}{cnt[r[1]]}'; self.tags[re.search(r'\(uuid "([^"]+)"', f)[1]] = tag
                    if rval == 'PU' and '"Value" "10k"' in re.sub(r'\s+', ' ', f):
                        d = CM.r_fields(4.7e3)
                        for k, v in {'Value': d['value'], 'IPN': d['ipn'], 'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2']}.items(): f = re.sub(r'(\(property\s+"%s"\s+)"[^"]*"' % k, lambda m: m[1] + q(v), f, count=1)
                        f = re.sub(r'(\(property\s+"Description"\s+"[^"]*?)10k', lambda m: m[1] + d['value'], f, count=1)
            self.items.append(f)
        self.text(title, ax, ay - 8, bold=True)
    def ic(self, tag, lid, val, at, nets, pre, fields, fp, ds, desc):
        """FPGA, one placed symbol per unit, with a label, port or no-connect on every pin. at: {unit: (x, y)}
        nets: by pin number or name; other pins get pre + pin name"""
        st = self.use(lid); used = {}; nm = lid.split(':')[1]
        for u, (X, Y) in at.items():
            ps = symx.pins(symx.extract_txt(st, f'{nm}_{u}_1')); nums = []
            for p in ps:
                if p['num'] not in nums: nums.append(p['num'])
            ys = [Y - p['y'] for p in ps]; xs = [X + p['x'] for p in ps]; self.sym(lid, 'U?', val, X, Y, nums, fields=fields, fp=fp, ds=ds, desc=desc, rp=(min(xs) + 2, min(ys) - 24), vp=(min(xs) + 2, min(ys) - 21.5)); seen = set(); sup = []
            self.items[-1] = self.items[-1].replace('(unit 1)', f'(unit {u})')
            self.tags[re.search(r'\(uuid "([^"]+)"', self.items[-1])[1]] = tag
            for p in ps:
                px, py = X + p['x'], Y - p['y']; n = nets.get(p['num'], nets.get(p['name']))
                if n is None: n = pre + re.sub(r'[^A-Za-z0-9_]', '_', p['name'])
                used[p['num']] = n
                if (round(px, 2), round(py, 2)) in seen: continue
                seen.add((round(px, 2), round(py, 2)))
                if n == 'NC': self.items.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid "{U()}"))'); continue
                a = LAB[p['ang']]
                if n == 'GND': self.sym('power:GND', '#PWR?', 'GND', px, py, ['1'], ang={270: 0, 0: 90, 180: 270, 90: 180}[a], inbom=False, rp=(px, py + 6), vp=(px, py + 4), hide_ref=True, hide_val=True)
                elif n[0] == '+' or n.startswith('VCC'): sup.append((a, px if a in (0, 180) else py, py if a in (0, 180) else px, n))
                else: self.end(n, px, py, a)
            sup.sort(); grp = []                                              # neighbouring supply pins of one net share a wire and one port
            for s in sup:
                if grp and grp[-1][-1][0] == s[0] and grp[-1][-1][1] == s[1] and grp[-1][-1][3] == s[3] and abs(s[2] - grp[-1][-1][2] - 2.54) < .01: grp[-1].append(s)
                else: grp.append([s])
            for i, g in enumerate(grp):
                a, c, _, n = g[0]; h = a in (0, 180); s = -1 if a in (90, 180) else 1; e = c + s * (2.54 + (0 if h else 5.08 * (i % 3))); xy = (lambda u, v: (u, v)) if h else (lambda u, v: (v, u)); m = g[len(g) // 2][2]
                for j, k in enumerate(g):
                    self.wire(xy(c, k[2]), xy(e, k[2]))
                    if j: self.wire(xy(e, g[j - 1][2]), xy(e, k[2]))
                    if len(g) > 2 and 0 < j < len(g) - 1 or len(g) == 2 and j == 1: self.junction(*xy(e, k[2]))
                self.pwr(n, *xy(e, m), ang={90: 0, 0: 270, 180: 90}[a])
        return used
    def jtag(self, x, y, nets):
        """Tag-Connect TC2050-IDC-NL pads, ARM 10-pin numbering as in PROC_DEBUG_TC2050. Footprint only, the BOM part is the cable"""
        lid = 'Connector:Conn_ARM_JTAG_SWD_10'; ps = symx.pins(self.use(lid))
        self.add('J', lid, 'J?', 'TC2050-IDC-NL', x, y, [p['num'] for p in ps], fields=gen.bomfields('Tag-Connect', 'TC2050-IDC-NL', 'Tag-Connect', 'TC2050-IDC'), fp='Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical', ds='https://www.tag-connect.com/product/tc2050-idc-nl-10-pin-no-legs-cable-with-ribbon-connector', desc='Tag-Connect TC2050-IDC-NL programming pads, no part fitted', rp=(x - 10, y - 14), vp=(x + 2, y - 14))
        for p in ps:
            n = {**{'3': 'GND', '5': 'GND', '9': 'GND', '7': 'NC'}, **nets}[p['num']]; px, py = x + p['x'], y - p['y']
            if n == 'NC': self.items.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid "{U()}"))')
            else: self.end(n, px, py, LAB[p['ang']])
    def save(self, name, desc, kw, fields, notes, paper='A2', nx=25.4, ny=20):
        self.text('\n'.join(notes), nx, ny); d = f'{OUT}/Chinmay_FPGA/Chinmay_FPGA.kicad_blocks/{name}.kicad_block'; os.makedirs(d); f = f'{d}/{name}.kicad_sch'
        self.write(f, name, list(self.libs.values())); t = open(f).read().replace('(paper "A4")', f'(paper "{paper}")'); open(f, 'w').write(t)
        json.dump({'description': desc, 'keywords': kw, 'fields': fields}, open(f'{d}/{name}.json', 'w'), indent=2); json.dump(self.tags, open(f'{OUT}/{name}.tags.json', 'w'))
        s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', t); assert s.count('(') == s.count(')'); print(name, len(self.tags), 'parts')

RAILS = 'Supply rails are global power ports: rename them when two FPGA blocks share one project.'
def nor_names(p): return {'VDD': '+3V3', 'CS#': p + 'FCS', 'CLK': p + 'CCLK', 'IO0': p + 'FD0', 'IO1': p + 'FD1', 'IO2': p + 'FD2', 'IO3': p + 'FD3'}

def ice40():
    b = Blk(); p = 'ICE_'; F = p + 'F'
    b.ldo('P12', 76.2, 88.9, '1.2', '+5V', '+1V2', '12', None, 'core and PLL, starts first')
    b.ldo('P33', 172.72, 88.9, '3.3', '+5V', '+3V3', '33', C100, 'I/O and flash, about 3 ms later')
    b.filt('PLL', 50.8, 134.62, '+1V2', 'VCCPLL', 100, [C4U7, C100], 'PLL supply filter (Lattice FPGA-TN-02006)')
    b.filt('VPP', 116.84, 134.62, '+3V3', 'VCC_VPP', 'D', [C4U7, C100], 'VPP_2V5 follows the 3.3 V rail one diode drop later')
    b.filt('IO0', 50.8, 165.1, '+3V3', 'VCCIO0', 0, [C4U7, C100], 'bank 0 supply link')
    b.filt('IO2', 116.84, 165.1, '+3V3', 'VCCIO2', 0, [C4U7, C100], 'bank 2 supply link')
    b.bank('+1V2', 43.18, 205.74, [('VCC5', C100), ('VCC30', C100), ('VCCB', C4U7)], 'VCC pins 5 and 30', 'VCC 1.2 V: 100 nF per pin + 4.7 uF')
    b.bank('+3V3', 109.22, 205.74, [('SPI22', C100), ('SPIB', C4U7)], 'SPI_VCCIO1 pin 22', 'SPI_VCCIO1 3.3 V')
    for i, (t, n) in enumerate((('RRST', p + 'CRESET'), ('RDONE', p + 'CDONE'), ('RSCK', p + 'CCLK'))): b.pull(t, 10e3, 167.64 + 15.24 * i, 205.74, '+3V3', n, 'configuration pull-up')
    b.ic('U', 'FPGA_Lattice:ICE40UP5K-SG48ITR', 'ICE40UP5K-SG48I', {1: (345.44, 101.6), 2: (429.26, 101.6), 3: (345.44, 185.42), 4: (429.26, 185.42)}, {'VCC': '+1V2', 'VCCPLL': 'VCCPLL', 'VPP_2V5': 'VCC_VPP', 'VCCIO_0': 'VCCIO0', 'VCCIO_2': 'VCCIO2', 'SPI_VCCIO1': '+3V3', 'GND': 'GND', '7': p + 'CDONE', '8': p + 'CRESET', '14': F + 'D0', '15': p + 'CCLK', '16': F + 'CS', '17': F + 'D1', '12': F + 'D2', '13': F + 'D3', '35': p + 'CLK'}, p,
         gen.bomfields('Lattice', 'ICE40UP5K-SG48I', 'Lattice', 'ICE40UP5K-SG48ITR'), 'Chinmay_Footprints:Lattice_SG48_QFN-48-1EP_7x7mm_P0.5mm_EP5.3x5.3mm', 'https://www.latticesemi.com/Products/FPGAandCPLD/iCE40UltraPlus', 'iCE40 UltraPlus FPGA, 5280 LUT4, 1 Mbit SPRAM, 39 I/O, QFN-48')
    b.embed('XO', XO.format('12MHz'), 279.4, 250, {'VDD': '+3V3', 'OE': p + 'OSC_EN', 'CLK': p + 'CLK'}, 'Reused design block: XO_12MHz_ECS2520MV'); b.embed('NOR', NOR, 40, 250, nor_names(p), 'Reused design block: NOR_QSPI_128Mb_W25Q128JVS')
    b.jtag(429.26, 266.7, {'1': '+3V3', '2': F + 'CS', '4': p + 'CCLK', '6': F + 'D1', '8': F + 'D0', '10': p + 'CRESET'})
    b.save('FPGA_ICE40UP5K', 'Lattice iCE40UP5K FPGA core: 5280 LUTs, 1.2 V and 3.3 V LDOs from 5 V in the required order, 128 Mbit configuration flash (reused NOR block), 12 MHz oscillator (reused XO block), Tag-Connect flash programming pads. ' + RAILS,
        'fpga lattice ice40 ice40up5k ultraplus yosys nextpnr low power qfn48', {'MPN1': 'ICE40UP5K-SG48I', 'Manufacturer': 'Lattice', 'Package': 'QFN-48 7x7 mm', 'Reuses': 'NOR_QSPI_128Mb_W25Q128JVS, XO_12MHz_ECS2520MV'},
        ['FPGA_ICE40UP5K - Lattice iCE40UP5K-SG48I, 5280 LUT4. Input: +5V (3.7 to 5.5 V). Labels are the pin names; rename them to your nets.',
         'Start-up order (Lattice FPGA-TN-02006 2.3): VCC and VCCPLL, then SPI_VCCIO1, then VPP_2V5. The 1.2 V LDO starts with +5V, the 3.3 V LDO waits for 100k x 100 nF, VPP_2V5 follows through D1 (about 3.0 V, also the limit for NVCM programming).',
         'VCCIO0 and VCCIO2 come from +3V3 through 0R links. Remove a link and feed that rail with 1.8 to 3.3 V for another I/O level. The 3.3 V LDO can lose about 0.35 W in its small package, so plan for up to 200 mA from +5V.',
         'PLL filter: 100R + 4.7 uF + 100 nF, needed even when the PLL is unused. RGB0-2 are open-drain LED drivers.',
         'Flash: SPI_SO (14) drives flash IO0, SPI_SI (17) reads IO1. IO2 and IO3 go to pins 12 and 13. Clock: pin 35 is global buffer G0; pull ICE_OSC_EN low to stop the oscillator.',
         'Programming pads (TC2050): 1 +3V3, 2 flash CS, 4 SCK, 6 flash data out, 8 flash data in, 10 CRESET, 3/5/9 GND. Hold CRESET low while writing the flash.',
         'LAYOUT: 100 nF at each supply pin with its own ground via, exposed pad to ground with a via array, 27R at the oscillator output, solid ground under the flash lines. ' + RAILS])

ECP = """1 PL5C 7,2 PL5D 7,3 PL5B 7,4 PL8A 7,5 PL8C 7,6 PL8B 7,7 PL8D 7,10 PL14A 7,11 PL14C 7,12 PL14B 7,13 PL14D 7,14 PL23D/PCLKC7_0 7,18 PL32B 6,19 PL35B 6,22 PL35C 6,23 PL35D 6,24 PL38A 6,25 PL38B 6,26 PL41C 6,27 PL41D 6,28 PL44A 6,30 PL44B 6,31 PL44C 6,33 PL44D 6,34 PL47A 6,35 PL47B 6,37 PL47C/GPLL0T_IN 6,
39 PB6A/D5 8,40 PB4A/D7 8,41 PB6B/D4 8,44 PB4B/D6 8,45 PB9A/D3 8,46 PB11A/D1/MISO 8,47 PB11B/D0/MOSI 8,48 PB13A/SN 8,49 PB15A/CSSPIN 8,50 PB13B/CS1N 8,51 PB15B/DOUT 8,52 PB18A/WRITEN 8,54 CCLK/MCLK 8,55 ~{INITN} 8,56 DONE 8,57 ~{PROGRAMN} 8,58 CFG_2 8,59 CFG_1 8,62 CFG_0 8,60 TDO 8,61 TDI 8,63 TCK 8,64 TMS 8,
67 PR47B 3,68 PR47D 3,69 PR47C 3,71 PR47A 3,72 PR44C 3,73 PR41D 3,74 PR41C 3,76 PR41B 3,77 PR41A 3,78 PR35D 3,79 PR35B 3,80 PR35C 3,81 PR35A 3,82 PR32D 3,84 PR32C 3,88 PR23D/PCLKC2_0 2,89 PR23B/PCLKC2_1 2,90 PR23C/PCLKT2_0 2,91 PR23A/PCLKT2_1 2,92 PR20D 2,93 PR20B 2,94 PR20C 2,95 PR20A 2,97 PR14B 2,98 PR14C 2,99 PR14A 2,102 PR8D 2,103 PR8B 2,104 PR8C 2,105 PR8A 2,106 PR2D 2,107 PR2C 2,108 PR2B 2,
110 PT67A 1,111 PT62B 1,112 PT62A 1,113 PT60B 1,114 PT60A 1,115 PT58B 1,116 PT58A 1,117 PT56B 1,118 PT56A 1,119 PT53B 1,120 PT53A 1,121 PT51A 1,124 PT42B 1,125 PT42A 1,126 PT40B 1,127 PT40A 1,128 PT29A/PCLKT0_0 0,133 PT15B 0,134 PT15A 0,135 PT13B 0,136 PT13A 0,139 PT9B 0,140 PT9A 0,141 PT6B 0,142 PT4B 0,143 PT6A 0"""
ECPP = {'VCC': (20, 29, 38, 66, 83, 130), 'VCCAUX': (17, 53, 96, 132), 'VCCIO0': (137,), 'VCCIO1': (122,), 'VCCIO2': (100,), 'VCCIO3': (70, 86), 'VCCIO6': (16, 36), 'VCCIO7': (9,), 'VCCIO8': (43,), 'GND': (8, 15, 21, 32, 42, 65, 75, 85, 87, 101, 123, 129, 131, 138), 'NC': (109, 144)}
def ecp_symbol():
    """LFE5U-25F-6TG144C from the Lattice pinout file FPGA-SC-02033 (LFE5U-25, TQFP144). Units: banks 0-1, 2-3, 6-7, bank 8 and JTAG, power"""
    P = [r.strip().split(' ') for r in ECP.replace('\n', '').split(',')]; nums = [int(p[0]) for p in P] + [n for v in ECPP.values() for n in v]; assert sorted(nums) == list(range(1, 145)), set(range(1, 145)) ^ set(nums)
    nm = 'LFE5U-25F-6TG144C'; fp = 'Package_QFP:TQFP-144_20x20mm_P0.5mm'; ds = 'https://www.latticesemi.com/Products/FPGAandCPLD/ECP5'
    o = [f'(symbol "Chinmay_FPGA:{nm}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    for k, v in (('Reference', 'U'), ('Value', nm), ('Footprint', fp), ('Datasheet', ds), ('Description', 'ECP5 FPGA, 24k LUT4, 56 EBR, 28 DSP, 98 I/O, TQFP-144')): o.append(f'(property "{k}" "{v}" (at 0 0 0) {eff(hide=k not in ("Reference", "Value"))})')
    o.append('(property "ki_locked" "" (at 0 0 0) ' + eff(hide=True) + ')')
    pin = lambda et, x, y, a, n, k, hide='': f'(pin {et} line (at {x:.2f} {y:.2f} {a}) (length 2.54) (name "{n}" {eff()}) (number "{k}" {eff()}))'
    CF = {'CCLK/MCLK': 'bidirectional', '~{INITN}': 'open_collector', 'DONE': 'open_collector', '~{PROGRAMN}': 'input', 'CFG_0': 'input', 'CFG_1': 'input', 'CFG_2': 'input', 'TDO': 'output', 'TDI': 'input', 'TCK': 'input', 'TMS': 'input'}
    for u, (bl, br) in enumerate((('0', '1'), ('2', '3'), ('7', '6'), ('8', '8')), 1):
        L = [p for p in P if p[2] == bl]; R = [p for p in P if p[2] == br]
        if bl == br: R = [p for p in L if p[1] in CF]; L = [p for p in L if p[1] not in CF]
        n = max(len(L), len(R)); top = round(n / 2) * 2.54; o.append(f'(symbol "{nm}_{u}_1" (rectangle (start -17.78 {top + 2.54:.2f}) (end 17.78 {top - n * 2.54:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        for i, p in enumerate(L): o.append(pin(CF.get(p[1], 'bidirectional'), -20.32, top - 2.54 * i, 0, p[1], p[0]))
        for i, p in enumerate(R): o.append(pin(CF.get(p[1], 'bidirectional'), 20.32, top - 2.54 * i, 180, p[1], p[0]))
        o.append(')')
    L = [(r, n) for r in ('VCC', 'VCCAUX', 'VCCIO0', 'VCCIO1', 'VCCIO2', 'VCCIO3', 'VCCIO6', 'VCCIO7', 'VCCIO8') for n in ECPP[r]]; R = [('GND', n) for n in ECPP['GND']] + [('NC', n) for n in ECPP['NC']]
    o.append(f'(symbol "{nm}_5_1" (rectangle (start -12.7 27.94) (end 12.7 -25.40) (stroke (width 0.254) (type default)) (fill (type background)))')
    for i, (r, n) in enumerate(L): o.append(pin('power_in', -15.24, 25.4 - 2.54 * i, 0, r, n))
    for i, (r, n) in enumerate(R): o.append(pin('no_connect' if r == 'NC' else 'power_in', 15.24, 25.4 - 2.54 * i, 180, r, n))
    return '\n'.join(o + ['))'])

def ecp5():
    b = Blk(); p = 'ECP_'; F = p + 'F'
    b.buck('P33', 78.74, 88.9, '3.3', '+3V3', 100e3, 22.1e3, None, 'I/O, flash and 2.5 V input, starts first')
    b.buck('P11', 215.9, 88.9, '1.1', '+1V1', 100e3, 120e3, C100, 'core, about 3 ms later')
    b.ldo('P25', 71.12, 142.24, '2.5', '+3V3', '+2V5', '25', None, 'auxiliary supply, follows 3.3 V')
    b.filt('AUX', 129.54, 139.7, '+2V5', 'VCCAUX', 'FB', [C10] + [C100] * 4, 'VCCAUX pins 17, 53, 96, 132')
    b.bank('+1V1', 43.18, 195.58, [(f'VCC{n}', C100) for n in ECPP['VCC']] + [(f'VCCB{i}', C10) for i in (1, 2, 3)], 'VCC pin', 'VCC 1.1 V: 100 nF per pin + 3 x 10 uF')
    io = [n for k in ECPP if 'IO' in k for n in ECPP[k]]; b.bank('+3V3', 149.86, 195.58, [(f'IO{n}', C100) for n in io] + [('IOB1', C10), ('IOB2', C10)], 'VCCIO pin', 'VCCIO 3.3 V: 100 nF per pin + 2 x 10 uF')
    P = [('RPROG', 4.7e3, '+3V3', p + 'PROGRAMN'), ('RINIT', 4.7e3, '+3V3', p + 'INITN'), ('RDONE', 4.7e3, '+3V3', p + 'DONE'), ('RCCLK', 1e3, '+3V3', p + 'CCLK'), ('RTMS', 4.7e3, '+3V3', p + 'TMS'), ('RTDI', 4.7e3, '+3V3', p + 'TDI'), ('RTDO', 4.7e3, '+3V3', p + 'TDO'), ('RTCK', 4.7e3, p + 'TCK', 'GND'), ('RCFG1', 4.7e3, '+3V3', p + 'CFG1'), ('RCFG0', 1e3, p + 'CFG0', 'GND'), ('RCFG2', 1e3, p + 'CFG2', 'GND')]
    for i, (t, o, a, c) in enumerate(P): b.pull(t, o, 43.18 + 15.24 * i, 241.3, a, c, 'configuration' if 'T' != t[1] else 'JTAG')
    b.libs['Chinmay_FPGA:LFE5U-25F-6TG144C'] = ecp_symbol(); N = {'VCC': '+1V1', 'VCCAUX': 'VCCAUX', 'GND': 'GND', 'NC': 'NC', '128': p + 'CLK', '47': F + 'D0', '46': F + 'D1', '49': F + 'CS', '54': p + 'CCLK', '55': p + 'INITN', '56': p + 'DONE', '57': p + 'PROGRAMN', '58': p + 'CFG2', '59': p + 'CFG1', '62': p + 'CFG0', '60': p + 'TDO', '61': p + 'TDI', '63': p + 'TCK', '64': p + 'TMS'}
    N.update({k: '+3V3' for k in ECPP if 'IO' in k}); N.update({r.strip().split(' ')[0]: p + r.split(' ')[1].split('/')[0] for r in ECP.replace('\n', '').split(',') if r.strip().split(' ')[0] not in N})
    b.ic('U', 'Chinmay_FPGA:LFE5U-25F-6TG144C', 'LFE5U-25F-6TG144C', {1: (365.76, 71.12), 2: (464.82, 71.12), 3: (365.76, 142.24), 4: (464.82, 142.24), 5: (365.76, 226.06)}, N, p, gen.bomfields('Lattice', 'LFE5U-25F-6TG144C', 'Lattice', 'LFE5U-25F-6TG144I'), 'Package_QFP:TQFP-144_20x20mm_P0.5mm', 'https://www.latticesemi.com/Products/FPGAandCPLD/ECP5', 'ECP5 FPGA, 24k LUT4, 98 I/O, TQFP-144')
    b.embed('NOR', NOR, 40, 290, nor_names(p), 'Reused design block: NOR_QSPI_128Mb_W25Q128JVS (series resistors of IO2 and IO3 left out)', drop=('IO2', 'IO3'))
    b.embed('XO', XO.format('25MHz'), 279.4, 290, {'VDD': '+3V3', 'OE': p + 'OSC_EN', 'CLK': p + 'CLK'}, 'Reused design block: XO_25MHz_ECS2520MV')
    b.jtag(464.82, 226.06, {'1': '+3V3', '2': p + 'TMS', '4': p + 'TCK', '6': p + 'TDO', '8': p + 'TDI', '10': p + 'PROGRAMN'})
    b.save('FPGA_ECP5_25F', 'Lattice ECP5 LFE5U-25F FPGA core in TQFP-144: 24k LUTs, 1.1 V and 3.3 V bucks and 2.5 V LDO from 5 V in the required order, 128 Mbit configuration flash (reused NOR block), 25 MHz oscillator (reused XO block), Tag-Connect JTAG. ' + RAILS,
        'fpga lattice ecp5 lfe5u lfe5u-25f yosys nextpnr trellis tqfp144 dsp', {'MPN1': 'LFE5U-25F-6TG144C', 'Manufacturer': 'Lattice', 'Package': 'TQFP-144 20x20 mm', 'Reuses': 'NOR_QSPI_128Mb_W25Q128JVS, XO_25MHz_ECS2520MV'},
        ['FPGA_ECP5_25F - Lattice LFE5U-25F-6TG144C, 24k LUT4. Input: +5V (4.5 to 5.5 V). Labels are the pad names of the Lattice pinout file; rename them to your nets.',
         'Start-up order (Lattice FPGA-TN-02038): VCCIO before or with VCC and VCCAUX. The 3.3 V buck starts with +5V, the 2.5 V LDO follows it, the 1.1 V buck waits for 100k x 100 nF (about 3 ms).',
         'Boot: CFG[2:0] = 010, master SPI. This package does not bring out D2, so the flash runs in single or dual mode; flash IO2 and IO3 are held high by the pull-ups in the NOR block.',
         'CCLK: 27R at the FPGA pin and 1k pull-up. The 27R belongs to the reused NOR block. Clock: pin 128, PCLKT0_0. Pull ECP_OSC_EN low to stop the oscillator.',
         'JTAG pads (TC2050): 1 +3V3, 2 TMS, 4 TCK, 6 TDO, 8 TDI, 10 PROGRAMN, 3/5/9 GND.',
         'Bucks: SOT-23-5 pinout shared by TLV62569DBV, SY8089A1 and others, 0.6 V reference, 2 A. Check your core current in the Lattice Power Calculator.',
         'LAYOUT: 4 layers, layer 2 solid ground, layer 3 supplies. 100 nF at each supply pin with its own vias. Buck input capacitor at VIN and GND, short SW copper, feedback away from SW. ' + RAILS])

A7S = {'C': C470, 'M': C4U7, 'B': C47, 'H': CB100}
def a7_label(n):
    m = re.match(r'IO_(L\d+[PN]|\d+)_(?:.*_)?(\d\d)$', n); return f'IO_{m[1]}{"_MRCC" if "MRCC" in n else "_SRCC" if "SRCC" in n else ""}_{m[2]}'
def artix():
    b = Blk(); p = 'A7_'; F = p + 'F'; lid = 'FPGA_Xilinx_Artix7:XC7A35T-FTG256'
    b.buck('P10', 78.74, 88.9, '1.0', '+1V0', 100e3, 150e3, None, 'VCCINT and VCCBRAM, starts first', cff=True)
    b.buck('P18', 215.9, 88.9, '1.8', '+1V8', 200e3, 100e3, C100, 'VCCAUX, about 3 ms later', cff=True)
    b.buck('P33', 78.74, 144.78, '3.3', '+3V3', 100e3, 22.1e3, C1U, 'VCCO and flash, about 30 ms later', cff=True)
    b.filt('ADC', 195.58, 142.24, '+1V8', 'VCCADC', 'FB', [C4U7, C100], 'XADC supply, needed even when the XADC is unused')
    G = lambda n, k: [(f'{n}.{c}{i + 1}', A7S[c]) for c, q_ in k for i in range(q_)]
    b.bank('+1V0', 43.18, 195.58, G('INT', [('H', 1), ('M', 2), ('C', 3)]), 'VCCINT', 'VCCINT 1.0 V'); b.bank('+1V0', 114.3, 195.58, G('BRAM', [('B', 1), ('C', 1)]), 'VCCBRAM', 'VCCBRAM 1.0 V'); b.bank('+1V8', 144.78, 195.58, G('AUX', [('B', 1), ('M', 2), ('C', 3)]), 'VCCAUX', 'VCCAUX 1.8 V')
    b.bank('+3V3', 215.9, 195.58, G('O0', [('B', 1)]) + G('OB', [('H', 1)]), 'VCCO bulk', 'VCCO_0 and shared bank bulk')
    for i, k in enumerate((14, 15, 34, 35)): b.bank('+3V3', 43.18 + 66.04 * i, 236.22, G(f'O{k}', [('M', 2), ('C', 4)]), f'VCCO_{k}', f'VCCO_{k} 3.3 V')
    P = [('RPROG', 4.7e3, '+3V3', p + 'PROGRAM_B'), ('RINIT', 4.7e3, '+3V3', p + 'INIT_B'), ('RDONE', 330, '+3V3', p + 'DONE')]
    for i, (t, o, a, c) in enumerate(P): b.pull(t, o, 317.5 + 15.24 * i, 236.22, a, c, 'configuration')
    st = b.use(lid); N = {'VCCINT': '+1V0', 'VCCBRAM': '+1V0', 'VCCAUX': '+1V8', 'VCCADC_0': 'VCCADC', 'GND': 'GND', **{k: '+3V3' for k in ('VCCO_0', 'VCCO_14', 'VCCO_15', 'VCCO_34', 'VCCO_35', 'CFGBVS_0', 'M0_0')}, **{k: 'GND' for k in ('GNDADC_0', 'VREFP_0', 'VREFN_0', 'VP_0', 'VN_0', 'VCCBATT_0', 'DXP_0', 'DXN_0', 'M1_0', 'M2_0', 'L15')},
         'CCLK_0': p + 'CCLK', 'DONE_0': p + 'DONE', 'INIT_B_0': p + 'INIT_B', 'PROGRAM_B_0': p + 'PROGRAM_B', 'TCK_0': p + 'TCK', 'TMS_0': p + 'TMS', 'TDI_0': p + 'TDI', 'TDO_0': p + 'TDO', 'L12': F + 'CS', 'J13': F + 'D0', 'J14': F + 'D1', 'K15': F + 'D2', 'K16': F + 'D3', 'N11': p + 'CLK'}
    N.update({q_['num']: p + a7_label(q_['name']) for q_ in symx.pins(st) if q_['num'] not in N and q_['name'] not in N})
    b.ic('U', lid, 'XC7A35T-1FTG256C', {1: (462.28, 129.54), 2: (645.16, 129.54), 3: (645.16, 271.78), 4: (462.28, 271.78)}, N, p, gen.bomfields('AMD', 'XC7A35T-1FTG256C', 'AMD', 'XC7A35T-1FTG256I'), 'Chinmay_Footprints:AMD_FTG256_BGA-256_17x17mm_P1.0mm', 'https://docs.amd.com/v/u/en-US/ds181_Artix_7_Data_Sheet', 'Artix-7 FPGA, 33k logic cells, 170 I/O, FTG256 1.0 mm BGA')
    b.embed('NOR', NOR, 40, 290, nor_names(p), 'Reused design block: NOR_QSPI_128Mb_W25Q128JVS (pull-ups changed to 4.7k for UG470)', rval='PU')
    b.embed('XO', XO.format('50MHz'), 279.4, 290, {'VDD': '+3V3', 'OE': p + 'OSC_EN', 'CLK': p + 'CLK'}, 'Reused design block: XO_50MHz_ECS2520MV')
    b.jtag(381, 309.88, {'1': '+3V3', '2': p + 'TMS', '4': p + 'TCK', '6': p + 'TDO', '8': p + 'TDI', '10': p + 'PROGRAM_B'})
    b.save('FPGA_ARTIX7_35T', 'AMD Artix-7 XC7A35T FPGA core in FTG256: 33k logic cells, 1.0 V, 1.8 V and 3.3 V bucks from 5 V in the required order, 128 Mbit x4 configuration flash (reused NOR block), 50 MHz oscillator (reused XO block), Tag-Connect JTAG. XC7A15T to XC7A100T share the footprint. ' + RAILS,
        'fpga xilinx amd artix artix-7 xc7a35t ftg256 bga vivado', {'MPN1': 'XC7A35T-1FTG256C', 'Manufacturer': 'AMD', 'Package': 'FTG256 17x17 mm 1.0 mm BGA', 'Reuses': 'NOR_QSPI_128Mb_W25Q128JVS, XO_50MHz_ECS2520MV'},
        ['FPGA_ARTIX7_35T - AMD XC7A35T-1FTG256C, 33k logic cells. Input: +5V (4.5 to 5.5 V). Labels are pin names; _15 and so on is the bank. MRCC and SRCC pins take clocks.',
         'Start-up order (DS181): VCCINT and VCCBRAM, VCCAUX, VCCO. The 1.0 V buck starts with +5V, 1.8 V waits for 100k x 100 nF (about 3 ms), 3.3 V waits for 100k x 1 uF (about 30 ms).',
         'Boot: M[2:0] = 001, master SPI, x4 flash. CFGBVS is high, so bank 0 and the configuration pins of bank 14 are 3.3 V. PUDC_B is low: weak pull-ups are on during configuration.',
         'Decoupling follows UG483 table 2-2 for XC7A35T-FTG256. XC7A15T fits as is; XC7A50T, 75T and 100T need the larger VCCINT set of that table and more core current.',
         'XADC unused: VCCADC filtered from 1.8 V, reference and inputs at ground. CCLK: 27R of the NOR block. Clock: ball N11, MRCC bank 14. Pull A7_OSC_EN low to stop the oscillator.',
         'JTAG pads (TC2050): 1 +3V3, 2 TMS, 4 TCK, 6 TDO, 8 TDI, 10 PROGRAM_B, 3/5/9 GND.',
         'Bucks: SOT-23-5 pinout shared by TLV62569DBV, SY8089A1 and others, 0.6 V reference, 2 A. Check your core current in the AMD Power Estimator before you rely on 2 A.',
         'The UG483 capacitors put more than 100 uF on the bucks; TI lists 2.2 uH with up to 44 uF as proven. Check start-up and load steps on the first board. A not-fitted feed-forward capacitor sits across each upper feedback resistor for tuning.',
         'LAYOUT: 4 layers, layer 2 solid ground, layer 3 supplies. Capacitors around the BGA on the top side, smallest value closest. Buck input capacitor at VIN and GND, short SW copper, feedback away from SW. ' + RAILS], paper='A1')

if __name__ == '__main__':
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT); ice40(); ecp5(); artix()
    open(f'{OUT}/Chinmay_FPGA/Chinmay_FPGA.kicad_sym', 'w').write('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n' + ecp_symbol().replace('"Chinmay_FPGA:', '"', 1) + '\n)\n')
