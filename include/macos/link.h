#ifndef _FREETZ_MACOS_LINK_H
#define _FREETZ_MACOS_LINK_H
/* macOS has no <link.h> of glibc, host tools only use its ElfW() macros */
#include <stdint.h>
#include <elf.h>

#ifndef __ELF_NATIVE_CLASS
#define __ELF_NATIVE_CLASS __WORDSIZE
#endif
#define ElfW(type)	_ElfW (Elf, __ELF_NATIVE_CLASS, type)
#define _ElfW(e,w,t)	_ElfW_1 (e, w, _##t)
#define _ElfW_1(e,w,t)	e##w##t
#endif
