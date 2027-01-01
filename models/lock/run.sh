#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -std=c++17 -O3 lock.cpp -o "$tmp/lock"
node base.cjs 10000 | "$tmp/lock" 569 > outcomes.csv
c++ -std=c++17 -O3 terms.cpp -o "$tmp/terms"
node base.cjs 10000 | "$tmp/terms" > terms.csv
c++ -std=c++17 -O3 end.cpp -o "$tmp/end"
node base.cjs 10000 | "$tmp/end" > locked.csv
python3 check.py
python3 score.py
python3 report.py
