#!/usr/bin/env python3
"""Search and check the design blocks. Plain Python 3.9+, no KiCad needed.

    python block.py find WORD ...    blocks that match every word (name, description, keywords, part numbers, values)
    python block.py check [NAME ...] library rules for these blocks, or for all of them. Exit code 1 if a rule is broken
    python block.py links [NAME ...] fill empty Procurement, Procurement2 and Cost fields from the part numbers

`check` covers what ERC and DRC do not see. An "error" breaks a rule, a "note" needs a look and a reason.
Pads come from the layout of the block, then Chinmay_Footprints, then KiCad's footprints ($KICAD10_FOOTPRINT_DIR).
"""
import glob
import json
import os
import re
import sys
import textwrap
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'Chinmay_BOARDGEN'))
from boardgen import library as L, sexpr as sx     # noqa: E402

STOCK = os.environ.get('KICAD10_FOOTPRINT_DIR', '/usr/share/kicad/footprints')
LINKS = ('Procurement', 'Procurement2')


def blocks(only=()):
    for p in sorted(glob.glob(os.path.join(glob.escape(REPO), 'Chinmay_*', '**', '*.kicad_block', '*.kicad_sch'), recursive=True)):
        name = os.path.basename(p)[:-len('.kicad_sch')]
        if not only or name in only:
            yield L.Block(name, p, os.path.basename(os.path.dirname(os.path.dirname(p)))[:-len('.kicad_blocks')])


def parts(b):
    """[(fields, lib_id, dnp)] of the placed symbols, without power ports."""
    out = []
    for s in sx.kids(b.tree, 'symbol'):
        lib = sx.val(s, 'lib_id')
        if lib and not str(lib).startswith('power:'):
            out.append(({str(p[1]): str(p[2]) for p in sx.kids(s, 'property')}, str(lib), sx.val(s, 'dnp') == 'yes'))
    return out


def pads_of(node):
    return {str(p[1]) for p in sx.kids(node, 'pad')} - {''}


def footprint_pads(fp, board):
    if fp in board:
        return board[fp]
    lib, _, name = fp.partition(':')
    for root in (os.path.join(REPO, 'Chinmay_LIB'), STOCK):
        p = os.path.join(root, lib + '.pretty', name + '.kicad_mod')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                return pads_of(sx.parse(f.read()))
    return None


def same(a, b):
    a, b = (re.sub(r'[^A-Z0-9]', '', x.upper()) for x in (a, b))
    return a == b


def check(b):
    err, note = [], []
    with open(b.path, encoding='utf-8') as f:
        text = f.read()
    base = b.path[:-len('.kicad_sch')]
    if 'justify center' in text:
        err.append('"justify center" in the schematic: KiCad does not load it')
    for kind in ('global_label', 'hierarchical_label'):
        if sx.kids(b.tree, kind):
            err.append(f'{kind}: a block uses local labels only')

    board = {}
    if os.path.exists(base + '.kicad_pcb'):
        with open(base + '.kicad_pcb', encoding='utf-8') as f:
            pcb = sx.parse(f.read())
        board = {str(k[1]): pads_of(k) for k in sx.kids(pcb, 'footprint')}
        top = 0
        for z in sx.kids(pcb, 'zone'):
            net = str(sx.val(z, 'net_name') or sx.val(z, 'net') or '')
            layers = sx.kid(z, 'layers') or sx.kid(z, 'layer') or []
            top += net.lstrip('/') == 'GND' and 'F.Cu' in [str(x) for x in layers[1:]]
        if top:
            note.append(f'{top} top-side GND pour(s): each needs a job (high-current return, heat, RF reference, stitching)')
    else:
        err.append('no layout (.kicad_pcb)')

    pins = L.lib_pins(sx.kid(b.tree, 'lib_symbols'))
    seen, nolink = set(), []
    for f, lib, dnp in parts(b):
        ref, val, fp = f.get('Reference', ''), f.get('Value', ''), f.get('Footprint', '')
        who = f'{ref} {val}'
        if ref.startswith('#') or (who, fp) in seen:
            continue
        seen.add((who, fp))
        m1, m2 = f.get('MPN1', ''), f.get('MPN2', '')
        if not fp:
            err.append(f'{who}: no footprint')
        else:
            pads = footprint_pads(fp, board)
            num = {n for p in pins.get(lib, []) for n in L.expand_number(p[2])}
            if pads is None:
                note.append(f'{who}: footprint {fp} not found here, pins not compared')
            elif num - pads:
                err.append(f'{who}: symbol pins without a pad: {", ".join(sorted(num - pads))}')
            elif pads - num:
                note.append(f'{who}: pads without a symbol pin: {", ".join(sorted(pads - num))}')
        if ref.startswith(('TP', 'JP', 'H', 'MH', 'FID')) and not m1:     # bare copper, nothing to buy
            continue
        if not m1:
            err.append(f'{who}: no MPN1')
            continue
        if not m2:
            note.append(f'{who}: no second source')
        elif same(m1, m2):
            if not f.get('MFR2') or same(f.get('Manufacturer', ''), f['MFR2']):
                err.append(f'{who}: MPN2 is the same part as MPN1 ({m1})')
            else:
                note.append(f'{who}: {m1} from {f.get("Manufacturer")} and {f["MFR2"]}: confirm that they are two makers, not one renamed')
        if not all(f.get(k) for k in LINKS):
            nolink.append(f'{ref} {val}')
        if any('#' in f.get(k, '') for k in LINKS):
            err.append(f'{who}: raw "#" in a procurement link, write %23')

    if nolink:
        err.append(f'{len(nolink)} parts without {" and ".join(LINKS)} (run block.py links): {textwrap.shorten(", ".join(nolink), 90)}')

    for n in b.nets:
        refs = [(str(sx.prop(s, 'Reference')), name) for s, _, name, _ in n.pins]
        kinds = {re.match(r'[A-Z]*', r).group() for r, _ in refs}
        if any(r[0] == 'Q' and name in ('G', 'G1', 'G2') for r, name in refs if r):
            miss = [w for k, w in (('R', 'resistor'), ('C', 'capacitor')) if k not in kinds]
            if miss:
                note.append(f'gate net {"/".join(sorted(n.labels)) or "at " + ", ".join(sorted(sx.prop(s, "Value") for s, _, g, _ in n.pins if g[:1] == "G"))}: no {" or ".join(miss)}, the house rule is an RC at every driven gate')

    if not b.info.get('description') or not b.info.get('keywords'):
        err.append('.json needs a description and keywords')
    ports = re.search(r'Power ports? (.*?) (?:is|are) global', b.description)
    if ports:
        said = set(re.split(r',\s*|\s+and\s+', ports[1])) - {''}
        if said != set(b.supplies):
            err.append(f'.json names power ports {sorted(said)}, the schematic has {b.supplies}')
    if 'Reuses' not in b.info.get('fields', {}):
        note.append('.json has no "Reuses" field: search first, then write the block names or "none"')
    if '"Netclass"' not in text:
        err.append('no net classes: run netclass_rules.py tag')
    if not os.path.exists(base + '.test.json'):
        err.append('no .test.json: run blocktest make')
    return err, note


def link(site, mpn):
    mpn = mpn.split(' (')[0].split(', ')[0].strip()
    return {'digikey': 'https://www.digikey.in/en/products/result?keywords=', 'mouser': 'https://www.mouser.in/c/?q='}[site] + quote(mpn, safe='')


def end(t, i):
    """index after the s-expression that starts at t[i]"""
    d = 0
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]', t[i:]):
        d += {'(': 1, ')': -1}.get(m[0], 0)
        if d == 0:
            return i + m.end()


def prop_at(s, name):
    m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % name, s)
    return m and (m.start(), end(s, m.start()), m[1])


def set_prop(s, name, value, after):
    """set a field of one symbol; a new field copies the position and the style of field `after`"""
    a, b, _ = prop_at(s, name) or prop_at(s, after)
    new = re.sub(r'^\(property "[^"]*" "(?:[^"\\]|\\.)*"', lambda m: f'(property "{name}" "{value}"', s[a:b])
    if prop_at(s, name):
        return s[:a] + new + s[b:]
    return s[:b] + s[s.rfind('\n', 0, a):a] + new + s[b:]


def fill_links(b):
    with open(b.path, encoding='utf-8', newline='') as f:
        t = f.read()
    out, i, n = [], 0, 0
    for m in re.finditer(r'^[ \t]*(\(symbol)\s+\((?:lib_id|lib_name)', t, re.M):
        a, z = m.start(1), end(t, m.start(1))
        s = t[a:z]
        get = lambda k: (prop_at(s, k) or (0, 0, ''))[2]     # noqa: E731
        if get('MPN1') and not get('Reference').startswith('#'):
            after = 'MPN2' if prop_at(s, 'MPN2') else 'MPN1'
            for k, v in (('Procurement', link('digikey', get('MPN1'))), ('Procurement2', link('mouser', get('MPN2') or get('MPN1'))), ('Cost', 'TBD')):
                if not get(k):
                    s = set_prop(s, k, v, after)
                    n += 1
                after = k
        out += [t[i:a], s]
        i = z
    if n:
        with open(b.path, 'w', encoding='utf-8', newline='') as f:
            f.write(''.join(out) + t[i:])
        print(f'{b.name}: {n} fields filled')


def find(words):
    hits = []
    for b in blocks():
        hay = ' '.join([b.name, json.dumps(b.info)] + [v for f, _, _ in parts(b) for k, v in f.items() if k in ('Value', 'MPN1', 'MPN2')]).lower()
        if all(w.lower() in hay for w in words):
            hits.append(b)
    for b in hits:
        print(f'{b.name} [{b.family}] {textwrap.shorten(b.description, 120)}')
        if len(hits) <= 5:
            print('    nets: ' + ', '.join(b.supplies + b.labels))
    print(f'{len(hits)} blocks')
    return 0


def main(argv):
    if argv[:1] == ['find'] and argv[1:]:
        return find(argv[1:])
    if argv[:1] == ['links']:
        for b in blocks(frozenset(argv[1:])):
            fill_links(b)
        return 0
    if argv[:1] != ['check']:
        print(__doc__)
        return 2
    names, bad, n = set(argv[1:]), 0, 0
    for b in blocks(frozenset(names)):
        n += 1
        names.discard(b.name)
        err, note = check(b)
        bad += bool(err)
        if err or note:
            print(b.name)
            for k, rows in (('error', err), ('note ', note)):
                for r in dict.fromkeys(rows):
                    print(f'  {k} {r}')
    for m in sorted(names):
        print(f'{m}\n  error block not found')
    print(f'{n} blocks checked, {bad + len(names)} with errors')
    return 1 if bad or names else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
