# Results

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Each folder named `<date>-<platform>` is one measured session of W1. The date is the day of the run, and the platform is the operating system and architecture, for example `2026-12-25-linux-x86_64`. The other workloads add a name at the end: `-w2`, `-w2-coremark`, `-w3` and `-w4`. The summary of a CoreMark session starts with EEMBC's trademark notice, and that of W4 with the notices of the design lists that it measured, such as the one on Dhrystone.

## Files

- `results.json` holds the schema, the SHA-256 of the lock file, the status, the workload with the SHA-256 of its list and testbench, the machine, the tools, the modes and every run. W3 also records the UVM library, and W4 the cycle count of each run.
- `summary.md` holds the tables of the session. It is made from `results.json`, never drawn by hand. The [method](../docs/METHOD.md) explains them.

## Status

`status` is `ok`, `incomplete`, `exploratory` or `withdrawn`; the [method](../docs/METHOD.md) says what each means. A session that stopped early is committed as it is, and its summary says what did not run. No figure or comparison uses an exploratory session. A session found wrong is marked, not rewritten: change `status` to `withdrawn` and add `reason`. Keep the original runs so that the mistake can be understood later. The runners refuse to overwrite an existing `results.json` or `summary.md`; choose a new session folder.

## What a result must not contain

- No host name, user name or private path. The runners put `${WORK}`, `${PROJECT_ROOT}` and `${HOME}` in diagnostics instead.
- No timing from GitHub's shared runners. Those runs check agreement only; the numbers come from the maintainer's machines.
- No output of a commercial simulator.

## First sessions

No session is committed yet, as of 2026-12-24. The first W2 session, started on 2026-12-08, was lost to a restart of the machine. The first W1 sessions come next, by [their note](../docs/notes/w1-first-session.md); each is committed on a branch of its own, reviewed, and only then moved to `main`.
