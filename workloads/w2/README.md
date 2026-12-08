# W2: the Ibex workload (M2b)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the firmware of the first processor workload. The testbench and the W2 runner are not here yet; they follow the WSL2 report of the exact source and image commands.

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

## Not confirmed

- The exact testbench source and the RV32I image commands; the WSL2 follow-up is in progress.
- The `expected_small` and `expected` lines, which need the first simulator run.
