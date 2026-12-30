"""Run with: python -m unittest discover -s tests   (from Chinmay_TEST, no packages needed)"""
import contextlib
import copy
import io
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from blocktest import REPO, block, board, files, sheet  # noqa: E402
from blocktest.__main__ import main  # noqa: E402
from blocktest.derive import Derive, Model, name_voltage, resolve, show  # noqa: E402
from blocktest.network import Network, ohms, resistance, solve, tolerance  # noqa: E402
from boardgen import build as generator  # noqa: E402

LIB = block.open_library()
EXAMPLES = os.path.join(REPO, 'Chinmay_BOARDGEN', 'examples')


def doc_of(name):
    return files.load(block.path_of(LIB[name]))


def test_of(doc, i):
    return next(t for t in doc['tests'] if t['id'] == i)


def quiet(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = main(list(args))
    return code, out.getvalue()


class Numbers(unittest.TestCase):
    def test_resistor_values(self):
        for text, want in (('4.7k', 4700), ('4k7', 4700), ('0R', 0), ('10mR', .01), ('1M', 1e6), ('100k 0.1%', 1e5), ('100nF', None), ('600R@100MHz', None), ('', None)):
            self.assertEqual(ohms(text), want, text)
        self.assertEqual(tolerance('10k 0.1%'), .001)

    def test_net_names(self):
        for text, want in (('+3V3', 3.3), ('VIO_1V8', 1.8), ('+12V', 12), ('GND', None), ('USB_DP', None)):
            self.assertEqual(name_voltage(text), want, text)

    def test_network(self):
        g = {('a', 'm'): 1 / 1000, ('m', 'b'): 1 / 1000, ('a', 'b'): 1 / 2000}
        self.assertAlmostEqual(resistance(g, 'a', 'b'), 1000)
        bridge = {('a', 'c'): 1, ('a', 'd'): 1, ('c', 'b'): 1, ('d', 'b'): 1, ('c', 'd'): 5}
        self.assertAlmostEqual(resistance(bridge, 'a', 'b'), 1)
        self.assertAlmostEqual(solve(g, {'a', 'b'})['a']['b'], 1 / 1000)
        self.assertIsNone(resistance(g, 'a', 'x'))

    def test_limits_follow_a_rail(self):
        r = resolve({'unit': 'V', 'relative_to': 'X', 'min_pct': -10, 'max_pct': 5}, {'X': 5})
        self.assertEqual((r['min'], r['nom'], r['max']), (4.5, 5, 5.25))
        r = resolve({'unit': 'V', 'relative_to': 'X', 'min_pct': -51, 'max_pct': -49}, {'X': 3.3})
        self.assertNotIn('nom', r)

    def test_judge(self):
        t = {'limits': {'min': 1, 'max': 2, 'unit': 'V'}}
        for text, want in (('1.5', 'pass'), ('1,5', 'pass'), ('1.5 2.1', 'fail'), ('x', None), ('1.2; 1.3', 'pass')):
            self.assertEqual(files.judge(t, text), want, text)
        self.assertEqual(files.judge({'expect': 'x'}, 'fail'), 'fail')

    def test_show(self):
        self.assertEqual((show(12700, 'ohm'), show(.0005, 'V'), show(3.3, 'V')), ('12.7 kohm', '500 uV', '3.3 V'))


class Blocks(unittest.TestCase):
    def test_every_block_has_a_current_file(self):
        for n in sorted(LIB.blocks):
            with self.subTest(n):
                self.assertEqual(block.check(LIB[n]), [])

    def test_every_block_has_all_three_types_or_no_electrical_nets(self):
        for n in sorted(LIB.blocks):
            d = doc_of(n)
            kinds = {t['type'] for t in d['tests']}
            with self.subTest(n):
                self.assertIn('functional', kinds)
                self.assertIn('impedance', kinds)
                if d['model']['supplies']:
                    self.assertIn('voltage', kinds)

    def test_regulator_output_from_its_divider(self):
        # 0.97 V x (1 + 1M / 412k) = 3.32 V
        t = test_of(doc_of('BUCK_LT8640S'), 'v.rail.vout')
        self.assertAlmostEqual(t['limits']['nom'], 3.324, places=2)
        self.assertLess(t['limits']['min'], 3.3)

    def test_a_changed_resistor_makes_the_file_stale(self):
        b = copy.copy(LIB['BUCK_LT8640S'])
        with open(b.path, encoding='utf-8') as f:
            text = f.read()
        self.assertIn('"412k', text)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, 'X.kicad_blocks', 'BUCK_LT8640S.kicad_block')
            os.makedirs(folder)
            with open(os.path.join(folder, 'BUCK_LT8640S.kicad_sch'), 'w', encoding='utf-8') as f:
                f.write(text.replace('"412k', '"200k'))
            files.save(os.path.join(folder, 'BUCK_LT8640S.test.json'), doc_of('BUCK_LT8640S'))
            lib = block.open_library([tmp])
            bad = block.check(lib['BUCK_LT8640S'])
            self.assertTrue(any('make BUCK_LT8640S' in x for x in bad), bad)
            self.assertEqual(quiet('--lib', tmp, 'make', 'BUCK_LT8640S')[0], 0)
            new = files.load(os.path.join(folder, 'BUCK_LT8640S.test.json'))
            self.assertGreater(test_of(new, 'v.rail.vout')['limits']['nom'], 5)
            self.assertEqual([t for t in new['tests'] if t['origin'] == 'manual' and 'limits' not in t], [t for t in doc_of('BUCK_LT8640S')['tests'] if t['origin'] == 'manual' and 'limits' not in t])

    def test_only_parallel_shunts_read_lower(self):
        t = next(t for t in doc_of('STEP_TMC2209')['tests'] if t['id'].startswith('z.shunt'))       # two sense resistors, one per phase
        self.assertEqual(len(t['measure']['across']), 2)
        self.assertAlmostEqual(t['limits']['min'], .11 * .97)

    def test_new_block_gets_a_file_to_fill_in(self):
        d, bad = block.build(LIB['LDO_TLV1117'])
        self.assertEqual(files.validate(d) + files.logic(d) + bad, [])
        self.assertEqual([t['origin'] for t in d['tests']][-1], 'blank')

    def test_a_manual_test_replaces_the_calculated_one(self):
        d = doc_of('LDO_TLV1117')
        t = next(t for t in d['tests'] if t['origin'] == 'auto')
        t.update(origin='manual', title='Mine')
        new, _ = block.build(LIB['LDO_TLV1117'], d)
        self.assertEqual([x['title'] for x in new['tests'] if x['id'] == t['id']], ['Mine'])

    def test_schema_rejects_mistakes(self):
        good = doc_of('CAN_TCAN3413')
        self.assertEqual(files.validate(good), [])
        for change in (lambda d: d.pop('model'), lambda d: d.update(extra=1), lambda d: d['tests'][0].update(type='other'), lambda d: d['tests'][0]['limits'].update(min='1')):
            d = copy.deepcopy(good)
            change(d)
            self.assertTrue(files.validate(d))
        d = copy.deepcopy(good)
        t = next(t for t in d['tests'] if {'min', 'max'} <= set(t.get('limits', {})))
        t['limits']['min'], t['limits']['max'] = t['limits']['max'], t['limits']['min']
        self.assertTrue(files.logic(d))


class Boards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.docs, cls.roots = {}, {}
        cat = generator.load(None)
        for f in sorted(os.listdir(EXAMPLES)):
            with open(os.path.join(EXAMPLES, f), encoding='utf-8') as h:
                made, _, _ = generator.generate(json.load(h), cat)
            folder = os.path.join(cls.tmp.name, f[:-5])
            generator.write(made, folder)
            root = next(os.path.join(folder, x) for x in os.listdir(folder) if x.endswith('.kicad_sch'))
            cls.roots[f[:-5]] = root
            cls.docs[f[:-5]] = board.build(root, LIB)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_files_are_valid(self):
        for n, d in self.docs.items():
            with self.subTest(n):
                self.assertEqual(board.problems(d, self.roots[n]), [])

    def test_blocks_and_nets_match_the_plan_of_the_generator(self):
        for n, d in self.docs.items():
            with open(os.path.join(os.path.dirname(self.roots[n]), 'plan.json'), encoding='utf-8') as f:
                plan = json.load(f)['blocks']
            found = {b['name']: b for b in d['blocks']}
            nets = Network.of_board(self.roots[n])
            for name, p in plan.items():
                if p['block'] not in LIB.blocks:         # the plain pin headers of the generator
                    self.assertTrue(name.startswith('HDR_'), name)
                    continue
                with self.subTest(f'{n} {name}'):
                    self.assertEqual(found[name]['block'], p['block'])
                    for a, b in p['nets'].items():
                        got = found[name]['nets'].get(a, a)
                        if nets.net(b) is not None:
                            self.assertIs(nets.net(got), nets.net(b), f'{a}: {got} is not {b}')

    def test_rails_from_the_values_on_the_board(self):
        d = self.docs['power-only']
        for net, volts in (('+5V', 5), ('+3V3', 3.3), ('+1V8', 1.8)):
            self.assertAlmostEqual(test_of(d, 'v.rail.p' + net[1:].lower())['limits']['nom'], volts, delta=volts * .02)

    def test_rails_are_read_in_the_order_of_the_power_tree(self):
        ids = [t['id'] for t in self.docs['industrial-io']['tests']]
        self.assertLess(ids.index('v.rail.vin-raw'), ids.index('v.rail.p12v'))
        self.assertLess(ids.index('v.rail.p12v'), ids.index('v.rail.p3v3'))
        states = [board.STATES.index(t['state']) for t in self.docs['industrial-io']['tests']]
        self.assertEqual(states, sorted(states))

    def test_changed_parts_and_wrong_supplies_are_reported(self):
        d = self.docs['power-only']
        self.assertTrue(any('R206' in r for b in d['blocks'] for r in b.get('review', [])))
        d = board.build(self.roots['motor-driver'], LIB, dict([board.parse_supply('VIN_RAW=60')]))
        self.assertTrue(any('INPUT' in p and '60 V' in p for p in d['open_points']), d.get('open_points'))

    def test_block_only_tests_stay_out(self):
        d = self.docs['motor-driver']
        self.assertFalse([t for t in d['tests'] if 'reverse-polarity' in t['id']])
        self.assertTrue(next(b for b in d['blocks'] if b['name'] == 'INPUT')['not_copied'])

    def test_blocks_are_found_without_groups_and_twice_on_a_sheet(self):
        from boardgen import sexpr as sx
        b = LIB['CAN_TCAN3413']
        with open(b.path, encoding='utf-8') as f:
            text = f.read()
        self.assertNotIn('(group', text)
        tree = sx.parse(text)

        def moved(node, dx, tag):
            out = []
            for x in node:
                if isinstance(x, list):
                    if x and x[0] in ('at', 'xy') and len(x) > 2:
                        x = [x[0], str(round(float(x[1]) + dx, 4)), *x[2:]]
                    else:
                        x = moved(x, dx, tag)
                        if x[0] == 'uuid':
                            x = ['uuid', sx.Q(tag + str(x[1])[len(tag):])]
                        elif x[0] in ('label', 'reference') or x[:2] == ['property', 'Reference']:
                            i = 2 if x[0] == 'property' else 1
                            x = [*x[:i], sx.Q(tag + '_' + str(x[i])) if x[0] == 'label' else x[i], *x[i + 1:]]
                out.append(x)
            return out
        second = [x for x in moved(tree, 500.38, 'ffff') if isinstance(x, list) and x[0] in ('symbol', 'wire', 'label', 'junction', 'no_connect', 'text')]
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'two.kicad_sch')
            with open(p, 'w', encoding='utf-8') as f:
                f.write(sx.dump(tree + second))
            d = board.build(p, LIB)
        self.assertEqual([x['name'] for x in d['blocks']], ['CAN_TCAN3413', 'CAN_TCAN3413-2'])
        self.assertEqual(d['blocks'][1]['nets']['CAN_TXD'], 'ffff_CAN_TXD')
        self.assertFalse([x for x in d['blocks'] if x.get('review')])

    def test_hand_written_parts_survive_a_new_run(self):
        root = self.roots['usb-instrument']
        old = board.build(root, LIB)
        t = test_of(old, 'v.rail.p3v3')
        t.update(origin='manual', title='Mine')
        old['tests'].append(dict(id='my.test', title='Own', type='functional', origin='manual', state='running', measure={'quantity': 'x'}, expect='y', basis={'kind': 'to-fill', 'text': 'z'}))
        test_of(old, 'sys.main')['title'] = 'Reads a voltage'
        new = board.build(root, LIB, dict([board.parse_supply('VBUS=4.5:5:5.5')]) if Network.of_board(root).net('VBUS') else (), old)
        self.assertEqual(test_of(new, 'v.rail.p3v3')['title'], 'Mine')
        self.assertEqual(test_of(new, 'my.test')['title'], 'Own')
        self.assertEqual(test_of(new, 'sys.main')['title'], 'Reads a voltage')

    def test_command_line_and_sheet(self):
        root = self.roots['bus-expansion']
        code, text = quiet('board', root)
        self.assertEqual(code, 0, text)
        out = board.path_for(root)
        doc = files.load(out)
        with open(out[:-5] + '.html', encoding='utf-8') as f:
            page = f.read()
        self.assertEqual(len(re.findall(r'<tr id="', page)), len(doc['tests']))
        self.assertNotRegex(page, r'@[A-Z]+@|https?://')
        self.assertEqual(quiet('board', root, '--check')[0], 0)
        doc['tests'][-1]['title'] = 'changed'
        doc['tests'][-1]['origin'] = 'block'
        files.save(out, doc)
        self.assertEqual(quiet('board', root, '--check')[0], 1)
        res = os.path.join(self.tmp.name, 'r.json')
        with open(res, 'w', encoding='utf-8') as f:
            json.dump({'format': 'blocktest-results/1', 'name': doc['name'], 'readings': {'v.rail.p3v3': {'value': '5'}}}, f)
        code, text = quiet('results', out, res)
        self.assertEqual(code, 1)
        self.assertIn('FAIL  v.rail.p3v3', text)

    def test_text_from_a_schematic_cannot_break_the_sheet(self):
        d = copy.deepcopy(self.docs['bus-expansion'])
        d['name'] = '</script><b>x'
        d['tests'][0]['title'] = '<img src=x>'
        page = sheet.render(d)
        self.assertNotIn('</script><b>', page)
        self.assertNotIn('<img', page)

    def test_wrong_input(self):
        with self.assertRaises(ValueError):
            board.parse_supply('VIN')
        with self.assertRaises(ValueError):
            board.parse_supply('VIN=5:3:6')
        with self.assertRaises(SystemExit):
            quiet('board', 'missing.kicad_sch')
        with self.assertRaises(SystemExit):
            quiet('check', 'NO_SUCH_BLOCK')


class Calculation(unittest.TestCase):
    def test_wrong_net_in_the_model_is_reported(self):
        d = Derive(Network.of_block(LIB['CAN_TCAN3413']), Model({'supplies': {'NOPE': {'nom': 1}}}))
        self.assertEqual(d.problems, ['the schematic has no net "NOPE"'])


if __name__ == '__main__':
    unittest.main()
