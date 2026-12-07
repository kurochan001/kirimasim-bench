# M2b follow-up to the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-follow-up.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The interface report is received and is now on `main`. Two facts are still needed before the firmware and the work-count path can be written.

## Tasks

1. Copy the exact `tb.sv` used for the P3 input set, whose SHA-256 is `1b21d828813b6aeb262051eae78ae68264a9e21f1c7f044ff2982b52553306a4`, to `docs/notes/m2b-inputs/tb.sv` on this branch. This is a temporary place so the simulator CI does not run for a source file; the main session will move it to `workloads/w2/` later. Report its SHA-256 and where it came from.
2. Confirm that RISC-V GCC 13.2.0 builds a minimal RV32I program with `-march=rv32i -mabi=ilp32`, and find the commands that turn it into a 32-bit-word `$readmemh` image with the byte order the testbench expects. Report the compile, objcopy and conversion commands.
3. Do not run a simulator or a timing session. Do not change `main`, the lock file or the W1 designs. Push this branch.
