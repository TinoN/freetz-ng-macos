# Freetz-NG for macOS

This repository is a port of [Freetz-NG](https://github.com/Freetz-NG/freetz-ng) that builds natively on macOS, without a Linux VM or container.
Freetz-NG lets you build a modified FRITZ!OS firmware image for your FRITZ!Box with additional packages, such as a DNS ad filter, an SSH server or a web interface for managing them.
Everything that works in Freetz-NG on Linux is still there, and upstream changes are merged in from time to time.

All credit for Freetz-NG goes to its upstream authors and contributors.

## What you can do

  * Choose your FRITZ!Box model, FRITZ!OS version and extra packages with `make menuconfig` and build a firmware image with `make`, all on a Mac.
  * Install the image on the box from the Mac with `tools/push_firmware`, the first time through the bootloader (EVA), later as a normal update.
  * Turn a FRITZ!Box 7530 into a network-wide ad and tracking filter with the Dnsmasq and Addhole packages.
    The menuconfig option "Preset ad filter (7530 guide)" ships all settings of the guide in the image, with the HaGeZi Multi PRO blocklist.
    Blocking a domain also blocks all names below it, and exceptions survive reboots and list updates.

## Limitations

Please read these before flashing anything.

  * **Nothing here has been tested on a real FRITZ!Box yet.**
    Installing the image and the ad filter were verified against a simulation of the 7530 (its bootloader and AVM's own FRITZ!OS 8.25 services), not on a real box.
    The 7530 target is now FRITZ!OS 8.26: its image built on an Apple Silicon Mac was checked in a simulation of the 7530 (ad filter, new login, CSRF protection), but installing it with `push_firmware` has not been tested with 8.26 yet.
    The macOS guide lists exactly what has not been tested on real hardware.
  * Tested setups, both building for a FRITZ!Box 7530 (not the 7530 AX):
    an Apple Silicon (arm64) Mac with macOS 27 and Homebrew in `/opt/homebrew`, which built the host tools, both toolchains and the image with FRITZ!OS 8.26 natively (without Rosetta),
    and earlier an Intel (x86_64) Mac with macOS 26 and Homebrew in `/usr/local` with FRITZ!OS 8.25.
  * Other FRITZ!Box models and FRITZ!OS versions are untested on macOS.
  * On Apple Silicon, gcc versions before 13 do not support macOS on arm64 as a host; for gcc 8.4 (kernel toolchain of the 7530) this support is backported.
  * Only certain toolchain versions are tested on macOS; the [macOS guide](docs/prerequisites/README.md#macos) lists them.
  * The precompiled Linux toolchains and host-tools cannot be used, so the first build takes considerably longer than on Linux.
  * `tools/recover-eva` (`make recover`) only supports older boxes with NOR flash; AVM's recovery tool for the 7530 runs only on Windows.
  * Flashing a modified firmware is at your own risk.
  * GitHub Actions is disabled here, since upstream build workflows would run in any copy and fail; disable it in your own standalone copy (not a GitHub fork) too.
  * This port is synced with upstream Freetz-NG about once a month, and sooner for security fixes.
    For the latest upstream changes, use Freetz-NG directly.

## How to use

The detailed macOS guide is part of the [prerequisites](docs/prerequisites/README.md#macos) page and is written in German.
The steps in short:

1. Install the Xcode Command Line Tools and [Homebrew](https://brew.sh).
2. Create a case-sensitive APFS volume, because the kernel sources need one (`make` stops with a hint on a case-insensitive volume), and clone this repository into it:
   ```
   hdiutil create -size 100g -type SPARSEBUNDLE -fs "Case-sensitive APFS" -volname Freetz ~/freetz.sparsebundle
   mkdir -p ~/freetz && hdiutil attach -nobrowse -mountpoint ~/freetz ~/freetz.sparsebundle
   git clone https://github.com/TinoN/freetz-ng-macos.git ~/freetz/freetz-ng
   ```
   After a restart of the Mac, attach the image again with `hdiutil attach`.
3. Install the required Homebrew packages:
   ```
   cd ~/freetz/freetz-ng
   tools/prerequisites install
   ```
4. Select your box, FRITZ!OS version and packages, then build:
   ```
   make menuconfig
   make
   ```
   The image lands in `images/`, and `images/latest.image` points to the newest one.
   For FRITZ!OS 8.26 keep "Sign image" enabled and keep `~/.freetz-signature/` and its password, otherwise AVM's web interface will not accept later updates.
   Before the first build, replace the default signing password `freetz` with your own under "Firmware packaging (fwmod) options" (visible at "Level of user competence" "Expert"), since anyone with the key and its password can build images the box accepts.
   Keep `~/.freetz-signature/` private and back it up outside shared or cloud-synced folders.
5. Install it on the box.
   The first installation goes through the bootloader over a LAN cable:
   ```
   make tools-push_firmware
   tools/push_firmware images/latest.image
   ```
   See [FRITZ!Box 7530 with FRITZ!OS 8.26 from the Mac](docs/prerequisites/README.md#fritzbox-7530-mit-fritzos-826-vom-mac-aus) (German) for the network settings, the power cycle and what to do if something goes wrong.
6. Change both default passwords now, before anything else.
   The Freetz web interface at [port 81](http://fritz.box:81/) of the box asks only for a password, without a user name.
   Its default is the AVM device password printed on the label of the 7530; on boxes without a device password it is `freetz`, and the web interface then asks for a new password right after login.
   The shell (console and SSH) accepts `root`/`freetz`, which is public, so any device in the home network could use it to take over the box.
   Log in to the web interface with the device password and change it under "Freetz" > "Weboberfläche" > "Passwort".
   Then enter this under "System" > "Rudi-Shell", with a second password of your own instead of `NewPassword`, and click "Skript ausführen":
   ```
   (echo 'NewPassword'; sleep 1; echo 'NewPassword') | passwd
   modusers save
   modsave flash
   ```
   The guide linked above describes these steps in German.

For the ad filter, follow [ad filter for the whole home network on the 7530](docs/prerequisites/README.md#werbefilter-f%C3%BCr-das-ganze-heimnetz-auf-der-7530) (German).

### Keeping it up to date

  * To get the latest changes of this repository, run `git pull` and build again with `make`.
  * To update the box, upload the new image in AVM's web interface under "System > Update > FRITZ!OS-Datei" (it must be signed with the same key), in the Freetz web interface under "System > Firmware-Update", or run `tools/push_firmware` again.
  * After updating a box from an older Freetz build, the Freetz web interface asks only for a password, without a user name.
    The old `admin` password no longer works; log in with the AVM device password from the label of the 7530 and set your own password again under "Freetz" > "Weboberfläche" > "Passwort".
    Alternatively, on the same page under "Authentifizierung" > "Anmeldeverfahren", choose "Alter Login: HTTP Basic Auth" to keep the old user and password.

## Upstream documentation

Everything that is not specific to macOS, such as the available packages, supported boxes and how Freetz works, is documented by upstream at [freetz-ng.github.io](https://freetz-ng.github.io/) (also in [docs/](docs/README.md)).
For building on Linux, see the [upstream repository](https://github.com/Freetz-NG/freetz-ng).

## License

Freetz-NG is licensed under the GNU General Public License version 2, see [COPYING](COPYING).

🤖 Built with the friendly help of Claude, Anthropic's AI.
