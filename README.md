# kirimasim-bench

We use AI to assist development. People decide specifications and acceptance. [AI policy](AI_POLICY.md)

[日本語](README.ja.md)

[User manual](docs/USER_MANUAL.md) · [Measurement method](docs/METHOD.md) · [Development plan](docs/PLAN.md)

### Use of commercial simulators and other commercial EDA tools

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, and publication of comparisons and evaluation results.

To avoid license violations, keep development independent and make verification reproducible, this project prohibits the following activities regardless of the license terms of any individual product.

- Running commercial simulators or other commercial electronic design automation (EDA) tools for the purpose of development, investigation, comparison, or verification within this project
- Comparing behavior, performance or results with those of these products
- Reverse engineering these products or investigating how they work internally
- Asking a third party to perform any of the above activities
- Using or posting output or diagnostics from these products

This prohibition also covers third-party results, anonymized excerpts and summaries. Sharing this material through file attachments or external links is also prohibited.

Base implementation and verification on published standards and specifications, minimal examples you create to reproduce the behavior, analytical solutions, independent reference models and [open-source tools approved by the project](docs/OPEN_SOURCE_TOOLS.md).

## Project overview

kirimasim-bench compares the speed and memory use of open-source SystemVerilog simulators on the same designs, by one written method, and keeps the dated results. It starts with kirimasim, Icarus Verilog, Verilator, Lyra and Xezim.

## Status

Running the benchmarks and checks requires Python 3.12 or later and Git.

As of 2026-12-24 the runners and the checks of W1, W2 and W4 are in place, and no result is committed yet. Until the first results, the comparisons are in kirimasim's [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md). The whole plan was [reviewed on 2026-12-24](docs/notes/plan-review-2026-12-24.md), and the runners follow its decisions. The [first W1 sessions](docs/notes/w1-first-session.md) come next.

| Workload | Designs | Checked with a count of 1 | Measured |
| --- | --- | --- | --- |
| W1 | 28 small designs | CI: kirimasim and Icarus run all 28, Verilator and Lyra 25, and Xezim 27; the rest are recorded skips. Lyra runs on Ubuntu only, the others on macOS too | Not yet |
| W2 | Ibex, with the cases `ibex_sort` and `ibex_coremark` ([README](workloads/w2/README.md)) | CI on Ubuntu: kirimasim, Icarus, Verilator and Xezim. Lyra passed before the testbench was fixed on 2026-12-12 ([record](docs/notes/m2b-wsl2-lyra-result.md)), and its check runs again on the maintainer's machine | Not yet: the first session was lost to a restart, and is run again by the [rerun proposal](docs/notes/m2b-rerun-proposal.md) |
| W3 | 7 UVM cases with Accellera UVM 2020.3.2 ([README](workloads/w3/README.md)) | CI on Ubuntu: kirimasim, Verilator, Xezim and Lyra run all 7. Icarus is skipped, with the reason recorded | Not yet |
| W4 | 10 processor designs from Verilator's RTLMeter ([README](workloads/w4/README.md)) | CI on Ubuntu: kirimasim, Icarus, Verilator and Xezim, with recorded skips. Lyra has not run them | Not yet: the [trial of 2026-12-13](docs/notes/w4-full-count-trial-2026-12-13.md) gives reference values, not results |

CoreMark is a trademark of EEMBC. The case `ibex_coremark` ([proposal](docs/notes/coremark-proposal.md)) runs its core files unchanged with a port of our own, and reports the seconds of simulators, never a CoreMark score.

## Principles in short

- Open-source simulators only; no commercial simulator is run, and no output of one is published.
- Tools under the GPL, the LGPL or the EUPL are built and run, never read or copied.
- Every simulator does the same work, checks its own result, and must print the same result line.
- Four-state and two-state engines, build and run time, and one and several threads are reported apart.
- Each result records the versions, the options and the machine's CPU, memory and OS, and nothing that names the machine.
- The numbers come from the maintainer's machines; CI only checks that every simulator runs every workload and agrees.

![A session and CI. The lock file and the workload list feed the runner. A session on the maintainer's machine builds each design for every simulator, runs it with the count and with 1, and writes results.json and summary.md into a dated folder. CI runs each case once with +n=1, checks that every simulator printed the expected line, and keeps no timing.](docs/diagrams/bench-flow.svg)

CI and a session do different work:

| Where | What it does | Keeps timing |
| --- | --- | --- |
| CI, GitHub's runners | Builds the pinned simulators, runs each case once with `+n=1`, and checks the `expected_small` line | No |
| A session, the maintainer's machine | Runs a warm-up, then 1 and the count several times, and writes `results.json` and `summary.md` | Yes |

## Documents

[Open-source tools and approved uses](docs/OPEN_SOURCE_TOOLS.md)

- [Plan](docs/PLAN.md): purpose, principles, simulators, workloads, milestones and open points.
- [Method](docs/METHOD.md): how a session measures, and what its tables show.
- [User manual](docs/USER_MANUAL.md): how to run a session and commit its results.
- [W2 workload](workloads/w2/README.md): the Ibex firmware, the CoreMark port, the testbench and the runner.
- [W3 workload](workloads/w3/README.md): the UVM cases, the library and the runner.
- [W4 workload](workloads/w4/README.md): the designs from RTLMeter, their lists, the cycle counter and the runner.
- [Results](results/README.md): how measured sessions are stored and marked.
- [Review of the plan](docs/notes/plan-review-2026-12-24.md) and [UVM proposal](docs/notes/uvm-proposal.md): written and approved on 2026-12-24.
- [M0 proposal](docs/notes/m0-proposal.md): the choices for the formats, the runner, the workloads and CI, approved on 2026-12-07.
- [Handoff to opencode](docs/notes/opencode-handoff-2026-12-07.md): what to do next; the [first handoff](docs/notes/claude-code-handoff-2026-12-07.md) gives the background.
- [Contributing](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

## The kirimasim series

This repository is part of the kirimasim series. [kirimasim's README](https://github.com/kurochan001/kirimasim#related-repositories) shows how the repositories relate, and [Revisions run together](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.md) lists the revisions that have been run with each other. The table names the repositories closest to this one; kirimasim's README has the full list.

| Repository | What it is |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | The SystemVerilog simulator |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | Conformance tests of IEEE 1800-2023 for simulators |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | Conformance tests of IEEE 1800.2-2020 (UVM) for simulators |
| [kirima-uvm](https://github.com/kurochan001/kirima-uvm) | A UVM library based on Accellera UVM 2020.3.2, for conformance and speed |
| [kirimasim-uvm-template](https://github.com/kurochan001/kirimasim-uvm-template) | A template of a UVM verification environment, from the plan to sign-off |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | Regression testing from a verification plan, with Excel reports |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | Speed comparisons of SystemVerilog simulators by one written method (this repository) |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | The sister project: a SPICE circuit simulator |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | The VPI bridge for mixed-signal simulation with kirimaspice |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | An FMI 3 co-simulation master |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | A handbook of LSI verification whose runnable examples also check kirimasim |
| [kurochan001/slang](https://github.com/kurochan001/slang) | The fork of slang that kirimasim builds its front end from |

## License

Apache License 2.0 with LLVM Exceptions ([LICENSE](LICENSE)), as in the rest of the kirimasim series.
