#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh batch.sh 10000
python3 stats.py
python3 report.py
