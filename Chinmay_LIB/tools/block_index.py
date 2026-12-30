"""Writes Chinmay_LIB/BLOCK_INDEX.md: one line per design block, read from the block files.
Run after every change to the blocks: python3 Chinmay_LIB/tools/block_index.py [repo root]
--check writes nothing and returns 1 when the index is out of date."""
import glob, json, os, re, sys
args = [a for a in sys.argv[1:] if a != '--check']
ROOT = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
STR = r'"((?:[^"\\]|\\.)*)"'
def body(t):
    """the sheet without lib_symbols"""
    i = t.find('(lib_symbols'); d = 0
    if i < 0: return t
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]', t[i:]):
        d += {'(': 1, ')': -1}.get(m[0], 0)
        if d == 0: return t[:i] + t[i + m.end():]
def prop(b, k): m = re.search(rf'\(property "{k}" {STR}', b); return m[1] if m else ''
def clean(s): return re.sub(r'\s+', ' ', s.replace('\\n', ' ').replace('|', '/')).strip()
def short(l, n): return ', '.join(l[:n]) + (f' +{len(l) - n} more' if len(l) > n else '')
def row(sch):
    t = body(open(sch, encoding='utf-8').read()); d = os.path.dirname(sch); n = os.path.basename(sch)[:-10]; j = f'{d}/{n}.json'
    info = json.load(open(j, encoding='utf-8')) if os.path.exists(j) else {}; f = info.get('fields', {})
    rails, main, dnp, count = set(), [], 0, {}
    for b in re.split(r'\(symbol\s*(?=\(lib_)', t)[1:]:
        lib = re.search(r'\(lib_id "([^"]*)"', b)[1]; ref = prop(b, 'Reference')
        if lib.startswith('power:') or ref.startswith('#'):
            if 'PWR_FLAG' not in lib: rails.add(prop(b, 'Value'))
            continue
        dnp += '(dnp yes)' in b or prop(b, 'Value').upper().startswith('DNP') or 'DNP' in prop(b, 'Value').upper().split()
        if re.match(r'(U|Q|Y|X|D|FL)\d*\??$', ref): v = prop(b, 'MPN1') or prop(b, 'MPN') or prop(b, 'Value'); main.append(v)
    main = sorted(set(main), key=main.index); own = f.get('MPN1', '')
    if own: main = [own] + [m for m in main if m != own]
    labels = sorted(set(re.findall(r'\((?:global_|hierarchical_)?label ' + STR, t)) - rails)
    desc = clean(info.get('description', '')); desc = re.split(r' Replicates block:|(?<=\.) Power ports? ', desc)[0]
    lay = 'yes' if os.path.exists(f'{d}/{n}.kicad_pcb') else 'no'
    return f"| {n} | {short(main, 3)} | {desc[:160]} | {short(labels, 12)} | {', '.join(sorted(rails))} | {dnp} | {lay} | {clean(f.get('Reuses', ''))} |"
def build():
    fam = {}
    for s in sorted(glob.glob(f'{ROOT}/Chinmay_*/*.kicad_blocks/*.kicad_block/*.kicad_sch')): fam.setdefault(os.path.relpath(s, ROOT).split(os.sep)[0], []).append(row(s))
    o = ['# Block index', '', 'Made by `tools/block_index.py`. Do not edit by hand. Search it for a function or a part before you draw a new block.', '', f'{sum(map(len, fam.values()))} blocks. "DNP" is the number of parts that are not fitted. "Nets" lists the net labels, internal ones included.']
    for k, r in fam.items(): o += ['', f'## {k} ({len(r)})', '', '| Block | Main parts | Function | Nets | Power ports | DNP | Layout | Reuses |', '|---|---|---|---|---|---|---|---|'] + r
    return '\n'.join(o) + '\n'
if __name__ == '__main__':
    p = f'{ROOT}/Chinmay_LIB/BLOCK_INDEX.md'; new = build()
    if '--check' in sys.argv: ok = os.path.exists(p) and open(p, encoding='utf-8').read() == new; print('index is', 'current' if ok else 'OUT OF DATE'); sys.exit(not ok)
    open(p, 'w', encoding='utf-8', newline='\n').write(new); print(new.count('\n| ') - new.count('\n| Block |'), 'blocks written')
