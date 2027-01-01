#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 policy.cpp -o "$tmp/sim"
node base.cjs "${1:-10000}" > "$tmp/data"
pids=""
for p in 0 1 2 3 4 5 6 7; do
 "$tmp/sim" "$p" ${2:-} < "$tmp/data" > "$tmp/$p" &
 pids="$pids $!"
done
for p in $pids;do wait "$p";done
echo "policy,ai,rate,n,consumption,bottom40,top20,payroll,endLate,ever,unpaid,budget,delivered,pool,C,H,E,G,all,CH,strict,stable,loose,previous,finance,levy" > "${3:-grid.csv}"
cat "$tmp"/[0-7] >> "${3:-grid.csv}"
