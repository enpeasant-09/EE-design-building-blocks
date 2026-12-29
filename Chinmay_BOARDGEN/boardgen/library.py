"""Finds design blocks on disk and works out what each one connects to.

The connectivity here is computed from the schematic geometry (wires, junctions, labels, pins), so the
generator can check its own output without KiCad being installed.
"""
import json
import math
import os
from collections import defaultdict

from . import sexpr as sx

LABELS = ('label', 'global_label', 'hierarchical_label')


def key(x, y):
    """Coordinates in integer 0.1 um, so that comparisons are exact."""
    return round(float(x) * 10000), round(float(y) * 10000)


def _on_segment(p, a, b):
    if min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]):
        return (b[0] - a[0]) * (p[1] - a[1]) == (b[1] - a[1]) * (p[0] - a[0])
    return False


def expand_number(num):
    """KiCad stacked pin notation: "[2,3,6-8]" is pins 2, 3, 6, 7 and 8."""
    if not (num.startswith('[') and num.endswith(']')):
        return [num]
    out = []
    for part in num[1:-1].split(','):
        a, dash, b = part.strip().partition('-')
        if dash and a.isdigit() and b.isdigit():
            out += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            out.append(part.strip())
    return out


def power_symbols(lib_symbols):
    """Names of the library symbols that are power ports."""
    return {str(s[1]) for s in sx.kids(lib_symbols, 'symbol') if sx.kid(s, 'power') is not None}


def lib_pins(lib_symbols):
    """{lib_id: [(unit, body_style, number, name, type, x, y, hidden, alternates)]} with ``extends`` resolved."""
    defs = {s[1]: s for s in sx.kids(lib_symbols, 'symbol')}
    out = {}
    for name, node in defs.items():
        src = node
        ext = sx.val(node, 'extends')
        while ext is not None and ext in defs:
            src = defs[ext]
            ext = sx.val(src, 'extends')
        pins = []
        for sub in sx.kids(src, 'symbol'):
            unit, style = (int(v) for v in sub[1].rsplit('_', 2)[1:])
            for p in sx.kids(sub, 'pin'):
                at = sx.kid(p, 'at')
                pins.append((unit, style, str(sx.val(p, 'number')), str(sx.val(p, 'name')), p[1],
                             float(at[1]), float(at[2]),
                             (sx.val(p, 'hide') == 'yes') or 'hide' in p,
                             [str(a[1]) for a in sx.kids(p, 'alternate')]))
        out[str(name)] = pins
    return out


def pin_position(sym, px, py):
    at = sx.kid(sym, 'at')
    x, y, rot = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0
    mirror = sx.val(sym, 'mirror')
    # the library Y axis points up, the sheet Y axis points down
    vx, vy = px, -py
    c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    vx, vy = vx * c + vy * s, -vx * s + vy * c
    if mirror == 'x':
        vy = -vy
    elif mirror == 'y':
        vx = -vx
    return key(x + vx, y + vy)


class Net:
    __slots__ = ('labels', 'power', 'pins', 'flags')

    def __init__(self):
        self.labels, self.power, self.pins, self.flags = set(), set(), [], []


class Block:
    """One design block, or any single-sheet schematic."""

    def __init__(self, name, path, family=''):
        self.name, self.path, self.family = name, path, family
        self._tree = self._nets = None
        self.info = {}
        j = os.path.splitext(path)[0] + '.json'
        if os.path.exists(j):
            with open(j, encoding='utf-8') as f:
                self.info = json.load(f)

    @property
    def description(self):
        return self.info.get('description', '')

    def fresh_tree(self):
        with open(self.path, encoding='utf-8') as f:
            return sx.parse(f.read())

    @property
    def tree(self):
        if self._tree is None:
            self._tree = self.fresh_tree()
        return self._tree

    @property
    def nets(self):
        if self._nets is None:
            self._nets = extract_nets(self.tree)
        return self._nets

    @property
    def labels(self):
        return sorted({l for n in self.nets for l in n.labels})

    @property
    def supplies(self):
        """Values of the power ports in the block, without PWR_FLAG."""
        return sorted({p for n in self.nets for p in n.power})

    def texts(self):
        return [str(t[1]) for t in sx.kids(self.tree, 'text')]

    def net_of(self, label):
        for n in self.nets:
            if label in n.labels or label in n.power:
                return n
        return None


def lib_name(sym):
    return str(sx.val(sym, 'lib_name') or sx.val(sym, 'lib_id'))


def is_flag(sym):
    return str(sx.prop(sym, 'Value')) == 'PWR_FLAG'


def extract_nets(tree):
    pins, ports = lib_pins(sx.kid(tree, 'lib_symbols')), power_symbols(sx.kid(tree, 'lib_symbols'))

    def is_power(sym):
        return lib_name(sym) in ports

    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def join(a, b):
        parent[find(a)] = find(b)

    wires = []
    for w in sx.kids(tree, 'wire'):
        pts = [key(p[1], p[2]) for p in sx.kids(sx.kid(w, 'pts'), 'xy')]
        for a, b in zip(pts, pts[1:]):
            wires.append((a, b))
            join(a, b)
    ends = {p for w in wires for p in w}
    points = [key(*sx.kid(j, 'at')[1:3]) for j in sx.kids(tree, 'junction')]
    labels = []
    for kind in LABELS:
        for l in sx.kids(tree, kind):
            p = key(*sx.kid(l, 'at')[1:3])
            labels.append((kind, str(l[1]), p))
            points.append(p)                       # a label on the middle of a wire connects
    # wire ends that touch the middle of another wire connect only at a junction, so ends are not added
    del ends
    for p in points:
        for a, b in wires:
            if _on_segment(p, a, b):
                join(p, a)
        find(p)
    placed = []
    for s in sx.kids(tree, 'symbol'):
        lib = lib_name(s)
        unit, style = int(sx.val(s, 'unit', 1)), int(sx.val(s, 'body_style', sx.val(s, 'convert', 1)))
        for (u, st, num, name, typ, x, y, hidden, alts) in pins.get(lib, ()):
            if u in (0, unit) and st in (0, style):
                # KiCad never connects pins of the type "no connect", even when they are stacked
                p = pin_position(s, x, y) if typ != 'no_connect' else ('nc', id(s), num)
                find(p)
                placed.append((p, s, num, name, typ, hidden))
    # same-name labels and power ports merge inside the sheet
    byname = {}
    for kind, text, p in labels:
        k = ('L', text)
        if k in byname:
            join(p, byname[k])
        byname[k] = p
    for p, s, num, name, typ, hidden in placed:
        if is_power(s) and not is_flag(s):
            k = ('P', str(sx.prop(s, 'Value')))
            if k in byname:
                join(p, byname[k])
            byname[k] = p
            if ('L', k[1]) in byname:              # a local label with the name of a global net joins it
                join(p, byname[('L', k[1])])
        elif hidden and typ == 'power_in':         # legacy hidden supply pins are global by name
            k = ('P', name)
            if k in byname:
                join(p, byname[k])
            byname[k] = p
    nets = defaultdict(Net)
    for kind, text, p in labels:
        nets[find(p)].labels.add(text)
    for p, s, num, name, typ, hidden in placed:
        n = nets[find(p)]
        if is_power(s):
            if not is_flag(s):
                n.power.add(str(sx.prop(s, 'Value')))
            else:
                n.flags.append(s)
        else:
            n.pins += [(s, k, name, typ) for k in expand_number(num)]
    order = sorted(nets.items(), key=lambda kv: (sorted(kv[1].labels), sorted(kv[1].power), str(kv[0])))
    return [n for _, n in order]


class Library:
    """All blocks below one or more root folders. The first root that has a block wins."""

    def __init__(self, roots):
        self.roots = [os.path.abspath(r) for r in roots]
        self.blocks = {}
        for root in self.roots:
            for folder, dirs, files in os.walk(root):
                dirs[:] = sorted(d for d in dirs if not d.startswith(('.', '_')))
                base = os.path.basename(folder)
                if not base.endswith('.kicad_block'):
                    continue
                dirs[:] = []
                name = base[:-len('.kicad_block')]
                sch = os.path.join(folder, name + '.kicad_sch')
                fam = os.path.basename(os.path.dirname(folder))
                if not fam.endswith('.kicad_blocks') or name in self.blocks or not os.path.exists(sch):
                    continue
                self.blocks[name] = Block(name, sch, fam[:-len('.kicad_blocks')])

    def __contains__(self, name):
        return name in self.blocks

    def __getitem__(self, name):
        return self.blocks[name]
