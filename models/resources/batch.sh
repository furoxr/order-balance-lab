#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
c++ -O3 -std=c++17 sim.cpp -o "$tmp/sim"
jobs=""
for s in ${2:-0 1 2 3 4 5 6 7 8 9 10};do
 for m in 0 1 2 3 4 5;do
   if [ "$s" = 5 ] && [ "$m" != 0 ] && [ "$m" != 4 ]; then continue; fi
   if [ "$s" = 6 ] && [ "$m" -ge 3 ]; then continue; fi
   if [ "$s" = 10 ] && [ "$m" != 5 ]; then continue; fi
   "$tmp/sim" "$s" "$m" "$1" >"$tmp/p$s$m" 2>"$tmp/y$s$m" &
   jobs="$jobs $!"
 done
done
for j in $jobs;do wait "$j";done
H=total,basic,extras,bad,urgency,waste,low,high,ore,mine,power,land,copper,compute,machines,rms,endtotal,endbasic
echo id,scenario,mode,exhaust,stress,$H >paths.csv
cat "$tmp"/p* >>paths.csv
echo scenario,mode,year,$H,food,home,care,transport,digital,leisure,bindE,bindL,bindM,bindC,bindR >years.csv
cat "$tmp"/y* >>years.csv
