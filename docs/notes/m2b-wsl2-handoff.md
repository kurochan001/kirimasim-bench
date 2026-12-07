# M2b handoff to the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-handoff.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The M2 proposal is approved, and the standing approval is in `docs/notes/autonomy-2026-12-08.md`. Work on this branch. M2b is the Ibex processor workload with a program of our own; this handoff is for the Linux-side facts that the macOS session cannot check.

## Tasks

1. Check which RISC-V toolchains the machine has: `riscv64-unknown-elf-gcc --version`, `riscv32-unknown-elf-gcc --version`, and `clang --target=riscv32 --version`.
2. Read `docs/notes/m2-proposal.md` and kirimasim's `docs/BENCHMARKS.md`. Find the Ibex testbench used with the OpenROAD-flow-scripts snapshot at `404977691e84`, the one that prints the CRCs and the cycle count.
3. Report the testbench's firmware interface: the image format, the memory map, how the image is loaded, how the result line is printed, and whether the testbench can pass `+n` to the firmware.
4. Do not change `main`, the lock file or the designs. Write the findings in `docs/notes/m2b-wsl2-result.md` and `docs/notes/m2b-wsl2-result.ja.md`, then push this branch.

## Rules

- Read only code whose licence allows it. The Ibex snapshot is Apache-2.0; do not read GPL, LGPL or EUPL source.
- Do not commit a private path, host name or user name.
- Do not run or commit a timing session yet; this handoff is for the interface and the toolchain.
- If a file or command is missing, record that and stop rather than guessing.
