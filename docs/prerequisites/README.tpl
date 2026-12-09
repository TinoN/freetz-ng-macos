# Installation der benötigten Pakete

Es gibt folgende Möglichkeiten die benötigten Pakete (prerequisites) zu installieren:

  - Mit dem Befehl `tools/prerequisites` können die Pakete automatisch installiert werden.
  - Den Code auf dieser Seite per Copy and Paste auf der Konsole auszuführen, zB in PuTTY per Rechtsclick.

### Getestete Distributionen
  - [Fedora](#fedora)
  - [Debian](#debian)
  - [Devuan](#devuan)
  - [LMDE](#lmde)
  - [Ubuntu](#ubuntu)
  - [Mint](#mint)
  - [Kali](#kali)
  - [Arch](#arch)
  - [macOS](#macos) (kein Linux, aber ebenfalls getestet)
  - sonst keine

### Problematische Distributionen
  - Alle AArch64/ARM64 (yf-akcarea-host bitness)
  - Gentoo
  - NixOS
  - Ubuntu 25.10+26.04 (uutils-coreutils clone)
  - WSL/WSL2

### Alle anderen Distributionen
... sind ungetestet und können funktionieren oder auch nicht. Dies hängt stark von den Fähigkeiten des Bedieners ab.

### Distribution ermitteln
Wenn man vergessen hat welche Linux Version installiert ist kann dies so prüfen:

  - Linux Distribution:
```
$ hostnamectl status
  Operating System: Fedora 33 (Thirty Three)
    Kernel: Linux 5.10.15-200.fc33.x86_64
```

  - Ubuntu/Debian Version:
```
$ lsb_release -d
Description:    Ubuntu 14.04.6 LTS
```

  - Maschinen Typ: `i686` bei 32-Bit x86 und `x86_64` bei 64-Bit x86:
```
$ uname -m
aarch64
```

### Fedora

  - System aktualisieren:
```
sudo dnf -y update && sudo systemctl daemon-reload
```

  - Fedora 45 64-Bit:
```
sudo dnf -y install %%Fedora-45%%
```

  - Fedora 42/43/44 64-Bit:
```
sudo dnf -y install %%Fedora-42%%
```

  - Fedora 41 64-Bit:
```
sudo dnf -y install %%Fedora-41%%
```

  - Fedora 40 64-Bit:
```
sudo dnf -y install %%Fedora-40%%
```

  - Fedora 37/38/39 64-Bit:
```
sudo dnf -y install %%Fedora-37%%
```

  - Fedora 36 64-Bit:
```
sudo dnf -y install %%Fedora-36%%
```

  - Fedora 35 64-Bit:
```
sudo dnf -y install %%Fedora-35%%
```

  - Fedora 33/34 64-Bit:
```
sudo dnf -y install %%Fedora-33%%
```

  - Falls auf dem folgenden System ein 64-Bit Linux installiert ist wird zusätzlich benötigt:
```
sudo yum -y install ncurses-devel.i686 glibc-devel.i686 libgcc.i686
```

  - Fedora ~20 32-Bit:
```
sudo yum -y install %%Fedora-20%%
```

### Debian

  - System aktualisieren:
```
sudo apt -y update
sudo apt -y upgrade
sudo apt -y dist-upgrade
```

  - Debian 13/14 64-Bit:
```
sudo apt -y install %%Debian-13%%
```

  - Debian 12 64-Bit:
```
sudo apt -y install %%Debian-12%%
```

  - Debian 11 64-Bit:
```
sudo apt -y install %%Debian-11%%
```


### Devuan
Devuan wurde schon erfolgreich zum Bauen benutzt. Einfach die Pakete installieren, die für Debian vorgeschlagen werden.


### LMDE
LMDE (Linux Mint Debian Edition) wurde schon erfolgreich zum Bauen benutzt. Einfach die Pakete installieren, die für Debian vorgeschlagen werden.


### Ubuntu

  - Deutsche Tastaturbelegung:<br>
Siehe [ubuntu.com: LocaleConf](https://help.ubuntu.com/community/LocaleConf)
```
sudo apt-get -y install console-data && sudo locale-gen de_DE && sudo dpkg-reconfigure console-data && exit
```

  - 32-Bit (Multiarch) aktivieren:<br>
Siehe [debian.org: Multiarch HOWTO](https://wiki.debian.org/Multiarch/HOWTO) und [heise.de: Pakete für mehrere CPU-Architekturen in Linux installieren](http://heise.de/-2056403)
```
# dpkg --print-foreign-architectures
sudo dpkg --add-architecture i386
sudo apt-get -y update
```

  - System aktualisieren:
```
sudo apt-get -y update
sudo apt-get -y upgrade
sudo apt-get -y dist-upgrade
```

  - uutil-Coreutils Problem ab Ubuntu 25.10:<br>
Canonical Ltd. hat die GNU-Coreutils (GPL) durch uutil-Coreutils (MIT+Rust+Code-of-Conduct) ersetzt, was viele Probleme, unter anderem mit `pseudo-host` verursacht.
Siehe [Carefully But Purposefully Oxidising Ubuntu](https://discourse.ubuntu.com/t/carefully-but-purposefully-oxidising-ubuntu/56995) und
[Der Wechsel von Ubuntu 25.10 zu Rust Coreutils verursacht bei einigen ausführbaren Dateien erhebliche Probleme](https://www.reddit.com/r/linux/comments/1nr1bas/ubuntu_2510s_move_to_rust_coreutils_is_causing/?tl=de).<br>
Die Fehlermeldung lautet `couldn't allocate absolute path for 'null'`.<br>
Grundsätzlich ist von uutil-Coreutils abzuraten da diese unausgereift und vielfältige [Fehler in allen möglichen tools](https://freetz-ng.github.io/freetz-ng/NEWS/#2025-11-21) wie date, cp, mv, base64, du, sort, tail, ls, md5sum, dd, sudo usw usf aso aufweisen.<br>
Workaround: Deinstallation von uutil-Coreutils und gleichzeitige Installation von GNU-Coreutils mittels
```
sudo apt-get remove --allow-remove-essential coreutils-from-uutils
```

  - Ubuntu 23/24/25/26 64-Bit:
```
sudo apt-get -y install %%Ubuntu-23%%
```

  - Ubuntu 22 64-Bit:
```
sudo apt-get -y install %%Ubuntu-22%%
```

  - Ubuntu 20/21 64-Bit:
```
sudo apt-get -y install %%Ubuntu-20%%
# sqlite-32bit lässt sich mit apt nicht installieren, aber mit apt-get schon. Siehe auch:
# https://developpaper.com/ubuntu-solves-the-problem-of-libsqlite3-0-dependency-recommended/
sudo apt -y install libzstd-dev:i386 sqlite3:i386
```

  - Ubuntu 18/19 64-Bit:
```
sudo apt-get -y install %%Ubuntu-18%%
```

  - Ubuntu 15/16/17 64-Bit:
```
sudo apt-get -y install %%Ubuntu-15%%
```

  - Ubuntu 14 64-Bit:
```
sudo apt-get -y install %%Ubuntu-14%%
```
Zusätzlich muss manuell installiert werden:
```
cmake min v3.4.3  https://ftp.osuosl.org/pub/blfs/conglomeration/cmake/cmake-3.4.3.tar.gz
cpio min v2.12    https://ftp.gnu.org/gnu/cpio/cpio-2.12.tar.bz2
make min v3.82    https://ftp.gnu.org/gnu/make/make-3.82.tar.bz2
libzstd min v0    https://github.com/facebook/zstd/releases/download/v1.4.9/zstd-1.4.9.tar.gz
```
Und ausserdem falls ccache gebaut werden soll:
```
cmake min v3.10   https://ftp.osuosl.org/pub/blfs/conglomeration/cmake/cmake-3.10.3.tar.gz
gmp min v4.2      https://ftp.gnu.org/gnu/gmp/gmp-4.2.4.tar.bz2
mpfr min v2.4     https://ftp.gnu.org/gnu/mpfr/mpfr-2.4.2.tar.xz
mpc min v0.8      https://gcc.gnu.org/pub/gcc/infrastructure/mpc-0.8.1.tar.gz
gcc min v6        https://ftp.gnu.org/gnu/gcc/gcc-6.5.0/gcc-6.5.0.tar.xz
# export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:/usr/local/lib:/usr/local/lib64:/usr/local/lib32"
```

  - Falls auf den folgenden Systemen ein 64-Bit Linux installiert ist wird zusätzlich benötigt:
```
sudo apt-get -y install libc6-dev-i386 lib32ncurses5-dev gcc-multilib lib32stdc++6
```

  - Ubuntu 15 32-Bit / Debian 8: Zusätzlich zu Ubuntu 13/14 32-Bit wird benötigt:
```
sudo apt-get -y install libtool-bin
```

  - Ubuntu 13/14 32-Bit:
```
sudo apt-get -y install %%Ubuntu-13%%
```

  - Ubuntu 10/11/12 32-Bit:
```
sudo apt-get -y install %%Ubuntu-10%%
```

  - Ubuntu 9.04 32-Bit (kein automake 1.8, "ecj" statt "ecj-bootstrap"):
```
sudo apt-get -y install %%Ubuntu-09%%
```

### Mint
Mint wurde schon erfolgreich zum Bauen benutzt. Einfach die Pakete installieren, die für Ubuntu vorgeschlagen werden.

### Kali
Kali rolling wurde schon erfolgreich zum Bauen benutzt. Einfach die Pakete installieren, die für Ubuntu vorgeschlagen werden.
Das meiste wird bei Kali sowieso schon dabei installiert sein.

### Arch
Unter Arch wurde das Metapackage [freetz-ng-tools](https://aur.archlinux.org/packages/freetz-ng-tools-git)<sup>AUR</sup> erfolgreich zum Bauen benutzt.

### macOS
Freetz-NG lässt sich auch nativ unter macOS bauen, ohne VM oder Container.
Getestet wurde macOS 27 auf Apple Silicon (arm64, ohne Rosetta) mit Homebrew unter `/opt/homebrew`.
Dort wurden die Host-Tools, beide Toolchains und ein Image für die FRITZ!Box 7530 mit FRITZ!OS 8.26 nativ gebaut.
Das Image wurde in einer Simulation der 7530 geprüft (Werbefilter, neue Anmeldung, CSRF-Schutz), die Installation mit `push_firmware` aber noch nicht.
Früher getestet wurde macOS 26 auf Intel (x86_64) mit Homebrew unter `/usr/local`, mit einem Image für die 7530 mit FRITZ!OS 8.25.
Die getesteten Toolchains sind gcc 8.4 mit binutils 2.31.1 für den Kernel und gcc 13.4 mit binutils 2.43.1 und uClibc-ng 1.0.59 für das Ziel.
Andere FRITZ!Boxen und andere Toolchains sind ungetestet, die bekannten Lücken stehen unter "Einschränkungen".
Da die vorkompilierten Toolchains und Host-Tools Linux-Programme sind, werden diese unter macOS immer selbst gebaut.
Der erste Build dauert deshalb deutlich länger als unter Linux.

  - Xcode Command Line Tools und [Homebrew](https://brew.sh) installieren:
```
xcode-select --install
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

  - Case-sensitive Volume anlegen und Freetz-NG darin auschecken:<br>
APFS unterscheidet standardmäßig nicht zwischen Groß- und Kleinschreibung, die Quellen des Kernels brauchen dies aber.
Ein Sparse-Image mit "Case-sensitive APFS" wächst nur mit dem Inhalt und lässt sich ohne sudo anlegen und einhängen.
Auf einem Volume ohne Unterscheidung bricht `make` mit einem Hinweis ab.
Die Unterstützung für macOS gibt es bisher nur in [TinoN/freetz-ng-macos](https://github.com/TinoN/freetz-ng-macos), nicht in Freetz-NG selbst, deshalb wird dieses Repository geklont.
```
hdiutil create -size 100g -type SPARSEBUNDLE -fs "Case-sensitive APFS" -volname Freetz ~/freetz.sparsebundle
mkdir -p ~/freetz && hdiutil attach -nobrowse -mountpoint ~/freetz ~/freetz.sparsebundle
git clone https://github.com/TinoN/freetz-ng-macos.git ~/freetz/freetz-ng
```
Nach einem Neustart muss das Image erneut mit `hdiutil attach` eingehängt werden.

  - Benötigte Pakete mit Homebrew installieren:
```
cd ~/freetz/freetz-ng
tools/prerequisites install
```
Dies entspricht:
```
brew install %%macOS%%
```

  - Firmware bauen, in `make menuconfig` wird die eigene FRITZ!Box und FRITZ!OS-Version ausgewählt:
```
cd ~/freetz/freetz-ng
make menuconfig
make
```
Das fertige Image liegt danach wie unter Linux in `images/`.

  - GNU-Tools:<br>
Freetz-NG benötigt die GNU-Versionen von make, sed, find, tar, grep, awk und coreutils.
Unter macOS stellt das `Makefile` mit `tools/macos-path` die GNU-Tools von Homebrew automatisch vor die BSD-Tools des Systems, auch wenn `make` von Xcode aufgerufen wird.
Werden Skripte aus `tools/` direkt aufgerufen, muss der `PATH` vorher selbst gesetzt werden, `tools/push_firmware` macht dies selbst:
```
export PATH="$(tools/macos-path):$PATH"
```

  - Geschwindigkeit:<br>
macOS prüft jedes neu erzeugte Programm, was die vielen Testprogramme von `configure` stark ausbremst.
Ist das Terminal unter "Systemeinstellungen > Datenschutz & Sicherheit > Entwicklertools" freigegeben, entfällt diese Prüfung.
Die Freigabe schaltet aber für alles, was aus dem Terminal gestartet wird, die Prüfungen von Gatekeeper und den Schutz vor Schadsoftware ab, nicht nur für den Build, und sie bleibt, bis sie wieder ausgeschaltet wird.
Sie lohnt sich deshalb nur für lange Builds, vor allem den ersten.
Danach an derselben Stelle den Schalter beim Terminal wieder ausschalten und das Terminal neu starten.

  - Einschränkungen:<br>
`fakeroot` funktioniert nicht mit den von SIP geschützten Programmen des Systems (`/bin`, `/usr/bin`, auch nicht als `#! /usr/bin/env` von Skripten).
Freetz-NG ruft deshalb in `fwmod` die betroffenen Skripte über `bash` auf.
Dafür wird die `bash` von Homebrew benötigt, `tools/prerequisites` prüft, ob sie installiert ist.
Die Alternative `pseudo` wird unter macOS nicht unterstützt.
Die Anpassung von gcc an die libc++ von clang gibt es nur für gcc 8.3, 8.4, 9.3 und 9.4.
Außer gcc 8.4 und 13.4 ist keine gcc-Version unter macOS getestet.
Auf Apple Silicon wird Homebrew unter `/opt/homebrew` gefunden.
gcc vor Version 13 kennt macOS auf arm64 nicht als Host, für gcc 8.4 ist diese Unterstützung zurückportiert.

  - Locales:<br>
Die separate uClibc-ng übernimmt beim Bauen nicht die Locale-Daten des Systems, sondern kopiert mitgelieferte, vorab erzeugte Tabellen.
Ein unter macOS gebautes Image enthält deshalb die gleichen Locale-Daten wie eines von einem Linux-Host, siehe `make/toolchain/target/uclibc/glibc-locale/README.md`.

#### FRITZ!Box 7530 mit FRITZ!OS 8.26 vom Mac aus
Schritt für Schritt vom Auswählen der Funktionen bis zur installierten Firmware auf einer FRITZ!Box 7530 (nicht der 7530 AX) mit FRITZ!OS 8.26.
Geprüft wurde dies mit dem früheren FRITZ!OS 8.25 auf einem Intel-Mac mit macOS 26, aber ohne echte FRITZ!Box.
`push_firmware` lief gegen eine Simulation des Bootloaders und schickte dabei die gleichen Befehle und Daten wie unter Linux.
Die Signaturen wurden mit dem Prüfcode von FRITZ!OS 8.25 selbst geprüft.
Mit FRITZ!OS 8.26 wurde das Image auf einem Mac mit Apple Silicon (macOS 27) gebaut, signiert und in einer Simulation der 7530 geprüft (Werbefilter, neue Anmeldung, CSRF-Schutz).
`push_firmware` und die Signaturprüfung von FRITZ!OS 8.26 selbst sind damit noch nicht geprüft.
Was sich nur an einer echten Box zeigen kann, steht unter "Nicht an einer echten Box getestet".

  - Funktionen auswählen:<br>
In `make menuconfig` unter "Hardware type" die "7530" und unter "Firmware version" "FRITZ!OS 08.25+" wählen, danach unter "Packages" die gewünschten Funktionen.
Die Option "Sign image" ist voreingestellt und muss eingeschaltet bleiben, ohne sie nimmt die Oberfläche von AVM später keine Updates an.
Sie und das Passwort des Signaturschlüssels (voreingestellt `freetz`) stehen unter "Firmware packaging (fwmod) options", sichtbar ab "Level of user competence" "Expert".
Dort vor dem ersten Build ein eigenes Passwort statt `freetz` eintragen, denn wer den Schlüssel und sein Passwort hat, kann Images bauen, die die Box über die Oberfläche von AVM annimmt.

  - Bauen:
```
make
```
Das Image liegt danach in `images/`, `images/latest.image` zeigt auf das neueste.
Beim ersten Build mit "Sign image" legt Freetz-NG ein Schlüsselpaar in `~/.freetz-signature/` an und legt den öffentlichen Schlüssel als `/etc/avm_firmware_public_key8` ins Image.
Dieses Verzeichnis und das Passwort aufheben, die Box nimmt später über die Oberfläche von AVM nur Images mit demselben Schlüssel an.
`~/.freetz-signature/` niemandem geben und die Sicherung davon nicht in geteilte oder mit einer Cloud abgeglichene Ordner (z.B. iCloud Drive, Dropbox) legen, sondern z.B. auf einen eigenen USB-Stick.

  - Erstinstallation über den Bootloader:<br>
FRITZ!OS 8.26 nimmt über die Oberfläche von AVM nur von AVM signierte Images an, die erste Installation geht deshalb über den Bootloader (EVA).
Für die 7530 lädt `push_firmware` das Image in den Arbeitsspeicher ("ram-boot"), die Box startet es von dort und schreibt es selbst in den Flash.
Die Programme dafür (ftp, dos2unix, tichksum) baut Freetz-NG als Host-Tools:
```
make tools-push_firmware
```
Den Mac per LAN-Kabel an eine LAN-Buchse der Box anschließen und das WLAN des Macs ausschalten.
Der Bootloader hat die Adresse `192.168.178.1`, unabhängig von der Adresse, die in der Oberfläche der Box eingestellt ist.
Damit der Mac ihn auch während des Neustarts der Box erreicht, unter "Systemeinstellungen > Netzwerk > Ethernet > Details > TCP/IP" "IPv4 konfigurieren" auf "Manuell" stellen, mit z.B. der IP-Adresse `192.168.178.2` und der Teilnetzmaske `255.255.255.0`.
Dann installieren:
```
tools/push_firmware images/latest.image
```
Nach `Proceed? (y/[n])` mit `y` wartet das Skript, bis die Box aus ist: den Netzstecker der Box ziehen und wieder einstecken.
Sobald der Bootloader antwortet, prüft `push_firmware`, dass es die EVA einer 7530 ist (HWRevision 236), lädt das Image hoch und stellt die andere der beiden Firmware-Partitionen als aktiv ein.
Die Box startet das Image aus dem Arbeitsspeicher, schreibt es in den Flash und startet neu, dabei den Strom nicht trennen.
Danach ist die Oberfläche von Freetz auf Port 81 der Box erreichbar, z.B. unter `http://fritz.box:81`.

  - Sofort beide Passwörter ändern:<br>
Die Oberfläche von Freetz fragt bei der Anmeldung nur nach einem Passwort, einen Benutzernamen gibt es dort nicht.
Voreingestellt ist das AVM-Gerätekennwort vom Typenschild der 7530.
Auf Boxen ohne Gerätekennwort ist es `freetz`, dann verlangt die Oberfläche gleich nach der Anmeldung ein neues Passwort.
Die Shell der Box (Konsole und SSH) nimmt den Benutzer `root` mit dem Passwort `freetz` an, das öffentlich in den Quellen von Freetz steht.
Das Gerätekennwort kann jeder ablesen, der die Box in der Hand hat, und mit `root` und `freetz` könnte sich jedes Gerät im Heimnetz an der Shell anmelden und die ganze Box steuern.
Deshalb vor allen anderen Schritten beide ändern, alle weiteren Schritte dieser Anleitung laufen dann mit den eigenen Passwörtern.
Die Oberfläche von Freetz unter `http://192.168.178.1:81` öffnen, mit dem Gerätekennwort anmelden, im Menü "Freetz" > "Weboberfläche" bei "Passwort" auf "ändern" klicken und ein eigenes Passwort setzen.
Dann im Menü "System" > "Rudi-Shell" diese Befehle eintragen, mit einem zweiten eigenen Passwort statt `NeuesPasswort`, und "Skript ausführen" klicken:
```
(echo 'NeuesPasswort'; sleep 1; echo 'NeuesPasswort') | passwd
modusers save
modsave flash
```
Das setzt das Passwort von `root` und speichert es im Flash der Box, sodass es auch nach einem Neustart gilt.

  - Spätere Updates:<br>
Über die Oberfläche von AVM unter "System > Update > FRITZ!OS-Datei", sie nimmt jedes Freetz-Image an, das mit dem Schlüssel aus `~/.freetz-signature/` signiert ist.
Oder über die Oberfläche von Freetz unter "System > Firmware-Update", sie prüft keine Signatur.
Oder wieder mit `tools/push_firmware` wie bei der Erstinstallation.
Nach dem Update von einem älteren Freetz-Image (vor dieser Version) fragt die Oberfläche von Freetz nur noch nach einem Passwort, ohne Benutzernamen.
Das bisherige Passwort des Benutzers `admin` gilt dann nicht mehr, die Anmeldung geht mit dem AVM-Gerätekennwort vom Typenschild der 7530.
Danach im Menü "Freetz" > "Weboberfläche" bei "Passwort" auf "ändern" klicken und wieder ein eigenes Passwort setzen.
Oder auf derselben Seite im Abschnitt "Authentifizierung" bei "Anmeldeverfahren" "Alter Login: HTTP Basic Auth" wählen und "Übernehmen" klicken, dann gilt wieder der bisherige Benutzer mit seinem Passwort.

  - Wenn etwas schiefgeht:<br>
Das Recovery-Programm von AVM für die 7530 stellt das originale FRITZ!OS wieder her, es läuft nur unter Windows.
Vom Mac aus lässt sich das originale Image von AVM ebenfalls mit `push_firmware` installieren, es ist wie das von Freetz ein ram-boot-Image:
```
tools/push_firmware dl/fw/FRITZ.Box_7530-08.26.image
```
`tools/recover-eva` (`make recover`) ist nur für alte Boxen mit NOR-Flash und lehnt die 7530 ab.

  - Nicht an einer echten Box getestet:<br>
Das Verhalten der echten EVA (Zeitpunkt und genaue Antworten) und ob der Mac sie während des Neustarts der Box unter `192.168.178.1` erreicht.
Dass die Box das Image aus dem Arbeitsspeicher startet und in den Flash schreibt.
Die Uploads über die Oberflächen von AVM und Freetz und das Recovery-Programm von AVM.

#### Werbefilter für das ganze Heimnetz auf der 7530
Damit filtert die FRITZ!Box 7530 mit FRITZ!OS 8.26 selbst Werbung und Tracking für alle Geräte im Heimnetz, auf den Geräten muss nichts eingerichtet werden.
Den DNS-Filter aus dem FRITZ!Lab von AVM gibt es für die 7530 nicht, Freetz-NG bringt dafür die Pakete Dnsmasq (DNS-Server) und Addhole (lädt Sperrlisten für Dnsmasq) mit.
Fragt ein Gerät nach dem Namen eines Werbe- oder Tracking-Servers, antwortet die Box mit `0.0.0.0` (IPv6: `::`) und die Werbung wird nicht geladen.
Geprüft wurde dies mit einem auf dem Mac gebauten Image in einer Simulation der 7530, in der AVMs eigene Dienste `multid` und `avmipcd` aus dem früheren FRITZ!OS 8.25 liefen, aber nicht an einer echten Box.
Mit FRITZ!OS 8.26 ist der Filter noch nicht geprüft.
Was sich nur an einer echten Box zeigen kann, steht unter "Werbefilter: nicht an einer echten Box getestet".

  - So arbeitet der Filter:<br>
Ohne Freetz beantwortet AVMs Dienst `multid` die DNS-Anfragen auf Port 53, er verteilt per DHCP die Adressen und teilt den Geräten dabei die Box als DNS-Server mit.
Ist Dnsmasq eingeschaltet, startet Freetz beim Hochfahren zuerst Dnsmasq auf Port 53 und dann `multid` so, dass dessen DNS-Server auf Port 50053 liegt.
DHCP bleibt bei `multid`, die Geräte fragen also weiter die Box und damit Dnsmasq, über IPv4 und IPv6.
Steht ein Name in den Sperrlisten, antwortet Dnsmasq selbst, auch für alle Namen darunter: ein Eintrag `werbung.de` sperrt auch `ads.werbung.de`.
Alle anderen Anfragen gibt Dnsmasq an `multid` weiter.
So gelten AVMs DNS-Einstellungen (DNS-Server des Anbieters oder eigene, DNS over TLS) weiter und Namen im Heimnetz wie `fritz.box`, `fritzbox.home.arpa` oder `laptop.fritz.box` funktionieren mit den Einstellungen unten wie bisher, auch rückwärts von der Adresse zum Namen.
Die geladenen Domains speichert Addhole im internen Speicher der Box, damit sie einen Neustart überstehen, und lädt sie einmal pro Woche neu.
Dnsmasq liest diese Datei nie selbst, denn den internen Speicher kann jeder mit Zugriff auf den Speicher (NAS) der Box beschreiben.
Addhole prüft jede Zeile und erzeugt daraus die Liste für Dnsmasq im Arbeitsspeicher, sodass dort nur gültige Domains ankommen und keine Einstellungen von Dnsmasq.
Ist der interne Speicher beim Start der Box noch nicht bereit, liest Addhole die Datei, sobald sie da ist, bis zu 10 Minuten lang.
Wer auf dem Speicher (NAS) der Box schreiben darf, kann aber weitere Domains in diese Datei eintragen, sie sind ab dem nächsten Neustart oder Neuaufbau der Liste für das ganze Heimnetz gesperrt.
Umleiten lassen sich Namen so nicht, und die Domains, die Addhole nie sperrt (siehe unten), halten Updates von AVM und die Box selbst erreichbar.

  - Funktionen auswählen:<br>
In `make menuconfig` wie oben "7530" und "FRITZ!OS 08.25+" wählen und unter "Packages" > "D" "Dnsmasq 2.80/2.93" einschalten.
Darunter "Select Addhole" einschalten, "Disable multid's DNS" eingeschaltet lassen und "Disable multid's DHCP" ausschalten.
Bleibt "Disable multid's DHCP" eingeschaltet, verteilt die Box keine Adressen mehr und neue Geräte kommen nicht mehr ins Netz.
Wget mit SSL und die CA-Zertifikate zum Laden der Listen wählt Addhole selbst aus.
Darunter auch "Preset ad filter (7530 guide)" einschalten, die Option erscheint erst, wenn "Disable multid's DHCP" ausgeschaltet ist.
Dann bringt das Image alle Einstellungen dieser Anleitung schon mit, als Sperrliste HaGeZi Multi PRO (siehe "Eine Sperrliste wie HaGeZi hinzufügen").
Die Abschnitte "Dnsmasq einstellen" und "Automatische Aktualisierung einstellen" und der Neustart unter "Neu starten und Listen laden" entfallen, es bleibt nur der Klick auf "Hosts jetzt herunterladen".
Es sind nur Voreinstellungen: alles bleibt in der Oberfläche von Freetz änderbar und auf der Box schon gespeicherte Einstellungen, z.B. von einem älteren Freetz-Image, gelten weiter.

  - Bauen und installieren:<br>
Wie oben mit `make` bauen und installieren, das erste Mal über den Bootloader, sonst als Update.
Das Dateisystem des Images wird damit 35,6 MB groß, 44 MB sind möglich.

  - Dnsmasq einstellen:<br>
Mit "Preset ad filter (7530 guide)" ist alles in diesem Abschnitt schon eingestellt, dann weiter bei "Neu starten und Listen laden".
Die Oberfläche von Freetz unter `http://192.168.178.1:81` öffnen (mit dem eigenen Passwort aus "Sofort beide Passwörter ändern") und im Menü rechts "Dnsmasq" wählen.
Bei "Starttyp" "Automatisch" wählen und "vor multid starten" eingeschaltet lassen.
Unter "Allgemeine Optionen" bei "Optionen" `--local-service --rebind-domain-ok=/fritz.box/fritz.nas/myfritz.box/fritzbox.internal/fritzbox.home.arpa/wpad.box/` eintragen.
Unter "DNS Server" "Reverse DNS-Anfragen für private IP-Adressen (RFC1918) nicht an andere DNS-Server (z.B. im VPN) weiterleiten." ausschalten.
Dort auch "Durch AVM/Provider zugewiesene Upstream Nameserver nutzen." ausschalten und bei "zusätzlich diese Upstream Nameserver nutzen" `127.0.0.1#50053` eintragen.
Den "DHCP Server" auf "Deaktiviert" lassen und unten "Übernehmen" klicken.
`127.0.0.1#50053` ist der DNS-Server von `multid` auf der Box, so laufen alle nicht gesperrten Anfragen weiter über AVM.
`--local-service` lässt Dnsmasq nur Anfragen aus Netzen beantworten, in denen die Box selbst eine Adresse hat, also nicht aus dem Internet.
Dnsmasq lehnt Antworten mit Adressen aus dem Heimnetz ab (Schutz vor DNS-Rebinding), die Option nimmt davon die Namen aus, unter denen die Box sich selbst und die Geräte im Heimnetz meldet.
Namen, die in der Oberfläche von AVM unter "Heimnetz" > "Netzwerk" > "Netzwerkeinstellungen" als Ausnahmen vom DNS-Rebind-Schutz eingetragen sind, ebenfalls in dieser Option ergänzen, denn Dnsmasq prüft die Antworten zusätzlich selbst.
Ist "Reverse DNS-Anfragen ..." eingeschaltet, beantwortet Dnsmasq die Frage nach dem Namen zu einer Adresse im Heimnetz selbst ohne Ergebnis, statt `multid` zu fragen, und Programme zeigen statt `laptop.fritz.box` nur noch die Adresse.

  - Automatische Aktualisierung einstellen:<br>
Mit "Preset ad filter (7530 guide)" ist auch das schon eingestellt.
Im Menü "Freetz" > "Einstellungen" im Abschnitt "Cron" "Automatisch" wählen und unten "Übernehmen" klicken, ohne den Dienst crond aktualisiert Addhole die Listen nicht.
Im Menü "Addhole" im Abschnitt "Cron" "Blockierte Hosts automatisch updaten." einschalten, bei "Wochentag" `0` (Sonntag), "Stunde" `4` und "Minute" `0` eintragen und "Übernehmen" klicken.

  - Neu starten und Listen laden:<br>
Die Box im Menü "System" bei "Box neustarten" mit "Reboot" neu starten, erst dabei übernimmt Dnsmasq den Port 53.
Mit "Preset ad filter (7530 guide)" entfällt der Neustart, Dnsmasq übernimmt den Port 53 schon beim ersten Start nach der Installation.
Danach in der Oberfläche von Freetz (`http://192.168.178.1:81`, siehe oben) im Menü "Addhole" "Hosts jetzt herunterladen" klicken und mit "OK" bestätigen.
Ein Fenster zeigt das Laden und am Ende die Zahl der gesperrten Domains ("New count of blocked domains"), mit den Listen von Addhole etwa 18000, mit "Preset ad filter (7530 guide)" (HaGeZi Multi PRO) etwa 211000.
Bis zu diesem Klick oder der ersten Aktualisierung am Sonntag um 4:00 ist die Sperrliste leer und der Filter sperrt noch nichts.

  - Prüfen, ob der Filter wirkt:<br>
Auf dem Mac im Terminal (unter Windows in der Eingabeaufforderung):
```
nslookup doubleclick.net
nslookup heise.de
```
Für `doubleclick.net` muss `0.0.0.0` kommen, für `heise.de` eine normale Adresse.
Geräte und Browser merken sich Namen eine Weile, im Zweifel das WLAN des Geräts aus- und wieder einschalten oder den Browser neu starten.
Browser oder Geräte mit eigenem verschlüsseltem DNS ("Sicheres DNS" in Chrome und Firefox, "Privates DNS" unter Android) fragen nicht die Box und werden nicht gefiltert, dort die Einstellung "Aus" oder "Automatisch" wählen.

  - Eine Domain freigeben:<br>
Funktioniert eine Seite oder App nicht mehr, weil ein Name gesperrt ist, im Menü "Addhole" > "Ausnahmen" die Domain eintragen, eine pro Zeile, und "Übernehmen" klicken.
Eine Ausnahme gibt die Domain samt allen Namen darunter frei, z.B. `googlesyndication.com` auch `pagead2.googlesyndication.com`.
Sie kann auch nur einen Teil einer gesperrten Domain freigeben, z.B. bleibt mit der Ausnahme `ib.adnxs.com` die Domain `adnxs.com` mit ihren übrigen Namen gesperrt.
Ob ein Name gesperrt ist, zeigt `nslookup` (Antwort `0.0.0.0`).
Die Liste im Menü "Addhole" > "Hosts" enthält eine Zeile `address=/domain/#` je gesperrter Domain, ein Name ist auch gesperrt, wenn dort nur eine Domain darüber steht.
Sie ist nur zum Ansehen, Addhole erzeugt sie bei jeder Änderung neu.
Die Ausnahmen bleiben gespeichert und gelten auch für die wöchentlichen Aktualisierungen.
Zusätzliche Domains lassen sich im Menü "Addhole" > "Eigene" sperren, auch sie samt allen Namen darunter.

  - Filter ausschalten:<br>
Vorübergehend: im Menü "Addhole" "Hosts-Datei leeren" klicken, dann sind nur noch die Namen unter "Eigene" gesperrt und sonst bleibt alles, wie es ist.
Wieder ein mit "Hosts jetzt herunterladen", die wöchentliche Aktualisierung lädt die Listen ebenfalls wieder, für längere Zeit dort "Blockierte Hosts automatisch updaten." ausschalten.
Ganz: im Menü "Dnsmasq" den "Starttyp" auf "Manuell" stellen, "Übernehmen" klicken und die Box neu starten, danach beantwortet wieder AVMs `multid` die DNS-Anfragen wie ohne Freetz.
Dnsmasq nicht mit "stop" oben auf seiner Seite oder unter "Status" > "Dienste" anhalten: `multid` bleibt dann auf Port 50053 und bis zum Start von Dnsmasq oder zum nächsten Neustart kann kein Gerät, auch die Box selbst nicht, Namen auflösen.
Lösen Geräte keine Namen mehr auf, die Oberfläche von Freetz über die Adresse `http://192.168.178.1:81` öffnen und Dnsmasq mit "start" starten oder wie oben ganz ausschalten.
Zurück zum originalen FRITZ!OS geht es wie unter "Wenn etwas schiefgeht" beschrieben.
Vorsicht beim Wechsel zu einem Freetz-Image ohne "Preset ad filter (7530 guide)": die Box speichert nur Einstellungen, die von den Voreinstellungen des Images abweichen, die des Presets gehen also verloren und Dnsmasq startet nicht mehr automatisch.
Ist in dem Image "Disable multid's DNS" eingeschaltet, bleibt `multid` aber auf Port 50053 und kein Gerät im Heimnetz, auch die Box selbst nicht, kann noch Namen auflösen.
Ein solches Image daher ohne "Disable multid's DNS" bauen, oder gleich nach der Installation die Oberfläche von Freetz über die Adresse `http://192.168.178.1:81` öffnen, Dnsmasq wie unter "Dnsmasq einstellen" einstellen und die Box neu starten.

  - Eine Sperrliste wie HaGeZi hinzufügen:<br>
Addhole lädt Listen im Hosts-Format (`0.0.0.0 werbung.de`) und Listen mit einer Domain pro Zeile, z.B. die Listen von [HaGeZi](https://github.com/hagezi/dns-blocklists) im Format "Wildcard Domains".
Jede Domain einer Liste sperrt auch alle Namen darunter, so wie es diese Listen vorsehen, ein vorangestelltes `*.` wird ignoriert.
Für HaGeZi Multi PRO im Menü "Addhole" unter "Von diesen URLs herunterladen" eine Zeile `https://cdn.jsdelivr.net/gh/hagezi/dns-blocklists@latest/wildcard/pro-onlydomains.txt` ergänzen.
Soll nur diese Liste gelten, vor die übrigen Zeilen ein `#` setzen, solche Zeilen lädt Addhole nicht.
Mit "Preset ad filter (7530 guide)" ist das schon so eingestellt: HaGeZi Multi PRO steht in der ersten Zeile, die bisherigen Listen von Addhole mit `#` darunter.
Im selben Menü "Beim Updaten die vorherigen Hosts behalten." ausschalten, wie es das Preset tut, sonst wächst die Liste mit jeder Aktualisierung und Domains, die HaGeZi wieder freigibt, bleiben gesperrt.
Unten "Übernehmen" klicken, dann "Hosts-Datei leeren" und danach "Hosts jetzt herunterladen", jeweils mit "OK" bestätigen.
Ist "Beim Updaten die vorherigen Hosts behalten." eingeschaltet (Voreinstellung von Addhole), bleiben ohne "Hosts-Datei leeren" die Domains der bisherigen Listen zusätzlich gesperrt, das gilt bei jedem Wechsel der Listen.
Sie füllen die Liste nur bis 500000 Domains auf, die neu geladenen Domains gehen vor.
Mit "Preset ad filter (7530 guide)" ist es ausgeschaltet.
Mit HaGeZi Multi PRO allein zeigt das Fenster am Ende etwa 211000 gesperrte Domains, die Liste ändert sich täglich.
Eine kleinere Liste derselben Sammlung ist `https://cdn.jsdelivr.net/gh/hagezi/dns-blocklists@latest/wildcard/pro.mini-onlydomains.txt`.

  - Aktualisierung und Vertrauen in die Liste:<br>
Mit "Preset ad filter (7530 guide)" ersetzt jede Aktualisierung die bisherige Liste, Domains, die HaGeZi wieder freigibt, sind danach auch auf der Box frei.
Addhole verwendet nur vollständig geladene Listen: schlägt das Laden fehl, ist die Liste größer als 20 MB, enthält sie keine gültige Domain oder weicht die Zahl ihrer Einträge von der Angabe im Kopf der Liste ab ("# Number of entries:" bei HaGeZi), lässt Addhole sie bei dieser Aktualisierung aus und schreibt das ins Systemprotokoll der Box.
Die vollständigen Listen ersetzen die bisherige, auch wenn sie weniger Domains haben, nur wenn keine Liste vollständig ist oder alle zusammen mehr als 500000 Domains haben, behält Addhole die bisherige Liste.
Eine Liste mit mehr als 1000000 Zeilen zählt ebenfalls als zu groß.
Die Domains unter "Eigene" sperrt Addhole immer, sie zählen nicht zu diesen 500000.
Einige Domains sperrt Addhole nie, auch wenn sie in einer Liste stehen: die der Box und von AVM (`avm.de`, `fritz.com`, `fritz.box`, `fritz.nas`, `myfritz.box`, `myfritz.net`), Zeitserver (`pool.ntp.org`, `ptb.de`, `time.apple.com`, `time.cloudflare.com`, `time.google.com`, `time.windows.com`) und `cdn.jsdelivr.net`, von wo die Listen von HaGeZi kommen.
Der Filter vertraut der Liste: HaGeZi pflegt sie auf GitHub, jsDelivr liefert sie von dort aus.
Wer eins von beiden übernimmt, könnte beliebige Domains für das ganze Heimnetz sperren, aber keine Namen umleiten und keine Einstellungen von Dnsmasq ändern.
Dasselbe gilt für jeden mit Schreibzugriff auf den Speicher (NAS) der Box, denn dort liegt die gespeicherte Liste.
Dagegen hilft, den Schreibzugriff auf den Speicher (NAS) einzuschränken, oder im Menü "Addhole" "Hosts-Datei leeren" zu klicken, um fremde Einträge zu entfernen.
Liegt an der Stelle der Datei ein Link oder etwas anderes als eine normale Datei, ignoriert Addhole sie und schreibt das ins Systemprotokoll, "Hosts-Datei leeren" ersetzt sie dann durch eine leere Datei.
Wer dem nicht traut, trägt eine andere Liste ein.

  - Was sich ändert:<br>
Die Box beantwortet keine LLMNR- und mDNS-Anfragen (Namen ohne DNS, z.B. unter Windows) mehr, Freetz verschiebt diese Ports von `multid` zusammen mit dem DNS-Port.
Dnsmasq braucht mit HaGeZi Multi PRO (etwa 211000 Domains) in der Simulation etwa 10 MB mehr Arbeitsspeicher, die 7530 hat 256 MB.
Der Bedarf wächst etwa mit der Zahl der Domains, um rund 5 MB je 100000 Domains, mit den Listen von Addhole (etwa 18000 Domains) sind es also unter 2 MB.
Dazu kommt die Liste, die Addhole für Dnsmasq im Arbeitsspeicher erzeugt, etwa 3 MB je 100000 Domains.
Beim Laden der Listen braucht die Box kurz etwa 16 MB zusätzlich.
Nach jedem Laden der Listen und jeder Änderung unter "Ausnahmen" oder "Eigene" startet Addhole Dnsmasq neu, einige Sekunden lang lösen die Geräte dann keine Namen auf.
Antworten mit Adressen aus dem Heimnetz oder anderen privaten Netzen lehnt Dnsmasq außer für die bei "Optionen" eingetragenen Namen ab, auch für die Box selbst.
Verwendet der Anbieter für die Telefonie einen Server mit einer solchen Adresse und meldet sich die Telefonie nicht mehr an, dessen Namen bei "Optionen" ergänzen, z.B. `--local-service --rebind-domain-ok=/fritz.box/fritz.nas/myfritz.box/fritzbox.internal/fritzbox.home.arpa/wpad.box/sip.example.de/`.
Dnsmasq lauscht auf allen Anschlüssen der Box, beantwortet mit `--local-service` aber nur Anfragen aus Netzen, in denen die Box selbst eine Adresse hat.
Geräte in gerouteten Netzen, etwa über ein LAN-LAN-VPN mit einem anderen Netz oder über statische Routen zu weiteren Netzen, bekommen so vom DNS-Server der Box keine Antwort und brauchen einen anderen DNS-Server, oder `--local-service` bei "Optionen" entfernen.
Hängt die Box mit "Internetzugang über LAN 1" hinter einem anderen Router, ob als Router oder als IP-Client, gehört das Netz dieses Routers dazu, das wurde nicht geprüft.
Geräte dort können dann über Dnsmasq Namen auflösen, auch die der Geräte im Heimnetz wie `laptop.fritz.box`, und rückwärts von der Adresse zum Namen.
Das ist unkritisch, solange dort nur eigene Geräte hängen, sonst die Box so ohne den Werbefilter betreiben.
`multid` sieht alle Anfragen, die Dnsmasq weitergibt, als Anfragen der Box selbst (`127.0.0.1`), nicht der einzelnen Geräte.
Regeln von AVM für DNS, die nur für das Gastnetz oder für Geräte mit einem bestimmten Zugangsprofil (Kindersicherung) gelten, greifen daher möglicherweise nicht mehr, das wurde nicht geprüft.

  - Werbefilter: nicht an einer echten Box getestet:<br>
Die Simulation lief mit AVMs eigenen Programmen aus dem früheren FRITZ!OS 8.25 unter qemu, aber ohne DSL, WLAN und Telefonie.
`multid` bekam seine DNS-Server dort aus "Andere DNSv4-Server verwenden" (Quad9), nicht vom Anbieter, DNS over TLS wurde nicht geprüft.
Nicht geprüft sind das Gastnetz, die Anmeldung der Telefonie, die Reihenfolge, in der AVMs Supervisor auf der echten Box startet, und der Speicherverbrauch auf der Box selbst.

