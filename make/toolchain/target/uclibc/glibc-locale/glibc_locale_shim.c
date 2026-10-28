/*
 * glibc locale emulation for the locale generators of uClibc-ng on macOS,
 * see glibc_locale_shim.h. The data comes from glibc_locale_data.c.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "glibc_locale_data.h"

/* POSIX classes in the order of the shim functions */
enum { C_ALNUM, C_ALPHA, C_BLANK, C_CNTRL, C_DIGIT, C_GRAPH, C_LOWER, C_PRINT,
       C_PUNCT, C_SPACE, C_UPPER, C_XDIGIT, NCLASSES };
static const char *const class_names[NCLASSES] = {
	"alnum", "alpha", "blank", "cntrl", "digit", "graph", "lower", "print",
	"punct", "space", "upper", "xdigit"
};

static int initialized;
static const struct glibc_shim_locale *cur_locale;
/* NULL: the locale selected by setlocale(LC_ALL) has no LC_CTYPE tables */
static const struct glibc_shim_ctype *cur_ctype;
static const struct glibc_shim_class *cur_class[NCLASSES];
static const struct glibc_shim_map *cur_toupper, *cur_tolower;
static char cur_locale_name[64];
static char cur_ctype_name[64];

static const struct glibc_shim_locale *find_locale(const char *name)
{
	unsigned int i;

	for (i = 0; i < glibc_shim_nlocales; i++)
		if (!strcmp(glibc_shim_locales[i].name, name))
			return &glibc_shim_locales[i];
	return NULL;
}

static const struct glibc_shim_ctype *find_ctype(const char *name)
{
	unsigned int i;

	for (i = 0; i < glibc_shim_nctypes; i++)
		if (!strcmp(glibc_shim_ctypes[i].name, name))
			return &glibc_shim_ctypes[i];
	return NULL;
}

static const struct glibc_shim_class *find_class(const char *name)
{
	unsigned int i;

	for (i = 0; cur_ctype && i < cur_ctype->nclasses; i++)
		if (!strcmp(cur_ctype->classes[i].name, name))
			return &cur_ctype->classes[i];
	return NULL;
}

static const struct glibc_shim_map *find_map(const char *name)
{
	unsigned int i;

	for (i = 0; cur_ctype && i < cur_ctype->nmaps; i++)
		if (!strcmp(cur_ctype->maps[i].name, name))
			return &cur_ctype->maps[i];
	return NULL;
}

static void select_ctype(const struct glibc_shim_ctype *ctype, const char *name)
{
	int i;

	cur_ctype = ctype;
	for (i = 0; i < NCLASSES; i++)
		cur_class[i] = find_class(class_names[i]);
	cur_toupper = find_map("toupper");
	cur_tolower = find_map("tolower");
	snprintf(cur_ctype_name, sizeof(cur_ctype_name), "%s", name);
}

static void select_locale(const struct glibc_shim_locale *locale, const char *name)
{
	cur_locale = locale;
	snprintf(cur_locale_name, sizeof(cur_locale_name), "%s", name);
}

/* like a program start with glibc: the C locale is active */
static void init(void)
{
	if (initialized)
		return;
	initialized = 1;
	select_locale(find_locale("C"), "C");
	select_ctype(find_ctype("C"), "C");
	if (!cur_locale || !cur_ctype) {
		fprintf(stderr, "glibc_locale_shim: no data for the C locale\n");
		exit(EXIT_FAILURE);
	}
}

/* the generators only query the tables of locales they selected for LC_CTYPE */
static const struct glibc_shim_ctype *ctype(void)
{
	init();
	if (!cur_ctype) {
		fprintf(stderr, "glibc_locale_shim: no LC_CTYPE tables for %s\n", cur_ctype_name);
		exit(EXIT_FAILURE);
	}
	return cur_ctype;
}

/*
 * Locale names are looked up as given (there is no alias or codeset
 * normalization). "" selects C instead of the environment's locale, so the
 * output does not depend on the build host.
 */
char *glibc_shim_setlocale(int category, const char *locale)
{
	const struct glibc_shim_locale *l;
	const struct glibc_shim_ctype *c;

	init();
	if (!locale)
		return category == LC_CTYPE ? cur_ctype_name : cur_locale_name;

	if (!strcmp(locale, "POSIX") || !*locale)
		locale = "C";
	l = find_locale(locale);
	c = find_ctype(locale);
	if (category == LC_CTYPE ? !c : !l)
		return NULL;

	if (category == LC_ALL || category == LC_CTYPE)
		select_ctype(c, locale);
	if (category != LC_CTYPE)
		select_locale(l, locale);
	return category == LC_CTYPE ? cur_ctype_name : cur_locale_name;
}

char *glibc_shim_nl_langinfo(int item)
{
	init();
	if (item < 0 || item >= GLIBC_SHIM_ITEMS)
		return "";
	return (char *) cur_locale->items[item].str;
}

static int in_class(const struct glibc_shim_class *cls, wint_t wc)
{
	unsigned int lo = 0, hi;

	if (!cls)
		return 0;
	hi = cls->count;
	while (lo < hi) {
		unsigned int mid = (lo + hi) / 2;

		if (wc < cls->ranges[mid].first)
			hi = mid;
		else if (wc > cls->ranges[mid].last)
			lo = mid + 1;
		else
			return 1;
	}
	return 0;
}

static wint_t map(const struct glibc_shim_map *m, wint_t wc)
{
	unsigned int lo = 0, hi;

	if (!m)
		return wc;
	hi = m->count;
	while (lo < hi) {
		unsigned int mid = (lo + hi) / 2;

		if (wc < m->pairs[mid].from)
			hi = mid;
		else if (wc > m->pairs[mid].from)
			lo = mid + 1;
		else
			return m->pairs[mid].to;
	}
	return wc;
}

static int is_class(int cls, wint_t wc)
{
	ctype();
	return in_class(cur_class[cls], wc);
}

int glibc_shim_iswalnum(wint_t wc)  { return is_class(C_ALNUM, wc); }
int glibc_shim_iswalpha(wint_t wc)  { return is_class(C_ALPHA, wc); }
int glibc_shim_iswblank(wint_t wc)  { return is_class(C_BLANK, wc); }
int glibc_shim_iswcntrl(wint_t wc)  { return is_class(C_CNTRL, wc); }
int glibc_shim_iswdigit(wint_t wc)  { return is_class(C_DIGIT, wc); }
int glibc_shim_iswgraph(wint_t wc)  { return is_class(C_GRAPH, wc); }
int glibc_shim_iswlower(wint_t wc)  { return is_class(C_LOWER, wc); }
int glibc_shim_iswprint(wint_t wc)  { return is_class(C_PRINT, wc); }
int glibc_shim_iswpunct(wint_t wc)  { return is_class(C_PUNCT, wc); }
int glibc_shim_iswspace(wint_t wc)  { return is_class(C_SPACE, wc); }
int glibc_shim_iswupper(wint_t wc)  { return is_class(C_UPPER, wc); }
int glibc_shim_iswxdigit(wint_t wc) { return is_class(C_XDIGIT, wc); }

wint_t glibc_shim_towupper(wint_t wc)
{
	ctype();
	return map(cur_toupper, wc);
}

wint_t glibc_shim_towlower(wint_t wc)
{
	ctype();
	return map(cur_tolower, wc);
}

/* wctype_t and wctrans_t are 1-based indexes into the current locale */
wctype_t glibc_shim_wctype(const char *name)
{
	const struct glibc_shim_ctype *c = ctype();
	unsigned int i;

	for (i = 0; i < c->nclasses; i++)
		if (!strcmp(c->classes[i].name, name))
			return i + 1;
	return 0;
}

int glibc_shim_iswctype(wint_t wc, wctype_t desc)
{
	const struct glibc_shim_ctype *c = ctype();

	if (!desc || desc > c->nclasses)
		return 0;
	return in_class(&c->classes[desc - 1], wc);
}

wctrans_t glibc_shim_wctrans(const char *name)
{
	const struct glibc_shim_ctype *c = ctype();
	unsigned int i;

	for (i = 0; i < c->nmaps; i++)
		if (!strcmp(c->maps[i].name, name))
			return i + 1;
	return 0;
}

wint_t glibc_shim_towctrans(wint_t wc, wctrans_t desc)
{
	const struct glibc_shim_ctype *c = ctype();

	if (!desc || desc > c->nmaps)
		return wc;
	return map(&c->maps[desc - 1], wc);
}
