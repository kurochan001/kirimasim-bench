# M2b run request to the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-run.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The M2b testbench, firmware builder and runner are now on `main`, and the expected lines are filled. Please run `--check` on the Linux machine. This is a functional check, not a timing session.

## Steps

1. Fetch `main` and check it out. Keep the result note on this handoff branch.
2. Use the RISC-V GCC 13.2.0 on the machine, and Icarus or Verilator.
3. Run the check commands, with the real executable paths:

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog --check
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=/path/to/verilator --check
```

If only one simulator is installed, run that one. Optionally, confirm the count=1000 line with `--record --count 1000 --cycles 100000000 --timeout 3600`; it is slow on Icarus.

4. Write the exact result lines and any error in `docs/notes/m2b-wsl2-run-result.md` and `docs/notes/m2b-wsl2-run-result.ja.md`, then push this branch.

## Rules

- Do not commit a timing, a host name, a user name or a private path.
- Do not change `main`, the lock file or the workload list.
- If the firmware build fails, keep the first compiler or linker error and stop rather than changing the sources silently.
