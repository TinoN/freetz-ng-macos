#!/usr/bin/env python3
# Port of parts of glibc 2.41 locale/programs (localedef),
# Copyright (C) 1995-2025 Free Software Foundation, Inc.
#
# This program is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation; version 2 of the License, or (at your option) any
# later version.
"""Emulate glibc 2.41's localedef for the values uClibc-ng's locale table
generators (extra/locale/gen_locale.c, gen_wctype.c, gen_wc8bit.c) query
from the build host's C library, so a macOS build produces the same tables
as a Linux (glibc) build.

usage: glibc_locale.py <localedata-dir> <out.json> <locales-file> [<ctype-locale>...]

<localedata-dir>  directory with glibc's "locales/" and "charmaps/" (files may
                  be gzip-compressed, e.g. Debian's /usr/share/i18n)
<locales-file>    uClibc-ng's extra/locale/LOCALES (or locales.txt):
                  "name codeset" lines
<ctype-locale>    locale name (e.g. en_US.UTF-8, C.UTF-8, C) to emit LC_CTYPE
                  class and mapping tables for

Each LOCALES entry "name codeset" is compiled as
"localedef -i <name without .codeset> -f <codeset> <name>" would compile it;
entries whose source locale does not exist are left out (as setlocale() fails
on a glibc host that does not have them).  The output has the schema of
tools/ref_extract.py:

  {"locales": {name: {"items": {ITEM: hex(bytes as nl_langinfo() returns)}}},
   "ctype":   {name: {"classes": {class: [[first, last], ...]},
                      "maps":    {map: [[cp, mapped], ...]}}}}

plus the entry "C" with glibc's built-in C/POSIX locale.

The parser is a port of glibc-2.41 locale/programs/{linereader,charmap,
locfile,ld-ctype,ld-numeric,ld-monetary,ld-time,ld-messages}.c, including
their quirks, restricted to what affects these values.  Python 3.9, stdlib.
"""

import bisect
import gzip
import json
import os
import re
import sys

# ---------------------------------------------------------------------------
# categories (glibc's bits/locale.h numbering)

LC_CTYPE, LC_NUMERIC, LC_TIME, LC_COLLATE, LC_MONETARY, LC_MESSAGES = range(6)
SECTIONS = {
    "LC_CTYPE": 0, "LC_NUMERIC": 1, "LC_TIME": 2, "LC_COLLATE": 3,
    "LC_MONETARY": 4, "LC_MESSAGES": 5, "LC_PAPER": 7, "LC_NAME": 8,
    "LC_ADDRESS": 9, "LC_TELEPHONE": 10, "LC_MEASUREMENT": 11,
    "LC_IDENTIFICATION": 12,
}
ALL_LOCALES = sum(1 << c for c in SECTIONS.values())
# the categories this converter implements; the others are skipped
HANDLED = (1 << LC_CTYPE | 1 << LC_NUMERIC | 1 << LC_TIME | 1 << LC_MONETARY
           | 1 << LC_MESSAGES)

RANGE = 0x2FFFF          # code point range of the ctype tables (ref_extract.py)


class LocaleError(Exception):
    """A fatal localedef error: no output for this locale."""


# ---------------------------------------------------------------------------
# keywords of locfile-kw.gperf (all have symname_or_ident == 0)

KEYWORDS = frozenset("""
escape_char comment_char repertoiremap include LC_CTYPE END copy upper lower
alpha digit outdigit alnum space cntrl punct graph print xdigit blank charclass
class charconv toupper tolower map translit_start translit_end translit_ignore
default_missing LC_COLLATE codepoint_collation coll_weight_max section-symbol
collating-element collating-symbol symbol-equivalence script order_start
order_end from forward backward position UNDEFINED IGNORE reorder-after
reorder-end reorder-sections-after reorder-sections-end define undef ifdef
else elifdef elifndef endif LC_MONETARY int_curr_symbol currency_symbol
mon_decimal_point mon_thousands_sep mon_grouping positive_sign negative_sign
int_frac_digits frac_digits p_cs_precedes p_sep_by_space n_cs_precedes
n_sep_by_space p_sign_posn n_sign_posn int_p_cs_precedes int_p_sep_by_space
int_n_cs_precedes int_n_sep_by_space int_p_sign_posn int_n_sign_posn
duo_int_curr_symbol duo_currency_symbol duo_int_frac_digits duo_frac_digits
duo_p_cs_precedes duo_p_sep_by_space duo_n_cs_precedes duo_n_sep_by_space
duo_int_p_cs_precedes duo_int_p_sep_by_space duo_int_n_cs_precedes
duo_int_n_sep_by_space duo_p_sign_posn duo_n_sign_posn duo_int_p_sign_posn
duo_int_n_sign_posn uno_valid_from uno_valid_to duo_valid_from duo_valid_to
conversion_rate LC_NUMERIC decimal_point thousands_sep grouping LC_TIME abday
day week abmon mon d_t_fmt d_fmt t_fmt am_pm t_fmt_ampm era era_year
era_d_fmt era_d_t_fmt era_t_fmt alt_digits first_weekday first_workday
cal_direction timezone date_fmt alt_mon ab_alt_mon LC_MESSAGES yesexpr noexpr
yesstr nostr LC_PAPER height width LC_NAME name_fmt name_gen name_mr name_mrs
name_miss name_ms LC_ADDRESS postal_fmt country_name country_post country_ab2
country_ab3 country_num country_car country_isbn lang_name lang_ab lang_term
lang_lib LC_TELEPHONE tel_int_fmt tel_dom_fmt int_select int_prefix
LC_MEASUREMENT measurement LC_IDENTIFICATION title source address contact
email tel fax language territory audience application abbreviation revision
date category
""".split())

# token kinds that are not keywords start with "_"
ELLIPSES = ("_ell2", "_ell3", "_ell4", "_ell2_2", "_ell4_2")

# the ISO C classes in the order of ctype_startup() (= bit positions)
STD_CLASSES = ("upper", "lower", "alpha", "digit", "xdigit", "space", "print",
               "graph", "blank", "cntrl", "punct", "alnum")
# "class" may be followed by these class keywords (tok_upper ... tok_blank)
CLASS_KW_UPPER_TO_BLANK = STD_CLASSES[:9]

EOF = -1
NL = 10
SPACE = frozenset(b" \t\n\v\f\r")
DIGIT = frozenset(b"0123456789")
XDIGIT = frozenset(b"0123456789abcdefABCDEF")
IDENT_STOP = frozenset(b" \t\n\v\f\r\";<,")
HEXBYTES = frozenset(b"0123456789abcdefABCDEFU>")

# fast paths of the tokenizer; each is only used where it cannot change the
# result of the character by character port
_WS_RUN = re.compile(rb"[ \t\v\f\r]*")
_USYM = re.compile(rb"U([0-9A-Fa-f]{4}|[0-9A-Fa-f]{8})>")
_RUNS = {}


def _runs(esc):
    """regexes for identifier and plain string runs not containing ESC"""
    r = _RUNS.get(esc)
    if r is None:
        e = re.escape(bytes([esc]))
        r = _RUNS[esc] = (re.compile(rb"[^ \t\n\v\f\r\";<," + e + rb"]*"),
                          re.compile(rb"[^\"<\n\x80-\xff" + e + rb"]*"))
    return r


# ---------------------------------------------------------------------------
# linereader.c

class Reader:
    """Port of lr_create/lr_next/lr_getc/lr_ungetc/lr_ungetn/lr_ignore_rest/
    lr_token.  Strings are returned charmap independent as a tuple of units:
    int (a byte < 0x80 that stands for itself), ("u", code point) for <Uxxxx>
    and UTF-8 sequences, ("s", name) for other symbolic names, or None for an
    illegal string."""

    def __init__(self, data):
        parts = data.split(b"\n")
        self.lines = [p + b"\n" for p in parts[:-1]]
        if parts[-1]:
            self.lines.append(parts[-1])
        self.escape = 0x5C
        self.comment = 0x23
        self.continued = []
        self.bufno = -1
        if not self.lines:
            self.buf, self.bufact, self.idx = b"", 0, 0
            return
        self._load(0, 0x5C)              # lr_create: always '\\'

    def _load(self, n, esc):
        line = self.lines[n]
        k = len(line)
        if k > 1 and line[k - 2] == esc and line[k - 1] == NL:
            k -= 2
        self.buf = line[:k]
        self.bufact = k
        self.idx = 0
        self.bufno = n
        self.continued.append(k > 0 and line[k - 1] != NL)

    def next_line(self):
        n = self.bufno + 1
        if n >= len(self.lines):
            return -1
        self._load(n, self.escape)
        return 0

    def getc(self):
        if self.idx == self.bufact:
            if self.bufact != 0:
                if self.next_line() < 0:
                    return EOF
            if self.bufact == 0:
                return EOF
        c = self.buf[self.idx]
        self.idx += 1
        return c

    def ungetc(self, ch):
        if self.idx == 0:
            return
        if ch != EOF:
            self.idx -= 1

    def ungetn(self, n):
        if self.idx >= n:
            self.idx -= n

    def ignore_rest(self):
        while self.bufact > 0 and self.buf[self.bufact - 1] != NL:
            if self.next_line() < 0:
                break
        self.idx = self.bufact

    def token(self):
        while True:
            while True:
                self.idx = _WS_RUN.match(self.buf, self.idx).end()
                ch = self.getc()
                if ch == EOF:
                    return ("_eof", None, self.bufno, self.bufno)
                if ch == NL:
                    return ("_eol", None, self.bufno, self.bufno)
                if ch not in SPACE:
                    break
            if ch != self.comment:
                break
            if self.buf[self.bufact - 1] != NL:
                self.idx = self.bufact
                continue
            self.ignore_rest()
            return ("_eol", None, self.bufno, self.bufno)
        start = self.bufno
        kind, val = self._token(ch)
        return (kind, val, start, self.bufno)

    def _token(self, ch):
        if ch == self.escape:
            return self._toplvl_escape()
        if ch == 0x2E:
            rest = self.buf[self.idx:self.idx + 10]
            for pat, kind in ((b"...(2)....", "_ell4_2"), (b"...", "_ell4"),
                              (b"..", "_ell3"), (b".(2)..", "_ell2_2"),
                              (b".", "_ell2")):
                if rest.startswith(pat):
                    self.idx += len(pat)
                    return kind, None
        if ch == 0x3C:
            return self._symname()
        if ch in DIGIT:
            num = ch - 48
            while True:
                ch = self.getc()
                if ch == EOF or ch not in DIGIT:
                    break
                num = num * 10 + ch - 48
            self.ungetn(1)
            return "_num", num
        if ch == 0x3B:
            return "_semi", None
        if ch == 0x2C:
            return "_comma", None
        if ch == 0x28:
            return "_open", None
        if ch == 0x29:
            return "_close", None
        if ch == 0x22:
            return "_str", self._string()
        if ch == 0x2D:
            ch = self.getc()
            if ch == 0x31:
                return "_minus1", None
            self.ungetn(2)
        elif ch >= 0x80:
            wc = self._utf8(ch)
            if wc is None:
                return "_err", None
            return "_ucs4", wc
        return self._ident()

    def _toplvl_escape(self):
        out = bytearray()
        while True:
            base = 8
            ch = self.getc()
            if ch == 0x64:
                base = 10
                ch = self.getc()
            elif ch == 0x78:
                base = 16
                ch = self.getc()
            vals = []
            for _ in range(2):
                if ch == EOF or not ((ch in XDIGIT) if base == 16
                                     else 0x30 <= ch < 0x30 + base):
                    while ch != EOF and ch not in SPACE:
                        ch = self.getc()
                    return "_err", None
                vals.append(ch - 48 if ch in DIGIT else (ch | 0x20) - 0x61 + 10)
                ch = self.getc()
            byte = vals[0] * base + vals[1]
            if base != 16 and ch != EOF and ch in DIGIT:
                byte = byte * base + ch - 48
                ch = self.getc()
            out.append(byte & 0xFF)
            if not (ch == self.escape and len(out) < 16):
                break
        self.ungetn(1)
        return "_charcode", bytes(out)

    def _symname(self):
        if self.escape not in HEXBYTES:
            m = _USYM.match(self.buf, self.idx)
            if m:
                self.idx = m.end()
                return "_ucs4", int(m.group(1), 16)
        j = self.buf.find(b">", self.idx)
        if j >= 0 and self.buf.find(bytes([self.escape]), self.idx, j) < 0 \
                and self.buf.find(b"\n", self.idx, j) < 0:
            # no escape character and no newline before the '>'
            name = self.buf[self.idx:j + 1]
            self.idx = j + 1
        else:
            name = self._symname_slow()
        act = len(name)
        if name[0] == 0x55 and act in (6, 10) \
                and all(c in XDIGIT for c in name[1:act - 1]):
            return "_ucs4", int(name[1:act - 1], 16)
        return "_bsym", name[:act - 1].decode("latin-1")

    def _symname_slow(self):
        name = bytearray()
        while True:
            ch = self.getc()
            if ch == self.escape:
                c2 = self.getc()
                name.append(c2 & 0xFF)
                if c2 == NL:
                    ch = NL
            else:
                if ch == EOF:            # C would loop forever here
                    name.append(0x3E)
                    break
                name.append(ch)
            if ch == 0x3E or ch == NL:
                break
        return bytes(name)

    def _ident(self):
        name = bytearray([self.buf[self.idx - 1]])
        end = _runs(self.escape)[0].match(self.buf, self.idx).end()
        name += self.buf[self.idx:end]
        self.idx = end
        while True:
            ch = self.getc()
            if ch == EOF or ch in IDENT_STOP:
                break
            if ch == self.escape:
                ch = self.getc()
                if ch == NL or ch == EOF:
                    break
            name.append(ch)
        self.ungetc(ch)
        s = name.decode("latin-1")
        if s in KEYWORDS:
            return s, None
        return "_ident", s

    def _utf8(self, ch1):
        def trailing(c):
            return c >= 0 and (c & 0xC0) == 0x80
        if ch1 < 0xC2:
            return None
        ch2 = self.getc()
        if not trailing(ch2):
            return None
        if ch1 <= 0xDF:
            r = ((ch1 & 0x1F) << 6) | (ch2 & 0x3F)
            return r if r >= 0x80 else None
        ch3 = self.getc()
        if not trailing(ch3) or ch1 < 0xE0:
            return None
        if ch1 <= 0xEF:
            r = ((ch1 & 0x0F) << 12) | ((ch2 & 0x3F) << 6) | (ch3 & 0x3F)
            return r if r >= 0x800 else None
        ch4 = self.getc()
        if not trailing(ch4) or ch1 < 0xF0 or ch1 > 0xF4:
            return None
        r = (((ch1 & 0x07) << 18) | ((ch2 & 0x3F) << 12) | ((ch3 & 0x3F) << 6)
             | (ch4 & 0x3F))
        return r if r >= 0x10000 else None

    def _string(self):
        # get_string() with translate_strings == 1
        units = []
        illegal = False
        plain = _runs(self.escape)[1]
        while True:
            end = plain.match(self.buf, self.idx).end()
            if end > self.idx:
                units.extend(self.buf[self.idx:end])
                self.idx = end
            ch = self.getc()
            if ch == 0x22 or ch == NL or ch == EOF:
                break
            if ch != 0x3C:
                if ch == self.escape:
                    ch = self.getc()
                    if ch >= 0x80:
                        illegal = True
                        break
                    if ch == NL or ch == EOF:
                        break
                    units.append(ch)
                elif ch < 0x80:
                    units.append(ch)
                else:
                    wc = self._utf8(ch)
                    if wc is None:
                        illegal = True
                        break
                    units.append(("u", wc))
                continue
            j = self.buf.find(b">", self.idx)
            if j >= 0 and self.buf.find(bytes([self.escape]), self.idx, j) < 0 \
                    and self.buf.find(b"\n", self.idx, j) < 0:
                name = self.buf[self.idx:j]
                self.idx = j + 1
            else:
                name = bytearray()
                while True:
                    ch = self.getc()
                    if ch == 0x3E or ch == NL or ch == EOF:
                        break
                    if ch == self.escape:
                        ch = self.getc()
                        if ch == NL or ch == EOF:
                            break
                    name.append(ch)
                if ch == NL or ch == EOF:
                    break
            if not name:
                illegal = True
                continue
            if name[0] == 0x55 and len(name) in (5, 9) \
                    and all(c in XDIGIT for c in name[1:]):
                units.append(("u", int(name[1:], 16)))
                continue
            units.append(("s", name.decode("latin-1")))
        if ch == NL or ch == EOF:
            illegal = True
        return None if illegal else tuple(units)


class TokenFile:
    """A locale source file tokenized once.  Each token is
    (kind, value, first buffer, last buffer); the buffer numbers let Cursor
    emulate lr_ignore_rest() on the cached stream."""

    def __init__(self, path, data):
        self.path = path
        r = Reader(data)
        toks = []
        top = True
        stmt_start = True
        while True:
            t = r.token()
            kind = t[0]
            if kind == "_eof":
                toks.append(("_eof", None, len(r.lines) + 1, len(r.lines) + 1))
                break
            toks.append(t)
            if stmt_start and top and kind in ("escape_char", "comment_char"):
                # locfile_read(): the directive applies to the following lines
                arg = r.token()
                toks.append(arg)
                if arg[0] == "_ident" and len(arg[1]) == 1:
                    if kind == "escape_char":
                        r.escape = ord(arg[1])
                    else:
                        r.comment = ord(arg[1])
                r.ignore_rest()
                stmt_start = True
                continue
            if stmt_start:
                if top and kind in SECTIONS:
                    top = False
                elif not top and kind == "END":
                    top = True
            stmt_start = kind == "_eol"
        self.toks = toks
        # lr_ignore_rest() after a token ending in buffer b continues to the
        # end of b's logical line; the next token is the first one starting
        # in a later buffer
        cont = r.continued
        nbuf = len(cont)
        last = list(range(nbuf + 1))
        for b in range(nbuf - 1, -1, -1):
            if cont[b]:
                last[b] = last[b + 1] if b + 1 < nbuf else b
        starts = [t[2] for t in toks]
        first_after = [0] * (nbuf + 1)
        i = 0
        for b in range(nbuf + 1):
            while i < len(starts) and starts[i] <= b:
                i += 1
            first_after[b] = i
        self.skip = [first_after[last[min(t[3], nbuf)]] for t in toks]
        self.skip[-1] = len(toks) - 1                  # EOF stays
        self.skip_first = first_after[last[0]] if nbuf else 0


class Cursor:
    __slots__ = ("tf", "toks", "pos")

    def __init__(self, tf, pos=0):
        self.tf = tf
        self.toks = tf.toks
        self.pos = pos

    def next(self):
        t = self.toks[self.pos]
        if self.pos < len(self.toks) - 1:
            self.pos += 1
        return t

    def ignore_rest(self):
        pos = self.pos
        if pos == 0:
            target = self.tf.skip_first
        else:
            target = self.tf.skip[pos - 1]
        if target > pos:
            self.pos = min(target, len(self.toks) - 1)


# ---------------------------------------------------------------------------
# charmap.c

HEXSET = frozenset("0123456789abcdefABCDEF")


class CodeMap(dict):
    """Code point -> bytes for the charmap names "U%08X".  Multibyte ranges
    (<Uxxxx>..<Uyyyy>) are kept as arithmetic progressions instead of being
    expanded; Charmap only does that when they cannot conflict with other
    definitions, so lookups give the same result as the expanded table."""

    __slots__ = ("los", "rng")

    def __init__(self):
        dict.__init__(self)
        self.los = []
        self.rng = []

    def _range(self, wc):
        i = bisect.bisect_right(self.los, wc) - 1
        if i >= 0:
            lo, step, count, base, nb = self.rng[i]
            k, r = divmod(wc - lo, step)
            if r == 0 and k < count:
                return (base + k).to_bytes(nb, "big")
        return None

    def get(self, wc, default=None):
        b = dict.get(self, wc)
        if b is None and self.rng:
            b = self._range(wc)
        return default if b is None else b

    def __contains__(self, wc):
        return dict.__contains__(self, wc) or (bool(self.rng) and self._range(wc) is not None)

    def __missing__(self, wc):
        b = self._range(wc) if self.rng else None
        if b is None:
            raise KeyError(wc)
        return b


class Charmap:
    """The parts of struct charmap_t that matter here: code_set_name, the
    name table (charmap_find_value) and the byte table (charmap_find_symbol),
    both keeping the first definition."""

    def __init__(self, name, data):
        self.file_name = name
        if not self._load(data, True):
            self._load(data, False)
        if self.code_set_name is None:
            self.code_set_name = os.path.basename(name)

    def _load(self, data, lazy):
        self.code_set_name = None
        self.mb_cur_max = 0
        self.mb_cur_min = 0
        self.u2b = CodeMap()     # code point -> bytes, for the names "U%08X"
        self.names = {}          # other names -> (bytes, ucs4 or None)
        self._byte1 = {}         # one byte sequences -> (bytes, ucs4)
        self._order = []         # longer sequences in definition order:
        #                          (bytes, ucs4) or a lazy range (lo, step,
        #                          count, base, nb)
        self._by_bytes = None
        self._lazy = lazy
        self._parse(data)
        if not lazy:
            return True
        # lazy ranges are only exact if no code point is defined twice
        rng = sorted(e for e in self._order if len(e) == 5)
        keys = sorted(dict.keys(self.u2b))
        end = -1
        for lo, step, count, base, nb in rng:
            last = lo + (count - 1) * step
            if lo <= end:
                return False
            i = bisect.bisect_left(keys, lo)
            if i < len(keys) and keys[i] <= last:
                return False
            end = last
        self.u2b.los = [r[0] for r in rng]
        self.u2b.rng = rng
        return True

    def by_bytes(self, b):
        """charmap_find_symbol(): -> (bytes, ucs4) or None"""
        if len(b) == 1:
            return self._byte1.get(b)
        if self._by_bytes is None:
            d = {}
            for e in self._order:
                if len(e) == 5:
                    lo, step, count, base, nb = e
                    for k in range(count):
                        seq = (base + k).to_bytes(nb, "big")
                        d.setdefault(seq, (seq, lo + k * step))
                else:
                    d.setdefault(e[0], e)
            self._by_bytes = d
        return self._by_bytes.get(b)

    def _add(self, name, b, ucs4):
        if len(name) == 9 and name[0] == "U" and ucs4 is not None:
            self.u2b.setdefault(ucs4, b)
        else:
            self.names.setdefault(name, (b, ucs4))
        if len(b) == 1:
            self._byte1.setdefault(b, (b, ucs4))
        else:
            self._order.append((b, ucs4))

    @staticmethod
    def _ucs4(name):
        # charmap_new_char(): `Uxxxx', `Uxxxxxxxx', `Pxxxx', `Pxxxxxxxx'
        if name[:1] in ("U", "P") and len(name) in (5, 9) and set(name[1:]) <= HEXSET:
            v = int(name[1:], 16)
            if v < 0x80000000:
                return v
        return None

    def _new_char(self, seq, from_, to, decimal, step):
        if to is None:
            self._add(from_, seq, self._ucs4(from_))
            return
        if len(from_) != len(to):
            return
        n = len(from_)
        digits = "0123456789" if decimal else "0123456789abcdefABCDEF"
        i = n - 1
        while i >= 0 and from_[i] in digits:
            i -= 1
        prefix = i + 1
        if i == n - 1 or from_[:prefix] != to[:prefix]:
            return
        try:
            lo = int(from_[prefix:], 10 if decimal else 16)
            hi = int(to[prefix:], 10 if decimal else 16)
        except ValueError:
            return
        if lo > hi:
            return
        nb = len(seq)
        base = int.from_bytes(seq, "big")
        limit = 1 << (8 * nb)
        pre = from_[:prefix]
        width = n - prefix
        fast = pre == "U" and width == 8 and not decimal
        fmt = "%s%0" + str(width) + ("d" if decimal else "X")
        u2b = self.u2b
        if fast and nb > 1 and self._lazy:
            count = min(len(range(lo, hi + 1, step)), limit - base)
            if count > 0:
                self._order.append((lo, step, count, base, nb))
            return
        for k, cnt in enumerate(range(lo, hi + 1, step)):
            v = base + k
            if v >= limit:
                return           # "resulting bytes for range not representable"
            b = v.to_bytes(nb, "big")
            if fast:
                u2b.setdefault(cnt, b)
                if nb == 1:
                    self._byte1.setdefault(b, (b, cnt))
                else:
                    self._order.append((b, cnt))
            else:
                name = fmt % (pre, cnt)
                self._add(name, b, self._ucs4(name))

    def _parse(self, data):
        # Line based port of parse_charmap() up to `END CHARMAP' (the WIDTH
        # sections are not needed).
        lines = data.split(b"\n")
        esc = b"\\"
        comment = b"#"
        state = 1
        i = 0
        n = len(lines)
        ws = b" \t\r\v\f"
        while i < n:
            line = lines[i]
            first = i == 0
            i += 1
            s = line.lstrip(ws) if line[:1] in (b" ", b"\t") else line
            if not s.strip(ws) or s.startswith(comment):
                # lr_token(): a comment only hides its physical line
                continue
            e = b"\\" if first else esc
            while line.endswith(e) and i < n:      # lr_next() continuation
                line = line[:-1] + lines[i]
                i += 1
                s = line.lstrip(ws)
            if state == 2:
                m = fast.match(s)
                if m:
                    bs = bytes.fromhex(m.group(2).replace(escx, b"").decode())
                    if self.mb_cur_min <= len(bs) <= self.mb_cur_max:
                        wc = int(m.group(1), 16)
                        self.u2b.setdefault(wc, bs)
                        if len(bs) == 1:
                            self._byte1.setdefault(bs, (bs, wc))
                        else:
                            self._order.append((bs, wc))
                    continue
                if re.match(rb"END[ \t]+CHARMAP", s):
                    break
                m = entry.match(s)
                if not m:
                    continue
                from_ = self._norm(m.group(1))
                to = self._norm(m.group(3)) if m.group(3) is not None else None
                bs = bytearray()
                for c in charcode.findall(m.group(4)):
                    if c[:1] == b"x":
                        bs.append(int(c[1:], 16))
                    elif c[:1] == b"d":
                        bs.append(int(c[1:], 10) & 0xFF)
                    else:
                        v = (c[0] - 48) * 8 + (c[1] - 48)
                        if len(c) == 3:
                            v = v * 8 + c[2] - 48
                        bs.append(v & 0xFF)
                if not (self.mb_cur_min <= len(bs) <= self.mb_cur_max):
                    continue
                ell = m.group(2)
                step = 2 if ell in (b"....(2)....", b"..(2)..") else 1
                # decimal_ellipsis is "ellipsis != tok_ellipsis2" in C, where
                # ellipsis still holds tok_ellipsis2_2 for `..(2)..'
                self._new_char(bytes(bs), from_, to, ell != b"..", step)
                continue
            m = re.match(rb"<(code_set_name|mb_cur_max|mb_cur_min|escape_char|"
                         rb"comment_char|repertoiremap)>[ \t]+([^ \t\r\v\f\";<,]+)", s)
            if m:
                key, val = m.group(1), m.group(2)
                if key == b"code_set_name":
                    self.code_set_name = val.decode("latin-1")
                elif key in (b"mb_cur_max", b"mb_cur_min"):
                    if val.isdigit() and int(val) >= 1:
                        setattr(self, key.decode(), int(val))
                elif key == b"escape_char" and len(val) == 1:
                    esc = val
                elif key == b"comment_char" and len(val) == 1:
                    comment = val
                continue
            if re.match(rb"CHARMAP(\s|$)", s):
                if self.mb_cur_max == 0:
                    self.mb_cur_max = 1
                if self.mb_cur_min == 0:
                    self.mb_cur_min = self.mb_cur_max
                state = 2
                e2 = re.escape(esc)
                escx = esc + b"x"
                fast = re.compile(rb"<U([0-9A-Fa-f]{4}|[0-9A-Fa-f]{8})>[ \t]+((?:"
                                  + e2 + rb"x[0-9a-fA-F]{2})+)")
                entry = re.compile(
                    rb"<([^>]*)>[ \t]*(?:(\.\.\.\.\(2\)\.\.\.\.|\.\.\.\.|\.\.\.|\.\.\(2\)\.\.|\.\.)"
                    rb"[ \t]*<([^>]*)>[ \t]*)?((?:" + e2 +
                    rb"(?:x[0-9a-fA-F]{2}|d[0-9]{2,3}|[0-7][0-7][0-9]?))+)")
                charcode = re.compile(e2 + rb"(x[0-9a-fA-F]{2}|d[0-9]{2,3}|[0-7][0-7][0-9]?)")

    @staticmethod
    def _norm(name):
        # get_symname(): <Uxxxx> and <Uxxxxxxxx> become tok_ucs4 -> "U%08X"
        s = name.decode("latin-1")
        if s[:1] == "U" and len(s) in (5, 9) and set(s[1:]) <= HEXSET:
            return "U%08X" % int(s[1:], 16)
        return s


def read_file(path):
    for p in (path, path + ".gz"):
        if os.path.isfile(p):
            with open(p, "rb") as f:
                data = f.read()
            if p.endswith(".gz"):
                data = gzip.decompress(data)
            return data
    return None


# ---------------------------------------------------------------------------
# per-category data (struct locale_*_t)

class Ctype:
    def __init__(self):
        self.classnames = list(STD_CLASSES)
        self.classes = {n: set() for n in STD_CLASSES}
        self.class_done = set()
        self.mapnames = ["toupper", "tolower"]
        self.maps = {"toupper": {}, "tolower": {}}
        self.tomap_done = set()
        self.outdigits = []          # mboutdigits: bytes or None
        self.translit = {}           # single character "from" -> alternatives
        self.has_translit = False
        self.includes = []
        self.tignore = []            # most recent first


class Time:
    ARRAYS = {"abday": (7, 7), "day": (7, 7), "abmon": (12, 12),
              "mon": (12, 12), "am_pm": (2, 2), "alt_digits": (0, 100),
              "alt_mon": (12, 12), "ab_alt_mon": (12, 12)}
    STRS = ("d_t_fmt", "d_fmt", "t_fmt", "t_fmt_ampm", "era_year",
            "era_d_t_fmt", "era_d_fmt", "era_t_fmt", "timezone", "date_fmt")
    INTS = ("first_weekday", "first_workday", "cal_direction")

    def __init__(self):
        for k, (_, mx) in self.ARRAYS.items():
            setattr(self, k, [None] * mx)
            setattr(self, k + "_defined", False)
        for k in self.STRS:
            setattr(self, k, None)
        for k in self.INTS:
            setattr(self, k, 0)
        self.era = []


class Numeric:
    def __init__(self):
        self.decimal_point = None
        self.thousands_sep = None
        self.decimal_point_wc = 0
        self.thousands_sep_wc = 0
        self.grouping = None
        self.grouping_len = 0


MON_STRS = ("int_curr_symbol", "currency_symbol", "positive_sign",
            "negative_sign", "duo_int_curr_symbol", "duo_currency_symbol")
MON_STRS_WC = ("mon_decimal_point", "mon_thousands_sep")
MON_INTS = (
    "int_frac_digits", "frac_digits", "p_cs_precedes", "p_sep_by_space",
    "n_cs_precedes", "n_sep_by_space", "p_sign_posn", "n_sign_posn",
    "int_p_cs_precedes", "int_p_sep_by_space", "int_n_cs_precedes",
    "int_n_sep_by_space", "int_p_sign_posn", "int_n_sign_posn",
    "duo_int_frac_digits", "duo_frac_digits", "duo_p_cs_precedes",
    "duo_p_sep_by_space", "duo_n_cs_precedes", "duo_n_sep_by_space",
    "duo_p_sign_posn", "duo_n_sign_posn", "duo_int_p_cs_precedes",
    "duo_int_p_sep_by_space", "duo_int_n_cs_precedes",
    "duo_int_n_sep_by_space", "duo_int_p_sign_posn", "duo_int_n_sign_posn")
MON_VALID = ("uno_valid_from", "uno_valid_to", "duo_valid_from", "duo_valid_to")


class Monetary:
    def __init__(self):
        for k in MON_STRS + MON_STRS_WC:
            setattr(self, k, None)
        self.mon_decimal_point_wc = 0
        self.mon_thousands_sep_wc = 0
        self.mon_grouping = None
        self.mon_grouping_len = 0
        for k in MON_INTS:
            setattr(self, k, -2)
        for k in MON_VALID:
            setattr(self, k, 0)


class Messages:
    def __init__(self):
        self.yesexpr = self.noexpr = self.yesstr = self.nostr = None


class Loc:
    """struct localedef_t"""

    def __init__(self, name):
        self.name = name
        self.needed = 0
        self.avail = 0
        self.data = {}
        self.copy_name = {}


# ---------------------------------------------------------------------------
# one localedef run

class Run:
    def __init__(self, conv, charmap, need_classes):
        self.conv = conv
        self.cm = charmap
        self.need_classes = need_classes
        self.locales = []
        self.byname = {}

    # localedef.c ------------------------------------------------------------

    def add_to_readlist(self, cat, name, generate):
        loc = self.byname.get(name)
        if loc is None:
            loc = Loc(name)
            self.byname[name] = loc
            self.locales.append(loc)
        if generate and loc.needed & (1 << cat) and not loc.avail & (1 << cat):
            raise LocaleError("circular dependencies between locale definitions")
        loc.needed |= 1 << cat
        return loc

    def load_locale(self, cat, name):
        loc = self.add_to_readlist(cat, name, True)
        if not loc.avail & (1 << cat) and self.locfile_read(loc) != 0:
            raise LocaleError("cannot open locale definition file `%s'" % name)
        return loc

    def find_locale(self, cat, name):
        loc = self.add_to_readlist(cat, name, False)
        if not loc.avail & (1 << cat) and self.locfile_read(loc) != 0:
            raise LocaleError("cannot open locale definition file `%s'" % name)
        return loc

    # locfile.c --------------------------------------------------------------

    def locfile_read(self, loc):
        tf = self.conv.tokens(loc.name)
        if tf is None:
            return 1
        mask = loc.needed & ~loc.avail
        not_here = ALL_LOCALES
        cur = Cursor(tf)
        while True:
            t = cur.next()
            k = t[0]
            if k == "_eof":
                break
            if k == "_eol":
                continue
            if k in ("escape_char", "comment_char", "repertoiremap"):
                cur.next()
            elif k in SECTIONS:
                cat = SECTIONS[k]
                bit = 1 << cat
                ignore = not (mask & bit)
                if cat == LC_CTYPE:
                    self.ctype_read(cur, loc, ignore)
                elif cat == LC_NUMERIC and not ignore:
                    self.numeric_read(cur, loc)
                elif cat == LC_TIME and not ignore:
                    self.time_read(cur, loc)
                elif cat == LC_MONETARY and not ignore:
                    self.monetary_read(cur, loc)
                elif cat == LC_MESSAGES and not ignore:
                    self.messages_read(cur, loc)
                else:
                    skip_category(cur)
                loc.avail |= mask & bit
                not_here ^= bit
                continue
            cur.ignore_rest()
        loc.avail |= not_here
        return 0

    def handle_copy(self, cur, loc, cat, ignore):
        t = cur.next()
        if t[0] == "_str" and not ignore:
            name = self.ascii(t)
            if name is not None:
                self.add_to_readlist(cat, name, True)
                loc.copy_name[cat] = name
        cur.ignore_rest()
        while True:
            t = cur.next()
            if t[0] in ("END", "_eof"):
                break
            cur.ignore_rest()
        if t[0] != "_eof":
            cur.next()
            cur.ignore_rest()

    # strings ----------------------------------------------------------------

    def string(self, t, loc):
        """get_string() result for a "_str" token: (mb bytes, wide tuple)
        or (None, None) if the string is illegal.  LOC is the locale used for
        transliteration (NULL in LC_CTYPE)."""
        units = t[1]
        if units is None:
            return None, None
        cm = self.cm
        out = bytearray()
        wcs = []
        for u in units:
            if u.__class__ is int:
                out.append(u)
                wcs.append(u)
                continue
            if u[0] == "u":
                wc = u[1]
                b = cm.u2b.get(wc)
                if b is not None:
                    out += b
                else:
                    tr = self.translit_codepoint(loc, wc) if loc is not None else None
                    if tr is None:
                        return None, None
                    for c in tr:
                        out += cm.u2b[c]
                wcs.append(wc)
            else:
                seq = cm.names.get(u[1])
                if seq is None:
                    return None, None
                out += seq[0]
                wcs.append(seq[1])
        return bytes(out), tuple(wcs)

    def ascii(self, t):
        mb, _ = self.string(t, None)
        return None if mb is None else mb.decode("latin-1")

    def translit_codepoint(self, loc, wc):
        # translate_unicode_codepoint(): load the CTYPE data now if needed
        if not loc.avail & (1 << LC_CTYPE):
            old = loc.needed
            loc.needed = 0
            loc = self.load_locale(LC_CTYPE, loc.name)
            loc.needed = old
        if loc.avail & (1 << LC_CTYPE):
            return self.find_translit(loc, wc)
        return None

    def find_translit(self, loc, wc):
        ct = loc.data.get(LC_CTYPE)
        if ct is None:
            return None
        result = None
        if ct.has_translit:
            result = self.find_translit2(ct, wc)
        if result is None:
            for inc in ct.includes:
                # find_locale (CTYPE_LOCALE, ...): CTYPE_LOCALE is the bit
                # mask 1, i.e. it really asks for category 1 (LC_NUMERIC);
                # the include statement made LC_CTYPE needed.
                il = self.add_to_readlist(LC_NUMERIC, inc, False)
                il.needed |= 1 << LC_CTYPE
                if il.needed & ~il.avail & ((1 << LC_NUMERIC) | (1 << LC_CTYPE)):
                    if self.locfile_read(il) != 0:
                        raise LocaleError("cannot open locale definition file `%s'" % inc)
                result = self.find_translit(il, wc)
                if result is not None:
                    break
        return result

    def find_translit2(self, ct, wc):
        alts = ct.translit.get(wc)
        if alts is not None:
            u2b = self.cm.u2b
            for alt in alts:
                if all(c in u2b for c in alt):
                    return alt
        if ct.tignore:
            lo, hi, step = ct.tignore[0]
            if lo <= wc <= hi and (wc - lo) % step == 0:
                return ()
            raise LocaleError("find_translit2() would loop forever (translit_ignore)")
        return None

    # ld-ctype.c -------------------------------------------------------------

    def ctype_read(self, cur, loc, ignore):
        cur.ignore_rest()
        start = cur.pos
        t = cur.next()
        while t[0] == "_eol":
            start = cur.pos
            t = cur.next()
        copy_loc = None
        if t[0] == "copy":
            t = cur.next()
            if t[0] != "_str":
                skip_rest_of_category(cur)
                return
            if not ignore:
                name = self.ascii(t)
                copy_loc = self.load_locale(LC_CTYPE, name)
                if not copy_loc.avail & (1 << LC_CTYPE):
                    if self.locfile_read(copy_loc) != 0:
                        skip_rest_of_category(cur)
                        return
                if copy_loc.data.get(LC_CTYPE) is None:
                    return
            cur.ignore_rest()
            start = cur.pos
            t = cur.next()
        if ignore:
            skip_statements(cur, t)
            return
        if loc.data.get(LC_CTYPE) is None:
            loc.data[LC_CTYPE] = (copy_loc.data[LC_CTYPE] if copy_loc is not None
                                  else Ctype())
        ct = loc.data[LC_CTYPE]
        key = (cur.tf.path, start, self.cm.file_name, self.need_classes)
        cached = self.conv.ctype_cache.get(key)
        if cached is not None:
            ops, end = cached
            for op in ops:
                self.apply(ct, op)
            cur.pos = end
            return
        body = CtypeBody(self, cur, ct)
        body.parse(t)
        if body.cacheable:
            self.conv.ctype_cache[key] = (body.ops, cur.pos)

    def apply(self, ct, op):
        kind = op[0]
        if kind == "class":
            _, ref, ranges = op
            name = self.class_ref(ct, ref)
            ct.class_done.add(name)
            s = ct.classes[name]
            for lo, hi, step in ranges:
                if lo == hi:
                    s.add(lo)
                else:
                    s.update(range(lo, hi + 1, step))
        elif kind == "outdigit":
            for seq in op[1]:
                if len(ct.outdigits) < 10:
                    ct.outdigits.append(seq)
        elif kind == "map":
            _, name, pairs = op
            if name not in ct.maps:
                ct.mapnames.append(name)
                ct.maps[name] = {}
            if name in ct.tomap_done:
                return
            ct.tomap_done.add(name)
            m = ct.maps[name]
            for a, b in pairs:
                m[a] = b
        elif kind == "translit":
            ct.has_translit = True
            ct.translit.update(op[1])
        elif kind == "include":
            ct.includes.append(op[1])
        elif kind == "tignore":
            ct.tignore.insert(0, op[1])
        elif kind == "charclass":
            for n in op[1]:
                if n not in ct.classes:
                    ct.classnames.append(n)
                    ct.classes[n] = set()
        elif kind == "charconv":
            for n in op[1]:
                if n not in ct.maps:
                    ct.mapnames.append(n)
                    ct.maps[n] = {}
        else:
            raise AssertionError(kind)

    @staticmethod
    def class_ref(ct, ref):
        if ref.__class__ is tuple:       # ("dyn", name): `class "name";'
            name = ref[1]
            if name not in ct.classes:
                ct.classnames.append(name)
                ct.classes[name] = set()
            return name
        return ref

    def get_character(self, t):
        """-> (seq bytes|None, wc|None) or False if T is no character"""
        k = t[0]
        cm = self.cm
        if k == "_ucs4":
            return cm.u2b.get(t[1]), t[1]
        if k == "_bsym":
            seq = cm.names.get(t[1])
            return (None if seq is None else seq[0]), None
        if k == "_charcode":
            seq = cm.by_bytes(t[1])
            if seq is None:
                return None, None
            return seq[0], seq[1]
        return False

    def ctype_finish(self, loc):
        ct = loc.data.get(LC_CTYPE)
        if ct is None:
            if loc.copy_name.get(LC_CTYPE) is not None:
                frm = loc
                while True:
                    frm = self.find_locale(LC_CTYPE, frm.copy_name[LC_CTYPE])
                    if frm.data.get(LC_CTYPE) is not None \
                            or frm.copy_name.get(LC_CTYPE) is None:
                        break
                ct = loc.data[LC_CTYPE] = frm.data.get(LC_CTYPE)
            if ct is None:
                ct = loc.data[LC_CTYPE] = Ctype()
        cm = self.cm
        # set_class_defaults()
        cls = ct.classes
        done = ct.class_done
        if self.need_classes:
            if "upper" not in done:
                cls["upper"].update(range(0x41, 0x5B))
            if "lower" not in done:
                cls["lower"].update(range(0x61, 0x7B))
            if "alpha" not in done:
                cls["alpha"] |= cls["upper"] | cls["lower"]
            if "digit" not in done:
                cls["digit"].update(range(0x30, 0x3A))
            cls["alnum"] |= cls["alpha"] | cls["digit"]
            if "space" not in done:
                cls["space"].update((0x20, 0x0C, 0x0A, 0x0D, 0x09, 0x0B))
            if "xdigit" not in done:
                cls["xdigit"].update(b"0123456789ABCDEFabcdef")
            if "blank" not in done:
                cls["blank"].update((0x20, 0x09))
            graphish = (cls["upper"] | cls["lower"] | cls["alpha"] | cls["digit"]
                        | cls["xdigit"] | cls["punct"])
            if "graph" not in done:
                cls["graph"] |= graphish
            if "print" not in done:
                cls["print"] |= graphish
                cls["print"].add(0x20)
            if "toupper" not in ct.tomap_done:
                for ch in range(0x61, 0x7B):
                    ct.maps["toupper"][ch] = ch - 0x20
            if "tolower" not in ct.tomap_done:
                up = ct.maps["toupper"]
                low = ct.maps["tolower"]
                keys = list(range(256)) + [k for k in up if k >= 256]
                for k in keys:
                    v = up.get(k, k if k < 256 else 0)
                    if v:
                        low[v] = k
            # ctype_finish(): the 'D' entries of valid_table
            implied = (cls["upper"] | cls["lower"] | cls["alpha"] | cls["digit"]
                       | cls["xdigit"] | cls["punct"] | cls["alnum"])
            cls["print"] |= implied
            cls["graph"] |= implied
            # <SP>
            if 0x20 in cls["space"] and 0x20 in cls["blank"] \
                    and 0x20 not in cls["punct"] and 0x20 not in cls["graph"]:
                cls["print"].add(0x20)
        # outdigits
        out = list(ct.outdigits)
        if len(out) != 10:
            for cnt in range(len(out), 10):
                seq = cm.by_bytes(b"%d" % cnt)
                out.append(seq[0] if seq is not None else b"%d" % cnt)
        out = [b if b is not None else b"?" for b in out]
        return ct, out

    # ld-numeric.c -----------------------------------------------------------

    def numeric_read(self, cur, loc):
        cur.ignore_rest()
        t = cur.next()
        while t[0] == "_eol":
            t = cur.next()
        if t[0] == "copy":
            self.handle_copy(cur, loc, LC_NUMERIC, False)
            return
        num = loc.data[LC_NUMERIC] = Numeric()
        while True:
            k = t[0]
            if k == "_eof":
                break
            if k == "_eol":
                t = cur.next()
                continue
            if k in ("decimal_point", "thousands_sep"):
                t = cur.next()
                if t[0] != "_str":
                    syntax_error(cur)
                else:
                    mb, wcs = self.string(t, loc)
                    if getattr(num, k) is not None:
                        pass
                    elif mb is None:
                        setattr(num, k, b"")
                        setattr(num, k + "_wc", 0)
                    elif len(wcs) + 1 > 2:
                        pass
                    else:
                        setattr(num, k, mb)
                        setattr(num, k + "_wc", wcs[0] if wcs else 0)
            elif k == "grouping":
                g = read_grouping(cur)
                if g is not None:
                    num.grouping, num.grouping_len = g, len(g)
            elif k == "END":
                t = cur.next()
                if t[0] != "_eof":
                    cur.ignore_rest()
                    return
            else:
                syntax_error(cur)
            t = cur.next()

    # ld-monetary.c ----------------------------------------------------------

    def monetary_read(self, cur, loc):
        cur.ignore_rest()
        t = cur.next()
        while t[0] == "_eol":
            t = cur.next()
        if t[0] == "copy":
            self.handle_copy(cur, loc, LC_MONETARY, False)
            return
        mon = loc.data[LC_MONETARY] = Monetary()
        while True:
            k = t[0]
            if k == "_eof":
                break
            if k == "_eol":
                t = cur.next()
                continue
            if k in MON_STRS:
                t = cur.next()
                if t[0] != "_str":
                    syntax_error(cur)
                else:
                    mb, _ = self.string(t, loc)
                    if getattr(mon, k) is None:
                        setattr(mon, k, b"" if mb is None else mb)
                    cur.ignore_rest()
            elif k in MON_STRS_WC:
                t = cur.next()
                if t[0] != "_str":
                    syntax_error(cur)
                else:
                    mb, wcs = self.string(t, loc)
                    if getattr(mon, k) is not None:
                        pass
                    elif mb is None:
                        setattr(mon, k, b"")
                        setattr(mon, k + "_wc", 0)
                    elif len(wcs) + 1 > 2:
                        pass
                    else:
                        setattr(mon, k, mb)
                        setattr(mon, k + "_wc", wcs[0] if wcs else 0)
            elif k in MON_INTS or k in MON_VALID:
                t = cur.next()
                if t[0] not in ("_minus1", "_num"):
                    syntax_error(cur)
                elif getattr(mon, k) == -2:
                    setattr(mon, k, -1 if t[0] == "_minus1" else t[1])
            elif k == "mon_grouping":
                g = read_grouping(cur)
                if g is not None:
                    mon.mon_grouping, mon.mon_grouping_len = g, len(g)
            elif k == "conversion_rate":
                t = cur.next()
                if t[0] != "_num":
                    syntax_error(cur)
                elif t[1] != 0:
                    t = cur.next()
                    if t[0] != "_semi":
                        syntax_error(cur)
                    else:
                        t = cur.next()
                        if t[0] != "_num":
                            syntax_error(cur)
                        elif t[1] != 0:
                            cur.ignore_rest()
            elif k == "END":
                t = cur.next()
                if t[0] != "_eof":
                    cur.ignore_rest()
                    return
            else:
                syntax_error(cur)
            t = cur.next()

    # ld-time.c --------------------------------------------------------------

    def time_read(self, cur, loc):
        cur.ignore_rest()
        t = cur.next()
        while t[0] == "_eol":
            t = cur.next()
        if t[0] == "copy":
            self.handle_copy(cur, loc, LC_TIME, False)
            return
        tm = loc.data[LC_TIME] = Time()
        while True:
            k = t[0]
            if k == "_eof":
                break
            if k == "_eol":
                t = cur.next()
                continue
            if k in Time.ARRAYS:
                mn, mx = Time.ARRAYS[k]
                arr = getattr(tm, k)
                cnt = 0
                err = False
                while cnt < mx:
                    t = cur.next()
                    if t[0] == "_eol":
                        while cnt < mx:
                            arr[cnt] = b""
                            cnt += 1
                        break
                    if t[0] != "_str":
                        err = True
                        break
                    mb, wcs = self.string(t, loc)
                    arr[cnt] = b"" if mb is None else mb
                    t = cur.next()
                    if t[0] not in ("_semi", "_eol"):
                        break
                    cnt += 1
                if err:
                    syntax_error(cur)
                elif t[0] != "_eol":
                    while cnt < mn:
                        arr[cnt] = b""
                        cnt += 1
                    if t[0] == "_semi":
                        t = cur.next()
                        if t[0] == "_eol":
                            setattr(tm, k + "_defined", True)
                        elif t[0] == "_str":
                            cur.ignore_rest()
                            setattr(tm, k + "_defined", True)
                        else:
                            syntax_error(cur)
                    else:
                        syntax_error(cur)
                else:
                    setattr(tm, k + "_defined", True)
            elif k == "era":
                while True:
                    t = cur.next()
                    if t[0] != "_str":
                        syntax_error(cur)
                        break
                    mb, _ = self.string(t, loc)
                    if mb is None:
                        cur.ignore_rest()
                        break
                    tm.era.append(mb)
                    t = cur.next()
                    if t[0] not in ("_eol", "_semi"):
                        syntax_error(cur)
                        break
                    if t[0] != "_semi":
                        break
            elif k in Time.STRS:
                t = cur.next()
                if t[0] != "_str":
                    syntax_error(cur)
                elif getattr(tm, k) is None:
                    mb, _ = self.string(t, loc)
                    setattr(tm, k, b"" if mb is None else mb)
            elif k in Time.INTS:
                t = cur.next()
                if t[0] != "_num":
                    syntax_error(cur)
                elif getattr(tm, k) == 0:
                    setattr(tm, k, t[1])
            elif k == "week":
                ok = True
                for want in ("_num", "_semi", "_num", "_semi", "_num"):
                    t = cur.next()
                    if t[0] != want:
                        ok = False
                        break
                if ok:
                    cur.ignore_rest()
                else:
                    syntax_error(cur)
            elif k == "END":
                t = cur.next()
                if t[0] != "_eof":
                    cur.ignore_rest()
                    if not tm.alt_mon_defined:
                        tm.alt_mon = list(tm.mon)
                        tm.alt_mon_defined = True
                    if not tm.ab_alt_mon_defined:
                        tm.ab_alt_mon = list(tm.abmon)
                        tm.ab_alt_mon_defined = True
                    return
            else:
                syntax_error(cur)
            t = cur.next()

    # ld-messages.c ----------------------------------------------------------

    def messages_read(self, cur, loc):
        cur.ignore_rest()
        t = cur.next()
        while t[0] == "_eol":
            t = cur.next()
        if t[0] == "copy":
            self.handle_copy(cur, loc, LC_MESSAGES, False)
            return
        msg = loc.data[LC_MESSAGES] = Messages()
        while True:
            k = t[0]
            if k == "_eof":
                break
            if k == "_eol":
                t = cur.next()
                continue
            if k in ("yesexpr", "noexpr", "yesstr", "nostr"):
                if getattr(msg, k) is not None:
                    cur.ignore_rest()
                else:
                    t = cur.next()
                    if t[0] != "_str":
                        syntax_error(cur)
                    else:
                        mb, _ = self.string(t, loc)
                        setattr(msg, k, b"" if mb is None else mb)
            elif k == "END":
                t = cur.next()
                if t[0] != "_eof":
                    cur.ignore_rest()
                    return
            else:
                syntax_error(cur)
            t = cur.next()

    # finish -----------------------------------------------------------------

    def resolve(self, loc, cat, factory):
        data = loc.data.get(cat)
        nothing = False
        if data is None:
            if loc.copy_name.get(cat) is not None:
                frm = loc
                while True:
                    frm = self.find_locale(cat, frm.copy_name[cat])
                    if frm.data.get(cat) is not None or frm.copy_name.get(cat) is None:
                        break
                data = loc.data[cat] = frm.data.get(cat)
            if data is None:
                data = loc.data[cat] = factory()
                nothing = True
        return data, nothing


def syntax_error(cur):
    cur.ignore_rest()


def skip_statements(cur, t=None):
    """Statement loop of a category reader with ignore_content set
    (Cursor.next and Cursor.ignore_rest inlined)."""
    toks = cur.toks
    skip = cur.tf.skip
    last = len(toks) - 1
    pos = cur.pos
    if t is None:
        t = toks[pos]
        if pos < last:
            pos += 1
    while True:
        k = t[0]
        if k == "_eof":
            break
        if k == "END":
            t = toks[pos]
            if pos < last:
                pos += 1
            if t[0] != "_eof" and skip[pos - 1] > pos:
                pos = min(skip[pos - 1], last)
            break
        if k != "_eol" and skip[pos - 1] > pos:
            pos = min(skip[pos - 1], last)
        t = toks[pos]
        if pos < last:
            pos += 1
    cur.pos = pos


def skip_category(cur):
    cur.ignore_rest()
    skip_statements(cur)


def skip_rest_of_category(cur):
    # ctype_read()'s skip_category label
    while True:
        t = cur.next()
        if t[0] in ("_eof", "END"):
            break
    if t[0] != "_eof":
        cur.next()
        cur.ignore_rest()


def read_grouping(cur):
    """grouping/mon_grouping value: bytes incl. the terminating NUL, or None"""
    t = cur.next()
    if t[0] not in ("_minus1", "_num"):
        syntax_error(cur)
        return None
    g = bytearray()
    while True:
        if g and g[-1] == 0x7F:
            cur.ignore_rest()        # "`-1' must be last entry"
            break
        if t[0] == "_minus1":
            g.append(0x7F)
        elif t[1] == 0:
            g.append(0xFF)
        elif t[1] > 126:
            pass
        else:
            g.append(t[1])
        t = cur.next()
        if t[0] != "_semi":
            break
        t = cur.next()
        if t[0] not in ("_minus1", "_num"):
            break
    if t[0] != "_eol":
        syntax_error(cur)
        return None
    if len(g) == 1 and g[0] == 0x7F:
        g = bytearray()
    g.append(0)
    return bytes(g)


class CtypeBody:
    """The statement loop of ctype_read() after `copy', for a category that
    is not ignored.  Effects are applied to the live struct as they are
    produced (later statements may refer to names created earlier) and
    recorded as ops for the cache."""

    def __init__(self, run, cur, ct):
        self.run = run
        self.cur = cur
        self.ct = ct
        self.ops = []
        self.cacheable = True
        self.need = run.need_classes

    def emit(self, op):
        self.ops.append(op)
        self.run.apply(self.ct, op)

    def parse(self, t):
        cur = self.cur
        while True:
            k = t[0]
            if k == "_eof":
                return
            if k == "_eol":
                t = cur.next()
                continue
            if k in ("charclass", "charconv"):
                names = []
                t = cur.next()
                while t[0] in ("_ident", "_str"):
                    n = t[1] if t[0] == "_ident" else self.run.ascii(t)
                    names.append(n)
                    t = cur.next()
                    if t[0] != "_semi":
                        break
                    t = cur.next()
                if t[0] != "_eol":
                    syntax_error(cur)
                if self.need:
                    self.emit((k, tuple(names)))
            elif k == "class":
                if not self.need:
                    cur.ignore_rest()
                else:
                    t = cur.next()
                    if t[0] in ("_ident", "_str"):
                        n = t[1] if t[0] == "_ident" else self.run.ascii(t)
                        ref = ("dyn", n)
                        t = cur.next()
                        if t[0] != "_semi":
                            syntax_error(cur)
                        else:
                            self.read_charclass(ref, 0)
                    elif t[0] == "digit":
                        self.read_charclass("digit", 1)
                    elif t[0] not in CLASS_KW_UPPER_TO_BLANK:
                        syntax_error(cur)
                    else:
                        ref = t[0]
                        t = cur.next()
                        if t[0] != "_semi":
                            syntax_error(cur)
                        else:
                            self.read_charclass(ref, 0)
            elif k in STD_CLASSES and k != "digit":
                if not self.need:
                    cur.ignore_rest()
                else:
                    self.read_charclass(k, 0)
            elif k == "digit":
                if not self.need:
                    cur.ignore_rest()
                else:
                    self.read_charclass("digit", 1)
            elif k == "outdigit":
                self.read_charclass(None, 2)
            elif k in ("toupper", "tolower"):
                if not self.need:
                    cur.ignore_rest()
                else:
                    self.read_mapping(k)
            elif k == "map":
                if not self.need:
                    cur.ignore_rest()
                else:
                    t = cur.next()
                    if t[0] in ("_ident", "_str"):
                        name = t[1] if t[0] == "_ident" else self.run.ascii(t)
                    elif t[0] in ("toupper", "tolower"):
                        name = t[0]
                    else:
                        syntax_error(cur)
                        t = cur.next()
                        continue
                    t = cur.next()
                    if t[0] != "_semi":
                        syntax_error(cur)
                    else:
                        self.read_mapping(name)
            elif k == "translit_start":
                self.read_translit()
            elif k == "_ident":
                if not self.need:
                    cur.ignore_rest()
                else:
                    # resolved against the current struct
                    self.cacheable = False
                    name = t[1]
                    if name in self.ct.classes:
                        self.read_charclass(name, 0)
                    elif name in self.ct.maps:
                        self.read_mapping(name)
            elif k == "END":
                t = cur.next()
                if t[0] == "_eof":
                    return
                cur.ignore_rest()
                return
            else:
                syntax_error(cur)
            t = cur.next()

    def read_charclass(self, ref, handle_digits):
        cur = self.cur
        run = self.run
        ranges = []
        outd = []
        last_kind = None
        last_wc = None
        last_name = None
        last_cc = None
        ellipsis = None
        step = 1
        t = cur.next()
        while t[0] not in ("_eol", "_eof"):
            if ellipsis is None:
                r = run.get_character(t)
                if r is False:
                    syntax_error(cur)
                    break
                seq, wc = r
                if wc is not None:
                    ranges.append((wc, wc, 1))
                last_kind = t[0]
                last_wc = wc
                last_name = t[1] if t[0] == "_bsym" else None
                last_cc = t[1] if t[0] == "_charcode" else None
                if handle_digits == 2:
                    outd.append(seq)
            else:
                if last_kind != t[0]:
                    cur.ignore_rest()
                    break
                if last_kind == "_bsym":
                    self.symbolic_ellipsis(last_name, t[1],
                                           10 if ellipsis == "_ell4" else 16,
                                           step, handle_digits, outd)
                elif last_kind == "_ucs4":
                    if last_wc <= t[1]:
                        lo = last_wc + step
                        if lo <= t[1]:
                            ranges.append((lo, t[1], step))
                        if handle_digits == 2:
                            for wc in range(lo, t[1] + 1, step):
                                outd.append(run.cm.u2b.get(wc))
                else:
                    self.charcode_ellipsis(last_cc, t[1], ranges,
                                           handle_digits, outd)
                last_kind = None
            t = cur.next()
            if t[0] in ("_eol", "_eof"):
                break
            if last_kind is not None and t[0] in ELLIPSES:
                if t[0] == "_ell2_2":
                    ellipsis, step = "_ell2", 2
                elif t[0] == "_ell4_2":
                    ellipsis, step = "_ell4", 2
                else:
                    ellipsis = t[0]
                t = cur.next()
                continue
            if t[0] != "_semi":
                syntax_error(cur)
                break
            t = cur.next()
            ellipsis = None
            step = 1
        if handle_digits == 2:
            self.emit(("outdigit", tuple(outd)))
        elif self.need:
            self.emit(("class", ref, tuple(ranges)))

    def symbolic_ellipsis(self, last, now, base, step, handle_digits, outd):
        if last is None or len(last) != len(now) or last == now:
            return
        i = 0
        while last[i] == now[i]:
            i += 1
        try:
            lo = int(last[i:], base)
            hi = int(now[i:], base)
        except ValueError:
            return
        if lo >= hi:
            return
        width = len(now) - i
        for v in range(lo + step, hi + 1, step):
            name = last[:i] + (("%0*d" % (width, v)) if base == 10 else ("%0*X" % (width, v)))
            if handle_digits == 2:
                seq = self.run.cm.names.get(name)
                outd.append(None if seq is None else seq[0])

    def charcode_ellipsis(self, last, now, ranges, handle_digits, outd):
        if last is None or len(last) != len(now) or last > now:
            return
        cm = self.run.cm
        b = bytearray(last)
        while True:
            for i in range(len(b) - 1, -1, -1):
                b[i] = (b[i] + 1) & 0xFF
                if b[i]:
                    break
            seq = cm.by_bytes(bytes(b))
            wc = seq[1] if seq is not None else None
            if wc is not None:
                ranges.append((wc, wc, 1))
            if handle_digits == 2:
                outd.append(bytes(b))
            if bytes(b) == now:
                break

    def read_mapping(self, name):
        cur = self.cur
        run = self.run
        pairs = []
        t = cur.next()
        while t[0] not in ("_eol", "_eof"):
            if t[0] != "_open":
                syntax_error(cur)
                break
            a = run.get_character(cur.next())
            if a is False:
                syntax_error(cur)
                break
            if cur.next()[0] != "_comma":
                syntax_error(cur)
                break
            b = run.get_character(cur.next())
            if b is False:
                syntax_error(cur)
                break
            if cur.next()[0] != "_close":
                syntax_error(cur)
                break
            if a[1] is not None and b[1] is not None:
                pairs.append((a[1], b[1]))
            t = cur.next()
            if t[0] == "_semi":
                t = cur.next()
        self.emit(("map", name, tuple(pairs)))

    # translit -------------------------------------------------------------

    def read_widestring(self, t):
        k = t[0]
        if k == "default_missing":
            return ()
        if k == "_bsym":
            return None
        if k == "_ucs4":
            return (t[1],)
        if k == "_charcode":
            seq = self.run.cm.by_bytes(t[1])
            if seq is None or seq[1] is None:
                return None
            return (seq[1],)
        if k == "_str":
            mb, wcs = self.run.string(t, None)
            if mb is None or not wcs or any(w is None for w in wcs):
                return None
            return wcs
        if k not in ("_eol", "_eof"):
            self.cur.ignore_rest()
        syntax_error(self.cur)
        return False

    def read_translit(self):
        cur = self.cur
        cur.ignore_rest()
        entries = {}
        self.got_entry = False
        while True:
            t = cur.next()
            k = t[0]
            if k in ("translit_end", "_eof"):
                break
            if k == "_eol":
                continue
            if k == "include":
                t = cur.next()
                if t[0] not in ("_str", "_ident"):
                    syntax_error(cur)
                    continue
                name = t[1] if t[0] == "_ident" else self.run.ascii(t)
                if cur.next()[0] != "_semi":
                    syntax_error(cur)
                    continue
                t = cur.next()
                if t[0] not in ("_str", "_ident") or (t[0] == "_str" and t[1] is None):
                    syntax_error(cur)
                    continue
                if self.got_entry:
                    self.emit(("translit", entries))
                    entries = {}
                    self.got_entry = False
                self.emit(("include", name))
                cur.ignore_rest()
                continue
            if k == "default_missing":
                while True:
                    w = self.read_widestring(cur.next())
                    if w is not None and w is not False:
                        cur.ignore_rest()
                        break
                    if w is False:
                        break
                    t = cur.next()
                    if t[0] in ("_eol", "_eof"):
                        break
                    if t[0] != "_semi":
                        syntax_error(cur)
                        break
                continue
            if k == "translit_ignore":
                if self.got_entry:
                    self.emit(("translit", entries))
                    entries = {}
                    self.got_entry = False
                self.read_translit_ignore()
                continue
            self.read_translit_entry(t, entries)
        if self.got_entry:
            self.emit(("translit", entries))

    def read_translit_entry(self, t, entries):
        cur = self.cur
        frm = self.read_widestring(t)
        if frm is None or frm is False:
            # C returns here without consuming the line (the remaining tokens
            # are read as further entries); for a syntax error it would go on
            # with an invalid entry, which never happens in glibc's data
            return
        alts = []
        pending = []
        first = True
        ignore = False
        while True:
            t = cur.next()
            if not first and t[0] in ("_semi", "_eol"):
                if not ignore:
                    alts.append(tuple(pending))
                    pending = []
                if t[0] == "_eol":
                    # find_translit2() only looks at one character "from"s,
                    # the most recently defined one wins
                    self.got_entry = True
                    if len(frm) == 1:
                        entries[frm[0]] = tuple(alts)
                    return
                ignore = False
            else:
                w = self.read_widestring(t)
                if w is False:
                    return
                if w is None:
                    ignore = True
                else:
                    pending.extend(w)
                first = False

    def read_translit_ignore(self):
        cur = self.cur
        while True:
            t = cur.next()
            if t[0] in ("_eol", "_eof"):
                return
            if t[0] not in ("_bsym", "_ucs4"):
                syntax_error(cur)
                return
            frm = t[1] if t[0] == "_ucs4" else None
            entry = None if frm is None else [frm, frm, 1]
            t = cur.next()
            if t[0] in ("_ell2", "_ell2_2"):
                step = 2 if t[0] == "_ell2_2" else 1
                t = cur.next()
                if t[0] in ("_eol", "_eof"):
                    if entry:
                        self.emit(("tignore", tuple(entry)))
                    return
                if t[0] not in ("_bsym", "_ucs4"):
                    if entry:
                        self.emit(("tignore", tuple(entry)))
                    syntax_error(cur)
                    return
                to = t[1] if t[0] == "_ucs4" else None
                if entry and to is not None and to >= frm:
                    entry[1] = to
                    entry[2] = step
                t = cur.next()
            if entry:
                self.emit(("tignore", tuple(entry)))
            if t[0] in ("_eol", "_eof"):
                return
            if t[0] == "_semi":
                continue
            syntax_error(cur)
            return


# ---------------------------------------------------------------------------
# the converter

class Converter:
    def __init__(self, ldir):
        self.ldir = ldir
        self.tfcache = {}
        self.cmcache = {}
        self.ctype_cache = {}
        self._aliases = None

    def tokens(self, name):
        if name in self.tfcache:
            return self.tfcache[name]
        tf = None
        if name and "/" not in name:
            path = os.path.join(self.ldir, "locales", name)
            data = read_file(path)
            if data:
                tf = TokenFile(name, data)
        self.tfcache[name] = tf
        return tf

    def charmap(self, name):
        if name in self.cmcache:
            return self.cmcache[name]
        cmdir = os.path.join(self.ldir, "charmaps")
        cm = None
        data = read_file(os.path.join(cmdir, name)) if "/" not in name else None
        if data is not None:
            cm = Charmap(name, data)
        else:
            # charmap_read(): accept the names given in "% alias" lines
            for fn in sorted(os.listdir(cmdir)):
                base = fn[:-3] if fn.endswith(".gz") else fn
                d = read_file(os.path.join(cmdir, base))
                if d is None:
                    continue
                head = d.split(b"CHARMAP", 1)[0]
                names = re.findall(rb"(?m)^[%#]\s*alias\s+(\S+)", head)
                m = re.search(rb"(?m)^<code_set_name>\s+(\S+)", head)
                if m:
                    names.append(m.group(1))
                if any(n.decode("latin-1").lower() == name.lower() for n in names):
                    cm = Charmap(base, d)
                    break
        self.cmcache[name] = cm
        return cm

    def compile(self, source, codeset, need_ctype):
        """localedef -i SOURCE -f CODESET: -> (items, ctype tables|None)"""
        cm = self.charmap(codeset)
        if cm is None:
            raise LocaleError("character map `%s' not found" % codeset)
        if self.tokens(source) is None:
            raise LocaleError("cannot open locale definition file `%s'" % source)
        need_classes = need_ctype
        run = Run(self, cm, need_classes)
        glob = run.add_to_readlist(LC_CTYPE, source, True)
        glob.needed = HANDLED
        if run.locfile_read(glob) != 0:
            raise LocaleError("cannot open locale definition file `%s'" % source)
        while True:
            for loc in run.locales:
                if (loc.needed & loc.avail) != loc.needed:
                    break
            else:
                break
            if run.locfile_read(loc) != 0:
                raise LocaleError("cannot open locale definition file `%s'" % loc.name)
        return finish(run, glob, need_ctype)


def finish(run, loc, need_ctype):
    cm = run.cm
    items = {}

    def put(name, b):
        items[name] = b.hex()

    def cstr(b):
        i = b.find(b"\0")
        return b if i < 0 else b[:i + 1]

    # LC_CTYPE
    ct, outdigits = run.ctype_finish(loc)
    for i in range(10):
        put("_NL_CTYPE_OUTDIGIT%d_MB" % i, cstr(outdigits[i] + b"\0"))
    put("CODESET", cstr(cm.code_set_name.encode("latin-1") + b"\0"))

    # LC_NUMERIC
    num, nothing = run.resolve(loc, LC_NUMERIC, Numeric)
    if num.decimal_point is None:
        num.decimal_point = b"."
    if num.decimal_point_wc == 0:
        num.decimal_point_wc = 0x2E
    dp = num.decimal_point
    ts = num.thousands_sep if num.thousands_sep is not None else b""
    put("RADIXCHAR", cstr(dp + b"\0"))
    put("THOUSEP", cstr(ts + b"\0"))
    if num.grouping_len:
        put("GROUPING", cstr(num.grouping))
    else:
        # empty element: what follows is the aligned decimal_point_wc
        pos = (6 + 2) * 4 + len(dp) + 1 + len(ts) + 1
        follow = b"\0" if pos % 4 else num.decimal_point_wc.to_bytes(4, "little")
        put("GROUPING", cstr(follow + b"\0"))

    # LC_TIME
    tm, nothing = run.resolve(loc, LC_TIME, Time)
    defaults = {
        "abday": ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"),
        "day": ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday"),
        "abmon": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                  "Sep", "Oct", "Nov", "Dec"),
        "mon": ("January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November",
                "December"),
        "am_pm": ("AM", "PM"),
    }
    for k, vals in defaults.items():
        if not getattr(tm, k + "_defined"):
            arr = getattr(tm, k)
            for i, v in enumerate(vals):
                arr[i] = v.encode()
    if tm.d_t_fmt is None:
        tm.d_t_fmt = b"%a %b %e %H:%M:%S %Y"
    if tm.d_fmt is None:
        tm.d_fmt = b"%m/%d/%y"
    if tm.t_fmt is None:
        tm.t_fmt = b"%H:%M:%S"
    if tm.t_fmt_ampm is None:
        if tm.am_pm[0] == b"" and tm.am_pm[1] == b"":
            tm.t_fmt_ampm = tm.t_fmt
        else:
            tm.t_fmt_ampm = b"%I:%M:%S %p"

    def s(v):
        return v if v is not None else b""

    for i in range(7):
        put("ABDAY_%d" % (i + 1), cstr(s(tm.abday[i]) + b"\0"))
    for i in range(7):
        put("DAY_%d" % (i + 1), cstr(s(tm.day[i]) + b"\0"))
    for i in range(12):
        put("ABMON_%d" % (i + 1), cstr(s(tm.abmon[i]) + b"\0"))
    for i in range(12):
        put("MON_%d" % (i + 1), cstr(s(tm.mon[i]) + b"\0"))
    put("AM_STR", cstr(tm.am_pm[0] + b"\0"))
    put("PM_STR", cstr(tm.am_pm[1] + b"\0"))
    put("D_T_FMT", cstr(tm.d_t_fmt + b"\0"))
    put("D_FMT", cstr(tm.d_fmt + b"\0"))
    put("T_FMT", cstr(tm.t_fmt + b"\0"))
    put("T_FMT_AMPM", cstr(tm.t_fmt_ampm + b"\0"))
    era_year = s(tm.era_year) + b"\0"
    # gen_locale reads ERA as a string list up to an empty string.  In the
    # LC_TIME file the ERA strings are followed by ERA_YEAR, ERA_D_FMT,
    # ALT_DIGITS, ERA_D_T_FMT and ERA_T_FMT (ld-time.c), so the list ends at
    # the first empty one of these; an empty ERA structure shares its offset
    # with ERA_YEAR.
    era = b""
    for v in (list(tm.era) + [tm.era_year, tm.era_d_fmt] + list(tm.alt_digits)
              + [tm.era_d_t_fmt, tm.era_t_fmt]):
        era += s(v) + b"\0"
        if not s(v):
            break
    else:
        # the list would run into the binary data that follows
        raise RuntimeError("%s: no empty string after ERA" % loc.name)
    put("ERA", era)
    put("ERA_YEAR", cstr(era_year))
    put("ERA_D_FMT", cstr(s(tm.era_d_fmt) + b"\0"))
    alt = b"".join(s(a) + b"\0" for a in tm.alt_digits)
    if alt[:1] == b"\0":
        put("ALT_DIGITS", b"\0")
    else:
        out, off = b"", 0
        for _ in range(100):
            v = cstr(alt[off:])
            out += v
            off += len(v)
        put("ALT_DIGITS", out)
    put("ERA_D_T_FMT", cstr(s(tm.era_d_t_fmt) + b"\0"))
    put("ERA_T_FMT", cstr(s(tm.era_t_fmt) + b"\0"))

    # LC_MONETARY
    mon, nothing = run.resolve(loc, LC_MONETARY, Monetary)
    for k in ("int_curr_symbol", "currency_symbol"):
        if getattr(mon, k) is None:
            setattr(mon, k, b"")
    if mon.mon_decimal_point is None:
        mon.mon_decimal_point = b"."
        mon.mon_decimal_point_wc = 0x2E
    if mon.mon_thousands_sep is None:
        mon.mon_thousands_sep = b""
        mon.mon_thousands_sep_wc = 0
    if mon.mon_grouping_len == 0:
        mon.mon_grouping = b"\x7f"
        mon.mon_grouping_len = 1
    for k in ("positive_sign", "negative_sign"):
        if getattr(mon, k) is None:
            setattr(mon, k, b"")
    for k in MON_INTS[:8]:
        if getattr(mon, k) == -2:
            setattr(mon, k, -1)
    crncystr = (b"-" if mon.p_cs_precedes else b"+") + mon.currency_symbol
    for k, alt_k in zip(MON_INTS[8:14], MON_INTS[2:8]):
        if getattr(mon, k) == -2:
            setattr(mon, k, getattr(mon, alt_k))
    put("INT_CURR_SYMBOL", cstr(mon.int_curr_symbol + b"\0"))
    put("CURRENCY_SYMBOL", cstr(mon.currency_symbol + b"\0"))
    put("MON_DECIMAL_POINT", cstr(mon.mon_decimal_point + b"\0"))
    put("MON_THOUSANDS_SEP", cstr(mon.mon_thousands_sep + b"\0"))
    # the raw element is followed by positive_sign
    put("MON_GROUPING", cstr(mon.mon_grouping + mon.positive_sign + b"\0"))
    put("POSITIVE_SIGN", cstr(mon.positive_sign + b"\0"))
    put("NEGATIVE_SIGN", cstr(mon.negative_sign + b"\0"))
    for k in MON_INTS[:8]:
        put(k.upper(), bytes([getattr(mon, k) & 0xFF]) + b"\0")
    for k in MON_INTS[8:14]:
        put(k.upper(), bytes([getattr(mon, k) & 0xFF]) + b"\0")
    put("CRNCYSTR", cstr(crncystr + b"\0"))

    # LC_MESSAGES
    msg, nothing = run.resolve(loc, LC_MESSAGES, Messages)
    put("YESEXPR", cstr((msg.yesexpr if msg.yesexpr is not None else b"^[yY]") + b"\0"))
    put("NOEXPR", cstr((msg.noexpr if msg.noexpr is not None else b"^[nN]") + b"\0"))
    put("YESSTR", cstr(s(msg.yesstr) + b"\0"))
    put("NOSTR", cstr(s(msg.nostr) + b"\0"))

    tables = None
    if need_ctype:
        tables = ctype_tables(
            {n: ct.classes[n] for n in ct.classnames},
            {n: ct.maps[n] for n in ct.mapnames})
    return items, tables


def ranges(cps):
    """sorted distinct code points -> [[first, last], ...]"""
    out = []
    i, n = 0, len(cps)
    while i < n:
        # cps[j] - j does not decrease; find the last j of this run
        base = cps[i] - i
        lo, hi = i, n - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if cps[mid] - mid == base:
                lo = mid
            else:
                hi = mid - 1
        out.append([cps[i], cps[lo]])
        i = lo + 1
    return out


def in_range(s):
    cps = sorted(s)
    return cps[bisect.bisect_left(cps, 0):bisect.bisect_right(cps, RANGE)]


def ctype_tables(classes, maps):
    return {
        "classes": {n: ranges(in_range(s)) for n, s in classes.items()},
        "maps": {n: [[c, m[c]] for c in sorted(m)
                     if 0 <= c <= RANGE and m[c] != 0 and m[c] != c]
                 for n, m in maps.items()},
    }


# ---------------------------------------------------------------------------
# glibc's built-in C locale (glibc-2.41 locale/C-*.c, locale/C_name.c)

def c_items():
    items = {}
    # C-time.c: _nl_C_LC_TIME values[0..49] (lines 34-83)
    days = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
    ldays = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday",
             "Friday", "Saturday")
    mons = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
            "Oct", "Nov", "Dec")
    lmons = ("January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December")
    for i in range(7):
        items["ABDAY_%d" % (i + 1)] = days[i]
        items["DAY_%d" % (i + 1)] = ldays[i]
    for i in range(12):
        items["ABMON_%d" % (i + 1)] = mons[i]
        items["MON_%d" % (i + 1)] = lmons[i]
    items.update({
        "AM_STR": "AM", "PM_STR": "PM",                       # lines 72-73
        "D_T_FMT": "%a %b %e %H:%M:%S %Y",                    # line 74
        "D_FMT": "%m/%d/%y", "T_FMT": "%H:%M:%S",             # lines 75-76
        "T_FMT_AMPM": "%I:%M:%S %p",                          # line 77
        "ERA": "", "ERA_YEAR": "", "ERA_D_FMT": "",           # lines 78-80
        "ALT_DIGITS": "", "ERA_D_T_FMT": "", "ERA_T_FMT": "",  # lines 81-83
        # C-numeric.c: _nl_C_LC_NUMERIC values[0..2] (lines 31-33)
        "RADIXCHAR": ".", "THOUSEP": "", "GROUPING": "",
        # C-monetary.c: _nl_C_LC_MONETARY values[0..6] (lines 35-41),
        # CRNCYSTR values[15] (line 50)
        "INT_CURR_SYMBOL": "", "CURRENCY_SYMBOL": "", "MON_DECIMAL_POINT": "",
        "MON_THOUSANDS_SEP": "", "MON_GROUPING": "", "POSITIVE_SIGN": "",
        "NEGATIVE_SIGN": "", "CRNCYSTR": "-",
        # C-messages.c: _nl_C_LC_MESSAGES values[0..3] (lines 34-37)
        "YESEXPR": "^[yY]", "NOEXPR": "^[nN]", "YESSTR": "", "NOSTR": "",
        # C-ctype.c: _NL_CTYPE_CODESET_NAME = _nl_C_codeset (line 587),
        # C_name.c: _nl_C_codeset[] = "ANSI_X3.4-1968"
        "CODESET": "ANSI_X3.4-1968",
    })
    out = {k: (v.encode() + b"\0").hex() for k, v in items.items()}
    # C-monetary.c: not_available = "\377" for the char fields
    # (values[7..14] lines 42-49, values[16..21] lines 51-56)
    for k in MON_INTS[:14]:
        out[k.upper()] = "ff00"
    # C-ctype.c: _NL_CTYPE_OUTDIGIT0_MB .. _NL_CTYPE_OUTDIGIT9_MB (lines 623-632)
    for i in range(10):
        out["_NL_CTYPE_OUTDIGIT%d_MB" % i] = (b"%d\0" % i).hex()
    return out


# C-ctype.c: first member (class_b, bits for bytes 0..255) of
# _nl_C_LC_CTYPE_class_{upper,...,alnum}, and _nl_C_LC_CTYPE_map_to{upper,lower}
C_CLASS_BITS = {
    "upper": (0x00000000, 0x00000000, 0x07fffffe, 0x00000000),
    "lower": (0x00000000, 0x00000000, 0x00000000, 0x07fffffe),
    "alpha": (0x00000000, 0x00000000, 0x07fffffe, 0x07fffffe),
    "digit": (0x00000000, 0x03ff0000, 0x00000000, 0x00000000),
    "xdigit": (0x00000000, 0x03ff0000, 0x0000007e, 0x0000007e),
    "space": (0x00003e00, 0x00000001, 0x00000000, 0x00000000),
    "print": (0x00000000, 0xffffffff, 0xffffffff, 0x7fffffff),
    "graph": (0x00000000, 0xfffffffe, 0xffffffff, 0x7fffffff),
    "blank": (0x00000200, 0x00000001, 0x00000000, 0x00000000),
    "cntrl": (0xffffffff, 0x00000000, 0x00000000, 0x80000000),
    "punct": (0x00000000, 0xfc00fffe, 0xf8000001, 0x78000001),
    "alnum": (0x00000000, 0x03ff0000, 0x07fffffe, 0x07fffffe),
}


def c_ctype():
    classes = {}
    for name, words in C_CLASS_BITS.items():
        classes[name] = {w * 32 + b for w, v in enumerate(words)
                         for b in range(32) if v >> b & 1}
    maps = {"toupper": {c: c - 0x20 for c in range(0x61, 0x7B)},
            "tolower": {c: c + 0x20 for c in range(0x41, 0x5B)}}
    return ctype_tables(classes, maps)


# ---------------------------------------------------------------------------

def read_locales_file(path):
    entries = []
    with open(path, "rb") as f:
        for line in f:
            fields = line.decode("latin-1").split()
            if not fields or fields[0].startswith("#") or fields[0].startswith("@"):
                continue
            if fields[0] in ("UTF-8", "8-BIT"):
                continue
            if len(fields) < 2:
                continue
            entries.append((fields[0], fields[1]))
    return entries


def split_name(name):
    """ll_CC[.codeset][@modifier] -> (source name, codeset or None)"""
    mod = ""
    if "@" in name:
        name, mod = name.split("@", 1)
        mod = "@" + mod
    codeset = None
    if "." in name:
        name, codeset = name.split(".", 1)
    return name + mod, codeset


def main(argv):
    if len(argv) < 4:
        sys.stderr.write(__doc__)
        return 2
    ldir, out, locfile = argv[1:4]
    ctype_names = argv[4:]
    conv = Converter(ldir)
    result = {"locales": {"C": {"items": c_items()}}, "ctype": {}}
    want = set(ctype_names)
    status = 0
    for name, codeset in read_locales_file(locfile):
        if name in result["locales"]:
            continue
        source, _ = split_name(name)
        try:
            items, tables = conv.compile(source, codeset, name in want)
        except LocaleError as e:
            sys.stderr.write("glibc_locale: %s (%s): not available: %s\n"
                             % (name, codeset, e))
            continue
        result["locales"][name] = {"items": items}
        if tables is not None:
            result["ctype"][name] = tables
    for name in ctype_names:
        if name in result["ctype"]:
            continue
        if name in ("C", "POSIX"):
            result["ctype"][name] = c_ctype()
            continue
        source, codeset = split_name(name)
        if codeset is None:
            sys.stderr.write("glibc_locale: %s: no codeset for ctype locale\n" % name)
            status = 1
            continue
        try:
            _, tables = conv.compile(source, codeset, True)
        except LocaleError as e:
            sys.stderr.write("glibc_locale: %s: %s\n" % (name, e))
            status = 1
            continue
        result["ctype"][name] = tables
    with open(out, "w") as f:
        json.dump(result, f, indent=0, sort_keys=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv))
