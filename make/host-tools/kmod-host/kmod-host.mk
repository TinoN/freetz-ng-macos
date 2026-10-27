$(call TOOLS_INIT, 34.2)
$(PKG)_SOURCE:=$(pkg_short)-$($(PKG)_VERSION).tar.xz
$(PKG)_HASH:=5a5d5073070cc7e0c7a7a3c6ec2a0e1780850c8b47b3e3892226b93ffcb9cb54
$(PKG)_SITE:=@KERNEL/linux/utils/kernel/kmod
### WEBSITE:=https://git.kernel.org/pub/scm/utils/kernel/kmod/kmod.git/about/
### MANPAGE:=https://man.archlinux.org/man/depmod.8
### CHANGES:=https://github.com/kmod-project/kmod/blob/master/NEWS
### CVSREPO:=https://github.com/kmod-project/kmod
### STEWARD:=X

# depmod is used from the host, this is only needed on macOS
$(PKG)_BINARY:=$($(PKG)_DIR)/tools/kmod
$(PKG)_TARGET_BINARY:=$(TOOLS_DIR)/depmod

$(PKG)_CONFIGURE_ENV += $(if $(HOST_MACOS_INCLUDE_DIR),CPPFLAGS="-I$(HOST_MACOS_INCLUDE_DIR)")

$(PKG)_CONFIGURE_OPTIONS += --disable-manpages
$(PKG)_CONFIGURE_OPTIONS += --without-xz
$(PKG)_CONFIGURE_OPTIONS += --without-zstd
$(PKG)_CONFIGURE_OPTIONS += --without-zlib
$(PKG)_CONFIGURE_OPTIONS += --without-openssl


$(TOOLS_SOURCE_DOWNLOAD)
$(TOOLS_UNPACKED)
$(TOOLS_CONFIGURED_CONFIGURE)

# only the multicall binary, the shared libkmod uses a linker script for GNU ld
$($(PKG)_BINARY): $($(PKG)_DIR)/.configured
	$(TOOLS_SUBMAKE) -C $(KMOD_HOST_DIR) tools/kmod

$($(PKG)_TARGET_BINARY): $($(PKG)_BINARY)
	$(INSTALL_FILE)

$(pkg)-precompiled: $($(PKG)_TARGET_BINARY)


$(pkg)-clean:
	-$(MAKE) -C $(KMOD_HOST_DIR) clean

$(pkg)-dirclean:
	$(RM) -r $(KMOD_HOST_DIR)

$(pkg)-distclean: $(pkg)-dirclean
	$(RM) $(KMOD_HOST_TARGET_BINARY)

$(TOOLS_FINISH)
