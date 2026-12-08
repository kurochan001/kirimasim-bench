# M2b proposal: the Ibex workload

[日本語](m2b-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-08 after the WSL2 machine reported the firmware interface. It proposed the first processor workload, with a program of our own and the same difference method as W1. The first implementation is now in place; the remaining checks are listed below.

## What the WSL2 machine found

- RISC-V GCC 13.2.0 and clang 20.1.8 are on the machine. The GCC command reports `riscv64-unknown-elf`; the WSL2 run built RV32I with `-march=rv32i -mabi=ilp32`.
- The testbench reads a 32-bit-word `$readmemh` image into 64 Ki words of RAM. The RAM base and boot address are `0x00100000`, and the core's first fetch is `0x00100080`; the default image is `ram.hex`, selected by `+image`.
- The firmware writes result bytes to `0x00020000`, exits by writing to `0x00020004`, and can read the cycle count at `0x00020008`. The testbench accepts `+image` and `+cycles`, but not `+n`.
- The 37 RTL files of the recorded P3 input set match the OpenROAD snapshot at `404977691e84` byte for byte. The testbench's SHA-256 is `1b21d828813b6aeb262051eae78ae68264a9e21f1c7f044ff2982b52553306a4`.

## Points to decide

### P1: the testbench and the work count

- A: add a 32-bit count register at `0x0002000c` to the recorded testbench, fill it from `+n` before the core starts, and let the firmware read it. Recommended: it keeps the difference from a run with 1, and the change is small.
- B: write a new testbench. More work, and it would lose the recorded behaviour unless it is checked against the same RTL and firmware interface.

### P2: the firmware

- A small C program sorts a fixed array and computes a CRC, with no CoreMark and no trademark.
- It reads the count from `0x0002000c`, writes one line such as `ibex_sort n=<count> crc=<value> sum=<value>` to `0x00020000`, and exits through `0x00020004`.
- A tiny start-up file sets the stack pointer and calls `main`; no C library is needed for sorting and CRC.

### P3: the image and the toolchain

- Build with the pinned RISC-V GCC 13.2.0, `-march=rv32i -mabi=ilp32`, and a linker script that puts the program at `0x00100080`, with 0x80 bytes of padding in the image.
- Convert the ELF to a binary, then to 32-bit little-endian words for `$readmemh`. The commands are implemented in `tools/build_w2.py`; the WSL2 machine verified them with GCC 13.2.0.
- The firmware source, linker script, start-up file and image recipe live under `workloads/w2/`, with SHA-256 values in the workload list.

### P4: the workload format and the runner

- A: extend the W1 runner and adapters to accept several design files, a top and run-time plusargs. It is one code path, but it changes working W1 code.
- B: a separate `tools/run_w2.py` that reuses the timing, machine record and report functions, with a processor-specific build. This is the implementation now in place for `--record`, `--check` and `--measure`; W1 stays unchanged.

### P5: CI

- Build the firmware in the job, then build the Ibex model with Icarus and Verilator and run it once with `+n=1`.
- Compare the result line with `expected_small`. Lyra runs in a Linux session, not in this first CI job.
- The W2 check is a step in the Ubuntu job of the simulator workflow, after the W1 check; it needs the RISC-V toolchain.

### P6: the results

- W2 has a table of its own and is never called a CoreMark score.
- The RTL, testbench, firmware and image are pinned by commit and SHA-256, as W1 is.

## Not confirmed

- Lyra passes the `+n=1` check with the M2a build on the maintainer's WSL2 machine ([result](m2b-wsl2-lyra-result.md)); Icarus, Verilator and kirimasim pass it on the Ubuntu CI.
- The count=1000 expected line is confirmed with Verilator; the long Icarus run has not completed. The first measured session runs on the `handoff/m2a-wsl2` branch.

## Decision of 2026-12-08

The standing approval in `docs/notes/autonomy-2026-12-08.md` applies. The implementation uses P1 B, a new small testbench with the same memory map and `+n`, and the separate runner. Icarus, Verilator and kirimasim pass the `+n=1` check; GCC 13.2.0 is confirmed on WSL2, the Ubuntu CI passes with Icarus, Verilator and kirimasim, and Lyra remains. The measure mode is in place and tested with a fake simulator; the first real session remains.
