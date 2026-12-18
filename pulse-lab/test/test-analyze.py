#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check pulse-analyze.py on synthetic recordings (no trackpad needed).

Usage: python3 -I pulse-lab/test/test-analyze.py
"""
import json, math, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYZE = os.path.join(HERE, "..", "pulse-analyze.py")


def write_csv(path, signal, seconds=30, rate=90, seed=0, metronome=0, quant=0.01):
    rng = random.Random(seed)
    t, rows = 0.0, []
    while t < seconds:
        rows.append((t, round(signal(t, rng) / quant) * quant))
        t += rng.uniform(0.8, 1.2) / rate  # jittered frame times
    with open(path, "w") as f:
        f.write(f"# metronome_bpm={metronome}\n")
        f.write("t,frame,touches,id,x,y,total,pressure,density,major,minor\n")
        for i, (t, v) in enumerate(rows):
            f.write(f"{t:.6f},{i},1,3,0.5,0.5,{v + 2:.6f},{v:.6f},0,0,0\n")


def pulse(bpm, amp, noise, drift=0.0, bpm_end=None, seconds=30):
    phase = [0.0, 0.0]

    def f(t, rng):
        b = bpm if bpm_end is None else bpm + (bpm_end - bpm) * t / seconds
        phase[0] += 2 * math.pi * b / 60 * (t - phase[1])
        phase[1] = t
        p = phase[0]
        wave = math.sin(p) + 0.4 * math.sin(2 * p + 0.8)  # main beat + dicrotic notch harmonic
        return 50 + drift * math.sin(2 * math.pi * t / 23) + amp * wave + rng.gauss(0, noise)
    return f


def taps(bpm, noise):
    def f(t, rng):
        on = (t * bpm / 60) % 1 < 0.25
        return 50 + (6 if on else 0) + rng.gauss(0, noise)
    return f


def brown(noise, seed):
    state, rng2 = [50.0], random.Random(seed + 99)

    def f(t, rng):
        state[0] += rng2.gauss(0, 0.05)
        return state[0] + rng.gauss(0, noise)
    return f


def run(path, *extra):
    out = subprocess.run([sys.executable, "-I", ANALYZE, path, "--json", *extra],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def best(res):
    rank = {"strong": 2, "weak": 1, "none": 0}
    ch = max(res["channels"], key=lambda c: (rank[res["channels"][c]["verdict"]], res["channels"][c]["snr_db"]))
    return res["channels"][ch]


def main():
    failures = 0
    cases = [
        ("clear pulse 72", pulse(72, 1.0, 1.0, drift=3), lambda r: r["verdict"] == "strong" and abs(r["bpm"] - 72) <= 3),
        ("faint pulse 64", pulse(64, 0.45, 1.0, drift=3), lambda r: r["verdict"] != "none" and abs(r["bpm"] - 64) <= 3),
        ("drifting pulse 68->76", pulse(68, 1.0, 0.8, bpm_end=76), lambda r: r["verdict"] != "none" and 66 <= r["bpm"] <= 78),
        ("fast pulse 110", pulse(110, 1.0, 1.0), lambda r: r["verdict"] == "strong" and abs(r["bpm"] - 110) <= 3),
        ("metronome taps 60", taps(60, 1.0), lambda r: r["verdict"] == "strong" and abs(r["bpm"] - 60) <= 3),
    ]
    for seed in range(8):
        cases.append((f"white noise #{seed}", pulse(72, 0.0, 1.0, drift=3), lambda r: r["verdict"] == "none"))
        cases.append((f"wandering noise #{seed}", brown(0.5, seed), lambda r: r["verdict"] == "none"))
    with tempfile.TemporaryDirectory() as d:
        for i, (name, sig, check) in enumerate(cases):
            path = os.path.join(d, f"case{i}.csv")
            write_csv(path, sig, seed=i)
            r = best(run(path))
            ok = check(r)
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {name:24} -> {r['bpm']:5.1f} BPM, {r['snr_db']:5.1f} dB, "
                  f"{r['agreement'] * 100:3.0f}% windows, {r['verdict']}")
        svg = os.path.join(d, "plot.svg")
        write_csv(os.path.join(d, "p.csv"), pulse(72, 1.0, 1.0), metronome=72)
        run(os.path.join(d, "p.csv"), "--svg", svg)
        ok = os.path.getsize(svg) > 1000 and open(svg).read().startswith("<svg")
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  SVG plot written")
    print(f"\n{len(cases) + 1 - failures}/{len(cases) + 1} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
