#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 critical.cpp -o "$tmp/calc"
for i in 0 2501 5001 7501; do
 end=$((i+2499))
 if [ "$i" = 0 ]; then end=2500; fi
 node base.cjs "$end" "$i" | "$tmp/calc" "$i" > "$tmp/$i" 2>"$tmp/$i.data" &
done
wait
cat "$tmp/0" > indicators.csv
echo id,t,offset,from,to,limit_bn,min_bn,channelLoss_bn > orders.csv
for i in 0 2501 5001 7501; do
 if [ "$i" != 0 ]; then tail -n +2 "$tmp/$i" >> indicators.csv; fi
 cat "$tmp/$i.data" >>orders.csv
done
for i in 1 2 3; do node base.cjs 0 0 "$i" | "$tmp/calc" 0 calendar 2>"$tmp/s$i" | tail -1; done > snapshots.csv
cat "$tmp/s1" "$tmp/s2" "$tmp/s3" > calendar_orders.csv
c++ -O3 -std=c++17 stress.cpp -o "$tmp/stress"
node base.cjs 10000 1 | "$tmp/stress" > stress.csv
python3 audit.py
python3 score.py
