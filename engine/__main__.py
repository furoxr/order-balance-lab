"""Run native experiments, save reproducible inputs and inspect the audit trail."""
import argparse
import csv
import hashlib
import json
import tempfile
from dataclasses import asdict
from pathlib import Path

from . import Engine
from .calibration import DATA, evaluate, history, sensitivity
from .scenarios import GROUPS, paired

ROOT = Path(__file__).resolve().parents[1]


def table(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')


def trace(dst, w):
    w.audit()
    (dst/'snapshot.json').write_text(w.snapshot())
    save(dst/'events.json', w.events)
    save(dst/'journal.json', [asdict(e) for e in w.ledger.journal])
    save(dst/'claims.json', [asdict(c) for c in w.claims.values()])
    accounts = {}
    for owner in w.owners:
        assets = {k for who, k in w.ledger.quantity if who == owner} | {'cash'}
        accounts[owner] = dict(
            statement=w.ledger.statement(owner),
            positions={k: asdict(w.agent(owner).balance(k)) for k in sorted(assets)},
            trial_balance={k: v for (who, k), v in w.ledger.book.items() if who == owner})
    save(dst/'accounts.json', accounts)


def demo():
    w = Engine({'treasury': {'cash': 5}, 'bank': {'cash': 100},
                'household': {'cash': 120}, 'plant': {'fuel': 2}},
               notes={'bill': ['treasury', 1, 100, 5, 6]},
               credit=[['plant', 'household', 40]], recipes={'good': {'fuel': 1}})
    g, b, h, p = map(w.agent, w.owners)
    g.sell('bill', 1, 100)
    b.buy('bill', 1, 100)
    b.sell('bill', 1, 101, at=1)
    h.buy('bill', 1, 101, at=1)
    p.sell('good', 2, 20, delivery=1, terms=(1, 2), make=True, at=2)
    h.buy('good', 2, 20, delivery=1, terms=(1, 2), at=2)
    return w.run(6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['backtest', 'households', 'policy', 'demo', 'replay'])
    parser.add_argument('--paths', type=int, default=5)
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args()
    if args.paths < 1 or (args.case == 'replay') != bool(args.snapshot):
        parser.error('positive path count required, --snapshot required only for replay')
    (ROOT/'runs').mkdir(exist_ok=True)
    dst = Path(tempfile.mkdtemp(prefix='native-'+args.case+'-', dir=ROOT/'runs'))
    inputs = list(sorted((ROOT/'engine').glob('*.py')))
    meta = dict(case=args.case, format=1)
    if args.case == 'backtest':
        inputs.append(DATA)
        paths, scores = evaluate(history())
        table(dst/'predictions.csv', paths)
        table(dst/'scores.csv', scores)
        table(dst/'buffers.csv', list(sensitivity(history())))
        meta.update(first=paths[0]['target'], last=paths[-1]['target'], lag_quarters=1)
        print((dst/'scores.csv').read_text())
    elif args.case in ('households', 'policy'):
        inputs.append(GROUPS)
        rows = []
        for row, w in paired(args.paths, args.case == 'policy'):
            rows.append(row)
            if row['seed'] == 0 and row['automation'] == 50 and row['policy'] == 'none':
                trace(dst, w)
        table(dst/'paths.csv', rows)
        meta.update(seeds=[0, args.paths-1], trace='seed=0 automation=50 policy=none',
                    groups='SCF 2025', budget_share=0.5, liquid_fraction=0.02)
    else:
        if args.snapshot:
            inputs.append(args.snapshot)
        trace(dst, Engine.restore(args.snapshot.read_text()) if args.snapshot else demo())
    meta['sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    save(dst/'manifest.json', meta)
    print(dst)


if __name__ == '__main__':
    main()
