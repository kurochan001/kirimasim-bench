# W4 at RTLMeter's counts, trial of 2026-12-13: reference values

[日本語](w4-full-count-trial-2026-12-13.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The numbers in this note are reference values, not results. An AI assistant took them on the maintainer's machine while it ran other heavy work, so no figure, summary or comparison uses them ([CONTRIBUTING.md](../../CONTRIBUTING.md), [proposal](reference-timings-proposal.md)).

The `dhry` tests run program images of Dhrystone that RTLMeter provides: 2.1 for VeeR-EL2 and VeeR-EH1, and 2.2 for XiangShan. Only the seconds of simulators are given here, never DMIPS or another Dhrystone figure.

## What ran

- Each W4 case that a simulator runs (see the [W4 README](../../workloads/w4/README.md)), once, at RTLMeter's count, from the evening of 2026-12-12 to 2026-12-13. Each case ran alone with `nice -n 10 python3 tools/run_w4.py --exe <name>=<executable> --only <case> --record --full --timeout 36000`. The runner and the lists were those of commit `356752d`; they did not change during the trial.
- The seconds are those of the whole runner, from its start to its end: the compile, the C++ build of Verilator, and the run. A shell script outside the repository took them; the runner prints no time with `--record`.
- kirimasim 0.6.1, a release build of its pinned commit `fe2d808`. Icarus 13.0, built from its pinned commit `dfeee90`; the build regenerated `configure` and two generated lexer files, so its version line ends in `dfeee90-dirty`. Verilator 5.054 from Homebrew. Xezim 0.11.7, built from its pinned commit `76251c0` with `cargo build --release --locked`.
- The machine: Apple M5 Max, 18 cores (6 performance and 12 efficiency), 128 GB, macOS 27.2.1.
- The load: other heavy work ran on the machine the whole time, and the load average was between 20 and 30 when it was looked at. Three or four runs of this trial ran at once: kirimasim, Icarus and Xezim each ran their cases one after another, with kirimasim's XiangShan run beside them; Xezim's XuanTie-E906 and XuanTie-E902 ran in a queue of their own from the morning of 2026-12-13, and Verilator's cases one after another after that.

## Cycles

The cycle counts that the testbench printed, and in brackets their difference from RTLMeter's `expectedCycles`. "Skipped" is a skip of the list (see the W4 README).

| Case | Count | `expectedCycles` | kirimasim 0.6.1 | Icarus 13.0 | Verilator 5.054 | Xezim 0.11.7 |
| --- | --- | --- | --- | --- | --- | --- |
| XuanTie-C906 `memcpy` | 7,000 | 2,694,375 | 2,694,374 (−1) | 2,694,375 (0) | 2,694,375 (0) | 2,694,374 (−1) |
| XuanTie-C910 `memcpy` | 900 | 232,771 | 232,770 (−1) | 232,771 (0) | 232,771 (0) | 232,770 (−1) |
| VeeR-EL2 `dhry` | 17,500 | 5,984,259 | Skipped | Skipped | 5,984,259 (0) | Not ended |
| VeeR-EH1 `dhry` | 38,000 | 11,338,857 | Skipped | Skipped | 11,338,857 (0) | 11,338,857 (0) |
| XuanTie-E902 `memcpy` | 60,000 | 54,683,189 | 54,683,188 (−1) | 54,683,189 (0) | 54,683,189 (0) | 54,683,188 (−1) |
| XuanTie-E906 `memcpy` | 21,000 | 15,445,464 | 15,445,463 (−1) | 15,445,464 (0) | 15,445,464 (0) | 15,445,463 (−1) |
| XiangShan `dhry` | 975 | 341,981 | 341,981 (0) | Skipped | 341,981 (0) | 341,980 (−1) |

Every case that ended came within one cycle of `expectedCycles`, as the runner allows (see "The cycle counter" in the W4 README). Verilator and Icarus gave it exactly, and so did Xezim on VeeR-EH1.

## Seconds

The time of the whole runner for each case, as hours, minutes and seconds.

| Case | kirimasim 0.6.1 | Icarus 13.0 | Verilator 5.054 | Xezim 0.11.7 |
| --- | --- | --- | --- | --- |
| XuanTie-C906 `memcpy` | 1:07:51 | 0:48:19 | 0:01:22 | 0:04:50 |
| XuanTie-C910 `memcpy` | 2:08:32 | 1:27:29 | 0:05:57 | 0:03:23 |
| VeeR-EL2 `dhry` | Skipped | Skipped | 0:01:56 | Not ended in 10:00:00 |
| VeeR-EH1 `dhry` | Skipped | Skipped | 0:03:14 | 3:45:26 |
| XuanTie-E902 `memcpy` | 6:21:16 | 5:05:21 | 0:03:24 | 0:29:09 |
| XuanTie-E906 `memcpy` | 3:30:42 | 2:06:05 | 0:02:41 | 0:28:49 |
| XiangShan `dhry` | 1:48:13 | Skipped | 0:08:42 | 0:15:31 |

## Runs that did not end or were stopped

- Xezim on VeeR-EL2 `dhry` did not end within the limit of 10 hours. A second run, stopped by hand after 30 minutes on 2026-12-13, had reached 140,524 cycles, about 77 a second. At that speed the full count would take about 22 hours.
- A first run of Xezim on VeeR-EH1 `dhry` was stopped by hand after about an hour, at 4,707,440 cycles, about 1,300 a second. The tables give a second run, which took 3:45:26, about 840 cycles a second on average.

## Not confirmed

- How much these seconds change on a quiet machine, and how much of each is the compile: a run of a few cases with nothing else on the machine, with the compile and the run timed apart, shows it.
- Why Xezim runs VeeR-EL2 at a tenth or less of its speed on VeeR-EH1: more of Xezim's diagnostics, or a later version, shows it.
