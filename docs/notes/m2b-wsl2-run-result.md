# M2b WSL2 run result, 2026-12-08

[日本語](m2b-wsl2-run-result.ja.md) · The English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Marked on 2026-12-12: the W2 testbench of this check lost instructions, so its result line is not that of the firmware. It still shows that the simulators agreed on the same RTL and testbench. See "The testbench fix of 2026-12-12" in [the W2 README](../../workloads/w2/README.md).

## Environment

- `main` at `3538874`.
- RISC-V GCC 13.2.0.
- Icarus Verilog and Verilator were both run.
- The firmware image was built by `tools/build_w2.py`; its SHA-256 is `0cf37f18831ccba23f23761b262b05c5dd1b1982d3a0e7143d8a11fcc8eafb74`.

## Commands

The private executable paths are written as placeholders.

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=<iverilog> --check
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=<verilator> --check
```

The firmware build used:

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

That script compiles with `-march=rv32i -mabi=ilp32`, runs `riscv64-unknown-elf-objcopy -O binary`, pads the image to the linked origin `0x00100080`, and writes 32-bit little-endian words for `$readmemh`.

## Result lines

| Simulator | Result line |
| --- | --- |
| Icarus Verilog | `ibex_sort n=1 crc=23b144e7 sum=bbe259ff` |
| Verilator | `ibex_sort n=1 crc=23b144e7 sum=bbe259ff` |

Both checks passed. There was no error.

## Not run

- The optional count=1000 run was not run.
- kirimasim and Lyra were not run.
- No timing session was run or committed.
- `main`, the lock file and the workload list were not changed.
