import unittest

from engine import Engine
from engine.period import PeriodEngine
from engine.subprime import BANK, MONTHS, RATES, H8, flags, loans, scenario
from engine.crisis import sample
from engine.crisis_report import check_path, interval


class Periods(unittest.TestCase):
    def test_cross_period_arrears(self):
        w = PeriodEngine({'firm': {'x': 2}, 'h': {'cash': 1, 'work': 1}, 'employer': {'cash': 6}},
                         credit=[['firm', 'h', 7]], trace=True)
        h, f = w.agent('h'), w.agent('firm')
        for n in (4, 3):
            f.sell('x', 1, n, terms=(1,))
            h.buy('x', 1, n, terms=(1,))
            w.run(w.time+1)
            w.close_period()
        self.assertEqual(h.balance().overdue, 6)
        self.assertEqual(f.balance().receivable, 6)
        self.assertEqual(h.balance('x').available, 2)
        h.sell('work', 1, 6)
        w.agent('employer').buy('work', 1, 6)
        w.run(w.time+1)
        self.assertEqual(f.balance().total, 7)
        self.assertEqual(len(set(w.claims)), 3)
        w.close_period()
        self.assertEqual(h.balance().overdue, 0)
        self.assertFalse(w.claims)
        w.audit()

    def test_maturity_and_no_early_roll(self):
        w = PeriodEngine({'a': {}, 'b': {'cash': 10}})
        w.list_note('day1', 'a', 1, 10, 1, 1)
        w.agent('a').sell('day1', 1, 10)
        w.agent('b').buy('day1', 1, 10)
        w.run(0)
        with self.assertRaises(ValueError):
            w.close_period()
        w.run(1).close_period()
        self.assertEqual(w.agent('a').balance().overdue, 1)
        self.assertEqual(w.agent('b').balance().receivable, 1)
        with self.assertRaises(ValueError):
            w.list_note('day1', 'a', 1, 10, 1, 2)
        with self.assertRaises(TypeError):
            w.snapshot()

    def test_same_clearing_code(self):
        for name in ('_match', '_deliver', '_pay', '_clear', '_mature', 'audit'):
            self.assertIs(getattr(PeriodEngine, name), getattr(Engine, name))


class Subprime(unittest.TestCase):
    def test_inputs(self):
        self.assertEqual(MONTHS, [f'{2005+i//12}-{i%12+1:02}' for i in range(72)])
        self.assertEqual(RATES[11], 4.33)
        self.assertAlmostEqual(H8*.06/(1+H8*.06), 302.4/8734.2)
        loan = list(loans(RATES))
        self.assertEqual(len(loan), len(BANK))
        self.assertEqual(loan[0][0][1], loan[0][12][1])
        self.assertGreater(loan[0][13][1], loan[0][12][1])
        self.assertEqual(loan[-1][0][1], loan[-1][-1][1])

    def test_future_rates_never_affect_earlier_orders(self):
        change = MONTHS.index('2007-01')
        alt = RATES[:change]+(0.,)*(len(RATES)-change)
        x = scenario(9, RATES[:change+3], detail=True)
        y = scenario(9, alt[:change+3], detail=True)
        # Jan mean is first used in February. Each month spans 20 ticks.
        stop = (change-12+1)*20
        prefix = lambda e: [r for r in e if r['time'] < stop]
        self.assertEqual(prefix(x[3]), prefix(y[3]))
        self.assertNotEqual(x[3], y[3])

    def test_freeze_is_not_just_no_trading(self):
        stress = (9, 2, 30, 20)
        self.assertEqual(flags([stress]*5, 1200), (True, True))
        self.assertEqual(flags([(9, 2, 30, 18)]*5, 1200), (True, False))
        for bad in ((0, 2, 0, 30), (10, 2, 20, 30), (0, 1, 30, 20)):
            self.assertEqual(flags([stress]*4+[bad], 1200), (False, False))
        self.assertEqual(flags([(0, 2, 30, 20)]*5, 0), (False, False))
        self.assertAlmostEqual(interval(0, 10000)[1], .0384, places=4)

    def test_replay_and_strict_time_order(self):
        r = sample(('history', 33))
        days = check_path({k: str(v) for k,v in r.items()})
        self.assertEqual([d['month'] for d in days], ['2007-01']*5)
        self.assertTrue(all(d['unpaid'] > 0 for d in days))
        self.assertGreater(r['mortgage_late'], r['freeze'])
        self.assertEqual(r['strict'], '-')

    def test_alternative_spending_order_reaches_home_auction(self):
        r = sample(('essentials', 4))
        self.assertGreater(r['sales'], 0)
        self.assertLessEqual(r['sales'], len(BANK))
