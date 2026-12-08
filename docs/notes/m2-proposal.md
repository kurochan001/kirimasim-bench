# M2 proposal: Lyra, and the processor workload

[日本語](m2-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-08. It read kirimasim's `docs/BENCHMARKS.md` (the Ibex/CoreMark and Lyra sessions), OpenROAD-flow-scripts at `404977691e84`, and Lyra at `101094e077f9`. Nothing is implemented.

## What exists

- kirimasim's Ibex setup: the RTL and testbench are the Ibex snapshot in OpenROAD-flow-scripts at `404977691e84`, the CoreMark firmware is from Ibex `041098fe2380`, and Icarus, Verilator, kirimasim and Lyra have all run it on x86-64 Linux.
- Lyra is Apache-2.0 WITH LLVM-exception, is built with Bazel, and runs on x86-64 Linux with glibc 2.34 or later. It has no tags, and the commit of the Lyra session of 2026-12-01 (`c5472293`) is no longer in its repository (checked 2026-12-08); its head is `101094e077f9`.
- P8 decided that published W2 results use a program of our own, not CoreMark.

## Points to decide

### P1: the order

- A: M2a, Lyra on the 28 cases of W1, first; then M2b, W2. Recommended, because Lyra reuses what M1 built and W2 needs a firmware design of its own.
- B: M2a and M2b together.

### P2: the Lyra pin

- A: pin the head `101094e077f9`, which is what the repository offers, and record that it is no release. Recommended.
- B: wait for a release tag.

The adapter records the commit, and `lyra --version` if it has one. The old numbers of kirimasim's Lyra sessions cannot be reproduced, because that commit is gone.

### P3: the Lyra columns

- Default build options first; `-O3` as a second column in the same session if it builds.
- Four-state only, in the four-state table: Lyra has no switch that runs a whole design in two-state mode.
- `--single-unit` for a design whose files have mixed time scales, as the Ibex case in kirimasim's records needed.

### P4: the RTL and testbench of W2

- A: the Ibex snapshot and testbench of OpenROAD-flow-scripts at `404977691e84`, which Icarus, Verilator and kirimasim have already run. Recommended: its licence is Apache-2.0, and its behaviour is recorded.
- B: Ibex's own `simple_system`, which is written for Verilator.

### P5: the program and the work count of W2

- The program is ours: sorting and a CRC, in C, with no CoreMark and no trademark. It prints one result line through the testbench.
- A: a fixed program, timed whole, with the median of several runs. B: a testbench of our own that takes `+n` and passes it to the firmware, so that the difference from a run with 1 still applies. Recommended: B if the testbench stays small; otherwise A, with the difference in the record.
- The firmware is built with a pinned RISC-V GCC (`riscv64-unknown-elf-gcc`), or with clang `--target=riscv32`. Recommended: GCC, which is packaged on both platforms.

### P6: the results

- Lyra goes in the four-state table, one column for its defaults and one for `-O3` if it is run.
- W2 has a table of its own: it measures a processor, not one mechanism, and is never called a CoreMark score.
- The RTL, testbench and firmware are pinned by commit and SHA-256, as W1 is.

### P7: CI

- Lyra: Ubuntu 24.04 only, built with Bazel, and runs W1 once with `--check`. No macOS job, because Lyra runs only on x86-64 Linux.
- W2: Icarus and Verilator in CI first, with the firmware built in the job; Lyra runs in a Linux session.
- The caches of the simulator CI are reused where the pins do not change.

### P8: dependencies

- Lyra at `101094e077f9`, with Bazel and bazelisk to build it.
- A pinned RISC-V GCC for the firmware.
- OpenROAD-flow-scripts at `404977691e84` for the Ibex RTL and testbench.

Each one is approved by the maintainer before it is used.

## Decision of 2026-12-08

The maintainer approved every recommendation on 2026-12-08: M2a before M2b, Lyra pinned at `101094e077f9`, the OpenROAD snapshot for W2, our own program, and the dependencies above. M2a starts now.

M2a is implemented and its CI is green: 25 W1 cases pass and the three recorded limitations are skipped. The first measured session remains.

## What M2a does first

1. Read Lyra's `LICENSE` and `--help` at `101094e077f9`, and pin it in `simulators/lock.toml`.
2. Add `simulators/lyra.py` and its tests, and a CI job on Ubuntu 24.04.
3. Run W1 on x86-64 Linux, and commit the session.

## Not confirmed

- The old Lyra commit is gone, so kirimasim's Lyra numbers cannot be reproduced on the same build.
- The pinned GCC 13.2.0 has not built the image; the local checks used GCC 16.2.0. The testbench passes `+n`, and the expected lines are filled.
- How long the Ibex model takes to build on GitHub's runners.
