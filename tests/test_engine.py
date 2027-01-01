import unittest

from engine import Engine


class Trading(unittest.TestCase):
    def test_public_surface(self):
        a = Engine({'A': {}}).agent('A')
        self.assertEqual(sorted(k for k in dir(a) if not k.startswith('_')), ['balance', 'buy', 'sell'])

    def test_price_time_partial_and_holds(self):
        w = Engine({'A': {'grain': 4}, 'B': {'grain': 3}, 'C': {'cash': 40}})
        a, b, c = map(w.agent, 'ABC')
        one = a.sell('grain', 3, 6)
        two = b.sell('grain', 3, 5)
        three = a.sell('grain', 1, 6)
        w.run(0)
        self.assertEqual(a.balance('grain').held, 4)
        reject = a.sell('grain', 1, 1)
        c.buy('grain', 5, 8)
        w.run(0)
        self.assertEqual(w.orders[reject].status, 'rejected')
        self.assertEqual([t.sell for t in w.contracts.values()], [two, one])
        self.assertEqual((c.balance().available, a.balance().total, b.balance().total), (13, 12, 15))
        self.assertEqual(a.balance('grain').held, 2)
        w.cancel('A', one)
        w.cancel('A', three)
        w.run(1)
        self.assertEqual(a.balance('grain').available, 2)
        self.assertEqual(c.balance('grain').total, 5)

    def test_spot_delivery_and_production(self):
        w = Engine({'plant': {'wood': 4, 'power': 2}, 'buyer': {'cash': 21}},
                   recipes={'chair': {'wood': 2, 'power': 1}})
        s, b = w.agent('plant'), w.agent('buyer')
        offer = s.sell('chair', 2, 9, make=True, delivery=5)
        b.buy('chair', 2, 10, delivery=5)
        w.run(0)
        self.assertEqual(b.balance().available, 3)
        self.assertEqual(s.balance('power').available, 0)
        w.cancel('plant', offer)
        other = b.buy('unfunded', 1, 4)
        impossible = s.sell('chair', 1, 1, make=True)
        w.run(4)
        self.assertEqual([w.orders[k].status for k in (other, impossible)], ['rejected']*2)
        self.assertEqual(b.balance('chair').total, 0)
        w.run(5)
        self.assertEqual((b.balance('chair').total, s.balance('wood').total), (2, 0))
        self.assertEqual(s.balance().total, 18)

    def test_bond_transfer(self):
        w = Engine({'G': {'cash': 6}, 'A': {'cash': 100}, 'B': {'cash': 110}},
                   notes={'note': ['G', 2, 100, 6, 10]})
        g, a, b = map(w.agent, 'GAB')
        g.sell('note', 1, 100)
        a.buy('note', 1, 100)
        a.sell('note', 1, 105, at=2)
        b.buy('note', 1, 105, at=2)
        b.sell('note', 1, 110, at=3)
        w.run(9)
        self.assertEqual(b.balance('note').held, 1)
        w.run(10)
        self.assertEqual([x.balance().total for x in (g, a, b)], [0, 105, 111])
        self.assertEqual([(x.creditor, x.kind, x.paid) for x in w.claims.values()
                          if x.ref == 'note'], [('B', 'principal', 100), ('B', 'coupon', 6)])
        self.assertEqual(w.ledger.book['B', 'realized_gain'], 5)
        self.assertEqual(w.ledger.book['G', 'issued/note'], 0)
        self.assertEqual(b.balance('note').total, 0)

    def test_credit_delivery_instalment_and_fork(self):
        w = Engine({'A': {'food': 5}, 'B': {'cash': 4, 'work': 1}, 'C': {'cash': 7}},
                   credit=[['A', 'B', 11]])
        a, b, c = map(w.agent, 'ABC')
        a.sell('food', 2, 11, terms=(1, 3), delivery=2)
        b.buy('food', 2, 11, terms=(1, 3), delivery=2)
        w.run(2)
        self.assertEqual(b.balance('food').total, 1)
        self.assertEqual((a.balance().receivable, b.balance().payable), (11, 11))
        w.run(3)
        self.assertEqual(b.balance().overdue, 1)
        original = w.snapshot()
        v = Engine.restore(original)
        self.assertEqual(v.events, w.events)
        self.assertEqual(v.ledger.journal, w.ledger.journal)
        self.assertEqual(original, v.snapshot())
        branch = w.fork()
        branch.agent('B').sell('work', 1, 7, at=7)
        branch.agent('C').buy('work', 1, 7, at=7)
        branch.run(8)
        self.assertEqual(branch.claims['P1'].settled, 7)
        self.assertEqual(b.balance().overdue, 1)
        self.assertEqual(original, w.snapshot())
        self.assertEqual(Engine.restore(branch.snapshot()).events, branch.events)

    def test_cycle(self):
        for rule, unpaid in [('fifo', 300), ('net', 0)]:
            w = Engine({k: {k: 1} for k in 'ABC'}, settlement=rule,
                       credit=[[x, y, 100] for x, y in zip('ABC', 'BCA')])
            for x, y in zip('ABC', 'BCA'):
                w.agent(x).sell(x, 1, 100, terms=(1,))
                w.agent(y).buy(x, 1, 100, terms=(1,))
            w.run(1)
            self.assertEqual(sum(c.left for c in w.claims.values()), unpaid)

    def test_queue_priority(self):
        for rule, received in [('fifo', [6, 1]), ('priority', [1, 6])]:
            w = Engine({'B': {'cash': 7}, 'A': {'a': 1}, 'C': {'c': 1}},
                       credit=[['A','B',6],['C','B',6]], settlement=rule)
            for i, key in enumerate('AC'):
                w.agent(key).sell(key.lower(), 1, 6, terms=(4,), priority=i)
                w.agent('B').buy(key.lower(), 1, 6, terms=(4,))
            w.run(4)
            self.assertEqual([w.agent(k).balance().total for k in 'AC'], received)

    def test_boundaries(self):
        w = Engine({'A': {'cash':10,'good':2},'B':{}})
        a = w.agent('A')
        with self.assertRaises(ValueError):
            a.buy('g', 1, -1)
        with self.assertRaises(ValueError):
            a.buy('g', 1.5, 1)
        x = a.buy('good', 1, 10, expires=4)
        a.sell('good', 1, 6)
        with self.assertRaises(ValueError):
            w.cancel('B', x)
        w.run(3)
        self.assertEqual(a.balance().held, 10)
        self.assertFalse(w.contracts)
        w.run(4)
        self.assertEqual(a.balance().available, 10)
        with self.assertRaises(ValueError):
            w.run(3)
        w.ledger.quantity['A','cash'] += 1
        with self.assertRaises(ArithmeticError):
            w.audit()

    def test_price_priority_by_arrival_not_scheduling(self):
        w = Engine({'a': {'cash': 10}, 'b': {'x': 1}, 'c': {'x': 1}})
        w.agent('a').buy('x', 1, 10, at=5)
        w.agent('b').sell('x', 1, 7, at=3)
        w.agent('c').sell('x', 1, 7, at=1)
        w.run(5)
        self.assertEqual(w.agent('c').balance().total, 7)

    def test_released_credit_matches_again(self):
        w = Engine({'a': {'cash': 10}, 'b': {'x': 2}}, credit=[['b', 'a', 5]])
        w.agent('a').buy('x', 2, 5, terms=(2,))
        w.agent('b').sell('x', 2, 5, terms=(2,))
        w.run(1)
        self.assertEqual(w.agent('a').balance('x').total, 1)
        w.run(2)
        self.assertEqual(w.agent('a').balance('x').total, 2)
        self.assertEqual(w.agent('b').balance().receivable, 5)
        w.run(4)
        self.assertEqual(w.agent('b').balance().total, 10)

    def test_committed_vs_received(self):
        w = Engine({'a': {'cash': 10}, 'b': {'x': 1}})
        w.agent('a').buy('x', 1, 10, delivery=4)
        b = w.agent('b')
        b.sell('x', 1, 10, delivery=4)
        w.run(1)
        self.assertEqual(b.balance().schedule, ((4, 10, 'T1', 'contract'),))
        self.assertEqual(b.balance().receivable, 0)
        order = b.buy('other', 1, 1)
        w.run(4)
        self.assertEqual(w.orders[order].status, 'rejected')
        self.assertEqual(b.balance().schedule, ())

    def test_note_schedule_and_unpaid_coupon(self):
        w = Engine({'g': {}, 'a': {'cash': 10}}, notes={'n': ['g', 5, 10, 1, 3]})
        w.agent('g').sell('n', 1, 10)
        w.agent('a').buy('n', 1, 10)
        w.run(0)
        self.assertEqual([x[1] for x in w.agent('g').balance().schedule], [-10, -1])
        w.run(3)
        self.assertEqual(w.agent('g').balance().overdue, 1)
        self.assertEqual(w.agent('a').balance().receivable, 1)

    def test_conserved_but_wrong_owner(self):
        w = Engine({'a': {'x': 1}, 'b': {}})
        w.ledger.quantity['a', 'x'] -= 1
        w.ledger.quantity['b', 'x'] += 1
        with self.assertRaises(ArithmeticError):
            w.audit()

    def test_midpoint_and_pending_cancel_replay(self):
        w = Engine({'a': {'cash': 11}, 'b': {'x': 2}}, pricing='mid')
        key = w.agent('b').sell('x', 2, 6, at=1)
        w.agent('a').buy('x', 1, 11, at=2)
        w.cancel('b', key, at=3)
        copy = Engine.restore(w.snapshot())
        self.assertEqual(w.run(4).events, copy.run(4).events)
        self.assertEqual(w.agent('b').balance().total, 8)
        self.assertEqual(w.agent('b').balance('x').available, 1)

    def test_net_cannot_spend_reserved_money(self):
        w = Engine({'a': {'cash': 10}, 'b': {'x': 1}}, settlement='net',
                   credit=[['b', 'a', 10]])
        w.agent('a').buy('hold', 1, 8, expires=3)
        w.agent('a').buy('x', 1, 10, terms=(1,))
        w.agent('b').sell('x', 1, 10, terms=(1,))
        w.run(1)
        self.assertEqual(w.agent('a').balance().overdue, 8)
        w.run(3)
        self.assertEqual(w.agent('a').balance().overdue, 0)
        self.assertEqual(w.agent('b').balance().total, 10)

    def test_consumption_and_cost_of_production(self):
        w = Engine({'mill': {'cash': 6}, 'forest': {'tree': 2}, 'h': {'cash': 10}},
                   recipes={'table': {'tree': 2}})
        mill, forest, h = map(w.agent, w.owners)
        forest.sell('tree', 2, 3)
        mill.buy('tree', 2, 3)
        mill.sell('table', 1, 10, make=True, at=1)
        h.buy('table', 1, 10, consume=True, at=1)
        w.run(1)
        self.assertEqual(w.ledger.statement('mill')['cumulative_income'], 4)
        self.assertEqual(w.ledger.statement('h')['assets'], 0)
        self.assertEqual(h.balance('table').total, 0)

    def test_principal_is_not_income(self):
        w = Engine({'g': {'cash': 5}, 'a': {'cash': 100}}, notes={'n': ['g', 1, 100, 5, 4]})
        w.agent('g').sell('n', 1, 100)
        w.agent('a').buy('n', 1, 100)
        w.run(1)
        self.assertEqual(w.ledger.statement('g')['liabilities'], 100)
        self.assertEqual(w.ledger.statement('g')['cumulative_income'], 0)
        w.run(4)
        self.assertEqual(w.ledger.statement('a')['cumulative_income'], 5)
        self.assertEqual(w.ledger.statement('g')['liabilities'], 0)
