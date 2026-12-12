# CoreMark proposal: CoreMark as a second W2 case

[日本語](coremark-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-12, at the maintainer's request to add CoreMark. It read CoreMark's `LICENSE.md`, `README.md`, `core_main.c` and the history of its six core files in `eembc/coremark` at `1f483d5b8316`, and the Ibex/CoreMark sections of kirimasim's `docs/BENCHMARKS.md`. Nothing was built or run, and nothing is implemented.

This proposal changes a decision already approved. P8 of the [M0 proposal](m0-proposal.md), approved on 2026-12-07, keeps CoreMark out of the published results of this repository and uses a program of our own, so that no trademark is involved. The maintainer decides whether that changes.

## What CoreMark's files say

- The software is under the Apache License 2.0. `LICENSE.md` puts before it an acceptable use agreement of EEMBC for the trademark COREMARK (read on 2026-12-12).
- The agreement lets a user show the trademark only in connection with producing benchmark data with the software. It does not allow the trademark to be used with a modified, derived or otherwise altered copy of the software (1.2). The user shows notices that EEMBC owns the trademark (2.1). EEMBC can end the licence on a breach (1.4), and the user indemnifies EEMBC against claims that arise from a material breach (Article 3).
- The run rules of `README.md` allow changes only to the files `core_portme*`, and allow a change of the iteration count, the toolchain, the memory and the way the seeds are obtained. A result may be reported only if the run lasted at least 10 seconds and validated with the seeds `0,0,0x66` and `0x3415,0x3415,0x66`, and it is reported as iterations per second in the form "CoreMark 1.0 : N / C".
- `core_main.c` itself counts a run shorter than 10 seconds as an error, and then prints "Errors detected" instead of "Correct operation validated". A simulated Ibex runs far less than 10 seconds of its own time, so by CoreMark's own rules no run here is a valid CoreMark result.
- The repository has one tag, `v1.01` of 2018-05-23, which is older than the Apache licence headers. Its head is `1f483d5b8316` of 2025-05-01. At the head, five of the six core files match EEMBC's own `coremark.md5`; `coremark.h` does not, because its only change since `d5fad6bd0948` (2023-01-25) fixed a typo in a comment. At `d5fad6bd0948`, all six match.
- kirimasim's `docs/BENCHMARKS.md` runs CoreMark from Ibex `041098fe2380` on another testbench, the OpenROAD one. There, one iteration ends after 433,198 cycles and ten after 4,099,842, and Icarus 13.0 took 542 s for ten on macOS arm64. Those are kirimasim's figures, not results of this repository.
- The W2 testbench of this repository builds `ibex_core` with `RV32M(0)`, that is, without multiply instructions. CoreMark multiplies, so a build for `rv32i` needs multiplication in software.

## Points to decide

### P1: whether CoreMark joins

- A: add it as a second W2 case beside `ibex_sort`, and report only the seconds of the simulators. Recommended: the maintainer asked for it, it is the program of kirimasim's Ibex figures, so that M4 can move those comparisons here on the same footing, and P2 to P4 keep within the agreement as it is read here.
- B: keep P8 of M0 as it is, with our own program only.

### P2: the copy of CoreMark

- A: the six core files at `d5fad6bd0948`, fetched and checked by SHA-256 as the W1 designs are, and never changed, with port files of our own under `workloads/w2/coremark/`. Recommended: the run rules allow exactly such a port, and EEMBC's own `coremark.md5` shows that the core files are unchanged.
- B: the head `1f483d5b8316`. It is the newest, but its `coremark.h` differs from `coremark.md5` by a comment, so EEMBC's own check fails on it.
- C: Ibex's port at `041098fe2380`, which kirimasim uses. It is written for the memory map of Ibex's `simple_system`, so it would need changes for our testbench anyway.

### P3: the name and the notices

- A: the case is named `ibex_coremark`. Each document and summary that shows it says that CoreMark is a trademark of EEMBC, that the core files are unchanged at the pinned commit and the port is ours, and that the numbers are the seconds of simulators, not CoreMark scores. Recommended, with the reading that "Not confirmed" gives.
- B: a name without the trademark, for example `ibex_eembc`, with CoreMark named only as the origin of the files, which section 6 of the Apache License 2.0 allows. It is the safest reading of the agreement, at the cost of a name that fewer readers recognise.

### P4: what is reported

- Only the seconds and the memory of each simulator, as for every case. Never iterations per second, CoreMark/MHz or a score, and never the form "CoreMark 1.0 : N".
- The runner keeps one line of its own, made from CoreMark's validation lines: `ibex_coremark n=<iterations> seedcrc=<x> crclist=<x> crcmatrix=<x> crcstate=<x> crcfinal=<x>`. It drops CoreMark's line of iterations per second, also from the diagnostics of a failed run.
- Each summary that shows the case says that, by CoreMark's own rules, these runs are not valid CoreMark results, because they are shorter than 10 seconds, and that this is expected.

### P5: the port and the work count

- The port reads the iteration count from the count register at `0x0002000c`, which `+n` fills. It sets the seeds `0, 0, 0x66` and the data size 2000, writes its output through `0x00020000`, reads the cycle count at `0x00020008` as its timer, and ends through `0x00020004`.
- A: the same testbench as `ibex_sort`, without multiply instructions. The firmware is built for `rv32i` with GCC 13.2.0, and multiplication comes from libgcc or from a routine of the port. Recommended: one testbench, already pinned and checked, serves both cases.
- B: a second testbench with `RV32M` on, closer to kirimasim's setup, but a second testbench to pin and check.
- The work count is 10 iterations, against the run with 1, and the cycle limit stays at 100,000,000. Recommended: it matches the ten-iteration image of kirimasim's figures.

### P6: the runner and CI

- A second configuration, `workloads/w2-coremark.toml`, which `tools/run_w2.py` already reads with `--config`. `tools/build_w2.py` learns to build a firmware from several C files.
- The Ubuntu W2 step of the simulator CI checks `+n=1` for both cases with Icarus, Verilator, kirimasim and Xezim. Lyra checks it in a session on the WSL2 machine.

### P7: dependencies

- CoreMark at `d5fad6bd0948`, from `eembc/coremark`: the Apache License 2.0 with EEMBC's acceptable use agreement.
- No new tool: the same RISC-V GCC 13.2.0.

Each one is approved by the maintainer before it is used.

## What it changes in the plan

- The W2 row of the table of workloads gets two cases, `ibex_sort` and `ibex_coremark`.
- The W2 bullet says that published results may include CoreMark under P3 and P4; for W2, this replaces P8 of M0.
- M4 may replace kirimasim's CoreMark figure by this repository's case.

## What it does first

1. Pin CoreMark in `workloads/w2-coremark.toml`, with the SHA-256 of the six core files.
2. Write the port, extend `tools/build_w2.py` and `tools/run_w2.py`, and add their tests.
3. Record the expected lines with `--record`, and add the case to CI.
4. Change the plan, the README and the W2 README, with the notice of P3.

## Not confirmed

- Whether EEMBC reads a port of our own, with the core files unchanged, as an unmodified copy under 1.2 of the agreement. The run rules allow changes to `core_portme*` for valid results, which suggests that it does, but this proposal is not a legal reading. Only EEMBC can confirm it, and asking EEMBC is the maintainer's decision. P3 B avoids the question.
- Whether Ubuntu's `gcc-riscv64-unknown-elf` 13.2.0 has a libgcc for `rv32i` and `ilp32`. If it has none, the port gives the multiply routine.
- How many cycles one iteration takes on our testbench without multiply instructions, and so how long the runs of Icarus take.
- Whether every simulator prints the same CRC lines.

## Decision of 2026-12-12

The maintainer approved every recommendation on 2026-12-12: CoreMark joins W2 as the case `ibex_coremark`, with its six core files unchanged at `d5fad6bd0948` and a port of our own, on the same testbench, with a work count of 10 iterations, the notices of P3 A, and only simulator seconds reported. For W2, this replaces P8 of M0.

The case was implemented on 2026-12-12: `workloads/w2-coremark.toml`, the port under `workloads/w2/coremark/`, and the changes to `tools/build_w2.py`, `tools/run_w2.py` and the simulator CI. Building it found a fault of the W2 testbench, which answered only every other memory request; the fix changed the expected lines of `ibex_sort` too ([W2 README](../../workloads/w2/README.md)). libgcc of GCC 16.2.0 had the `rv32i` multiply and divide routines, so the port has none of its own.
