# Proposal: rerunning the first measured W2 session

[日本語](m2b-rerun-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-12, after the first measured W2 session was lost to a restart of the WSL2 machine ([status](m2b-wsl2-measure-status.md)). It read `tools/run_w2.py`, `tools/run_session.py`, the simulator CI and the notes of the WSL2 machine. Nothing is implemented, and nothing was run.

## What happened

- The session ran Icarus, Verilator and Lyra with `--count 1000 --runs 5 --timeout 7200`, from 13:13 UTC on 2026-12-08. It was lost when the machine restarted 6 hours and 47 minutes later; its work folder and log were under `/tmp`.
- `tools/run_w2.py` runs the simulators in the order of the `--exe` options, and writes `results.json` and `summary.md` only after the last one. A restart therefore loses every simulator, finished or not.
- Each simulator makes a warm-up run, then five runs with `+n=1` and five with `+n=1000`. The runs are checked only after all eleven, so a run that reaches the time limit does not stop the others: with `--timeout 7200`, one simulator may take up to 22 hours.
- The count=1000 line is confirmed with Verilator only. A long Icarus run has never completed here. kirimasim is not built on the WSL2 machine.

## Points to decide

### P1: where and how it runs

- In a lasting checkout on the WSL2 machine, not under `/tmp`. It is started with `nohup` or inside `tmux`, and its output is copied by `tee` to `scratch/run.log` in the session folder, which `.gitignore` leaves out. Recommended.

### P2: which simulators, and in what order

- A: a first session with Verilator, Lyra and kirimasim, in that order, and Icarus later, by P3. Recommended: it gives the first result in hours rather than a day, and kirimasim is the simulator this repository was made to compare. kirimasim v0.6.1 is built on the machine with the steps of the simulator CI.
- B: all four simulators in one session, Icarus last.
- C: the same session as before, Icarus first.

### P3: Icarus

- A: first, one `--record` run of Icarus with count=1000, which keeps no timing. It confirms the count=1000 line with a second simulator, and how long it takes shows whether five runs fit in a session. Then a session of Icarus alone, on a later day. Recommended.
- B: lower the W2 count for every simulator, for example to 100, with new expected lines. Every run gets shorter, but a recorded workload changes.
- C: leave Icarus out of W2, and say so in the summary.

### P4: keeping the simulators that finished

- A: change `tools/run_w2.py` to write `results.json` and `summary.md` after each simulator, with the status `incomplete` until the last one is done and `ok` after it. After a restart, the folder keeps the simulators that finished and is committed as it is. Recommended. `incomplete` is a new value of the status, so `results/README.md` documents it, in the same commit.
- B: no change; P1 and P2 make a loss less likely, but not impossible.

### P5: Xezim

- The rerun does not wait for Xezim (the Xezim proposal, `xezim-proposal.md`). A later session adds Xezim once its adapter passes its checks. Recommended.

## What it changes

- The plan does not change. If P4 A is approved, `results/README.md` documents the status `incomplete`.
- After the approval, a handoff note for the WSL2 machine on `handoff/m2a-wsl2` gives the commands of P1 to P3.

## Not confirmed

- How long one count=1000 run of W2 takes with Icarus on the WSL2 machine.
- Whether kirimasim v0.6.1 builds on the WSL2 machine with the steps of the simulator CI.
- What restarted the machine on 2026-12-08. P1 does not survive a restart; only P4 A keeps what had finished.

## Decision of 2026-12-12

The maintainer approved every recommendation on 2026-12-12: the rerun runs in a lasting checkout, Verilator, Lyra and kirimasim first, Icarus after one `--record` run, the W2 runner writes its results after each simulator, and the rerun does not wait for Xezim.
