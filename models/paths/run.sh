#!/bin/sh
set -eu
cd "$(dirname "$0")"
node simulate.cjs
node simulate.cjs 0 1 1000 0.5
node simulate.cjs 0 1 1000 1.5
python3 analyze.py
node verify.cjs
