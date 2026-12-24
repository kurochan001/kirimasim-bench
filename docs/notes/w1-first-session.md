# The first W1 sessions

[日本語](w1-first-session.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-24. The first result of this repository is a W1 session on each of two platforms, macOS arm64 and x86-64 Linux (M1 of the [plan](../PLAN.md)). This note is the procedure, for the maintainer or for an assistant that the maintainer starts on the machine. No session is measured yet.

It replaces the instructions for W2 on the branch `handoff/m2a-wsl2`, `m2b-wsl2-rerun.md`. Those name kirimasim v0.6.1 and a build of Lyra that is not optimized, and their options have changed. W2 comes after W1.

## 1. A clone that stays

Clone into a folder that survives a restart, not under `/tmp`. The session writes its files after each design, so a restart then loses one design at most.

```sh
git clone https://github.com/kurochan001/kirimasim-bench.git
cd kirimasim-bench
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
.venv/bin/python tools/check_lists.py
```

## 2. The simulators

Get kirimasim, Icarus Verilog, Verilator and Xezim as the [user manual](../USER_MANUAL.md) says, and Lyra on Linux. A program of another version stops the session. If a build fails, keep its first error for the report and go on without that simulator.

## 3. A check without timing

```sh
.venv/bin/python tools/run_session.py \
  --exe kirimasim=<kirimasim> --exe icarus=<iverilog> \
  --exe verilator=<verilator> --exe xezim=<xezim> \
  --mode all --check
```

On Linux, add `--exe lyra=<lyra>`. Every line must end with `ok` or be a recorded skip. If a case fails, stop here and report its message.

## 4. The session

1. End other programs, builds and tests. On a laptop, connect the power supply and turn off sleep.
2. Start the session inside `tmux`, so that a closed terminal does not stop it. On macOS, put `caffeinate -i` before the command.

```sh
out=results/<date>-linux-x86_64
mkdir -p "$out/scratch"
.venv/bin/python tools/run_session.py \
  --exe kirimasim=<kirimasim> --exe icarus=<iverilog> \
  --exe verilator=<verilator> --exe xezim=<xezim> \
  --mode all --out "$out" 2>&1 | tee "$out/scratch/run.log"
```

On macOS the folder is `results/<date>-macos-arm64`. `scratch/` is not committed.

The session takes about two hours without Lyra. This is an estimate from kirimasim's measurement of 2026-12-12 on an Apple M5 Max, for 25 of the 28 designs. Lyra's share is not known.

## 5. What to look at

- The first line of `summary.md`. If it says "Exploratory session", other work ran on the machine. Keep the folder, and run again when the machine is quiet.
- Cells with `too short`. `nba_burst` is expected. Another one means that its count in `workloads/w1.toml` is too small.
- Cells with `*`. They vary by more than 10%. Look at the runs in `results.json` before using them.
- Cells with `fails`. The reason is in `results.json`.

## 6. Commit

Commit the two files as they are, on a branch of their own. They are reviewed there, and then moved to `main`.

```sh
git switch -c session/<date>-linux-x86_64
git add "$out/results.json" "$out/summary.md"
git commit -m "Record the first W1 session on x86-64 Linux"
git push -u origin session/<date>-linux-x86_64
```

An assistant adds its `Assisted-by` line. Before the commit, look for a private path or a machine name in both files; the runner removes them, and a second look is cheap.

## Not confirmed

- Whether `taskset` keeps a program on one physical core under WSL2, where Windows places the virtual CPUs. The range of the runs shows how steady they are.
- Whether the counts fit both machines.
- Whether every pinned simulator prints the lines of the full counts. On Linux, Verilator and kirimasim were tried, and Xezim on the four-state cases only.
