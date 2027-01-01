import unittest
from copy import deepcopy

from engine import Engine
from engine.__main__ import demo
from engine.calibration import history, evaluate
from engine.scenarios import paired, household_market, redistribute, consume, score


class Native(unittest.TestCase):
    def test_as_of_filter(self):
        rows = history()
        self.assertEqual(len(rows), 84)
        base, scores = evaluate(rows)
        self.assertEqual(len(base), 128)
        self.assertTrue(all(r['n'] == 64 for r in scores))
        perturbed = deepcopy(rows)
        for r in perturbed[19:]:
            for k in ('pce', 'dspi', 'tdsp'):
                r[k] *= 1.25
        other, _ = evaluate(perturbed)
        for x, y in zip(base[:2], other[:2]):
            self.assertNotEqual(x.pop('actual'), y.pop('actual'))
            self.assertEqual(x, y)

    def test_controlled_experiments(self):
        base, plans, pool = household_market(3, 70)
        self.assertEqual(len(plans), 40)
        for rule in ('none', 'equal', 'loss'):
            w = base.fork()
            redistribute(w, plans, pool, rule)
            result = score(consume(w, plans), plans)
            self.assertEqual(result['transfers'], 0 if rule == 'none' else pool//2)
            self.assertLessEqual(result['bought'], base.agent('firm').balance('power').total)
            self.assertEqual(w.agent('AI').balance('compute').total, 0)
            self.assertEqual(w.events, Engine.restore(w.snapshot()).events)
        self.assertEqual(base.time, 1)

    def test_no_treatment(self):
        scenarios = paired(1)
        controls = [next(scenarios)[1].snapshot() for _ in range(3)]
        self.assertEqual(len(set(controls)), 1)

    def test_demo(self):
        w = demo()
        self.assertEqual(w.agent('plant').balance().total, 40)
        self.assertEqual(w.agent('household').balance().total, 84)
        self.assertEqual(w.agent('household').balance().overdue, 0)
        self.assertTrue(any(c.late and c.settled == 6 for c in w.claims.values()))

    def test_buffer_changes_fills_not_required_debt(self):
        data = history()
        base, _ = evaluate(data)
        stress, _ = evaluate(data, buffer_pct=0)
        self.assertTrue(any(s['unfilled'] > b['unfilled'] for s, b in zip(stress, base)))
        for s, b in zip(stress, base):
            self.assertEqual(s['required'], b['required'])
            self.assertEqual(s['demand'], b['demand'])
            self.assertLessEqual(s['engine'], b['engine'])
