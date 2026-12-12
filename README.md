# kirimasim-bench

[日本語](README.ja.md)

kirimasim-bench compares the speed and memory use of open-source SystemVerilog simulators on the same designs, by one written method, and keeps the dated results. It starts with kirimasim, Icarus Verilog, Verilator, Lyra and Xezim.

## Status

Planning, as of 2026-12-12. M1's harness and M2a's Lyra are in place. M2b's Ibex workload passed its Ubuntu CI check with GCC 13.2.0, Icarus, Verilator and kirimasim, and Lyra passed the same check on the maintainer's Linux machine ([result](docs/notes/m2b-wsl2-lyra-result.md)). On 2026-12-12 a fault of the W2 testbench was found and fixed; it changed the expected lines. The Ubuntu CI passed the new lines, and Lyra's check runs again on the maintainer's machine ([W2 README](workloads/w2/README.md)). W2 also gained the case `ibex_coremark` ([proposal](docs/notes/coremark-proposal.md)). CoreMark is a trademark of EEMBC; the case runs its core files unchanged with a port of our own, and reports the seconds of simulators, never a CoreMark score. The first measured W2 session was lost to a restart of that machine, and is run again by the [rerun proposal](docs/notes/m2b-rerun-proposal.md). M2c adds Xezim 0.11.7 ([proposal](docs/notes/xezim-proposal.md)): on a macOS arm64 machine it passes 27 of the 28 W1 cases, with `gate_udp` recorded as a skip, and the W2 check. M5 adds W4, processors from Verilator's RTLMeter ([proposal](docs/notes/rtlmeter-proposal.md), approved on 2026-12-12): stage 1 checks XuanTie-C906, XuanTie-C910 and VeeR-EL2 without timing, stage 2 adds OpenTitan, VeeR-EH1, VeeR-EH2, XuanTie-E902 and XuanTie-E906, and both passed the Ubuntu CI on 2026-12-12 ([W4 README](workloads/w4/README.md)). Stage 3 adds XiangShan and Vortex, whose testbenches call C++ files through DPI-C ([stage 3 proposal](docs/notes/rtlmeter-stage3-proposal.md), approved on 2026-12-12). There is no result committed yet. Until the first results, the comparisons are in kirimasim's [BENCHMARKS.md](https://github.com/kurochan001/kirimasim/blob/main/docs/BENCHMARKS.md).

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
| A session, the maintainer's machine | Runs a warm-up, then the count and 1 several times, and writes `results.json` and `summary.md` | Yes |

## Documents

- [Plan](docs/PLAN.md): purpose, principles, simulators, workloads, milestones and open points.
- [User manual](docs/USER_MANUAL.md): how to run a session and commit its results.
- [W2 workload](workloads/w2/README.md): the Ibex firmware, the CoreMark port, the testbench and the runner.
- [W4 workload](workloads/w4/README.md): the designs from RTLMeter, their lists, the cycle counter and the runner.
- [Results](results/README.md): how measured sessions are stored and marked.
- [M0 proposal](docs/notes/m0-proposal.md): the choices for the formats, the runner, the workloads and CI, approved on 2026-12-07.
- [Handoff to opencode](docs/notes/opencode-handoff-2026-12-07.md): what to do next; the [first handoff](docs/notes/claude-code-handoff-2026-12-07.md) gives the background.
- [Contributing](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).

## The kirimasim series

This repository is part of the kirimasim series. [kirimasim's README](https://github.com/kurochan001/kirimasim#related-repositories) shows how the repositories relate, and [Revisions run together](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.md) lists the revisions that have been run with each other.

| Repository | What it is |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | The SystemVerilog simulator |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | Conformance tests of IEEE 1800-2023 for simulators |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | Conformance tests of IEEE 1800.2-2020 (UVM) for simulators |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | Regression testing from a verification plan, with Excel reports |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | Speed comparisons of SystemVerilog simulators by one written method (this repository) |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | The sister project: a SPICE circuit simulator |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | The VPI bridge for mixed-signal simulation with kirimaspice |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | An FMI 3 co-simulation master |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | A handbook of LSI verification whose runnable examples also check kirimasim |
| [kurochan001/slang](https://github.com/kurochan001/slang) | The fork of slang that kirimasim builds its front end from |

## License

Apache License 2.0 with LLVM Exceptions ([LICENSE](LICENSE)), as in the rest of the kirimasim series.
