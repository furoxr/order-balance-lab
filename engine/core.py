"""Discrete event economy. No floating point amounts or wall-clock dependence."""
import heapq
import json
from collections import Counter
from copy import deepcopy
from dataclasses import asdict, dataclass

from .ledger import CASH, Ledger


def natural(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"expected integer >= {minimum}, got {value!r}")
    return value


def name(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("nonempty name required")
    return s


def parts(amount, terms):
    q, remainder = divmod(amount, len(terms))
    for i, offset in enumerate(terms):
        part = q + int(i >= len(terms)-remainder)
        if part:
            yield offset, part


@dataclass(frozen=True)
class Balance:
    total: int
    held: int
    receivable: int = 0
    payable: int = 0
    overdue: int = 0
    schedule: tuple = ()  # (time, signed amount, source, kind), cash only

    @property
    def available(self):
        return self.total - self.held


@dataclass(frozen=True)
class Quote:
    id: str
    side: str
    asset: str
    units: int
    price: int
    delivery: int
    terms: tuple


@dataclass
class Order:
    id: str
    owner: str
    side: str
    asset: str
    units: int
    price: int
    delivery: int
    terms: tuple
    expires: object
    priority: int
    make: bool
    consume: bool
    remaining: int
    status: str = "scheduled"
    seq: int = 0


@dataclass
class Contract:
    id: str
    buy: str
    sell: str
    units: int
    price: int
    deliver_at: int
    delivered: bool = False


@dataclass
class Claim:
    id: str
    ref: str
    debtor: str
    creditor: str
    due: int
    amount: int
    priority: int
    kind: str
    paid: int = 0
    submitted: object = None
    settled: object = None
    late: bool = False

    @property
    def left(self):
        return self.amount - self.paid


class Agent:
    """A capability for a policy, not a Python security sandbox."""
    __slots__ = ("_world", "_id")

    def __init__(self, world, owner):
        self._world, self._id = world, owner

    def buy(self, asset, units, price, **options):
        return self._world._place(self._id, "buy", asset, units, price, **options)

    def sell(self, asset, units, price, **options):
        return self._world._place(self._id, "sell", asset, units, price, **options)

    def balance(self, asset=CASH):
        return self._world._balance(self._id, asset)


class Engine:
    """The experiment host controls time and sees the audit trail, policies do not."""
    _order_base = _contract_base = _claim_base = 0

    def __init__(self, opening, *, recipes=None, credit=None, notes=None,
                 settlement="fifo", pricing="maker"):
        # recipes: output -> {input: units per output}
        # credit: list of [seller, buyer, maximum outstanding trade credit]
        # notes: asset -> [issuer, issuance limit, face, final coupon, maturity]
        if not opening or settlement not in ("fifo", "priority", "net") or pricing not in ("maker", "mid"):
            raise ValueError("invalid configuration")
        self.config = json.loads(json.dumps(dict(opening=opening, recipes=recipes or {},
            credit=credit or [], notes=notes or {}, settlement=settlement, pricing=pricing)))
        self.owners = tuple(name(x) for x in opening)
        self.recipes = self.config["recipes"]
        self.notes = self.config["notes"]
        self.credit = {}
        self.settlement, self.pricing = settlement, pricing
        self.time = self._serial = self._arrival = self._cash = 0
        self._queue, self._events, self._commands = [], [], []
        self.ledger = Ledger()
        self.orders, self.contracts, self.claims = {}, {}, {}
        self._supply, self._exposure = Counter(), Counter()
        for seller, buyer, cap in self.config['credit']:
            self.agent(seller)
            self.agent(buyer)
            self.credit[seller, buyer] = natural(cap)
        for asset, (issuer, limit, face, coupon, maturity) in self.notes.items():
            self.agent(issuer)
            if name(asset) == CASH or asset in self.recipes:
                raise ValueError("invalid security")
            natural(face, 1)
            natural(coupon)
            self._schedule(natural(maturity, 1), 1, 'mature', asset)
            self.ledger.quantity[issuer, asset] = natural(limit, 1)
            self._supply[asset] = limit
        for asset, inputs in self.recipes.items():
            if name(asset) == CASH or not inputs or asset in inputs:
                raise ValueError("invalid recipe")
            for part, qty in inputs.items():
                if name(part) == CASH or part in self.notes:
                    raise ValueError("invalid ingredient")
                natural(qty, 1)
        for owner, balances in opening.items():
            for asset, amount in balances.items():
                if name(asset) in self.notes:
                    raise ValueError("sell treasury units to establish ownership")
                natural(amount)
                self.ledger.quantity[owner, asset] = amount
                self._supply[asset] += amount
                if asset == CASH:
                    self._cash += amount
                    self.ledger.post(0, owner, 'opening', (owner, CASH, amount),
                                     (owner, 'opening_equity', -amount))
        self._log("opened")

    def agent(self, owner):
        if owner not in self.owners:
            raise ValueError("unknown agent")
        return Agent(self, owner)

    def _balance(self, owner, asset):
        ledger = self.ledger
        qty, held = ledger.quantity[owner, asset], ledger.held[owner, asset]
        if asset != CASH:
            return Balance(qty, held)
        ar = ap = late = 0
        for c in self.claims.values():
            if c.creditor == owner:
                ar += c.left
            if c.debtor == owner:
                ap += c.left
                if c.late:
                    late += c.left
        return Balance(qty, held, ar, ap, late, tuple(sorted(self._schedule_for(owner))))

    def _schedule_for(self, owner):
        # Only signed obligations. Ownership is projected unchanged until resale.
        for c in self.claims.values():
            if c.left and owner in (c.debtor, c.creditor):
                yield c.due, c.left if owner == c.creditor else -c.left, c.id, c.kind
        for t in self.contracts.values():
            if t.delivered:
                continue
            b, s = self.orders[t.buy], self.orders[t.sell]
            if owner in (b.owner, s.owner):
                for offset, amount in parts(t.price*t.units, b.terms):
                    yield t.deliver_at+offset, amount if owner == s.owner else -amount, t.id, "contract"
        for asset, (issuer, limit, face, coupon, date) in self.notes.items():
            if date <= self.time:
                continue
            n = self.ledger.quantity[owner, asset]
            if owner == issuer:
                n -= limit
            if n:
                yield date, n*face, asset, "principal"
                if coupon:
                    yield date, n*coupon, asset, "coupon"


    def _log(self, event, **fields):
        self._events.append(dict(seq=len(self._events), time=self.time, event=event, **fields))

    @property
    def events(self):
        return deepcopy(self._events)

    def quotes(self):
        return tuple(Quote(o.id, o.side, o.asset, o.remaining, o.price, o.delivery, o.terms)
                     for o in self.orders.values() if o.status == 'open')

    def _schedule(self, at, phase, action, key):
        self._serial += 1
        heapq.heappush(self._queue, (at, phase, self._serial, action, key))

    def _place(self, owner, side, asset, units, price, *, at=None, expires=None,
               delivery=0, terms=(0,), priority=0, make=False, consume=False):
        at = self.time if at is None else natural(at, self.time)
        for x in (price, priority, delivery):
            natural(x)
        natural(units, 1)
        terms = tuple(terms)
        if not terms or len(set(terms)) != len(terms) or tuple(sorted(terms)) != terms:
            raise ValueError("payment offsets must increase strictly")
        for offset in terms:
            natural(offset)
        if not terms[0] and len(terms) > 1:
            raise ValueError("use either spot or a deferred schedule")
        if expires is not None:
            natural(expires, at+1)
        if type(consume) is not bool or (consume and (side != 'buy' or asset in self.notes)):
            raise ValueError("only goods purchases may be consumed on delivery")
        if type(make) is not bool:
            raise ValueError("make must be boolean")
        if name(asset) == CASH or (make and (side != 'sell' or asset not in self.recipes)):
            raise ValueError("invalid asset or production order")
        if asset in self.notes:
            issuer, _, face, _, maturity = self.notes[asset]
            if at >= maturity or delivery or terms != (0,) or (owner == issuer and side == 'buy'):
                raise ValueError("notes trade spot before maturity; no issuer buybacks")
            if side == 'sell' and owner == issuer and price != face:
                raise ValueError("primary issues at par only")
        key = f'O{self._order_base+len(self.orders)+1}'
        order = Order(key, owner, side, asset, units, price, delivery, terms,
                      expires, priority, make, consume, units)
        self.orders[key] = order
        self._record_order(at, order)
        self._schedule(at, 3, 'arrive', key)
        if expires is not None:
            self._schedule(expires, 0, 'expire', key)
        self._log('intent', order=key, at=at, side=side, owner=owner, asset=asset,
                  units=units, price=price)
        return key

    def _record_order(self, at, order):
        self._commands.append(["place", at, asdict(order)])

    def cancel(self, owner, key, at=None):
        if self.orders[key].owner != owner:
            raise ValueError("not the owner")
        at = self.time if at is None else natural(at, self.time)
        self._schedule(at, 0, 'cancel', key)
        self._commands.append(['cancel', owner, key, at])

    def _inputs(self, order):
        if order.side == 'buy':
            return {CASH: order.price} if order.terms == (0,) else {}
        return self.recipes[order.asset] if order.make else {order.asset: 1}

    def _reserve(self, o, n):
        parts = self._inputs(o)
        if any(n*q > self.ledger.available(o.owner, a) for a, q in parts.items()):
            return False
        for a, q in parts.items():
            self.ledger.hold(o.owner, a, q*n)
        return True

    def _close(self, o, status):
        if o.status in ('open', 'scheduled'):
            if o.status == 'open':
                self._reserve(o, -o.remaining)
            o.status = status
            self._log(status, order=o.id, remaining=o.remaining)

    def _arrive(self, o):
        if o.status != 'scheduled':
            return
        if not self._reserve(o, o.units):
            self._close(o, 'rejected')
            return
        self._arrival += 1
        o.status, o.seq = 'open', self._arrival
        self._log('posted', order=o.id)
        self._match(o)

    def _match(self, o):
        other = [x for x in self.orders.values() if x.status == 'open' and x.seq < o.seq and x.side != o.side
                 and x.owner != o.owner and (o.asset, o.delivery, o.terms) == (x.asset, x.delivery, x.terms)]
        other.sort(key=lambda x: (x.price if x.side == 'sell' else -x.price, x.seq))
        for x in other:
            if not o.remaining:
                break
            b, s = (o, x) if o.side == 'buy' else (x, o)
            if b.price < s.price:
                break
            n = min(b.remaining, s.remaining)
            price = x.price if self.pricing == 'maker' else (s.price+b.price)//2
            if s.asset in self.notes and s.owner == self.notes[s.asset][0]:
                price = s.price
            if b.terms != (0,) and price:
                pair = (s.owner, b.owner)
                n = min(n, (self.credit.get(pair, 0)-self._exposure[pair])//price)
                if n == 0:
                    continue
                self._exposure[pair] += price*n
            for z in (b, s):
                z.remaining -= n
                if not z.remaining:
                    z.status = 'filled'
            if b.terms == (0,):
                self.ledger.hold(b.owner, CASH, -(b.price-price)*n)
            key = f'T{self._contract_base+len(self.contracts)+1}'
            self.contracts[key] = Contract(key, b.id, s.id, n, price, self.time+o.delivery)
            self._log('contract', ref=key, buy=b.id, sell=s.id, units=n, price=price,
                      deliver_at=self.time+o.delivery)
            self._schedule(self.time+o.delivery, 2, 'deliver', key)

    def _claim(self, ref, payer, holder, amount, due, priority, kind):
        if amount <= 0:
            return None
        key = f'P{self._claim_base+len(self.claims)+1}'
        c = Claim(key, ref, payer, holder, due, amount, priority, kind)
        self.claims[key] = c
        self._log('receivable', ref=ref, claim=key, payer=payer, holder=holder,
                  amount=amount, due=due, kind=kind)
        if kind != 'spot':
            self._schedule(due, 4, 'due', key)
        return c

    def _deliver(self, t):
        b, s = self.orders[t.buy], self.orders[t.sell]
        u, v, n, asset = b.owner, s.owner, t.units, b.asset
        amount = t.price*n
        book = self.ledger
        if s.make:
            cost = 0
            postings = []
            for part, per_unit in self._inputs(s).items():
                q = n*per_unit
                book.hold(v, part, -q)
                basis = book.remove(v, part, q)
                cost += basis
                self._supply[part] -= q
                postings.append((v, 'inventory/'+part, -basis))
            self._supply[asset] += n
            book.quantity[v, asset] += n
            book.post(self.time, t.id, 'produce', *postings, (v, 'inventory/'+asset, cost))
            self._log('produced', ref=t.id, owner=v, asset=asset, units=n)
        else:
            book.hold(v, asset, -n)
        cost = book.remove(v, asset, n)
        if b.consume:
            self._supply[asset] -= n
        else:
            book.quantity[u, asset] += n
        primary = asset in self.notes and v == self.notes[asset][0]
        debit = 'consumption' if b.consume else 'inventory/'+asset
        lines = [(u, debit, amount), (u, 'payable', -amount),
                 (v, 'receivable', amount)]
        if primary:
            lines.append((v, 'issued/'+asset, -amount))
        elif asset in self.notes:
            lines.extend([(v, 'realized_gain', cost-amount), (v, 'inventory/'+asset, -cost)])
        else:
            lines.extend([(v, 'sales', -amount), (v, 'inventory/'+asset, -cost),
                          (v, 'cost_of_sales', cost)])
        book.post(self.time, t.id, 'issue' if primary else 'delivery', *lines)
        t.delivered = True
        self._log('delivered', ref=t.id, seller=v, buyer=u, asset=asset, units=n)
        if b.consume:
            self._log('consumed', ref=t.id, owner=u, asset=asset, units=n)
        if b.terms == (0,):
            book.hold(u, CASH, -amount)
        for offset, part in parts(amount, b.terms):
            c = self._claim(t.id, u, v, part, self.time+offset, s.priority,
                            'spot' if not offset else 'invoice')
            if c and not offset:  # reserved delivery versus payment
                self._submit(c)
                self._pay(c, part)

    def _mature(self, asset):
        issuer, _, face, coupon, _ = self.notes[asset]
        for order in self.orders.values():
            if order.asset == asset:
                self._close(order, 'expired')
        for holder in self.owners:
            n = self.ledger.quantity[holder, asset]
            if not n:
                continue
            basis = self.ledger.remove(holder, asset, n)
            self._supply[asset] -= n
            if holder == issuer:  # unissued capacity expires
                continue
            principal, interest = n*face, n*coupon
            self.ledger.post(self.time, asset, 'mature',
                (issuer, 'issued/'+asset, principal), (issuer, 'interest_cost', interest),
                (issuer, 'payable', -principal-interest),
                (holder, 'inventory/'+asset, -basis), (holder, 'interest_income', -interest),
                (holder, 'realized_gain', basis-principal),
                (holder, 'receivable', principal+interest))
            self._claim(asset, issuer, holder, principal, self.time, 0, 'principal')
            self._claim(asset, issuer, holder, interest, self.time, 0, 'coupon')
        self._log('matured', asset=asset)

    def _submit(self, c):
        if c.submitted is None:
            c.submitted = self.time
            self._log('submitted', claim=c.id, ref=c.ref)

    def _pay(self, c, amount, net=False):
        if not 0 < amount <= c.left:
            raise ArithmeticError('duplicate or excess settlement')
        u, v = c.debtor, c.creditor
        if not net and self.ledger.available(u, CASH) < amount:
            raise ArithmeticError('cash not available')
        if not net:
            self.ledger.quantity[u, CASH] -= amount
            self.ledger.quantity[v, CASH] += amount
            self.ledger.post(self.time, c.id, 'payment',
                             (u, 'payable', amount), (u, CASH, -amount),
                             (v, CASH, amount), (v, 'receivable', -amount))
        if c.kind == 'invoice':
            self._released.update((u, v))
            self._exposure[v, u] -= amount
        c.paid += amount
        if not c.left:
            c.settled = self.time
        self._log('partial' if c.left else 'settled', claim=c.id, ref=c.ref,
                  amount=amount, left=c.left, net=net)

    def _clear(self):
        queue = [c for c in self.claims.values() if c.left and c.submitted is not None]
        if self.settlement == 'priority':
            queue.sort(key=lambda x: (-x.priority, x.due))
        else:
            queue.sort(key=lambda x: x.due)
        while queue:
            if self.settlement == 'net':
                # A single atomic batch is allowed only if all net balances are funded.
                net = Counter()
                for c in queue:
                    net[c.debtor] -= c.left
                    net[c.creditor] += c.left
                if all(self.ledger.available(u, CASH)+v >= 0 for u, v in net.items()):
                    lines = []
                    for u, change in net.items():
                        self.ledger.quantity[u, CASH] += change
                        lines.append((u, CASH, change))
                    for c in queue:
                        lines.extend([(c.debtor, 'payable', c.left),
                                      (c.creditor, 'receivable', -c.left)])
                    self.ledger.post(self.time, ','.join(c.id for c in queue), 'net', *lines)
                    for c in queue:
                        self._pay(c, c.left, True)
                    return
            progress = False
            for c in queue:
                paid = min(c.left, self.ledger.available(c.debtor, CASH))
                if paid:
                    self._pay(c, paid)
                    progress = True
            queue = [c for c in queue if c.left]
            if not progress:
                break
        for c in queue:
            if not c.late:
                c.late = True
                self._log('overdue', claim=c.id, ref=c.ref, left=c.left)

    def run(self, until):
        natural(until, self.time)
        self._commands.append(['run', until])
        processed = False
        while self._queue and self._queue[0][0] <= until:
            processed = True
            self.time = self._queue[0][0]
            while self._queue and self._queue[0][0] == self.time:
                _, _, _, action, key = heapq.heappop(self._queue)
                if action == 'arrive':
                    self._arrive(self.orders[key])
                elif action == 'deliver':
                    self._deliver(self.contracts[key])
                elif action == 'mature':
                    self._mature(key)
                elif action == 'due':
                    self._submit(self.claims[key])
                else:
                    self._close(self.orders[key], 'expired' if action == 'expire' else 'cancelled')
            self._released = set()
            self._clear()
            # A repayment may free a line previously blocking resting orders.
            if self._released:
                for o in sorted(self.orders.values(), key=lambda x: x.seq):
                    if o.status == 'open' and o.terms != (0,) and o.owner in self._released:
                        self._match(o)
            self._check_tick()
        if not processed:
            self._check_tick()
        self.time = until
        return self

    def _check_tick(self):
        self.audit()

    def audit(self):
        self.ledger.audit(self.owners, self._cash)
        qty, holds, exposure, unpaid, totals = Counter(), Counter(), Counter(), Counter(), Counter()
        for (_, item), n in self.ledger.quantity.items():
            qty[item] += n
        if any(qty[k] != self._supply[k] for k in qty.keys() | self._supply.keys()):
            raise ArithmeticError('unexplained stock change')
        for c in self.claims.values():
            if c.amount < c.paid or c.paid < 0 or (c.left == 0) != (c.settled is not None):
                raise ArithmeticError(c.id)
            unpaid[c.debtor, 'payable'] -= c.left
            unpaid[c.creditor, 'receivable'] += c.left
            if c.kind == 'invoice':
                exposure[c.creditor, c.debtor] += c.left
            if c.kind in ('invoice', 'spot'):
                totals[c.ref] += c.amount
        filled = Counter()
        stocks = Counter({(owner, asset): n for owner, values in self.config['opening'].items()
                          for asset, n in values.items()})
        for asset, (issuer, limit, _, _, _) in self.notes.items():
            stocks[issuer, asset] = limit
        for t in self.contracts.values():
            b, s = self.orders[t.buy], self.orders[t.sell]
            filled[b.id] += t.units
            filled[s.id] += t.units
            if t.delivered:
                for part, size in self._inputs(s).items():
                    stocks[s.owner, part] -= size*t.units
                if not b.consume:
                    stocks[b.owner, b.asset] += t.units
                if totals[t.id] != t.price*t.units:
                    raise ArithmeticError(t.id)
                continue
            for part, size in self._inputs(s).items():
                holds[s.owner, part] += size*t.units
            if b.terms == (0,):
                holds[b.owner, CASH] += t.price*t.units
            else:
                exposure[s.owner, b.owner] += t.price*t.units
        for key in stocks.keys() | self.ledger.quantity.keys():
            owner, asset = key
            if asset == CASH:
                continue
            if asset in self.notes and self.time >= self.notes[asset][-1]:
                stocks[key] = 0
            if stocks[key] != self.ledger.quantity[key]:
                raise ArithmeticError('unexplained position change')
        for o in self.orders.values():
            if o.remaining + filled[o.id] != o.units or o.remaining < 0:
                raise ArithmeticError('order fill mismatch')
            if o.status == 'open':
                for item, size in self._inputs(o).items():
                    holds[o.owner, item] += o.remaining*size
        for owner in self.owners:
            for k in ('receivable', 'payable'):
                if self.ledger.book[owner, k] != unpaid[owner, k]:
                    raise ArithmeticError('unmatched claim')
        for asset, (issuer, _, face, _, _) in self.notes.items():
            total = sum(self.ledger.quantity[who, asset] for who in self.owners if who != issuer)
            if self.ledger.book[issuer, 'issued/'+asset] != -face*total:
                raise ArithmeticError('unmatched security')
        if any(holds[k] != self.ledger.held[k] for k in holds.keys() | self.ledger.held.keys()):
            raise ArithmeticError('reservation mismatch')
        if any(exposure[k] != self._exposure[k] or exposure[k] > self.credit.get(k, 0)
               for k in exposure.keys() | self._exposure.keys()):
            raise ArithmeticError('trade credit mismatch')

    def snapshot(self):
        return json.dumps(dict(version=1, config=self.config, commands=self._commands),
                          ensure_ascii=False, separators=(',', ':'))

    @classmethod
    def restore(cls, raw):
        doc = json.loads(raw)
        if doc['version'] != 1:
            raise ValueError('unknown snapshot format')
        world = cls(**doc['config'])
        for cmd, *args in doc['commands']:
            if cmd == 'place':
                at, order = args
                for key in ('id', 'remaining', 'status', 'seq'):
                    del order[key]
                world._place(at=at, **order)
            elif cmd == 'run':
                world.run(*args)
            elif cmd == 'cancel':
                world.cancel(*args)
            else:
                raise ValueError(cmd)
        return world

    def fork(self):
        return deepcopy(self)
