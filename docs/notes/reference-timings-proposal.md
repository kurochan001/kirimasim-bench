# Reference timings proposal: timings from the maintainer's macOS machine

[日本語](reference-timings-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-13, and approved on 2026-12-13 (see the end). On that day the maintainer changed the policy: timings that the agent takes on the maintainer's macOS machine are to be kept in the repository as reference values. Until then they were not committed: [AGENTS.md](../../AGENTS.md) says that results come from sessions that the maintainer runs, the [note of 2026-12-08](autonomy-2026-12-08.md) does not let a timing from the agent's own machine be a result, and the maintainer's instruction for the RTLMeter work said the same. This proposal says where and how the values are kept. Nothing was implemented when it was written.

## What there is to record

- The full-count trial of W4, from 2026-12-12 to 2026-12-13. Each case ran once at RTLMeter's count with `tools/run_w4.py --record --full --timeout 36000`, on kirimasim 0.6.1, Icarus 13.0 and Xezim 0.11.7, and from 2026-12-13 on Verilator 5.054. The runner printed the cycle count, and a small script outside the repository noted the seconds of each case, from the start of the runner to its end, the compile included.
- The machine: Apple M5 Max, 18 cores (6 performance and 12 efficiency), 128 GB, macOS 27.2.1.
- The conditions: the machine was shared with other heavy work, with a load average of 20 to 30. The runs had `nice 10`, and three to five of them ran at the same time. So the seconds are rough, and two runs of a case could differ a lot.
- A case that did not end: Xezim did not end VeeR-EL2 `dhry` within the limit of 10 hours. A run of Xezim on VeeR-EH1 was stopped by hand after an hour and run again.

## Points to decide

### R1: where they go

- A: a dated note, `docs/notes/w4-full-count-trial-2026-12-13.md`, and its Japanese version. It says at its top that its numbers are reference values and not results, and gives the table of cycles and seconds, the machine, the conditions and the commands. Recommended: `results/` stays for sessions in the runners' format, and a note can say what a session cannot, such as a case that was stopped by hand.
- B: a folder under `results/`, such as `2026-12-13-macos-arm64-w4-reference`, with a `results.json` written by a new script and a `status` of `reference`. All numbers would be in one place, but the runners write `results.json`, and the trial has one run with one count, where a session has five runs with two counts.
- C: a column in the W4 README. Not recommended: the README describes the workload, and the numbers would look like results.

### R2: the rules

- A: add to the measurements of [CONTRIBUTING.md](../../CONTRIBUTING.md) and to [AGENTS.md](../../AGENTS.md): timings that an agent takes on the maintainer's machine may be committed as reference values when the maintainer says so. They go in a note that says so at its top and gives the machine, the load and the commands. They are not results: no figure, summary or comparison uses them. The rule on GitHub's runners stays as it is. Recommended. The note of 2026-12-08 stays as it was written, as the record of that day.
- B: let them be results, as sessions of the maintainer's machine. Not recommended now: the trial ran with other work on the machine, so its seconds vary, and that is why Principle 7 of the plan keeps GitHub's runners out.

### R3: what each value is

- A: for each case and simulator, the cycle count, its difference from `expectedCycles`, and the seconds of the whole case as hours and minutes, the compile included. A case that reached the limit is written "not ended in 10:00". The note starts with the Dhrystone notice of W4: only the seconds of simulators, never DMIPS or another Dhrystone figure. Recommended: it is what was measured.
- B: also run each case again on a quiet machine, with the compile and the run timed apart, before anything is committed. That can be a later step of its own.

### R4: which trials

- A: only the full-count trial. Recommended: the trials with `+iterations=1` of stages 1 to 3 kept no timing in a form that can be checked.
- B: also the trials with `+iterations=1`, from the terminal output that is left. Not recommended: that output is incomplete.

## What it changes in the plan

- CONTRIBUTING.md and AGENTS.md, with their Japanese versions, as in R2 A.
- The W4 README links the note, and its not-confirmed bullet on the cycles at RTLMeter's counts is rewritten from the finished trial.
- Principle 7 and `results/` do not change.

## What it does first

After the approval, and after the trial has ended (kirimasim on XuanTie-E902, Xezim on VeeR-EH1, and the Verilator cases), it writes the note from the logs of the trial, changes the rules and the W4 README, runs `tools/local_ci.py`, and commits and pushes.

## Not confirmed

- How much the seconds change on a quiet machine: a run of a few cases with nothing else on the machine shows it.
- Why Xezim did not end VeeR-EL2 `dhry` in 10 hours, when it ran VeeR-EH1 `dhry` at about 1,300 cycles a second: a run of 30 minutes on 2026-12-13, stopped by hand, shows how far it gets.

## Decision of 2026-12-13

The maintainer approved every recommendation on 2026-12-13: a dated note for the full-count trial of W4, which says at its top that its numbers are reference values and not results (R1 A); a rule in CONTRIBUTING.md and AGENTS.md that timings an agent takes on the maintainer's machine may be committed as reference values when the maintainer says so, and that no figure, summary or comparison uses them (R2 A); the cycle counts and the seconds of each whole case, as measured, with the Dhrystone notice (R3 A); and only the full-count trial (R4 A).

It was implemented on 2026-12-13: the [note of the trial](w4-full-count-trial-2026-12-13.md), the rule in CONTRIBUTING.md and AGENTS.md, and a link from the W4 README. Xezim's VeeR-EL2 run of 30 minutes reached about 77 cycles a second, so the full count would take it about 22 hours; the note gives this.
