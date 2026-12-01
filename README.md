# Trackpad Anything

**Get a USB-C Magic Trackpad working on macOS Sonoma by handing it to the built-in Magic Trackpad 2 driver.**

[![macOS 14 Sonoma](https://img.shields.io/badge/macOS-14%20Sonoma-000?logo=apple&logoColor=white)](#supported-macos-and-hardware)
[![Release](https://img.shields.io/github/v/release/souluk319/Trackpad-Anything?color=E5493F&label=release)](https://github.com/souluk319/Trackpad-Anything/releases/latest)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-8F2721)](LICENSE)

**English** · [한국어](README.ko.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

> **Demo GIF:** not recorded yet. The picture below is a placeholder for `docs/demo.gif`. It will not load until that file is added. Do not replace it with a mock-up.

<!--
Demo GIF placeholder. docs/demo.gif is intentionally absent. Do not commit a fabricated GIF or screenshot.

Record it on a Mac that is running this app with the USB-C Magic Trackpad:

1. macOS screen recording: press Shift-Command-5 and choose Record Selected Portion, or open QuickTime Player and choose File, New Screen Recording.
2. Keep it to about 10 to 15 seconds. Show the menu-bar battery and one gesture this build actually performs (a four-finger desktop swipe, or Enable Bluetooth Gestures while the trackpad reconnects). Do not caption untested gestures.
3. Stop the recording. QuickTime writes a .mov, often on the Desktop. Trim with Edit, Trim if you need to.
4. From the repository root, install ffmpeg and gifski with Homebrew and run the conversion in the shell block under this comment.
5. If the GIF is larger than about 2 MB, lower the frame rate or the width and convert again.
6. Commit docs/demo.gif. The image link under this comment already points at that path.
-->

```sh
brew install ffmpeg gifski
ffmpeg -i recording.mov -vf "fps=12,scale=960:-1:flags=lanczos" -f yuv4mpegpipe - | gifski --quality 80 -o docs/demo.gif -
```

![Demo placeholder. File docs/demo.gif has not been recorded yet.](docs/demo.gif)

<img src="docs/images/menu-bar.png" width="420" alt="Menu bar: Trackpad Anything mascot and battery percentage">

## Who it's for

macOS 14 has no Bluetooth driver for the USB-C Magic Trackpad (USB product ID `0x0324`), so the Mac treats it as a plain mouse. This app is for people who need that trackpad on Sonoma anyway. The author stays on Sonoma because music plugins are not ready for a newer macOS.

It is not a driver for other trackpad brands, and it is not required on a macOS release where Apple already supports this model. The project's own note is that Apple's support starts in macOS 15.1. The app does not refuse to launch on later systems; its minimum system version is 14.0.

## Supported macOS and hardware

What the code and the recorded hardware check actually cover:

| | |
|---|---|
| macOS | Built with deployment target **14.0** (`MACOSX_DEPLOYMENT_TARGET`, `LSMinimumSystemVersion`). The Bluetooth cache edit is written for the **Sonoma** layout and stops without writing if that layout does not match. Recorded hardware check: **14.7.2** only. Other 14.x versions are not recorded. |
| Mac | The published zip is **Apple Silicon**. CI builds it on a `macos-15` runner. An Intel binary is not shipped, and an Intel Mac has not been recorded in the hardware matrix. |
| Trackpad | Apple USB vendor `0x05ac`, product **`0x0324`** (USB-C Magic Trackpad). Over Bluetooth the app rewrites that one record so macOS sees product **`0x0265`** (Lightning Magic Trackpad 2) and loads the built-in driver. The tool runs only when the cache contains **exactly one** record whose name contains "trackpad". A second trackpad makes it stop. |
| What it does not do | No kernel extension. It does not turn off SIP, edit firmware, or change pairing keys. |

Full matrix and recovery: [docs/TESTING.md](docs/TESTING.md).

## Install

The release is an ad-hoc signed app (`codesign --sign -`), not an Apple-notarized download. Current release: [v1.1.0](https://github.com/souluk319/Trackpad-Anything/releases/tag/v1.1.0).

### Download the zip

1. Download `Trackpad-Anything-1.1.0-macOS-AppleSilicon.zip` from [Releases](https://github.com/souluk319/Trackpad-Anything/releases/latest) and unzip it.
2. Move **Trackpad Anything.app** to **Applications**.
3. Clear the download quarantine flag, then open the app:

   ```sh
   xattr -dr com.apple.quarantine "/Applications/Trackpad Anything.app"
   open "/Applications/Trackpad Anything.app"
   ```

4. If Gatekeeper still asks, right-click the app and choose **Open**. Allow **Accessibility** when macOS asks. USB gestures and the keyboard shortcuts need it. Bluetooth gestures, once enabled, come from Apple's driver and do not.

If macOS says the app is damaged, use [Troubleshooting](#troubleshooting).

### Homebrew

This is a menu-bar **.app**, so the Homebrew package is a [cask](packaging/homebrew/Casks/trackpad-anything.rb), not a formula. The cask installs the signed zip from the GitHub release above (sha256 checked against that asset). `brew install` does not click through Bluetooth setup for you.

The cask works after the maintainer publishes the tap repository `souluk319/homebrew-tap`. Until that repository exists, use the zip. Publishing steps: [packaging/homebrew/PUBLISHING.md](packaging/homebrew/PUBLISHING.md).

```sh
brew tap souluk319/tap
brew install --cask --no-quarantine souluk319/tap/trackpad-anything
```

`--no-quarantine` avoids the "damaged app" dialog on this ad-hoc signed build. Without that flag, run the `xattr` command from the zip steps after install.

## Usage

### Bluetooth (the built-in driver)

1. Pair the trackpad in System Settings as usual.
2. Open Trackpad Anything and choose **Bluetooth** in the sidebar.
3. Click **Enable Bluetooth Gestures** and enter your administrator password.

Bluetooth drops for a few seconds (keyboards, mice, and headphones included) while `bluetoothd` restarts. The trackpad then stays on macOS's Magic Trackpad 2 driver across reboots, including while this app is quit. **Restore** on the same page puts the product ID back.

Charging the trackpad from this Mac's USB-C port re-pairs it and undoes the change. Charge from a wall adapter, or click **Enable** again afterwards.

### USB

Plug in the cable and leave the app running in the menu bar. The first time, macOS asks for an administrator password so `usb-helper` can claim the trackpad's USB interface. Pointer, scroll, and gesture settings for that path are in the app. Quitting the app gives the interface back to macOS.

On Bluetooth, those in-app sliders apply to the USB engine only, unless you turn on **Settings Mirror**. It is off by default. It writes this app's pointer, scroll, and gesture values into macOS trackpad preferences, which are shared with a built-in MacBook trackpad. The app backs up the previous values the first time.

### Keyboard shortcuts

| Shortcut | Action |
|---|---|
| Control + Option + Command + Left | Previous desktop or full-screen app on this Mac |
| Control + Option + Command + Right | Next desktop or full-screen app on this Mac |

They are on by default, need Accessibility, and are consumed so a full-screen remote desktop does not also receive them. Toggle them under **Shortcuts**.

```sh
"/Applications/Trackpad Anything.app/Contents/Resources/space-command" left   # or: right
```

### What was checked on hardware

On an M1 Pro MacBook Pro running macOS 14.7.2, [docs/TESTING.md](docs/TESTING.md) records: Bluetooth enable, gestures still working after quit and reboot, a cable re-pair undoing the change, USB pointer, two-finger scroll, Spaces and Mission Control, and the keyboard shortcuts. Other Macs and other 14.x versions are not recorded.

The USB engine also contains controls for more gestures (pinch zoom, App Exposé, Launchpad, Show Desktop, and others in `Sources/Core/Options.def`). [GUI/src/features.ts](GUI/src/features.ts) marks several of those as still needing a hardware check, or not finished (Force Click and haptics have no working switch). On Bluetooth, gestures after **Enable** are Apple's driver, not this engine.

<img src="docs/images/en/bluetooth.png" width="720" alt="Bluetooth page: gestures active through macOS's own driver">

## Uninstall

Deleting the app does **not** undo the Bluetooth product-ID change, and it does not put macOS trackpad preferences back.

1. If Settings Mirror is on, click **Restore macOS Settings** on the Bluetooth page.
2. On that same page, click **Restore** and allow the administrator password. The trackpad is a plain Bluetooth mouse again. (If the app is already gone, plug the trackpad into this Mac once so it re-pairs, or forget it in Bluetooth settings and pair it again. Last-resort cache recovery is in [docs/TESTING.md](docs/TESTING.md).)
3. On **Device & Diagnostics**, turn off **Open at login**.
4. Quit Trackpad Anything.
5. Delete `/Applications/Trackpad Anything.app`, or, after the tap is published:

   ```sh
   brew uninstall --cask souluk319/tap/trackpad-anything
   ```

`brew uninstall --zap` also removes this app's own files under `~/Library/Application Support/TrackpadCompat` (settings, USB helper log, settings-mirror backup) and `~/Library/Preferences/org.trackpadcompat.gui.development.plist`. It does not delete the Bluetooth cache or the root-only backup next to it.

## Troubleshooting

**"Trackpad Anything is damaged and can't be opened."** The release is ad-hoc signed, and a quarantined download is what triggers that dialog. Right-click → Open does not clear it. Run:

```sh
xattr -dr com.apple.quarantine "/Applications/Trackpad Anything.app"
```

The **v1.1.0** zip also contains AppleDouble files (`._*`) inside the bundle, added by `ditto` after the app was signed. Unzip tools other than Archive Utility can leave those files in place, and an extra file in the bundle fails the signature check. If it still will not open:

```sh
find "/Applications/Trackpad Anything.app" -name '._*' -delete
xattr -dr com.apple.quarantine "/Applications/Trackpad Anything.app"
```

Later release zips are built with resource forks excluded. The 1.1.0 asset on GitHub is unchanged.

**Enable says the cache layout was unexpected.** `bt-spoof` writes nothing, not even the backup. The Sonoma layout this build knows is documented in [Sources/BluetoothSetup/main.m](Sources/BluetoothSetup/main.m). Open an issue and include the macOS version. Do not paste `com.apple.MobileBluetooth.devices.plist`; it holds pairing keys.

**Enable says it could not find the trackpad, or found more than one.** Pair exactly one device whose Bluetooth name contains "trackpad", then try again. Two Magic Trackpads are refused on purpose.

**Gestures died after a macOS update, or after charging from this Mac.** Click **Enable Bluetooth Gestures** again. A minor update can rewrite the cache. A layout change makes the tool stop instead of writing.

**System Information still shows product ID 0x0324.** Expected. That field is not what selects the driver.

**USB pointer or shortcuts do nothing.** Allow Trackpad Anything under System Settings → Privacy & Security → Accessibility. The USB helper log is `~/Library/Application Support/TrackpadCompat/helper-gui.log`.

**Every Bluetooth device disconnects for a few seconds.** Expected. Apply and Restore restart `bluetoothd`.

**Administrator password prompt.** Only for `bt-spoof` (the Bluetooth cache) and `usb-helper` (the USB interface). Both binaries are inside the app bundle.

## FAQ

**Why not upgrade macOS?** If you can, you do not need the Bluetooth workaround. This project is for a Mac that stays on Sonoma.

**Does it survive a reboot?** Yes. The cache edit is what matters, not whether the app is running. See the update note above.

**Intel Macs?** Not in the published zip. The bundled `usb-helper` is linked against the arm64 libusb used on the build machine. Building from source on Intel is not a tested configuration.

**Where are the other READMEs?** [한국어](README.ko.md), [日本語](README.ja.md), and [简体中文](README.zh-CN.md) are translations of the product story. Homebrew, uninstall, and this troubleshooting section are maintained here.

## How it works

Over Bluetooth, the USB-C trackpad speaks the same protocol as the Lightning Magic Trackpad 2. Sonoma already ships that driver. The cache still names the USB-C model, so the driver does not claim it, and the touch reports never reach an app.

`bt-spoof` (run as root from the Bluetooth page) edits one record in `/Library/Bluetooth/Library/Preferences/com.apple.MobileBluetooth.devices.plist`: `HIDProductID`, `DeviceIdProduct` when it matches, and the product-ID field inside `SdpCache`, from `0x0324` to `0x0265`. It checks the layout first, writes a root-only backup (`….tc-before-pid-spoof`, mode `0600`) once, replaces the cache, then restarts `bluetoothd`. If the check fails, it does not write.

Over USB, `usb-helper` (libusb, statically linked, root) detaches the kernel driver on interface 1 of device `05ac:0324`, switches the device to multitouch mode, and streams frames to the in-app gesture engine. The engine posts ordinary macOS pointer, scroll, and Dock events. On quit it attaches the kernel driver again.

The longer Bluetooth investigation (Korean) is [docs/BLUETOOTH-INVESTIGATION.ko.md](docs/BLUETOOTH-INVESTIGATION.ko.md).

```mermaid
flowchart LR
  A["USB-C trackpad, PID 0x0324"] -->|"Bluetooth cache PID to 0x0265"| B["macOS Magic Trackpad 2 driver"]
  A -->|"usb-helper, while the app runs"| C["In-app gesture engine"]
```

## Contributing

Hardware reports from other Apple Silicon Macs on macOS 14 are the most useful contribution. Bug reports need the macOS version, the trackpad model, and logs. See [CONTRIBUTING.md](CONTRIBUTING.md) for the build, tests, and pull-request notes.

Issue templates: [bug report](.github/ISSUE_TEMPLATE/bug_report.yml) and [feature request](.github/ISSUE_TEMPLATE/feature_request.yml).

## Credits and license

[GPL-3.0](LICENSE) © 2026 KUGNUS LAB.

- Bluetooth product-ID idea: [GianMarioBen/MagicTrackPadCatalina](https://github.com/GianMarioBen/MagicTrackPadCatalina/pull/1) (Catalina). This repository is a separate implementation for the Sonoma cache.
- Protocol references: Linux [`hid-magicmouse`](https://github.com/torvalds/linux/blob/master/drivers/hid/hid-magicmouse.c), [MagicTrackpad2ForWindows](https://github.com/vitoplantamura/MagicTrackpad2ForWindows), [mr-cal/Linux-Magic-Trackpad-2-USB-C-Driver](https://github.com/mr-cal/Linux-Magic-Trackpad-2-USB-C-Driver).
- Dock notifications: [LinearMouse DockKit](https://github.com/linearmouse/linearmouse) (MIT).
- UI: [Astryx](https://www.npmjs.com/package/@astryxdesign/core) (MIT), [Heroicons](https://heroicons.com) (MIT). USB: [libusb](https://libusb.info) (LGPL-2.1, statically linked). Notices: [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

Not affiliated with or endorsed by Apple Inc. Magic Trackpad, macOS, and Mac are trademarks of Apple Inc.
