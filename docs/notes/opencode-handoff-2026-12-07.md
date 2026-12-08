# Handoff to opencode, 2026-12-07

[日本語](opencode-handoff-2026-12-07.ja.md)

Written on 2026-12-07 by a Claude Opus 5.5 session, at the maintainer's request, when its session ended. From here opencode carries the work. [AGENTS.md](../../AGENTS.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) hold over this note; mark commits `Assisted-by: opencode:<model id>`.

## Where things stand

- The [plan](../PLAN.md) and the [M0 proposal](m0-proposal.md) are written and wait for the maintainer. Nothing is implemented, and no simulator has been built or run here.
- The [first handoff](claude-code-handoff-2026-12-07.md) gives the background and what to read in kirimasim and kirimasim-tests.
- The other repositories of the series list kirimasim-bench in their tables, and kirimasim's `docs/COMPATIBILITY.md` has its row, "no results yet". kirimasim's handoff item D6 adds it to kirimasim's figure; that is kirimasim's work, not this repository's.
- The maintainer does in GitHub's settings what no session could: making this repository public, turning on private vulnerability reporting (Code security), and adding topics.

## Next step

1. Ask the maintainer for the decisions of the M0 proposal, P1 to P9, giving each recommended choice. Do not start M1 before the answer.
2. If the answer is "おすすめで", record the approvals: add a section "Decisions of <date>" to the proposal and its Japanese version, and change the plan where they change it. Commit that alone.
3. Then M1, in the order of the proposal's last section, one commit per step: the check of the documents and `tools/local_ci.py` first, so that every later step is checked; then the lock file and the workload list; then the runner and the adapters with their tests; then CI; then the user manual.

## Checks for M1

- `python3 tools/local_ci.py` passes before each push, and the report gives its summary.
- The workload list has the 28 cases of kirimasim-tests' `bench/daily.json`, each with its SHA-256, and the check of the list fails if a fetched file differs.
- On a machine with the three simulators, a run with a small count of every case prints the `expected_small` lines; the report says which simulators were run and which were not.
- No timing from a runner or from the agent's own machine is committed as a result.

## Not confirmed

- How long Icarus Verilog, Verilator and kirimasim take to build on GitHub's runners.
- Whether Ibex's licence and CoreMark's acceptable use agreement allow W2 as kirimasim uses it now (P8).

## Update, 2026-12-07

After this handoff, the maintainer approved P1 to P9 of the [M0 proposal](m0-proposal.md), and M1 is implemented: the checks, the lock file and the 28 workloads, the runner and the adapters, CI, and the user manual. The repository was made public on 2026-12-07, with private vulnerability reporting on and topics set. The simulator CI passes on Ubuntu 24.04 and macOS 26; the first measured session is the next step.

M2a is also in place: Lyra is pinned at `101094e077f9`, and its CI passes 25 W1 cases with three recorded skips. M2b's Ibex workload passes its Ubuntu CI check with GCC 13.2.0, Icarus, Verilator and kirimasim. Lyra and the first measured session remain.

On the simulator CI, Verilator 5.054 is built with the system flex 2.6.4 of the macOS 26 runner. Homebrew's flex 2.7 and macOS 27's system flex do not link with it.
