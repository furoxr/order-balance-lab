"""2005 subprime cohort. Calendar dates enter rate lookup and reporting only."""
import csv
from pathlib import Path
from random import Random

from .period import PeriodEngine

DATA = Path(__file__).resolve().parents[1]/'data/gs6m.csv'
with DATA.open() as f:
    SERIES = list(csv.DictReader(f))
MONTHS = [r['month'] for r in SERIES]
RATES = tuple(float(r['percent']) for r in SERIES)
POOL = 10**9
LOT = 100000
BANK = ['B'+str(i) for i in range(6)]
HOME = ['H'+str(i) for i in range(6)]
WEIGHTS = [.81/5]*5+[.19]
START = [1, 3, 6, 8, 10, 5]
CASH = POOL//100  # original order size scale, not a cash endowment
# Fed H.8, 2005-12-28, seasonally adjusted. Treat loan pool as noncash assets.
H8 = 302.4/(8734.2-302.4)*POOL/6/CASH


def payment(p, rate, term):
    r = rate/1200
    return round(p*r/(1-(1+r)**(-term)))


def loans(rates):
    """Schedule contractual flows only. Stop billing after foreclosure."""
    for i, weight in enumerate(WEIGHTS):
        p = round(weight*POOL)
        rate = 7.57 if i < 5 else 7.45
        due = payment(p, rate, 360)
        series = []
        for t in range(START[i], len(rates)):
            age = t-START[i]
            if i < 5 and age >= 24 and age % 6 == 0:
                cap = 3 if age == 24 else 1
                rate = min(rate+cap, max(rate-cap, rates[t-1]+6))
                due = payment(p, rate, 360-age)
            if t >= 12:
                series.append((p, due))
            p -= due-round(p*rate/1200)
        yield series


def trade(s, b, item, price, *, delay=0, units=1, consume=True):
    terms = (delay,)
    s.sell(item, units, price, terms=terms)
    b.buy(item, units, price, terms=terms, consume=consume)


def flags(sessions, normal):
    """normal is total turnover over 60 reference sessions."""
    if len(sessions) != 5:
        raise ValueError('five observations required')
    weak = all(p >= 2 and v*120 < normal and n > 0 for v, p, n, _ in sessions)
    return weak, weak and all(2*v < due for v, _, _, due in sessions)


def scenario(seed, rates=RATES, *, buffer=H8, detail=False, recycle=True,
             floating=True, essentials=False):
    rng = Random(seed)
    draw = rng.uniform
    schedule = list(loans(rates))
    base = [row[0][1] for row in schedule]
    opening = {'firm': {'cash': 120000000, 'goods': 10**10},
               'savers': {'cash': 0, 'fund': 360},
               'buyers': {'cash': POOL*2}}
    credit = []
    for i, (b, h) in enumerate(zip(BANK, HOME)):
        opening[b] = {'cash': round(CASH*buffer), 'mortgage': 61, 'clearing': 360}
        opening[h] = {'cash': round(rng.choice([.5, 2, 6])*base[i]),
                      'labor': 10**10, 'home': 1}
        credit.extend([[b, h, POOL], ['savers', b, POOL]])
        credit.extend([b, x, POOL] for x in BANK if x != b)
    w = PeriodEngine(opening, credit=credit, trace=detail)
    banks = list(map(w.agent, BANK))
    homes = list(map(w.agent, HOME))
    firm, savers, buyers = map(w.agent, ('firm', 'savers', 'buyers'))
    slack = [rng.choice([0, .05, .1, .2]) for _ in homes]
    spend, hire, lend, housing = [draw(-1, 1) for _ in range(4)]
    sold = set()
    first_miss = first_late = freeze = strict = '-'
    normal = no_need08 = dry08 = 0
    first_dry = first_quiet = "-"
    annual = {k+f'{y:02}': 0 for y in range(6, 11) for k in ('vol', 'multi', 'need', 'low')}
    first_multi = '-'
    max_run = 0
    months, daily = [], []
    demand = 1
    mood = 0
    for m in range(len(rates)-12):
        stamp = MONTHS[m+12]
        index = rates[m+11]
        start = m*20
        mood = .6*mood+.4*draw(-1, 1)
        prev = firm.balance().available
        payroll = 0
        earnings = []
        for i, (h, b) in enumerate(zip(homes, banks)):
            # Household labour asks and employer quantity limits.
            wage = round(3*base[i]*(1+.035*hire+.02*mood+draw(-.025,.025))*demand)
            n = min(wage//101, (prev-payroll)//101)
            ask = rng.randint(99, 101)
            earnings.append(n*ask)
            if n > 0:
                h.sell('labor', n, ask)
                firm.buy('labor', n, 101, consume=True)
                payroll += n*ask
            if i not in sold:
                trade(b, h, 'mortgage', schedule[i][m][1], delay=2)
            # Interest-sensitive funding is a scenario assumption; no realized spreads.
            shift = .85*POOL*WEIGHTS[i]*(index-rates[11])/1200 if floating else 0
            trade(savers, b, 'fund', max(1, round(.85*base[i]+shift)), delay=4)
        if not essentials:
            w.run(start)
        for i, h in enumerate(homes):
            target = (2-slack[i])*base[i]*(1+.04*spend+.02*mood+draw(-.025,.025))
            # In the alternate ordering a consumption order arrives just
            # after the matched wage payment, before overdue invoices retry.
            n = min(round(target), h.balance().available+(earnings[i] if essentials else 0))
            if n:
                trade(firm, h, 'goods', 1, units=n)
        w.run(start+2)
        # Distressed owners offer collateral. Auction proceeds first service
        # outstanding arrears. The remaining balance is a payoff at sale.
        for i, (h, b) in enumerate(zip(homes, banks)):
            quote = draw(.80, 1.05)+.05*housing
            if i in sold:
                continue
            p, due = schedule[i][m]
            arrears = h.balance().overdue
            if arrears and first_late == '-':
                first_late = stamp
            if arrears >= 3*due:
                ask = round(.8*p)
                bid = round(quote*POOL*WEIGHTS[i])
                h.sell('home', 1, ask, expires=start+3)
                buyers.buy('home', 1, bid, expires=start+3)
                w.run(start+2)
                if not h.balance('home').total:
                    amount = min(h.balance().available, p)
                    if amount:
                        trade(b, h, 'mortgage', amount)
                    sold.add(i)
        w.run(start+3)
        # Matched outgoing transfers and reversals, bracketing five measured sessions.
        order = list(range(6))
        rng.shuffle(order)
        for i, j in zip(order[:3], order[3:]):
            amount = round(CASH*draw(.35,.65))
            trade(banks[j], banks[i], 'clearing', amount, delay=1)
            trade(banks[i], banks[j], 'clearing', amount, delay=13)
        w.run(start+3)
        sessions = []
        for d in range(6):
            tick = start+3+2*d
            # Only submitted arrears and obligations due at this close enter
            # the borrowing decision. No later rate or future trade is queried.
            bids, offers = [], []
            need = 0
            for i, b in enumerate(banks):
                a = b.balance()
                outgoing = sum(-v for t,v,_,_ in a.schedule if t <= tick+1 and v < 0)
                target = round(CASH*(.5+.10*mood+draw(-.1,.1)))
                free = a.available-outgoing-target
                if free < -LOT:
                    need += -free
                    bids.append((i, -free//LOT, a.overdue))
                if free >= LOT:
                    offers.append([i, int(free*(.8+.15*lend)//LOT)])
            coupon = round(LOT*index/25200)
            priority = [draw(0, 1) for _ in banks]
            offers.sort(key=lambda x: priority[x[0]])
            bids.sort(key=lambda x: priority[x[0]])
            ids = []
            for i, units, late in bids:
                # Lenders refuse delinquent issuers. Exposure limited by
                # the performing mortgage remaining.
                if late:
                    continue
                collateral = 0 if i in sold else max(0, schedule[i][m][0]-homes[i].balance().overdue)
                size = min(units, collateral//LOT)
                if not size:
                    continue
                asset = f'ON{m}.{d}.{i}'
                w.list_note(asset, BANK[i], size, LOT, coupon, tick+3)
                ids.append(banks[i].sell(asset, size, LOT, expires=tick+1))
                for offer in offers:
                    n = min(offer[1], size)
                    if n:
                        banks[offer[0]].buy(asset, n, LOT)
                        offer[1] -= n
                        size -= n
            w.run(tick+1)
            volume = sum(w.orders[k].units-w.orders[k].remaining for k in ids)*LOT
            past = sum(b.balance().overdue > 0 for b in banks)
            matured = sum(c.amount for c in w.claims.values()
                          if c.due == tick+1 and c.kind in ('principal','coupon'))
            if d:
                sessions.append((volume, past, need, matured))
            if detail:
                daily.append((stamp, d, volume, past, need, matured))
            if past and first_miss == '-':
                first_miss = stamp
            w.run(tick+2)
        w.run(start+16)
        total = sum(x[0] for x in sessions)
        y = f'{6+m//12:02}'
        annual['vol'+y] += total
        annual['multi'+y] += sum(p >= 2 for _,p,_,_ in sessions)
        annual['need'+y] += sum(n > 0 for _,_,n,_ in sessions)
        if annual['multi'+y] and first_multi == '-':
            first_multi = stamp
        if m < 12:
            normal += total
        else:
            dry = total == 0 and all(x[2] for x in sessions)
            quiet = not any(x[2] for x in sessions)
            if dry and first_dry == '-':
                first_dry = stamp
            if quiet and first_quiet == '-':
                first_quiet = stamp
            if 24 <= m < 36:
                no_need08 += quiet
                dry08 += dry
            annual['low'+y] += sum(v*120 < normal and n > 0 for v,_,n,_ in sessions)
            run = 0
            for v, p, n, _ in sessions:
                run = run+1 if (p >= 2 and v*120 < normal and n > 0) else 0
                max_run = max(max_run, run)
            weak, severe = flags(sessions, normal)
            if weak and freeze == '-':
                freeze = stamp
            if severe and strict == '-':
                strict = stamp
        # Optional purchase of services out of surplus, after all cash calls.
        if recycle:
            for i, b in enumerate(banks):
                if i in sold:  # prepayment principal is not operating income
                    continue
                surplus = b.balance().available-round(CASH*buffer)
                if surplus > 0:
                    trade(firm, b, 'goods', 1, units=surplus)
        # Recycle savers' spending. Firms adjust employment to realized receipts.
        n = savers.balance().available
        if n:
            trade(firm, savers, 'goods', 1, units=n)
        w.run(start+20)
        receipts = firm.balance().available-prev+payroll
        demand = .65+.35*min(1.1, receipts/(3*sum(base)))
        months.append((stamp, total, len(sold), payroll, receipts))
        w.close_period()
    del annual['low06']  # no baseline yet
    row = dict(seed=seed, first_multi=first_multi, max_run=max_run, mortgage_late=first_late, bank_late=first_miss,
               freeze=freeze, strict=strict, **annual,
               sales=len(sold), dry=first_dry, quiet=first_quiet,
               months_dry08=dry08, months_quiet08=no_need08)
    return (row, months, daily, w.events) if detail else row
