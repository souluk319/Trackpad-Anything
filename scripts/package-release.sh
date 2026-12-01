#!/bin/bash
# Build a downloadable release zip (ad-hoc signed, Apple Silicon, no Homebrew needed at runtime).
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(python3 -c "import re;print(re.search(r\"'CFBundleShortVersionString':'([^']+)'\",open('scripts/build-gui.sh').read()).group(1))")
out="$PWD/build/release"; rm -rf "$out"; mkdir -p "$out"
TC_SIGN=adhoc TC_APP_OUTPUT="$out/Trackpad Anything.app" bash scripts/build-gui.sh
# Refuse to ship a helper that still needs a non-system library.
if otool -L "$out/Trackpad Anything.app/Contents/Resources/usb-helper" | tail -n +2 | grep -v -E '^\s+/(System|usr/lib)/'; then echo "usb-helper links a non-system library" >&2; exit 1; fi
zip="$out/Trackpad-Anything-$version-macOS-AppleSilicon.zip"
# v1.1.0 was zipped without this, so that asset contains AppleDouble (._*) files
# beside the signed bundle. Later zips must not: an extra file fails the ad-hoc signature.
/usr/sbin/dot_clean -m "$out/Trackpad Anything.app"
COPYFILE_DISABLE=1 ditto -c -k --norsrc --keepParent "$out/Trackpad Anything.app" "$zip"
python3 - "$zip" <<'PY'
import sys, zipfile
bad = [n for n in zipfile.ZipFile(sys.argv[1]).namelist() if n.startswith("._") or "/._" in n]
if bad:
    print("release zip contains AppleDouble files:", *bad[:20], sep="\n", file=sys.stderr)
    sys.exit(1)
PY
shasum -a 256 "$zip" | tee "$zip.sha256"
