# Lyra W2 check request to the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-lyra.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The W2 check is green on Ubuntu with GCC 13.2.0, Icarus, Verilator and kirimasim. Please run the same check with Lyra, the remaining simulator.

## Steps

1. Fetch `main` and check it out. Keep the result note on this handoff branch.
2. Use the Lyra build at `101094e077f9` from M2a. Run it from its Bazel output tree, not from a copied binary.
3. Run:

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe lyra=/path/to/lyra/bazel-bin/lyra --check
```

4. Write the exact output and any error in `docs/notes/m2b-wsl2-lyra-result.md` and `docs/notes/m2b-wsl2-lyra-result.ja.md`, then push this branch.

## Rules

- Do not commit a timing, a host name, a user name or a private path.
- Do not change `main`, the lock file or the workload list.
- If Lyra fails, keep the first error and stop rather than changing the RTL or the testbench silently.
