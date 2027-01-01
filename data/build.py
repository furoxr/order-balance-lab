"""Rebuild us.csv offline from three FRED observation CSVs supplied as arguments."""
import argparse
import csv
from pathlib import Path


def read(path, series):
    with path.open(encoding='utf-8-sig') as f:
        return {r['observation_date'][:7]: float(r[series])
                for r in csv.DictReader(f) if r[series] not in ('', '.')}


def build(pce, dspi, tdsp, output):
    monthly = (read(pce, 'PCE'), read(dspi, 'DSPI'))
    debt = read(tdsp, 'TDSP')
    rows = []
    for year in range(2005, 2026):
        for q in range(4):
            keys = [f'{year}-{3*q+i:02}' for i in (1, 2, 3)]
            values = [round(sum(s[k] for k in keys)/3, 5) for s in monthly]
            rows.append([f'{year}Q{q+1}', *values, debt[keys[0]]])
    with output.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['quarter', 'pce', 'dspi', 'tdsp'])
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('pce', 'dspi', 'tdsp', 'output'):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
