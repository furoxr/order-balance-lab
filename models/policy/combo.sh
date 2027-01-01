#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 policy.cpp -o "$tmp/sim"
node base.cjs 10000 > "$tmp/data"
pids=""
for p in 8 9; do
 for j in 1 2 3; do
 python3 -c 'import sys
p,j=map(int,sys.argv[1:])
for l in range(1,6):
 for r in range(1,101):
  if (l-1)%3+1==j and (r%10==0 or l>=3 and 15<=r<=55 and r%2==0):print(p,l,r)' "$p" "$j" > "$tmp/t$p$j"
 "$tmp/sim" "$p" "$tmp/t$p$j" < "$tmp/data" > "$tmp/$p$j" &
 pids="$pids $!"
 done
done
for p in $pids;do wait "$p";done
head -1 grid.csv >combo.csv
cat "$tmp"/[89][123] >>combo.csv
