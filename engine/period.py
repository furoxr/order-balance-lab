"""Memory-bounded Engine for long ensembles, with audited period boundaries."""
from collections import Counter
from .core import Engine, natural, name, CASH


class PeriodEngine(Engine):
    """Use only with no initial securities. Replay via seed, not command snapshots."""
    def __init__(self, opening, *, trace=False, **opts):
        self.trace = trace
        super().__init__(opening, **opts)
        self._ever = set(self.notes)

    def _record_order(self, at, order):
        pass

    def _log(self, event, **fields):
        if self.trace:
            super()._log(event, **fields)

    def snapshot(self):
        raise TypeError('replay a periodic experiment by seed')

    def _check_tick(self):
        if sum(self.ledger.quantity[u, CASH] for u in self.owners) != self._cash:
            raise ArithmeticError('cash drift')

    def list_note(self, asset, issuer, limit, face, coupon, maturity):
        self.agent(issuer)
        if name(asset) in self._ever or asset in self._supply or asset in self.recipes or asset == CASH:
            raise ValueError('duplicate instrument')
        natural(limit, 1)
        natural(face, 1)
        natural(coupon)
        natural(maturity, self.time+1)
        self._ever.add(asset)
        self.notes[asset] = (issuer, limit, face, coupon, maturity)
        self._supply[asset] = self.ledger.quantity[issuer, asset] = limit
        self._schedule(maturity, 1, 'mature', asset)

    def close_period(self):
        if self._queue or any(o.status in ('open', 'scheduled') for o in self.orders.values()):
            raise ValueError('outstanding market events')
        self.audit()
        self._order_base += len(self.orders)
        self._contract_base += len(self.contracts)
        left = {k: c for k, c in self.claims.items() if c.left}
        self._claim_base += len(self.claims)-len(left)
        self.claims = left
        self.contracts.clear()
        self.orders.clear()
        self._commands.clear()
        book = self.ledger
        for asset in self.notes:
            del self._supply[asset]
        self.notes.clear()
        book.quantity = +book.quantity
        book.held.clear()
        book.book = Counter({k: n for k, n in book.book.items() if n})
        book.opening = book.book.copy()
        book.journal.clear()
        opening = {k: {} for k in self.owners}
        for (who, asset), n in book.quantity.items():
            opening[who][asset] = n
        self.config['opening'] = opening
