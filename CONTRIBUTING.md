# Contributing to Trackpad Anything

Contributions are welcome, including hardware reports from Apple Silicon Macs this project has not been run on. The app is GPL-3.0. A pull request is a contribution under that license.

Issues and pull requests in English or Korean are both fine. The Bluetooth investigation notes and some developer docs are in Korean.

## What helps

- A report from another Apple Silicon Mac, or another macOS 14.x version, using the [bug report template](.github/ISSUE_TEMPLATE/bug_report.yml). Include the macOS version, the trackpad model, and logs.
- Translations. Strings live in [`scripts/locales.py`](scripts/locales.py). It regenerates `GUI/src/locales.json` and fails if the UI uses a string with no translation.
- Small, tested fixes. Say what you ran. `bash scripts/test.sh` does not move a physical trackpad; hardware behavior still needs a sentence about the machine you used.

Please do not send Bluetooth cache plists, pairing keys, or files from `~/Library/Application Support/TrackpadCompat/DevelopmentSigning`.

## Bug reports

The template asks for:

- Mac model and chip
- macOS version (Apple menu → About This Mac)
- Trackpad Anything version, and whether it was the release zip or a local build
- Trackpad model. The code only rewrites Apple's USB-C Magic Trackpad, USB product ID `0x0324`
- Bluetooth, USB, or both
- Logs: the message on the Bluetooth page after Enable or Restore, the **Device & Diagnostics** page, and `~/Library/Application Support/TrackpadCompat/helper-gui.log` if USB was involved

Feature ideas use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.yml).

## Build

Requirements: Xcode Command Line Tools, Homebrew `libusb` and `pkg-config`, Node.js 22.13 or newer. The release links libusb statically so users do not need Homebrew at runtime. Building does.

```sh
brew install libusb pkg-config
git clone https://github.com/souluk319/Trackpad-Anything.git
cd Trackpad-Anything/GUI && npm ci && cd ..

TC_SIGN=adhoc bash scripts/build-gui.sh   # build/Trackpad Anything.app
bash scripts/test.sh                      # gesture engine, settings, bt-spoof fixtures
```

`TC_SIGN=adhoc` matches the published zip: an ad-hoc signature, not notarized. For day-to-day work, `python3 scripts/setup-local-signing.py` creates a stable local identity so macOS keeps the Accessibility permission across rebuilds. Details: [docs/LOCAL-SIGNING.ko.md](docs/LOCAL-SIGNING.ko.md). Certificates stay under `~/Library/Application Support/TrackpadCompat/DevelopmentSigning` and are gitignored by not living in the repo. Do not commit them.

A release zip:

```sh
bash scripts/package-release.sh   # build/release/Trackpad-Anything-<version>-macOS-AppleSilicon.zip
```

The version string is `CFBundleShortVersionString` in `scripts/build-gui.sh`. Pushing a `v*` tag runs `.github/workflows/release.yml`, which rejects the tag if it does not match that string. Maintainer steps for the Homebrew tap are in [packaging/homebrew/PUBLISHING.md](packaging/homebrew/PUBLISHING.md).

## Tests and the tree

| Path | Role |
|---|---|
| `Sources/App` | Menu bar, shortcuts, WebKit UI, settings mirror |
| `Sources/Core` | USB gesture engine |
| `Sources/USBHelper` | Root USB helper (`usb-helper`, libusb) |
| `Sources/BluetoothSetup` | `bt-spoof`, Sonoma Bluetooth cache product-ID edit |
| `Sources/Command` | `space-command` CLI |
| `GUI/` | Settings window (React + Astryx) |
| `tests/` | Engine, settings, and `bt-spoof` fixture tests |
| `docs/TESTING.md` | What has been tried on hardware, and how to undo it |

`bash scripts/test.sh` is what CI runs, plus a release-zip build on macOS.

`experiments/` and several research notes are gitignored. Do not add a commit that depends on them.

`docs/demo.gif` is reserved for a screen recording. Do not commit a generated stand-in. The recording steps are in the HTML comment at the top of [README.md](README.md).

## Pull requests

- Describe the behavior change and how you checked it. If you could not run a trackpad, say so.
- Do not mark a gesture as hardware-verified in the README unless `docs/TESTING.md` (or a new row you add from a machine you used) records it.
- Keep new user-facing strings in `scripts/locales.py` so all four languages stay in sync.
- The GUI follows [GUI/AGENTS.md](GUI/AGENTS.md) when you change the settings window.
