# RTLMeter proposal: larger processors from RTLMeter (W4)

[日本語](rtlmeter-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-12, at the maintainer's request to add a processor workload made from the designs of Verilator's RTLMeter. The request was written against `main` at `9da1669`. Since then `main` has gained the CoreMark case of W2 and a fix of the W2 testbench (`6d5cec8`), and this proposal takes both into account. Nothing is implemented.

## What was read, run and not run

- Read at RTLMeter `426a12c`: `README.rst`, `LICENSE`, `docs/source/descriptor.rst`, `docs/source/import.rst`, `docs/source/gettingstarted.rst` and `src/rtlmeter/schema.yaml`. Also the harness code that runs Verilator and checks the cycles, `rtl/`, every design's `descriptor.yaml` and licence files, and the testbenches and `tests/post.bash` of XuanTie-C906, XuanTie-C910, VeeR-EL2 and OpenTitan. The text strings of their prebuilt program images were looked at.
- Read elsewhere: Xezim's `README.md` and `docs/command-line.md` at `0.11.7`, and the Dhrystone header in VeeR-EL2's own repository at the commit that RTLMeter names.
- Fetched but not read in full: the source folders of XuanTie-C906, VeeR-EL2, BlackParrot and Caliptra, for the trial runs below. They are under the Apache License 2.0, BSD-3-Clause and the Solderpad Hardware License 0.51.
- Not fetched: anything of OpenPiton other than its `descriptor.yaml` and licence files, because one of its parts is under the GPL-2.0. No source of Verilator, Icarus Verilog or any other tool under the GPL, the LGPL or the EUPL was read.
- Ran, on the macOS arm64 machine, as trials that keep no timing: XuanTie-C906 `hello` and VeeR-EL2 `hello`, on Verilator 5.054, kirimasim 0.6.1 built from its pinned commit, Xezim 0.11.7 and a local Icarus 14.0 (devel) build. Also the front end of kirimasim 0.6.1 on BlackParrot `1x1` and on Caliptra.
- Not run: RTLMeter's own harness, any test other than `hello`, C910, OpenTitan and the other designs, the pinned Icarus 13.0, and Lyra, which runs only on x86-64 Linux.
- Searched for but not found: the blog post on slang and RTLMeter that the request cites, and Celox's pull requests #3449 and #4892. What the request says they say is checked below by other means, or left as not confirmed.

## What RTLMeter is

- A set of open-source designs with testbenches, test programs and expected cycle counts, made to measure Verilator, at <https://github.com/verilator/rtlmeter>. The head of `main` on 2026-12-12 is `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0`, a commit of 2026-12-11.
- RTLMeter's own files are under the Apache License 2.0 (`LICENSE`, and the SPDX lines of its harness). Its README says that `designs/` holds imported code with changes for RTLMeter, that copyright stays with the authors, and that the licences are in the design folders. Under `origin`, each `descriptor.yaml` names the repositories, their full commits and the licence files.
- Its harness needs Python 3.10, Verilator 5.024 or newer, GNU `time`, and the Python packages PyYAML, jsonschema, tabulate, termcolor, numpy, scipy and scikit-learn. This proposal does not use the harness; it uses what the descriptors say.
- A `descriptor.yaml` gives the source files in order, the include files, the defines, the top module, the main clock and Verilator's options. For each test it gives the program files, the arguments such as `+iterations=N`, tags and `expectedCycles`. Configurations add to these, in the order that `docs/source/descriptor.rst` gives.
- `+iterations` is not special to the harness. Each testbench reads it with `$value$plusargs` and writes it into the program's memory, where the program reads its count.
- The harness counts the posedges of the main clock in `rtl/__rtlmeter_utils.sv`, through a `$root` path. A test fails unless that count equals `expectedCycles` exactly. A test passes when its `tests/post.bash` finds the testbench's pass line: `TEST PASSED` for the XuanTie cores, `TEST_PASSED` for VeeR, and two lines for OpenTitan.
- Every test program is a prebuilt image; no program source is in the repository. `docs/source/import.rst` asks contributors to provide the executables as blobs.

## The designs

| Design | Licences | C++ or DPI-C | Configurations | Tests | Folder size |
| --- | --- | --- | --- | --- | --- |
| XuanTie-C906 | Apache-2.0 | None | One | hello, cmark, memcpy | 6.6 MB, 301 files |
| XuanTie-C910 | Apache-2.0 | None | One, tagged `hier` | hello, cmark, memcpy | 20.7 MB, 477 files |
| XuanTie-E902 | Apache-2.0 | None | One | hello, cmark, memcpy | 3.1 MB, 130 files |
| XuanTie-E906 | Apache-2.0 | None | One | hello, cmark, memcpy | 5.9 MB, 256 files |
| VeeR-EL2 | Apache-2.0 | None | default, hiperf, asic | hello, cmark, cmark_iccm, dhry | 1.9 MB, 73 files |
| VeeR-EH1 | Apache-2.0 | None | default, hiperf, asic | hello, cmark, cmark_iccm, dhry | 1.6 MB, 59 files |
| VeeR-EH2 | Apache-2.0 | None | default, hiperf, asic | The tests of EH1, and multithreaded `_mt` versions | 2.6 MB, 72 files |
| OpenTitan | Apache-2.0 | None in the testbench; the RTL was not searched | One | hello, cmark, sha, rsa, aes | 17.2 MB, 660 files |
| HummingbirdV2-E203 | Apache-2.0 | None | default, nodelay | hello, cmark, dhry | 2.1 MB, 142 files |
| Servant | ISC | None | serv, qerv | hello, cmark, dhry, phil | 0.2 MB, 36 files |
| XiangShan | MulanPSL-2.0 | C++ and DPI-C | mini and default, each with chisel3 and chisel6 | hello, cmark, dhry, microbench, linux | 331 MB, 45 files |
| Vortex | Apache-2.0 | C++ and DPI-C | mini, sane, huge | hello, sgemm, saxpy | 1.7 MB, 148 files |
| Caliptra | Apache-2.0 | None in the descriptor | One | hello, hmac, mlkem, sha3, trng | 13.4 MB, 660 files |
| BlackParrot | BSD-3-Clause, Solderpad 0.51 | None | 1x1, 2x2, 4x4 | hello, cmark, dhry | 4.2 MB, 377 files |
| HammerBlade | Solderpad 0.51, BSD-3-Clause, Apache-2.0 | None | 16x8, 2x1 | hello, amoadd | 2.4 MB, 182 files |
| OpenPiton | BSD-3-Clause, GPL-2.0 (OpenSPARC T1), Solderpad 0.51, Apache-2.0 | C++ | 1x1 to 32x32 | hello, token, fib, dhry | 21.7 MB, 354 files |
| NVDLA | NVIDIA Open NVDLA License and Agreement v1.0 | None | One | hello, conv, pool, relu, gnet, anet | 45.4 MB, 428 files |

RTLMeter also has `Example`, a small sample of its own, which is not a processor. The sizes are sums from the repository's file list at `426a12c`.

## The trial runs

| Run | Verilator 5.054 | kirimasim 0.6.1 | Xezim 0.11.7 | Icarus 14.0 (devel) |
| --- | --- | --- | --- | --- |
| XuanTie-C906 `hello` | Passes; 3326 cycles, equal to `expectedCycles` | Passes; 3325 cycles | Passes; 3325 cycles | Passes with our cycle counter; 3326 cycles |
| VeeR-EL2 `hello`, default | Passes; 2229 cycles, equal to `expectedCycles` | Stops: `$readmemh` into an associative array is not implemented | Passes; 2229 cycles | Stops: syntax errors at an unpacked `localparam int` array and at a class with constraints |
| BlackParrot `1x1` | Not run | Stops, as below | Not run | Not run |
| Caliptra | Not run | Stops, as below | Not run | Not run |

- Each run used the descriptor's files, include folders and defines, and passed the main clock as `__RTLMETER_MAIN_CLOCK`. kirimasim ran with `--single-unit`, and Verilator with `--binary --timing`, as in W2.
- Icarus does not accept the `$root` path of RTLMeter's cycle counter. A plain counter of our own, with the same module name, works on all four simulators.
- The cycle counts differ by one between simulators. The testbench ends with `$finish` after a delay that falls on a clock edge, and whether that edge is counted depends on the order of events in that time step, which IEEE 1800 leaves open (clause 4.7). So the count cannot be part of the result line (P6).
- BlackParrot needs a default time scale (`--timescale=1ns/1ps`), as Verilator's option `-Wno-TIMESCALEMOD` suggests. Then slang reports one rule: in `bp_nonsynth_dram.sv`, the array `mem` is written by an `always_ff` procedure and by `$readmemh` in an `initial` block, which IEEE 1800 does not allow (clause 9.2.2.4). With `-Wno-multiple-always-assigns` the front end goes on, but kirimasim refuses to run such a design. The descriptor's eight `-G` parameters were not passed, because kirimasim 0.6.1 lists no option for them.
- RTLMeter's copy of Caliptra keeps only the assertion macros that it uses when `VERILATOR` is defined (`caliptra_prim_assert_dummy_macros.svh`). Without `-DVERILATOR` the macros are unknown. With it, slang reports 208 `force` statements on non-constant selects (clause 10.6.2) and 46 variables in `caliptra_top_tb_axi_complex.sv` with both continuous and procedural assignments (clause 6.5). With both rules relaxed, the front end goes on in under a second, but kirimasim refuses to run the 46 mixed assignments.
- So the request's note holds for kirimasim 0.6.1: neither BlackParrot nor Caliptra runs. The cause is a few constructs outside the standard, mostly in the testbenches, and not a failure of slang to read or elaborate them.

## The request's notes, checked

| Note | Checked | What was seen |
| --- | --- | --- |
| The repository and its head `426a12c` | Yes | The head on 2026-12-12; a commit of 2026-12-11 |
| Apache-2.0 for RTLMeter, the designs' licences in their folders | Yes | As written; `Example` and one part of HammerBlade use RTLMeter's own licence |
| The harness needs Verilator | Yes | Also Python 3.10 and seven Python packages |
| What a descriptor holds | Yes | As written, and the order in which configurations add to it |
| Pass decided by `tests/post.bash` | Yes | `TEST_PASSED` for VeeR-EL2, `TEST PASSED` for C906; OpenTitan needs two lines |
| `$value$plusargs("iterations=%d", ...)` in the testbenches | Yes | VeeR-EL2 `tb_top.sv` lines 776 to 787, OpenTitan `chip_sim_tb.sv` lines 174 to 181. VeeR-EL2 prints `minstret` and `mcycle` when it passes; C906, C910 and OpenTitan print no cycle count |
| The table of designs | Yes, with additions | Servant is ISC; NVDLA's licence is NVIDIA's own agreement; BlackParrot's tests are hello, cmark and dhry; HammerBlade's are hello and amoadd |
| The examples of expected cycles | Yes | All five values are as written |
| Xezim's rows for C906 and C910 | In part | The rows exist and come from Xezim 0.11.3 on one machine. The README does not say where the designs come from. RTLMeter's C906 `cmark` runs 9 iterations in 2,578,397 cycles, about 286,000 each, close to Xezim's 295,294, so the same source is likely but not confirmed |
| `XEZIM_INIT_ZERO=1` | Yes | `docs/command-line.md` line 109: needed for some C910 and C906 workloads, CoreMark among them |
| BlackParrot and Caliptra fail on slang | Post not found | Our trial: neither runs on kirimasim 0.6.1, for the reasons above |
| Vortex and XiangShan use DPI-C; Caliptra's front end exceeded 14 GB | Pull requests not found | `import "DPI-C"` is in XiangShan's `MemRWHelper.v` and `FlashHelper.v` and in Vortex's `tb.sv`. Memory was not measured; kirimasim's front end reached its checks on Caliptra in under a second |
| Only E902, E906, C906 and C910 of XuanTie have public RTL | No | RTLMeter has these four; later cores were not looked for |

## Points to decide

### P1: the name and the milestone

- A: W4, processors from RTLMeter, in a new milestone M5 that does not wait for M3 or M4. Recommended: W3 stays reserved for UVM, and M2 can close with W2.
- B: W4 in M2, as M2d. M2 then stays open for a long time.
- C: call it W3, and move UVM to W4. It changes names that the plan already uses, for no gain.

### P2: the designs and their order

- A, from the trials:
  - Stage 1: XuanTie-C906 and XuanTie-C910 with `memcpy`, and VeeR-EL2 with `dhry` if P5 allows it. C906 `hello` passed on all four simulators tried; VeeR-EL2 `hello` passed on Verilator and Xezim only.
  - Stage 2: OpenTitan with `sha`, `aes` and `rsa`; VeeR-EH1 and VeeR-EH2; XuanTie-E902 and E906.
  - Stage 3: XiangShan and Vortex, which need C++ and DPI-C (P8).
  - Not for now: OpenPiton (a GPL-2.0 part, P3), NVDLA (a licence agreement of its own, P3), BlackParrot and Caliptra (they stop on kirimasim 0.6.1), HammerBlade (its check is a Python script), Servant (about 100 million cycles a test) and HummingbirdV2-E203 (only `cmark` and `dhry`). Each can come back by a proposal.
  - Recommended: it is the order of the request, with the trials' evidence and the two small XuanTie cores added.
- B: start with C906 alone, and add each other design by a small proposal. Slower, but each step is checked before the next.

### P3: licences

- In every choice below: before a design is used, read its licence files at the pinned commit, and write the licence names and the origin repositories and commits from `descriptor.yaml` into the workload list, as was done for Ibex. A design whose licence files name a licence that has not been read is not used.
- A: a design that contains any part under the GPL, the LGPL or the EUPL is not used, and its sources are not fetched. A licence that takes effect by agreement, such as NVDLA's, is not used before the maintainer has read it. Recommended: it extends the clean room of principle 2 to designs and keeps every question about copyleft parts away, at the cost of OpenPiton only.
- B: treat such designs as principle 2 treats simulators: fetch and run them, but never read them. A run that fails would then be hard to understand without reading the sources.
- Principle 2 is about simulators; whether designs follow the same rule is the maintainer's decision.

### P4: fetching and pinning

- The source:
  - A: RTLMeter at a pinned commit. Each file used is listed with its SHA-256 and fetched from that commit, with no copy in this repository, as W2 fetches Ibex. Recommended: the testbenches that read `+iterations`, the trimmed file lists and the program images exist only in RTLMeter.
  - B: each design's own repository, at the commit that `origin` names. RTLMeter's changes and the program images would be missing.
- The lists: C910 alone has 477 files, so each design gets a file of its own, `workloads/w4/<design>.toml`. A tool writes it, and `tools/check_lists.py` checks it.
- The descriptors:
  - A: written once into TOML at implementation, with the SHA-256 of the `descriptor.yaml` they come from, so that a new pin shows any change. Recommended: no new dependency, and the file shows what each simulator is given.
  - B: read `descriptor.yaml` at run time with PyYAML, a new dependency for the maintainer to approve.

### P5: the tests, CoreMark and Dhrystone

- CoreMark (`cmark` and `cmark_iccm`): the images were built by others. The C906 and C910 images print "CoreMark 1.0 : %f (iterations/sec)/MHz" and a line of T-Head's own, so their copy of CoreMark is changed and they report a score. They cannot meet the decision of 2026-12-12 on CoreMark: core files unchanged at a pinned commit, a port of our own, and no score.
  - A: no `cmark` test in W4. Recommended.
  - B: build CoreMark images of our own for these cores, like W2's port, by a later proposal. It needs a RISC-V toolchain for each core and a port for each testbench.
- Dhrystone (`dhry`): the VeeR-EL2 image holds "Dhrystone Benchmark, Version 2.1". RTLMeter has no Dhrystone source or notice. The source in VeeR-EL2's own repository (`testbench/tests/dhry/`) is version 2.1 of 1988, and it has no licence line. Dhrystone has no trademark of the kind CoreMark has.
  - A: allow `dhry`, report only the seconds and memory of simulators, never DMIPS or another Dhrystone figure, and say in the documents that the source has no licence line. Recommended: nothing is copied into this repository, and the image comes from repositories under the Apache License 2.0.
  - B: leave `dhry` out until a licence statement is found. VeeR-EL2, EH1 and EH2 then have no test to measure.
- `hello` takes no work count. It is used only as a check in CI, never measured.
- The other tests (`memcpy`, and OpenTitan's `sha`, `aes` and `rsa`) are not tied to a trademark. The strings of the OpenTitan images name OpenTitan's own source files; where the XuanTie images come from is not confirmed.

### P6: the work count and the result line

- The runner's `+n=<N>` becomes `+iterations=<N>`, which every testbench of stages 1 and 2 reads. A session's count for a test is RTLMeter's own `+iterations` for it, so that Verilator's cycle count can be compared with `expectedCycles`.
- The line:
  - A: the runner makes the line from the run's output: `<design>_<test> n=<N> pass=1` when the pass lines of `tests/post.bash` are found and no fail line is, which is RTLMeter's own check. The design files stay unchanged. Recommended.
  - B: a wrapper testbench of ours prints the line. It cannot see the pass, which each testbench decides in its own way.
  - C: a patch to each testbench. It changes files that come from elsewhere, and each one needs its own patch.
- The cycle counter: every top module in RTLMeter includes `__rtlmeter_top_include.vh`, which instantiates `__rtlmeter_utils`. We supply our own small module of that name. It counts the main clock's posedges through a plain hierarchical path and prints the count at the end, and it runs on Icarus, which RTLMeter's does not.
- `expectedCycles`: the count goes into `results.json` for each run, not into the line, because simulators differ by one at `$finish`. A session compares Verilator's count with `expectedCycles`, and every other simulator's count with Verilator's within one cycle. A larger difference is reported as a problem of that run.

### P7: options per simulator, X values and the tables

- Each design's workload file gives, per simulator, the options that take the place of Verilator's: defines, include folders, the time scale, parameter overrides, and no lint options. kirimasim has `--timescale`. Whether Icarus and Xezim have a time scale option, and whether kirimasim and Xezim can override parameters like `-G`, is not confirmed. W2's `model()` works the same way.
- `VERILATOR`: RTLMeter's copies are made for Verilator, and some depend on the define. Caliptra needs it for its macros, and VeeR-EL2's testbench uses it to avoid a class with constraints and `std::randomize`.
  - A: define `VERILATOR` for every simulator in a design that needs it, written in its file with the reason, so that every simulator runs the same code. Recommended.
  - B: never define it, and leave out the designs that need it.
- The `hier` tag (Verilator's hierarchical build) and threads are not used; Verilator runs as in W1 and W2.
- X values: no simulator gets an option that changes initial values, such as `XEZIM_INIT_ZERO=1` or kirimasim's `--init-values=zero`, because the four-state simulators would then not do the work that the design and its reset define. A case that stops on an X gets a `skip` with its reason, as in W1. Recommended. The other choice, zero initial values in every four-state simulator, leaves out Icarus, which has no such option (not confirmed).
- Four-state and two-state simulators go in separate tables (principle 4).
- Which simulators run stage 1 is shown by "The trial runs". Lyra and the pinned Icarus 13.0 were not tried.

### P8: C++ and DPI-C, for stage 3

- XiangShan imports `ram_read`, `ram_write` and `flash_read` with `import "DPI-C"`, and comes with four C++ files and a header. Vortex imports `mem_load`, `mem_check` and `mem_access`, with `dpi/memory.cpp`.
- Verilator compiles the C++ into its model. kirimasim loads DPI libraries with `-sv_lib`, so the C++ would first be built into a shared library. Xezim has a DPI job in its CI. Whether Icarus 13.0 and Lyra can call DPI-C functions is not confirmed.
- Whether the C++ of these designs needs Verilator's headers is not confirmed.
- Recommended: stage 3 is decided by a proposal of its own, after stage 2, with these points checked.

### P9: CI

- On GitHub's runners, for each design of a stage: `hello` once on every simulator that passes it, and each measured test once with `+iterations=1`, compared with its recorded line. No timing is kept.
- The Ubuntu job checks the designs, and so does the Xezim job. A design whose build or run does not fit the limit of 120 minutes is checked only in the maintainer's sessions.
- In the trials, C906 built with Verilator in less than a minute and `hello` ran in seconds on every simulator. C910 and OpenTitan were not tried, so whether they fit is not confirmed.

### P10: measuring

- Sessions run on the maintainer's machines, the x86-64 Linux machine and the macOS arm64 machine, as for W1 and W2. The runner already records each run's peak memory (`max_rss_mib`).
- The designs of stages 1 and 2 have 1.6 MB to 21 MB of sources. XiangShan's Verilog is 40 MB to 138 MB per configuration; how much memory each simulator needs for it is not confirmed, and it is the first thing stage 3 measures.
- At RTLMeter's counts, the tests run 2 to 6 million cycles (C906 `memcpy` 2,694,375; VeeR-EL2 `dhry` 5,984,259). Icarus may need hours for them; the session's time limit is chosen from a first `--record` run, as for W2.

### P11: dependencies

- RTLMeter at `426a12c`: the Apache License 2.0 for its own files, and each design under its licences, as P3 says.
- No new tool: no RISC-V toolchain, because the images are prebuilt, and no PyYAML, by P4 A.

Each one is approved by the maintainer before it is used.

## What it changes in the plan

- The table of workloads gets W4, processors from RTLMeter, with the cases of each stage.
- A W4 bullet says that the designs come from RTLMeter at a pinned commit, that the rule of P3 applies, and that W4 reports no CoreMark score and no Dhrystone figure.
- A milestone M5: W4, stage by stage.
- With P3 A, principle 2 also says that designs with a part under the GPL, the LGPL or the EUPL are not used.

## What it does first

1. Pin RTLMeter, and write `workloads/w4/xuantie_c906.toml` with the files, their SHA-256, the licence and the options for each simulator.
2. Write the cycle counter and `tools/run_w4.py`, which shares the session code of `tools/run_w2.py`, with their tests.
3. Record the `memcpy` lines with `--record`, add C906 to CI, then add C910 and VeeR-EL2.
4. Change the plan, the README and the user manual.

## Not confirmed

- The licence of each prebuilt image, and of Dhrystone 2.1. To check: find each program's source in the design's origin repository at the commit that `origin` names, and read its header.
- Whether the pinned Icarus 13.0 and Lyra run C906 and C910. Their first `--check` shows it.
- Whether C910 and OpenTitan pass on kirimasim, Xezim and Icarus. Trial runs like the ones above show it.
- Whether OpenTitan's 641 RTL files and Caliptra's other testbench files use DPI-C. A search for `import "DPI-C"` shows it.
- Whether Xezim's C906 and C910 figures came from RTLMeter's copies. Comparing the cycle counts of the same test shows it; asking upstream would post to another project, which needs the maintainer's go.
- Which time scale and parameter options Icarus, kirimasim and Xezim accept. Their documents and a first run show it.
- What the cited blog post and Celox's pull requests say; they were not found.
- Which later XuanTie cores have public RTL.

## Decision of 2026-12-12

The maintainer approved every recommendation on 2026-12-12: W4 in a new milestone M5 (P1 A); stage 1 with `memcpy` of XuanTie-C906 and XuanTie-C910 and `dhry` of VeeR-EL2, then stages 2 and 3 in the order of P2 A; no design with a part under the GPL, the LGPL or the EUPL, and no licence that takes effect by agreement before the maintainer has read it (P3 A), which extends principle 2 to designs; RTLMeter at a pinned commit, with each file's SHA-256 and the descriptors written into TOML (P4 A); no `cmark`, and `dhry` with simulator seconds only (P5 A); `+iterations`, a line made by the runner, and a cycle counter of our own (P6 A); `VERILATOR` defined where a design needs it, no option that changes initial values, and separate tables (P7 A); a proposal of its own for stage 3 (P8); and P9 to P11 as written.

Stage 1 was implemented on 2026-12-12: the lists `workloads/w4/xuantie_c906.toml`, `xuantie_c910.toml` and `veer_el2.toml`, the cycle counter under `workloads/w4/rtl/`, `tools/w4_list.py`, `tools/run_w4.py`, the W4 checks of `tools/check_lists.py`, and a W4 check in the simulator CI ([W4 README](../../workloads/w4/README.md)). On the macOS arm64 machine, with `+iterations=1`, XuanTie-C906 and XuanTie-C910 pass on kirimasim 0.6.1, a local Icarus 14.0 (devel) build, Verilator 5.054 and Xezim 0.11.7, and VeeR-EL2 on Verilator and Xezim; the cycle counts agree within one cycle. At RTLMeter's counts, Verilator gives `expectedCycles` exactly for the three measured tests. kirimasim needs `--timescale=1ns/100ps` for C910, and kirimasim and Icarus skip VeeR-EL2. Lyra has no W4 model yet, because its options for include folders and defines are not confirmed.

Stage 2 was implemented on 2026-12-12: the lists `workloads/w4/opentitan.toml`, `veer_eh1.toml`, `veer_eh2.toml`, `xuantie_e902.toml` and `xuantie_e906.toml`, each with the configuration `default`, and a leg of its own for W4 in the Ubuntu CI. The tests are `sha`, `aes` and `rsa` of OpenTitan, `dhry` of VeeR-EH1, `dhry` and `dhry_mt` of VeeR-EH2, and `memcpy` of XuanTie-E902 and XuanTie-E906. Ten files of OpenTitan's debug module carry the Solderpad Hardware License 0.51, which was read: it does not take effect by an agreement, and lets a licensee use the Apache License 2.0 instead. None of the five designs has C++ files or `import "DPI-C"`. `VERILATOR` is defined for OpenTitan, VeeR-EH1 and VeeR-EH2 (P7 A). On the macOS arm64 machine, with `+iterations=1`, XuanTie-E902 and XuanTie-E906 pass on all four simulators, VeeR-EH1 on Verilator and Xezim, and OpenTitan and VeeR-EH2 on Verilator alone; at RTLMeter's counts Verilator gives `expectedCycles` exactly for the eight measured tests. Each skip has its reason in the list ([W4 README](../../workloads/w4/README.md)). The runner also got a model of Lyra: at the pinned commit, Lyra registers the standard options of slang's driver, so it gets the same `-I`, `-D` and `--single-unit` as kirimasim. Its first W4 check runs on the maintainer's Linux machine, as for W2.
