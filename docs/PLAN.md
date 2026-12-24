# Plan of kirimasim-bench

[日本語](PLAN.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-07 at the maintainer's request. The maintainer approved making the repository and its direction, and approved the decisions of the [M0 proposal](notes/m0-proposal.md) on 2026-12-07. On 2026-12-24 the whole plan was [reviewed](notes/plan-review-2026-12-24.md) at the maintainer's request. The maintainer approved the review's points R1 to R9 and stage 1 of the [UVM proposal](notes/uvm-proposal.md) on the same day.

## Purpose

kirimasim-bench compares the speed and memory use of SystemVerilog simulators on the same designs, with one written method, so that anyone can repeat a comparison and get the same kind of numbers. kirimasim is one of the simulators it compares. The repository holds the workloads, the scripts that build and run each simulator, the method, and the dated results; it holds no simulator code.

## What stays in kirimasim

kirimasim keeps the measurements that judge its own work: the counts of PerfCount, the measurements that decide whether a phase is complete, and the profiles of its own tiers. The comparisons with other simulators move here once this repository has produced its first results; until then they stay in kirimasim's [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md). After the move, kirimasim's README keeps its headline figures and links here, so that each number has one source.

## Principles

1. Open-source simulators only. Commercial simulators are never run, and their output is never published: this is the policy of the whole series, and the licences of commercial simulators often forbid publishing benchmark results.
2. Clean room. Simulators under the GPL, the LGPL or the EUPL are run as programs and are never read or copied. Their sources are fetched at a pinned commit and built by a script, or a packaged version is used, and the version is recorded either way. Designs follow the same rule: a design with any part under the GPL, the LGPL or the EUPL is not used, and its sources are not fetched ([RTLMeter proposal](notes/rtlmeter-proposal.md), P3, approved on 2026-12-12).
3. The same work for each unit counted. Each design checks its own result and prints one result line; a run counts only if it printed the expected line, which every simulator shares. A case may have a second, larger count for the simulators that compile the design, with a line of its own, and the tables show the seconds for a fixed amount of work (R3). One exception: `uvm_rand` shows only how many calls succeeded, because simulators draw different random values (U3).
4. Like is compared with like. Four-state and two-state engines go in separate tables. Build time is reported apart from run time, and one thread apart from several. A computed table adds a build and 1, 10 and 100 runs, and says that it is computed (R8).
5. A written method. Each design takes a work count; the measured time is the difference between a run with the count and a run with a count of 1, so that start-up and reading the design drop out. Each tool runs once before it is timed, then several times, with the order of tools rotated; the medians are reported, with the fastest and the slowest run. A difference under one second is too short to give a time (R3), and a session on a loaded machine is marked exploratory and used for no comparison (R4). [METHOD.md](METHOD.md) has the details; the method started from kirimasim's `tools/bench.py`.
6. The environment is recorded: CPU model, cores, memory, OS, compiler, the version or commit of every tool, the options used and the core of the one-thread runs. Every tool is an optimized build, and a session stops if a program is not the pinned version (R2, R5, R6). No host name, user name or private path is recorded.
7. Numbers come from the maintainer's machines. GitHub's shared runners vary too much in timing, so CI only checks that every workload runs and agrees. Self-hosted runners are not used, because the public log of a job names the machine.
8. Results are kept as they were measured. Each session is a dated folder with every run in a JSON file and a summary; figures are generated from it and never drawn by hand. A session that turns out to be wrong is marked, not rewritten.
9. Every document is written in English, with a Japanese version beside it.

R1 to R9 are the points of the [review of 2026-12-24](notes/plan-review-2026-12-24.md), and U1 to U8 those of the [UVM proposal](notes/uvm-proposal.md).

![The method. A warm-up run with +n=1 starts the program. Then --runs times, a run with +n=1 and a run with +n=N. The medians of each are taken, and the simulation time is the difference. The order of the tools rotates from one design to the next.](diagrams/method.svg)

## Simulators to start with

| Simulator | Modes | Notes |
| --- | --- | --- |
| kirimasim | The four-state VM; native mode in four-state and two-state | Release tags, and `main` when a session says so |
| Icarus Verilog | Four-state | Built from a pinned commit; run only |
| Verilator | Two-state, one thread and several threads | Built from a pinned commit; run only |
| Lyra | Four-state for designs declared four-state; its default options, and `-O3` | x86-64 Linux only. Its `LICENSE` says Apache License 2.0 with LLVM Exceptions (read on 2026-12-07) |
| Xezim | Four-state | Built from a pinned release. Its `LICENSE` is the Apache License 2.0 (read on 2026-12-12). Added by the [Xezim proposal](notes/xezim-proposal.md) |

Each mode is a table of `simulators/lock.toml` and a column of the results (R1). The Icarus fork iverilog-uvm is a candidate for the UVM workloads only ([UVM proposal](notes/uvm-proposal.md), U6). Other open-source simulators may be added by a proposal; which others run enough SystemVerilog for these workloads is not confirmed.

## Workloads

| Workload | Designs | Cases | State |
| --- | --- | --- | --- |
| W1 | Small designs, one mechanism each | 28: 25 common and 3 four-state, 12 from kirimasim and 16 from kirimasim-tests | In place |
| W2 | Ibex with a program of our own, and with CoreMark | 2: `ibex_sort` and `ibex_coremark` | In place |
| W3 | UVM testbenches of our own; later a whole verification environment | Stage 1: 7 | In place: stage 1 |
| W4 | Processors from RTLMeter | Stage 1: 3, `memcpy` of XuanTie-C906 and XuanTie-C910 and `dhry` of VeeR-EL2; stage 2: 8, `sha`, `aes` and `rsa` of OpenTitan, `dhry` of VeeR-EH1, `dhry` and `dhry_mt` of VeeR-EH2 and `memcpy` of XuanTie-E902 and XuanTie-E906; stage 3: 3, `dhry` of XiangShan and `sgemm` and `saxpy` of Vortex | In place: stages 1 to 3 |

- W1, small designs: each exercises one mechanism (non-blocking assignment, wide arithmetic, dynamic queues, strings and so on). They start from the designs under kirimasim's `bench/` and the 28 cases listed in kirimasim-tests' `bench/daily.json` (12 of them are kirimasim's). The designs are fetched at pinned commits of those two repositories and checked by SHA-256, so that each has one copy (M0, P5).
- W2, a processor: Ibex running a program. Published results use a program of our own, for example sorting and CRC, so that no trademark is involved (M0, P8). Since 2026-12-12 they may also include CoreMark, a trademark of EEMBC, with its core files unchanged, a port of our own, EEMBC's trademark notice and only simulator seconds, never a CoreMark score ([CoreMark proposal](notes/coremark-proposal.md)). kirimasim's BENCHMARKS.md keeps its figure with CoreMark as kirimasim's own until M4; that figure reports the simulator's wall time, never a CoreMark score, because CoreMark's `LICENSE.md` adds an acceptable use agreement for the COREMARK trademark that among other things does not allow the trademark to be used with a modified copy of the software. Ibex is fetched at a pinned commit; its licence is to be read before use (not confirmed here).
- W3, UVM: testbenches that use the Accellera library unchanged ([UVM proposal](notes/uvm-proposal.md)). The plan of 2026-12-07 left W3 until enough of the simulators run UVM. They now do: [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) records kirimasim, Verilator, Xezim and Lyra each matching more than 2,200 of its tests. Stage 1 has seven testbenches of our own: an empty test, a small bus environment, a register model, and one each for the configuration database, objects, reports and randomization. The stimulus comes from a generator in the testbench, because two simulators draw different values from the same seed. Stage 2 is a whole environment, and stage 3 compares UVM libraries on one simulator.
- W4, larger processors: designs, testbenches and prebuilt programs from Verilator's RTLMeter at a pinned commit, each file checked by SHA-256, with the licences of each design read and recorded before it is used ([RTLMeter proposal](notes/rtlmeter-proposal.md)). Stage 1 is XuanTie-C906, XuanTie-C910 and VeeR-EL2; stage 2 adds OpenTitan, VeeR-EH1, VeeR-EH2, XuanTie-E902 and XuanTie-E906; stage 3 adds XiangShan `mini-chisel6` and Vortex `mini`, whose C++ files the simulators call through DPI-C ([stage 3 proposal](notes/rtlmeter-stage3-proposal.md), approved on 2026-12-12). W4 runs no CoreMark and reports no Dhrystone figure, only the simulators' seconds and memory.

## Layout

| Path | Content |
| --- | --- |
| `workloads/` | The lists of W1 to W4, which fetch their designs at pinned commits, and the parts that are ours: the testbenches of W2 and W3 |
| `simulators/` | One adapter per simulator, and a lock file of the pinned versions, the modes and the UVM library |
| `tools/` | Running a session, making the reports, and the checks of CI |
| `results/<date>-<platform>/` | One session: every run, the environment, and the summary |
| `docs/` | This plan, the method, the user manual, and notes in `docs/notes/` |

## Milestones

- M0, the proposal: the layout, the formats of the lock file and of the results, the interface of an adapter, the rules (CONTRIBUTING, AGENTS), a check of the documents, and what moves from kirimasim and how. Written as `docs/notes/m0-proposal.md` with its Japanese version, and approved on 2026-12-07.
- M1, the first harness: kirimasim, Icarus Verilog and Verilator on W1. CI on Ubuntu and macOS runs every workload once on every simulator and checks that they agree. The first sessions are measured on macOS arm64 and on x86-64 Linux, and `docs/METHOD.md` (M0, P1) is written with them.
- M2, the processor: W2 with Ibex, and Lyra on Linux; M2c adds Xezim on W1 and W2 ([proposal](notes/xezim-proposal.md), approved on 2026-12-12).
- M3, the reports: figures in English and Japanese, and the trend over kirimasim's releases.
- M4, the move: kirimasim's README and BENCHMARKS.md link here for comparisons with other simulators, and kirimasim's table of revisions run together gets the row of this repository.
- M5, the larger processors: W4 from RTLMeter, stage by stage ([proposal](notes/rtlmeter-proposal.md), approved on 2026-12-12). It does not wait for M3 or M4.
- M6, UVM: W3, stage by stage ([proposal](notes/uvm-proposal.md), stage 1 approved on 2026-12-24). It does not wait for M3 or M4.

| Milestone | State on 2026-12-24 | Done when |
| --- | --- | --- |
| M0 | Done | The proposal is approved |
| M1 | The runner, CI and `docs/METHOD.md` are in place; no session is measured | A W1 session from each of the two platforms is on `main`, with `docs/METHOD.md` |
| M2 | The runner and CI are in place. The first session was lost, and its rerun is approved but not recorded here | A W2 session with every simulator that passes the check is on `main` |
| M3 | Not started; it needs sessions | The figures are generated from two or more sessions |
| M4 | Not started; it needs M3 | kirimasim's pages link here, and no comparison is kept in two places |
| M5 | Stages 1 to 3 pass CI on Ubuntu; no session is measured | A W4 session is on `main` |
| M6 | Stage 1 is written; no session is measured | A W3 session of stage 1 is on `main` |

The order is that of R9: the first W1 session comes next, before any other new simulator or design. Then come W2's rerun, the first session of W3, and W4.

![Milestones on 2026-12-24. M0 is done. M1, M2, M5 and M6 have their runners in place and wait for their first sessions. M3, the reports, and M4, the move of the comparisons from kirimasim, need those sessions.](diagrams/milestones.svg)

## Approvals this plan needs

The maintainer decides: this plan; the licence (Apache-2.0 WITH LLVM-exception is proposed, as in the rest of the series, and is in `LICENSE` now); the rules; each dependency; the formats of files; the list of simulators and of workloads; the UVM library and its version; and what moves from kirimasim. Still to decide: stages 2 and 3 of the [UVM proposal](notes/uvm-proposal.md), after the first session of stage 1.

## Open points

- Whether the reports are also published on GitHub Pages.
- Which machines make the reference sessions, described by CPU model and OS only.
- Whether later workloads measure the cost of a feature, each simulator against itself without it: waveform files, code coverage, assertions, and gate-level timing with SDF. Regressions turn some of these on, and no workload here measures what they cost.
- Whether a session also measures several runs at the same time, as a regression makes them. One run alone does not show what a shared cache and memory cost.
