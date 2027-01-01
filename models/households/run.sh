#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 markets.cpp -o "$tmp/sim"
node base.cjs 10000 > "$tmp/inputs"
for batch in "0 1 2 3 4" "5 6 7 8 9"; do
 pids=""
 for i in $batch;do
 "$tmp/sim" "$i" < "$tmp/inputs" > "paths$i.csv" &
 pids="$pids $!"
 done
 for p in $pids;do wait "$p";done
done
python3 -B analyze.py
python3 -B page.py
