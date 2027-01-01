#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh batch.sh
python3 refine.py
sh batch.sh 10000 refine.txt fine.csv
sh combo.sh
sh extra.sh
python3 page.py
