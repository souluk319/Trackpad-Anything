#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# One command: build the recorder, record, look for a rhythm, open the plot.
# Usage: bash pulse-lab/run.sh [--seconds N] [--device N] [--metronome BPM] [--list]
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/pulse
mkdir -p "$out"
cc -std=c11 -O2 -Wall -Wextra pulse-lab/pulse-record.c -o "$out/pulse-record"

for a in "$@"; do
  if [[ $a == --list ]]; then exec "$out/pulse-record" --list; fi
done

stamp=$(date +%Y%m%d-%H%M%S)
csv="$out/pulse-$stamp.csv"
echo "Rest one fingertip lightly on the trackpad and keep still. Starting in 3 s..."
sleep 3
"$out/pulse-record" --out "$csv" "$@"
echo
python3 -I pulse-lab/pulse-analyze.py "$csv" --svg "$out/pulse-$stamp.svg"
open "$out/pulse-$stamp.svg" 2>/dev/null || true
