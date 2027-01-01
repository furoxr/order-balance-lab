"""Post-processing only. Never import the outcome tables into trading policies."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import sqrt
from pathlib import Path

from .subprime import BANK, MONTHS, POOL, scenario

EVENTS = ('mortgage_late', 'bank_late', 'first_multi', 'dry', 'quiet', 'freeze', 'strict')


def save(path, rows):
    with path.open('w', newline='') as f:
        out = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def interval(count, n):
    z = 1.95996398454
    p = count/n
    center = p+z*z/(2*n)
    radius = z*sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [round(100*max(0., x)/(1+z*z/n), 5) for x in (center-radius, center+radius)]


def read(dst):
    meta = json.loads((dst/'manifest.json').read_text())
    cases = defaultdict(list)
    with (dst/'paths.csv').open() as f:
        for r in csv.DictReader(f):
            sample = cases[r['case']]
            if int(r['seed']) != len(sample):
                raise ValueError('missing, unordered or duplicate seed')
            if any(r[k] != '-' and r[k] not in MONTHS[12:] for k in EVENTS):
                raise ValueError('invalid event date')
            if (int(r['max_run']) == 5) != (r['freeze'] != '-'):
                raise ValueError('inconsistent freeze duration')
            if r['strict'] != '-' and (r['freeze'] == '-' or r['strict'] < r['freeze']):
                raise ValueError('strict must imply primary')
            sample.append(r)
    from .crisis import CASES
    for k in CASES:
        if len(cases.get(k, [])) != meta['paths' if k == 'history' else 'controls']:
            raise ValueError(f'incomplete case {k}')
    return cases, meta


def check_path(r):
    # Independent calculation from unaggregated volumes, not the classification helper.
    result, _, days, events = scenario(int(r['seed']), detail=True)
    if any(str(v) != r[k] for k, v in result.items()):
        raise ArithmeticError(f"replay diverged for seed {r['seed']}")
    baseline = sum(v for m,d,v,*_ in days if d and m.startswith('2006'))
    counts, strict = Counter(), Counter()
    for month, session, volume, banks, demand, due in days:
        if session and month >= '2007-01' and demand and banks >= 2 and volume < baseline/120:
            counts[month] += 1
            if due > 2*volume:
                strict[month] += 1
    dates = [m for m in counts if counts[m] == 5]
    severe = [m for m in strict if strict[m] == 5]
    if (dates or ['-'])[0] != r['freeze'] or (severe or ['-'])[0] != r['strict']:
        raise ArithmeticError('session aggregation mismatch')
    # Reconstruct daily outstanding bank balances independently from claim events.
    owners, outstanding = {}, {}
    pos, details = 0, []
    for month, session, volume, banks, demand, due in days:
        if month not in dates or not session:
            continue
        tick = (MONTHS.index(month)-12)*20+4+2*session
        while pos < len(events) and events[pos]['time'] <= tick:
            e = events[pos]
            pos += 1
            cid = e.get('claim')
            if e['event'] == 'receivable':
                owners[cid] = e['payer']
            elif e['event'] == 'overdue' and owners[cid] in BANK:
                outstanding[cid] = e['left']
            elif cid in outstanding and e['event'] in ('settled', 'partial'):
                outstanding[cid] = e['left']
        amounts = Counter()
        for cid, amount in outstanding.items():
            if amount:
                amounts[owners[cid]] += amount
        if len(amounts) != banks:
            raise ArithmeticError('bank-level arrears do not reconcile')
        details.append(dict(seed=r['seed'], month=month, session=session, volume=volume,
                            reference_60=baseline, demand=demand, matured=due,
                            unpaid=sum(amounts.values()), **{b: amounts[b] for b in BANK}))
    return details


def aggregate(rows, key):
    return round(sum(int(x[key]) for x in rows)/len(rows), 4)


def report(dst):
    cases, meta = read(dst)
    main = cases['history']
    samples = dict(cases)
    if meta['controls']:
        samples['paired_history'] = main[:meta['controls']]
    summary, yearly, timing, pairs = [], [], [], []
    for label, sample in samples.items():
        n = len(sample)
        frozen = [r for r in sample if r['freeze'] != '-']
        lo, hi = interval(len(frozen), n)
        early = sum('-' < r['mortgage_late'] < r['freeze'] for r in frozen)
        summary.append(dict(case=label, n=n, **{
            k: sum(r[k] != '-' for r in sample) for k in EVENTS},
            freeze08=sum(r['freeze'].startswith('2008') for r in sample),
            freeze_pct=round(100*len(frozen)/n, 5), low95=lo, high95=hi,
            mortgage_before=early, mortgage_same=sum(r['mortgage_late']==r['freeze'] for r in frozen),
            sales_paths=sum(int(r['sales']) > 0 for r in sample),
            zero_ref=sum(int(r['vol06']) == 0 for r in sample)))
        for y in range(2006, 2011):
            k = str(y)[-2:]
            yearly.append(dict(case=label, year=y, n=n, mean_volume=aggregate(sample,'vol'+k),
                multi_days=aggregate(sample,'multi'+k), demand_days=aggregate(sample,'need'+k),
                low_days=aggregate(sample,'low'+k) if y > 2006 else '',
                **{e: sum(r[e].startswith(str(y)) for r in sample) for e in EVENTS}))
        if label not in ('history', 'paired_history'):
            for key in ('freeze', 'mortgage_late', 'first_multi'):
                a = {r['seed'] for r in main[:n] if r[key] != '-'}
                b = {r['seed'] for r in sample if r[key] != '-'}
                pairs.append(dict(control=label, event=key, n=n, both=len(a&b),
                                  history_only=len(a-b), control_only=len(b-a), neither=n-len(a|b)))
    # Only paths with a first freeze can have any recurrence.
    hits = [r for r in main if r['freeze'] != '-']
    recurrence = Counter()
    in_2008 = 0
    details = []
    material = Counter()
    if hits:
        with ProcessPoolExecutor(min(meta['workers'], 6)) as executor:
            for daily in executor.map(check_path, hits):
                details.extend(daily)
                dates = sorted({d['month'] for d in daily})
                for threshold in (1, 5, 10):
                    qualifying = Counter(d['month'] for d in daily
                                         if d['unpaid']*10000 >= POOL*threshold)
                    material[threshold] += any(n == 5 for n in qualifying.values())
                recurrence.update(dates)
                in_2008 += any(m.startswith('2008') for m in dates)
    counts = {k: Counter(r[k] for r in main) for k in EVENTS}
    for m in MONTHS[12:]:
        timing.append(dict(month=m, **{k: counts[k][m] for k in EVENTS},
                           active_freeze=recurrence[m] if m >= '2007-01' else ''))
    if details:
        save(dst/'episodes.csv', details)
    save(dst/'summary.csv', summary)
    save(dst/'annual.csv', yearly)
    save(dst/'monthly.csv', timing)
    if pairs:
        save(dst/'paired.csv', pairs)
    verified = dict(paths_sha256=hashlib.sha256((dst/'paths.csv').read_bytes()).hexdigest(),
                    material_paths_by_basis_points=dict(material),
                    replayed_freezes=len(hits), distinct_active_2008=in_2008,
                    max_run_histogram=dict(sorted(Counter(r['max_run'] for r in main).items())))
    (dst/'checks.json').write_text(json.dumps(verified, indent=2)+'\n')
    print((dst/'summary.csv').read_text())


if __name__ == '__main__':
    import sys
    report(Path(sys.argv[1]))
