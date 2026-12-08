# Autonomous window: the W2 tasks on the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-window-2026-12-08.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The maintainer is away until about 13:45 UTC (22:45 JST) and has re-stated the standing approval of `docs/notes/autonomy-2026-12-08.md`: every recommendation stands approved with "おすすめで", and both machines work on their own. The main session polls this branch about every ten minutes and will review and move to `main` what this machine pushes here.

## What `main` has now

Fetch `origin/main`; it is at `cc0f80d` or later. Since the follow-up note, two hardening commits landed:

- `b31b076` rejects invalid runs (bad counts, duplicate or unknown simulators, wrong check-mode counts) before any fetch or build.
- `cc0f80d` verifies a reused firmware image when `--no-build` is given: the build manifest, the firmware source hashes and the `ram.hex` hash must match. A fresh build needs nothing new.

The commands in `docs/notes/m2b-wsl2-lyra.md` and `docs/notes/m2b-wsl2-measure.md` are unchanged.

## Work, in order

1. **Lyra W2 check** (`m2b-wsl2-lyra.md`). Keep the exact output, pass or fail. A failure does not block step 2.
2. **First measured W2 session** (`m2b-wsl2-measure.md`, with the order and failures of `m2b-wsl2-followup.md`): Icarus and Verilator at least, kirimasim and Lyra if available, `--measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200`, a fresh `--out results/2026-12-08-linux-x86_64` folder.
3. If both finish and time remains, record the count=1000 line of any simulator whose long run completed, with `--record`; no timing is kept by `--record`.

## Push early, push often

Push this branch as each piece finishes — the Lyra result note before the measure session ends, for example. Do not wait for everything. The main session ingests what is complete, so an early push is a shorter critical path. If a step fails, commit the error note as it is and continue with the next step.

## Rules, unchanged

- No host name, user name, private path or foreign-machine timing in any commit.
- Results and notes go on this branch only; do not touch `main`, the lock file or the workload list from this machine.
- Keep first errors; never rewrite a failed run as a passing one.
