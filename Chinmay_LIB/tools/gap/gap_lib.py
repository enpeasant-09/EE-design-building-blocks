"""Drawing helpers for the gap-filling design blocks: an IC with a one-line spec per pin, plus wired passive cells that also record
which pad has to sit next to which IC pin (used by the layout generator). Units are 2.54 mm, as in tools/analog/anasch.py."""
import glob, os, sys, json, re, math
_H = os.path.dirname(os.path.abspath(__file__)); sys.path[1:1] = [_H, os.path.join(_H, '..', 'analog'), os.path.join(_H, '..', 'timer'), os.path.join(_H, '..')]
from anasch import *
from anasch import _c
import anasch, sx, common as C, timer_blocks as T
for k, v in {'10P': 'CAP-0603-10P-50V-C0G', '22P': 'CAP-0603-20P-50V-C0G', '330P': 'CAP-0603-330P-50V-C0G', '22N': 'CAP-0603-22N-50V-X7R', '10NH': 'CAP-0603-10N-100V-X7R', '470N': 'CAP-0603-470N-16V-X7R',
             '2U2': 'CAP-0603-2U2-10V-X7R', '4U7': 'CAP-0603-4U7-10V-X5R', '2U2H': 'CAP-1210-2U2-100V-X7R', '10UH': 'CAP-1210-10U-50V-X7R', '22U': 'CAP-1210-22U-25V-X7R', '47U': 'CAP-1210-47U-10V-X7R', '1NHV': 'CAP-1206-1N-2KV-X7R'}.items(): CAP[k] = v
_c('CAP-0603-330P-50V-C0G', '330pF', 'Murata', 'GRM1885C1H331JA01D', 'CL10C331JB8NNNC', '330pF 50V C0G 0603')
_c('CAP-0603-10N-100V-X7R', '10nF', 'Murata', 'GRM188R72A103KA01D', 'CL10B103KC8NNNC', '10nF 100V X7R 0603')
_c('CAP-1206-1N-2KV-X7R', '1nF 2kV', 'Yageo', 'CC1206KKX7RDBB102', 'C1206C102KGRACTU', '1nF 2kV X7R 1206', fp='1206C', m2='KEMET')
cc = lambda k: k if isinstance(k, dict) else c(k)
rr = lambda k: k if isinstance(k, dict) else r(k)
tl = lambda t: math.ceil(len(t) * .47)                       # text width in whole units
class B(T.S):
    KIND = {**Sch.KIND, 'L': ('Device:L', 'L', 0, 90), 'FU': ('Device:Fuse', 'F', 0, 90), 'CP': ('Device:C_Polarized', 'C', 0, 90)}
    def __init__(s, n, a, pfx='', paper='A4', vdd='VDD'):
        super().__init__(n, a, paper=paper, vdd=vdd); s.pfx, s.pairs, s.last, s.note_y = pfx, [], None, None
    def place(s, lib_id, x, y, ref, value, pr=None, **k):
        if not lib_id.startswith('power:'): s.last = ref
        if pr and pr.get('MPN1'): pr = {**pr, 'Cost': 'TBD'}
        return super().place(lib_id, x, y, ref, value, pr, **k)
    def nm(s, n): return n[1:] if n[0] == '=' else s.pfx + n     # '=NAME' keeps the name without the block prefix
    def end(s, n, x, y, side):
        """net end: G ground, ^NET supply port, otherwise a label. side = l r u d (where the text goes)"""
        if n == 'G' or n[0] == '^' or n == 'GND_ISO':
            g = n[0] == 'G'; net = 'GND' if n == 'G' else n.lstrip('^'); lid = 'power:GND' if g else 'power:+3V3'
            if side in 'ud': a = 180 if (side == 'd') != g else 0; va = (x * U, (y + (1.5 if side == 'd' else -1.5)) * U, 0, None)
            else:                                                # field angles add to the symbol angle: 90 keeps the text horizontal, and a = 90 swaps the justification
                a = {'l': 270 if g else 90, 'r': 90 if g else 270}[side]; j = 'left' if side == 'r' else 'right'
                if a == 90: j = {'left': 'right', 'right': 'left'}[j]
                va = ((x + (1.3 if side == 'r' else -1.3)) * U, y * U, 90, j)
            s.place(lid, x * U, y * U, '#PWR?', net, a=a, val_at=va); s.ports.append((net, round(x * U, 4), round(y * U, 4)))
        else: s.L(s.nm(n), x, y, 180 if side == 'l' else 0)
    def ic(s, lib, d, x, y, spec, pre='U', stub=2, ra=None, va=None):
        """spec: pin number -> nc | G | ^NET | label | None (wired by hand). Returns pin -> (x, y)"""
        if lib not in s.libs: s.add_lib(lib, stock(lib))
        pm = s.pinmaps[lib]; rects = re.findall(r'\(rectangle\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)', s.libs[lib]); L0 = min([min(float(q[0]), float(q[2])) / U for q in rects] + [-2]); T0 = -max([max(float(q[1]), float(q[3])) / U for q in rects] + [2])
        tops = [v[0] / U for v in pm.values() if v[2] == 270]; room = (max(tops) if tops else L0 - 1) + 1; X = x + (L0 if tops and min(tops) - L0 > tl(d['value']) + .3 else room)          # name above the body, clear of the supply pins on top
        p = s.sym(lib, pre, x, y, d, ra=ra or (X, y + T0 - 1.7), va=va or (X, y + T0 - .8)); s.icref = s.last; done = set(); grp = {}
        port = {(pm[n][2], p[n][1]): tl(v if v != 'G' else 'GND') + 3 for k, v in spec.items() if v and (v[0] in '^G') for n in str(k).split(',') if pm[n][2] in (0, 180)}
        for k, v in spec.items():
            for n in str(k).split(','):
                if v is None or p[n] in done: continue
                done.add(p[n]); X, Y = p[n]; a = pm[n][2]
                if v == 'nc': s.nc1((X, Y)); continue
                if a in (270, 90): grp.setdefault((a, v), []).append((X, Y)); continue
                q = -1 if a == 0 else 1; st = 1 if v[0] in '^G' else max([stub] + [port.get((a, Y + k), 0) for k in (-1, 1)]); s.W((X, Y), (X + q * st, Y)); s.end(v, X + q * st, Y, 'l' if q < 0 else 'r')
        for a in (270, 90):
            q = -1 if a == 270 else 1
            for i, ((_, v), P_) in enumerate(sorted(((k, v) for k, v in grp.items() if k[0] == a), key=lambda t: min(t[1])[0])):
                h = 1 + 4 * i; P_.sort(); X0, Y0 = P_[0]
                for X, Y in P_: s.W((X, Y), (X, Y + q * h)); s.W((X0, Y0 + q * h), (X, Y0 + q * h))
                s.end(v, X0, Y0 + q * h, 'u' if q < 0 else 'd')
        assert not set(p) - {n for k in spec for n in str(k).split(',')}, (s.name, 'pins without a spec', set(p) - {n for k in spec for n in str(k).split(',')})
        return p
    # ---- flowing cells
    def flow(s, x0, y0, x1, h=10): s.f = [x0, y0, x0, x1, h]
    def cell(s, w):
        x0, y, x, x1, h = s.f
        if x + w > x1 and x > x0: x, y = x0, y + h
        s.f[1], s.f[2] = y, x + w; return x, y
    def nl(s, dy=0): s.f[1] += s.f[4] + dy; s.f[2] = s.f[0]
    def sec(s, t):
        if s.f[2] > s.f[0]: s.nl()
        s.text(t, s.f[0] * U, s.f[1] * U, 1.5); s.f[1] += 2.5
    def pin(s, pad, at, w=2):
        """at: 'U1.5', or '5' for the last IC"""
        if at:
            r_, p_ = at.split('.') if '.' in at else (s.icref, at); s.pairs.append((s.last, pad, r_, p_, w))
    def dc(s, net, caps, at=None, gnd='G', w=4):
        """decoupling: supply port, capacitors in parallel, ground. at = IC pin or list of pins, one per capacitor"""
        x, y = s.cell(5 * len(caps) + 1.5); x += 2; y += 2; s.end(net, x, y, 'u'); s.W((x, y), (x + 5 * (len(caps) - 1), y)); at = at if isinstance(at, list) else [at] * len(caps)
        for i, k in enumerate(caps):
            d = cc(k); s.V('CP' if d.get('pol') else 'C', d, x + 5 * i, y, dnp=bool(d.get('dnp'))); s.pin('1', at[i], w if i == 0 or at[i] != at[0] else 1.2); s.end(gnd, x + 5 * i, y + 3, 'd')
    def v2(s, top, kind, d, bot, at=None, pad=None, dnp=False, w=2):
        """one vertical part between two nets"""
        lab = max([tl(s.nm(n)) for n in (top, bot) if n[0] not in '^G'] + [0]); x, y = s.cell(max(5.5, lab + 3)); x += 1.5; y += 2
        if top[0] == '^': s.end(top, x, y, 'u')
        else: s.end(top, x, y, 'r')
        if kind == 'S': s.dio(x, y, d, 270); s.last_pad = 1                 # Schottky, cathode on top
        elif kind == 'Z': s.V('Z', d, x, y)
        else: s.V(kind, d, x, y, dnp=dnp)
        s.pin(pad or ('2' if top[0] == '^' else '1'), at, w)
        if bot in ('G', 'GND_ISO') or bot[0] == '^': s.end(bot, x, y + 3, 'd')
        else: s.W((x, y + 3), (x, y + 4)); s.end(bot, x, y + 4, 'r')
    def pu(s, lab, o=10e3, net=None, dnp=False, at=None, w=1): s.v2('^' + (net or s.vdd), 'R', rr(o), lab, at, dnp=dnp, w=w)
    def pd(s, lab, o=10e3, dnp=False, at=None, w=1): s.v2(lab, 'R', rr(o), 'G', at, dnp=dnp, w=w)
    def sh(s, lab, k, at=None, w=3, gnd='G', dnp=False): s.v2(lab, 'C', cc(k), gnd, at, '1', dnp=dnp, w=w)
    def ser(s, a, k, b, d, at=None, pad='1', dnp=False, w=2):
        la, lb = [1 if n[0] == '^' or n == 'G' else tl(s.nm(n)) for n in (a, b)]; x, y = s.cell(la + lb + 7.5); x += la + 1.5; y += 4
        s.W((x, y), (x + 1, y)); s.end(a, x, y, 'l'); s.H(k, d, x + 1, y, dnp=dnp); s.pin(pad, at, w); s.W((x + 4, y), (x + 5, y)); s.end(b, x + 5, y, 'r')
    def div(s, top, r1, lab, r2, bot='G', cap=None, at=None, dnp1=False, dnp2=False, w=1.5):
        """divider or strap: top - r1 - label - r2 - bottom"""
        x, y = s.cell(max(tl(s.nm(lab)) + 3, 6) + (5 if cap else 0)); x += 1.5; s.end(top, x, y, 'u' if top[0] == '^' else 'r'); s.V('R', rr(r1), x, y, dnp=dnp1); s.pin('2', at, w); s.W((x, y + 3), (x, y + 4)); s.V('R', rr(r2), x, y + 4, dnp=dnp2); s.pin('1', at, w); s.end(bot, x, y + 7, 'd')
        if cap: s.W((x, y + 3.5), (x + 5, y + 3.5), (x + 5, y + 4)); s.V('C', cc(cap), x + 5, y + 4); s.pin('1', at, 2); s.G(x + 5, y + 7); s.W((x + 5, y + 3.5), (x + 6, y + 3.5)); s.end(lab, x + 6, y + 3.5, 'r')
        else: s.W((x, y + 3.5), (x + 1, y + 3.5)); s.end(lab, x + 1, y + 3.5, 'r')
    def strap(s, lab, at=None): s.div('^' + s.vdd, 10e3, lab, 0, dnp1=True, at=at, w=.6)
    def rc(s, a, ro, b, k, at=None, w=2):
        """series resistor, then a capacitor to GND at b (the IC side)"""
        la, lb = tl(s.nm(a)), tl(s.nm(b)); x, y = s.cell(la + lb + 11); x += la + 1; y += 3
        s.end(a, x, y, 'l'); s.W((x, y), (x + 1, y)); s.H('R', rr(ro), x + 1, y); s.pin('2', at, w / 2); s.W((x + 4, y), (x + 8, y)); s.cg(cc(k), x + 5, y); s.pin('1', at, w); s.end(b, x + 8, y, 'r')
    def table(s, title, head, rows, x, y, w):
        s.text(title, x * U, y * U, 1.8); y += 2.2
        for i, rw in enumerate([head] + rows):
            X = x
            for t, ww in zip(rw, w): s.text(str(t), X * U, (y + i * 1.35) * U); X += ww
        return y + (len(rows) + 1) * 1.35

def custom(lib, sd):
    """register an own symbol (sx.SymDef)"""
    EXTRA[f'{lib}:{sd.name}'] = sd.body(lib); return f'{lib}:{sd.name}'
def renamed(new, base, d, pins=None):
    """own copy of a stock symbol under another name; pins: number -> (name, type)"""
    b = stock(base); old = base.split(':')[1]; lib, nm = new.split(':'); b = b.replace(f'(symbol "{base}"', f'(symbol "{new}"', 1).replace(f'(symbol "{old}_', f'(symbol "{nm}_')
    for f, v in (('Value', d['value']), ('Datasheet', d['ds']), ('Description', d['desc']), ('Footprint', d['fp'])): b = re.sub(rf'(\(property "{f}" )"(?:[^"\\]|\\.)*"', lambda m: m[1] + json.dumps(v), b, count=1)
    for n, (name, typ) in (pins or {}).items():
        i = b.index(f'(number "{n}"'); j = b.rindex('(pin ', 0, i); seg = b[j:i]; seg = re.sub(r'^\(pin \w+', f'(pin {typ}', seg); seg = re.sub(r'\(name "[^"]*"', f'(name "{name}"', seg); b = b[:j] + seg + b[i:]
    EXTRA[new] = b; return new
def emit(blocks, root, twin):
    pairs = {}
    for n, (fam, fn, notes, descr, kw) in blocks.items():
        for ann, d in ((False, f'{root}/Chinmay_{fam}/Chinmay_{fam}.kicad_blocks/{n}.kicad_block'), (True, twin)):
            os.makedirs(d, exist_ok=True); s = fn(n, ann); yb = s.note_y or max(p[1] for p in s.netpins) / U + 5
            s.head(n, 12, 7); s.note(notes, 12, yb, 130 if s.paper == 'A4' else 170); s.write(f'{d}/{n}.kicad_sch')
        pairs[n] = s.pairs; p = s.main; d = f'{root}/Chinmay_{fam}/Chinmay_{fam}.kicad_blocks/{n}.kicad_block'
        import opamp_blocks as O
        j = {'description': descr + '. ' + O.ports(f'{d}/{n}.kicad_sch'), 'keywords': kw, 'fields': {'MPN1': p['mpn'], 'Manufacturer': p['mfr'], 'MPN2': p['mpn2'], 'Package': p['fp'].split(':')[1].split('_')[0]}}
        open(f'{d}/{n}.json', 'w').write(json.dumps(j, indent=2) + '\n')
    symlibs(root, {m for n, (fam, *_) in blocks.items() for m in re.findall(r'\(lib_id "([^"]+)"', open(f'{root}/Chinmay_{fam}/Chinmay_{fam}.kicad_blocks/{n}.kicad_block/{n}.kicad_sch', encoding='utf-8').read())})
    json.dump(pairs, open(f'{twin}/pairs.json', 'w'), indent=0); print(len(blocks), 'blocks')
def symlibs(root, used):
    """write the own symbols into the family symbol libraries; an existing library keeps its other symbols"""
    for lib in sorted({k.split(':')[0] for k in EXTRA}):
        syms = {k.split(':')[1]: v.replace(f'(symbol "{k}"', f'(symbol "{k.split(":")[1]}"', 1).strip() for k, v in EXTRA.items() if k.startswith(lib + ':') and k in used}
        p = next((q for q in sorted(glob.glob(f'{root}/*/{lib}.kicad_sym'))), f'{root}/{lib}/{lib}.kicad_sym'); have = open(p, encoding='utf-8').read().rstrip() if os.path.exists(p) else '(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n)'
        add = [b for n, b in syms.items() if f'(symbol "{n}"' not in have]
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if add: open(p, 'w', encoding='utf-8', newline='\n').write(have[:-1].rstrip() + '\n' + '\n'.join('\t' + a for a in add) + '\n)\n'); print(p, len(add), 'symbols added')
