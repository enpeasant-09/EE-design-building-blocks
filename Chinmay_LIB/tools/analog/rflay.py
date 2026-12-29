"""Layouts for the RF blocks: parts in line on a 50 ohm grounded coplanar line (1.2 mm wide, 0.2 mm gap, 2-layer 1.6 mm FR4), top ground stitched to the plane.
Run under KiCad's Python: CHINMAY_FP=<dir of Chinmay_Footprints.pretty> python3 rflay.py <net dir> <out dir> <BLOCK>..."""
import sys, json, math, pcbnew
from autolay import L2, F, B, MM, V, OX, OY, mm
W50 = 1.2
class RF(L2):
    def n(s, k): return s.nets.get(k) or s.nets['/' + k.lstrip('/')]
    def off(s, ref, num):
        f = s.fp[ref]; p = s.pad(ref, num); c = f.GetPosition(); return mm(p.GetPosition().x - c.x), mm(p.GetPosition().y - c.y)
    def half(s, ref, num): b = s.pad(ref, num).GetBoundingBox(); return mm(b.GetWidth()) / 2, mm(b.GetHeight()) / 2
    def pinfor(s, ref, net): return next(p.GetNumber() for p in s.fp[ref].Pads() if p.GetNumber() and p.GetNetname().lstrip('/') == net.lstrip('/'))
    def put(s, ref, net, x, y, d, off=.35):
        """part standing on the line: its pad on `net` lies `off` from the line centre, body in direction d (u, d, l, r)"""
        s.place(ref, 0, 0); n = s.pinfor(ref, net); v = dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0))[d]; f = s.fp[ref]
        for a in (0, 90, 180, 270):
            f.SetOrientationDegrees(a); ox, oy = s.off(ref, n)
            if abs(ox + v[0] * math.hypot(ox, oy)) < .02 and abs(oy + v[1] * math.hypot(ox, oy)) < .02: break
        else: raise Exception(ref)
        f.SetPosition(V(OX + x + v[0] * off - ox, OY + y + v[1] * off - oy))
    def inline(s, ref, net, x, y, d='r'):
        """series part centred at x, y; its pad on `net` is on the incoming side"""
        s.put(ref, net, 0, 0, d, 0); n = s.pinfor(ref, net); ox, oy = s.off(ref, n); f = s.fp[ref]; c = f.GetPosition(); q = [p for p in f.Pads() if p.GetNumber() and p.GetNumber() != n][0]
        cx = (mm(s.pad(ref, n).GetPosition().x) + mm(q.GetPosition().x)) / 2 - OX; cy = (mm(s.pad(ref, n).GetPosition().y) + mm(q.GetPosition().y)) / 2 - OY
        f.SetPosition(V(mm(c.x) + x - cx, mm(c.y) + y - cy))
    def rf(s, net, a, b, w=W50):
        """line between two ends; an end is (x, y) or (ref) = the pad of that part on this net. The round track end stops at the far edge of the pad"""
        P = []; nm = s.n(net).GetNetname()
        for e in (a, b):
            if isinstance(e, str): n = s.pinfor(e, nm); P.append((*s.pos(e, n), *s.half(e, n)))
            else: P.append((*e, None, None))
        (x0, y0, *h0), (x1, y1, *h1) = P; k = 0 if abs(x1 - x0) > abs(y1 - y0) else 1; Q = []
        for (x, y, *h), (u, v, *_) in ((P[0], P[1]), (P[1], P[0])):
            if h[0] is None: Q.append((x, y)); continue
            sg = math.copysign(1, (u - x, v - y)[k]); e = max(0, w / 2 - h[k]) * sg; q = (x + e, y) if k == 0 else (x, y + e); Q.append(q)
            if e: s.track(nm, [(x, y), q], min(w, 2 * h[1 - k]))
        s.track(nm, Q, w)
    def stitchline(s, x0, x1, ys, step=1.7):
        z = [t.GetBoundingBox() for t in s.b.GetDrawings() if isinstance(t, pcbnew.PCB_TEXT)] + [f.Reference().GetBoundingBox() for f in s.b.GetFootprints()]; T, VV = s._maps(.4, .6, []); n = 0
        for y in ys:
            x = x0
            while x <= x1 + .01:
                for dx in (0, .2, -.2, .4, -.4, .6, -.6):
                    X = round(x + dx, 1); k = int(round((y - s.y0) / s.s)) * s.W + int(round((X - s.x0) / s.s))
                    if VV.get(k) is not None or not (.5 < X < s.x1 - .5 and .5 < y < s.y1 - .5): continue
                    if any(abs(mm(b.GetCenter().x) - OX - X) < mm(b.GetWidth()) / 2 + .4 and abs(mm(b.GetCenter().y) - OY - y) < mm(b.GetHeight()) / 2 + .4 for b in z): continue
                    if any(p.GetNetname() == 'GND' and p.HitTest(V(OX + X, OY + y), MM(.35)) for f in s.b.GetFootprints() for p in f.Pads()): continue
                    if any(isinstance(t, pcbnew.PCB_VIA) and math.hypot(mm(t.GetPosition().x) - OX - X, mm(t.GetPosition().y) - OY - y) < 1.0 for t in s.b.GetTracks()): continue
                    s.via('GND', X, y); n += 1; break
                x += step
        return n
    def end(s, lab, x, y, side='l'):
        w = len(lab) * .78 + .3; s.text(lab, x + (w / 2 + .1) * (1 if side == 'l' else -1), y, .8, .15)
def new(name, nd, W, H): return RF(f'{nd}/{name}.xml', (0, 0, W, H), prefix=name.split('_')[0] + '_')
E0 = .05 + W50 / 2
def match(nd):
    L = new('RF_ANT_MATCH', nd, 15.2, 6.8); y = 3.4; L.put('C1', 'MA_RF', 4.6, y, 'd'); L.inline('L1', 'MA_RF', 6.2, y); L.put('C2', 'MA_ANT', 7.9, y, 'd'); L.put('D1', 'MA_ANT', 9.5, y, 'd', .3); L.place('J1', 13, y); L.end('RF', .1, 2.05); L.text('ANT', 9.4, 1.9, .8)
    L.rf('MA_RF', (E0, y), 'L1'); L.rf('MA_ANT', 'L1', 'J1'); L.via('GND', 9.5, y + 1.85); L.track('GND', [L.pos('D1', '2'), (9.5, y + 1.85)], .4); return L, []
def atten(nd):
    L = new('RF_ATTENUATOR', nd, 12.4, 6.4); y = 2.8; L.put('R2', 'AT_IN', 4.5, y, 'd'); L.inline('R1', 'AT_IN', 6.2, y); L.put('R3', 'AT_OUT', 7.9, y, 'd'); L.end('IN', .1, 1.4); L.end('OUT', 12.3, 1.4, 'r')
    L.rf('AT_IN', (E0, y), 'R1'); L.rf('AT_OUT', 'R1', (12.4 - E0, y)); return L, []
def lpf(nd):
    L = new('RF_LPF', nd, 16.8, 6.4); y = 2.8; X = 16.8; L.put('C1', 'LP_IN', 4.5, y, 'd'); L.inline('L1', 'LP_IN', 6.2, y); m = 'Net-(C2-Pad1)'; L.put('C2', m, 8.4, y, 'd'); L.inline('L2', m, 10.6, y); L.put('C3', 'LP_OUT', 12.3, y, 'd'); L.end('IN', .1, 1.4); L.end('OUT', X - .1, 1.4, 'r')
    L.rf('LP_IN', (E0, y), 'L1'); L.rf(m, 'L1', 'L2'); L.rf('LP_OUT', 'L2', (X - E0, y)); return L, []
def tee(nd):
    X = 18.2; L = new('RF_BIAS_TEE', nd, X, 8.6); y = 5.8; d = 'Net-(C2-Pad1)'; L.inline('C1', 'BT_RF', 5.4, y); L.put('L1', 'BT_RF_DC', 8.4, y, 'u', .4); yd = L.pos('L1', L.pinfor('L1', d))[1]; L.put('C2', d, 6.9, yd, 'l', 0); L.inline('R1', d, 11.0, yd); L.put('C3', 'BT_VDC', 13.2, yd, 'u', 0); L.put('C4', 'BT_VDC', 15.0, yd, 'u', 0)
    L.end('RF', .1, y + 1.4); L.end('RF+DC', X - .1, y + 1.4, 'r'); L.end('VDC', X - .1, yd + 1.1, 'r'); L.rf('BT_RF', (E0, y), 'C1'); L.rf('BT_RF_DC', 'C1', (X - E0, y))
    L.rf(d, 'C2', 'R1', .5); L.rf('BT_VDC', 'R1', (X - .3, yd), .5); return L, []
def saw(nd):
    X = 18.4; y = 3.6; L = new('RF_SAW_BPF', nd, X, 7.2); i, o = 'Net-(FL1-IN)', 'Net-(FL1-OUT)'; L.inline('C1', 'SW_IN', 4.2, y); L.put('L1', i, 5.9, y, 'd'); L.place('FL1', 9.2, y); L.put('L2', o, 12.5, y, 'd'); L.inline('C2', o, 14.2, y); L.end('IN', .1, 2.2); L.end('OUT', X - .1, 2.2, 'r')
    L.rf('SW_IN', (E0, y), 'C1'); L.rf(i, 'C1', (6.0, y)); L.rf(i, (6.0, y), 'FL1', .6); L.rf(o, 'FL1', (12.4, y), .6); L.rf(o, (12.4, y), 'C2'); L.rf('SW_OUT', 'C2', (X - E0, y)); return L, []
def balun(nd):
    X = 14.0; L = new('RF_BALUN', nd, X, 9.6); y = 4.8; a, b = y - 1.7, y + 1.7; L.inline('L1', 'BL_SE', 6.0, a); L.inline('C1', 'BL_SE', 6.0, b); L.put('C2', 'BL_P', 7.9, a, 'u'); L.put('L2', 'BL_N', 7.9, b, 'd'); L.end('SE', .1, 3.4); L.end('P', X - .1, a - 1.4, 'r'); L.end('N', X - .1, b + 1.4, 'r')
    L.rf('BL_SE', (E0, y), (4.5, y)); L.rf('BL_SE', (4.5, a), (4.5, b), .8); L.rf('BL_SE', (4.5, a), 'L1', .8); L.rf('BL_SE', (4.5, b), 'C1', .8); L.rf('BL_P', 'L1', (X - E0, a)); L.rf('BL_N', 'C1', (X - E0, b)); return L, []
def split(nd):
    X = 16.0; L = new('RF_SPLITTER', nd, X, 9.6); y = 4.8; a, b = y - 1.7, y + 1.7; L.put('C1', 'SP_COM', 4.4, y, 'd'); L.inline('L1', 'SP_COM', 7.4, a); L.inline('L2', 'SP_COM', 7.4, b); L.put('C3', 'SP_1', 9.3, a, 'u'); L.put('C2', 'SP_2', 9.3, b, 'd'); L.inline('R1', 'SP_1', 10.6, y, 'd'); L.end('COM', .1, 3.4); L.end('1', X - .1, a - 1.4, 'r'); L.end('2', X - .1, b + 1.4, 'r')
    L.rf('SP_COM', (E0, y), (6.0, y)); L.rf('SP_COM', (6.0, a), (6.0, b), .8); L.rf('SP_COM', (6.0, a), 'L1', .8); L.rf('SP_COM', (6.0, b), 'L2', .8); L.rf('SP_1', 'L1', (X - E0, a)); L.rf('SP_2', 'L2', (X - E0, b)); L.rf('SP_1', (10.6, a), 'R1', .5); L.rf('SP_2', (10.6, b), 'R1', .5); return L, []
def gain(nd):
    X = 17.6; L = new('RF_GAIN_BLOCK', nd, X, 13.0); y = 6.4; i, o = 'Net-(C1-Pad2)', 'Net-(C2-Pad1)'; L.place('U1', 7.4, y - 1.95, 90); f = L.fp['U1']
    if L.pos('U1', 1)[0] > L.pos('U1', 3)[0] or L.pos('U1', 1)[1] < y - 1.95: raise Exception(('U1', L.pos('U1', 1), L.pos('U1', 3)))
    L.inline('C1', 'GB_IN', 3.7, y); L.inline('C2', o, 13.4, y); L.put('L1', o, 11.2, y, 'd', .4); d = 'GB_5V'; yd = L.pos('L1', L.pinfor('L1', d))[1]; L.put('C3', d, 9.6, yd, 'l', 0); L.put('C4', d, 12.9, yd, 'd', 0); L.put('C5', d, 14.7, yd, 'd', 0)
    L.end('IN', .1, y - 1.4); L.end('OUT', X - .1, y - 1.4, 'r'); L.end('5V', X - .1, yd + 1.1, 'r'); L.rf('GB_IN', (E0, y), 'C1'); L.rf(i, 'C1', 'U1'); L.rf(o, 'U1', 'C2'); L.rf('GB_OUT', 'C2', (X - E0, y)); L.rf(d, 'C3', (X - .45, yd), .8); return L, [('U1', '2')]
def trsw(nd):
    X = 25.0; L = new('RF_TR_SWITCH', nd, X, 13.4); y = 6.6; t, a, r, b = 'Net-(D1-A)', 'Net-(D1-K)', 'Net-(D2-A)', 'Net-(C3-Pad1)'
    L.inline('C1', 'TR_TX', 4.2, y); L.put('L2', t, 6.4, y, 'd', .4); L.inline('D1', t, 9.0, y); L.inline('C5', a, 11.6, y - 2.4, 'u'); L.put('C6', a, 11.6, y, 'd'); L.inline('L1', a, 13.7, y); L.put('C7', r, 15.5, y, 'd'); L.put('D2', r, 17.2, y, 'd', .3); L.inline('C2', r, 19.6, y)
    yd = L.pos('L2', L.pinfor('L2', b))[1]; L.put('C3', b, 7.9, yd, 'r', 0); yr = yd + 1.9; L.inline('R1', b, 6.4 - 1.4, yr, 'l'); L.put('C4', 'TR_TXEN', 3.6, yr, 'd', 0); L.end('TX', .1, y - 1.4); L.end('RX', X - .1, y - 1.4, 'r'); L.end('TXEN', .1, yr - 1.1); L.text('ANT', 13.8, .8, .8)
    L.rf('TR_TX', (E0, y), 'C1'); L.rf(t, 'C1', 'D1'); L.rf(a, 'D1', 'L1'); L.rf(a, (11.6, y), 'C5'); L.rf('TR_ANT', 'C5', (11.6, E0)); L.rf(r, 'L1', 'C2'); L.rf('TR_RX', 'C2', (X - E0, y))
    L.rf(b, 'L2', 'C3', .4); L.track(b, [L.pos('L2', L.pinfor('L2', b)), (6.4, yr), L.pos('R1', L.pinfor('R1', b))], .4); L.rf('TR_TXEN', 'R1', (.25, yr), .4); return L, []
def det(nd):
    X = 19.6; L = new('RF_DETECTOR', nd, X, 7.8); y = 2.9; n, k = 'Net-(D1-A)', 'Net-(D1-K)'; L.put('R2', 'PD_RF', 4.4, y, 'd'); L.inline('C1', 'PD_RF', 6.1, y); L.put('D2', n, 8.1, y, 'd', .3); L.inline('D1', n, 10.9, y); L.put('C2', k, 13.2, y, 'd', 0); L.inline('R1', k, 14.9, y); L.put('R3', 'PD_OUT', 16.7, y, 'd', 0); L.end('RF', .1, 1.5); L.end('OUT', X - .1, 1.9, 'r')
    L.rf('PD_RF', (E0, y), 'C1'); L.rf(n, 'C1', 'D1', .45); L.rf(k, 'D1', 'R1', .4); L.rf('PD_OUT', 'R1', (X - .2, y), .3); return L, []
ALL = dict(RF_ANT_MATCH=match, RF_ATTENUATOR=atten, RF_BIAS_TEE=tee, RF_LPF=lpf, RF_SAW_BPF=saw, RF_BALUN=balun, RF_SPLITTER=split, RF_GAIN_BLOCK=gain, RF_TR_SWITCH=trsw, RF_DETECTOR=det)
RF.CLR = .2
def finish(name, L, solid, out):
    gp = []
    for r, f in L.fp.items():
        for p in f.Pads():
            if p.GetNetname() == 'GND' and p.GetNumber() and (r, p.GetNumber()) not in gp: gp.append((r, p.GetNumber()))
    L.gnd_vias([g for g in gp if g[0] != 'U1'], w=.4, reach=3.0)
    L.refs2()
    ys = [round(.6 + .1 * k, 1) for k in range(int(L.y1 * 10))]; rows = sorted({round(mm(t.GetStart().y) - OY + s * 1.3, 1) for t in L.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and mm(t.GetWidth()) > 1.1 for s in (-1, 1)} | {.6, round(L.y1 - .6, 1)}); n = L.stitchline(.9, L.x1 - .6, rows)
    if name == 'RF_GAIN_BLOCK':
        cx, cy = 7.4, 4.0
        n += L.stitchline(4.2, 10.6, [round(.7 + .9 * k, 1) for k in range(5)], 1.0)
    if name == 'RF_TR_SWITCH': n += L.stitchline(10.2, 13.2, [1.6, 3.2, 4.6], 2.8)
    e = [(0, 0), (L.x1, 0), (L.x1, L.y1), (0, L.y1)]; L.zone('GND', e, layer=B, prio=0, solid=False); z = L.zone('GND', e, layer=F, prio=0, solid=False, clr=.2, minw=.2)
    for r, k in solid:
        for p in L.fp[r].Pads():
            if p.GetNumber() == k: p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    L.fill(); pcbnew.SaveBoard(out + f'/{name}.kicad_pcb', L.b); json.dump(dict(w=L.x1, h=L.y1, vias=0, bad=0), open(out + f'/{name}.json', 'w')); print(name, L.x1, 'x', L.y1, 'stitching vias', n)
if __name__ == '__main__':
    for n in sys.argv[3:] or ALL: L, so = ALL[n](sys.argv[1]); finish(n, L, so, sys.argv[2])
