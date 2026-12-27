import sys, os, json, uuid, re, shutil
sys.path.insert(0, '/home/claude/buck/gen'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xtal_blocks as XB, common as CM, gen
from gen import q, eff
import pcie_eth_parts as PT
U = XB.U; LIBS = XB.LIBS
CM.CAPS['CAP-0603-20P-50V-C0G'] = ('20pF','0603C','Murata','GRM1885C1H200JA01D','Samsung','CL10C200JB8NNNC','20pF 50V C0G 0603')
CM.CAPS['CAP-0603-470P-50V-C0G'] = ('470pF','0603C','Murata','GRM1885C1H471JA01D','Samsung','CL10C471JB8NNNC','470pF 50V C0G 0603')
OUT = '/home/claude/pcie_eth/out'
PW = {'VDD33','VDD18','VDDIO','VDD2P5','VDD1P0','VDD1P8','VDD12','VDDCR'}

def lib_symbol(libname, p):
    pins = p['pins']; side = lambda s: [x for x in pins if x[3] == s]
    L, R, T, B = side('L'), side('R'), side('T'), side('B')
    maxn = max(len(L), len(R), 1)
    tn = 1.15 * max([len(x[1]) for x in T] + [0]); bn = 1.15 * max([len(x[1]) for x in B] + [0])
    topOff = 5.08 * -(-tn // 5.08) if T else 0; botOff = 5.08 * -(-bn // 5.08) if B else 0
    H = max(10.16, 2.54 * (maxn + 1) + topOff + botOff); H = 5.08 * -(-H // 5.08)
    ml = max([len(x[1]) for x in L] + [0]); mr = max([len(x[1]) for x in R] + [0])
    W = max(25.4, 5.08 * (max(len(T), len(B)) + 1), 1.4 * (ml + mr) + 6)
    W = 5.08 * -(-W // 5.08)
    ln = 5.08; out = []
    def pin(x, nm, num, t, a, ln=ln):
        return (f'(pin {t} line (at {x[0]:.2f} {x[1]:.2f} {a}) (length {ln}) (name {q(nm)} (effects (font (size 1.27 1.27)))) '
                f'(number {q(num)} (effects (font (size 1.27 1.27)))))')
    for i, x in enumerate(L): out.append(pin((-W/2 - ln, H/2 - topOff - 2.54*(i+1)), x[1], x[0], x[2], 0))
    for i, x in enumerate(R): out.append(pin((W/2 + ln, H/2 - topOff - 2.54*(i+1)), x[1], x[0], x[2], 180))
    n = len(T)
    for i, x in enumerate(T): out.append(pin(((i-(n-1)/2)*5.08, H/2 + ln), x[1], x[0], x[2], 270))
    n = len(B)
    for i, x in enumerate(B): out.append(pin(((i-(n-1)/2)*5.08, -H/2 - ln), x[1], x[0], x[2], 90))
    nm = p['sym']
    props = [('Reference','U'),('Value',nm),('Footprint',p['fp']),('Datasheet',p['ds']),('Description',p['title'])]
    ptxt = []
    for k, v in props:
        pos = f'(at {-W/2:.2f} {H/2 + 2.0:.2f} 0)' if k == 'Reference' else (f'(at {W/2:.2f} {H/2 + 2.0:.2f} 0)' if k == 'Value' else '(at 0 0 0)')
        hid = '' if k in ('Reference','Value') else ' (hide yes)'
        j = ' (justify left)' if k == 'Reference' else (' (justify right)' if k == 'Value' else '')
        ptxt.append(f'(property {q(k)} {q(v)} {pos} (effects (font (size 1.27 1.27)){j}{hid}))')
    body = (f'(symbol "{libname}:{nm}" (exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes) (duplicate_pin_numbers_are_jumpers no) '
            + ' '.join(ptxt) +
            f' (symbol "{nm}_0_1" (rectangle (start {-W/2:.2f} {H/2:.2f}) (end {W/2:.2f} {-H/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))'
            f' (symbol "{nm}_1_1" ' + ' '.join(out) + ') (embedded_fonts no))')
    return body, W, H, topOff

def pfields(fd): return XB.pfields(fd)

def build_block(libname, p, outdir):
    b = XB.B(U()); body, W, H, topOff = lib_symbol(libname, p)
    X, Y = 152.4, 101.6
    ref = f'{libname}:{p["sym"]}'
    bodyN = body.replace(f'(symbol "{libname}:{p["sym"]}"', f'(symbol "{libname}:{p["sym"]}"')
    b.sym(ref, 'U?', p['sym'], X, Y, [x[0] for x in p['pins']], fields=gen.bomfields(p['mfr'], p['mpn'], p['mfr2'], p['mpn2']) + [('Manufacturer', p['mfr'])][:0],
          fp=p['fp'], ds=p['ds'], desc=p['title'], rp=(X - W/2, Y - H/2 - 22), vp=(X + W/2 - 14, Y - H/2 - 22))
    for s in 'LRTB':
        sp = [x for x in p['pins'] if x[3] == s]; n = len(sp)
        for i, x in enumerate(sp):
            num, nm, t, sd, net = x
            if s == 'L': px, py = X - W/2 - 5.08, Y - (H/2 - topOff - 2.54*(i+1))
            elif s == 'R': px, py = X + W/2 + 5.08, Y - (H/2 - topOff - 2.54*(i+1))
            elif s == 'T': px, py = X + (i-(n-1)/2)*5.08, Y - H/2 - 5.08
            else: px, py = X + (i-(n-1)/2)*5.08, Y + H/2 + 5.08
            if net == 'GND': b.gnd(px, py)
            else:
                b.label(net, px, py, {'L': 180, 'R': 0, 'T': 90, 'B': 270}[s])
    # passives grid
    items = []
    xt = p['xtal']; items.append(('X', xt))
    for c in PT.xcaps(p['capipn']): items.append(('C', c))
    for it in p['pas'](): items.append((it['kind'], it))
    x0, y0 = 66.04, Y + H/2 + 35.56
    cols = 9; dx, dy = 20.32, 30.48
    for k, (kind, it) in enumerate(items):
        x = x0 + dx * (k % cols); y = y0 + dy * (k // cols)
        if kind == 'X':
            four = '4Pin' in xt['fp']
            b.sym('Device:Crystal_GND24_Small', 'Y?', xt['value'], x, y, ['1','2','3','4'],
                  fields=gen.bomfields(xt['mfr'] or 'TBD', xt['mpn'] or 'TBD', xt['mfr2'] or 'TBD', xt['mpn2'] or 'TBD'), fp=xt['fp'], ds='', desc=xt['desc'],
                  rp=(x - 2.5, y - 4.5), vp=(x - 3.5, y + 6.5), hide_ref=True)
            b.label('XIN', x - 2.54, y, 180); b.label('XOUT', x + 2.54, y, 0); b.gnd(x, y + 2.54)
        elif kind == 'C':
            fd = CM.cap_fields(it['ipn'])
            b.sym('Device:C_Small', 'C?', fd['value'], x, y, ['1','2'], fields=pfields(fd), fp=fd['fp'], desc=f'{fd["desc"]} - {it["desc"]}',
                  dnp=it.get('dnp', False), rp=(x + 2, y - 1.5), vp=(x + 2, y + 1.0), hide_ref=True)
            b.label(it['top'], x, y - 2.54, 90); b.gnd(x, y + 2.54) if it['bot'] == 'GND' else b.label(it['bot'], x, y + 2.54, 270)
        else:
            fd = CM.r_fields(it['ohm'])
            if it['ohm'] and it['ohm'] < 100 and it['ohm'] != int(it['ohm']):
                fd['mpn2'] = 'ERJ-3EKF' + ('%g' % it['ohm']).replace('.', 'R') + 'V'
            b.sym('Device:R_Small', 'R?', fd['value'], x, y, ['1','2'], fields=pfields(fd), fp=CM.FP['0603R'], desc=f'{fd["desc"]} - {it["desc"]}',
                  dnp=it.get('dnp', False), rp=(x + 2, y - 1.5), vp=(x + 2, y + 1.0), hide_ref=True)
            b.label(it['top'], x, y - 2.54, 90)
            if it['bot'] == 'GND': b.gnd(x, y + 2.54)
            else: b.label(it['bot'], x, y + 2.54, 270)
    rows = (len(items) + cols - 1) // cols
    b.text('\n'.join(p['notes']), 25.4, 22.86, size=1.27)
    libs = [body, LIBS['Device:Crystal_GND24_Small'], LIBS['Device:R_Small'], LIBS['Device:C_Small'], LIBS['power:GND']]
    d = os.path.join(outdir, p['name'] + '.kicad_block'); os.makedirs(d)
    b.write(os.path.join(d, p['name'] + '.kicad_sch'), p['name'], libs)
    fp_ = os.path.join(d, p['name'] + '.kicad_sch'); _t = open(fp_).read().replace('(paper "A4")','(paper "A3")'); open(fp_,'w').write(_t)
    fields = {'MPN1': p['mpn'], 'Manufacturer': p['mfr'], 'Package': p['fp'].split(':')[1]}
    json.dump({'description': p['desc'], 'keywords': p['kw'], 'fields': fields}, open(os.path.join(d, p['name'] + '.json'), 'w'), indent=2)
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', open(os.path.join(d, p['name'] + '.kicad_sch')).read())
    assert s.count('(') == s.count(')'), p['name']
    return body

if __name__ == '__main__':
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for fam, lst in (('PCIE_CLK', PT.PCIE), ('ETH_PHY', PT.ETH)):
        lib = f'Chinmay_{fam}'; od = f'{OUT}/{lib}/{lib}.kicad_blocks'; os.makedirs(od)
        syms = []
        for p in lst:
            body = build_block(lib, p, od); syms.append(body.replace(f'"{lib}:', '"', 1))
        open(f'{OUT}/{lib}/{lib}.kicad_sym', 'w').write('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor") (generator_version "10.0")\n' + '\n'.join(syms) + '\n)\n')
        print(lib, [x['name'] for x in lst])
