#!/bin/sh
set -eu
sh "$(dirname "$0")/calendar.sh"
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 space.cpp -o "$tmp/calc"
for i in 0 2501 5001 7501; do
 end=$((i+2499))
 if [ "$i" = 0 ]; then end=2500; fi
 node base.cjs "$end" "$i" | "$tmp/calc" 1024 "$i" > "$tmp/$i" &
done
wait
cat "$tmp/0" > space.csv
for i in 2501 5001 7501; do tail -n +2 "$tmp/$i" >> space.csv; done
node base.cjs 0 | "$tmp/calc" 65536 > anchor.csv
python3 score.py
