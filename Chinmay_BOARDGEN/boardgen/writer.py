"""Writes the KiCad project: one sheet per block, a connector sheet and a root sheet that wires them together."""
import copy
import csv
import io
import json
import math
import os
import re
import sys
import uuid
from collections import Counter, OrderedDict, defaultdict

from . import library
from .library import key, lib_name, power_symbols

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'Chinmay_LIB', 'tools'))
import netclass_rules  # noqa: E402
import netclasses  # noqa: E402

sx = library.sx
Q = sx.Q
NS = uuid.UUID('5b1d7b0e-6f0e-5c44-9d0c-3f6f0a3b8f11')
PAPER = OrderedDict([('A4', (297, 210)), ('A3', (420, 297)), ('A2', (594, 420)), ('A1', (841, 594)), ('A0', (1189, 841))])
SHAPE = {'in': 'input', 'out': 'output', 'io': 'bidirectional', 'pas': 'passive'}
G = 2.54
# house capacitors that can replace an output capacitor with too low a voltage rating: rating -> properties
HOUSE_COUT = [(25, ('22uF', 'CAP-1210-22U-25V-X7R', 'Murata', 'GRM32ER71E226KE15L', 'TDK', 'C3225X7R1E226M250AC', '22uF 25V X7R 1210')),
              (50, ('10uF', 'CAP-1210-10U-50V-X7R', 'Murata', 'GRM32ER71H106KA12L', 'TDK', 'C3225X7R1H106K250AC', '10uF 50V X7R 1210'))]


class WriteError(Exception):
    pass


def num(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


def effects(size=1.27, justify=None, bold=False, hide=False):
    e = ['effects', ['font', ['size', num(size), num(size)]] + ([['bold', 'yes']] if bold else [])]
    if justify:
        e.append(['justify'] + justify.split())
    if hide:
        e.append(['hide', 'yes'])
    return e


def at(x, y, r=0):
    return ['at', num(x), num(y), num(r)]


def text(s, x, y, uid, size=1.27, bold=False):
    return ['text', Q(s), ['exclude_from_sim', 'no'], at(x, y), effects(size, 'left top', bold), ['uuid', Q(uid)]]


def wire(a, b, uid):
    return ['wire', ['pts', ['xy', num(a[0]), num(a[1])], ['xy', num(b[0]), num(b[1])]], ['stroke', ['width', '0'], ['type', 'default']], ['uuid', Q(uid)]]


def label(kind, name, x, y, rot, uid, shape=None):
    e = [kind, Q(name)]
    if shape:
        e.append(['shape', shape])
    # hierarchical labels are centred on the wire, local labels sit on top of it
    just = ('right' if rot in (180, 270) else 'left') + ('' if shape else ' bottom')
    return e + [at(x, y, rot), effects(justify=just), ['uuid', Q(uid)]]


def ohms(v):
    m = re.fullmatch(r'([\d.]+)\s*([RkM]?)([\d]*)', v)
    if not m:
        raise WriteError(f'cannot read resistor value {v!r}')
    return float(m[1] + ('.' + m[3] if m[3] else '')) * {'': 1, 'R': 1, 'k': 1e3, 'M': 1e6}[m[2]]


def yageo(v):
    """53.6R -> RC0603FR-0753R6L, the numbering that the house passives use."""
    m = re.fullmatch(r'(\d+)(?:\.(\d+))?([RkM])', v)
    return f'RC0603FR-07{m[1]}{m[3].upper()}{m[2] or ""}L'


def panasonic(v):
    """Second source for the same value: 95.3k -> ERJ-3EKF9532V, 53.6R -> ERJ-3EKF53R6V."""
    r = ohms(v)
    if not 10 <= r <= 1e6:
        return {}
    if r < 100:
        code = f'{r:.1f}'.replace('.', 'R')
    else:
        e = math.floor(math.log10(r) + 1e-9) - 2
        code = f'{round(r / 10 ** e)}{e}'
    return {'MFR2': 'Panasonic', 'MPN2': f'ERJ-3EKF{code}V'}


class Project:
    def __init__(self, plan, form, catalog):
        self.plan, self.form, self.cat = plan, form, catalog
        self.name = form['project']['name']
        self.actions = list(plan.actions)
        self.root_uuid = self.uid('root')
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'symbols.kicad_sym'), encoding='utf-8') as f:
            self.stock = {str(s[1]): s for s in sx.kids(sx.parse(f.read()), 'symbol')}
        self.sheets = OrderedDict()                 # name -> {'uuid', 'file', 'tree', 'ports', 'block'}
        self.global_nets = set(plan.rails) | set(plan.sources) | {'GND', plan.input['name']}
        for i in plan.inst.values():
            if not i.virtual:
                self.global_nets |= {n for p, n in i.nets.items() if p in catalog.lib[i.block].supplies}
        self.uses = Counter(n for i in plan.inst.values() if not i.virtual for n in i.nets.values())
        self.uses += Counter(n for c in plan.connectors for _, n in c['pins'])
        self.changes = []

    def uid(self, *parts):
        return str(uuid.uuid5(NS, '/'.join((self.name,) + parts)))

    # --- block sheets -----------------------------------------------------------------------------------------
    def build(self):
        order = sorted(self.plan.inst.values(), key=lambda i: (0 if i.name == 'INPUT' else 1 if i.name.startswith('REG_') else 2 if i.name == 'MCU' else 3))
        real = [i for i in order if not i.virtual]
        most = 1
        for i in real:
            c = Counter(str(sx.prop(s, 'Reference')).rstrip('?0123456789') for s in sx.kids(self.cat.lib[i.block].tree, 'symbol'))
            most = max([most] + [v for k, v in c.items() if not k.startswith('#')])
        self.ref_step = 100 if most < 100 else 1000
        for k, i in enumerate(real, 1):
            self._block_sheet(i, k)
        self._connector_sheet(len(real) + 1)
        homes = self._class_homes()
        self._power_flags()
        self._net_classes(homes)
        self._root()
        return self

    def _block_sheet(self, inst, index):
        b = self.cat.lib[inst.block]
        tree = b.fresh_tree()
        sid = self.uid('sheet', inst.name)
        lib = sx.kid(tree, 'lib_symbols')
        ports = power_symbols(lib)
        labels, supplies = set(b.labels), set(b.supplies)
        # 1. supplies are global nets in the block: give them the name of the rail
        rename = {p: n for p, n in inst.nets.items() if p in supplies}
        for s in sx.kids(tree, 'symbol'):
            if lib_name(s) in ports and str(sx.prop(s, 'Value')) in rename:
                sx.set_prop(s, 'Value', rename[str(sx.prop(s, 'Value'))])
        # 2. interface labels become sheet pins
        want = OrderedDict((p, n) for p, n in inst.nets.items() if p in labels and not (p in supplies and p in rename)
                           and (n in self.global_nets or self.uses[n] > 1))
        kinds = self._port_kinds(b, want)
        done = set()
        for l in sx.kids(tree, 'label'):
            nm = str(l[1])
            if nm in want and nm not in done:
                done.add(nm)
                a = sx.kid(l, 'at')
                rot = float(a[3]) if len(a) > 3 else 0
                l[:] = label('hierarchical_label', nm, float(a[1]), float(a[2]), rot, sx.val(l, 'uuid'), SHAPE[kinds[nm]])
        if set(want) - done:
            raise WriteError(f'{inst.block}: no local label for {sorted(set(want) - done)}')
        self._shared_miso(tree, inst)
        if inst.vout is not None:
            self._set_vout(tree, inst)
        self._pullups(tree, inst)
        if inst.scale:
            self._set_range(tree, inst)
        self._fit(tree, inst)
        self._annotate(tree, inst.name, sid, index)
        self._finish(tree, inst.name, f'{inst.name} - {inst.block}',
                     b.description if not inst.scale else f'Input range changed to 0-{inst.scale["full"]:.3g} {inst.scale["unit"]} for this board')
        members = [str(sx.val(e, 'uuid')) for e in tree if isinstance(e, list) and e[0] in ('symbol', 'wire', 'junction', 'no_connect', 'netclass_flag', *library.LABELS)]
        # the group links the sheet to its design block, so that KiCad can apply the ready-made layout
        group = ['group', Q(inst.name), ['uuid', Q(self.uid('group', inst.name))], ['lib_id', Q(f'{b.family}:{b.name}')], ['members'] + [Q(m) for m in members]]
        self._insert(tree, [group])
        self.sheets[inst.name] = {'uuid': sid, 'file': f'sheets/{inst.name}.kicad_sch', 'tree': tree, 'ports': want, 'kinds': kinds, 'block': inst.block}

    @staticmethod
    def _port_kinds(b, want):
        out = {}
        for p in want:
            t = {x[3] for x in b.net_of(p).pins}
            drive, sense = t & {'output', 'power_out', 'tri_state', 'open_collector', 'open_emitter'}, t & {'input', 'power_in'}
            out[p] = 'io' if 'bidirectional' in t else 'out' if drive and not sense else 'in' if sense and not drive else 'pas'
        return out

    def changed_refs(self):
        """The changed values with the final reference of each part."""
        ref = {str(sx.val(s, 'uuid')): str(sx.prop(s, 'Reference')) for sh in self.sheets.values() for s in sx.kids(sh['tree'], 'symbol')}
        return [(n, ref[self.uid('item', n, u)], a, b, d) for n, u, a, b, d in self.changes]

    def planned_pins(self):
        """(reference, pin) of every pin on a net that leaves its sheet."""
        out = set()
        for sh in self.sheets.values():
            for n in library.extract_nets(sh['tree']):
                if n.power or n.labels & set(sh['ports']):
                    out |= {(str(sx.prop(p[0], 'Reference')), str(p[1])) for p in n.pins}
        return out

    def _finish(self, tree, name, title, comment):
        """New uuids and title block."""
        for e in self._walk(tree):
            if len(e) == 2 and e[0] == 'uuid':
                e[1] = Q(self.uid('item', name, str(e[1])))
        pr = self.form['project']
        block = ['title_block', ['title', Q(title)]]
        if pr['date']:
            block.append(['date', Q(pr['date'])])
        block += [['rev', Q(pr['revision'])], ['company', Q(pr['company'])], ['comment', '1', Q(pr['title'])]]
        if comment:
            block.append(['comment', '2', Q(comment if len(comment) <= 64 else comment[:61].rsplit(' ', 1)[0] + ' ...')])
        tree[:] = [e for e in tree if not (isinstance(e, list) and e[0] in ('title_block', 'sheet_instances', 'symbol_instances'))]
        i = next(k for k, e in enumerate(tree) if isinstance(e, list) and e[0] == 'paper')
        tree.insert(i + 1, block)

    @staticmethod
    def _walk(e):
        for x in e:
            if isinstance(x, list):
                yield x
                yield from Project._walk(x)

    @staticmethod
    def _insert(tree, items):
        i = next((k for k, e in enumerate(tree) if isinstance(e, list) and e[0] in ('sheet_instances', 'embedded_fonts')), len(tree))
        tree[i:i] = items

    def _annotate(self, tree, name, sid, index):
        ports = power_symbols(sx.kid(tree, 'lib_symbols'))
        path = f'/{self.root_uuid}/{sid}'
        count, open_units = Counter(), {}
        for s in sx.kids(tree, 'symbol'):
            old = str(sx.prop(s, 'Reference'))
            prefix = old.rstrip('?0123456789') or 'U'
            unit = sx.val(s, 'unit', '1')
            group = (lib_name(s), str(sx.prop(s, 'Value')), old if old[-1:].isdigit() else '')
            if prefix.startswith('#') or lib_name(s) in ports:
                prefix = '#FLG' if library.is_flag(s) else '#PWR'
                count[prefix] += 1
                ref = f'{prefix}{index * self.ref_step + count[prefix]:03d}'
            else:
                pack = next((q for q in open_units.get(group, []) if unit not in q[1]), None)
                if pack is None:
                    count[prefix] += 1
                    pack = (f'{prefix}{index * self.ref_step + count[prefix]}', set())
                    open_units.setdefault(group, []).append(pack)
                pack[1].add(unit)
                ref = pack[0]
            sx.set_prop(s, 'Reference', ref)
            s[:] = [e for e in s if not (isinstance(e, list) and e[0] == 'instances')]
            s.append(['instances', ['project', Q(self.name), ['path', Q(path), ['reference', Q(ref)], ['unit', unit]]]])

    # --- value changes ----------------------------------------------------------------------------------------
    @staticmethod
    def _two_pin(nets, tree):
        """{symbol uuid: [net, net]} for every part with exactly two pins."""
        by = defaultdict(list)
        for n in nets:
            for s, *_ in n.pins:
                by[str(sx.val(s, 'uuid'))].append(n)
        sym = {str(sx.val(s, 'uuid')): s for s in sx.kids(tree, 'symbol')}
        return [(sym[u], v) for u, v in by.items() if len(v) == 2 and u in sym]

    def _pullups(self, tree, inst):
        """Exactly one set of pull-ups per I2C bus: fitted on the first block, left out on the others."""
        i2c = inst.entry.get('host', {}).get('i2c')
        if not i2c:
            return
        bus = inst.nets[i2c['scl']][:-4]
        supply = set(inst.entry.get('supply', {}))
        supply |= {inst.nets[s] for s in supply}
        fit, done = bus in inst.fit_pullups, 0
        for s, (a, b) in self._two_pin(library.extract_nets(tree), tree):
            if not str(sx.prop(s, 'Reference')).startswith('R'):
                continue
            names = [n.labels | n.power for n in (a, b)]
            for x, y in (names, names[::-1]):
                if x & {i2c['scl'], i2c['sda']} and y & supply:
                    sx.kid(s, 'dnp')[1] = 'no' if fit else 'yes'
                    done += 1
        if fit and done != 2:
            self.actions.append(f'{inst.name}: This block has no pull-up pair for {bus}. Add 4.7k pull-ups on SCL and SDA.')

    @staticmethod
    def _shared_miso(tree, inst):
        """A MISO pin floats while its chip select is high. Some symbols call it a plain output, which ERC rejects on a bus."""
        h = inst.entry.get('host', {})
        port = h.get('spi', {}).get('miso')
        if not port or 'cs' not in h:
            return
        hit = {(lib_name(p[0]), str(p[1])) for n in library.extract_nets(tree) if port in n.labels for p in n.pins if p[3] == 'output'}
        for d in sx.kids(sx.kid(tree, 'lib_symbols'), 'symbol'):
            for e in Project._walk(d):
                if e[0] == 'pin' and (str(d[1]), str(sx.val(e, 'number'))) in hit:
                    e[1] = 'tri_state'

    def _fit(self, tree, inst):
        """Optional resistors that this tool's way of wiring needs, such as the pull-up on a receiver output that is switched off."""
        for a, b in inst.entry.get('fit', []):
            b = {b, inst.nets.get(b, b)}
            hit = [s for s, (x, y) in self._two_pin(library.extract_nets(tree), tree) if str(sx.prop(s, 'Reference')).startswith('R')
                   and any(a in p.labels and b & (q.labels | q.power) for p, q in ((x, y), (y, x)))]
            if len(hit) != 1:
                raise WriteError(f'{inst.block}: expected one resistor from {a} to {sorted(b)}, found {len(hit)}')
            sx.kid(hit[0], 'dnp')[1] = 'no'

    def open_signals(self):
        """[(sheet, block, [signals])]: block signals with a single part pin that nothing on the board uses."""
        out = []
        for name, sh in self.sheets.items():
            if name in ('MCU', 'CONNECTORS'):
                continue
            free = sorted({l for n in library.extract_nets(sh['tree']) if len(n.pins) == 1 and not n.power and not n.labels & set(sh['ports'])
                           for l in n.labels if l in self.cat.lib[sh['block']].labels})
            if free:
                out.append((name, sh['block'], free))
        return out

    def _set_range(self, tree, inst):
        """Fits the divider resistor for the input range in the form, and says so on the sheet."""
        c, was = inst.scale, inst.entry['scale']['resistor']
        hit = [s for s, (a, b) in self._two_pin(library.extract_nets(tree), tree) if str(sx.prop(s, 'Value')) == was and 'GND' in a.power | b.power]
        if len(hit) != 1:
            raise WriteError(f'{inst.block}: expected one {was} resistor to GND, found {len(hit)}')
        v = c['resistor']
        self._change(inst, hit[0], v, IPN=f'RES-0603-{v}-1%', Manufacturer='Yageo', MPN1=yageo(v), **panasonic(v),
                     Description=f'{v} 1% 0603 - range 0 to {c["full"]:.3g} {c["unit"]}')
        head = next(t for t in sx.kids(tree, 'text') if str(t[1]).startswith(inst.block) and len(t[1]) > len(inst.block))
        a = sx.kid(head, 'at')
        head[1] = Q('BLOCK DEFAULT, not this board: ' + str(head[1]))
        self._insert(tree, [text(f'THIS BOARD: 0 to {c["full"]:.3g} {c["unit"]} in, 0 to {c["out"]:.2f} V out, {v} fitted for {was}, filter {c["filter_hz"]} Hz',
                                 float(a[1]), float(a[2]) + 2.2 * (str(head[1]).count('\n') + 1) + 5.08, str(uuid.uuid5(NS, 'range')), 2, True)])

    def _set_vout(self, tree, inst):
        """Programs the output voltage from the table that is printed on the block itself."""
        from .power import vout_table
        block, reg = self.cat.lib[inst.block], inst.entry['reg']
        table = vout_table(block)
        row = next(r for r in table if r['vout'] == inst.vout)
        fitted = next(r for r in table if r['fitted'])
        parts = self._two_pin(library.extract_nets(tree), tree)
        fb = 'FB' if reg['type'] == 'buck' else 'ADJ'

        name = lambda p: {p, inst.nets.get(p, p)}      # a supply port already carries the name of its rail here

        def between(p, q, kind):
            p, q = name(p), name(q)
            return [s for s, (a, b) in parts if str(sx.prop(s, 'Reference'))[:1] == kind and sx.val(s, 'dnp') != 'yes'
                    and any(p & (x.labels | x.power) and q & (y.labels | y.power) for x, y in ((a, b), (b, a)))]
        for pos, p, q in (('top', reg['out'], fb), ('bottom', fb, 'GND')):
            if fitted[pos] is None:
                continue
            hit = [s for s in between(p, q, 'R') if abs(ohms(str(sx.prop(s, 'Value'))) / ohms(fitted[pos]) - 1) < 1e-6]
            if len(hit) != 1:
                raise WriteError(f'{inst.block}: cannot find the {pos} feedback resistor {fitted[pos]}')
            if row[pos] != fitted[pos]:
                v, s = row[pos], hit[0]
                self._change(inst, s, v, IPN=f'RES-0603-{v}-1%', Manufacturer='Yageo', MPN1=yageo(v), **panasonic(v), Description=f'{v} 1% 0603 - feedback for {inst.vout:g} V')
        if row is fitted:
            return
        for t in sx.kids(tree, 'text'):                # the notes on the sheet must not contradict the parts
            if 'FITTED' in str(t[1]):
                t[1] = Q(str(t[1]).replace('FITTED', 'block default'))
        head = next((t for t in sx.kids(tree, 'text') if str(t[1]).upper().startswith('VOUT') and 'TABLE' in str(t[1]).upper()), None)
        if head:
            a = sx.kid(head, 'at')
            values = ', '.join(f'{k} {row[p]}' for k, p in (('upper', 'top'), ('lower', 'bottom')) if row[p])
            self._insert(tree, [text(f'THIS BOARD: {inst.vout:g} V, {values}' + (f', L {row["l"]}' if row['l'] else ''), float(a[1]), float(a[2]) - 8.89,
                                     str(uuid.uuid5(NS, 'vout')), 2, True)])
        if reg['type'] == 'buck':
            self.actions.append(f'{inst.name}: The output was changed from {fitted["vout"]:g} V to {inst.vout:g} V. Check the compensation parts against the equations on the sheet.')
        if row['l']:
            coil = [s for s in sx.kids(tree, 'symbol') if re.match(r'L[?\d]', str(sx.prop(s, 'Reference')))]
            if len(coil) != 1:
                raise WriteError(f'{inst.block}: expected one inductor, found {len(coil)}')
            if row['l'] != fitted['l']:
                self._change(inst, coil[0], row['l'], IPN='', Manufacturer='', MPN1='TBD', Description=f'{row["l"]} inductor for {inst.vout:g} V, pick the part')
                self.actions.append(f'{inst.name}: Choose an inductor of {row["l"]} for {inst.vout:g} V. The part fitted in the block was {fitted["l"]}.')
        for s in between(reg['out'], 'GND', 'C'):
            rated = re.search(r'(\d+(?:\.\d+)?)\s*V\b', str(sx.prop(s, 'Description')))
            if rated and float(rated[1]) < 1.25 * inst.vout:
                old = str(sx.prop(s, 'Description')).split(' - ')[0]
                pick = next((p for v, p in HOUSE_COUT if v >= 1.25 * inst.vout), None)
                if pick is None or '1210' not in str(sx.prop(s, 'Footprint')):
                    self.actions.append(f'{inst.name}: The output capacitor {old} is not rated for {inst.vout:g} V. Replace it.')
                    continue
                v, ipn, m1, p1, m2, p2, d = pick
                self._change(inst, s, v, IPN=ipn, Manufacturer=m1, MPN1=p1, MFR2=m2, MPN2=p2, Description=d + ' - COUT')
                self.actions.append(f'{inst.name}: An output capacitor was changed from {old} to {d} for its voltage rating. Check the output capacitance and the loop.')
        if reg['type'] == 'buck' and inst.vout > 5.01:
            self.actions.append(f'{inst.name}: The power-good pull-up goes to the {inst.vout:g} V output. Check it against the PG pin rating.')

    def _change(self, inst, s, value, **props):
        self.changes.append((inst.name, str(sx.val(s, 'uuid')), str(sx.prop(s, 'Value')), value, props['Description']))
        sx.set_prop(s, 'Value', value)
        for k in ('MFR2', 'MPN2', 'MFR3', 'MPN3', 'MFR4', 'MPN4', 'Procurement', 'Procurement2', 'Cost'):
            sx.set_prop(s, k, '')              # they belong to the old value
        for k, v in props.items():
            sx.set_prop(s, k, v)

    # --- stock symbols ----------------------------------------------------------------------------------------
    def _stock_symbol(self, lib_id, x, y, ref, value, sid, uid, footprint='', props=(), offset=None):
        d = self.stock[lib_id]
        power = sx.kid(d, 'power') is not None
        dx, dy = offset or ((0, -3.6) if lib_id != 'power:GND' else (0, 3.8))
        s = ['symbol', ['lib_id', Q(lib_id)], at(x, y), ['unit', '1'], ['exclude_from_sim', 'no'], ['in_bom', 'no' if power else 'yes'],
             ['on_board', 'no' if power else 'yes'], ['dnp', 'no'], ['uuid', Q(uid)],
             ['property', Q('Reference'), Q(ref), at(x, y - 2.54), effects(hide=power)],
             ['property', Q('Value'), Q(value), at(x + dx, y + dy), effects(hide=lib_id == 'power:GND')],
             ['property', Q('Footprint'), Q(footprint), at(x, y), effects(hide=True)],
             ['property', Q('Datasheet'), Q(''), at(x, y), effects(hide=True)],
             ['property', Q('Description'), Q(''), at(x, y), effects(hide=True)]]
        s += [['property', Q(k), Q(v), at(x, y), effects(hide=True)] for k, v in props]
        for row in library.lib_pins(['lib_symbols', d])[lib_id]:
            s.append(['pin', Q(row[2]), ['uuid', Q(self.uid('pin', uid, row[2]))]])
        path = f'/{self.root_uuid}' + (f'/{sid}' if sid else '')
        s.append(['instances', ['project', Q(self.name), ['path', Q(path), ['reference', Q(ref)], ['unit', '1']]]])
        return s

    def _new_sheet(self, uid, paper, title, used):
        t = ['kicad_sch', ['version', '20260101'], ['generator', Q('boardgen')], ['generator_version', Q('10.0')], ['uuid', Q(uid)], ['paper', Q(paper)]]
        t.append(['lib_symbols'] + [copy.deepcopy(self.stock[u]) for u in sorted(used)])
        return t

    # --- connectors -------------------------------------------------------------------------------------------
    def _connector_sheet(self, index):
        name, cons = 'CONNECTORS', self.plan.connectors
        if not cons:
            return
        sid = self.uid('sheet', name)
        items, used, want, pwr = [], {'power:GND'}, OrderedDict(), [0]
        step = index * self.ref_step
        x, y, col = 76.2, 30.48, 0
        bottom = 277.0

        def port(net, px, py, uid):
            pwr[0] += 1
            lib = 'power:GND' if net == 'GND' else 'power:+3V3'
            used.add(lib)
            items.append(self._stock_symbol(lib, px, py, f'#PWR{step + pwr[0]:03d}', net, sid, uid))
        for k, c in enumerate(cons, 1):
            n = len(c['pins'])
            screw = c['style'] == 'terminal' and 2 <= n <= 16
            lib = f'Connector:Screw_Terminal_01x{n:02d}' if screw else f'Connector_Generic:Conn_01x{n:02d}'
            foot = (f'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-{n}-5.08_1x{n:02d}_P5.08mm_Horizontal' if screw
                    else f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical')
            used.add(lib)
            pins = library.lib_pins(['lib_symbols', self.stock[lib]])[lib]
            top = max(p[6] for p in pins)
            size = G * (n + 6)
            if y + size > bottom:
                y, col = 30.48, col + 1
                x += 116.84
            cy = round((y + 7.62 + top) / 1.27) * 1.27
            uid = self.uid('conn', str(k), c['name'])
            items.append(text(c['title'], x - 45.72, y - 1.27, self.uid('ctext', str(k)), 1.8, True))
            items.append(self._stock_symbol(lib, x, cy, f'J{step + k}', c['title'], sid, uid, foot,
                                            [('Manufacturer', ''), ('MPN1', 'TBD')], offset=(0, n * G / 2 + 2.6)))
            sym = items[-1]
            sx.kids(sym, 'property')[0][3] = at(x, cy - top - 2.54)
            sx.kids(sym, 'property')[1][-1] = effects(hide=True)
            for (pin, (title, net)) in zip(sorted(pins, key=lambda p: int(p[2])), c['pins']):
                px, py = x + pin[5], cy - pin[6]
                w = self.uid('cw', str(k), pin[2])
                lx = px - 5.08
                if net in self.global_nets:
                    # supply ports sit on alternating columns, so that their names stay readable
                    lx = px - (5.08 if net == 'GND' else 12.7)
                    port(net, lx, py, self.uid('cp', str(k), pin[2]))
                else:
                    items.append(label('hierarchical_label' if net not in want else 'label', net, lx, py, 180, self.uid('cl', str(k), pin[2]),
                                       'passive' if net not in want else None))
                    want.setdefault(net, net)
                items.append(wire((lx, py), (px, py), w))
                if title != net:
                    items.append(text(title, x + 5.08, py - 0.8, self.uid('ct', str(k), pin[2])))
            y += size + 2 * G
        paper = 'A3' if col < 3 else 'A2' if col < 4 else 'A1' if col < 6 else 'A0'
        tree = self._new_sheet(self.uid('file', name), paper, name, used)
        tree += items
        self._finish_new(tree, 'Board connectors')
        self.sheets[name] = {'uuid': sid, 'file': f'sheets/{name}.kicad_sch', 'tree': tree, 'ports': want, 'kinds': {n: 'pas' for n in want}, 'block': 'Board connectors'}
        self.actions.append('CONNECTORS: The connectors are generic screw terminals and pin headers without a part number. Choose the real parts.')

    def _finish_new(self, tree, title):
        saved = {id(e): e[1] for e in self._walk(tree) if len(e) == 2 and e[0] == 'uuid'}
        self._finish(tree, title, title, '')
        for e in self._walk(tree):                      # these uuids are already unique
            if id(e) in saved:
                e[1] = saved[id(e)]

    # --- power flags ------------------------------------------------------------------------------------------
    def _power_flags(self):
        """KiCad wants every supply net to have exactly one driver. Extra flags inside the blocks are removed."""
        state = defaultdict(lambda: {'real': 0, 'flags': [], 'need': False})
        for name, sh in self.sheets.items():
            for n, k in self._net_keys(name, sh):
                st = state[k]
                st['real'] += sum(1 for p in n.pins if p[3] == 'power_out')
                st['need'] |= any(p[3] == 'power_in' for p in n.pins)
                st['flags'] += [(name, f) for f in n.flags]
        self.flag_on_root = []
        for k, st in sorted(state.items(), key=lambda kv: str(kv[0])):
            keep = 0 if st['real'] or k in self.global_nets else 1
            for name, f in st['flags'][keep:]:
                self._remove_flag(self.sheets[name]['tree'], f)
            if k in self.global_nets and not st['real']:
                self.flag_on_root.append(k)
            elif not st['real'] and not st['flags'] and st['need']:
                # fed through a ferrite, a link or a plug: mark it on the label
                self._add_flag(k)

    def _net_keys(self, name, sh):
        """(net, key): the board net a sheet net belongs to, or (sheet, index) when it stays inside the sheet."""
        for i, n in enumerate(library.extract_nets(sh['tree'])):
            up = sorted({str(sh['ports'][l]) for l in n.labels if l in sh['ports']} | n.power)
            yield n, (up[0] if up else (name, i, tuple(sorted(n.labels))))

    def _add_flag(self, k):
        if isinstance(k, tuple):
            name, _, labels = k
        else:
            name, labels = next((s, (l,)) for s, sh in self.sheets.items() for l, n in sh['ports'].items() if n == k)
        if not labels:
            self.actions.append(f'{name}: a supply pin on an unnamed net has no source.')
            return
        sh = self.sheets[name]
        l = next(e for e in sh['tree'] if isinstance(e, list) and e[0] in library.LABELS and str(e[1]) == labels[0])
        a = sx.kid(l, 'at')
        lib = sx.kid(sh['tree'], 'lib_symbols')
        if not any(str(s[1]) == 'power:PWR_FLAG' for s in sx.kids(lib, 'symbol')):
            lib.append(copy.deepcopy(self.stock['power:PWR_FLAG']))
        sh['nflag'] = sh.get('nflag', 0) + 1
        ref = f'#FLG{(list(self.sheets).index(name) + 1) * self.ref_step + 90 + sh["nflag"]:03d}'
        f = self._stock_symbol('power:PWR_FLAG', float(a[1]), float(a[2]), ref, 'PWR_FLAG', sh['uuid'], self.uid('flag', name, labels[0]))
        self._insert(sh['tree'], [f])

    @staticmethod
    def _remove_flag(tree, flag):
        fid = sx.val(flag, 'uuid')
        sym = next(s for s in sx.kids(tree, 'symbol') if sx.val(s, 'uuid') == fid)
        a = sx.kid(sym, 'at')
        tree.remove(sym)
        p = key(a[1], a[2])
        pins = library.lib_pins(sx.kid(tree, 'lib_symbols'))
        ports = power_symbols(sx.kid(tree, 'lib_symbols'))
        while True:                                     # remove the stub that led to the flag
            wires = [w for w in sx.kids(tree, 'wire') if p in [key(q[1], q[2]) for q in sx.kids(sx.kid(w, 'pts'), 'xy')]]
            syms = []
            for s in sx.kids(tree, 'symbol'):
                if any(library.pin_position(s, r[5], r[6]) == p for r in pins.get(lib_name(s), ())):
                    syms.append(s)
            labs = [l for k in library.LABELS for l in sx.kids(tree, k) if key(*sx.kid(l, 'at')[1:3]) == p]
            other = [w for w in sx.kids(tree, 'wire') if w not in wires and any(
                library._on_segment(p, key(*u[1:3]), key(*v[1:3])) for u, v in zip(sx.kids(sx.kid(w, 'pts'), 'xy'), sx.kids(sx.kid(w, 'pts'), 'xy')[1:]))]
            if other or len(wires) > 1 or any(lib_name(s) not in ports for s in syms):
                return
            for l in labs:
                same = [m for k in library.LABELS for m in sx.kids(tree, k) if m[1] == l[1] and m is not l]
                if not same:
                    return
                if l[0] == 'hierarchical_label':        # keep the sheet pin: move it to another place of the same net
                    m = same[0]
                    b = sx.kid(m, 'at')
                    m[:] = label('hierarchical_label', str(l[1]), float(b[1]), float(b[2]), float(b[3]) if len(b) > 3 else 0, sx.val(m, 'uuid'), sx.val(l, 'shape'))
                tree.remove(l)
            for s in syms:
                tree.remove(s)
            if not wires:
                return
            w = wires[0]
            pts = [key(q[1], q[2]) for q in sx.kids(sx.kid(w, 'pts'), 'xy')]
            tree.remove(w)
            p = pts[-1] if pts[0] == p else pts[0]

    # --- net classes ------------------------------------------------------------------------------------------
    def _class_homes(self):
        """[(sheet, directive label, sheet net, board net)] for the net classes that the design blocks bring along."""
        out = []
        for name, sh in self.sheets.items():
            spots = {}
            for n, k in self._net_keys(name, sh):
                for x, y in netclass_rules.points(sh['tree'], n):
                    spots[key(x, y)] = (n, k)
            for f in sx.kids(sh['tree'], 'netclass_flag'):
                spot = spots.get(key(*sx.kid(f, 'at')[1:3]))
                if not spot:
                    raise WriteError(f'{name}: the net class {sx.prop(f, "Netclass")} is not on a net')
                out.append((name, f, *spot))
        return out

    def _net_classes(self, homes):
        """A supply of the board gets one class with its real load, on the root sheet. All other classes stay in the blocks."""
        rows = defaultdict(lambda: defaultdict(set))
        for name, f, n, k in homes:
            tree, cls = self.sheets[name]['tree'], str(sx.prop(f, 'Netclass'))
            if k in self.global_nets and netclasses.parse(cls)['stage'] == 'PWR' and k != 'GND':
                tree.remove(f)
                continue
            here = {str(sx.val(p[0], 'uuid')): p for p in n.pins}
            now = next(m for m in library.extract_nets(tree) if any(str(sx.val(p[0], 'uuid')) in here and p[1] == here[str(sx.val(p[0], 'uuid'))][1] for p in m.pins))
            spots = netclass_rules.points(tree, now)
            if key(*sx.kid(f, 'at')[1:3]) not in {key(*p) for p in spots}:   # its wire stub went away with a supply flag
                sx.kid(f, 'at')[1:3] = [num(v) for v in min(spots)]
            rows[name][cls].add(min(now.power or now.labels or {netclass_rules.unnamed(now)}))
        for name, sh in self.sheets.items():
            for t in sx.kids(sh['tree'], 'text'):
                if str(t[1]).startswith('NET CLASSES'):
                    t[1] = Q(netclass_rules.table(rows[name], 'Supply rails have their class on the root sheet.'))
        self.rail_class = {n: netclasses.rail(a) for n, a in self._rail_amps().items()}
        self.rail_class['GND'] = 'PWR_GND'
        self.classes = set(self.rail_class.values()) | {c for r in rows.values() for c in r}

    def _rail_amps(self):
        """The load of every supply net: the rails from the power tree, the input nets from the current at the lowest input voltage."""
        vin = self.plan.input
        total = max(vin['amps'] * vin['vnom'] / vin['vmin'], vin.get('imax_a') or 0)
        return {n: self.plan.rails[n]['load'] if n in self.plan.rails else total for n in self.global_nets if n != 'GND'}

    # --- root sheet -------------------------------------------------------------------------------------------
    def _root(self):
        boxes = []
        for name, sh in self.sheets.items():
            left, right = [], []
            for p, net in sh['ports'].items():
                field = name != 'MCU' and name != 'CONNECTORS' and any(net == n for c in self.plan.connectors for _, n in c['pins']) and net not in self.global_nets
                (right if field or sh['kinds'][p] == 'out' and name != 'MCU' else left).append((p, net))
            if name in ('MCU', 'CONNECTORS') and len(left) > 8:
                left.sort(key=lambda t: (t[1] not in self.global_nets, ))
                half = (len(left) + 1) // 2
                left, right = left[:half], left[half:]
            rows = max(len(left), len(right), 2)
            lw = lambda ps, i: max([len(t[i]) for t in ps] + [0]) * 1.2
            w = max(30.48, G * math.ceil((lw(left, 0) + lw(right, 0) + 10) / G), G * math.ceil((max(len(name), len(sh['block'])) * 1.35 + 2) / G))
            boxes.append({'name': name, 'left': left, 'right': right, 'w': w, 'h': G * (rows + 1),
                          'ml': G * math.ceil((lw(left, 1) + 9) / G), 'mr': G * math.ceil((lw(right, 1) + 9) / G)})
        legend = [n for n in sorted(self.global_nets) if n != 'GND'] + ['GND']
        lh = G * (3 * len(legend) + 4)
        for paper, (pw, ph) in PAPER.items():
            place, ok, cols = {}, True, [[25.4, 33.02 + lh, []]]
            for b in boxes:                              # columns from left to right, clear of the title block
                x, y, col = cols[-1]
                full = max(c['ml'] for c in col + [b]) + max(c['w'] + c['mr'] for c in col + [b])
                floor = lambda at_x, f: ph - (45 if at_x + f > pw - 125 else 15) - 7.62
                if y + b['h'] > floor(x, full):
                    x += max(max([c['ml'] for c in col] + [0]) + max([c['w'] + c['mr'] for c in col] + [0]) + 5.08, 45.72)
                    y, col, full = 33.02, [], b['ml'] + b['w'] + b['mr']
                    cols.append([x, y, col])
                if x + full > pw - 12 or y + b['h'] > floor(x, full):
                    ok = False
                    break
                col.append(b)
                b['y'] = y
                cols[-1][1] = y + b['h'] + 12.7
            for x, _, col in cols:
                for b in col:
                    place[b['name']] = (x + max(c['ml'] for c in col), b['y'])
            if ok:
                break
        else:
            raise WriteError('the root sheet does not fit on A0')
        grid = lambda v: round(round(v / 1.27) * 1.27, 4)
        items, used = [], {'power:GND', 'power:+3V3'}
        pr = self.form['project']
        items.append(text(f'{pr["title"]}  -  generated from requirements.json', 20.32, 15.24, self.uid('rt'), 3, True))
        items.append(text('Supply rails', 20.32, 25.4, self.uid('rl'), 2, True))
        ly = 38.1
        for k, n in enumerate(legend, 1):
            uid = self.uid('rail', n)
            lib = 'power:GND' if n == 'GND' else 'power:+3V3'
            items.append(self._stock_symbol(lib, 27.94, ly, f'#PWR{k:03d}', n, None, uid))
            end = 40.64
            if n in self.flag_on_root:
                used.add('power:PWR_FLAG')
                items.append(self._stock_symbol('power:PWR_FLAG', 35.56, ly, f'#FLG{k:03d}', 'PWR_FLAG', None, self.uid('rflag', n)))
                sx.kids(items[-1], 'property')[1][-1] = effects(hide=True)
                items.append(wire((27.94, ly), (35.56, ly), self.uid('rw1', n)))
                items.append(wire((35.56, ly), (end, ly), self.uid('rw2', n)))
            else:
                items.append(wire((27.94, ly), (end, ly), self.uid('rw1', n)))
            items.append(label('label', n, end, ly, 0, self.uid('rlabel', n)))
            items.append(netclass_rules.flag(self.rail_class[n], end, ly, 0, self.uid('rclass', n)))
            items.append(text(self.rail_class[n], 60.96, ly - 1.27, self.uid('rcname', n)))
            ly += 7.62
        for page, b in enumerate(boxes, 2):
            name, sh = b['name'], self.sheets[b['name']]
            bx, by = (grid(v) for v in place[name])
            s = ['sheet', ['at', num(bx), num(by)], ['size', num(b['w']), num(b['h'])], ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'],
                 ['dnp', 'no'], ['stroke', ['width', '0.1524'], ['type', 'solid']], ['fill', ['color', '255', '255', '225', '1']], ['uuid', Q(sh['uuid'])],
                 ['property', Q('Sheetname'), Q(name), at(bx, by - 0.7), effects(1.6, 'left bottom', True)],
                 ['property', Q('Sheetfile'), Q(sh['file']), at(bx, by + b['h'] + 0.6), effects(1.0, 'left top', hide=True)],
                 ['property', Q('Block'), Q(sh['block']), at(bx, by + b['h'] + 0.6), effects(1.0, 'left top')]]
            for side, ps in (('l', b['left']), ('r', b['right'])):
                for k, (p, net) in enumerate(ps, 1):
                    py = round(by + G * k, 4)
                    px, ex, rot = (bx, bx - 5.08, 180) if side == 'l' else (round(bx + b['w'], 4), round(bx + b['w'] + 5.08, 4), 0)
                    s.append(['pin', Q(p), SHAPE[sh['kinds'][p]], at(px, py, rot), ['uuid', Q(self.uid('sp', name, p))],
                              effects(justify='left' if side == 'l' else 'right')])
                    items.append(wire((px, py), (ex, py), self.uid('sw', name, p)))
                    items.append(label('label', net, ex, py, rot, self.uid('sl', name, p)))
            s.append(['instances', ['project', Q(self.name), ['path', Q(f'/{self.root_uuid}'), ['page', Q(str(page))]]]])
            items.append(s)
        tree = self._new_sheet(self.root_uuid, paper, 'root', used)
        tree += items
        self._finish_new(tree, pr['title'])
        tree.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
        self.root = tree

    # --- files ------------------------------------------------------------------------------------------------
    def files(self):
        out = OrderedDict()
        out[f'{self.name}.kicad_pro'] = json.dumps(self._pro(), indent=2, sort_keys=True) + '\n'
        out[f'{self.name}.kicad_sch'] = sx.dump(self.root) + '\n'
        for sh in self.sheets.values():
            out[sh['file']] = sx.dump(sh['tree']) + '\n'
        out['bom.csv'] = self._bom()
        out['requirements.json'] = json.dumps(self.form, indent=2, ensure_ascii=False) + '\n'
        return out

    def _pro(self):
        pro = {'erc': {'rule_severities': {'isolated_pin_label': 'ignore'}, 'meta': {'version': 0}},
               'meta': {'filename': f'{self.name}.kicad_pro', 'version': 3},
               'schematic': {'legacy_lib_dir': '', 'legacy_lib_list': []},
               'sheets': [[self.root_uuid, 'Root']] + [[s['uuid'], n] for n, s in self.sheets.items()], 'text_variables': {}}
        return netclasses.add_to_project(pro, self.classes)

    def _bom(self):
        rows = OrderedDict()
        for name, sh in self.sheets.items():
            ports = power_symbols(sx.kid(sh['tree'], 'lib_symbols'))
            for s in sx.kids(sh['tree'], 'symbol'):
                if lib_name(s) in ports or sx.val(s, 'in_bom') == 'no' or sx.val(s, 'dnp') == 'yes':
                    continue
                g = lambda k: str(sx.prop(s, k))
                rows.setdefault((g('Value'), g('Footprint'), g('Manufacturer'), g('MPN1'), g('MFR2'), g('MPN2'), g('IPN')), set()).add(g('Reference'))
        f = io.StringIO()
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['References', 'Qty', 'Value', 'Footprint', 'Manufacturer', 'MPN1', 'MFR2', 'MPN2', 'IPN'])
        nat = lambda r: (re.sub(r'\d+', '', r), int(re.sub(r'\D', '', r) or 0))
        for k, refs in sorted(rows.items(), key=lambda kv: nat(min(kv[1], key=nat))):
            w.writerow([' '.join(sorted(refs, key=nat)), len(refs), *k])
        return f.getvalue()
