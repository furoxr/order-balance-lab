"""Small native counterparts of households and policy. One synthetic month."""
import csv
from pathlib import Path
from random import Random

from . import Engine

GROUPS = Path(__file__).resolve().parents[1] / 'models/households/groups.csv'


def household_market(seed, automation):
    if not 0 <= automation <= 100:
        raise ValueError('automation must be a percentage')
    rng = Random(seed)
    with GROUPS.open() as f:
        groups = list(csv.DictReader(f))
    rng.shuffle(groups)
    opening, credit, plans = {}, [], {}
    pool = payroll = capacity = 0
    for g in groups:
        key = 'H'+''.join(g[k] for k in ('quintile', 'thin', 'highDSR', 'stocks'))
        weight = float(g['weight'])*1000
        full = round(weight*float(g['wage'])/12*rng.uniform(.95, 1.05))
        lost = round(full*automation/100)
        due = round(weight*float(g['payment']))
        want = round(weight*float(g['spend'])*rng.uniform(.95, 1.05))
        # Stress the accessible fraction of savings. Rights are non-fungible.
        opening[key] = {'cash': round(weight*float(g['liquid'])*.02),
                        'labor': full, 'right/'+key: 1}
        plans[key] = dict(wage=full-lost, loss=lost, due=due, want=want, weight=weight)
        credit.append(['bank', key, due])
        pool += lost
        payroll += full
        capacity += want
    opening['AI'] = {'compute': pool}
    opening['bank'] = {'financed': len(plans)}
    opening['firm'] = {'cash': payroll, 'power': round(capacity*rng.uniform(.8, 1.1)),
                       'equipment': capacity}
    w = Engine(opening, credit=credit, recipes={
        'labor': {'compute': 1}, 'goods': {'power': 1, 'equipment': 1, 'labor': 1}})
    bank, firm = w.agent('bank'), w.agent('firm')
    for key, p in plans.items():
        h = w.agent(key)
        if p['due']:
            bank.sell('financed', 1, p['due'], terms=(3,))
            h.buy('financed', 1, p['due'], terms=(3,))
        if p['wage']:
            h.sell('labor', p['wage'], 1, at=1)
            firm.buy('labor', p['wage'], 1, at=1)
    # Internal automation supplies equivalent task units at zero marginal price.
    if pool:
        w.agent('AI').sell('labor', pool, 0, make=True, at=1)
        firm.buy('labor', pool, 0, at=1)
    return w.run(1), plans, pool


def redistribute(w, plans, pool, rule):
    if rule not in ('none', 'equal', 'loss'):
        raise ValueError(rule)
    if rule == 'none' or not pool:
        return
    # Same budget, integer allocation by largest remainder.
    budget = pool//2
    weights = {k: p['weight' if rule == 'equal' else 'loss'] for k, p in plans.items()}
    total = sum(weights.values())
    shares = {k: budget*v/total for k, v in weights.items()}
    amounts = {k: int(v) for k, v in shares.items()}
    for k in sorted(shares, key=lambda k: amounts[k]-shares[k])[:budget-sum(amounts.values())]:
        amounts[k] += 1
    for k, amount in amounts.items():
        if amount:
            w.agent(k).sell('right/'+k, 1, amount, at=2)
            w.agent('firm').buy('right/'+k, 1, amount, at=2, consume=True)


def consume(w, plans):
    w.run(3)
    firm = w.agent('firm')
    capacity = min(firm.balance(k).available for k in ('power', 'equipment', 'labor'))
    if capacity:
        firm.sell('goods', capacity, 1, make=True, expires=5)
    for k, p in plans.items():
        h = w.agent(k)
        n = min(p['want'], h.balance().available)
        if n:
            h.buy('goods', n, 1, expires=5, consume=True)
    return w.run(5)


def score(w, plans):
    paid = sum(t.price*t.units for t in w.contracts.values()
               if t.delivered and w.orders[t.buy].asset.startswith('right/'))
    return dict(transfers=paid, wanted=sum(p['want'] for p in plans.values()),
                bought=sum(t.units for t in w.contracts.values()
                           if t.delivered and w.orders[t.buy].asset == 'goods'),
                overdue=sum(w.agent(k).balance().overdue for k in plans))


def paired(paths, policy=True):
    for seed in range(paths):
        for rate in (0, 10, 30, 50, 70, 90):
            base, plans, pool = household_market(seed, rate)
            for rule in (('none', 'equal', 'loss') if policy else ('none',)):
                w = base.fork()
                redistribute(w, plans, pool, rule)
                consume(w, plans)
                yield dict(seed=seed, automation=rate, policy=rule, **score(w, plans)), w
