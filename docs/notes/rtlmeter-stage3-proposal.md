# RTLMeter stage 3 proposal: XiangShan and Vortex, with C++ and DPI-C (W4)

[日本語](rtlmeter-stage3-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-12, after stages 1 and 2 of W4 were implemented, and approved on 2026-12-12 (see the end). The [RTLMeter proposal](rtlmeter-proposal.md), approved on 2026-12-12, leaves stage 3 to a proposal of its own (P8): XiangShan and Vortex come with C++ files that their testbenches call through DPI-C. Nothing was implemented when it was written.

## What was read, run and not run

- Read at RTLMeter `426a12c`: the `descriptor.yaml`, the licence files, the C++ files and `tests/post.bash` of XiangShan and Vortex, Vortex's testbench and `VX_platform.vh`, and XiangShan's testbench and the small Verilog files of `src/common/` and `src/mini-chisel6/`. The text strings of their program images were looked at.
- Read elsewhere: the English text of the Mulan Permissive Software License, Version 2, in RTLMeter's `LICENSE-XiangShan`; the part on DPI-C of kirimasim's `docs/REFERENCE_MANUAL.md` at 0.6.1; Xezim's `docs/dpi-guide.md` at 0.11.7; and, at Lyra's pinned commit, its `README.md`, `docs/architecture/project_model.md`, `src/lyra/cli/command_line.cpp` and `src/lyra/cli/main.cpp`, which are under the Apache License 2.0 with LLVM Exceptions.
- Fetched but not read in full: Vortex's 135 source files and XiangShan's `mini-chisel6` sources (40 MB), for the trials and the licence search.
- Not fetched: XiangShan's other three configurations (288 MB) and its `linux` image.
- Ran, on the macOS arm64 machine, as trials that keep no timing: `hello` of XiangShan `mini-chisel6` and of Vortex `mini`, and `dhry` of XiangShan with `+iterations=1`, on Verilator 5.054, kirimasim 0.6.1 and Xezim 0.11.7; `sgemm` and `saxpy` of Vortex with `+iterations=1` on Verilator; and a DPI-C import of our own on a local Icarus 14.0 (devel) build.
- Not run: Lyra, which runs only on x86-64 Linux; the pinned Icarus 13.0; the other configurations; any test at RTLMeter's count.

## The designs

| | XiangShan | Vortex |
| --- | --- | --- |
| Origin | OpenXiangShan/XiangShan at `8fae59b` | vortexgpgpu/vortex at `e80ee2c`, and pulp-platform/fpnew at `79e4531` |
| Licences | Mulan PSL v2 | Apache-2.0; 21 files of `src/fpnew/` carry SHL-0.51 in their headers |
| C++ files | `assert.cpp`, `flash.cpp`, `ram.cpp`, `sdcard.cpp` and `common.h`, and a `constantin.cpp` for each configuration | `src/dpi/memory.cpp` |
| DPI-C imports | `ram_read`, `ram_write`, `flash_read`, `sd_setaddr`, `sd_read`, `xs_assert`, and 26 functions `*_constantin_read` in `mini-chisel6`, all with `int` and `longint` arguments | `mem_load`, `mem_check` and `mem_access`, which passes a packed `bit` vector as wide as a memory line |
| Headers the C++ needs | None of a simulator | `svdpi.h` |
| Configurations | `mini-chisel6` (40 MB of Verilog), `mini-chisel3` (66 MB), `default-chisel6` (84 MB), `default-chisel3` (138 MB) | `mini`, `sane`, `huge` |
| Tests | `hello`, `cmark`, `dhry`, `microbench`, `linux` | `hello`, `sgemm`, `saxpy` |
| Pass line | `Hit Good Trap` | `TEST PASSED` |

- XiangShan's testbench writes the count of `+iterations` into the simulated memory through `ram_write`, and the C++ loads `program.bin`. Vortex's testbench loads `init.bin`, writes the registers in `dcrs.bin`, and compares the memory with `post.bin` through `mem_check`.
- Vortex also imports `dpi_trace`, which only its macro `TRACE` calls when `SV_DPI` is defined; the descriptor does not define it, and `memory.cpp` does not define the function.
- At RTLMeter's counts, XiangShan `mini-chisel6` `dhry` (975 iterations) runs 341,981 cycles, and Vortex `mini` `sgemm` and `saxpy` (3 iterations each) 4,186,488 and 3,846,786.

## Licences

- XiangShan: `LICENSE-XiangShan` is the Mulan Permissive Software License, Version 2, in Chinese and in English. Its English text was read on 2026-12-12. It grants copyright and patent licences, asks a distributor to give the licence and keep the notices, has no copyleft term, and does not take effect by an agreement. It says that the Chinese text holds where the two differ. The C++ files of `src/common/` say that they are under Mulan PSL v2; the `constantin.cpp` files have no licence line.
- Vortex: `LICENSE-Vortex` and `LICENSE-fpnew` are both the text of the Apache License 2.0. The 21 files under `src/fpnew/` carry the Solderpad Hardware License 0.51 in their headers, 11 of them as SPDX lines. That licence was read for OpenTitan in stage 2.
- A search of Vortex's sources and of the XiangShan files fetched found no text of the GPL, the LGPL or the EUPL.
- The programs. XiangShan's `cmark` is CoreMark (P5). Its `dhry` image prints "Dhrystone Benchmark, Version %s" with "C, Version 2.2". Its `microbench` image names the source files of QuickLZ, which its author distributes under the GPL or a commercial licence; which licence this copy has is not confirmed. Its `linux` test boots Linux, whose kernel is under the GPL-2.0; the image was not fetched. Vortex's `hello` image holds "Hello World!", and its `sgemm` and `saxpy` images hold no text; where their sources are is not confirmed.

## The trial runs

| Run | Verilator 5.054 | kirimasim 0.6.1 | Xezim 0.11.7 |
| --- | --- | --- | --- |
| XiangShan `mini-chisel6` `hello` | Passes; 4,804 cycles, equal to `expectedCycles`; built in 357 s | Passes; 4,804 cycles; 129 s in all; peak memory 2.1 GB | Passes; 4,803 cycles; 82 s in all; peak memory 2.4 GB |
| XiangShan `mini-chisel6` `dhry`, `+iterations=1` | Passes; 39,337 cycles | Passes; 39,337 cycles; 790 s in all | Passes; 39,336 cycles; 228 s in all |
| Vortex `mini` `hello` | Passes; 40,897 cycles, equal to `expectedCycles`; built in 19 s | Stops at `$bits` of a name through an element of an interface array | Prints the design's error messages from the start, and had not ended after ten minutes |
| Vortex `mini` `sgemm`, `+iterations=1` | Passes; 1,395,496 cycles | Not run | Not run |
| Vortex `mini` `saxpy`, `+iterations=1` | Passes; 1,282,262 cycles | Not run | Not run |

- Each run used the descriptor's files and defines and our cycle counter, as in stages 1 and 2. The C++ files went to Verilator and Xezim as sources, and to kirimasim as a shared library built with the system's `clang++` and given with `-sv_lib`. The times are from one run on a loaded machine and only show the size; they are not results.
- At about 50 cycles a second after its start, kirimasim would need about two hours for one run of XiangShan `dhry` at RTLMeter's count; this is an estimate from the trial, not confirmed.
- Vortex: `VX_platform.vh` defines its macros, such as `UNUSED_VAR` and `IGNORE_UNUSED_BEGIN`, only when `SYNTHESIS` or `VERILATOR` is defined, so kirimasim and Xezim stop at the first use without `VERILATOR`. With it (P7 A), kirimasim stops where `UNUSED_VAR` applies `$bits` to a name that goes through an element of an interface array. Xezim prints "missed mshr replay" and "invalid write enable mask" from the design's own checks from time 5 on; at 103,516 cycles, more than the test's 40,897, it had not ended and was stopped.
- Icarus 14.0 (devel) reports a syntax error at the `import "DPI-C"` line of a small example of our own, so it cannot run either design.
- Lyra has `--dpi-link`, which compiles a C or C++ source and links it, and `--sv_lib` (its `command_line.cpp`). It was not run.
- XiangShan's `ram.cpp` maps 8 GB of address space for the simulated memory; the peak resident memory stays near 2 GB.

## Points to decide

### S1: the designs and their configurations

- A: XiangShan `mini-chisel6` and Vortex `mini`, the smallest configuration of each. Recommended: XiangShan runs on three simulators, and Vortex, which runs on Verilator alone for now, is the first W4 design whose memory is C++ code called with wide packed arguments.
- B: XiangShan `mini-chisel6` alone, and Vortex when a four-state simulator runs it.
- C: also larger configurations, such as XiangShan `default-chisel6` and Vortex `sane`. They were not tried; they need more memory and time.

### S2: licences and tests

- A: use XiangShan under Mulan PSL v2, and Vortex with its SHL-0.51 files. Measure XiangShan `dhry` and Vortex `sgemm` and `saxpy`, and check `hello` of both. Leave out XiangShan's `cmark` (P5 A), `microbench` (QuickLZ, whose licence in this copy is not confirmed) and `linux` (a kernel under the GPL-2.0, and 6.3 million cycles). Report only the simulators' seconds and memory for `dhry`, as in stages 1 and 2. Recommended: it keeps the rule of P3 A for programs as well, and leaves out nothing that the licences allow.
- B: also `microbench` and `linux`, with the seconds of simulators only. Running a program under the GPL is allowed, but the reasons of P3 A apply, and `linux` is long.
- C: leave XiangShan out, because the Chinese text of its licence holds and was not read here.

### S3: how the C++ reaches each simulator

- A: each simulator gets the same C++ files in the way its documents describe. Recommended: each tool compiles or loads them as it is meant to.
  - Verilator: the C++ files on its command line, with `-CFLAGS -I<folder>` for their headers; it compiles them into the model, as RTLMeter does.
  - kirimasim: the runner builds one shared library from the C++ files with the C++ compiler that Verilator already needs, and passes it with `-sv_lib`.
  - Xezim: the C++ files in its file list; it compiles them with `$CXX` or `clang++` and its own `svdpi.h`.
  - Lyra: each C++ file with `--dpi-link`. Not confirmed by a run.
  - Icarus: a skip, because it does not accept `import "DPI-C"`.
- B: one shared library for every simulator, loaded with `-sv_lib` or its like. It treats the simulators more alike, but Verilator would no longer run as RTLMeter runs it.
- `svdpi.h`, which Vortex's `memory.cpp` includes, comes from IEEE 1800 (Annex I), so this repository keeps no copy of it. For kirimasim, the runner takes the folder of kirimasim's own copy from an option, such as `--dpi-include kirimasim=<folder>`.

### S4: the lists

- The lists get the keys `cpp_sources`, `cpp_includes` and `cpp_defines`, from the descriptor's `cppSourceFiles`, `cppIncludeFiles` and `cppDefines`, each file with its SHA-256. `tools/w4_list.py` writes them, `tools/check_lists.py` checks them, and the runner no longer refuses `cppSourceFiles`.
- Vortex gets the define `VERILATOR` on every simulator, with the reason above, as P7 A says.
- There is no other choice here; the format is that of stages 1 and 2.

### S5: CI

- A: a leg of its own for stage 3 in the Ubuntu job, and stage 3 in the Xezim job, as for stages 1 and 2: `hello` once, and each measured test once with `+iterations=1`, on every simulator that passes it. A design or simulator that does not fit 120 minutes is checked only in the maintainer's sessions (P9). Recommended.
- B: stage 3 only in the maintainer's sessions.
- Verilator built XiangShan in 357 s here, on 18 cores; GitHub's Ubuntu runner has 4 cores and 16 GB, and how long and how much memory the build needs there is not confirmed. kirimasim's `dhry` with `+iterations=1` took 790 s here.

### S6: dependencies

- No new tool. The C++ compiler is the one that Verilator already needs, and no program is built: the images are RTLMeter's.
- RTLMeter stays at `426a12c`.

Each one is approved by the maintainer before it is used.

## What it changes in the plan

- The W4 row and bullet get stage 3: XiangShan `mini-chisel6` with `dhry`, and Vortex `mini` with `sgemm` and `saxpy`, whose C++ files the simulators call through DPI-C.
- P8 of the RTLMeter proposal is answered.

## What it does first

1. Extend `tools/w4_list.py`, `tools/check_lists.py` and `tools/run_w4.py` for the C++ files, with tests that use a small C file of our own.
2. Write `workloads/w4/xiangshan_mini_chisel6.toml` and `workloads/w4/vortex_mini.toml`, and record their lines with `--record`.
3. Add stage 3 to the CI, then change the plan, the README and the user manual.

## Not confirmed

- Whether Lyra runs the two designs with `--dpi-link`: a run on the maintainer's Linux machine shows it.
- Whether the pinned Icarus 13.0 also refuses `import "DPI-C"`: the same small example on that build shows it.
- How long Verilator takes, and how much memory it needs, to build XiangShan on GitHub's runner, and whether stage 3 fits 120 minutes there: the first CI run shows it.
- How long kirimasim and Xezim take for XiangShan `dhry` at RTLMeter's count, and whether their counts agree with `expectedCycles`: the first measured session shows it.
- Why Xezim reports errors on Vortex, and whether a later kirimasim runs Vortex: later versions show it.
- The licence of QuickLZ in XiangShan's `microbench` image, of XiangShan's Dhrystone 2.2, and of Vortex's programs: the sources of those programs at the commits that `origin` names would show it.
- Where an installed kirimasim keeps `svdpi.h`: kirimasim's documents or a build show it.

## Decision of 2026-12-12

The maintainer approved every recommendation on 2026-12-12: XiangShan `mini-chisel6` and Vortex `mini` (S1 A); XiangShan under Mulan PSL v2 and Vortex with its SHL-0.51 files, with XiangShan `dhry` and Vortex `sgemm` and `saxpy` measured, `hello` of both checked, no `cmark`, `microbench` or `linux`, and only the simulators' seconds and memory for `dhry` (S2 A); the C++ files given to each simulator in the way its documents describe, a skip for Icarus, and no copy of `svdpi.h` (S3 A); the list keys and `VERILATOR` for Vortex (S4); a leg of its own for stage 3 in the Ubuntu job, and stage 3 in the Xezim job (S5 A); and S6 as written.

Stage 3 was implemented on 2026-12-12: the lists `xiangshan_mini_chisel6.toml` and `vortex_mini.toml`, the keys `cpp_sources`, `cpp_includes` and `cpp_defines`, the runner's handling of C++ files with the option `--dpi-include`, and a leg of its own in the Ubuntu CI. The pinned Icarus 13.0, built on the macOS machine, reports the same syntax error at `import "DPI-C"`. The [W4 README](../../workloads/w4/README.md) has the results of the check.
