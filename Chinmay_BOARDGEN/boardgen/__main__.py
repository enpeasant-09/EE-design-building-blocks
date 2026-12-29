"""Command line: python -m boardgen <command>"""
import argparse
import json
import os
import sys

from .build import OutputError, digest, erc, generate, load, with_claude, write
from .catalog import CatalogError
from .form import FormError
from .optimize import headline
from .planner import PlanError
from .writer import WriteError


def main(argv=None):
    a = argparse.ArgumentParser(prog='boardgen', description='Turns a requirements form into a KiCad schematic. The board comes from fixed rules. Claude only proposes optimizations on an extra sheet.')
    a.add_argument('--lib', action='append', metavar='FOLDER', help='folder with *.kicad_blocks libraries (default: the repository around this tool). Can be repeated, the first match wins')
    sub = a.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('generate', help='write a KiCad project')
    g.add_argument('form')
    g.add_argument('-o', '--out', default='.', help='parent folder: the project goes into OUT/<project name>')
    g.add_argument('--replace', action='store_true', help='replace files that were edited after the last run (they are kept in a backup folder)')
    g.add_argument('--erc', action='store_true', help='also run the ERC of an installed KiCad')
    g.add_argument('--no-claude', action='store_true', help='do not ask Claude: the optimizations sheet then shows only what fixed rules find')
    g.add_argument('--ask-again', action='store_true', help='ask Claude again, although the project folder has an answer for this board')
    c = sub.add_parser('check', help='test a form without writing files')
    c.add_argument('form')
    s = sub.add_parser('serve', help='open the form in the browser')
    s.add_argument('-o', '--out', default=os.path.join(os.path.expanduser('~'), 'Documents', 'boardgen'))
    s.add_argument('--port', type=int, default=8765)
    s.add_argument('--no-browser', action='store_true')
    sub.add_parser('blocks', help='list the blocks the tool can place, and catalogue problems')
    o = a.parse_args(argv)
    try:
        cat = load(o.lib)
        if o.cmd == 'serve':
            from .server import serve
            return serve(cat, o.out, o.port, not o.no_browser)
        if o.cmd == 'blocks':
            for n, e in sorted(cat.entries.items(), key=lambda kv: (kv[1]['function'], cat.cost(kv[0]) if cat.available(kv[0]) else 99)):
                print(f'{e["function"]:20} {n:32} {"" if cat.available(n) else "not in the library folder"}'.rstrip())
            other = len(cat.lib.blocks) - sum(1 for n in cat.entries if n in cat.lib)
            print(f'\n{other} more blocks have no catalogue entry. They can be placed by name with "extra_blocks".')
            bad = cat.check()
            print('\n'.join(bad) or 'The catalogue matches the blocks.')
            return 1 if bad else 0
        with open(o.form, encoding='utf-8-sig') as f:
            doc = json.load(f)
        files, check, project = generate(doc, cat, with_claude(o.out, not o.no_claude, o.ask_again) if o.cmd == 'generate' else None)
        print(f'{project.name}: {check["stats"]["sheets"]} sheets, {check["stats"]["parts"]} parts, {check["stats"]["connections"]} planned connections')
        for i in project.plan.inst.values():
            print(f'  {i.name:14} {i.block}')
        for t, lst in (('Check these choices', project.plan.warnings), ('To do', project.actions), ('PROBLEMS', check['errors'])):
            if lst:
                print(f'\n{t}:')
                print('\n'.join('  - ' + x for x in lst))
        if project.advice:
            a = project.advice
            print(f'\nPossible optimizations. {headline(a)}')
            print('\n'.join(f'  - {p["change"]}: {p["saves"]}' for p in a['proposals']) or '  none')
            if 'tokens' in a:
                t = a['tokens']
                print(f'  ({a["through"]}: {t["input_tokens"]} tokens in, of which {t.get("cache_write_tokens", 0)} cache writes and {t.get("cache_read_tokens", 0)} cache reads, {t["output_tokens"]} out'
                      + (f', {t["list_price_usd"]:.3f} USD at list price' if 'list_price_usd' in t else '') + f'. {len(a["dropped"])} proposals dropped by the check)')
        print('\nResult', digest(files)[:16])
        if o.cmd == 'generate':
            folder = os.path.abspath(os.path.join(o.out, project.name))
            back = write(files, folder, o.replace)
            print('Written to', folder + (f' (old files in {back})' if back else ''))
            if o.erc:
                r = erc(folder, project)
                print('KiCad was not found, ERC skipped' if r is None else f'KiCad ERC: {sum(x[0] == "error" and not x[4] for x in r)} errors, {sum(x[4] for x in r)} optional inputs left open inside library blocks, '
                                                                                      f'{sum(x[0] == "warning" for x in r)} warnings (erc.json)')
                for x in r or ():
                    if x[0] == 'error' and not x[4]:
                        print('  -', *x[1:4])
        return 1 if check['errors'] else 0
    except FormError as x:
        print('The form has problems:\n' + '\n'.join('  - ' + p for p in x.problems), file=sys.stderr)
    except PlanError as x:
        print(f'No board meets this form: {x}\n' + '\n'.join('  - ' + p for p in x.details), file=sys.stderr)
    except json.JSONDecodeError as x:
        print(f'{getattr(o, "form", "")} is not valid JSON: {x}', file=sys.stderr)
    except (OutputError, CatalogError, WriteError, OSError) as x:
        print(x, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
