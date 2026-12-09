$(call TOOLS_INIT, 20131005)
$(PKG)_SOURCE:=prelink_0.0.$($(PKG)_VERSION).orig.tar.bz2
$(PKG)_HASH:=1a5bf03381e83fbfbbe98ecca7b58ce2e726f662b560c3ff05aebcdaae397130
$(PKG)_SITE:=https://snapshot.debian.org/archive/debian/20200101T000000Z/pool/main/p/prelink
### WEBSITE:=https://people.redhat.com/jakub/prelink/
### MANPAGE:=https://people.redhat.com/jakub/prelink/prelink.pdf
### CHANGES:=https://tracker.debian.org/pkg/prelink
### STEWARD:=EOL

$(PKG)_BINARY:=$($(PKG)_DIR)/src/execstack
$(PKG)_TARGET_BINARY:=$(TOOLS_DIR)/execstack

$(PKG)_CONFIGURE_PRE_CMDS += $(AUTORECONF)

# fakeroot & pseudo cant handle selinux
$(PKG)_CONFIGURE_ENV += ac_cv_lib_selinux_is_selinux_enabled=no

# macOS: prelink itself is linux-only, but execstack works with replacements for glibc and <elf.h>
ifeq ($(HOST_OS),Darwin)
$(PKG)_CONDITIONAL_PATCHES += macos
$(PKG)_CONFIGURE_ENV += CPPFLAGS="-I$(PRELINK_HOST_DIR)/macos -I$(HOST_MACOS_INCLUDE_DIR) -include $(PRELINK_HOST_DIR)/macos/compat.h -I$(HOST_MACOS_BREW_DIR)/include -I$(HOST_MACOS_BREW_DIR)/include/libelf"
$(PKG)_CONFIGURE_ENV += CFLAGS="$(TOOLS_CFLAGS) -std=gnu17"
$(PKG)_CONFIGURE_ENV += LDFLAGS="-L$(HOST_MACOS_BREW_DIR)/lib"
$(PKG)_CONFIGURE_ENV += LIBS="-largp"
$(PKG)_BUILD_DIR:=$(PRELINK_HOST_DIR)/src
$(PKG)_BUILD_TARGET:=execstack
else
$(PKG)_BUILD_DIR:=$(PRELINK_HOST_DIR)
$(PKG)_BUILD_TARGET:=all
endif


$(TOOLS_SOURCE_DOWNLOAD)
$(TOOLS_UNPACKED)
$(TOOLS_CONFIGURED_CONFIGURE)

$($(PKG)_BINARY): $($(PKG)_DIR)/.configured
	$(TOOLS_SUBMAKE) -C $(PRELINK_HOST_BUILD_DIR) \
		prelink_LDFLAGS="" \
		$(PRELINK_HOST_BUILD_TARGET)

$($(PKG)_TARGET_BINARY): $($(PKG)_BINARY)
	$(INSTALL_FILE)

$(pkg)-precompiled: $($(PKG)_TARGET_BINARY)


$(pkg)-clean:
	-$(MAKE) -C $(PRELINK_HOST_DIR) clean

$(pkg)-dirclean:
	$(RM) -r $(PRELINK_HOST_DIR)

$(pkg)-distclean: $(pkg)-dirclean
	$(RM) $(PRELINK_HOST_TARGET_BINARY)

$(TOOLS_FINISH)
