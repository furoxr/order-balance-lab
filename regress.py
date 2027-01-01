"""Execute legacy snapshots and compare their numerical results with archived tables."""
import argparse
import csv
import math
from pathlib import Path

from lab import ROOT, run

REFERENCES = (
    'examples/century-summary.csv', 'examples/households-results.csv',
    'examples/local-scenarios.csv', 'examples/lock-scenarios.csv',
    'examples/policy-thresholds.csv', 'examples/resources-summary.csv',
    'tests/golden/adjust-metrics.csv', 'tests/golden/critical-metrics.csv',
    'tests/golden/labor-summary.csv', 'tests/golden/paths-windows.csv',
    'tests/golden/seven-summary.csv', 'tests/golden/space-metrics.csv',
)
GOLD = {Path(p).stem.split('-')[0]: ROOT / p for p in REFERENCES}
EXTRA = {'resources': [ROOT/'examples/resources-paired.csv']}


def compare(golden, generated):
    def rows(path):
        with path.open(encoding='utf-8-sig', newline='') as f:
            return list(csv.reader(f))
    a, b = rows(golden), rows(generated)
    if len(a) != len(b) or not a:
        raise ValueError(f'{generated}: rows {len(b)}, expected {len(a)}')
    for i, (x, y) in enumerate(zip(a, b), 1):
        if len(x) != len(y):
            raise ValueError(f'{generated}:{i}: column count changed')
        for j, (s, t) in enumerate(zip(x, y), 1):
            if s == t:
                continue
            try:
                if math.isclose(float(s), float(t), rel_tol=1e-9, abs_tol=1e-8):
                    continue
            except ValueError:
                pass
            raise ValueError(f'{generated}:{i}:{j}: {t!r}, expected {s!r}')
    return len(a) - 1


def verify(name, directory):
    references = [GOLD[name], *EXTRA.get(name, [])]
    return sum(compare(p, directory/p.name.split('-', 1)[1]) for p in references)


def regression(name):
    return verify(name, run(name))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='*', help='default: all 12 snapshots')
    args = parser.parse_args()
    for key in args.names or sorted(GOLD):
        if key not in GOLD:
            parser.error(f'unknown model {key}')
        print(f'PASS {key}: {regression(key)} rows', flush=True)
