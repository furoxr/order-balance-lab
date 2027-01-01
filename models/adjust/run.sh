#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 adjust.cpp -o "$tmp/calc"
for plan in 1 0; do
 for i in 0 2501 5001 7501; do
  end=$((i+2499))
  if [ "$i" = 0 ]; then end=2500; fi
  node base.cjs "$end" "$i" | "$tmp/calc" "$i" "$plan" > "$tmp/$i" 2>"$tmp/$i.data" &
 done
 wait
 echo id,t,fail,n,volume,C1,U1,max1,C10,U10,max10,C100,U100,max100 > cost$plan.csv
 echo id,t,offset,order,buyer,seller,volume,C1,C10,C100,replaceable > detail$plan.csv
 for i in 0 2501 5001 7501; do
  awk 'NF==3 {print $0 ",,,,,,,,,,,";next} {print}' FS=, "$tmp/$i" >>cost$plan.csv
  cat "$tmp/$i.data" >>detail$plan.csv
 done
done
for i in 1 2 3; do node base.cjs 0 0 "$i" | "$tmp/calc" 0 1 calendar 2>"$tmp/s$i"; done > snapshots.csv
c++ -O3 -std=c++17 stress.cpp -o "$tmp/stress"
node base.cjs 10000 1 | "$tmp/stress" > stress.csv
python3 joint.py
python3 score.py
