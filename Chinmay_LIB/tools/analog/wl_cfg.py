"""layout settings for the wireless module blocks (family RF); used by autolay.py"""
import math, pcbnew
from blocklayout import F, B, MM, V, OX, OY
from layout_cfg import dec, _k
mm = pcbnew.ToMM; W50 = 1.2
def RFc():
    import rflay; return rflay.RF
def chain(net, refs, x, y, d, ref='U1', taper=1.0, tw=.5, out=None, gap0=1.6):
    """50 ohm line from pin `ref` at x, y (module coordinates) in direction d: C, L, C, ESD (may be None), connector"""
    v = dict(r=(1, 0), l=(-1, 0), u=(0, -1))[d]; side = dict(r='d', l='d', u='l')[d]; rot = dict(r=0, l=180, u=90)[d]
    def draw(L, terms, full, dx, dy, E):
        R = RFc(); at = lambda k: (x + dx + v[0] * k, y + dy + v[1] * k); c1, l1, c2, d1, j = refs; o = '/' + out; n = '/' + net; k = taper + gap0
        p0 = at(taper); R.put(L, c1, n, *at(k), side); R.inline(L, l1, n, *at(k + 1.6), d); R.put(L, c2, o, *at(k + 3.3), side)
        if d1: R.put(L, d1, o, *at(k + 4.9), side, .3)
        L.place(j, *at(k + (8.4 if d1 else 6.6)), rot)
        if taper: L.track(n, [L.pos(ref, R.pinfor(L, ref, n)), p0], tw); R.rf(L, n, at(taper + .3), l1)
        else: R.rf(L, n, ref, l1)
        R.rf(L, o, l1, j); terms.pop(n, None); terms.pop(o, None)
        if d1: g = L.pos(d1, '2'); q = (g[0], g[1] + .55) if side == 'd' else (g[0] - .55, g[1]); L.via('GND', *q); L.track('GND', [g, q], .4)
    K = taper + gap0 + (8.4 if refs[3] else 6.6) + 1.9
    a, b = (x + v[0] * .5, y + v[1] * .5), (x + v[0] * K, y + v[1] * K); s1, s2 = (2.2, 2.6)
    box = (min(a[0], b[0]), y - s1, max(a[0], b[0]), y + s2) if d != 'u' else (x - s2, b[1], x + s1, a[1])
    def post(L, dx, dy, E):
        R = RFc(); q = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy); q0 = (max(q[0], .1), max(q[1], .1), min(q[2], E[2] - .1), min(q[3], E[3] - .1))
        for p in L.fp[ref].Pads():
            if p.GetNetname() == 'GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL) if ref == 'U1' and q0[0] < mm(p.GetPosition().x) - OX + 1.6 and q0[1] < mm(p.GetPosition().y) - OY + 1.2 and mm(p.GetPosition().x) - OX < q0[2] + 1 and mm(p.GetPosition().y) - OY < q0[3] + 1 else None
        z = L.zone('GND', [(q0[0], q0[1]), (q0[2], q0[1]), (q0[2], q0[3]), (q0[0], q0[3])], layer=F, prio=0, solid=False, clr=.2, minw=.2)
        if d == 'u':
            yy = q0[1] + .7
            while yy < q0[3] - .5:
                for xx in (x + dx - 1.3, x + dx + 1.3): R.stitchline(L, xx, xx, [round(yy, 1)])
                yy += 1.7
        else: R.stitchline(L, q0[0] + .7, q0[2] - .6, [round(y + dy - 1.3, 1), round(y + dy + 1.3, 1)])
    return draw, post, box
def multi(*f):
    def g(*a):
        for k in f: k(*a)
    return g
def rk(*r):
    """rectangles (module coordinates) closed for tracks and vias"""
    def h(L, terms, full, dx, dy, E): L.keep += [(max(0, a + dx), max(0, b + dy), min(E[2], c + dx), min(E[3], d + dy), 'all') for a, b, c, d in r]
    return h
def epv(*pts):
    def h(L, terms, full, dx, dy, E): [L.via('GND', x + dx, y + dy) for x, y in pts]
    return h
def under(L, x0, y0, x1, y1):
    for p in L.fp['U1'].Pads():
        if p.GetNetname() == 'GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    L.zone('GND', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer=F, prio=0, solid=True, clr=.2, minw=.2)
C0 = {'U1': (0, 0, 0)}
def base(pfx, court, L, R, pairs, hook=None, post=None, keep=(), **k):
    d = dict(prefix=pfx, court={'U1': court}, fixed=C0, L=L, R=R, pairs=pairs, keep=list(keep), width={'+3V3': .5}, aspect=1, **k)
    if hook: d['hook'] = hook
    if post: d['post'] = post
    return d
grid = lambda xs, ys: [(x, y) for x in xs for y in ys]
CFG = {
 'RF_WIFI_ESP32C3': base('W3_', (-10, -13.4, 10, 7.2), ['EN', 'BOOT', 'IO8', '+3V3'], ['RXD', 'TXD', 'USB_DP', 'USB_DM', 'IO2'], dec('U1', 1, 'C3', 'C2') + _k('C1', 'U1', 2, 1.5) + _k('R5', 'U1', 12, 1.5), rk((-14, -18, 14, -7.1)), keep=[(-14.6, -13.4, 14.6, -6.5)], noviapads=[('U1', '19')]),
 'RF_WIFI_ESP32S3': base('WS_', (-10, -13, 10, 13.7), ['EN', '+3V3'], ['RXD', 'TXD', 'BOOT'], dec('U1', 2, 'C4', 'C2', 'C3') + _k('C1', 'U1', 3, 1.5) + _k('R3', 'U1', 37, 1.5), rk((-24, -27, 24, -6.8)), keep=[(-16, -13, 16, -6.2)], noviapads=[('U1', '41')]),
 'RF_WIFI6_ESP32C6': base('W6_', (-7.6, -11.2, 7.6, 8.4), ['EN', '+3V3'], ['RXD', 'TXD', 'BOOT', 'IO8', 'USB_DM', 'USB_DP'], dec('U1', 3, 'C3', 'C2') + _k('C1', 'U1', 8, 1.5) + _k('R4', 'U1', 31, 1.5), multi(rk((-21, -26, 21, -5.6)), epv(*grid((-.99, .99), (-.99, .99)), (-3.2, -3.6), (0, -3.6), (3.2, -3.6))), lambda L, dx, dy, E: under(L, dx - 6.45, dy - 5.45, dx + 6.45, dy + 5.45), keep=[(-12, -11.2, 12, -5.8)], noviapads=[('U1', '49')] + [('U1', str(k)) for k in range(36, 50)], clr=.15),
 'RF_BLE_NRF52840': base('BN_', (-6, -8, 6, 9.6), ['TXD', 'RXD'], ['SWDIO', 'SWCLK', 'RESET_N', 'USB_DP', 'USB_DM', 'VBUS', '+3V3'], dec('U1', 30, 'C3', 'C2') + _k('C4', 'U1', 28, 3) + _k('C1', 'U1', 32, 2) + _k('R1', 'U1', 34, 1.5) + _k('R2', 'U1', 35, 1.5), rk((-10, -8, 10, -4.0)), keep=[(-9, -8, 9, -4.1)], clr=.15, kinf=0),
 'RF_BLE_RN4871': base('BR_', (-5.4, -8.5, 5.4, 4.2), ['+3V3', 'RXD', 'TXD', 'RTS'], ['MODE', 'RX_IND', 'STATUS', 'CTS', 'RESET_N'], dec('U1', 14, 'C3', 'C2') + _k('C1', 'U1', 10, 1.5), rk((-8, -8.5, 8, -4.3), (-3.5, -4.2, -1.6, -.8), (-.2, -3.8, 3.5, 1.7)), keep=[(-8, -8.5, 8, -4.5)]),
 'RF_ZIGBEE_XBEE3': base('ZB_', (-12.8, -17.9, 12.8, 17.7), ['+3V3', 'TXD', 'RXD', 'RESET_N', 'SLEEP_RQ'], ['COMM', 'RTS', 'ASSOC', 'ON_SLEEP', 'CTS'], dec('U1', 2, 'C4', 'C3', 'C2') + _k('C1', 'U1', 6, 1.5), rk((-9.3, -18, 9.3, -11)), lambda L, dx, dy, E: [L.nopour(dx - 9.3, max(0, dy - 18), dx + 9.3, dy - 11, k) for k in (F, B)]),
 'RF_UWB_DWM3000': base('UW_', (-7.2, -11.8, 7.2, 12.9), ['EXTON', 'WAKEUP', 'RESET_N', '+3V3'], ['IRQ', 'SCK', 'MISO', 'MOSI', 'CS_N', 'RXOK', 'SFD', 'RXLED', 'TXLED'], dec('U1', 5, 'C3') + dec('U1', 7, 'C2', 'C1'), rk((-10, -12, 10, -1.6)), keep=[(-9, -11.8, 9, -2.2)]),
 'RF_NFC_ST25DV': dict(gap=1.05, court={}, prefix='NT_', L=['SDA', 'SCL', 'GPO', '+3V3'], R=['AC0', 'AC1', 'VEH'], fixed=C0, width={'+3V3': .4}, pairs=dec('U1', 8, 'C2') + _k('C3', 'U1', 1, 2) + _k('C1', 'U1', 2, 2)),
}
def rfb(name, pfx, court, L, R, pairs, chains, extra=None, keep=(), **k):
    ch = [chain(*a, **b) for a, b in chains]; late = [r for a, b in chains for r in a[1] if r]
    CFG[name] = base(pfx, court, L, R, pairs, multi(*[c[0] for c in ch], *([extra] if extra else [])), multi(*[c[1] for c in ch], *k.pop('posts', [])), keep=[c[2] for c in ch] + list(keep), late=late + k.pop('late', []), **k)
RFM = lambda p, *q: dict(L=['+3V3', 'MISO', 'MOSI', 'SCK', 'NSS', 'RESET', 'DIO5'], R=['DIO2', 'DIO1', 'DIO0', 'DIO4', 'DIO3'], pairs=dec('U1', 13, 'C2', 'C3', 'C1') + _k('R1', 'U1', 5, 1.5), chains=[((p + 'RF', ['C4', 'L1', 'C5', 'D1', 'J1'], 7.53, 7.0, 'r'), dict(taper=0, gap0=3.4, out=p + 'ANT'))])
rfb('RF_LORA_RFM95W', 'LO_', (-9.3, -8.3, 9.3, 8.3), **RFM('LO_')); rfb('RF_FSK_RFM69HCW', 'FS_', (-9.3, -8.3, 9.3, 8.3), **RFM('FS_'))
rfb('RF_LORAWAN_RAK3172', 'LW_', (-8.7, -8.9, 8.7, 8.9), ['RXD', 'TXD', 'SWDIO', 'SWCLK', 'SCL', 'SDA'], ['+3V3', 'RESET_N', 'BOOT0'], dec('U1', 24, 'C3', 'C4', 'C2') + _k('C1', 'U1', 22, 1.5), [(('LW_RF', ['C5', 'L1', 'C6', 'D1', 'J1'], -7.4, 5.25, 'l'), dict(taper=1.5, out='LW_ANT'))])
CFG['RF_GNSS_MAXM10S'] = None
def gnss():
    x, y = 4.75, 3.3
    def draw(L, terms, full, dx, dy, E):
        R = RFc(); X, Y = x + dx, y + dy; n, o = '/GN_RF', '/GN_ANT'; vb = '/GN_VB'
        R.inline(L, 'C4', n, X + 3.6, Y); R.put(L, 'L1', o, X + 5.6, Y, 'u', .4); R.put(L, 'D1', o, X + 7.2, Y, 'd', .3); L.place('J1', X + 10.7, Y); L.track(n, [L.pos('U1', '11'), (X + 1.5, Y)], .5); R.rf(L, n, (X + 1.8, Y), 'C4'); R.rf(L, o, 'C4', 'J1')
        g = L.pos('D1', '2'); L.via('GND', g[0], g[1] + .55); L.track('GND', [g, (g[0], g[1] + .55)], .4); terms.pop(n); terms.pop(o, None); terms[vb].append(L.pos('L1', R.pinfor(L, 'L1', vb)))
    _, post, box = chain('GN_RF', ['a', 'b', 'c', 'd', 'e'], x, y, 'r', taper=1.5, gap0=.8, out='GN_ANT')
    CFG['RF_GNSS_MAXM10S'] = base('GN_', (-6, -5.4, 6, 5.4), ['TXD', 'RXD', 'PPS', 'EXTINT', '+3V3', 'RESET_N'], ['SCL', 'SDA', 'LNA_EN'], dec('U1', 8, 'C2', 'C1') + _k('R1', 'U1', 14, 1.5) + _k('C3', 'R1', 2, 2), draw, post, keep=[box, (9.4, -.8, 11.4, 1.5)], late=['C4', 'L1', 'D1', 'J1'])
gnss()
def cell():
    PX = 23.4
    def pw(L, terms, full, dx, dy, E):
        R = RFc(); q = lambda *p: [(a + dx, b + dy) for a, b in p]; n = '+3V8'; terms.pop(n, None)
        L.zone(n, q((3.3, -10.6), (3.3, -13.86), (26.4, -13.86), (26.4, 10.9), (8.8, 10.9), (8.8, 8.15), (PX, 8.15), (PX, -12.4), (5.5, -12.4), (5.5, -10.6)), prio=3)
        for r, x, y, d in (('C6', 6.6, -13.4, 'u'), ('C5', 8.2, -13.4, 'u'), ('C1', 13.6, -13.1, 'u'), ('C4', 12.4, 10.0, 'd'), ('C3', 14.4, 10.0, 'd'), ('C2', 17.8, 10.1, 'd')): R.put(L, r, n, x + dx, y + dy, d, 0)
        epv(*[(a, b) for a in (-1.7, 0, 1.7) for b in (-6.8, 6.8)])(L, terms, full, dx, dy, E)
    def ground(L, dx, dy, E):
        for s in (-1, 1): under(L, dx - 3.2, dy + s * 6.8 - 1.5, dx + 3.2, dy + s * 6.8 + 1.5)
    rfb('RF_CELL_BG95', 'CE_', (-11, -12.9, 11, 12.9), ['TXD', 'RXD', 'VIO', 'PWR_ON', 'RESET', 'STATUS', 'PSM_IND', 'NETLIGHT', 'USB_VBUS', 'USB_DP', 'USB_DM', 'USB_BOOT', 'VDD_EXT'], ['ADC0', 'ADC1'] if 0 else [], _k('C9', 'U1', 29, 2) + _k('C10', 'J1', 1, 4) + _k('D1', 'J1', 2, 6) + _k('D1', 'J1', 3, 5) + _k('C7', 'Q1', 1, 2) + _k('C8', 'Q2', 1, 2), [(('CE_RF_MAIN', ['C14', 'L1', 'C15', None, 'J2'], -5.25, -11.0, 'u'), dict(taper=1.4, out='CE_ANT')), (('CE_RF_GNSS', ['C16', 'L2', 'C17', 'D2', 'J3'], 9.15, -9.7, 'r'), dict(taper=1.4, out='CE_ANT_GNSS'))],
        pw, keep=[(3.3, -17.6, 26.4, -12), (9, 8, 26.4, 14.6), (PX, -17.6, 26.4, 14.6)], text=[('+3V8', 24.4, 3.4), ('ANT', -2.0, -21.4), ('GNSS', 19.6, -6.6)], late=['C1', 'C2', 'C3', 'C4', 'C5', 'C6'], noviapads=[('U1', str(k)) for k in (69, 70, 71, 72, 79, 80, 81, 82, 89, 90, 91, 100, 101, 102)], posts=[ground], gap=.9)
cell()
