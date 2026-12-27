"""Minimal KiCad 10 schematic / symbol writer for Chinmay_SOM blocks.
Coordinates in mm, schematic frame (y down). Symbol-local frame is y up.
"""
import uuid, re, math

NS = uuid.UUID('6f1c2b3e-93a5-4c1d-9b2e-1a2b3c4d5e6f')
def U(*k):
    return str(uuid.uuid5(NS, '|'.join(str(x) for x in k)))

def F(v):
    v = round(float(v), 4) + 0.0
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'

def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'

G = 1.27
def snap(v, g=G):
    return round(round(v / g) * g, 4)

# ---------------------------------------------------------------- symbols
PIN_T = {'in': 'input', 'out': 'output', 'io': 'bidirectional', 'pwr': 'power_in', 'pout': 'power_out',
         'pas': 'passive', 'nc': 'no_connect', 'oc': 'open_collector', 'tri': 'tri_state', 'free': 'free',
         'unspec': 'unspecified'}

class SymDef:
    """Rectangular multi-unit IC symbol. units = [ (unit_title, left_pins, right_pins) ];
    pin = (number, name, type) ; None in a list = gap."""
    def __init__(self, name, ref, value, footprint, datasheet, descr, units, keywords='', fields=None,
                 pin_len=2.54, min_w=20.32, hide_numbers=False, top=None, bottom=None):
        self.name, self.ref, self.value = name, ref, value
        self.fp, self.ds, self.descr, self.kw = footprint, datasheet, descr, keywords
        self.units, self.fields = units, (fields or {})
        self.pl = pin_len
        self.pins = {}   # (unit, number) -> (x, y, angle) endpoint, symbol frame
        self.geo = []    # per unit (x0,y0,x1,y1)
        self.min_w = min_w
        self._layout()

    def _layout(self):
        for ui, (title, L, R) in enumerate(self.units, start=1):
            n = max(len(L), len(R))
            nl = max((len(p[1]) for p in L if p), default=0)
            nr = max((len(p[1]) for p in R if p), default=0)
            w = max(self.min_w, snap((nl + nr) * 1.0 + 8, 2.54))
            w = math.ceil(w / 5.08) * 5.08
            h = (n + 1) * 2.54
            x0, x1 = -w / 2, w / 2
            y0 = snap(h / 2, 2.54); y1 = y0 - h
            self.geo.append((x0, y0, x1, y1))
            for side, lst in (('L', L), ('R', R)):
                for i, p in enumerate(lst):
                    if not p: continue
                    y = y0 - 2.54 * (i + 1)
                    if side == 'L':
                        self.pins[(ui, p[0])] = (x0 - self.pl, y, 0, p)
                    else:
                        self.pins[(ui, p[0])] = (x1 + self.pl, y, 180, p)

    def pin_names(self):
        return {(u, n): v[3][1] for (u, n), v in self.pins.items()}

    def body(self, libname=None):
        nm = (libname + ':' if libname else '') + self.name
        o = [f'(symbol {q(nm)}']
        if self.fields.get('_hide_pin_numbers'):
            o.append('(pin_numbers (hide yes))')
        o.append('(pin_names (offset 0.762))')
        o.append('(exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (duplicate_pin_numbers_are_jumpers no)')
        x0, y0, x1, y1 = self.geo[0]
        props = [('Reference', self.ref, (x0, y0 + 1.27), False, 'left'),
                 ('Value', self.value, (x1, y0 + 1.27), False, 'right'),
                 ('Footprint', self.fp, (0, 0), True, None),
                 ('Datasheet', self.ds, (0, 0), True, None),
                 ('Description', self.descr, (0, 0), True, None)]
        if self.kw: props.append(('ki_keywords', self.kw, (0, 0), True, None))
        for k, v in self.fields.items():
            if k.startswith('_'): continue
            props.append((k, v, (0, 0), True, None))
        for k, v, (x, y), hide, j in props:
            eff = '(effects (font (size 1.27 1.27))' + (f' (justify {j})' if j else '') + (' (hide yes)' if hide else '') + ')'
            o.append(f'(property {q(k)} {q(v)} (at {F(x)} {F(y)} 0) {eff})')
        if len(self.units) > 1:
            o.append('')
        for ui, (title, L, R) in enumerate(self.units, start=1):
            x0, y0, x1, y1 = self.geo[ui - 1]
            base = self.name
            o.append(f'(symbol {q(base + "_%d_1" % ui)}')
            if len(self.units) > 1 and title:
                o.append(f'(unit_name {q(title)})')
            o.append(f'(rectangle (start {F(x0)} {F(y0)}) (end {F(x1)} {F(y1)}) (stroke (width 0.254) (type default)) (fill (type background)))')
            if title:
                o.append(f'(text {q(title)} (at 0 {F(y1 + 1.27)} 0) (effects (font (size 1.27 1.27))))')
            for (u, num), (x, y, a, p) in self.pins.items():
                if u != ui: continue
                t = PIN_T[p[2]]
                o.append(f'(pin {t} line (at {F(x)} {F(y)} {a}) (length {F(self.pl)}) (name {q(p[1])} (effects (font (size 1.016 1.016)))) (number {q(num)} (effects (font (size 1.016 1.016)))))')
            o.append(')')
        o.append(')')
        return '\n'.join(o)

def lib_file(symdefs, extra_bodies=()):
    o = ['(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")']
    for s in symdefs: o.append(s.body())
    for b in extra_bodies: o.append(b)
    o.append(')')
    return '\n'.join(o) + '\n'

# ---------------------------------------------------------------- stock symbols copied from KiCad-made files
def extract_lib_symbol(text, lib_id):
    """Return the flattened (symbol "lib_id" ...) entry from a schematic's lib_symbols."""
    key = '(symbol ' + q(lib_id)
    i = text.index(key)
    d = 0; j = i
    while True:
        c = text[j]
        if c == '"':
            j += 1
            while text[j] != '"':
                if text[j] == '\\': j += 1
                j += 1
        elif c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0: return text[i:j + 1]
        j += 1

def stock_pins(body):
    """Parse pins (number -> (x,y,angle,len,unit)) out of a flattened lib symbol text."""
    P = {}
    for m in re.finditer(r'\(symbol "([^"]*)_(\d+)_(\d+)"', body):
        pass
    # walk units
    for um in re.finditer(r'\(symbol "[^"]*?_(\d+)_(\d+)"', body):
        unit = int(um.group(1))
        # find end of this unit block
        d = 0; j = um.start()
        while True:
            c = body[j]
            if c == '"':
                j += 1
                while body[j] != '"':
                    if body[j] == '\\': j += 1
                    j += 1
            elif c == '(':
                d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            j += 1
        blk = body[um.start():j]
        for pm in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s*\(length ([-\d.]+)\)(.*?)\(number "([^"]*)"', blk, re.S):
            P[pm.group(7)] = (float(pm.group(2)), float(pm.group(3)), float(pm.group(4)), float(pm.group(5)), unit, pm.group(1))
    return P

# ---------------------------------------------------------------- sheet
def rot(x, y, a, mirror=None):
    a = a % 360
    if mirror == 'x': y = -y
    if mirror == 'y': x = -x
    if a == 0: return x, y
    if a == 90: return -y, x
    if a == 180: return -x, -y
    if a == 270: return y, -x
    raise ValueError(a)

class Sheet:
    def __init__(self, name, paper='A1', title='', comment=''):
        self.name = name
        self.uuid = U('sheet', name)
        self.paper = paper
        self.title = title
        self.libs = {}        # lib_id -> body text (flattened, with lib prefix)
        self.pinmaps = {}     # lib_id -> {num: (x,y,a,len,unit,type)}
        self.items = []
        self.n = 0
        self.netpins = []     # (x,y, ref_tag, pin) endpoints for checker
        self.sym_insts = []
        self.wires, self.labels, self.ports, self.ncs, self.juncs = [], [], [], [], []

    def uid(self, *k):
        self.n += 1
        return U(self.name, self.n, *k)

    def add_lib(self, lib_id, body):
        if lib_id in self.libs: return
        self.libs[lib_id] = body
        self.pinmaps[lib_id] = stock_pins(body)

    def add_symdef(self, libname, sd):
        lid = libname + ':' + sd.name
        if lid not in self.libs:
            b = sd.body(libname)
            self.libs[lid] = b
            pm = {}
            for (u, num), (x, y, a, p) in sd.pins.items():
                pm[num] = (x, y, a, 0, u, PIN_T[p[2]])
            self.pinmaps[lid] = pm
        return lid

    # -- placing
    def place(self, lib_id, x, y, ref, value, props=None, unit=1, a=0, dnp=False, fp='', ds='',
              descr='', ref_at=None, val_at=None, hide_val=False, in_bom=True, mirror=None):
        x, y = snap(x), snap(y)
        u = self.uid('sym', lib_id, ref, unit)
        pm = self.pinmaps[lib_id]
        pins = [n for n, v in pm.items() if v[4] == unit or v[4] == 0]
        is_pwr = lib_id.startswith('power:')
        o = ['\t(symbol', f'\t\t(lib_id {q(lib_id)})', f'\t\t(at {F(x)} {F(y)} {a})']
        if mirror: o.append(f'\t\t(mirror {mirror})')
        o += [f'\t\t(unit {unit})', '\t\t(body_style 1)', '\t\t(exclude_from_sim no)',
              f'\t\t(in_bom {"no" if (is_pwr or not in_bom) else "yes"})', f'\t\t(on_board {"no" if is_pwr else "yes"})',
              '\t\t(in_pos_files yes)', f'\t\t(dnp {"yes" if dnp else "no"})', f'\t\t(uuid {q(u)})']
        def prop(k, v, at, hide, angle=0, just=None):
            eff = '(effects (font (size 1.27 1.27))' + (f' (justify {just})' if just else '') + ')'
            h = '\t\t\t(hide yes)\n' if hide else ''
            return (f'\t\t(property {q(k)} {q(v)}\n\t\t\t(at {F(at[0])} {F(at[1])} {angle})\n\t\t\t(show_name no)\n'
                    f'\t\t\t(do_not_autoplace no)\n{h}\t\t\t{eff}\n\t\t)')
        ra = ref_at or (x, y - 2.54, 0, None)
        va = val_at or (x, y + 2.54, 0, None)
        o.append(prop('Reference', ref, ra[:2], is_pwr, ra[2], ra[3]))
        o.append(prop('Value', value, va[:2], hide_val, va[2], va[3]))
        o.append(prop('Footprint', fp, (x, y), True))
        o.append(prop('Datasheet', ds, (x, y), True))
        o.append(prop('Description', descr, (x, y), True))
        for k, v in (props or {}).items():
            o.append(prop(k, v, (x, y), True))
        for n in pins:
            o.append(f'\t\t(pin {q(n)} (uuid {q(self.uid("pin", n))}))')
        o.append(f'\t\t(instances\n\t\t\t(project "block"\n\t\t\t\t(path {q("/" + self.uuid)}\n'
                 f'\t\t\t\t\t(reference {q(ref)})\n\t\t\t\t\t(unit {unit})\n\t\t\t\t)\n\t\t\t)\n\t\t)')
        o.append('\t)')
        self.items.append('\n'.join(o))
        ends = {}
        for n in pins:
            px, py, pa, pl, pu, pt = pm[n]
            rx, ry = rot(px, py, a, mirror)
            ex, ey = round(x + rx, 4), round(y - ry, 4)
            ends[n] = (ex, ey)
            self.netpins.append((ex, ey, ref, n, pt, lib_id, unit))
        self.sym_insts.append((lib_id, ref, unit, x, y, value))
        return ends

    def wire(self, pts):
        pts = [(round(a, 4), round(b, 4)) for a, b in pts]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) == (x2, y2): continue
            self.wires.append(((x1, y1), (x2, y2)))
            self.items.append(f'\t(wire\n\t\t(pts (xy {F(x1)} {F(y1)}) (xy {F(x2)} {F(y2)}))\n\t\t(stroke (width 0) (type default))\n\t\t(uuid {q(self.uid("w"))})\n\t)')

    def label(self, name, x, y, a=0):
        """a=0: label text to the right of the point (point at left end). a=180: text to the left."""
        x, y = round(x, 4), round(y, 4)
        just = 'left bottom' if a in (0, 90) else 'right bottom'
        self.labels.append((name, x, y))
        self.items.append(f'\t(label {q(name)}\n\t\t(at {F(x)} {F(y)} {a})\n\t\t(effects (font (size 1.27 1.27)) (justify {just}))\n\t\t(uuid {q(self.uid("l", name))})\n\t)')

    def junction(self, x, y):
        self.juncs.append((round(x, 4), round(y, 4)))
        self.items.append(f'\t(junction\n\t\t(at {F(x)} {F(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid {q(self.uid("j"))})\n\t)')

    def nc(self, x, y):
        self.ncs.append((round(x, 4), round(y, 4)))
        self.items.append(f'\t(no_connect\n\t\t(at {F(x)} {F(y)})\n\t\t(uuid {q(self.uid("nc"))})\n\t)')

    def text(self, s, x, y, size=1.27):
        self.items.append(f'\t(text {q(s)}\n\t\t(exclude_from_sim no)\n\t\t(at {F(x)} {F(y)} 0)\n\t\t(effects (font (size {F(size)} {F(size)})) (justify left top))\n\t\t(uuid {q(self.uid("t"))})\n\t)')

    def power(self, net, x, y, a=0, kind=None):
        """Power port. kind 'gnd' uses power:GND, otherwise power:+3V3 with Value=net.
        The pin is at (x,y). +3V3 symbol extends upward, GND downward (a=0)."""
        if kind is None: kind = 'gnd' if net.upper().startswith('GND') else 'vcc'
        lid = 'power:GND' if kind == 'gnd' else 'power:+3V3'
        ref = '#PWR?'
        if kind == 'gnd':
            va = (x, y + 3.81, 0, None)
        else:
            va = (x, y - 3.81, 0, None)
        if a in (90, 270):
            va = (x + (3.81 if a == 270 else -3.81), y, 0, 'left' if a == 270 else 'right')
        ends = self.place(lid, x, y, ref, net, a=a, val_at=va)
        self.ports.append((net, round(x, 4), round(y, 4)))
        return ends

    def write(self, path):
        o = ['(kicad_sch', '\t(version 20260101)', '\t(generator "eeschema")', '\t(generator_version "10.0")',
             f'\t(uuid {q(self.uuid)})', (f'\t(paper "User" {self.paper.split()[1]} {self.paper.split()[2]})' if self.paper.startswith('User') else f'\t(paper {q(self.paper)})')]
        if self.title:
            o.append(f'\t(title_block\n\t\t(title {q(self.title)})\n\t)')
        o.append('\t(lib_symbols')
        for lid, b in self.libs.items():
            o.append(indent(b, 2))
        o.append('\t)')
        o += self.items
        o.append('\t(sheet_instances (path "/" (page "1")))')
        o.append('\t(embedded_fonts no)')
        o.append(')')
        s = '\n'.join(o) + '\n'
        assert 'justify center' not in s
        open(path, 'w').write(s)
        return s

def indent(b, n):
    # stock bodies already indented with tabs from a sheet; normalise leading
    lines = b.split('\n')
    if lines and not lines[0].startswith('\t'):
        return '\n'.join('\t' * n + l if i == 0 else l for i, l in enumerate(lines))
    return b
