#!/usr/bin/env python3
"""Net classes that carry the routing stage, impedance, edge speed and current of a net.

Name:   STAGE_INTERFACE[_IMPEDANCE][_RISETIME]      HSML_PCIE4_85D_19ps, HSDIFF_USB2HS_90D_500ps, SE_QSPI_50S_1ns
        PWR_KIND[_CURRENT]                          PWR_GND, PWR_RAIL_3A, PWR_SW_2p5A   ("p" is the decimal point)
Stage:  PWR, HSML (high speed, two or more lanes), HSDIFF, DIFF, SE. This is also the routing order.
        D = differential ohms, S = single-ended ohms. Values that are not known are left out.

In a schematic a net gets its class from a net class directive label. A project needs the definitions as well:

    python netclasses.py project my_board.kicad_pro     adds every class that the project's schematics use
    python netclasses.py list                           prints all classes of the library in routing order
    python netclasses.py registry                       rewrites netclasses.json and the template project
"""
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.dirname(HERE)
REPO = os.path.dirname(LIB)
REGISTRY = os.path.join(LIB, 'netclasses.json')
TEMPLATE = os.path.join(LIB, 'netclass_template', 'netclass_template.kicad_pro')

STAGES = ('PWR', 'HSML', 'HSDIFF', 'DIFF', 'SE')
STAGE_TITLE = {'PWR': 'Power', 'HSML': 'High speed, multi lane', 'HSDIFF': 'High speed, differential',
               'DIFF': 'Differential', 'SE': 'Single ended'}
FAST_PS = 1000          # an edge this fast or faster is high speed and gets ground stitching vias at a layer change
UNKNOWN_PS = 10 ** 9
_NAME = re.compile(r'^(PWR|HSML|HSDIFF|DIFF|SE)_([A-Z0-9]+)((?:_[0-9][A-Za-z0-9]*)*)$')
_VALUE = re.compile(r'^(\d+(?:p\d+)?)(D|S|ps|ns|us|A)$')
_PS = {'ps': 1, 'ns': 1000, 'us': 10 ** 6}


def parse(name):
    """{'stage', 'interface', 'impedance_ohm', 'differential', 'rise_time_ps', 'current_a', ...} or None."""
    m = _NAME.match(name)
    if not m:
        return None
    out = {'name': name, 'stage': m[1], 'stage_number': STAGES.index(m[1]) + 1, 'interface': m[2], 'impedance_ohm': None,
           'differential': m[1] in ('HSML', 'HSDIFF', 'DIFF'), 'rise_time_ps': None, 'current_a': None}
    for part in m[3].split('_')[1:]:
        v = _VALUE.match(part)
        if not v:
            return None
        x = float(v[1].replace('p', '.'))
        if v[2] in 'DS':
            out['impedance_ohm'], out['differential'] = x, v[2] == 'D'
        elif v[2] == 'A':
            out['current_a'] = x
        else:
            out['rise_time_ps'] = x * _PS[v[2]]
    fast = out['rise_time_ps'] is not None and out['rise_time_ps'] <= FAST_PS
    out['stitch_vias'] = m[1] in ('HSML', 'HSDIFF') or m[1] == 'SE' and fast
    return out


def split(netclass):
    """A net shared by two blocks has several classes, joined with commas by KiCad."""
    return [c for c in (parse(n.strip()) for n in netclass.split(',')) if c]


def amps(a):
    return '' if a is None else '_' + f'{a:g}'.replace('.', 'p') + 'A'


def rail(a):
    """Class of a supply that carries a amps, rounded up to 0.1 A."""
    return 'PWR_RAIL' + amps(max(1, math.ceil(round(a * 10, 6))) / 10)


def order(c):
    """Sort key: stage, then the fastest edge. Power goes from the highest to the lowest current, crystals before slow signals."""
    if c['stage'] == 'PWR':
        return (1, {'GND': 0, 'SW': 1, 'GATE': 2}.get(c['interface'], 3), -(c['current_a'] or 0), c['name'])
    rise = c['rise_time_ps'] or (FAST_PS + 1 if c['interface'] == 'XTAL' else UNKNOWN_PS)
    return (c['stage_number'], 0, rise, c['name'])


# --- differential pairs ------------------------------------------------------------------------------------------
_PAIR = [(re.compile(p), r) for p, r in (
    (r'^(.*)\+$', r'\1-'), (r'^(.*)-$', r'\1+'),
    (r'^(.*[_\d])P(_[A-Z]+)?$', r'\1N\2'), (r'^(.*[_\d])N(_[A-Z]+)?$', r'\1P\2'),
    (r'^(.*[DR])P(_[A-Z]+|\d+)?$', r'\1M\2|\1N\2'), (r'^(.*[DRT])M(_[A-Z]+|\d+)?$', r'\1P\2'),
    (r'^(.*[RT]X)P(\d*)$', r'\1N\2|\1M\2'), (r'^(.*[RT]X)[NM](\d*)$', r'\1P\2'), (r'^(.*[RT]D)N$', r'\1P'),
    (r'^(.*(?:CAN|BUS_|TXR_))H(_[A-Z]+)?$', r'\1L\2'), (r'^(.*(?:CAN|BUS_|TXR_))L(_[A-Z]+)?$', r'\1H\2'),
    (r'^(.*SR)P$', r'\1N'), (r'^(.*SR)N$', r'\1P'), (r'^(.*_K)P$', r'\1N'), (r'^(.*_K)N$', r'\1P'),
    (r'^(.*_AC)0$', r'\g<1>1'), (r'^(.*_AC)1$', r'\g<1>0'),
    (r'^((?:.*[_/])?)A(_X)?$', r'\1B\2'), (r'^((?:.*[_/])?)B(_X)?$', r'\1A\2'),
    (r'^((?:.*[_/])?)Y(_X)?$', r'\1Z\2'), (r'^((?:.*[_/])?)Z(_X)?$', r'\1Y\2'))]


def pair_of(net, nets=None):
    """The other half of a differential pair by name. Only ask for nets that have a differential class.

    With ``nets`` (all net names of the board) the answer is always an existing net, or None.
    """
    for rx, repl in _PAIR:
        if rx.match(net):
            for r in repl.split('|'):
                other = rx.sub(r, net)
                if nets is None or other in nets:
                    return other
    return None


# --- KiCad project -----------------------------------------------------------------------------------------------
def definition(c, priority):
    d = {'name': c['name'], 'priority': priority, 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'schematic_color': 'rgba(0, 0, 0, 0.000)',
         'tuning_profile': c['name'] if c['impedance_ohm'] else ''}
    if c['stage'] == 'PWR' and c['interface'] != 'GATE':
        d['track_width'] = 0.3
    return d


def profile(c):
    """KiCad 10 tuning profile. Track width and gap per layer depend on the stack-up, so the list of layers stays empty."""
    return {'profile_name': c['name'], 'type': int(c['differential']), 'target_impedance': c['impedance_ohm'],
            'enable_time_domain_tuning': False, 'layer_entries': [], 'via_prop_delay': 0, 'via_overrides': []}


DEFAULT = {'name': 'Default', 'priority': 2147483647, 'clearance': 0.15, 'track_width': 0.2, 'via_diameter': 0.6, 'via_drill': 0.3,
           'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_width': 0.2, 'diff_pair_gap': 0.2, 'diff_pair_via_gap': 0.25,
           'bus_width': 12, 'wire_width': 6, 'line_style': 0, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
           'schematic_color': 'rgba(0, 0, 0, 0.000)', 'tuning_profile': ''}


def add_to_project(pro, names):
    """Adds the classes to a parsed .kicad_pro. What the user set in an existing class or profile is kept, except the priority."""
    net = pro.setdefault('net_settings', {'meta': {'version': 5}})
    old = {c['name']: c for c in net.get('classes') or [dict(DEFAULT)]}
    ours = {c['name']: c for c in (parse(n) for n in set(names) | set(old)) if c}
    foreign = [c for n, c in old.items() if n not in ours and n != 'Default']
    ranked = sorted(ours.values(), key=order)
    out = [old.get('Default', dict(DEFAULT))]
    for i, c in enumerate(ranked):
        d = definition(c, i)
        if c['name'] in old:
            d = {**d, **old[c['name']], 'priority': i}
        out.append(d)
    for i, c in enumerate(sorted(foreign, key=lambda c: c.get('priority', 0)), len(ranked)):
        out.append({**c, 'priority': i})
    net['classes'] = out
    tun = pro.setdefault('tuning_profiles', {'meta': {'version': 0}})
    have = tun.get('tuning_profiles_impedance_geometric') or []
    known = {p['profile_name'] for p in have}
    tun['tuning_profiles_impedance_geometric'] = have + [profile(c) for c in ranked if c['impedance_ohm'] and c['name'] not in known]
    return pro


def used_in(text):
    """Class names on the directive labels of a schematic file."""
    return set(re.findall(r'\(property "Netclass" "([^"]+)"', text))


def update_project(path):
    folder = os.path.dirname(os.path.abspath(path))
    names = set()
    for f in glob.glob(os.path.join(glob.escape(folder), '**', '*.kicad_sch'), recursive=True):
        with open(f, encoding='utf-8') as h:
            names |= {n for n in used_in(h.read()) if parse(n)}
    with open(path, encoding='utf-8') as h:
        pro = json.load(h)
    add_to_project(pro, names)
    with open(path, 'w', encoding='utf-8', newline='\n') as h:
        json.dump(pro, h, indent=2)
        h.write('\n')
    return names


def library_classes():
    names = set()
    for f in glob.glob(os.path.join(glob.escape(REPO), 'Chinmay_*', '**', '*.kicad_block', '*.kicad_sch'), recursive=True):
        with open(f, encoding='utf-8') as h:
            names |= used_in(h.read())
    bad = sorted(n for n in names if not parse(n))
    if bad:
        raise SystemExit(f'names that do not follow the convention: {bad}')
    return sorted((parse(n) for n in names), key=order)


def write_registry():
    sys.path.insert(0, HERE)
    from netclass_rules import SOURCES
    rows = []
    for i, c in enumerate(library_classes()):
        rows.append({**c, 'priority': i, 'source': SOURCES.get(c['interface'], '')})
    with open(REGISTRY, 'w', encoding='utf-8', newline='\n') as h:
        json.dump({'stages': [{'number': i, 'key': s, 'title': STAGE_TITLE[s]} for i, s in enumerate(STAGES, 1)],
                   'default_class': 'Untagged nets are slow single-ended signals without an impedance target. Route them last.',
                   'fast_edge_ps': FAST_PS, 'classes': rows}, h, indent=1)
        h.write('\n')
    os.makedirs(os.path.dirname(TEMPLATE), exist_ok=True)
    pro = add_to_project({'meta': {'filename': os.path.basename(TEMPLATE), 'version': 3}}, [c['name'] for c in rows])
    with open(TEMPLATE, 'w', encoding='utf-8', newline='\n') as h:
        json.dump(pro, h, indent=1)
        h.write('\n')
    return rows


def main(argv):
    if argv[:1] == ['project'] and len(argv) == 2:
        names = update_project(argv[1])
        print(f'{len(names)} net classes in {argv[1]}')
    elif argv == ['list']:
        for i, c in enumerate(library_classes()):
            print(f'{i:3d}  {STAGE_TITLE[c["stage"]]:26s} {c["name"]}')
    elif argv == ['registry']:
        print(f'{len(write_registry())} classes written')
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
