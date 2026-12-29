"""Schematic helpers for the analog and ADC design blocks (KiCad 10). Coordinates are in 2.54 mm units.
Wires that touch are joined: the writer splits them at every pin or wire end and adds the junctions."""
import sys, os; sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))      # common.py
import re, os, json, textwrap, collections
import common as C, sx
_rot0 = sx.rot
def _rot(x, y, a, mirror=None):                     # KiCad rotates first, then mirrors
    x, y = _rot0(x, y, a); return (x, -y) if mirror == 'x' else (-x, y) if mirror == 'y' else (x, y)
sx.rot = _rot
U = 2.54
SYMDIR = os.environ.get('KISYM', '/usr/share/kicad/symbols')
def P(value, fp, mfr, mpn, mfr2, mpn2, desc, ds='', ipn=''): return dict(value=value, fp=fp, mfr=mfr, mpn=mpn, mfr2=mfr2, mpn2=mpn2, desc=desc, ds=ds, ipn=ipn)
def _c(k, v, m, a, b, d, fp='0603C', m2='Samsung'): C.CAPS.setdefault(k, (v, fp, m, a, m2, b, d))
_c('CAP-0603-4P7-50V-C0G', '4.7pF', 'Murata', 'GRM1885C1H4R7CA01D', 'CL10C4R7CB8NNNC', '4.7pF 50V C0G 0603')
_c('CAP-0603-100P-50V-C0G', '100pF', 'Murata', 'GRM1885C1H101JA01D', 'CL10C101JB8NNNC', '100pF 50V C0G 0603')
_c('CAP-0603-1N-50V-C0G', '1nF', 'Murata', 'GRM1885C1H102JA01D', 'CL10C102JB8NNNC', '1nF 50V C0G 0603')
_c('CAP-0603-2N2-50V-C0G', '2.2nF', 'Murata', 'GRM1885C1H222JA01D', 'CL10C222JB8NNNC', '2.2nF 50V C0G 0603')
_c('CAP-0603-4N7-50V-C0G', '4.7nF', 'Murata', 'GRM1885C1H472JA01D', 'CL10C472JB8NNNC', '4.7nF 50V C0G 0603')
_c('CAP-0603-10N-50V-C0G', '10nF', 'Murata', 'GRM1885C1H103JA01D', 'C1608C0G1H103J080AA', '10nF 50V C0G 0603', m2='TDK')
CAP = {'2P2': 'CAP-0603-2P2-50V-C0G', '4P7': 'CAP-0603-4P7-50V-C0G', '100P': 'CAP-0603-100P-50V-C0G', '220P': 'CAP-0603-220P-50V-C0G', '1N': 'CAP-0603-1N-50V-C0G', '2N2': 'CAP-0603-2N2-50V-C0G',
       '4N7': 'CAP-0603-4N7-50V-C0G', '10NC': 'CAP-0603-10N-50V-C0G', '10N': 'CAP-0603-10N-50V-X7R', '100N': 'CAP-0603-100N-50V-X7R', '100NH': 'CAP-0603-100N-100V-X7R',
       '1U': 'CAP-0603-1U-16V-X7R', '1UH': 'CAP-0805-1U-50V-X7R', '10U': 'CAP-1206-10U-25V-X7R', '220N': 'CAP-0603-330N-16V-X7R'}
def c(k): return C.cap_fields(CAP[k])
def r(o): d = C.r_fields(o); d['fp'] = C.FP['0603R']; return d
E24 = {10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91}
def r01(o):
    """0.1 % 25 ppm thin film 0603"""
    d = C.r_disp(o); yc = re.sub(r'^([\d.]+)([kMR])$', lambda m: m[1].replace('.', m[2].upper()) if '.' in m[1] else m[1] + m[2].upper(), d)
    m, e = float(o), 0
    while m >= 1000: m /= 10; e += 1
    while m < 100: m *= 10; e -= 1
    m = round(m); pc = f'{m // 10}{e + 1}' if m % 10 == 0 and m // 10 in E24 else f'{m}{e}'
    return P(d + ' 0.1%', C.FP['0603R'], 'Yageo', f'RT0603BRD07{yc}L', 'Panasonic', f'ERA-3AEB{pc}V', f'{d} 0.1% 25ppm thin film 0603')
def _raw(lib, name, _t={}):
    t = _t.setdefault(lib, open(f'{SYMDIR}/{lib}.kicad_sym', encoding='utf-8').read()); i = t.index(f'\n\t(symbol "{name}"') + 2; return t[i:t.index('\n\t)', i) + 3]
EXTRA = {}                                          # lib_id -> body, for symbols this library adds
def stock(lib_id):
    if lib_id in EXTRA: return EXTRA[lib_id]
    lib, name = lib_id.split(':'); b = _raw(lib, name); m = re.search(r'\(extends "([^"]+)"\)', b)
    if m:
        base = m[1]; src = b; kid = dict(re.findall(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', b)); b = _raw(lib, base); assert '(extends' not in b
        b = b.replace(f'(symbol "{base}', f'(symbol "{name}'); b = re.sub(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', lambda k: f'(property "{k[1]}" "{kid.get(k[1], k[2])}"', b)
        for k in kid:
            if f'(property "{k}"' not in b:
                i = src.index(f'\n\t\t(property "{k}"'); j = src.index('\n\t\t)', i) + 4; h = b.index('\n\t\t(symbol "'); b = b[:h] + src[i:j] + b[h:]
    return b.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)

class Sch(sx.Sheet):
    def __init__(s, name, ann, paper='A4', vdd='VDDA'):
        super().__init__(name, paper); s.ann, s.cnt, s.segs, s.vdd = ann, {}, [], vdd
    def uid(s, *k): s.n += 1; return sx.U(s.name, s.n)
    def ref(s, p): s.cnt[p] = s.cnt.get(p, 0) + 1; return f'{p}{s.cnt[p]}' if s.ann else p + '?'
    def sym(s, lib_id, pre, x, y, d, a=0, m=None, unit=1, ref=None, ra=None, va=None, dnp=False):
        """returns pin -> (x, y) in units"""
        if lib_id not in s.libs: s.add_lib(lib_id, stock(lib_id))
        pr = {'Manufacturer': d['mfr'], 'MPN1': d['mpn'], 'MFR2': d['mfr2'], 'MPN2': d['mpn2'], 'IPN': d['ipn']}
        f = lambda t: (t[0] * U, t[1] * U, t[2] if len(t) > 2 else 0, t[3] if len(t) > 3 else 'left')
        e = s.place(lib_id, x * U, y * U, ref or s.ref(pre), d['value'], pr, unit=unit, a=a, mirror=m, dnp=dnp, fp=d['fp'], ds=d['ds'] if 'ds' in d else '', descr=d['desc'], ref_at=f(ra), val_at=f(va))
        return {k: (round(v[0] / U, 3), round(v[1] / U, 3)) for k, v in e.items()}
    def place(s, lib_id, *a, **k):
        if lib_id not in s.libs: s.add_lib(lib_id, stock(lib_id))
        return super().place(lib_id, *a, **k)
    def W(s, *p): s.segs += [(a, b) for a, b in zip(p, p[1:]) if a != b]
    def _two(s, lib, pre, d, x, y, vert, a0, dnp=False, left=False):
        if vert:
            xx, j = (x - 1, 'right') if left else (x + 1, 'left'); g = (a0 % 180)
            jj = {'left': 'left', 'right': 'right'}[j]
            if a0 == 90: jj = {'left': 'right', 'right': 'left'}[j]
            s.sym(lib, pre, x, y + 1.5, d, a=a0, ra=(xx, y + 1, g, jj), va=(xx, y + 2, g, jj), dnp=dnp); return (x, y + 3)
        s.sym(lib, pre, x + 1.5, y, d, a=a0, ra=(x + 1.5, y - 2, a0 % 180, None), va=(x + 1.5, y - 1.1, a0 % 180, None), dnp=dnp); return (x + 3, y)
    KIND = {'R': ('Device:R', 'R', 0, 90), 'C': ('Device:C', 'C', 0, 90), 'Z': ('Device:D_Zener', 'D', 270, 0), 'T': ('Device:D_TVS', 'D', 270, 0), 'F': ('Device:Polyfuse', 'F', 0, 90), 'TH': ('Device:Thermistor_NTC', 'TH', 0, 90), 'FB': ('Device:FerriteBead', 'FB', 0, 90)}
    def V(s, k, d, x, y, **o): l, p, v, h = s.KIND[k]; return s._two(l, p, d, x, y, True, v, **o)
    def H(s, k, d, x, y, **o): l, p, v, h = s.KIND[k]; return s._two(l, p, d, x, y, False, h, **o)
    def G(s, x, y): s.power('GND', x * U, y * U)
    def PW(s, x, y, n=None): s.power(n or s.vdd, x * U, y * U, kind='vcc')
    def L(s, n, x, y, a=0): s.label(n, x * U, y * U, a)
    def cg(s, d, x, y, **o): s.V('C', d, x, y, **o); s.G(x, y + 3)
    def rg(s, d, x, y, **o): s.V('R', d, x, y, **o); s.G(x, y + 3)
    def head(s, t, x, y): s.text(t, x * U, y * U, 1.8)
    def note(s, t, x, y, w=110): s.text('\n'.join(textwrap.fill(l, w) if l else '' for l in t.strip().split('\n')), x * U, y * U)
    # ---- cells
    def amp1(s, lib, d, x, y, vp=None):
        p = s.sym(lib, 'U', x, y, d, ra=(x + .6, y - 3), va=(x + .6, y - 2.1)); s.W((x - 1, y - 3), (x - 1, y - 4))
        if vp: s.L(vp, x - 1, y - 4)
        else: s.PW(x - 1, y - 4)
        s.G(x - 1, y + 3); return p
    def ampn(s, lib, d, spots, pw, caps=('100N', '1U'), vp=None):
        """multi-unit op amp: spots = (x, y) per unit, pw = (x, y) of the supply unit"""
        rf = s.ref('U')
        for i, (x, y) in enumerate(spots): s.sym(lib, 'U', x, y, d, unit=i + 1, ref=rf, ra=(x + .6, y - 3), va=(x + .6, y - 2.1))
        x, y = pw; p = s.sym(lib, 'U', x, y, d, unit=len(spots) + 1, ref=rf, ra=(x + 1.2, y - .5), va=(x + 1.2, y + .5))
        q = min(p.values(), key=lambda t: t[1]); b = max(p.values(), key=lambda t: t[1]); s.G(*b); s.W(q, (q[0], y - 4)); s.PW(q[0], y - 4); s.dec(x + 9, y - 4, caps)
    def dec(s, x, y, caps, net=None):
        s.PW(x, y, net); s.W((x, y), (x, y + 1))
        for i, k in enumerate(caps): s.cg(c(k), x + 5 * i, y + 1); s.W((x, y + 1), (x + 5 * i, y + 1))
    def follow(s, x, y, f=3): s.W((x + 3, y), (x + 3, y + f), (x - 4, y + f), (x - 4, y + 1), (x - 3, y + 1))
    def fb(s, xl, yt, xr, yo, y0, parts):
        """feedback parts stacked between the left bus (summing node) and the right bus (output)"""
        ye = y0 + 4 * (len(parts) - 1); m = round((xl + xr) / 2 * 2) / 2 - 1.5
        for i, (k, d) in enumerate(parts): y = y0 + 4 * i; s.H(k, d, m, y); s.W((xl, y), (m, y)); s.W((m + 3, y), (xr, y))
        s.W((xl, yt), (xl, ye)); s.W((xr, yo), (xr, ye))
    def outrc(s, x, y, ro, co, lab):
        s.W((x, y), (x + 2, y)); s.H('R', r(ro), x + 2, y); s.W((x + 5, y), (x + 9, y)); s.cg(c(co), x + 7, y); s.L(lab, x + 9, y)
    def inp(s, lab, x, y, to): s.L(lab, x, y, 180); s.W((x, y), (to, y))
    def clamp(s, d, x, y):
        s.sym('Device:D_Dual_Series_AKC', 'D', x + 2, y, d, a=90, m='y', ra=(x + 3.2, y + 1.3, 90, 'right'), va=(x + 3.2, y + 2.2, 90, 'right')); s.PW(x + 2, y - 3); s.G(x + 2, y + 3)
    # ---- join and write
    def write(s, path):
        S = {tuple(sorted((tuple(round(k, 3) for k in a), tuple(round(k, 3) for k in b)))) for a, b in s.segs}
        for a, b in S: assert a[0] == b[0] or a[1] == b[1], ('diagonal', s.name, a, b)
        pins = collections.Counter((round(x / U, 3), round(y / U, 3)) for x, y, *_ in s.netpins)
        pts = {p for g in S for p in g} | set(pins) | {(round(x / U, 3), round(y / U, 3)) for _, x, y in s.labels}
        out = set()
        for a, b in S:
            on = sorted(p for p in pts if (a[0] == b[0] == p[0] and a[1] <= p[1] <= b[1]) or (a[1] == b[1] == p[1] and a[0] <= p[0] <= b[0])); out |= set(zip(on, on[1:]))
        deg = collections.Counter(p for g in out for p in g)
        for a, b in sorted(out): s.wire([(a[0] * U, a[1] * U), (b[0] * U, b[1] * U)])
        for p in sorted(deg):
            if deg[p] + pins[p] >= 3: s.junction(p[0] * U, p[1] * U)
        return super().write(path)
