"""Independent check of the written project: reads the files back and compares every connection with the plan."""
from collections import Counter, defaultdict

from . import library
from .library import lib_name, power_symbols

sx = library.sx
MARK = '\0'


class _Union(dict):
    def find(self, a):
        self.setdefault(a, a)
        while self[a] != a:
            self[a] = self[self[a]]
            a = self[a]
        return a

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self[max(a, b, key=repr)] = min(a, b, key=repr)


def _partition(tree, rename=None):
    """Connections between the real pins of a sheet, independent of names, uuids and references.

    rename: {supply: rail}. Two supplies of a block that are fed from the same rail become one net.
    """
    ports = power_symbols(sx.kid(tree, 'lib_symbols'))
    order = {id(s): k for k, s in enumerate(s for s in sx.kids(tree, 'symbol') if lib_name(s) not in ports)}
    out = defaultdict(set)
    for k, n in enumerate(library.extract_nets(tree)):
        rails = sorted((rename or {}).get(x, x) for x in n.power)
        out[rails[0] if rails else k] |= {(order[id(p[0])], str(p[1])) for p in n.pins}
    return {frozenset(v) for v in out.values() if v}


def verify(files, project, plan, catalog, flat_out=None):
    """files: {name: text}. Returns {'errors': [...], 'notes': [...], 'stats': {...}}."""
    err, notes, u = [], [], _Union()
    root = sx.parse(files[f'{project.name}.kicad_sch'])
    trees, sheet_of = {}, {}
    for s in sx.kids(root, 'sheet'):
        name, file = str(sx.prop(s, 'Sheetname')), str(sx.prop(s, 'Sheetfile'))
        if file not in files:
            err.append(f'{name}: the sheet file {file} is missing')
            continue
        trees[name] = sx.parse(files[file])
        for p in sx.kids(s, 'pin'):
            # a sheet pin takes part in the connections of the root sheet as a label with a private name
            a = sx.kid(p, 'at')
            sheet_of[MARK + name + MARK + str(p[1])] = (name, str(p[1]))
            root.append(['label', sx.Q(MARK + name + MARK + str(p[1])), ['at', a[1], a[2], '0'], ['uuid', sx.Q('')]])
    nets, refs, by_ref = {}, Counter(), {}
    for sheet, tree in [('', root)] + list(trees.items()):
        hier = {str(l[1]) for l in sx.kids(tree, 'hierarchical_label')}
        ports = power_symbols(sx.kid(tree, 'lib_symbols'))
        for s in sx.kids(tree, 'symbol'):
            ref = str(sx.prop(s, 'Reference'))
            refs[(ref, sx.val(s, 'unit', '1'))] += 1
            if ref.endswith('?'):
                err.append(f'{sheet}: {ref} is not annotated')
            if lib_name(s) not in ports:
                by_ref[ref] = sheet
        for i, n in enumerate(library.extract_nets(tree)):
            k = ('net', sheet, i)
            nets[k] = (sheet, n)
            u.find(k)
            for g in n.power:
                u.join(k, ('global', g))
            for l in n.labels:
                if l in sheet_of:
                    u.join(k, ('port',) + sheet_of[l])
                elif l in hier:
                    u.join(k, ('port', sheet, l))
    err += [f'{r} unit {q} is used {n} times' for (r, q), n in sorted(refs.items()) if n > 1]
    # 1. every planned connection is there, and nets with different names are not joined
    where = defaultdict(set)
    for i in plan.inst.values():
        if i.virtual:
            continue
        for port, net in i.nets.items():
            hit = [k for k, (s, n) in nets.items() if s == i.name and (port in n.labels or port in n.power or net in n.power and port in catalog.lib[i.block].supplies)]
            if not hit:
                err.append(f'{i.name}: port {port} is missing on the sheet')
            where[net] |= {u.find(k) for k in hit}
    pins = 0
    for c in plan.connectors:
        pins += len(c['pins'])
    want = Counter((c['title'], str(k), n) for c in plan.connectors for k, (_, n) in enumerate(c['pins'], 1))
    got = Counter()
    for k, (s, n) in nets.items():
        if s != 'CONNECTORS':
            continue
        for sym, num, *_ in n.pins:
            names = n.power or n.labels
            for net in sorted(names)[:1]:
                got[(str(sx.prop(sym, 'Value')), str(num), net)] += 1
                where[net].add(u.find(k))
    if want != got:
        err += [f'connector pin differs from the plan: {x}' for x in sorted((want - got) + (got - want))]
    for net, ks in sorted(where.items()):
        if len(ks) > 1:
            err.append(f'net {net} is split into {len(ks)} parts')
    owner = defaultdict(set)
    for net, ks in where.items():
        for k in ks:
            owner[k].add(net)
    err += [f'nets {", ".join(sorted(n))} are shorted together' for n in owner.values() if len(n) > 1]
    # 2. the circuit inside every block is unchanged
    for i in plan.inst.values():
        if i.virtual or i.name not in trees:
            continue
        a, b = _partition(catalog.lib[i.block].tree, i.nets), _partition(trees[i.name])
        if a != b:
            err.append(f'{i.name}: the connections inside {i.block} changed ({len(a ^ b)} nets differ)')
    # 3. drivers
    flat = defaultdict(list)
    flags = Counter()
    for k, (s, n) in nets.items():
        flat[u.find(k)] += [(s, p) for p in n.pins]
        flags[u.find(k)] += len(n.flags)
    names = {k: sorted(v)[0] for k, v in owner.items()}
    if flat_out is not None:                        # for the tests, which compare it with KiCad's netlist
        flat_out.update((k, {(str(sx.prop(p[0], 'Reference')), str(p[1])) for _, p in v}) for k, v in flat.items())
    for k, ps in flat.items():
        t = Counter(p[3] for _, p in ps)
        label = names.get(k) or ' '.join(sorted({f'{sx.prop(p[0], "Reference")}.{p[1]}' for _, p in ps})[:3])
        drivers = t['power_out'] + flags[k]
        if t['power_in'] and not drivers:
            err.append(f'{label}: a supply pin has no source')
        if t['output'] > 1:
            err.append(f'{label}: {t["output"]} outputs drive the same net')
        if t['output'] and t['power_out']:
            err.append(f'{label}: an output drives a supply net')
        if flags[k] and drivers > 1:
            err.append(f'{label}: {drivers} power sources or flags on one net')
    return {'errors': err, 'notes': notes, 'stats': {'sheets': len(trees), 'parts': len(by_ref), 'nets': sum(1 for v in flat.values() if len(v) > 1),
                                                     'connections': sum(len(i.nets) for i in plan.inst.values() if not i.virtual) + pins}}
