#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 local.cpp -o "$tmp/sim"
node base.cjs 10000 1 | "$tmp/sim" > paths.csv 2>monthly_results.csv
python3 score.py
