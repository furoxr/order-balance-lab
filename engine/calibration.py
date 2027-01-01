"""Quarterly pseudo out-of-sample evaluation. All prices are in $1 million."""
import csv
from pathlib import Path
from statistics import mean, median
from math import sqrt, isfinite

from . import Engine

DATA = Path(__file__).resolve().parents[1] / 'data/us.csv'


def history(path=DATA):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows):
        if row['quarter'] != f'{2005+i//4}Q{i%4+1}':
            raise ValueError('quarter missing or out of order')
        for k in ('pce', 'dspi', 'tdsp'):
            row[k] = float(row[k])
            if not isfinite(row[k]) or row[k] <= 0:
                raise ValueError(k)
    return rows


def forecast(train, buffer_pct=12.5):
    """Use a 16-quarter window. Last known observation precedes target by two quarters."""
    if not 0 <= buffer_pct <= 100:
        raise ValueError('invalid buffer')
    if len(train) != 16:
        raise ValueError('need 16 quarters')
    last = train[-1]
    growth = median(b['dspi']/a['dspi'] for a, b in zip(train, train[1:]))
    income = round(last['dspi'] * growth**2 * 250)
    ratio = median(x['tdsp'] for x in train[-4:])
    required = round(income * ratio/100)
    propensity = median(x['pce']/x['dspi'] for x in train[-4:])
    demand = round(income*propensity)
    # The initial liquid buffer is a scenario assumption. Required payments
    # are modelled by a prior purchase on credit, not inferred loan balances.
    w = Engine({'household': {'cash': int(income*buffer_pct/100), 'income_right': 1},
                'sector': {'cash': income, 'goods': demand},
                'lender': {'financed': 1}}, credit=[['lender', 'household', required]])
    h, s, bank = map(w.agent, ('household', 'sector', 'lender'))
    bank.sell('financed', 1, required, terms=(2,))
    h.buy('financed', 1, required, terms=(2,))
    h.sell('income_right', 1, income, at=1)
    s.buy('income_right', 1, income, at=1, consume=True)
    w.run(2)
    s.sell('goods', demand, 1)
    affordable = min(demand, h.balance().available)
    if affordable:
        h.buy('goods', affordable, 1, consume=True)
    w.run(3)
    invoice = next(c for c in w.claims.values() if c.kind == 'invoice')
    return {'pce': w.ledger.book['household', 'consumption']/250, 'tdsp': 100*invoice.amount/income,
            'income': income, 'required': required, 'demand': demand,
            'unfilled': demand-affordable, 'paid': invoice.paid}


def evaluate(data, buffer_pct=12.5):
    paths = []
    # Quarterly publication lag assumption. 2010Q1 is first scored quarter.
    for t in range(20, len(data)):
        train = data[t-17:t-1]
        pred = forecast(train, buffer_pct)
        for k in ('pce', 'tdsp'):
            last = train[-1][k]
            paths.append(dict(target=data[t]['quarter'], origin=data[t-1]['quarter'],
                through=train[-1]['quarter'], metric=k, engine=pred[k], flat=last,
                trend=last+(last-train[-5][k])/2, actual=data[t][k],
                **{v: pred[v] for v in ('income','required','demand','unfilled','paid')}))
    scores = []
    for k in ('pce', 'tdsp'):
        for model in ('engine', 'flat', 'trend'):
            e = [r[model]-r['actual'] for r in paths if r['metric'] == k]
            scores.append(dict(metric=k, model=model, n=len(e), mae=mean(map(abs, e)),
                               rmse=sqrt(mean(x*x for x in e)), bias=mean(e)))
    return paths, scores

def sensitivity(data):
    for pct in (0, 6.25, 12.5):
        paths, scores = evaluate(data, pct)
        pce = [r for r in paths if r['metric'] == 'pce']
        score = next(r for r in scores if r['metric'] == 'pce' and r['model'] == 'engine')
        yield dict(buffer_pct=pct, constrained=sum(r['unfilled'] > 0 for r in pce),
                   n=len(pce), mae=score['mae'], rmse=score['rmse'])
