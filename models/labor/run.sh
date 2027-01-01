#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -std=c++17 -O3 labor.cpp -o "$tmp/sim"
node base.cjs 10000 | "$tmp/sim" > paths.csv
python3 report.py
