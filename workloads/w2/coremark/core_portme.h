/*
 * Copyright (c) 2026 The kirimasim-bench Authors
 * SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
 *
 * The CoreMark port of kirimasim-bench for the W2 testbench
 * (docs/notes/coremark-proposal.md). Written for this repository; CoreMark's
 * own files are used unchanged. CoreMark is a trademark of EEMBC.
 *
 * The testbench gives the port four words: an output byte at 0x00020000, the
 * exit at 0x00020004, the cycle count at 0x00020008 and the work count, which
 * +n fills, at 0x0002000c. The work count is the number of iterations.
 */
#ifndef CORE_PORTME_H
#define CORE_PORTME_H

#define HAS_FLOAT 0
#define HAS_TIME_H 0
#define USE_CLOCK 0
#define HAS_STDIO 0
#define HAS_PRINTF 0

#define COMPILER_VERSION "GCC" __VERSION__
#define COMPILER_FLAGS "see the manifest of tools/build_w2.py"
#define MEM_LOCATION "STATIC"

typedef signed short ee_s16;
typedef unsigned short ee_u16;
typedef signed int ee_s32;
typedef unsigned char ee_u8;
typedef unsigned int ee_u32;
typedef ee_u32 ee_ptr_int;
typedef unsigned int ee_size_t;
typedef ee_u32 CORE_TICKS;

#define NULL ((void *)0)
#define align_mem(x) (void *)(4 + (((ee_ptr_int)(x)-1) & ~3))

/* The seeds are read from volatile variables, and the port sets the
 * iteration count from the testbench before CoreMark reads it. */
#define SEED_METHOD SEED_VOLATILE
#define MEM_METHOD MEM_STATIC
#define MULTITHREAD 1
#define USE_PTHREAD 0
#define USE_FORK 0
#define USE_SOCKET 0
#define MAIN_HAS_NOARGC 1
#define MAIN_HAS_NORETURN 0

extern ee_u32 default_num_contexts;

typedef struct CORE_PORTABLE_S
{
    ee_u8 portable_id;
} core_portable;

void portable_init(core_portable *p, int *argc, char *argv[]);
void portable_fini(core_portable *p);
int ee_printf(const char *fmt, ...);

#endif
