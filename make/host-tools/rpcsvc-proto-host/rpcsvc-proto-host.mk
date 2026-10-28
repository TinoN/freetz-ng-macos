$(call TOOLS_INIT, 1.4.4)
$(PKG)_SOURCE:=$(pkg_short)-$($(PKG)_VERSION).tar.xz
$(PKG)_HASH:=81c3aa27edb5d8a18ef027081ebb984234d5b5860c65bd99d4ac8f03145a558b
$(PKG)_SITE:=https://github.com/thkukuk/rpcsvc-proto/releases/download/v$($(PKG)_VERSION)
### WEBSITE:=https://github.com/thkukuk/rpcsvc-proto
### MANPAGE:=https://man.archlinux.org/man/rpcgen.1
### CHANGES:=https://github.com/thkukuk/rpcsvc-proto/releases
### CVSREPO:=https://github.com/thkukuk/rpcsvc-proto
### STEWARD:=X

# rpcgen is used from the host, this is only needed on macOS, whose rpcgen
# generates code for the RPC headers of macOS
$(PKG)_BINARY:=$($(PKG)_DIR)/rpcgen/rpcgen
$(PKG)_TARGET_BINARY:=$(TOOLS_DIR)/rpcgen


$(TOOLS_SOURCE_DOWNLOAD)
$(TOOLS_UNPACKED)
$(TOOLS_CONFIGURED_CONFIGURE)

$($(PKG)_BINARY): $($(PKG)_DIR)/.configured
	$(TOOLS_SUBMAKE) -C $(RPCSVC_PROTO_HOST_DIR)/rpcgen

$($(PKG)_TARGET_BINARY): $($(PKG)_BINARY)
	$(INSTALL_FILE)

$(pkg)-precompiled: $($(PKG)_TARGET_BINARY)


$(pkg)-clean:
	-$(MAKE) -C $(RPCSVC_PROTO_HOST_DIR) clean

$(pkg)-dirclean:
	$(RM) -r $(RPCSVC_PROTO_HOST_DIR)

$(pkg)-distclean: $(pkg)-dirclean
	$(RM) $(RPCSVC_PROTO_HOST_TARGET_BINARY)

$(TOOLS_FINISH)
