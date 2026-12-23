# Results

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Each folder named `<date>-<platform>` is one measured session. The date is the day of the run, and the platform is the operating system and architecture, for example `2026-12-08-linux-x86_64`. A W2 session of the CoreMark case adds `-coremark`, and its summary starts with EEMBC's trademark notice. A W4 session adds `-w4`; its summary starts with the notices of the design lists that it measured, such as the one on Dhrystone.

## Files

- `results.json` holds the schema, the SHA-256 of the lock file, the status, the machine, the tool versions and every run. W2 also records the workload configuration, testbench and firmware image hashes. W4 records the SHA-256 of each design list and of the cycle counter, the pinned commit, and each run's cycle count.
- `summary.md` holds the tables of the session. It is made from `results.json`, never drawn by hand.

## Status

`status` is `ok` for a session that ran as recorded. The W2 runner writes its files after each simulator, with `incomplete` until the last one has finished; a session that stopped early, for example by a restart of the machine, keeps `incomplete`, and its summary names the simulators that did not run. The W4 runner does the same after each case, and names the cases that finished. It is committed as it is. A session found wrong is marked, not rewritten: change it to `withdrawn` and add `reason`. Keep the original runs so that the mistake can be understood later. The W2 and W4 runners refuse to overwrite an existing `results.json` or `summary.md`; choose a new session folder.

## What a result must not contain

- No host name, user name or private path. The runners put `${WORK}`, `${PROJECT_ROOT}` and `${HOME}` in diagnostics instead.
- No timing from GitHub's shared runners. Those runs check agreement only; the numbers come from the maintainer's machines.
- No output of a commercial simulator.

## First sessions

No session is committed yet, as of 2026-12-24. The first W2 session, started on 2026-12-08, was lost to a restart of the machine, and the maintainer approved its [rerun](../docs/notes/m2b-rerun-proposal.md) on 2026-12-12. The rerun is committed on the `handoff/m2a-wsl2` branch first, reviewed, and only then moved to `main`.
