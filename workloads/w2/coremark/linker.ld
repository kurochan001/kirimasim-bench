/* Copyright (c) 2026 The kirimasim-bench Authors
 * SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
 *
 * The memory of the W2 testbench for the CoreMark port: the program from
 * 0x00100080, and the stack at the top of the 256 KiB RAM.
 */
ENTRY(_start)

MEMORY
{
  RAM (rwx) : ORIGIN = 0x00100080, LENGTH = 256K - 0x80
}

SECTIONS
{
  .text :
  {
    KEEP(*(.text.start))
    *(.text*)
  } > RAM

  .rodata :
  {
    *(.rodata*)
    *(.srodata*)
  } > RAM

  .data :
  {
    *(.data*)
    *(.sdata*)
  } > RAM

  .bss (NOLOAD) :
  {
    . = ALIGN(4);
    _bss_start = .;
    *(.sbss*)
    *(.bss*)
    *(COMMON)
    . = ALIGN(4);
    _bss_end = .;
  } > RAM

  _stack_top = ORIGIN(RAM) + LENGTH(RAM);
}
