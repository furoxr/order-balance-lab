#!/bin/sh
set -eu
cd "$(dirname "$0")"
node model.cjs
node sensitivity.cjs
python3 check.py
python3 report.py
