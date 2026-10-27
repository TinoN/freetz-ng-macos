/*
 * Data of the glibc locale emulation, see glibc_locale_shim.h.
 * glibc_locale_data.c is generated from glibc's locale sources.
 */
#ifndef GLIBC_LOCALE_DATA_H
#define GLIBC_LOCALE_DATA_H

#include "glibc_locale_shim.h"

struct glibc_shim_string {
	const char *str;	/* may contain NULs, e.g. ALT_DIGITS */
	unsigned int len;
};

struct glibc_shim_locale {
	const char *name;
	struct glibc_shim_string items[GLIBC_SHIM_ITEMS];
};

struct glibc_shim_range {
	unsigned int first;
	unsigned int last;
};

struct glibc_shim_class {
	const char *name;
	const struct glibc_shim_range *ranges;
	unsigned int count;
};

struct glibc_shim_pair {
	unsigned int from;
	unsigned int to;
};

struct glibc_shim_map {
	const char *name;
	const struct glibc_shim_pair *pairs;
	unsigned int count;
};

struct glibc_shim_ctype {
	const char *name;
	const struct glibc_shim_class *classes;
	unsigned int nclasses;
	const struct glibc_shim_map *maps;
	unsigned int nmaps;
};

extern const struct glibc_shim_locale glibc_shim_locales[];
extern const unsigned int glibc_shim_nlocales;
extern const struct glibc_shim_ctype glibc_shim_ctypes[];
extern const unsigned int glibc_shim_nctypes;

#endif
