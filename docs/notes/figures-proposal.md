# Figures and tables for the documents

[日本語](figures-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-07 at the maintainer's request. It proposes figures and tables for the README, the plan and the user manual, in the style of the other repositories of the series. Nothing is implemented.

## What the family does

- Figures are hand-written SVG under `docs/diagrams/` (kirimasim, kirimasim-tests, kirimasim-ams, kirimasim-fmi) or `docs/images/` (kirimasim-regress), 800 px wide, with a light background, rounded boxes, a small palette (`#f5f8fa`, `#e7f2f8`, `#edf6f1`, text `#203649`), the system font stack, and one arrow marker.
- Every figure is `X.svg` with `X.ja.svg`, has a `<title>` and a `<desc>`, and says its language in `xml:lang`.
- A figure is placed as a Markdown image whose alt text says what it shows; the alt text is the caption.
- Tables carry options, fields and states, for example the milestone table of kirimasim-fmi's README and the option tables of kirimasim-regress's plan.

## Proposed figures

### F1: from the lists to a session (README)

`docs/diagrams/bench-flow.svg` and its Japanese version, 800 × 300, placed after "Principles in short". Two lanes:

- above: `simulators/lock.toml` and `workloads/w1.toml` lead to `tools/run_session.py`, then to the three adapters, then to `results/<date>-<platform>/` with `results.json` and `summary.md`;
- below: CI builds the pinned simulators, runs each case once with `+n=1`, and checks that the lines agree; it keeps no timing.

This shows the split of principle 7 in one picture.

### F2: the method (plan and user manual)

`docs/diagrams/method.svg` and its Japanese version, 800 × 260, placed after the principles in the plan and under "Run a session" in the manual. A timeline:

- a warm-up run with `+n=1`;
- then `--runs` times, a run with `+n=1` and a run with `+n=<count>`;
- the median of each, and the simulation time as the difference.

A note says that the order of the tools rotates from one design to the next.

### F3: milestones (plan)

`docs/diagrams/milestones.svg` and its Japanese version, 800 × 260, placed after the milestones of the plan. M0 approved, M1 in progress (the implementation is in place; the first CI run and the first session are next), M2 (Ibex's licence, Lyra on Linux), M3 (the reports) and M4 (the move). Arrows show the order, and a small box under M2 shows what it waits for.

## Proposed tables

### T1: CI and a session (README)

| Where | What it does | Keeps timing |
| --- | --- | --- |
| CI, GitHub's runners | Builds the pinned simulators, runs each case once with `+n=1`, and checks the `expected_small` line | No |
| A session, the maintainer's machine | Runs a warm-up, then the count and 1 several times, and writes `results.json` and `summary.md` | Yes |

### T2: the workloads at a glance (plan, under Workloads)

| Workload | Designs | Cases | State |
| --- | --- | --- | --- |
| W1 | Small designs, one mechanism each | 28: 25 common and 3 four-state, 12 from kirimasim and 16 from kirimasim-tests | In place |
| W2 | Ibex with a program of our own | 1 | Waits for Ibex's licence |
| W3 | UVM testbenches | Not counted | Later |

### T3: the options of the runner (manual, replacing the bullet list)

| Option | Meaning | Default |
| --- | --- | --- |
| `--exe NAME=PATH` | A simulator and its executable; repeat it | None |
| `--runs N` | Runs with each count | 5 |
| `--check` | One run with `+n=1` per case, without timing | Off |
| `--only NAME ...` | Only those cases | All |
| `--timeout S` | Seconds for one run | 600 |
| `--cache DIR` | Where the designs are fetched | `.cache/workloads` |

### T4: what a session records (manual)

| Part | What it holds |
| --- | --- |
| `results.json` | The schema, the SHA-256 of the lock file, the status, the machine, the versions and every run |
| `summary.md` | The tables of the session, made from `results.json` |
| `info.machine` | The CPU model, cores, memory, OS and load average; no host name or user name |

## Style and checks

- The palette, font stack and arrow marker are those of kirimasim-regress's `regression-flow.svg`; the figures are written by hand, without a generator.
- `tools/check_docs.py` checks each pair, the title, the description and the language, and the alt text is written in the language of the document.
- Each figure is checked by opening it and by the document check; no browser rendering is part of the check.

## What it changes in the plan

Nothing in what the plan says: the figures and tables show what is already written. The method figure stays next to the principles until `docs/METHOD.md` exists (P1); when that file is added, the figure moves there.

## Not confirmed

- Whether the figures render as intended in GitHub's Markdown and in a terminal; the files and `tools/check_docs.py` are the check, not a browser here.
- Whether three figures are enough; M3 may add the figures of the reports.

## Decision of 2026-12-07

The maintainer approved every recommendation on 2026-12-07. The three figures and the four tables were added as proposed, in the places above, with their English and Japanese versions in the same commits.

## After approval

Two commits, one purpose each: the six SVG files with their places in the documents, then the four tables. The English and Japanese versions of every document change in the same commit.
