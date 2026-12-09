
HOST_OS:=$(shell uname -s)
ifeq ($(HOST_OS),Darwin)
# replacements for headers of glibc like <elf.h>, used by host-tools and the kernel
HOST_MACOS_INCLUDE_DIR:=$(FREETZ_BASE_DIR)/include/macos
# Homebrew, its include and lib dirs are searched by default only with the prefix /usr/local of Intel Macs
HOST_MACOS_BREW_DIR:=$(shell brew --prefix 2>/dev/null)
# strip of Xcode has no options for ELF sections
HOST_STRIP:=strip
else
HOST_STRIP:=strip --strip-all -R .note -R .comment
endif
HOSTCC:=gcc
HOST_ARCH:=$(shell $(HOSTCC) -dumpmachine | sed -e s'/-.*//' \
	-e 's/sparc.*/sparc/' \
	-e 's/arm.*/arm/g' \
	-e 's/aarch64.*/aarch64/g' \
	-e 's/m68k.*/m68k/' \
	-e 's/ppc/powerpc/g' \
	-e 's/v850.*/v850/g' \
	-e 's/sh[234]/sh/' \
	-e 's/mips-.*/mips/' \
	-e 's/mipsel-.*/mipsel/' \
	-e 's/cris.*/cris/' \
	-e 's/i[3-9]86/i386/' \
	)
ifeq ($(HOST_OS),Darwin)
# Apple Silicon: clang names the CPU arm64, older config.sub scripts know only the GNU name aarch64
GNU_HOST_NAME:=$(shell $(HOSTCC) -dumpmachine | sed 's/^arm64-/aarch64-/')
HOST_MACOS_ARM64:=$(if $(filter aarch64-%,$(GNU_HOST_NAME)),y)
else
GNU_HOST_NAME:=$(HOST_ARCH)-pc-linux-gnu
endif

