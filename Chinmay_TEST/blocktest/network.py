"""The circuit behind a schematic: parts, nets and the resistor network between them.

Works on one design block or on a complete hierarchical board. KiCad is not needed.
"""
import json
import os
import re
from collections import Counter, defaultdict

from . import REPO, library, sexpr as sx

SHORT = 0.05                                # ohm, stands for an inductor, a ferrite bead or a fuse in a resistance check
_NUM = re.compile(r'(\d+(?:\.\d+)?)\s*(m|k|M|G|R|u|n|p)?(\d*)')
_MULT = {'m': 1e-3, 'R': 1, None: 1, 'k': 1e3, 'M': 1e6, 'G': 1e9}
_TVS = re.compile(r'ESD|TVS|SM[ABCF]\w*\d|SRV\d|TPD\d|USBLC|RCLAMP', re.I)
_GROUND = re.compile(r'^(A|D|P|S)?GND\w*$|^VSS\w*$', re.I)
_NC = '\0class\0'


def ohms(value):
    """'4.7k' -> 4700, '10mR' -> 0.01, '4k7' -> 4700, '0R' -> 0. None when the value is not a resistance."""
    v = value.strip().split()[0] if value.strip() else ''
    if '@' in v or 'H' in v:
        return None
    m = _NUM.fullmatch(v.replace('mR', 'm').replace('Ω', 'R'))
    if not m or m[2] in ('u', 'n', 'p'):
        return None
    n = float(m[1] + ('.' + m[3] if m[3] else ''))
    return n * _MULT[m[2]]


def tolerance(value):
    m = re.search(r'(\d+(?:\.\d+)?)\s*%', value)
    return float(m[1]) / 100 if m else 0.01


def is_ground(name):
    return bool(_GROUND.match(name))


class Part:
    __slots__ = ('ref', 'value', 'kind', 'lib', 'fitted', 'pins', 'uuids', 'sheet', 'at', 'description')

    def __init__(self, ref, value, lib, fitted, sheet, description=''):
        self.ref, self.value, self.lib, self.fitted, self.sheet = ref, value, lib, fitted, sheet
        self.kind = re.match(r'[A-Za-z#]*', ref)[0]
        self.pins, self.uuids, self.at, self.description = {}, [], [], description

    @property
    def tvs(self):
        return self.kind == 'D' and bool(_TVS.search(self.value))


class Net:
    __slots__ = ('id', 'name', 'names', 'power', 'pins', 'classes', 'sheets', 'depth')

    def __init__(self, i):
        self.id, self.name, self.names, self.power, self.pins, self.classes, self.sheets = i, '', set(), set(), [], set(), set()
        self.depth = {}


def _with_classes(tree):
    """The reader ignores net class flags, so they are added as labels with a private name."""
    out = list(tree)
    for i, f in enumerate(sx.kids(tree, 'netclass_flag')):
        cls = str(sx.prop(f, 'Netclass'))
        if cls:
            at = sx.kid(f, 'at')
            out.append(['label', sx.Q(f'{_NC}{i}\0{cls}'), ['at', at[1], at[2], '0'], ['uuid', sx.Q('')]])
    return out


class Network:
    def __init__(self, name):
        self.name, self.parts, self.nets = name, {}, {}
        self.sheets = []                    # [(path, tree, {symbol uuid: part key})]
        self._by_name = {}

    # --- reading -----------------------------------------------------------------------------------------------
    @classmethod
    def of_block(cls, block):
        n = cls(block.name)
        n._read([('', block.tree, None)])
        return n

    @classmethod
    def of_board(cls, path):
        """Reads a root sheet and every sheet below it. A sheet file that is used twice is read twice."""
        n, todo = cls(os.path.splitext(os.path.basename(path))[0]), []
        base = os.path.dirname(os.path.abspath(path))

        def visit(file, name, uuids, seen):
            if file in seen:
                raise ValueError(f'the sheet {file} contains itself')
            if not os.path.isfile(file):
                raise ValueError(f'the sheet file {file} is missing')
            with open(file, encoding='utf-8') as f:
                tree = sx.parse(f.read())
            if not uuids:
                uuids = [str(sx.val(tree, 'uuid'))]
            todo.append((name, tree, '/' + '/'.join(uuids)))
            for s in sx.kids(tree, 'sheet'):
                sub, sub_file = str(sx.prop(s, 'Sheetname') or sx.prop(s, 'Sheet name')), str(sx.prop(s, 'Sheetfile') or sx.prop(s, 'Sheet file'))
                visit(os.path.join(os.path.dirname(file), sub_file.replace('\\', '/')), f'{name}/{sub}' if name else sub,
                      uuids + [str(sx.val(s, 'uuid'))], seen + (file,))
        visit(os.path.join(base, os.path.basename(path)), '', [], ())
        n._read(todo)
        return n

    def _read(self, sheets):
        parent = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        raw = []
        for name, tree, path in sheets:
            full, ports = _with_classes(tree), {}
            for s in sx.kids(tree, 'sheet'):
                sub = str(sx.prop(s, 'Sheetname') or sx.prop(s, 'Sheet name'))
                for p in sx.kids(s, 'pin'):
                    at, mark = sx.kid(p, 'at'), f'\0port\0{sub}\0{p[1]}'
                    ports[mark] = (f'{name}/{sub}' if name else sub, str(p[1]))
                    full.append(['label', sx.Q(mark), ['at', at[1], at[2], '0'], ['uuid', sx.Q('')]])
            hier = {str(l[1]) for l in sx.kids(tree, 'hierarchical_label')}
            glob = {str(l[1]) for l in sx.kids(tree, 'global_label')}
            keys = self._parts(name, tree, path)
            self.sheets.append((name, tree, keys))
            for i, net in enumerate(library.extract_nets(full)):
                k = (name, i)
                find(k)
                for g in net.power | (net.labels & glob):
                    parent[find(k)] = find(('global', g))
                for l in net.labels:
                    if l in ports:
                        parent[find(k)] = find(('port',) + ports[l])
                    elif l in hier:
                        parent[find(k)] = find(('port', name, l))
                raw.append((k, name, net, keys, glob))
        for k, name, net, keys, glob in raw:
            r = find(k)
            n = self.nets.setdefault(r, Net(r))
            level = name.count('/') + 1 if name else 0
            n.power |= net.power
            for l in net.labels:
                if l.startswith(_NC):
                    n.classes.add(l.rsplit('\0', 1)[1])
                elif not l.startswith('\0'):
                    n.names.add(l)
                    n.depth[l] = min(n.depth.get(l, (99, '')), (-1, '') if l in glob else (level, name))
            n.names |= net.power
            n.sheets.add(name)
            for sym, num, pin, typ in net.pins:
                key = keys.get(str(sx.val(sym, 'uuid')))
                if key is None:
                    continue
                if num not in self.parts[key].pins:
                    n.pins.append((key, num, pin, typ))
                    self.parts[key].pins[num] = (r, pin, typ)
        self._name_nets(len(sheets) > 1)

    def _parts(self, sheet, tree, path):
        ports, keys, loose = library.power_symbols(sx.kid(tree, 'lib_symbols')), {}, defaultdict(int)
        for s in sx.kids(tree, 'symbol'):
            if library.lib_name(s) in ports:
                continue
            ref = str(sx.prop(s, 'Reference'))
            if path:
                for pr in sx.kids(sx.kid(s, 'instances') or [], 'project'):
                    for p in sx.kids(pr, 'path'):
                        if str(p[1]) == path:
                            ref = str(sx.val(p, 'reference'))
            uid = str(sx.val(s, 'uuid'))
            key = ref
            if ref.endswith('?'):
                loose[ref] += 1
                key = f'{sheet}:{ref}{loose[ref]}'
            fitted = sx.val(s, 'dnp') != 'yes' and str(sx.prop(s, 'Value')).upper() != 'DNP'
            if key not in self.parts:
                self.parts[key] = Part(ref, str(sx.prop(s, 'Value')), library.lib_name(s), fitted, sheet, str(sx.prop(s, 'Description')))
            at = sx.kid(s, 'at')
            self.parts[key].uuids.append(uid)
            self.parts[key].at.append((float(at[1]), float(at[2])))
            keys[uid] = key
        return keys

    def _name_nets(self, board):
        used = set()

        def rank(key):
            p = self.parts[key]
            return ('UQJXDTSKYLRC'.find(p.kind[:1]) % 13, -len(p.pins), p.ref, key)

        def unique(name):
            n, i = name, 2
            while n in used:
                n, i = f'{name}#{i}', i + 1
            used.add(n)
            return n
        order = sorted(self.nets.values(), key=lambda n: (not n.power, not n.names, sorted(n.names), sorted((rank(k), num) for k, num, *_ in n.pins)))
        for n in order:
            if n.power:
                n.name = unique(sorted(n.power)[0])
            elif n.names:
                label = min(n.names, key=lambda l: (n.depth.get(l, (9, ''))[0], l))
                level, sheet = n.depth.get(label, (0, ''))
                n.name = unique(f'{sheet}/{label}' if level > 0 else label)
            elif n.pins:
                k, num, pin, _ = min(n.pins, key=lambda p: (rank(p[0]), p[1]))
                p = self.parts[k]
                pin = pin if pin and pin != '~' else num
                n.name = unique(f'Net-({p.ref}-{pin})' if board and not p.ref.endswith('?') else f'{p.value.split()[0] if p.value else p.ref}.{pin}')
        count = Counter(a for n in order for a in n.names)
        for n in order:                     # a short name finds its net while only one net has it
            for a in n.names:
                if count[a] == 1:
                    self._by_name.setdefault(a, n)
        for n in order:
            self._by_name[n.name] = n

    # --- questions ---------------------------------------------------------------------------------------------
    def net(self, name):
        return self._by_name.get(name)

    @property
    def grounds(self):
        return [n for n in self.nets.values() if any(is_ground(x) for x in n.names)]

    def label(self, key):
        """How a person finds the part: its reference, or its value and pins while the block is not annotated."""
        p = self.parts[key]
        if not p.ref.endswith('?'):
            return p.ref
        ends = [self.nets[r].name for r, *_ in p.pins.values()]
        return f'{p.kind} {p.value}' + (f' ({ends[0]} to {ends[1]})' if len(ends) == 2 else '')

    def two_pin(self, kinds):
        """[(key, part, net id, net id)] of the fitted two-terminal parts."""
        out = []
        for k, p in self.parts.items():
            if p.kind in kinds and p.fitted:
                ends = list(dict.fromkeys(r for r, *_ in p.pins.values()))
                if len(ends) == 2:
                    out.append((k, p, ends[0], ends[1]))
        return out

    def conductances(self, change=None):
        """{(net, net): siemens} of everything that conducts DC in both directions. change: {part key: factor}"""
        g = defaultdict(float)
        for k, p, a, b in self.two_pin(('R', 'L', 'FB', 'F')):
            r = ohms(p.value) if p.kind == 'R' else SHORT
            if r is None:
                continue
            r = max(r, 1e-3) * (change or {}).get(k, 1)
            g[(a, b)] += 1 / r
        # current shunts with four terminals
        return g


def solve(g, keep):
    """Removes every net that is not in ``keep`` from the resistor network (star-mesh transform)."""
    adj = defaultdict(dict)
    for (a, b), s in g.items():
        if a != b:
            adj[a][b] = adj[a].get(b, 0) + s
            adj[b][a] = adj[b].get(a, 0) + s
    reach, stack = set(), [k for k in keep if k in adj]
    while stack:
        a = stack.pop()
        if a in reach:
            continue
        reach.add(a)
        stack += adj[a]
    todo = {a for a in reach if a not in keep}
    while todo:
        x = min(todo, key=lambda n: (len(adj[n]), repr(n)))
        todo.discard(x)
        near = adj.pop(x)
        total = sum(near.values())
        for a in near:
            del adj[a][x]
        items = list(near.items())
        for i, (a, ga) in enumerate(items):
            for b, gb in items[i + 1:]:
                s = ga * gb / total
                adj[a][b] = adj[a].get(b, 0) + s
                adj[b][a] = adj[b].get(a, 0) + s
    return {a: {b: s for b, s in adj[a].items() if b in keep} for a in keep}


def resistance(g, a, b):
    """Ohms between two nets, or None when no resistor path joins them."""
    s = solve(g, {a, b})[a].get(b)
    return 1 / s if s else None


_classes = None


def net_classes():
    """{class name: registry entry} from Chinmay_LIB/netclasses.json."""
    global _classes
    if _classes is None:
        try:
            with open(os.path.join(REPO, 'Chinmay_LIB', 'netclasses.json'), encoding='utf-8') as f:
                _classes = {c['name']: c for c in json.load(f)['classes']}
        except OSError:
            _classes = {}
    return _classes
