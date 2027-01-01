"""Integer double-entry books. A positive posting is a debit."""
from collections import Counter
from dataclasses import dataclass

CASH = "cash"


@dataclass(frozen=True)
class Entry:
    time: int
    reference: str
    kind: str
    lines: tuple  # (owner, account, signed amount)


class Ledger:
    def __init__(self):
        self.opening = Counter()
        self.book = Counter()
        self.quantity = Counter()
        self.held = Counter()
        self.journal = []

    def post(self, time, ref, kind, *lines):
        totals = Counter()
        for owner, account, amount in lines:
            if type(amount) is not int:
                raise ValueError("integer ledger units required")
            totals[owner] += amount
        if any(totals.values()):
            raise ArithmeticError("unbalanced entry")
        self.journal.append(Entry(time, ref, kind, lines))
        for owner, account, amount in lines:
            self.book[owner, account] += amount

    def available(self, who, asset):
        return self.quantity[who, asset] - self.held[who, asset]

    def hold(self, who, asset, amount):
        if amount > self.available(who, asset) or self.held[who, asset] + amount < 0:
            raise ValueError(f"invalid reservation for {who}/{asset}")
        self.held[who, asset] += amount

    def remove(self, who, asset, qty):
        if self.available(who, asset) < qty:
            raise ArithmeticError("insufficient unreserved inventory")
        units = self.quantity[who, asset]
        cost = self.book[who, "inventory/" + asset] * qty // units
        self.quantity[who, asset] -= qty
        return cost

    def statement(self, owner):
        """Book values. Opening noncash endowments have zero acquisition cost."""
        lines = {k: v for (who, k), v in self.book.items() if who == owner}
        inventory = sum(v for k, v in lines.items() if k.startswith('inventory/'))
        issued = -sum(v for k, v in lines.items() if k.startswith('issued/'))
        assets = lines.get(CASH, 0) + lines.get('receivable', 0) + inventory
        liabilities = issued - lines.get('payable', 0)
        income = -sum(lines.get(k, 0) for k in (
            'sales', 'cost_of_sales', 'interest_cost', 'interest_income',
            'realized_gain', 'consumption'))
        equity = income - lines.get('opening_equity', 0)
        return dict(assets=assets, liabilities=liabilities, equity=equity,
                    inventory=inventory, issued=issued, cumulative_income=income)

    def audit(self, owners, initial_cash):
        rebuilt = self.opening.copy()
        for entry in self.journal:
            totals = Counter()
            for owner, key, amount in entry.lines:
                totals[owner] += amount
                rebuilt[owner, key] += amount
            if any(totals.values()):
                raise ArithmeticError(entry)
        if dict(rebuilt) != dict(self.book):
            raise ArithmeticError("journal does not reconstruct balances")
        for who in owners:
            if self.book[who, CASH] != self.quantity[who, CASH]:
                raise ArithmeticError("cash book mismatch")
            sheet = self.statement(who)
            if sheet['assets'] != sheet['liabilities'] + sheet['equity']:
                raise ArithmeticError("balance sheet mismatch")
        if sum(self.quantity[w, CASH] for w in owners) != initial_cash:
            raise ArithmeticError("cash not conserved")
        for (who, account), amount in self.book.items():
            if account.startswith('inventory/'):
                item = account.split('/', 1)[1]
                if amount < 0 or (amount and not self.quantity[who, item]):
                    raise ArithmeticError("invalid carrying value")
        for key in self.quantity.keys() | self.held.keys():
            if not 0 <= self.held[key] <= self.quantity[key]:
                raise ArithmeticError("invalid stock or holds")
