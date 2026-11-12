# Freetz-NG for macOS

```
 _____              _            _   _  ____
|  ___| __ ___  ___| |_ ____    | \ | |/ ___|
| |_ | '__/ _ \/ _ \ __|_  /____|  \| | |  _
|  _|| | |  __/  __/ |_ / /_____| |\  | |_| |
|_|  |_|  \___|\___|\__/___|    |_| \_|\____|

```

This repository is a port of [Freetz-NG](https://github.com/Freetz-NG/freetz-ng) that builds natively on macOS, without a Linux VM or container.
Freetz-NG lets you build a modified FRITZ!OS firmware image for your FRITZ!Box with additional packages, such as a DNS ad filter, an SSH server or a web interface for managing them.
Everything that works in Freetz-NG on Linux is still there; this port adds macOS host support on top of it.
Changes from upstream Freetz-NG are merged into this repository from time to time.

All credit for Freetz-NG goes to its upstream authors and contributors.

## What you can do

  * Choose your FRITZ!Box model, FRITZ!OS version and extra packages with `make menuconfig` and build a firmware image with `make`, all on a Mac.
  * Install the image on the box from the Mac with `tools/push_firmware`, the first time through the bootloader (EVA), later as a normal update.
  * Turn a FRITZ!Box 7530 into a network-wide ad and tracking filter with the Dnsmasq and Addhole packages.
    The menuconfig option "Preset ad filter (7530 guide)" ships all settings of the guide in the image, with the HaGeZi Multi PRO blocklist.
    Blocking a domain also blocks all names below it, and exceptions survive reboots and list updates.

## Limitations

Please read these before flashing anything.

  * The only tested setup is an Intel (x86_64) Mac with macOS 26 and Homebrew in `/usr/local`, building for a FRITZ!Box 7530 (not the 7530 AX) with FRITZ!OS 8.25.
  * Installing the image and the ad filter were verified against a simulation of the 7530 (its bootloader and AVM's own FRITZ!OS 8.25 services), not on a real box.
    The macOS guide lists exactly what has not been tested on real hardware.
  * Other FRITZ!Box models and FRITZ!OS versions are untested on macOS.
  * Apple Silicon Macs are untested; older gcc versions do not support macOS on arm64 as a host.
  * Only gcc 8.4 (kernel) and gcc 13.4 with uClibc-ng 1.0.59 (target) are tested on macOS; the clang libc++ fixes exist only for gcc 8.3, 8.4, 9.3 and 9.4.
  * The precompiled Linux toolchains and host-tools cannot be used, so the first build takes considerably longer than on Linux.
  * `pseudo` is not supported as a `fakeroot` alternative on macOS.
  * Glibc locale data is generated only for the separate uClibc-ng, not for the older uClibc versions.
  * `tools/recover-eva` (`make recover`) only supports older boxes with NOR flash; AVM's recovery tool for the 7530 runs only on Windows.
  * Flashing a modified firmware is at your own risk.
  * GitHub Actions is disabled in this repository, because several upstream build workflows run in every repository except the upstream one; builds and checks for this port run locally on a Mac.
    If you make your own standalone copy (not a GitHub fork), disable Actions there too, or those workflows will start automatically on your Actions minutes and most likely fail.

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
   For FRITZ!OS 8.25 keep "Sign image" enabled and keep `~/.freetz-signature/` and its password, otherwise AVM's web interface will not accept later updates.
5. Install it on the box.
   The first installation goes through the bootloader over a LAN cable:
   ```
   make tools-push_firmware
   tools/push_firmware images/latest.image
   ```
   See [FRITZ!Box 7530 with FRITZ!OS 8.25 from the Mac](docs/prerequisites/README.md#fritzbox-7530-mit-fritzos-825-vom-mac-aus) (German) for the network settings, the power cycle and what to do if something goes wrong.
6. Afterwards the Freetz web interface is at [port 81](http://fritz.box:81/) of the box (`admin`/`freetz`), and shell/SSH access uses `root`/`freetz` by default.

For the ad filter, follow [ad filter for the whole home network on the 7530](docs/prerequisites/README.md#werbefilter-f%C3%BCr-das-ganze-heimnetz-auf-der-7530) (German).

### Keeping it up to date

  * To get the latest changes of this repository, run `git pull` and build again with `make`.
  * To update the box, upload the new image in AVM's web interface under "System > Update > FRITZ!OS-Datei" (it must be signed with the same key), in the Freetz web interface under "System > Firmware-Update", or run `tools/push_firmware` again.

## Upstream documentation

Everything that is not specific to macOS, such as the available packages, supported boxes and how Freetz works, is documented by upstream at [freetz-ng.github.io](https://freetz-ng.github.io/) (also in [docs/](docs/README.md)).
For building on Linux, see the [upstream repository](https://github.com/Freetz-NG/freetz-ng).

## License

Freetz-NG is licensed under the GNU General Public License version 2, see [COPYING](COPYING).
