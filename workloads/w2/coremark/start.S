# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#
# Start-up of the CoreMark port (docs/notes/coremark-proposal.md): set the
# stack, clear .bss, run main, and end the simulation through the exit word
# at 0x00020004 with main's return value.

.section .text.start,"ax",@progbits
.globl _start
.type _start,@function
_start:
  la sp, _stack_top
  la t0, _bss_start
  la t1, _bss_end
1:
  bgeu t0, t1, 2f
  sw zero, 0(t0)
  addi t0, t0, 4
  j 1b
2:
  call main
  li t0, 0x00020004
  sw a0, 0(t0)
3:
  j 3b
.size _start, .-_start
