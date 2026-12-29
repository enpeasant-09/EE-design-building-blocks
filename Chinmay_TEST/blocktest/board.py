"""The test file of a board: finds the design blocks on it and moves their tests to the nets of the board."""
import json
import os
import re
from collections import Counter, OrderedDict, defaultdict

from . import FORMAT, block as blocks, files, library, sexpr as sx
from .derive import Derive, Model, name_voltage, resolve, show, sig, slug
from .network import Network, is_ground, ohms

GIVEN = 'Given by the user'
STATES = ('bare-board', 'unpowered', 'powered', 'running')


class Instance:
    """One design block on the board."""

    def __init__(self, name, blk, sheet, members, offset=None):
        self.name, self.block, self.sheet, self.members, self.offset = name, blk, sheet, members, offset
        self.net = Network.of_block(blk)
        self.parts = {}                     # block part key -> board part key
        self.nets = {}                      # block net name -> board net name
        self.review, self.doc, self.moved, self.changed = [], None, [], []

    def rename(self, name):
        return self.nets.get(name)


# --- finding the blocks ----------------------------------------------------------------------------------------
def _symbols(tree):
    ports = library.power_symbols(sx.kid(tree, 'lib_symbols'))
    for s in sx.kids(tree, 'symbol'):
        lib = library.lib_name(s)
        if lib not in ports:
            at = sx.kid(s, 'at')
            yield str(sx.val(s, 'uuid')), lib, (float(at[1]), float(at[2])), str(sx.prop(s, 'Value'))


def _lib(name):
    return name.split(':')[-1]


def find(board, lib):
    """Design blocks on a board with their parts: groups that KiCad or the board generator wrote, then notes that start
    with the name of a block. Returns (instances, unknown groups, names in notes without any part)."""
    found, unknown, empty, taken = [], [], [], set()
    for sheet, tree, _ in board.sheets:
        for g in sx.kids(tree, 'group'):
            lib_id = str(sx.val(g, 'lib_id') or '')
            if not lib_id:
                continue
            if _lib(lib_id) not in lib.blocks:
                unknown.append((sheet, lib_id))
                continue
            inst = Instance('', lib[_lib(lib_id)], sheet, {str(m) for m in (sx.kid(g, 'members') or [])[1:]})
            (found if _match(board, inst, taken) else empty).append(inst)
    for sheet, tree, _ in board.sheets:
        done = {(i.block.name, i.offset) for i in found if i.sheet == sheet}
        for t in sx.kids(tree, 'text'):
            m = re.match(r'[A-Za-z0-9_]+', str(t[1]))
            if not m or m[0] not in lib.blocks:
                continue
            own = [x for x in sx.kids(lib[m[0]].tree, 'text') if str(x[1]).startswith(m[0])]
            own = next((x for x in own if str(x[1]) == str(t[1])), own[0] if own else None)
            if own is None:
                continue
            a, b = sx.kid(t, 'at'), sx.kid(own, 'at')
            offset = (round(float(a[1]) - float(b[1]), 2), round(float(a[2]) - float(b[2]), 2))
            if (m[0], offset) in done:
                continue
            done.add((m[0], offset))
            inst = Instance('', lib[m[0]], sheet, None, offset)
            if _match(board, inst, taken):
                found.append(inst)
            elif not any(i.sheet == sheet and i.block.name == m[0] for i in found):
                empty.append(inst)
    order = {s: i for i, (s, *_) in enumerate(board.sheets)}
    found.sort(key=lambda i: order[i.sheet])
    count, used = Counter(i.sheet for i in found), set()
    for inst in found:
        leaf = inst.sheet.replace('/', '.')
        base = re.sub(r'[^A-Za-z0-9_.+-]+', '_', leaf if inst.sheet and count[inst.sheet] == 1 else f'{leaf}.{inst.block.name}' if inst.sheet else inst.block.name)
        inst.name, i = base, 2
        while inst.name in used:
            inst.name, i = f'{base}-{i}', i + 1
        used.add(inst.name)
    return found, unknown, empty


def _match(board, inst, taken):
    """Joins the parts of a block to the parts on the board, first by position, then by what is left."""
    tree, keys = next((t, k) for s, t, k in board.sheets if s == inst.sheet)
    here = [s for s in _symbols(tree) if (inst.members is None or s[0] in inst.members) and s[0] not in taken]
    there = list(_symbols(inst.block.tree))
    if inst.offset is None:
        votes = Counter()
        for _, lib, (x, y), _v in there:
            for _, l2, (x2, y2), _v2 in here:
                if _lib(lib) == _lib(l2):
                    votes[(round(x2 - x, 2), round(y2 - y, 2))] += 1
        inst.offset = votes.most_common(1)[0][0] if votes else (0, 0)
    dx, dy = inst.offset
    at = {(round(x, 1), round(y, 1), _lib(lib)): u for u, lib, (x, y), _ in here}
    local = inst.net.sheets[0][2]
    left, pairs = [], {}
    for u, lib, (x, y), value in there:
        b = at.get((round(x + dx, 1), round(y + dy, 1), _lib(lib)))
        if b and b not in pairs.values():
            pairs[u] = b
        else:
            left.append((u, lib, value))
    free = [s for s in here if s[0] not in pairs.values()]
    if inst.members is not None:            # parts that were moved by hand inside the group
        for u, lib, value in left:
            same = [s for s in free if _lib(s[1]) == _lib(lib)]
            exact = [s for s in same if s[3] == value]
            alike = sum(1 for _, l, v in left if _lib(l) == _lib(lib) and v == value)
            pick = exact[0] if len(exact) == 1 and alike == 1 else same[0] if len(same) == 1 and sum(1 for _, l, _v in left if _lib(l) == _lib(lib)) == 1 else None
            if pick:
                pairs[u] = pick[0]
                free.remove(pick)
    taken |= set(pairs.values())
    for a, b in pairs.items():
        if a in local and b in keys:
            inst.parts[local[a]] = keys[b]
    total = len(there)
    if len(pairs) < total:
        gone = sorted({inst.net.label(local[u]) for u, *_ in there if u not in pairs and u in local})
        inst.review.append(f'{total - len(pairs)} of {total} parts of the block were not found on the sheet: {", ".join(gone[:6])}{" ..." if len(gone) > 6 else ""}')
    return bool(pairs)


def _nets(board, inst):
    votes = defaultdict(Counter)
    for a, b in inst.parts.items():
        p, q = inst.net.parts[a], board.parts[b]
        for num, (net, *_r) in p.pins.items():
            if num in q.pins:
                votes[net][q.pins[num][0]] += 1
    for i, c in votes.items():
        inst.nets[inst.net.nets[i].name] = board.nets[c.most_common(1)[0][0]].name
        if len(c) > 1:
            names = sorted(board.nets[x].name for x in c)
            inst.review.append(f'the net {inst.net.nets[i].name} of the block is split on the board: {", ".join(names[:4])}')
    for i, n in inst.net.nets.items():      # a net can have more than one name in the block
        for a in n.names:
            if n.name in inst.nets:
                inst.nets.setdefault(a, inst.nets[n.name])


def _same(a, b):
    x, y = ohms(a), ohms(b)
    return a.split() == b.split() or x is not None and x == y or a.strip().split()[:1] == b.strip().split()[:1]


def _changes(board, inst):
    diff = []
    for a, b in inst.parts.items():
        p, q = inst.net.parts[a], board.parts[b]
        if p.fitted != q.fitted:
            diff.append(f'{q.ref} ({q.value}) is {"fitted" if q.fitted else "not fitted"}')
        elif not _same(p.value, q.value):
            diff.append(f'{q.ref} is {q.value}, the block has {p.value}')
    if diff:
        inst.review.append('changed parts: ' + ', '.join(sorted(diff)[:8]) + (' ...' if len(diff) > 8 else ''))
    return diff


# --- the supplies ----------------------------------------------------------------------------------------------
def _model(board, insts, given, plan, points):
    """One model for the whole board from the models of its blocks."""
    regs, levels, skip = [], OrderedDict(), []
    need, made = defaultdict(list), OrderedDict()
    for inst in insts:
        if not inst.doc:
            continue
        m = Model(inst.doc['model'])
        for r in m.regulators:
            new = OrderedDict((k, inst.rename(v) if k in ('in', 'out', 'feedback', 'reference') else v) for k, v in r.items())
            if all(new.get(k) for k in ('out',)) and (new.get('feedback') or 'feedback' not in r):
                regs.append(new)
        for n, l in m.levels.items():
            if inst.rename(n):
                levels.setdefault(inst.rename(n), OrderedDict(l, basis=f'{inst.name}: {l.get("basis", "level set by the IC")}'))
        skip += [inst.rename(n) for n in m.skip if inst.rename(n)]
        for n, s in m.supplies.items():
            to = inst.rename(n)
            if not to:
                continue
            if s.get('source') == 'block':
                e = OrderedDict(s)
                if e.get('reference'):
                    e['reference'] = inst.rename(e['reference']) or 'GND'
                if 'nom' in e or to not in made:
                    made[to] = (inst, e)
            else:
                need[to].append((inst, s))
    outs = {r['out'] for r in regs}
    supplies = OrderedDict()
    for n in sorted(set(need) | set(made) | outs | set(given)):
        if board.net(n) is None:
            points.append(f'"{n}" is not a net of the board')
            continue
        if is_ground(n):
            continue
        asks = need.get(n, [])
        lo, hi = max([s['min'] for _, s in asks if 'min' in s], default=None), min([s['max'] for _, s in asks if 'max' in s], default=None)
        ref = next((i.rename(s['reference']) for i, s in asks if s.get('reference')), None)
        if n in given:
            e = OrderedDict(given[n])
        elif n in outs:
            e = OrderedDict(source='block')
        elif n in made:
            inst, s = made[n]
            e = OrderedDict(s, source='block')
            if s.get('basis'):
                e['basis'] = f'{inst.name}: {s["basis"]}'
        else:
            v, why = (plan or {}).get(n), 'From the plan of the board generator'
            if v:
                e = OrderedDict([('min', v[0]), ('nom', v[1]), ('max', v[2]), ('source', 'bench'), ('basis', why + '.')])
            else:
                named = name_voltage(n)
                noms = Counter(s['nom'] for _, s in asks if 'nom' in s)
                if named:
                    v, why = named, 'Voltage from the name of the net'
                elif len(noms) == 1 and asks:
                    v, why = next(iter(noms)), 'All blocks on this net are written for this voltage'
                if v and (lo is None or v >= lo * 0.999) and (hi is None or v <= hi * 1.001):
                    e = OrderedDict([('min', sig(max(v * 0.95, lo or 0), 4)), ('nom', v), ('max', sig(min(v * 1.05, hi or 1e9), 4)), ('source', 'bench'), ('basis', why + ', 5 % tolerance, cut to what the blocks allow.')])
                else:
                    e = OrderedDict(source='bench')
                    if lo is not None and hi is not None and lo <= hi:
                        e.update(min=lo, max=hi, basis='Range that all blocks on this net allow.')
                    if not any(k in s for _, s in asks for k in ('min', 'nom', 'max')):
                        supplies[n] = e
                        continue
                    points.append(f'The voltage of {n} is not known. Give it with --supply {n}=VOLTS and run the tool again.')
        if ref and 'reference' not in e:
            e['reference'] = ref
        supplies[n] = e
    for n in list(levels):
        if n in supplies:
            del levels[n]
    return OrderedDict([('supplies', supplies)] + ([('regulators', regs)] if regs else []) + ([('levels', levels)] if levels else []) + ([('skip', sorted(set(skip) - set(supplies)))] if skip else [])), need


def _requirements(derive, need, points):
    """Compares what a rail delivers with what every block on it was written for."""
    volts = {}
    for i, r in derive.rails.items():
        volts[derive.name(i)] = r
    for n, asks in need.items():
        r = volts.get(n)
        if not r:
            continue
        for inst, s in asks:
            if r['nom'] is None:
                continue
            lo, hi, nom = s.get('min'), s.get('max'), r['nom']
            a, b = r['min'] if r['min'] is not None else nom, r['max'] if r['max'] is not None else nom
            if lo is not None and nom < lo * 0.999 or hi is not None and nom > hi * 1.001:
                text = f'{n} is {show(nom, "V")}, but {inst.block.name} allows {lo:g} to {hi:g} V' if lo is not None and hi is not None else f'{n} is {show(nom, "V")}, outside the range of {inst.block.name}'
                inst.review.append(text)
                points.append(f'{inst.name}: {text}.')
            elif lo is not None and a < lo * 0.999 or hi is not None and b > hi * 1.001:
                inst.review.append(f'{n} can be {a:.4g} to {b:.4g} V with tolerances, {inst.block.name} is written for {lo if lo is not None else 0:g} to {hi if hi is not None else 0:g} V')
            if s.get('nom') and abs(nom / s['nom'] - 1) > 0.02:
                inst.moved.append(f'{n} is {show(nom, "V")}, the test was written at {show(s["nom"], "V")}')


# --- the tests -------------------------------------------------------------------------------------------------
def _words(inst):
    names = [n for n in inst.nets if inst.nets[n] != n and len(n) >= 3 and '.' not in n]
    if not names:
        return lambda t: t
    rx = re.compile(r'(?<![\w+#.])(' + '|'.join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r')(?![\w+#])')
    return lambda t: rx.sub(lambda m: inst.nets[m[1]], t)


def _copy(inst, volts):
    """The hand-written tests of a block with the names of the board."""
    out, words = [], _words(inst)
    for t in inst.doc['tests']:
        if t['origin'] == 'auto' or t.get('block_only'):
            continue
        n = OrderedDict(t)
        n['id'] = f'{inst.name}.{t["id"].split(".", 1)[-1]}'
        n['block'] = inst.name
        if t['origin'] != 'blank':
            n['origin'] = 'block'
        lost = sorted(x for x in files.nets_of(t) if x not in inst.nets)
        for k in ('title', 'setup', 'note', 'hazard', 'expect'):
            if k in t:
                n[k] = words(t[k])
        n['title'] = f'{inst.name}: {n["title"]}'
        n['steps'] = [words(s) for s in t.get('steps', [])]
        n['basis'] = OrderedDict(t['basis'], text=words(t['basis']['text']))
        m = OrderedDict(t['measure'])
        if 'nets' in m:
            m['nets'] = list(OrderedDict.fromkeys(inst.nets.get(x, x) for x in m['nets']))
        if 'reference' in m:
            m['reference'] = inst.nets.get(m['reference'], m['reference'])
        if 'across' in m:
            m['across'] = [[inst.nets.get(x, x) for x in p] for p in m['across']]
        n['measure'] = m
        short = [x for x in sorted(files.nets_of(t)) if len(x) < 3 and inst.nets.get(x, x) != x]
        if short:
            n['note'] = (n.get('note', '') + ' Names in the text: ' + ', '.join(f'{x} = {inst.nets[x]}' for x in short) + '.').strip()
        if 'limits' in t:
            lim = OrderedDict(t['limits'])
            if lim.get('relative_to'):
                lim['relative_to'] = inst.nets.get(lim['relative_to'], lim['relative_to'])
                for k in ('min', 'nom', 'max'):
                    lim.pop(k, None)
                old, lim = lim, resolve(lim, volts)
                if lim is old:
                    lim = OrderedDict(t['limits'], relative_to=old['relative_to'])
            n['limits'] = lim
        review = []
        if lost:
            review.append('not found on the board: ' + ', '.join(lost))
        if inst.changed and not t.get('limits', {}).get('relative_to'):
            refs = [c.split()[0] for c in inst.changed]
            review.append(f'this board has other values for {", ".join(refs[:6])}{" and more" if len(refs) > 6 else ""}')
        if inst.moved and not t.get('limits', {}).get('relative_to') and 'limits' in t:
            review += inst.moved
        if review:
            n['review'] = review
        out.append(n)
    return out


def _order(derive, insts):
    """Step of every rail in the power tree: 0 for a supply from outside."""
    after = defaultdict(set)
    for r in derive.m.regulators:
        if r.get('in'):
            after[r['out']].add(r['in'])
    for inst in insts:
        if inst.doc:
            s = Model(inst.doc['model']).supplies
            ins = {inst.rename(n) for n, e in s.items() if e.get('source') != 'block'}
            for n, e in s.items():
                if e.get('source') == 'block' and inst.rename(n):
                    after[inst.rename(n)] |= ins - {inst.rename(n), None}
    depth = {derive.name(i): 0 for i in derive.rails}
    for _ in range(12):
        for n in depth:
            up = [depth[x] for x in after.get(n, ()) if x in depth]
            if up:
                depth[n] = min(max(up) + 1, 12)
    return depth


SYSTEM = [
    ('sys.power-up', 'First power-up: input current', 'powered', ['Set the current limit of the bench supply low.', 'Raise the input voltage slowly and watch the current. Stop when it passes the limit.'], 'current',
     'Idle current of all blocks, from the data sheets. Double it for the limit.'),
    ('sys.sequence', 'Order of the supply rails', 'powered', ['Record all rails with a slow time base while the input is switched on.'], 'waveform', 'Order that the processor, the FPGA and the modules need.'),
    ('sys.load', 'Rails at full load', 'running', ['Run every function at the same time.', 'Read every rail again.'], 'voltage', 'The limits of the rail tests also hold here.'),
    ('sys.current', 'Input current at full load', 'running', ['Run every function at the same time.'], 'current', 'Power budget of the board.'),
    ('sys.thermal', 'Hottest part at full load', 'running', ['Full load for 30 minutes in the housing. Look at the whole board with a thermal camera.'], 'temperature', 'Largest case temperature that the data sheets allow at the highest room temperature.'),
    ('sys.brown-out', 'Restart after a short supply failure', 'running', ['Interrupt the input for 10 ms, 100 ms and 1 s, 10 times each.'], 'logic', 'The board must start again every time.'),
    ('sys.program', 'Program the processor', 'running', ['Load the test firmware. Verify it.'], 'data', 'Programmer and firmware of this board.'),
    ('sys.main', 'Main function of the board', 'running', ['Describe the stimulus.', 'Describe what to read.'], 'function', 'Specification of the product.'),
]


def _system(old):
    out = []
    for i, title, state, steps, quantity, text in SYSTEM:
        t = OrderedDict(id=i, title=title, type='functional', origin='blank', state=state, steps=steps, measure=OrderedDict(quantity=quantity), basis=OrderedDict(kind='to-fill', text=text))
        out.append(old.get(i) or t)
    return out


def _plan(path):
    """Input voltage from the plan of the board generator, when it is there."""
    p = os.path.join(os.path.dirname(os.path.abspath(path)), 'plan.json')
    try:
        with open(p, encoding='utf-8') as f:
            doc = json.load(f)
        i = doc['input']
        volts = {i['name']: (i['vmin'], i['vnom'], i['vmax']), i['name'] + '_RAW': (i['vmin'], i['vnom'], i['vmax'])}
        return volts
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def parse_supply(text):
    """'VIN=12' or 'VIN=10:12:14' -> ('VIN', entry)"""
    m = re.fullmatch(r'(.+?)=(-?[\d.]+)(?::(-?[\d.]+):(-?[\d.]+))?', text.strip())
    if not m:
        raise ValueError(f'"{text}" is not NET=VOLTS or NET=MIN:NOMINAL:MAX')
    v = [float(x) for x in m.groups()[1:] if x is not None]
    if len(v) == 1:
        v = sorted([sig(v[0] * 0.95, 4), sig(v[0] * 1.05, 4)])[:1] + v + sorted([sig(v[0] * 0.95, 4), sig(v[0] * 1.05, 4)])[1:]
    if v != sorted(v):
        raise ValueError(f'"{text}": minimum, nominal and maximum are not in order')
    return m[1], OrderedDict([('min', v[0]), ('nom', v[1]), ('max', v[2]), ('source', 'bench'), ('basis', GIVEN + '.')])


def build(path, lib, given=(), old=None):
    """The test document of a board."""
    board = Network.of_board(path)
    insts, unknown, empty = find(board, lib)
    points = []
    for sheet, name in unknown:
        points.append(f'The sheet {sheet or "root"} has the design block {name}, which is not in the library folders.')
    for inst in empty:
        points.append(f'The sheet {inst.sheet or "root"} names the block {inst.block.name}, but none of its parts were found.')
    for inst in insts:
        _nets(board, inst)
        inst.changed = _changes(board, inst)
        p = blocks.path_of(inst.block)
        if os.path.exists(p):
            inst.doc = files.load(p)
            bad = files.validate(inst.doc)
            if bad:
                points.append(f'{inst.block.name}: the test file is not valid and was left out ({bad[0]}).')
                inst.doc = None
        else:
            points.append(f'{inst.block.name} has no test file. Run "make {inst.block.name}" and fill in its functional tests.')
    supply = OrderedDict()
    for n, e in ((old or {}).get('model', {}).get('supplies', {})).items():
        if e.get('basis', '').startswith(GIVEN):
            supply[n] = e
    supply.update(given)
    model, need = _model(board, insts, supply, _plan(path), points)
    derive = Derive(board, Model(model))
    auto = derive.run()
    points += [f'{p[0].upper()}{p[1:]}.' for p in derive.problems]
    _requirements(derive, need, points)
    volts = {derive.name(i): r['nom'] for i, r in derive.rails.items() if r['nom'] is not None}
    depth = _order(derive, insts)

    def rank(t):
        n = (t['measure'].get('nets') or [''])[0]
        rail = t['id'].startswith('v.rail.')
        return STATES.index(t['state']), 0 if rail or t['type'] != 'voltage' else 1, depth.get(n, 0) if rail else 0
    auto.sort(key=rank)
    before = OrderedDict((t['id'], t) for t in (old or {}).get('tests', []))
    keep = OrderedDict((i, t) for i, t in before.items() if t['origin'] == 'manual')
    system = _system({i: t for i, t in before.items() if t['origin'] == 'blank'})
    tests, seen = [], set()
    for t in auto + [t for inst in insts if inst.doc for t in _copy(inst, volts)] + system:
        t = keep.get(t['id'], t)
        seen.add(t['id'])
        tests.append(t)
    tests += [t for i, t in keep.items() if i not in seen]
    tests.sort(key=lambda t: STATES.index(t['state']))
    covered = {b for i in insts for b in i.parts.values()}
    loose = [(p.ref, p.value, p.sheet) for k, p in board.parts.items() if k not in covered and p.fitted and p.kind in ('U', 'Q')]
    by = defaultdict(list)
    for ref, value, sheet in loose:
        by[sheet].append(f'{ref} ({value})')
    for sheet, refs in by.items():
        points.append(f'Not part of a design block on the sheet {sheet or "root"}: {", ".join(sorted(refs)[:12])}{" ..." if len(refs) > 12 else ""}. Add their tests by hand.')
    if not insts:
        points.append('No design block was found. The electrical tests come from the resistors and the names of the nets alone.')
    doc = OrderedDict(format=FORMAT, kind='board', name=board.name, status=(old or {}).get('status', 'draft'))
    title = sx.kid(board.sheets[0][1], 'title_block')
    if title is not None and sx.val(title, 'title'):
        doc['description'] = str(sx.val(title, 'title'))
    for key in ('setup', 'hazards'):
        lines = [f'{i.name}: {_words(i)(s)}' for i in insts if i.doc for s in i.doc.get(key, [])]
        if key == 'hazards' and any(i.doc for i in insts):
            lines.insert(0, 'The tests of the blocks apply voltages and loads from outside. First make sure that no other part of the board drives the same net, and that every part on it survives the test.')
        if lines:
            doc[key] = lines
    doc['model'] = model
    left = {i.name: [t['title'] for t in i.doc['tests'] if t.get('block_only')] if i.doc else [] for i in insts}
    doc['blocks'] = [OrderedDict([('name', i.name), ('block', i.block.name), ('sheet', i.sheet or 'root'),
                                  ('nets', OrderedDict((a, i.nets[a]) for a in sorted(i.nets) if '.' not in a and i.nets[a] != a))] 
                                 + ([('not_copied', left[i.name])] if left[i.name] else []) + ([('review', i.review)] if i.review else [])) for i in insts]
    if points:
        doc['open_points'] = list(OrderedDict.fromkeys(points))
    doc['tests'] = tests
    return doc


def path_for(root):
    return os.path.splitext(root)[0] + '.test.json'


def problems(doc, path):
    """Checks of a finished document."""
    bad = files.validate(doc)
    if bad:
        return bad
    board = Network.of_board(path)
    return files.logic(doc) + [f'{t["id"]}: "{n}" is not a net of the board' for t in doc['tests'] if not t.get('review') for n in sorted(files.nets_of(t)) if board.net(n) is None]
