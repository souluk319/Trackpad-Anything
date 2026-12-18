#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Look for a fingertip pulse in a pulse-record CSV. Standard library only.

Each channel (pressure, total, density, major, minor) is resampled, detrended,
and searched for one strong rhythm between 42 and 180 BPM. A rhythm counts only
if it stands well above the rest of the band AND shows up in most 10-second
windows. This is a fun experiment, not a medical measurement.

Usage: python3 pulse-analyze.py FILE.csv [--svg OUT.svg] [--expect BPM] [--json]
"""
import cmath, csv, json, math, sys

CHANNELS = ["pressure", "total", "density", "major", "minor"]
FS = 25.0                 # resample rate (Hz); plenty for a 3 Hz upper band
BAND = (0.7, 3.0)         # 42-180 BPM
STEP = 0.01               # spectrum resolution (Hz)
TRIM = 1.0                # seconds dropped at each end (finger settling)
WINDOW, HOP = 10.0, 5.0   # consistency windows (s)
NEAR = (0.12, 0.5)        # peak is compared with the spectrum 0.12-0.5 Hz away on each side
STRONG = (12.0, 0.75)     # (peak over neighbours in dB, share of windows that agree)
WEAK = (10.0, 0.75)


def load(path):
    rows, expect = [], None
    with open(path, newline="") as f:
        lines = []
        for line in f:
            if line.startswith("#"):
                for part in line[1:].split():
                    if part.startswith("metronome_bpm="):
                        v = float(part.split("=", 1)[1])
                        expect = v if v > 0 else None
            else:
                lines.append(line)
    for r in csv.DictReader(lines):
        rows.append({k: float(v) for k, v in r.items()})
    return rows, expect


def longest_finger_run(rows):
    """Keep the longest stretch where the same finger id stays down."""
    best, start = (0, 0), 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i]["id"] != rows[start]["id"]:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = i
    return rows[best[0]:best[1]]


def resample(ts, xs, fs):
    out, j, t = [], 0, ts[0]
    while t <= ts[-1]:
        while j + 1 < len(ts) and ts[j + 1] < t:
            j += 1
        if j + 1 >= len(ts):
            out.append(xs[-1])
        else:
            span = ts[j + 1] - ts[j]
            a = (t - ts[j]) / span if span > 0 else 0.0
            out.append(xs[j] + a * (xs[j + 1] - xs[j]))
        t += 1.0 / fs
    return out


def moving_average(xs, width):
    width = max(1, int(width)) | 1
    half, n = width // 2, len(xs)
    pre = [0.0]
    for x in xs:
        pre.append(pre[-1] + x)
    out = []
    for i in range(n):
        lo, hi = max(0, i - half), min(n, i + half + 1)
        out.append((pre[hi] - pre[lo]) / (hi - lo))
    return out


def detrend(xs, fs):
    """Remove slow drift: subtract a triangular (moving average twice) 3 s smooth.
    A plain moving average has ripples in its response that put fake bumps near 50 BPM."""
    w = 3.0 * fs
    smooth = moving_average(moving_average(xs, w), w)
    return [x - m for x, m in zip(xs, smooth)]


def bandpass(xs, fs):
    hp = detrend(xs, fs)
    w = 0.25 * fs
    return moving_average(moving_average(hp, w), w)


def spectrum(xs, fs):
    n = len(xs)
    if n < 4:
        return [], []
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / (n - 1)) for i in range(n)]
    y = [x * w for x, w in zip(xs, win)]
    freqs, power = [], []
    f = BAND[0] - 0.2
    while f <= BAND[1] + 0.2 + 1e-9:
        step = cmath.exp(-2j * math.pi * f / fs)
        z, acc = 1 + 0j, 0j
        for v in y:
            acc += v * z
            z *= step
        freqs.append(f)
        power.append(abs(acc) ** 2)
        f += STEP
    return freqs, power


def peak(freqs, power):
    band = [(f, p) for f, p in zip(freqs, power) if BAND[0] <= f <= BAND[1]]
    if not band:
        return None, 0.0, True
    i = max(range(len(band)), key=lambda k: band[k][1])
    f, p = band[i]
    if 0 < i < len(band) - 1:  # parabolic refinement
        a, b, c = band[i - 1][1], p, band[i + 1][1]
        d = a - 2 * b + c
        if d:
            f += 0.5 * (a - c) / d * STEP
    # Compare with nearby frequencies only, so slow drift (more power at the
    # low end) doesn't make a random low bump look special.
    rest = sorted(q for g, q in zip(freqs, power) if NEAR[0] < abs(g - band[i][0]) <= NEAR[1])
    med = rest[len(rest) // 2] if rest else 0.0
    snr = 10 * math.log10(p / med) if med > 0 and p > 0 else 0.0
    edge = band[i][0] - BAND[0] < 0.03 or BAND[1] - band[i][0] < 0.03
    return f, snr, edge


def analyze_channel(xs, fs):
    sig = detrend(xs, fs)
    freqs, power = spectrum(sig, fs)
    f, snr, edge = peak(freqs, power)
    if f is None:
        return None
    per_window, size, hop = [], int(WINDOW * fs), int(HOP * fs)
    for s in range(0, len(sig) - size + 1, max(1, hop)):
        wf, _, wedge = peak(*spectrum(sig[s:s + size], fs))
        if wf:
            per_window.append(None if wedge else wf * 60)  # a peak stuck at the band edge agrees with nothing
    bpm = f * 60
    agree = sum(b is not None and abs(b - bpm) <= 6 for b in per_window) / len(per_window) if per_window else 0.0
    if edge:
        verdict = "none"
    elif snr >= STRONG[0] and agree >= STRONG[1]:
        verdict = "strong"
    elif snr >= WEAK[0] and agree >= WEAK[1]:
        verdict = "weak"
    else:
        verdict = "none"
    return {"bpm": bpm, "snr_db": snr, "agreement": agree, "windows": per_window,
            "verdict": verdict, "freqs": freqs, "power": power}


def svg_plot(path, name, ts, raw, filt, res, expect):
    W, H, pad = 900, 640, 50

    def line(xs, ys, x0, y0, w, h, color):
        if not xs:
            return ""
        lo, hi = min(ys), max(ys)
        hi = hi if hi > lo else lo + 1
        xa, xb = min(xs), max(xs)
        xb = xb if xb > xa else xa + 1
        pts = " ".join(f"{x0 + (x - xa) / (xb - xa) * w:.1f},{y0 + h - (y - lo) / (hi - lo) * h:.1f}"
                       for x, y in zip(xs, ys))
        return f'<polyline fill="none" stroke="{color}" stroke-width="1.2" points="{pts}"/>'

    w, h = W - 2 * pad, 140
    bpms = [f * 60 for f in res["freqs"]]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="-apple-system,sans-serif" font-size="13">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="{pad}" y="28" font-size="16">{name}: '
             + (f'no steady rhythm (biggest bump {res["bpm"]:.0f} BPM)' if res["verdict"] == "none"
                else f'{res["bpm"]:.0f} BPM ({res["verdict"]})')
             + f', {res["snr_db"]:.1f} dB, {res["agreement"] * 100:.0f}% of windows agree</text>',
             f'<text x="{pad}" y="62">Raw {name}, {ts[-1]:.0f} s</text>', line(ts, raw, pad, 70, w, h, "#888"),
             f'<text x="{pad}" y="242">Smoothed, drift removed</text>', line(ts, filt, pad, 250, w, h, "#E5493F"),
             f'<text x="{pad}" y="422">Rhythm strength, {min(bpms):.0f}-{max(bpms):.0f} BPM</text>',
             line(bpms, res["power"], pad, 430, w, h, "#2a6fdb")]
    lo, hi = min(bpms), max(bpms)

    def mark(b, color, label, row):
        x = pad + (b - lo) / (hi - lo) * w
        return (f'<line x1="{x:.1f}" y1="430" x2="{x:.1f}" y2="{430 + h}" stroke="{color}" stroke-dasharray="4 3"/>'
                f'<text x="{x + 4:.1f}" y="{430 + h + 16 + 16 * row}" fill="{color}">{label}</text>')
    parts.append(mark(res["bpm"], "#2a6fdb", f'peak {res["bpm"]:.0f}', 0))
    if expect:
        parts.append(mark(expect, "#2ea44f", f"expected {expect:.0f}", 1))
    parts.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(parts))


def main(argv):
    args, svg, expect, as_json = [], None, None, False
    it = iter(argv)
    for a in it:
        if a == "--svg":
            svg = next(it)
        elif a == "--expect":
            expect = float(next(it))
        elif a == "--json":
            as_json = True
        else:
            args.append(a)
    if len(args) != 1:
        print(__doc__.strip().splitlines()[-1])
        return 64
    rows, header_expect = load(args[0])
    expect = expect or header_expect
    if len(rows) < 20:
        print("Too few samples. Was a finger on the trackpad?")
        return 1
    multi = sum(r["touches"] > 1 for r in rows) / len(rows)
    rows = longest_finger_run(rows)
    ts = [r["t"] for r in rows]
    dur = ts[-1] - ts[0]
    rate = (len(ts) - 1) / dur if dur > 0 else 0
    fs = min(FS, rate)
    if dur < 12 or rate < 8:
        print(f"Need at least 12 s at 8+ samples/s; got {dur:.1f} s at {rate:.1f}/s.")
        return 1

    results, kept = {}, {}
    for ch in CHANNELS:
        xs = [r[ch] for r in rows]
        if max(xs) - min(xs) <= 0:
            continue
        u = resample(ts, xs, fs)
        k = int(TRIM * fs)
        u = u[k:len(u) - k]
        res = analyze_channel(u, fs)
        if res:
            results[ch], kept[ch] = res, u

    if as_json:
        print(json.dumps({"rate": rate, "duration": dur, "expect": expect,
                          "channels": {c: {k: v for k, v in r.items() if k not in ("freqs", "power")}
                                       for c, r in results.items()}}))
    else:
        print(f"{len(ts)} samples over {dur:.1f} s = {rate:.1f}/s"
              + (f"; {multi * 100:.0f}% had 2+ fingers" if multi > 0.05 else ""))
        print(f"{'channel':9} {'BPM':>5} {'peak dB':>8} {'windows':>8}  result")
        for ch, r in results.items():
            print(f"{ch:9} {r['bpm']:5.0f} {r['snr_db']:8.1f} {r['agreement'] * 100:7.0f}%  {r['verdict']}")
    if not results:
        print("Every channel was flat.")
        return 1
    rank = {"strong": 2, "weak": 1, "none": 0}
    best = max(results, key=lambda c: (rank[results[c]["verdict"]], results[c]["snr_db"]))
    b = results[best]
    if not as_json:
        if b["verdict"] == "none":
            print("\nNo steady rhythm found in any channel.")
        else:
            print(f"\nBest: {best}, about {b['bpm']:.0f} BPM ({b['verdict']}).")
        if expect:
            ok = abs(b["bpm"] - expect) <= 5
            print(f"Expected {expect:.0f} BPM: {'match' if ok and b['verdict'] != 'none' else 'no match'}.")
    if svg:
        u = kept[best]
        t = [i / fs for i in range(len(u))]
        svg_plot(svg, best, t, u, bandpass(u, fs), b, expect)
        if not as_json:
            print(f"Plot: {svg}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
