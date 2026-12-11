# W2: the Ibex workload (M2b)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the firmware, our testbench and the first W2 runner. The runner can record or check the result line; the expected lines are now filled from the `--record` runs.

The testbench includes a small behavioural `BUFGCE` stub, and the runner uses `--single-unit` for kirimasim and Lyra because the RTL files have no time scale. Xezim always reads the files as one compilation unit and needs no such option; it gets `--max-time 1000s`, because its default limit of 100 ms of simulated time is shorter than a count=1000 run.

## Firmware

- `firmware/main.c` sorts a fixed 32-word array and computes a CRC, once per work count, then prints one result line.
- `firmware/start.S` sets the stack pointer and calls `main`.
- `firmware/linker.ld` puts the program at `0x00100080` in the 256 KiB RAM; the first 0x80 bytes are unused.

## Memory map

| Address | Use |
| --- | --- |
| `0x00100000` to `0x0013ffff` | RAM; the core's first fetch is `0x00100080` |
| `0x00020000` | One output byte |
| `0x00020004` | Firmware exit |
| `0x00020008` | Cycle count |
| `0x0002000c` | Work count, to be filled from `+n` by the testbench |

## Build

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

The script writes `build/ram.hex` as 32-bit little-endian words for `$readmemh`, with 0x80 zero bytes before the code because the core's first fetch is `0x00100080`, and a `manifest.json` with the commands and SHA-256 values. It records no timing. The commands are verified with RISC-V GCC 13.2.0 on the WSL2 machine and GCC 16.2.0 locally. `--no-build` verifies that manifest against the current firmware sources and `ram.hex` before using the image.

## Run

```sh
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
python3 tools/run_w2.py --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --measure --runs 5 \
  --out results/<date>-linux-x86_64
```

`--record` prints the firmware's result line without comparing it. `--check` runs with `+n=1` and compares the line with `expected_small`. The Ubuntu CI passes this check with GCC 13.2.0, Icarus, Verilator and kirimasim. The count=1000 expected line is also confirmed with Verilator and with Xezim 0.11.7, without keeping a timing. Xezim passes the `+n=1` check on macOS arm64, and Lyra on the maintainer's x86-64 Linux machine. `--measure` runs a warm-up and `--runs` pairs with the count and 1, and writes `results.json` and `summary.md`; it uses the W1 measurement method, and no CI timing is kept.

## Not confirmed

- Lyra and Xezim pass the `+n=1` check outside CI; whether Xezim passes it in the Ubuntu CI is shown by its first run.
- The count=1000 Icarus run exceeded the 600 s limit. Its expected line follows from the verified count=1 and count=10 runs and the linear sum, and needs a longer run to confirm.
