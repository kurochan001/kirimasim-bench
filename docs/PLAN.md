# Plan of kirimasim-bench

[日本語](PLAN.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-07 at the maintainer's request. The maintainer approved making the repository and its direction, and approved the decisions of the [M0 proposal](notes/m0-proposal.md) on 2026-12-07. Nothing here has been built or run yet.

## Purpose

kirimasim-bench compares the speed and memory use of SystemVerilog simulators on the same designs, with one written method, so that anyone can repeat a comparison and get the same kind of numbers. kirimasim is one of the simulators it compares. The repository holds the workloads, the scripts that build and run each simulator, the method, and the dated results; it holds no simulator code.

## What stays in kirimasim

kirimasim keeps the measurements that judge its own work: the counts of PerfCount, the measurements that decide whether a phase is complete, and the profiles of its own tiers. The comparisons with other simulators move here once this repository has produced its first results; until then they stay in kirimasim's [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md). After the move, kirimasim's README keeps its headline figures and links here, so that each number has one source.

## Principles

1. Open-source simulators only. Commercial simulators are never run, and their output is never published: this is the policy of the whole series, and the licences of commercial simulators often forbid publishing benchmark results.
2. Clean room. Simulators under the GPL, the LGPL or the EUPL are run as programs and are never read or copied. Their sources are fetched at a pinned commit and built by a script, or a packaged version is used, and the version is recorded either way. Designs follow the same rule: a design with any part under the GPL, the LGPL or the EUPL is not used, and its sources are not fetched ([RTLMeter proposal](notes/rtlmeter-proposal.md), P3, approved on 2026-12-12).
3. The same work for every simulator. Each design checks its own result and prints one result line; a run counts only if every simulator printed the same line.
4. Like is compared with like. Four-state and two-state engines go in separate tables. Build time is reported apart from run time, and one thread apart from several.
5. A written method. Each design takes a work count; the measured time is the difference between a run with the count and a run with a count of 1, so that start-up and reading the design drop out. Each tool runs once before it is timed, then several times, with the order of tools rotated; the medians are reported. This is the method of kirimasim's `tools/bench.py`, which M0 takes over.
6. The environment is recorded: CPU model, cores, memory, OS, compiler, the version or commit of every tool, and the options used. No host name, user name or private path is recorded.
7. Numbers come from the maintainer's machines. GitHub's shared runners vary too much in timing, so CI only checks that every workload runs and agrees. Self-hosted runners are not used, because the public log of a job names the machine.
8. Results are kept as they were measured. Each session is a dated folder with every run in a JSON file and a summary; figures are generated from it and never drawn by hand. A session that turns out to be wrong is marked, not rewritten.
9. Every document is written in English, with a Japanese version beside it.

![The method. A warm-up run with +n=1 starts the program. Then --runs times, a run with +n=1 and a run with +n=N. The medians of each are taken, and the simulation time is the difference. The order of the tools rotates from one design to the next.](diagrams/method.svg)

## Simulators to start with

| Simulator | Modes | Notes |
| --- | --- | --- |
| kirimasim | The four-state VM; native mode in four-state and two-state | Release tags, and `main` when a session says so |
| Icarus Verilog | Four-state | Built from a pinned commit; run only |
| Verilator | Two-state, one thread and several threads | Built from a pinned commit; run only |
| Lyra | As kirimasim's BENCHMARKS.md describes | x86-64 Linux only. Its `LICENSE` says Apache License 2.0 with LLVM Exceptions (read on 2026-12-07) |
| Xezim | Four-state | Built from a pinned release. Its `LICENSE` is the Apache License 2.0 (read on 2026-12-12). Added by the [Xezim proposal](notes/xezim-proposal.md) |

Other open-source simulators may be added by a proposal; which others run enough SystemVerilog for these workloads is not confirmed.

## Workloads

| Workload | Designs | Cases | State |
| --- | --- | --- | --- |
| W1 | Small designs, one mechanism each | 28: 25 common and 3 four-state, 12 from kirimasim and 16 from kirimasim-tests | In place |
| W2 | Ibex with a program of our own, and with CoreMark | 2: `ibex_sort` and `ibex_coremark` | In place |
| W3 | UVM testbenches | Not counted | Later |
| W4 | Processors from RTLMeter | Stage 1: 3, `memcpy` of XuanTie-C906 and XuanTie-C910 and `dhry` of VeeR-EL2; stage 2: 8, `sha`, `aes` and `rsa` of OpenTitan, `dhry` of VeeR-EH1, `dhry` and `dhry_mt` of VeeR-EH2 and `memcpy` of XuanTie-E902 and XuanTie-E906; stage 3: 3, `dhry` of XiangShan and `sgemm` and `saxpy` of Vortex | In place: stages 1 to 3 |

- W1, small designs: each exercises one mechanism (non-blocking assignment, wide arithmetic, dynamic queues, strings and so on). They start from the designs under kirimasim's `bench/` and the 28 cases listed in kirimasim-tests' `bench/daily.json` (12 of them are kirimasim's). The designs are fetched at pinned commits of those two repositories and checked by SHA-256, so that each has one copy (M0, P5).
- W2, a processor: Ibex running a program. Published results use a program of our own, for example sorting and CRC, so that no trademark is involved (M0, P8). Since 2026-12-12 they may also include CoreMark, a trademark of EEMBC, with its core files unchanged, a port of our own, EEMBC's trademark notice and only simulator seconds, never a CoreMark score ([CoreMark proposal](notes/coremark-proposal.md)). kirimasim's BENCHMARKS.md keeps its figure with CoreMark as kirimasim's own until M4; that figure reports the simulator's wall time, never a CoreMark score, because CoreMark's `LICENSE.md` adds an acceptable use agreement for the COREMARK trademark that among other things does not allow the trademark to be used with a modified copy of the software. Ibex is fetched at a pinned commit; its licence is to be read before use (not confirmed here).
- W3, later: UVM testbenches, from kirimasim-uvm-tests or lsi-verification-handbook, once enough of the simulators run UVM.
- W4, larger processors: designs, testbenches and prebuilt programs from Verilator's RTLMeter at a pinned commit, each file checked by SHA-256, with the licences of each design read and recorded before it is used ([RTLMeter proposal](notes/rtlmeter-proposal.md)). Stage 1 is XuanTie-C906, XuanTie-C910 and VeeR-EL2; stage 2 adds OpenTitan, VeeR-EH1, VeeR-EH2, XuanTie-E902 and XuanTie-E906; stage 3 adds XiangShan `mini-chisel6` and Vortex `mini`, whose C++ files the simulators call through DPI-C ([stage 3 proposal](notes/rtlmeter-stage3-proposal.md), approved on 2026-12-12). W4 runs no CoreMark and reports no Dhrystone figure, only the simulators' seconds and memory.

## Layout

| Path | Content |
| --- | --- |
| `workloads/` | The designs of W1, and the recipes that fetch W2, W3 and W4 at pinned commits |
| `simulators/` | One adapter per simulator, and a lock file of the pinned versions |
| `tools/` | Running a session, making the reports, and the checks of CI |
| `results/<date>-<platform>/` | One session: every run, the environment, and the summary |
| `docs/` | This plan, the method, the user manual, and notes in `docs/notes/` |

## Milestones

- M0, the proposal: the layout, the formats of the lock file and of the results, the interface of an adapter, the rules (CONTRIBUTING, AGENTS), a check of the documents, and what moves from kirimasim and how. Written as `docs/notes/m0-proposal.md` with its Japanese version, and approved on 2026-12-07.
- M1, the first harness: kirimasim, Icarus Verilog and Verilator on W1. CI on Ubuntu and macOS runs every workload once on every simulator and checks that they agree. The first sessions are measured on macOS arm64 and on x86-64 Linux.
- M2, the processor: W2 once Ibex's licence is read, and Lyra on Linux; M2c adds Xezim on W1 and W2 ([proposal](notes/xezim-proposal.md), approved on 2026-12-12).
- M3, the reports: figures in English and Japanese, and the trend over kirimasim's releases.
- M4, the move: kirimasim's README and BENCHMARKS.md link here for comparisons with other simulators, and kirimasim's table of revisions run together gets the row of this repository.
- M5, the larger processors: W4 from RTLMeter, stage by stage ([proposal](notes/rtlmeter-proposal.md), approved on 2026-12-12). It does not wait for M3 or M4.

![Milestones. M0 is approved. M1 is in progress: the implementation is in place, and the first CI run and the first session are next. M2 is the processor, which waits for Ibex's licence and runs Lyra on Linux. M3 is the reports, and M4 is the move of the comparisons from kirimasim.](diagrams/milestones.svg)

## Approvals this plan needs

The maintainer decides: this plan; the licence (Apache-2.0 WITH LLVM-exception is proposed, as in the rest of the series, and is in `LICENSE` now); the rules; each dependency; the formats of files; the list of simulators and of workloads; and what moves from kirimasim.

## Open points

- Whether the reports are also published on GitHub Pages.
- Which machines make the reference sessions, described by CPU model and OS only.
