# glibc locale emulation for macOS

uClibc-ng itself has no pregenerated locale data any more.
Without Freetz's patches its build runs host programs (`extra/locale/gen_locale`, `gen_wctype`, `gen_wc8bit`) which read the locale database of the build host's C library and bake it into the target libc.
On a Linux host this is glibc.
macOS has no glibc locales, and its own locale data differs from glibc's (date formats, yes/no expressions, codesets, wide character classes).

With the patches `../patches/separate/701-reproducible-hook.patch` and `../patches/separate/702-reproducible-data.patch`, the separate uClibc build copies the pregenerated tables `c8tables.h`, `wctables.h` and `locale_tables.h` instead and does not run these generators.
The emulation below is kept for uClibc builds without 701, where the generators run on macOS.

In such builds on macOS, the patch `../patches/separate/macos/100-glibc_locale_shim.patch` builds the generators against this emulation:

- `glibc_locale.py` compiles glibc's locale sources in `localedata/` like glibc's `localedef` does, for the locales the uClibc config selects.
  It is a port of the parts of glibc 2.41 `locale/programs` that determine the values the generators query.
- `glibc_locale_c.py` writes the result as C tables (`glibc_locale_data.c`).
- `glibc_locale_shim.h` is force-included into the generators and redirects `setlocale()`, `nl_langinfo()` and the wide character functions to `glibc_locale_shim.c`, which serves these tables.

The generated tables are the same as on a Linux host with glibc 2.41 where every selected locale was generated with `localedef`.
Linux builds do not use any of this.

LOCALES entries without a glibc 2.41 source locale are left out (`eo_EO.UTF-8`, `iw_IL`, `no_NO`, `sr_YU` and their variants), as on a glibc host that does not have them.

## localedata

`localedata/` contains unmodified files from `localedata/` of `glibc-2.41.tar.xz` (SHA256 `a5a26b22f545d6b7d7b3dd828e11e428f24f4fac43c934fb071b6a7d0828e901`).
It is the subset needed for every entry of uClibc-ng's `extra/locale/LOCALES` and for `C.UTF-8`, so `UCLIBC_BUILD_ALL_LOCALE` and any `UCLIBC_BUILD_MINIMAL_LOCALES` work.

The locale files are part of the GNU C Library.
Each carries its notice that the Free Software Foundation does not claim any copyright interest in the locale data, and that this does not affect the license of the GNU C Library as a whole.
The GNU C Library is licensed under the GNU Lesser General Public License, see `localedata/COPYING.LIB`.
`glibc_locale.py` is derived from glibc's `localedef`, which is licensed under the GNU General Public License, version 2 or later.

To change the glibc version, replace the files with those of the new release, and list the needed files with:

```
python3 vendor_list.py <glibc>/localedata <uClibc-ng>/extra/locale/LOCALES en_US.UTF-8 C.UTF-8 C
```
