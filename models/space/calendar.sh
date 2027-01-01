#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 space.cpp -o "$tmp/calc"
for i in 1 2 3; do node base.cjs 0 0 "$i" | "$tmp/calc" 262144 0 start | tail -2; done > snapshot.csv
cat snapshot.csv
