/*
 * Copyright (c) 2026 The kirimasim-bench Authors
 * SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
 *
 * The CoreMark port of kirimasim-bench for the W2 testbench
 * (docs/notes/coremark-proposal.md). Written for this repository; CoreMark's
 * own files are used unchanged. CoreMark is a trademark of EEMBC.
 *
 * The timer counts cycles of the testbench's 10 ns clock. A simulated run is
 * far shorter than the 10 seconds that CoreMark's rules ask for, so CoreMark
 * reports every run here as not valid for a score, as expected: only the
 * simulators' seconds are measured, never a CoreMark score.
 */
#include <stdarg.h>

#include "coremark.h"

#define OUTPUT_REG ((volatile ee_u8 *)0x00020000u)
#define CYCLE_REG ((volatile ee_u32 *)0x00020008u)
#define COUNT_REG ((volatile ee_u32 *)0x0002000cu)

/* The testbench's clock has a period of 10 ns. */
#define TICKS_PER_SECOND 100000000u

/* The seeds of CoreMark's performance run; the fourth is the iteration count,
 * which portable_init takes from the testbench. */
volatile ee_s32 seed1_volatile = 0x0;
volatile ee_s32 seed2_volatile = 0x0;
volatile ee_s32 seed3_volatile = 0x66;
volatile ee_s32 seed4_volatile = 1;
volatile ee_s32 seed5_volatile = 0;

ee_u32 default_num_contexts = 1;

static CORE_TICKS start_ticks;
static CORE_TICKS stop_ticks;

void start_time(void)
{
    start_ticks = *CYCLE_REG;
}

void stop_time(void)
{
    stop_ticks = *CYCLE_REG;
}

CORE_TICKS get_time(void)
{
    return stop_ticks - start_ticks;
}

secs_ret time_in_secs(CORE_TICKS ticks)
{
    return ticks / TICKS_PER_SECOND;
}

void portable_init(core_portable *p, int *argc, char *argv[])
{
    (void)argc;
    (void)argv;
    if (sizeof(ee_ptr_int) != sizeof(ee_u8 *))
        ee_printf("ERROR! ee_ptr_int does not hold a pointer\n");
    if (sizeof(ee_u32) != 4)
        ee_printf("ERROR! ee_u32 is not 32 bits\n");
    seed4_volatile = (ee_s32)*COUNT_REG;
    p->portable_id = 1;
}

void portable_fini(core_portable *p)
{
    p->portable_id = 0;
}

/* GCC may call these for copies and clears even with -fno-builtin. */
void *memset(void *target, int value, ee_size_t size)
{
    ee_u8 *bytes = target;
    while (size--)
        *bytes++ = (ee_u8)value;
    return target;
}

void *memcpy(void *target, const void *source, ee_size_t size)
{
    ee_u8 *to = target;
    const ee_u8 *from = source;
    while (size--)
        *to++ = *from++;
    return target;
}

static void put_char(char c)
{
    *OUTPUT_REG = (ee_u8)c;
}

static int put_text(const char *text)
{
    int count = 0;
    while (*text) {
        put_char(*text++);
        ++count;
    }
    return count;
}

/* An unsigned number in base 10 or 16, padded to width with zeroes or
 * spaces. */
static int put_number(ee_u32 value, ee_u32 base, int width, char pad, int negative)
{
    static const char digits[] = "0123456789abcdef";
    char buffer[12];
    int used = 0;
    int count = 0;
    do {
        buffer[used++] = digits[value % base];
        value /= base;
    } while (value);
    if (negative)
        buffer[used++] = '-';
    while (width-- > used) {
        put_char(pad);
        ++count;
    }
    while (used) {
        put_char(buffer[--used]);
        ++count;
    }
    return count;
}

/* The subset of printf that CoreMark's report uses: %d, %u, %x, %s, %c and
 * %%, with an optional 0 flag, a width and an l length. */
int ee_printf(const char *fmt, ...)
{
    va_list args;
    int count = 0;
    va_start(args, fmt);
    while (*fmt) {
        if (*fmt != '%') {
            put_char(*fmt++);
            ++count;
            continue;
        }
        ++fmt;
        char pad = ' ';
        int width = 0;
        if (*fmt == '0') {
            pad = '0';
            ++fmt;
        }
        while (*fmt >= '0' && *fmt <= '9')
            width = width * 10 + (*fmt++ - '0');
        while (*fmt == 'l')
            ++fmt;
        switch (*fmt) {
            case 'd': {
                ee_s32 value = va_arg(args, ee_s32);
                ee_u32 magnitude = value < 0 ? 0u - (ee_u32)value : (ee_u32)value;
                count += put_number(magnitude, 10, width, pad, value < 0);
                break;
            }
            case 'u':
                count += put_number(va_arg(args, ee_u32), 10, width, pad, 0);
                break;
            case 'x':
                count += put_number(va_arg(args, ee_u32), 16, width, pad, 0);
                break;
            case 's':
                count += put_text(va_arg(args, const char *));
                break;
            case 'c':
                put_char((char)va_arg(args, int));
                ++count;
                break;
            case '%':
                put_char('%');
                ++count;
                break;
            default:
                put_char('?');
                ++count;
                break;
        }
        if (*fmt)
            ++fmt;
    }
    va_end(args);
    return count;
}
