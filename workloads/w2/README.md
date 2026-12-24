# W2: the Ibex workload (M2b)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the firmware, our testbench and the first W2 runner. The runner can record or check the result line; the expected lines are now filled from the `--record` runs.

The testbench includes a small behavioural `BUFGCE` stub, and the runner uses `--single-unit` for kirimasim and Lyra because the RTL files have no time scale. Xezim always reads the files as one compilation unit and needs no such option; it gets `--max-time 1000s`, because its default limit of 100 ms of simulated time is shorter than a count=1000 run.

## Firmware

- `firmware/main.c` sorts a fixed 32-word array and computes a CRC, once per work count, then prints one result line.
- `firmware/start.S` sets the stack pointer and calls `main`.
- `firmware/linker.ld` puts the program at `0x00100080` in the 256 KiB RAM; the first 0x80 bytes are unused.

## The CoreMark case

CoreMark is a trademark of EEMBC. The case `ibex_coremark` ([proposal](../../docs/notes/coremark-proposal.md), approved on 2026-12-12) runs CoreMark's six core files unchanged, fetched from `eembc/coremark` at `d5fad6bd0948` and checked by SHA-256 in `workloads/w2-coremark.toml`. The port under `coremark/` is ours. The numbers of this case are the seconds and memory of simulators, not CoreMark scores. By CoreMark's own rules these runs are not valid CoreMark results, because they are shorter than 10 seconds; this is expected, and CoreMark prints "Errors detected" for that reason.

- `coremark/core_portme.h` and `coremark/core_portme.c` set the seeds `0, 0, 0x66` and the data size 2000, read the iteration count from `0x0002000c`, use the cycle count at `0x00020008` as the timer, and print through `0x00020000` with a small `ee_printf` of their own.
- `coremark/start.S` sets the stack, clears `.bss`, calls `main` and writes its return value to the exit word. `coremark/linker.ld` is the RAM of the testbench.
- The firmware is built for `rv32i` like `ibex_sort`; multiplication and division come from libgcc.
- The runner makes one line from CoreMark's validation lines, `ibex_coremark n=<iterations> seedcrc=<x> crclist=<x> crcmatrix=<x> crcstate=<x> crcfinal=<x>`, and never keeps CoreMark's line of iterations per second, also not in the diagnostics. A summary of the case starts with the notice above.
- The work count is 10 iterations. With 1, the CRCs are those of CoreMark's 2K performance run.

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
  --exe verilator=/path/to/verilator --mode all --measure \
  --out results/<date>-linux-x86_64-w2
python3 tools/run_w2.py --config workloads/w2-coremark.toml \
  --exe icarus=/path/to/iverilog --check
```

`--record` prints the firmware's result line without comparing it. `--check` runs with `+n=1` and compares the line with `expected_small`. The expected lines were recorded again on 2026-12-12, after the testbench fix below, with Verilator 5.054 and GCC 16.2.0 on macOS arm64. Xezim 0.11.7 printed the same lines for 1 and for 1000, and a local Icarus 14.0 (devel) build the same `+n=1` line; no timing was kept. The Ubuntu CI passed the `+n=1` check of both cases on 2026-12-12 with GCC 13.2.0, Icarus 13.0, Verilator, kirimasim and Xezim. `--measure` runs a session as the [method](../../docs/METHOD.md) describes, and no CI timing is kept.

Since 2026-12-24 each case has a smaller count for the simulators that do not compile the design: 100 rounds of `ibex_sort`, 1,304,000 cycles or so, and 2 iterations of `ibex_coremark`. Their lines were recorded with Verilator 5.054 and GCC 13.2.0 on x86-64 Linux, and kirimasim 0.7.1 printed the same ones in its native mode.

## The testbench fix of 2026-12-12

Until 2026-12-12 both memory ports of the testbench granted every request at once but answered only every other clock. The core expects one answer for each granted request, so it lost instructions from the start: it skipped `addi sp,sp,-128`, so the stack lay above the RAM and the stores to it were dropped. Every simulator printed the same line, because each ran the same RTL and testbench, but that line was not the program's. The CoreMark port found the fault: CoreMark built its list at address 0 and stopped in a trap.

Now each request is answered on the next clock. The expected lines changed from `crc=23b144e7` to `crc=008ea04f`, with the new sums. The lines in [m2b-wsl2-run-result.md](../../docs/notes/m2b-wsl2-run-result.md) and [m2b-wsl2-lyra-result.md](../../docs/notes/m2b-wsl2-lyra-result.md) come from the old testbench and are marked. No W2 timing had been committed.

The CoreMark lines were recorded on 2026-12-12 with Verilator 5.054 and GCC 16.2.0 on macOS arm64, for 1 and for 10 iterations. Xezim 0.11.7 printed the same lines, and the local Icarus build the same line for 1. One iteration takes about 1.06 million cycles of the testbench.

## Not confirmed

- Whether Lyra prints the new lines. It is checked on the maintainer's x86-64 Linux machine, before the measured session.
- Whether Lyra prints the CoreMark lines; the same check shows it.
- The count=1000 Icarus run took longer than the 600 s limit before the fix, and was not run again after it.
