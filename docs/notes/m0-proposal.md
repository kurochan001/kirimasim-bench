# M0 proposal

[日本語](m0-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-07 by a Claude Opus 5.5 session, as task 1 of the [handoff of 2026-12-07](claude-code-handoff-2026-12-07.md). It read kirimasim at `b5d60035` (`tools/bench.py`, `tools/bench_report.py`, `bench/`, `docs/spec/PERFORMANCE.md` 5) and kirimasim-tests at its `main` of the same day (`bench/daily.json`). Nothing has been implemented. Each point gives the choices and a recommended one; the maintainer decides.

## What already exists elsewhere

| Where | What | Use here |
| --- | --- | --- |
| kirimasim `tools/bench.py` (404 lines, standard library only) | The method of the plan: count `+n`, the difference with `+n=1`, a warm-up, medians of alternating runs, peak memory, the machine record without host names, `results.json` and `summary.md` | The starting point of the runner |
| kirimasim `bench/` | 12 designs, each with `// bench-n:` and `// bench-expect:` in its header, and `acceptance/` | Workloads of W1 |
| kirimasim-tests `bench/daily.json` | A manifest of 28 cases (12 from kirimasim, 16 from kirimasim-tests' own `bench/`), each with a path, a SHA-256, the count, the expected lines for the count and for 1, a class, and simulators to skip with a reason; and the pinned tools (kirimasim `v0.1.0` as the baseline, Icarus Verilog `v13_0`, Verilator `v5.054`, by tag and commit) | The format of the workload list and of the lock file |

kirimasim-tests' nightly benchmark keeps its own purpose, which is to find regressions of kirimasim on GitHub's runners. This repository publishes comparisons measured on fixed machines. The two share formats, not results.

## Points to decide

### P1: layout

Keep the layout of the [plan](../PLAN.md), with `docs/METHOD.md` (and its Japanese version) for the method, so that the plan and the method can change apart. Recommended.

### P2: the lock file and the workload list

- A: TOML files written by hand, `simulators/lock.toml` and `workloads/w1.toml`, with the fields of `daily.json` (repository, tag, commit, version pattern; path, SHA-256, counts, expected lines, class, skips with reasons). TOML allows comments, which a pin often needs.
- B: JSON, the format of `daily.json` as it is.

Recommended: A for what people write, and JSON for what tools write (results). A tool checks the TOML in CI.

### P3: the results of a session

`results/<YYYY-MM-DD>-<os>-<arch>/` holds `results.json` in the format of `tools/bench.py` with three more fields (`schema`, `lock`: the SHA-256 of the lock file used, and `status`: `ok` or `withdrawn` with a reason), and `summary.md`. Recommended. A withdrawn session stays, as the plan says.

### P4: the runner and the adapters

- A: copy `tools/bench.py` here and split it into a runner and one adapter per simulator (`version`, `build`, `command`, and how its result line is read). Both repositories have the same licence; the copied files keep kirimasim's copyright line and say where they came from.
- B: call kirimasim's `tools/bench.py` at a pinned commit.
- C: write a new runner.

Recommended: A. kirimasim keeps its `tools/bench.py` for its own phase measurements until M4; whether it is retired then is kirimasim's decision, because PERFORMANCE.md 5 names it.

### P5: where the designs of W1 live

- A: fetch them at pinned commits of kirimasim and kirimasim-tests, checked by SHA-256, as `daily.json` does.
- B: copy them here.

Recommended: A, so that each design has one copy. A design written only for comparisons goes in `workloads/` here.

### P6: CI

On Ubuntu 24.04 and macOS 26 runners: build Icarus Verilog `v13_0` and Verilator `v5.054` from the lock file with caching, build kirimasim's release from source until it publishes binaries, and run every case once with a small count, comparing the result lines with the `expected_small` lines. No timing is kept. The build times on the runners are not confirmed; M1 measures them.

### P7: the check of the documents

Adapt kirimasim-regress's `tools/check_docs.py` (same licence): links, anchors, and the same sections, bullets and tables in each English and Japanese pair. Recommended.

### P8: W2

Ibex's licence and CoreMark's acceptable use agreement are read at pinned commits before W2 starts; neither is confirmed for this use here.

- A: keep the program kirimasim's BENCHMARKS.md uses, report only the simulator's wall time, and name the workload so that it is plainly not a CoreMark score, if the maintainer reads the agreement as allowing it.
- B: a program of our own (for example sorting and CRC) built for Ibex, with no trademark.

Recommended: B for published results, as it needs no reading of the agreement; A may stay as kirimasim's own figure until M4.

### P9: dependencies

M1 needs only Python 3.11 or later and its standard library, like `tools/bench.py`, plus the simulators of the lock file and their build tools. The tools for development (ruff, as in kirimasim-regress) are listed in `requirements-dev.txt`. Each one is approved by the maintainer.

## Decisions of 2026-12-07

The maintainer approved every recommendation on 2026-12-07. These are the decisions:

| Point | Decision |
| --- | --- |
| P1 | The layout of the plan, with `docs/METHOD.md` beside it. |
| P2 | TOML written by hand for `simulators/lock.toml` and `workloads/w1.toml`; JSON for what tools write; CI checks the TOML. |
| P3 | `results/<YYYY-MM-DD>-<os>-<arch>/` with `results.json` and `summary.md`, and the three fields added; a withdrawn session stays. |
| P4 | Copy `tools/bench.py` and split it into a runner and one adapter per simulator, keeping kirimasim's copyright line and the origin. |
| P5 | Fetch the designs of W1 at pinned commits of kirimasim and kirimasim-tests, checked by SHA-256. |
| P6 | CI on Ubuntu 24.04 and macOS 26 as described, with no timing kept. |
| P7 | Adapt kirimasim-regress's `tools/check_docs.py`. |
| P8 | Published results use a program of our own on Ibex; kirimasim's figure with CoreMark may stay in kirimasim until M4. |
| P9 | Python 3.11 or later and its standard library, and ruff in `requirements-dev.txt`; each is approved. |

P5 and P8 answer two open points of the [plan](../PLAN.md), which changes in the same commit. Nothing else in the plan needed a change.

## What M1 does after approval

1. `tools/check_docs.py` and `tools/local_ci.py`, and CI that runs them.
2. `simulators/lock.toml`, `workloads/w1.toml` with the 28 cases, and the tool that checks them.
3. The runner and the adapters of kirimasim, Icarus Verilog and Verilator, with `unittest` tests that use a fake simulator.
4. CI that builds the simulators and runs every case once with a small count.
5. `docs/USER_MANUAL.md`: how the maintainer runs a session and commits its results.
