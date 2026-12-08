# Status of the window tasks on the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-measure-status.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

A session started here at 13:13 UTC, inside the window for the W2 tasks that the maintainer set for 2026-12-08, which ends about 13:45 UTC.

- Step 1, the Lyra W2 check: passed, recorded in [m2b-wsl2-lyra-result.md](m2b-wsl2-lyra-result.md) and pushed.
- Step 2, the first measured W2 session: running since 13:13 UTC with Icarus, Verilator and Lyra, `--measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200`, into `results/2026-12-08-linux-x86_64`. kirimasim is not built on this machine, so it is not in the session.
- The measured session is expected to run past the end of the window. Whatever completed will be pushed with the result note `m2b-wsl2-measure-result.md`; nothing has been committed to that folder yet.
- Step 3, `--record` of the count=1000 lines: after the session, per its outcome.

## Update, 2026-12-09

The measured session did not finish. The machine hosting it restarted at 20:00 UTC on 2026-12-08, 6 hours and 47 minutes after the session started. The session's log and the results folder were on that machine's `/tmp` and work directories and are gone; nothing was committed.

- No simulator and no case is confirmed to have completed: the runner prints and writes as it finishes, and its log was lost with the restart.
- No timing from that session is committed or will be.
- Not confirmed: where the session had reached. To check on a rerun, run the same command again; the runner rebuilds what it needs.
- The rerun waits for the maintainer's word.
