#!/bin/bash
# Runs without a trackpad: analysis on synthetic data, then the recorder end to end
# against a fake MultitouchSupport library. Works on macOS and Linux.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=build/pulse-test
mkdir -p "$out"

python3 -I pulse-lab/test/test-analyze.py

flags="-std=c11 -Wall -Wextra -Werror -O2"
lib="$out/libfake-multitouch.so"
if [[ "$(uname)" == Darwin ]]; then lib="$out/libfake-multitouch.dylib"; dl=""; shared="-dynamiclib"; else dl="-ldl"; shared="-shared -fPIC"; fi
cc $flags $shared pulse-lab/test/fake-multitouch.c -o "$lib" -lpthread -lm
cc $flags pulse-lab/pulse-record.c -o "$out/pulse-record" $dl

echo
echo "Recorder against the fake trackpad (80 BPM hidden in 'total'):"
PULSE_FAKE_MT="$lib" PULSE_FAKE_CF="$lib" "$out/pulse-record" --seconds 2.5 --out "$out/fake.csv" | tail -3
python3 -I pulse-lab/pulse-analyze.py "$out/fake.csv" --expect 80 --svg "$out/fake.svg" | tee "$out/fake.txt"
grep -q "Best: total, about 80 BPM (strong)" "$out/fake.txt"
grep -q "pressure .* none" "$out/fake.txt"
echo "PASS  recorder + analysis end to end"
