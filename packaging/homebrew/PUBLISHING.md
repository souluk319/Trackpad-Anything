# Publishing the Homebrew cask

Trackpad Anything ships as **Trackpad Anything.app**, so the package is a Homebrew **cask**. The cask in this repository is the file to copy. `brew tap` does not read it from here. It reads `souluk319/homebrew-tap` on GitHub, which this repository does not create.

The cask URL and sha256 already point at the existing release asset:

`https://github.com/souluk319/Trackpad-Anything/releases/download/v1.1.0/Trackpad-Anything-1.1.0-macOS-AppleSilicon.zip`

sha256 `8d107472a8c8b3efa54befb465ff8e0ad963f574b33c8428e95ff1fbbb569008`

You do not need a new tag for the first tap publish. You do need to create the tap repository yourself (a personal tap cannot be opened from this pull request).

## 1. Create the tap repository

1. On GitHub, create a **public** repository named exactly `homebrew-tap` under the account `souluk319`.
   `brew tap souluk319/tap` clones `https://github.com/souluk319/homebrew-tap`.
2. Leave it empty, or add a README. Do not put the app's source in the tap.
3. This pull request does not choose a license for that new repository. The app stays GPL-3.0 in `Trackpad-Anything`. People often put tap repositories under a permissive license because they only hold the cask text. That choice is yours.

## 2. Put the cask in the tap

On your Mac, from a checkout of this repository (branch that contains `packaging/homebrew/Casks/trackpad-anything.rb`):

```sh
git clone https://github.com/souluk319/homebrew-tap.git
mkdir -p homebrew-tap/Casks
cp packaging/homebrew/Casks/trackpad-anything.rb homebrew-tap/Casks/trackpad-anything.rb
cd homebrew-tap
git add Casks/trackpad-anything.rb
git commit -m "Add the Trackpad Anything cask"
git push origin main
```

The directory name `Casks` is required. Homebrew will not find the file at the repository root.

## 3. Install from the tap

```sh
brew tap souluk319/tap
brew install --cask --no-quarantine souluk319/tap/trackpad-anything
```

Then open **Trackpad Anything**, allow Accessibility if you want USB gestures or the keyboard shortcuts, and on the Bluetooth page click **Enable Bluetooth Gestures**.

Check that Homebrew is actually serving your file:

```sh
brew info --cask souluk319/tap/trackpad-anything
brew audit --cask --online souluk319/tap/trackpad-anything
```

`brew audit` downloads the zip and checks the sha256. Warnings about a missing appcast or a non-standard homepage are expected for a personal tap. A sha256 mismatch is not.

Uninstall, after **Restore** inside the app:

```sh
brew uninstall --cask souluk319/tap/trackpad-anything
```

## 4. Cut a later release, then update the sha256

Version strings live in `scripts/build-gui.sh` (`CFBundleShortVersionString` and `CFBundleVersion`). They are still edited by hand. The tag must be `v` plus that exact string, for example `v1.2.0`.

1. Change both version strings in `scripts/build-gui.sh` to the new number. Commit and push to `main`.
2. Tag that commit and push the tag:

   ```sh
   git tag v1.2.0
   git push origin v1.2.0
   ```

3. The **Release** workflow (`.github/workflows/release.yml`) runs on the tag. It fails if the tag does not match `CFBundleShortVersionString`. On success it builds `Trackpad-Anything-<version>-macOS-AppleSilicon.zip` on a `macos-15` runner and attaches the zip and a `.sha256` file to the GitHub release. Edit the generated release notes if you want a changelog.
4. The sha256 Homebrew needs is the hash **of the zip**, which is the first field of the `.sha256` asset. Confirm it locally if you want:

   ```sh
   curl -fsSL -o Trackpad-Anything-1.2.0-macOS-AppleSilicon.zip \
     -L "https://github.com/souluk319/Trackpad-Anything/releases/download/v1.2.0/Trackpad-Anything-1.2.0-macOS-AppleSilicon.zip"
   shasum -a 256 Trackpad-Anything-1.2.0-macOS-AppleSilicon.zip
   ```

5. Put that version and sha256 into `packaging/homebrew/Casks/trackpad-anything.rb` in this repository, and into `Casks/trackpad-anything.rb` in `homebrew-tap`. Commit and push **both**. Until the tap commit is pushed, `brew upgrade` will keep installing the previous zip.

Re-running the workflow uploads a new zip (`gh release upload --clobber`) and the sha256 changes. Update the cask again after a re-run. Do not reuse the v1.1.0 hash for a new file.

There is no separate source tarball for the cask. Homebrew downloads the app zip, not the GitHub auto-generated source archive.
