# Lyra W2 check on the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-lyra-result.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Marked on 2026-12-12: the W2 testbench of this check lost instructions, so its result line is not that of the firmware. It still shows that the simulators agreed on the same RTL and testbench. See "The testbench fix of 2026-12-12" in [the W2 README](../../workloads/w2/README.md).

The check asked for in [m2b-wsl2-lyra.md](https://github.com/kurochan001/kirimasim-bench/blob/handoff/m2a-wsl2/docs/notes/m2b-wsl2-lyra.md) on the `handoff/m2a-wsl2` branch passed.

## What ran

- Code: `main` at `209964a`, merged into this branch.
- Lyra: commit `101094e077f965ac867ba15d385b53bd856c50f2`, the M2a build, run from its Bazel output tree as `<lyra>/bazel-bin/lyra`.
- Firmware: built on this run with `riscv64-unknown-elf-gcc` 13.2.0.

## Command

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

## Output

The whole output, one line, and it is the expected `expected_small` line:

```text
ibex_sort: lyra: ibex_sort n=1 crc=23b144e7 sum=bbe259ff
```

## Not run

- No measured session here; that follows in [m2b-wsl2-measure.md](https://github.com/kurochan001/kirimasim-bench/blob/handoff/m2a-wsl2/docs/notes/m2b-wsl2-measure.md), whose result note is separate.
- No timing is kept by `--check`.
