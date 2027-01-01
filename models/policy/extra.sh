#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 policy.cpp -o "$tmp/sim"
node base.cjs 10000 > "$tmp/data"
pids=""
for p in 8 9; do
 for j in 3 4 5; do
 python3 -c 'import sys
p,j=map(int,sys.argv[1:])
for r in {3:[15,17,19,21,23,25,27,29,31],4:[27,29,31,33,35,41,43,45,47,49,51],5:[35,37,39,41,45,47,49,51,53]}[j]:print(p,j,r)' "$p" "$j" > "$tmp/t$p$j"
 "$tmp/sim" "$p" "$tmp/t$p$j" < "$tmp/data" > "$tmp/$p$j" &
 pids="$pids $!"
 done
done
for p in $pids;do wait "$p";done
head -1 grid.csv >extra.csv
cat "$tmp"/[89][345] >>extra.csv
