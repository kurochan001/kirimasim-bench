# First W2 measurement on the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-measure.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The W2 runner now has `--measure`, and the Ubuntu CI passes the functional check. After the Lyra check, please run the first measured W2 session on this maintainer machine and commit the results on this handoff branch.

## Steps

1. Fetch `main` and check it out.
2. Use RISC-V GCC 13.2.0 and the simulators that are built on the machine. Icarus and Verilator are enough for the first session; add kirimasim and Lyra if they are available. For Lyra, use its Bazel output path.
3. Run:

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out results/2026-12-08-linux-x86_64
```

4. Commit the whole `results/2026-12-08-linux-x86_64/` folder on this branch, together with a short result note `docs/notes/m2b-wsl2-measure-result.md` and its Japanese version. The note says which simulators were run, which were not, and whether every result line agreed.
5. Push this branch. Do not merge it into `main` from the WSL2 machine.

## Rules

- This is the maintainer's machine, so its measurements may be committed as results. Do not add a timing from any other machine.
- Do not change `main`, the lock file or the workload list.
- Keep the first error if a run fails; do not rewrite a failed run as a passing one.
- The runner records no host name, user name or private path. Do not add one to the result note.
