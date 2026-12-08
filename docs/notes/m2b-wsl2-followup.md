# WSL2 follow-up for the W2 checks, 2026-12-08

[日本語](m2b-wsl2-followup.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This follows `m2b-wsl2-lyra.md` and `m2b-wsl2-measure.md`.

## What changed on main

- The count=1000 line is now confirmed with Verilator: `ibex_sort n=1000 crc=23b144e7 sum=ec2f8c18`. There is no need to spend a separate long run recording it again.
- The W2 measure mode refuses to overwrite an existing `results.json` or `summary.md`. Use a new `--out` folder.
- Machine load is sampled before the runs, as the summary label says.

## Order and failures

1. Run the Lyra `--check` first and record its exact output.
2. Whether Lyra passes or fails, continue with the first measurement using the other available simulators. A Lyra failure must be kept, but it does not block Icarus, Verilator or kirimasim.
3. Keep `--timeout 7200` for count=1000. A 600-second limit is too short for some simulators.

## Keeping the results on this branch

Run from a temporary checkout of `main`, then switch to `handoff/m2a-wsl2` before committing. The result folder is untracked, so it can be committed on this branch after the switch. Do not commit it on `main`.

```sh
git fetch origin
git switch -c wsl2-m2b-run origin/main
# Run the checks and the measurement here.
git switch handoff/m2a-wsl2
git add results/2026-12-08-linux-x86_64/results.json \
  results/2026-12-08-linux-x86_64/summary.md \
  docs/notes/m2b-wsl2-lyra-result.md \
  docs/notes/m2b-wsl2-lyra-result.ja.md \
  docs/notes/m2b-wsl2-measure-result.md \
  docs/notes/m2b-wsl2-measure-result.ja.md
# Commit only the files that exist, then push this branch.
```

If a file does not exist because that step failed, do not create an empty success note. Keep the error note instead.
