"""Run the 2005 vintage experiment on the unified order engine."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .subprime import scenario, RATES, DATA, H8

ROOT = Path(__file__).resolve().parents[1]
CASES = ('history', 'flat', 'retain', 'legacy_cash', 'fixed_cost', 'essentials')


def sample(task):
    case, seed = task
    rates = RATES if case != 'flat' else RATES[:12]+(RATES[11],)*(len(RATES)-12)
    return dict(case=case, **scenario(seed, rates, buffer=1. if case == 'legacy_cash' else H8,
                essentials=case == 'essentials',
                recycle=case != 'retain', floating=case != 'fixed_cost'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--paths', type=int, default=10000)
    p.add_argument('--controls', type=int, default=1000)
    p.add_argument('--workers', type=int, default=min(12, os.cpu_count() or 1))
    args = p.parse_args()
    if not 0 <= args.controls <= args.paths or min(args.paths, args.workers) <= 0:
        p.error('specify positive paths and workers, controls between zero and paths')
    (ROOT/'runs').mkdir(exist_ok=True)
    dst = Path(tempfile.mkdtemp(prefix='subprime-', dir=ROOT/'runs'))
    print(dst, flush=True)
    tasks = [(case, i) for case in CASES for i in range(
        args.paths if case == 'history' else args.controls)]
    inputs = [DATA]+[ROOT/'engine'/k for k in ('core.py','ledger.py','period.py','subprime.py','crisis.py')]
    manifest = dict(**vars(args), sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in inputs})
    (dst/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    with ProcessPoolExecutor(args.workers) as pool, (dst/'paths.csv').open('w', newline='') as f:
        for i, r in enumerate(pool.map(sample, tasks, chunksize=10)):
            if not i:
                writer = csv.DictWriter(f, r.keys(), lineterminator='\n')
                writer.writeheader()
            writer.writerow(r)
            if (i+1) % 500 == 0:
                f.flush()
                print(i+1, flush=True)
    from .crisis_report import report
    report(dst)


if __name__ == '__main__':
    main()
