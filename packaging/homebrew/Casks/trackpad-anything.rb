# Homebrew Cask for Trackpad Anything.
#
# Cask, not a formula: the published artifact is a menu-bar .app
# (Trackpad Anything.app), not a CLI, a kext, or a build-from-source tool.
# `usb-helper` is already statically linked, so a runtime Homebrew libusb
# dependency would be wrong.
#
# sha256 is the v1.1.0 GitHub release asset
# Trackpad-Anything-1.1.0-macOS-AppleSilicon.zip
# (digest verified against the downloaded zip, 2026-12-01).
# Do not invent a hash for a tag that has no asset yet. When you publish
# a newer zip, replace version and sha256 together. Steps:
# packaging/homebrew/PUBLISHING.md

cask "trackpad-anything" do
  version "1.1.0"
  sha256 "8d107472a8c8b3efa54befb465ff8e0ad963f574b33c8428e95ff1fbbb569008"

  url "https://github.com/souluk319/Trackpad-Anything/releases/download/v#{version}/Trackpad-Anything-#{version}-macOS-AppleSilicon.zip"
  name "Trackpad Anything"
  desc "USB-C Magic Trackpad on macOS Sonoma via the built-in driver"
  homepage "https://github.com/souluk319/Trackpad-Anything"

  livecheck do
    url :url
    strategy :github_latest
  end

  # The zip is the Apple Silicon build. Minimum system version in the app is 14.0.
  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "Trackpad Anything.app"

  # Release builds use this bundle id (scripts/build-gui.sh). It is not a
  # reversed-DNS id under the author's domain.
  uninstall quit: "org.trackpadcompat.gui.development"

  zap trash: [
    "~/Library/Application Support/TrackpadCompat",
    "~/Library/Preferences/org.trackpadcompat.gui.development.plist",
  ]

  caveats <<~EOS
    The app is ad-hoc signed and not notarized. Homebrew quarantines downloads
    unless you passed --no-quarantine. If macOS says the app is damaged:

      xattr -dr com.apple.quarantine "/Applications/Trackpad Anything.app"

    The v1.1.0 zip also contains AppleDouble (._*) files inside the bundle.
    If it still will not open:

      find "/Applications/Trackpad Anything.app" -name '._*' -delete

    Opening the app does not enable Bluetooth gestures. In the app, open
    Bluetooth and click Enable Bluetooth Gestures (administrator password).
    brew uninstall does not undo that product-ID change. Click Restore first.
    Accessibility permission is required for USB gestures and the keyboard shortcuts.
  EOS
end
