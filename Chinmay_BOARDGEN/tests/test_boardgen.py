"""Run with: python -m unittest discover -s tests   (from Chinmay_BOARDGEN, no packages needed)

BOARDGEN_LIB can name another library folder. Examples that need a block which is not in the library are skipped.
"""
import copy
import http.client
import json
import os
import random
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from boardgen import build, form, library, optimize, planner, sexpr, verify  # noqa: E402
from boardgen.server import make_server  # noqa: E402

ROOTS = [os.environ['BOARDGEN_LIB']] if 'BOARDGEN_LIB' in os.environ else None
CAT = build.load(ROOTS)
EXAMPLES = {}
for _n in sorted(os.listdir(os.path.join(HERE, 'examples'))):
    with open(os.path.join(HERE, 'examples', _n), encoding='utf-8') as _f:
        EXAMPLES[_n[:-5]] = json.load(_f)
SMALL = EXAMPLES['bus-expansion']                    # needs only blocks that have been in the library from the start


def run(test, doc, cat=None):
    """Generates, or skips the test when the library folder has no block for the board."""
    try:
        return build.generate(copy.deepcopy(doc), cat or CAT)
    except planner.PlanError as e:
        if any('not in the library folder' in d for d in e.details):
            test.skipTest(str(e))
        raise


class Generate(unittest.TestCase):
    def test_examples_have_no_problems(self):
        for name, doc in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(run(self, doc)[1]['errors'], [])

    def test_same_form_gives_same_files(self):
        for name in ('bus-expansion', 'motor-driver'):
            with self.subTest(name):
                a = run(self, EXAMPLES[name])[0]
                self.assertEqual(a, run(self, EXAMPLES[name], build.load(ROOTS))[0])

    def test_order_of_the_form_does_not_matter(self):
        doc = copy.deepcopy(SMALL)
        a = run(self, doc)[0]
        random.Random(1).shuffle(doc['functions'])
        doc['functions'].reverse()
        self.assertEqual(a, run(self, dict(reversed(list(doc.items()))))[0])

    def test_check_finds_a_broken_connection(self):
        files, _, p = run(self, SMALL)
        for what in ('hierarchical_label', 'wire'):
            f = dict(files)
            t = sexpr.parse(f['sheets/CONNECTORS.kicad_sch'])
            t.remove(sexpr.kids(t, what)[0])
            f['sheets/CONNECTORS.kicad_sch'] = sexpr.dump(t)
            self.assertTrue(verify.verify(f, p, p.plan, CAT)['errors'], what)

    def test_check_finds_a_short(self):
        files, _, p = run(self, SMALL)
        root = sexpr.parse(files[p.name + '.kicad_sch'])
        a = next(l for l in sexpr.kids(root, 'label') if l[1] == 'GND')
        b = next(l for l in sexpr.kids(root, 'label') if l[1] == '+3V3')
        a, b = sexpr.kid(a, 'at'), sexpr.kid(b, 'at')
        root.append(['wire', ['pts', ['xy', a[1], a[2]], ['xy', b[1], b[2]]], ['uuid', sexpr.Q('x')]])
        errors = verify.verify({**files, p.name + '.kicad_sch': sexpr.dump(root)}, p, p.plan, CAT)['errors']
        self.assertTrue(any('shorted' in e for e in errors), errors)

    def test_references_are_unique_and_final(self):
        _, _, p = run(self, SMALL)
        refs = [str(sexpr.prop(s, 'Reference')) for sh in p.sheets.values() for s in sexpr.kids(sh['tree'], 'symbol') if sexpr.val(s, 'unit', '1') == '1']
        self.assertEqual(len(refs), len(set(refs)))
        self.assertFalse([r for r in refs if '?' in r])


class DesignRules(unittest.TestCase):
    """Flaws found in the review of the irrigation controller demo."""

    @staticmethod
    def symbol(project, sheet, a, b):
        """The two-pin part between two nets of a sheet."""
        tree = project.sheets[sheet]['tree']
        return [s for s, (x, y) in project._two_pin(library.extract_nets(tree), tree)
                if any(a in p.labels | p.power and b in q.labels | q.power for p, q in ((x, y), (y, x)))]

    def test_receiver_output_never_floats(self):
        p = run(self, SMALL)[2]
        (r,) = self.symbol(p, 'RS485_1', 'RS485_RO', 'VCC_485')
        self.assertEqual(sexpr.val(r, 'dnp'), 'no')

    def test_changed_resistors_have_a_second_source(self):
        from boardgen.writer import panasonic
        for v, mpn in (('95.3k', 'ERJ-3EKF9532V'), ('53.6R', 'ERJ-3EKF53R6V'), ('100R', 'ERJ-3EKF1000V'), ('1M', 'ERJ-3EKF1004V'), ('124R', 'ERJ-3EKF1240V'), ('280k', 'ERJ-3EKF2803V')):
            self.assertEqual(panasonic(v)['MPN2'], mpn)

    def test_usb_host_is_detected_on_boards_with_their_own_supply(self):
        doc = copy.deepcopy(EXAMPLES['irrigation-controller'])
        p = run(self, doc)[2].plan
        self.assertTrue([x for x in p.pinmap if x['net'] == 'USB1_VBUS_DET_N' and x['pin']])
        # with every pin taken, the detect pin must not cost an external CAN controller
        next(f for f in doc['functions'] if f['id'] == 'gpio_header')['count'] = 4
        p = run(self, doc)[2].plan
        self.assertEqual(p.inst['CAN1'].block, 'CAN_TCAN1044AV')
        self.assertTrue([w for w in p.warnings if 'VBUS' in w])
        p = run(self, EXAMPLES['usb-instrument'])[2].plan
        self.assertFalse([x for x in p.pinmap if 'DET' in x['net']])

    def test_pwm_outputs_have_their_own_channel(self):
        doc = {**EXAMPLES['motor-driver'], 'functions': [{'id': 'processor'}, {'id': 'h_bridge', 'count': 2, 'where': {'amps': 1}}, {'id': 'gate_driver', 'count': 2}]}
        fit = run(self, doc)[2].plan.fit
        used = [v['unit'] for k, v in fit.items() if k.split('/')[-1] in ('HB_A_LO', 'HB_B_LO', 'GD_IN')]
        self.assertEqual((len(used), len(set(used))), (6, 6), used)
        self.assertEqual(fit['HBRIDGE1/HB_A_LO']['unit'].split('_')[0], fit['HBRIDGE1/HB_B_LO']['unit'].split('_')[0])

    def field_node(self, *functions):
        return {**SMALL, 'functions': [{'id': 'processor'}, *functions],
                'power': {'input': {'type': 'dc', 'vmin': 10, 'vnom': 12, 'vmax': 14}, 'rails': [{'voltage': 3.3, 'extra_load_ma': 100}]}}

    def test_voltage_input_is_scaled_to_the_range(self):
        for volts, value, full in ((10, '294k', 10.07), (24, '102k', 24.52), (5, '464k', 7.26), (60, '39.2k', 59.95), (None, '39.2k', 59.95)):
            files, check, p = run(self, self.field_node({'id': 'voltage_input', 'where': {'volts': volts} if volts else {}}))
            self.assertEqual(check['errors'], [])
            tree = sexpr.parse(files['sheets/VIN_SENSE1.kicad_sch'])
            parts = {str(sexpr.prop(s, 'Value')): s for s in sexpr.kids(tree, 'symbol')}
            r = float(value[:-1]) * 1000
            self.assertIn(value, parts)
            self.assertAlmostEqual(2.4 * (940e3 + r) / r, full, delta=0.01)
            self.assertGreaterEqual(full, 0.99 * (volts or 0))
            if value != '39.2k':
                self.assertNotIn('39.2k', parts)
                self.assertTrue(str(sexpr.prop(parts[value], 'MPN2')).startswith('ERJ-3EKF'))
                self.assertTrue([t for t in sexpr.kids(tree, 'text') if str(t[1]).startswith('THIS BOARD: 0 to')])

    def test_poor_use_of_a_range_is_reported(self):
        for amps, warned in ((0.5, 1), (4, 0)):
            p = run(self, self.field_node({'id': 'current_low_side', 'where': {'amps': amps}}))[2].plan
            self.assertEqual(len([w for w in p.warnings if w.startswith('ISENSE_LO1')]), warned)

    def test_a_new_supply_counts_when_blocks_are_chosen(self):
        cat, doc = build.load(ROOTS), self.field_node({'id': 'can'})
        p = run(self, doc, cat)[2].plan
        (w,) = [w for w in p.warnings if w.startswith('+5V: This supply is there only for CAN1')]
        self.assertIn('No other block', w)
        # the same choice when another CAN block, one rank more expensive, runs from 3.3 V
        first = p.inst['CAN1'].block
        other = next(b for b in cat.of('can') if b != first and cat.available(b) and 'can' in cat.entries[b]['host'])
        e = cat.entries[other] = copy.deepcopy(cat.entries[other])
        e['rank'] = cat.entries[first]['rank'] + 1
        e['supply'] = {k: {**v, 'min': 3.0, 'nom': 3.3} for k, v in e['supply'].items()}
        p = planner.make_plan(cat, form.parse(copy.deepcopy(doc), cat))
        self.assertEqual((p.inst['CAN1'].block, list(p.rails)), (other, ['+3V3']))
        why = next(o['why'] for d in p.decisions for o in d['others'] if o['block'] == first)
        self.assertIn('+5V supply', why)
        # when the board has 5 V anyway, the cheaper block wins again
        doc['power']['rails'].append({'voltage': 5, 'extra_load_ma': 10})
        self.assertEqual(planner.make_plan(cat, form.parse(doc, cat)).inst['CAN1'].block, first)

    def test_supply_error_names_the_block(self):
        doc = copy.deepcopy(EXAMPLES['irrigation-controller'])
        run(self, doc)
        doc['power']['input']['vmax'] = 14.4
        with self.assertRaises(planner.PlanError) as c:
            build.generate(doc, CAT)
        self.assertIn('HBRIDGE1', c.exception.details[0])


class ExtraBlocks(unittest.TestCase):
    def doc(self, **x):
        return {'form_version': 1, 'project': {'name': 'x'}, 'power': {'input': {'type': 'dc', 'vmin': 10, 'vnom': 12, 'vmax': 14}, 'rails': [{'voltage': 3.3}]},
                'functions': [{'id': 'processor'}], 'extra_blocks': [{'name': 'MEM', **x}]}

    def test_load_and_processor_pin(self):
        b = next(n for n, k in sorted(CAT.lib.blocks.items()) if len(set(k.supplies) - {'GND'}) == 1 and len(set(k.labels) - set(k.supplies)) > 1 and n in CAT.entries)
        blk = CAT.lib[b]
        s, port = next(p for p in blk.supplies if p != 'GND'), sorted(set(blk.labels) - set(blk.supplies))[0]
        d = self.doc(block=b, connect={s: '+3V3', port: 'MCU:gpio'}, load_ma={s: 120})
        _, check, p = run(self, d)
        self.assertEqual(check['errors'], [])
        net = p.plan.inst['MEM'].nets[port]
        self.assertTrue([x for x in p.plan.pinmap if x['net'] == net and x['pin']])
        self.assertIn(('MEM', 120), p.plan.rails['+3V3']['loads'])
        del d['extra_blocks'][0]['load_ma']
        d['extra_blocks'][0]['connect'][s] = '+3V3'
        entry = CAT.entries.pop(b, None)
        try:
            self.assertTrue([w for w in run(self, d)[2].plan.warnings if w.startswith('MEM: The current')])
        finally:
            if entry:
                CAT.entries[b] = entry
        for bad in ({'connect': {s: 'MCU:gpio'}}, {'connect': {s: '+3V3', port: 'MCU:dac'}}, {'connect': {s: '+3V3'}, 'load_ma': {'NOPE': 1}}):
            with self.assertRaises(form.FormError):
                form.parse(self.doc(block=b, **bad), CAT)

    def test_sheet_with_many_supply_symbols(self):
        name = 'FPGA_ARTIX7_35T'
        if name not in CAT.lib:
            self.skipTest('block missing')
        con = {s: '+3V3' if s == '+3V3' else 'F_' + s.strip('+') for s in CAT.lib[name].supplies if s != 'GND'}
        _, check, p = run(self, self.doc(block=name, connect=con))
        self.assertFalse([e for e in check['errors'] if 'is used' in e])


class Optimizations(unittest.TestCase):
    GOOD = {'change': 'Use one capacitor', 'parts': [], 'blocks': [], 'saves': '1 fewer BOM line', 'gives_up': 'nothing', 'check': 'the voltage rating'}

    def ask(self, proposals):
        self.asked = getattr(self, 'asked', 0) + 1
        return {'proposals': proposals}, 'test', {'input_tokens': 1, 'output_tokens': 1}

    def test_the_sheet_changes_nothing_else(self):
        plain = run(self, SMALL)[0]
        files, check, p = build.generate(copy.deepcopy(SMALL), CAT, lambda q: optimize.advise(q, use_claude=False))
        self.assertEqual(check['errors'], [])
        self.assertTrue(p.advice['proposals'])
        for n, t in plain.items():
            if n.startswith('sheets/') or n in ('bom.csv', 'requirements.json'):
                self.assertEqual(files[n], t, n)
        tree = sexpr.parse(files['sheets/OPTIMIZATIONS.kicad_sch'])
        self.assertFalse([e for e in tree if isinstance(e, list) and e[0] in ('symbol', 'wire', 'label', 'hierarchical_label', 'global_label')])

    def test_bad_proposals_are_dropped(self):
        p = run(self, SMALL)[2]
        ps = optimize.parts(p)
        fine, held = (next(r for r, x in ps.items() if x['critical'] == c and r[0] == 'R') for c in (False, True))
        g = {**self.GOOD, 'parts': [fine]}
        bad = [{**g, 'parts': ['R9999']}, {**g, 'check': 'look at R9998'}, {**g, 'parts': [held]}, {**g, 'saves': 'about $0.10'}, {**g, 'blocks': ['LDO_NOT_HERE']}, {**g, 'parts': []}, {'change': 'x'}, 'text', {**g, 'saves': 3}]
        kept, dropped = optimize.screen(p, [g] + bad)
        self.assertEqual((len(kept), len(dropped)), (1, len(bad)), dropped)
        self.assertEqual(optimize.screen(p, None), ([], []))
        self.assertNotIn('${', optimize.screen(p, [{**g, 'saves': 'a ${B} c\nd'}])[0][0]['saves'])

    def test_answer_is_used_again(self):
        with tempfile.TemporaryDirectory() as d:
            def go(ask, **k):
                files, _, p = build.generate(copy.deepcopy(SMALL), CAT, lambda q: optimize.advise(q, os.path.join(d, q.name), ask=ask, **k))
                build.write(files, os.path.join(d, p.name))
                return files, p
            r = next(r for r, x in optimize.parts(run(self, SMALL)[2]).items() if not x['critical'])
            ask = lambda prompt: self.ask([{**self.GOOD, 'parts': [r]}])
            a, p = go(ask)
            b, _ = go(ask)
            self.assertEqual((a, self.asked, p.advice['source']), (b, 1, 'claude'))
            go(ask, again=True)
            self.assertEqual(self.asked, 2)

    def test_board_is_written_without_claude(self):
        def fail(prompt):
            raise optimize.NoAnswer('no network')
        _, check, p = build.generate(copy.deepcopy(SMALL), CAT, lambda q: optimize.advise(q, ask=fail))
        self.assertEqual((check['errors'], p.advice['source']), ([], 'rules'))
        self.assertIn('no network', p.advice['note'])

    def test_names_of_the_project_are_not_sent(self):
        doc = copy.deepcopy(SMALL)
        doc['project'].update(name='secret-name', title='Secret title', company='Secret company')
        seen = []
        build.generate(doc, CAT, lambda q: optimize.advise(q, ask=lambda t: (seen.append(t), self.ask([]))[1]))
        self.assertNotIn('secret', seen[0].lower())


class Requirements(unittest.TestCase):
    def test_every_problem_is_reported(self):
        with self.assertRaises(form.FormError) as c:
            form.parse({'form_version': 2, 'colour': 1, 'power': {'input': {'vmin': 9, 'vnom': 5, 'vmax': 'x'}}, 'functions': [{'id': 'nope'}]}, CAT)
        text = str(c.exception)
        for part in ('form_version', 'colour', 'project.name', 'vmax', 'nope'):
            self.assertIn(part, text)

    def test_names_cannot_leave_the_folder(self):
        for name in ('../x', 'a/b', 'a\\b', '', '.x', 'a\n'):
            with self.assertRaises(form.FormError):
                form.parse({**SMALL, 'project': {'name': name}}, CAT)

    def test_impossible_board_says_why(self):
        doc = {**SMALL, 'functions': [{'id': 'adc', 'where': {'bits': 40}}]}
        with self.assertRaises(planner.PlanError) as c:
            build.generate(doc, CAT)
        self.assertTrue(c.exception.details)

    def test_avoided_block_is_not_used(self):
        first = {i.block for i in run(self, SMALL)[2].plan.inst.values()}
        block = next(b for b in sorted(first) if b.startswith('CAN_'))
        doc = {**SMALL, 'preferences': {'avoid': [block]}}
        self.assertNotIn(block, {i.block for i in run(self, doc)[2].plan.inst.values()})

    def test_catalogue_matches_the_blocks(self):
        self.assertEqual(CAT.check(), [])


class Regulators(unittest.TestCase):
    def test_feedback_resistors_give_the_voltage(self):
        """All dividers of one block must imply the same reference voltage. The 1117 types have theirs across the top resistor."""
        from boardgen.power import vout_table
        from boardgen.writer import ohms
        seen = 0
        for b in CAT.of('regulator'):
            if b not in CAT.lib:
                continue
            rows = [r for r in vout_table(CAT.lib[b]) if r['top'] and r['bottom']]
            ratio = [ohms(r['top']) / ohms(r['bottom']) for r in rows]
            spread = []
            for q in (ratio, [1 / x for x in ratio]):
                refs = [r['vout'] / (1 + x) for r, x in zip(rows, q)]
                spread.append(max(refs) / min(refs) - 1 if refs else 0)
            seen += len(rows)
            self.assertLess(min(spread), 0.05, b)
        self.assertGreater(seen, 20)

    def test_voltage_reaches_the_schematic(self):
        _, _, p = run(self, {**EXAMPLES['power-only'], 'power': {**EXAMPLES['power-only']['power'], 'rails': [{'voltage': 5, 'extra_load_ma': 500}, {'voltage': 1.8, 'extra_load_ma': 100}]}})
        self.assertEqual({n: r['volts'] for n, r in p.plan.rails.items()}, {'+5V': 5.0, '+1V8': 1.8})


class Files(unittest.TestCase):
    def test_edited_files_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            build.write({'a.kicad_sch': 'one'}, d)
            build.write({'a.kicad_sch': 'two'}, d)
            with open(os.path.join(d, 'a.kicad_sch'), 'w') as f:
                f.write('my edit')
            with self.assertRaises(build.OutputError):
                build.write({'a.kicad_sch': 'three'}, d)
            back = build.write({'a.kicad_sch': 'three'}, d, replace=True)
            with open(os.path.join(back, 'a.kicad_sch')) as f:
                self.assertEqual(f.read(), 'my edit')

    def test_parser_round_trip(self):
        b = next(iter(CAT.lib.blocks.values()))
        self.assertEqual(sexpr.parse(sexpr.dump(b.tree)), b.tree)
        self.assertTrue(library.extract_nets(b.tree))


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = make_server(CAT, cls.tmp.name, 0)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def ask(self, method, path, body=None, **head):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=60)
        c.request(method, path, json.dumps(body) if body is not None else None, {'Content-Type': 'application/json', **head})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    def test_generate(self):
        code, data = self.ask('POST', '/api/generate', {'form': SMALL})
        if code == 422 and b'not in the library folder' in data:
            self.skipTest('block missing')
        r = json.loads(data)
        self.assertEqual((code, r['errors']), (200, []))
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, 'bus-expansion', 'bus-expansion.kicad_pro')))
        self.assertEqual(self.ask('GET', f'/result/{r["id"]}/project.zip')[1][:2], b'PK')

    def test_other_sites_are_refused(self):
        self.assertEqual(self.ask('GET', '/api/setup', Host='evil.example')[0], 403)
        self.assertEqual(self.ask('POST', '/api/generate', {'form': SMALL}, Origin='http://evil.example')[0], 403)
        self.assertEqual(self.ask('GET', '/../__main__.py')[0], 404)


if __name__ == '__main__':
    unittest.main()
