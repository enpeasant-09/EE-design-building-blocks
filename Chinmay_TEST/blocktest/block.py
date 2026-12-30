"""Test files of design blocks: <block>.test.json next to the schematic."""
import os
from collections import OrderedDict

from . import FORMAT, REPO, files, library
from .derive import Derive, Model, name_voltage, resolve
from .network import Network, is_ground


def open_library(roots=None):
    return library.Library(roots or [REPO])


def path_of(block):
    return os.path.join(os.path.dirname(block.path), block.name + '.test.json')


def first_model(net, name):
    """A starting point for a block without a test file: supplies from the board generator's catalogue and from net names."""
    from boardgen.catalog import Catalog
    try:
        entry = Catalog(library.Library([])).entries.get(name, {})
    except Exception:                       # the catalogue is only a help here
        entry = {}
    out = OrderedDict()
    for n, s in entry.get('supply', {}).items():
        out[n] = OrderedDict((k, s[k]) for k in ('min', 'nom', 'max') if k in s)
    for x in sorted(net.nets.values(), key=lambda x: x.name):
        if x.name in out or any(is_ground(a) for a in x.names):
            continue
        types = {p[3] for p in x.pins}
        if x.power or x.names and types & {'power_in', 'power_out'}:
            v = name_voltage(x.name)
            s = OrderedDict([('min', round(v * 0.95, 4)), ('nom', v), ('max', round(v * 1.05, 4)), ('basis', 'Voltage from the name of the net, 5 % tolerance.')]) if v else OrderedDict()
            if 'power_out' in types:
                s['source'] = 'block'
            out[x.name] = s
    return OrderedDict(supplies=out)


def build(block, doc=None):
    """The test document of a block. Hand-written parts of an existing document are kept. Returns (document, problems)."""
    net = Network.of_block(block)
    if doc is None:
        doc = OrderedDict(format=FORMAT, kind='block', name=block.name, family=block.family, description=block.description, status='draft', model=first_model(net, block.name),
                          tests=[blank()])
    d = Derive(net, Model(doc['model']))
    auto = d.run()
    volts = {d.name(i): r['nom'] for i, r in d.rails.items()}
    hand = []
    for t in doc['tests']:
        if t['origin'] != 'auto':
            t = OrderedDict(t)
            if 'limits' in t:
                t['limits'] = resolve(t['limits'], volts)
            hand.append(t)
    out = OrderedDict(doc)
    out['family'], out['description'] = block.family, block.description
    own = {t['id'] for t in hand}           # a calculated test that a person changed and marked as manual stays
    out['tests'] = [t for t in auto if t['id'] not in own] + hand
    return out, d.problems


def blank(i='f.fill-in'):
    return OrderedDict(id=i, title='Main function (to be written)', type='functional', origin='blank', state='running', steps=['Describe the stimulus', 'Describe what to read'],
                       measure=OrderedDict(quantity='voltage'), basis=OrderedDict(kind='to-fill', text='Take the limit from the notes on the schematic or from the data sheet.'))


def check(block, doc=None):
    """Problems of the test file of a block."""
    if doc is None:
        p = path_of(block)
        if not os.path.exists(p):
            return ['has no test file']
        try:
            doc = files.load(p)
        except ValueError as x:
            return [f'is not valid JSON: {x}']
    bad = files.validate(doc)
    if bad:
        return bad
    bad = files.logic(doc)
    if doc['name'] != block.name or doc['kind'] != 'block':
        bad.append(f'is the file of the {doc["kind"]} {doc["name"]}')
    net = Network.of_block(block)
    bad += [f'the model names "{n}", which is not a net of the block' for n in sorted(Model(doc['model']).names()) if net.net(n) is None]
    for t in doc['tests']:
        bad += [f'{t["id"]}: "{n}" is not a net of the block' for n in sorted(files.nets_of(t)) if net.net(n) is None]
    kinds = {t['type'] for t in doc['tests'] if t['origin'] != 'blank'}
    bad += [f'has no {k} test' for k in ('functional',) if k not in kinds]
    if not bad:
        new, problems = build(block, doc)
        bad += problems
        if files.dumps(new) != files.dumps(doc):
            old, now = {t['id']: t for t in doc['tests']}, {t['id']: t for t in new['tests']}
            diff = [i for i in list(now) + [k for k in old if k not in now] if old.get(i) != now.get(i)]
            bad.append(f'does not match the schematic any more, run "make {block.name}" ({", ".join(diff[:4]) or "header or order"})')
    return bad
