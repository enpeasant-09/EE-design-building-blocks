"""Command line: python -m blocktest <command>"""
import argparse
import json
import os
import sys
from collections import Counter

from . import block as blocks, board as boards, files, sheet


def _write_sheet(path, doc):
    out = path[:-len('.json')] + '.html' if path.endswith('.json') else path + '.html'
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(sheet.render(doc))
    return out


def _names(lib, names):
    for n in names:
        if n not in lib:
            raise SystemExit(f'There is no design block "{n}". "python -m blocktest list" shows all names.')
    return names or sorted(lib.blocks)


def make(lib, o):
    """New files, and new calculated tests in the files that exist."""
    if o.like and len(o.blocks) != 1:
        raise SystemExit('--like needs exactly one new block.')
    changed = 0
    for n in _names(lib, o.blocks):
        b = lib[n]
        p = blocks.path_of(b)
        doc = files.load(p) if os.path.exists(p) else None
        fresh = doc is None
        if o.like:
            if not fresh:
                raise SystemExit(f'{n} has a test file already.')
            _names(lib, [o.like])
            doc = files.load(blocks.path_of(lib[o.like]))
            doc['name'], doc['status'] = n, 'draft'
        doc, problems = blocks.build(b, doc)
        problems += files.validate(doc) + files.logic(doc)
        if files.save(p, doc):
            changed += 1
            c = Counter(t['type'] for t in doc['tests'] if t['origin'] != 'blank')
            print(f'{n}: {"new file" if fresh else "updated"}, {c["impedance"]} impedance, {c["voltage"]} voltage, {c["functional"]} functional tests')
            if any(t['origin'] == 'blank' for t in doc['tests']):
                print('  Fill in: model (supplies, regulators), then the functional tests. Run "make" again after a change of the model.')
        for x in problems:
            print(f'  {n}: {x}')
    print(f'{changed} files written.')
    return 0


def check(lib, o):
    bad = 0
    names = _names(lib, o.blocks)
    for n in names:
        for x in blocks.check(lib[n]):
            print(f'{n}: {x}')
            bad += 1
    print(f'{len(names)} blocks checked, {bad} problems.')
    return 1 if bad else 0


def board(lib, o):
    root = o.schematic
    if root.endswith('.kicad_pro'):
        root = root[:-4] + '_sch'
    if not os.path.isfile(root):
        raise SystemExit(f'There is no schematic {root}. Give the root .kicad_sch of the board.')
    out = o.out or boards.path_for(root)
    old = files.load(out) if os.path.exists(out) else None
    given = dict(boards.parse_supply(s) for s in o.supply)
    doc = boards.build(root, lib, given, old)
    bad = boards.problems(doc, root)
    if o.check:
        same = old is not None and files.dumps(old) == files.dumps(doc)
        print('The test file matches the schematic.' if same else 'The test file is missing or older than the schematic. Run this command without --check.')
        return 0 if same and not bad else 1
    files.save(out, doc)
    page = _write_sheet(out, doc)
    c = Counter(t['type'] for t in doc['tests'] if t['origin'] != 'blank')
    print(f'{doc["name"]}: {len(doc["blocks"])} design blocks, {c["impedance"]} impedance, {c["voltage"]} voltage, {c["functional"]} functional tests, '
          f'{sum(t["origin"] == "blank" for t in doc["tests"])} to fill in, {sum(bool(t.get("review")) for t in doc["tests"])} to check')
    for x in doc.get('open_points', []):
        print('  To check: ' + x)
    for x in bad:
        print('  Problem: ' + x)
    print(f'Written: {out}\nWritten: {page}')
    return 1 if bad else 0


def results(lib, o):
    """Judges a saved results file without the browser."""
    doc, res = files.load(o.tests), files.load(o.results)
    if res.get('format') != 'blocktest-results/1' or res.get('name') != doc['name']:
        raise SystemExit(f'{o.results} is not a results file of {doc["name"]}.')
    fail = done = 0
    for t in doc['tests']:
        v = str(res['readings'].get(t['id'], {}).get('value', '')).strip()
        if not v:
            continue
        done += 1
        r = files.judge(t, v)
        if r != 'pass':
            fail += 1
            l = t.get('limits', {})
            print(f'{"NOT READABLE" if r is None else "FAIL"}  {t["id"]}  {t["title"]}: {v} (limit {l.get("min", "-")} to {l.get("max", "-")} {l.get("unit", "")})' if l else f'FAIL  {t["id"]}  {t["title"]}')
    print(f'{len(doc["tests"])} tests: {done - fail} passed, {fail} failed, {len(doc["tests"]) - done} not done.')
    return 1 if fail or done < len(doc['tests']) else 0


def main(argv=None):
    a = argparse.ArgumentParser(prog='blocktest', description='Bring-up tests for design blocks and boards. Rules only, no network.')
    a.add_argument('--lib', action='append', metavar='FOLDER', help='folder with *.kicad_blocks libraries (default: this repository). Can be repeated')
    s = a.add_subparsers(dest='cmd', required=True)
    p = s.add_parser('board', help='write the test file and the test sheet of a board')
    p.add_argument('schematic', help='root .kicad_sch of the board')
    p.add_argument('--supply', action='append', default=[], metavar='NET=VOLTS', help='voltage of a supply, or NET=MIN:NOMINAL:MAX. Can be repeated')
    p.add_argument('-o', '--out', help='test file (default: <board>.test.json beside the schematic)')
    p.add_argument('--check', action='store_true', help='only compare the test file with the schematic')
    p = s.add_parser('make', help='write or refresh the test files of design blocks')
    p.add_argument('blocks', nargs='*', help='block names (default: all)')
    p.add_argument('--like', metavar='BLOCK', help='start a new file from the tests of a similar block')
    p = s.add_parser('check', help='test files against the schematics')
    p.add_argument('blocks', nargs='*')
    p = s.add_parser('sheet', help='printable page of a test file')
    p.add_argument('file', help='a .test.json file or the name of a block')
    p.add_argument('-o', '--out')
    p = s.add_parser('results', help='judge a results file that was saved from a sheet')
    p.add_argument('tests')
    p.add_argument('results')
    s.add_parser('list', help='all design blocks and the state of their test files')
    o = a.parse_args(argv)
    try:
        lib = blocks.open_library(o.lib)
        if o.cmd == 'list':
            for n in sorted(lib.blocks):
                q = blocks.path_of(lib[n])
                print(f'{n:40} {files.load(q)["status"] if os.path.exists(q) else "no test file"}')
            return 0
        if o.cmd == 'sheet':
            q = blocks.path_of(lib[o.file]) if o.file in lib else o.file
            doc = files.load(q)
            bad = files.validate(doc)
            if bad:
                raise SystemExit('The test file is not valid: ' + bad[0])
            out = o.out or os.path.basename(q)[:-len('.json')] + '.html'
            with open(out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(sheet.render(doc))
            print('Written: ' + out)
            return 0
        return {'make': make, 'check': check, 'board': board, 'results': results}[o.cmd](lib, o)
    except (ValueError, OSError, json.JSONDecodeError) as x:
        print(f'Error: {x}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
