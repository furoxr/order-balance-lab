#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -std=c++17 -O3 century.cpp -o "$tmp/sim"
jobs=""
for k in ${2:-0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25}; do
 "$tmp/sim" "$k" "$1" > "$tmp/o$k" 2> "$tmp/y$k" &
 jobs="$jobs $!"
done
for p in $jobs;do wait "$p";done
echo id,mode,q10,q50,cons,low,price,shortfall,ownership,cash,turnover,hLate,gLate,first,bad,ever,maxRun,lastBad,aiCash,endPrice,clearH,clearG,startC,startP,startL >"${3:-paths}.csv"
cat "$tmp"/o* >>"${3:-paths}.csv"
echo mode,t,cons,low,top,price,ownership,cash,hdebt,gdebt,turnover,wages,shortfall,capacity,payout,idle,hhcash >"${4:-years}.csv"
cat "$tmp"/y* >>"${4:-years}.csv"
