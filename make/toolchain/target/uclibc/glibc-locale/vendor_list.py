#!/usr/bin/env python3
"""List the glibc localedata files glibc_locale.py needs for a LOCALES file.

usage: vendor_list.py <localedata-dir> <locales-file> [<ctype-locale>...]

Prints the static closure: the source locales of the LOCALES entries (and of
the ctype locales), every file reachable through `copy' in LC_CTYPE,
LC_NUMERIC, LC_TIME, LC_MONETARY, LC_MESSAGES and through `include' in
LC_CTYPE translit sections, and the charmaps named in the LOCALES file.
Files that are only reachable from LC_COLLATE, LC_PAPER, ... are not needed.
Then it runs the conversion and reports which of these files were actually
opened (a subset: translit includes are only read when a string needs them).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glibc_locale as gl  # noqa: E402

HANDLED = ("LC_CTYPE", "LC_NUMERIC", "LC_TIME", "LC_MONETARY", "LC_MESSAGES")


def references(tf):
    """(copy/include targets of the handled categories) of a TokenFile"""
    out = []
    toks = tf.toks
    section = None
    line_start = True
    i = 0
    while i < len(toks):
        k = toks[i][0]
        if line_start and section is None and k in gl.SECTIONS:
            section = k
        elif line_start and section is not None and k == "END":
            section = None
        elif section in HANDLED and k in ("copy", "include"):
            t = toks[i + 1]
            if t[0] == "_str" and t[1] is not None:
                out.append("".join(chr(u) if isinstance(u, int) else "?" for u in t[1]))
            elif t[0] == "_ident":
                out.append(t[1])
        line_start = k == "_eol"
        i += 1
    return out


def main():
    ldir, locfile = sys.argv[1:3]
    ctype_names = sys.argv[3:]
    conv = gl.Converter(ldir)
    entries = gl.read_locales_file(locfile)
    roots = []
    charmaps = []
    for name, codeset in entries:
        roots.append(gl.split_name(name)[0])
        if codeset not in charmaps:
            charmaps.append(codeset)
    for name in ctype_names:
        src, cs = gl.split_name(name)
        if src not in ("C", "POSIX") or cs:
            roots.append(src)
            if cs and cs not in charmaps:
                charmaps.append(cs)
    seen = []
    missing = []
    todo = list(roots)
    while todo:
        n = todo.pop(0)
        if n in seen or n in missing:
            continue
        tf = conv.tokens(n)
        if tf is None:
            missing.append(n)
            continue
        seen.append(n)
        todo.extend(references(tf))
    print("# locales/ (static closure, %d files)" % len(seen))
    for n in sorted(seen):
        print("locales/" + n)
    print("# charmaps/ (%d files)" % len(charmaps))
    for c in sorted(charmaps):
        print("charmaps/" + c)
    print("# LOCALES sources not in glibc: " + " ".join(sorted(missing)))

    # what a conversion actually opens
    conv2 = gl.Converter(ldir)
    want = set(ctype_names)
    for name, codeset in entries:
        try:
            conv2.compile(gl.split_name(name)[0], codeset, name in want)
        except gl.LocaleError:
            pass
    for name in ctype_names:
        src, cs = gl.split_name(name)
        if cs:
            try:
                conv2.compile(src, cs, True)
            except gl.LocaleError:
                pass
    opened = sorted(n for n, tf in conv2.tfcache.items() if tf is not None)
    print("# opened by the conversion (%d files): %s" % (len(opened), " ".join(opened)))
    extra = sorted(set(opened) - set(seen))
    if extra:
        print("# ERROR: opened but not in the closure: " + " ".join(extra))


main()
