"""The complete run: form in, project folder out."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

from . import form as formlib, optimize
from .catalog import Catalog
from .library import Library
from .planner import make_plan
from .report import plan_json, report
from .verify import verify
from .writer import Project

MANIFEST = 'boardgen.manifest.json'


class OutputError(Exception):
    pass


def default_library():
    """The repository that contains this tool, if it holds design-block libraries."""
    d = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return [d]


def load(roots=None):
    roots = roots or default_library()
    for r in roots:
        if not os.path.isdir(r):
            raise OutputError(f'{r} is not a folder')
    lib = Library(roots)
    if not lib.blocks:
        raise OutputError('No design blocks (*.kicad_blocks folders) were found in ' + ', '.join(roots))
    return Catalog(lib)


def generate(doc, catalog, advise=None):
    """Returns ({file: text}, check, project). The board depends only on the form and the library.

    advise: a function that takes the finished project and returns the content of the "Possible optimizations" sheet.
    """
    form = formlib.parse(doc, catalog)
    project = Project(make_plan(catalog, form), form, catalog).build()
    if advise:
        project.add_advice(advise(project))
    files = project.files()
    check = verify(files, project, project.plan, catalog)
    files['plan.json'] = plan_json(project, check)
    files['report.html'] = report(project, check)
    if project.advice:
        files[optimize.FILE] = json.dumps(project.advice, indent=2, ensure_ascii=False) + '\n'
    return files, check, project


def with_claude(out, use_claude=True, again=False):
    """For generate(): asks Claude for optimizations, or uses the answer that is saved in the project folder below out."""
    return lambda project: optimize.advise(project, os.path.join(out, project.name), use_claude, again)


def digest(files):
    return hashlib.sha256(''.join(f'{n}\0{hashlib.sha256(t.encode()).hexdigest()}\n' for n, t in sorted(files.items())).encode()).hexdigest()


def _hash(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def write(files, folder, replace=False):
    """Writes the project. Files that somebody edited after the last run are never overwritten without a backup."""
    man = os.path.join(folder, MANIFEST)
    old = {}
    if os.path.exists(man):
        with open(man, encoding='utf-8') as f:
            old = json.load(f)['files']
    names = set(files) | set(old)
    edited = sorted(n for n in names if os.path.exists(os.path.join(folder, n)) and _hash(os.path.join(folder, n)) != old.get(n)
                    and not (n in files and _hash(os.path.join(folder, n)) == hashlib.sha256(files[n].encode()).hexdigest()))
    backup = None
    if edited:
        if not replace:
            raise OutputError(f'{len(edited)} files in {folder} were changed after they were generated, for example {edited[0]}. '
                              'Use another project name or folder, or choose to replace them (the old files are kept in a backup folder).')
        k = 1
        while os.path.exists(os.path.join(folder, f'backup-{k}')):
            k += 1
        backup = os.path.join(folder, f'backup-{k}')
        for n in edited:
            os.makedirs(os.path.dirname(os.path.join(backup, n)), exist_ok=True)
            shutil.copy2(os.path.join(folder, n), os.path.join(backup, n))
    for n in sorted(set(old) - set(files)):
        # sheets of blocks that are no longer on the board. The names come from a file, so stay inside the folder.
        if re.fullmatch(r'sheets/[A-Za-z0-9_-]+\.kicad_sch', n) and os.path.exists(os.path.join(folder, n)):
            os.remove(os.path.join(folder, n))
    for n, t in files.items():
        p = os.path.join(folder, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(t)
    with open(man, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'files': {n: hashlib.sha256(t.encode()).hexdigest() for n, t in sorted(files.items())}}, f, indent=1)
        f.write('\n')
    return backup


def kicad_cli():
    """kicad-cli next to KiCad's own Python, in the usual Windows folder, or on the PATH."""
    exe = 'kicad-cli.exe' if os.name == 'nt' else 'kicad-cli'
    near = os.path.join(os.path.dirname(sys.executable), exe)
    if os.path.exists(near):
        return near
    base = os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'KiCad')
    if os.name == 'nt' and os.path.isdir(base):
        for v in sorted(os.listdir(base), key=lambda s: [int(x) for x in re.findall(r'\d+', s)], reverse=True):
            p = os.path.join(base, v, 'bin', exe)
            if os.path.exists(p):
                return p
    return shutil.which('kicad-cli')


def erc(folder, project, cli=None):
    """Runs KiCad's own ERC. Returns [(severity, type, sheet, text, inside a block)] or None when KiCad was not found.

    "inside a block" marks messages about the library block itself: optional input pins that it leaves open on purpose, such as
    straps with an internal pull-up, and two power pins of one part that belong together, such as VCAP. The plan does not touch those nets, so the same message appears on the block by itself.
    """
    name = project.name
    cli = cli or kicad_cli()
    if not cli:
        return None
    out = os.path.join(folder, 'erc.json')
    r = subprocess.run([cli, 'sch', 'erc', '--severity-all', '--format', 'json', '-o', out, os.path.join(folder, name + '.kicad_sch')], capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        raise OutputError('KiCad ERC did not run: ' + (r.stderr or r.stdout).strip()[-300:])
    with open(out, encoding='utf-8') as f:
        doc = json.load(f)
    used = project.planned_pins()
    out = []
    for s in doc['sheets']:
        for v in s['violations']:
            text = '; '.join(i['description'] for i in v['items'])
            m = re.match(r'Symbol (\S+) Pin (\S+) ', text)
            one_part = len({re.match(r'Symbol (\S+) |', i['description'])[1] for i in v['items']}) == 1       # two output pins of one part, joined in its block
            out.append((v['severity'], v['type'], s['path'], text, bool(m and (v['type'] == 'pin_not_driven' and (m[1], m[2]) not in used or v['type'] == 'pin_to_pin' and one_part))))
    return out
