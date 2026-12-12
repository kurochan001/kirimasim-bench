# W2 rerun on the WSL2 machine, 2026-12-12

[日本語](m2b-wsl2-rerun.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The first measured W2 session was lost to a restart of this machine ([status](m2b-wsl2-measure-status.md)). On 2026-12-12 the maintainer approved the [rerun proposal](https://github.com/kurochan001/kirimasim-bench/blob/main/docs/notes/m2b-rerun-proposal.md). This note replaces the session steps of `m2b-wsl2-measure.md` and `m2b-wsl2-window-2026-12-08.md`; the rules of those notes still hold.

## What main has now

- `main` is at `6d5cec8` or later. With `--measure`, `tools/run_w2.py` writes `results.json` and `summary.md` after each simulator, with the status `incomplete` until the last one has finished, so a restart keeps the simulators that finished.
- `048abfd` fixed the W2 testbench, which answered only every other memory request, so the core lost instructions. The expected lines changed to `crc=008ea04f`: a W2 image, check or session from before that commit is not used. `6d5cec8` added the CoreMark case `ibex_coremark`, which is not part of this rerun.
- The approved order: Verilator, Lyra and kirimasim first; Icarus only as one `--record` run, after the session. Xezim is not part of this rerun.

## Work, in order

1. Make a lasting clone of `main` under your home directory, not under `/tmp`, and run the local checks. If a lasting clone exists already, fetch and check out `origin/main` in it instead.

```sh
git clone https://github.com/kurochan001/kirimasim-bench.git <bench>
cd <bench>
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
```

2. Build kirimasim v0.6.1, the pin of `simulators/lock.toml`, as the simulator CI builds it, in a lasting directory. The last command must print `kirimasim 0.6.1`. If the build fails, keep the first error for the result note and go on without kirimasim.

```sh
git clone https://github.com/kurochan001/kirimasim.git <kirimasim>
cd <kirimasim>
git checkout fe2d808db8f6f63cefe6d3110cae3403909ddc7f
cmake --preset release
cmake --build --preset release
build/release/src/driver/kirimasim --version
```

3. Check kirimasim and Lyra on W2 once, with the fixed testbench. If one fails, keep its output and leave it out of step 4.

```sh
cd <bench>
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe kirimasim=<kirimasim>/build/release/src/driver/kirimasim \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

4. Start the measured session inside `tmux`, with Verilator, Lyra and kirimasim in this order. `<date>` is the day the session starts, for example `2026-12-13`. Detach with Ctrl-b d, and run nothing heavy on the machine until the session ends.

```sh
tmux new -s w2
cd <bench>
out=results/<date>-linux-x86_64
mkdir -p "$out/scratch"
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=<verilator> \
  --exe lyra=<lyra>/bazel-bin/lyra \
  --exe kirimasim=<kirimasim>/build/release/src/driver/kirimasim \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out "$out" 2>&1 | tee "$out/scratch/run.log"
```

5. When the session has ended, or a restart has stopped it, commit its `results.json` and `summary.md`, without `scratch/`, and the result note `docs/notes/m2b-wsl2-rerun-result.md` with its Japanese version, on this branch, and push. A session that stopped early keeps the status `incomplete`: commit it as it is, and ask the main session before running it again.

```sh
git fetch origin
git switch handoff/m2a-wsl2
git pull --ff-only
git add "$out/results.json" "$out/summary.md" \
  docs/notes/m2b-wsl2-rerun-result.md docs/notes/m2b-wsl2-rerun-result.ja.md
git commit -m "Record the W2 rerun on the WSL2 machine" \
  -m "Assisted-by: <tool>:<model id>"
git push origin handoff/m2a-wsl2
```

6. After the session, not during it, run Icarus once with count=1000 and `--record`, which keeps no timing. Report its result line, whether it is `ibex_sort n=1000 crc=008ea04f sum=940a1720`, and the `real` time that `time` prints, in `docs/notes/m2b-wsl2-icarus-record.md` with its Japanese version. That time plans the Icarus session; it is not a result.

```sh
cd <bench>
time .venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=<iverilog> --record --timeout 86400 \
  2>&1 | tee results/<date>-linux-x86_64/scratch/icarus-record.log
```

## What the result note holds

- The commit of `main` that was run, and the Ubuntu version and CPU model, with no host name or user name.
- The exact commands, with private paths written as `<bench>`, `<kirimasim>`, `<lyra>`, `<verilator>` and `<iverilog>`.
- Which simulators finished, the status of the session, and the first error of a simulator that failed.
- What was not run.

## Rules

- Results and notes go on this branch only. Do not change `main`, the lock file or the workload list from this machine.
- No host name, user name or private path in any commit.
- Keep first errors, and never rewrite a failed or incomplete run as a passing one.
- Push each piece as it finishes: the kirimasim check, the session, then the Icarus record.
