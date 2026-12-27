"""Annotated copy of an unannotated design block, for layout and ERC only: python3 annotate_twin.py <in.kicad_sch> <out.kicad_sch>
Numbers R?, C?, ... in file order. The block itself stays unannotated; symbol uuids are kept, so the layout stays linked to it."""
import re, sys
t = open(sys.argv[1], newline='').read(); n = {}; out = []; i = 0
for m in re.finditer(r'\n\s*\(symbol\s+\(lib_id', t):                     # placed symbols only
    d = 0; q = False; k = m.start() + 1
    while t[k] != '(': k += 1
    while True:
        c = t[k]
        if c == '"' and t[k - 1] != '\\': q = not q
        elif not q: d += (c == '(') - (c == ')')
        k += 1
        if d == 0 and c == ')': break
    s = t[m.start():k]; r = re.search(r'\(property\s+"Reference"\s+"([A-Z]+)\?"', s)
    if r: n[r[1]] = n.get(r[1], 0) + 1; s = s.replace(f'"{r[1]}?"', f'"{r[1]}{n[r[1]]}"')
    out += [t[i:m.start()], s]; i = k
open(sys.argv[2], 'w', newline='').write(''.join(out) + t[i:])
