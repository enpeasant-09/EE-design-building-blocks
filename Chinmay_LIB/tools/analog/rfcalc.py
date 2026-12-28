"""RF block values: grounded coplanar line and ladder networks with finite-Q parts (ABCD matrices)."""
import cmath, math
pi = math.pi
def K(k):
    a, b = 1, math.sqrt(1 - k * k)
    for _ in range(30): a, b = (a + b) / 2, math.sqrt(a * b)
    return pi / 2 / a
def cpwg(w, g, h, er):
    k = w / (w + 2 * g); k3 = math.tanh(pi * w / 4 / h) / math.tanh(pi * (w + 2 * g) / 4 / h); q = lambda k: K(k) / K(math.sqrt(1 - k * k))
    ee = (1 + er * q(k3) / q(k)) / (1 + q(k3) / q(k)); return 60 * pi / math.sqrt(ee) / (q(k) + q(k3)), ee
QL = lambda f: 24 * math.sqrt(f / 9e8); QC = 250
def zl(l, f, Q=None): w = 2 * pi * f * l; return complex(w / (Q or QL(f)), w)
def zc(c, f): x = 1 / (2 * pi * f * c); return complex(x / QC, -x)
def ser(z): return (1, z, 0, 1)
def sh(z): return (1, 0, 1 / z, 1)
def mul(*m):
    a = m[0]
    for b in m[1:]: a = (a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3], a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3])
    return a
def s(m, z=50, z2=50):
    A, B, C, D = m; d = A*z2 + B + C*z*z2 + D*z; return 20*math.log10(abs(2*math.sqrt(z*z2)/d)), 20*math.log10(max(1e-9, abs((A*z2+B-C*z*z2-D*z)/d)))
if __name__ == '__main__':
    for h, er in ((1.5, 4.4), (.21, 4.4)):
        for g in (.15, .2, .25, .3): print(h, g, [(w, round(cpwg(w, g, h, er)[0], 1)) for w in ((.6, .8, 1.0, 1.2, 1.4) if h > 1 else (.3, .35, .4))])
    p, n = 1e-12, 1e-9
    for nm, c1, l, c2 in (('ideal', 3.65, 10.9, 6.29), ('fit', 3.3, 10, 6.2), ('fit2', 3.6, 11, 6.2), ('fit3', 3.3, 10, 5.6), ('433', 7.5, 22, 13)):
        f = lambda f: s(mul(sh(zc(c1*p, f)), ser(zl(l*n, f)), sh(zc(c2*p, f)), ser(zl(l*n, f)), sh(zc(c1*p, f))))
        print('LPF', nm, [(x, *(round(v, 1) for v in f(x*1e6))) for x in (433, 868, 915, 960, 1000, 1299, 1736, 1830, 2604)])
    # pi attenuator
    for a, rs, rp in ((3, 17.8, 294), (6, 37.4, 150), (10, 71.5, 95.3), (20, 249, 61.9)): print('ATT', a, s(mul(sh(rp), ser(rs), sh(rp))))
    for lb, l, f0 in ((68, 68e-9, 0),): print('choke+100p', [(x, round(s(mul(ser(zc(100*p, x*1e6)), sh(zl(l, x*1e6, 40))))[0], 2)) for x in (315, 433, 868, 1575)])
    # quarter-wave sections
    for l, c in ((9.1, 3.6), (8.2, 3.3), (13, 2.7), (13, 2.4), (12, 2.4)):
        print('QW', l, c, [round(x, 2) for x in s(mul(sh(zc(c*p, 9e8)), ser(zl(l*n, 9e8)), sh(zc(c*p, 9e8))), 50, 50 if l < 11 else 100)])
