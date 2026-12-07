# Handoff for Claude Code, 2026-12-07: start kirimasim-bench

[日本語](claude-code-handoff-2026-12-07.ja.md)

Written on 2026-12-07 at the maintainer's request, by a Claude Opus 5.5 session in a cloud workspace, when the repository was made. The maintainer agreed to a repository that compares simulators, apart from kirimasim, and asked for its plan and this handoff. [AGENTS.md](../../AGENTS.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) hold over this note.

## What exists

- The [plan](../PLAN.md), a proposal: purpose, principles, simulators, workloads, layout, milestones M0 to M4, approvals and open points.
- The README, the rules (CONTRIBUTING, AGENTS, CLAUDE), the licence (Apache-2.0 WITH LLVM-exception, the text of kirimasim's `LICENSE`), the code of conduct (as kirimasim-ams has it), a security policy, and `.gitignore`.
- No code, no workload and no result. Nothing has been built or run here.
- The repository was private when it was made; the maintainer is making it public. Its security policy asks for private vulnerability reporting, which the maintainer turns on in the settings, under Code security.

## Read before starting

- kirimasim at its newest commit: `docs/BENCHMARKS.md` (the comparisons that will move, and how each session was recorded), `docs/spec/PERFORMANCE.md` section 5 (the method), `tools/bench.py`, `tools/bench_report.py`, the designs under `bench/`, and `docs/COMPATIBILITY.md`. Name the commit you read.
- kirimasim-tests: `bench/daily.json`, the 28 cases.
- Do not read the sources of Icarus Verilog, Verilator or any other program under the GPL, the LGPL or the EUPL. Run them, and read their documentation.

## Task 1: the M0 proposal

Done on 2026-12-07: [m0-proposal.md](m0-proposal.md). The work goes on in [the handoff to opencode](opencode-handoff-2026-12-07.md).


Write `docs/notes/m0-proposal.md` and `docs/notes/m0-proposal.ja.md`, then stop and wait for the maintainer. For each point give the choices, a recommended one, and what is not confirmed:

1. The layout of the plan, or a better one.
2. The lock file of simulators (format, and how a version is fetched and built) and the format of a session's results. TOML or JSON, as kirimasim-regress weighed them.
3. The interface of an adapter: build, run with a work count, read the result line, report the version.
4. Whether `tools/bench.py` moves here, is rewritten here, or stays in kirimasim and is called from here; and whether the designs of W1 are copied or fetched at a pinned commit.
5. The rules: a CONTRIBUTING and AGENTS fitted to this repository (the present ones are a start, copied from kirimasim-regress), and a check of the documents (kirimasim-regress's `tools/check_docs.py` is under the same licence and may be adapted).
6. CI: which simulators GitHub's runners can build within a reasonable time, and what CI checks.
7. W2: how the Ibex workload is named under CoreMark's acceptable use agreement, and the licence of Ibex, both read from their files at a pinned commit.
8. Dependencies to install, each to be approved.

## Task 2, after approval: M1

- Implement what M0 approved, with tests (`unittest`) and the check of the documents, and `tools/local_ci.py` that runs them.
- Add W1 and the adapters of kirimasim, Icarus Verilog and Verilator. CI runs each workload once on each simulator and compares the result lines.
- Do not commit timings from GitHub's runners as results. The maintainer runs the first sessions; prepare the command and a short guide in the user manual.

## Rules to keep

- Commits: English, one purpose each, `Assisted-by: Claude Code:<model id>`, never `Co-Authored-By` or `Signed-off-by`, author address the GitHub noreply address. Push only when the maintainer says so.
- No commercial simulator, no output of one, no host names or private paths in results.
- Write "not confirmed" for what was not checked, with a way to check it.
