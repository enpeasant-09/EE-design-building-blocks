"""Loads the electrical catalogue: what each block does, what it needs and how its labels connect.

Blocks can also describe themselves. A file ``<block>.boardgen.json`` next to the block's ``.kicad_sch`` uses the
same format as one entry in ``catalog/*.json`` and wins over the shipped entry.
"""
import json
import os

from . import library

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'catalog')


class CatalogError(Exception):
    pass


def _ports(entry):
    """Every block label or supply that an entry refers to."""
    host, out = entry.get('host', {}), set(entry.get('supply', {}))
    for bus in ('spi', 'uart', 'can', 'usb'):
        out |= set(host.get(bus, {}).values())
    i2c = host.get('i2c')
    if i2c:
        out |= {i2c['scl'], i2c['sda']}
    out |= {host[k] for k in ('cs', 'reset') if k in host}
    out |= set(host.get('gpio', {}))
    for a, b in host.get('tie', {}).items():
        out |= {a, b}
    an = entry.get('analog', {})
    out |= set(an.get('out', [])) | ({an['vref']} if 'vref' in an else set())
    out |= set(entry.get('adc', {}).get('channels', [])) | set(entry.get('ground', []))
    out |= {p for _, p in entry.get('field', {}).get('pins', []) if p != 'GND'}
    for k in ('usb', 'needs_usb'):
        out |= set(entry.get(k, {}).values())
    reg = entry.get('reg') or entry.get('protect')
    if reg:
        out |= {reg['in'], reg['out']}
    mcu = entry.get('mcu', {})
    out |= set(mcu.get('avoid', [])) | set(mcu.get('adc', [])) | set(mcu.get('usb', {}).values())
    if mcu:
        out.add(mcu['reset'])
        out |= {v for k, v in mcu.get('console', {}).items() if k != 'unit'}
    out |= {p for pair in entry.get('fit', []) for p in pair}
    if 'vref' in entry:
        out.add(entry['vref'])
    return out


class Catalog:
    def __init__(self, lib):
        self.lib = lib
        with open(os.path.join(HERE, 'functions.json'), encoding='utf-8') as f:
            doc = json.load(f)
        self.sections, self.functions = doc['sections'], doc['functions']
        self.entries = {}
        for name in sorted(os.listdir(HERE)):
            if name.endswith('.json') and name != 'functions.json':
                with open(os.path.join(HERE, name), encoding='utf-8') as f:
                    for block, entry in json.load(f).items():
                        if block in self.entries:
                            raise CatalogError(f'{block} is described twice in the catalogue')
                        self.entries[block] = entry
        for b in lib.blocks.values():
            side = os.path.join(os.path.dirname(b.path), b.name + '.boardgen.json')
            if os.path.exists(side):
                with open(side, encoding='utf-8') as f:
                    self.entries[b.name] = json.load(f)
        for name, e in self.entries.items():
            if e.get('function') not in self.functions:
                raise CatalogError(f'{name}: unknown function {e.get("function")!r}')
        self.size = {}

    def available(self, name):
        return bool(self.entries[name].get('virtual')) or name in self.lib

    def parts(self, name):
        """Number of fitted parts, used as the size and cost measure."""
        if name not in self.size:
            if self.entries.get(name, {}).get('virtual'):
                self.size[name] = 1
            else:
                tree = self.lib[name].tree
                ports = library.power_symbols(library.sx.kid(tree, 'lib_symbols'))
                self.size[name] = sum(1 for s in library.sx.kids(tree, 'symbol')
                                      if library.lib_name(s) not in ports and library.sx.val(s, 'dnp') != 'yes'
                                      and library.sx.val(s, 'unit', '1') == '1')
        return self.size[name]

    def cost(self, name):
        return round(self.entries[name].get('rank', 5) + 0.05 * self.parts(name), 4)

    def of(self, function):
        return sorted(n for n, e in self.entries.items() if e['function'] == function)

    def check(self):
        """Every label in the catalogue must exist in the block. Returns a list of problems."""
        bad = []
        for name, e in sorted(self.entries.items()):
            if e.get('virtual') or name not in self.lib:
                continue
            b = self.lib[name]
            have = set(b.labels) | set(b.supplies)
            for p in sorted(_ports(e) - have):
                bad.append(f'{name}: the block has no label or supply "{p}"')
            covered = set(e.get('supply', {}))
            reg = e.get('reg') or e.get('protect') or {}
            covered |= {reg.get('in'), reg.get('out'), 'GND'}
            for s in b.supplies:
                if s not in covered and s not in b.labels:
                    bad.append(f'{name}: supply "{s}" is not described')
        return bad
