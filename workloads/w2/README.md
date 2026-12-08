# W2: the Ibex workload (M2b)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the firmware, our testbench and the first W2 runner. The runner can record or check the result line; the expected lines are filled after the first `--record` run on the maintainer's Linux machine.

## Firmware

- `firmware/main.c` sorts a fixed 32-word array and computes a CRC, once per work count, then prints one result line.
- `firmware/start.S` sets the stack pointer and calls `main`.
- `firmware/linker.ld` puts the program at `0x00100000` in the 256 KiB RAM.

## Memory map

| Address | Use |
| --- | --- |
| `0x00100000` to `0x0013ffff` | RAM; the core starts at `0x00100000` |
| `0x00020000` | One output byte |
| `0x00020004` | Firmware exit |
| `0x00020008` | Cycle count |
| `0x0002000c` | Work count, to be filled from `+n` by the testbench |

## Build

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

The script writes `build/ram.hex` as 32-bit little-endian words for `$readmemh`, and a `manifest.json` with the commands and SHA-256 values. It records no timing.

## Run

```sh
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
```

`--record` prints the firmware's result line without comparing it. `--check` runs with `+n=1` and compares the line with `expected_small`; it fails until that line is filled.

## Not confirmed

- The RV32I image commands are implemented but have not yet run on the maintainer's GCC.
- The `expected_small` and `expected` lines, which need the first simulator run.
- Whether the testbench builds on Icarus, Verilator, kirimasim and Lyra without other changes.
