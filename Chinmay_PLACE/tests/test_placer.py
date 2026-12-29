"""python -m unittest discover -s tests   (needs the compiled placer or g++, not KiCad)"""
import json, os, random, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import place, problem as pb

ALGORITHMS = 'slicing seqpair bstar coord cluster policy genetic mincut quadratic electro hybrid'.split()
W, H = 60, 45

def make(path):
    r = random.Random(5); mods = [(r.uniform(3, 12), r.uniform(3, 9)) for _ in range(16)]; nets = [1.0] * 20 + [0.0]
    pins = [(r.randrange(16), r.uniform(-1, 1), r.uniform(-1, 1), n) for n in range(21) for _ in range(3)] + [(-1, 0, 5, 0), (-1, W, 40, 1)]
    with open(path, 'w') as f:
        print(W, H, len(mods), len(nets), len(pins), 1, file=f)
        for w, h in mods: print(w, h, 1, file=f)
        print(*nets, file=f)
        for p in pins: print(*p, file=f)
        print(0, 1, 20, 10, file=f)
    return mods, nets, pins

class Placer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        place.compile_placer(); cls.tmp = tempfile.TemporaryDirectory(); cls.path = os.path.join(cls.tmp.name, 'p.txt'); cls.mods, cls.nets, cls.pins = make(cls.path)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_every_algorithm_is_legal_and_reports_its_true_wire_length(self):
        for a in ALGORITHMS:
            with self.subTest(a):
                st, rows = pb.run(self.path, a, 0.6, 1); self.assertTrue(st['legal']); self.assertEqual(len(rows), 16)
                box = [(x - (h if r % 2 else w) / 2, y - (w if r % 2 else h) / 2, x + (h if r % 2 else w) / 2, y + (w if r % 2 else h) / 2) for (w, h), (x, y, r) in zip(self.mods, rows)]
                for i, b in enumerate(box):
                    self.assertTrue(b[0] > -1e-3 and b[1] > -1e-3 and b[2] < W + 1e-3 and b[3] < H + 1e-3)
                    for c in box[:i]: self.assertFalse(min(b[2], c[2]) - max(b[0], c[0]) > 1e-3 and min(b[3], c[3]) - max(b[1], c[1]) > 1e-3)
                at = {}
                for m, dx, dy, n in self.pins:
                    if m >= 0: x, y, r = rows[m]; u, v = pb.turn(dx, dy, 90 * r); dx, dy = x + u, y + v
                    at.setdefault(n, []).append((dx, dy))
                wire = sum(self.nets[n] * (max(p[0] for p in q) - min(p[0] for p in q) + max(p[1] for p in q) - min(p[1] for p in q)) for n, q in at.items())
                self.assertAlmostEqual(wire, st['wire'], delta=0.05)

    def test_repeat_gives_the_same_placement(self):
        self.assertEqual(pb.run(self.path, 'hybrid', 1, 3, True)[1], pb.run(self.path, 'hybrid', 1, 3, True)[1])

    def test_impossible_board_is_reported(self):
        p = os.path.join(self.tmp.name, 'q.txt')
        with open(p, 'w') as f: f.write('10 10 2 0 0 0\n9 9 1\n9 9 1\n\n')
        self.assertFalse(pb.run(p, 'hybrid', 0.3, 1)[0]['legal'])

    def test_a_net_leaves_a_block_where_its_track_ends(self):
        def part(ref, sheet): return dict(ref=ref, sheet=sheet, fp='x:y', box=[-1, -1, 1, 1], pads=[dict(num='1', x=0, y=0, w=1, h=1, net='/RGMII_TXC', type='')])
        macro = dict(parts={'U1': [5, 5, 0]}, box=[0, 0, 10, 10]); other = dict(parts={'U2': [5, 5, 0]}, box=[0, 0, 10, 10], exits={'/RGMII_TXC': [(10, 2)]})
        b = pb.Board(dict(name='t', parts={'U1': part('U1', 'A'), 'U2': part('U2', 'B')}, macros={'A': macro, 'B': other}, blocks={'A': 'X', 'B': 'Y'}))
        self.assertEqual(b.weight['/RGMII_TXC'], 2.0)
        self.assertEqual([m[3][0][:2] for m in b.modules('blocks')], [(0, 0), (5, -3)])

if __name__ == '__main__': unittest.main()
